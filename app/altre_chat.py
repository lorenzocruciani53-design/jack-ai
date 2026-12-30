"""Le chat di Jack si leggono e si parlano (30/12/2026).

Chi tiene piu' chat aperte sullo stesso lavoro chiede di continuo «leggi le altre chat e dimmi a che punto siamo», «chiedi alla chat
Vacanze quanto costa l'albergo», «fai ripartire quella chat». Jack sapeva solo cercare una parola nelle chat passate. Qui:
- guarda(): l'elenco delle chat con a che punto e' ognuna (ci sta lavorando, aspetta l'utente, si e' fermata, ha finito), o una chat letta da vicino;
- scrivi(): un messaggio a una o piu' chat. Ognuna risponde da sola per la strada dei messaggi in attesa (riparte.py), e la risposta torna
  anche nella chat che ha chiesto (riporta).

Che cosa resta fuori, sempre: le chat col PIN, quelle temporanee, quelle dei progetti separati (progetti_vivi.confini). Si scrive solo se lo
ha chiesto l'utente (chiesto), e una chat svegliata cosi' non puo' svegliarne altre: niente catene. Le sessioni di Jack Code si leggono ma
non si fanno partire da qui: lavorano su un PC, e con nessuno davanti i PC non si toccano (sono_io.DA_SOLO)."""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import re
import sys
import time
import unicodedata
from datetime import datetime

from . import attese, crediti, diretta, elimina_chat, insieme, lavori, progetti_vivi, quotidiano, riparte, storage
from .web_comune import _IN_CORSO, _LAVORI_IN_CORSO

GUARDA, SCRIVI = "guarda_chat", "scrivi_alle_chat"
NOMI = (GUARDA, SCRIVI)
IN_ELENCO = 15              # chat raccontate in una volta, le piu' recenti
MESSAGGI_LETTI = 14         # di una chat letta da vicino
_DI_UN_MESSAGGIO, _DI_UNA_CHAT, _IN_BREVE = 1800, 12_000, 320
MAX_MESSAGGIO, MAX_RIPORTATO = 4000, 8000
ASPETTA_CHI_CHIEDE = 900    # secondi: la risposta non entra in mezzo a quella che la chat di partenza sta ancora scrivendo

STRUMENTI = [
    {"type": "function", "function": {
        "name": GUARDA,
        "description": (
            "Legge le ALTRE chat dell'utente con Jack. Senza «quale»: l'elenco delle chat recenti e a che punto e' ognuna (ci stai "
            "lavorando, aspetta l'utente, si e' fermata, ha finito) con le ultime parole. Con «quale»: gli ultimi messaggi di quella chat. "
            "Usalo per «leggi le altre chat», «a che punto siamo con tutto», «cosa ha fatto la chat Vacanze», «guarda cosa ci siamo detti di "
            "la'». Le chat col PIN non si leggono. Racconta solo quello che c'e' scritto."),
        "parameters": {"type": "object", "properties": {
            "quale": {"type": "string", "description": "facoltativo: il nome della chat, o di che cosa parla"}}}}},
    {"type": "function", "function": {
        "name": SCRIVI,
        "description": (
            "Manda un messaggio a una o piu' ALTRE chat dell'utente con Jack: li' Jack ci lavora da solo e la risposta torna anche in questa "
            "chat. Usalo SOLO se l'utente lo chiede: «chiedi alla chat Vacanze…», «di' alle altre chat che…», «fai ripartire quella chat». Non "
            "e' per scrivere a persone. Ogni chat che risponde conta come un messaggio dell'utente. Dopo, di' a quali chat hai scritto e che la "
            "risposta arrivera' qui: non inventarla."),
        "parameters": {"type": "object", "properties": {
            "quali": {"type": "array", "items": {"type": "string"}, "description": "i nomi delle chat, come li dice guarda_chat"},
            "messaggio": {"type": "string", "description": "che cosa scrivere, completo: l'altra chat non vede questa. Per farla ripartire: «Continua da dove eri rimasto»"}},
            "required": ["quali", "messaggio"]}}},
]

# ------------------------------------------------------------------ che cosa chiede l'utente

_CHAT = r"(?:chat|conversazion[ei]|sessioni?)\b"
_QUALI = r"(?:(?:tutt[ei](?:\s+quant[ei])?|le|la|gli|mie|mia|tue|tua|altre|altra|quell[ae]|quest[ae]|varie|ultime|jack|di|del|delle|della|nelle|nella|quante|con|a|in)\s+|(?:al|del|nel)?l['’]\s?altra\s+){0,6}"
_LEGGE = re.compile(rf"(?i)\b(?:legg(?:i|imi|ere|a)|rilegg\w+|guard(?:a|ami|are)|controll(?:a|ami|are)|riassum\w+|ved(?:i|ere)|apr(?:i|imi)\s+e\s+leggi)\s+(?:un\s+(?:attimo|po'?)\s+|bene\s+|anche\s+)?{_QUALI}{_CHAT}"
                    rf"|\ba\s+che\s+punto\b[^.!?\n]{{0,40}}\b{_CHAT}|\b(?:le|tutte|altre)\s+(?:\w+\s+){{0,2}}{_CHAT}[^.!?\n]{{0,25}}\b(?:che\s+)?(?:stanno|fanno|hanno\s+fatto|a\s+che\s+punto)"
                    rf"|\bcosa\s+(?:stanno|sta|ha|hanno|fanno|fa)\s+(?:facendo\s+|fatto\s+|dett[oe]\s+|scritto\s+|dice\s+)?{_QUALI}{_CHAT}"
                    # «dai un'occhiata alle altre chat», «un riassunto dell'altra chat», «cosa è successo nelle altre conversazioni», «quali chat sono ancora in corso?» (30/12/2026)
                    rf"|\b(?:occhiata|riassunto|riepilogo|resoconto|sguardo|punto|novit[aà]|aggiornamenti|aggiorn(?:ami|a))\s+(?:(?:su|di|a|da)\s+)?(?:(?:sulle|sulla|sull['’]\s?altra|dalle|dalla|alle|alla)\s+)?{_QUALI}{_CHAT}"
                    rf"|\b(?:success\w+|novit[aà]|come\s+(?:sta|stanno|va|vanno|procede|procedono)(?:\s+andando)?)\s+(?:(?:qualcosa|le\s+cose|di\s+nuovo|ci\s+sono|c['’]\s?[eè])\s+)?(?:con\s+|nelle\s+|nella\s+|nell['’]\s?|le\s+|l['’]\s?)?(?:mie\s+|tue\s+)?altr[ae]\s+{_CHAT}"
                    rf"|\b(?:cosa|com['’]\s?[eè]|controll\w+|verific\w+|cerca(?:mi)?|trova(?:mi)?)\b[^.!?\n]{{0,30}}(?:\b(?:l|dell|nell)['’]\s?|\b(?:le|nelle|delle)\s+)(?:mie\s+)?altr[ae]\s+{_CHAT}"
                    rf"|\b(?:decis[oe]|dett[oe]|scritto|concluso|trovato|uscito|stato)\s+(?:sono\s+)?{_QUALI}{_CHAT}|\ble\s+altre\s+{_CHAT}\s+(?:hanno|sono|stanno|a\s+che)\b|\bnell(?:['’]\s?altra|e\s+altre)\s+{_CHAT}\s*,?\s+(?:cosa|che|chi|quale|quanto)\b"
                    rf"|\b(?:ci\s+sono|quali|quante|che)\s+(?:sono\s+le\s+)?(?:altre\s+)?{_CHAT}\s+(?:\w+\s+){{0,3}}(?:aspett\w+|in\s+(?:corso|attesa|sospeso)|(?:hanno\s+)?finito|ferm[ae]|finit[ae]|apert[ae]|da\s+(?:finire|leggere)|lavorando)")
_PARLA = re.compile(rf"(?i)\b(?:comunic\w+|parl(?:a|are|aci)|scriv(?:i|ere|ilo|igli)|mand(?:a|are|alo)|di(?:'|’|gli|llo|re)?|dì|chied(?:i|ere|igli|ilo)|domand(?:a|are)|avvis(?:a|are)|avvert(?:i|ire)|fa(?:i|r|lle|lla)\s+sapere|rispond(?:i|ere)|sent(?:i|ire)|coordinat\w*)\s"
                    rf"[^.!?\n]{{0,60}}?(?:\b(?:a|alla|alle|con|nella|nelle|in)\s+|\b(?:all|nell|con\s+l)['’]\s?(?=altra)){_QUALI}{_CHAT}"
                    rf"|\bavv(?:is|ert)\w+\s+(?:l['’]\s?altra|le\s+altre)\s+{_CHAT}|\b(?:(?:fai|falle|falla|far)\s+)?(?:ripart\w+|riavvi\w+|riattiv\w+|continuare|riprend\w+|ricominci\w+|prosegu\w+)\s+{_QUALI}{_CHAT}")
_ALTRE = re.compile(rf"(?i)\b{_CHAT}")
# «di» da solo no: «riassumi le chat di oggi» chiede di leggere, non di scriverci (30/12/2026).
_FA_PARTIRE = re.compile(r"(?i)\b(?:comunic(?!at[oi]\b|azion)|parla(?:re|ci|rci)?\s+(?:\w+\s+)?(?:con|a|al|alle|alla)\b|scriv(?!imi\b|ono\b)|mand(?!ami\b|at[oa]\b)|invi(?!ami\b|at[oa]\b)|chied(?!e\b|ono\b)|domanda\w*\s+a|domandare|avvis(?![oi]\b)|avvert(?!enz|it[oa]\b)|prosegu|rispond(?!e\b|ono\b|endo\b|imi\b)|ripart|riavvi|riattiv|riprend|continu|ricominci|coordin|"
                         r"di['’]|dì\b|di\s+(?:alla|alle|all['’])|dille|digli|dillo|dire\s+(?:a|alla|alle|all['’])|dica|dico\s+(?:a|alla|alle)|dici\s+(?:a|alla|alle)|fa(?:i|lle|lla|r|ccia)\s+(?:sapere|presente|avere|fare|lavorare|andare)|send|ask\b|tell\b|write|resume|restart|continue|pregunt|escrib|demand|écri|"
                         r"frag|schreib|pergunt|escrev)")
_NON_LO_FARE = re.compile(r"(?i)\b(?:come\s+(?:si|posso|faccio|fare)|non\s+(?:\w+\s+)?(?:legg|scriv|mand|guard|comunic|chied|riavvi|riprend))|\bquesta\s+chat\b|\bsi\s+(?:parla|scrive|legge|legg[oa]no)\b|\bsei\s+tu\s+(?:che|a)\b")
# «Chi può leggere le mie chat?», «puoi vedere le mie chat?»: e' una domanda sulla riservatezza, e la risposta non e' leggerle (30/12/2026). «Puoi leggere le altre chat e dirmi…» invece lo chiede.
_LEGGERE = r"(?:legg\w+|ved\w+|guard\w+|acced\w+|controll\w+|spi\w+|entrar\w+|aprir\w+)"
_CHI_LE_VEDE = re.compile(rf"(?i)\b(?:chi|qualcun\w*|nessuno|altri|altre\s+persone|gli\s+altri|voi|(?:la\s+)?polizia|(?:il\s+)?governo|i\s+(?:tuoi\s+)?programmatori|dipendenti|pu[oò]\s+(?:il|la|un|una|mi[oa])|possono\s+(?:i|le|gli))\b[^.!?\n]{{0,40}}\b{_LEGGERE}[^.!?\n]{{0,30}}\b{_CHAT}"
                          rf"|\b(?:posso|poss(?:ono|iamo)|pu[oò]|potete|pu[oò]i)\s+(?:anche\s+|davvero\s+)?(?:legg|ved|guard|acced|controll|spi)\w+\s+(?:a\s+|al)?(?:tutt[ei]\s+)?(?:le\s+|la\s+)?(?:mi[ea]\s+|nostre\s+)?{_CHAT}(?!\s+(?:e|per|poi)\b)(?!\s*,)(?:\s+(?:di|del|col|con|protett\w+|private?|segret\w+)\b[^.!?\n]{{0,40}})?\s*(?:[?!.]|\Z)"
                          rf"|\b(?:legg(?:i|ete|e)|ved(?:i|ete|e)|guard(?:i|ate)|controllate|spi(?:ate|i))\s+(?:tutte\s+)?le\s+mie\s+{_CHAT}\s*\?|\bposso\s+{_LEGGERE}\s+(?:l[ae]\s+)?{_CHAT}")
# «Scrivi nella chat di classe», «leggi la chat del condominio»: li' ci sono persone, non Jack. Se dice «altre» o «con te» sono le sue.
_GENTE = r"(?:class[ei]|famigli\w+|grupp\w+|condomini\w*|genitori|mamme|amic\w+|compagn\w+|collegh\w+|colleg[ao]|uffici\w+|squadra|calcetto|calcio|palestra|parrocchia|vicin\w+|quartiere|assistenza|supporto|servizio\s+clienti|incontri|scuola|asilo|catechismo|coro|corso|cugin\w+|parenti)"
_CON_LE_PERSONE = re.compile(rf"(?i)\b{_CHAT}\s+(?:di\s+|del\s+|dei\s+|della\s+|delle\s+|degli\s+|dello\s+|dell['’]\s?|d['’]\s?|con\s+(?:il\s+|la\s+|i\s+|le\s+|gli\s+|l['’]\s?)?)(?:mi[oae]i?\s+|nostr\w\s+|su[oae]i?\s+)?(?:{_GENTE}|figli\w+|marit\w+|mogli\w*|ragazz[oa]|mamma|padre|madre|pap[aà]|sorell\w+|fratell\w+|zi[oae]|nonn\w+|cugin\w+|suocer\w+)\b"
                             rf"|\b(?:parl\w+|chatt\w+)\s+(?:\w+\s+)?(?:con|in|nella)\s+(?:la\s+|una\s+)?{_CHAT}\s+(?:di\s|del(?:la)?\s|dell['’])|\bin\s+{_CHAT}\s+(?:a|al|allo|alla|agli|con)\b")
_DI_JACK = re.compile(rf"(?i)\baltr[ae]\s+{_CHAT}|\b{_CHAT}\s+(?:\w+\s+){{0,3}}con\s+(?:te|jack)\b|\bcon\s+te\b[^.!?\n]{{0,30}}\b{_CHAT}")


def cosa_vuole(messaggio) -> str:
    """«scrivi», «guarda» o «»: chiede di leggere le altre chat di Jack, o di parlarci?"""
    if not isinstance(messaggio, str) or len(messaggio) > 1500 or elimina_chat._ALTROVE.search(messaggio) or _NON_LO_FARE.search(messaggio) or _CHI_LE_VEDE.search(messaggio):
        return ""
    if _CON_LE_PERSONE.search(messaggio) and not _DI_JACK.search(messaggio):
        return ""
    return "scrivi" if _PARLA.search(messaggio) else "guarda" if _LEGGE.search(messaggio) else ""


NOTE = {
    "guarda": ("\n\n[Nota automatica, non dell'utente: parla delle sue altre chat con te. Chiama guarda_chat (senza «quale» per averle tutte, o col nome di quella "
               "che dice) e racconta quello che c'e' scritto: per ognuna a che punto e' e che cosa manca, in parole semplici.]"),
    "scrivi": ("\n\n[Nota automatica, non dell'utente: vuole che tu scriva a un'altra sua chat con te. Se non sei sicuro del nome chiama prima guarda_chat; poi "
               "scrivi_alle_chat, con un messaggio completo. La risposta arrivera' qui da sola: non inventarla.]"),
}


def chiesto(detto: str) -> bool:
    """L'ha chiesto lui di scrivere a un'altra chat? Le parole sue, larghe: ci si passa anche con «sì» dopo una proposta di Jack."""
    return bool(_ALTRE.search(detto or "") and _FA_PARTIRE.search(detto))


# ------------------------------------------------------------------ quali chat, e a che punto sono

def _liscio(testo) -> str:
    piatto = unicodedata.normalize("NFKD", str(testo or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", piatto)) or " ".join(str(testo or "").lower().split())


_VUOTE = frozenset("la le il lo i gli l un una di del della delle dei da in su a al alla e ed che chat conversazione sessione quella quello questa altra mia jack con per sulla sul nella".split())


def visibili(username: str, questa: str = "", progetto: str = "") -> dict:
    """{"chat": […], "pin": quante col PIN}: dalle piu' recenti, senza questa, le archiviate, quelle col PIN e quelle fuori dai confini."""
    confini = progetti_vivi.confini(username, progetto)
    bloccate, di_codice = storage.conv_bloccate(username), elimina_chat._progetti_di_codice(username)
    esito = {"chat": [], "pin": 0}
    for c in storage.elenca_conversazioni(username):
        if c["id"] == questa or c.get("archived") or c.get("title") == quotidiano.TITOLO_CHIAMATA:
            continue
        if not progetti_vivi.dentro_i_confini([{"conversation_id": c["id"]}], confini):
            continue
        if c["id"] in bloccate:
            esito["pin"] += 1
            continue
        esito["chat"].append({"id": c["id"], "titolo": str(c.get("title") or "").strip() or "Senza titolo", "quando": _secondi(c.get("updated_at")),
                              "code": c.get("project_id") in di_codice})
    esito["chat"].sort(key=lambda c: -c["quando"])
    return esito


def _secondi(iso) -> float:
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def trova(chat: list[dict], nome: str) -> list[dict]:
    """Le chat che possono essere quella: una sola se si capisce, di piu' se e' da scegliere, nessuna se non c'e'."""
    cercato = _liscio(nome)
    parole = {p for p in cercato.split() if p not in _VUOTE} or set(cercato.split())
    if not parole:
        return []
    uguali = [c for c in chat if _liscio(c["titolo"]) == cercato]
    if uguali:
        return uguali
    voti = []
    for c in chat:
        sue = {p for p in _liscio(c["titolo"]).split() if p not in _VUOTE}
        comuni = sum(any(p == q or min(len(p), len(q)) >= 5 and p[:5] == q[:5] for q in sue) for p in parole)
        if comuni and (comuni >= 0.6 * len(parole) or sue and comuni >= len(sue)):
            voti.append((comuni / len(parole) + comuni / max(1, len(sue)), c))
    migliore = max((v for v, _ in voti), default=0)
    return [c for v, c in voti if v >= migliore - 1e-9]


def _punto(username: str, c: dict, ultimo: dict | None) -> str:
    """A che punto e' una chat, detto dal codice: Jack lo ripete, non lo indovina."""
    da = (_IN_CORSO.get(username) or {}).get(c["id"])
    if any(a["c"] == c["id"] for a in attese.in_attesa(username)):
        return "FERMA: aspetta una risposta dell'utente"
    if da:
        return f"IN CORSO: ci stai lavorando adesso, da {max(1, round((time.time() - float(da)) / 60))} min"
    lavoro = next((x for x in lavori.elenco(username) if x["conv_id"] == c["id"] and x["stato"] in ("in_corso", "pausa")), None)
    if lavoro:
        return f"{'IN CORSO' if lavoro['stato'] == 'in_corso' else 'IN PAUSA'}: lavoro in sottofondo «{lavoro['titolo']}»"
    testo = str((ultimo or {}).get("content") or "").strip()
    if not ultimo:
        return "nessun messaggio recente"
    if ultimo["role"] == "user":
        return "SENZA RISPOSTA: l'utente ha scritto e Jack non gli ha ancora risposto (tocca a Jack, non all'utente; adesso nessuno ci sta lavorando)"
    if testo.endswith("_(risposta interrotta)_"):
        return "INTERROTTA a meta' risposta"
    if testo.startswith("_Non sono riuscito a rispondere"):
        return "FERMA: l'ultima risposta non e' riuscita"
    return "FINITA con una domanda per l'utente" if testo.rstrip("*_ \n").endswith("?") else "FINITA: l'ultima risposta e' arrivata"


def _corto(testo, quanto: int) -> str:
    testo = str(testo or "").strip()
    return testo if len(testo) <= quanto else testo[:quanto * 2 // 3].rstrip() + " […] " + testo[-quanto // 3:].lstrip()


def _riservate(chat: list[dict]) -> set[str]:
    """Quelle con dentro posta, file o Team. Se non si riesce a saperlo, tutte."""
    ids = [c["id"] for c in chat]
    try:
        return storage.riservate(ids)
    except Exception as exc:  # noqa: BLE001
        print(f"[altre_chat] riservate non lette: {exc!r}", file=sys.stderr)
        return set(ids)


def guarda(username: str, quale: str = "", questa: str = "", progetto: str = "") -> tuple[str, bool]:
    """(testo per lo strumento guarda_chat, c'e' dentro posta o file dell'utente?)."""
    letta: list[dict] = []
    testo = _guarda(username, quale, questa, progetto, letta)
    return testo, bool(letta and _riservate(letta))


def _guarda(username: str, quale: str, questa: str, progetto: str, letta: list[dict]) -> str:
    viste = visibili(username, questa, progetto)
    chat, col_pin = viste["chat"], f"\n(Altre {viste['pin']} sono protette dal PIN: non si leggono da qui.)" if viste["pin"] else ""
    if not chat:
        return "Non ci sono altre chat da leggere." + col_pin
    if quale.strip():
        scelte = trova(chat, quale)
        if not scelte:   # il nome cambia mentre si parla (titolo_chat.py): si guarda anche di che cosa parlano
            dentro = {r["conversation_id"] for r in storage.cerca_messaggi(username, quale.strip(), 20, per_chat=1)}
            scelte = [c for c in chat if c["id"] in dentro]
        if len(scelte) == 1:
            letta.append(scelte[0])
            return _da_vicino(username, scelte[0])
        if scelte:
            return f"Ci sono piu' chat che possono essere «{quale}»: chiedi all'utente quale, o leggile una alla volta.\n" + _righe(username, scelte[:8]) + col_pin
        return f"Nessuna chat si chiama «{quale}», e nessuna ne parla. Le piu' recenti:\n" + _righe(username, chat[:8]) + col_pin
    altre = f"\n(E altre {len(chat) - IN_ELENCO} piu' vecchie.)" if len(chat) > IN_ELENCO else ""
    return "Le chat dell'utente, dalla piu' recente:\n" + _righe(username, chat[:IN_ELENCO]) + altre + col_pin


def _righe(username: str, chat: list[dict]) -> str:
    ultimi: dict[str, list[dict]] = {}
    for m in storage.messaggi_recenti_utente(username, limit=400):   # una lettura sola per tutte
        ultimi.setdefault(m["conversation_id"], []).append(m)
    for c in chat[:IN_ELENCO]:   # una chat sola con centinaia di messaggi nuovi copre le altre
        if c["id"] not in ultimi:
            ultimi[c["id"]] = list(reversed(storage.messaggi(c["id"], 2)))
    righe, chiuse = [], _riservate(chat)
    for c in chat:
        suoi = ultimi.get(c["id"]) or []
        chiesta = next((m["content"] for m in suoi if m["role"] == "user"), "")
        detta = suoi[0]["content"] if suoi and suoi[0]["role"] == "assistant" else ""
        righe.append(f"- «{c['titolo']}»{' (Jack Code)' if c['code'] else ''} · {insieme.quanto_fa(c['quando'])} · {_punto(username, c, suoi[0] if suoi else None)}"
                     + (f"\n  ultima richiesta: {' '.join(_corto(chiesta, 200).split())}" if chiesta and c["id"] not in chiuse else "")
                     + (f"\n  ultima risposta: {' '.join(_corto(detta, _IN_BREVE).split())}" if detta and c["id"] not in chiuse else "")
                     + ("\n  (dentro ci sono posta, file o dati del Team: per sapere che cosa dice leggila col suo nome)" if c["id"] in chiuse else ""))
    return "\n".join(righe)


def _da_vicino(username: str, c: dict) -> str:
    messaggi = storage.messaggi(c["id"], MESSAGGI_LETTI)
    pezzi, posto = [], _DI_UNA_CHAT
    for m in reversed(messaggi):
        riga = f"{'UTENTE' if m['role'] == 'user' else 'JACK'}: {_corto(m['content'], _DI_UN_MESSAGGIO)}"
        if len(riga) > posto:
            break
        posto -= len(riga)
        pezzi.append(riga)
    return (f"Chat «{c['titolo']}»{' (Jack Code)' if c['code'] else ''}, {insieme.quanto_fa(c['quando'])}. {_punto(username, c, messaggi[-1] if messaggi else None)}.\n"
            f"Gli ultimi {len(pezzi)} messaggi, dal piu' vecchio:\n\n" + "\n\n".join(reversed(pezzi)))


# ------------------------------------------------------------------ scrivere a un'altra chat

def _titolo(username: str, conv_id: str) -> str:
    return str((storage.ottieni_conversazione(username, conv_id) or {}).get("title") or "").strip() or "Senza titolo"


def _metti(username: str, c: dict, testo: str, da: str, fermo: tuple | None) -> str:
    """Il messaggio nella chat, in attesa. Ritorna perche' no, o «»."""
    if c["code"]:
        return "e' una sessione di Jack Code: lavora su un PC, e parte solo quando l'utente la apre e le scrive"
    if c["id"] in (_IN_CORSO.get(username) or {}):
        return "ci stai gia' lavorando: si puo' scriverle quando ha finito"
    if riparte.in_attesa(storage.tutti_messaggi(c["id"])):
        return "ha gia' un messaggio che aspetta la risposta"
    if riparte.piena(username, c["id"]):
        return f"ci sono gia' {riparte.MASSIMO} chat in attesa di risposta"
    quando = fermo[1] if fermo else time.time()
    storage.salva_messaggio(c["id"], "user", testo, None, {"attesa": {
        "perche": "limite" if fermo else "pieno", "ts": int(quando), "scritto": int(time.time()), "testo": testo, "allegati": [], "app": "", "modo": "", "telefono": False,
        "da_chat": da}})
    riparte.metti(username, c["id"], quando)
    return ""


async def scrivi(username: str, quali, messaggio: str, questa: str, progetto: str = "") -> str:
    """Il testo per lo strumento scrivi_alle_chat. Che l'utente l'abbia chiesto lo controlla chi chiama."""
    nomi = [str(q) for q in (quali if isinstance(quali, list) else [quali]) if str(q or "").strip()][:riparte.MASSIMO]
    messaggio = str(messaggio or "").strip()[:MAX_MESSAGGIO]
    if not nomi or not messaggio:
        return "Non fatto: servono il nome della chat e che cosa scriverle."
    chat = (await asyncio.to_thread(visibili, username, questa, progetto))["chat"]
    fermo = await asyncio.to_thread(crediti.fermo, username)
    testo = f"Dalla chat «{await asyncio.to_thread(_titolo, username, questa)}»: {messaggio}"
    mandate, no = [], []
    for nome in nomi:
        scelte = trova(chat, nome)
        if len(scelte) != 1:
            no.append(f"«{nome}»: " + ("non c'e' una chat con questo nome" if not scelte else "puo' essere " + ", ".join(f"«{c['titolo']}»" for c in scelte[:5]) + ": chiedi all'utente quale"))
            continue
        c = scelte[0]
        if _liscio(nome) != _liscio(c["titolo"]) and re.search(rf"(?i)\b{_GENTE}\b", nome):   # «la chat di classe» puo' essere quella coi genitori: «Recita di classe» si prende solo se lo dice lui
            no.append(f"«{nome}»: qui c'e' «{c['titolo']}», ma puo' darsi che intenda una chat con delle persone, che non vedi: chiedi all'utente quale")
            continue
        if c["id"] in {m["id"] for m in mandate}:
            continue
        perche = await asyncio.to_thread(_metti, username, c, testo, questa, fermo)
        if perche:
            no.append(f"«{c['titolo']}»: {perche}")
            continue
        mandate.append(c)
        diretta.cambiata(username, c["id"])
        if not fermo:
            # In un contesto pulito: la risposta di la' non deve finire in diretta in questa chat, ne' usare la sua AI e i suoi conti.
            compito = contextvars.Context().run(asyncio.get_running_loop().create_task, riparte.adesso(username, c["id"]))
            _LAVORI_IN_CORSO.add(compito)
            compito.add_done_callback(_LAVORI_IN_CORSO.discard)
    resto = ("\nNon mandato a: " + "; ".join(no) + ".") if no else ""
    if not mandate:
        return "Non mandato a nessuna chat." + resto
    diretta.elenco(username)
    nomi_mandati = ", ".join(f"«{c['titolo']}»" for c in mandate)
    quando = f"Il limite e' finito: rispondono {crediti.quando(fermo[1])}." if fermo else "Ci lavorano adesso."
    return f"Scritto a {len(mandate)} chat: {nomi_mandati}.\n{quando} La risposta arriva da sola anche in questa chat.{resto}"


async def riporta(username: str, attesa: dict | None, conv_id: str, risposta: str) -> None:
    """La risposta di una chat, anche in quella che l'aveva chiesta. Con «risposta» vuota si dice che non e' arrivata."""
    da = str((attesa or {}).get("da_chat") or "")
    if not da:
        return
    fino = time.monotonic() + ASPETTA_CHI_CHIEDE
    while da in (_IN_CORSO.get(username) or {}) and time.monotonic() < fino:
        await asyncio.sleep(1)
    try:
        if not await asyncio.to_thread(storage.ottieni_conversazione, username, da):
            return   # intanto l'ha eliminata
        titolo = await asyncio.to_thread(_titolo, username, conv_id)
        ultimo = (await asyncio.to_thread(storage.tutti_messaggi, conv_id) or [{}])[-1]
        extra = {"riservato": True} if (ultimo.get("extra") or {}).get("riservato") else None   # posta o Drive letti di la': anche qui solo le AI che non addestrano
        testo = f"**Dalla chat «{titolo}»**\n\n{_corto(risposta, MAX_RIPORTATO)}" if risposta.strip() else f"La chat «{titolo}» non è riuscita a rispondere. Il messaggio è ancora lì: puoi rimandarlo."
        await asyncio.to_thread(storage.salva_messaggio, da, "assistant", testo, None, extra)
        diretta.cambiata(username, da)
        diretta.elenco(username)
    except Exception as exc:  # noqa: BLE001 - la risposta resta comunque nella sua chat
        print(f"[altre_chat] risposta non riportata: {exc!r}", file=sys.stderr)


def programma_riporto(username: str, attesa: dict | None, conv_id: str, risposta: str) -> None:
    """riporta(), senza tenere occupato il posto di chi risponde da solo."""
    if not (attesa or {}).get("da_chat"):
        return
    with contextlib.suppress(RuntimeError):
        compito = asyncio.get_running_loop().create_task(riporta(username, attesa, conv_id, risposta))
        _LAVORI_IN_CORSO.add(compito)
        compito.add_done_callback(_LAVORI_IN_CORSO.discard)
