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

        # La fotocamera: una finta con la luce, al buio o alla luce, che conta quante volte si accende.
        await s.valuta("""(() => {
          window.__luce = []; window.__aperte = []; window.__conFlash = true; window.__scena = "#ddd"; window.__attesa = 0;
          const capacita = MediaStreamTrack.prototype.getCapabilities;
          MediaStreamTrack.prototype.getCapabilities = function () { return this.kind === "video" ? { torch: window.__conFlash } : capacita.call(this); };
          MediaStreamTrack.prototype.applyConstraints = async (c) => { window.__luce.push(c.advanced[0].torch); };
          navigator.mediaDevices.getUserMedia = async (v) => {
            window.__aperte.push(v.video ? "immagine " + v.video.facingMode : "voce " + v.audio.echoCancellation + " " + v.audio.noiseSuppression);
            await new Promise((ok) => setTimeout(ok, window.__attesa));
            if (v.audio) {
              if (window.__muto) throw new DOMException("no", "NotAllowedError");
              const c = (window.__suono ||= new AudioContext()), o = c.createOscillator(), d = c.createMediaStreamDestination();
              o.connect(d); o.start(); return d.stream;
            }
            const t = document.createElement("canvas"); t.width = 320; t.height = 240;
            const p = t.getContext("2d"), giro = setInterval(() => { p.fillStyle = window.__scena; p.fillRect(0, 0, 320, 240); }, 40), f = t.captureStream(25);
            setTimeout(() => clearInterval(giro), 60000);
            window.__traccia = f.getVideoTracks()[0];
            return f;
          };
          window.q = (x) => document.querySelector(x);
          window.fino = async (c, ms = 6000) => { const da = performance.now(); while (!c() && performance.now() - da < ms) await new Promise((ok) => setTimeout(ok, 20)); return !!c(); };
          window.dormi = (ms) => new Promise((ok) => setTimeout(ok, ms));
          window.__flash = (v) => { for (let i = 0; i < 3 && q(".cam-flash").dataset.flash !== v; i++) q(".cam-flash").click(); };
          window.__apri = async (modo, scena, flash) => {
            localStorage.setItem("jack_flash", flash); window.__scena = scena; window.__luce = []; window.__aperte = []; window.__arrivata = null;
            JackFotocamera.apri({ modo, usa: (f) => { window.__arrivata = f; } });
            await fino(() => q(".cam-vista")?.videoWidth && (!q(".cam-flash").hidden || !window.__conFlash));
            await dormi(250);
          };
          window.__foto1 = async (scena, flash) => {
            await __apri("foto", scena, flash);
            const prima = window.__luce.join();
            q(".cam-scatta").click(); q(".cam-scatta").click();
            await fino(() => !q(".cam-scelta").hidden);
            const dopo = window.__luce.join();
            q(".cam-scelta .primario").click();
            return [prima, dopo, !!window.__arrivata].join(" | ");
          };
          return 1;
        })()""")
        for nome, chiama, vuole in (("automatico, al buio: si accende allo scatto e poi si spegne", "'#111', 'auto'", " | true,false | true"),
                                    ("automatico, con la luce: resta spento", "'#ddd', 'auto'", " |  | true"),
                                    ("acceso: si accende subito, prima dello scatto", "'#ddd', 'acceso'", "true | true,false | true"),
                                    ("spento: nemmeno al buio", "'#111', 'spento'", " |  | true")):
            r = await s.valuta(f"window.__foto1({chiama})")
            chk("foto, flash " + nome, r == vuole, r)
        r = await s.valuta("""(async () => {
          await __apri("foto", "#ddd", "acceso");
          const traccia = window.__traccia; q(".cam-scatta").click(); await fino(() => !q(".cam-scelta").hidden);
          q(".cam-scelta button").click(); await dormi(100);
          const uguale = [traccia === window.__traccia && traccia.readyState, window.__aperte.length, window.__luce.join()].join(" ");
          __flash("spento"); await dormi(60);
          const giro = q(".cam-flash span").textContent; q(".cam-chiudi").click();
          return [uguale, giro, window.__luce.at(-1), traccia.readyState, localStorage.getItem("jack_flash")].join(" | ");
        })()""")
        chk("«Rifai» e' subito, senza riaccendere la fotocamera; il pulsante del flash comanda la luce; chiusa, si spegne", r == "live 1 true,false,true | Spento | false | ended | spento", r)

        # Il video: niente riaccensioni passando da Foto a Video, luce viva, suono senza i filtri delle telefonate.
        r = await s.valuta("""(async () => {
          await __apri("foto", "#ddd", "auto");
          q(".cam-modi button:nth-child(2)").click(); await dormi(120);
          const aperte = window.__aperte.join();
          window.__scena = "#0a0a0a"; await fino(() => window.__luce.length, 2500);
          const buio = window.__luce.join(); await dormi(900);
          q(".cam-scatta").click(); await fino(() => q(".cam.registra")); await dormi(1300);
          const resta = window.__luce.join(), tempo = q(".cam-tempo").textContent, flash = getComputedStyle(q(".cam-flash")).visibility;
          q(".cam-scatta").click(); await fino(() => !q(".cam-scelta").hidden);
          const spenta = window.__traccia.readyState;
          q(".cam-scelta .primario").click();
          const f = window.__arrivata, b = await new AudioContext().decodeAudioData(await f.arrayBuffer()).then((x) => x.duration > 0.5, () => "senza suono");
          return [aperte, buio, resta, tempo, flash, spenta, f.type, f.size > 1000, b].join(" | ");
        })()""")
        chk("da Foto a Video si aggiunge solo il microfono, senza filtri", r.startswith("immagine environment,voce false false | "), r)
        chk("video, flash automatico: al buio si accende da solo e resta acceso", " | true | true | 0:01 | visible | " in r, r)
        chk("il video ha immagine e suono, e la fotocamera si spegne", " | ended | video/" in r and r.endswith(" | true | true"), r)
        r = await s.valuta("""(async () => {
          await __apri("video", "#ddd", "acceso");
          const subito = window.__luce.join();
          q(".cam-comandi .cam-tondo").click();
          const fermo = !q(".cam-fermo").hidden && !q(".cam-fermo").classList.contains("via");
          await fino(() => window.__aperte.filter((x) => x.startsWith("immagine")).length === 2 && q(".cam.schermo-luce"));
          const davanti = !q(".cam-flash").hidden && getComputedStyle(q(".cam")).backgroundColor;
          const via = await fino(() => q(".cam-fermo").classList.contains("via"));
          __flash("spento"); await dormi(60); const bianco = !!q(".cam.schermo-luce"); q(".cam-chiudi").click();
          return [subito, fermo, davanti, via, bianco, window.__aperte.join()].join(" | ");
        })()""")
        chk("video, flash acceso: la luce c'e' gia' prima di registrare", r.startswith("true | "), r)
        chk("girando si vede l'ultima immagine finche' arriva la nuova", " | true | rgb(255, 255, 255) | true | false | " in r, r)
        chk("davanti il flash e' lo schermo bianco, e il microfono non riparte", r.endswith("immagine environment,voce false false,immagine user"), r)
        r = await s.valuta("""(async () => {
          window.__muto = true; await __apri("video", "#ddd", "spento");
          q(".cam-scatta").click(); const va = await fino(() => q(".cam.registra")); await dormi(500); q(".cam-scatta").click();
          await fino(() => !q(".cam-scelta").hidden); q(".cam-scelta .primario").click(); window.__muto = false;
          return va && !!window.__arrivata && !document.getElementById("avviso").hidden;
        })()""")
        chk("senza il permesso del microfono il video si fa lo stesso, e Jack lo dice", r is True, r)
        r = await s.valuta("""(async () => {
          window.__attesa = 300; localStorage.setItem("jack_flash", "spento"); JackFotocamera.apri({ modo: "video", usa: () => {} });
          await dormi(100); const dentro = !!q(".cam"); q(".cam-comandi .cam-tondo").click(); const prima = window.__traccia; q(".cam-chiudi").click();
          await dormi(500); window.__attesa = 0; return dentro && !q(".cam") && window.__traccia.readyState;
        })()""")
        chk("chiusa mentre si accende: nessuna fotocamera resta accesa", r == "ended", r)
        r = await s.valuta("""(async () => {
          const vera = navigator.mediaDevices.getUserMedia; navigator.mediaDevices.getUserMedia = (v) => (v.audio ? new Promise(() => {}) : vera(v));
          await __apri("video", "#ddd", "spento"); q(".cam-scatta").click(); await dormi(200); q(".cam-modi button").click();
          await dormi(4200); const niente = !q(".cam.registra") && q(".cam-scelta").hidden;
          q(".cam-scatta").click(); const foto = await fino(() => !q(".cam-scelta").hidden, 2000); q(".cam-chiudi").click();
          navigator.mediaDevices.getUserMedia = vera; return [niente, foto].join(" ");
        })()""")
        chk("il microfono che non risponde non blocca lo scatto, e tornando a Foto non parte un video", r == "true true", r)
        r = await s.valuta("""(async () => {
          const Vero = window.MediaRecorder; let nati = 0;
          window.MediaRecorder = class extends Vero { constructor(f, o) { super(f, o); this.guasto = ++nati === 1; }
            start(n) { if (!this.guasto) return super.start(n); super.start(60000); const d = this.ondataavailable; this.ondataavailable = null; super.stop(); } };
          await __apri("video", "#ddd", "spento"); q(".cam-scatta").click(); await fino(() => nati === 2 && q(".cam.registra")); await dormi(1500);
          q(".cam-scatta").click(); const c = await fino(() => !q(".cam-scelta").hidden, 3000); q(".cam-scelta .primario").click(); window.MediaRecorder = Vero;
          const pieno = window.__arrivata?.size > 1000; return [nati, c, pieno].join(" ");
        })()""")
        chk("un formato che non parte non lascia un video vuoto: si usa il prossimo", r == "2 true true", r)
        r = await s.valuta("""(async () => {
          document.getElementById("input-messaggio")?.focus(); await __apri("foto", "#ddd", "spento"); await dormi(60);
          const c = document.activeElement === document.body; q(".cam-chiudi").click(); return c;
        })()""")
        chk("aprendo la fotocamera la tastiera si chiude", r is True, r)
        r = await s.valuta("""(async () => {
          await __apri("foto", "#ddd", "spento"); await dormi(60); const segno = !!history.state?.jackRiquadro; history.back(); await fino(() => !q(".cam"), 2000); return [segno, !!q(".cam")].join(" ");
        })()""")
        chk("Indietro chiude la fotocamera", r == "true false", r)
        await s.valuta("window.__conFlash = false; 1")
        r = await s.valuta("(async () => { await __apri('foto', '#111', 'auto'); await dormi(2700); const n = q('.cam-flash').hidden; q('.cam-chiudi').click(); return n; })()")
        chk("dietro, dove la luce non c'e', il pulsante non compare", r is True, r)

        # Le foto a tutto schermo: prima di mandarle e dopo.
        await s.valuta("document.getElementById('avviso').hidden = true; aggiungiFiles([window.__foto[0], window.__foto[1], window.__video, window.__foto[2]]); 1")
        await s.finche("fileInAttesa.length === 4 && fileInAttesa.every((f) => f.anteprimaUrl) && !allegatoAnteprima.querySelector('.in-preparazione')", 20)
        r = await s.valuta("""(async () => {
          const o = document.getElementById("overlay-media"), conto = () => document.getElementById("overlay-media-conto").textContent;
          allegatoAnteprima.children[1].click(); await dormi(150);
          const n = q(".visore-nastro"), aperta = [!o.hidden, conto(), n.children.length, [...n.children].filter((x) => x.firstChild).length].join(" ");
          document.getElementById("overlay-media-dopo").click(); await fino(() => conto() === "3 di 4"); await dormi(400);
          const video = !!n.children[2].querySelector("video[controls]");
          n.scrollLeft = 0; await fino(() => conto() === "1 di 4"); await dormi(100);
          const vicine = [...n.children].map((x) => +!!x.firstChild).join("");
          const testo = o.innerText;
          document.getElementById("overlay-media-togli").click(); await dormi(60);
          const tolta = [fileInAttesa.length, conto(), n.children.length].join(" ");
          for (let i = 0; i < 3; i++) { document.getElementById("overlay-media-togli").click(); await dormi(30); }
          return [aperta, video, vicine, /foto\\d|video\\.webm/.test(testo), tolta, o.hidden, fileInAttesa.length].join(" | ");
        })()""")
        chk("tocchi una foto da mandare: si apre, si scorrono, si tolgono, e il nome del file non si vede", r == "true 2 di 4 4 3 | true | 1100 | false | 3 1 di 3 3 | true | 0", r)
        r = await s.valuta("""(async () => {
          const u = await Promise.all([3, 4, 5].map(async (i) => URL.createObjectURL(await alleggerisci(window.__foto[i]))));
          const riga = document.createElement("div"); riga.id = "prova-foto"; messaggiEl.appendChild(riga);
          u.forEach((x, i) => { const m = document.createElement("img"); m.className = "media-generato"; m.dataset.ingrandibile = "1"; m.alt = "IMG_2026" + i + ".jpg"; m.src = x;
            m.addEventListener("click", () => apriOverlayMedia(m.alt, x, "immagine", mediaDellaChat(m))); riga.appendChild(m); });
          window.__o = document.getElementById("overlay-media"); window.__conto = () => document.getElementById("overlay-media-conto").textContent;
          riga.children[1].click(); await fino(() => q(".visore-nastro").children[1].firstChild?.complete); await dormi(100);
          const n = q(".visore-nastro"), r = n.children[1].firstChild.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
          const ev = (t, id, x, y, el = n.children[1].firstChild) => el.dispatchEvent(new PointerEvent(t, { bubbles: true, pointerId: id, pointerType: "touch", clientX: x, clientY: y }));
          window.__ev = ev; window.__c = [cx, cy];
          const togli = document.getElementById("overlay-media-togli").hidden, nome = __o.innerText.includes("IMG");
          ev("pointerdown", 1, cx, cy); ev("pointerup", 1, cx, cy); ev("pointerdown", 1, cx, cy); ev("pointerup", 1, cx, cy);
          const doppio = visore.zoom?.scala; ev("pointerdown", 1, cx, cy); ev("pointermove", 1, cx + 30, cy); const mossa = Math.round(visore.zoom.x); ev("pointerup", 1, cx + 30, cy);
          azzeraZoom();
          ev("pointerdown", 1, cx - 20, cy); ev("pointerdown", 2, cx + 20, cy); ev("pointermove", 2, cx + 60, cy); const pizzico = visore.zoom?.scala; ev("pointerup", 1, cx, cy); ev("pointerup", 2, cx, cy);
          document.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight" })); await fino(() => __conto() === "3 di 3"); const zoomVia = !visore.zoom;
          return [__conto(), togli, nome, doppio, mossa, pizzico, zoomVia].join(" | ");
        })()""")
        chk("nella chat: si scorre, due tocchi e due dita ingrandiscono, niente nome del file", r == "3 di 3 | true | false | 2.5 | 30 | 2 | true", r)
        r = await s.valuta("""(async () => {
          const n = q(".visore-nastro"), f = n.children[2].firstChild, [x, y] = __c;
          __ev("pointerdown", 1, x, y, f); __ev("pointermove", 1, x, y + 60, f); __ev("pointerup", 1, x, y + 60, f); const resta = !__o.hidden && !overlayMediaContenuto.style.transform;
          __ev("pointerdown", 1, x, y, f); __ev("pointermove", 1, x, y + 160, f); __ev("pointerup", 1, x, y + 160, f);
          return [resta, __o.hidden, overlayMediaContenuto.children.length].join(" ");
        })()""")
        chk("trascinata in basso si chiude, un poco no", r == "true true 0", r)
        r = await s.valuta("""(async () => {
          const presi = [], app = { salvaMedia: async (d) => { presi.push(["salva", d]); return { salvato: true }; }, condividiMedia: async (d) => { presi.push(["condividi", d]); return { salvato: false }; } };
          const S = document.getElementById("overlay-media-salva"), C = document.getElementById("overlay-media-condividi"), A = document.getElementById("avviso");
          window.Capacitor = { isNativePlatform: () => true, Plugins: { IconaApp: app } };
          document.querySelector("#prova-foto img").click(); await dormi(80);
          S.click(); await fino(() => presi.length === 1 && !S.disabled); const detto = A.textContent;
          C.click(); await fino(() => presi.length === 2 && !C.disabled);
          visore.voci[0].url = "/media/abc.jpg"; S.click(); await fino(() => presi.length === 3 && !S.disabled);
          window.Capacitor.Plugins.IconaApp = {}; S.click(); await dormi(60); const vecchia = A.textContent;
          app.salvaMedia = async () => { throw new Error("x"); }; window.Capacitor.Plugins.IconaApp = app; S.click(); await dormi(80); const male = A.textContent;
          delete window.Capacitor; chiudiOverlayMedia(); document.getElementById("prova-foto").remove();
          return JSON.stringify([presi[0][0], presi[0][1].dati.length > 1000, presi[0][1].tipo, detto.includes("galleria"), presi[1][0], presi[2][1].percorso, "dati" in presi[2][1], vecchia.includes("aggiorna"), male.includes("riprova"), S.disabled]);
        })()""")
        chk("nell'app Android Salva e Condividi passano dall'app, e dicono com'e' andata", r == '["salva",true,"image/jpeg",true,"condividi","/media/abc.jpg",false,true,true,false]', r)
        r = await s.valuta("""(async () => {
          let scaricato = ""; const vero = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { scaricato = this.download; };
          navigator.canShare = () => true; let mandati = 0; navigator.share = async (d) => { mandati = d.files.length; };
          apriOverlayMedia("gatto.jpg", URL.createObjectURL(window.__foto[6]), "immagine"); await dormi(60);
          document.getElementById("overlay-media-salva").click(); document.getElementById("overlay-media-condividi").click(); await fino(() => mandati);
          HTMLAnchorElement.prototype.click = vero; const solo = document.getElementById("overlay-media-conto").textContent;
          document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
          return [scaricato, mandati, solo === "", document.getElementById("overlay-media").hidden].join(" ");
        })()""")
        chk("nel browser Salva scarica e Condividi manda il file", r == "gatto.jpg 1 true true", r)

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
