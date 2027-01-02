"""L'ascolto della voce (static/ascolto.js), provato in un browser senza finestra (22/12).

- B1: il bip e «Ti ascolto…» partono quando il registratore e' partito davvero (pronto), anche col microfono lento;
- B3: un picco su un solo controllo non e' voce, 3 controlli su 8 si'; il bip dei primi 250 ms non conta;
- B2: in chiamata (tieni), scaduta l'attesa, si ricomincia in silenzio: niente bip, niente trascrizioni, e al server va
  solo l'audio del giro in cui hai parlato;
- conv-b20: parlando sopra a Jack anticipa() registra gia' dal primo suono forte, e avvia({ anticipo }) continua con
  quella registrazione e quel microfono: nessun microfono nuovo, e al server va anche l'inizio della frase;
- un rumore costante (TV) non tiene aperto l'ascolto per sempre, e ogni frase ha un tetto;
- la coda di 320 ms dopo uno stop a mano, annulla subito; gli errori del microfono detti giusti; se il server non
  risponde valgono solo le parole sicure del browser; il vocale (registra); l'anello del silenzio; il Filo.

Prima parte: microfono, registratore, audio e server finti dentro la pagina, col tempo virtuale (deterministica).
Seconda parte: il registratore e il volume veri di Chrome, con un suono generato al posto del microfono.
Niente rete, niente server, niente servizi. Serve Chrome o Edge: se manca, la prova e' SALTATA e lo dice."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import asyncio, html, json, re, shutil, socket, subprocess, sys, tempfile, time

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


ASCOLTO = (RADICE / "static" / "ascolto.js").read_text(encoding="utf-8")

# --- Il codice ----------------------------------------------------------------------------------------------------
ver("if (tieni) tenuto = { flusso, dispositivo };" in ASCOLTO, "il microfono tenuto in chiamata (test_notifiche_app)")
ver('throw new Error("Connessione assente: riprova tra poco.");' in ASCOLTO, "senza rete un errore in italiano")
ver("async function trascrivi(pezzi, tipo, lingua = \"auto\", contesto = \"\")" in ASCOLTO, "trascrivi() resta una funzione a se' (test_fix_pagina_vera)")
ver('it: "it-IT"' in ASCOLTO and 'bn: "bn-BD"' in ASCOLTO, "le lingue del riconoscimento (test_interprete)")
ver("window.LOCALE_APP" in ASCOLTO, "dettatura-b12: in automatico il riconoscimento segue la lingua di Jack")
ver("window.JackAudio?.ferma?.()" in ASCOLTO, "B14: l'ascolto ferma la voce di Jack")
ver("window.JackAscolto = { avvia, suono, onde, sblocca: audio, contesto: () => contesto, rilascia, flussoTenuto, anticipa, molla };" in ASCOLTO,
    "l'interfaccia di sempre, piu' flussoTenuto(), contesto() (il motore gia' acceso, senza svegliarlo: audio.js) e "
    "anticipa()/molla() (conv-b20: parlando sopra a Jack l'inizio della frase non si perde)")
ver("audioBitsPerSecond" not in ASCOLTO, "la qualita' della registrazione non cambia (il server stima la durata dal peso)")
ver(not re.search(r"getByteFrequencyData|\.style\.transform", ASCOLTO), "il Filo non riscrive piu' 120 barre 14 volte al secondo")
MARCHE = re.compile(r"\b(claude|anthropic|gemini|google|gpt|chatgpt|openai|groq|mistral|whisper|cloudflare|llama|deepseek|grok|copilot)\b", re.I)
ver(not MARCHE.search(ASCOLTO), "nessun nome di servizi di intelligenza artificiale in ascolto.js", MARCHE.findall(ASCOLTO)[:5])
ver(ASCOLTO.count("requestAnimationFrame") == 0, "il Filo non ha un suo ciclo di animazione: usa JackAnima")


# --- Prima parte: la pagina coi finti --------------------------------------------------------------------------
FINTI = r'''
(() => {
  const LOG = (window.__log = []);
  const ora = () => Math.round(performance.now());
  const segna = (window.__segna = (tipo, d) => LOG.push({ t: ora(), tipo, d: d === undefined ? "" : d }));
  window.__errori = [];
  window.addEventListener("error", (e) => window.__errori.push(`errore: ${e.message} @${String(e.filename || "").split("/").pop()}:${e.lineno}`));
  window.addEventListener("unhandledrejection", (e) => window.__errori.push(`promessa: ${String((e.reason && (e.reason.stack || e.reason.message)) || e.reason).split("\n").slice(0, 3).join(" ")}`));
  // Lo stato dei finti: il volume lo decide la prova, controllo per controllo (n = numero della lettura del volume)
  const S = (window.__S = { ritardoMic: 0, erroreMic: null, suono: () => 0.002, parla: false, flussi: [], registratori: [], oscillatori: [], fetch: [], ric: [], risposta: { ok: true, testo: "ciao Jack" }, ritardoFetch: 50, sospeso: 0, ultimoGain: null });

  class Traccia { constructor() { this.readyState = "live"; } stop() { if (this.readyState !== "ended") { this.readyState = "ended"; segna("traccia.stop"); } } }
  class Flusso { constructor() { this.tracce = [new Traccia()]; S.flussi.push(this); this.id = S.flussi.length; } getTracks() { return this.tracce; } getAudioTracks() { return this.tracce; } }
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: {
    getUserMedia: () => new Promise((fatto, no) => {
      segna("gum");
      setTimeout(() => {
        if (S.erroreMic) { const e = new Error("finto"); e.name = S.erroreMic; segna("gum!", S.erroreMic); no(e); }
        else { const f = new Flusso(); segna("gum.ok", f.id); fatto(f); }
      }, S.ritardoMic);
    }),
  } });

  class Registratore {
    static isTypeSupported(t) { return t === "audio/webm;codecs=opus" || t === "audio/webm"; }
    constructor(flusso, o) { this.flusso = flusso; this.mimeType = (o && o.mimeType) || "audio/webm"; this.state = "inactive"; this.pezzi = 0; S.registratori.push(this); this.id = S.registratori.length; segna("rec.new", this.id); }
    start(ogni) {
      this.state = "recording"; segna("rec.start", this.id);
      setTimeout(() => { if (this.state === "recording") { segna("rec.onstart", this.id); this.onstart && this.onstart(); } }, 10);
      this.timer = setInterval(() => this.dai(), ogni || 250);
    }
    dai() { this.pezzi++; this.ondataavailable && this.ondataavailable({ data: new Blob([`[r${this.id}.${this.pezzi}]`]) }); }
    stop() {
      if (this.state === "inactive") return;
      this.state = "inactive"; clearInterval(this.timer); segna("rec.stop", this.id);
      setTimeout(() => { this.dai(); segna("rec.onstop", this.id); this.onstop && this.onstop(); }, 5);
    }
  }
  window.MediaRecorder = Registratore;

  class Contesto {
    constructor() { this.state = "running"; this.destination = {}; }
    get currentTime() { return performance.now() / 1000; }
    resume() { this.state = "running"; return Promise.resolve(); }
    suspend() { this.state = "suspended"; S.sospeso++; segna("ctx.suspend"); return Promise.resolve(); }
    close() { this.state = "closed"; return Promise.resolve(); }
    createAnalyser() {
      const a = { fftSize: 2048, n: 0, connect() {}, disconnect() {},
        getFloatTimeDomainData(dati) { a.n++; const v = S.suono(a.n); for (let i = 0; i < dati.length; i++) dati[i] = i & 1 ? v : -v; } };
      return a;
    }
    createMediaStreamSource() { return { connect() {}, disconnect() {} }; }
    createOscillator() {
      const o = { type: "", frequency: { valori: [], setValueAtTime(v) { this.valori.push(v); }, exponentialRampToValueAtTime(v) { this.valori.push(v); } },
        connect(x) { return x; }, start() { S.oscillatori.push(o); segna("bip", o.frequency.valori.join(">")); }, stop() {} };
      return o;
    }
    createGain() { const g = { gain: { valori: [], setValueAtTime(v) { this.valori.push(v); }, exponentialRampToValueAtTime(v) { this.valori.push(v); } }, connect(x) { return x; } }; S.ultimoGain = g; return g; }
  }
  window.AudioContext = window.webkitAudioContext = Contesto;

  // Cosa c'e' in un Blob, senza leggerlo (la lettura e' asincrona e col tempo virtuale arriva quando vuole):
  // i pezzi del registratore finto sono etichette di testo, e un Blob fatto di pezzi ne ricorda l'elenco.
  const etichette = new WeakMap();
  const Blob0 = window.Blob;
  window.Blob = class extends Blob0 {
    constructor(parti, o) { super(parti, o); etichette.set(this, (parti || []).map((p) => (typeof p === "string" ? p : etichette.get(p) || "")).join("")); }
  };
  const aggiungi0 = FormData.prototype.append;
  FormData.prototype.append = function (k, v, nome) { (this.__dati || (this.__dati = {}))[k] = [v, nome]; return aggiungi0.apply(this, arguments); };

  window.fetch = async (url, o) => {
    if (String(url).includes("/api/voce/trascrivi")) {
      const [b, nome] = (o && o.body && o.body.__dati && o.body.__dati.audio) || [];
      const audio = (b && etichette.get(b)) || "";
      S.fetch.push({ t: ora(), audio, nome, lingua: o.body.get("lingua") });
      segna("fetch", audio.slice(0, 40));
    }
    await new Promise((r) => setTimeout(r, S.ritardoFetch));
    if (S.risposta.rete) throw new TypeError("Failed to fetch");
    return new Response(JSON.stringify(S.risposta.ok ? { testo: S.risposta.testo } : { error: S.risposta.errore || "no" }), { status: S.risposta.ok ? 200 : 500, headers: { "Content-Type": "application/json" } });
  };

  // Il riconoscimento del browser: la prova fa arrivare le parole ([testo, sicura], ...)
  class Ric {
    constructor() { this.lang = ""; this.avvii = 0; S.ric.push(this); }
    start() { this.avvii++; this.attivo = true; segna("ric.start", this.lang); }
    stop() { segna("ric.stop"); if (!this.attivo) return; setTimeout(() => { this.attivo = false; this.onend && this.onend(); }, 30); }
    abort() { segna("ric.abort"); this.attivo = false; }
    dai(risultati) { this.onresult && this.onresult({ results: risultati.map(([t, f]) => Object.assign([{ transcript: t }], { isFinal: !!f })) }); }
    finisci() { this.attivo = false; this.onend && this.onend(); }
    sbaglia(e) { this.onerror && this.onerror({ error: e }); }
  }
  window.webkitSpeechRecognition = window.SpeechRecognition = Ric;

  window.JackAudio = { ferma() { segna("JackAudio.ferma"); }, inCorso: () => false };
  Object.defineProperty(navigator, "vibrate", { configurable: true, value: (ms) => { segna("vibra", ms); return true; } });
  Object.defineProperty(navigator, "userActivation", { configurable: true, value: { hasBeenActive: true } });
})();
'''

SCENARI = r'''
(async () => {
  const S = window.__S, LOG = window.__log, righe = [];
  const testo = (x) => (typeof x === "string" ? x : JSON.stringify(x));
  const ver = (c, m, extra) => righe.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : "  [" + testo(extra).slice(0, 300) + "]"));
  const aspetta = (ms) => new Promise((r) => setTimeout(r, ms));
  const QUIETO = 0.002, VOCE = 0.08;
  const microfono = [];
  window.addEventListener("jack-microfono", (e) => microfono.push(e.detail));
  function azzera() {
    LOG.length = 0; microfono.length = 0;
    Object.assign(S, { ritardoMic: 0, erroreMic: null, suono: () => QUIETO, parla: false, risposta: { ok: true, testo: "ciao Jack" }, ritardoFetch: 50 });
    S.registratori.length = 0; S.oscillatori.length = 0; S.fetch.length = 0; S.ric.length = 0; S.flussi.length = 0;
  }
  const trova = (tipo, d) => LOG.find((x) => x.tipo === tipo && (d === undefined || x.d === d));
  const quanti = (tipo) => LOG.filter((x) => x.tipo === tipo).length;
  const indice = (tipo) => LOG.findIndex((x) => x.tipo === tipo);
  function ascolta(opz = {}) {
    const e = { fini: [], errori: [], livelli: [], pronti: 0, chiusi: 0 };
    e.c = JackAscolto.avvia({
      ...opz,
      pronto: () => { e.pronti++; window.__segna("pronto"); opz.pronto && opz.pronto(); },
      livello: (v) => e.livelli.push(v),
      chiuso: () => { e.chiusi++; window.__segna("chiuso"); },
      fine: (t, info) => { e.fini.push([t, info]); window.__segna("fine", typeof t === "string" ? t : "vocale"); opz.fine && opz.fine(t, info); },
      errore: (m) => { e.errori.push(m); window.__segna("errore", m); },
    });
    return e;
  }
  let e;
  try {
    // ---- B1 e B14: microfono lento, il bip dopo la partenza vera del registratore
    azzera();
    S.ritardoMic = 300;
    e = ascolta({ attesa: 1500, pronto: () => JackAscolto.suono(true) });
    ver(indice("JackAudio.ferma") >= 0 && indice("JackAudio.ferma") < indice("gum"), "B14: quando comincia l'ascolto la voce di Jack si ferma");
    await aspetta(2600);
    const partito = trova("rec.start"), bip = trova("bip");
    ver(partito && partito.t >= 300, "B1: col microfono lento (300 ms) il registratore parte dopo", partito);
    ver(bip && indice("rec.start") < indice("pronto") && indice("pronto") < indice("bip"), "B1: pronto() e il bip arrivano dopo MediaRecorder.start", LOG.slice(0, 8));
    ver(bip && bip.t >= partito.t, "B1: nessun bip prima che il registratore sia partito", [bip, partito]);
    ver(bip && bip.d === "660>990", "conv-e9: il bip di inizio sale da 660 a 990 Hz", bip);
    ver(e.pronti === 1, "pronto() una volta sola", e.pronti);
    ver(e.fini.length === 1 && e.fini[0][0] === "" && S.fetch.length === 0, "nel silenzio fine(\"\") e nessuna trascrizione", e.fini);
    ver(microfono[0] === true && microfono[microfono.length - 1] === false, "«jack-microfono» acceso e poi spento", microfono);
    ver(S.flussi[0] && S.flussi[0].tracce[0].readyState === "ended", "alla fine il microfono si chiude");

    // ---- B3: un picco solo non e' voce, 3 controlli su 8 si'
    azzera();
    S.suono = (n) => (n === 8 ? VOCE : QUIETO);
    e = ascolta({ attesa: 1500 });
    await aspetta(2300);
    ver(e.fini.length === 1 && e.fini[0][0] === "" && S.fetch.length === 0 && e.chiusi === 0, "B3: un picco su un solo controllo non diventa parlato (nessuna trascrizione)", { fini: e.fini, fetch: S.fetch.length });
    azzera();
    S.suono = (n) => (n === 8 || n === 12 ? VOCE : QUIETO);
    e = ascolta({ attesa: 1500 });
    await aspetta(2300);
    ver(e.fini.length === 1 && e.fini[0][0] === "" && S.fetch.length === 0, "B3: due picchi in 8 controlli non bastano", { fini: e.fini, fetch: S.fetch.length });
    azzera();
    S.suono = (n) => ([8, 10, 13].includes(n) ? VOCE : QUIETO);
    e = ascolta({ silenzio: 800, attesa: 5000 });
    await aspetta(2600);
    ver(S.fetch.length === 1 && e.fini.length === 1 && e.fini[0][0] === "ciao Jack" && e.chiusi === 1, "B3: 3 controlli su 8 sopra la soglia sono parlato: una trascrizione", { fini: e.fini, fetch: S.fetch.length });
    const alto = Math.max(...e.livelli), basso = Math.min(...e.livelli);
    ver(Math.abs(alto - 0.7515) < 0.01 && basso === 0, "dettatura-e7: il volume in decibel (0,08 -> 0,75; stanza zitta -> 0)", [alto, basso]);

    // ---- il bip (primi 250 ms dopo pronto) non conta e non alza la soglia
    azzera();
    S.suono = (n) => (n <= 3 ? 0.3 : QUIETO);
    e = ascolta({ attesa: 1500 });
    await aspetta(2300);
    ver(e.fini.length === 1 && e.fini[0][0] === "" && S.fetch.length === 0, "il bip dei primi 250 ms non diventa voce", { fini: e.fini, fetch: S.fetch.length });
    azzera();
    S.suono = (n) => (n <= 3 ? 0.3 : n >= 10 && n <= 14 ? 0.02 : QUIETO);
    e = ascolta({ silenzio: 800, attesa: 5000 });
    await aspetta(2500);
    ver(S.fetch.length === 1, "il bip non alza la soglia: una voce bassa subito dopo si sente", S.fetch.length);

    // ---- B2: in chiamata l'attesa scaduta riarma in silenzio
    azzera();
    S.suono = () => (S.parla ? VOCE : QUIETO);
    let vuoti = 0;
    e = ascolta({ tieni: true, silenzio: 950, attesa: 1500, pronto: () => JackAscolto.suono(true), fine: (t) => { if (!t) vuoti++; } });
    await aspetta(5200);
    const regs = S.registratori;
    ver(e.fini.length === 0 && vuoti === 0, "B2: in chiamata l'attesa scaduta non chiude l'ascolto", e.fini);
    ver(quanti("bip") === 1, "B2: nessun bip a ogni riarmo (solo quello iniziale)", quanti("bip"));
    ver(S.fetch.length === 0, "B2: nessuna richiesta di trascrizione per il silenzio", S.fetch.length);
    ver(regs.length === 4 && regs.slice(0, 3).every((r) => r.state === "inactive") && regs[3].state === "recording", "B2: un registratore nuovo a ogni giro, il vecchio fermato", regs.map((r) => r.state));
    const senzaBuchi = [2, 3, 4].every((k) => { const s = LOG.findIndex((x) => x.tipo === "rec.start" && x.d === k); const f = LOG.findIndex((x) => x.tipo === "rec.stop" && x.d === k - 1); return s >= 0 && f > s; });
    ver(senzaBuchi, "B2: il registratore nuovo parte prima che il vecchio si fermi (nessun buco)", LOG.filter((x) => x.tipo.startsWith("rec.")).map((x) => x.tipo + x.d).join(" "));
    ver(quanti("gum") === 1 && e.pronti === 1, "B2: il microfono non si riapre e pronto() non si ripete", [quanti("gum"), e.pronti]);
    ver(JackAscolto.flussoTenuto() === S.flussi[0], "flussoTenuto(): il microfono tenuto aperto in chiamata");
    S.parla = true; await aspetta(700); S.parla = false; await aspetta(2000);
    ver(S.fetch.length === 1 && e.fini.length === 1 && e.fini[0][0] === "ciao Jack", "B2: quando parli, una sola trascrizione", { fini: e.fini, fetch: S.fetch.length });
    const inviato = (S.fetch[0] && S.fetch[0].audio) || "";
    ver(inviato.includes("[r4.") && !/\[r[123]\./.test(inviato), "B2: al server solo l'audio del giro in cui hai parlato", inviato.slice(0, 120));
    ver(S.flussi[0].tracce[0].readyState === "live" && quanti("bip") === 1, "in chiamata il microfono resta aperto dopo la frase");
    JackAscolto.rilascia();
    ver(JackAscolto.flussoTenuto() === null && S.flussi[0].tracce[0].readyState === "ended", "rilascia(): il microfono della chiamata si chiude");
    // una voce che comincia proprio quando scade l'attesa (controlli 21-22, l'attesa scade al 22): niente riarmo,
    // se no l'inizio della frase resterebbe nel registratore buttato
    azzera();
    S.suono = (n) => (n >= 21 && n <= 30 ? VOCE : QUIETO);
    e = ascolta({ tieni: true, silenzio: 950, attesa: 1500 });
    await aspetta(4200);
    const conInizio = (S.fetch[0] && S.fetch[0].audio) || "";
    ver(S.registratori.length === 1 && S.fetch.length === 1 && e.fini.length === 1 && e.fini[0][0] === "ciao Jack", "B2: se la voce comincia mentre scade l'attesa, non si riarma", { registratori: S.registratori.length, fetch: S.fetch.length, fini: e.fini });
    ver(conInizio.includes("[r1."), "B2: l'inizio della frase arriva al server", conInizio.slice(0, 80));
    JackAscolto.rilascia();

    // ---- rumore costante (TV) e tetto
    azzera();
    S.suono = () => 0.06;
    e = ascolta({ silenzio: 950 });
    await aspetta(6000);
    const durataTv = (trova("rec.stop") || {}).t - (trova("rec.start") || {}).t;
    ver(e.fini.length === 1 && S.fetch.length === 1 && durataTv < 5000, "conv-b2/dettatura-b3: con un rumore costante (TV) l'ascolto finisce da solo, in pochi secondi", durataTv);
    azzera();
    S.suono = (n) => (Math.floor(n / 5) % 2 ? 0.3 : 0.05);
    e = ascolta({ silenzio: 950 });
    await aspetta(58000);
    ver(e.fini.length === 0, "rumore che va e viene: a 58 s si ascolta ancora", e.fini);
    await aspetta(4000);
    const durataTetto = (trova("rec.stop") || {}).t - (trova("rec.start") || {}).t;
    ver(e.fini.length === 1 && S.fetch.length === 1 && durataTetto >= 59000 && durataTetto <= 61500, "conv-b2: ogni frase ha un tetto (60 s in conversazione, prima 5 minuti)", durataTetto);
    azzera();
    S.suono = (n) => (Math.floor(n / 5) % 2 ? 0.3 : 0.05);
    e = ascolta({ silenzio: 4000, tetto: 3000 });
    await aspetta(4000);
    ver(e.fini.length === 1 && S.fetch.length === 1, "il tetto si puo' scegliere (opzione tetto)", e.fini);

    // ---- coda dopo lo stop a mano; annulla subito
    azzera();
    S.suono = () => VOCE;
    e = ascolta({ silenzio: 4000 });
    await aspetta(1500);
    let t = performance.now();
    e.c.stop();
    await aspetta(1200);
    const fermo = trova("rec.stop");
    ver(fermo && fermo.t - t >= 300 && fermo.t - t <= 400, "dettatura-b4: dopo uno stop a mano si registra ancora ~320 ms", fermo && fermo.t - t);
    ver(S.fetch.length === 1 && e.fini.length === 1 && e.fini[0][0] === "ciao Jack", "...e poi una trascrizione", e.fini);
    ver(indice("chiuso") > indice("rec.stop"), "chiuso() arriva a registratore fermo davvero");
    azzera();
    S.suono = () => VOCE;
    e = ascolta({ silenzio: 4000 });
    await aspetta(1000);
    e.c.stop();
    await aspetta(100);
    t = performance.now();
    e.c.annulla();
    await aspetta(800);
    const fermo2 = trova("rec.stop");
    ver(fermo2 && fermo2.t - t < 30 && S.fetch.length === 0 && !e.fini.length && !e.errori.length, "annulla durante la coda: subito, niente trascrizione e niente callback", { dt: fermo2 && fermo2.t - t, fetch: S.fetch.length, fini: e.fini });
    ver(microfono[microfono.length - 1] === false, "annulla: «jack-microfono» torna libero", microfono);
    azzera();
    S.ritardoMic = 200;
    e = ascolta({});
    e.c.stop();
    await aspetta(400);
    ver(e.fini.length === 1 && e.fini[0][0] === "" && S.flussi[0] && S.flussi[0].tracce[0].readyState === "ended", "stop prima che il microfono si apra: fine(\"\") e microfono chiuso", e.fini);

    // ---- dettatura-b10: errori del microfono
    for (const [nome, atteso] of [["NotReadableError", "Il microfono è usato da un'altra app o da una chiamata: chiudila e riprova."], ["NotAllowedError", "Serve il permesso del microfono: consentilo e riprova."], ["NotFoundError", "Non trovo un microfono su questo dispositivo."]]) {
      azzera();
      S.erroreMic = nome;
      e = ascolta({});
      await aspetta(150);
      ver(e.errori.length === 1 && e.errori[0] === atteso && !e.fini.length, `dettatura-b10: ${nome} -> «${atteso}»`, e.errori);
      ver(microfono.join() === "true,false", `dettatura-b10: ${nome}: «jack-microfono» torna libero («Ehi Jack» non resta spento)`, microfono);
    }
    azzera();
    S.erroreMic = "NotAllowedError"; S.ritardoMic = 200;
    e = ascolta({});
    e.c.annulla();
    await aspetta(400);
    ver(!e.errori.length && !e.fini.length, "dettatura-b10: annullato prima della risposta del microfono: nessun errore a schermo", e.errori);

    // ---- conv-b12 / dettatura-b2 / conv-b11: la riserva del browser e le trascrizioni vuote
    azzera();
    S.suono = () => (S.parla ? VOCE : QUIETO);
    S.risposta = { rete: true };
    e = ascolta({ silenzio: 800, attesa: 5000 });
    await aspetta(300);
    S.parla = true; S.ric[0] && S.ric[0].dai([["cia", false]]); await aspetta(600); S.parla = false;
    await aspetta(2500);
    ver(S.fetch.length === 2 && !e.fini.length && e.errori[0] === "Connessione assente: riprova tra poco.", "conv-b12: server giu' e solo parole provvisorie: un errore, non «cia»", { fini: e.fini, errori: e.errori });
    ver(trova("ric.stop") !== undefined, "dettatura-b2: alla fine il riconoscimento si ferma con stop (arrivano le parole sicure)");
    azzera();
    S.suono = () => (S.parla ? VOCE : QUIETO);
    S.risposta = { rete: true };
    e = ascolta({ silenzio: 800, attesa: 5000 });
    await aspetta(300);
    S.parla = true; S.ric[0] && S.ric[0].dai([["ciao Jack", true], ["come st", false]]); await aspetta(600); S.parla = false;
    await aspetta(2500);
    ver(e.fini.length === 1 && e.fini[0][0] === "ciao Jack" && e.fini[0][1] && e.fini[0][1].riserva === true, "conv-b12: server giu': valgono solo le parole sicure, segnate come riserva", e.fini);
    azzera();
    S.suono = () => (S.parla ? VOCE : QUIETO);
    S.risposta = { ok: true, testo: " … " };
    e = ascolta({ silenzio: 800, attesa: 5000 });
    await aspetta(300); S.parla = true; await aspetta(600); S.parla = false; await aspetta(2500);
    ver(e.fini.length === 1 && e.fini[0][0] === "", "conv-b11: una trascrizione di sola punteggiatura non diventa una domanda", e.fini);
    azzera();
    S.suono = () => (S.parla ? VOCE : QUIETO);
    e = ascolta({ silenzio: 800, attesa: 5000 });
    await aspetta(300);
    S.parla = true; S.ric[0] && S.ric[0].dai([["cia", false]]); await aspetta(600); S.parla = false;
    await aspetta(2500);
    ver(e.fini.length === 1 && e.fini[0][0] === "ciao Jack" && e.fini[0][1] === undefined, "col server che risponde vale il suo testo", e.fini);

    // ---- il vocale (registra)
    azzera();
    S.suono = (n) => (n >= 6 && n <= 20 ? VOCE : QUIETO);
    e = ascolta({ registra: true });
    await aspetta(2000);
    e.c.stop();
    await aspetta(700);
    const v = e.fini[0] && e.fini[0][0];
    ver(v && v.blob instanceof Blob && v.blob.size > 0 && v.tipo === "audio/webm;codecs=opus", "vocale: fine({ blob, tipo })", v && { tipo: v.tipo, peso: v.blob && v.blob.size });
    ver(v && v.durata > 2.1 && v.durata < 2.5, "vocale: la durata in secondi", v && v.durata);
    ver(v && Array.isArray(v.livelli) && Math.abs(v.livelli.length - v.durata / 0.07) <= 3 && v.livelli.every((x) => x >= 0 && x <= 1), "vocale: un livello da 0 a 1 ogni 70 ms", v && v.livelli && v.livelli.length);
    ver(v && v.parlato === true, "vocale: parlato");
    ver(S.fetch.length === 0 && S.ric.length === 0 && quanti("bip") === 0, "vocale: nessuna trascrizione, nessun riconoscimento, nessun bip", [S.fetch.length, S.ric.length, quanti("bip")]);
    ver(quanti("vibra") === 1 && e.pronti === 1, "conv-i14: il vocale parte con un tocco di vibrazione (dove c'e')", quanti("vibra"));

    // ---- l'anello del silenzio
    azzera();
    S.suono = (n) => (n >= 6 && n <= 12 ? VOCE : QUIETO);
    const fr = [];
    e = ascolta({ silenzio: (f) => fr.push(f), pausa: 950, attesa: 5000 });
    await aspetta(2600);
    const sale = fr.findIndex((x) => x > 0), salita = fr.slice(sale, fr.length - 1);
    ver(S.fetch.length === 1, "silenzio(frazione): la pausa in ms arriva da «pausa»", S.fetch.length);
    ver(fr.length > 10 && sale > 3 && fr.slice(0, sale).every((x) => x === 0) && Math.max(...fr) > 0.85 && Math.max(...fr) <= 1 && fr[fr.length - 1] === 0,
      "silenzio(frazione): 0 mentre parli, poi sale fino a 1, e torna a 0 alla chiusura", fr.map((x) => x.toFixed(2)).join(" "));
    ver(salita.length > 5 && salita.every((x, i) => i === 0 || x >= salita[i - 1]), "silenzio(frazione): sale senza tornare indietro", salita.map((x) => x.toFixed(2)).join(" "));
    azzera();
    S.suono = (n) => (n >= 6 && n <= 12 ? VOCE : QUIETO);
    const fr2 = [];
    e = ascolta({ silenzio: 950, anello: (f) => fr2.push(f), attesa: 5000 });
    await aspetta(2600);
    ver(fr2.length > 10 && Math.max(...fr2) > 0.85, "anello(frazione): lo stesso con la pausa in «silenzio»", fr2.length);

    // ---- dettatura-b6: tenendo premuto conta anche una voce bassa; volume illeggibile
    azzera();
    S.suono = (n) => (n >= 6 && n <= 15 ? 0.008 : QUIETO);
    e = ascolta({ silenzio: 300000, attesa: 300000 });
    await aspetta(1600); e.c.stop(); await aspetta(800);
    ver(S.fetch.length === 1, "dettatura-b6: tenendo premuto una voce bassa (0,008) si sente", S.fetch.length);
    azzera();
    S.suono = (n) => (n >= 6 && n <= 15 ? 0.008 : QUIETO);
    e = ascolta({ silenzio: 950, attesa: 1800 });
    await aspetta(2600);
    ver(S.fetch.length === 1 && e.fini.length === 1 && e.fini[0][0] === "ciao Jack", "26/12: una voce bassa (0,008) si sente anche con l'ascolto normale, prima «Non ti ho sentito»", { fetch: S.fetch.length, fini: e.fini });
    azzera();
    S.suono = (n) => (n >= 6 && n <= 8 ? 0.008 : QUIETO);
    e = ascolta({ silenzio: 950, attesa: 1500 });
    await aspetta(2300);
    ver(S.fetch.length === 0 && e.fini.length === 1, "...ma un fruscio di un attimo no", S.fetch.length);
    azzera();
    S.suono = (n) => (n >= 6 && n <= 7 ? 0.008 : QUIETO);
    e = ascolta({ silenzio: 4000, attesa: 9000 });
    await aspetta(1500); e.c.stop(); await aspetta(800);
    ver(S.fetch.length === 1, "26/12: «ho finito» toccato da te con un suono appena accennato: decide il server", S.fetch.length);
    // un rumore senza parole non si manda all'infinito: dopo un paio di volte serve un suono piu' forte
    azzera();
    S.risposta = { ok: true, testo: "" };
    let mandati = 0;
    for (let i = 0; i < 6; i++) { S.fetch.length = 0; S.suono = (n) => (n >= 6 && n <= 15 ? 0.006 : QUIETO); e = ascolta({ silenzio: 500, attesa: 900 }); await aspetta(2200); mandati += S.fetch.length; }
    ver(mandati >= 1 && mandati <= 3, "26/12: un rumore senza parole smette di andare al server", mandati);
    azzera();
    S.suono = (n) => (n >= 6 && n <= 15 ? VOCE : QUIETO);
    e = ascolta({ silenzio: 500, attesa: 900 }); await aspetta(1900); // una voce capita rimette tutto com'era
    ver(e.fini[0] && e.fini[0][0] === "ciao Jack", "...e una voce normale si sente sempre", e.fini);

    // ---- 26/12: continua. La frase va al server alla pausa, ma il microfono resta acceso
    const testi = (...t) => { let i = 0; Object.defineProperty(S.risposta, "testo", { configurable: true, get: () => t[Math.min(i++, t.length - 1)] }); };
    azzera(); S.risposta = { ok: true }; testi("Domani vado al mare"); S.ritardoFetch = 400;
    S.suono = () => (S.parla ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true, contesto: () => "Dove vai domani?" });
    await aspetta(300); S.parla = true; await aspetta(700); S.parla = false;
    let zitto = performance.now(); await aspetta(3500);
    const finita = trova("fine");
    ver(e.fini.length === 1 && e.fini[0][0] === "Domani vado al mare" && S.fetch.length === 1 && e.chiusi === 1, "continua: una frase finita, una richiesta sola", { fini: e.fini, fetch: S.fetch.length, chiusi: e.chiusi });
    ver(finita && finita.t - zitto < 1700, "continua: una frase finita non aspetta di piu'", finita && finita.t - zitto);
    ver(S.registratori.every((r) => r.state === "inactive") && S.flussi[0].tracce[0].readyState === "ended", "continua: alla fine registratori fermi e microfono chiuso", S.registratori.map((r) => r.state));
    azzera(); S.risposta = { ok: true }; testi("Domani vado al mare", "con mia sorella"); S.ritardoFetch = 600;
    S.suono = () => (S.parla ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true });
    await aspetta(300); S.parla = true; await aspetta(700); S.parla = false; await aspetta(1250); // sta gia' trascrivendo
    S.parla = true; await aspetta(700); S.parla = false; await aspetta(3500);
    ver(e.fini.length === 1 && e.fini[0][0] === "Domani vado al mare con mia sorella" && S.fetch.length === 2, "continua: se riprendi mentre trascrive, il resto si aggiunge (prima si perdeva)", { fini: e.fini, fetch: S.fetch.length });
    ver(S.fetch[1] && !S.fetch[1].audio.includes("[r1."), "continua: al server va solo il pezzo nuovo", S.fetch.map((f) => f.audio.slice(0, 40)));
    azzera(); S.risposta = { ok: true }; testi("Domani devo andare a", "Civitavecchia.");
    S.suono = () => (S.parla ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true });
    await aspetta(300); S.parla = true; await aspetta(700); S.parla = false; await aspetta(2200); // ci pensa
    const giaFinita = e.fini.length;
    S.parla = true; await aspetta(700); S.parla = false; await aspetta(3000);
    ver(!giaFinita && e.fini.length === 1 && e.fini[0][0] === "Domani devo andare a Civitavecchia.", "continua: una frase lasciata a meta' si aspetta", { giaFinita, fini: e.fini });
    azzera(); S.risposta = { ok: true }; testi("Domani devo andare a");
    S.suono = (n) => (n >= 6 && n <= 15 ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true });
    await aspetta(5000);
    ver(e.fini.length === 1 && e.fini[0][0] === "Domani devo andare a", "continua: ...ma non per sempre", e.fini);
    azzera(); S.risposta = { ok: true }; testi("Perché?");
    S.suono = (n) => (n >= 6 && n <= 10 ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true });
    await aspetta(2600);
    ver(e.fini.length === 1, "continua: «Perché?» da solo e' una domanda finita", e.fini);
    azzera(); S.risposta = { ok: true }; testi("Domani vado"); S.ritardoFetch = 500;
    S.suono = (n) => (n >= 6 && n <= 15 ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true });
    await aspetta(2250); e.c.annulla(); await aspetta(1500);
    ver(!e.fini.length && !e.errori.length && S.registratori.every((r) => r.state === "inactive"), "continua: annullato mentre trascrive, niente callback", { fini: e.fini, stati: S.registratori.map((r) => r.state) });
    azzera(); S.risposta = { ok: true }; testi("Domani vado"); S.ritardoFetch = 900;
    S.suono = (n) => (n >= 6 && n <= 15 ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true });
    await aspetta(2250); e.c.stop(); await aspetta(2000);
    ver(e.fini.length === 1 && e.fini[0][0] === "Domani vado" && S.fetch.length === 1, "continua: «ho finito» mentre trascrive, una richiesta sola", { fini: e.fini, fetch: S.fetch.length });
    azzera(); S.risposta = { ok: true }; testi("Ci sei");
    S.suono = (n) => (n >= 6 && n <= 15 ? VOCE : QUIETO);
    e = ascolta({ silenzio: 950, continua: true, tieni: true });
    await aspetta(3500);
    ver(e.fini.length === 1 && S.flussi[0].tracce[0].readyState === "live", "continua: in chiamata il microfono resta aperto", e.fini);
    JackAscolto.rilascia();
    azzera();
    S.suono = () => 0;
    e = ascolta({ silenzio: 300000, attesa: 300000 });
    await aspetta(1500); e.c.stop(); await aspetta(800);
    ver(S.fetch.length === 1, "dettatura-b6: volume illeggibile (solo zeri) e dito tenuto almeno 0,6 s: l'audio si manda lo stesso", S.fetch.length);
    azzera();
    S.suono = () => 0;
    e = ascolta({ silenzio: 4000, attesa: 1500 });
    await aspetta(2300);
    ver(S.fetch.length === 0 && e.fini.length === 1 && e.fini[0][0] === "", "...ma non quando l'ascolto si chiude da solo", { fetch: S.fetch.length, fini: e.fini });

    // ---- dettatura-b12 / b13: lingua e riavvio del riconoscimento
    azzera();
    window.LOCALE_APP = "fr-FR";
    S.suono = () => VOCE;
    e = ascolta({ silenzio: 4000 });
    await aspetta(300);
    const ric = S.ric[0];
    ver(ric && ric.lang === "fr-FR", "dettatura-b12: in automatico il riconoscimento segue la lingua di Jack", ric && ric.lang);
    ric && ric.finisci();
    ver(ric && ric.avvii === 2, "dettatura-b13: il riconoscimento chiuso dal browser riparte", ric && ric.avvii);
    ric && ric.sbaglia("not-allowed");
    ric && ric.finisci();
    ver(ric && ric.avvii === 2, "dettatura-b13: dopo «not-allowed» non riparte", ric && ric.avvii);
    e.c.annulla();
    delete window.LOCALE_APP;
    azzera();
    e = ascolta({ silenzio: 4000, lingua: "it" });
    await aspetta(100);
    ver(S.ric[0] && S.ric[0].lang === "it-IT", "lingua scelta: it -> it-IT", S.ric[0] && S.ric[0].lang);
    e.c.annulla();
    await aspetta(50);

    // ---- il bip di fine e il Filo
    azzera();
    JackAscolto.suono(false);
    const giu = trova("bip");
    ver(giu && giu.d === "990>660", "conv-e9: il bip di fine scende da 990 a 660 Hz", giu);
    ver(S.ultimoGain && Math.max(...S.ultimoGain.gain.valori) <= 0.08, "conv-e9: un bip morbido, a volume basso", S.ultimoGain && S.ultimoGain.gain.valori);
    ver(quanti("vibra") === 1, "conv-i14: col bip un tocco di vibrazione (dove c'e')", quanti("vibra"));

    const filo = JackAscolto.onde(120);
    ver(filo.el.tagName === "CANVAS" && filo.el.classList.contains("onde") && filo.el.getAttribute("aria-hidden") === "true" && typeof filo.livello === "function" && !filo.el.children.length, "il Filo: un canvas con la classe «onde» e livello(v)");
    filo.el.style.cssText = "display:block;width:300px;height:34px";
    document.body.appendChild(filo.el);
    await aspetta(60);
    const pixel = () => { const W = filo.el.width, H = filo.el.height; return { W, H, d: filo.el.getContext("2d").getImageData(0, 0, W, H).data }; };
    const fuori = () => { const { W, H, d } = pixel(); let n = 0; for (let y = 0; y < H; y++) { if (Math.abs(y + 0.5 - H / 2) < 4) continue; for (let x = 0; x < W; x++) if (d[(y * W + x) * 4 + 3] > 90) n++; } return n; };
    // quanto inchiostro c'e' in una colonna: una linea di 1,5 px al 72% ne ha circa 1,5 * 0,72 * 255 = 275
    const colonna = (x) => { const { W, H, d } = pixel(); let s = 0; for (let y = 0; y < H; y++) s += d[(y * W + x) * 4 + 3]; return s; };
    for (let i = 0; i < 20; i++) { filo.livello(0.8); await aspetta(70); }
    const mossi = fuori();
    for (let i = 0; i < 70; i++) { filo.livello(0.1); await aspetta(70); }
    const dritti = fuori();
    ver(mossi > 50 && dritti === 0, "il Filo: vibra quando parli, e' dritto nel silenzio", { mossi, dritti });
    ver(filo.el.width === 300 && filo.el.height === 34, "il Filo: disegnato alla misura del canvas", [filo.el.width, filo.el.height]);
    const sinistra = colonna(1);
    const staccati = (() => { const { W, H, d } = pixel(); let n = 0, dentro = false; for (let x = 60; x < W; x++) { const c = d[((H >> 1) * W + x) * 4 + 3] > 70; if (c && !dentro) n++; dentro = c; } return n; })();
    ver(staccati >= 38 && staccati <= 41 && sinistra < 30, "la voce: puntini staccati, uno ogni 6 px, che a sinistra sfumano (mai una linea)", { staccati, sinistra });
    document.documentElement.dataset.animazioni = "off";
    filo.livello(0.85); const o1 = parseFloat(filo.el.style.opacity);
    filo.livello(0); const o0 = parseFloat(filo.el.style.opacity);
    ver(o1 === 1 && o0 === 0.35, "il Filo con le animazioni spente: fermo, l'opacita' segue la voce", [o1, o0]);
    delete document.documentElement.dataset.animazioni;
    const iscritti = [];
    window.JackAnima = { fermo: false, qualita: 2, aggiungi(fn) { iscritti.push(fn); return () => {}; }, sveglia() {} };
    await aspetta(1100);
    filo.livello(0.8); filo.livello(0.8); filo.livello(0.8);
    ver(iscritti.length === 1, "il Filo disegna col motore unico (JackAnima), iscritto una volta sola", iscritti.length);
    const vuole = iscritti[0] && iscritti[0](0.016, performance.now(), 2);
    await aspetta(300);
    const basta = iscritti[0] && iscritti[0](0.016, performance.now(), 2);
    ver(vuole === true && basta === false, "il Filo chiede fotogrammi solo mentre arriva la voce", [vuole, basta]);
    filo.livello(0.5);
    ver(iscritti.length === 2, "...e rientra al campione dopo", iscritti.length);
    iscritti[1] && iscritti[1](0.016, performance.now(), 0);
    ver(true, "il Filo regge il cambio di qualita' (livello 0)");
    delete window.JackAnima;
    filo.el.remove();

    // ---- conv-b20 (22/12): parlando sopra a Jack l'inizio della frase non si perde. Chi controlla (voce.js) registra
    // gia' dal primo suono forte (anticipa); quando e' sicuro che sei tu, avvia({ anticipo }) continua con quello.
    azzera();
    const fA = await navigator.mediaDevices.getUserMedia({ audio: true }); // il microfono di chi controlla
    const aA = JackAscolto.anticipa(fA);
    ver(aA && aA.registratore && aA.registratore.state === "recording" && quanti("rec.new") === 1, "conv-b20: anticipa() registra subito, sul microfono che gia' ascolta", LOG.map((x) => x.tipo).join(" "));
    await aspetta(400); // l'inizio della frase, prima che si sappia che sei tu
    const gumA = quanti("gum"), idA = aA.registratore.id;
    S.suono = (n) => (n <= 14 ? VOCE : QUIETO); // parli ancora un secondo, poi zitto
    e = ascolta({ anticipo: aA });
    await aspetta(3500);
    ver(quanti("gum") === gumA && quanti("rec.new") === 1, "conv-b20: avvia({ anticipo }) non apre un altro microfono ne' un altro registratore", { gum: quanti("gum") - gumA, registratori: quanti("rec.new") });
    ver(e.pronti === 1 && indice("pronto") >= 0 && indice("pronto") < indice("rec.stop"), "conv-b20: pronto() subito, una volta", { pronti: e.pronti });
    ver(S.fetch.length === 1 && S.fetch[0].audio.startsWith(`[r${idA}.1]`), "conv-b20: al server va anche l'inizio, registrato prima che Jack si fermasse", S.fetch[0]);
    ver(e.fini.length === 1 && e.fini[0][0] === "ciao Jack", "conv-b20: la frase arriva", e.fini);
    ver(fA.tracce[0].readyState === "ended", "conv-b20: alla fine il microfono preso si chiude (fuori dalla chiamata)");

    // molla(): un anticipo che non serve piu' ferma la registrazione e chiude il microfono
    azzera();
    const fM = await navigator.mediaDevices.getUserMedia({ audio: true });
    const aM = JackAscolto.anticipa(fM);
    await aspetta(100);
    JackAscolto.molla(aM);
    await aspetta(50);
    ver(aM.registratore === null && trova("rec.stop") && fM.tracce[0].readyState === "ended" && S.fetch.length === 0, "conv-b20: molla() ferma la registrazione e chiude il microfono, niente al server", LOG.map((x) => x.tipo).join(" "));

    // La registrazione anticipata non c'e' piu' (un errore): un registratore nuovo, ma sullo stesso microfono
    azzera();
    const fR = await navigator.mediaDevices.getUserMedia({ audio: true });
    const aR = JackAscolto.anticipa(fR);
    aR.butta();
    const gumR = quanti("gum");
    S.suono = (n) => (n <= 10 ? VOCE : QUIETO);
    e = ascolta({ anticipo: aR });
    await aspetta(3500);
    ver(quanti("gum") === gumR && quanti("rec.new") === 2 && S.fetch.length === 1 && e.fini.length === 1, "conv-b20: senza la registrazione anticipata, una nuova sullo stesso microfono (niente microfono nuovo)", { gum: quanti("gum") - gumR, registratori: quanti("rec.new"), fetch: S.fetch.length });

    // In chiamata: l'anticipo sul microfono tenuto continua l'ascolto, e il microfono resta aperto per la chiamata
    azzera();
    S.suono = () => QUIETO;
    e = ascolta({ tieni: true, attesa: 5000 });
    await aspetta(300);
    const tenutoC = JackAscolto.flussoTenuto();
    e.c.annulla(); // Jack comincia a rispondere
    const aC = JackAscolto.anticipa(tenutoC);
    await aspetta(300);
    const gumC = quanti("gum"), idC = aC && aC.registratore && aC.registratore.id;
    S.suono = (n) => (n <= 10 ? VOCE : QUIETO);
    e = ascolta({ tieni: true, anticipo: aC });
    await aspetta(3500);
    ver(tenutoC && quanti("gum") === gumC && S.fetch.length === 1 && S.fetch[0].audio.startsWith(`[r${idC}.1]`), "conv-b20: in chiamata l'anticipo sul microfono tenuto: nessun microfono nuovo, e l'inizio arriva al server", { gum: quanti("gum") - gumC, fetch: S.fetch[0] });
    ver(JackAscolto.flussoTenuto() === tenutoC && tenutoC.tracce[0].readyState === "live", "conv-b20: in chiamata il microfono resta aperto dopo la frase");
    JackAscolto.molla({ flusso: tenutoC });
    ver(tenutoC.tracce[0].readyState === "live", "conv-b20: molla() non chiude il microfono tenuto della chiamata");
    JackAscolto.rilascia();
    ver(tenutoC.tracce[0].readyState === "ended", "conv-b20: rilascia() lo chiude a fine chiamata");

    // ---- dettatura-e10: il motore audio si sospende quando non serve piu'
    azzera();
    document.body.classList.add("voce-attiva");
    JackAscolto.suono(true);
    const prima = S.sospeso;
    await aspetta(12000);
    ver(S.sospeso === prima, "dettatura-e10: con la conversazione a voce aperta il motore audio resta acceso", S.sospeso - prima);
    document.body.classList.remove("voce-attiva");
    await aspetta(11000);
    ver(S.sospeso === prima + 1, "dettatura-e10: dieci secondi dopo l'ultimo uso il motore audio si sospende", S.sospeso - prima);
    const ctx = JackAscolto.sblocca();
    await aspetta(10);
    ver(ctx.state === "running", "sblocca() lo riprende");
  } catch (err) {
    ver(false, "le prove arrivano in fondo senza eccezioni", String((err && (err.stack || err.message)) || err));
  }
  for (const x of window.__errori) righe.push("ERRORE-PAGINA " + x);
  righe.push("FINE-PROVE");
  const pre = document.createElement("pre");
  pre.id = "esito-prove";
  pre.textContent = righe.join("\n");
  document.body.appendChild(pre);
})();
'''


# --- Seconda parte: registratore e volume veri ---------------------------------------------------------------------
# Il microfono e' un suono generato (un leggero fruscio sempre, una nota quando «parli»), il resto e' quello di Chrome.
VERI = r'''
(() => {
  const LOG = (window.__log = []);
  const segna = (window.__segna = (tipo, d) => LOG.push({ t: Math.round(performance.now()), tipo, d: d === undefined ? "" : d }));
  window.__errori = [];
  window.addEventListener("error", (e) => window.__errori.push(`errore: ${e.message} @${String(e.filename || "").split("/").pop()}:${e.lineno}`));
  window.addEventListener("unhandledrejection", (e) => window.__errori.push(`promessa: ${String((e.reason && (e.reason.stack || e.reason.message)) || e.reason).split("\n").slice(0, 3).join(" ")}`));
  const S = (window.__S = { voce: null, fetch: [] });
  navigator.mediaDevices.getUserMedia = async () => {
    const c = new AudioContext();
    S.contestoMic = c;
    const uscita = c.createMediaStreamDestination();
    const buf = c.createBuffer(1, c.sampleRate, c.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * 0.004;
    const fruscio = c.createBufferSource();
    fruscio.buffer = buf; fruscio.loop = true; fruscio.connect(uscita); fruscio.start();
    const nota = c.createOscillator();
    nota.type = "sawtooth"; nota.frequency.value = 180;
    const g = c.createGain(); g.gain.value = 0;
    nota.connect(g).connect(uscita); nota.start();
    S.voce = g;
    segna("gum");
    return uscita.stream;
  };
  const MR = window.MediaRecorder;
  window.MediaRecorder = class extends MR {
    constructor(...a) { super(...a); segna("rec.new"); }
    start(...a) { segna("rec.start"); return super.start(...a); }
    stop(...a) { segna("rec.stop"); return super.stop(...a); }
  };
  const oscillatore = AudioContext.prototype.createOscillator;
  AudioContext.prototype.createOscillator = function () { if (this !== S.contestoMic) segna("bip"); return oscillatore.call(this); };
  window.fetch = async (url, o) => {
    const b = o && o.body && o.body.get ? o.body.get("audio") : null;
    S.fetch.push({ t: Math.round(performance.now()), peso: b ? b.size : 0, tipo: b ? b.type : "", blob: b });
    segna("fetch");
    await new Promise((r) => setTimeout(r, 60));
    return new Response(JSON.stringify({ testo: "ciao Jack" }), { status: 200, headers: { "Content-Type": "application/json" } });
  };
})();
'''

SCENARIO_VERO = r'''
(async () => {
  const S = window.__S, LOG = window.__log, righe = [];
  const testo = (x) => (typeof x === "string" ? x : JSON.stringify(x));
  const ver = (c, m, extra) => righe.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : "  [" + testo(extra).slice(0, 300) + "]"));
  const aspetta = (ms) => new Promise((r) => setTimeout(r, ms));
  const quanti = (tipo) => LOG.filter((x) => x.tipo === tipo).length;
  const indice = (tipo) => LOG.findIndex((x) => x.tipo === tipo);
  const parla = (v) => { S.voce.gain.value = v; window.__segna(v ? "parlo" : "taccio"); };
  try {
    let aggiunte = 0;
    if (window.JackAnima) { const a0 = JackAnima.aggiungi; JackAnima.aggiungi = (fn) => { aggiunte++; return a0(fn); }; }
    const filo = JackAscolto.onde(120);
    filo.el.style.cssText = "display:block;width:300px;height:34px";
    document.body.appendChild(filo.el);
    const fuori = () => { const W = filo.el.width, H = filo.el.height, d = filo.el.getContext("2d").getImageData(0, 0, W, H).data; let n = 0; for (let y = 0; y < H; y++) { if (Math.abs(y + 0.5 - H / 2) < 4) continue; for (let x = 0; x < W; x++) if (d[(y * W + x) * 4 + 3] > 90) n++; } return n; };
    let fini = [], errori = [], pronti = 0;
    const livelli = [];
    const opzioni = (altre) => ({
      ...altre,
      pronto: () => { pronti++; window.__segna("pronto"); JackAscolto.suono(true); },
      livello: (v) => { livelli.push([performance.now(), v]); filo.livello(v); },
      chiuso: () => window.__segna("chiuso"),
      fine: (t) => { fini.push(t); window.__segna("fine", t); },
      errore: (m) => { errori.push(m); window.__segna("errore", m); },
    });
    // Qui il tempo e' quello vero: col computer carico la pagina puo' restare ferma anche dei secondi, quindi si aspetta
    // che le cose succedano, a giri e non a orologio (i tempi precisi li controlla la prima parte, col tempo virtuale).
    const attendi = async (cond, ms) => { for (let i = 0; i < ms / 50 && !cond(); i++) await aspetta(50); return cond(); };
    JackAscolto.avvia(opzioni({ silenzio: 950, attesa: 8000 }));
    await attendi(() => pronti > 0, 8000);
    ver(pronti === 1, "registratore vero: pronto() arriva", LOG.slice(0, 6));
    ver(indice("rec.start") >= 0 && indice("rec.start") < indice("pronto") && indice("pronto") < indice("bip"), "registratore vero: il bip dopo MediaRecorder.start", LOG.slice(0, 8).map((x) => x.tipo).join(" "));
    await aspetta(1000);
    const t0 = performance.now();
    parla(0.5); await aspetta(1200);
    const mossi = fuori();
    parla(0);
    const t1 = performance.now();
    await attendi(() => fini.length || errori.length, 10000);
    const alti = livelli.filter(([t]) => t > t0 + 250 && t < t1).map(([, v]) => v), bassi = livelli.filter(([t]) => t < t0 - 100).map(([, v]) => v);
    ver(alti.length && Math.min(...alti) > 0.6 && bassi.length && Math.max(...bassi) < 0.35, "volume vero in decibel: voce alta, stanza quasi zitta", { alti: alti.slice(0, 3), bassi: bassi.slice(-3) });
    ver(S.fetch.length === 1 && fini.length === 1 && fini[0] === "ciao Jack", "voce vera: una frase, una trascrizione", { fetch: S.fetch.length, fini, errori });
    const chiuso = LOG.find((x) => x.tipo === "rec.stop");
    ver(chiuso && chiuso.t - t1 > 850, "voce vera: non si chiude prima della pausa", chiuso && chiuso.t - t1);
    if (chiuso) righe.push(`NOTA  voce vera: chiuso ${Math.round(chiuso.t - t1)} ms dopo che hai smesso (attesi ~950, di piu' col computer carico)`);
    ver(S.fetch[0] && S.fetch[0].peso > 1000 && /audio\/webm/.test(S.fetch[0].tipo), "voce vera: al server un audio webm vero", S.fetch[0] && { peso: S.fetch[0].peso, tipo: S.fetch[0].tipo });
    ver(mossi > 0 && (!window.JackAnima || aggiunte >= 1), "il Filo vero si muove mentre parli (col motore unico)", { mossi, aggiunte, anima: !!window.JackAnima });

    // in chiamata: silenzio lungo, poi parli
    LOG.length = 0; fini = []; errori = []; pronti = 0; S.fetch.length = 0;
    const tB = performance.now();
    JackAscolto.avvia(opzioni({ tieni: true, silenzio: 950, attesa: 1200 }));
    await aspetta(4300);
    ver(quanti("rec.new") >= 2 && fini.length === 0 && S.fetch.length === 0 && quanti("bip") === 1 && pronti === 1, "chiamata vera: riarmi in silenzio, nessun bip in piu', nessuna trascrizione", { registratori: quanti("rec.new"), fini, fetch: S.fetch.length, bip: quanti("bip") });
    parla(0.5); await aspetta(800); parla(0);
    await attendi(() => fini.length || errori.length, 10000);
    ver(S.fetch.length === 1 && fini.length === 1 && fini[0] === "ciao Jack", "chiamata vera: quando parli, una trascrizione", { fetch: S.fetch.length, fini, errori });
    const ultimoNuovo = LOG.filter((x) => x.tipo === "rec.new").pop(), ultimoStop = LOG.filter((x) => x.tipo === "rec.stop").pop();
    if (S.fetch[0] && S.fetch[0].blob && ultimoNuovo && ultimoStop) {
      try {
        const c = new AudioContext();
        const buf = await c.decodeAudioData(await S.fetch[0].blob.arrayBuffer());
        const giro = (ultimoStop.t - ultimoNuovo.t) / 1000, tutto = (ultimoStop.t - tB) / 1000;
        ver(buf.duration > 0.3 && buf.duration < tutto - 1, "chiamata vera: al server solo il giro in cui hai parlato (non i secondi di silenzio prima)", { durata: buf.duration, giro, tutto });
        righe.push(`NOTA  chiamata vera: audio mandato ${buf.duration.toFixed(2)} s, ultimo giro ${giro.toFixed(2)} s, ascolto intero ${tutto.toFixed(2)} s`);
        c.close();
      } catch (err) {
        righe.push("NOTA  l'audio della chiamata non si decodifica qui: " + String(err && err.message || err).slice(0, 120));
      }
    }
    ver(!!JackAscolto.flussoTenuto(), "chiamata vera: il microfono resta aperto tra una frase e l'altra");
    JackAscolto.rilascia();
    ver(JackAscolto.flussoTenuto() === null, "chiamata vera: rilascia() lo chiude");

    // conv-b20: parli sopra a Jack. anticipa() registra gia' col registratore vero; avvia({ anticipo }) 0,7 s dopo continua
    // con quello: al server arriva tutta la voce, anche quella di prima che l'ascolto partisse.
    LOG.length = 0; fini = []; errori = []; pronti = 0; S.fetch.length = 0;
    const fV = await navigator.mediaDevices.getUserMedia({ audio: true });
    const gumV = quanti("gum");
    const aV = JackAscolto.anticipa(fV);
    parla(0.5);
    await aspetta(700);
    JackAscolto.avvia(opzioni({ anticipo: aV, silenzio: 950, attesa: 8000 }));
    await aspetta(500);
    parla(0);
    await attendi(() => fini.length || errori.length, 10000);
    ver(quanti("gum") === gumV && quanti("rec.new") === 1 && S.fetch.length === 1 && fini[0] === "ciao Jack",
        "anticipo vero: un solo microfono, un solo registratore, una trascrizione", { gum: quanti("gum") - gumV, registratori: quanti("rec.new"), fetch: S.fetch.length, fini, errori });
    if (S.fetch[0] && S.fetch[0].blob) {
      try {
        const c = new AudioContext();
        const buf = await c.decodeAudioData(await S.fetch[0].blob.arrayBuffer());
        c.close();
        const d = buf.getChannelData(0), passo = Math.round(buf.sampleRate * 0.02);
        let forti = 0;
        for (let i = 0; i + passo <= d.length; i += passo) { let s = 0; for (let j = i; j < i + passo; j++) s += d[j] * d[j]; if (Math.sqrt(s / passo) > 0.05) forti++; }
        ver(forti * 0.02 >= 1.0, "anticipo vero: al server c'e' anche la voce di prima che l'ascolto partisse (1,2 s di voce in tutto)", { voce: (forti * 0.02).toFixed(2), durata: buf.duration.toFixed(2) });
        righe.push(`NOTA  anticipo vero: ${(forti * 0.02).toFixed(2)} s di voce su ${buf.duration.toFixed(2)} s mandati (detti 1,2 s)`);
      } catch (err) {
        righe.push("NOTA  l'audio dell'anticipo non si decodifica qui: " + String(err && err.message || err).slice(0, 120));
      }
    }
    // Si chiude 300 ms dopo la fine (il bip di fine suona ancora a microfono aperto): si aspetta quello, non di piu'.
    ver(await attendi(() => fV.getAudioTracks()[0].readyState === "ended", 1500), "anticipo vero: alla fine il microfono si chiude");
  } catch (err) {
    ver(false, "le prove vere arrivano in fondo senza eccezioni", String((err && (err.stack || err.message)) || err));
  }
  for (const x of window.__errori) righe.push("ERRORE-PAGINA " + x);
  righe.push("FINE-PROVE");
  const pre = document.createElement("pre");
  pre.id = "esito-prove";
  pre.textContent = righe.join("\n");
  document.body.appendChild(pre);
  window.__fatto = true;
})();
'''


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


def dentro(sorgente, nome):
    """Uno script dentro la pagina: aperta da file, gli errori dei file esterni sarebbero solo «Script error.»."""
    return "<script>\n" + sorgente.replace("</script", "<\\/script") + "\n//# sourceURL=" + nome + "\n</script>\n"


def pagina(*script):
    return '<!doctype html>\n<html lang="it"><head><meta charset="utf-8"><title>ascolto</title></head><body>\n' + "".join(dentro(s, n) for s, n in script) + "</body></html>\n"


def leggi_esito(testo, parte):
    trovato = re.search(r'<pre id="esito-prove">(.*?)</pre>', testo or "", re.S)
    if not trovato:
        ver(False, f"{parte}: la pagina ha finito le prove", "nessun esito: un errore di sintassi in ascolto.js?")
        return
    righe = html.unescape(trovato.group(1)).split("\n")
    buone = 0
    for riga in righe:
        if riga.startswith("OK   "):
            buone += 1
            ver(True, f"{parte}: {riga[5:]}")
        elif riga.startswith("FAIL "):
            ver(False, f"{parte}: {riga[5:]}")
        elif riga.startswith("ERRORE-PAGINA "):
            ver(False, f"{parte}: nessun errore non gestito nella pagina", riga[14:300])
        elif riga.startswith("NOTA"):
            print(f"NOTA  {parte}: {riga[4:].strip()}")
    ver("FINE-PROVE" in righe and buone >= 10, f"{parte}: prove arrivate in fondo ({buone} controlli)")


def porta_libera():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def prova_vera(browser, cartella):
    import httpx
    import websockets
    porta = porta_libera()
    proc = subprocess.Popen([browser, "--headless=new", "--force-prefers-no-reduced-motion", f"--remote-debugging-port={porta}", f"--user-data-dir={cartella / 'profilo-vero'}",
                             "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking", "--disable-component-update",
                             "--disable-default-apps", "--mute-audio", "--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream",
                             "--host-resolver-rules=MAP * ~NOTFOUND", "--window-size=1000,700", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        scheda = None
        for _ in range(120):
            try:
                scheda = next(p for p in httpx.get(f"http://127.0.0.1:{porta}/json/list", timeout=1).json() if p.get("type") == "page")
                break
            except Exception:
                await asyncio.sleep(0.25)
        if not scheda:
            return None
        async with websockets.connect(scheda["webSocketDebuggerUrl"], max_size=None) as ws:
            n = 0

            async def manda(metodo, **par):
                nonlocal n
                n += 1
                mio = n
                await ws.send(json.dumps({"id": mio, "method": metodo, "params": par}))
                while True:
                    m = json.loads(await asyncio.wait_for(ws.recv(), 20))
                    if m.get("id") == mio:
                        return m

            async def valuta(espr):
                r = await manda("Runtime.evaluate", expression=espr, returnByValue=True)
                return r.get("result", {}).get("result", {}).get("value")

            await manda("Page.navigate", url=(cartella / "vera.html").as_uri())
            for _ in range(240):
                await asyncio.sleep(0.25)
                if await valuta("window.__fatto === true"):
                    break
            return await valuta("(document.getElementById('esito-prove') || {}).outerHTML || ''")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: le prove nel browser non sono state fatte")
    print("TUTTO OK" if ok else "QUALCOSA NON VA")
    sys.exit(0 if ok else 1)

cartella = _pl.Path(tempfile.mkdtemp(prefix="jack-prova-ascolto-"))
try:
    (cartella / "finti.html").write_text(pagina((FINTI, "finti.js"), (ASCOLTO, "ascolto.js"), (SCENARI, "scenari.js")), encoding="utf-8")
    comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking",
               "--disable-component-update", "--disable-default-apps", "--mute-audio", "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND",
               f"--user-data-dir={cartella / 'profilo'}", "--window-size=1000,700", "--virtual-time-budget=400000", "--dump-dom",
               (cartella / "finti.html").as_uri()]
    try:
        esito = subprocess.run(comando, capture_output=True, timeout=300)
        dom = esito.stdout.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, OSError) as e:
        dom = None
        print(f"SALTATA  finti: il browser non ha aperto la pagina ({repr(e)[:160]})")
    if dom is not None:
        if "<html" not in dom:
            print("SALTATA  finti: il browser non ha aperto la pagina")
        else:
            leggi_esito(dom, "finti")

    if os.environ.get("JACK_SENZA_AUDIO_VERO"):
        print("SALTATA  vero: JACK_SENZA_AUDIO_VERO")
    else:
        try:
            import httpx, websockets  # noqa: F401
            puoi = True
        except ImportError:
            puoi = False
            print("SALTATA  vero: mancano httpx o websockets")
        if puoi:
            motore = (RADICE / "static" / "puntini-voce.js").read_text(encoding="utf-8")
            (cartella / "vera.html").write_text(pagina((VERI, "veri.js"), (motore, "puntini-voce.js"), (ASCOLTO, "ascolto.js"), (SCENARIO_VERO, "scenario.js")), encoding="utf-8")
            risultato = asyncio.run(prova_vera(browser, cartella))
            if risultato is None:
                print("SALTATA  vero: il browser non si e' aperto")
            else:
                leggi_esito(risultato, "vero")
finally:
    time.sleep(0.5)
    shutil.rmtree(cartella, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
