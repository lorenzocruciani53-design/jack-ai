"""Jack per la famiglia: un gruppo di account (fino a 8) con liste in comune (spesa, cose da fare, impegni).
Gianluca aggiunge il latte e lo vedi anche tu; «ricorda a tutti la cena di domenica» arriva a ognuno.

Si entra con un link firmato (Impostazioni › Famiglia › Invita). Nel gruppo si vedono solo le liste e i nomi:
chat, memoria e tutto il resto restano di ognuno. Il gruppo sta nell'archivio dei file (come il registro);
ogni account ricorda in quale famiglia e' (preferenze interne, «_famiglia»)."""
from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import datetime, timezone

from itsdangerous import BadSignature, URLSafeSerializer

from . import config, media, preferenze, promemoria, users

MAX_MEMBRI = 8
MAX_VOCI = 300
LISTE = {"spesa": "Spesa", "cose": "Cose da fare", "impegni": "Impegni"}
_serratura = threading.Lock()


def _firma() -> URLSafeSerializer:
    return URLSafeSerializer(config.SECRET_KEY, salt="jack-famiglia")


def _mid(fid: str) -> str:
    return "fam" + fid


def _leggi(fid: str) -> dict | None:
    if not fid:
        return None
    trovato = media._ottieni_backend().ottieni(_mid(fid))
    if not trovato:
        return None
    try:
        dati = json.loads(trovato[1].decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    return dati if isinstance(dati, dict) else None


def _scrivi(fam: dict) -> None:
    corpo = json.dumps(fam, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    media._ottieni_backend().salva(fam["creata_da"], "application/json", corpo, media_id=_mid(fam["id"]))


def di(username: str) -> dict | None:
    """La famiglia dell'utente (None se non ne ha, o se nel frattempo ne e' stato tolto)."""
    fam = _leggi(preferenze.interni(username).get("_famiglia") or "")
    return fam if fam and username in fam.get("membri", []) else None


def _nome(username: str) -> str:
    """Il nome con cui Jack chiama la persona, o la prima parte dell'email."""
    nome = (preferenze.ottieni(username).get("nome_preferito") or "").strip()
    if not nome:
        u = users.ottieni_utente(username) or {}
        nome = (u.get("email") or username).split("@")[0].replace(".", " ").title()
    return nome[:30] or username


def crea(username: str, nome: str) -> dict:
    if di(username):
        raise ValueError("Sei già in una famiglia: esci prima di crearne un'altra.")
    nome = " ".join(str(nome or "").split())[:40] or "Famiglia"
    fam = {"id": uuid.uuid4().hex[:16], "nome": nome, "creata_da": username, "membri": [username],
           "liste": {k: [] for k in LISTE}, "creata": datetime.now(timezone.utc).isoformat()}
    with _serratura:
        _scrivi(fam)
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_famiglia", fam["id"]))
    return fam


def link_invito(base: str, username: str) -> str:
    fam = di(username)
    if not fam:
        raise ValueError("Non sei in una famiglia.")
    return f"{base.rstrip('/')}/chat?famiglia={_firma().dumps(fam['id'])}"


def anteprima(codice: str) -> dict | None:
    try:
        fid = _firma().loads(codice)
    except BadSignature:
        return None
    fam = _leggi(str(fid))
    if not fam:
        return None
    return {"nome": fam["nome"], "da": _nome(fam["creata_da"]), "membri": len(fam["membri"])}


def entra(username: str, codice: str) -> dict:
    try:
        fid = str(_firma().loads(codice))
    except BadSignature as exc:
        raise ValueError("Link non valido.") from exc
    attuale = di(username)
    if attuale and attuale["id"] == fid:
        return attuale
    if attuale:
        raise ValueError(f"Sei già nella famiglia «{attuale['nome']}»: esci prima da quella.")
    with _serratura:
        fam = _leggi(fid)
        if not fam:
            raise ValueError("Questa famiglia non c'è più.")
        if len(fam["membri"]) >= MAX_MEMBRI:
            raise ValueError(f"La famiglia è piena (massimo {MAX_MEMBRI}).")
        fam["membri"].append(username)
        _scrivi(fam)
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_famiglia", fid))
    return fam


def esci(username: str) -> None:
    fam = di(username)
    preferenze.aggiorna_interni(username, lambda d: d.pop("_famiglia", None))
    if not fam:
        return
    with _serratura:
        fam = _leggi(fam["id"]) or fam
        fam["membri"] = [m for m in fam["membri"] if m != username]
        if fam["membri"]:
            if fam["creata_da"] == username:  # chi resta tiene la famiglia
                fam["creata_da"] = fam["membri"][0]
            _scrivi(fam)
        else:
            media._ottieni_backend().elimina([_mid(fam["id"])])


def vista(username: str) -> dict | None:
    """Per la pagina: nome, membri (con il nome), liste."""
    fam = di(username)
    if not fam:
        return None
    return {"nome": fam["nome"], "membri": [{"nome": _nome(m), "io": m == username} for m in fam["membri"]],
            "liste": {k: fam["liste"].get(k, []) for k in LISTE}, "titoli": LISTE}


def modifica(username: str, azione: str, lista: str = "spesa", voci=None, ids=None, quando: str = "") -> dict:
    """aggiungi (voci: testi) | spunta / togli (ids o testi) | svuota (le spuntate). Ritorna la lista aggiornata."""
    if lista not in LISTE:
        raise ValueError("Lista sconosciuta: spesa, cose o impegni.")
    fam = di(username)
    if not fam:
        raise ValueError("Non sei in una famiglia: creala in Impostazioni › Famiglia.")
    chi = _nome(username)
    with _serratura:
        fam = _leggi(fam["id"]) or fam
        voci_lista = fam["liste"].setdefault(lista, [])
        cercate = {str(x).strip().lower() for x in (ids or [])} | {str(x).strip().lower() for x in (voci or [])}
        tocca = lambda v: v["id"] in cercate or v["testo"].lower() in cercate
        if azione == "aggiungi":
            for testo in [str(x) for x in (voci or [])][:30]:
                testo = " ".join(testo.split())[:150]
                if testo and not any(v["testo"].lower() == testo.lower() and not v["fatto"] for v in voci_lista):
                    voci_lista.append({"id": uuid.uuid4().hex[:6], "testo": testo, "fatto": False, "chi": chi,
                                       "quando": (quando or "")[:16]})
            del voci_lista[:-MAX_VOCI]
        elif azione == "spunta":
            for v in voci_lista:
                if tocca(v):
                    v["fatto"] = not v["fatto"] if ids and not voci else True
        elif azione == "togli":
            fam["liste"][lista] = voci_lista = [v for v in voci_lista if not tocca(v)]
        elif azione == "svuota":
            fam["liste"][lista] = voci_lista = [v for v in voci_lista if not v["fatto"]]
        else:
            raise ValueError("Azione sconosciuta.")
        _scrivi(fam)
    return {"lista": lista, "voci": voci_lista}


def ricorda_a_tutti(username: str, testo: str, quando: str) -> int:
    fam = di(username)
    if not fam:
        raise ValueError("Non sei in una famiglia.")
    testo = f"👪 {_nome(username)}: " + " ".join(str(testo or "").split())[:180]
    fatti = 0
    for m in fam["membri"]:
        try:
            promemoria.crea(m, testo, quando)
            fatti += 1
        except ValueError as exc:
            if m == username:
                raise
            print(f"[famiglia] promemoria per un membro non creato: {exc}")
    return fatti


def per_jack(username: str) -> str:
    """Una riga per le istruzioni: Jack sa che c'e' una famiglia (senza leggere le liste a ogni messaggio)."""
    fam = di(username)
    if not fam:
        return ""
    return (f"\nL'utente è nella famiglia «{fam['nome']}» ({len(fam['membri'])} persone) con liste in comune "
            "(spesa, cose da fare, impegni): usa lo strumento famiglia per leggerle e cambiarle, ricorda_a_tutti "
            "per un promemoria a tutti.\n")


# --- strumenti per Jack ------------------------------------------------------------------------------------
STRUMENTI = [
    {"type": "function", "function": {
        "name": "famiglia",
        "description": ("Le liste in comune con la famiglia (spesa, cose da fare, impegni): le vedono e le cambiano tutti. "
                        "«aggiungi il latte alla spesa» → aggiungi; «cosa manca?» → leggi; «preso il latte» → spunta; "
                        "svuota toglie le spuntate."),
        "parameters": {"type": "object", "properties": {
            "azione": {"type": "string", "enum": ["leggi", "aggiungi", "spunta", "togli", "svuota"]},
            "lista": {"type": "string", "enum": list(LISTE)},
            "voci": {"type": "array", "items": {"type": "string"}, "description": "testi delle voci"},
            "quando": {"type": "string", "description": "per gli impegni: AAAA-MM-GG HH:MM"}},
            "required": ["azione"]}}},
    {"type": "function", "function": {
        "name": "ricorda_a_tutti",
        "description": "Un promemoria che arriva a tutti i membri della famiglia («ricorda a tutti la cena di domenica alle 20»).",
        "parameters": {"type": "object", "properties": {
            "testo": {"type": "string"}, "quando": {"type": "string", "description": "AAAA-MM-GGTHH:MM, ora italiana"}},
            "required": ["testo", "quando"]}}},
]
NOMI = {t["function"]["name"] for t in STRUMENTI}


def esegui(nome: str, a: dict, username: str) -> str:
    try:
        if nome == "ricorda_a_tutti":
            n = ricorda_a_tutti(username, a.get("testo"), str(a.get("quando") or ""))
            return f"Promemoria creato per {n} {'persona' if n == 1 else 'persone'} della famiglia."
        azione, lista = a.get("azione") or "leggi", a.get("lista") or "spesa"
        if azione == "leggi":
            v = vista(username)
            if not v:
                return "L'utente non è in una famiglia: può crearla in Impostazioni › Famiglia e invitare gli altri con un link."
            righe = []
            for k, titolo in LISTE.items():
                if a.get("lista") and k != lista:
                    continue
                voci = v["liste"][k]
                righe.append(f"{titolo}: " + ("; ".join(f"{'[fatto] ' if x['fatto'] else ''}{x['testo']}"
                                                         f"{' (' + x['quando'] + ')' if x.get('quando') else ''} — {x['chi']}"
                                                         for x in voci) or "vuota"))
            return "\n".join(righe)
        r = modifica(username, azione, lista, a.get("voci"), None, str(a.get("quando") or ""))
        da_fare = [x["testo"] for x in r["voci"] if not x["fatto"]]
        return f"Fatto. {LISTE[lista]} adesso: " + ("; ".join(da_fare) or "niente da fare")
    except ValueError as exc:
        return f"Non fatto: {exc}"
