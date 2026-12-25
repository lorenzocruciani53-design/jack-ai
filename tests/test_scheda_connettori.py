"""La scheda pubblica di Jack per i connettori (Client ID Metadata Document) e i servizi che rispondono in modo insolito."""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if (RADICE / ".env").exists():  # mai i servizi veri nelle prove
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
            os.environ[m[1]] = ""
from app import config, mcp_client as m  # noqa: E402

assert not config.SUPABASE_URL
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

RITORNO = "https://jack.example/connettori/ritorno"
VISTI: list[dict] = []


def _servizio(richiesta: httpx.Request) -> httpx.Response:
    host, via = richiesta.url.host, richiesta.url.path
    if host == "aperto.example" and via == "/mcp":  # come trivago: risponde a tutti ma dichiara anche un accesso
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 0, "result": {}})
    if via == "/mcp":
        return httpx.Response(405 if host != "vuoto.example" else 404)
    if via.startswith("/.well-known/oauth-protected-resource") and host != "vuoto.example":
        return httpx.Response(200, json={"resource": f"https://{host}/mcp", "authorization_servers": [f"https://{host}"], "scopes_supported": ["leggi"]})
    if via.startswith("/.well-known/oauth-authorization-server") and host != "vuoto.example":
        base = {"authorization_endpoint": f"https://{host}/a", "token_endpoint": f"https://{host}/t"}
        if host not in ("scheda.example", "aperto.example"):
            base["registration_endpoint"] = f"https://{host}/r"
        if host in ("scheda.example", "rifiuta.example"):
            base["client_id_metadata_document_supported"] = True
        return httpx.Response(200, json=base)
    if via == "/r":
        corpo = json.loads(richiesta.content)
        VISTI.append(corpo)
        if host == "rifiuta.example" or (host == "permessi.example" and "scope" in corpo):
            return httpx.Response(400, json={"error": "invalid_client_metadata"})
        return httpx.Response(201, json={"client_id": "abc"})
    return httpx.Response(404)


async def prove() -> None:
    cliente = httpx.AsyncClient(transport=httpx.MockTransport(_servizio))
    m._http = lambda: cliente
    scheda = "https://jack.example" + m.SCHEDA
    for host, atteso in (("scheda.example", scheda), ("rifiuta.example", scheda), ("permessi.example", "abc")):
        chi = await m.registra(await m.scopri(f"https://{host}/mcp"), RITORNO)
        assert chi["client_id"] == atteso, (host, chi)
    assert "scope" not in VISTI[-1], "l'ultimo tentativo è senza i permessi"
    try:
        await m.scopri("https://aperto.example/mcp")
    except m.SenzaAccesso:
        pass
    else:
        raise AssertionError("si usa senza account")
    try:
        await m.scopri("https://vuoto.example/mcp")
    except m.ErroreMCP as e:
        assert "connettore MCP" in str(e)
    else:
        raise AssertionError("un indirizzo qualunque non è un connettore")


def pagina() -> None:
    from app.main import app
    r = TestClient(app).get(m.SCHEDA)
    d = r.json()
    assert r.status_code == 200 and d["client_id"].endswith(m.SCHEDA) and d["redirect_uris"] == [d["client_uri"] + "/connettori/ritorno"], d
    assert d["token_endpoint_auth_method"] == "none" and "secret" not in r.text
    assert (RADICE / "static" / d["logo_uri"].split("/static/")[1]).is_file()


async def regole() -> None:
    """Conti e pagamenti: mai «Sempre». Le app con tanti strumenti: gli altri si trovano cercando. Chi si era collegato prima resta collegato."""
    import time
    from app import connettori as c, connettori_strumenti as s
    chiesto = []

    async def consenso(scheda, sempre):
        chiesto.append((scheda["dove"], sempre))
        return False
    strumenti = [{"name": f"cosa_{i}", "description": "", "inputSchema": {}} for i in range(60)] + [{"name": "crea_fattura", "inputSchema": {}}]

    async def finto(stato, voce, funzione, *a):
        return strumenti
    s._mcp = finto
    for servizio in ("stripe", "trello"):
        voce = {"id": "c1", "servizio": servizio, "account": "", "nome": "", "titolo": ""}
        c.collegati = lambda u, v=voce: [v]
        await s.connettore_usa({"username": "ada"}, {"connettore": "c1", "strumento": "crea_fattura"}, consenso)
    assert [x[1] for x in chiesto] == [False, True], chiesto
    tutti = await s.connettore_strumenti({"username": "ada"}, {"connettore": "c1"})
    assert "crea_fattura" in tutti.split("Altri")[1]
    assert "cosa_1" not in await s.connettore_strumenti({"username": "ada"}, {"connettore": "c1", "cerca": "fattura"})
    # Un elenco enorme si ferma a un tetto (non entrava nelle AI gratuite), e chi sbaglia i parametri li vede subito.
    strumenti[:] = [{"name": f"cerca_{i}", "description": "d" * 220, "annotations": {"readOnlyHint": True},
                     "inputSchema": {"properties": {f"p{j}": {"type": "string", "description": "e" * 80} for j in range(10)}, "required": ["p0"]}} for i in range(30)]
    tutti = await s.connettore_strumenti({"username": "ada"}, {"connettore": "c1"})
    assert len(tutti) < s._TETTO_STRUMENTI + 1500 and "cerca_0:" in tutti and "cerca_29" in tutti.split("Altri")[1], len(tutti)

    async def sbaglia(stato, voce, funzione, *a):
        if not a:
            return strumenti
        if a[1].get("p0") == "rotto":
            raise c.ErroreConnettore("Trello: Il servizio dice: Invalid params")
        return "ERRORE dallo strumento: manca p0" if not a[1] else "ecco"
    s._mcp = sbaglia
    # Chi ha solo letto non ha «già fatto una parte»; chi ha cambiato qualcosa sì (HubSpot, 25/12/2026).
    from types import SimpleNamespace
    from app import ricevute
    async def si(scheda, sempre):
        return True
    strumenti.append({"name": "crea_scheda", "inputSchema": {}})
    st = {"username": "ada", "quaderno": SimpleNamespace(passi=[("connettore_usa(cerca_1)", True, "ecco")])}
    await s.connettore_usa(st, {"connettore": "c1", "strumento": "cerca_1", "argomenti": {"p0": "x"}}, si)
    assert ricevute._fatto_ma_interrotto(st) == "", ricevute._fatto_ma_interrotto(st)
    await s.connettore_usa(st, {"connettore": "c1", "strumento": "crea_scheda", "argomenti": {"p0": "x"}}, si)
    assert "già fatto una parte" in ricevute._fatto_ma_interrotto(st)
    usa = lambda dati: s.connettore_usa({"username": "ada"}, {"connettore": "c1", "strumento": "cerca_1", "argomenti": dati}, consenso)
    assert "p0* (string)" in await usa({}) and await usa({"p0": "x"}) == "ecco"
    try:
        await usa({"p0": "rotto"})
        raise AssertionError("doveva dire l'errore")
    except c.ErroreConnettore as e:
        assert "Invalid params" in str(e) and "p0* (string)" in str(e)
    s._mcp = finto

    mandati = []

    class Rete:
        async def post(self, url, data=None, **k):
            mandati.append(data)
            return httpx.Response(200, json={"access_token": "nuovo", "expires_in": 3600})
    c.http = lambda: Rete()
    c._modifica = lambda *a: None
    config.CANVA_CLIENT_ID, config.CANVA_CLIENT_SECRET = "nuovo-cliente", "s"
    for metodo, atteso in (("none", "vecchio"), ("client_secret_post", "nuovo-cliente")):
        segreto = {"access": "a", "refresh": "r", "scade": time.time() - 5,
                   "mcp": {"token_endpoint": "https://x.example/t", "client_id": "vecchio", "auth_method": metodo, "resource": ""}}
        voce = {"id": "v" + metodo, "servizio": "canva", "segreto": c._cifra(segreto)}
        c._salvati = lambda u, v=voce: [v]
        assert await c.gettone("ada", voce) == "nuovo"
        assert mandati[-1]["client_id"] == atteso and "resource" not in mandati[-1], mandati[-1]
    # Dropbox: collegamento che dura. Zoom: chiave solo nell'intestazione.
    from app import mcp_client
    vero = mcp_client.scopri
    try:
        for servizio, metodi, atteso in (("dropbox", ["client_secret_post", "client_secret_basic"], "client_secret_post"),
                                         ("zoom", ["client_secret_basic"], "client_secret_basic"), ("github", [], "client_secret_post")):
            async def scopri(*a, m=metodi, **k):
                return {"authorization_endpoint": "https://x.example/a", "token_endpoint": "https://x.example/t",
                        "resource": "https://x.example", "scope": "meeting:read:search workflow:write:definition", "metodi_auth": m}
            mcp_client.scopri = scopri
            nome = c.CATALOGO[servizio]["chiavi"]
            setattr(config, nome + "_CLIENT_ID", "io"), setattr(config, nome + "_CLIENT_SECRET", "s")
            url = await c.inizia("ada", servizio, RITORNO)
            assert ("token_access_type=offline" in url) == (servizio == "dropbox"), url
            assert ("workflow" in url) == (servizio != "zoom") and url.count("scope=") == 1, url  # Zoom: solo i permessi accesi nell'app di Jack
            flusso = list(c._FLUSSI.values())[-1]
            assert flusso["mcp"]["auth_method"] == atteso, flusso["mcp"]
    finally:
        mcp_client.scopri = vero
        c._FLUSSI.clear()
    c._pulisci()
    try:
        await c.inizia("ada", "whatsapp", RITORNO)
    except c.ErroreConnettore as e:
        assert "Jack Code" in str(e)
    else:
        raise AssertionError("WhatsApp non si collega da qui")


def catalogo() -> None:
    from app import connettori as c
    from app.catalogo_app import ALTRE
    assert all(v["url"].startswith("https://") for v in ALTRE.values() if v["tipo"] == "mcp")
    for v in c.CATALOGO.values():  # le app con la chiave di Jack hanno il loro posto nella configurazione
        assert not v.get("chiavi") or hasattr(config, v["chiavi"] + "_CLIENT_SECRET"), v
    for titolo, _, ids in c.CATEGORIE:
        if titolo.startswith("Pagamenti"):
            assert all(c.CATALOGO[i].get("soldi") or i in ("shopify", "morningstar", "coingecko", "cryptocom") for i in ids)


asyncio.run(prove())
asyncio.run(regole())
catalogo()
pagina()
print("OK scheda dei connettori")
