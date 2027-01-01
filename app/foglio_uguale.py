"""«Mi ci aggiungi la pagina 2027 uguale a quella del 2026, coi conti che si fanno da soli ma con le caselle vuote?» (1/1/2027).

Provando Jack con un'AI vera: trenta domande, sei volte a guardare il foglio, e la pagina non c'era; l'AI provava a riscriverla riga per riga. A gennaio la rifanno tutti. Qui si copia la pagina com'e', colori, larghezze e
formule comprese, e si svuotano le caselle da riempire.
- resta: «voci» (i nomi delle colonne, quelli delle righe e le formule), «nomi» (solo le colonne e le formule: un registro da ricominciare), «tutto» (una copia);
- le formule che guardavano la pagina di prima («='2025'!M19» nel 2026) adesso guardano quella da cui si copia; quelle che guardavano se stessa, la nuova;
- «Conti di casa 2026», in cima, diventa «Conti di casa 2027»;
- quello che non si copia (grafici, disegni, commenti) si dice, e le altre pagine restano come sono, byte per byte.
Se non si puo' fare di sicuro, Errore, e non si tocca niente. Gira sul PC, da foglio_nuovo. Niente librerie in piu'."""
from __future__ import annotations

import io
import posixpath
import re
import zipfile

from . import conti_foglio as conti
from . import foglio, foglio_nuovo
from .foglio import Errore, _apri, _attributi, _chiudi, _con, _elemento, _segno, _specie, lettera

RESTA = ("voci", "nomi", "tutto")
_MESI = (("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"), ("gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"),
         ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"))
_ANNO = re.compile(r"(?:19|20)\d\d")
_PAROLA = re.compile(r"\d+|[^\W\d_]+")
_LEGAME = re.compile(r"""\s[\w.-]+:id=(?:"[^"]*"|'[^']*')""")
# quello che sta accanto alle caselle e che una copia non si porta dietro: ha i suoi pezzi, che valgono per una pagina sola
_NON_COPIATI = {"drawing": "i grafici e le immagini", "legacyDrawing": "i commenti", "legacyDrawingHF": "", "picture": "l'immagine di sfondo", "oleObjects": "gli oggetti di altri programmi", "controls": "i pulsanti", "webPublishItems": "", "customSheetViews": ""}

_SUO_NUMERO = re.compile(r"""\sxr\d*:uid=(?:"[^"]*"|'[^']*')""")   # il numero unico che Excel da' a ogni pagina e a ogni tabella: la copia non puo' avere lo stesso


def _come(nuovo: str, vecchio: str) -> str:
    return nuovo.upper() if vecchio.isupper() else nuovo.capitalize() if vecchio[:1].isupper() else nuovo.lower()


def dopo(nome: str) -> str:
    """La pagina che viene dopo: «2026» → «2027», «Gennaio» → «Febbraio», «Dicembre 2026» → «Gennaio 2027», «Settimana 9» → «Settimana 10». "" = non si sa."""
    pezzi = list(_PAROLA.finditer(nome))
    mesi = [(m, fila) for m in pezzi for fila in _MESI if m[0].lower() in fila]
    if len(mesi) == 1:
        m, fila = mesi[0]
        i = fila.index(m[0].lower())
        cambi = {m.start(): _come(fila[(i + 1) % 12], m[0])} | ({a.start(): str(int(a[0]) + 1).zfill(len(a[0])) for a in pezzi if a[0].isdigit()} if i == 11 else {})   # dopo dicembre cambia anche l'anno
        return _PAROLA.sub(lambda x: cambi.get(x.start(), x[0]), nome)
    numeri = [m for m in pezzi if m[0].isdigit()]
    if mesi or not numeri:
        return ""
    m = next((x for x in numeri if _ANNO.fullmatch(x[0])), numeri[-1]) if len(numeri) < 3 else numeri[-1]
    return nome[:m.start()] + str(int(m[0]) + 1).zfill(len(m[0])) + nome[m.end():]


def _parole_nuove(da: str, a: str) -> dict[str, str]:
    """Le parole che cambiano da un nome all'altro: «Conti 2026» → «Conti 2027» = {2026: 2027}. Solo anni e mesi, e quando i due nomi si somigliano."""
    vecchie, nuove = _PAROLA.findall(da), _PAROLA.findall(a)
    if len(vecchie) != len(nuove):
        return {}
    diverse = {v.lower(): n for v, n in zip(vecchie, nuove) if v.lower() != n.lower()}
    fila = lambda t: next((i for i, f in enumerate(_MESI) if t.lower() in f), -1)  # noqa: E731
    return diverse if all(_ANNO.fullmatch(v) and _ANNO.fullmatch(n) or fila(v) == fila(n) >= 0 for v, n in diverse.items()) else {}


def _detto_con(testo: str, parole: dict[str, str]) -> str:
    return _PAROLA.sub(lambda m: _come(n, m[0]) if (n := parole.get(m[0].lower())) else m[0], testo) if parole else testo


def _progressivi(f, c: int, righe: list[int]) -> bool:
    vv = [f.valore(r, c) for r in righe if f.piena(f.celle.get(r, {}).get(c, foglio._VUOTA))]
    return len(vv) > 1 and all(type(v) is int for v in vv) and all(b - a == 1 for a, b in zip(vv, vv[1:]))


def _le_voci(t) -> set[int]:
    """Le colonne coi nomi delle righe: i testi prima del primo numero. «N. | Voce | Gennaio…»: le prime due. «Data | Che cosa | Importo»: nessuna, e' un registro."""
    f, righe, fuori = t.foglio, [r for r in t.dati if r <= t.ultima], set()
    che = {}
    for c in range(t.c1, t.c2 + 1):
        tipi = [s for r in righe if (s := _specie(f, f.celle.get(r, {}).get(c, foglio._VUOTA))) and f.celle[r][c][3] is None]
        che[c] = max(sorted(set(tipi)), key=tipi.count) if tipi else ""
    for c in range(t.c1, t.c2 + 1):
        if che[c] == "testo" or c < t.c2 and che[c] == "numero" and che[c + 1] == "testo" and not fuori and _progressivi(f, c, righe):
            fuori.add(c)
        else:
            break
    return {t.c1} if len(fuori) == t.c2 - t.c1 + 1 else fuori   # «Giorno | Mattina | Pomeriggio», tutti nomi: la voce e' la prima


def _da_vuotare(f, resta: str, anche: list) -> dict[tuple[int, int], str]:
    """{(riga, colonna): il nome della colonna} delle caselle che si lasciano vuote. Le formule restano sempre."""
    via = {}
    for t in f.tabelle if resta != "tutto" else ():
        voci = _le_voci(t) if resta == "voci" else set()
        for r in (*t.dati, *t.totali):
            for c, k in f.celle.get(r, {}).items():
                if t.c1 <= c <= t.c2 and c not in voci and k[3] is None and f.piena(k) and not (_specie(f, k) == "testo" and (r in t.totali or resta == "voci" and not voci and c == t.c1)):
                    via[r, c] = t.nomi.get(c) or lettera(c)
    for q in anche:
        for r in range(min(q.r1, q.r2), min(max(q.r1, q.r2), max(f.celle, default=0)) + 1):
            for c, k in f.celle.get(r, {}).items():
                if min(q.c1, q.c2) <= c <= max(q.c1, q.c2) and k[3] is None and f.piena(k):
                    via.setdefault((r, c), lettera(c))
    return via


def _accanto(f, r: int, c: int) -> str:
    """Il nome scritto a sinistra di una casella."""
    return next((t for k in range(c - 1, max(0, c - 4), -1) if (t := " ".join(f.si_legge(r, k).split()))), "")[:60]


class _Copia:
    def __init__(self, libro, f, nome: str, resta: str, anche: list):
        self.libro, self.f, self.nome, self.rimasti, self.cambiate, self.testi = libro, f, nome, [], [], []
        f.celle   # noqa: B018 - lo legge
        self.p, self.via = f.forme.p, _da_vuotare(f, resta, anche)
        self.fogli = {f.chiave: nome}
        prima = next((g for g in libro.fogli if g is not f and dopo(g.nome).lower() == f.chiave), None)
        if prima and dopo(f.nome).lower() == nome.lower():   # 2025 → 2026 → 2027: «l'anno prima» adesso e' il 2026
            self.fogli[prima.chiave] = f.nome
        self.prima, self.parole = prima.nome if prima and len(self.fogli) > 1 else "", _parole_nuove(f.nome, nome)
        self.oggetti = {o.nome: self._un_nome(o.nome, i) for i, o in enumerate(f.oggetti)}

    def _un_nome(self, nome: str, i: int) -> str:
        presi = {n.nome.lower() for n in self.libro.dei_nomi} | {o.nome.lower() for g in self.libro.fogli for o in g.oggetti}
        base = re.sub(r"[^\w.]", "_", f"{nome}_{self.nome}")[:200]
        return next(n for k in range(1, 10_000) if (n := base if k == 1 else f"{base}_{k}").lower() not in presi)

    def formula(self, t: str) -> str:
        def cambia(q: conti.Rif) -> bool:
            if not q.dove or not (suo := self.fogli.get(q.foglio(""))):
                return False
            q.dove = conti.fra_apici(suo) + "!"
            return True
        try:
            nuova = conti.con_riferimenti(t, cambia)
        except conti.NonSo as exc:
            raise Errore(f"c'e' una formula lunghissima: {foglio._A_MANO}") from exc
        for v, n in self.oggetti.items():
            nuova = re.sub(rf"(?<![\w.\\]){re.escape(v)}(?![\w.(!])", lambda _m, n=n: n, nuova) if v.lower() in nuova.lower() else nuova
        return nuova

    def casella(self, m: re.Match) -> str:
        attr, dentro, p = m[1], m[2] or "", self.p
        posto = re.fullmatch(r"([A-Z]{1,3})(\d{1,7})", _attributi(attr).get("r", ""))
        if not posto:
            raise Errore(f"le caselle sono scritte in un modo che non conosco: {foglio._A_MANO}")
        c, r = conti.numero(posto[1]), int(posto[2])
        if q := self.f.forme.formula.search(dentro):
            era = _apri(q[2] or "")
            nuova = self.formula(era)
            if nuova != era:
                self.cambiate.append(f"{posto[0]} (={nuova[:60]})")
            return f"<{p}c{_con(attr, t=None)}><{p}f{q[1]}>{_chiudi(nuova)}</{p}f></{p}c>"
        if (r, c) in self.via:
            return f"<{p}c{_con(attr, t=None)}/>"
        k = self.f.celle.get(r, {}).get(c)
        if k and self.f.piena(k):
            if _specie(self.f, k) == "testo":
                era = self.f.valore(r, c)
                nuovo = _detto_con(era, self.parole)
                if nuovo != era and not any(r == t.testa and t.oggetto and t.c1 <= c <= t.c2 for t in self.f.tabelle):   # i nomi di una tabella di Excel stanno scritti anche altrove
                    self.testi.append((era[:80], nuovo[:80]))
                    return f'<{p}c{_con(attr, t="inlineStr")}><{p}is>{foglio._segno_testo(p, nuovo)}</{p}is></{p}c>'
            else:
                self.rimasti.append((r, c))
        return m[0]

    def righe(self) -> str:
        fuori, forme = [], self.f.forme
        for n in sorted(self.f.righe):
            spazio, attr, dentro = self.f.righe[n]
            fuori.append(f"{spazio}<{self.p}row{attr}/>" if dentro is None else f"{spazio}<{self.p}row{attr}>{forme.intera.sub(self.casella, dentro)}</{self.p}row>")
        return "".join(fuori)

    def coda(self, x: str, tabelle: dict[str, str]) -> tuple[str, list[str]]:
        """Quello che sta sotto alle righe: le regole dei colori, le tendine, la stampa. Via quello che ha un pezzo suo."""
        senza = []
        x = re.sub(r"<mc:AlternateContent\b.*?</mc:AlternateContent\s*>", lambda m: "" if re.search(r"<(?:[\w.-]+:)?(?:control|oleObject|legacyDrawing)", m[0]) else m[0], x, flags=re.S)
        for nome, detto in _NON_COPIATI.items():
            nuova = _elemento(nome).sub("", x)
            if nuova != x and detto:
                senza.append(detto)
            x = nuova
        x = _elemento("ext").sub(lambda m: "" if re.search(r"\br:(?:id|embed)=", m[0]) else m[0], x)   # i filtri a pulsanti
        x = _segno("hyperlink").sub(lambda m: "" if foglio._suo({k: v for k, v in _attributi(m[2]).items() if ":" in k}, "id") and m[3] else m[0], x)
        x = re.sub(r"<((?:[\w.-]+:)?)hyperlinks>\s*</\1hyperlinks\s*>", "", x)
        x = _segno("pageSetup").sub(lambda m: f"<{m[1]}pageSetup{_LEGAME.sub('', m[2])}{m[3]}>", x)
        x = _segno("tablePart").sub(lambda m: re.sub(r'(:id=")([^"]*)(")', lambda q: q[1] + tabelle[q[2]] + q[3], m[0]), x) if tabelle else _elemento("tableParts").sub("", x)
        return re.sub(r"(<((?:[\w.-]+:)?(?:formula[12]?|f))(?:\s[^<>]*)?>)([^<]+)(</\2\s*>)", lambda m: m[1] + _chiudi(self.formula(_apri(m[3]))) + m[4], x), senza


def _testa(x: str) -> str:
    """Non e' la pagina aperta adesso, e il nome che ha nelle macro e' di quell'altra."""
    x = _SUO_NUMERO.sub("", x)
    x = _segno("sheetView").sub(lambda m: f"<{m[1]}sheetView{_con(m[2], tabSelected=None)}{m[3]}>", x)
    return _segno("sheetPr").sub(lambda m: f"<{m[1]}sheetPr{_con(m[2], codeName=None)}{m[3]}>", x)


def _le_tabelle(libro, c: _Copia, pezzo: str) -> tuple[dict[str, str], dict[str, str]]:
    """Una tabella di Excel e' di una pagina sola: se ne fa un'altra, col suo nome. ({legame di prima: legame nuovo}, i pezzi da aggiungere)."""
    sue = {i: p for i, (t, p) in libro.legami(c.f.pezzo).items() if t == "table" and p}
    if not sue:
        return {}, {}
    if any(o.di_fuori for o in c.f.oggetti):
        raise Errore(f"in «{c.f.nome}» c'e' una tabella che prende i dati da fuori: {foglio._A_MANO}")
    tutte = [n for n in libro.nomi.values() if re.search(r"(?i)/tables/[^/]+\.xml$", n)]
    primo = 1 + max(int(i) for n in tutte if (i := (foglio._primo(libro.testo(n), "table") or {}).get("id", "0")).isdigit())
    li, tipi = next(iter(sue.values())).rpartition("/")[0], libro.vero("[Content_Types].xml")
    legami, nuovi, n = {}, {}, 0
    for k, (i, p) in enumerate(sue.items()):
        n = next(x for x in range(n + 1, 100_000) if f"{li}/table{x}.xml".lower() not in libro.nomi)
        nuovo, x = f"{li}/table{n}.xml", _SUO_NUMERO.sub("", libro.testo(p))
        m = _segno("table").search(x)
        suo = c.oggetti[_attributi(m[2]).get("displayName") or _attributi(m[2]).get("name", "")]
        x = f"{x[:m.start()]}<{m[1]}table{_con(m[2], id=primo + k, name=suo, displayName=suo)}{m[3]}>{x[m.end():]}"
        nuovi[nuovo] = re.sub(r"(<((?:[\w.-]+:)?(?:calculatedColumnFormula|totalsRowFormula))(?:\s[^<>]*)?>)([^<]+)(</\2\s*>)", lambda q: q[1] + _chiudi(c.formula(_apri(q[3]))) + q[4], x)
        legami[i] = f"rId{k + 1}"
        z = libro.testo(tipi)
        tipo = next((a["ContentType"] for q in _segno("Override").finditer(z) if libro.vero((a := _attributi(q[2])).get("PartName", "")) == p), "application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml")
        libro.metti(tipi, foglio_nuovo._prima_della_fine(z, "Types", f"<{_segno('Types').search(z)[1]}Override{_con('', PartName='/' + nuovo, ContentType=tipo)}/>"))
    cartella, _s, nome = pezzo.rpartition("/")
    dentro = "".join(f'<Relationship Id="{legami[i]}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/table" Target="{posixpath.relpath(n, cartella)}"/>' for i, n in zip(sue, nuovi))
    nuovi[f"{cartella}/_rels/{nome}.rels"] = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{dentro}</Relationships>'
    return legami, nuovi


def _i_nomi(libro, c: _Copia, quale: int) -> None:
    """Le righe che si ripetono in stampa, e la zona da stampare, sono nomi che valgono per una pagina sola."""
    x = libro.testo(libro.pezzo)
    suoi = [m for m in _elemento("definedName").finditer(x) if (a := _attributi(m[2])).get("localSheetId") == str(c.f.indice) and a.get("name", "").startswith("_xlnm.")]
    if suoi:
        libro.metti(libro.pezzo, foglio_nuovo._prima_della_fine(x, "definedNames", "".join(f"<{m[1]}definedName{_con(m[2], localSheetId=quale)}>{_chiudi(c.formula(_apri(m[3] or '')))}</{m[1]}definedName>" for m in suoi)))


def _quale(libro, detto: str):
    f = libro.per_nome.get(detto.strip().lower()) or next((f for f in libro.fogli if " ".join(_PAROLA.findall(f.nome.lower())) == " ".join(_PAROLA.findall(detto.lower()))), None)
    if not f:
        raise Errore(f"il foglio «{detto[:60]}» non c'e'. Ci sono: {', '.join(f'«{g.nome}»' for g in libro.fogli[:30])}")
    return f


def _le_date(f, via: dict) -> list[str]:
    """Le date scritte a mano che restano nella copia: sono ancora quelle di prima, e va detto."""
    return [f"{lettera(c)}{r} ({f.si_legge(r, c)})" for r in sorted(f.celle) for c, k in sorted(f.celle[r].items()) if k[3] is None and (r, c) not in via and f.piena(k) and _specie(f, k) == "data"]


def fai(dati: bytes, libro, a: dict, suo: str) -> tuple[bytes, dict]:
    """La pagina «suo», uguale a «uguale_a», in fondo alle altre. «libro» e' gia' aperto e controllato da foglio_nuovo."""
    resta = str(a.get("resta") or "voci").strip().lower()
    if resta not in RESTA:
        raise Errore(f"«resta» dev'essere uno di questi: {', '.join(RESTA)}")
    f = _quale(libro, str(a["uguale_a"])[:200])
    if libro.zip.getinfo(f.pezzo).file_size > foglio_nuovo._DA_GUARDARE * 3:
        raise Errore(f"il foglio «{f.nome}» e' troppo grande per copiarlo da qui: {foglio._A_MANO}")
    anche = [q for x in (a["vuote"] if isinstance(a.get("vuote"), list) else [a.get("vuote")]) if x for q in conti.riferimenti(str(x)[:400])]
    c = _Copia(libro, f, suo, resta, anche)
    if resta != "tutto" and not c.via:
        raise Errore(f"in «{f.nome}» non c'e' niente che so riconoscere come casella da svuotare: dimmi quali con «vuote» (per esempio [\"B5:M16\"]), o «resta»: «tutto» per una copia intera")
    if resta == "tutto":
        c.parole = {}
    righe, date, quanti = c.righe(), _le_date(f, c.via), len(list(_segno("sheet").finditer(libro.testo(libro.pezzo))))
    pezzo, _spazio = foglio_nuovo.un_posto(libro, suo)
    legami, nuovi = _le_tabelle(libro, c, pezzo)
    _i_nomi(libro, c, quanti)
    coda, senza = c.coda(f.coda_era, legami)
    testo = (_testa(f.testa_era) + righe + coda).encode()
    fuori = io.BytesIO(libro.richiuso())
    with zipfile.ZipFile(fuori, "a", zipfile.ZIP_DEFLATED) as z:
        for n, x in ((pezzo, testo), *((n, x.encode()) for n, x in nuovi.items())):
            z.writestr(n, x)
    foglio_nuovo._riguardato(libro, fuori.getvalue(), suo, pezzo, list(nuovi))
    pronto = foglio.riempi_conti(fuori.getvalue())
    _riletta(pronto, f, suo, c)
    fuori_tabella = [f"{lettera(x)}{r}" + (f" «{n}»" if (n := _accanto(f, r, x)) else "") + f": {f.si_legge(r, x)}" for r, x in c.rimasti if not any(t.c1 <= x <= t.c2 and (t.testa or t.prima) <= r <= max(t.cima, t.fine, *t.totali, 0) for t in f.tabelle)]
    colonne = list(dict.fromkeys(c.via[k] for k in sorted(c.via, key=lambda k: (k[1], k[0]))))
    return pronto, {"foglio": suo, "uguale_a": f.nome, "resta": resta, "svuotate": len(c.via), "colonne": colonne[:30], "testi": c.testi[:6], "prima_di": c.prima, "cambiate": c.cambiate[:8], "senza": senza, "rimasti": fuori_tabella[:12] if resta != "tutto" else [],
                    "date": date[:6] if resta != "tutto" else [], "quante_date": len(date) if resta != "tutto" else 0, "nuovo": True, "righe": [], "prima": [], "dopo": [], "nomi": []}


def _riletta(dati: bytes, f, suo: str, c: _Copia) -> None:
    """Riaperta da zero: le stesse formule negli stessi posti, vuote quelle da riempire, e nelle altre quello che c'era."""
    g = foglio._Libro(dati).per_nome.get(suo.lower())
    if not g or {(r, x) for r, cc in g.celle.items() for x, k in cc.items() if k[3] is not None} != {(r, x) for r, cc in f.celle.items() for x, k in cc.items() if k[3] is not None}:
        raise Errore(foglio._NON_TORNA.format("le formule della pagina nuova"))
    for r, cc in f.celle.items():
        for x, k in cc.items():
            if k[3] is None and ((r, x) in c.via and g.piena(g.celle.get(r, {}).get(x, foglio._VUOTA)) or (r, x) not in c.via and f.piena(k) and f.si_legge(r, x) != g.si_legge(r, x) and _detto_con(str(f.valore(r, x)), c.parole) != str(g.valore(r, x))):
                raise Errore(foglio._NON_TORNA.format("le caselle della pagina nuova"))


def racconto(r: dict, dove: str, farei: bool) -> str:
    """Che cosa c'e' nella pagina nuova, e che cosa resta da guardare."""
    come = {"voci": "con le stesse voci, le stesse colonne, gli stessi colori e le formule, e le caselle da riempire vuote", "nomi": "con le stesse colonne, gli stessi colori e le formule, senza le righe scritte", "tutto": "una copia intera"}[r["resta"]]
    fuori = [f"{dove}, in fondo agli altri: «{r['foglio']}», uguale a «{r['uguale_a']}», {come}" if farei else f"Aggiunto il foglio «{r['foglio']}» in {dove}, in fondo agli altri, uguale a «{r['uguale_a']}»: {come}. Riletto"]
    if r["svuotate"]:
        fuori.append(f"Svuotate {'una casella' if r['svuotate'] == 1 else str(r['svuotate']) + ' caselle'}, in queste colonne: {', '.join(r['colonne'])}")
    if r["testi"]:
        fuori.append("Aggiornate le scritte: " + "; ".join(f"«{v}» → «{n}»" for v, n in r["testi"]))
    if r["prima_di"]:
        fuori.append(f"Le formule che in «{r['uguale_a']}» guardavano «{r['prima_di']}» adesso guardano «{r['uguale_a']}»: {', '.join(r['cambiate'])}")
    if r["rimasti"]:
        fuori.append("Questi numeri, fuori dalla tabella, sono rimasti quelli di prima (se per la pagina nuova non vanno, cambiali): " + "; ".join(r["rimasti"]))
    if r["date"]:
        fuori.append(f"Le date scritte a mano sono ancora quelle di «{r['uguale_a']}»: {', '.join(r['date'])}" + (f" e altre {r['quante_date'] - len(r['date'])}" if r["quante_date"] > len(r["date"]) else ""))
    if r["senza"]:
        fuori.append(f"Non copiati: {', '.join(r['senza'])}")
    return ".\n".join(fuori) + "."
