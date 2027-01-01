"""Un Word riscritto per intero dall'AI resta lo stesso Word: i titoli, i grassetti, l'intestazione (1/1/2027).

Provando Jack con un'AI vera: «toglimi l'articolo 5 dallo statuto». L'AI rimandava tutto il testo, e da li' nasceva un documento nuovo: titoli diventati righe normali, l'intestazione sparita, e «(In cima a ogni pagina: …)», che scrive
l'app quando legge, finito dentro all'ultimo articolo. Qui le righe nuove si confrontano con quelle di prima, e si cambiano solo quelle diverse, dentro allo stesso documento.
- somiglia():  e' lo stesso documento, con qualche riga cambiata?
- rifatto():   il documento con le righe nuove. None = non si riesce, e si fa come prima;
- riscritto(): lo stesso, e in piu' le scritte in cima e in fondo alle pagine;
- pulite():    le righe di un testo; in fondo, da sole, le note che ci ha messo l'app leggendolo.

Una modifica chiesta non si perde (ricontrollo del 1/1/2027): una maiuscola e' una modifica, «Luogo ____ Firma ____» resta cosi', «## Cosa portare» diventa un titolo e «- pane» la voce di un elenco, e se l'AI cambia la nota
«(In cima a ogni pagina: …)» cambia l'intestazione. Quello che qui non si sa fare fa tornare None.

Le scritte in cima e in fondo alle pagine (lo stesso ricontrollo: il preventivo per Ines Conti aveva in cima «Preventivo n. 12 - Aldo Neri»). La regola:
- lo stesso documento corretto, o la sua copia: restano. Un nome scritto male («Marco Rosi» → «Marco Rossi») e' una correzione, e si corregge anche li'; chi firma in fondo non e' il destinatario;
- lo stesso, ma adesso e' per un altro («Gentile Aldo Neri» → «Gentile Ines Conti»): si vuota quella che nomina chi non c'e' piu', o il suo numero di cliente;
- un documento nuovo, nato da quello: resta solo quella in cui ogni parola e ogni numero sta anche nel documento nuovo, o l'ha detta l'utente («Impresa Bruni», se in fondo firma Ugo Bruni). Le altre si vuotano, tutte intere.
  Se l'utente ha chiesto «con la stessa intestazione» resta, a meno che nomini chi non c'e' piu' o porti il suo numero.
Caratteri, margini, logo e numeri di pagina restano sempre. Solo regole. Sta sul server."""
from __future__ import annotations

import difflib
import io
import re
import zipfile
from collections import Counter
from xml.etree import ElementTree

from . import cambia_parole, nel_documento
from .quale_riga import liscio

TIPI = nel_documento.TIPI
RIGHE, PEZZI, INSIEME = 3000, 120, 60
CONFRONTI = 40_000   # fin qui difflib risponde subito
_DELL_APP = re.compile(r"\s{0,3}\((?:(In cima|In fondo) a ogni pagina|(?:Nota a piè di pagina|Nota in fondo|Commento)(?: \d{1,3}| di [^:\n»]{1,60})?(?:, dopo «[^»\n]{0,200}»)?): ([^\n]{0,1600}?)\)(?=\s{0,3}(?:$|\n|\((?:In (?:cima|fondo) a ogni|Nota |Commento)))")
_DAVANTI = re.compile(r"\s{0,8}(?:(#{1,4})|([-–•·*▪◦○●]))\s+(?=\S)")
_GRASSO = re.compile(r"(?<![\w*])\*\*(?=[^\s*])([^\n]{1,600}?)(?<=[^\s*])\*\*(?![\w*])")
_SPAIATO = re.compile(r"^\*\*(?=\w)|(?<=[\w.,:;!?])\*\*$")
_LINEA = re.compile(r"-{3,}|\*{3,}|_{3}")   # una riga di Markdown; «____________» e' dove si firma
_PARTE = re.compile(r"word/(header|footer)\d{0,3}\.xml")

# che cosa ha chiesto sull'aspetto
_ELENCO = re.compile(r"\belenc\w* (?:puntat\w|a punti|con? i? ?punt\w+)|\b(?:come|un|una) (?:elenco|lista)\b|\bpuntini\b|\bper punti\b")
_TITOLO = re.compile(r"\b(?:come|un|dei|da|diventa\w*) titol\w")
_GRASSETTO, _SENZA_GRASSETTO = re.compile(r"\b(?:grassett\w|neretto|bold)\b"), re.compile(r"\b(?:togli|tolgi|leva|senza|via)\w*(?: \w{2,7}){0,3} (?:grassett\w|neretto)\b(?! (?:com|dov))")
_INTESTAZIONE = r"(?:intestazion\w|carta intestata|pi[eè] di pagina|(?:scritt\w|rig\w) in (?:cima|testa|fondo|alto|basso)(?: a(?:lla|lle|d)? (?:ogni )?pagin\w)?)"
_VIA_L_INTESTAZIONE = re.compile(rf"\b(?:togli|toglimi|leva|levami|elimina|cancella|rimuovi|senza)(?: (?:anche|pure|via|proprio))? (?:l'|le |il |la |i )?{_INTESTAZIONE}(?:(?: e|,) (?:l'|le |il |la |i )?{_INTESTAZIONE})?")
_CON_L_INTESTAZIONE = re.compile(rf"(?<!non )\b(?:stess\w|solit\w|mia|nostra|uguale|con l[ae']) ?(?:\w+ )?{_INTESTAZIONE}|\b(?:tieni|lascia|mantieni|conserva)\w* (?:anche )?(?:l'|la |le |il )?{_INTESTAZIONE}")


def _separa(righe: list[str]) -> tuple[list[str], list[str]]:
    """(le righe, le note dell'app)"""
    note = [bool(r[:1] == "(" and _DELL_APP.fullmatch(r)) for r in righe]
    return [r for r, n in zip(righe, note) if not n], [r for r, n in zip(righe, note) if n]


def pulite(testo) -> list[str]:
    """Le righe, coi segni che ci mette un'AI («## », «- », «**»); le note dell'app stanno in fondo, ognuna per conto suo."""
    note: list[str] = []
    t = _DELL_APP.sub(lambda m: note.append(" ".join(m[0].split())) or "", str(testo or "").replace("\r\n", "\n"))
    return [*(r for riga in t.split("\n")[:RIGHE] if (r := " ".join(riga.split()))), *note]


def _segno(r: str) -> str:
    """«##» davanti a un titolo, «-» davanti alla voce di un elenco. "" = niente."""
    m = _DAVANTI.match(r)
    return (m[1] or m[2]) if m else ""


def _nuda(r: str) -> str:
    """Le parole, senza quei segni. Le righe fatte per firmare («____») restano."""
    return " ".join(_SPAIATO.sub("", _GRASSO.sub(lambda m: m[1], _DAVANTI.sub("", r, count=1) if _DAVANTI.match(r) else r)).split())


def _piatta(r: str) -> str:
    """Per confrontare: gli apostrofi e le virgolette della tastiera e quelli di Word sono gli stessi. Le maiuscole no: «conti» e «Conti» sono due cose."""
    return _nuda(str(r)).replace("’", "'").replace("“", '"').replace("”", '"')


def _in_comune(a: list[str], b: list[str]) -> float:
    """Quante parole restano nello stesso ordine, da 0 a 1. difflib dice lo stesso numero o poco meno, ma con una tabella di turni (le stesse parole in ogni riga) ci mette un minuto: qui le parole di b sono i bit di un numero solo."""
    posti: dict[str, int] = {}
    for i, x in enumerate(b):
        posti[x] = posti.get(x, 0) | 1 << i
    tutti = liberi = (1 << len(b)) - 1
    for x in a:
        qui = liberi & posti.get(x, 0)
        liberi = (liberi + qui | liberi - qui) & tutti
    return 2 * (len(b) - bin(liberi).count("1")) / max(1, len(a) + len(b))


def somiglia(vecchie: list[str], nuove: list[str]) -> bool:
    """Almeno meta' delle righe sono le stesse, o quasi le stesse."""
    vecchie, nuove = _separa(vecchie)[0], _separa(nuove)[0]
    if len(vecchie) < 3 or len(nuove) < 3 or len(vecchie) > RIGHE or len(nuove) > RIGHE:
        return False
    a, b = ([_piatta(r).lower() for r in rr] for rr in (vecchie, nuove))
    ci_sono = set(b)
    if sum(len(x) for x in a if x in ci_sono) * 2 >= sum(map(len, a)):
        return True
    if len(a) > 400:
        return False
    a, b = (" ".join(x)[:20_000].split() for x in (a, b))
    if _in_comune(a, b) <= 0.72:   # difflib direbbe ancora meno
        return False
    quante = Counter(b)
    return sum(quante[x] for x in a) > CONFRONTI or difflib.SequenceMatcher(None, a, b, False).ratio() > 0.72


def c_e_tutto(stato: dict, a: dict) -> bool:
    """«Aggiungi un titolo e sotto un elenco», e il testo scritto e' il documento intero: non va in fondo a quello di prima, che uscirebbe due volte (1/1/2027)."""
    quale = a["file"] if isinstance(a.get("file"), str) else next((str(x) for x in a.get("file") or []), "")
    corto = lambda x: re.split(r"[\\/]", str(x))[-1].lower()  # noqa: E731
    if not corto(quale).endswith(TIPI) or not isinstance(a.get("testo"), str):
        return False
    vecchie = next(({_piatta(r) for r in pulite(t)} for d, t in (stato.get("documenti_letti") or {}).items() if corto(d) == corto(quale)), set()) - {""}
    nuove = {_piatta(r) for r in pulite(a["testo"])}
    return len(vecchie) >= 2 and len(vecchie & nuove) >= 0.7 * len(vecchie)


def _cambi(vecchie: list[str], nuove: list[str]) -> list[tuple[int, int, int, int]]:
    """I punti dove cambiano, dal fondo: [(da, a) in quelle di prima, (da, a) in quelle nuove]. Due punti attaccati sono uno solo."""
    punti = [list(c[1:]) for c in difflib.SequenceMatcher(None, vecchie, nuove, False).get_opcodes() if c[0] != "equal"]
    fuori: list[list[int]] = []
    for p in punti:
        if fuori and p[0] - fuori[-1][1] < 1:
            fuori[-1][1], fuori[-1][3] = p[1], p[3]
        else:
            fuori.append(p)
    return [tuple(p) for p in reversed(_con_chi_si_sposta(vecchie, nuove, fuori))]


def _con_chi_si_sposta(vecchie: list[str], nuove: list[str], punti: list[list[int]]) -> list[list[int]]:
    """Una riga tolta qui e rimessa piu' giu' e' la stessa riga che cambia posto: i due punti diventano uno, cosi' si porta dietro il suo aspetto (1/1/2027: la bibliografia messa in ordine perdeva i titoli in corsivo)."""
    i = 0 if len(punti) <= PEZZI else len(punti)
    while i < len(punti):
        da, a, n_da, n_a = punti[i]
        tolte, messe = ({x for x in rr if len(x) > 3} for rr in (vecchie[da:a], nuove[n_da:n_a]))
        j = next((k for k in range(len(punti) - 1, i, -1) if messe.intersection(vecchie[punti[k][0]:punti[k][1]]) or tolte.intersection(nuove[punti[k][2]:punti[k][3]])), None)
        if j is None or punti[j][1] - da > INSIEME or punti[j][3] - n_da > INSIEME or any("|" in x for x in (*vecchie[da:punti[j][1]], *nuove[n_da:punti[j][3]])):   # le righe di una tabella hanno la loro strada
            i += 1
            continue
        punti[i:j + 1] = [[da, punti[j][1], n_da, punti[j][3]]]
    return punti


def rifatto(dati: bytes, nome: str, nuove: list[str], chiesto="") -> bytes | None:
    """Lo stesso documento, con dentro quelle righe. Alla fine si rilegge: se non dice proprio quello, None. chiesto: «mettilo in grassetto», «fanne un elenco» valgono anche per le righe che c'erano."""
    if "." + nome.rsplit(".", 1)[-1].lower() not in TIPI or not nuove:
        return None
    try:
        fatto = _rifatto(dati, nome, nuove, liscio(str(chiesto or "")[:6000]))
        return fatto if fatto != dati else None
    except (nel_documento.Errore, ValueError, KeyError, IndexError, zipfile.BadZipFile):
        return None


def _rifatto(dati: bytes, nome: str, nuove: list[str], chiesto: str) -> bytes | None:
    """Com'era = non c'e' niente da cambiare."""
    vecchie = nel_documento.righe(dati, nome)
    nuove = [r for riga in nuove if (r := " ".join(riga.split())) and (not _LINEA.fullmatch(r) or r in vecchie)]
    scritti = {_piatta(r) for r in vecchie if _segno(r)}   # qui il trattino e' scritto nel documento: toglierlo e' una modifica
    chiave = lambda r: _piatta(r) if _segno(r) or _piatta(r) not in scritti else _piatta(r) + "\n"  # noqa: E731
    volute = list(map(chiave, nuove))
    cambi = _cambi(list(map(chiave, vecchie)), volute)
    if len(cambi) > PEZZI or len(vecchie) > RIGHE or not nuove or any(a - da > INSIEME or n_a - n_da > INSIEME for da, a, n_da, n_a in cambi) or _SENZA_GRASSETTO.search(chiesto):
        return None
    suo = next((s for r in vecchie if (s := _segno(r)) and s[0] != "#"), "")   # come sono scritti qui gli elenchi fatti a mano
    segnate: dict[int, str] = {}
    for da, a, n_da, n_a in cambi:   # dal fondo: le righe di sopra restano al numero che avevano
        era, mosse = nel_documento._abbinate(vecchie[da:a], list(map(_nuda, nuove[n_da:n_a])))
        in_piu = {n_da + j for j, i in enumerate(era) if i is None and j not in mosse}
        segnate.update({j: s for j in in_piu if (s := _segno(nuove[j])) and s != "–"})
        da_scrivere = []
        for j in range(n_da, n_a):
            s, sua = _segno(nuove[j]), "" if j in in_piu else _segno(vecchie[da + (era[j - n_da] if era[j - n_da] is not None else mosse[j - n_da])])
            da_scrivere.append(f"{suo or s if j in in_piu else sua} {_nuda(nuove[j])}" if s and s[0] != "#" and (j in in_piu or sua) else _nuda(nuove[j]))
        for sopra, sotto in ((1, 0), (0, 1), (1, 1), (3, 2), (6, 4)):   # insieme a quelle vicine: la stessa riga puo' esserci due volte
            x, y = max(0, da - sopra), min(len(vecchie), a + sotto)
            blocco, messo = vecchie[x:y], [*vecchie[x:da], *da_scrivere, *vecchie[a:y]]
            if len(blocco) < 2 and len(vecchie) > 1 or not messo:
                continue
            try:
                fatto = nel_documento.piu_righe(dati, nome, "\n".join(blocco), "\n".join(messo))
            except nel_documento.Errore:
                continue
            if fatto:
                dati, vecchie = fatto[0], nel_documento.righe(fatto[0], nome)
                break
        else:
            return None
    segnate.update({j: s for j, r in enumerate(nuove) if (s := _segno(r)) and (_TITOLO if s[0] == "#" else _ELENCO).search(chiesto) and s != "–"})
    grasse = {j: r for j, r in enumerate(nuove) if _GRASSO.search(r)} if _GRASSETTO.search(chiesto) else {}
    if segnate or grasse:
        dati = cambia_parole._apri_documento(dati, lambda z: _vestite(z, nome, segnate, grasse, bool(suo), dati))
    return dati if dati and list(map(_piatta, nel_documento.righe(dati, nome))) == list(map(_piatta, nuove)) else None


# ------------------------------------------------------------------ l'aspetto che l'AI ha scritto coi segni

def _a_punti(z: zipfile.ZipFile, stili: str):
    """Chi e' la voce di un elenco coi puntini (e non coi numeri): una funzione che guarda un paragrafo, e lo stile «List Bullet», se c'e'."""
    numeri = cambia_parole._leggi_xml(z.read("word/numbering.xml"))[0] if "word/numbering.xml" in z.namelist() else ""
    come = {m[1]: (q := re.search(r'<w:numFmt w:val="(\w+)"', m[2])) is not None and q[1] == "bullet" for m in re.finditer(r'<w:abstractNum\b[^<>]*w:abstractNumId="(\d+)"[^<>]*>(.*?)</w:abstractNum>', numeri, re.S)}
    punti = {m[1] for m in re.finditer(r'<w:num\b[^<>]*w:numId="(\d+)"[^<>]*>\s*<w:abstractNumId w:val="(\d+)"', numeri) if come.get(m[2])}
    suoi = {m[1]: n[1] for m in re.finditer(r'<w:style\b[^<>]*w:styleId="([^"]*)"[^<>]*>(.*?)</w:style>', stili, re.S) if (n := re.search(r'<w:numId w:val="(\d+)"', m[2]))}

    def e_un_punto(pezzo: str) -> bool:
        proprieta = nel_documento._solo(pezzo, 0, len(pezzo), "w:pPr")
        quale, stile = re.search(r'<w:numId w:val="(\d+)"', proprieta), re.search(r'<w:pStyle w:val="([^"]*)"', proprieta)
        return (quale[1] if quale else suoi.get(stile[1]) if stile else None) in punti
    nomi = [m[1] for m in re.finditer(r'<w:style\b[^<>]*w:styleId="([^"]*)"[^<>]*>\s*<w:name w:val="(?i:list bullet)"', stili)]
    return e_un_punto, next((n for n in nomi if suoi.get(n) in punti), "")


def _grassa(pezzo: str) -> bool:
    giri = [pezzo[i:f] for n, i, f in nel_documento._figli(pezzo, *nel_documento._interno(pezzo, 0, len(pezzo))) if n == "w:r" and nel_documento._testo_word(pezzo[i:f]).strip()]
    return bool(giri) and all(re.search(r'<w:b(?:\s+w:val="(?:1|true|on)")?\s*/>', g) for g in giri)


def _in_grassetto(pezzo: str, riga: str) -> str | None:
    """Il paragrafo di Word con in grassetto le parole che l'AI ha messo fra «**». None = e' fatto in un modo che non si taglia."""
    giri = [(pezzo[i:f], i, f) for n, i, f in nel_documento._figli(pezzo, *nel_documento._interno(pezzo, 0, len(pezzo))) if n == "w:r"]
    testo = "".join(nel_documento._testo_word(g) for g, _i, _f in giri)
    if testo != nel_documento._testo_word(pezzo):
        return None
    tratti, da = [], 0
    for m in _GRASSO.finditer(riga):
        parole = re.search(r"\s+".join(map(re.escape, _piatta(m[1]).split())), testo.replace("’", "'").replace("“", '"').replace("”", '"')[da:])
        if not parole:
            return None
        tratti.append((da + parole.start(), da + parole.end()))
        da += parole.end()
    fuori, ultimo, qui = [], 0, 0
    for g, i, f in giri:
        t = nel_documento._testo_word(g)
        tagli = sorted({0, len(t), *(min(max(x - qui, 0), len(t)) for tratto in tratti for x in tratto)})
        proprieta = nel_documento._solo(g, 0, len(g), "w:rPr")
        scritte = []
        for a, b in zip(tagli, tagli[1:]):
            si = any(x <= qui + a and qui + b <= y for x, y in tratti)
            scritte.append((t[a:b], _col_grassetto(proprieta) if si else proprieta, si))
        if any(si for _t, _p, si in scritte):
            if re.search(r"<(?!/?w:(?:r|rPr|t|tab|br|cr)\b)", g.replace(proprieta, "")):   # dentro c'e' altro: una foto, una nota
                return None
            apre = re.match(r"<w:r\b[^<>]*>", g)[0]
            g = "".join(f"{apre}{p}{nel_documento._scritte_word(x)}</w:r>" for x, p, _si in scritte)
        fuori += [pezzo[ultimo:i], g]
        ultimo, qui = f, qui + len(t)
    return "".join([*fuori, pezzo[ultimo:]])


def _col_grassetto(proprieta: str) -> str:
    """In Word l'ordine conta: il grassetto viene dopo lo stile e il nome del carattere."""
    dentro = re.sub(r"<w:b(?:\s[^<>]*)?/>", "", re.sub(r"^<w:rPr(?:\s[^<>]*)?/?>|</w:rPr>$", "", proprieta))
    k = max((m.end() for m in re.finditer(r"<w:(?:rStyle|rFonts)\b[^<>]*/>", dentro)), default=0)
    return f"<w:rPr>{dentro[:k]}<w:b/>{dentro[k:]}</w:rPr>"


def _vestite(z: zipfile.ZipFile, nome: str, segnate: dict[int, str], grasse: dict[int, str], a_mano: bool, com_era: bytes) -> bytes | None:
    """Titoli, voci di un elenco e grassetti che l'AI ha scritto coi segni, e nel documento non ci sono ancora. None = qui non si sa fare."""
    libre, leggi = nome.lower().endswith(".odt"), lambda p: cambia_parole._leggi_xml(z.read(p))
    with z:
        pezzo = "content.xml" if libre else "word/document.xml"
        x, come = leggi(pezzo)
        stili = leggi("word/styles.xml")[0] if not libre and "word/styles.xml" in z.namelist() else ""
        pieni = [b for b in (nel_documento._blocchi_libre(x) if libre else nel_documento._blocchi_word(x, stili)) if b.testo.strip()]
        testo_di, cambi = (lambda b: x[b.da:b.a]), {}
        for j, segno in segnate.items():
            b = pieni[j]
            if b.titolo or b.elenco or segno[0] != "#" and (libre or a_mano):   # il trattino c'e', scritto: qui gli elenchi si fanno cosi'
                continue
            if b.che != "p" or nel_documento._che_cosa(testo_di(b), x) or "<w:sectPr" in testo_di(b):
                return None
            modello = _un_titolo(pieni, j, segnate, testo_di, stili, libre, len(segno)) if segno[0] == "#" else _un_punto(z, pieni, j, testo_di, stili)
            if modello:
                cambi[j] = (nel_documento._paragrafo_libre if libre else nel_documento._paragrafo_word)(modello, " ".join(_DAVANTI.sub("", b.testo, count=1).split()) if segno[0] != "#" else b.testo)
            elif segno[0] == "#" and not (not libre and _grassa(testo_di(b))):
                return None
        for j, riga in grasse.items():
            if libre or pieni[j].che != "p" or (scritta := _in_grassetto(cambi.get(j) or testo_di(pieni[j]), riga)) is None:
                return None
            cambi[j] = scritta
        if all(testo_di(pieni[j]) == c for j, c in cambi.items()):
            return com_era
        for j in sorted(cambi, reverse=True):
            x = x[:pieni[j].da] + cambi[j] + x[pieni[j].a:]
        return _riscritto(z, {pezzo: x.encode(come)})


def _un_titolo(pieni: list, j: int, segnate: dict, testo_di, stili: str, libre: bool, quanto: int) -> str:
    """Un paragrafo da imitare: un titolo di questo documento (di quelli piu' usati), o una riga tutta in grassetto che fa da titolo, o lo stile dei titoli. "" = non ce n'e'."""
    altri = [k for k, b in enumerate(pieni) if k != j and b.che == "p" and (b.titolo or k not in segnate)]
    come = lambda k: (pieni[k].titolo, *re.findall(r'(?:<w:pStyle w:val|^<text:h\b[^<>]*\stext:style-name)="([^"]*)"', testo_di(pieni[k])))  # noqa: E731
    if titoli := [k for k in altri if pieni[k].titolo]:
        quanti = Counter(map(come, titoli))
        di_solito = max(titoli, key=lambda k: (quanti[come(k)], k))
        titoli = [k for k in titoli if come(k) == come(di_solito)]
    elif libre:
        return ""
    elif _grassa(testo_di(pieni[j])):   # lo e' gia', come gli altri
        return ""
    else:
        titoli = [k for k in altri if len(pieni[k].testo) < 80 and not pieni[k].elenco and _grassa(testo_di(pieni[k]))]
    if titoli:
        return testo_di(pieni[max((k for k in titoli if k < j), default=min(titoli))])
    livelli = nel_documento._titoli_word(stili)
    return f'<w:p><w:pPr><w:pStyle w:val="{min(livelli, key=lambda c: (abs(livelli[c] - quanto), len(c)))}"/></w:pPr></w:p>' if livelli else ""


def _un_punto(z: zipfile.ZipFile, pieni: list, j: int, testo_di, stili: str) -> str:
    """La voce di un elenco coi puntini da imitare. "" = non ce n'e', e resta il trattino."""
    e_un_punto, stile = _a_punti(z, stili)
    vicini = [k for k, b in enumerate(pieni) if b.che == "p" and b.elenco and e_un_punto(testo_di(b))]
    return testo_di(pieni[min(vicini, key=lambda k: abs(k - j))]) if vicini else f'<w:p><w:pPr><w:pStyle w:val="{stile}"/></w:pPr></w:p>' if stile else ""


def _riscritto(z: zipfile.ZipFile, pezzi: dict[str, bytes]) -> bytes:
    """Lo stesso documento con quei pezzi cambiati; tutto il resto com'e', nello stesso ordine."""
    fuori = io.BytesIO()
    for p in pezzi.values():
        try:
            ElementTree.fromstring(p)
        except ElementTree.ParseError as exc:
            raise nel_documento.Errore("cosi' il documento si romperebbe") from exc
    with zipfile.ZipFile(fuori, "w") as w:
        for v in z.infolist():
            w.writestr(v, pezzi.get(v.filename) or z.read(v), compress_type=v.compress_type)
    return fuori.getvalue()


# ------------------------------------------------------------------ in cima e in fondo alle pagine

_NEUTRE = frozenset("pagina pag page del della dei degli delle dal dalla per con the and associazione studio ditta impresa societa srl snc sas spa asd aps onlus cooperativa circolo azienda negozio officina bottega scuola istituto parrocchia".split())
_CORREGGE = re.compile(r"\b(?:aggiorn|corregg|corrett|modific|cambi|togli|tolg|sistem|rinumer|aggiung|sostitu|rived|riscriv|accorci|sposta)\w*")
_UNO_NUOVO = re.compile(r"\b(?:un|una|uno|altr[oaie]|scriv\w+|fa\w+|prepar\w+|crea\w*) (?:\w+ ){0,2}(?:nuov[oaie]|simil\w|ugual\w|com[e'])\b(?<!file nuovo)(?<!nome nuovo)(?<!documento nuovo)|\bun'?altr[oa]\b|\b(?:modello|esempio|traccia|base)\b")
_A_CHI = re.compile(r"(?:gent|egr|spett|car[oaie]\b|(?:al|alla|allo|all|ai) (?:sig|dott|ditta|spett|gent|famiglia|c\b)|sig\w*|dott\w*|client\w|destinatari\w|committent\w|intestat\w+|pazient\w|alunn\w|dipendent\w|inquilin\w|conduttor\w|preventivo (?:per|di)|per\b)")
_SUO_NUMERO = re.compile(r"\b(?:client\w|pratica|commessa|pazient\w|destinatari\w|intestat\w+|preventivo|fattura|ordine)\b[^\n]{0,12}?\d")
_NUMERO_DI_PAGINA = re.compile(r'<w:fldSimple\b[^<>]*w:instr="\s*(?:PAGE|NUMPAGES|SECTIONPAGES)\b[^<>]*>.*?</w:fldSimple>|<w:fldChar\b[^<>]*w:fldCharType="begin"(?:(?!w:fldCharType="end").)*?<w:instrText[^<>]*>\s*(?:PAGE|NUMPAGES|SECTIONPAGES)\b.*?w:fldCharType="end"[^<>]*>'
                               r"|<text:page-(?:number|count)\b[^<>]*>[^<>]*</text:page-(?:number|count)>|<mc:Fallback>.*?</mc:Fallback>", re.S)


def _parole(t) -> list[str]:
    return re.findall(r"\w+", liscio(t))


_ABBREVIATO = re.compile(r"\b(?:sig|dott|ing|avv|geom|prof|arch|rag|gent|egr|spett)\.?(?:\s?(?:ra|ri|ssa|mo|ma|le))?\.?\s*$", re.I)   # «Sig. Neri»: il punto non finisce la frase


def _nomi(righe) -> set[str]:
    """Le parole con la maiuscola che sembrano nomi: in mezzo a una frase, o due di fila."""
    fuori = set()
    for r in righe:
        pezzi = [(m[0], m.start()) for m in re.finditer(r"\w+", str(r)[:4000])]
        for k, (p, da) in enumerate(pezzi):
            comincia = k == 0 or re.search(r"[.!?:]\s*$", str(r)[:da][-6:]) and not _ABBREVIATO.search(str(r)[max(0, da - 12):da])
            if len(p) > 2 and p[0].isupper() and not p.isdigit() and (not comincia or k + 1 < len(pezzi) and pezzi[k + 1][0][:1].isupper()):
                fuori.add(liscio(p))
    return fuori


_CORTESIE = re.compile(r"(?:gentil\w*|egregi\w*|spett\w*|car[oaie]|sig\w*|dott\w*|avv\w*|ing|geom\w*|prof\w*|arch|rag|ra)\Z")
_SALUTI = re.compile(r"(?:(?:cordiali|distinti|cari|tanti|migliori|nostri|i|con|un|caro|porgiamo|porgo)\s+){0,4}salut[io]\b|in fede\b|firm(?:a|ato|ata)\b|con (?:stima|affetto|osservanza)\b|a presto\b|grazie\b")
_DESTINATARIO = re.compile(r"(?:gent|egr|spett|client|destinatari|committent|intestat)")
_ERA_SBAGLIATO = re.compile(r"\b(?:refus\w|sbagliat\w|sbaglio|errore|corregg\w*|corrett\w|si chiama|si scrive|accento|doppia)\b")
_UN_ALTRO = re.compile(r"\b(?:altr[oa]|nuov[oa]) (?:client|destinatari|person|signor|committent)")


def _senza_firma(righe: list[str]) -> list[str]:
    """Chi firma in fondo non e' il destinatario: «Cordiali saluti, / Aldo Bini»."""
    piane = [liscio(r).lstrip(" -•*#") for r in righe]
    k = next((i for i in range(len(righe) - 1, max(-1, len(righe) - 9), -1) if _SALUTI.match(piane[i])), None)
    if k is None:   # senza saluti: l'ultima riga, se e' solo un nome e a chi si scrive sta piu' su
        solo_un_nome = bool(righe) and 1 < len(righe[-1].split()) < 5 and all(p[:1].isupper() for p in righe[-1].split()) and not _A_CHI.match(piane[-1])
        k = len(righe) - 1 if solo_un_nome and any(map(_A_CHI.match, piane[:-1])) else len(righe)
    return [*righe[:k], *(r for r, p in zip(righe[k:], piane[k:]) if _DESTINATARIO.match(p))]


def _lettere_diverse(a: str, b: str) -> int:
    """Quante lettere cambiano fra due nomi; 3 = tante."""
    if abs(len(a) - len(b)) > 2 or max(len(a), len(b)) > 40:
        return 3
    prima = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        qui = [i]
        for j, y in enumerate(b, 1):
            qui.append(min(prima[j] + 1, qui[-1] + 1, prima[j - 1] + (x != y)))
        prima = qui
    return min(3, prima[-1])


def _in_piu(a: str, b: str) -> bool:
    """«Rossi» e' «Rosi» con una lettera in piu'."""
    resto = iter(b)
    return all(x in resto for x in a)


def _refusi(andati: set[str], venuti: set[str], vecchie: list[str], nuove: list[str], piano: str) -> dict[str, str]:
    """«Marco Rosi» → «Marco Rossi»: lo stesso cliente, scritto giusto: {rosi: rossi}. {} = almeno uno e' un altro. «Paolo Neri» e «Paola Neri» sono due persone, se l'utente non dice che era sbagliato."""
    if not andati or len(andati) > 6 or len(venuti) > 40 or _UN_ALTRO.search(piano):
        return {}
    con_lui = lambda nome, righe: [pp for r in righe if nome in (pp := _parole(r))]  # noqa: E731
    fuori = {}
    for v in andati:
        era_con = con_lui(v, vecchie)
        suoi = set().union(*era_con) & _nomi(vecchie) - {v}
        suoi = {x for x in suoi if not _CORTESIE.match(x)}
        detto = re.search(rf"\bnon (?:\w+ ){{0,3}}{re.escape(v)}\b", piano) is not None
        for n in sorted(venuti, key=lambda x: _lettere_diverse(v, x)):
            quante = _lettere_diverse(v, n)
            if quante > 2:
                break
            if quante == 2 and max(len(v), len(n)) < 6 and not _in_piu(v, n) and not _in_piu(n, v):   # «Neri» e «Noti»
                continue
            di_battesimo = any(pp.index(v) + 1 < len(pp) and pp[pp.index(v) + 1] in suoi for pp in era_con)
            corretto = detto or _ERA_SBAGLIATO.search(piano) is not None
            per_lui = re.search(rf"\bper (?:\w+ ){{0,3}}{re.escape(n)}\b", piano) is not None   # «riscrivilo per il signor Nesi»
            if di_battesimo and (not corretto or per_lui and not detto):   # Paolo e Paola, Ada e Ida
                continue
            stessi = suoi & set().union(*con_lui(n, nuove), set())
            if stessi or suoi & andati or corretto or not suoi and quante == 1 and v[0] == n[0] and not per_lui:
                fuori[v] = n
                break
        if v not in fuori:
            return {}
    return fuori


def _quanto_e_nuovo(vecchie: list[str], nuove: list[str], chiesto: str, lo_stesso: bool) -> tuple[int, set[str], dict[str, str]]:
    """(0 = lo stesso documento corretto, 1 = lo stesso, ma adesso e' per un altro, 2 = uno nuovo nato da quello; i nomi che non ci sono piu'; quelli che erano scritti male)."""
    prima, adesso, piano = set(_parole(" ".join(vecchie))), set(_parole(" ".join(nuove))), liscio(chiesto)
    a_chi = lambda rr: _nomi(r for r in rr if _A_CHI.match(liscio(r).lstrip(" -•*#")) or 1 < len(r.split()) < 5 and all(p[:1].isupper() for p in r.split()))  # noqa: E731
    veri = lambda nomi: {n for n in nomi if not _CORTESIE.match(n)}  # noqa: E731
    sopra, sopra_nuove = _senza_firma(vecchie), _senza_firma(nuove)
    if lo_stesso:
        andati, venuti = veri(a_chi(sopra) - adesso), veri(a_chi(sopra_nuove) - prima)
        refusi = _refusi(andati, venuti, sopra, sopra_nuove, piano)
        return (1, andati, {}) if andati and venuti and not refusi else (0, set(), refusi)
    andati, venuti = _nomi(vecchie) - adesso, _nomi([*nuove, *re.split(r"[.\n]", chiesto)]) - prima - {"documenti", "desktop", "download", "scrivania", "word"}
    refusi = _refusi(veri(_nomi(sopra) - adesso), veri(_nomi(sopra_nuove) - prima), sopra, sopra_nuove, piano)
    firma = _nomi(r for r in nuove if r not in sopra_nuove)
    stesso = not veri(_nomi(sopra) - adesso) - set(refusi) and not veri(venuti) - set(refusi.values()) - firma and _CORREGGE.search(piano) and not _UNO_NUOVO.search(piano)
    return (0, set(), refusi) if stesso else (2, andati, {})


def _si_sa(scritta: str, conosciute: str, detto: set[str]) -> bool:
    """Ogni parola sta nel documento nuovo, o l'ha detta l'utente. I numeri contano con la parola che hanno davanti: «n. 12» non e' «il 12 giugno»."""
    pp = _parole(scritta)
    for k, p in enumerate(pp):
        if p.isdigit() or any(c.isdigit() for c in p):
            if f" {pp[k - 1]} {p} " not in conosciute if k else f" {p} " not in conosciute:
                return False
        elif len(p) > 2 and p not in _NEUTRE and f" {p} " not in conosciute and p not in detto:
            return False
    return True


def _testo(pezzo: str) -> str:
    """Le parole di una scritta, caselle di testo comprese. Il numero della pagina non conta."""
    pezzo = re.sub(r"</(?:w:p|text:p|text:h)>", "\n", re.sub(r"<(?:w:tab|w:br|w:cr|text:tab|text:line-break|text:s)\b[^<>]*>", " ", _NUMERO_DI_PAGINA.sub(" ", pezzo)))
    righe = (" ".join(cambia_parole._apri(re.sub(r"<[^<>]*>", "", re.sub(r"<(w:instrText|w:delText)\b[^<>]*>[^<]*</\1>", "", r))).split()) for r in pezzo.split("\n"))
    return " / ".join(r for r in righe if r)


def _vuota(pezzo: str, libre: bool) -> str:
    """Senza parole e senza numeri; restano il logo, le righe disegnate e la misura."""
    if libre:
        return re.sub(r"<text:(?!p\b|h\b|span\b|a\b|s\b|tab\b|line-break\b|list\b|list-item\b)[\w-]+\b[^<>]*(?:/>|></text:[\w-]+>)", "", re.sub(r"(?<=>)[^<>]+(?=<)", "", pezzo))
    pezzo = re.sub(r"<w:(?:fldChar|instrText)\b[^<>]*/>|<w:(fldChar|instrText)\b[^<>]*>.*?</w:\1>|</?w:fldSimple\b[^<>]*>", "", pezzo, flags=re.S)
    return re.sub(r"(<w:t(?:\s[^<>]*)?>)[^<]*(</w:t>)", r"\1\2", pezzo)


def _con_altre_parole(pezzo: str, nuova: str, libre: bool) -> str | None:
    """La scritta in cima con le parole nuove, e l'aspetto che aveva: un paragrafo per ogni « / ». None = non si riesce."""
    paragrafi = [m for m in re.finditer(r"<(w:p|text:p|text:h)(?:\s[^<>]*)?(?<!/)>(?:(?!<\1[\s>]).)*?</\1>", pezzo, re.S) if _testo(m[0])]
    parti = nuova.split(" / ") if len(paragrafi) > 1 else [nuova]
    if not paragrafi or len(parti) != len(paragrafi):
        return None
    for m, parte in reversed(list(zip(paragrafi, parti))):
        if _testo(m[0]) == parte:
            continue
        era = (nel_documento._testo_libre if libre else nel_documento._testo_word)(m[0])
        if (scritta := nel_documento._riscritta(m[0], nel_documento._coi_suoi_segni(era, parte), libre)) is None:
            return None
        pezzo = pezzo[:m.start()] + scritta + pezzo[m.end():]
    return pezzo if _parole(_testo(pezzo)) == _parole(nuova) else None


def riscritto(dati: bytes, nome: str, letto: list[str], righe: list[str], chiesto="", lo_stesso: bool = True) -> tuple[bytes, str] | None:
    """(il documento di prima con le righe nuove, che cosa dire all'AI), con le regole scritte in cima. letto, righe: pulite() di com'era e di com'e'. lo_stesso: si riscrive quello, o una copia corretta. None = si fa come prima."""
    chiesto, (_vecchie, note), (nuove, note_nuove) = str(chiesto or "")[:6000], _separa(letto), _separa(righe)
    cambiate = [n for n in note_nuove if _piatta(n) not in map(_piatta, note)]
    if "." + nome.rsplit(".", 1)[-1].lower() not in TIPI or not nuove or any(not _DELL_APP.fullmatch(n)[1] for n in cambiate):   # una nota o un commento cambiati: da qui non si scrivono
        return None
    try:
        vecchie, fatto = nel_documento.righe(dati, nome), _rifatto(dati, nome, nuove, liscio(chiesto))
        if not fatto or fatto == dati and not cambiate:
            return None
        quanto, andati, refusi = _quanto_e_nuovo(vecchie, list(map(_nuda, nuove)), chiesto, lo_stesso)
        scritti = {liscio(p): p for r in nuove for p in re.findall(r"\w+", r) if refusi and liscio(p) in refusi.values()}
        return cambia_parole._apri_documento(fatto, lambda z: _le_scritte(z, nome, fatto, [n for n in note if _piatta(n) not in map(_piatta, note_nuove)], cambiate, nuove, vecchie, chiesto, quanto, andati, {v: scritti.get(n, n.capitalize()) for v, n in refusi.items()}))
    except (nel_documento.Errore, ValueError, KeyError, IndexError, zipfile.BadZipFile):
        return None


def _le_scritte(z: zipfile.ZipFile, nome: str, dati: bytes, via: list[str], cambiate: list[str], nuove: list[str], vecchie: list[str], chiesto: str, quanto: int, andati: set[str], refusi: dict[str, str]) -> tuple[bytes, str] | None:
    """Le scritte in cima e in fondo alle pagine: quelle cambiate dall'AI, quelle che l'utente non vuole piu', e quelle che parlano di un altro. refusi: {rosi: Rossi}, il nome corretto nella lettera si corregge anche li'."""
    libre, piano, adesso = nome.lower().endswith(".odt"), liscio(chiesto).replace("’", "'"), " ".join(_parole("\n".join(nuove)))
    detto = set(_parole(chiesto)) - _nomi([chiesto]) - set(_parole(nome)) - (set(_parole(" ".join(vecchie))) - set(adesso.split()))
    tolte, pezzi, messe = [], {}, 0
    tieni = bool(_CON_L_INTESTAZIONE.search(piano))   # «con la stessa intestazione»: resta, ma mai il nome o il numero di un altro
    di_un_altro = lambda t: quanto == 2 and not tieni and not _si_sa(t, f" {adesso} ", detto) or quanto and bool(set(_parole(t)) & andati) or (quanto == 1 or quanto and tieni) and bool(_SUO_NUMERO.search(liscio(t)))  # noqa: E731
    leggi = lambda p: cambia_parole._leggi_xml(z.read(p))  # noqa: E731
    with z:
        quali = {che: [(dell_app[1], dell_app[2]) for n in gruppo if (dell_app := _DELL_APP.fullmatch(n))] for che, gruppo in (("via", via), ("messe", cambiate))}
        for p in z.namelist():
            if p == ("meta.xml" if libre else "docProps/core.xml") and quanto:   # il titolo che si vede nelle proprieta', e in cima alla finestra
                x, come = leggi(p)
                nuovo = re.sub(r"(<(dc:title|dc:subject|dc:description|cp:keywords|meta:keyword)(?:\s[^<>]*)?>)([^<]+)(</\2>)", lambda m: m[1] + ("" if di_un_altro(cambia_parole._apri(m[3])) else m[3]) + m[4], x)
            elif m := _PARTE.fullmatch(p):
                x, come = leggi(p)
                nuovo = None if (fatta := _una_scritta(x, "In cima" if m[1] == "header" else "In fondo", quali, piano, di_un_altro, libre, refusi)) is None else fatta[0]
            elif libre and p == "styles.xml":
                (x, come), fatta, nuovo = leggi(p), ("", "", 0), ""
                da = 0
                for m in re.finditer(r"<style:(header|footer)((?:-left|-first)?)(?:\s[^<>]*)?(?<!/)>.*?</style:\1\2>", x, re.S):
                    if (una := _una_scritta(m[0], "In cima" if m[1] == "header" else "In fondo", quali, piano, di_un_altro, libre, refusi)) is None:
                        return None
                    nuovo, da, fatta = nuovo + x[da:m.start()] + una[0], m.end(), ("", " / ".join(filter(None, (fatta[1], una[1]))), fatta[2] + una[2])
                nuovo += x[da:]
            elif quanto == 2 and re.fullmatch(r"word/(?:document|footnotes|endnotes|comments)\.xml|content\.xml", p):   # le parole che nelle righe non si vedono: una casella di testo, una nota
                x = leggi(p)[0]
                altrove = [x] if re.search(r"notes|comments", p) else re.findall(r"<w:txbxContent>.*?</w:txbxContent>|<(?:office:annotation|text:note)\b.*?</(?:office:annotation|text:note)>", x, re.S)
                if any(di_un_altro(_testo(a)) for a in altrove):
                    return None
                continue
            else:
                continue
            if nuovo is None:
                return None
            if not p.endswith(("core.xml", "meta.xml")):
                tolte, messe = [*tolte, *([fatta[1]] if fatta[1] else [])], messe + fatta[2]
            if nuovo != x:
                pezzi[p] = nuovo.encode(come)
        if len(cambiate) and not messe:
            return None
        fatto = _riscritto(z, pezzi) if pezzi else dati
    dette = "; ".join(f"«{t[:200]}»" for t in dict.fromkeys(tolte))
    return fatto, (f" (In cima o in fondo alle pagine, nel documento di prima, c'era {dette}: in quello nuovo quelle parole non ci sono, possono essere di un altro, e li' e' rimasto vuoto. Dillo all'utente: se ci vuole scritto qualcosa, che ti dica che cosa.)" if dette else "")


def _una_scritta(pezzo: str, dove: str, quali: dict, piano: str, di_un_altro, libre: bool, refusi: dict[str, str]) -> tuple[str, str, int] | None:
    """(com'e' adesso, che cosa c'era se l'app l'ha vuotata perche' parlava di un altro, 1 se sono le parole nuove). None = le parole nuove non ci stanno."""
    if not (c_era := _testo(pezzo)):
        return pezzo, "", 0
    messe, via = ([t for d, t in quali[che] if d == dove] for che in ("messe", "via"))
    if messe and (not via or any(_parole(re.sub(r"\d+", "", c_era)) == _parole(re.sub(r"\d+", "", v)) or _parole(c_era) == _parole(v) for v in via)):
        if len(messe) > 1:
            return None
        nuovo = _con_altre_parole(pezzo, messe[0], libre)
        return None if nuovo is None else (nuovo, "", 1)
    if (v := _VIA_L_INTESTAZIONE.search(piano)) and re.search(r"fondo|\bpie\b|basso" if dove == "In fondo" else r"intestat|intestaz|cima|testa\b|alto", v[0]):
        return _vuota(pezzo, libre), "", 0
    if di_un_altro(c_era):
        return _vuota(pezzo, libre), c_era, 0
    giusta = re.sub(r"\w+", lambda m: m[0] if (n := refusi.get(liscio(m[0]))) is None else n.upper() if m[0].isupper() else n, c_era)
    return (_con_altre_parole(pezzo, giusta, libre) if giusta != c_era else None) or pezzo, "", 0
