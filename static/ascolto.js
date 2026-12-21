// Ascolto della voce, usato sia dalla conversazione vocale sia dal microfono della chat.
//
// Registra sempre l'audio (funziona ovunque, anche nell'app Android). Le parole mentre parli
// arrivano solo dal riconoscimento del browser, se c'e'. Al server va UNA richiesta per frase,
// quando hai finito di parlare: prima partivano richieste a ogni pausa e ogni 3 secondi, e la
// quota gratuita di trascrizione (la stessa per tutti) finiva e bloccava la voce.
// Il testo finale lo fa il server; se non risponde, resta quello del browser.
(() => {
  "use strict";

  const Riconoscimento = window.SpeechRecognition || window.webkitSpeechRecognition;
  const SU_TELEFONO = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  let contesto = null;
  // In chiamata il microfono resta aperto tra una frase e l'altra (avvia({ tieni: true })): riaprirlo ogni volta
  // costava mezzo secondo e si perdeva l'inizio di quello che dicevi («ciao Jack» diventava «cia»).
  let tenuto = null; // { flusso, dispositivo }
  function rilascia() {
    const t = tenuto;
    tenuto = null;
    t?.flusso.getTracks().forEach((x) => x.stop());
  }
  const vivo = (flusso) => flusso.getAudioTracks().some((t) => t.readyState === "live");

  function audio() {
    if (!contesto) contesto = new (window.AudioContext || window.webkitAudioContext)();
    if (contesto.state === "suspended") contesto.resume().catch(() => {});
    return contesto;
  }

  // Due note brevi: in salita quando Jack inizia ad ascoltare, in discesa quando smette.
  function suono(inizio = true) {
    try {
      const c = audio();
      (inizio ? [660, 990] : [990, 660]).forEach((nota, i) => {
        const o = c.createOscillator();
        const g = c.createGain();
        const quando = c.currentTime + i * 0.09;
        o.frequency.value = nota;
        g.gain.setValueAtTime(0.0001, quando);
        g.gain.exponentialRampToValueAtTime(0.18, quando + 0.015);
        g.gain.exponentialRampToValueAtTime(0.0001, quando + 0.12);
        o.connect(g).connect(c.destination);
        o.start(quando);
        o.stop(quando + 0.13);
      });
    } catch {
      /* senza audio si ascolta lo stesso */
    }
  }

  // Onde che si muovono col volume. `livello(v)` con v tra 0 e 1.
  function onde(quante = 28) {
    const el = document.createElement("div");
    el.className = "onde";
    el.setAttribute("aria-hidden", "true");
    const barre = Array.from({ length: quante }, () => el.appendChild(document.createElement("i")));
    const storia = Array(quante).fill(0);
    return {
      el,
      livello(v) {
        storia.push(v);
        storia.shift();
        for (let i = 0; i < quante; i++) barre[i].style.transform = `scaleY(${(0.12 + storia[i] * 0.88).toFixed(2)})`;
      },
    };
  }

  async function trascrivi(pezzi, tipo, lingua = "auto") {
    const dati = new FormData();
    dati.append("lingua", lingua);
    dati.append("audio", new Blob(pezzi, { type: tipo || "audio/webm" }), tipo.includes("mp4") ? "voce.m4a" : "voce.webm");
    let r;
    try {
      r = await fetch("/api/voce/trascrivi", { method: "POST", body: dati });
    } catch {
      // Senza rete il browser da' un errore in inglese («Failed to fetch»), che finiva sullo schermo.
      throw new Error("Connessione assente: riprova tra poco.");
    }
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || "Non ho capito.");
    return (d.testo || "").trim();
  }

  // opzioni: silenzio (ms di pausa dopo cui si ferma), attesa (ms senza sentire nulla),
  // parole(testo), livello(v), fine(testo), errore(messaggio).
  function avvia(opzioni) {
    const { silenzio = 1300, attesa = 9000, dispositivo = "", lingua = "auto", tieni = false, parole, livello = () => {}, chiuso = () => {}, fine = () => {}, errore = () => {} } = opzioni;
    let flusso = null;
    let sorgente = null;
    let registratore = null;
    let ric = null;
    let controllo = null;
    let annullato = false;
    let fermato = false;
    let dalBrowser = "";

    const pulisci = () => {
      clearInterval(controllo);
      if (ric) { const r = ric; ric = null; r.onend = r.onresult = r.onerror = null; try { r.abort(); } catch { /* gia' fermo */ } }
      try { sorgente?.disconnect(); } catch { /* gia' staccata */ }
      sorgente = null;
      if (flusso && flusso !== tenuto?.flusso) flusso.getTracks().forEach((t) => t.stop());
      livello(0);
      window.dispatchEvent(new CustomEvent("jack-microfono", { detail: false }));
    };
    window.dispatchEvent(new CustomEvent("jack-microfono", { detail: true })); // chi aspetta «Ehi Jack» si fa da parte

    const comando = {
      stop() {
        if (fermato) return;
        fermato = true;
        if (registratore?.state === "recording") registratore.stop();
        else { annullato = true; pulisci(); fine(""); }
      },
      annulla() {
        annullato = true;
        fermato = true;
        if (registratore?.state === "recording") registratore.stop();
        pulisci();
      },
    };

    (async () => {
      try {
        if (tieni && tenuto && tenuto.dispositivo === dispositivo && vivo(tenuto.flusso)) flusso = tenuto.flusso;
        else {
          if (tenuto) rilascia();
          flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, ...(dispositivo ? { deviceId: { ideal: dispositivo } } : {}) } });
          if (tieni) tenuto = { flusso, dispositivo };
        }
      } catch (e) {
        errore(e?.name === "NotFoundError" ? "Non trovo un microfono su questo dispositivo." : "Serve il permesso del microfono: consentilo e riprova.");
        return;
      }
      if (annullato) { pulisci(); return; }
      const tipo = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"].find((t) => window.MediaRecorder?.isTypeSupported?.(t)) || "";
      try {
        registratore = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined);
      } catch {
        pulisci();
        errore("Questo dispositivo non riesce a registrare l'audio.");
        return;
      }
      const analizzatore = audio().createAnalyser();
      analizzatore.fftSize = 1024;
      sorgente = audio().createMediaStreamSource(flusso);
      sorgente.connect(analizzatore);
      const campioni = new Uint8Array(analizzatore.fftSize);
      const pezzi = [];
      registratore.ondataavailable = (e) => e.data.size && pezzi.push(e.data);

      // Riconoscimento del browser: solo per le parole in tempo reale sul computer.
      // Il riconoscimento del browser sente solo il microfono predefinito.
      if (Riconoscimento && !SU_TELEFONO && !dispositivo) {
        try {
          ric = new Riconoscimento();
          // Lingua automatica: il testo vero lo fa il server; le parole in tempo reale seguono il browser.
          ric.lang = { it: "it-IT", en: "en-US", es: "es-ES", fr: "fr-FR", de: "de-DE", pt: "pt-PT", ro: "ro-RO", sq: "sq-AL", pl: "pl-PL", uk: "uk-UA", ru: "ru-RU", nl: "nl-NL", tr: "tr-TR", ar: "ar-EG", zh: "zh-CN", ja: "ja-JP", hi: "hi-IN", bn: "bn-BD" }[lingua] || navigator.language || "it-IT";
          ric.interimResults = true;
          ric.continuous = true;
          ric.onresult = (e) => {
            dalBrowser = [...e.results].map((r) => r[0].transcript).join(" ").replace(/\s+/g, " ").trim();
            if (dalBrowser && !fermato) parole?.(dalBrowser);
          };
          ric.onerror = () => {};
          ric.start();
        } catch {
          ric = null;
        }
      }

      const inizio = performance.now();
      let rumore = 0.008;
      let parlato = false;
      let ultimoSuono = inizio;
      controllo = setInterval(() => {
        analizzatore.getByteTimeDomainData(campioni);
        let somma = 0;
        for (const v of campioni) { const x = (v - 128) / 128; somma += x * x; }
        const v = Math.sqrt(somma / campioni.length);
        const ora = performance.now();
        livello(Math.min(1, v * 7));
        // La soglia ha un tetto: se parli appena premi, la tua voce non diventa "rumore".
        const soglia = Math.min(0.045, Math.max(0.012, rumore * 2.2));
        if (v > soglia) { parlato = true; ultimoSuono = ora; }
        else rumore = rumore * 0.95 + v * 0.05;
        if ((parlato && ora - ultimoSuono > silenzio) || (!parlato && !dalBrowser && ora - inizio > attesa) || ora - inizio > 300000) comando.stop();
      }, 70);

      registratore.onstop = async () => {
        pulisci();
        if (annullato) return;
        if (!parlato && !dalBrowser) { fine(""); return; }
        chiuso();
        try {
          const testo = await trascrivi(pezzi, tipo, lingua); // l'unica richiesta di questa frase
          if (!annullato) fine(testo || dalBrowser);
        } catch (e) {
          if (annullato) return;
          if (dalBrowser) fine(dalBrowser);
          else errore(e.message);
        }
      };
      registratore.start(250);
    })();

    return comando;
  }

  window.JackAscolto = { avvia, suono, onde, sblocca: audio, rilascia };
})();
