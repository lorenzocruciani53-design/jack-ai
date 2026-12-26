"""Una riga intera non si scrive dentro a una casella sola (26/12/2026).

«Riempimi la colonna «Dovevano esserci»», e un'AI ha cambiato le parole del foglio: «Mercato» → «Mercato | 113.3 | 103.30», «gettoniera nuova» → «138.00 | gettoniera nuova». «Del Morellino 2019 mi restano 4 bottiglie», e «Morellino» e'
diventato «Morellino | 4» in cinque righe. Le barrette sono quelle con cui il foglio si legge: nel file non ci sono. Finisce tutto dentro a una casella, il valore vero resta quello di prima, e all'utente arrivano le domande per
confermare un foglio che si rovina.
- da_guardare(): un cambio di parole in un foglio Excel, con barrette, tabulazioni o a capo dove prima non c'erano;
- fermo():       si rilegge il foglio e si mette ogni pezzo accanto alla sua casella. Se quella era una riga, la chiamata torna indietro prima della domanda all'utente, con pc_foglio gia' scritta e i valori al loro posto.
Una nota su due righe («piano terra», e sotto «citofonare»), due nomi nella stessa casella («Marta | Luca»), o quello che ha chiesto lui («mettili nella stessa casella») restano com'erano. Word e LibreOffice non passano di qui: li' le righe
delle tabelle le capisce gia' cambia_parole.py. Sta sul server: vale per ogni computer, anche coi programmi gia' installati."""
from __future__ import annotations

import contextlib
import re

from . import al_posto_suo, argini, cambia_parole, foglio, pronti_fogli, valori_mancanti
from .quale_riga import liscio

RIGHE, SCRITTE, LUNGO = 5_000, 60, 20_000   # righe del foglio che si guardano, righe scritte in una casella, caratteri: oltre, tutto come prima
_I = re.IGNORECASE
_INSIEME = re.compile(r"\b(?:stess[ao]|unica|sola|una) (?:sola )?(?:casella|cella)\b|\b(?:stessa|unica|una sola) colonna\b|\ba capo\b|\bsu (?:due|piu|tre) righe\b|\bunisci\w*|\bunire\b|\baccorp\w+|\b(?:same|one|single) (?:cell|box|column)\b|\b(?:merge|combine)\b|"
                      r"\b(?:eine|einer|selben?|gleichen?) zelle\b|\bmeme (?:case|cellule)\b|\bmisma celda\b|\bmesma celula\b", _I)
_NIENTE = re.compile(r"(?:[-–—…]|\.{3}|\(?vuot[aeio]\)?|\(?empty\)?|n/?a|none|null)?", _I)   # un pezzo che dice «qui non c'e' niente»
_DATA = re.compile(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(?:[ T]00:00(?::00)?)?")   # nel testo del foglio la data si legge «1953-05-02 00:00:00», nella casella «02/05/1953»


def da_guardare(a: dict, chiesto) -> bool:
    """Un cambio di parole (cambia_testo) da controllare col foglio davanti. Se le barrette, o le due cose nella stessa casella, le vuole l'utente, no."""
    file, cerca, nuovo = a.get("file"), str(a.get("cerca") or "").strip(), str(a.get("testo") or "").strip()
    file = file[0] if isinstance(file, list) and len(file) == 1 else file
    if not isinstance(file, str) or not file.strip().lower().endswith(pronti_fogli.TIPI) or not nuovo or len(cerca) + len(nuovo) > LUNGO:
        return False
    quanti = lambda t: len(re.findall(r"[|\t\n]", t))  # noqa: E731
    chiesto = str(chiesto or "")[:6000]
    return bool(quanti(nuovo) > quanti(cerca) or re.search(r"[|\t]", cerca) and quanti(nuovo)) and "|" not in chiesto and not _INSIEME.search(liscio(chiesto))


# ------------------------------------------------------------------ i pezzi, e le caselle

def _pezzi(t: str) -> tuple[list[list[str]], bool]:
    """([i pezzi di ogni riga scritta], sono uno per riga): «Mercato | 113.3», o gli stessi pezzi uno sotto l'altro."""
    righe = [re.split(r"[|\t]", r.strip().strip("|")) for r in t.splitlines() if r.strip(" |\t")]
    righe = [[" ".join(p.split()) for p in r] for r in righe if len(r) < 2 or not all(set(p) <= set(" :-") for p in r)]   # la riga di trattini sotto ai nomi, com'e' in una tabella di testo
    return ([[r[0] for r in righe]], True) if len(righe) > 1 and all(len(r) == 1 for r in righe) else (righe, False)


def _chiave(t: str) -> tuple:
    """Per dire se e' la stessa cosa: «113.3» e «113,3», «103.30 €» e «103,3», «Caffè» e «caffe»."""
    t = " ".join(str(t or "").split())
    if 0 < len(t) < 40 and t[-1:] not in "abcdefghijklmnopqrstuvwxyz":
        if _DATA.fullmatch(t):
            with contextlib.suppress(foglio.Errore):
                if g := foglio._data_detta(re.split(r"[ T]", t)[0]):
                    return "d", g[0].isoformat()
        if n := foglio._numero_detto(t):
            return "n", round(float(n[0]), 6)
    return ("t", liscio(t)) if t else ()


class _Riga:
    """Una riga di una tabella: che cosa c'e' in ogni casella piena."""

    def __init__(self, f, t, r: int):
        self.f, self.t, self.r, self.testa = f, t, r, r == t.testa
        self.caselle = {c: _chiave(t.nomi[c] if self.testa else f.si_legge(r, c)) or ("?",) for c in range(t.c1, t.c2 + 1) if f.piena(f.celle.get(r, {}).get(c, foglio._VUOTA))}

    def ancore(self, pezzi: list[tuple]) -> list[tuple[int, int]]:
        """I pezzi che in questa riga ci sono gia', in ordine: [(quale pezzo, in che colonna)]."""
        fuori, da = [], self.t.c1
        for i, p in enumerate(pezzi):
            if p and (c := next((c for c in range(da, self.t.c2 + 1) if self.caselle.get(c) == p), 0)):
                fuori.append((i, c))
                da = c + 1
        return fuori


class _Foglio:
    """Le righe di tutte le tabelle in vista, e dove sta ogni cosa."""

    def __init__(self, dati: bytes):
        libro = foglio._Libro(dati)
        foglio._Conti(libro).riempi()
        in_vista = [f for f in libro.fogli if not f.nascosto]
        self.piu_fogli = len(in_vista) > 1
        posti = [(f, t, r) for f in in_vista for t in foglio._tabelle(f) if t.testa for r in [t.testa, *t.dati, *t.totali]]
        self.intero, self.righe, self.dove, self._viste = len(posti) <= RIGHE, [_Riga(*x) for x in posti[:RIGHE]], {}, {}
        for q in self.righe:
            for p in set(q.caselle.values()):
                self.dove.setdefault(p, []).append(q)

    def colonna(self, t, c: int) -> tuple[str, str]:
        """(che cosa c'e' in quella colonna, com'e' scritto): «n» numeri, «d» date, «t» parole, «» un po' e un po', «-» ancora niente; «a9» = tutte come «C4», «9 9» = come «333 5550102»."""
        if (id(t), c) not in self._viste:
            qui = [q.caselle[c] for q in self.righe if q.t is t and not q.testa and c in q.caselle]
            tipi, forme = {p[0].replace("?", "n") for p in qui}, {cambia_parole._che_forma(p[1]) if p[0] == "t" else p[0] for p in qui}
            self._viste[id(t), c] = (tipi.pop() if len(tipi) == 1 else "" if tipi else "-"), (forme.pop() if len(forme) == 1 and len(qui) > 1 else "")
        return self._viste[id(t), c]

    def ci_sta(self, t, c: int, p: str) -> bool:
        """Un numero fra i numeri, delle parole fra le parole; dove non c'e' ancora niente, tutto."""
        return (tipo := self.colonna(t, c)[0]) in ("", "-") or tipo == _chiave(p)[0]

    def sua_colonna(self, t, p: str) -> int:
        """L'unica colonna dove tutto e' scritto come quel pezzo: «C2» fra gli scaffali, «333 5550102» fra i telefoni, una data fra le date. 0 = nessuna, o piu' di una; le parole e i numeri da soli stanno dappertutto."""
        k = _chiave(p)
        forma = "d" if k[0] == "d" else cambia_parole._che_forma(k[1]) if k[0] == "t" and re.search(r"\d", p) else ""
        giuste = [c for c in range(t.c1, t.c2 + 1) if forma and self.colonna(t, c)[1] == forma]
        return giuste[0] if len(giuste) == 1 else 0


# ------------------------------------------------------------------ dove va ogni pezzo

def _al_loro_posto(tutto: _Foglio, pezzi: list[str], ancore: list[tuple[int, int]], q: _Riga, volute: list[str], era: dict[int, int]) -> dict[int, str] | None:
    """I pezzi nuovi, ognuno nella sua colonna. era: in che colonna stavano i pezzi cercati, se erano una riga anche loro. None = non si capisce."""
    ferme, t = dict(ancore), q.t
    liberi = [(i, p) for i, p in enumerate(pezzi) if i not in ferme and not _NIENTE.fullmatch(p)]
    vuote = [c for c, n in t.nomi.items() if n in volute and c not in q.caselle]
    if vuote and len(liberi) == len(vuote) and all(tutto.ci_sta(t, c, p) and all((i < j) == (c < d) for j, d in ancore) for c, (i, p) in zip(vuote, liberi)):   # quelle da riempire
        return {c: p for c, (_i, p) in zip(vuote, liberi)}
    if era and all(i in era and tutto.ci_sta(t, era[i], p) for i, p in liberi):   # «Morellino | 6» → «Morellino | 4»: il 4 va al posto del 6
        return {era[i]: p for i, p in liberi}
    if len(liberi) == 1 and (c := tutto.sua_colonna(t, liberi[0][1])) and c not in ferme.values():   # «Vermentino» → «Vermentino | C2»: gli altri scaffali sono scritti cosi'
        return {c: liberi[0][1]}
    fuori = {}
    for i, p in liberi:   # se no, accanto a chi sta
        prima, dopo = max((x for x in ferme if x < i), default=-1), min((x for x in ferme if x > i), default=len(pezzi))
        c1, c2 = ferme.get(prima, t.c1 - 1), ferme.get(dopo, t.c2 + 1)
        giusti = dopo - prima == c2 - c1   # fra quei due ci sono tanti pezzi quante colonne: anche una casella piena, e allora cambia
        c = c1 + i - prima if giusti or prima >= 0 else c2 - dopo + i
        if not c1 < c < c2 or c in q.caselle and not giusti or not tutto.ci_sta(t, c, p):
            return None
        fuori[c] = p
    return fuori


def _in_fila(tutto: _Foglio, t, pezzi: list[str], da: int = 0) -> dict[str, str]:
    """I pezzi nell'ordine delle colonne: una riga intera, com'e' scritta quando si legge. {} = non ci stanno (troppi, parole dove ci vanno numeri), o non c'e' niente che lo dica: un numero fra i numeri, un telefono fra i telefoni."""
    qui = {t.c1 + da + i: p for i, p in enumerate(pezzi) if not _NIENTE.fullmatch(p)}
    if da < 0 or max(qui, default=0) > t.c2 or not all(tutto.ci_sta(t, c, p) for c, p in qui.items()) or not any(tutto.colonna(t, c)[0] == "n" or tutto.sua_colonna(t, p) == c for c, p in qui.items()):
        return {}
    return {t.nomi[c] or foglio.lettera(c): p for c, p in qui.items()}


def _come_si_chiama(q: _Riga) -> dict[str, str]:
    """{la colonna: il nome} con cui pc_foglio ritrova quella riga, e nessun'altra."""
    for c in sorted((c for c, n in q.t.nomi.items() if n and c in q.caselle), key=lambda c: not pronti_fogli._CHI_E.search(q.t.nomi[c])):
        if nome := valori_mancanti._nomi(q.f, q.t, c, [q.r]):
            return {q.t.nomi[c]: nome[0]}
    return {"quale": f"riga {q.r}"}


def _righe_giuste(tutto: _Foglio, chiavi: list[tuple], era: list[tuple], sua: tuple) -> list[tuple[_Riga, list[tuple[int, int]]]]:
    """Le righe del foglio a cui somigliano di piu' quei pezzi, coi pezzi che ci sono gia': piu' di una = non si sa quale."""
    sue = {id(q): q for p in {*chiavi, *era} if p and (p[0] == "t" or len(tutto.dove.get(p, ())) == 1) for q in tutto.dove.get(p, ())}   # un numero da solo non dice di che riga si parla, se c'e' in tante
    voti = [(1_000 * bool(era and len(q.ancore(era)) == len([p for p in era if p])) + 100 * any(chiavi[i] == sua for i, _c in k) + len(k), q, k) for q in sue.values() if (k := q.ancore(chiavi))]
    meglio = max((v for v, _q, _k in voti), default=0)
    return [(q, k) for v, q, k in voti if v == meglio]


def _giudica(a: dict, dati: bytes, nome: str, chiesto) -> dict:
    """{"sicura": due caselle della stessa riga, o due nomi di colonna, scritti uno accanto all'altro; "voci", "nuove": le righe da scrivere; "foglio": dove; "certe": ogni pezzo ha trovato il suo posto; "altre": le chiamate pronte}.
    {} = resta un cambio di parole."""
    tutto, cerca = _Foglio(dati), " ".join(str(a.get("cerca") or "").split())
    righe, uno_sotto_l_altro = _pezzi(a["testo"])
    vecchie = _pezzi(str(a.get("cerca") or ""))[0]
    erano_righe = any(len(r) > 1 for r in vecchie)
    if erano_righe and any(p[0] == "t" and liscio(cerca) in p[1] for p in tutto.dove):   # le barrette in quella casella ci sono davvero
        return {}
    pronte = valori_mancanti._le_pronte(dati, nome, a, chiesto)
    volute = [n for _c, x in pronte if x.get("che") == "compila" and x.get("righe") for n in list(x["righe"][0])[1:]]
    sua, sicura, forse, certe, voci, senza_riga = _chiave(cerca), False, False, tutto.intero and bool(cerca), {}, []
    casa = next(iter(tutto.dove.get(sua, ())), None)
    for k, pezzi in enumerate(righe[:SCRITTE]):
        if len(pezzi) < 2:
            continue
        chiavi = [_chiave(p) for p in pezzi]
        era = [_chiave(p) for p in vecchie[k]] if erano_righe and len(vecchie) == len(righe) and len(vecchie[k]) > 1 else []
        trovate = _righe_giuste(tutto, chiavi, era, sua)
        if not trovate:
            senza_riga.append(pezzi)
            continue
        q, ancore = trovate[0]
        prima = dict(q.ancore(era)) if len(era) == len(pezzi) else {}
        n, casa = max(len(ancore), len(prima)), casa or q
        sicura = sicura or n >= 2 and not uno_sotto_l_altro
        if q.testa:   # i nomi delle colonne ricopiati, o uno nuovo accanto: qui di valori non ce n'e'
            certe, forse = certe and n >= 2, forse or n >= 2 or any(x.get("che") == "colonna" for _c, x in pronte)
            continue
        nuovi = _al_loro_posto(tutto, pezzi, ancore, q, volute, prima)
        # Una casella sola uguale non basta: «Marta | Luca», «piano terra» e sotto «citofonare». Serve un numero dove ci vanno i numeri, uno scaffale fra gli scaffali, o una colonna da riempire.
        if n < 2 and (uno_sotto_l_altro or not (all(q.t.nomi[c] in volute or _chiave(p)[0] == "n" or tutto.sua_colonna(q.t, p) == c for c, p in nuovi.items()) if nuovi else _in_fila(tutto, q.t, pezzi, ancore[0][1] - q.t.c1 - ancore[0][0]))):
            certe = False
            continue
        forse, certe = True, certe and nuovi is not None and len(trovate) == 1
        if nuovi and len(trovate) == 1:
            voci.setdefault((q.f.nome, id(q.t), q.r), _come_si_chiama(q)).update({q.t.nomi[c] or foglio.lettera(c): p for c, p in nuovi.items()})
    nuove = [x for p in senza_riga if casa and not uno_sotto_l_altro and len(x := _in_fila(tutto, casa.t, p)) > 1]
    if not sicura and not forse and not nuove:
        return {}
    posti = {k[0] for k in voci} | ({casa.f.nome} if nuove else set())
    altre = valori_mancanti.tutte_le_righe([c for c, x in pronte if x.get("che") in ("compila", "aggiungi", "colonna", "scrivi")], dati, chiesto)
    return {"sicura": sicura, "certe": certe and not senza_riga, "foglio": next(iter(posti)) if tutto.piu_fogli and len(posti) == 1 else "", "voci": list(voci.values()) if len(posti) == 1 else [], "nuove": nuove if len(posti) == 1 else [], "altre": altre,
            "colonne": [n for n in casa.t.nomi.values() if n][:12] if casa else []}


async def fermo(stato: dict, a: dict, chiesto, chiedi) -> str:
    """Perche' quel cambio di parole non si fa, con la chiamata giusta. "" = si fa. chiedi: un'azione sui file di quel PC."""
    questa, detto = (str(a.get("file")), str(a.get("cerca")), a["testo"]), {}
    dati, nome = await valori_mancanti._letto(a, chiedi)
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce resta al PC, come prima
            detto = await argini.in_corsia("documenti", _giudica, a, dati, nome, chiesto)
    if not detto or not detto["sicura"] and questa in stato.setdefault("righe_in_casella", set()):   # non era sicuro, e lei insiste: forse va proprio li'
        return ""
    stato.setdefault("righe_in_casella", set()).add(questa)
    testo = " ".join(a["testo"].split())
    chi = {"file": a["file"] if isinstance(a["file"], list) else [a["file"]], **({"cartella": a["cartella"]} if a.get("cartella") else {}), **({"foglio": detto["foglio"]} if detto["foglio"] else {})}
    cc = [{**chi, "che": che, "righe": detto[dove]} for che, dove in (("compila", "voci"), ("aggiungi", "nuove")) if detto[dove]]
    if detto["sicura"] and detto["certe"] and cc:
        al_posto_suo.promessa(stato, [(pronti_fogli.NOME, c) for c in cc])
    pronte = [pronti_fogli._json(c) for c in cc] or detto["altre"] or [pronti_fogli._json({**chi, "che": "scrivi", "quale": "<le parole di quella riga>", "colonna": "<" + ", ".join(detto["colonne"]) + ">", "valore": "…"})]
    return (f"NON CAMBIATO: «{testo[:90]}{'…' if len(testo) > 90 else ''}» finirebbe tutto dentro a una casella sola. Le barrette si vedono solo quando il foglio lo leggi: nel file ogni valore sta nella sua casella, e si scrive cosi'"
            + (f": {pronte[0]}" if len(pronte) == 1 else ":\n" + "\n".join(f"- {x}" for x in pronte)))
