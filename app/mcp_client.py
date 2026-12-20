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
from urllib.parse import urlparse

import httpx

PROTOCOLLO = "2025-06-18"
DURATA_SESSIONE = 10 * 60
MAX_TESTO = 15000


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
        r = await _http().get(url, headers={"Accept": "application/json", "MCP-Protocol-Version": PROTOCOLLO})
    except httpx.HTTPError:
        return None
    if r.status_code != 200:
        return None
    try:
        dati = r.json()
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
                               headers={"Accept": "application/json, text/event-stream"})
        www = r.headers.get("www-authenticate", "")
        pubblico = r.status_code < 400
        if r.status_code >= 400 and r.status_code not in (401, 403):
            raise ErroreMCP("A questo indirizzo non c'e' un connettore MCP: controlla che sia giusto.")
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
    if pubblico and not risorsa_meta:
        raise SenzaAccesso("")
    emittente = (risorsa_meta or {}).get("authorization_servers", [_origine(url)])[0]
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
    if registrazione and not meta.get("registration_endpoint"):
        raise ErroreMCP("Questo servizio non permette ancora a Jack di collegarsi da solo.")
    for chiave in ("authorization_endpoint", "token_endpoint", "registration_endpoint"):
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
        "resource": (risorsa_meta or {}).get("resource") or url, "scope": scope,
        "metodi_auth": meta.get("token_endpoint_auth_methods_supported") or [],
    }


_REGISTRATI: dict[tuple[str, str], dict] = {}


async def registra(meta: dict, ritorno: str) -> dict:
    """Jack si registra presso il servizio (una volta per indirizzo di ritorno, poi si ricorda)."""
    chiave = (meta["registration_endpoint"], ritorno)
    if chiave in _REGISTRATI:
        return _REGISTRATI[chiave]
    metodi = meta.get("metodi_auth") or []
    prove = ["none"] if (not metodi or "none" in metodi) else []
    prove += [m for m in ("client_secret_post", "client_secret_basic") if m in metodi or not metodi]
    ultimo = None
    for metodo in prove or ["none"]:
        corpo = {"client_name": "Jack", "redirect_uris": [ritorno], "grant_types": ["authorization_code", "refresh_token"],
                 "response_types": ["code"], "token_endpoint_auth_method": metodo}
        if meta.get("scope"):
            corpo["scope"] = meta["scope"]
        try:
            r = await _http().post(meta["registration_endpoint"], json=corpo, headers={"Accept": "application/json"})
        except httpx.HTTPError:
            raise ErroreMCP("Il servizio non risponde: riprova tra poco.")
        ultimo = r
        if r.status_code in (200, 201):
            try:
                j = r.json()
            except ValueError:
                break
            if not j.get("client_id"):
                break
            cliente = {"client_id": j["client_id"], "client_secret": j.get("client_secret", ""),
                       "auth_method": j.get("token_endpoint_auth_method") or metodo}
            if len(_REGISTRATI) > 500:
                _REGISTRATI.clear()
            _REGISTRATI[chiave] = cliente
            return cliente
    stato = ultimo.status_code if ultimo is not None else 0
    raise ErroreMCP("Questo servizio non accetta ancora Jack" + (" (registrazione rifiutata)" if stato else "") +
                    ": riprova piu' avanti o scegline un altro.")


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
_STRUMENTI: dict[str, tuple[float, list]] = {}
_contatore = iter(range(1, 10 ** 9))


def dimentica(cid: str) -> None:
    _SESSIONI.pop(cid, None)
    _STRUMENTI.pop(cid, None)


async def _manda(url: str, gettone: str, messaggio: dict, sessione: str = "", attesa: float = 40) -> tuple[dict | None, str]:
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
                                  timeout=httpx.Timeout(attesa, connect=10)) as r:
            nuova = r.headers.get("mcp-session-id", "") or sessione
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
                j = json.loads(corpo)
            except ValueError:
                raise ErroreMCP("Il servizio ha risposto in modo strano.")
            if isinstance(j, list):
                j = next((x for x in j if isinstance(x, dict) and x.get("id") == cercato), None)
            return j, nuova
    except httpx.TimeoutException:
        raise ErroreMCP("Il servizio ci mette troppo a rispondere: riprova tra poco.")
    except httpx.HTTPError:
        raise ErroreMCP("Il servizio non risponde: riprova tra poco.")


class _SessioneScaduta(ErroreMCP):
    pass


def _risposta(righe: list[str], cercato) -> dict | None:
    try:
        j = json.loads("\n".join(righe))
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
    nome = ((risposta.get("result") or {}).get("serverInfo") or {}).get("name", "")
    await _manda(url, gettone, {"jsonrpc": "2.0", "method": "notifications/initialized"}, sessione)
    _SESSIONI[cid] = (time.time() + DURATA_SESSIONE, sessione, nome)
    return sessione


async def _chiedi(url: str, gettone: str, cid: str, metodo: str, parametri: dict, attesa: float = 40) -> dict:
    sessione = await _sessione(url, gettone, cid)
    messaggio = {"jsonrpc": "2.0", "id": next(_contatore), "method": metodo, "params": parametri}
    try:
        risposta, _ = await _manda(url, gettone, messaggio, sessione, attesa)
    except _SessioneScaduta:
        sessione = await _sessione(url, gettone, cid, nuova=True)
        risposta, _ = await _manda(url, gettone, messaggio, sessione, attesa)
    if not risposta:
        raise ErroreMCP("Il servizio non ha risposto.")
    if "error" in risposta:
        errore = risposta["error"] or {}
        raise ErroreMCP(f"Il servizio dice: {str(errore.get('message') or 'errore')[:300]}")
    return risposta.get("result") or {}


async def strumenti(url: str, gettone: str, cid: str) -> list[dict]:
    """Gli strumenti che il servizio offre (ricordati per qualche minuto)."""
    voce = _STRUMENTI.get(cid)
    if voce and voce[0] > time.time():
        return voce[1]
    elenco, cursore = [], None
    for _ in range(5):
        risultato = await _chiedi(url, gettone, cid, "tools/list", {"cursor": cursore} if cursore else {})
        elenco += [t for t in risultato.get("tools") or [] if isinstance(t, dict) and t.get("name")]
        cursore = risultato.get("nextCursor")
        if not cursore:
            break
    _STRUMENTI[cid] = (time.time() + DURATA_SESSIONE, elenco)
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


def testo_risultato(risultato: dict) -> str:
    """Il risultato di tools/call come testo per Jack."""
    pezzi = []
    for parte in risultato.get("content") or []:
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
    risultato = await _chiedi(url, gettone, cid, "tools/call", {"name": nome, "arguments": argomenti or {}}, attesa=90)
    return testo_risultato(risultato)
