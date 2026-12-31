"""Scegliere foto e video per Jack (static/chat-invio.js, static/foto-lavoro.js, static/app-nuova.js): un browser vero su un Jack vero.

La pagina resta sciolta mentre le foto si preparano, ogni miniatura si crea una volta sola, e se intanto esce un Jack nuovo la pagina
non si ricarica portandosi via la foto che stavi scegliendo."""
import asyncio
import os
import pathlib
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN",
           "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "BREVO_API_KEY", "RENDER_EXTERNAL_URL"):
    os.environ[_n] = ""
_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _r in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _r and not _r.lstrip().startswith("#"):
            os.environ[_r.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import pilota  # noqa: E402

SOLO_SITO = int(os.environ.get("SOLO_SITO") or 0)  # una porta: resta acceso, per provarlo da un telefono finto o da un altro browser
if not SOLO_SITO and not pilota.si_puo():
    print("SALTATA: qui non c'e' un browser")
    sys.exit(0)
import httpx  # noqa: E402
import uvicorn  # noqa: E402
from starlette.responses import JSONResponse, RedirectResponse  # noqa: E402

from app import auth, config, users  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL
RADICE = pathlib.Path(__file__).resolve().parents[1]
ok = True


def chk(nome, vero, extra=""):
    global ok
    print(("OK   " if vero else "FAIL ") + nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


U = "prova_foto"
users.registra(U, "prova_foto@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
VERSIONE = {"v": "uno"}


@sito.middleware("http")
async def di_prova(richiesta, avanti):
    """La versione di Jack si cambia a comando, e si entra senza password: solo in questa prova."""
    p = richiesta.url.path
    if p == "/api/versione-sito":
        return JSONResponse(VERSIONE)
    if p == "/prova/versione":
        VERSIONE["v"] = uuid.uuid4().hex
        return JSONResponse(VERSIONE)
    if p == "/prova/entra":
        r = RedirectResponse("/chat", 303)
        r.set_cookie(auth.COOKIE_NAME, auth.create_session_token(U), max_age=86400)
        return r
    return await avanti(richiesta)


if SOLO_SITO:
    uvicorn.run(sito, host="127.0.0.1", port=SOLO_SITO, log_level="error", access_log=False)
    sys.exit(0)
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
threading.Thread(target=uvicorn.Server(uvicorn.Config(sito, host="127.0.0.1", port=PORTA, log_level="error", access_log=False)).run, daemon=True).start()
B = f"http://127.0.0.1:{PORTA}"
for _ in range(200):
    try:
        if httpx.get(B + "/salute", timeout=1).status_code < 500:
            break
    except httpx.HTTPError:
        time.sleep(0.05)
PRONTA = "typeof statoAccount !== 'undefined' && statoAccount.username && typeof aggiungiFiles === 'function'"
# Dieci foto da 12 milioni di punti, come quelle di un telefono, e un video registrato qui.
PREPARA = """(async () => {
  const t = document.createElement("canvas"); t.width = 4000; t.height = 3000;
  const p = t.getContext("2d"), piccola = document.createElement("canvas"); piccola.width = 400; piccola.height = 300;
  const q = piccola.getContext("2d"), d = q.createImageData(400, 300);
  window.__foto = [];
  for (let n = 0; n < 10; n++) {
    for (let i = 0; i < d.data.length; i++) d.data[i] = i % 4 === 3 ? 255 : Math.random() * 255;
    q.putImageData(d, 0, 0); p.drawImage(piccola, 0, 0, 4000, 3000);
    window.__foto.push(new File([await new Promise((ok) => t.toBlob(ok, "image/jpeg", 0.92))], `foto${n}.jpg`, { type: "image/jpeg" }));
  }
  const r = new MediaRecorder(piccola.captureStream(10)), pezzi = [];
  r.ondataavailable = (e) => pezzi.push(e.data); r.start(100);
  for (let i = 0; i < 8; i++) { q.fillRect(i * 9, 0, 9, 90); await new Promise((ok) => setTimeout(ok, 60)); }
  await new Promise((ok) => { r.onstop = ok; r.stop(); });
  window.__video = new File(pezzi, "video.webm", { type: "video/webm" });
  return [window.__foto[0].size, window.__video.size];
})()"""
# Quanto resta ferma la pagina mentre le foto si preparano (il buco piu' lungo fra due giri), e quante miniature si creano.
METTI = """(async () => {
  let ultimo = performance.now(), buco = 0, fermo = 0, vai = true, nate = 0;
  const canale = new MessageChannel();
  canale.port1.onmessage = () => { const o = performance.now(), d = o - ultimo; buco = Math.max(buco, d); if (d > 50) fermo += d; ultimo = o; if (vai) canale.port2.postMessage(0); };
  canale.port2.postMessage(0);
  const spia = new MutationObserver((m) => m.forEach((x) => { nate += x.addedNodes.length; }));
  spia.observe(allegatoAnteprima, { childList: true });
  const inizio = performance.now();
  aggiungiFiles([window.__video, ...window.__foto.slice(0, 9)]);
  const pronte = () => fileInAttesa.every((f) => f.anteprimaUrl) && !allegatoAnteprima.querySelector(".in-preparazione");
  while (!pronte() && performance.now() - inizio < 60000) await new Promise((ok) => setTimeout(ok, 30));
  await new Promise((ok) => setTimeout(ok, 200));
  vai = false; spia.disconnect();
  return { buco: Math.round(buco), fermo: Math.round(fermo), tempo: Math.round(performance.now() - inizio), nate, pronte: pronte(), quante: fileInAttesa.length };
})()"""


async def main():
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.apri(B + "/chat", {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.5, PRONTA)
        await s.valuta("caricaLimitiAllegati().then(() => 1)")
        await s.valuta("limitiAllegati.mio.per_messaggio = 20; 1")
        print("     foto e video di prova:", await s.valuta(PREPARA), flush=True)
        r = await s.valuta(METTI)
        print("     misura:", r, flush=True)
        chk("dieci file scelti: tutti con la loro miniatura", r.get("pronte") and r.get("quante") == 10, r)
        chk("ogni miniatura nasce una volta sola", r.get("nate") == 10, r)
        chk("le foto si rimpiccioliscono fuori dalla pagina", await s.valuta("(async () => { const b = await riduciFuori(window.__foto[9]); const m = await createImageBitmap(b); return b.type + m.width + 'x' + m.height; })()") == "image/jpeg1600x1200")
        chk("partono leggere", await s.valuta("(async () => { const f = await alleggerisci(window.__foto[1]); return f.size < window.__foto[1].size && f.name === 'foto1.jpg'; })()"))
        chk("la durata del video si legge", await s.valuta("DURATE_VIDEO.has(window.__video) || !Number.isFinite(allegatoAnteprima.querySelector('video').duration)"))
        await s.valuta("window.__terza = allegatoAnteprima.children[2]; allegatoAnteprima.children[1].querySelector('.btn-chiudi-chip').click(); 1")
        chk("la X toglie proprio quella, e le altre restano dove sono", await s.valuta("fileInAttesa.length === 9 && allegatoAnteprima.children[1] === window.__terza && fileInAttesa[1].file.name === 'foto1.jpg'"))
        await s.valuta("rimuoviAllegato(); 1")
        chk("tolte tutte, la riga sparisce", await s.valuta("allegatoAnteprima.hidden && !allegatoAnteprima.children.length"))
        chk("senza il lavoro fuori dalla pagina si fa come prima", await s.valuta("(async () => { const W = window.Worker; window.Worker = undefined; const b = await riduciFuori(window.__foto[2]); window.Worker = W; return b === null && (await riduciQui(window.__foto[2])).size > 1000; })()"))
        await s.valuta("window.Worker = class { constructor() { throw new Error('no'); } }; lavoroFoto?.terminate(); lavoroFoto = null; aggiungiFiles([window.__foto[3]]); 1")
        chk("e la foto arriva lo stesso", await s.finche("fileInAttesa[0]?.anteprimaUrl && !allegatoAnteprima.querySelector('.in-preparazione')", 15))
        await s.valuta("rimuoviAllegato(); 1")

        # Il flash: una fotocamera finta con la luce, al buio o alla luce.
        await s.valuta("""(() => {
          window.__luce = [];
          MediaStreamTrack.prototype.getCapabilities = () => ({ torch: window.__conFlash });
          MediaStreamTrack.prototype.applyConstraints = async (c) => { window.__luce.push(c.advanced[0].torch); };
          navigator.mediaDevices.getUserMedia = async () => {
            const t = document.createElement("canvas"); t.width = 320; t.height = 240;
            const p = t.getContext("2d"), giro = setInterval(() => { p.fillStyle = window.__scena; p.fillRect(0, 0, 320, 240); }, 40), f = t.captureStream(25);
            setTimeout(() => clearInterval(giro), 20000);
            return f;
          };
          window.__scatto = async (scena, giri) => {
            window.__scena = scena; window.__luce = []; let arrivata = null;
            JackFotocamera.apri({ modo: "foto", usa: (f) => { arrivata = f; } });
            const q = (x) => document.querySelector(x), presto = async (c) => { for (let i = 0; i < 200 && !c(); i++) await new Promise((ok) => setTimeout(ok, 30)); };
            await presto(() => q(".cam-vista")?.videoWidth && (!q(".cam-flash").hidden || !window.__conFlash));
            await new Promise((ok) => setTimeout(ok, 200));
            for (let i = 0; i < giri; i++) q(".cam-flash").click();
            const detto = q(".cam-flash").hidden ? "nascosto" : q(".cam-flash").dataset.flash;
            q(".cam-scatta").click(); q(".cam-scatta").click();
            await presto(() => !q(".cam-scelta").hidden);
            q(".cam-scelta .primario").click();
            return [detto, window.__luce.length, !!arrivata].join(" ");
          };
          window.__conFlash = true; return 1;
        })()""")
        for nome, chiama, vuole in (("automatico, al buio: si accende", "'#111', 0", "auto 1 true"), ("automatico, con la luce: resta spento", "'#ddd', 0", "auto 0 true"),
                                    ("acceso: anche con la luce", "'#ddd', 1", "acceso 1 true"), ("spento: nemmeno al buio", "'#111', 1", "spento 0 true"),
                                    ("resta come l'hai lasciato", "'#111', 0", "spento 0 true"), ("un altro tocco e torna automatico", "'#111', 1", "auto 1 true")):
            r = await s.valuta(f"window.__scatto({chiama})")
            chk("flash " + nome, r == vuole, r)
        await s.valuta("window.__conFlash = false; 1")
        r = await s.valuta("window.__scatto('#111', 0)")
        chk("dove il flash non c'e' il pulsante non compare, e si scatta lo stesso", r == "nascosto 0 true", r)

        # Un Jack nuovo esce mentre scegli la foto: la pagina, che dietro la galleria risulta nascosta, non deve ricaricarsi.
        await s.valuta("""window.__vera = 1; Object.defineProperty(document, 'visibilityState', { get: () => window.__vedo || 'visible', configurable: true });
            window.__passa = async (come) => { window.__vedo = come; document.dispatchEvent(new Event('visibilitychange')); await new Promise((ok) => setTimeout(ok, 500)); }; 1""")
        httpx.get(B + "/prova/versione")
        await s.valuta("window.__passa('visible')")
        # (scegliere un file dal vero qui non si puo': il tocco sull'input basta, la finestra dei file in questo browser non si apre)
        await s.manda("Page.setInterceptFileChooserDialog", enabled=True)
        await s.valuta("document.querySelector('#menu-piu [data-tipo=\"galleria\"]').click(); 1")
        await s.valuta("window.__passa('hidden')")
        chk("mentre scegli la foto la pagina non si ricarica", await s.valuta("window.__vera === 1"))
        await s.valuta("inputFile.dispatchEvent(new Event('cancel', { bubbles: true })); 1")
        try:
            await s.valuta("window.__vedo = 'hidden'; document.dispatchEvent(new Event('visibilitychange')); 1")
        except RuntimeError:
            pass
        chk("finito di scegliere, il Jack nuovo arriva come sempre", await s.finche("window.__vera !== 1 && document.readyState === 'complete'", 15))
        chk("nessun errore nella pagina", not s.errori and not await s.fermati(), [s.errori, await s.fermati()])
    manifesto = (RADICE / "mobile" / "prepara_android.py").read_text(encoding="utf-8")
    chk("l'app Android chiede la fotocamera, ma si installa anche senza", '"CAMERA"' in manifesto and 'android.hardware.camera" android:required="false"' in manifesto)


asyncio.run(main())
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
os._exit(0 if ok else 1)
