// Conversazione vocale con Jack: parli, Jack risponde a voce, e si ricomincia da solo.
//
// - Ascolto: vedi ascolto.js (parole mentre parli, si ferma quando smetti).
// - Voce: Jack comincia a parlare mentre sta ancora scrivendo. La risposta arriva a pezzi
//   (evento "jack-pezzo" da chat.js), si divide in frasi e ogni frase diventa un mp3
//   (/api/voce/parla) preparato mentre suona la precedente.
// - Un solo lettore audio, sbloccato al primo tocco: su iPhone l'audio che non parte da
//   un tocco viene bloccato, ed era per questo che Jack a volte non parlava.
// - Sullo schermo niente testo, solo i puntini; domande e risposte restano scritte in chat.

(function () {
  "use strict";

  const btn = document.getElementById("btn-voce");
  if (!btn) return;

  const leggero = !!window.JACK_DISPOSITIVO_LEGGERO;
  // Un decimo di secondo di silenzio (WAV costruito qui): serve solo a sbloccare l'audio.
  const SILENZIO = (() => {
    const campioni = 800, b = new DataView(new ArrayBuffer(44 + campioni * 2));
    const scrivi = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
    scrivi(0, "RIFF"); b.setUint32(4, 36 + campioni * 2, true); scrivi(8, "WAVEfmt ");
    b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true);
    b.setUint32(24, 8000, true); b.setUint32(28, 16000, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true);
    scrivi(36, "data"); b.setUint32(40, campioni * 2, true);
    return URL.createObjectURL(new Blob([b], { type: "audio/wav" }));
  })();

  let stato = "spento"; // spento | ascolto | pensa | parla | pausa
  let turno = 0; // ogni domanda ha il suo numero: l'audio di un turno vecchio non parla piu'
  let lettore = null;
  let ascolto = null;
  let voci = null;
  let vocePref = null;
  let velocitaPref = "normale";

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
      <i></i><i></i><i></i><i></i>
    </button>
    <p class="voce-stato" aria-live="polite">Parla pure</p>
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
      parla: "Tocca per interrompere",
      pausa: "In pausa: tocca per parlare",
    }[nuovo] || "";
    if (nuovo === "parla") ascoltaSeMiInterrompe();
    else smettiDiControllare();
    aggiornaRichiamo();
  }

  // --- Interrompere Jack parlandogli sopra (si accende in Impostazioni) -----------------------
  const CH_INTERROMPI = "jack_voce_interrompi";
  const CH_CHIAMA = "jack_voce_chiama";
  let controlloVoce = null; // {annulla()}

  function smettiDiControllare() {
    controlloVoce?.annulla();
    controlloVoce = null;
  }

  async function ascoltaSeMiInterrompe() {
    if (localStorage.getItem(CH_INTERROMPI) !== "1" || controlloVoce) return;
    let annullato = false;
    let flusso = null;
    let contesto = null;
    let timer = null;
    const mio = (controlloVoce = {
      annulla() {
        annullato = true;
        clearInterval(timer);
        flusso?.getTracks().forEach((t) => t.stop());
        contesto?.close().catch(() => {});
      },
    });
    try {
      // La cancellazione dell'eco toglie (quasi tutta) la voce di Jack da quello che si sente.
      flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: false } });
    } catch {
      return;
    }
    if (annullato || controlloVoce !== mio) { flusso.getTracks().forEach((t) => t.stop()); return; }
    contesto = new (window.AudioContext || window.webkitAudioContext)();
    const analisi = contesto.createAnalyser();
    analisi.fftSize = 1024;
    contesto.createMediaStreamSource(flusso).connect(analisi);
    const campioni = new Uint8Array(analisi.fftSize);
    let fondo = 0.01;
    let giri = 0;
    let sopra = 0;
    timer = setInterval(() => {
      analisi.getByteTimeDomainData(campioni);
      let somma = 0;
      for (const v of campioni) { const x = (v - 128) / 128; somma += x * x; }
      const v = Math.sqrt(somma / campioni.length);
      // I primi 600 ms servono a misurare quanto resta dell'eco di Jack e del rumore di casa.
      if (++giri <= 10) { fondo = Math.max(fondo, v); return; }
      sopra = v > Math.max(0.07, fondo * 2.5) ? sopra + 1 : 0;
      if (sopra >= 5 && stato === "parla") { smettiDiControllare(); ascolta(); } // circa 0,3 s di voce continua
    }, 60);
  }

  // --- «Ehi Jack» per aprire la voce senza toccare (solo sul computer) ---------------------------
  const Riconoscimento = window.SpeechRecognition || window.webkitSpeechRecognition;
  const SU_TELEFONO = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  let richiamo = null;
  let microfonoOccupato = false;

  function richiamoServe() {
    return !!Riconoscimento && !SU_TELEFONO && localStorage.getItem(CH_CHIAMA) === "1" && stato === "spento" && !document.hidden && !microfonoOccupato;
  }

  function aggiornaRichiamo() {
    if (!richiamoServe()) {
      if (richiamo) { const r = richiamo; richiamo = null; r.onend = r.onresult = null; try { r.abort(); } catch { /* gia' fermo */ } }
      return;
    }
    if (richiamo) return;
    const r = (richiamo = new Riconoscimento());
    r.lang = "it-IT";
    r.continuous = true;
    r.interimResults = true;
    r.onresult = (e) => {
      const detto = [...e.results].slice(e.resultIndex).map((x) => x[0].transcript).join(" ");
      if (/\b(ehi|hey|ei|ok|okay)[\s,]+(jack|jeff|giac|gek)\b/i.test(detto)) apri();
    };
    r.onerror = (e) => { if (e.error === "not-allowed" || e.error === "service-not-allowed") localStorage.setItem(CH_CHIAMA, "0"); };
    r.onend = () => { richiamo = null; setTimeout(aggiornaRichiamo, 800); }; // il browser lo chiude ogni tanto
    try { r.start(); } catch { richiamo = null; }
  }

  // --- Voci -----------------------------------------------------------------------------
  async function caricaVoci() {
    if (voci) return voci;
    try {
      const [rv, rp] = await Promise.all([fetch("/api/voce/voci"), fetch("/api/preferenze")]);
      voci = (await rv.json()).voci || [];
      const prefs = (await rp.json()).preferenze || {};
      vocePref = prefs.voce || voci[0]?.id;
      velocitaPref = prefs.velocita_voce || "normale";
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
      b.addEventListener("click", () => {
        vocePref = v.id;
        aggiornaPill();
        for (const x of elenco.children) x.classList.toggle("selezionata", x === b);
        fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ voce: v.id }) });
        anteprima(v.id);
      });
      return b;
    }));
    elenco.hidden = !elenco.hidden;
  }

  // --- Audio ------------------------------------------------------------------------------
  function sbloccaAudio() {
    // Chiamata dentro un tocco: da qui in poi questo lettore puo' suonare anche da solo.
    if (!lettore) {
      lettore = new Audio();
      lettore.setAttribute("playsinline", "");
    }
    lettore.src = SILENZIO;
    lettore.play().catch(() => {});
  }

  function fermaAudio() {
    if (!lettore) return;
    lettore.onended = lettore.onerror = lettore.onpause = null;
    lettore.pause();
    if (lettore.src.startsWith("blob:") && lettore.src !== SILENZIO) URL.revokeObjectURL(lettore.src);
  }

  async function mp3(testo) {
    const r = await fetch("/api/voce/parla", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ testo, voce: vocePref, velocita: velocitaPref }),
    });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Voce non disponibile.");
    return r.blob();
  }

  function suona(blob) {
    return new Promise((fatto) => {
      fermaAudio();
      lettore.src = URL.createObjectURL(blob);
      const fine = () => { lettore.onended = lettore.onerror = null; fatto(); };
      lettore.onended = fine;
      lettore.onerror = fine;
      lettore.play().catch(fine);
    });
  }

  // La prova di una voce e' un file gia' pronto: parte subito.
  function suonaFile(indirizzo) {
    return new Promise((fatto) => {
      fermaAudio();
      lettore.src = indirizzo;
      const fine = () => { lettore.onended = lettore.onerror = null; fatto(); };
      lettore.onended = lettore.onerror = fine;
      lettore.play().catch(fine);
    });
  }

  async function anteprima(voce) {
    fermaAudio();
    lettore.src = `/static/voci/${voce}.mp3?v=2`;
    lettore.play().catch(() => {});
  }

  // --- Risposta letta a frasi --------------------------------------------------------------
  // tutto: il testo arrivato finora; letto: fin dove e' gia' stato diviso in frasi.
  let risposta = null;

  // Se Jack deve cercare qualcosa lo dice subito, invece di restare muto.
  const ATTESA_PRIMA_DI_AVVISARE = 1800;
  function avvisaSeTarda(r) {
    setTimeout(() => {
      if (r !== risposta || r.turno !== turno || stato !== "pensa" || r.detto || r.frasi.length) return;
      r.avviso = suonaFile(`/static/voci/${vocePref}-attimo.mp3?v=2`);
    }, ATTESA_PRIMA_DI_AVVISARE);
  }

  function nuovaRisposta() {
    risposta = { turno, tutto: "", letto: 0, codice: false, frasi: [], finita: false, inCorso: false, avvisa: null, detto: false };
  }

  // Divide il testo in frasi da leggere, saltando i blocchi di codice.
  function estraiFrasi(finale) {
    const r = risposta;
    let resto = r.tutto.slice(r.letto);
    const nuove = [];
    while (resto) {
      if (r.codice) {
        const chiusura = resto.indexOf("```");
        if (chiusura < 0) { if (finale) { r.letto += resto.length; resto = ""; } break; }
        r.codice = false;
        r.letto += chiusura + 3;
        resto = resto.slice(chiusura + 3);
        continue;
      }
      const apertura = resto.indexOf("```");
      const zona = apertura >= 0 ? resto.slice(0, apertura) : resto;
      // Fine frase: punto, ! ? … seguiti da spazio, oppure un a capo. Il primo pezzo si taglia
      // anche alla virgola (per parlare subito), i successivi si raggruppano (meno richieste).
      const primo = !r.frasi.length && !r.detto && !nuove.length;
      const minimo = primo ? 6 : 60;
      let taglio = -1;
      const re = primo ? /[.!?…:;,](?=\s)|\n+/g : /[.!?…:;](?=\s)|\n+/g;
      let m;
      while ((m = re.exec(zona))) {
        const fine = m.index + m[0].length;
        if (fine >= minimo) { taglio = fine; break; }
      }
      if (taglio < 0 && apertura >= 0) taglio = apertura;
      if (taglio < 0 && finale) taglio = zona.length;
      if (taglio < 0) break;
      const frase = zona.slice(0, taglio).trim();
      if (frase) nuove.push(frase);
      r.letto += taglio;
      resto = resto.slice(taglio);
      if (apertura >= 0 && taglio === apertura) {
        r.codice = true;
        r.letto += 3;
        resto = resto.slice(3);
        nuove.push("Il codice te l'ho scritto in chat.");
      }
    }
    for (const f of nuove) if (/[\p{L}\p{N}]/u.test(f)) r.frasi.push({ testo: f, audio: null });
    if (finale) r.finita = true;
    if (r.avvisa) { const a = r.avvisa; r.avvisa = null; a(); }
    if (!r.inCorso && r.frasi.length) leggiRisposta(r);
  }

  async function leggiRisposta(r) {
    r.inCorso = true;
    const prepara = (f) => { if (f && !f.audio) f.audio = mp3(f.testo).catch((e) => e); };
    while (r.turno === turno && stato !== "spento") {
      if (!r.frasi.length) {
        if (r.finita) break;
        await new Promise((ok) => { r.avvisa = ok; });
        continue;
      }
      const frase = r.frasi.shift();
      prepara(frase);
      prepara(r.frasi[0]); // la prossima si prepara mentre suona questa
      const audio = await frase.audio;
      if (r.turno !== turno || stato === "spento") return;
      if (audio instanceof Error) { sottotitolo.textContent = audio.message; continue; }
      await r.avviso; // non si parla sopra «un attimo»
      if (r.turno !== turno || stato === "spento") return;
      imposta("parla");
      r.detto = true;
      await suona(audio);
    }
    r.inCorso = false;
    if (r.turno !== turno || stato === "spento") return;
    if (!r.detto) {
      imposta("pausa", "Non sono riuscito a risponderti a voce: tocca e riprova.");
      return;
    }
    ascolta();
  }

  window.addEventListener("jack-pezzo", (e) => {
    if (!risposta || stato === "spento" || risposta.turno !== turno) return;
    risposta.tutto += e.detail || "";
    estraiFrasi(false);
  });
  window.addEventListener("jack-pezzo-reset", () => {
    // Jack ricomincia la risposta (ha cambiato servizio AI): si riparte da capo, in silenzio.
    if (!risposta || risposta.turno !== turno) return;
    if (!risposta.detto && !risposta.letto) { risposta.tutto = ""; return; } // non aveva ancora detto niente
    fermaAudio();
    turno += 1;
    nuovaRisposta();
    imposta("pensa");
  });
  window.addEventListener("jack-risposta", (e) => {
    if (!risposta || stato === "spento" || risposta.turno !== turno) return;
    // Se il testo non e' arrivato a pezzi (o era diverso), si legge quello finale.
    if (!risposta.tutto.trim()) risposta.tutto = e.detail || "";
    estraiFrasi(true);
  });
  window.addEventListener("jack-invio-finito", () => {
    setTimeout(() => {
      if (!risposta || stato === "spento" || risposta.turno !== turno || risposta.finita) return;
      // Nessuna risposta normale (errore, conferma da dare, Stop): si legge quello che c'e'.
      estraiFrasi(true);
      if (!risposta.frasi.length && !risposta.inCorso && !risposta.detto) {
        imposta("pausa", "Qualcosa non ha funzionato: guarda la chat, poi tocca i puntini.");
      }
    }, 400);
  });

  // --- Ascoltare (vedi ascolto.js) ----------------------------------------------------------
  async function ascolta() {
    fermaAudio();
    smettiDiAscoltare();
    turno += 1;
    const mio = turno;
    risposta = null;
    sottotitolo.textContent = "";
    imposta("ascolto");
    window.JackAscolto.suono(true);
    ascolto = window.JackAscolto.avvia({
      silenzio: 950, // con meno ti tagliava la frase a meta'
      chiuso() {
        if (mio !== turno || stato !== "ascolto") return;
        window.JackAscolto.suono(false);
        el.style.setProperty("--livello", "0");
        imposta("pensa");
      },
      livello(v) {
        el.style.setProperty("--livello", v.toFixed(3));
      },
      fine(testo) {
        if (mio !== turno || (stato !== "ascolto" && stato !== "pensa")) return;
        ascolto = null;
        if (testo) invia(testo);
        else imposta("pausa", "Non ti ho sentito: tocca e riprova.");
      },
      errore(messaggio) {
        if (mio !== turno) return;
        ascolto = null;
        imposta("pausa", messaggio);
      },
    });
  }

  function smettiDiAscoltare() {
    el.style.setProperty("--livello", "0");
    ascolto?.annulla();
    ascolto = null;
  }

  // --- Domanda e risposta ------------------------------------------------------------------
  function invia(testo) {
    smettiDiAscoltare();
    turno += 1;
    nuovaRisposta();
    imposta("pensa");
    avvisaSeTarda(risposta);
    window.inviaMessaggioJack(testo, { vocale: true });
  }

  // --- Apri / chiudi -----------------------------------------------------------------------
  function apri() {
    el.hidden = false;
    elenco.hidden = true;
    document.body.classList.add("voce-attiva");
    window.JACK_VOCE_ATTIVA = true;
    sbloccaAudio();
    window.JackAscolto.sblocca();
    caricaVoci();
    ascolta();
  }

  function chiudi() {
    turno += 1;
    risposta = null;
    imposta("spento", "");
    smettiDiAscoltare();
    fermaAudio();
    el.hidden = true;
    document.body.classList.remove("voce-attiva");
    window.JACK_VOCE_ATTIVA = false;
  }

  el.addEventListener("click", (e) => {
    const azione = e.target.closest("[data-azione]")?.dataset.azione;
    if (azione === "chiudi") chiudi();
    else if (azione === "voci") apriElencoVoci();
    else if (azione === "muto") {
      if (stato === "ascolto") { smettiDiAscoltare(); imposta("pausa"); }
      else if (stato === "parla" || stato === "pensa") { turno += 1; fermaAudio(); imposta("pausa"); }
      else if (stato === "pausa") { sbloccaAudio(); ascolta(); }
    } else if (azione === "sfera") {
      elenco.hidden = true;
      sbloccaAudio();
      if (stato === "parla") ascolta(); // interrompi Jack e parla tu
      else if (stato === "ascolto") {
        // Tocco mentre ascolto: "ho finito di parlare".
        ascolto?.stop();
      } else if (stato === "pausa") ascolta();
    }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !el.hidden) chiudi(); });
  btn.addEventListener("click", apri);
  window.addEventListener("jack-microfono", (e) => { microfonoOccupato = !!e.detail; aggiornaRichiamo(); });
  window.addEventListener("jack-voce-opzioni", aggiornaRichiamo);
  document.addEventListener("visibilitychange", aggiornaRichiamo);
  aggiornaRichiamo();
})();
