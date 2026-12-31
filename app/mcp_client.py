"""Client MCP (Model Context Protocol) per i connettori: trasporto «Streamable HTTP» con OAuth 2.1.

1. scopri(): chi da' l'accesso al server MCP (metadati della risorsa protetta, poi del server di
   autorizzazione), come dice la specifica MCP 2025-06-18; per i server piu' vecchi, i percorsi
   predefiniti /authorize, /token, /register.
2. registra(): Jack si presenta da solo come applicazione (registrazione dinamica, RFC 7591), cosi'
   non servono chiavi preparate a mano per ogni servizio.
3. presentati(), strumenti(), usa(): chiamate JSON-RPC (initialize, tools/list, tools/call). La
   risposta puo' arrivare come JSON o come flusso SSE; la sessione (Mcp-Session-Id) si ricorda per
   qualche minuto, cosi' un secondo strumento non ripete la presentazione.
"""
from __future__ import annotations

import json
import re
import time
from itertools import islice
from urllib.parse import urlparse

import httpx

from . import argini

PROTOCOLLO = "2025-06-18"
DURATA_SESSIONE = 10 * 60
MAX_TESTO = 15000
# Che cosa risponde un servizio lo decide chi l'ha fatto, e un connettore lo aggiunge chiunque: di ogni risposta Jack tiene solo
# quello che usa, e mai piu' di tanto.
MASSIMO_SCHEDA = 300_000        # byte: chi e' il servizio, dove si chiede l'accesso, i gettoni
MASSIMO_ELENCO = 1_000_000      # byte: gli strumenti. Quelli veri stanno sotto i 300 KB
MASSIMO_PEZZI = 100_000         # di un JSON: aperto, un elenco di cose vuote pesa decine di volte tanto
MASSIMO_INDIRIZZO = 2_000       # caratteri: un indirizzo, un codice
MASSIMO_GETTONE = 16_000        # caratteri: uno piu' lungo non lo accetta nessun server
MASSIMO_STRUMENTI = 500         # di un servizio
RICORDATI = 8_000_000           # byte: gli elenchi di tutti i servizi insieme. Oltre, via i piu' vecchi
MASSIME_SESSIONI = 2_000


class ErroreMCP(Exception):
    """Messaggio da mostrare cosi' com'e'."""


class NonAutorizzato(ErroreMCP):
    """Il gettone non vale piu' (si rinnova e si riprova una volta)."""


class SenzaAccesso(ErroreMCP):
    """Server pubblico: si usa senza chiedere nessun permesso."""


def _http() -> httpx.AsyncClient:
    from . import connettori  # import qui: connettori importa questo modulo
    return connettori.http()


def _server_pubblico() -> bool:
    from . import config
    return config.SERVER_PUBBLICO


def apri(grezzo: bytes):
    """Il JSON mandato da un servizio. ValueError se non lo e', o se e' fatto apposta per riempire la memoria."""
    if not argini.json_leggero(grezzo, MASSIMO_PEZZI):
        raise ValueError("troppi pezzi")
    try:
        return json.loads(grezzo)
    except RecursionError:
        raise ValueError("troppo profondo") from None


def breve(x, massimo: int) -> str:
    """x, se e' un testo che ci sta: un indirizzo o un codice tagliato a meta' non servirebbe a niente."""
    return x if isinstance(x, str) and len(x) <= massimo else ""


def _indirizzo(x) -> str:
    """x, se e' un indirizzo web scritto bene."""
    try:
        return x if breve(x, MASSIMO_INDIRIZZO) and urlparse(x).netloc else ""
    except ValueError:
        return ""


def _diz(x) -> dict:
    return x if isinstance(x, dict) else {}


def _elenco(x) -> list:
    return x if isinstance(x, list) else []


def _origine(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


async def _json(url: str, controlla) -> dict | None:
    if controlla:
        import asyncio
        try:
            await asyncio.to_thread(controlla, url)
        except Exception:
            return None
    try:
        r = await _http().get(url, headers={"Accept": "application/json", "MCP-Protocol-Version": PROTOCOLLO},
                              extensions={"massimo": MASSIMO_SCHEDA})
    except httpx.HTTPError:
        return None
    if r.status_code != 200:
        return None
    try:
        dati = apri(r.content)
    except ValueError:
        return None
    return dati if isinstance(dati, dict) else None


def _candidati_risorsa(url: str) -> list[str]:
    p = urlparse(url)
    percorso = p.path.rstrip("/")
    base = _origine(url)
    return ([f"{base}/.well-known/oauth-protected-resource{percorso}"] if percorso else []) + [
        f"{base}/.well-known/oauth-protected-resource"]


def _candidati_autorizzazione(emittente: str) -> list[str]:
    p = urlparse(emittente)
    percorso = p.path.rstrip("/")
    base = _origine(emittente)
    if percorso:
        return [f"{base}/.well-known/oauth-authorization-server{percorso}",
                f"{base}/.well-known/openid-configuration{percorso}",
                f"{base}{percorso}/.well-known/openid-configuration"]
    return [f"{base}/.well-known/oauth-authorization-server", f"{base}/.well-known/openid-configuration"]


async def scopri(url: str, controlla=None, registrazione: bool = True) -> dict:
    """Dove si chiede l'accesso per questo server MCP. controlla(url) blocca gli indirizzi non pubblici
    (solo per gli indirizzi scritti a mano: quelli dell'elenco sono noti). registrazione=False per i servizi
    che usano la chiave di Jack (Slack, GitHub...): li' la registrazione automatica non serve."""
    www, risorsa_meta, scope = "", None, ""
    try:
        r = await _http().post(url, json={"jsonrpc": "2.0", "id": 0, "method": "initialize",
                                          "params": _presentazione()},
                               headers={"Accept": "application/json, text/event-stream"}, extensions={"massimo": MASSIMO_SCHEDA})
        www = r.headers.get("www-authenticate", "")
        pubblico = r.status_code < 400
        strano = r.status_code >= 400 and r.status_code not in (401, 403)
    except httpx.HTTPError:
        raise ErroreMCP("Il servizio non risponde: controlla l'indirizzo o riprova tra poco.")
    m = re.search(r'resource_metadata="([^"]+)"', www)
    s = re.search(r'scope="([^"]+)"', www)
    scope = s.group(1) if s else ""
    for candidato in ([m.group(1)] if m else []) + _candidati_risorsa(url):
        risorsa_meta = await _json(candidato, controlla)
        if risorsa_meta and risorsa_meta.get("authorization_servers"):
            break
        risorsa_meta = None
    if r.status_code >= 500 and not risorsa_meta:   # e' il loro server a essere fermo: l'indirizzo e' giusto
        raise ErroreMCP("Il servizio non risponde: controlla l'indirizzo o riprova tra poco.")
    if strano and not risorsa_meta:  # chi pubblica la sua carta d'accesso e' un connettore, qualunque cosa risponda alla prima domanda
        raise ErroreMCP("A questo indirizzo non c'è un connettore MCP: controlla che sia giusto.")
    if pubblico and not risorsa_meta:
        raise SenzaAccesso("")
    emittente = next(filter(_indirizzo, _elenco((risorsa_meta or {}).get("authorization_servers"))), _origine(url))
    meta = None
    for candidato in _candidati_autorizzazione(emittente):
        meta = await _json(candidato, controlla)
        if meta and meta.get("authorization_endpoint") and meta.get("token_endpoint"):
            break
        meta = None
    if not meta:  # server del 2025-03: percorsi predefiniti sull'origine
        base = _origine(emittente)
        meta = {"authorization_endpoint": f"{base}/authorize", "token_endpoint": f"{base}/token",
                "registration_endpoint": f"{base}/register"}
    con_scheda = meta.get("client_id_metadata_document_supported") is True
    if registrazione and not meta.get("registration_endpoint") and not con_scheda:
        if pubblico:  # si usa anche senza account (trivago): l'accesso che dichiara e' in piu'
            raise SenzaAccesso("")
        raise ErroreMCP("Questo servizio non permette ancora a Jack di collegarsi da solo.")
    for chiave in ("authorization_endpoint", "token_endpoint", "registration_endpoint"):
        if meta.get(chiave) and not _indirizzo(meta[chiave]):
            raise ErroreMCP("Il servizio ha risposto in modo strano.")
        if (meta.get(chiave) and urlparse(meta[chiave]).scheme != "https"
                and (_server_pubblico() or not meta[chiave].startswith("http://127.0.0.1"))):
            raise ErroreMCP("Il servizio usa un collegamento non sicuro: Jack non lo usa.")
        if meta.get(chiave) and controlla:  # anche gli indirizzi che il server indica devono portare fuori
            import asyncio
            try:
                await asyncio.to_thread(controlla, meta[chiave])
            except Exception:  # noqa: BLE001
                raise ErroreMCP("Il servizio indica un indirizzo nella rete privata: Jack non lo usa.") from None
    if not scope and risorsa_meta and isinstance(risorsa_meta.get("scopes_supported"), list):
        scope = " ".join(str(x) for x in risorsa_meta["scopes_supported"][:20])
    return {
        "authorization_endpoint": meta["authorization_endpoint"], "token_endpoint": meta["token_endpoint"],
        "registration_endpoint": meta.get("registration_endpoint") or "",
        "resource": breve((risorsa_meta or {}).get("resource"), MASSIMO_INDIRIZZO) or url,
        "scope": breve(scope, 2 * MASSIMO_INDIRIZZO),
        "con_scheda": con_scheda,
        "metodi_auth": [m for m in _elenco(meta.get("token_endpoint_auth_methods_supported"))[:20] if breve(m, 60)],
    }


_REGISTRATI: dict[tuple[str, str], dict] = {}


SCHEDA = "/connettori/jack.json"  # rotte_connettori.py la pubblica: il suo indirizzo e' il client_id


def scheda_cliente(ritorno: str) -> dict:
    """Chi e' Jack, per i servizi che invece di registrarlo leggono una pagina pubblica. Niente segreti: solo il ritorno giusto."""
    base = _origine(ritorno)
    return {"client_id": base + SCHEDA, "client_name": "Jack", "client_uri": base, "redirect_uris": [ritorno],
            "logo_uri": base + "/static/icons/jack-favicon.png", "policy_uri": base + "/privacy", "tos_uri": base + "/termini",
            "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"], "token_endpoint_auth_method": "none"}


def _con_la_scheda(ritorno: str) -> dict:
    return {"client_id": scheda_cliente(ritorno)["client_id"], "client_secret": "", "auth_method": "none"}


async def registra(meta: dict, ritorno: str) -> dict:
    """Jack si registra presso il servizio (una volta per indirizzo di ritorno, poi si ricorda). Chi non registra Jack da solo
    ma legge le schede pubbliche (Client ID Metadata Document) riceve l'indirizzo di quella di Jack: scheda_cliente()."""
    if not meta["registration_endpoint"]:
        return _con_la_scheda(ritorno)
    chiave = (meta["registration_endpoint"], ritorno)
    if chiave in _REGISTRATI:
        return _REGISTRATI[chiave]
    metodi = meta.get("metodi_auth") or []
    prove = ["none"] if (not metodi or "none" in metodi) else []
    prove += [m for m in ("client_secret_post", "client_secret_basic") if m in metodi or not metodi]
    ultimo = None
    prove = prove or ["none"]
    for metodo, coi_permessi in [(m, True) for m in prove] + ([(prove[0], False)] if meta.get("scope") else []):
        corpo = {"client_name": "Jack", "redirect_uris": [ritorno], "grant_types": ["authorization_code", "refresh_token"],
                 "response_types": ["code"], "token_endpoint_auth_method": metodo}
        if meta.get("scope") and coi_permessi:
            corpo["scope"] = meta["scope"]
        try:
            r = await _http().post(meta["registration_endpoint"], json=corpo, headers={"Accept": "application/json"},
                                   extensions={"massimo": MASSIMO_SCHEDA})
        except httpx.HTTPError:
            raise ErroreMCP("Il servizio non risponde: riprova tra poco.")
        ultimo = r
        if r.status_code in (200, 201):
            try:
                j = _diz(apri(r.content))
            except ValueError:
                break
            if not breve(j.get("client_id"), MASSIMO_INDIRIZZO):
                break
            cliente = {"client_id": j["client_id"], "client_secret": breve(j.get("client_secret"), MASSIMO_INDIRIZZO),
                       "auth_method": breve(j.get("token_endpoint_auth_method"), 60) or metodo}
            if len(_REGISTRATI) > 500:
                _REGISTRATI.clear()
            _REGISTRATI[chiave] = cliente
            return cliente
    if meta.get("con_scheda"):
        return _con_la_scheda(ritorno)
    stato = ultimo.status_code if ultimo is not None else 0
    raise ErroreMCP("Questo servizio non accetta ancora Jack" + (" (registrazione rifiutata)" if stato else "") +
                    ": riprova più avanti o scegline un altro.")


def autenticazione_cliente(m: dict, dati: dict):
    """Come Jack si fa riconoscere quando chiede i gettoni: niente segreto, segreto nel corpo o Basic."""
    segreto = m.get("client_secret")
    if not segreto:
        return None
    if m.get("auth_method") == "client_secret_basic":
        dati.pop("client_id", None)
        return (m["client_id"], segreto)
    dati["client_secret"] = segreto
    return None


# ------------------------------------------------------------------ chiamate

def _presentazione() -> dict:
    return {"protocolVersion": PROTOCOLLO, "capabilities": {}, "clientInfo": {"name": "Jack", "version": "1.0"}}


_SESSIONI: dict[str, tuple[float, str, str]] = {}  # id collegamento -> (scade, Mcp-Session-Id, nome del server)
_STRUMENTI: dict[str, tuple[float, bytes]] = {}   # il testo dell'elenco: aperto pesa molto di piu'
_contatore = iter(range(1, 10 ** 9))


def dimentica(cid: str) -> None:
    _SESSIONI.pop(cid, None)
    _STRUMENTI.pop(cid, None)


def _ricorda(dove: dict, cid: str, voce: tuple, massimo: int, peso) -> None:
    """Un ricordo in piu'. Via quelli scaduti, e i piu' vecchi se insieme pesano troppo: ogni prova di collegamento ne lascia uno."""
    dove.pop(cid, None)
    dove[cid] = voce
    adesso, usati = time.time(), sum(map(peso, dove.values()))
    for vecchio, v in list(dove.items()):   # in ordine: prima i piu' vecchi
        if v[0] > adesso and usati <= massimo:
            break
        usati -= peso(v)
        del dove[vecchio]


async def _manda(url: str, gettone: str, messaggio: dict, sessione: str = "", attesa: float = 40,
                 massimo: int = MASSIMO_ELENCO) -> tuple[dict | None, str]:
    """POST di un messaggio JSON-RPC. Ritorna (risposta con lo stesso id, Mcp-Session-Id)."""
    intestazioni = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json",
                    "MCP-Protocol-Version": PROTOCOLLO}
    if gettone:
        intestazioni["Authorization"] = f"Bearer {gettone}"
    if sessione:
        intestazioni["Mcp-Session-Id"] = sessione
    cercato = messaggio.get("id")
    try:
        async with _http().stream("POST", url, content=json.dumps(messaggio), headers=intestazioni,
                                  timeout=httpx.Timeout(attesa, connect=10), extensions={"massimo": massimo}) as r:
            nuova = breve(r.headers.get("mcp-session-id"), 2 * MASSIMO_INDIRIZZO) or sessione
            if r.status_code == 401:
                raise NonAutorizzato("Accesso scaduto.")
            if r.status_code == 404 and sessione:
                raise _SessioneScaduta()
            if r.status_code == 403:
                raise ErroreMCP("Il servizio non permette questa operazione a questo account.")
            if r.status_code >= 400:
                await r.aread()
                raise ErroreMCP(f"Il servizio ha risposto con un errore ({r.status_code}).")
            if cercato is None:  # una notifica: basta che sia arrivata
                await r.aread()
                return None, nuova
            tipo = r.headers.get("content-type", "")
            if "text/event-stream" in tipo:
                dati: list[str] = []
                async for riga in r.aiter_lines():
                    if riga.startswith("data:"):
                        dati.append(riga[5:].lstrip())
                    elif riga == "" and dati:
                        trovata = _risposta(dati, cercato)
                        dati = []
                        if trovata is not None:
                            return trovata, nuova
                trovata = _risposta(dati, cercato) if dati else None
                if trovata is None:
                    raise ErroreMCP("Il servizio non ha risposto.")
                return trovata, nuova
            corpo = await r.aread()
            try:
                j = apri(corpo)
            except ValueError:
                raise ErroreMCP("Il servizio ha risposto in modo strano.")
            if isinstance(j, list):
                j = next((x for x in j if isinstance(x, dict) and x.get("id") == cercato), None)
            return j if isinstance(j, dict) else None, nuova
    except httpx.TimeoutException:
        raise ErroreMCP("Il servizio ci mette troppo a rispondere: riprova tra poco.")
    except httpx.HTTPError:
        raise ErroreMCP("Il servizio non risponde: riprova tra poco.")


class _SessioneScaduta(ErroreMCP):
    pass


def _risposta(righe: list[str], cercato) -> dict | None:
    try:
        j = apri("\n".join(righe).encode())
    except ValueError:
        return None
    return j if isinstance(j, dict) and j.get("id") == cercato else None


async def _sessione(url: str, gettone: str, cid: str, nuova: bool = False) -> str:
    voce = _SESSIONI.get(cid)
    if voce and not nuova and voce[0] > time.time():
        return voce[1]
    risposta, sessione = await _manda(url, gettone, {"jsonrpc": "2.0", "id": next(_contatore), "method": "initialize",
                                                     "params": _presentazione()})
    if not risposta or "error" in risposta:
        raise ErroreMCP("Il servizio non ha accettato la connessione.")
    nome = str(_diz(_diz(risposta.get("result")).get("serverInfo")).get("name") or "")[:80]
    await _manda(url, gettone, {"jsonrpc": "2.0", "method": "notifications/initialized"}, sessione)
    _ricorda(_SESSIONI, cid, (time.time() + DURATA_SESSIONE, sessione, nome), MASSIME_SESSIONI, lambda _: 1)
    return sessione


async def _chiedi(url: str, gettone: str, cid: str, metodo: str, parametri: dict, attesa: float = 40,
                  massimo: int = MASSIMO_ELENCO) -> dict:
    sessione = await _sessione(url, gettone, cid)
    messaggio = {"jsonrpc": "2.0", "id": next(_contatore), "method": metodo, "params": parametri}
    try:
        risposta, _ = await _manda(url, gettone, messaggio, sessione, attesa, massimo)
    except _SessioneScaduta:
        sessione = await _sessione(url, gettone, cid, nuova=True)
        risposta, _ = await _manda(url, gettone, messaggio, sessione, attesa, massimo)
    if not risposta:
        raise ErroreMCP("Il servizio non ha risposto.")
    if "error" in risposta:
        errore = _diz(risposta["error"])
        raise ErroreMCP(f"Il servizio dice: {str(errore.get('message') or 'errore')[:300]}")
    return _diz(risposta.get("result"))


def _forma(p, radice: dict, conto: list[int], livello: int = 0) -> str:
    """Che cosa vuole un parametro, in breve: «string», «uno tra contacts|companies», «elenco di {filters*: …}». Senza i valori ammessi e i campi annidati l'AI tirava a indovinare
    e sprecava un giro per ogni errore (HubSpot, 25/12/2026)."""
    conto[0] -= 1   # quanti pezzi si guardano ancora: uno schema fatto apposta non deve costare tempo
    if conto[0] < 0:
        return ""
    p = _diz(p)
    rif = p.get("$ref")
    if isinstance(rif, str) and rif.startswith("#/") and rif.count("/") == 2 and len(rif) < 200:
        _, gruppo, nome = rif.split("/")
        p = _diz(_diz(radice.get(gruppo)).get(nome))
    ammessi = [str(v)[:40] for v in _elenco(p.get("enum"))[:16] if isinstance(v, (str, int, float))]
    if ammessi:
        return ("uno tra " + "|".join(ammessi) + ("|…" if len(p["enum"]) > 16 else ""))[:260]
    tipo = p.get("type")
    tipo = "/".join(x for x in tipo[:4] if isinstance(x, str) and x != "null") if isinstance(tipo, list) else str(tipo or "")
    if livello < 4:
        scelte = _elenco(p.get("anyOf")) or _elenco(p.get("oneOf"))
        if scelte:
            forme = [f for f in (_forma(x, radice, conto, livello + 1) for x in scelte[:4]) if f and f != "null"]
            return " o ".join(dict.fromkeys(forme))[:260]
        if tipo == "array" and isinstance(p.get("items"), dict) and (dentro := _forma(p["items"], radice, conto, livello + 1)):
            return f"elenco di {dentro}"[:260]
        if campi := _diz(p.get("properties")):
            servono = {r for r in _elenco(p.get("required")) if isinstance(r, str)}
            return ("{" + ", ".join(f"{str(n)[:40]}{'*' if n in servono else ''}: {_forma(c, radice, conto, livello + 1) or '?'}" for n, c in islice(campi.items(), 8)) + "}")[:260]
    return tipo[:60]


def _magro(t) -> dict | None:
    """Di uno strumento, quello che Jack usa: il nome, a che cosa serve, i primi parametri, se legge o cancella."""
    nome = breve(_diz(t).get("name"), 200)
    if not nome:
        return None
    schema = _diz(t.get("inputSchema"))
    parametri = [(str(n), _diz(p)) for n, p in islice(_diz(schema.get("properties")).items(), 15)]
    richiesti = {r for r in _elenco(schema.get("required")) if isinstance(r, str)}
    conto = [300]
    note = _diz(t.get("annotations"))
    return {"name": nome, "description": str(t.get("description") or "").strip()[:300],
            "inputSchema": {"properties": {n[:100]: {"type": _forma(p, schema, conto), "description": str(p.get("description") or "")[:80]}
                                           for n, p in parametri},
                            "required": [n[:100] for n, _ in parametri if n in richiesti]},
            "annotations": {k: bool(note[k]) for k in ("readOnlyHint", "destructiveHint") if k in note}}


async def strumenti(url: str, gettone: str, cid: str) -> list[dict]:
    """Gli strumenti che il servizio offre (ricordati per qualche minuto)."""
    voce = _STRUMENTI.get(cid)
    if voce and voce[0] > time.time():
        return json.loads(voce[1])
    elenco, cursore = [], None
    for _ in range(5):
        risultato = await _chiedi(url, gettone, cid, "tools/list", {"cursor": cursore} if cursore else {})
        elenco += [t for t in map(_magro, _elenco(risultato.get("tools"))[:MASSIMO_STRUMENTI - len(elenco)]) if t]
        cursore = breve(risultato.get("nextCursor"), MASSIMO_INDIRIZZO)
        if not cursore or len(elenco) >= MASSIMO_STRUMENTI:
            break
    dati = json.dumps(elenco, ensure_ascii=False, separators=(",", ":")).encode()
    _ricorda(_STRUMENTI, cid, (time.time() + DURATA_SESSIONE, dati), RICORDATI, lambda v: len(v[1]))
    return elenco


async def presentati(url: str, gettone: str, cid: str) -> dict:
    elenco = await strumenti(url, gettone, cid)
    return {"nome": (_SESSIONI.get(cid) or (0, "", ""))[2], "strumenti": [t["name"] for t in elenco]}


def solo_lettura(strumento: dict) -> bool:
    note = strumento.get("annotations") or {}
    return bool(note.get("readOnlyHint")) and not note.get("destructiveHint")


def distruttivo(strumento: dict) -> bool:
    note = strumento.get("annotations") or {}
    return bool(note.get("destructiveHint")) or bool(re.search(r"(?i)delete|remove|destroy|drop|trash|archive|cancel",
                                                               strumento.get("name", "")))


def verso_altri(strumento: dict) -> bool:
    """Arriva ad altre persone (un messaggio, un commento, una condivisione), dal nome: si conferma ogni volta."""
    nome = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", strumento.get("name", "")).lower()
    return bool(re.search(r"(?:^|[^a-z])(?:e?mail|send|reply|respond|forward|post|tweet|publish|share|invite|comment|message|dm|notify|"
                          r"manda|invia|rispondi|inoltra|pubblica|condividi|invita|commenta|messaggio)", nome))


def testo_risultato(risultato: dict) -> str:
    """Il risultato di tools/call come testo per Jack."""
    pezzi = []
    for parte in _elenco(risultato.get("content")):
        if not isinstance(parte, dict):
            continue
        if parte.get("type") == "text":
            pezzi.append(str(parte.get("text") or ""))
        elif parte.get("type") == "resource" and isinstance(parte.get("resource"), dict):
            ris = parte["resource"]
            pezzi.append(str(ris.get("text") or f"[file: {ris.get('uri', '')}]"))
        elif parte.get("type") == "resource_link":
            pezzi.append(f"[{parte.get('name') or 'link'}: {parte.get('uri', '')}]")
        elif parte.get("type") in ("image", "audio"):
            pezzi.append(f"[{parte['type']} non mostrato]")
    if not pezzi and risultato.get("structuredContent") is not None:
        pezzi.append(json.dumps(risultato["structuredContent"], ensure_ascii=False)[:MAX_TESTO])
    testo = "\n".join(p for p in pezzi if p).strip() or "(nessun contenuto)"
    if risultato.get("isError"):
        testo = "ERRORE dallo strumento: " + testo
    return testo if len(testo) <= MAX_TESTO else testo[:MAX_TESTO] + "\n[...tagliato]"


async def usa(url: str, gettone: str, cid: str, nome: str, argomenti: dict) -> str:
    from . import connettori
    risultato = await _chiedi(url, gettone, cid, "tools/call", {"name": nome, "arguments": argomenti or {}}, attesa=90,
                              massimo=connettori.MASSIMO_RISPOSTA)
    return testo_risultato(risultato)
