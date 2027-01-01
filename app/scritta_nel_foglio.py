"""«Scrivi in alto che i prezzi valgono dal primo febbraio»: una riga con una frase, in cima o in fondo a un foglio Excel che c'e' gia' (1/1/2027).

Una mano cosi' non c'era: la frase finiva nella casella A1, al posto del nome della prima colonna, o in fondo come se fosse un altro prodotto. Qui:
- in cima: se sopra la tabella c'e' posto ci va li'; se no entrano delle righe nuove, e tutto quello che c'era scende con le sue formule, i colori, i grafici, i filtri (foglio._Mossa). Se un titolo c'e' gia', va subito sotto;
  se non si e' sicuri che sia un titolo (potrebbe essere la prima persona di un elenco), va in cima a tutto;
- in fondo: due righe sotto l'ultima cosa scritta, e non si sposta niente;
- dove si vede: mai in una riga o in una colonna nascosta, in mezzo a caselle unite o sotto a un'immagine; e se c'e' un'area di stampa, ci entra anche lei;
- i conti restano quelli: se scritta li' ne cambierebbe uno («=COUNTA(A:A)-1» la conterebbe), va nella colonna accanto; se le righe non possono scendere («=ROW()-1» numera), va a destra della tabella; se no si dice di no;
- se quella frase li' c'e' gia', lo si dice e non la si scrive due volte.

- fai(dati, nome, a): (il file nuovo, che cosa e' successo), come foglio.fai. «a»: {"valore": la frase, "dove": "in cima" | "in fondo", "foglio"}.

Gira sul PC, da nel_foglio. Niente librerie in piu'."""
from __future__ import annotations

import re
from types import SimpleNamespace

from . import foglio
from .foglio import Errore, GiaCosi, _attributi, _con, _segno, lettera

LUNGA = 600
LARGO = 15   # oltre questa colonna, «a destra della tabella» non la vede nessuno
_IN_FONDO = re.compile(r"\b(?:fondo|basso|sotto|fine|bottom|below|end)\b", re.I)
_IN_CIMA = re.compile(r"\b(?:cima|alto|sopra|titolo|intestazione|testata|logo|top|above|title|heading|header)\b", re.I)   # «sotto il titolo» e' in cima


def _nuda(t) -> str:
    return " ".join(re.sub(r"[\W_]+", " ", str(t if t is not None else "")).lower().split())


def _blocca_anche_questa(testa: str, riga: int, quante: int) -> str:
    """I nomi delle colonne che restano fermi quando si scorre: adesso stanno piu' giu', e fermi devono restare loro."""
    def una(m: re.Match) -> str:
        a = _attributi(m[2])
        if a.get("state") not in ("frozen", "frozenSplit") or not re.fullmatch(r"\d{1,6}", str(a.get("ySplit") or "")) or not 0 <= riga - 1 <= int(a["ySplit"]) or a["ySplit"] == "0":
            return m[0]
        return f"<{m[1]}{m[0][1 + len(m[1]):].split(None, 1)[0]}{_con(m[2], ySplit=int(a['ySplit']) + quante)}{m[3]}>"
    return _segno("pane").sub(una, testa)


def _fine(f, r: int, c: int) -> int:
    """L'ultima riga di una casella: se e' unita a quelle sotto, la loro."""
    return next((r2 for c1, r1, c2, r2 in f.unite() if c1 <= c <= c2 and r1 <= r <= r2), r)


# ------------------------------------------------------------------ che cosa si vede

def _piccola(a: dict, misura: str, meno_di: float) -> bool:
    try:
        return float(a[misura]) < meno_di
    except (KeyError, ValueError):
        return False


def _riga_si_vede(f, r: int) -> bool:
    o = f.da_dove.get(r, 0) if f.da_dove is not None else r
    a = _attributi(f.righe[o][1]) if o in f.righe else {}
    return not foglio._vera(a.get("hidden")) and not _piccola(a, "ht", 8)   # alta tre punti: e' solo un po' di spazio


def _nascoste(f) -> list[tuple[int, int]]:
    """Le colonne che non si vedono: (dalla, alla)."""
    fuori = []
    for m in _segno("col").finditer(f.testa):
        a = _attributi(m[2])
        if a.get("min", "").isdigit() and a.get("max", "").isdigit() and (foglio._vera(a.get("hidden")) or _piccola(a, "width", 1)):
            fuori.append((int(a["min"]), int(a["max"])))
    return fuori


def _disegni(f) -> list[tuple[int, int, int, int]]:
    """Immagini e grafici: la frase li' sotto non si legge."""
    return [z for che, p in f.libro.legami(f.pezzo).values() if che == "drawing" and p for z in foglio._disegni(f.libro.testo(p))]


def _casella(f, r: int, c: int) -> tuple[int, int] | None:
    """Dove va scritto perche' si legga li': in caselle unite, nella prima. None = la prima e' di un'altra cosa."""
    for c1, r1, c2, r2 in f.unite():
        if c1 <= c <= c2 and r1 <= r <= r2:
            return None if f.piena(f.celle.get(r1, {}).get(c1, foglio._VUOTA)) else (r1, c1)
    return r, c


# ------------------------------------------------------------------ dove comincia la tabella

def _sicura(f, t, piene: dict, inizio: int) -> int:
    """Quella riga ha proprio i nomi delle colonne? 2 = lo dicono le parole («Nome», «Prezzo»), 1 = lo dice quello che c'e' sotto, 0 = non si sa: «Carla | si'» potrebbe essere una persona."""
    if not t.testa:
        return 0
    if t.oggetto or t.giorni or any(foglio._nudo(f.si_legge(inizio, c)).split(" ")[0] in foglio._TIPICI for c in piene[inizio]):
        return 2
    return int(foglio._Cercatore(f, t.c1, t.c2, piene, None).punti(t.testa, [r for r in sorted(piene) if r > t.testa][:6]) >= 2)


def _comincia(f, t, piene: dict) -> tuple[int, int]:
    """(la riga dove comincia la tabella, o tutto quanto; l'ultima riga del titolo che ha sopra). Il titolo e' 0 se non c'e', o se non e' sicuro: una frase in mezzo a un elenco lo rovina, in cima a tutto no."""
    if not t:
        return min(piene), 0
    inizio = t.testa or min(t.dati)
    while not t.oggetto and len(piene.get(inizio - 1, ())) > 1:   # i nomi su due righe, o i primi dati presi per nomi: la tabella comincia piu' su
        inizio -= 1
    sopra = [r for r in piene if r < inizio]
    if not sopra or len(sopra) > 4:   # un riepilogo, un'intestazione lunga: in cima a tutto
        return min(piene), 0
    alto = max(_fine(f, r, c) for r in sopra for c in piene[r])
    if alto < inizio - 1:   # c'e' una riga vuota in mezzo
        titolo = bool(t.testa) or len(sopra) == 1
    else:
        attaccate = [r for r in sopra if all(q in piene or q <= alto for q in range(r, inizio))]
        larghe = {(r1, c1) for c1, r1, c2, _r2 in f.unite() if c2 > c1}
        vistose = all(len(piene[r]) == 1 and ((r, piene[r][0]) in larghe or f.libro.stili.vistoso(f.celle[r][piene[r][0]][0])) for r in attaccate)
        titolo = all(len(piene[r]) == 1 for r in attaccate) and (vistose and bool(t.testa) or len(attaccate) <= (sicura := _sicura(f, t, piene, inizio)) ** 2)
    return (inizio, alto) if titolo else (min(sopra), 0)


def _c_e_gia(f, frase: str, piene: dict, in_fondo: bool, inizio: int) -> int:
    """La riga dove quella frase c'e' gia', dalla parte giusta e fuori dalla tabella: il nome di una colonna, o una voce, non e' la scritta. 0 = non c'e'."""
    prima, ultima = min(piene, default=0), max(piene, default=0)
    for r, cc in piene.items():
        for c in cc:
            if _nuda(f.si_legge(r, c)) == _nuda(frase):
                fuori = not any(t.c1 <= c <= t.c2 and (t.testa or t.prima) <= r <= max(t.ultima, *t.totali, 0) for t in f.tabelle)
                sola = len(cc) == 1 and r == (ultima if in_fondo else prima)
                if sola or fuori and (r > max((max(t.ultima, *t.totali, 0) for t in f.tabelle), default=0) if in_fondo else r <= max(inizio, 4 if not f.tabelle else 0)):
                    return r
    return 0


# ------------------------------------------------------------------ i conti restano quelli

_POSTO = re.compile(r'"(?:[^"]|"")*+"|(?<![\w.])(ROWS?|INDIRECT|INDEX|OFFSET|X?MATCH|CELL|ADDRESS|FORMULATEXT)\s{0,3}\(', re.I)
_RIGHE_DI_DIFFERENZA = re.compile(r"(?<![\w.])ROW\(\)\s{0,3}-\s{0,3}ROW\([^()]{1,60}\)", re.I)   # «=ROW()-ROW($A$1)»: scendono tutte e due
_NOME_DEL_FILE = re.compile(r'(?<![\w.])CELL\(\s{0,3}"(?:file ?name|nome ?file)"', re.I)


def _conta_sulle_righe(testo: str, suo: str, zone: list[tuple], riga: int) -> bool:
    """Una formula che non sappiamo rifare: se le righe scendono, guarda un'altra cosa?"""
    testo = _NOME_DEL_FILE.sub("(", testo[:8000] if any(z[2] < riga for z in zone) else _RIGHE_DI_DIFFERENZA.sub("0", testo[:8000]))
    chi = {m[1].upper() for m in _POSTO.finditer(testo) if m[1]}
    if "INDIRECT" in chi:
        dette = re.findall(r'"([^"]*+)"', testo)
        if not dette or any("[" not in d and ("!" not in d or suo in d.lower()) for d in dette):
            return True
    if chi & {"ROW", "CELL", "ADDRESS", "FORMULATEXT"}:
        return True
    a_cavallo = any(z[2] <= riga <= z[4] for z in zone)
    return a_cavallo and bool(chi & {"ROWS", "INDEX", "MATCH", "XMATCH", "OFFSET"}) or "OFFSET" in chi and any(z[2] < riga for z in zone)


def _formule(L) -> list[tuple[tuple, str, list[tuple]]]:
    """(dove, la formula, le zone di questo foglio che guarda)."""
    amb, fuori = foglio._Ambiente(L.libro), []
    for dove, k in L.conti.formule().items():
        fuori.append((dove, k if type(k) is str else str(k[2]), [z for z in L.conti.zone(amb, dove, k) if len(z) == 5 and z[0] == L.f.chiave]))
    return fuori


def _da_rifare(L, riga: int) -> None:
    """Chi guarda una colonna intera non si accorge che le righe sono scese: «=INDEX(B:B;3)» prima diceva la sedia, e adesso un'altra cosa. Si rifanno tutti, e si confrontano."""
    L.mossa.sporche |= {dove for dove, _t, zone in _formule(L) if any(z[2] <= riga <= z[4] for z in zone)}


def _che_cambia(L, r: dict, riga: int, colonna: int, entrano: int) -> tuple[bool, str]:
    """(c'entrano le righe che scendono?, che cosa cambierebbe). "" = i conti sono rimasti quelli."""
    if r.get("conti"):
        quali = "; ".join(f"{dove} da {prima or 'vuoto'} a {dopo or 'vuoto'}" for dove, prima, dopo in r["conti"][:4])
        return False, f"cambierebbero dei conti: {quali}"
    for (foglio_, n, c), testo, zone in _formule(L):
        if L.libro.per_nome[foglio_].celle[n][c][2] is None:   # questa la fa Excel, quando si apre: qui il risultato nuovo non si sa
            if entrano and _conta_sulle_righe(testo, L.f.chiave, zone, riga):
                return True, f"la formula «={testo[:60]}» conta sul numero delle righe"
            if any(z[1] <= colonna <= z[3] and z[2] <= riga <= z[4] for z in zone):
                return False, f"la formula «={testo[:60]}» guarda anche li'"
    return False, ""


# ------------------------------------------------------------------ scriverla

def _il_foglio(L) -> None:
    """Il foglio e basta: la scritta e' sua, e quante tabelle ci siano dentro non conta."""
    detto, visti = " ".join(str(L.a.get("foglio") or "").split()), [f for f in L.libro.fogli if not f.nascosto] or L.libro.fogli[:1]
    con = [f for f in visti if f.tabelle] if not detto else []
    if len(con) > 1:
        raise Errore(f"ci sono piu' fogli ({foglio._elenco(f.nome for f in con)}): dimmi in quale, con «foglio»")
    f = foglio._foglio_detto(L.libro, detto)[0] if detto else (con or visti)[0]
    chiesto, L.a = L.a, {"foglio": f.nome, "casella": "A1"}   # con una casella detta, due tabelle non sono un dubbio
    L.scegli()
    L.a = chiesto


def _dentro_alla_stampa(L, riga: int, colonna: int, da: int, a: int) -> bool | None:
    """L'area di stampa arriva fino alla scritta. «da», «a»: dove comincia e dove finisce quello che c'era. None = non ce n'e' una, True = adesso la comprende, False = resta fuori."""
    libro, f = L.libro, L.f
    x = libro.testo(libro.pezzo)
    for m in foglio._elemento("definedName").finditer(x):
        b = _attributi(m[2])
        if b.get("name", "").lower() != "_xlnm.print_area" or b.get("localSheetId") != str(f.indice):
            continue
        testo = m[3] or ""
        zone = [(q, z) for q in re.finditer(r"!(\$?[A-Za-z]{1,3}\$?\d{1,7}(?::\$?[A-Za-z]{1,3}\$?\d{1,7})?)(?![\w:$])", testo) if (z := foglio._zona(q[1]))]
        if not zone or any(z[0] <= colonna <= z[2] and z[1] <= riga <= z[3] for _q, z in zone):
            return None   # «A:D»: tutte le righe; o c'e' gia'
        q, z = min(zone, key=lambda y: y[1][1]) if riga <= da else max(zone, key=lambda y: y[1][3])
        if not z[0] <= colonna <= z[2] or not (z[1] <= da if riga <= da else z[3] >= a):   # se ne stampa solo un pezzo: resta quello
            return False
        nuova = f"!${lettera(z[0])}${min(z[1], riga)}:${lettera(z[2])}${max(z[3], riga)}"
        i = m.start(3)
        libro.metti(libro.pezzo, x[:i + q.start()] + nuova + x[i + q.end():])
        libro.dei_nomi = foglio._nomi(libro.testo(libro.pezzo))
        return True
    return None


def _metti(L, come: str) -> tuple[int, int, int]:
    """«come»: «» = al suo posto, «accanto» = la stessa riga, in una colonna che nessun conto guarda; «ferme» = senza far scendere niente. Torna (riga, colonna, quante righe sono entrate)."""
    a = L.a
    frase = " ".join(str(a.get("valore") if a.get("valore") is not None else "").split())
    if not frase or len(frase) > LUNGA:
        raise Errore("manca la frase da scrivere: mettila in «valore»" if not frase else f"la frase e' troppo lunga: al massimo {LUNGA} lettere")
    _il_foglio(L)
    f, dove = L.f, str(a.get("dove") or "")
    in_fondo = bool(_IN_FONDO.search(dove)) and not _IN_CIMA.search(dove)
    piene = {r: cc for r, cc in ((r, [c for c, k in f.celle[r].items() if f.piena(k)]) for r in sorted(f.celle)) if cc}
    t = min((t for t in f.tabelle if t.testa or t.dati), key=lambda t: t.testa or min(t.dati), default=None)   # la prima dall'alto: la scritta e' del foglio, non di una tabella
    inizio, alto = _comincia(f, t, piene) if piene else (1, 0)
    if gia := _c_e_gia(f, frase, piene, in_fondo, inizio):
        raise GiaCosi(f"«{frase[:120]}» c'e' gia', alla riga {gia}")
    altrove = next((r for r, cc in piene.items() if len(cc) == 1 and _nuda(f.si_legge(r, cc[0])) == _nuda(frase)), 0)
    ultima = max((_fine(f, r, c) for r, cc in piene.items() for c in cc), default=-1)
    larga = max((c for cc in piene.values() for c in cc), default=1)
    colonna = t.c1 if t and (alto or inizio == (t.testa or min(t.dati))) else min((min(cc) for cc in piene.values()), default=1)
    disegni, entrano, a_destra = _disegni(f), 0, False
    coperta = lambda r: any(c1 <= colonna + 1 and colonna <= c2 and r1 <= r <= r2 for c1, r1, c2, r2 in disegni)  # noqa: E731
    if in_fondo:
        riga = ultima + 2
        while riga < foglio.RIGHE and (not _riga_si_vede(f, riga) or coperta(riga)):
            riga += 1
    else:
        libere = [r for r in range(alto + 1, inizio) if r not in piene and _riga_si_vede(f, r) and not coperta(r) and _casella(f, r, colonna)]
        if not piene:
            riga = 1
        elif len(libere) > 1:
            riga = libere[0] if alto else libere[-2]
        elif come == "ferme" and libere:
            riga = libere[0]
        elif come == "ferme":   # sopra non c'e' posto: a destra, staccata, all'altezza della prima riga
            riga, a_destra = next((r for r in piene if _riga_si_vede(f, r)), inizio), True
            colonna = max(larga, *(z[2] for z in (*f.unite(), *disegni)), 0) + 2
        else:   # subito sotto al titolo, o in cima: entra la sua riga, e una vuota se non c'e'
            riga = alto + 1 if alto else libere[-1] if libere else inizio
            entrano = 1 if alto or libere else 2
    if entrano:
        quella = t or SimpleNamespace(foglio=f, c1=colonna, c2=colonna, testa=inizio, prima=inizio, ultima=max(piene))
        L.muovi(foglio._Mossa(quella, da=riga, quante=entrano))
        f.testa = _blocca_anche_questa(f.testa, riga, entrano)
        _da_rifare(L, riga)
    nascoste, zone = _nascoste(f), [z for _d, _t, zz in _formule(L) for z in zz] if come else []
    for c in range(colonna, colonna + 40):
        posto = _casella(f, riga, c)
        if posto and not f.piena(f.celle.get(posto[0], {}).get(posto[1], foglio._VUOTA)) and not any(x <= c <= y for x, y in nascoste) and not any(z[1] <= posto[1] <= z[3] and z[2] <= posto[0] <= z[4] for z in zone):
            break
    else:
        raise Errore("non trovo un posto dove si veda senza toccare i conti: dimmi in che casella, con «casella» e che=\"scrivi\"" + (", o mettila in fondo, con «dove»: \"in fondo\"" if a_destra else ""))
    if c > max(LARGO, colonna if not a_destra else 0):
        raise Errore("li' la conterebbero delle formule, e in una colonna libera sarebbe cosi' a destra che non si vede" if not a_destra else
                     "sopra alla tabella non c'e' posto, le righe non possono scendere, perche' delle formule contano sul loro numero, e di fianco non si vedrebbe: in fondo forse ci sta, con «dove»: \"in fondo\"")
    riga, colonna = posto
    modello = max((r for r in piene if r <= alto), default=0)   # il titolo: stesso carattere, se non e' troppo vistoso
    aspetto = f.celle.get(modello, {}).get(colonna, (0,))[0] if modello else 0
    L.metti(riga, colonna, L.libro.casella_di_testo(0 if L.libro.stili.genere(aspetto) != "" and L.libro.stili.vistoso(aspetto) else aspetto, frase))
    stampa = _dentro_alla_stampa(L, riga, colonna, inizio + entrano, ultima + entrano) if piene else None
    L.righe, L.prima, L.come_e = [riga], [], lambda: [f"{lettera(colonna)}{riga}: {f.si_legge(riga, colonna)}"]
    L.altro = lambda: {"scese": entrano, "scritta": frase, **({"stampa": stampa} if stampa is not None else {}), **({"a_destra": True} if a_destra else {}), **({"anche_alla": altrove + entrano * (altrove >= riga)} if altrove else {})}
    return riga, colonna, entrano


def fai(dati: bytes, nome: str, a: dict) -> tuple[bytes, dict]:
    if not nome.lower().endswith(foglio.TIPI):
        raise Errore("so cambiare solo i fogli .xlsx e .xlsm: un altro tipo aprilo col suo programma e salvalo come .xlsx")

    def fatto() -> tuple[bytes, dict]:
        come = ""
        while True:
            L = foglio._Lavoro(foglio._Libro(dati), {k: a[k] for k in ("valore", "dove", "foglio") if a.get(k) not in (None, "")})
            posto = _metti(L, come)
            nuovo, r = L.finito()
            righe, perche = _che_cambia(L, r, *posto)
            if not perche:
                return nuovo, r
            if come == "ferme" or come and not posto[2]:
                raise Errore(f"scrivendola li' {perche}. Dimmi in che casella va, con «casella» e che=\"scrivi\"")
            come = "ferme" if righe or come else "accanto"
    return foglio._al_sicuro(fatto)


def racconto(r: dict, dove: str, farei: bool = False) -> str:
    from .nel_foglio import _conti   # solo qui: e' lui che chiama questo
    nel, n, scese = f"{dove}, foglio «{r.get('foglio')}»", (r.get("righe") or [0])[0], int(r.get("scese") or 0)
    if farei:
        return f"{nel}: «{r.get('scritta')}», alla riga {n}" + (", a destra della tabella" if r.get("a_destra") else "")
    return (f"Scritto in {nel}, riletto: {'; '.join(map(str, r.get('dopo') or []))}" + (f". Quello che c'era e' sceso di {'una riga' if scese == 1 else f'{scese} righe'}, con le sue formule: i nomi delle colonne ci sono ancora tutti" if scese else "") + "."
            + (" Sta a destra della tabella: sopra non c'era posto, e le righe non possono scendere perche' delle formule contano sul loro numero." if r.get("a_destra") else "")
            + (f" La stessa frase c'era gia' alla riga {r['anche_alla']}, e c'e' ancora." if r.get("anche_alla") else "")
            + (" L'area di stampa adesso comprende anche lei." if r.get("stampa") else " ATTENZIONE: resta fuori dall'area di stampa, e sulla carta non esce." if r.get("stampa") is False else "") + _conti(r))
