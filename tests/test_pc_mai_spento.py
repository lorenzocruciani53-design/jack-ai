"""Quello che si vede dentro il programma per computer, e dagli altri dispositivi (24/12/2026).
- Il computer su cui sei non e' mai «spento»: se la password e' cambiata c'e' «Ricollega PC1», e un tocco lo ricollega.
- Dal telefono: «Ricollega PC1» dice che cosa fare la'; se Jack la' e' aperto e lo sta chiedendo, basta il tocco.
- Il PC che rientra da solo resta quello scelto, senza «spento».
Server vero su una porta libera, programma vero (app/agente_pc.py e il ponte di desktop/jack_windows.py) su una cartella di prova, pagina vera in
un browser senza finestra. Niente Jack vero. Uso: python tests/test_pc_mai_spento.py"""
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
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_mai_spento_"))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="",
                  SECRET_KEY="prova-mai-spento", AMMINISTRATORI="lia@prova.it", JACK_PC_DATI=str(PROVA / "pc"), JACK_INDIRIZZO=B)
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

from app import agente_pc, auth, collegamento_pc as cp, main, storage, users  # noqa: E402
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
cp.storage = types.SimpleNamespace(**{**vars(storage), "is_persistente": lambda: True})
cp._AVVIO -= 3600  # il server e' acceso da un'ora
users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
ponte = jw.Ponte()


@main.app.post("/prova-ponte/{nome}", include_in_schema=False)
async def _ponte(nome: str, request: Request):
    """Quello che fa pywebview: la pagina chiama il programma."""
    assert nome in ("stato_pc", "collega_pc", "scollega_pc", "versione_app")
    return await asyncio.to_thread(getattr(ponte, nome), *(await request.json()))


# Come pywebview: il programma si fa riconoscere un attimo dopo che la pagina e' pronta.
PONTE = """addEventListener("load", () => setTimeout(() => {
  window.pywebview = { api: Object.fromEntries(["stato_pc", "collega_pc", "scollega_pc", "versione_app"].map((n) => [n, async (...a) =>
    (await fetch("/prova-ponte/" + n, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(a) })).json()])) };
  dispatchEvent(new Event("pywebviewready")); }, 250));"""
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
agente_pc.salva_config(B, cp.nuovo_codice("lia", pc_id=agente_pc.pc_id()))
fermo = threading.Event()
threading.Thread(target=agente_pc.servizio, args=(B, fermo), daemon=True).start()
while not server.started:
    time.sleep(0.05)
MIO = agente_pc.pc_id()
VISTE = """(async () => { const t = await (await fetch("/static/novita.js")).text();
    localStorage.setItem("jack_novita_viste", JSON.stringify([...t.matchAll(/id: "([\\w-]+)"/g)].map((m) => m[1]))); })()"""
BARRA = "document.querySelector('#code-luogo')"
TASTO = f"[...{BARRA}.querySelectorAll('button')].find((x) => x.innerText.trim() === 'Ricollega PC1')"
SCHEDA = "document.querySelector('.overlay-conferma.filo:not(.esce)')"


def collegato() -> bool:
    return bool(cp._AGENTI.get("lia", {}).get(MIO))


async def aspetta(cosa, secondi: float = 25) -> bool:
    fine = time.monotonic() + secondi
    while time.monotonic() < fine:
        if cosa():
            return True
        await asyncio.sleep(0.05)
    return bool(cosa())


async def staccato() -> bool:
    return await aspetta(lambda: not collegato() and "non più valido" in agente_pc.leggi_stato()["messaggio"])


async def nel_menu(s) -> str:
    """Il menu del luogo (tocco sul primo pulsante della barra), poi si chiude."""
    await s.valuta(f"{BARRA}.querySelector('button').click()")
    await s.finche("document.querySelector('#menu-contestuale .voce-menu')", 5)
    testo = await s.valuta("document.querySelector('#menu-contestuale').innerText")
    await s.valuta("document.body.click()")
    return testo or ""


async def i_tuoi_pc(s) -> str:
    """La riga di questo PC in «I tuoi PC»."""
    await s.valuta("window.JackCode.apriCollega()")
    await s.finche(f"document.querySelector('.code-riga-pc[data-pc=\"{MIO}\"]')", 8)
    testo = await s.valuta(f"document.querySelector('.code-riga-pc[data-pc=\"{MIO}\"]').innerText")
    await s.valuta("[...document.querySelectorAll('.code-collega .btn-annulla')].find((x) => x.innerText.trim() === 'Chiudi').click()")
    return " ".join((testo or "").split())


async def nel_programma(b):
    s = await b.scheda()
    await s.manda("Page.addScriptToEvaluateOnNewDocument", source=PONTE)
    await s.apri(B + "/salute", {auth.COOKIE_NAME: auth.create_session_token("lia")}, attesa=0)
    await s.valuta(VISTE)
    ver(await aspetta(collegato), "il programma e' collegato", agente_pc.leggi_stato())
    await s.apri(B + "/code", quando="!!window.JackCode")
    ver(await s.finche(f"{BARRA}?.querySelector('.code-punto.acceso') && {BARRA}.innerText.includes('PC1') && !{BARRA}.innerText.includes('Ricollega')", 8),
        "collegato: PC1 col pallino verde", await s.valuta(f"{BARRA}?.innerHTML"))
    ver("Collegato · questo computer" in await i_tuoi_pc(s), "«I tuoi PC»: collegato, questo computer")

    # ---------------------------------------------------------------- la password cambia mentre lo usi
    esito = await s.valuta("""fetch('/api/cambia-password', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ attuale: 'UnaPasswordLunga5', nuova: 'UnAltraPassword6' }) }).then((r) => r.status)""")
    ver(esito == 200 and await staccato(), "password cambiata: staccato", (esito, agente_pc.leggi_stato()))
    await s.valuta("window.JackCode.caricaPc()")
    ver(await s.finche(TASTO, 5), "c'e' «Ricollega PC1»", await s.valuta(f"{BARRA}.innerText"))
    menu, riga = await nel_menu(s), await i_tuoi_pc(s)
    ver("Ricollega PC1" in menu and "spento" not in menu.lower(), "nel menu: «Ricollega PC1», non «spento»", menu)
    ver("Da ricollegare · questo computer" in riga and "pento" not in riga, "in «I tuoi PC»: da ricollegare, non «spento»", riga)
    await s.valuta(f"{TASTO}.click()")
    ver(await s.finche(f"{BARRA}.querySelector('.code-punto.attesa')", 3), "un tocco: si collega, e si vede")
    ver(await aspetta(collegato), "collegato", agente_pc.leggi_stato())
    ver(await s.finche(f"{BARRA}.querySelector('.code-punto.acceso') && !{BARRA}.innerText.includes('Ricollega')", 10), "di nuovo PC1 col pallino verde", await s.valuta(f"{BARRA}.innerHTML"))
    ver(await s.finche("document.body.innerText.includes('PC1 è di nuovo collegato.')", 4), "e lo dice")

    # ---------------------------------------------------------------- rientra da solo (Jack appena aggiornato, Wi-Fi caduto)
    agente = cp._AGENTI["lia"].pop(MIO)
    cp._USCITI[("lia", MIO)] = time.time()
    await asyncio.sleep(0.4)  # due domande uguali in un attimo sono una sola (finestre.js, unaVolta)
    await s.valuta("window.JackCode.caricaPc()")
    ver(await s.finche(f"{BARRA}.querySelector('.code-punto.attesa') && {BARRA}.innerText.includes('PC1') && !{BARRA}.innerText.includes('Nel browser')", 5),
        "sta rientrando: resta PC1, col pallino che pulsa", await s.valuta(f"{BARRA}.innerHTML"))
    riga = await i_tuoi_pc(s)
    ver("Mi collego · questo computer" in riga and "pento" not in riga, "in «I tuoi PC» si ricollega, non e' «spento»", riga)
    cp._AGENTI["lia"][MIO] = agente
    cp._USCITI.clear()
    ver(not s.errori, "nessun errore nella pagina", s.errori)
    await s.apri("about:blank", attesa=0)  # il programma resta acceso, la sua finestra no: da adesso si guarda da un altro dispositivo


async def dal_telefono(b):
    ver(await aspetta(collegato), "il programma e' collegato", agente_pc.leggi_stato())
    users.imposta_password("lia", "UnaTerzaPassword7")
    await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(cp.password_cambiata("lia"), server.servers[0].get_loop()))
    ver(await staccato(), "la password cambia ancora: staccato", agente_pc.leggi_stato())
    t = await b.scheda()  # senza programma, e piccolo: un altro dispositivo
    await t.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=2, mobile=True)
    biscotto = {auth.COOKIE_NAME: auth.create_session_token("lia")}
    await t.apri(B + "/salute", biscotto, attesa=0)
    await t.valuta(VISTE)
    await t.apri(B + "/code", biscotto, quando="!!window.JackCode")
    ver(await t.finche(TASTO, 8), "dal telefono: «Ricollega PC1»", await t.valuta(f"{BARRA}?.innerText"))
    await t.valuta(f"{TASTO}.click()")
    ver(await t.finche("document.body.innerText.includes('Per sicurezza PC1 va ricollegato: apri Jack su quel computer e tocca «Avvia».')", 5),
        "e dice che cosa fare su quel computer", await t.valuta("document.body.innerText.slice(-400)"))
    ver(await t.finche("(() => { const r = document.getElementById('avviso').getBoundingClientRect(); return r.width > 200 && r.left >= 0 && r.right <= 390 && r.bottom <= 844; })()", 3),
        "l'avviso ci sta tutto nello schermo", await t.valuta("JSON.stringify([innerWidth, innerHeight, document.getElementById('avviso').getBoundingClientRect()])"))
    ver(await t.valuta("!!document.querySelector('#avviso .segno-attento')"), "col segno «attento», non con la spunta")
    ver(await t.valuta("innerWidth === 390 && document.documentElement.scrollWidth <= 390"), "e niente allarga la pagina", await t.valuta("[innerWidth, document.documentElement.scrollWidth]"))
    ver(not cp.elenco("lia")[0]["acceso"] and await t.finche(TASTO, 3), "il pulsante resta")
    ver(not t.errori, "nessun errore nella pagina", t.errori)


async def tutto():
    async with pilota.Browser() as b:
        await nel_programma(b)
        await dal_telefono(b)


try:
    asyncio.run(asyncio.wait_for(tutto(), 200))
except Exception as exc:  # noqa: BLE001
    ver(False, "la prova si e' fermata", f"{type(exc).__name__}: {exc} {json.dumps(agente_pc.leggi_stato(), ensure_ascii=False)}")
fermo.set()
agente_pc.ferma_thread()
shutil.rmtree(PROVA, ignore_errors=True)
print(f"\n{fatti - ko} su {fatti}")
sys.stdout.flush()
os._exit(1 if ko else 0)
