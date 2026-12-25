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
    if via == "/mcp":
        return httpx.Response(405 if host != "vuoto.example" else 404)
    if via.startswith("/.well-known/oauth-protected-resource") and host != "vuoto.example":
        return httpx.Response(200, json={"resource": f"https://{host}/mcp", "authorization_servers": [f"https://{host}"], "scopes_supported": ["leggi"]})
    if via.startswith("/.well-known/oauth-authorization-server") and host != "vuoto.example":
        base = {"authorization_endpoint": f"https://{host}/a", "token_endpoint": f"https://{host}/t"}
        if host != "scheda.example":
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


asyncio.run(prove())
pagina()
print("OK scheda dei connettori")
