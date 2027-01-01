"""Aggiunge delle righe dentro a un documento che c'e' gia' (Word, LibreOffice, un testo), con l'aspetto di quelle vicine (25/12/2026).

«In fondo al verbale aggiungi che la riunione e' finita alle 18»: di un Word Jack diceva «aprilo col suo programma», e da li' si perdeva fra i tasti; oppure rifaceva il documento da
capo, e carattere, colori e intestazione sparivano. Qui la riga nuova prende il posto giusto nel documento e l'aspetto di quella accanto: il carattere, il punto dell'elenco, il numero
che viene dopo, la riga di una tabella. Tutto il resto resta com'era, e lo si ricontrolla prima di salvare.

- aggiungi(): in fondo, in cima, o dopo le parole dette;
- in_un_testo(): lo stesso, dentro a un file di testo.

Gira sul PC, da file_pc. Niente librerie in piu'."""
from __future__ import annotations

import difflib
import io
import re
import zipfile
from xml.etree import ElementTree

from . import cambia_parole

Errore = cambia_parole.Errore
TIPI = (".docx", ".docm", ".odt")
_I = re.IGNORECASE
_TAG = re.compile(r"<(/?)([A-Za-z_][\w.:-]*)((?:[^<>\"']|\"[^\"<]*\"|'[^'<]*')*?)(/?)>|<(?:!--[^<]*-->|\?[^<>]*\?>)")
_TOTALE = re.compile(r"^\W*(?:tot(?:al\w*)?\b|summe\b|somm[ae]\b|suma\b|gesamt)", _I)
_PUNTO = re.compile(r"^\s*([-–•·*▪◦○●])\s+")
# «3. Mai Reifen» comincia con una data (cosi' si scrive in tedesco, in danese, in norvegese), non col numero di un elenco.
_NON_UN_MESE = r"(?!(?:jan|j[aä]n(?:uar|ner)|feb(?:ruar)?|m[aä]r[sz]?|marts|apr(?:il)?|ma[ij]|jun[i]?|jul[i]?|aug(?:ust)?|sept?(?:ember)?|okt(?:ober)?|nov(?:ember)?|de[csz](?:ember)?)\b)"
_NUMERO = re.compile(rf"^\s*(\d{{1,3}})([.)])\s++{_NON_UN_MESE}", _I)
_SPUNTA = re.compile(r"^\s*+(?:\[[ xX✓✔]?\]|[☐☑☒✅])\s*+")
_RIGA = re.compile(r"[^\r\n]*+(?:\r\n|\r|\n)|[^\r\n]++\Z")
_TITOLO = re.compile(r"^(#{1,4})\s+(\S.*)$")


def _figli(x: str, da: int, a: int) -> list[tuple[str, int, int]]:
    """I pezzi uno dopo l'altro dentro a un contenitore: (nome, dove comincia, dove finisce)."""
    fuori, dentro, inizio, nome = [], 0, 0, ""
    for m in _TAG.finditer(x, da, a):
        if m[2] is None:
            continue
        if m[1]:
            dentro -= 1
            if dentro == 0:
                fuori.append((nome, inizio, m.end()))
            elif dentro < 0:
                raise Errore("ha una struttura che da qui non si segue: aprilo col suo programma")
        elif m[4]:
            if not dentro:
                fuori.append((m[2], m.start(), m.end()))
        else:
            if not dentro:
                inizio, nome = m.start(), m[2]
            dentro += 1
    return fuori


def _interno(x: str, da: int, a: int) -> tuple[int, int]:
    """Dentro a un pezzo: dopo il suo segno d'apertura, prima di quello di chiusura. (a, a) = e' vuoto."""
    m = _TAG.match(x, da)
    return (a, a) if not m or m[4] else (m.end(), x.rindex("<", da, a))


def _solo(x: str, da: int, a: int, nome: str) -> str:
    """Il primo pezzo con quel nome fra i figli diretti, intero. "" = non c'e'."""
    return next((x[i:f] for n, i, f in _figli(x, *_interno(x, da, a)) if n == nome), "")


def _senza(pezzo: str, via) -> str:
    """Un pezzo (le proprieta' di un paragrafo, di un carattere) senza alcuni dei suoi figli."""
    if not pezzo:
        return ""
    da, a = _interno(pezzo, 0, len(pezzo))
    fuori, ultimo = [], 0
    for n, i, f in _figli(pezzo, da, a):
        if via(n, pezzo[i:f]):
            fuori.append(pezzo[ultimo:i])
            ultimo = f
    return "".join([*fuori, pezzo[ultimo:]])


def _righe(testo: str) -> list[str]:
    """Le righe col loro a capo (Windows, Mac di una volta, tutti gli altri). Un salto pagina sta dentro alla riga: «splitlines» li' la taglierebbe in due."""
    return _RIGA.findall(testo)


def _a_capo(righe: list[str], i: int) -> str:
    """Come vanno a capo le righe li' intorno: quella riga, se no la piu' vicina che va a capo."""
    for k in sorted(range(max(0, i - 200), min(len(righe), i + 201)), key=lambda k: abs(k - i)) if i >= 0 else range(min(len(righe), 1)):
        if righe[k].endswith(("\n", "\r")):
            return "\r\n" if righe[k].endswith("\r\n") else righe[k][-1]
    return "\n"


class _Blocco:
    """Un paragrafo, una voce di elenco o la riga di una tabella, nell'ordine in cui si leggono. «livello»: quanto sta in dentro; «lista»: come si apre l'elenco di LibreOffice in cui sta."""
    __slots__ = ("che", "da", "a", "testo", "tabella", "caselle", "titolo", "elenco", "testata", "livello", "lista")

    def __init__(self, che: str, da: int, a: int, testo: str, tabella: int = -1, caselle=(), titolo: int = 0, elenco: bool = False, testata: bool = False, livello: int = 0, lista: str = ""):
        self.che, self.da, self.a, self.testo, self.tabella, self.caselle, self.titolo, self.elenco, self.testata = che, da, a, testo, tabella, list(caselle), titolo, elenco, testata
        self.livello, self.lista = livello, lista


# ------------------------------------------------------------------ Word

_PAROLE_WORD = re.compile(r"<w:t(?:\s[^<>]*)?>([^<]*)</w:t>|<(w:tab|w:br|w:cr)\b[^<>]*/>|<(/?)(mc:Fallback|w:txbxContent)\b[^<>]*>")


def _testo_word(pezzo: str) -> str:
    fuori, salta = [], 0
    for m in _PAROLE_WORD.finditer(pezzo):
        if m[4]:
            salta += -1 if m[3] else 1
        elif not salta:
            fuori.append(cambia_parole._apri(m[1]) if m[1] is not None else "\t" if m[2] == "w:tab" else "\n")
    return "".join(fuori)


def _titoli_word(stili: str) -> dict[str, int]:
    """Gli stili che fanno da titolo: {codice: livello}. Quelli fatti sopra a un altro («Titolo mio», basato su Titolo 2) lo sono come lui."""
    livelli, sopra = {}, {}
    for m in re.finditer(r"<w:style\b([^<>]*)>(.*?)</w:style>", stili, re.S):
        codice = re.search(r'w:styleId="([^"]*)"', m[1])
        if not codice or 'w:type="paragraph"' not in m[1]:
            continue
        nome, livello, base = (re.search(come, m[2]) for come in (r'<w:name w:val="([^"]*)"', r'<w:outlineLvl w:val="(\d)"', r'<w:basedOn w:val="([^"]*)"'))
        sopra[codice[1]] = base[1] if base else ""
        if livello and int(livello[1]) < 9:
            livelli[codice[1]] = int(livello[1]) + 1
        elif nome and (n := re.fullmatch(r"(?i)(?:heading|titolo|title)\s?(\d)?", nome[1])):
            livelli[codice[1]] = int(n[1] or 1)
    for codice in sopra:
        c, giri = codice, 0
        while c not in livelli and sopra.get(c) and giri < 10:
            c, giri = sopra[c], giri + 1
        if c in livelli:
            livelli.setdefault(codice, livelli[c])
    return livelli


def _livelli_word(stili: str) -> dict[str, int]:
    """Quanto stanno in dentro gli stili degli elenchi: «List Bullet 2» e' un punto dentro a un altro, e «List Continue» e' il seguito di quello di prima."""
    fuori = {}
    for m in re.finditer(r"<w:style\b([^<>]*)>(.*?)</w:style>", stili, re.S):
        codice, nome, livello = re.search(r'w:styleId="([^"]*)"', m[1]), re.search(r'<w:name w:val="([^"]*)"', m[2]), re.search(r'<w:ilvl w:val="(\d)"', m[2])
        if codice and nome and (n := re.fullmatch(r"(?i)list(?: (bullet|number|continue|paragraph))?(?: (\d))?", nome[1])):
            fuori[codice[1]] = 4 * (int(n[2] or 1) - 1) + (4 if (n[1] or "").lower() in ("continue", "paragraph") else 0)
        elif codice and livello:
            fuori[codice[1]] = 4 * int(livello[1])
    return fuori


def _blocchi_word(x: str, stili: str) -> list[_Blocco]:
    corpo = re.search(r"<w:body\b[^<>]*>", x)
    fine = x.rfind("</w:body>")
    if not corpo or fine < 0:
        raise Errore("ha una struttura che da qui non si segue: aprilo col suo programma")
    titoli, elenchi = _titoli_word(stili), set(re.findall(r'w:styleId="([^"]*)"[^<>]*>(?:(?!</w:style>).){0,1500}?<w:numPr>', stili, re.S))
    fuori, tabelle, dentro = [], [0], _livelli_word(stili)

    def paragrafo(i: int, f: int) -> _Blocco:
        proprieta = _solo(x, i, f, "w:pPr")
        stile = re.search(r'<w:pStyle w:val="([^"]*)"', proprieta)
        livello = re.search(r'<w:outlineLvl w:val="([0-8])"', proprieta)
        numero = re.search(r'<w:numPr>.*?</w:numPr>', proprieta, re.S)
        elenco = 'w:numId w:val="0"' not in numero[0] if numero else bool(stile and stile[1] in elenchi and stile[1] not in titoli)
        rientro, punto = re.search(r"<w:ind\b[^<>]*>", proprieta), re.search(r'<w:ilvl w:val="(\d)"', numero[0]) if numero else None
        rientro = re.search(r'w:(?:left|start)="(\d{1,5})"', rientro[0]) if rientro else None
        suo = dentro.get(stile[1], 0) if stile else 0
        return _Blocco("p", i, f, _testo_word(x[i:f]), titolo=int(livello[1]) + 1 if livello else titoli.get(stile[1], 0) if stile else 0, elenco=elenco,
                       livello=(4 * int(punto[1]) if punto else 0 if numero else suo) if elenco else max(suo, int(rientro[1]) // 180 if rientro else 0))

    def giro(da: int, a: int) -> None:
        for n, i, f in _figli(x, da, a):
            if n == "w:p":
                fuori.append(paragrafo(i, f))
            elif n == "w:tbl":
                tabelle[0] += 1
                quale = tabelle[0]
                for nn, ii, ff in _figli(x, *_interno(x, i, f)):
                    if nn == "w:tr":
                        celle = [_testo_word(x[c:d]) for m, c, d in _figli(x, *_interno(x, ii, ff)) if m == "w:tc"]
                        fuori.append(_Blocco("riga", ii, ff, " | ".join(" ".join(c.split()) for c in celle), quale, celle, testata="<w:tblHeader" in x[ii:ff][:3000]))
            elif n in ("w:sdt", "w:customXml", "w:sdtContent", "w:smartTag"):
                giro(*_interno(x, i, f))
    giro(corpo.end(), fine)
    return fuori


_DAL_CARATTERE = ("w:rPrChange", "w:ins", "w:del", "w:vanish", "w:vertAlign", "w:moveFrom", "w:moveTo")


def _carattere_word(p: str) -> str:
    """Come sono scritte le parole di quel paragrafo: il pezzo piu' lungo (in «Totale: 50 €» il grassetto e' solo della cifra)."""
    pezzi = [(len(_testo_word(p[i:f]).strip()), -k, p[i:f]) for k, (n, i, f) in enumerate(_figli(p, *_interno(p, 0, len(p)))) if n == "w:r"]
    if not pezzi or not max(pezzi)[0]:
        segno = _solo(_solo(p, 0, len(p), "w:pPr") or "<x/>", 0, len(_solo(p, 0, len(p), "w:pPr") or "<x/>"), "w:rPr")   # vuoto: come sarebbe quello che ci si scrive
        return _senza(segno, lambda n, _t: n in _DAL_CARATTERE)
    r = max(pezzi)[2]
    return _senza(_solo(r, 0, len(r), "w:rPr"), lambda n, t: n in _DAL_CARATTERE or n == "w:rStyle" and bool(re.search(r"(?i)link|colleg|footnote|endnote|nota|comment|rimando", t)))


def _scritte_word(testo: str) -> str:
    pezzi = re.split(r"(\t|\n)", testo)
    return "".join("<w:tab/>" if p == "\t" else "<w:br/>" if p == "\n" else f'<w:t xml:space="preserve">{cambia_parole._chiudi(p)}</w:t>' for p in pezzi if p)


def _paragrafo_word(modello: str, testo: str, stile: bool = True) -> str:
    """Un paragrafo nuovo che somiglia a quello."""
    if not testo:
        return "<w:p/>" if not modello else "<w:p>" + _senza(_solo(modello, 0, len(modello), "w:pPr"), lambda n, _t: n in ("w:sectPr", "w:pPrChange", "w:pageBreakBefore", "w:framePr", "w:numPr")) + "</w:p>"
    proprieta = _senza(_solo(modello, 0, len(modello), "w:pPr"), lambda n, _t: n in ("w:sectPr", "w:pPrChange", "w:pageBreakBefore", "w:framePr", "w:rPr")) if modello and stile else ""
    return f"<w:p>{proprieta}<w:r>{_carattere_word(modello) if modello else ''}{_scritte_word(testo)}</w:r></w:p>"


_DI_UNA_RIGA_SOLA = re.compile(r"<w:(?:bookmarkStart|bookmarkEnd|commentRangeStart|commentRangeEnd|proofErr|permStart|permEnd|lastRenderedPageBreak|tblHeader)\b[^<>]*/>|\s(?:w14:paraId|w14:textId|w:rsid\w*)=\"[^\"]*\"")


def _riga_word(riga: str, valori: list[str]) -> str:
    """Una riga di tabella come quella, con altre parole dentro."""
    riga, fuori, ultimo, k = _DI_UNA_RIGA_SOLA.sub("", riga), [], 0, 0
    for n, i, f in _figli(riga, *_interno(riga, 0, len(riga))):
        if n != "w:tc":
            continue
        casella = riga[i:f]
        proprieta = re.sub(r'<w:vMerge\b[^<>]*/>', "", _solo(casella, 0, len(casella), "w:tcPr"))
        modello = next((casella[a:b] for m, a, b in _figli(casella, *_interno(casella, 0, len(casella))) if m == "w:p"), "")
        valore = valori[k] if k < len(valori) else ""
        nuovo = _paragrafo_word(modello, valore) if valore else "<w:p>" + _senza(_solo(modello, 0, len(modello), "w:pPr") if modello else "", lambda n, _t: n in ("w:sectPr", "w:pPrChange")) + "</w:p>"
        fuori += [riga[ultimo:i], re.match(r"<w:tc\b[^<>]*>", casella)[0], proprieta, nuovo, "</w:tc>"]
        ultimo, k = f, k + 1
    return "".join([*fuori, riga[ultimo:]])


# ------------------------------------------------------------------ LibreOffice

_PAROLE_LIBRE = re.compile(r"(?<=>)([^<>]+)(?=<)|<(text:tab|text:line-break)\b[^<>]*/>|<text:s\b([^<>]*)/>|<(/?)(office:annotation|text:note)\b[^<>]*>")


def _testo_libre(pezzo: str) -> str:
    fuori, salta = [], 0
    for m in _PAROLE_LIBRE.finditer(pezzo):
        if m[5]:
            salta += -1 if m[4] else 1
        elif not salta:
            quanti = re.search(r'text:c="(\d{1,3})"', m[3] or "")
            fuori.append(cambia_parole._apri(m[1]) if m[1] is not None else "\t" if m[2] == "text:tab" else "\n" if m[2] else " " * int(quanti[1] if quanti else 1))
    return "".join(fuori)


def _blocchi_libre(x: str) -> list[_Blocco]:
    corpo = re.search(r"<office:text(?=[\s>])[^<>]*(?<!/)>", x)   # quasi sempre senza niente dentro al segno: «<office:text>»
    fine = x.rfind("</office:text>")
    if not corpo or fine < 0:
        raise Errore("ha una struttura che da qui non si segue: aprilo col suo programma")
    fuori, tabelle = [], [0]

    def righe(da: int, a: int, quale: int, testata: bool = False) -> None:
        for n, i, f in _figli(x, da, a):
            if n == "table:table-row":
                celle = [_testo_libre(x[c:d]) for m, c, d in _figli(x, *_interno(x, i, f)) if m == "table:table-cell"]
                fuori.append(_Blocco("riga", i, f, " | ".join(" ".join(c.split()) for c in celle), quale, celle, testata=testata))
            elif n in ("table:table-header-rows", "table:table-rows", "table:table-row-group"):
                righe(*_interno(x, i, f), quale, testata or n == "table:table-header-rows")

    def elenco(i: int, f: int, livello: int, lista: str) -> None:
        """Una voce e' il suo testo (anche in piu' paragrafi); quelle dentro all'elenco che contiene sono voci anche loro, piu' in dentro."""
        for nn, ii, ff in _figli(x, *_interno(x, i, f)):
            if nn != "text:list-item":
                continue
            pezzi = _figli(x, *_interno(x, ii, ff))
            if testi := [_testo_libre(x[a:b]) for m, a, b in pezzi if m in ("text:p", "text:h")]:
                fuori.append(_Blocco("voce", ii, ff, "\n".join(testi), elenco=True, livello=livello, lista=lista))
            for m, a, b in pezzi:
                if m == "text:list" and livello < 60:
                    elenco(a, b, livello + 4, lista)

    def giro(da: int, a: int) -> None:
        for n, i, f in _figli(x, da, a):
            if n in ("text:p", "text:h"):
                livello = re.search(r'text:outline-level="(\d)"', x[i:i + 400])
                fuori.append(_Blocco("p", i, f, _testo_libre(x[i:f]), titolo=int(livello[1]) if livello and n == "text:h" else 1 if n == "text:h" else 0))
            elif n == "text:list":
                elenco(i, f, 0, re.sub(r'\s(?:xml:id|text:continue-\w+)="[^"]*"', "", _TAG.match(x, i)[0]))
            elif n == "table:table":
                tabelle[0] += 1
                righe(*_interno(x, i, f), tabelle[0])
            elif n in ("text:section", "text:index-body"):
                giro(*_interno(x, i, f))
    giro(corpo.end(), fine)
    return fuori


def _scritte_libre(testo: str) -> str:
    pezzi = []
    for p in re.split(r"(\t|\n)", testo):
        pezzi.append("<text:tab/>" if p == "\t" else "<text:line-break/>" if p == "\n" else re.sub(r" {2,}", lambda m: f' <text:s text:c="{len(m[0]) - 1}"/>', cambia_parole._chiudi(p)))
    return "".join(pezzi)


def _paragrafo_libre(modello: str, testo: str, stile: bool = True) -> str:
    detto = re.match(r'<text:[ph]\b[^<>]*?\stext:style-name="([^"]*)"', modello or "")
    dentro = _scritte_libre(testo)
    # Tutto il paragrafo scritto con un carattere suo («<text:span text:style-name="T3">…»): anche quello nuovo.
    giri = [(len(_testo_libre(modello[i:f])), modello[i:f]) for n, i, f in _figli(modello, *_interno(modello, 0, len(modello))) if n == "text:span"] if modello else []
    if giri and max(giri)[0] > len(_testo_libre(modello)) * 0.6 and (suo := re.match(r'<text:span\b[^<>]*?\stext:style-name="([^"]*)"', max(giri)[1])):
        dentro = f'<text:span text:style-name="{suo[1]}">{dentro}</text:span>'
    return f'<text:p text:style-name="{detto[1] if detto and stile else "Standard"}">{dentro}</text:p>'


def _voce_libre(voce: str, testo: str) -> str:
    primo = next((voce[i:f] for n, i, f in _figli(voce, *_interno(voce, 0, len(voce))) if n in ("text:p", "text:h")), "")
    return f"<text:list-item>{_paragrafo_libre(primo, testo)}</text:list-item>"


def _riga_libre(riga: str, valori: list[str]) -> str:
    fuori, ultimo, k = [], 0, 0
    for n, i, f in _figli(riga, *_interno(riga, 0, len(riga))):
        if n != "table:table-cell":
            continue
        casella = riga[i:f]
        apre = re.sub(r'\s(?:office:(?:value|date-value|time-value|boolean-value|string-value|currency|value-type)|calcext:value-type|table:formula|table:number-rows-spanned|xml:id)="[^"]*"', "", _TAG.match(casella)[0]).replace("/>", ">")
        modello = next((casella[a:b] for m, a, b in _figli(casella, *_interno(casella, 0, len(casella))) if m in ("text:p", "text:h")), "")
        fuori += [riga[ultimo:i], apre, _paragrafo_libre(modello, valori[k] if k < len(valori) else ""), "</table:table-cell>"]
        ultimo, k = f, k + 1
    return re.sub(r'\s(?:xml:id|table:number-rows-repeated)="[^"]*"', "", "".join([*fuori, riga[ultimo:]]))


# ------------------------------------------------------------------ dove va

def _nudo(t: str) -> str:
    t = _SPUNTA.sub("", _NUMERO.sub("", _PUNTO.sub("", t)))   # «- [x] latte» e' latte
    return " ".join(re.sub(r"[^\w€$%]+", " ", cambia_parole._liscio(t)).split())


def _cercato(testi: list[str], dopo: str, che: str = "righe") -> int:
    """Quale riga ha quelle parole. La piu' uguale vince; se due sono uguali lo si dice."""
    cerca = _nudo(dopo)
    if not cerca:
        raise Errore("mancano le parole dopo cui metterlo")
    nudi = [_nudo(t) for t in testi]
    parole = cerca.split()
    for prova in (lambda t: t == cerca, lambda t: t.startswith(cerca + " "), lambda t: f" {cerca} " in f" {t} ", lambda t: cerca in t, lambda t: len(parole) > 1 and all(p in t.split() for p in parole)):
        if trovate := [i for i, t in enumerate(nudi) if t and prova(t)]:
            if len(trovate) == 1:
                return trovate[0]
            elenco = "; ".join(f"«{' '.join(testi[i].split())[:80]}»" for i in trovate[:6])
            raise Errore(f"«{dopo[:60]}» c'e' in {len(trovate)} {che} ({elenco}), e non so dopo quale metterlo: ripeti con «cerca» = la riga intera")
    raise Errore("NON C'E'\n" + cambia_parole._vicine(testi, dopo))


def _fine_dell_elenco(blocchi: list[_Blocco], i: int) -> int:
    """«Sotto Frutta aggiungi le pere»: dopo l'ultima voce di quell'elenco, non prima della prima."""
    ultimo = i
    for k in range(i + 1, len(blocchi)):
        b = blocchi[k]
        if b.titolo or b.che == "riga" or not (b.elenco or _PUNTO.match(b.testo) or _NUMERO.match(b.testo)):
            break
        if b.che == "voce" and ultimo > i and b.livello > blocchi[ultimo].livello:   # sta dentro all'ultima: quella nuova va dopo tutt'e due
            continue
        ultimo = k
    return ultimo


def _fa_da_titolo(b: _Blocco) -> bool:
    return bool(b.titolo) or b.che == "p" and b.testo.strip().endswith(":") and len(b.testo.strip()) <= 80


def _posto(blocchi: list[_Blocco], dopo: str, inizio: bool) -> tuple[int, bool]:
    """(vicino a quale, prima di lui?)."""
    pieni = [i for i, b in enumerate(blocchi) if b.testo.strip()]
    if not pieni:
        return (len(blocchi) - 1, False) if blocchi else (-1, False)
    if inizio:
        return pieni[0], True
    if not dopo.strip():
        return pieni[-1], False
    i = pieni[_cercato([blocchi[k].testo for k in pieni], dopo)]
    return (_fine_dell_elenco(blocchi, i) if _fa_da_titolo(blocchi[i]) else i), False


def _valori(testo: str) -> list[str] | None:
    """Le caselle di una riga di tabella, scritte su una riga sola. None = non e' una riga di tabella."""
    t = testo.strip().strip("|").strip()
    for sep in ("|", "\t", ";"):
        if sep in t:
            return [c.strip().strip("*").strip() for c in t.split(sep)]
    return None


def _come_si_scrive(righe: list[str]) -> list[str]:
    """Le righe da scrivere, senza i segni con cui le scrive un'AI (**grassetto**). Le righe vuote in fondo e in cima si buttano."""
    pulite = [re.sub(r"\*\*([^*]{1,400})\*\*", r"\1", r).rstrip() for r in righe]
    while pulite and not pulite[0].strip():
        pulite.pop(0)
    while pulite and not pulite[-1].strip():
        pulite.pop()
    return pulite


# ------------------------------------------------------------------ aggiungere

def _somma(blocchi: list[_Blocco], tabella: int, totale: _Blocco, valori: list[str]) -> tuple[int, str, str] | None:
    """La riga «Totale» scritta a mano: se era davvero la somma di quelle sopra, il totale nuovo. (quale casella, com'era, com'e')."""
    righe = [b for b in blocchi if b.tabella == tabella and b is not totale and not b.testata]
    for k in range(len(totale.caselle) - 1, 0, -1):
        era = cambia_parole._solo_un_importo(totale.caselle[k])
        numeri = [cambia_parole._solo_un_importo(b.caselle[k]) for b in righe if k < len(b.caselle)]
        nuovo = cambia_parole._solo_un_importo(valori[k]) if k < len(valori) else ""
        if not era or not nuovo or not any(numeri):
            continue
        prima = sum(cambia_parole._quanto(n) for n in numeri if n)
        if abs(prima - cambia_parole._quanto(era)) < 0.005:
            dopo = f"{prima + cambia_parole._quanto(nuovo):.2f}"
            return k, era, cambia_parole._scritto_come(era, dopo.replace(".", ",") if "," in era or not re.search(r"\.\d\d$", era) else dopo)
    return None


def _in_tabella(x: str, blocchi: list[_Blocco], i: int, righe: list[list[str]], componi) -> tuple[str, dict]:
    """Righe nuove in una tabella: dopo quella detta, o in fondo ma prima del totale."""
    quale = blocchi[i].tabella
    sue = [b for b in blocchi if b.tabella == quale]
    colonne = max(len(b.caselle) for b in sue)
    testa = next((b for b in sue if len(b.caselle) == colonne), sue[0])
    if any(len(r) > colonne for r in righe):
        raise Errore(f"quella tabella ha {colonne} colonne ({testa.testo[:200]}): scrivi i valori in quest'ordine, separati da «;»")
    totale = next((b for b in sue[-2:] if b is not testa and _TOTALE.match(next((c for c in b.caselle if c.strip()), ""))), None)
    vicino = blocchi[i]
    if vicino is totale or totale and vicino is sue[-1]:
        vicino = sue[sue.index(totale) - 1]
    dati = [b for b in sue if len(b.caselle) == colonne and b is not totale and not b.testata and b is not testa] or [testa]
    modello = vicino if vicino in dati else dati[-1]
    nuove = "".join(componi(x[modello.da:modello.a], r) for r in righe)
    rifatto = _somma(blocchi, quale, totale, righe[0]) if totale and len(righe) == 1 else None
    fuori = x[:vicino.a] + nuove + x[vicino.a:]
    return fuori, {"tabella": True, "vicino": vicino.testo, "aggiunte": [" | ".join(r) for r in righe], "totale": rifatto, "a_mano": bool(totale and not rifatto), "riga_totale": totale.testo if totale else ""}


def _in_elenco_o_no(blocchi: list[_Blocco], i: int, prima: bool, righe: list[str]) -> tuple[_Blocco, list[tuple[str, str]]]:
    """(il paragrafo da imitare, [(come, testo)]): «come» = "" come lui, "titolo", "vuoto", "nudo" (senza stile: quello accanto e' un titolo e di altri non ce n'e')."""
    vicino = blocchi[i]
    modello, come = vicino, ""
    if vicino.titolo or prima:   # accanto c'e' un titolo: si imita il primo paragrafo normale che viene
        dopo = next((b for b in blocchi[i + (0 if prima else 1):] if b.che != "riga" and b.testo.strip() and not b.titolo), None)
        modello = dopo or next((b for b in blocchi if b.che == "p" and b.testo.strip() and not b.titolo), None) or vicino
        come = "nudo" if modello.titolo else ""
    segno, numero = _PUNTO.match(modello.testo), _NUMERO.match(modello.testo)
    conta = int(numero[1]) if numero and not modello.elenco else 0
    fuori = []
    for r in righe:
        if not r.strip():
            fuori.append(("vuoto", ""))
        elif t := _TITOLO.match(r):
            fuori.append(("titolo", t[2].strip()))
        else:
            t = r.strip("\n")
            if modello.elenco and (_PUNTO.match(t) or _NUMERO.match(t)):   # il punto ce lo mette gia' l'elenco
                t = _NUMERO.sub("", _PUNTO.sub("", t))
            elif segno and not modello.elenco and not _PUNTO.match(t):   # «- latte» scritto a mano: anche quello nuovo
                t = f"{modello.testo[:segno.end()]}{t}"
            elif conta and not _PUNTO.match(t):
                conta += 1
                t = f"{modello.testo[:numero.start(1)]}{conta}{numero[2]}{modello.testo[numero.end(2):numero.end()]}{_NUMERO.sub('', t)}"
            fuori.append((come, t))
    return modello, fuori


def _staccati(blocchi: list[_Blocco]) -> bool:
    """Chi l'ha scritto lascia una riga vuota fra un paragrafo e l'altro? Allora anche prima di quello nuovo."""
    veri = [i for i, b in enumerate(blocchi) if b.che == "p" and b.testo.strip() and not b.titolo and not b.elenco]
    coppie = [(a, b) for a, b in zip(veri, veri[1:]) if b - a <= 3]
    vuote = sum(1 for a, b in coppie if b - a > 1 and not any(blocchi[k].testo.strip() for k in range(a + 1, b)))
    return len(coppie) >= 1 and vuote * 2 > len(coppie)


def _accanto(x: str, blocchi: list[_Blocco], i: int, prima: bool, righe: list[str], libre: bool) -> tuple[str, dict]:
    vicino = blocchi[i]
    modello, pezzi = _in_elenco_o_no(blocchi, i, prima, righe)
    m = x[modello.da:modello.a]
    titolo = next((b for b in reversed(blocchi[:i + 1]) if b.titolo), None) or next((b for b in blocchi if b.titolo), None)
    fa = _paragrafo_libre if libre else _paragrafo_word
    if vicino.che == "voce":   # dentro all'elenco di LibreOffice ogni voce ha il suo contenitore
        nuovi = "".join(_voce_libre(x[(modello if modello.che == "voce" else vicino).da:(modello if modello.che == "voce" else vicino).a], t) for _c, t in pezzi if t)
    else:
        if modello.che == "voce":
            m = next((m[a:b] for n, a, b in _figli(m, *_interno(m, 0, len(m))) if n == "text:p"), "")
        nuovi = "".join(fa(x[titolo.da:titolo.a] if come == "titolo" and titolo else m, t, come != "nudo") for come, t in pezzi)
        if _staccati(blocchi) and not modello.elenco and not _PUNTO.match(modello.testo) and not _NUMERO.match(modello.testo) and not vicino.titolo:
            nuovi = nuovi + fa(m, "") if prima else fa(m, "") + nuovi
    dove = vicino.da if prima else vicino.a
    return x[:dove] + nuovi + x[dove:], {"tabella": False, "vicino": vicino.testo, "aggiunte": [t for _c, t in pezzi if t], "totale": None, "a_mano": False, "riga_totale": ""}


def aggiungi(dati: bytes, nome: str, testo: str, dopo: str = "", inizio: bool = False) -> tuple[bytes, dict]:
    """-> (il documento nuovo, {"tabella", "vicino": la riga accanto, "aggiunte": quelle nuove, "totale": (casella, com'era, com'e'), "a_mano": c'e' un totale scritto a mano da rifare})."""
    tipo = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if tipo not in TIPI:
        raise Errore(f"in un file {tipo or 'cosi'} non si aggiungono righe da qui: aprilo col suo programma")
    if len(dati) > cambia_parole.MASSIMO:
        raise Errore("e' troppo grande: aprilo col suo programma")
    righe = _come_si_scrive(testo.replace("\r\n", "\n").replace("\r", "\n").split("\n"))
    if not righe:
        raise Errore("manca il testo da aggiungere")
    return cambia_parole._apri_documento(dati, lambda z: _dentro(z, tipo == ".odt", righe, dopo, inizio))


def righe(dati: bytes, nome: str) -> list[str]:
    """Quello che c'e' scritto, una riga per paragrafo o per riga di tabella."""
    return [r for r in righe_e_vuote(dati, nome) if r]


def righe_e_vuote(dati: bytes, nome: str) -> list[str]:
    libre = nome.lower().endswith(".odt")

    def leggi(z: zipfile.ZipFile) -> list[str]:
        with z:
            pezzo = "content.xml" if libre else "word/document.xml"
            if pezzo not in z.namelist() or z.getinfo(pezzo).file_size > cambia_parole._PEZZO_MASSIMO:
                raise Errore("ha una struttura che da qui non si segue: aprilo col suo programma")
            x = cambia_parole._leggi_xml(z.read(pezzo))[0]
            return [" ".join(b.testo.split()) for b in (_blocchi_libre(x) if libre else _blocchi_word(x, ""))]
    return cambia_parole._apri_documento(dati, leggi)


def _dentro(z: zipfile.ZipFile, libre: bool, righe: list[str], dopo: str, inizio: bool) -> tuple[bytes, dict]:
    with z:
        cambia_parole.si_puo_toccare(z)
        voci, pezzo = z.infolist(), "content.xml" if libre else "word/document.xml"
        nomi = {v.filename: v for v in voci}
        if pezzo not in nomi or nomi[pezzo].file_size > cambia_parole._PEZZO_MASSIMO:
            raise Errore("ha una struttura che da qui non si segue: aprilo col suo programma")
        x, come = cambia_parole._leggi_xml(z.read(pezzo))
        stili = cambia_parole._leggi_xml(z.read("word/styles.xml"))[0] if not libre and "word/styles.xml" in nomi else ""
        if not libre and "word/settings.xml" in nomi and re.search(r'<w:documentProtection\b[^<>]*w:enforcement="(?:1|true|on)"', cambia_parole._leggi_xml(z.read("word/settings.xml"))[0]):
            raise Errore("e' protetto: chi l'ha fatto non lascia cambiarlo. Serve la password, o l'originale senza protezione")
        leggi = (lambda t: _blocchi_libre(t)) if libre else (lambda t: _blocchi_word(t, stili))
        blocchi = leggi(x)
        nuovo, detto = _metti(x, blocchi, righe, dopo, inizio, libre)
        if detto["totale"]:
            nuovo = _rifai_il_totale(nuovo, leggi(nuovo), detto, libre)
        _ricontrolla(blocchi, leggi(nuovo), detto, nuovo)
        fuori = io.BytesIO()
        with zipfile.ZipFile(fuori, "w") as w:   # tutto il resto cosi' com'e', nello stesso ordine
            for v in voci:
                w.writestr(v, nuovo.encode(come) if v.filename == pezzo else z.read(v), compress_type=v.compress_type)
    return fuori.getvalue(), detto


def _metti(x: str, blocchi: list[_Blocco], righe: list[str], dopo: str, inizio: bool, libre: bool) -> tuple[str, dict]:
    i, prima = _posto(blocchi, dopo, inizio)
    componi = _riga_libre if libre else _riga_word
    if i < 0:   # un documento vuoto, senza nemmeno un paragrafo
        raise Errore("e' vuoto: scrivilo da capo")
    caselle = [v for r in righe if r.strip() and not re.fullmatch(r"[\s|:+-]+", r) and (v := _valori(r))]
    tutte = len(caselle) == sum(1 for r in righe if r.strip() and not re.fullmatch(r"[\s|:+-]+", r))
    if blocchi[i].che == "riga" and (dopo or tutte):
        if not tutte:
            sue = [b for b in blocchi if b.tabella == blocchi[i].tabella]
            raise Errore(f"li' c'e' una tabella, con le colonne: {sue[0].testo[:200]}. Scrivi i valori della riga in quest'ordine, separati da «;»")
        return _in_tabella(x, blocchi, i, caselle, componi)
    if tutte and not dopo and not inizio and all("|" in r or ";" in r or "\t" in r for r in righe if r.strip()):   # «Mario Verdi; 12/01; 45 €», e la tabella sta piu' in su della firma
        larghe = {b.tabella for b in blocchi if b.che == "riga" and len(b.caselle) == max(map(len, caselle))}
        if len(larghe) == 1:
            ultima = max(k for k, b in enumerate(blocchi) if b.tabella in larghe)
            return _in_tabella(x, blocchi, ultima, caselle, componi)
    if blocchi[i].che == "riga":   # dopo la tabella intera, non dentro all'ultima riga
        return _dopo_la_tabella(x, blocchi, i, righe, libre)
    return _accanto(x, blocchi, i, prima, righe, libre)


def _dopo_la_tabella(x: str, blocchi: list[_Blocco], i: int, righe: list[str], libre: bool) -> tuple[str, dict]:
    chiude = "</table:table>" if libre else "</w:tbl>"
    fine = x.index(chiude, blocchi[i].a) + len(chiude)
    modello = next((b for b in reversed(blocchi) if b.che == "p" and b.testo.strip() and not b.titolo), None)
    m, fa = x[modello.da:modello.a] if modello else "", _paragrafo_libre if libre else _paragrafo_word
    return x[:fine] + "".join(fa(m, r.strip()) for r in ["", *righe]) + x[fine:], {"tabella": False, "vicino": blocchi[i].testo, "aggiunte": [r.strip() for r in righe if r.strip()], "totale": None, "a_mano": False, "riga_totale": ""}


def _rifai_il_totale(x: str, blocchi: list[_Blocco], detto: dict, libre: bool) -> str:
    k, era, nuovo = detto["totale"]
    riga = next(b for b in blocchi if b.che == "riga" and b.testo == detto["riga_totale"] and era in b.caselle[k])
    caselle = [(i, f) for n, i, f in _figli(x, *_interno(x, riga.da, riga.a)) if n in ("w:tc", "table:table-cell")]
    i, f = caselle[k]
    famiglia = "libre" if libre else "word"
    gruppi = cambia_parole._gruppi(x[i:f], cambia_parole._DOVE[famiglia][1])
    for nodi, _r in gruppi:
        t = "".join(n.testo for n in nodi)
        if (a := t.find(era)) >= 0:
            cambia_parole._segna(nodi, [(a, a + len(era), nuovo)])
            return x[:i] + cambia_parole._riscritto(x[i:f], gruppi, "") + x[f:]
    detto.update(totale=None, a_mano=True)   # scritto in un modo che non si ritrova: lo si dice, e resta com'era
    return x


def _ricontrolla(prima: list[_Blocco], dopo: list[_Blocco], detto: dict, x: str) -> None:
    """Prima di salvare: quello che c'era c'e' ancora, nello stesso ordine, e in piu' ci sono solo le righe nuove."""
    try:
        ElementTree.fromstring(x.encode("utf-8") if not x.startswith("<?xml") else re.sub(r"^<\?xml[^<>]*\?>", "", x).encode("utf-8"))
    except (ElementTree.ParseError, ValueError) as exc:
        raise Errore("cosi' il documento si romperebbe: aprilo col suo programma e aggiungi la riga li'") from exc
    lisce = lambda bb: [" ".join(b.testo.split()) for b in bb if b.testo.strip()]  # noqa: E731
    vecchie, nuove, aggiunte = lisce(prima), lisce(dopo), [" ".join(t.split()) for t in detto["aggiunte"]]
    k, resto = 0, []
    for r in nuove:
        if k < len(vecchie) and (r == vecchie[k] or detto["totale"] and vecchie[k] == " ".join(detto["riga_totale"].split())):
            k += 1
        else:
            resto.append(r)
    if k != len(vecchie) or len(resto) != len(aggiunte):
        raise Errore("la riga non e' andata al suo posto, e non ho salvato niente: aprilo col suo programma")


# ------------------------------------------------------------------ piu' righe insieme

def _vicine_a(blocchi: list[_Blocco], quali: list[int], k: int, prima: int, quante: int, in_coda: bool) -> _Blocco:
    """La riga da imitare per la nuova numero «k» di «quante» messe insieme prima della riga «prima» (un posto in «quali»): il lavoro nuovo in cima a un curriculum si veste come quello che gli viene sotto, riga per riga."""
    def va(j: int) -> _Blocco | None:
        b = blocchi[quali[j]] if 0 <= j < len(quali) else None
        return b if b and b.che == "p" and not b.titolo else None
    sotto, sopra = [va(prima + j) for j in range(quante)], [va(prima - quante + j) for j in range(quante)]
    scelte = next((s for s in ((sopra, sotto) if in_coda else (sotto, sopra)) if all(s)), [])
    return scelte[k] if scelte else next((b for j in range(1, len(quali)) for b in (va(prima - j), va(prima + j - 1)) if b), None) or blocchi[quali[max(0, min(prima, len(quali) - 1))]]


def _abbinate(vecchie: list[str], nuove: list[str]) -> list[int | None]:
    """Di ogni riga nuova, quale delle vecchie era (o None: e' in piu'), sempre nello stesso ordine. Quelle uguali restano, e una cambiata appena e' la piu' somigliante."""
    n, m = len(vecchie), len(nuove)

    def somiglia(i: int, j: int) -> float:
        a, b = vecchie[i], nuove[j]
        if a == b:
            return 2.0
        s = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
        # «Gennaio 2024 - ottobre 2026» e' «Gennaio 2024 - in corso» piu' di quanto lo sia «Novembre 2026 - in corso»: comincia uguale, e sotto ha la stessa riga
        return 0.0 if s < 0.35 else s + 0.4 * (a.split()[0] == b.split()[0]) + 0.5 * (i + 1 < n and j + 1 < m and vecchie[i + 1] == nuove[j + 1])
    punti = [[0.0] * (m + 1) for _ in range(n + 1)]
    voti = [[somiglia(i, j) for j in range(m)] for i in range(n)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            punti[i][j] = max(punti[i + 1][j], punti[i][j + 1], punti[i + 1][j + 1] + voti[i][j] if voti[i][j] else 0.0)
    fuori, i = [], 0
    for j in range(m):
        while i < n and not (voti[i][j] and abs(punti[i][j] - punti[i + 1][j + 1] - voti[i][j]) < 1e-9) and punti[i + 1][j] >= punti[i][j] - 1e-9:
            i += 1
        if i < n and voti[i][j] and abs(punti[i][j] - punti[i + 1][j + 1] - voti[i][j]) < 1e-9:
            fuori.append(i)
            i += 1
        else:
            fuori.append(None)
    if None in fuori and n == m:   # tante quante erano, e una non somiglia a niente: sono le stesse righe riscritte, una per una
        return list(range(n))
    return fuori


def _riscritta(pezzo: str, nuovo: str, libre: bool) -> str | None:
    """La stessa riga con altre parole: il grassetto e i colori restano dov'erano."""
    gruppi = cambia_parole._gruppi(pezzo, cambia_parole._DOVE["libre" if libre else "word"][1])
    veri = [nodi for nodi, riserva in gruppi if not riserva and "".join(n.testo for n in nodi).strip()]
    if len(veri) != 1:
        return None
    t = "".join(n.testo for n in veri[0])
    cambia_parole._segna(veri[0], cambia_parole.solo_il_diverso(t, nuovo))
    return cambia_parole._riscritto(pezzo, gruppi, "")


def piu_righe(dati: bytes, nome: str, cerca: str, nuovo: str) -> tuple[bytes, str] | None:
    """Un blocco di righe intere che diventa un altro blocco («metti il lavoro nuovo per primo», «togli la baby sitter»: periodo, mestiere e descrizione insieme), in un Word o in un testo di LibreOffice.
    Il 1/1/2027 rispondeva «una per volta», e l'AI infilava quattro righe in un paragrafo solo, tutte in grassetto, e toglieva una riga su tre. -> (il documento nuovo, com'e' adesso li'), o None: non sono righe intere una sotto l'altra."""
    tipo = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    vecchie, nuove = ([" ".join(r.split()) for r in t.replace("\r\n", "\n").split("\n") if r.strip()] for t in (cerca, nuovo))
    if tipo not in TIPI or not vecchie or len(vecchie) == 1 and len(nuove) < 2 or len(vecchie) > 60 or len(nuove) > 60 or len(dati) > cambia_parole.MASSIMO or "|" in cerca + nuovo:
        return None
    return cambia_parole._apri_documento(dati, lambda z: _altre_righe(z, tipo == ".odt", vecchie, nuove))


def _altre_righe(z: zipfile.ZipFile, libre: bool, vecchie: list[str], nuove: list[str]) -> tuple[bytes, str] | None:
    with z:
        cambia_parole.si_puo_toccare(z)
        voci, pezzo = z.infolist(), "content.xml" if libre else "word/document.xml"
        nomi = {v.filename: v for v in voci}
        if pezzo not in nomi or nomi[pezzo].file_size > cambia_parole._PEZZO_MASSIMO:
            return None
        x, come = cambia_parole._leggi_xml(z.read(pezzo))
        stili = cambia_parole._leggi_xml(z.read("word/styles.xml"))[0] if not libre and "word/styles.xml" in nomi else ""
        if not libre and "word/settings.xml" in nomi and re.search(r'<w:documentProtection\b[^<>]*w:enforcement="(?:1|true|on)"', cambia_parole._leggi_xml(z.read("word/settings.xml"))[0]):
            raise Errore("e' protetto: chi l'ha fatto non lascia cambiarlo. Serve la password, o l'originale senza protezione")
        leggi = (lambda t: _blocchi_libre(t)) if libre else (lambda t: _blocchi_word(t, stili))  # noqa: E731
        blocchi = leggi(x)
        quali = [i for i, b in enumerate(blocchi) if b.testo.strip()]
        lisce, mie = [cambia_parole._liscio(" ".join(blocchi[i].testo.split())) for i in quali], [cambia_parole._liscio(r) for r in vecchie]
        posti = [k for k in range(len(quali) - len(mie) + 1) if lisce[k:k + len(mie)] == mie]
        if not posti:
            return None
        if len(posti) > 1:
            raise Errore(f"quelle righe ci sono {len(posti)} volte, uguali, e non so quali: ripeti con «cerca» = le stesse righe insieme a quella che hanno sopra, e in «testo» rimetti anche quella")
        p = posti[0]
        suoi = [blocchi[i] for i in quali[p:p + len(mie)]]
        if any(b.che != "p" for b in suoi):   # le righe di una tabella, o le voci di un elenco di LibreOffice: hanno la loro strada
            return None
        era = _abbinate(vecchie, nuove)
        restano = {k for k in era if k is not None}
        cambi = []   # (da, a, che cosa ci va)
        vuota = lambda i: 0 <= i < len(blocchi) and not blocchi[i].testo.strip()  # noqa: E731
        for k, b in enumerate(suoi):
            if k not in restano:
                if "<w:sectPr" in x[b.da:b.a] or any(len(re.findall(rf"<{q}\b", x[b.da:b.a])) != len(re.findall(rf"<{r}\b", x[b.da:b.a])) for q, r in cambia_parole._COPPIE_DI_SEGNI):
                    raise Errore("fra quelle righe c'e' un segnalibro, un commento o un cambio di pagina che finisce altrove: cambiale una per volta")
                fine, dopo = b.a, quali[p + k] + 1   # la riga vuota che la staccava se ne va con l'ultima, se no ne restano due
                if k == len(suoi) - 1 and not restano and not nuove and dopo < len(blocchi) and not blocchi[dopo].testo.strip() and quali[p] and not blocchi[quali[p] - 1].testo.strip() and "<w:sectPr" not in x[blocchi[dopo].da:blocchi[dopo].a] \
                        and blocchi[dopo].che == "p" and not re.search(r"<w:(?:drawing|pict|object|br)\b|<draw:", x[blocchi[dopo].da:blocchi[dopo].a]):
                    cambi.append((blocchi[dopo].da, blocchi[dopo].a, ""))
                cambi.append((b.da, fine, ""))
        fa, j = _paragrafo_libre if libre else _paragrafo_word, 0
        while j < len(nuove):
            if era[j] is not None:
                b = suoi[era[j]]
                if nuove[j] != vecchie[era[j]]:
                    if (r := _riscritta(x[b.da:b.a], nuove[j], libre)) is None:
                        return None
                    cambi.append((b.da, b.a, r))
                j += 1
                continue
            fine = next((q for q in range(j, len(nuove)) if era[q] is not None), len(nuove))
            posto = p + era[fine] if fine < len(nuove) else p + (max(restano) + 1 if restano else len(suoi))   # prima di quale riga vera
            modelli = [_vicine_a(blocchi, quali, q - j, posto, fine - j, fine == len(nuove)) for q in range(j, fine)] if restano else [suoi[min(q - j, len(suoi) - 1)] for q in range(j, fine)]
            testo = "".join(fa(x[m.da:m.a], r) for m, r in zip(modelli, nuove[j:fine]))
            if fine < len(nuove):
                dove = blocchi[quali[posto]].da
                if fine - j > 1 and (vuota(quali[posto] - 1) or posto + fine - j <= len(quali) and vuota(quali[posto + fine - j - 1] + 1)):   # fra una voce e l'altra c'e' una riga vuota
                    testo += fa(x[modelli[0].da:modelli[0].a], "")
            else:
                dove = blocchi[quali[posto - 1]].a
                if fine - j > 1 and restano and (vuota(quali[posto - 1] + 1) and posto < len(quali) or posto > fine - j and vuota(quali[posto - (fine - j)] - 1)):
                    testo = fa(x[modelli[0].da:modelli[0].a], "") + testo
            cambi.append((dove, dove, testo))
            j = fine
        fatto = x
        for a, b, t in sorted(cambi, key=lambda c: (c[0], c[1]), reverse=True):
            fatto = fatto[:a] + t + fatto[b:]
        try:
            ElementTree.fromstring(re.sub(r"^\s*<\?xml[^<>]*\?>", "", fatto).encode("utf-8"))
        except (ElementTree.ParseError, ValueError) as exc:
            raise Errore("cosi' il documento si romperebbe, e non ho salvato niente: cambiale una per volta") from exc
        tutte = [" ".join(blocchi[i].testo.split()) for i in quali]
        if [" ".join(b.testo.split()) for b in leggi(fatto) if b.testo.strip()] != [*tutte[:p], *nuove, *tutte[p + len(mie):]]:
            return None   # non e' venuto come doveva: si torna alla strada di prima, e non si e' salvato niente
        fuori = io.BytesIO()
        with zipfile.ZipFile(fuori, "w") as w:   # tutto il resto cosi' com'e', nello stesso ordine
            for v in voci:
                w.writestr(v, fatto.encode(come) if v.filename == pezzo else z.read(v), compress_type=v.compress_type)
    sopra, sotto = tutte[p - 1:p] if p else [], tutte[p + len(mie):p + len(mie) + 1]
    return fuori.getvalue(), "\n".join([*(r[:200] for r in sopra), *(r[:200] for r in nuove), *(r[:200] for r in sotto)])


# ------------------------------------------------------------------ dentro a un file di testo

def in_un_testo(vecchio: str, nuovo: str, dopo: str = "", inizio: bool = False) -> tuple[int, str, str]:
    """(dove, che cosa ci va, la riga accanto) in un file di testo: dopo le parole dette, o in cima. Il numero e il trattino dell'elenco continuano."""
    righe, posti, da = _righe(vecchio), [], 0
    for r in righe:
        posti.append((da, da + len(r)))
        da += len(r)
    blocchi = [_Blocco("p", a, b, r.rstrip("\r\n")) for r, (a, b) in zip(righe, posti)]
    i, prima = _posto(blocchi, dopo, inizio)
    capo = _a_capo(righe, i)
    if i < 0:
        return 0, nuovo.replace("\n", capo) + capo, ""
    _m, pezzi = _in_elenco_o_no(blocchi, i, False, _come_si_scrive(nuovo.split("\n"))) if not prima else (None, [("", r) for r in nuovo.split("\n")])
    testo = capo.join(("# " if come == "titolo" else "") + t for come, t in pezzi)
    vuota = lambda k: not 0 <= k < len(blocchi) or not blocchi[k].testo.strip()  # noqa: E731
    da_solo = _staccati(blocchi) and vuota(i - 1) and vuota(i + 1)   # i paragrafi sono staccati da una riga vuota: anche quello nuovo
    if prima:
        return blocchi[i].da, testo + capo * (2 if da_solo else 1), blocchi[i].testo
    finisce = vecchio[:blocchi[i].a].endswith(("\n", "\r"))
    return blocchi[i].a, ("" if finisce else capo) + (capo if da_solo else "") + testo + (capo if finisce else ""), blocchi[i].testo
