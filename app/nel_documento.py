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
import math
import re
import zipfile
from collections import Counter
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


_ETICHETTA = re.compile(r"[^:\n\t]{1,40}:(?=\s+\S)")   # «Mansioni svolte: cassa»
_DEL_POSTO = ("w:sectPr", "w:pPrChange", "w:pageBreakBefore", "w:framePr", "w:rPr")   # di quel paragrafo li', e non del suo aspetto


def _aspetto_word(r: str) -> str:
    """Il carattere di un pezzo, senza quello che vale solo per lui."""
    return _senza(_solo(r, 0, len(r), "w:rPr"), lambda n, t: n in _DAL_CARATTERE or n == "w:rStyle" and bool(re.search(r"(?i)link|colleg|footnote|endnote|nota|comment|rimando", t)))


def _due_aspetti(p: str, libre: bool) -> tuple[str, str] | None:
    """«**Mansioni svolte:** cassa»: (com'e' scritta l'etichetta, com'e' scritto il resto). None = e' tutto uguale, o non ce l'ha."""
    giri = _giri_libre(p) if libre else [(_testo_word(p[i:f]), _aspetto_word(p[i:f])) for n, i, f in _figli(p, *_interno(p, 0, len(p))) if n == "w:r"]
    testo = "".join(t for t, _c in giri)
    if len(giri) < 2 or not (m := _ETICHETTA.match(testo, len(testo) - len(testo.lstrip()))):
        return None
    prima, poi, a = Counter(), Counter(), 0
    for t, c in giri:
        k = max(0, min(len(t), m.end() - a))
        prima[c] += len(t[:k].strip())
        poi[c] += len(t[k:].strip())
        a += len(t)
    (uno, quanto), (due, _q) = prima.most_common(1)[0], poi.most_common(1)[0]
    return (uno, due) if uno != due and quanto * 1.2 >= sum(prima.values()) else None


def _a_due(due: tuple[str, str], testo: str) -> list[tuple[str, str]]:
    """[(come, parole)] di una riga nuova, accanto a una con l'etichetta: se l'etichetta non ce l'ha, e' scritta come la parte piu' semplice."""
    m = _ETICHETTA.match(testo)
    return [(due[0], m[0]), (due[1], testo[m.end():])] if m else [(due[1] if len(due[1]) <= len(due[0]) else due[0], testo)]


def _carattere_word(p: str) -> str:
    """Come sono scritte le parole di quel paragrafo: il pezzo piu' lungo (in «Totale: 50 €» il grassetto e' solo della cifra)."""
    pezzi = [(len(_testo_word(p[i:f]).strip()), -k, p[i:f]) for k, (n, i, f) in enumerate(_figli(p, *_interno(p, 0, len(p)))) if n == "w:r"]
    if not pezzi or not max(pezzi)[0]:
        segno = _solo(_solo(p, 0, len(p), "w:pPr") or "<x/>", 0, len(_solo(p, 0, len(p), "w:pPr") or "<x/>"), "w:rPr")   # vuoto: come sarebbe quello che ci si scrive
        return _senza(segno, lambda n, _t: n in _DAL_CARATTERE)
    return _aspetto_word(max(pezzi)[2])


def _scritte_word(testo: str) -> str:
    pezzi = re.split(r"(\t|\n)", testo)
    return "".join("<w:tab/>" if p == "\t" else "<w:br/>" if p == "\n" else f'<w:t xml:space="preserve">{cambia_parole._chiudi(p)}</w:t>' for p in pezzi if p)


def _paragrafo_word(modello: str, testo: str, stile: bool = True) -> str:
    """Un paragrafo nuovo che somiglia a quello."""
    if not testo:
        return "<w:p/>" if not modello else "<w:p>" + _senza(_solo(modello, 0, len(modello), "w:pPr"), lambda n, _t: n in ("w:sectPr", "w:pPrChange", "w:pageBreakBefore", "w:framePr", "w:numPr")) + "</w:p>"
    proprieta = _senza(_solo(modello, 0, len(modello), "w:pPr"), lambda n, _t: n in _DEL_POSTO) if modello and stile else ""
    due = _due_aspetti(modello, False) if modello else None
    return f"<w:p>{proprieta}{''.join(f'<w:r>{c}{_scritte_word(t)}</w:r>' for c, t in (_a_due(due, testo) if due else [(_carattere_word(modello) if modello else '', testo)]))}</w:p>"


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


def _giri_libre(p: str) -> list[tuple[str, str]]:
    """[(le parole, lo stile del loro carattere)], in fila."""
    da, a = _interno(p, 0, len(p))
    fuori = []
    for n, i, f in [*_figli(p, da, a), ("", a, a)]:
        if p[da:i]:
            fuori.append((cambia_parole._apri(p[da:i]), ""))
        if n:
            suo = re.match(r'<text:span\b[^<>]*?\stext:style-name="([^"]*)"', p[i:f])
            fuori.append((_testo_libre(p[i:f]), suo[1] if suo else ""))
        da = f
    return fuori


def _carattere_libre(p: str) -> str:
    """Tutto il paragrafo scritto con un carattere suo («<text:span text:style-name="T3">…»): quale. "" = no."""
    testo, chi = max(_giri_libre(p), key=lambda g: len(g[0]), default=("", ""))
    return chi if len(testo) > len(_testo_libre(p)) * 0.6 else ""


def _paragrafo_libre(modello: str, testo: str, stile: bool = True) -> str:
    detto, titolo = re.match(r'<text:[ph]\b[^<>]*?\stext:style-name="([^"]*)"', modello or ""), re.match(r'<text:h\b[^<>]*?(\stext:outline-level="\d+")', modello or "") if testo and stile else None
    due = _due_aspetti(modello, True) if modello else None
    dentro = "".join(f'<text:span text:style-name="{c}">{_scritte_libre(t)}</text:span>' if c else _scritte_libre(t) for c, t in (_a_due(due, testo) if due else [(_carattere_libre(modello) if modello and testo else "", testo)]))
    return f'<text:{"h" if titolo else "p"} text:style-name="{detto[1] if detto and stile else "Standard"}"{titolo[1] if titolo else ""}>{dentro}</text:{"h" if titolo else "p"}>'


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

_UNO = {ord(c): capo for capo in ("'", '"', "-") for c in cambia_parole._UGUALI[capo][1:-1]}   # «’» e «'» sono lo stesso segno
_LEGATO = re.compile(r"<(?:w:(?:hyperlink|commentR\w+|footnoteReference|endnoteReference|fldSimple|fldChar)|text:(?:a|note|bookmark-ref|reference-ref)|office:annotation)\b")
_DI_MENO = frozenset("a ad al alla e ed di da del della dei in il la lo le i gli un una con per su the of and to at".split())


def _dritta(t: str) -> str:
    """La riga con gli apostrofi, le virgolette e i trattini della tastiera: cosi' si confrontano."""
    return t if t.isascii() else t.translate(_UNO)


def _abbinate(vecchie: list[str], nuove: list[str], legate=frozenset()) -> tuple[list[int | None], dict[int, int]]:
    """(di ogni riga nuova quale delle vecchie era, sempre nello stesso ordine, o None: e' in piu'; {nuova: vecchia} di quelle uguali che hanno cambiato posto). Una cambiata appena e' la piu' somigliante; «legate»: quelle con un
    collegamento o un commento, che su altre parole direbbero il falso."""
    n, m = len(vecchie), len(nuove)
    dritte = [list(map(_dritta, tt)) for tt in (vecchie, nuove)]
    stesse = [[a == b for b in dritte[1]] for a in dritte[0]]
    gia_i, gia_j = [any(r) for r in stesse], [any(stesse[i][j] for i in range(n)) for j in range(m)]
    parole = [[[p for p in re.findall(r"\w+", cambia_parole._liscio(t)) if p not in _DI_MENO] for t in tt] for tt in (vecchie, nuove)]
    conti = [[Counter(p) for p in tt] for tt in parole]

    def somiglia(i: int, j: int) -> float:
        if stesse[i][j]:
            return 2.0
        if gia_i[i] or gia_j[j]:   # la sua uguale c'e', da un'altra parte
            return 0.0
        a, b = parole[0][i], parole[1][j]
        comuni = 2 * sum((conti[0][i] & conti[1][j]).values()) / max(1, len(a) + len(b))
        s = comuni if comuni >= 0.5 else 0.0
        if s < 1 and max(len(vecchie[i]), len(nuove[j])) < 200 and (r := difflib.SequenceMatcher(None, vecchie[i], nuove[j], autojunk=False)).real_quick_ratio() > 0.75 and r.quick_ratio() > 0.75:
            s = max(s, q if (q := r.ratio()) >= 0.75 else 0.0)
        if not s or i in legate and s < 0.75:
            return 0.0
        # «Gennaio 2024 - ottobre 2026» e' «Gennaio 2024 - in corso» piu' di quanto lo sia «Novembre 2026 - in corso»: comincia uguale, e sotto ha la stessa riga
        return s + 0.4 * (a[:1] == b[:1]) + 0.5 * (i + 1 < n and j + 1 < m and stesse[i + 1][j + 1])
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
    libere, mosse = [i for i in range(n) if i not in fuori], {}
    for j in range(m):
        if fuori[j] is None and (i := next((i for i in libere if stesse[i][j]), None)) is not None:
            mosse[j] = i
            libere.remove(i)
    return fuori, mosse


def _coi_suoi_segni(era: str, nuova: str) -> str:
    """La riga riscritta, con le tabulazioni, gli spazi e gli apostrofi di quella di prima dove le parole sono le stesse: chi la riscrive mette uno spazio per una tabulazione, e «'» per «’»."""
    pv, pn = (re.findall(r"\s+|\S+", t.strip()) for t in (era, nuova))
    a, parole, prima, spazi = pv[::2], pn[::2], pv[1::2], pn[1::2]
    if max(len(a), len(parole)) > 2000:
        return nuova

    def spazio(i: int, j: int) -> None:
        if i and j and spazi[j - 1] == " ":
            spazi[j - 1] = prima[i - 1]
    for che, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [p.translate(_UNO) for p in a], [p.translate(_UNO) for p in parole], autojunk=False).get_opcodes():
        if che in ("insert", "delete"):
            continue
        for k in range(i2 - i1 if i2 - i1 == j2 - j1 else 1):
            v, n = a[i1 + k], parole[j1 + k]
            if len(v) == len(n) and v.translate(_UNO).lower() == n.translate(_UNO).lower():
                parole[j1 + k] = "".join(x if x.translate(_UNO) == y.translate(_UNO) else y for x, y in zip(v, n))
            spazio(i1 + k, j1 + k)
    return "".join(p + s for p, s in zip(parole, [*spazi, ""]))


def _riscritta(pezzo: str, nuovo: str, libre: bool) -> str | None:
    """La stessa riga con altre parole: il grassetto, i colori e le tabulazioni restano dov'erano. None = le parole nuove non si sa fra che cosa dividerle."""
    gruppi = cambia_parole._gruppi(pezzo, cambia_parole._DOVE["libre" if libre else "word"][1])
    # le parole di una nota, di un commento o di una casella di testo non sono della riga
    altrove = [(m.start(), m.end()) for m in re.finditer(r"<(text:note|office:annotation|w:txbxContent)[\s>].*?</\1>", pezzo, re.S)]
    veri = [nodi for nodi, riserva in gruppi if not riserva and "".join(n.testo for n in nodi).strip() and not any(a < nodi[0].inizio < b for a, b in altrove)]
    parti = [nuovo.strip()] if len(veri) == 1 else [p.strip() for p in re.split(r"[\t\n]+| {2,}" if libre else r"[\t\n]+", nuovo.strip())]
    if len(parti) != len(veri):
        return None
    for nodi, parte in zip(veri, parti):
        t = "".join(n.testo for n in nodi)
        da = len(t) - len(t.lstrip())
        cambia_parole._segna(nodi, [(da + a, da + b, c) for a, b, c in _solo_dove_serve(nodi, t, da, parte)])
    return cambia_parole._riscritto(pezzo, gruppi, "")


def _solo_dove_serve(nodi: list, t: str, da: int, nuovo: str) -> list[tuple[int, int, str]]:
    """Le parole diverse, e basta. Se lo sono tutte: l'etichetta al posto dell'etichetta, il resto al posto del resto; senza etichetta, dove c'e' piu' testo («**Mansioni:** cassa» non fa diventare tutto grassetto)."""
    vecchio = t.strip()
    cambi = cambia_parole.solo_il_diverso(vecchio, nuovo)
    if len(nodi) == 1 or cambi != [(0, len(vecchio), nuovo)]:
        return cambi
    sua, mia = _ETICHETTA.match(vecchio), _ETICHETTA.match(nuovo)
    if sua:
        k = len(sua[0]) + len(vecchio[len(sua[0]):]) - len(vecchio[len(sua[0]):].lstrip())
        if not mia:
            return [(0, k, ""), (k, len(vecchio), nuovo)]
        return [*([(0, len(sua[0]), mia[0])] if sua[0] != mia[0] else []), (k, len(vecchio), nuovo[len(mia[0]):].strip())]
    posti, a = [], 0
    for n in nodi:
        posti.append((min(a + len(n.testo) - da, len(vecchio)) - max(a - da, 0), -a, max(a - da, 0), min(a + len(n.testo) - da, len(vecchio))))
        a += len(n.testo)
    _quanto, _k, x, y = max(posti)
    return [c for c in ((0, x, ""), (x, y, nuovo), (y, len(vecchio), "")) if c[0] < c[1]]


def _aria(t: str) -> tuple:
    """Che tipo di riga e', dalle parole: un periodo ha un anno, una descrizione finisce col punto, una voce della spesa e' corta e minuscola."""
    quante = len(t.split())
    return (bool(re.search(r"\b(?:19|20)\d\d\b", t)), t.endswith(":"), bool(_ETICHETTA.match(t)), t == t.upper() and t != t.lower(), t[-1:] in ".!?…;", t[:1].islower(), t[:1].isdigit(), "," in t, "€" in t,
            0 if quante < 4 else 1 if quante < 9 else 2 if quante < 20 else 3)


_PESI = (1.0, 1.0, 1.0, 1.0, 1.3, 0.6, 0.4, 0.3, 0.5)


class _Vicinato:
    """Le righe intorno a quelle che cambiano, divise per aspetto, e quale viene dopo quale: una riga nuova prende quello che le tocca li' («periodo, mestiere, descrizione» e da capo), e la riga vuota dove le altre ce l'hanno."""

    def __init__(self, carta, quali: list[int], p: int, n: int):
        self.carta, self.quali, self.dentro, self.libre = carta, quali, range(p, p + n), carta.tipo == "libre"
        self.stili = {m: carta.x[i:f] for i, f in self._automatici() if (m := (re.search(r'\sstyle:name="([^"]*)"', _TAG.match(carta.x, i)[0]) or ("", ""))[1])} if self.libre else {}
        self.righe = [k for k in range(max(0, p - 40), min(len(quali), p + n + 40)) if carta.b[quali[k]].che == "p"]
        self.forma = {k: self._di(carta.b[quali[k]]) for k in self.righe}
        self.chi, self.dopo, self.vuote = {}, Counter(), Counter()
        for k in self.righe:
            self.chi.setdefault(self.forma[k], []).append(k)
            if k + 1 in self.forma:
                self.dopo[self.forma[k], self.forma[k + 1]] += 1
                self.vuote[self.forma[k], self.forma[k + 1]] += quali[k + 1] - quali[k] > 1
        sopra = next((k for k in range(p - 1, -1, -1) if k in self.forma and carta.b[quali[k]].titolo), -1)
        mie = {self.forma[k] for k in self.dentro}
        # un titolo solo se e' uno di quelli che cambiano, o il nome della voce che cambia («Commessa, Ferramenta», in Titolo 2): «Esperienze» non si copia
        self.scelte = [f for f, kk in self.chi.items() if f in mie or not self.blocco(f).titolo or len(kk) > 1 and sopra >= 0 and self.forma[sopra] == f and self.blocco(f).titolo > 1]
        self.arie = {f: [_aria(self._testo(k)) for k in sorted(self.chi[f], key=lambda k: abs(k - p))[:12]] for f in self.scelte}
        self.mie, self.da_capo = mie, (self.forma[self.dentro[-1]], self.forma[self.dentro[0]])

    def _automatici(self) -> list[tuple[int, int]]:
        m = re.search(r"<office:automatic-styles(?:\s[^<>]*)?(?<!/)>", self.carta.x)
        return [(i, f) for n, i, f in _figli(self.carta.x, m.end(), self.carta.x.index("</office:automatic-styles>", m.end())) if n == "style:style"] if m else []

    def _testo(self, k: int) -> str:
        return " ".join(self.carta.b[self.quali[k]].testo.split())

    def _stile(self, nome: str) -> str:
        """Uno stile fatto da LibreOffice («P9») vale per quello che dice, non per come si chiama; il salto di pagina e' di quella riga sola."""
        if nome not in self.stili:
            return nome
        t = _SUO_DI_UNA.sub("", self.stili[nome])
        sopra = re.search(r'\sstyle:parent-style-name="([^"]*)"', t)
        return sopra[1] if sopra and not re.search(r"<style:[\w-]+-properties\s+[^\s/<>]|<(?!/?style:)", t) else t

    def _di(self, b: _Blocco) -> tuple:
        """L'aspetto di una riga."""
        pezzo = self.carta.x[b.da:b.a]
        due = _due_aspetti(pezzo, self.libre)
        if self.libre:
            stile = re.match(r'<text:[ph]\b[^<>]*?\stext:style-name="([^"]*)"', pezzo)
            return b.titolo, self._stile(stile[1]) if stile else "", *map(self._stile, due or (_carattere_libre(pezzo),))
        return b.titolo, b.elenco, _senza(_solo(pezzo, 0, len(pezzo), "w:pPr"), lambda n, _t: n in _DEL_POSTO), *(re.sub(r"<w:(?:lang|noProof)\b[^<>]*/>", "", c) for c in due or (_carattere_word(pezzo),))

    def blocco(self, f: tuple) -> _Blocco:
        """Una riga fatta cosi': di quelle che cambiano, o la piu' vicina."""
        k = min(self.chi[f], key=lambda k: (k not in self.dentro, abs(k - self.dentro[0])))
        return self.carta.b[self.quali[k]]

    def _somiglia(self, f: tuple, aria: tuple) -> float:
        altre = self.arie[f]
        return sum(peso * math.log((sum(a[i] == aria[i] for a in altre) + 0.5) / (len(altre) + 1)) for i, peso in enumerate(_PESI)) - 0.5 * sum(abs(a[-1] - aria[-1]) for a in altre) / len(altre)

    def _passo(self, a: tuple | None, b: tuple | None) -> float:
        """Quanto e' normale, qui, che dopo una riga cosi' ne venga una cosi'."""
        if a is None or b is None:
            return 0.0
        if n := self.dopo[a, b]:
            return math.log(n / sum(q for (x, _y), q in self.dopo.items() if x == a)) - 0.25
        if (a, b) == self.da_capo:   # una voce sola, e adesso sono due
            return -0.5
        return -3.0 if a != b else -0.2 if a in self.chi and self.blocco(a).elenco else -0.7

    def vesti(self, testi: list, prima: tuple | None, dopo: tuple | None, al_posto: list[tuple]) -> list[tuple]:
        """L'aspetto di ognuna delle righe nuove, messe fra una riga «prima» e una «dopo», «al posto» di altre. Un testo gia' in forma di aspetto (una riga che si sposta) resta quello."""
        strade = {prima: (0.0, [])}
        for k, t in enumerate(testi):
            fissa, nuove = [t] if isinstance(t, tuple) else [], {}
            aria = None if fissa else _aria(t)
            for f in fissa or self.scelte:
                suo = 0.0 if fissa else self._somiglia(f, aria) + 0.7 * (f in self.mie) + (1.0 * (al_posto[k] == f) if len(al_posto) == len(testi) else 0.5 * (f in al_posto))
                voto, strada = max(((v + self._passo(a, f), s) for a, (v, s) in strade.items()), key=lambda q: q[0])
                nuove[f] = voto + suo, [*strada, f]
            strade = nuove
        return max(((v + self._passo(a, dopo), s) for a, (v, s) in strade.items()), key=lambda q: q[0])[1]

    def staccate(self, a: tuple | None, b: tuple | None, visto: bool = False) -> bool:
        """Fra una riga cosi' e una cosi' qui si lascia una riga vuota? «visto»: solo se qualche volta si e' visto."""
        if a is None or b is None:
            return False
        if n := self.dopo[a, b]:
            return self.vuote[a, b] * 2 > n
        return not visto and not (a == b and a in self.chi and self.blocco(a).elenco) and sum(self.vuote.values()) * 2 > sum(self.dopo.values())

    def scrivi(self, f: tuple, testo: str) -> tuple[str, str]:
        """(la riga nuova, lo stile che le serve in piu')."""
        b = self.blocco(f)
        pezzo = (_paragrafo_libre if self.libre else _paragrafo_word)(self.carta.x[b.da:b.a], testo)
        stile = re.match(r'<text:[ph]\b[^<>]*?\stext:style-name="([^"]*)"', pezzo) if self.libre else None
        era = self.stili.get(stile[1], "") if stile else ""
        if not era or _SALTO.sub("", era) == era:
            return pezzo, ""
        voluto = self._stile(stile[1])   # lo stesso senza il salto di pagina: c'e' gia', o si fa
        altro = voluto if "<" not in voluto else next((n for n, s in self.stili.items() if _SALTO.sub("", s) == s and self._stile(n) == voluto), "")
        nome = altro or next(n for k in range(1, 9999) if f'"{(n := f"{stile[1]}_{k}")}"' not in self.carta.x)
        nuovo = "" if altro else _SALTO.sub("", re.sub(r'(\sstyle:name=")[^"]*"', rf'\g<1>{nome}"', era, count=1))
        if nuovo:
            self.stili[nome] = nuovo
        return pezzo[:stile.start(1)] + nome + pezzo[stile.end(1):], nuovo

    def vuoto(self, f: tuple) -> str:
        """Una riga vuota come quelle che ci sono gia' li' intorno."""
        k = next((i for d in range(1, 60) for i in (self.quali[self.dentro[0]] - d, self.quali[self.dentro[-1]] + d) if 0 <= i < len(self.carta.b) and self._vuota(i)), -1)
        b = self.carta.b[k] if k >= 0 else self.blocco(f)
        if k < 0 and (b.elenco or b.titolo):
            return '<text:p text:style-name="Standard"/>' if self.libre else "<w:p/>"
        return (_paragrafo_libre if self.libre else _paragrafo_word)(self.carta.x[b.da:b.a], "")

    def _vuota(self, i: int) -> bool:
        b = self.carta.b[i]
        return b.che == "p" and not b.testo.strip() and self.carta._davvero_vuota(b)

    def vuote_fra(self, i: int, j: int) -> list[_Blocco]:
        """Le righe vuote vuote fra due blocchi."""
        return [self.carta.b[k] for k in range(i + 1, j) if self._vuota(k)]


_SALTO = re.compile(r'\s(?:style:master-page-name="[^"]+"|style:page-number="[^"]*"|fo:break-(?:before|after)="(?:page|column)")')
_SUO_DI_UNA = re.compile(r'\s(?:style:(?:name|master-page-name|page-number)|fo:break-(?:before|after)|officeooo:[\w-]+)="[^"]*"')
_CHE_COSA = tuple((re.compile(c), n, grave) for c, n, grave in (
    (r"<w:txbxContent|<draw:text-box", "una casella di testo", True), (r"<(?:w:drawing|w:pict|pic:|a:blip|v:|wp:|draw:)", "una foto o un disegno", True), (r"<m:", "un'equazione", True), (r"<(?:w:object|o:)", "un oggetto", True),
    (r'<w:br\b|<w:pageBreakBefore', "un salto di pagina", True), (r"<w:sectPr", "la fine di una sezione", True), (r"<(?:w:(?:footnote|endnote)Ref|text:note\b)", "una nota", False), (r"<(?:w:comment|office:annotation)", "un commento", False),
    (r"<(?:w:hyperlink|text:a\b)", "un collegamento", False), (r"<w:(?:fld|instr)", "un campo che si aggiorna da solo", False), (r"<(?:w:(?:ins|del|moveFrom|moveTo)\b|text:change)", "una modifica da accettare o rifiutare", False),
    (r"<w:sdt\b", "una casella da compilare", False)))


def _che_cosa(pezzo: str, tutto: str) -> list[tuple[str, bool]]:
    """Quello che c'e' dentro a una riga, oltre alle parole: [(che cosa, e' una cosa che da qui non si toglie)]. Un segnalibro conta se qualcuno lo nomina."""
    fuori = [(n, grave) for come, n, grave in _CHE_COSA if any(m for m in come.finditer(pezzo) if not m[0].startswith("<w:br") or re.match(r'<w:br\b[^<>]*w:type="(?:page|column)"', pezzo[m.start():]))]
    nomi = re.findall(r'<(?:w:bookmarkStart\b[^<>]*\sw:name|text:(?:bookmark|bookmark-start|reference-mark|reference-mark-start)\b[^<>]*\stext:name)="([^"]{1,200})"', pezzo)
    return fuori + [("un segnalibro che il documento nomina altrove", True)] * any(len(re.findall(rf"(?:REF|#|w:anchor=\"|text:ref-name=\"|HYPERLINK[^<>]{{0,20}}\"){re.escape(n)}(?![\w])|\sREF\s+{re.escape(n)}(?!\w)", tutto)) for n in nomi)


def chi_resta_accanto(dati: bytes, nome: str, tolta: str) -> list[str]:
    """Le righe attaccate a una riga che se ne va, quando sembrano pezzi della stessa voce (il periodo, il mestiere, la descrizione). Non i titoli, gli elenchi, le tabelle, ne' le altre voci di una lista."""
    from . import righe_intere
    tipo, cerca = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else "", " ".join(tolta.split())
    if tipo not in righe_intere.TIPI:
        return []
    carta = righe_intere._apri(dati, nome, tipo)
    quali = [i for i, b in enumerate(carta.b) if " ".join(b.testo.split()) == cerca]
    if len(quali) != 1 or carta.b[quali[0]].che != "p" or carta.b[quali[0]].titolo or carta._segnata(carta.b[quali[0]]):
        return []
    i, vicino = quali[0], None
    if tipo in TIPI:
        piene = [k for k, b in enumerate(carta.b) if b.testo.strip()]
        vicino = _Vicinato(carta, piene, piene.index(i), 1)
    fuori = []
    for k in (i - 1, i + 1):
        b = carta.b[k] if 0 <= k < len(carta.b) else None
        if not b or not b.testo.strip() or b.che != "p" or b.titolo or carta._segnata(b) or carta.generi[k] in ("titolo", "#", "segni") or carta.tipo != "testo" and carta.x[min(b.a, carta.b[i].a):max(b.da, carta.b[i].da)].strip():
            continue
        t = " ".join(b.testo.split())
        # una lista di nomi o di spese e' fatta di righe tutte dello stesso tipo; i pezzi di una voce sono diversi fra loro
        diverse = vicino and vicino._di(b) != vicino._di(carta.b[i]) or sum(x != y for x, y in zip(_aria(t)[:5], _aria(cerca)[:5])) or abs(_aria(t)[-1] - _aria(cerca)[-1]) > 1
        if diverse:
            fuori.append(t)
    return fuori


def piu_righe(dati: bytes, nome: str, cerca: str, nuovo: str) -> tuple[bytes, str] | None:
    """Un blocco di righe intere che diventa un altro blocco («metti il lavoro nuovo per primo», «togli la baby sitter»: periodo, mestiere e descrizione insieme), in un Word o in un testo di LibreOffice.
    Il 1/1/2027 rispondeva «una per volta», e l'AI infilava quattro righe in un paragrafo solo, tutte in grassetto, e toglieva una riga su tre. -> (il documento nuovo, com'e' adesso li'), o None: non sono righe intere una sotto l'altra."""
    tipo = "." + nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    vecchie, nuove = ([r.strip(" ").rstrip() for r in t.replace("\r\n", "\n").split("\n") if r.strip()] for t in (cerca, nuovo))
    if tipo not in TIPI or not vecchie or len(vecchie) == 1 and len(nuove) < 2 or len(vecchie) > 60 or len(nuove) > 60 or len(dati) > cambia_parole.MASSIMO or "|" in cerca + nuovo:
        return None
    return cambia_parole._apri_documento(dati, lambda z: _altre_righe(z, tipo == ".odt", [" ".join(r.split()) for r in vecchie], nuove))


def _altre_righe(z: zipfile.ZipFile, libre: bool, vecchie: list[str], nuove: list[str]) -> tuple[bytes, str] | None:
    from . import righe_intere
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
        carta = righe_intere._Carta(x, "libre" if libre else "word", stili)
        quali = [i for i, b in enumerate(carta.b) if b.testo.strip()]
        liscia = lambda t: cambia_parole._liscio(" ".join(t.split()).translate(_UNO))  # noqa: E731
        senza_segno = lambda t: _NUMERO.sub("", _PUNTO.sub("", t))  # noqa: E731 - «- pane», e nel Word il punto lo mette l'elenco
        lisce, mie, nude = [liscia(carta.b[i].testo) for i in quali], [liscia(r) for r in vecchie], [liscia(senza_segno(r)) for r in vecchie]
        posti = [k for k in range(len(quali) - len(mie) + 1) if all(lisce[k + i] == mie[i] or lisce[k + i] == nude[i] and carta.b[quali[k + i]].elenco for i in range(len(mie)))]
        if not posti:
            return None
        if len(posti) > 1:
            raise Errore(f"quelle righe ci sono {len(posti)} volte, uguali, e non so quali: ripeti con «cerca» = le stesse righe insieme a quella che hanno sopra, e in «testo» rimetti anche quella")
        p, n = posti[0], len(mie)
        suoi = [carta.b[i] for i in quali[p:p + n]]
        if any(b.che != "p" for b in suoi):   # le righe di una tabella, o le voci di un elenco di LibreOffice: hanno la loro strada
            return None
        fatto, finali, persi = _al_loro_posto(carta, quali, p, n, vecchie, nuove)
        try:
            ElementTree.fromstring(re.sub(r"^\s*<\?xml[^<>]*\?>", "", fatto).encode("utf-8"))
        except (ElementTree.ParseError, ValueError) as exc:
            raise Errore("cosi' il documento si romperebbe, e non ho salvato niente: cambiale una per volta") from exc
        tutte, dopo = [" ".join(carta.b[i].testo.split()) for i in quali], righe_intere._Carta(fatto, carta.tipo, stili)
        sono = [" ".join(b.testo.split()) for b in dopo.b if b.testo.strip()]
        if sono != [*tutte[:p], *(" ".join(r.split()) for r in finali), *tutte[p + n:]]:
            raise Errore("le righe non venivano come dovevano, e non ho salvato niente: " + _UNA_PER_VOLTA)
        _niente_di_perso(righe_intere._cose(carta) - righe_intere._cose(dopo), x, persi)
        fuori = io.BytesIO()
        with zipfile.ZipFile(fuori, "w") as w:   # tutto il resto cosi' com'e', nello stesso ordine
            for v in voci:
                w.writestr(v, fatto.encode(come) if v.filename == pezzo else z.read(v), compress_type=v.compress_type)
    sopra, sotto = tutte[p - 1:p] if p else [], tutte[p + n:p + n + 1]
    via = list(dict.fromkeys(c for r in persi for c, _g in _che_cosa(r.pezzo, x)))
    return fuori.getvalue(), "\n".join([*(r[:200] for r in sopra), *(" ".join(r.split())[:200] for r in finali), *(r[:200] for r in sotto), *([f"(con le righe tolte se n'e' andato anche: {', '.join(via)})"] if via else [])])


_UNA_PER_VOLTA = "cambiale una per volta, con «cerca» = una riga sola com'e' scritta li' e «testo» = come deve diventare"


class _Tolta:
    """Una riga che se ne va: che cosa diceva, e che cosa aveva dentro."""
    __slots__ = ("testo", "pezzo")

    def __init__(self, testo: str, pezzo: str):
        self.testo, self.pezzo = " ".join(testo.split()), pezzo


def _niente_di_perso(mancano: Counter, x: str, tolte: list[_Tolta]) -> None:
    """Quello che manca alla fine deve stare tutto nelle righe che l'utente voleva togliere."""
    cose = Counter({k[1]: q for k, q in mancano.items() if k[0] == "cosa"})
    sue = Counter(m[0] for r in tolte for m in re.finditer(r"<[A-Za-z][\w:.-]*[^<>]*>", r.pezzo))
    if altre := [c for c in cose - sue if _che_cosa(c, x)]:
        raise Errore(f"cambiandole insieme si perderebbe {_che_cosa(altre[0], x)[0][0]}, e non ho salvato niente: {_UNA_PER_VOLTA}")


def _si_puo_togliere(tolte: list[_Tolta], x: str, resta_qualcosa: bool) -> None:
    from . import righe_intere
    if not tolte:
        return
    if che := righe_intere._a_cavallo("".join(r.pezzo for r in tolte), x):
        raise Errore((f"quelle righe fanno parte di un pezzo che il programma scrive da solo (un indice, una data) e che comincia o finisce in altre righe: si aggiorna aprendo il documento" if che == "un campo" else
                      f"{che} comincia fra quelle righe e finisce in un'altra (o al contrario), e togliendole si romperebbe: {_UNA_PER_VOLTA}") + ". Non ho cambiato niente")
    for r in tolte:
        for che, grave in _che_cosa(r.pezzo, x):
            if grave:
                raise Errore(f"nella riga «{r.testo[:80]}» c'e' {che}, che se ne andrebbe con lei, e non ho cambiato niente: lascia quella riga com'e' anche in «testo», o dalle le parole nuove da sola (azione «cambia_testo», «cerca» = quella riga, «testo» = come deve diventare); "
                             "se deve proprio sparire, si toglie dal suo programma: dillo all'utente")
            if resta_qualcosa:
                raise Errore(f"nella riga «{r.testo[:80]}» c'e' {che}, che con le parole nuove non c'entra e si perderebbe; non ho cambiato niente. Se la riga resta, rimettila uguale in «testo»; se cambia, cambia lei da sola («cerca» = quella riga); se l'utente la vuole togliere, "
                             "toglila da sola («cerca» = quella riga, «togli»: true) e poi metti le altre")


def _al_loro_posto(carta, quali: list[int], p: int, n: int, vecchie: list[str], nuove: list[str]) -> tuple[str, list[str], list[_Tolta]]:
    """-> (il documento, le righe come sono venute, quelle che se ne sono andate)."""
    from . import righe_intere
    x, libre, suoi, intorno = carta.x, carta.tipo == "libre", [carta.b[i] for i in quali[p:p + n]], _Vicinato(carta, quali, p, n)
    pezzo = lambda b: x[b.da:b.a]  # noqa: E731
    senza_segno = lambda t: _NUMERO.sub("", _PUNTO.sub("", t))  # noqa: E731 - «- burro»: dove il punto lo mette l'elenco, il trattino non si scrive
    vecchie = [senza_segno(r) if b.elenco else r for b, r in zip(suoi, vecchie)]
    puntate = {_dritta(v) for b, v in zip(suoi, vecchie) if b.elenco}
    nuove = [senza_segno(r) if suoi[0].elenco and suoi[-1].elenco or puntate and _dritta(" ".join(senza_segno(r).split())) in puntate else r for r in nuove]
    vere, dette = [" ".join(b.testo.split()) for b in suoi], [" ".join(r.split()) for r in nuove]
    come_la = {_dritta(r): v for rr in (vecchie, vere) for r, v in zip(rr, vere)}
    dette = [come_la.get(_dritta(r), r) for r in dette]   # «l'azienda» riscritta come l'ha detta lui: nel file e' «L’azienda», e resta
    if dette == vere:
        if all(" ".join(r.split()) == v for r, v in zip(nuove, vecchie)):
            raise cambia_parole.GiaCosi("dice gia' quello")
        raise Errore("quelle righe ci sono, e cambiano solo nei segni o negli spazi: " + _UNA_PER_VOLTA)
    era, mosse = _abbinate(vere, dette, {i for i, b in enumerate(suoi) if _LEGATO.search(pezzo(b))})
    m, forme = len(nuove), [intorno.forma[k] for k in range(p, p + n)]
    di = lambda k: intorno.forma.get(k)  # noqa: E731
    aspetto: list = [forme[era[j]] if era[j] is not None else None for j in range(m)]

    def gruppi() -> list[tuple[int, int, int, int]]:
        """[(da, a, la vecchia che resta prima, quella che resta dopo)] delle righe nuove una in fila all'altra."""
        fuori, j = [], 0
        while j < m:
            if era[j] is not None:
                j += 1
                continue
            a = next((q for q in range(j, m) if era[q] is not None), m)
            fuori.append((j, a, era[j - 1] if j else -1, era[a] if a < m else n))
            j = a
        return fuori
    for da, a, su, giu in gruppi():
        libere = [i for i in range(su + 1, giu) if i not in mosse.values()]
        aspetto[da:a] = intorno.vesti([forme[mosse[j]] if j in mosse else dette[j] for j in range(da, a)], forme[su] if su >= 0 else di(p - 1), forme[giu] if giu < n else di(p + n), [forme[i] for i in libere])
        j = da   # una riga riscritta da cima a fondo resta lei, con quello che ha dentro: cambiano le parole
        for i in libere:
            if not _LEGATO.search(pezzo(suoi[i])) and (q := next((q for q in range(j, a) if q not in mosse and aspetto[q] == forme[i]), None)) is not None:
                era[q], j = i, q + 1
    restano = {i for i in era if i is not None}
    tolte = [_Tolta(suoi[i].testo, _senza_sezione(pezzo(suoi[i])) if m and i == n - 1 else pezzo(suoi[i])) for i in range(n) if i not in restano and i not in mosse.values()]
    _si_puo_togliere(tolte, x, bool(nuove))
    if libre and (r := next((r for r in tolte if carta._salta_pagina(r.pezzo)), None)):
        raise Errore(f"dalla riga «{r.testo[:80]}» comincia una pagina nuova, e togliendola non comincerebbe piu': cambiane solo le parole, o toglila dal suo programma. Non ho cambiato niente")
    for i in mosse.values():
        if (che := righe_intere._a_cavallo(pezzo(suoi[i]), x)) or carta._salta_pagina(pezzo(suoi[i])) or "<w:sectPr" in pezzo(suoi[i]) and i < n - 1:
            raise Errore(f"la riga «{vere[i][:80]}» tiene {che or 'un cambio di pagina'}, e spostandola si romperebbe: spostala dal suo programma. Non ho cambiato niente")
    # le righe come vanno scritte
    finali, scritte, stili_nuovi = [], [], []
    for j in range(m):
        i = era[j] if era[j] is not None else mosse.get(j)
        if i is not None and (j in mosse or dette[j] == vere[i]):
            finali.append(suoi[i].testo)
            scritte.append(pezzo(suoi[i]))
            continue
        t = re.sub(r"\*\*([^*]{1,400})\*\*", r"\1", nuove[j]) if "**" not in "".join(vere) else nuove[j]
        if i is not None:
            t = _coi_suoi_segni(suoi[i].testo, t)
            if (r := _riscritta(pezzo(suoi[i]), t, libre)) is None:
                raise Errore(f"la riga «{vere[i][:80]}» e' divisa in piu' pezzi (una tabulazione, un a capo), e non so fra quali dividere le parole nuove. Non ho cambiato niente: riscrivila con le stesse tabulazioni, o cambia da sole solo le parole diverse")
        else:
            t = senza_segno(t) if intorno.blocco(aspetto[j]).elenco else t
            r, stile = intorno.scrivi(aspetto[j], t)
            stili_nuovi += [stile] if stile else []
        finali.append(t)
        scritte.append(r)
    if not libre and "<w:sectPr" in pezzo(suoi[-1]) and (not m or era[-1] != n - 1):   # chiude una sezione: la fine della sezione passa all'ultima riga
        scritte = [_senza_sezione(r) if n - 1 in (era[j], mosse.get(j)) else r for j, r in enumerate(scritte)]
        if m and "<w:sectPr" in scritte[-1]:
            raise Errore("fra quelle righe finisce piu' di una sezione del documento (pagine con margini o intestazioni diverse), e non ho cambiato niente: " + _UNA_PER_VOLTA)
        scritte[-1] = _con_sezione(scritte[-1], _solo(pr := _solo(pezzo(suoi[-1]), 0, len(pezzo(suoi[-1])), "w:pPr"), 0, len(pr), "w:sectPr"))
    cambi = [(suoi[i].da, suoi[i].a, scritte[era.index(i)] if i in restano else "") for i in range(n) if i not in restano or scritte[era.index(i)] != pezzo(suoi[i])]
    cambi += _dove_vanno(intorno, quali, p, n, gruppi(), era, aspetto, scritte)
    if stili_nuovi:
        fine = x.index("</office:automatic-styles>")
        cambi.append((fine, fine, "".join(stili_nuovi)))
    fatto, da = [], 0
    for a, b, t in sorted(cambi, key=lambda c: c[:2]):
        fatto += [x[da:a], t]
        da = b
    return "".join([*fatto, x[da:]]), finali, tolte


def _dove_vanno(v: _Vicinato, quali: list[int], p: int, n: int, gruppi: list, era: list, aspetto: list, scritte: list[str]) -> list[tuple[int, int, str]]:
    """Le righe in piu' al loro posto, e le righe vuote: dove qui si lasciano, e mai due dove ce n'era una."""
    cambi, restano = [], {i for i in era if i is not None}
    blocco, piena = lambda i: v.carta.b[quali[p + i]], lambda k: quali[k] if 0 <= k < len(quali) else len(v.carta.b) if k > 0 else -1  # noqa: E731
    for da, a, su, giu in gruppi:
        primo, ultimo, tolte = aspetto[da], aspetto[a - 1], [i for i in range(su + 1, giu) if i not in restano]
        prima, dopo = v.forma.get(p + su), v.forma.get(p + giu)
        testo = "".join((v.vuoto(aspetto[j]) if j > da and v.staccate(aspetto[j - 1], aspetto[j]) else "") + scritte[j] for j in range(da, a))
        c_e = lambda i, j: piena(p + j) - piena(p + i) > 1  # noqa: E731 - fra quelle due righe c'e' una riga vuota
        if tolte:
            dove = blocco(tolte[0]).da
            testo = (v.vuoto(primo) if not c_e(tolte[0] - 1, tolte[0]) and v.staccate(prima, primo, True) else "") + testo + (v.vuoto(ultimo) if not c_e(tolte[-1], tolte[-1] + 1) and v.staccate(ultimo, dopo, True) else "")
            cambi += [(b.da, b.a, "") for i, j in zip(tolte, tolte[1:]) if j == i + 1 for b in v.vuote_fra(piena(p + i), piena(p + j))]
        elif giu < n and (su < 0 or not c_e(su, giu) or v.staccate(prima, primo)):
            dove = blocco(giu).da
            testo = (v.vuoto(primo) if su >= 0 and not c_e(su, giu) and v.staccate(prima, primo) else "") + testo + (v.vuoto(ultimo) if v.staccate(ultimo, dopo) else "")
        else:
            dove, testo = blocco(su).a, (v.vuoto(primo) if v.staccate(prima, primo) else "") + testo
        cambi.append((dove, dove, testo))
    occupate = {i for da, a, su, giu in gruppi for i in range(su + 1, giu)}
    i = 0
    while i < n:   # quelle che se ne vanno e basta
        if i in restano or i in occupate:
            i += 1
            continue
        j = next((q for q in range(i, n) if q in restano or q in occupate), n)
        cambi += [(b.da, b.a, "") for q in range(i, j - 1) for b in v.vuote_fra(piena(p + q), piena(p + q + 1))]
        sopra, sotto = piena(p + i) - piena(p + i - 1) > 1, v.vuote_fra(piena(p + j - 1), piena(p + j))
        coppia = v.forma.get(p + i - 1), v.forma.get(p + j)
        if p + j < len(quali) and (sopra or p + i and v.dopo[coppia] and not v.staccate(*coppia)):   # una riga vuota sopra e una sotto: ne resta una
            cambi += [(b.da, b.a, "") for b in sotto]
        else:
            sotto = []
        x, fine = v.carta.x, max([blocco(j - 1).a, *(b.a for b in sotto)])
        if x[:blocco(i).da].rstrip().endswith(("</w:tbl>", "<w:sdtContent>")) and not x[fine:fine + 200].lstrip().startswith(("<w:p>", "<w:p ", "<w:p/>")):   # due tabelle attaccate diventano una sola
            cambi.append((fine, fine, "<w:p/>"))
        i = j
    return cambi


def _senza_sezione(p: str) -> str:
    pr = _solo(p, 0, len(p), "w:pPr")
    return p.replace(pr, _senza(pr, lambda n, _t: n == "w:sectPr").replace("<w:pPr></w:pPr>", ""), 1) if "<w:sectPr" in pr else p


def _con_sezione(p: str, sezione: str) -> str:
    pr = _solo(p, 0, len(p), "w:pPr")
    if not pr or pr.endswith("/>") and pr.startswith("<w:pPr") and "</w:pPr>" not in pr:
        apre = _TAG.match(p)
        return p[:apre.end()] + f"<w:pPr>{sezione}</w:pPr>" + p[apre.end() + len(pr):]
    k = pr.find("<w:pPrChange") if "<w:pPrChange" in pr else pr.rindex("</w:pPr>")   # in Word l'ordine conta: prima delle modifiche in sospeso
    return p.replace(pr, pr[:k] + sezione + pr[k:], 1)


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
