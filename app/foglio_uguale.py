"""«Mi ci aggiungi la pagina 2027 uguale a quella del 2026, coi conti che si fanno da soli ma con le caselle vuote?» (1/1/2027).

Provando Jack con un'AI vera: trenta domande, sei volte a guardare il foglio, e la pagina non c'era; l'AI provava a riscriverla riga per riga. A gennaio la rifanno tutti. Qui si copia la pagina com'e', colori, larghezze e
formule comprese, e si svuotano le caselle da riempire.
- resta: «voci» (i nomi delle colonne, quelli delle righe e le formule), «nomi» (solo le colonne e le formule: un registro da ricominciare), «tutto» (una copia);
- le formule che guardavano la pagina di prima («='2025'!M19» nel 2026) adesso guardano quella da cui si copia; quelle che guardavano se stessa, la nuova;
- «Conti di casa 2026», in cima, diventa «Conti di casa 2027»; «Lun | Mar | Mer» no, e nemmeno «Ricambio 2026/B»;
- i nomi dati alle caselle (Tetto, Aliquota) e le tabelle di Excel valgono per una pagina sola: la nuova ha i suoi;
- quello che non si copia (grafici, disegni, commenti) e quello che parla ancora di prima (una formula con dentro 2026, «Riporto 2025», l'intestazione di stampa) si dice;
- le altre pagine restano come sono, byte per byte.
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


# quante ce ne sono in un anno: dopo la 52 puo' venire la 53 o la 1, e non si sa
_UNITA = {**dict.fromkeys(("settimana", "sett", "week", "wk", "kw", "woche", "semaine", "semana"), 52), **dict.fromkeys(("trimestre", "trim", "quarter", "quartal", "q", "t"), 4), **dict.fromkeys(("semestre", "semester"), 2), "bimestre": 6, "quadrimestre": 3}
_TRATTINO = re.compile(r"\s?[-–/_]\s?")
_TUTTI_I_MESI = frozenset(m for fila in _MESI for m in fila)
_MESI_INTERI = _TUTTI_I_MESI - set(_MESI[1])


def _insieme(a: re.Match, b: re.Match, testo: str) -> bool:
    """«2026-2027», «2026/27»: due numeri che dicono un anno a cavallo."""
    return bool(_ANNO.fullmatch(a[0]) and _TRATTINO.fullmatch(testo[a.end():b.start()])) and b[0].isdecimal() and (len(b[0]) == 4 and int(b[0]) == int(a[0]) + 1 or len(b[0]) == 2 and int(b[0]) == (int(a[0]) + 1) % 100)


def gli_anni(nome: str) -> list[re.Match]:
    """Gli anni scritti in un nome: uno, o i due di «2026-2027»."""
    pezzi = list(_PAROLA.finditer(nome))
    for i, m in enumerate(pezzi):
        if _ANNO.fullmatch(m[0]):
            return [m, pezzi[i + 1]] if i + 1 < len(pezzi) and _insieme(m, pezzi[i + 1], nome) else [m]
    return []


def _piu_uno(m: re.Match) -> str:
    return str(int(m[0]) + 1)[-len(m[0]):].zfill(len(m[0])) if len(m[0]) == 2 else str(int(m[0]) + 1)


def dopo(nome: str) -> str:
    """La pagina che viene dopo: «2026» → «2027», «Gennaio» → «Febbraio», «Dicembre 2026» → «Gennaio 2027», «Settimana 9» → «Settimana 10», «2026-2027» → «2027-2028», «Trimestre 4 2026» → «Trimestre 1 2027». "" = non si sa."""
    if len(nome) > 200:
        return ""
    pezzi, anni = list(_PAROLA.finditer(nome)), gli_anni(nome)
    mesi = [(m, fila) for m in pezzi for fila in _MESI if m[0].lower() in fila]
    altri = [m for m in pezzi if m[0].isdecimal() and m.start() not in {a.start() for a in anni}]
    cambi: dict[int, str] = {}
    if len(mesi) == 1:
        m, fila = mesi[0]
        i = fila.index(m[0].lower())
        if len(anni) == 2 and i == 7:   # dopo «Agosto 2026-2027» comincia un altro anno di scuola, o no
            return ""
        cambi[m.start()] = _come(fila[(i + 1) % 12], m[0])
        if len(altri) == 1 and not anni and len(altri[0][0]) == 2 and altri[0].start() > m.start():   # «Ott-26»
            anni, altri = altri, []
        if len(altri) == 1 and int(altri[0][0]) == i + 1 and altri[0].start() < m.start():   # «01 Gennaio», «02 Febbraio»
            cambi[altri[0].start()] = str((i + 1) % 12 + 1).zfill(len(altri[0][0]))
        elif altri:
            return ""
        if i == 11 and len(anni) == 1:   # dopo dicembre cambia anche l'anno
            cambi[anni[0].start()] = _piu_uno(anni[0])
    elif mesi:
        return ""
    elif unita := [i for i, m in enumerate(pezzi) if m[0].lower() in _UNITA]:
        vicini = [pezzi[k] for k in (unita[0] + 1, unita[0] - 1) if 0 <= k < len(pezzi) and any(pezzi[k] is m for m in altri)]
        if len(unita) > 1 or len(altri) != 1 or not vicini:
            return ""
        quante, n = _UNITA[pezzi[unita[0]][0].lower()], int(altri[0][0]) + 1
        if n > quante:
            if quante == 52 or len(anni) != 1:
                return ""
            n, cambi[anni[0].start()] = 1, _piu_uno(anni[0])
        cambi[altri[0].start()] = str(n).zfill(len(altri[0][0]))
    elif len(anni) == 1 and altri:   # «2026-03», «03-2026»: il mese in cifre. «Reparto 3 2026» non si sa
        mese = altri[0]
        if len(pezzi) != 2 or len(mese[0]) != 2 or not 1 <= int(mese[0]) <= 12:
            return ""
        cambi[mese.start()] = str(int(mese[0]) % 12 + 1).zfill(2)
        if mese[0] == "12":
            cambi[anni[0].start()] = _piu_uno(anni[0])
    elif anni:
        cambi = {m.start(): _piu_uno(m) for m in anni}
    elif len(altri) == 1:
        cambi[altri[0].start()] = str(int(altri[0][0]) + 1).zfill(len(altri[0][0]))
    else:
        return ""
    return _PAROLA.sub(lambda q: cambi.get(q.start(), q[0]), nome)


def _parole_nuove(da: str, a: str) -> dict[str, str]:
    """Le parole che cambiano da un nome all'altro: «Conti 2026» → «Conti 2027» = {2026: 2027}. Solo anni e mesi, e quando i due nomi si somigliano."""
    vecchie, nuove = _PAROLA.findall(da), _PAROLA.findall(a)
    if len(vecchie) != len(nuove):
        return {}
    corti = {m.start() for m in gli_anni(da)[1:] if len(m[0]) == 2} if len(gli_anni(a)) == 2 else set()   # il «27» di «2026-27» va col suo anno
    fuori, fila = {}, lambda t: next((i for i, f in enumerate(_MESI) if t.lower() in f), -1)  # noqa: E731
    for m, n in zip(_PAROLA.finditer(da), nuove):
        v = m[0].lower()
        if v == n.lower() or m.start() in corti:
            continue
        if _ANNO.fullmatch(v) and _ANNO.fullmatch(n):
            fuori[v] = n
        elif (q := fila(v)) >= 0 and q == fila(n):
            i, k = _MESI[q].index(v), _MESI[q].index(n.lower())
            fuori |= {f[i]: f[k] for f in (_MESI[:2] if q < 2 else _MESI[2:])}   # la pagina «Mar 2026» puo' avere in cima «Turni di marzo»
        else:
            return {}
    return fuori


def rinominato(nome: str, parole: dict[str, str]) -> str:
    """Il nome di una pagina, con quelle parole cambiate."""
    return _PAROLA.sub(lambda m: _come(n, m[0]) if (n := parole.get(m[0].lower())) else m[0], nome) if parole else nome


def _detto_con(testo: str, parole: dict[str, str]) -> str:
    """Una scritta, con l'anno e il mese nuovi. «2026/27» diventa «2027/28»; «Mutuo 2020-2026», «Ricambio 2026/B» e «Mar» da solo (e' martedi'?) restano."""
    if not parole:
        return testo
    pezzi, cambi = list(_PAROLA.finditer(testo)), {}
    for i, m in enumerate(pezzi):
        v, poi = m[0].lower(), pezzi[i + 1] if i + 1 < len(pezzi) else None
        if m.start() in cambi or v not in parole and not (poi and poi[0] in parole and _insieme(m, poi, testo)):
            continue
        attaccato = poi and _TRATTINO.fullmatch(testo[m.end():poi.start()])
        if _ANNO.fullmatch(v):
            prima = pezzi[i - 1] if i else None
            if poi and i + 2 < len(pezzi) and _insieme(m, poi, testo) and _insieme(poi, pezzi[i + 2], testo):   # «2026-2027-2028»: un elenco
                cambi |= {q.start(): q[0] for q in pezzi[i:i + 3]}
            elif poi and _insieme(m, poi, testo):
                quanto = int(parole[v]) - int(v) if v in parole else int(parole[poi[0]]) - int(poi[0])
                cambi[m.start()], cambi[poi.start()] = str(int(v) + quanto), str(int(v) + quanto + 1)[-len(poi[0]):]
            elif prima and _ANNO.fullmatch(prima[0]) and _TRATTINO.fullmatch(testo[prima.end():m.start()]) or attaccato and poi[0].lower() not in _TUTTI_I_MESI and testo[m.end()] != " ":
                continue
            else:
                cambi[m.start()] = parole[v]
        elif v in _MESI_INTERI:
            if v not in ("may", "march") or m[0][0].isupper():
                cambi[m.start()] = _come(parole[v], m[0])
        elif poi and _ANNO.fullmatch(poi[0]) and poi.start() - m.end() <= 2 or poi and len(poi[0]) == 2 and poi[0].isdecimal() and testo[m.end():poi.start()] in ("-", "/", "'", " '") or i and _ANNO.fullmatch(pezzi[i - 1][0]) and m.start() - pezzi[i - 1].end() <= 2:   # «mar 2026», «Mar-26»; «mar 19» e' martedi' 19
            cambi[m.start()] = _come(parole[v], m[0])
    return _PAROLA.sub(lambda q: cambi.get(q.start(), q[0]), testo) if cambi else testo


def _progressivi(f, c: int, righe: list[int]) -> bool:
    vv = [f.valore(r, c) for r in righe if f.piena(f.celle.get(r, {}).get(c, foglio._VUOTA))]
    return len(vv) > 1 and all(type(v) is int for v in vv) and all(b - a == 1 for a, b in zip(vv, vv[1:]))


_COL_GIORNO = re.compile(r"(?:n\W{0,2})?(?:giorn[oi]|gg|dat[ae]|day|date|tag|datum|jour|dia|fecha|settiman[ae]|mes[ei])\W{0,2}")
_ORARIO = re.compile(r"\d{1,2}[:.]\d{2}(?:\s?[-–/]\s?\d{1,2}[:.]\d{2})?")


def _e_un_periodo(v) -> bool:
    """«Lunedì», «mar 19», «Gennaio»."""
    t = foglio.cambia_parole._liscio(v).strip(" .") if type(v) is str else ""
    return bool(t) and (len(t) > 2 and t in foglio._CHE_GIORNO or t in _TUTTI_I_MESI or foglio._giorno_di(v) is not None)


def _le_voci(t) -> set[int]:
    """Le colonne coi nomi delle righe: i testi prima del primo numero. «N. | Voce | Gennaio…»: le prime due. «Giorno | Mattina | Pomeriggio | Ore»: la prima, coi giorni. «Data | Che cosa | Importo»: nessuna, e' un registro."""
    f, righe, fuori, che = t.foglio, [r for r in t.dati if r <= t.ultima][:400], set(), {}   # le prime bastano per capire che cosa c'e' in una colonna
    for c in range(t.c1, t.c2 + 1):
        tipi = [s for r in righe if (s := _specie(f, f.celle.get(r, {}).get(c, foglio._VUOTA))) and f.celle[r][c][3] is None]
        che[c] = max(sorted(set(tipi)), key=tipi.count) if tipi else ""
        if che[c] == "testo" and c > t.c1:   # «8:00», «600 €» scritti come testo: sono da riempire
            scritti = [str(v).strip() for r in righe if type(v := f.valore(r, c)) is str and v.strip()]
            if sum(bool(_ORARIO.fullmatch(v) or foglio._numero_detto(v)) for v in scritti) * 2 > len(scritti):
                che[c] = "numero"
    prime = [v for r in righe if (v := f.valore(r, t.c1)) is not None]
    conta = che[t.c1] == "numero" and len(prime) > 2 and _progressivi(f, t.c1, righe)
    if conta and (che.get(t.c1 + 1) != "testo" or _COL_GIORNO.fullmatch(foglio.cambia_parole._liscio(t.nomi.get(t.c1) or "").strip()) or prime[0] == 1 and 28 <= prime[-1] <= 31) or che[t.c1] == "testo" and sum(map(_e_un_periodo, prime)) * 2 > len(prime):
        return {t.c1}   # i giorni, da 1 a 31: il resto si riempie
    for c in range(t.c1, t.c2 + 1):
        if che[c] == "testo" or c < t.c2 and che[c] == "numero" and che[c + 1] == "testo" and not fuori and _progressivi(f, c, righe):
            fuori.add(c)
        else:
            break
    return {t.c1} if len(fuori) == t.c2 - t.c1 + 1 else fuori   # tutti nomi: la voce e' la prima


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


def _serie(nome: str) -> str:
    """«2025» e «2026», «Gennaio» e «Marzo», «Spese 2025» e «Spese 2026»: della stessa fila."""
    return _PAROLA.sub(lambda m: "#" if m[0].isdecimal() or m[0].lower() in _TUTTI_I_MESI else m[0].lower(), nome)


def _mesi_in_fila(f) -> set[tuple[str, int]]:
    """Le righe e le colonne dove i mesi stanno in elenco («Gennaio | Febbraio | Marzo»): li' un mese solo non si cambia."""
    visti: dict[tuple[str, int], set] = {}
    for r, cc in f.celle.items():
        for c, k in cc.items():
            if k[3] is None and _specie(f, k) == "testo" and len(v := str(f.valore(r, c))) <= 24:
                for p in _PAROLA.findall(v.lower()):
                    if p in _TUTTI_I_MESI:
                        for dove in (("r", r), ("c", c)):
                            visti.setdefault(dove, set()).add(next(i for fila in _MESI if p in fila for i in [fila.index(p)]))
    return {d for d, m in visti.items() if len(m) > 1}


def _anni_in_fila(f) -> tuple[set, set]:
    """«Anno 2025 | Anno 2026»: due colonne a confronto, che vanno avanti insieme (le caselle). «Saldo 2025», e sotto «Saldo 2026»: una storia, che resta com'e' (le caselle)."""
    gruppi: dict[tuple, dict[tuple, str]] = {}
    for r, cc in f.celle.items():
        for c, k in cc.items():
            if k[3] is None and _specie(f, k) == "testo" and len(v := str(f.valore(r, c))) <= 40 and len(a := gli_anni(v)) == 1:
                for dove in (("r", r), ("c", c)):
                    gruppi.setdefault((*dove, _ANNO.sub("#", v.lower()).strip()), {})[r, c] = a[0][0]
    tutti = {d: {k for (che, *_x), g in gruppi.items() if che == d and len(set(g.values())) == len(g) > 1 for k in g} for d in "rc"}
    return tutti["r"], tutti["c"] - tutti["r"]


class _Copia:
    def __init__(self, libro, f, nome: str, resta: str, anche: list):
        self.libro, self.f, self.nome, self.rimasti, self.cambiate, self.testi = libro, f, nome, [], [], []
        self.scritti, self.fermi, self.altre, self.etichette, self.vecchie, self.fatte = {}, [], [], [], [], {}   # le scritte cambiate, e quello che parla ancora di prima
        f.celle   # noqa: B018 - lo legge
        self.p, self.via = f.forme.p, _da_vuotare(f, resta, anche)
        self.fogli = {f.chiave: nome}
        prima = next((g for g in libro.fogli if g is not f and dopo(g.nome).lower() == f.chiave), None)
        if prima and dopo(f.nome).lower() == nome.lower():   # 2025 → 2026 → 2027: «l'anno prima» adesso e' il 2026
            self.fogli[prima.chiave] = f.nome
        self.prima, parole = prima.nome if prima and len(self.fogli) > 1 else "", _parole_nuove(f.nome, nome)
        self.parole, self.possibili = {} if resta == "tutto" else parole, parole
        self.in_fila = _mesi_in_fila(f) if any(p in _TUTTI_I_MESI for p in parole) else set()
        anni = {int(n) - int(v) for v, n in parole.items() if _ANNO.fullmatch(v)}
        self.insieme, self.storia = _anni_in_fila(f) if len(anni) == 1 else (set(), set())
        self.quanto = anni.pop() if len(anni) == 1 else 0
        self.vecchi = {p for p in parole if _ANNO.fullmatch(p) or p in _MESI_INTERI} | ({a[0] for a in gli_anni(self.prima) if len(a[0]) == 4} if parole else set())
        self.oggetti: dict[str, str] = {}
        for o in f.oggetti:
            self.oggetti[o.nome] = self._un_nome(o.nome)
        self._sue = {v.lower(): n for v, n in self.oggetti.items()}
        self.oggetti_minuscoli = set(self._sue)
        serie = [g.nome for g in libro.fogli if _serie(g.nome) == _serie(f.nome) and "#" in _serie(f.nome)]
        self._serie = {n.lower() for n in serie}
        self._da_guardare = re.compile("|".join(map(re.escape, ["!", *self._sue, *self.vecchi])), re.I)

    def _un_nome(self, nome: str) -> str:
        presi = {n.nome.lower() for n in self.libro.dei_nomi} | {o.nome.lower() for g in self.libro.fogli for o in g.oggetti} | {n.lower() for n in self.oggetti.values()}
        pagina = re.sub(r"[^\w.]", "_", self.nome)   # «Lavori» → «Lavori_2027»; «Spese», nella pagina «Spese 2027» → «Spese_2027»
        base = n if (n := rinominato(nome, self.possibili)) != nome else pagina if pagina.lower().startswith(nome.lower() + "_") else f"{nome}_{pagina}"[:200]
        return next(n for k in range(1, 10_000) if (n := base if k == 1 else f"{base}_{k}").lower() not in presi)

    def formula(self, t: str, posto: str = "", segna: bool = True) -> str:
        """La stessa formula, per la pagina nuova: si cambiano i nomi delle pagine e delle tabelle dove sono nomi, e non dentro alle virgolette o in «[una colonna]». Quello che parla ancora di prima si segna."""
        if t in self.fatte or not self._da_guardare.search(t):
            nuova, prima, fermi, altre = self.fatte.get(t) or (t, False, [], [])
        else:
            nuova, prima, fermi, altre = self.fatte[t] = self._tradotta(t)
        if segna and posto:
            if prima:
                self.cambiate.append(f"{posto} (={nuova[:60]})")
                self._accanto_a(posto)
            if fermi:
                self.fermi.append(f"{posto} (={nuova[:60]})")
            if altre:
                self.altre.append(f"{posto} («{'», «'.join(altre[:3])}»)")
        return nuova

    def _tradotta(self, t: str) -> tuple[str, bool, list, list]:
        prima, fermi, altre = False, [], []

        def uno(m: re.Match) -> str:
            nonlocal prima
            dove, resto = m["dove"] or "", m[0][len(m["dove"] or ""):]
            if dove:
                quale = conti.nome_del_foglio(dove)
                if suo := self.fogli.get(quale):
                    prima = prima or quale != self.f.chiave
                    dove = conti.fra_apici(suo) + "!"
                elif quale in self._serie and self.possibili or not quale and "[" not in dove and {p.strip("'").lower() for p in dove[:-1].split(":")} & self._serie:
                    altre.append(self.libro.per_nome[quale].nome if quale else dove[:-1].strip("'"))
            if m["tab"]:
                nome, quadra, dentro = resto.partition("[")
                resto = self._sue.get(nome.lower(), nome) + quadra + dentro
            elif m["nome"]:
                resto = self._sue.get(resto.lower(), resto)
            elif m["num"] and resto in self.vecchi or m["testo"] and self.vecchi & {p.lower() for p in _PAROLA.findall(resto)}:
                fermi.append(resto)
            return dove + resto
        try:
            nuova = conti._PEZZO.sub(uno, conti._non_infinita(t))
        except conti.NonSo as exc:
            raise Errore(f"c'e' una formula lunghissima: {foglio._A_MANO}") from exc
        return nuova, prima, fermi, list(dict.fromkeys(altre))

    def _accanto_a(self, posto: str) -> None:
        """«Riporto 2025», e li' accanto una formula che adesso prende dal 2026."""
        r, c = int(re.sub(r"\D", "", posto)), conti.numero(re.sub(r"\d", "", posto))
        for y, x in ((r, k) for k in range(c - 1, max(0, c - 4), -1)):
            if k := self.f.celle.get(y, {}).get(x):
                era = self.f.valore(y, x) if k[3] is None and _specie(self.f, k) == "testo" else ""
                if {p.lower() for p in _PAROLA.findall(era)} & {p.lower() for p in _PAROLA.findall(self.prima) if p.lower() not in _PAROLA.findall(self.f.nome.lower())}:
                    self.etichette.append(f"{lettera(x)}{y} («{' '.join(era.split())[:60]}»)")
                return

    def colonna(self, nome: str) -> str:
        """Come si chiama nella pagina nuova la colonna che in quella di prima si chiamava cosi'."""
        return next((" ".join(self.scritta(t.testa, k, n, self.parole).split()) for t in self.f.tabelle if t.testa and not t.oggetto for k, n in t.nomi.items() if n == nome), nome) if self.parole else nome

    def scritta(self, r: int, c: int, era: str, parole: dict) -> str:
        if (("r", r) in self.in_fila or ("c", c) in self.in_fila) and len(era) <= 24 and any(p in _TUTTI_I_MESI for p in _PAROLA.findall(era.lower())):
            return era   # «Gennaio | Febbraio | Marzo», in cima: sono tutti i mesi, non quello della pagina
        if (r, c) in self.storia:
            return era
        if (r, c) in self.insieme:
            a = gli_anni(era)[0]
            return era[:a.start()] + str(int(a[0]) + self.quanto) + era[a.end():]
        return _detto_con(era, parole)

    def casella(self, m: re.Match) -> str:
        attr, dentro, p = m[1], m[2] or "", self.p
        posto = re.fullmatch(r"([A-Z]{1,3})(\d{1,7})", _attributi(attr).get("r", ""))
        if not posto:
            raise Errore(f"le caselle sono scritte in un modo che non conosco: {foglio._A_MANO}")
        c, r = conti.numero(posto[1]), int(posto[2])
        if q := self.f.forme.formula.search(dentro):
            era = _apri(q[2] or "")
            nuova = self.formula(era, posto[0])
            return f"<{p}c{_con(attr, t=None)}><{p}f{q[1]}>{_chiudi(nuova)}</{p}f></{p}c>"
        if (r, c) in self.via:
            return f"<{p}c{_con(attr, t=None)}/>"
        k = self.f.celle.get(r, {}).get(c)
        if k and self.f.piena(k):
            if _specie(self.f, k) == "testo":
                era = self.f.valore(r, c)
                nuovo = self.scritta(r, c, era, self.possibili)
                if nuovo != era and (not self.parole or any(r == t.testa and t.oggetto and t.c1 <= c <= t.c2 for t in self.f.tabelle)):   # una copia, o i nomi di una tabella di Excel, che stanno scritti anche altrove
                    self.vecchie.append(f"{posto[0]} («{' '.join(era.split())[:60]}»)")
                elif nuovo != era:
                    self.testi.append((era[:80], nuovo[:80]))
                    self.scritti[r, c] = nuovo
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
        if any(t == "pivotTable" for t, _p in self.libro.legami(self.f.pezzo).values()):
            senza.append("la tabella pivot (i suoi numeri ci sono, ma fermi)")
        x = _elemento("ext").sub(lambda m: "" if re.search(r"\br:(?:id|embed)=", m[0]) else m[0], x)   # i filtri a pulsanti
        x = _segno("hyperlink").sub(lambda m: "" if foglio._suo({k: v for k, v in _attributi(m[2]).items() if ":" in k}, "id") and m[3] else m[0], x)
        x = re.sub(r"<((?:[\w.-]+:)?)hyperlinks>\s*</\1hyperlinks\s*>", "", x)
        x = _segno("pageSetup").sub(lambda m: f"<{m[1]}pageSetup{_LEGAME.sub('', m[2])}{m[3]}>", x)
        x = _segno("tablePart").sub(lambda m: re.sub(r'(:id=")([^"]*)(")', lambda q: q[1] + tabelle[q[2]] + q[3], m[0]), x) if tabelle else _elemento("tableParts").sub("", x)
        return re.sub(r"(<((?:[\w.-]+:)?(?:formula[12]?|f))(?:\s[^<>]*)?>)([^<]+)(</\2\s*>)", lambda m: m[1] + _chiudi(self.formula(_apri(m[3]), segna=False)) + m[4], x), senza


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
        nuovi[nuovo] = re.sub(r"(<((?:[\w.-]+:)?(?:calculatedColumnFormula|totalsRowFormula))(?:\s[^<>]*)?>)([^<]+)(</\2\s*>)", lambda q: q[1] + _chiudi(c.formula(_apri(q[3]), segna=False)) + q[4], x)
        legami[i] = f"rId{k + 1}"
        z = libro.testo(tipi)
        tipo = next((a["ContentType"] for q in _segno("Override").finditer(z) if libro.vero((a := _attributi(q[2])).get("PartName", "")) == p), "application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml")
        libro.metti(tipi, foglio_nuovo._prima_della_fine(z, "Types", f"<{_segno('Types').search(z)[1]}Override{_con('', PartName='/' + nuovo, ContentType=tipo)}/>"))
    cartella, _s, nome = pezzo.rpartition("/")
    dentro = "".join(f'<Relationship Id="{legami[i]}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/table" Target="{posixpath.relpath(n, cartella)}"/>' for i, n in zip(sue, nuovi))
    nuovi[f"{cartella}/_rels/{nome}.rels"] = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{dentro}</Relationships>'
    return legami, nuovi


def _i_nomi(libro, c: _Copia, quale: int) -> None:
    """I nomi dati alle caselle: quelli che valgono solo per quella pagina, e quelli di tutto il file che guardano lei («Tetto» = '2026'!$B$2). La pagina nuova ha i suoi, come quando la copia Excel."""
    x = libro.testo(libro.pezzo)
    tutti = [(m, _attributi(m[2])) for m in _elemento("definedName").finditer(x)]
    suoi = [(m, a) for m, a in tutti if a.get("localSheetId") == str(c.f.indice)]
    gia, lei = {a.get("name", "").lower() for _m, a in suoi}, set()
    di_tutti = [(m, a) for m, a in tutti if "localSheetId" not in a and a.get("name", "").lower() not in gia and not {"function", "vbProcedure", "xlm"} & set(a)]
    for _giro in range(5):   # «Doppio» = Tetto*2: guarda lei anche quello
        nuovi = {a["name"].lower() for m, a in di_tutti if a.get("name") and a["name"].lower() not in lei and _guarda(_apri(m[3] or ""), c, lei)}
        if not nuovi:
            break
        lei |= nuovi
    if da_fare := suoi + [(m, a) for m, a in di_tutti if a.get("name", "").lower() in lei]:
        libro.metti(libro.pezzo, foglio_nuovo._prima_della_fine(x, "definedNames", "".join(f"<{m[1]}definedName{_con(m[2], localSheetId=quale)}>{_chiudi(c.formula(_apri(m[3] or ''), segna=False))}</{m[1]}definedName>" for m, _a in da_fare)))


def _guarda(t: str, c: _Copia, nomi: set[str]) -> bool:
    """Questo nome guarda la pagina che si copia: una sua casella, una sua tabella, o un altro nome che la guarda."""
    return len(t) <= 16_384 and any(m["dove"] and conti.nome_del_foglio(m["dove"]) == c.f.chiave or (m["tab"] or m["nome"] or "").partition("[")[0].lower() in c.oggetti_minuscoli | nomi - {""} for m in conti._PEZZO.finditer(t) if not m["testo"])


def _mancano(t: str, libro) -> set[tuple[str, str]]:
    """Le pagine, le tabelle e le colonne che una formula nomina, e che nel file non ci sono."""
    fuori = set()
    for m in conti._PEZZO.finditer(t):
        if m["dove"] and (n := conti.nome_del_foglio(m["dove"])) and n not in libro.per_nome:
            fuori.add(("la pagina", n))
        if m["tab"]:
            nome, _q, dentro = m["tab"].partition("[")
            o = next((o for f in libro.fogli for o in f.oggetti if o.nome.lower() == nome.lower()), None) if nome else None
            if nome and not o:
                fuori.add(("la tabella", nome.lower()))
            elif o:
                dentro, sue = dentro[:-1].strip().lstrip("@").strip(), {" ".join(k.lower().split()) for k in o.colonne}
                dette = re.findall(r"\[((?:[^\[\]']|'.)*+)\]", dentro) if dentro.startswith("[") else [dentro]
                fuori |= {("la colonna", d) for q in dette if q and not q.startswith("#") and (d := " ".join(re.sub(r"'(.)", r"\1", q).lower().split())) not in sue}
    return fuori


def _quale(libro, detto: str):
    f = libro.per_nome.get(detto.strip().lower()) or next((f for f in libro.fogli if " ".join(_PAROLA.findall(f.nome.lower())) == " ".join(_PAROLA.findall(detto.lower()))), None)
    if not f:
        raise Errore(f"il foglio «{detto[:60]}» non c'e'. Ci sono: {', '.join(f'«{g.nome}»' for g in libro.fogli[:30])}")
    return f


def _le_date(f, via: dict) -> list[str]:
    """Le date scritte a mano che restano nella copia: sono ancora quelle di prima, e va detto."""
    return [f"{lettera(c)}{r} ({f.si_legge(r, c)})" for r in sorted(f.celle) for c, k in sorted(f.celle[r].items()) if k[3] is None and (r, c) not in via and f.piena(k) and _specie(f, k) == "data"]


def _gia_vuota(f) -> bool:
    """La pagina da cui si copia e' gia' da riempire: «aprile» da «marzo», fatto un attimo fa. Non c'e' niente da svuotare, ma sotto a un titolo c'e' una casella vuota."""
    return any(t.testa and t.dati and any(not f.piena(f.celle.get(r, {}).get(k, foglio._VUOTA)) for k, n in t.nomi.items() if n and k > t.c1 for r in t.dati) for t in f.tabelle)


def _in_breve(x: list[str]) -> list[str]:
    return x[:8] + ([f"e altre {len(x) - 8}"] if len(x) > 8 else [])


def _nascoste(c: _Copia) -> str:
    righe = [str(n) for n in sorted(c.f.righe) if "hidden" in c.f.righe[n][1] and foglio._vera(_attributi(c.f.righe[n][1]).get("hidden"))]
    colonne = [lettera(int(a["min"])) + (f"-{lettera(int(a['max']))}" if a["max"] != a["min"] else "") for m in _segno("col").finditer(c.f.testa_era) if foglio._vera((a := _attributi(m[2])).get("hidden")) and a.get("min", "").isdigit() and a.get("max", "").isdigit()]
    return " e ".join(x for x in (f"{'le righe' if len(righe) > 1 else 'la riga'} {', '.join(righe[:10])}{' e altre' if len(righe) > 10 else ''}" if righe else "", f"{'le colonne' if len(colonne) > 1 or '-' in ''.join(colonne) else 'la colonna'} {', '.join(colonne[:10])}" if colonne else "") if x)


def _avvisi(c: _Copia, resta: str) -> list[str]:
    """Quello che nella pagina nuova parla ancora di quella di prima: non si cambia da soli, e si dice."""
    f, vecchi, fuori = c.f, " o ".join(sorted(c.vecchi)), []
    if c.fermi:
        fuori.append(f"Queste formule hanno scritto dentro {vecchi}, e le ho lasciate com'erano (se nella pagina nuova deve cambiare, correggile): {', '.join(_in_breve(c.fermi))}")
    if c.altre:
        fuori.append(f"Queste formule guardano ancora le stesse altre pagine di prima: {', '.join(_in_breve(c.altre))}")
    if c.etichette:
        fuori.append(f"Accanto a formule che adesso guardano «{f.nome}» c'e' ancora scritto: {', '.join(_in_breve(list(dict.fromkeys(c.etichette))))}")
    anni = [(r, x) for r, x in c.rimasti if f.si_legge(r, x).strip() in c.vecchi]
    teste = {r for r, _x in anni if sum(rr == r and bool(_ANNO.fullmatch(f.si_legge(r, x).strip())) for rr, x in c.rimasti) > 1 or any(r == t.testa for t in f.tabelle)}
    if teste:
        fuori.append("In cima alle colonne gli anni scritti come numeri sono ancora quelli di prima: " + ", ".join(f"{lettera(x)}{r} ({f.si_legge(r, x).strip()})" for r, x in c.rimasti if r in teste and _ANNO.fullmatch(f.si_legge(r, x).strip())))
    if c.vecchie:
        fuori.append(f"Scritte rimaste com'erano: {', '.join(_in_breve(c.vecchie))}")
    stampa = [t for m in _elemento("headerFooter").finditer(f.coda_era) for q in re.finditer(r">([^<>]{1,2000})<", m[3] or "") if (t := " ".join(re.sub(r'&(?:"[^"]*"|\d+|K[0-9A-Fa-f]{6}|[A-Za-z])', " ", _apri(q[1])).split())) and c.vecchi & {p.lower() for p in _PAROLA.findall(t)}]
    if stampa:
        fuori.append("Quando si stampa, in cima o in fondo al foglio c'e' ancora scritto: " + ", ".join(f"«{t[:80]}»" for t in dict.fromkeys(stampa)))
    if nascoste := _nascoste(c):
        fuori.append(f"Nascosto anche nella pagina nuova, come in quella di prima: {nascoste}")
    tenute = [t.nomi.get(k) or lettera(k) for t in f.tabelle for k in sorted(_le_voci(t)) if any(f.piena(f.celle.get(r, {}).get(k, foglio._VUOTA)) for r in t.dati)] if resta == "voci" else []
    if len(tenute) > 1:
        fuori.append(f"Sono rimaste scritte le colonne {', '.join(tenute[:10])}")
    return fuori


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
    if resta != "tutto" and not c.via and not _gia_vuota(f):
        raise Errore(f"in «{f.nome}» non c'e' niente che so riconoscere come casella da svuotare: dimmi quali con «vuote» (per esempio [\"B5:M16\"]), o «resta»: «tutto» per una copia intera")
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
    colonne = list(dict.fromkeys(c.colonna(c.via[k]) for k in sorted(c.via, key=lambda k: (k[1], k[0]))))
    return pronto, {"foglio": suo, "uguale_a": f.nome, "resta": resta, "svuotate": len(c.via), "colonne": colonne[:30], "testi": c.testi[:6], "prima_di": c.prima if c.cambiate else "", "cambiate": _in_breve(c.cambiate), "avvisi": _avvisi(c, resta), "senza": senza, "rimasti": fuori_tabella[:12] if resta != "tutto" else [],
                    "date": date[:6] if resta != "tutto" else [], "quante_date": len(date) if resta != "tutto" else 0, "nuovo": True, "righe": [], "prima": [], "dopo": [], "nomi": []}


def _riletta(dati: bytes, f, suo: str, c: _Copia) -> None:
    """Riaperta da zero: le stesse formule negli stessi posti, vuote quelle da riempire, e nelle altre quello che c'era."""
    g = foglio._Libro(dati).per_nome.get(suo.lower())
    if not g or {(r, x) for r, cc in g.celle.items() for x, k in cc.items() if k[3] is not None} != {(r, x) for r, cc in f.celle.items() for x, k in cc.items() if k[3] is not None}:
        raise Errore(foglio._NON_TORNA.format("le formule della pagina nuova"))
    for r, cc in f.celle.items():
        for x, k in cc.items():
            if k[3] is None and ((r, x) in c.via and g.piena(g.celle.get(r, {}).get(x, foglio._VUOTA)) or (r, x) not in c.via and f.piena(k) and f.si_legge(r, x) != g.si_legge(r, x) and c.scritti.get((r, x)) != g.valore(r, x)):
                raise Errore(foglio._NON_TORNA.format("le caselle della pagina nuova"))
    for era, (nuova, *_altro) in c.fatte.items():   # le formule cambiate guardano qualcosa che c'e' davvero
        if nuova != era and (manca := _mancano(nuova, g.libro) - _mancano(era, f.libro)):
            raise Errore(f"nella pagina nuova una formula guarderebbe {' e '.join(f'{che} «{n}»' for che, n in sorted(manca)[:2])}, che nel file non c'e': non ho scritto niente. {foglio._A_MANO}")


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
    fuori += r.get("avvisi") or []
    if r["rimasti"]:
        fuori.append("Questi numeri, fuori dalla tabella, sono rimasti quelli di prima (se per la pagina nuova non vanno, cambiali): " + "; ".join(r["rimasti"]))
    if r["date"]:
        fuori.append(f"Le date scritte a mano sono ancora quelle di «{r['uguale_a']}»: {', '.join(r['date'])}" + (f" e altre {r['quante_date'] - len(r['date'])}" if r["quante_date"] > len(r["date"]) else ""))
    if r["senza"]:
        fuori.append(f"Non copiati: {', '.join(r['senza'])}")
    return ".\n".join(fuori) + "."
