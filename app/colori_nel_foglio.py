"""Colorare dentro a un foglio Excel che c'e' gia', lato PC (2/1/2027).

«Le righe che non tornano colorale di giallo, senza correggere niente»: Jack non aveva modo di farlo, e un'AI vera ha risposto «sono evidenziate di giallo nel file» senza che fosse successo niente.
Cambia solo l'aspetto: lo sfondo, il colore delle scritte o il grassetto. Quello che c'e' scritto, le formule, i bordi e i formati restano com'erano."""
from __future__ import annotations

import re

from . import cambia_parole, foglio
from .foglio import Errore, GiaCosi, lettera

# (il nome da dire, lo sfondo, la scritta, come si dice)
_COLORI = (("giallo", "FFFF00", "BF9000", "giall[oaie] gialli yellow gelb jaune amarill[oa] amarel[oa]"), ("arancione", "FFC000", "ED7D31", "arancion[ei] arancio orange naranja laranja"),
           ("rosso", "FF8B8B", "FF0000", "ross[oaie] red rot rouge roj[oa] vermelh[oa]"), ("rosa", "FFB3D9", "E75480", "rosa pink rose"),
           ("viola", "CDB4E8", "7030A0", "viola lilla purple violet lila violett roxo morad[oa]"), ("azzurro", "BDD7EE", "2E9BD6", "azzurr[oaie] celeste celesti turchese (?:light|sky)[ -]blue hellblau"),
           ("blu", "8EB4E3", "0000FF", "blu blue blau bleu azul"), ("verde", "92D050", "00843D", "verd[ei] green gr[uü]n vert"), ("grigio", "D0CECE", "7F7F7F", "grig[ioe]{1,2} grigie gr[ae]y grau gris cinza"),
           ("marrone", "D2A679", "7B3F00", "marron[ei] brown braun marrom"), ("bianco", "FFFFFF", "FFFFFF", "bianc(?:o|a|hi|he) white wei(?:ss|ß) blanc blanco branco"), ("nero", "000000", "000000", "ner[oaie] black schwarz noir negro preto"))
_DI_CHE = tuple((n, a, b, re.compile(r"(?<![^\W_])(?:" + c.replace(" ", "|").replace("[|-]", "[ -]").replace("light|sky)", "light|sky)") + r")(?![^\W_])")) for n, a, b, c in _COLORI)
_SCRITTA = re.compile(r"(?<![^\W_])(?:test[oi]|scritt[aeo]|caratter[ei]|font|parol[ae]|numer[oi]|text|schrift|texte)(?![^\W_])")
_SFONDO = re.compile(r"(?<![^\W_])(?:sfond[oi]|fond[oi]|casell[ae]|cell[ae]|background|fill|hintergrund)(?![^\W_])")
_GROSSO = re.compile(r"(?<![^\W_])(?:grassett[oi]|neretto|bold|fett|gras|negrita|negrito)(?![^\W_])")
_NIENTE = re.compile(r"(?<![^\W_])(?:nessun[oa]?|nient[ei]|senza|togli\w*|via|none|no|clear|trasparente|normale)(?![^\W_])")
_IN_TESTA = re.compile(r"(?:la |le |il |i )?(?:riga (?:dei|con i|coi) (?:nomi|titoli)|intestazion[ei]|titoli|testata|nomi delle colonne|header)(?: (?:in cima|delle colonne|della tabella))?")
MASSIMO = 120_000   # caselle in una volta


def _mischia(c: str, con: int, quanto: float) -> str:
    return "".join(f"{round(int(c[i:i + 2], 16) * (1 - quanto) + con * quanto):02X}" for i in (0, 2, 4))


def aspetto(detto) -> dict:
    """«giallo» → lo sfondo; «testo rosso» → le scritte; «grassetto»; «nessuno» toglie lo sfondo. {} se non si capisce."""
    t = cambia_parole._liscio(str(detto if detto is not None else "")[:200]).strip()
    fuori = {}
    if _GROSSO.search(t):
        fuori["grassetto"] = not _NIENTE.search(t)
    if m := re.search(r"#?(?<![0-9a-f])(?:ff)?([0-9a-f]{6})(?![0-9a-f])", t):
        nome, sfondo, penna = "#" + m[1].upper(), m[1].upper(), m[1].upper()
    else:
        trovati = sorted((m.start(), n, a, b) for n, a, b, r in _DI_CHE if (m := r.search(t)))
        if not trovati:
            return fuori or ({"fondo": "", "nome": "nessun colore"} if _NIENTE.search(t) else {})
        _, nome, sfondo, penna = next((x for x in trovati if x[1] == "azzurro"), trovati[0])   # «light blue» e' anche «blue»
        if re.search(r"\bchiar[oa]|\blight\b|\bpastell", t) and nome not in ("azzurro", "bianco", "nero"):
            nome, sfondo = nome + " chiaro", _mischia(sfondo, 255, 0.5)
        elif re.search(r"\bscur[oa]|\bdark\b", t) and nome not in ("bianco", "nero"):
            nome, sfondo = nome + " scuro", _mischia(sfondo, 0, 0.25)
    if _SCRITTA.search(t) and not _SFONDO.search(t):
        return {**fuori, "penna": penna, "nome": nome}
    return {**fuori, "fondo": sfondo, "nome": nome}


def _zone(L: foglio._Lavoro, detta) -> tuple[list[tuple[int, int]], list[str]]:
    """«B7», «B2:D5», «C:C», «B7, B9»."""
    f, posti, dette = L.f, [], []
    voci = detta if isinstance(detta, (list, tuple)) else re.split(r"\s*[,;]\s*|\s+e\s+", str(detta))
    larga = [c for r, cc in f.celle.items() for c, k in cc.items() if f.piena(k)]
    for v in voci[:400]:
        v = str(v).strip().rpartition("!")[2].replace("$", "").upper()
        if not v:
            continue
        z = foglio._zona(v)
        if not z:
            raise Errore(f"«{v[:40]}» non e' una casella: si scrive come «B7», o «B2:D5» per piu' d'una")
        c1, r1, c2, r2 = z
        if r2 - r1 > 900_000:   # una colonna intera: fin dove c'e' scritto qualcosa
            r1, r2 = min(f.celle, default=1), max(f.celle, default=1)
        if c2 - c1 > 10_000:
            c1, c2 = min(larga, default=1), max(larga, default=1)
        if (r2 - r1 + 1) * (c2 - c1 + 1) + len(posti) > MASSIMO:
            raise Errore("sono troppe caselle in una volta sola: indica una zona piu' piccola")
        posti += [(r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]
        dette.append(v)
    return posti, dette


def _posti(L: foglio._Lavoro, colonne: list) -> tuple[list[tuple[int, int]], str]:
    """Le caselle da colorare, e come dirle."""
    a = L.a
    f, t = L.scegli()
    if a.get("casella") not in (None, "", []):
        posti, dette = _zone(L, a["casella"])
        L.righe = sorted({r for r, _c in posti})
        return posti, ("la casella " if len(posti) == 1 else "le caselle ") + ", ".join(dette[:12])
    if not t:
        raise Errore(f"nel foglio «{f.nome}» non trovo una tabella: dimmi quali caselle, con «casella» (B7, o B2:D5)")
    try:
        quali = sorted({foglio._quale_colonna(t, c) for c in colonne[:60]})
    except Errore:   # «Nome, Cognome» in una parola sola
        pezzi = [p for c in colonne for p in re.split(r"\s*[,;]\s*", str(c)) if p]
        if len(pezzi) <= len(colonne):
            raise
        quali = sorted({foglio._quale_colonna(t, c) for c in pezzi[:60]})
    quale = a.get("quale")
    if quale in (None, "", []) and not a.get("tutte"):
        if not quali:
            raise Errore("manca quali colorare: «quale» = le parole delle righe o i loro numeri ([\"riga 7\", \"riga 9\"]), «colonna», oppure «casella» (B7, B2:D5)")
        righe = [r for r in (t.testa, *(r for r in t.dati if r <= t.ultima)) if r]   # «colora la colonna Importo»: anche il suo nome
    elif t.testa and isinstance(quale, str) and _IN_TESTA.fullmatch(cambia_parole._liscio(quale).strip()):
        righe = [t.testa]
    else:
        righe = foglio._righe_scelte(L, t, False)
    if len(righe) * (len(quali) or t.c2 - t.c1 + 1) > MASSIMO:
        raise Errore("sono troppe caselle in una volta sola: indica meno righe, o una colonna")
    L.righe = righe
    return [(r, c) for r in righe for c in (quali or range(t.c1, t.c2 + 1))], ("solo " + ("la colonna " if len(quali) == 1 else "le colonne ") + ", ".join(f"«{t.nomi.get(c) or lettera(c)}»" for c in quali)) if quali else ""


def fai(dati: bytes, nome: str, a: dict) -> tuple[bytes, dict]:
    if not nome.lower().endswith(foglio.TIPI):
        raise Errore("so cambiare solo i fogli .xlsx e .xlsm: un altro tipo aprilo col suo programma e salvalo come .xlsx")
    come = aspetto(a.get("colore") or a.get("valore"))
    if not come:
        raise Errore("manca il colore, o non lo capisco: «colore» = giallo, arancione, rosso, verde, azzurro, blu, viola, rosa, grigio (lo sfondo), «testo rosso» (le scritte), «grassetto», o «nessuno» per toglierlo")

    def fatto() -> tuple[bytes, dict]:
        colonne = a.get("colonna")
        colonne = [] if colonne in (None, "", []) else [str(c) for c in colonne] if isinstance(colonne, (list, tuple)) else [str(colonne)]
        casella = a.get("casella")
        L = foglio._Lavoro(foglio._Libro(dati), {k: v for k, v in a.items() if k not in ("valore", "colore", "colonna", "casella")} | ({"colonna": colonne[0]} if colonne else {})
                           | ({"casella": ", ".join(map(str, casella)) if isinstance(casella, (list, tuple)) else str(casella)} if casella not in (None, "", []) else {}))
        posti, che = _posti(L, colonne)
        f, stili, visti, cambiate = L.f, L.libro.stili, {}, 0
        for r, c in posti:
            k = f.celle.get(r, {}).get(c) or (f.fondo(r, c), "n", None, None)
            if k[0] not in visti:
                visti[k[0]] = stili.dipinto(k[0], come.get("fondo"), come.get("penna"), come.get("grassetto"))
            if visti[k[0]] != k[0]:
                L.metti(r, c, (visti[k[0]], *k[1:]))
                L.ferme.add((f.chiave, r, c))   # i conti restano quelli: cambia solo il colore
                cambiate += 1
        if not cambiate:
            raise GiaCosi("sono gia' cosi'")
        L.prima = []
        if not L.t:
            L.come_e = list
        L.altro = lambda: {"colore": come, "che_caselle": che, "quante": cambiate}
        return L.finito()
    return foglio._al_sicuro(fatto)


def detto(come: dict) -> str:
    """«di giallo», «le scritte in rosso», «in grassetto»."""
    nome = str(come.get("nome") or "")
    pezzi = [f"le scritte in {nome}"] if come.get("penna") else ["senza colore di sfondo"] if come.get("fondo") == "" else [f"sfondo {nome}"] if come.get("fondo") else []
    if "grassetto" in come:
        pezzi.append("in grassetto" if come["grassetto"] else "senza grassetto")
    return " e ".join(pezzi)


def racconto(r: dict, dove: str, farei: bool = False) -> str:
    from .nel_foglio import _lasciate, _quante, _righe   # solo qui: e' lui che chiama questo
    righe, solo = list(r.get("righe") or []), str(r.get("che_caselle") or "")
    nel, che = f"{dove}, foglio «{r.get('foglio')}»", detto(r.get("colore") or {})
    quali = solo if solo.startswith(("la ", "le ")) else _quante(len(righe), "riga", "righe") + f" ({_righe(righe)})" + (f", {solo}" if solo else "")
    if farei:
        return f"{nel}: {quali}, {che}"
    dette = [] if solo.startswith(("la ", "le ")) else [f"- riga {n}: {str(x)[:200]}" for n, x in zip(righe, r.get("dopo") or [])]
    return f"Colorate in {nel}, riletto: {quali}, {che}. Quello che c'e' scritto non e' cambiato." + ("\n" + "\n".join(dette[:40]) if dette else "") + (
        f"\n(e altre {len(righe) - len(dette)} righe)" if dette and len(righe) > len(dette) else "") + _lasciate(r.get("lasciate"))
