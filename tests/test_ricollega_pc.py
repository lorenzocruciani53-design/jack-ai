"""Password cambiata, o «Esci da tutti»: il computer si stacca da Jack, e si ricollega con un tocco.
- «Avviare la connessione?» torna da sola: nella finestra dove hai cambiato la password, e quando riapri Jack.
- In «I tuoi PC» c'e' «Collega questo PC», non «Scollega».
- Un altro «no» del server, o la rete che manca, non fanno chiedere niente.
Server vero su una porta libera, programma vero (app/agente_pc.py e il ponte di desktop/jack_windows.py, come dentro Jack.exe) su una
cartella di prova, pagina vera in un browser senza finestra. Niente Jack vero, niente avvio automatico.
Uso: python tests/test_ricollega_pc.py"""
import os
import pathlib
import socket
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""


def porta_libera() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORTA = porta_libera()
B = f"http://127.0.0.1:{PORTA}"
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_ricollega_"))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="",
                  SECRET_KEY="prova-ricollega", AMMINISTRATORI="lia@prova.it", JACK_PC_DATI=str(PROVA / "pc"), JACK_INDIRIZZO=B)
import asyncio  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import types  # noqa: E402

sys.path[:0] = [str(RADICE), str(RADICE / "tests"), str(RADICE / "desktop")]
import pilota  # noqa: E402
import uvicorn  # noqa: E402
from fastapi import Request  # noqa: E402

from app import agente_pc, auth, collegamento_pc, main, storage, users  # noqa: E402
import jack_windows as jw  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:700], flush=True)


if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
assert jw.INDIRIZZO == B and str(agente_pc._file_config()).startswith(str(PROVA)), "mai il Jack vero, mai la cartella vera"
agente_pc.PORTA_TURNO = porta_libera()  # su questo PC puo' esserci Jack acceso
jw.COMPILATO = True                     # come dentro Jack.exe: lo stato lo scrive il sottofondo, la finestra lo legge
jw.avvio_automatico = lambda si: True   # niente nel registro di Windows
jw.assicura_sfondo = lambda: None       # il sottofondo e' il filo qui sotto
jw.chiedi_sul_pc = lambda utente: True
# Come col database vero: li' il codice di un PC dipende anche dalla password (collegamento_pc._base_firma).
collegamento_pc.storage = types.SimpleNamespace(**{**vars(storage), "is_persistente": lambda: True})
users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
ponte, finto = jw.Ponte(), {}


@main.app.post("/prova-ponte/{nome}", include_in_schema=False)
async def _ponte(nome: str, request: Request):
    """Quello che fa pywebview: la pagina chiama il programma. «finto» cambia solo quello che la pagina legge."""
    assert nome in ("stato_pc", "collega_pc", "scollega_pc")
    esito = await asyncio.to_thread(getattr(ponte, nome), *(await request.json()))
    return {**esito, **finto} if nome == "stato_pc" else esito


PONTE = """window.pywebview = { api: Object.fromEntries(["stato_pc", "collega_pc", "scollega_pc"].map((n) => [n, async (...a) =>
  (await fetch("/prova-ponte/" + n, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(a) })).json()])) };"""
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
fermo = threading.Event()
threading.Thread(target=agente_pc.servizio, args=(B, fermo), daemon=True).start()
while not server.started:
    time.sleep(0.05)

SCHEDA = "document.querySelector('.overlay-conferma.filo:not(.esce)')"
VISIBILI = "[...document.querySelectorAll('button')].filter((x) => x.getBoundingClientRect().width > 0)"


async def tutto():
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=PONTE)
        await s.apri(B + "/salute", {auth.COOKIE_NAME: auth.create_session_token("lia")}, attesa=0)
        # Niente giro delle Novita': la domanda aspetta che sia finito.
        await s.valuta("""(async () => { const t = await (await fetch("/static/novita.js")).text();
            localStorage.setItem("jack_novita_viste", JSON.stringify([...t.matchAll(/id: "([\\w-]+)"/g)].map((m) => m[1]))); })()""")

        async def domanda(secondi: float = 20) -> bool:
            return await s.finche(f"{SCHEDA}?.innerText.includes('Avviare la connessione?')", secondi)

        async def rispondi(quale: str) -> None:
            await s.valuta(f"{SCHEDA}.querySelector('{quale}').click()")

        async def collegato(secondi: float = 25) -> bool:
            fine = time.monotonic() + secondi
            while time.monotonic() < fine:
                if await s.valuta("fetch('/api/code/pc').then((r) => r.json()).then((d) => d.pc.some((x) => x.acceso))") is True:
                    return True
                await asyncio.sleep(0.2)
            return False

        async def staccato(secondi: float = 25) -> str:
            """Il motivo scritto dal programma quando il server gli ha detto di no."""
            for _ in range(int(secondi * 10)):
                if (st := agente_pc.leggi_stato())["stato"] == "errore":
                    return st["messaggio"]
                await asyncio.sleep(0.1)
            return ""

        async def riquadro(resta: bool = False) -> dict:
            """«I tuoi PC»: che cosa offre per questo computer. Poi si chiude: finche' e' aperta la domanda aspetta."""
            await s.valuta("window.JackCode.apriCollega()")
            await s.finche("document.querySelector('.code-collega-qui .code-box button')", 8)
            r = await s.valuta("(() => { const q = document.querySelector('.code-collega-qui'); return { testo: q.innerText, tasto: q.querySelector('button').innerText.trim() }; })()")
            if not resta:
                await s.valuta("[...document.querySelectorAll('.code-collega .btn-annulla')].find((x) => x.innerText.trim() === 'Chiudi').click()")
                await s.finche("!document.querySelector('.code-collega-qui')", 5)
            return r

        # ---------------------------------------------------------------- la prima volta
        await s.apri(B + "/code", quando="!!window.JackCode")
        ver(await domanda(), "computer mai collegato: la domanda esce", s.errori)
        await rispondi(".btn-confermo")
        ver(await collegato(), "«Avvia»: collegato", agente_pc.leggi_stato())
        primo = agente_pc.leggi_config()["codice"]
        await s.apri(B + "/code", quando="!!window.JackCode")
        r = await riquadro()
        ver(r["tasto"] == "Scollega questo PC" and "Collegato come" in r["testo"], "collegato: si puo' solo scollegare", r)
        ver(not await domanda(3), "e non chiede niente")

        # ---------------------------------------------------------------- la password cambiata dalle Impostazioni
        await s.apri(B + "/chat", quando="!!document.querySelector('#btn-utente')")
        await s.valuta("document.querySelector('#btn-utente').click()")
        voce = "[...document.querySelectorAll('button,[role=menuitem],a')].filter((x) => x.innerText.trim() === 'Impostazioni' && x.getBoundingClientRect().width > 0).pop()"
        await s.finche(voce, 5)
        await s.valuta(f"({voce}).click()")
        riga = "[...document.querySelectorAll('.imp-riga')].find((x) => /^Password/.test(x.innerText.trim()))"
        await s.finche(riga, 8)
        await s.valuta(f"{riga}.querySelector('button').click()")
        campi = "[...document.querySelectorAll('input[type=password]')].filter((x) => x.getBoundingClientRect().width > 0)"
        await s.finche(f"{campi}.length === 2", 5)
        await s.valuta(f"""(() => {{ const [a, n] = {campi}; a.value = "UnaPasswordLunga5"; n.value = "UnAltraPassword6";
            [a, n].forEach((x) => x.dispatchEvent(new Event("input", {{ bubbles: true }})));
            {VISIBILI}.filter((x) => x.innerText.trim() === "Cambia").pop().click(); }})()""")
        motivo = await staccato()
        ver("non più valido" in motivo, "password cambiata: il server non accetta piu' questo computer", motivo)
        await s.manda("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)  # chiude le Impostazioni
        await s.manda("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
        ver(await s.finche("document.querySelector('#imp').hidden", 5), "Impostazioni chiuse")
        ver(await domanda(), "la domanda torna da sola, nella stessa finestra", (agente_pc.leggi_stato(), s.errori))
        testo = await s.valuta(f"{SCHEDA}?.innerText")
        ver("altro account" not in (testo or ""), "e' il suo account, non un altro", testo)
        await rispondi(".btn-confermo")
        ver(await collegato() and agente_pc.leggi_config()["codice"] != primo, "«Avvia»: di nuovo collegato, con un codice nuovo", agente_pc.leggi_stato())

        # ---------------------------------------------------------------- «Esci da tutti», e Jack riaperto dopo
        await s.apri(B + "/code", quando="!!window.JackCode")
        esci = "fetch('/api/esci-ovunque', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).then((r) => r.status)"
        esito = await s.valuta(esci)
        ver(esito == 200 and "non più valido" in await staccato(), "«Esci da tutti»: staccato anche il computer", (esito, agente_pc.leggi_stato()))
        await s.apri(B + "/code", quando="!!window.JackCode")
        ver(await domanda(), "riaprendo Jack la domanda c'e'", s.errori)
        await rispondi(".btn-annulla")
        await s.finche(f"!{SCHEDA}", 5)
        r = await riquadro(resta=True)
        ver(r["tasto"] == "Collega questo PC" and "altro account" not in r["testo"], "«Non ora»: in «I tuoi PC» c'e' «Collega questo PC»", r)
        await s.valuta("document.querySelector('.code-collega-qui button').click()")
        ver(await collegato(), "un tocco: collegato", agente_pc.leggi_stato())
        r_ok = await s.finche("document.querySelector('.code-collega-qui button')?.innerText.trim() === 'Scollega questo PC'", 8)
        ver(r_ok, "e il riquadro lo dice")

        # ---------------------------------------------------------------- quando non si deve chiedere niente
        for stato, messaggio in (("errore", "Jack online non risponde: riprovo…"), ("errore", "Jack Code non è compreso nel tuo piano."), ("collegamento", "Connessione persa: riprovo")):
            finto.update(stato=stato, messaggio=messaggio)
            await s.valuta("localStorage.removeItem('jack_pc_rimandato')")  # il «Non ora» di prima non deve coprire uno sbaglio
            await s.apri(B + "/code", quando="!!window.JackCode")
            r = await riquadro()
            ver(r["tasto"] == "Scollega questo PC" and not await domanda(4), f"«{messaggio}»: nessuna domanda", r)
        # Jack aperto mentre il programma si sta ancora collegando, e il server dice di no solo dopo.
        await s.valuta(esci)
        ver("non più valido" in await staccato() and not await domanda(4), "si sta ancora collegando: non chiede")
        finto.clear()
        ver(await domanda(8), "il «no» che arriva dopo: la domanda esce senza riaprire Jack", s.errori)
        ver(not s.errori, "nessun errore nella pagina", s.errori)


try:
    asyncio.run(asyncio.wait_for(tutto(), 240))
except Exception as exc:  # noqa: BLE001
    ver(False, "la prova si e' fermata", f"{type(exc).__name__}: {exc} {json.dumps(agente_pc.leggi_stato(), ensure_ascii=False)}")
fermo.set()
agente_pc.ferma_thread()
shutil.rmtree(PROVA, ignore_errors=True)
print(f"\n{fatti - ko} su {fatti}")
sys.stdout.flush()
os._exit(1 if ko else 0)
