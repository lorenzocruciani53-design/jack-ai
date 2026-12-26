"""Jack cancella le chat quando glielo chiedi (strumento elimina_chat in ai_router).

Prima non poteva: non aveva nessuno strumento per farlo, e alla richiesta «cancelli tutte le chat su Jack Code?»
rispondeva «Lo faccio subito.» senza fare niente (21/12). Ora sceglie quali chat (le sessioni di Jack Code, le chat
normali o tutte, anche solo quelle con una parola nel titolo), le mostra in un pulsante di conferma in chat, e le
elimina solo dopo «Elimina». Non tocca mai la chat in cui si sta parlando, quelle dove Jack sta ancora rispondendo,
e quelle protette dal PIN.

«Chiudi le chat» non vuol dire eliminarle (22/12: a «chiudi tutte le chat di code» Jack proponeva di eliminarle): si archiviano
(strumento archivia_chat), subito e senza conferma, perche' si riprendono da Impostazioni > Chat.
"""
from __future__ import annotations

import contextlib
import re
import sys

from . import diretta, media, preferenze, storage

QUALI = ("jack_code", "chat", "tutte")
ETICHETTE = {"jack_code": "sessioni di Jack Code", "chat": "chat normali", "tutte": "chat"}


def _progetti_di_codice(username: str) -> set[str]:
    """I progetti di Jack Code: quelli col tipo «codice» e quelli segnati a parte (database senza la colonna)."""
    interni = preferenze.interni(username)
    ids = {p["id"] for p in storage.elenca_progetti(username) if p.get("tipo") == "codice"}
    ids |= {x for x in interni.get("_code_progetti") or [] if isinstance(x, str)}
    ids |= set((interni.get("_code_luoghi") or {}).keys())
    return ids


# Le chat di Jack, non quelle di WhatsApp o di un programma; «chiudi questa chat» no: e' quella in cui si parla.
_LE_CHAT = (r"\s+(?:(?:tutt[ei]|le|mie|tue|altre|vecchie|queste|quelle|sessioni|delle)\s+){0,5}(?:chat|sessioni|conversazioni)\b")
_CHIUDI = re.compile(r"(?i)\b(?:chiud(?:i|imi|ere|ermi)|archivi(?:a|ami|are|armi))" + _LE_CHAT)
_ELIMINA = re.compile(r"(?i)\b(?:(?:cancell|elimin)(?:a|i|ami|are|armi)|svuota)" + _LE_CHAT)
_ALTROVE = re.compile(r"(?i)whats\s?app|telegram|messenger|instagram|\bteams?\b|discord|slack|\bskype\b|signal|chat\s?gpt|\bbrowser\b|finestr")
_NON_ADESSO = re.compile(r"(?i)\bcome\s+(?:si|posso|faccio|fare)\b|\bnon\s+(?:\w+\s+)?(?:chiud|archivi|cancell|elimin)")


def cosa_vuole(messaggio) -> str:
    """«archivia» o «elimina» se il messaggio chiede di chiudere o cancellare le chat di Jack, se no «»."""
    if not isinstance(messaggio, str) or len(messaggio) > 300 or _ALTROVE.search(messaggio) or _NON_ADESSO.search(messaggio):
        return ""
    return "elimina" if _ELIMINA.search(messaggio) else "archivia" if _CHIUDI.search(messaggio) else ""


NOTE = {
    "archivia": ("\n\n[Nota automatica, non dell'utente: qui «chiudere» le chat vuol dire archiviarle, non eliminarle. Chiama subito archivia_chat, senza "
                 "chiedere conferma: si possono riprendere. Poi di' quante sono e dove si ritrovano.]"),
    "elimina": ("\n\n[Nota automatica, non dell'utente: chiama subito elimina_chat. La conferma la chiede l'app con un pulsante: non chiederla tu a parole.]"),
}


def scegli(username: str, quali: str, cerca: str = "", questa: str = "", archivio: bool = True) -> dict:
    """Le chat da eliminare: {"chat": [{"id", "title", "project_id"}], "questa": bool, "pin": n, "in_corso": n}.
    questa = la chat in cui Jack sta rispondendo, che resta. archivio: anche quelle gia' archiviate."""
    from .web_comune import _IN_CORSO  # qui e non in cima: web_comune e' delle pagine, ai_router non lo importa

    di_codice = _progetti_di_codice(username)
    bloccate = storage.conv_bloccate(username)
    in_corso = set((_IN_CORSO.get(username) or {}).keys())
    parola = cerca.strip().lower()
    esito = {"chat": [], "questa": False, "pin": 0, "in_corso": 0}
    for c in storage.elenca_conversazioni(username):
        e_codice = c.get("project_id") in di_codice
        if (quali == "jack_code" and not e_codice) or (quali == "chat" and e_codice):
            continue
        if c.get("archived") and not archivio:
            continue
        if parola and parola not in str(c.get("title") or "").lower():
            continue
        if c["id"] == questa:
            esito["questa"] = True
        elif c["id"] in bloccate:
            esito["pin"] += 1
        elif c["id"] in in_corso:
            esito["in_corso"] += 1
        else:
            esito["chat"].append({"id": c["id"], "title": str(c.get("title") or "").strip() or "Senza titolo", "project_id": c.get("project_id")})
    return esito


def archivia(username: str, ids: list[str]) -> int:
    """Archivia queste chat: spariscono dall'elenco e restano intere. Ritorna quante. Alza storage.ColonnaMancante."""
    fatte = 0
    try:
        for cid in ids:
            fatte += bool(storage.aggiorna_conversazione(username, cid, {"archived": True, "pinned": False}))
    finally:
        if fatte:
            diretta.elenco(username)
    return fatte


def elimina(username: str, ids: list[str]) -> int:
    """Elimina queste chat e i loro file (allegati, immagini create). Ritorna quante sono sparite davvero."""
    fatte = 0
    for cid in ids:
        indirizzi: list[str] = []
        with contextlib.suppress(Exception):
            for m in storage.messaggi_per_ai(cid):
                indirizzi += media.indirizzi_in(m.get("content") or "")
        if storage.elimina_conversazione(username, cid):
            fatte += 1
            if indirizzi:
                try:
                    media.elimina_media(username, indirizzi)
                except Exception as exc:  # noqa: BLE001 - la chat e' gia' sparita: i file restano, si dice e basta
                    print(f"[elimina_chat] file di una chat non cancellati: {exc}", file=sys.stderr)
    if fatte:
        diretta.elenco(username)  # spariscono subito anche dagli altri dispositivi
    return fatte
