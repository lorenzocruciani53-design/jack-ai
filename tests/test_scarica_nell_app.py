"""«Scarica l'app» non si dice a chi ce l'ha gia' (24/12/2026: nel programma per Windows il menu del nome la offriva ancora).
- Dentro il programma per computer non c'e' nel menu del nome ne' all'accesso, e la pagina Scarica dice «Stai già usando l'app».
- Nel browser c'e' ancora, dappertutto.
Server vero su una porta libera, pagina vera in un browser senza finestra. Uso: python tests/test_scarica_nell_app.py"""
import os
import pathlib
import socket
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(JACK_APERTO="1", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="",
                  SECRET_KEY="prova-scarica", AMMINISTRATORI="lia@prova.it")
import asyncio  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402

from app import auth, main, users  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:700], flush=True)


if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
with socket.socket() as _s:
    _s.bind(("127.0.0.1", 0))
    PORTA = _s.getsockname()[1]
SITO = f"http://jack.localhost:{PORTA}"  # come online: a 127.0.0.1 (il server di casa) «Scarica l'app» non c'e' comunque
users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
# Come pywebview: il programma si fa riconoscere un attimo dopo che la pagina e' pronta.
PONTE = """addEventListener("load", () => setTimeout(() => { window.pywebview = { api: { barre: async () => ({}), versione_app: async () => ({}) } }; dispatchEvent(new Event("pywebviewready")); }, 250));"""
VISTE = """(async () => { const t = await (await fetch("/static/novita.js")).text();
    localStorage.setItem("jack_novita_viste", JSON.stringify([...t.matchAll(/id: "([\\w-]+)"/g)].map((m) => m[1]))); })()"""
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)


async def tutto(b):
    for nome, codice in (("nel browser", ""), ("dentro il programma", PONTE)):
        dentro = bool(codice)
        s = await b.scheda()
        if codice:
            await s.manda("Page.addScriptToEvaluateOnNewDocument", source=codice)
        await s.apri(SITO + "/login", quando="!!document.querySelector('.a-piede-legale')")
        await s.finche("!!window.pywebview" if dentro else "true", 5)
        c = await s.valuta("""!!document.querySelector('.a-piede-legale a[href="/scarica"]')""")
        ver(c is not dentro, f"{nome}, all'accesso: «Scarica l'app» {'non c è' if dentro else 'c è'}", c)
        await s.apri(SITO + "/scarica", quando="!!document.getElementById('gia')")
        await s.finche("!!window.pywebview" if dentro else "true", 5)
        c = await s.valuta("getComputedStyle(document.getElementById('gia')).display")
        ver((c != "none") is dentro, f"{nome}, pagina Scarica: «Stai già usando l'app» {'c è' if dentro else 'non c è'}", c)
        await s.apri(SITO + "/salute", {auth.COOKIE_NAME: auth.create_session_token("lia")}, attesa=0)
        await s.valuta(VISTE)
        await s.apri(SITO + "/chat", quando="!!document.querySelector('#btn-utente')")
        await s.finche("!!window.pywebview" if dentro else "true", 5)
        await s.valuta("document.querySelector('#btn-utente').click()")
        await s.finche("document.querySelector('#menu-contestuale .voce-menu')", 5)
        c = await s.valuta("document.querySelector('#menu-contestuale')?.innerText") or ""
        ver("Impostazioni" in c and ("Scarica l'app" in c) is not dentro, f"{nome}, menu del nome: «Scarica l'app» {'non c è' if dentro else 'c è'}", c)
        ver(await s.valuta("window.dentroApp()") is dentro, f"{nome}: il giro delle novita' lo sa")


async def prova():
    async with pilota.Browser("--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1 , EXCLUDE jack.localhost", rete=True) as b:
        await tutto(b)


novita = (RADICE / "static" / "novita.js").read_text(encoding="utf-8")
ver('id: "scarica-app", dove: "#btn-utente", apri: apriMenu, chiudi: chiudiMenu, solo: () => !window.dentroApp()' in novita, "novita': «Jack come app» solo a chi non ce l'ha")
try:
    asyncio.run(asyncio.wait_for(prova(), 150))
except Exception as exc:  # noqa: BLE001
    ver(False, "la prova si e' fermata", f"{type(exc).__name__}: {exc}")
print(f"\n{fatti - ko} su {fatti}")
sys.stdout.flush()
os._exit(1 if ko else 0)
