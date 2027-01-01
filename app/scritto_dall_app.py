"""Un documento dell'utente che ha rifatto l'app, con le regole scritte in un programma: si mette al suo posto sempre nello stesso modo (1/1/2027).

Lo usano bibliografia_in_ordine.py e dare_del_lei.py. Il lavoro pronto e' un dizionario: {"dove": il documento letto, "in": dove va quello nuovo, "resta": quello di prima non si tocca, "fatto": "" o dov'e' finito}.
- chiamata(), e_pronto():  la chiamata corta che l'AI deve solo ripetere;
- stesso():                 questa chiamata parla proprio di quel documento?
- metti():                  lo scrive, coi permessi e i controlli di tutti gli altri file, e dice com'e' andata;
- ritira():                 la promessa con la chiamata corta non vale piu'.
Sta sul server."""
from __future__ import annotations

import base64
import re

from . import estranei, originale_resta, ragionamento
from .quale_riga import liscio

PRONTO = "PRONTO"
TIPI = (".docx", ".docm", ".odt", ".txt", ".md")
DI_TESTO = (".txt", ".md")


def lavoro(dove: str, chiesto, **altro) -> dict:
    resta = originale_resta.vuole(chiesto)
    return {"dove": dove, "in": originale_resta.nuovo(dove) if resta else dove, "resta": resta, "fatto": "", **altro}


def _file(a: dict) -> str:
    f = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    return next((str(x) for x in f if x), "")


def _corto(p) -> str:
    return liscio(originale_resta.solo(p))


def chiamata(c: dict) -> tuple[str, dict]:
    """Senza «sostituisci»: e' una modifica dentro a quel documento, come cambia_testo, e se l'AI risponde senza farla la fa l'app (al_posto_suo._innocua)."""
    return "pc_file_cambia", {"azione": "scrivi", "file": [c["in"]], "testo": PRONTO}


def e_pronto(azione: str, a: dict) -> bool:
    return azione == "scrivi" and "dati" not in a and bool(re.fullmatch(rf"\W*{PRONTO}\W*", str(a.get("testo") or "").strip()[:40]))


def stesso(c: dict, a: dict) -> bool:
    """E' quel documento, o quello nuovo che nasce da lui («lettera (2).docx», «lettera (versione nuova).docx»)."""
    senza = lambda p: re.sub(r"(?: \((?:\d{1,2}|versione nuova|copia)\)|[ _-]{1,3}(?:al lei|con il lei|in ordine|corrett[ao]|nuov[ao]|copia))?(\.\w{2,5})?$", "", _corto(p))  # noqa: E731
    return bool(_file(a)) and senza(_file(a)) == senza(c["dove"])


def senza_chiedere(stato: dict, sopra: bool) -> bool:
    """Cambiare quel file l'ha chiesto lui, e quello di prima si riprende: in Auto non si richiede, come per cambia_testo. In Manuale e «Accetta modifiche» la domanda resta."""
    return bool(sopra) and stato.get("modo") == "auto" and not estranei.solo_leggere(stato)


def ritira(stato: dict, c: dict) -> None:
    for k in ("da_fare_lei", "manca_di_sicuro", "date_pronte"):
        if stato.get(k):
            stato[k] = [x for x in stato[k] if not (x[1].get("testo") == PRONTO and _corto(_file(x[1])) == _corto(c["in"]))]


async def metti(stato: dict, c: dict, a: dict, dove: str, nuovo: bytes, esegui) -> tuple[str, str]:
    """(l'esito, il perche' se non e' andata). esegui: _esegui_file di ai_router."""
    detta = _file(a) or c["in"]
    if c["resta"] and _corto(detta) == _corto(dove):
        detta = c["in"]
    if not c["resta"] and not e_pronto(str(a.get("azione") or ""), a):   # l'aveva scritto lei, a modo suo, magari in una copia che nessuno ha chiesto
        detta = dove
    if detta.rpartition(".")[2].lower() != dove.rpartition(".")[2].lower():
        detta = c["in"]
    if not re.search(r"[\\/]", detta):
        detta = re.sub(r"[^\\/]+$", "", dove) + detta
    sopra = _corto(detta) == _corto(dove)
    messo, suoi = {"azione": "scrivi", "file": [detta], **({"sostituisci": True} if sopra else {})}, {}
    if dove.lower().endswith(DI_TESTO):
        messo["testo"] = nuovo.decode("utf-8")
    else:
        suoi = {"dati": base64.b64encode(nuovo).decode()}
    stato["gia_permessi"] = senza_chiedere(stato, sopra)
    try:
        esito = await esegui(stato, "pc_file_cambia", messo, pronto=True, suoi=suoi)
    finally:
        stato.pop("gia_permessi", None)
    if no := ragionamento.fallito("pc_file_cambia", esito):
        c["fatto"] = ""
        return esito, no
    c["fatto"] = detta
    ritira(stato, c)
    return esito + (f" «{originale_resta.solo(dove)}» non e' stato toccato." if not sopra else ""), ""
