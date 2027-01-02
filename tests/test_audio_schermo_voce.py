"""Lo schermo «Parla con Jack» (static/voce.js e le sue regole in stile-chat.css, 22/12).

- Un solo altoparlante (JackAudio) e un solo microfono in chiamata: niente WAV di silenzio, niente secondo lettore per le
  presentazioni delle voci, niente secondo microfono per «interrompimi parlando» in chiamata (B19).
- Le voci si chiedono una volta sola, e se la richiesta va male si riprova (L2, conv-b16); le carte si fanno una volta.
- I colori della sfera sono quelli dell'ultima voce fin dall'apertura (B21); in chiamata la scena e' scura (B23).
- La frase arrivata mentre ne suona un'altra si chiede subito (L1); i pezzi fatti solo di un link o di una foto non
  diventano voce (conv-b15); la foto chiesta a voce si vede (conv-e1); l'errore si legge sullo schermo (conv-e2).
- Karaoke nei sottotitoli (conv-e7), «Tocca per mandare subito» (conv-e8), schermo tenuto acceso (piattaforme-b1).
- In chiamata: niente scritte finche' Jack non parla, saluto preparato mentre squilla (B18), niente bip nel silenzio (B2, conv-b6), «Muto»
  che spegne la traccia del microfono tenuto (piattaforme-b14), Riaggancia che chiude tutto.
- Il saluto della chiamata resta nel telefono: la volta dopo nessuna richiesta di voce (B18b). Parlando sopra a Jack fuori
  dalla chiamata il microfono che ti ha sentito passa all'ascolto con l'inizio della frase: niente microfono nuovo,
  niente bip, e al server la frase intera (conv-b20).

Prima i controlli sul codice; poi una pagina vera in Chrome senza finestra (servita da questo file su 127.0.0.1:8804) con
gli script veri, un microfono finto (un tono che si alza quando «parli») e un server finto qui sotto. Niente rete, niente
servizi, niente server di Jack. Senza browser la seconda parte si salta.
"""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import array
import base64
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
leggi = lambda nome: (STATIC / nome).read_text(encoding="utf-8") if (STATIC / nome).exists() else ""  # noqa: E731
voce, stile = leggi("voce.js"), leggi("stile-chat.css")


def pezzo(sorgente, inizio, fine):
    i = sorgente.find(inizio)
    if i < 0:
        return ""
    j = sorgente.find(fine, i + len(inizio))
    return sorgente[i:j if j >= 0 else len(sorgente)]


# --- Il codice ------------------------------------------------------------------------------------------------------
MARCHI = re.compile(r"claude|chatgpt|\bgpt\b|gpt-|gemini|grok|openai|anthropic|llama|mistral|copilot|deepseek|whisper|groq|cloudflare", re.I)
chk("voce.js: nessun nome di servizi di intelligenza artificiale", not MARCHI.search(voce), MARCHI.findall(voce)[:5])
chk("voce.js: niente WAV di silenzio e niente secondo lettore (l'altoparlante e' audio.js)",
    "SILENZIO" not in voce and "RIFF" not in voce and "lettoreProva" not in voce and "new Audio()" in pezzo(voce, "function voceJack()", "\n  }\n"))
chk("voce.js: tutto l'audio di Jack passa da JackAudio (suona, ferma, sblocca, livello, avanzamento)",
    all(x in voce for x in ("window.JackAudio", "voceJack().suona(", "voceJack().ferma()", "voceJack().sblocca()", "voceJack().livello?.()", "voceJack().avanzamento?.()")))
chk("B7: --livello non si scrive piu' (ne' la classe «statica»)", "--livello" not in voce and '"statica"' not in voce)
chk("B21: colori iniziali dall'ultima voce (jack_voce_colori), se no Giulia; mai piu' bianco",
    'const CH_COLORI = "jack_voce_colori";' in voce and 'const GIULIA = ["#ffb37a", "#f2708a"];' in voce and '"#7aa2ff"' not in voce)
chk("§12: --voce-chiaro e --voce-scuro dai colori adattati, scritti solo se cambiano",
    '["--voce-chiaro", "chiaro"], ["--voce-scuro", "scuro"]' in voce and "if (s.getPropertyValue(nome) !== v) s.setProperty(nome, v);" in voce)
chk("L2: caricaVoci tiene una promessa sola, e la dimentica se va male",
    "let promessaVoci = null;" in voce and "promessaVoci = null;" in pezzo(voce, "function caricaVoci()", "\n  }\n"))
chk("B18: JackVoce.prepara tiene pronto il saluto, e parlaPrima non aspetta piu' le voci",
    "prepara: (frase) => preparaSaluto(frase)," in voce and "caricaVoci" not in pezzo(voce, "async function parlaPrima(frase)", "\n  }\n"))
chk("B6: aprendo le carte la sfera dello schermo si ferma, chiudendo riparte",
    "puntini.attivo(false);" in pezzo(voce, "async function apriGalleria()", "\n  }\n") and "puntini.attivo(true);" in pezzo(voce, "function chiudiGalleria()", "\n  }\n"))
chk("§6: le carte si fanno una volta sola, le altre si disegnano ferme una per fotogramma, niente --sfera",
    "function preparaCarte()" in voce and "disegnaUnaVolta()" in voce and "--sfera" not in voce)
chk("B19: in chiamata il controllo delle interruzioni usa il microfono tenuto e il motore audio condiviso",
    "window.JackAscolto?.flussoTenuto?.()" in pezzo(voce, "async function ascoltaSeMiInterrompe()", "\n  }\n")
    and "AudioContext" not in pezzo(voce, "async function ascoltaSeMiInterrompe()", "\n  }\n"))
chk("conv-b20: parlandogli sopra, il microfono che ti ha sentito (con l'inizio della frase) passa all'ascolto invece di chiudersi",
    "window.JackAscolto?.anticipa?.(flusso)" in pezzo(voce, "async function ascoltaSeMiInterrompe()", "\n  }\n")
    and "interrompi(true, preso);" in voce and "ascolta({ senzaBip: daVoce, anticipo: preso });" in voce
    and voce.count("window.JackAscolto?.molla?.(preso);") == 2)
chk("B18b: il saluto della chiamata resta nel telefono (8 al massimo), mai quello della voce di riserva, e si usa anche rispondendo",
    "saluto = { frase, audio: audioSaluto(frase).catch((e) => e) };" in voce
    and "audioSaluto(frase).catch((e) => e)" in pezzo(voce, "async function parlaPrima(frase)", "\n  }\n")
    and "if (!info.riserva)" in voce and "tutti.length - 8" in voce)
chk("B18b: uscendo dall'account i saluti tenuti si cancellano (dentro c'e' il testo dei promemoria)",
    'caches?.delete("jack-saluti")' in pezzo(leggi("pulizia.js"), "window.pulisciDispositivo = ", "\n  };\n")
    and "window.pulisciDispositivo?.();" in pezzo(leggi("chat-messaggi.js"), "window.svuotaCacheJack = () => {", "\n};\n"))
chk("§5: in chiudi() il microfono tenuto si rilascia sempre", "window.JackAscolto?.rilascia?.();" in pezzo(voce, "function chiudi() {", "\n  }\n"))
chk("§5: chiudendo si manda «jack-voce-chiusa» e si toglie body.voce-coperta",
    'new CustomEvent("jack-voce-chiusa")' in voce and 'document.body.classList.remove("voce-coperta")' in voce)
chk("piattaforme-b18: l'iPad (Macintosh col tocco) e' un telefono anche qui",
    '(/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)' in voce)
chk("«Ehi Jack»: serve il saluto davanti al nome, e le frasi a vuoto fanno pause sempre piu' lunghe",
    "(ehi|hey|hei|ei|ehy|eh|ok|okay|ciao|ai|e|i|a)${NOME}$" in voce and ")?${NOME}$" not in voce and "pauseLunghe" in voce)
chk("i testi nuovi passano dal traduttore (tr) e non stanno nel CSS",
    "tr(\"Tu:\")" in voce and 'content: "Tu: "' not in stile)

sezione = pezzo(stile, "   Conversazione a voce", "/* Impostazioni > Voce")
chk("stile-chat.css: c'e' la parte dello schermo della voce", len(sezione) > 1000, len(sezione))
chk("stile: niente --livello, -webkit-line-clamp ne' vg-respira", "--livello" not in sezione and "line-clamp" not in sezione and "vg-respira" not in sezione)
chk("§5: dopo l'apertura la chat sotto non si disegna", "body.voce-coperta .area-principale { visibility: hidden; }" in sezione)
chk("B23: in chiamata la scena scura dello squillo", "radial-gradient(120% 70% at 50% 0%, #26262b 0%, #101012 60%)" in sezione)
chk("§5: tre righe da 1,45em, il karaoke colora le parole in 120 ms",
    "height: 4.35em" in sezione and ".voce-parola { transition: color 0.12s linear; }" in sezione)
transizioni = re.findall(r"transition:\s*([^;]+);", sezione)
chk("stile: le transizioni muovono solo transform, opacita' e colori (niente width)",
    all(not re.search(r"\b(width|height|top|left|margin|padding)\b", t) for t in transizioni), transizioni)
chk("stile: nessun nome di servizi di intelligenza artificiale", not MARCHI.search(sezione))


# --- La pagina vera ---------------------------------------------------------------------------------------------------
def wav(secondi, tasso=24000):
    """Una voce finta come quella di Jack (24 kHz, 16 bit, mono): un tono a 300 Hz."""
    n = int(round(secondi * tasso))
    campioni = array.array("h", (int(0.3 * 32767 * math.sin(2 * math.pi * 300 * i / tasso)) for i in range(n)))
    if sys.byteorder == "big":
        campioni.byteswap()
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(tasso)
        w.writeframes(campioni.tobytes())
    return b.getvalue()


VOCI = [
    {"id": "voce-a", "nome": "Anna", "descr": "Calda", "colori": ["#ffb37a", "#f2708a"]},
    {"id": "voce-b", "nome": "Bruno", "descr": "Amichevole", "colori": ["#8fe3b0", "#3fb6a8"]},
    {"id": "voce-c", "nome": "Carla", "descr": "Decisa", "colori": ["#9ad0ff", "#5a6cf0"]},
]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVR4nGP4DwQACfsD/fteaysAAAAASUVORK5CYII=")

PAGINA = r"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><title>Prova schermo voce</title>
<link rel="stylesheet" href="/static/stile-base.css"><link rel="stylesheet" href="/static/stile-chat.css">
<style>#btn-voce { width: 44px; height: 44px; margin: 20px; }</style>
</head>
<body>
<div class="area-principale"><div id="messaggi"></div><button id="btn-voce" type="button">voce</button></div>
<script>
// Prima degli script veri: errori, microfono finto, schermo acceso finto, chat finta, richieste di voce contate.
window.PROVA = { errori: [], beep: [], gum: 0, parla: [], stati: [], chiusa: 0, avvisi: [], invii: [], audio: [], wake: { chieste: 0, lasciate: 0 } };
window.addEventListener("error", (e) => PROVA.errori.push(String(e.message)));
window.addEventListener("unhandledrejection", (e) => PROVA.errori.push("promessa: " + String(e.reason && (e.reason.stack || e.reason.message) || e.reason)));
try { window.webkitSpeechRecognition = undefined; window.SpeechRecognition = undefined; } catch (e) { /* niente */ }
localStorage.clear();
localStorage.setItem("jack_voce_colori", JSON.stringify(["#8fe3b0", "#3fb6a8"]));
// Il microfono: un tono bassissimo (una stanza zitta); «parlare» alza il volume.
window.MIC = { ctx: null, gain: null };
function microfono() {
  if (!MIC.ctx) {
    MIC.ctx = new AudioContext();
    const o = MIC.ctx.createOscillator();
    o.frequency.value = 220;
    MIC.gain = MIC.ctx.createGain();
    MIC.gain.gain.value = 0.001;
    o.connect(MIC.gain);
    o.start();
  }
  if (MIC.ctx.state !== "running") MIC.ctx.resume();
  const d = MIC.ctx.createMediaStreamDestination();
  MIC.gain.connect(d);
  return d.stream;
}
navigator.mediaDevices.getUserMedia = async () => { PROVA.gum += 1; return microfono(); };
try {
  Object.defineProperty(navigator, "wakeLock", { configurable: true, value: { request: async () => {
    PROVA.wake.chieste += 1;
    const b = new EventTarget();
    b.release = async () => { PROVA.wake.lasciate += 1; b.dispatchEvent(new Event("release")); };
    return b;
  } } });
} catch (e) { PROVA.errori.push("wakeLock finto: " + e.message); }
window.avviso = (frase) => PROVA.avvisi.push(String(frase));
window.fermaRispostaJack = () => {};
const fetchVero = window.fetch;
window.fetch = function (url, opzioni) {
  if (String(url).startsWith("/api/voce/parla")) {
    let testo = "";
    try { testo = JSON.parse(opzioni.body).testo; } catch (e) { /* niente */ }
    PROVA.parla.push({ testo, t: performance.now(), suona: !!(window.JackAudio && window.JackAudio.inCorso()) });
  }
  if (String(url).startsWith("/api/voce/trascrivi")) PROVA.audio.push(opzioni && opzioni.body && opzioni.body.get ? opzioni.body.get("audio") : null);
  return fetchVero.apply(this, arguments);
};
const pausa = (ms) => new Promise((r) => setTimeout(r, ms));
const pezzoJack = (t) => window.dispatchEvent(new CustomEvent("jack-pezzo", { detail: t }));
const fineJack = (t) => { if (t !== undefined) window.dispatchEvent(new CustomEvent("jack-risposta", { detail: t })); window.dispatchEvent(new CustomEvent("jack-invio-finito")); };
// La chat finta: 1) una risposta a pezzi, il secondo mentre Jack parla; 2) solo una foto; 3) un errore (crediti).
window.inviaMessaggioJack = async (testo, opzioni) => {
  const n = PROVA.invii.push({ testo, vocale: !!(opzioni && opzioni.vocale) });
  if (opzioni && opzioni.partito) opzioni.partito();
  if (n === 1) {
    const a = "Certo! Ti racconto una cosa sul mare d'inverno, che è bellissimo.\n";
    pezzoJack(a);
    await pausa(1500);
    const b = "Il mare d'inverno è calmo e grigio, e la spiaggia è vuota e silenziosa per tutto il giorno.\n";
    PROVA.tPezzo2 = performance.now();
    pezzoJack(b);
    await pausa(100);
    fineJack(a + b);
  } else if (n === 2) {
    await pausa(200);
    fineJack("![tramonto](/media/abc.png)");
  } else if (n === 3) {
    await pausa(200);
    const riga = document.createElement("div");
    riga.className = "riga errore";
    riga.innerHTML = '<div class="msg">Crediti finiti per oggi.</div>';
    document.getElementById("messaggi").append(riga);
    fineJack();
  } else {
    // Dalla quarta: una frase lunga sola (3 s di voce), per parlargli sopra (conv-b20).
    const a = "Ti spiego con calma come funziona il treno che va da Roma fino a Milano passando per Firenze e Bologna.\n";
    pezzoJack(a);
    await pausa(100);
    fineJack(a);
  }
};
</script>
<script src="/static/ascolto.js"></script>
<script src="/static/audio.js"></script>
<script src="/static/puntini-voce.js"></script>
<script src="/static/voce.js"></script>
<script>
(async () => {
  const risultati = [];
  const ok = (nome, cond, extra) => risultati.push({ nome, ok: !!cond, extra: extra === undefined ? "" : String(typeof extra === "string" ? extra : JSON.stringify(extra)).slice(0, 400) });
  const invia = (dati) => fetchVero("/esito", { method: "POST", body: JSON.stringify(dati) });
  const aspetta = (cond, ms) => new Promise((fatto) => {
    const t0 = performance.now();
    const giro = () => { let v = false; try { v = cond(); } catch (e) { v = false; } if (v) fatto(true); else if (performance.now() - t0 > ms) fatto(false); else setTimeout(giro, 20); };
    giro();
  });
  const conti = async () => (await fetchVero("/conti")).json();
  const parla = async (ms = 900) => { MIC.gain.gain.value = 0.3; await pausa(ms); MIC.gain.gain.value = 0.001; };
  try {
    // Qui l'audio suona davvero? (alcuni computer senza scheda audio non lo fanno partire: allora la prova si salta)
    const prova = new Audio("/static/voci/prova.mp3");
    let qui = "";
    try { await prova.play(); if (!(await aspetta(() => prova.currentTime > 0.05, 4000))) qui = "il tempo dell'audio non avanza"; }
    catch (e) { qui = "play rifiutato: " + (e && e.name); }
    prova.pause();
    if (qui) { await invia({ saltata: qui }); return; }
    if (!window.JackAscolto || !window.JackAudio || !window.PuntiniVoce || !window.JackVoce) {
      await invia({ guasto: "manca uno script: " + [!window.JackAscolto && "ascolto", !window.JackAudio && "audio", !window.PuntiniVoce && "puntini", !window.JackVoce && "voce"].filter(Boolean).join(",") });
      return;
    }
    if (window.JackAnima) window.JackAnima.qualita = 2; // il karaoke a parole (al livello 0 la frase e' intera)
    const suono0 = window.JackAscolto.suono;
    window.JackAscolto.suono = (su) => { PROVA.beep.push(su === false ? "giu" : "su"); return suono0(su); };
    window.addEventListener("jack-voce-chiusa", () => { PROVA.chiusa += 1; });
    const el = document.querySelector(".voce-schermo");
    const statoEl = el.querySelector(".voce-stato");
    new MutationObserver(() => { const t = statoEl.textContent; if (PROVA.stati[PROVA.stati.length - 1] !== t) PROVA.stati.push(t); })
      .observe(statoEl, { childList: true, characterData: true, subtree: true });
    const radice = document.documentElement.style;

    // --- colori (B21, §12) e voci (L2, conv-b16), carte (B6, §6, conv-b17)
    const bruno = ["#8fe3b0", "#3fb6a8"];
    ok("B21: --voce-chiaro e --voce-scuro dai colori dell'ultima voce, gia' al caricamento",
       radice.getPropertyValue("--voce-chiaro") === PuntiniVoce.adatta(bruno, "chiaro")[0] && radice.getPropertyValue("--voce-scuro") === PuntiniVoce.adatta(bruno, "scuro")[0],
       [radice.getPropertyValue("--voce-chiaro"), radice.getPropertyValue("--voce-scuro")]);
    ok("all'avvio c'e' una sfera sola", PuntiniVoce.quante === 1, PuntiniVoce.quante);
    const gal = document.querySelector(".voce-galleria");
    await JackVoce.scegliVoce(); // la prima richiesta delle voci va male (500)
    ok("conv-b16: senza voci le carte non si aprono e lo si dice", gal.hidden && PROVA.avvisi.some((f) => /caricare le voci/.test(f)), PROVA.avvisi);
    await Promise.all([JackVoce.scegliVoce(), JackVoce.scegliVoce()]);
    let c = await conti();
    ok("L2: dopo un errore si riprova, e due richieste insieme ne fanno una", c.voci === 2 && c.preferenze === 2, c);
    ok("le carte si aprono: tre voci", !gal.hidden && gal.querySelectorAll(".vg-carta").length === 3, gal.querySelectorAll(".vg-carta").length);
    ok("§6: una sfera per carta, piu' quella dello schermo e quella accanto al nome", PuntiniVoce.quante === 5, PuntiniVoce.quante);
    await aspetta(() => gal.querySelector(".vg-carta.attiva"), 1500);
    ok("al centro c'e' la voce scelta", (gal.querySelector(".vg-carta.attiva strong") || {}).textContent === "Bruno" && gal.querySelector(".vg-scegli").textContent === "Continua con Bruno",
       gal.querySelector(".vg-scegli").textContent);
    const mezzo = (e) => { const r = e.getBoundingClientRect(); return r.left + r.width / 2; };
    ok("ed e' davvero al centro delle carte", Math.abs(mezzo(gal.querySelector(".vg-carta.attiva")) - mezzo(gal.querySelector(".vg-pista"))) < 8, mezzo(gal.querySelector(".vg-carta.attiva")) - mezzo(gal.querySelector(".vg-pista")));
    ok("conv-b17: la presentazione suona dall'altoparlante di Jack", await aspetta(() => JackAudio.inCorso(), 4000));
    gal.querySelector(".vg-chiudi").click();
    ok("chiudendo le carte la presentazione tace subito", !JackAudio.inCorso());
    await JackVoce.scegliVoce();
    await pausa(300);
    ok("riaprendole mentre svaniscono restano aperte", !gal.hidden && !gal.classList.contains("esce"));
    gal.querySelector(".vg-chiudi").click();
    ok("chiudendole svaniscono e poi non ci sono piu'", await aspetta(() => gal.hidden, 1500));
    await JackVoce.scegliVoce();
    ok("§6: riaprendo, le stesse carte (niente sfere nuove)", !gal.hidden && PuntiniVoce.quante === 5 && gal.querySelectorAll(".vg-carta").length === 3, PuntiniVoce.quante);
    gal.querySelector(".vg-chiudi").click();
    await pausa(100);
    ok("i colori della voce restano salvati", localStorage.getItem("jack_voce_colori") === JSON.stringify(bruno), localStorage.getItem("jack_voce_colori"));

    // --- la conversazione
    document.getElementById("btn-voce").focus();
    document.getElementById("btn-voce").click();
    ok("si apre dal pulsante", !el.hidden && document.body.classList.contains("voce-attiva"));
    ok("§5: la sfera parte dal pulsante (FLIP) mentre lo schermo compare", el.querySelector(".voce-sfera").getAnimations().length === 1 && el.getAnimations().length === 1,
       [el.querySelector(".voce-sfera").getAnimations().length, el.getAnimations().length]);
    ok("conv-e11: il fuoco va sulla sfera", document.activeElement === el.querySelector(".voce-sfera"));
    await pausa(320);
    ok("§5: dopo 220 ms la chat sotto non si disegna", document.body.classList.contains("voce-coperta") && getComputedStyle(document.querySelector(".area-principale")).visibility === "hidden");
    ok("piattaforme-b1: lo schermo resta acceso", PROVA.wake.chieste >= 1, PROVA.wake);
    ok("si ascolta quando il microfono e' pronto", await aspetta(() => el.dataset.stato === "ascolto", 5000), el.dataset.stato);
    ok("il bip in salita, uno solo", PROVA.beep.join() === "su", PROVA.beep);
    await pausa(350);
    await parla();
    ok("la domanda parte", await aspetta(() => PROVA.invii.length === 1, 8000), PROVA.stati);
    ok("il bip in discesa quando ha capito", PROVA.beep.join() === "su,giu", PROVA.beep);
    ok("conv-e8: «Tocca per mandare subito» appena hai parlato, e si conta", PROVA.stati.includes("Tocca per mandare subito") && localStorage.getItem("jack_voce_suggerito") === "1",
       [PROVA.stati, localStorage.getItem("jack_voce_suggerito")]);
    ok("B7: --livello non si scrive", !el.style.getPropertyValue("--livello"));
    // Il karaoke e L1, mentre Jack risponde.
    let parole = 0, parziale = false, fuori = null;
    const t0 = performance.now();
    while (performance.now() - t0 < 18000) {
      const tutte = el.querySelectorAll(".voce-sottotitolo .voce-parola").length;
      const dette = el.querySelectorAll(".voce-sottotitolo .voce-parola.detta").length;
      if (el.dataset.stato === "parla" && tutte) { parole = Math.max(parole, tutte); if (dette > 0 && dette < tutte) parziale = true; }
      // piattaforme-b13: a meta' frase il sistema la mette in pausa (cuffie, telefonata), poi la riprende dai suoi comandi.
      // Dopo il secondo pezzo, per non toccare la misura di L1 qui sotto.
      if (parziale && !fuori && PROVA.tPezzo2 && performance.now() - PROVA.tPezzo2 > 400 && el.dataset.stato === "parla" && JackAudio.inCorso()) {
        fuori = {};
        document.querySelector("audio.jack-audio").pause();
        fuori.inPausa = await aspetta(() => el.dataset.stato === "pausa", 2000);
        fuori.scritta = el.querySelector(".voce-stato").textContent;
        JackAudio.riprendi();
        fuori.ripresa = await aspetta(() => el.dataset.stato === "parla", 2000);
      }
      if (PROVA.beep.length >= 3 && el.dataset.stato === "ascolto") break;
      await pausa(40);
    }
    ok("piattaforme-b13: una pausa del sistema non lascia Jack su «parla»", fuori && fuori.inPausa && fuori.scritta === "In pausa: tocca per riprendere", fuori);
    ok("piattaforme-b13: ripresa dalle cuffie, Jack torna a parlare da solo", fuori && fuori.ripresa, fuori);
    ok("dopo la risposta si torna ad ascoltare, col bip", el.dataset.stato === "ascolto" && PROVA.beep.join() === "su,giu,su", [el.dataset.stato, PROVA.beep]);
    ok("conv-e7: sottotitoli a karaoke (parole dette e da dire)", parole > 3 && parziale, parole);
    const terza = PROVA.parla.find((p) => p.testo.includes("calmo e grigio"));
    ok("L1: la frase arrivata mentre Jack parlava si chiede subito, non a fine frase",
       terza && terza.suona && terza.t - PROVA.tPezzo2 < 250, terza && { ritardo: Math.round(terza.t - PROVA.tPezzo2), suonava: terza.suona });
    ok("le frasi chieste sono quelle della risposta", PROVA.parla.length >= 3 && PROVA.parla.every((p) => p.testo.trim()), PROVA.parla.map((p) => p.testo));
    // Seconda domanda: la risposta e' solo una foto.
    const chiestePrima = PROVA.parla.length;
    await pausa(350);
    await parla();
    ok("la seconda domanda parte", await aspetta(() => PROVA.invii.length === 2, 8000));
    ok("conv-e1: la foto chiesta a voce si vede sullo schermo", await aspetta(() => (el.querySelector(".voce-foto img") || {}).src?.endsWith("/media/abc.png") && !el.querySelector(".voce-foto").hidden, 3000));
    ok("conv-b15: una risposta fatta solo di una foto non chiede voce, e si torna ad ascoltare",
       await aspetta(() => el.dataset.stato === "ascolto", 5000) && PROVA.parla.length === chiestePrima, [el.dataset.stato, PROVA.parla.slice(chiestePrima)]);
    // Terza domanda: un errore (crediti finiti).
    await pausa(350);
    await parla();
    ok("la terza domanda parte", await aspetta(() => PROVA.invii.length === 3, 8000));
    ok("conv-e2: l'errore si legge sullo schermo della voce", await aspetta(() => el.dataset.stato === "pausa", 3000)
       && statoEl.textContent === "Jack non ha potuto rispondere: tocca per riprovare." && el.querySelector(".voce-sottotitolo").textContent === "Crediti finiti per oggi.",
       [statoEl.textContent, el.querySelector(".voce-sottotitolo").textContent]);
    ok("parlando di nuovo la foto se ne va", el.querySelector(".voce-foto").hidden);
    el.querySelector('[data-azione="chiudi"]').click();
    ok("Termina: lo schermo si chiude", await aspetta(() => el.hidden, 1000));
    ok("§5: chiudendo, «jack-voce-chiusa» e la chat torna a vedersi", PROVA.chiusa === 1 && !document.body.classList.contains("voce-coperta") && !document.body.classList.contains("voce-attiva"));
    ok("conv-e11: il fuoco torna al pulsante della voce", document.activeElement === document.getElementById("btn-voce"));
    ok("piattaforme-b1: chiudendo lo schermo puo' spegnersi", PROVA.wake.lasciate >= 1, PROVA.wake);
    c = await conti();
    ok("tre trascrizioni per tre domande", c.trascrivi === 3, c);

    // --- «Jack ti chiama»
    localStorage.setItem("jack_voce_interrompi", "1");
    const gum0 = PROVA.gum;
    const saluto = "Ciao, sono Jack. Ti ricordo la cena alle otto.";
    JackVoce.prepara(saluto);
    await aspetta(() => PROVA.parla.some((p) => p.testo === saluto), 4000);   // prima guarda se ce l'ha gia' nel telefono: su un computer lento 400 ms non bastavano (30/12/2026)
    await pausa(100);
    ok("B18: il saluto si chiede mentre squilla", PROVA.parla.filter((p) => p.testo === saluto).length === 1);
    JackVoce.apri({ dice: saluto, verifica: { testo: "cena" } });
    ok("in chiamata lo schermo c'e' subito, senza dissolvenza (sopra svanisce lo squillo)", !el.hidden && el.getAnimations().length === 0);
    ok("niente scritte finche' Jack non parla", statoEl.textContent === "", statoEl.textContent);
    ok("B23: scena scura anche nel tema chiaro", el.classList.contains("in-chiamata") && getComputedStyle(el).backgroundImage.includes("radial-gradient"), getComputedStyle(el).backgroundImage);
    ok("«Muto» al posto di «Pausa», «Riaggancia» al posto di «Termina»",
       el.querySelector('[data-etichetta="muto"]').textContent === "Muto" && el.querySelector('[data-etichetta="chiudi"]').textContent === "Riaggancia");
    ok("Jack parla col saluto gia' pronto", await aspetta(() => el.dataset.stato === "parla", 4000) && PROVA.parla.filter((p) => p.testo === saluto).length === 1);
    ok("poi ascolta", await aspetta(() => el.dataset.stato === "ascolto", 8000), el.dataset.stato);
    const beepZitto = PROVA.beep.length;
    c = await conti();
    await pausa(10500);
    const c2 = await conti();
    ok("B2/conv-b6: 10 s di silenzio in chiamata, nessun bip e nessuna trascrizione", PROVA.beep.length === beepZitto && c2.trascrivi === c.trascrivi && el.dataset.stato === "ascolto",
       [PROVA.beep.slice(beepZitto), c2.trascrivi - c.trascrivi, el.dataset.stato]);
    await parla();
    ok("in chiamata Jack risponde", await aspetta(() => el.dataset.stato === "parla", 8000), el.dataset.stato);
    ok("e poi riascolta", await aspetta(() => el.dataset.stato === "ascolto", 10000), el.dataset.stato);
    ok("B19: «interrompimi parlando» usa il microfono gia' aperto della chiamata", PROVA.gum - gum0 === 2, PROVA.gum - gum0);
    const tasto = el.querySelector('[data-azione="muto"]');
    tasto.click();
    const traccia = JackAscolto.flussoTenuto() && JackAscolto.flussoTenuto().getAudioTracks()[0];
    ok("piattaforme-b14: «Muto» spegne la traccia del microfono, la linea resta aperta",
       traccia && traccia.enabled === false && el.dataset.stato === "muto" && statoEl.textContent === "Microfono spento" && tasto.getAttribute("aria-pressed") === "true" && el.classList.contains("muto"),
       [traccia && traccia.enabled, el.dataset.stato, statoEl.textContent]);
    tasto.click();
    ok("di nuovo acceso: si ascolta", traccia.enabled === true && await aspetta(() => el.dataset.stato === "ascolto", 4000), el.dataset.stato);
    const beepR = PROVA.beep.length;
    el.querySelector('[data-azione="chiudi"]').click();
    ok("Riaggancia: lo schermo si chiude (sfera 250 ms, poi 180 ms)", await aspetta(() => el.hidden, 1500));
    ok("due note in discesa", PROVA.beep.slice(beepR).join() === "giu", PROVA.beep.slice(beepR));
    ok("il microfono tenuto si chiude", !JackAscolto.flussoTenuto());
    await pausa(300);
    c = await conti();
    ok("la chat della chiamata si elimina", c.elimina === 1 && c.chat === 1, c);
    ok("«jack-voce-chiusa» anche riagganciando, e niente scena scura rimasta", PROVA.chiusa === 2 && !el.classList.contains("in-chiamata"));

    // --- B18b: il saluto della chiamata resta nel telefono. La stessa chiamata un'altra volta (una sveglia, un promemoria
    // che torna) non chiede piu' la voce al server, ne' mentre squilla ne' rispondendo, e Jack lo dice lo stesso.
    const salutiPrima = PROVA.parla.filter((p) => p.testo === saluto).length;
    const tenuti = (await (await caches.open("jack-saluti")).keys()).length;
    JackVoce.prepara(saluto);
    await pausa(500);
    JackVoce.apri({ dice: saluto, verifica: { testo: "cena" } });
    const detto = await aspetta(() => el.dataset.stato === "parla" && JackAudio.inCorso(), 4000);
    ok("B18b: la seconda volta il saluto c'e' gia' nel telefono: nessuna richiesta di voce, e Jack lo dice",
       tenuti === 1 && detto && PROVA.parla.filter((p) => p.testo === saluto).length === salutiPrima, { tenuti, detto, richieste: PROVA.parla.filter((p) => p.testo === saluto).length - salutiPrima });
    ok("B18b: poi ascolta", await aspetta(() => el.dataset.stato === "ascolto", 8000), el.dataset.stato);
    el.querySelector('[data-azione="chiudi"]').click();
    ok("B18b: Riaggancia", await aspetta(() => el.hidden && !JackAscolto.flussoTenuto(), 1500));
    await pausa(300);

    // --- conv-b20: fuori dalla chiamata, parlando sopra a Jack il microfono che ti ha sentito passa all'ascolto con
    // l'inizio della frase gia' registrato: nessun microfono nuovo, nessun bip, e al server va la frase intera.
    const voceIn = async (b) => {
      const ctx = new AudioContext();
      try {
        const buf = await ctx.decodeAudioData(await b.arrayBuffer());
        const d = buf.getChannelData(0), passo = Math.round(buf.sampleRate * 0.02);
        let forti = 0;
        for (let i = 0; i + passo <= d.length; i += passo) { let s = 0; for (let j = i; j < i + passo; j++) s += d[j] * d[j]; if (Math.sqrt(s / passo) > 0.05) forti++; }
        return { voce: +(forti * 0.02).toFixed(2), durata: +buf.duration.toFixed(2) };
      } catch (e) { return { errore: String(e && e.message || e).slice(0, 120) }; } finally { ctx.close(); }
    };
    document.getElementById("btn-voce").click();
    ok("conv-b20: lo schermo si riapre e ascolta", await aspetta(() => !el.hidden && el.dataset.stato === "ascolto", 5000), el.dataset.stato);
    await pausa(350);
    await parla();
    ok("conv-b20: la domanda parte", await aspetta(() => PROVA.invii.length === 4, 8000), PROVA.invii.length);
    ok("conv-b20: Jack risponde a voce", await aspetta(() => el.dataset.stato === "parla" && JackAudio.inCorso(), 8000), el.dataset.stato);
    await pausa(1000); // i primi 0,7 s di ogni frase servono a imparare l'eco
    const gumI = PROVA.gum, beepI = PROVA.beep.length, audioI = PROVA.audio.length, trascriviI = (await conti()).trascrivi;
    const sopra = parla(900); // gli parli sopra: si guarda cosa succede mentre parli
    const ascoltaSubito = await aspetta(() => el.dataset.stato === "ascolto", 2500);
    const dopo = { gum: PROVA.gum - gumI, bip: PROVA.beep.slice(beepI), suona: JackAudio.inCorso() };
    await sopra;
    ok("conv-b20: parlandogli sopra Jack si zittisce e ti ascolta, senza bip e senza aprire un altro microfono",
       ascoltaSubito && dopo.gum === 0 && !dopo.bip.length && !dopo.suona, { ascoltaSubito, ...dopo, stato: el.dataset.stato });
    ok("conv-b20: la frase detta sopra a Jack parte", await aspetta(() => PROVA.invii.length === 5, 8000), PROVA.invii.length);
    const cB = await conti();
    ok("conv-b20: una trascrizione, e il bip solo alla fine", cB.trascrivi === trascriviI + 1 && PROVA.beep.slice(beepI)[0] === "giu", [cB.trascrivi - trascriviI, PROVA.beep.slice(beepI)]);
    const mandato = PROVA.audio[audioI] ? await voceIn(PROVA.audio[audioI]) : null;
    ok("conv-b20: al server va anche l'inizio, detto prima che Jack si fermasse (0,9 s di voce in tutto)", mandato && mandato.voce >= 0.7, mandato);
    el.querySelector('[data-azione="chiudi"]').click();
    ok("conv-b20: Termina", await aspetta(() => el.hidden, 1500));
    ok("nessun errore nella pagina", PROVA.errori.length === 0, PROVA.errori);
    if (mandato && mandato.voce !== undefined) risultati.push({ nome: `NOTA conv-b20: mandati ${mandato.durata} s, di voce ${mandato.voce} s (detti 0,9 s)`, ok: true, extra: "" });
    await invia({ risultati });
  } catch (e) {
    risultati.push({ nome: "eccezione nella prova", ok: false, extra: String(e && (e.stack || e.message) || e).slice(0, 400) });
    await invia({ risultati });
  }
})();
</script>
</body></html>
"""

CONTI = {"voci": 0, "preferenze": 0, "parla": 0, "trascrivi": 0, "chat": 0, "elimina": 0, "anteprime": 0}
ESITO = {}
servita = threading.Event()
arrivato = threading.Event()
CHIAMATA = "Va bene, ci sentiamo dopo."
FILE = {"/prova.html": (PAGINA.encode("utf-8"), "text/html; charset=utf-8"), "/media/abc.png": (PNG, "image/png")}
for nome in ("ascolto.js", "audio.js", "puntini-voce.js", "voce.js"):
    FILE[f"/static/{nome}"] = (leggi(nome).encode("utf-8"), "text/javascript; charset=utf-8")
for nome in ("stile-base.css", "stile-chat.css"):
    FILE[f"/static/{nome}"] = (leggi(nome).encode("utf-8"), "text/css; charset=utf-8")


def json_byte(dati):
    return json.dumps(dati).encode("utf-8")


class Gestore(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def manda(self, corpo, tipo, stato=200):
        try:
            self.send_response(stato)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)
        except ConnectionError:
            pass  # il browser ha lasciato a meta' un audio (una presentazione fermata): va bene cosi'

    def corpo(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def do_GET(self):
        via = self.path.split("?", 1)[0]
        if via == "/conti":
            self.manda(json_byte(CONTI), "application/json")
        elif via == "/api/voce/voci":
            CONTI["voci"] += 1
            if CONTI["voci"] == 1:
                self.manda(json_byte({"error": "occupato"}), "application/json", 500)
            else:
                self.manda(json_byte({"voci": VOCI, "riserva": False}), "application/json")
        elif via == "/api/preferenze":
            CONTI["preferenze"] += 1
            self.manda(json_byte({"preferenze": {"voce": "voce-b"}}), "application/json")
        elif via.startswith("/static/voci/"):
            CONTI["anteprime"] += 1
            self.manda(wav(0.5 if "attimo" in via else 2.0), "audio/wav")
        elif via in FILE:
            if via == "/prova.html":
                servita.set()
            self.manda(*FILE[via])
        else:
            self.send_error(404)

    def do_PATCH(self):
        self.corpo()
        self.manda(json_byte({"preferenze": {}}), "application/json")

    def do_DELETE(self):
        if self.path.startswith("/api/conversations/"):
            CONTI["elimina"] += 1
        self.manda(json_byte({}), "application/json")

    def do_POST(self):
        dati = self.corpo()
        via = self.path.split("?", 1)[0]
        if via == "/api/voce/parla":
            CONTI["parla"] += 1
            try:
                testo = json.loads(dati.decode("utf-8")).get("testo") or ""
            except ValueError:
                testo = ""
            time.sleep(0.15)
            self.manda(wav(max(0.8, min(3.0, 0.06 * len(testo)))), "audio/wav")
        elif via == "/api/voce/trascrivi":
            CONTI["trascrivi"] += 1
            time.sleep(0.1)
            self.manda(json_byte({"testo": "Dimmi una cosa"}), "application/json")
        elif via == "/api/chiamata/conversazione":
            self.manda(json_byte({"id": "c1"}), "application/json")
        elif via == "/api/chat":
            CONTI["chat"] += 1
            eventi = [{"t": "testo", "d": CHIAMATA}, {"t": "fine", "d": {"corpo": {"reply": CHIAMATA}}}]
            self.manda("".join(f"data: {json.dumps(e)}\n\n" for e in eventi).encode("utf-8"), "text/event-stream")
        elif via == "/api/chat/ferma":
            self.manda(json_byte({}), "application/json")
        elif via == "/esito":
            try:
                ESITO.update(json.loads(dati.decode("utf-8")))
            except ValueError:
                ESITO["guasto"] = dati[:300].decode("utf-8", "replace")
            self.send_response(204)
            self.end_headers()
            arrivato.set()
        else:
            self.send_error(404)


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
elif not voce:
    chk("la pagina di prova ha voce.js", False)
else:
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8804), Gestore)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Gestore)  # 8804 occupata: una porta libera qualsiasi
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    cartella = _pl.Path(tempfile.mkdtemp(prefix="jack-prova-schermo-voce-"))
    proc = None
    try:
        indirizzo = f"http://127.0.0.1:{server.server_address[1]}/prova.html"
        comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                   "--disable-sync", "--disable-background-networking", "--disable-component-update", "--disable-default-apps",
                   "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
                   "--mute-audio", "--autoplay-policy=no-user-gesture-required",
                   "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",  # nessun sito fuori da questa prova
                   f"--user-data-dir={cartella / 'profilo'}", "--window-size=800,900", indirizzo]
        proc = subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=(os.name != "nt"))
        inizio = time.monotonic()
        while not arrivato.is_set() and time.monotonic() - inizio < 180:
            if not servita.is_set() and (proc.poll() is not None or time.monotonic() - inizio > 45):
                break
            arrivato.wait(0.25)
        if not servita.is_set():
            # il browser c'e' ma qui non riesce a partire (niente schermo, permessi...): non e' un difetto di Jack
            print("SALTATA  il browser non ha aperto la pagina di prova")
        elif not arrivato.is_set():
            chk("la pagina di prova arriva in fondo", False, "nessun esito in 3 minuti: lo schermo della voce si blocca?")
        elif ESITO.get("saltata"):
            print(f"SALTATA  qui l'audio non suona ({ESITO['saltata']}): la prova nella pagina vera non e' stata fatta")
        elif "guasto" in ESITO:
            chk("la pagina di prova manda un esito leggibile", False, ESITO["guasto"])
        else:
            for r in ESITO.get("risultati", []):
                chk("pagina: " + r["nome"], r["ok"], r.get("extra", ""))
            chk("pagina: tutte le prove fatte", len(ESITO.get("risultati", [])) >= 50, len(ESITO.get("risultati", [])))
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
