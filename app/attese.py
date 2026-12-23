"""«Jack ha bisogno di te»: quando Jack, a meta' di un lavoro, ha bisogno dell'utente (un permesso, il PIN del PC, una
scelta come la qualita' di un disegno).

Prima la scheda compariva solo nella pagina che aveva scritto il messaggio: col telefono bloccato, o con Jack aperto altrove,
nessuno la vedeva e dopo cinque minuti scadeva in silenzio (23/12/2026: «sospende il telefono, mi manda una notifica,
Jack serve il tuo intervento, clicco, mi entra nella chat e ci sta il quiz»). Adesso ogni scheda:
- arriva su tutte le pagine aperte (diretta.py) e si ritrova riaprendo la chat (/api/chat/in-corso, «attese»);
- se entro pochi secondi nessuno l'ha davanti parte una notifica, che apre proprio quella chat; se il lavoro e' fermo ad
  aspettare, una seconda dopo un minuto e mezzo;
- se Jack sta usando lo schermo del PC compare anche li' sopra, nella cornice, e si risponde li' (cornice_domanda.py);
- con la risposta data da un dispositivo si chiude da sola sugli altri.

Due modi: le schede che fermano il lavoro (permessi e PIN, collegamento_pc.py) e le scelte che non lo fermano (chiedi): Jack
intanto va avanti con la risposta consigliata e, se l'utente sceglie altro, cambia in corsa.
Tutto in memoria, come le risposte in corso: il server ha un processo solo.
"""
from __future__ import annotations

import asyncio
import json
import re
import secrets
import sys
import time

from . import diretta, lingue, push, sono_io

PRIMA = 5          # secondi prima della notifica: chi ha la chat davanti la scheda l'ha gia' vista
SECONDA = 90       # il lavoro e' fermo ad aspettare: una seconda notifica, poi basta
MAX_APERTE = 200   # tra tutti gli utenti: oltre, le piu' vecchie si lasciano andare

TITOLO = "Jack ha bisogno di te"
# Sulla schermata bloccata si legge di cosa si tratta, mai il contenuto (messaggi, comandi, nomi): la chat puo' avere il PIN.
_CORPI = {
    "schermo": "Posso usare mouse e tastiera del PC?",
    "comando": "Mi serve il tuo sì per eseguire un comando.",
    "file": "Mi serve il tuo sì per cambiare un file.",
    "sistema": "Mi serve il tuo sì per cambiare un'impostazione del PC.",
    "messaggio": "Mi serve il tuo sì per mandare un messaggio.",
    "accendi": "Posso accendere il PC?",
    "connettore": "Mi serve il tuo sì per usare un'app collegata.",
    "estraneo": "Mi serve il tuo sì per una cosa che non mi hai chiesto tu.",
    "elimina": "Mi serve il tuo sì per eliminare delle chat.",
    "accesso-pc": "Serve il PIN per entrare nel PC.",
    "scelta": "Ho una domanda sul lavoro che sto facendo.",
}

# La stessa domanda sopra lo schermo del PC mentre Jack lo sta usando (cornice_domanda.py): stesse parole e stessi pulsanti della
# scheda in chat (jackcode.js), gia' tradotti.
_SI = {"comando": "Esegui", "messaggio": "Manda", "accendi": "Accendi", "elimina": "Elimina"}


def _titolo(lin: str, quale: str, d: dict) -> str:
    """Di che permesso si tratta. «» se e' di un tipo che qui non si conosce."""
    tr, pc = lingue.tr, str(d.get("pc") or "")
    if quale == "messaggio":
        return f"{tr(lin, 'Jack vuole mandare un messaggio a')} {d['a']}" if d.get("a") else tr(lin, "Jack vuole mandare un messaggio")
    if quale == "connettore":
        azione = d.get("azione") or "usare un'app"
        intera, app = tr(lin, f"Jack vuole {azione} con"), d.get("dove") or tr(lin, "un'app collegata")
        return f"{intera if lin == 'it' or intera != f'Jack vuole {azione} con' else tr(lin, 'Jack vuole {} con', tr(lin, azione))} {app}"
    if quale == "estraneo":  # una cosa letta in un testo di altri: perche' la chiede sta in «avviso»
        frase = f"Jack vuole {d.get('azione')}"
        return tr(lin, frase) if d.get("azione") else ""
    if quale == "elimina":
        n = int(d.get("quante") or 0)
        return f"{tr(lin, 'Jack vuole eliminare')} {n} {'chat' if n == 1 else tr(lin, str(d.get('cosa') or 'chat'))}"
    if quale == "file":
        return tr(lin, "Jack vuole cambiare un file{}", "").rstrip(" :：")
    inizio = {"schermo": tr(lin, "Jack vuole usare mouse e tastiera di"), "sistema": tr(lin, "Jack vuole cambiare un'impostazione di"),
              "comando": tr(lin, "Jack vuole eseguire un comando su"), "accendi": tr(lin, "Jack vuole accendere")}.get(quale)
    return f"{inizio} {pc}" if inizio else ""


def _dal_codice(lin: str, frase: str) -> str:
    """Un avviso scritto dal codice, anche gia' riempito («la mail è di…»), nella lingua dell'app. Quello che scrive Jack resta com'e'."""
    from .connettori_strumenti import _ALTROVE
    if m := re.fullmatch(re.escape(_ALTROVE).replace(r"\{\}", "(.+)"), frase, re.S):
        return lingue.tr(lin, _ALTROVE, m[1])
    return frase if "{" in frase else lingue.tr(lin, frase)


def per_schermo(voce: dict, lin: str = "it") -> dict | None:
    """La scheda in parole e pulsanti, per la cornice. None: li' non si puo' chiedere (il PIN del PC)."""
    d, tipo = voce["dati"], voce["tipo"]
    if tipo not in ("consenso", "scelta"):
        return None
    tr = lingue.tr
    if any(ord(c) > 0x52F and not 0x1E00 <= ord(c) < 0x2000 for c in tr(lin, "Jack ha bisogno di te") if c.isalpha()):
        lin = "en"  # la cornice disegna le lettere latine, greche e cirilliche: per le altre lingue, l'inglese
    parole = {"testa": tr(lin, "Jack ha bisogno di te"), "avanti": tr(lin, "Una domanda, intanto vado avanti"),
              "generica": tr(lin, "Ho una domanda per te: aprila nella chat per rispondermi."),
              "lungo": tr(lin, "Qui non ci sta tutto: leggilo e decidi dalla chat."),
              "finto": tr(lin, "Vale solo un clic fatto a mano"), "si": tr(lin, "Va bene"), "no": tr(lin, "Va bene, non lo faccio"),
              "consigliata": tr(lin, "Consigliata"), "quante": tr(lin, "{} di {}", "{}", "{}")}
    fuori = {"id": voce["id"], "ferma": voce["ferma"], "parole": parole}
    if voce["privata"]:  # la chat ha il PIN: che cosa chiede si legge solo aprendola
        return {**fuori, "titolo": parole["generica"], "pulsanti": []}
    if tipo == "scelta":
        return {**fuori, "titolo": tr(lin, str(d.get("titolo") or "")), "pulsanti": [
            {"v": o.get("v"), "t": tr(lin, str(o.get("t") or "")), "n": tr(lin, str(o.get("n") or "")),
             "stile": "consigliata" if o.get("v") == d.get("consigliata") else ""} for o in d.get("opzioni") or []]}
    quale = str(d.get("tipo") or "")
    titolo = _titolo(lin, quale, d)
    if not titolo:  # un permesso nuovo che qui non si sa spiegare: si decide dalla chat
        return {**fuori, "titolo": parole["generica"], "pulsanti": []}
    pericoloso, messaggio = d.get("rischio") == "pericoloso", quale == "messaggio"
    testo = "" if quale in ("schermo", "accendi") else str(d.get("comando") or "")
    if quale == "elimina":
        testo = "\n".join([str(t) for t in d.get("titoli") or []] + ([tr(lin, "… e altre {}", d["altre"])] if d.get("altre") else []))
    pulsanti = [{"v": "si", "t": tr(lin, _SI.get(quale, "Consenti")), "stile": "pericolo" if pericoloso else "primario"}, {"v": "no", "t": tr(lin, "No")}]
    if messaggio and d.get("sempre_a"):
        pulsanti.append({"v": "sempre", "t": tr(lin, "Sempre a {}", str(d["sempre_a"])[:24])})
    elif not (pericoloso or messaggio or d.get("una_volta")):
        pulsanti.append({"v": "sempre", "t": tr(lin, "Sempre in questa chat")})
    rischio = "" if not pericoloso else (tr(lin, "Eliminate, non si possono più recuperare.") if quale == "elimina"
                                         else tr(lin, "Può cancellare o cambiare cose nell'app.") if quale == "connettore"
                                         else tr(lin, "Comando pericoloso: può cancellare o cambiare molte cose."))
    dove = ((d.get("pc"), d.get("app")) if messaggio else () if quale == "schermo"
            else (d.get("pc") if quale == "file" and d.get("pc") != "Jack online" else "", d.get("cartella")))
    return {**fuori, "titolo": titolo, "testo": testo, "mono": quale in ("comando", "file", "sistema"),
            "perche": _dal_codice(lin, str(d.get("perche") or "")), "avviso": _dal_codice(lin, str(d.get("avviso") or "")),
            "dove": " · ".join(str(x) for x in dove if x), "rischio": rischio, "pulsanti": pulsanti}


async def _sullo_schermo(voce: dict) -> None:
    from . import collegamento_pc  # qui: collegamento_pc usa questo modulo
    if voce["tipo"] not in ("consenso", "scelta") or not collegamento_pc.ha_una_cornice(voce["utente"]):
        return

    async def risposto(valore: str) -> None:
        if voce["tipo"] == "consenso":
            collegamento_pc.rispondi_consenso(voce["utente"], voce["id"], valore)
        else:
            _in_sottofondo(rispondi(voce["utente"], voce["id"], valore))  # chiude la scheda, e con lei questo lavoro
    try:
        lin, di = await asyncio.gather(asyncio.to_thread(lingue.di, voce["utente"]),
                                       asyncio.to_thread(collegamento_pc.pc_del_consenso, voce["utente"], voce["id"]))
        domanda = per_schermo(voce, lin)
        if domanda and voce["id"] in _APERTE:  # «Jack online»: un progetto che sta sul server, non un computer
            await collegamento_pc.domanda_sullo_schermo(voce["utente"], domanda, risposto, "" if di == "Jack online" else di, voce["chi"])
    except Exception as exc:  # noqa: BLE001 - resta la scheda in chat
        print(f"[attese] domanda non arrivata sullo schermo: {exc!r}", file=sys.stderr)


def di_nuovo(utente: str) -> None:
    """Un PC si e' appena (ri)collegato: le domande ancora aperte tornano anche sul suo schermo."""
    for voce in [v for v in _APERTE.values() if v["utente"] == utente]:
        if not voce.get("schermo") or voce["schermo"].done():
            voce["schermo"] = _in_sottofondo(_sullo_schermo(voce))


_APERTE: dict[str, dict] = {}
_LAVORI: set = set()


def _corpo(tipo: str, dati: dict) -> str:
    if tipo == "scelta":
        return str(dati.get("avviso") or _CORPI["scelta"])[:160]
    return _CORPI.get(tipo if tipo != "consenso" else str(dati.get("tipo") or ""), _CORPI["comando"])


def _in_sottofondo(coro) -> asyncio.Task | None:
    try:
        lavoro = asyncio.get_running_loop().create_task(coro)
    except RuntimeError:  # fuori dal server (prove, lavori senza loop): niente notifica
        coro.close()
        return None
    _LAVORI.add(lavoro)
    lavoro.add_done_callback(_LAVORI.discard)
    return lavoro


def apri(utente: str, chat: str, tipo: str, dato, *, url: str = "/chat", privata: bool = False) -> None:
    """Una scheda appena mandata alla pagina che ha scritto (evento «consenso», «accesso-pc» o «scelta»): da qui va anche
    alle altre, si ricorda per chi riapre la chat e, se nessuno la guarda, diventa una notifica."""
    try:
        dati = json.loads(dato) if isinstance(dato, str) else dict(dato)
    except (TypeError, ValueError):
        return
    chiave = str(dati.get("id") or "")
    if not chiave or not utente or chiave in _APERTE:
        return
    while len(_APERTE) >= MAX_APERTE:
        chiudi(next(iter(_APERTE)))
    voce = {"id": chiave, "utente": utente, "chat": chat, "tipo": tipo, "dati": dati, "url": url, "privata": privata,
            "vista": False, "dal": time.time(), "ferma": tipo != "scelta", "chi": sono_io.nuovo()}
    _APERTE[chiave] = voce
    diretta.attesa(utente, chat, {"t": "attesa", "c": chat, "k": tipo, "url": url, "id": chiave,
                                  **({} if privata else {"d": dati})})
    voce["timer"] = _in_sottofondo(_avvisa(voce))
    voce["schermo"] = _in_sottofondo(_sullo_schermo(voce))


async def _avvisa(voce: dict) -> None:
    await asyncio.sleep(PRIMA)
    if voce["vista"] or voce["id"] not in _APERTE:
        return
    await _notifica(voce)
    if voce["ferma"]:
        await asyncio.sleep(max(0, SECONDA - PRIMA))
        if not voce["vista"] and voce["id"] in _APERTE:
            await _notifica(voce)


async def _notifica(voce: dict) -> None:
    corpo = _CORPI["scelta"] if voce["privata"] and voce["tipo"] == "scelta" else _corpo(voce["tipo"], voce["dati"])
    try:
        await asyncio.to_thread(push.manda, voce["utente"], TITOLO, corpo, voce["url"], {"tag": "jack-attesa"})
        voce["notificata"] = True
    except Exception as exc:  # noqa: BLE001 - una notifica non riuscita non ferma il lavoro
        print(f"[attese] notifica non mandata: {exc!r}", file=sys.stderr)


def vista(utente: str, chiave: str) -> bool:
    """Una pagina ce l'ha davanti a qualcuno: la notifica non serve."""
    voce = _APERTE.get(str(chiave or ""))
    if not voce or voce["utente"] != utente:
        return False
    voce["vista"] = True
    return True


def chiudi(chiave: str, esito: str = "scaduta") -> None:
    """Risposta data, scaduta o non serve piu': la scheda si chiude dappertutto."""
    voce = _APERTE.pop(str(chiave or ""), None)
    if not voce:
        return
    for lavoro in (voce.get("timer"), voce.get("schermo")):
        if lavoro and not lavoro.done():
            lavoro.cancel()
    diretta.attesa(voce["utente"], voce["chat"], {"t": "attesa-chiusa", "c": voce["chat"], "id": voce["id"], "esito": esito},
                   a_tutte=True)


def fine(utente: str, chat: str) -> None:
    """La risposta di quella chat e' finita (o fermata): le schede rimaste aperte non servono piu'."""
    for chiave in [k for k, v in _APERTE.items() if v["utente"] == utente and v["chat"] == chat]:
        chiudi(chiave, "finita")


def di(utente: str, chat: str) -> list[dict]:
    """Le schede aperte di una chat, per chi la apre adesso (chi chiama ha gia' controllato il PIN)."""
    return [{"k": v["tipo"], "d": v["dati"]} for v in _APERTE.values() if v["utente"] == utente and v["chat"] == chat]


def in_attesa(utente: str) -> list[dict]:
    """Le chat che aspettano l'utente, per il segno nell'elenco: niente contenuti."""
    return [{"c": v["chat"], "id": v["id"], "k": v["tipo"], "url": v["url"]} for v in _APERTE.values() if v["utente"] == utente]


# ------------------------------------------------------------------ scelte che non fermano il lavoro

def chiedi(avvisa, dati: dict, quando_sceglie) -> str:
    """Una domanda con i pulsanti mentre il lavoro va avanti. avvisa(json) la manda alla pagina (evento «scelta»);
    quando_sceglie(valore) si chiama con la risposta. dati: titolo, nota, opzioni [{v, t, n}], consigliata, avviso (la frase della
    notifica). Torna l'id, per chiuderla."""
    chiave = secrets.token_urlsafe(9)
    avvisa(json.dumps({"id": chiave, **dati}, ensure_ascii=False))
    voce = _APERTE.get(chiave)
    if voce:
        voce["risposta"] = quando_sceglie
    return chiave


async def rispondi(utente: str, chiave: str, valore: str) -> bool:
    """La scelta fatta coi pulsanti. False: scaduta, di un altro, o un valore che non c'e' tra le opzioni."""
    voce = _APERTE.get(str(chiave or ""))
    if not voce or voce["utente"] != utente or voce["tipo"] != "scelta" or not voce.get("risposta"):
        return False
    if valore not in {str(o.get("v")) for o in voce["dati"].get("opzioni") or []}:
        return False
    fai = voce.pop("risposta")
    chiudi(voce["id"], valore)
    try:
        await fai(valore)
    except Exception as exc:  # noqa: BLE001 - il PC non risponde: il lavoro resta com'era
        print(f"[attese] scelta non applicata: {exc!r}", file=sys.stderr)
        return False
    return True


async def rispondi_a_parole(utente: str, chat: str, argomento: str, valore: str) -> bool:
    """La stessa scelta scritta nella casella («fai veloce») invece che toccata."""
    for voce in list(_APERTE.values()):
        if voce["utente"] == utente and voce["dati"].get("argomento") == argomento and (not chat or voce["chat"] == chat):
            return await rispondi(utente, voce["id"], valore)
    return False
