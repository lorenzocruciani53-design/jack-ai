"""Jack ricontrolla un progetto anche se nessuno apre la sua pagina.

Quando si parla di un progetto in una sua chat, il progetto entra in una coda; mezz'ora dopo l'ultimo messaggio Jack lo ricontrolla. Se trova un
errore nuovo e sicuro lo dice (proattivo.py: al massimo un messaggio al giorno, mai di notte), se no resta zitto.

I controlli costano richieste alle AI gratuite, che sono di tutti: uno al giorno per progetto, mai oltre la meta' di quelli della persona (gli
altri restano per quando li chiede lei), e un tetto per tutto Jack. Un progetto col PIN non si tocca. Si spegne in Impostazioni › Notifiche.
"""
from __future__ import annotations

import asyncio
import hashlib
import sys
import threading
import time

from . import piani, preferenze, progetti_controllo as controllo, progetti_vivi as vivi, storage

RIGA = "~progetti-attesa"  # la coda sta anche nel database: un riavvio non la perde
QUIETE = 30 * 60           # secondi dall'ultimo messaggio
VECCHIA = 3 * 86400        # dopo tre giorni che non si riesce, basta: si guarda quando apre la pagina
PER_GIRO, AL_GIORNO = 4, 30
_CODA: dict[str, list] = {}  # pid -> [utente, quando]
_SERRATURA = threading.Lock()
_letta = False
_fatti = ["", 0]


def _vuole(user: str) -> bool:
    p = preferenze.ottieni(user)
    return bool(p.get("proattivo", True) and p.get("pro_progetti", True))


def _carica() -> None:
    global _letta
    if not _letta:
        salvata = preferenze.interni(RIGA).get("_coda") or {}
        with _SERRATURA:
            for pid, v in salvata.items():
                _CODA.setdefault(pid, list(v))
            _letta = True


def _scrivi() -> None:
    with _SERRATURA:
        coda = {k: list(v) for k, v in list(_CODA.items())[-2000:]}
    preferenze.aggiorna_interni(RIGA, lambda d: d.__setitem__("_coda", coda))


def segna(user: str, pid: str) -> None:
    """Un messaggio in una chat del progetto. A ogni messaggio cambia solo l'ora, in memoria: il database si scrive quando entra in coda."""
    with _SERRATURA:
        if pid in _CODA:
            _CODA[pid] = [user, int(time.time())]
            return
    _carica()
    if not _vuole(user):
        return
    with _SERRATURA:
        _CODA[pid] = [user, int(time.time())]
    _scrivi()


def _togli(pid: str) -> None:
    with _SERRATURA:
        _CODA.pop(pid, None)


def _si_puo(user: str, pid: str) -> tuple[str, dict | None]:
    """(«via» = non serve piu', «dopo» = non adesso, «si»), il progetto."""
    p = storage.ottieni_progetto(user, pid)
    if not p or p.get("locked") or not _vuole(user):
        return "via", None
    dati = vivi.leggi(pid)
    if not controllo.serve(user, p, dati):
        return "via", None
    oggi, usati = piani._oggi(), preferenze.interni(user).get("_controlli") or ["", 0]
    if dati.get("_solo") == oggi or usati[0] == oggi and usati[1] > vivi.CONTROLLI[piani.piano_di(user)] // 2:
        return "dopo", None
    return "si", p


async def giro(adesso: float | None = None) -> int:
    """Una passata sulla coda. Quanti progetti ha controllato."""
    await asyncio.to_thread(_carica)
    adesso, oggi, fatti, cambiata = adesso or time.time(), piani._oggi(), 0, False
    if _fatti[0] != oggi:
        _fatti[:] = [oggi, 0]
    for pid, (user, quando) in sorted(_CODA.items(), key=lambda v: v[1][1]):
        if adesso - quando < QUIETE or controllo.al_lavoro(pid):
            continue
        if fatti >= PER_GIRO or _fatti[1] >= AL_GIORNO:
            break
        try:
            come, p = await asyncio.to_thread(_si_puo, user, pid) if adesso - quando < VECCHIA else ("via", None)
            if come == "si":
                fatti, _fatti[1] = fatti + 1, _fatti[1] + 1
                come = "via" if await _controlla(user, p) else "dopo"
            if come == "via" and (_CODA.get(pid) or [0, 0])[1] == quando:  # ne ha riparlato intanto: resta in coda
                _togli(pid)
                cambiata = True
        except Exception as exc:  # noqa: BLE001 - un progetto che va storto non ferma gli altri
            print(f"[progetti] da solo, {pid}: {exc!r}", file=sys.stderr)
    if cambiata:
        await asyncio.to_thread(_scrivi)
    return fatti


async def _controlla(user: str, p: dict) -> bool:
    """Falso se le AI non hanno risposto: si riprova al giro dopo."""
    pid = p["id"]
    prima = {x["id"] for x in (await asyncio.to_thread(vivi.leggi, pid)).get("_trovati") or []}
    lingua = (await asyncio.to_thread(preferenze.ottieni, user)).get("lingua_app") or "it"
    controllo.avvia(user, p, lingua if lingua in preferenze.LINGUE else "it")
    while controllo.al_lavoro(pid):
        await asyncio.sleep(0.05 if controllo.ATTESA < 5 else 1)
    if controllo.esito(pid) == "ai":
        return False
    if not await asyncio.to_thread(storage.ottieni_progetto, user, pid):  # eliminato intanto: la sua riga non deve rinascere
        return True
    await asyncio.to_thread(vivi.cambia, pid, lambda d: d.__setitem__("_solo", piani._oggi()))
    nuovi = [x["id"] for x in (await asyncio.to_thread(vivi.leggi, pid)).get("_trovati") or [] if x["id"] not in prima and not x.get("dubbio")]
    if nuovi:
        await asyncio.to_thread(_annota, user, pid, nuovi)
        from . import proattivo
        proattivo._RIPOSO.pop(user, None)  # c'e' una cosa nuova da dire: al prossimo giro lo si guarda
    return True


def _annota(user: str, pid: str, ids: list[str]) -> None:
    def dentro(d: dict) -> None:
        tutti = {k: v for k, v in (d.get("_progetti_novita") or {}).items() if k != pid}
        if ids:
            tutti[pid] = ids[:6]
        if tutti or "_progetti_novita" in d:
            d["_progetti_novita"] = dict(list(tutti.items())[-20:])
    if ids or pid in (preferenze.interni(user).get("_progetti_novita") or {}):
        preferenze.aggiorna_interni(user, dentro)


def scorda(user: str, pid: str) -> None:
    """Il progetto e' stato eliminato."""
    _togli(pid)
    _annota(user, pid, [])


def da_dire(user: str, interni: dict, gia: set[str]) -> dict | None:
    """Un errore trovato da solo e non ancora visto: {pid, progetto, titolo, segno}."""
    for pid, ids in (interni.get("_progetti_novita") or {}).items():
        p = storage.ottieni_progetto(user, pid)
        if not p or p.get("locked"):  # in una notifica non se ne parla
            continue
        dati = vivi.leggi(pid)
        visti = {v[0] for v in (dati.get("_visto") or {}).get("trovati") or []}
        for x in dati.get("_trovati") or []:
            segno = hashlib.sha256(f"trovato|{pid}|{x['id']}".encode()).hexdigest()[:12]
            if x["id"] in ids and x["id"] not in visti and not x.get("dubbio") and segno not in gia:
                return {"pid": pid, "progetto": p["name"], "titolo": x["titolo"], "segno": segno}
    return None
