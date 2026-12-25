"""Ricontrolla dal vero le app del catalogo: accettano ancora Jack e aprono la loro pagina d'accesso?
Uso: python scripts/prova_connettori.py [id ...]   (circa un minuto; non entra in nessun account e non usa le AI)
«FORSE» vuol dire quasi sempre che il sito blocca i programmi: aprire l'indirizzo in un browser vero."""
import asyncio
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if (RADICE / ".env").exists():  # mai il database vero
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
            os.environ[m[1]] = ""
from app import connettori, mcp_client  # noqa: E402

import httpx  # noqa: E402

RITORNO = "https://jack-ai-eu.onrender.com/connettori/ritorno"
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
           "Accept": "text/html", "Accept-Language": "it-IT,it;q=0.9,en;q=0.8"}
MALE = re.compile(r"invalid[_ ](client|redirect|request|scope|target)|unauthorized_client|redirect_uri|not registered", re.I)


async def prova(c: httpx.AsyncClient, info: dict) -> str:
    try:
        meta = await asyncio.wait_for(mcp_client.scopri(info["url"], registrazione=not info.get("chiavi")), 30)
        if info.get("chiavi"):
            return "PRESTO (vuole la chiave di Jack)"
        chi = await asyncio.wait_for(mcp_client.registra(meta, RITORNO), 30)
    except mcp_client.SenzaAccesso:
        s = await asyncio.wait_for(mcp_client.presentati(info["url"], "", "prova-" + info["nome"]), 30)
        return f"OK senza account, {len(s['strumenti'])} strumenti"
    p = {"client_id": chi["client_id"], "redirect_uri": RITORNO, "response_type": "code", "state": "x" * 24,
         "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", "code_challenge_method": "S256"}
    if not info.get("senza_risorsa"):
        p["resource"] = meta["resource"]
    if meta.get("scope"):
        p["scope"] = meta["scope"]
    a = meta["authorization_endpoint"]
    r = await c.get(a + ("&" if "?" in a else "?") + urlencode(p))
    fine, testo = str(r.url), re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", r.text)[:5000]
    if male := MALE.search((fine if re.search(r"[?&#]error=", fine) else "") + testo):
        return f"NO {male[0]}"
    return "NO torna subito indietro" if fine.startswith(RITORNO) else "OK" if r.status_code < 400 else f"FORSE {r.status_code} {fine[:70]}"


async def main() -> None:
    app = {k: v for k, v in connettori.CATALOGO.items() if v["tipo"] == "mcp" and (not sys.argv[1:] or k in sys.argv[1:])}
    insieme = asyncio.Semaphore(30)

    async def una(c, k, info):
        async with insieme:
            try:
                return k, await prova(c, info)
            except Exception as e:
                return k, "NO " + (str(e) or type(e).__name__)[:90]
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=BROWSER) as c:
        esiti = await asyncio.gather(*(una(c, k, v) for k, v in app.items()))
    for k, e in sorted(esiti, key=lambda x: x[1]):
        if not e.startswith("OK"):
            print(f"{k}: {e}")
    print(f"{sum(e.startswith('OK') for _, e in esiti)} su {len(esiti)} pronte")


if __name__ == "__main__":
    asyncio.run(main())
