// Conversazione vocale con Jack: parli, Jack risponde a voce, e si ricomincia da solo.
//
// - Ascolto: riconoscimento del browser se c'è (Chrome/Edge sul PC), altrimenti registra
//   e trascrive sul server (/api/voce/trascrivi). Si ferma da solo dopo un attimo di silenzio.
// - Voce: mp3 generato dal server con la voce scelta (/api/voce/parla).
// - Tutto passa dalla chat normale: domande e risposte restano scritte nella conversazione.
// - Sui dispositivi lenti la sfera non si anima (vedi JACK_DISPOSITIVO_LEGGERO in aspetto.js).

(function () {
  "use strict";

  const btn = document.getElementById("btn-voce");
  if (!btn) return;

  const Riconoscimento = window.SpeechRecognition || window.webkitSpeechRecognition;
  const leggero = !!window.JACK_DISPOSITIVO_LEGGERO;

  let stato = "spento"; // spento | ascolto | pensa | parla
  let audio = null;
  let registratore = null;
  let flusso = null;
  let contesto = null;
  let analizzatore = null;
  let ric = null;
  let fotogramma = 0;
  let attesaRisposta = null;
  let voci = null;
  let vocePref = null;

  const el = document.createElement("div");
  el.className = "voce-schermo";
  el.hidden = true;
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-label", "Conversazione vocale con Jack");
  el.innerHTML = `
    <div class="voce-alto">
      <button type="button" class="voce-pill" data-azione="voci" aria-label="Scegli la voce">
        <span class="voce-pill-nome">Voce</span>
        <svg viewBox="0 0 24 24" class="icona"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
    </div>
    <button type="button" class="voce-sfera" data-azione="sfera" aria-label="Tocca per parlare o interrompere">
      <span class="voce-anello"></span><span class="voce-nucleo"></span>
    </button>
    <p class="voce-stato" aria-live="polite">Tocca la sfera e parla</p>
    <p class="voce-sottotitolo"></p>
    <div class="voce-basso">
      <button type="button" class="voce-tasto" data-azione="muto" aria-label="Pausa">
        <svg viewBox="0 0 24 24" class="icona"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/></svg>
      </button>
      <button type="button" class="voce-tasto voce-chiudi" data-azione="chiudi" aria-label="Termina">
        <svg viewBox="0 0 24 24" class="icona"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
      </button>
    </div>
    <div class="voce-elenco" hidden></div>`;
  document.body.appendChild(el);
  if (leggero) el.classList.add("statica");

  const $ = (sel) => el.querySelector(sel);
  const testoStato = $(".voce-stato");
  const sottotitolo = $(".voce-sottotitolo");
  const elenco = $(".voce-elenco");

  function imposta(nuovo, messaggio) {
    stato = nuovo;
    el.dataset.stato = nuovo;
    testoStato.textContent = messaggio || {
      ascolto: "Ti ascolto…",
      pensa: "Ci penso…",
      parla: "Tocca la sfera per interrompermi",
      pausa: "In pausa: tocca la sfera per parlare",
    }[nuovo] || "";
  }

  // --- Voci -----------------------------------------------------------------------------
  async function caricaVoci() {
    if (voci) return voci;
    try {
      const [rv, rp] = await Promise.all([fetch("/api/voce/voci"), fetch("/api/preferenze")]);
      voci = (await rv.json()).voci || [];
      vocePref = (await rp.json()).preferenze?.voce || voci[0]?.id;
    } catch {
      voci = [];
    }
    aggiornaPill();
    return voci;
  }
  function aggiornaPill() {
    const v = (voci || []).find((x) => x.id === vocePref);
    $(".voce-pill-nome").textContent = v ? v.nome : "Voce";
  }
  async function apriElencoVoci() {
    await caricaVoci();
    elenco.replaceChildren(...voci.map((v) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "voce-scelta" + (v.id === vocePref ? " selezionata" : "");
      b.innerHTML = `<strong></strong><span></span>`;
      b.querySelector("strong").textContent = v.nome;
      b.querySelector("span").textContent = v.descr;
      b.addEventListener("click", async () => {
        vocePref = v.id;
        aggiornaPill();
        for (const x of elenco.children) x.classList.toggle("selezionata", x === b);
        fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ voce: v.id }) });
        fermaAudio();
        parla(`Ciao, sono ${v.nome}. Ti piace questa voce?`, { anteprima: true });
      });
      return b;
    }));
    elenco.hidden = !elenco.hidden;
  }

  // --- Parlare ----------------------------------------------------------------------------
  function fermaAudio() {
    if (audio) {
      audio.pause();
      URL.revokeObjectURL(audio.src);
      audio = null;
    }
  }

  async function parla(testo, { anteprima = false } = {}) {
    fermaAudio();
    if (!anteprima) imposta("pensa", "Preparo la voce…");
    try {
      const r = await fetch("/api/voce/parla", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ testo, voce: vocePref }),
      });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Voce non disponibile.");
      const blob = await r.blob();
      if (stato === "spento") return;
      const mio = new Audio(URL.createObjectURL(blob));
      audio = mio;
      if (!anteprima) imposta("parla");
      await mio.play();
      await new Promise((ok) => { mio.onended = ok; mio.onpause = ok; });
      if (audio !== mio) return; // interrotta: chi l'ha fermata decide cosa fare dopo
    } catch (e) {
      if (!anteprima) sottotitolo.textContent = e.message;
    }
    if (!anteprima && stato !== "spento") ascolta();
  }

  // --- Ascoltare --------------------------------------------------------------------------
  function animaSfera() {
    cancelAnimationFrame(fotogramma);
    if (leggero || !analizzatore) return;
    const dati = new Uint8Array(analizzatore.frequencyBinCount);
    const giro = () => {
      analizzatore.getByteFrequencyData(dati);
      let somma = 0;
      for (const v of dati) somma += v;
      el.style.setProperty("--livello", Math.min(1, somma / dati.length / 90).toFixed(3));
      fotogramma = requestAnimationFrame(giro);
    };
    giro();
  }

  async function microfono() {
    if (flusso) return flusso;
    flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    contesto = new (window.AudioContext || window.webkitAudioContext)();
    analizzatore = contesto.createAnalyser();
    analizzatore.fftSize = 512;
    contesto.createMediaStreamSource(flusso).connect(analizzatore);
    return flusso;
  }

  async function ascolta() {
    fermaAudio();
    sottotitolo.textContent = "";
    imposta("ascolto");
    try {
      await microfono();
    } catch {
      imposta("pausa", "Serve il permesso del microfono: consentilo e tocca la sfera.");
      return;
    }
    animaSfera();
    if (Riconoscimento) ascoltaConBrowser();
    else ascoltaRegistrando();
  }

  function ascoltaConBrowser() {
    ric = new Riconoscimento();
    ric.lang = "it-IT";
    ric.interimResults = true;
    let finale = "";
    ric.onresult = (e) => {
      let parziale = "";
      for (const r of e.results) (r.isFinal ? (finale = r[0].transcript) : (parziale += r[0].transcript));
      sottotitolo.textContent = finale || parziale;
    };
    ric.onerror = () => {};
    ric.onend = () => {
      ric = null;
      if (stato !== "ascolto") return;
      if (finale.trim()) invia(finale.trim());
      else imposta("pausa");
    };
    ric.start();
  }

  function ascoltaRegistrando() {
    const pezzi = [];
    const tipo = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"].find((t) => window.MediaRecorder?.isTypeSupported?.(t)) || "";
    registratore = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined);
    registratore.ondataavailable = (e) => e.data.size && pezzi.push(e.data);
    const inizio = performance.now();
    let parlato = false;
    let ultimoSuono = inizio;
    const dati = new Uint8Array(analizzatore.frequencyBinCount);
    const controlla = setInterval(() => {
      analizzatore.getByteFrequencyData(dati);
      let somma = 0;
      for (const v of dati) somma += v;
      const ora = performance.now();
      if (somma / dati.length > 18) { parlato = true; ultimoSuono = ora; }
      const silenzio = ora - ultimoSuono;
      if ((parlato && silenzio > 1300) || ora - inizio > 30000 || (!parlato && ora - inizio > 9000)) {
        clearInterval(controlla);
        if (registratore?.state === "recording") registratore.stop();
      }
    }, 120);
    registratore.onstop = async () => {
      clearInterval(controlla);
      registratore = null;
      if (stato !== "ascolto") return;
      if (!parlato) { imposta("pausa"); return; }
      imposta("pensa", "Ti ho sentito, un attimo…");
      const fd = new FormData();
      fd.append("audio", new Blob(pezzi, { type: tipo || "audio/webm" }), tipo.includes("mp4") ? "voce.m4a" : "voce.webm");
      try {
        const r = await fetch("/api/voce/trascrivi", { method: "POST", body: fd });
        const d = await r.json();
        if (!r.ok) throw new Error(d.error || "Non ho capito.");
        if (!d.testo) { imposta("pausa", "Non ho capito: tocca la sfera e riprova."); return; }
        sottotitolo.textContent = d.testo;
        invia(d.testo);
      } catch (e) {
        imposta("pausa", e.message);
      }
    };
    registratore.start(250);
  }

  function smettiDiAscoltare() {
    cancelAnimationFrame(fotogramma);
    el.style.setProperty("--livello", "0");
    if (ric) { const r = ric; ric = null; r.onend = null; r.abort(); }
    if (registratore?.state === "recording") { registratore.onstop = null; registratore.stop(); registratore = null; }
  }

  // --- Domanda e risposta ------------------------------------------------------------------
  function invia(testo) {
    smettiDiAscoltare();
    imposta("pensa");
    attesaRisposta = (e) => {
      attesaRisposta = null;
      if (stato === "spento") return;
      parla(e.detail || "");
    };
    window.addEventListener("jack-risposta", attesaRisposta, { once: true });
    window.addEventListener("jack-invio-finito", () => {
      setTimeout(() => {
        if (attesaRisposta && stato === "pensa") {
          window.removeEventListener("jack-risposta", attesaRisposta);
          attesaRisposta = null;
          imposta("pausa", "Qualcosa non ha funzionato: tocca la sfera e riprova.");
        }
      }, 300);
    }, { once: true });
    window.inviaMessaggioJack(testo);
  }

  // --- Apri / chiudi -----------------------------------------------------------------------
  function apri() {
    el.hidden = false;
    elenco.hidden = true;
    document.body.classList.add("voce-attiva");
    caricaVoci();
    ascolta();
  }

  function chiudi() {
    imposta("spento", "");
    smettiDiAscoltare();
    fermaAudio();
    if (attesaRisposta) { window.removeEventListener("jack-risposta", attesaRisposta); attesaRisposta = null; }
    if (flusso) { flusso.getTracks().forEach((t) => t.stop()); flusso = null; }
    if (contesto) { contesto.close().catch(() => {}); contesto = null; analizzatore = null; }
    el.hidden = true;
    document.body.classList.remove("voce-attiva");
  }

  el.addEventListener("click", (e) => {
    const azione = e.target.closest("[data-azione]")?.dataset.azione;
    if (azione === "chiudi") chiudi();
    else if (azione === "voci") apriElencoVoci();
    else if (azione === "muto") {
      if (stato === "ascolto") { smettiDiAscoltare(); imposta("pausa"); } else if (stato === "pausa") ascolta();
    } else if (azione === "sfera") {
      elenco.hidden = true;
      if (stato === "parla") { fermaAudio(); ascolta(); }
      else if (stato === "ascolto") { if (ric) ric.stop(); else if (registratore?.state === "recording") registratore.stop(); }
      else if (stato === "pausa") ascolta();
    }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !el.hidden) chiudi(); });
  btn.addEventListener("click", apri);
})();
