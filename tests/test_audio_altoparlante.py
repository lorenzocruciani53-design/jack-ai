"""L'altoparlante di Jack (static/audio.js, 22/12): un solo <audio> per la voce di Jack in tutta l'app.

- Una voce alla volta: quando parte Jack gli altri audio della pagina si mettono in pausa, e viceversa (messaggi-b8).
- Una pausa che non viene da Jack (sistema, cuffie, telefonata, un altro audio) chiude la promessa di suona() e manda
  "jack-audio" {stato: "pausa"}: chi aspettava non resta fermo su «parla» (piattaforme-b13, conv-b13).
- livello() segue il volume vero della voce (WAV letto a pezzi nei momenti liberi) e torna a 0 quando tace.
- L'interprete dice la traduzione con lo stesso altoparlante, sbloccato nel tocco: niente new Audio dopo un await.

Prima i controlli sul codice; poi una pagina vera in Chrome senza finestra (servita da questo file su 127.0.0.1:8802)
che suona WAV generati qui. Niente rete, niente servizi, niente server di Jack. Senza browser la seconda parte si salta.
"""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import array
import io
import json
import math
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ok = True


def chk(nome, condizione, extra=""):
    global ok
    if condizione:
        print(f"OK   {nome}")
    else:
        ok = False
        print(f"FAIL {nome}" + (f"  ({extra})" if extra else ""))


STATIC = RADICE / "static"
leggi = lambda nome: (STATIC / nome).read_text(encoding="utf-8") if (STATIC / nome).exists() else ""
audio, interp, chat = leggi("audio.js"), leggi("interprete.js"), leggi("chat.html")

# --- Il codice ------------------------------------------------------------------------------------------------------
API = ("sblocca", "suona", "ferma", "pausa", "riprendi", "inCorso", "livello", "avanzamento")
esporta = audio.split("window.JackAudio = {", 1)[-1].split("};", 1)[0] if "window.JackAudio = {" in audio else ""
chk("audio.js c'e' e definisce window.JackAudio con tutte le sue funzioni", all(re.search(rf"\b{n}\b", esporta) for n in API),
    [n for n in API if not re.search(rf"\b{n}\b", esporta)])
chk("una voce alla volta: un ascoltatore «play» in cattura su document",
    re.search(r'document\.addEventListener\("play", \(e\) => \{.*?\n  \}, true\);', audio, re.S) is not None)
righe_libera = [r for r in audio.splitlines() if "revokeObjectURL" in r]
chk("libera solo gli indirizzi che ha creato lui", righe_libera and all("nostro" in r for r in righe_libera), righe_libera)
chk("il silenzio che sblocca l'iPhone e' qui (da voce.js)",
    'scrivi(36, "data")' in audio and 'URL.createObjectURL(new Blob([b], { type: "audio/wav" }))' in audio)
chk("il volume si calcola nei momenti liberi (requestIdleCallback, 200 ms) e mai a ogni fotogramma",
    "requestIdleCallback(fn, { timeout: attesa })" in audio and "libero(lavora, 200)" in audio and "requestAnimationFrame" not in audio)
chk("la voce di riserva (mp3) si decodifica a parte, mai al livello 0",
    "OfflineAudioContext" in audio and "window.JackAnima.qualita === 0" in audio)
chk("comandi del telefono: titolo «Jack», la sua icona, play/pausa/stop",
    'title: "Jack"' in audio and "/static/icons/jack-192.png" in audio and all(f'gestore("{a}"' in audio for a in ("play", "pause", "stop")))
MARCHI = re.compile(r"claude|chatgpt|\bgpt\b|gpt-|gemini|grok|openai|anthropic|llama|mistral|copilot|deepseek|whisper|groq|cloudflare", re.I)
chk("nessun nome di servizi di intelligenza artificiale in audio.js e interprete.js",
    not MARCHI.search(audio) and not MARCHI.search(interp), (MARCHI.findall(audio) + MARCHI.findall(interp))[:5])

script = re.findall(r'<script src="/static/([^"?]+)\.js', chat)
chk("chat.html: audio.js subito dopo ascolto.js, una volta sola",
    script.count("audio") == 1 and "ascolto" in script and script.index("audio") == script.index("ascolto") + 1, script)

parla = interp.split("function parla(chi) {", 1)[-1].split("ascolto = comando;", 1)[0]
dici = interp.split("async function dici(testo, lingua) {", 1)[-1].split("\n    }\n", 1)[0]
chk("interprete: niente new Audio, la traduzione passa da JackAudio",
    "new Audio" not in interp and "window.JackAudio.suona(blob)" in dici)
chk("interprete: l'altoparlante si sblocca nel tocco del microfono, prima di ogni attesa",
    "window.JackAudio?.sblocca()" in parla and parla.index("window.JackAudio?.sblocca()") < parla.find("await"))
chk("interprete: se intanto qualcuno parla, la traduzione resta scritta e non finisce nel suo microfono",
    "if (chiuso || ascolto || !window.JackAudio) return;" in dici)

# --- La pagina vera ---------------------------------------------------------------------------------------------------
def wav(parti, tasso=24000, bit=16):
    """Come la voce di Jack (app/voce.py): 24 kHz, 16 bit, mono. parti = [(secondi, ampiezza)], tono a 300 Hz.
    A 8 bit non e' il formato della voce: audio.js lo decodifica a parte, come l'mp3 della voce di riserva."""
    campioni = array.array("h" if bit == 16 else "B")
    for secondi, ampiezza in parti:
        n = int(round(secondi * tasso))
        onda = (math.sin(2 * math.pi * 300 * i / tasso) for i in range(n))
        if bit == 16:
            campioni.extend(int(ampiezza * 32767 * v) for v in onda)
        else:
            campioni.extend(128 + int(ampiezza * 127 * v) for v in onda)
    if bit == 16 and sys.byteorder == "big":
        campioni.byteswap()
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(bit // 8)
        w.setframerate(tasso)
        w.writeframes(campioni.tobytes())
    return b.getvalue()


PAGINA = r"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><title>Prova altoparlante</title></head>
<body>
<script src="/static/audio.js"></script>
<script src="/static/interprete.js"></script>
<script>
(async () => {
  const risultati = [];
  const ok = (nome, cond, extra) => risultati.push({ nome, ok: !!cond, extra: extra === undefined ? "" : String(extra).slice(0, 300) });
  const invia = (dati) => fetch("/esito", { method: "POST", body: JSON.stringify(dati) });
  const attesa = (ms) => new Promise((r) => setTimeout(r, ms));
  const entro = (p, ms, scaduta = "appesa") => Promise.race([p, attesa(ms).then(() => scaduta)]);
  const aspetta = (cond, ms) => new Promise((fatto) => {
    const t0 = performance.now();
    const giro = () => { if (cond()) fatto(true); else if (performance.now() - t0 > ms) fatto(false); else setTimeout(giro, 10); };
    giro();
  });
  const errori = [];
  window.addEventListener("error", (e) => errori.push(String(e.message)));
  window.addEventListener("unhandledrejection", (e) => errori.push("promessa: " + String(e.reason && (e.reason.name || e.reason.message) || e.reason)));
  const eventi = [];
  window.addEventListener("jack-audio", (e) => eventi.push({ ...e.detail }));
  const stati = () => eventi.map((e) => e.stato).join(",");
  const creati = [], liberati = [];
  const crea0 = URL.createObjectURL, libera0 = URL.revokeObjectURL;
  URL.createObjectURL = (x) => { const u = crea0.call(URL, x); creati.push(u); return u; };
  URL.revokeObjectURL = (u) => { liberati.push(u); return libera0.call(URL, u); };
  const prendi = async (u) => (await fetch(u)).blob();
  try {
    const voce = await prendi("/voce.wav");   // 0,3 s di silenzio, 1 s di tono, 0,6 s di silenzio
    const lunga = await prendi("/lunga.wav"); // 4 s di tono
    const corta = await prendi("/corta.wav"); // 0,3 s di tono

    // Qui l'audio suona davvero? (alcuni computer senza scheda audio non lo fanno partire: allora la prova si salta)
    const prova = new Audio(crea0.call(URL, corta));
    let qui = "";
    try { await prova.play(); if (!(await aspetta(() => prova.currentTime > 0.05, 4000))) qui = "il tempo dell'audio non avanza"; }
    catch (e) { qui = "play rifiutato: " + (e && e.name); }
    prova.pause();
    if (qui) { await invia({ saltata: qui }); return; }

    const A = window.JackAudio;
    ok("JackAudio c'e' nella pagina", A && ["sblocca", "suona", "ferma", "pausa", "riprendi", "inCorso", "livello", "avanzamento"].every((k) => typeof A[k] === "function"));
    ok("da fermo: livello 0, niente in corso, avanzamento a zero", A.livello() === 0 && !A.inCorso() && A.avanzamento().tempo === 0);

    // 1. Suona tutta: il livello e' il volume vero (alto nel tono, quasi 0 nel silenzio) e alla fine torna a 0.
    A.sblocca();
    const campioni = [];
    let durata = 0;
    const misura = setInterval(() => { const a = A.avanzamento(); durata = Math.max(durata, a.durata); campioni.push([a.tempo, A.livello()]); }, 15);
    eventi.length = 0;
    const r1 = await entro(A.suona(voce), 8000);
    clearInterval(misura);
    const nel = (a, b) => campioni.filter(([t]) => t >= a && t <= b).map(([, v]) => v);
    const tono = nel(0.45, 1.15), coda = nel(1.45, 1.8);
    ok("suona(): la promessa si risolve a voce finita («fine»)", r1 === "fine", r1);
    ok("livello(): sale mentre Jack parla", tono.length > 5 && Math.min(...tono) > 0.8, tono.length + " campioni, minimo " + Math.min(...tono));
    ok("livello(): segue il volume vero, nel silenzio scende quasi a 0", coda.length > 3 && Math.max(...coda) < 0.1, coda.length + " campioni, massimo " + Math.max(...coda));
    ok("livello(): a voce finita torna a 0", A.livello() === 0 && !A.inCorso());
    ok("avanzamento(): la durata vera della voce", Math.abs(durata - 1.9) < 0.06, durata);
    ok("eventi: «suona» e poi «fine» (motivo «fine»)", stati() === "suona,fine" && eventi[1].motivo === "fine", JSON.stringify(eventi));
    ok("l'indirizzo creato per la voce si libera a voce finita", creati.length === 1 && liberati.includes(creati[0]), creati.length + " creati, " + liberati.length + " liberati");

    // 1b. Un audio che non e' il WAV della voce (come l'mp3 della voce di riserva): il volume vero si decodifica a parte.
    const otto = await prendi("/otto.wav");
    const campioni2 = [];
    const misura2 = setInterval(() => campioni2.push([A.avanzamento().tempo, A.livello()]), 15);
    const r1b = await entro(A.suona(otto), 8000);
    clearInterval(misura2);
    const tono2 = campioni2.filter(([t]) => t >= 0.7 && t <= 1.15).map(([, v]) => v);
    const coda2 = campioni2.filter(([t]) => t >= 1.45 && t <= 1.8).map(([, v]) => v);
    ok("voce di riserva: anche decodificata a parte, il livello e' il volume vero", r1b === "fine" && tono2.length > 5 && Math.min(...tono2) > 0.8 && coda2.length > 3 && Math.max(...coda2) < 0.1,
      r1b + ", minimo nel tono " + Math.min(...tono2) + ", massimo nel silenzio " + Math.max(...coda2));

    // 2. ferma() chiude la promessa; sblocca() mentre parla non lo interrompe; i comandi del telefono.
    eventi.length = 0;
    const p2 = A.suona(lunga);
    const el = document.querySelector("audio.jack-audio");
    await aspetta(() => A.avanzamento().tempo > 0.3, 5000);
    ok("un solo <audio playsinline> nella pagina", document.querySelectorAll("audio").length === 1 && el && el.hasAttribute("playsinline"));
    ok("inCorso() mentre suona", A.inCorso() && !el.paused);
    const ms = navigator.mediaSession;
    ok("comandi del telefono: «Jack», la sua icona, «in riproduzione»", !ms || (ms.metadata && ms.metadata.title === "Jack" && /\/static\/icons\/jack-192\.png$/.test(ms.metadata.artwork[0].src) && ms.playbackState === "playing"),
      ms && ms.metadata ? ms.metadata.title + " " + ms.playbackState : "nessun titolo");
    A.sblocca();
    await attesa(150);
    ok("sblocca() mentre Jack parla non lo interrompe", A.inCorso() && !el.paused && A.avanzamento().tempo > 0.3);
    A.ferma();
    const r2 = await entro(p2, 2000);
    ok("ferma(): la promessa si risolve («fermato»)", r2 === "fermato", r2);
    ok("ferma(): livello 0, niente in corso, evento «fine»", A.livello() === 0 && !A.inCorso() && stati() === "suona,fine", stati());
    await attesa(1150);
    ok("finita la voce, i comandi del telefono spariscono", !ms || (ms.metadata === null && ms.playbackState === "none"));

    // 3. Due suona() di fila: la prima si chiude subito, suona solo la seconda, niente «fine» in mezzo.
    eventi.length = 0;
    const p3a = A.suona(lunga);
    await aspetta(() => A.avanzamento().tempo > 0.2, 5000);
    const p3b = A.suona(voce);
    const r3a = await entro(p3a, 1000);
    ok("due suona() di fila: la prima si chiude subito («fermato»)", r3a === "fermato", r3a);
    await attesa(250);
    const suonano = [...document.querySelectorAll("audio, video")].filter((m) => !m.paused);
    ok("due suona() di fila: non si accavallano (un solo audio, ed e' la seconda)", suonano.length === 1 && A.inCorso() && A.avanzamento().durata < 2.5, suonano.length);
    const r3b = await entro(p3b, 6000);
    ok("la seconda arriva alla fine, senza «fine» in mezzo", r3b === "fine" && stati() === "suona,fine", r3b + " " + stati());

    // 4. Pausa da fuori (sistema, cuffie, telefonata): promessa chiusa con «pausa», prima l'evento; riprende solo a richiesta.
    eventi.length = 0;
    const p4 = A.suona(lunga);
    await aspetta(() => A.avanzamento().tempo > 0.4, 5000);
    let eventoPrima = false;
    const p4fatta = p4.then((v) => { eventoPrima = eventi.some((e) => e.stato === "pausa"); return v; });
    el.pause();
    const r4 = await entro(p4fatta, 2000);
    ok("pausa da fuori: la promessa si risolve («pausa»)", r4 === "pausa", r4);
    ok("pausa da fuori: arriva «jack-audio» {stato:'pausa'} (prima della promessa)", eventoPrima && eventi.some((e) => e.stato === "pausa" && e.sistema === true), JSON.stringify(eventi));
    ok("pausa da fuori: livello 0, niente in corso", A.livello() === 0 && !A.inCorso());
    await el.play().catch(() => {});
    await attesa(250);
    ok("ripartito da solo (come su iPhone dopo una telefonata): torna in pausa", el.paused && !A.inCorso());
    const dove = el.currentTime;
    const p4b = A.riprendi();
    await aspetta(() => el.currentTime > dove + 0.15, 3000);
    ok("riprendi(): riparte da dove era", A.inCorso() && el.currentTime > dove + 0.1 && dove > 0.3 && eventi.some((e) => e.stato === "suona" && e.ripresa), dove + " -> " + el.currentTime);
    A.ferma();
    ok("...e ferma() chiude anche quella", (await entro(p4b, 2000)) === "fermato");

    // 5. pausa()/riprendi() di Jack: la promessa resta aperta e la stessa voce arriva alla fine.
    eventi.length = 0;
    const p5 = A.suona(voce);
    await aspetta(() => A.avanzamento().tempo > 0.2, 5000);
    ok("pausa(): accettata", A.pausa() === true);
    const r5 = await entro(p5, 600, "aperta");
    ok("pausa(): la promessa resta aperta, livello 0", r5 === "aperta" && A.livello() === 0 && el.paused, r5);
    ok("pausa(): evento {stato:'pausa', sistema:false}", eventi.some((e) => e.stato === "pausa" && e.sistema === false), JSON.stringify(eventi));
    A.riprendi();
    const r5b = await entro(p5, 5000);
    ok("riprendi(): la stessa voce va avanti fino alla fine", r5b === "fine", r5b);

    // 6. Una voce alla volta con gli altri audio della pagina (un vocale, un video). Quelli muti non si toccano.
    const altro = document.createElement("audio");
    altro.src = crea0.call(URL, lunga);
    const muto = document.createElement("audio");
    muto.src = crea0.call(URL, lunga); muto.muted = true; muto.loop = true;
    document.body.append(altro, muto);
    await altro.play(); await muto.play();
    await attesa(150);
    const p6 = A.suona(lunga);
    await aspetta(() => A.inCorso() && A.avanzamento().tempo > 0.15, 5000);
    ok("parte Jack: l'altro audio della pagina va in pausa", altro.paused);
    ok("parte Jack: un audio muto continua", !muto.paused);
    await altro.play();
    const r6 = await entro(p6, 2000);
    ok("parte un altro audio: Jack va in pausa e chi aspettava va avanti («pausa»)", r6 === "pausa" && !altro.paused, r6);
    altro.pause(); muto.pause(); altro.remove(); muto.remove();
    A.ferma();

    // 7. Un indirizzo dato da fuori si suona ma non si libera: e' di chi l'ha creato.
    const mio = crea0.call(URL, corta);
    const r7 = await entro(A.suona(mio), 4000);
    ok("un indirizzo dato da fuori si suona e non si libera", r7 === "fine" && !liberati.includes(mio) && (await fetch(mio).then(() => true, () => false)), r7);
    libera0.call(URL, mio);

    // 8. Un audio che non puo' partire: promessa rifiutata, e dopo niente resta appeso.
    let r8;
    try { r8 = await entro(A.suona(new Blob([new Uint8Array(64)], { type: "audio/wav" })), 12000); } catch (e) { r8 = "rifiutata:" + (e && e.name); }
    ok("un audio che non puo' partire: la promessa e' rifiutata", String(r8).startsWith("rifiutata:"), r8);
    ok("...e dopo non resta niente in corso", !A.inCorso() && A.livello() === 0);

    // 9. L'interprete (ascolto finto, server finto) dice la traduzione con lo stesso altoparlante, mai con new Audio.
    const nuovi = [];
    const AudioVero = window.Audio;
    window.Audio = function (...a) { nuovi.push(a[0]); return new AudioVero(...a); };
    window.JackAscolto = { avvia: (o) => { const c = { stop() {}, annulla() {} }; setTimeout(() => o.fine("ciao a tutti"), 50); return c; } };
    eventi.length = 0;
    await window.JackInterprete.apri();
    document.querySelector(".int-mio .int-mic").click();
    const detta = await aspetta(() => eventi.some((e) => e.stato === "suona"), 6000);
    ok("interprete: la traduzione si sente dall'altoparlante di Jack", detta && A.inCorso() && el.src.startsWith("blob:"), stati());
    window.JackInterprete.chiudi();
    await attesa(100);
    ok("interprete: chiudendo, la voce si ferma", !A.inCorso() && el.paused && eventi.some((e) => e.stato === "fine" && e.motivo === "fermato"), stati());
    ok("interprete: nessun new Audio", nuovi.length === 0, nuovi.length);
    window.Audio = AudioVero;

    ok("nessun errore nella pagina", errori.length === 0, errori.join(" | "));
  } catch (e) {
    ok("la prova arriva in fondo", false, (e && e.stack) || e);
  }
  await invia({ risultati });
})();
</script>
</body></html>
"""

FILE = {
    "/prova.html": (PAGINA.encode("utf-8"), "text/html; charset=utf-8"),
    "/static/audio.js": (audio.encode("utf-8"), "text/javascript; charset=utf-8"),
    "/voce.wav": (wav([(0.3, 0), (1.0, 0.5), (0.6, 0)]), "audio/wav"),
    "/lunga.wav": (wav([(4.0, 0.5)]), "audio/wav"),
    "/corta.wav": (wav([(0.3, 0.5)]), "audio/wav"),
    "/otto.wav": (wav([(0.3, 0), (1.0, 0.5), (0.6, 0)], bit=8), "audio/wav"),
    "/static/interprete.js": (interp.encode("utf-8"), "text/javascript; charset=utf-8"),
    "/api/interprete/lingue": (json.dumps({"lingue": [{"id": "it", "nome": "Italiano", "nativo": "Italiano"},
                                                       {"id": "en", "nome": "Inglese", "nativo": "English"}]}).encode(), "application/json"),
}
if (STATIC / "icons" / "jack-192.png").exists():
    FILE["/static/icons/jack-192.png"] = ((STATIC / "icons" / "jack-192.png").read_bytes(), "image/png")
# Il server finto dell'interprete: traduce sempre uguale e risponde con la voce di prova.
RISPOSTE = {
    "/api/interprete/traduci": (json.dumps({"traduzione": "hello everyone"}).encode(), "application/json"),
    "/api/interprete/parla": FILE["/voce.wav"],
}

ESITO = {}
servita = threading.Event()
arrivato = threading.Event()


class Gestore(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def manda(self, corpo, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        corpo, tipo = FILE.get(self.path.split("?", 1)[0], (None, None))
        if corpo is None:
            self.send_error(404)
            return
        if self.path.startswith("/prova.html"):
            servita.set()
        self.manda(corpo, tipo)

    def do_POST(self):
        dati = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path in RISPOSTE:
            self.manda(*RISPOSTE[self.path])
            return
        try:
            ESITO.update(json.loads(dati.decode("utf-8")))
        except ValueError:
            ESITO["guasto"] = dati[:300].decode("utf-8", "replace")
        self.send_response(204)
        self.end_headers()
        arrivato.set()


def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if _pl.Path(scelto).exists() else None
    candidati = []
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            candidati += [_pl.Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe",
                          _pl.Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"]
    candidati += [_pl.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                  _pl.Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for c in candidati:
        if c.exists():
            return str(c)
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"):
        trovato = shutil.which(nome)
        if trovato:
            return trovato
    return None


def chiudi_browser(proc):
    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: la prova nella pagina vera non e' stata fatta")
elif not audio:
    chk("la pagina di prova ha audio.js", False)
else:
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8802), Gestore)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Gestore)  # 8802 occupata: una porta libera qualsiasi
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    cartella = _pl.Path(tempfile.mkdtemp(prefix="jack-prova-audio-"))
    proc = None
    try:
        indirizzo = f"http://127.0.0.1:{server.server_address[1]}/prova.html"
        comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                   "--disable-sync", "--disable-background-networking", "--disable-component-update", "--disable-default-apps",
                   "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
                   "--mute-audio", "--autoplay-policy=no-user-gesture-required",
                   "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",  # nessun sito fuori da questa prova
                   f"--user-data-dir={cartella / 'profilo'}", "--window-size=800,600", indirizzo]
        proc = subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=(os.name != "nt"))
        inizio = time.monotonic()
        while not arrivato.is_set() and time.monotonic() - inizio < 120:
            if not servita.is_set() and (proc.poll() is not None or time.monotonic() - inizio > 45):
                break
            arrivato.wait(0.25)
        if not servita.is_set():
            # il browser c'e' ma qui non riesce a partire (niente schermo, permessi...): non e' un difetto di Jack
            print("SALTATA  il browser non ha aperto la pagina di prova")
        elif not arrivato.is_set():
            chk("la pagina di prova arriva in fondo", False, "nessun esito in 2 minuti: audio.js si blocca?")
        elif ESITO.get("saltata"):
            print(f"SALTATA  qui l'audio non suona ({ESITO['saltata']}): la prova nella pagina vera non e' stata fatta")
        elif "guasto" in ESITO:
            chk("la pagina di prova manda un esito leggibile", False, ESITO["guasto"])
        else:
            for r in ESITO.get("risultati", []):
                chk("pagina: " + r["nome"], r["ok"], r.get("extra", ""))
            chk("pagina: tutte le prove fatte", len(ESITO.get("risultati", [])) >= 40, len(ESITO.get("risultati", [])))
    finally:
        if proc:
            chiudi_browser(proc)
        server.shutdown()
        server.server_close()
        for _ in range(10):
            shutil.rmtree(cartella, ignore_errors=True)
            if not cartella.exists():
                break
            time.sleep(0.5)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
