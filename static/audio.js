// L'altoparlante di Jack: un solo <audio> per la sua voce in tutta l'app (conversazione a voce, «Leggi ad alta voce»,
// «Jack ti chiama», interprete). Uno solo perche':
// - su iPhone un audio che non parte da un tocco viene bloccato. Il lettore si sblocca dentro un tocco (sblocca(), che
//   suona un attimo di silenzio) e da li' in poi suona anche da solo, quando la voce arriva dal server;
// - suona una voce alla volta: quando parte Jack, ogni altro audio o video della pagina si mette in pausa; quando parte
//   un altro audio (un vocale, un video), e' Jack a mettersi in pausa;
// - la sfera e la Luce seguono la voce vera: livello() legge il volume di quello che suona in quel momento.
//
//   JackAudio.sblocca()             dentro un tocco, prima di qualunque await
//   JackAudio.suona(blob | url)     Promise che si risolve quando la voce finisce («fine»), viene fermata o sostituita
//                                   («fermato»), si rompe a meta' («errore») o la mette in pausa qualcun altro («pausa»:
//                                   il sistema, le cuffie, una telefonata, un altro audio). Rifiutata solo se l'audio non
//                                   puo' partire (NotAllowedError, formato sconosciuto, nessun suono dopo 10 secondi).
//   JackAudio.ferma() · pausa() · riprendi() · inCorso() · livello() (0..1) · avanzamento() ({ tempo, durata })
//   Evento window "jack-audio": detail { stato: "suona" | "pausa" | "fine" } (piu' sistema, motivo, ripresa).
(() => {
  "use strict";
  if (window.JackAudio) return;

  // Un decimo di secondo di silenzio (WAV costruito qui): serve solo a sbloccare il lettore dentro un tocco.
  const SILENZIO = (() => {
    const campioni = 800, b = new DataView(new ArrayBuffer(44 + campioni * 2));
    const scrivi = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
    scrivi(0, "RIFF"); b.setUint32(4, 36 + campioni * 2, true); scrivi(8, "WAVEfmt ");
    b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true);
    b.setUint32(24, 8000, true); b.setUint32(28, 16000, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true);
    scrivi(36, "data"); b.setUint32(40, campioni * 2, true);
    return URL.createObjectURL(new Blob([b], { type: "audio/wav" }));
  })();
  const ATTESA_PARTENZA = 10000; // se dopo 10 secondi non suona ancora niente, chi aspetta non resta appeso
  const MAX_COMPRESSO = 1.5 * 1024 * 1024; // oltre (piu' di 4 minuti di voce di riserva) non si decodifica: troppa memoria

  let el = null; // l'unico <audio> della voce di Jack, creato al primo uso
  // La voce in corso: { url, nostro (l'indirizzo l'ha creato questo file), blob, promessa, chiuso, partito, inPausa,
  // inviluppo (volume ogni 20 ms), durata, guardia }.
  let corrente = null;
  // Messa in pausa da fuori (il sistema, le cuffie, un altro audio): la sua promessa e' gia' risolta, ma riprendi()
  // la fa ripartire da dove era. { url, nostro, blob, tempo, inviluppo, durata }
  let sospeso = null;
  let ultimoStato = "fine";
  let rilascio = 0;
  let ultimoLivello = -1e9; // quando qualcuno ha chiesto il volume l'ultima volta (c'e' una sfera o una Luce da muovere)

  function lettore() {
    if (el) return el;
    el = document.createElement("audio");
    el.className = "jack-audio";
    el.setAttribute("playsinline", "");
    el.hidden = true;
    el.addEventListener("play", suPlay);
    el.addEventListener("playing", suPlaying);
    el.addEventListener("pause", suPausa);
    el.addEventListener("ended", suFine);
    el.addEventListener("error", suErrore);
    (document.body || document.documentElement).appendChild(el);
    return el;
  }

  function segnala(stato, extra) {
    ultimoStato = stato;
    window.dispatchEvent(new CustomEvent("jack-audio", { detail: { stato, ...extra } }));
  }

  function nuova(dati) {
    const r = { ...dati, chiuso: false, partito: false, inPausa: false, chiesto: !!dati.inviluppo, guardia: 0 };
    r.promessa = new Promise((si, no) => { r.risolvi = si; r.rifiuta = no; });
    return r;
  }

  const errore = (nome) => Object.assign(new Error(nome), { name: nome });
  const durataDi = (r) => r.durata || (el && Number.isFinite(el.duration) ? el.duration : 0);

  // Chiude la voce r: la promessa si risolve (o si rifiuta, se non e' mai partita) e chi aspettava va avanti.
  function chiudi(r, motivo, guasto) {
    if (!r || r.chiuso) return false;
    r.chiuso = true;
    clearTimeout(r.guardia);
    if (corrente === r) corrente = null;
    if (guasto) r.rifiuta(guasto); else r.risolvi(motivo);
    return true;
  }

  // Finita per davvero (finita, fermata, rotta): si libera l'indirizzo, se l'ha creato questo file, e lo si dice.
  // Sostituita da un'altra voce (zitta): per chi ascolta l'evento la voce continua, niente «fine» in mezzo.
  function termina(r, motivo, guasto, zitta) {
    if (!chiudi(r, motivo, guasto)) return;
    if (r.nostro) URL.revokeObjectURL(r.url);
    if (zitta) return;
    spegniComandi();
    segnala("fine", { motivo });
  }

  // La voce messa in pausa da fuori non si riprende piu' (ne parte un'altra, o ferma()).
  function scarta(s, zitta) {
    if (!s || s.scartata) return;
    s.scartata = true;
    if (sospeso === s) sospeso = null;
    if (s.nostro) URL.revokeObjectURL(s.url);
    if (zitta) return;
    spegniComandi();
    segnala("fine", { motivo: "fermato" });
  }

  // Qualcun altro l'ha messa in pausa: chi aspettava la fine va avanti («pausa») e non resta bloccato su «parla».
  function pausaEsterna(r) {
    if (!chiudi(r, "pausa")) return;
    sospeso = { url: r.url, nostro: r.nostro, blob: r.blob, tempo: el.currentTime || 0, inviluppo: r.inviluppo, durata: durataDi(r) };
    if (!el.paused) el.pause(); // dai comandi delle cuffie: la pausa la fa questo file
    statoComandi("paused"); // se e' partito un altro audio i comandi sono gia' passati a lui, e restano suoi
    segnala("pausa", { sistema: true });
  }

  function parti(r) {
    r.inPausa = false;
    clearTimeout(r.guardia);
    r.guardia = setTimeout(() => {
      if (corrente !== r || r.partito || r.inPausa) return;
      el.pause(); // se poi arrivasse, non suonerebbe per nessuno
      termina(r, "errore", errore("TimeoutError"));
    }, ATTESA_PARTENZA);
    let p;
    try {
      p = el.play();
    } catch (e) {
      termina(r, "errore", e);
      return;
    }
    if (!p || !p.then) return;
    p.then(() => { if (corrente === r && !r.chiuso) r.partito = true; }, (e) => {
      if (corrente !== r || r.chiuso) return; // gia' fermata o sostituita: non conta
      // Fermata prima di partire, ma non da questo file: come una pausa da fuori.
      if (e && e.name === "AbortError") { if (!r.inPausa) pausaEsterna(r); return; }
      termina(r, "errore", e);
    });
  }

  function suona(sorgente) {
    const a = lettore();
    clearTimeout(rilascio);
    let url = "", nostro = false, blob = null;
    if (sorgente instanceof Blob) { blob = sorgente; url = URL.createObjectURL(blob); nostro = true; }
    else if (sorgente) url = String(sorgente);
    if (!url) return Promise.reject(errore("NotSupportedError"));
    const prima = corrente, primaSospesa = sospeso;
    const r = nuova({ url, nostro, blob, inviluppo: null, durata: 0 });
    corrente = r;
    sospeso = null;
    latenzaQuando = -1e9;
    a.src = url;
    parti(r);
    // C'e' una sfera o una Luce che segue la voce: il volume si prepara subito, nei momenti liberi dopo il play.
    if (blob && performance.now() - ultimoLivello < 3000) { r.chiesto = true; inviluppoDi(r); }
    // Solo ora si chiude la voce di prima: chi aspettava la sua fine riceve «fermato».
    if (prima) termina(prima, "fermato", null, true);
    scarta(primaSospesa, true);
    return r.promessa;
  }

  function ferma() {
    clearTimeout(rilascio);
    const r = corrente, s = sospeso;
    if (el && !el.paused) el.pause();
    if (r) termina(r, "fermato");
    scarta(s);
    programmaRilascio();
  }

  // Pausa chiesta dall'app (per esempio il tasto della pillola): la promessa resta aperta, riprendi() continua.
  function pausa() {
    const r = corrente;
    if (!r || r.chiuso || r.inPausa) return false;
    r.inPausa = true;
    el.pause();
    statoComandi("paused");
    segnala("pausa", { sistema: false });
    return true;
  }

  // Dopo pausa(): la stessa voce continua (stessa promessa). Dopo una pausa da fuori: riparte da dove era, con una
  // promessa nuova. Mentre suona non cambia niente e restituisce la promessa di quello che suona.
  function riprendi() {
    const r = corrente;
    if (r && !r.chiuso) {
      if (r.inPausa) parti(r);
      return r.promessa;
    }
    const s = sospeso;
    if (!s) return Promise.resolve("fine");
    sospeso = null;
    const a = lettore();
    clearTimeout(rilascio);
    const n = nuova({ url: s.url, nostro: s.nostro, blob: s.blob, inviluppo: s.inviluppo, durata: s.durata, ripresa: true });
    corrente = n;
    if (a.getAttribute("src") !== s.url) {
      a.src = s.url;
      try { a.currentTime = s.tempo; } catch { /* riparte dall'inizio */ }
    }
    parti(n);
    return n.promessa;
  }

  function sblocca() {
    const a = lettore();
    // Sta gia' suonando (quindi e' sbloccato) o c'e' una voce da riprendere: il silenzio la cancellerebbe.
    if ((corrente && !corrente.chiuso) || sospeso) return;
    clearTimeout(rilascio);
    if (a.getAttribute("src") !== SILENZIO) a.src = SILENZIO;
    const p = a.play();
    if (p && p.catch) p.catch(() => {});
  }

  // A voce finita il file decodificato resta in memoria: poco dopo si torna al silenzio, se nel frattempo non e'
  // partito altro (tra una frase e l'altra la voce dopo arriva quasi sempre prima).
  function programmaRilascio() {
    clearTimeout(rilascio);
    rilascio = setTimeout(() => {
      if (!el || corrente || sospeso || !el.paused) return;
      if (el.getAttribute("src") !== SILENZIO) el.src = SILENZIO;
    }, 1000);
  }

  // --- Eventi del lettore -------------------------------------------------------------------------------------------
  // Una partenza voluta: una voce in corso, o il silenzio di sblocca().
  const voluta = () => (corrente && !corrente.chiuso && !corrente.inPausa) || (!corrente && !sospeso && el.getAttribute("src") === SILENZIO);

  function suPlay() {
    // Ripartito da solo (su iPhone, dopo una telefonata, a volte succede): nessuno aspetta piu' quella voce.
    if (!voluta()) el.pause();
  }

  function suPlaying() {
    const r = corrente;
    if (!r || r.chiuso || r.inPausa) return;
    r.partito = true;
    clearTimeout(r.guardia);
    ctVisto = -1;
    accendiComandi("playing");
    if (ultimoStato !== "suona") segnala("suona", r.ripresa ? { ripresa: true } : undefined);
  }

  function suPausa() {
    const r = corrente;
    // Le pause di questo file (pausa, ferma, il cambio di voce) e quella che precede «ended» non contano.
    if (!r || r.chiuso || r.inPausa || !r.partito || el.ended || !el.paused) return;
    pausaEsterna(r);
  }

  function suFine() {
    const r = corrente;
    if (!r || r.chiuso || !el.ended) return;
    termina(r, "fine");
    programmaRilascio();
  }

  function suErrore() {
    const r = corrente;
    if (!r || r.chiuso || !el.error) return;
    // A meta': la voce e' finita male, chi aspettava va avanti. Prima di partire: non puo' partire.
    if (r.partito) termina(r, "errore");
    else termina(r, "errore", errore({ 1: "AbortError", 2: "NetworkError", 3: "EncodingError" }[el.error.code] || "NotSupportedError"));
    programmaRilascio();
  }

  // Una voce alla volta: quando parte un audio o un video con il suono, gli altri si mettono in pausa. Restano fuori
  // quelli muti e le anteprime della fotocamera (srcObject), che non si sentono.
  const sonoro = (m) => m instanceof HTMLMediaElement && !m.muted && !m.srcObject && m.volume > 0;
  document.addEventListener("play", (e) => {
    const chi = e.target;
    if (!sonoro(chi)) return;
    if (chi === el) { if (!voluta()) return; }
    else spegniComandi(true); // i comandi del telefono passano a quell'audio
    for (const altro of document.querySelectorAll("audio, video")) {
      if (altro !== chi && !altro.paused && sonoro(altro)) altro.pause();
    }
  }, true);

  // --- Volume della voce che suona (la sfera, la Luce) --------------------------------------------------------------
  // currentTime non cambia a ogni fotogramma su tutti i browser: tra un cambio e l'altro si conta il tempo passato.
  let ctVisto = -1, ctQuando = 0;
  function posizione() {
    const ct = el.currentTime || 0, ora = performance.now();
    if (ct !== ctVisto || el.paused) { ctVisto = ct; ctQuando = ora; return ct; }
    return ct + Math.min(0.25, (ora - ctQuando) / 1000) * (el.playbackRate || 1);
  }
  // Quello che suona adesso esce dall'altoparlante un po' dopo: il ritardo dell'uscita del contesto audio condiviso,
  // se c'e' gia' e il browser lo dice. Qui non se ne crea uno e non lo si sveglia: terrebbe acceso l'audio del telefono.
  let latenza = 0, latenzaQuando = -1e9;
  function ritardo() {
    const ora = performance.now();
    if (ora - latenzaQuando > 500) {
      latenzaQuando = ora;
      let c = null;
      try { c = window.JackAscolto?.contesto?.() || null; } catch { /* nessun contesto: nessun ritardo */ }
      const l = c && c.state === "running" ? Number(c.outputLatency) || 0 : 0;
      latenza = Math.min(0.4, Math.max(0, l));
    }
    return latenza;
  }
  // Finche' il volume vero non e' pronto (o non c'e': un indirizzo, un telefono lento) un respiro che sembra parlato.
  const respiro = (t) => 0.5 + 0.5 * Math.sin(t * 7.3) * Math.sin(t * 2.9 + 1) * Math.sin(t * 1.3 + 2);

  // Da 0 a 1. indietro (facoltativo, in secondi): il volume di un attimo prima, per le barrette della Luce sfasate.
  function livello(indietro) {
    ultimoLivello = performance.now();
    const r = corrente;
    if (!r || r.chiuso || r.inPausa || !r.partito || !el || el.paused) return 0;
    if (!r.chiesto && r.blob) { r.chiesto = true; inviluppoDi(r); }
    const t = posizione() - ritardo() - (Number(indietro) || 0);
    if (t < 0) return 0;
    const v = r.inviluppo;
    if (v) { const i = Math.floor(t * 50); return i < v.length ? v[i] : 0; }
    return respiro(t);
  }

  function avanzamento() {
    const r = corrente;
    if (r && !r.chiuso && el) return { tempo: r.partito && !el.paused ? posizione() : el.currentTime || 0, durata: durataDi(r) };
    if (sospeso) return { tempo: sospeso.tempo, durata: sospeso.durata || 0 };
    return { tempo: 0, durata: 0 };
  }

  // --- Il volume vero, calcolato una volta per ogni audio --------------------------------------------------------------
  const libero = (fn, attesa) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: attesa }) : setTimeout(() => fn(null), 0));
  // Sui telefoni lenti (livello 0 del motore delle animazioni) niente decodifica: resta il respiro.
  const leggero = () => (window.JackAnima ? window.JackAnima.qualita === 0 : !!window.JACK_DISPOSITIVO_LEGGERO);
  const quattro = (dv, o) => String.fromCharCode(dv.getUint8(o), dv.getUint8(o + 1), dv.getUint8(o + 2), dv.getUint8(o + 3));

  // La voce scelta arriva in WAV (24 kHz, 16 bit, mono): i campioni si leggono dal blocco "data".
  function leggiWav(buf) {
    if (buf.byteLength < 44) return null;
    const dv = new DataView(buf);
    if (quattro(dv, 0) !== "RIFF" || quattro(dv, 8) !== "WAVE") return null;
    let p = 12, formato = 0, canali = 1, tasso = 0, bit = 0;
    while (p + 8 <= buf.byteLength) {
      const id = quattro(dv, p), dim = dv.getUint32(p + 4, true), corpo = p + 8;
      if (id === "fmt " && corpo + 16 <= buf.byteLength) {
        formato = dv.getUint16(corpo, true);
        canali = dv.getUint16(corpo + 2, true) || 1;
        tasso = dv.getUint32(corpo + 4, true);
        bit = dv.getUint16(corpo + 14, true);
      } else if (id === "data") {
        if ((formato !== 1 && formato !== 0xfffe) || bit !== 16 || !tasso) return null;
        const resto = buf.byteLength - corpo;
        const campioni = Math.floor((dim && dim <= resto ? dim : resto) / 2);
        const dati = corpo % 2 === 0 ? new Int16Array(buf, corpo, campioni) : new Int16Array(buf.slice(corpo, corpo + campioni * 2));
        return { dati, canali, tasso };
      }
      p = corpo + dim + (dim & 1);
    }
    return null;
  }

  // Volume (RMS) ogni 20 ms, cioe' 50 valori al secondo, a pezzi nei momenti liberi: il telefono non si blocca mai.
  function inviluppoAPezzi(dati, passo, tasso, scala, serve) {
    const finestra = Math.max(1, Math.round(tasso / 50));
    const fotogrammi = Math.floor(dati.length / passo);
    const n = Math.ceil(fotogrammi / finestra);
    const valori = new Float32Array(n);
    let i = 0;
    return new Promise((fatto) => {
      const lavora = (scadenza) => {
        if (!serve()) { fatto(null); return; }
        const fino = performance.now() + (scadenza && !scadenza.didTimeout ? Math.max(2, scadenza.timeRemaining()) : 6);
        for (; i < n; i++) {
          if ((i & 15) === 15 && performance.now() > fino) { libero(lavora, 200); return; }
          const da = i * finestra, a = Math.min(fotogrammi, da + finestra);
          let q = 0;
          for (let j = da * passo, f = a * passo; j < f; j += passo) { const v = dati[j]; q += v * v; }
          valori[i] = Math.sqrt(q / Math.max(1, a - da)) * scala;
        }
        fatto({ valori: normalizza(valori), durata: fotogrammi / tasso });
      };
      libero(lavora, 200);
    });
  }

  // Normalizzato al 95° percentile (un picco isolato non schiaccia tutto il resto), con gamma 0,7.
  function normalizza(v) {
    const n = v.length;
    if (!n) return v;
    const ordinati = Float32Array.from(v).sort();
    const p95 = ordinati[Math.floor((n - 1) * 0.95)];
    if (!(p95 > 0.0005)) return v.fill(0);
    for (let i = 0; i < n; i++) v[i] = Math.pow(Math.min(1, v[i] / p95), 0.7);
    return v;
  }

  // La voce di riserva arriva in mp3: si decodifica a parte (OfflineAudioContext), sempre in un momento libero.
  function inviluppoCompresso(buf, serve) {
    const C = window.OfflineAudioContext || window.webkitOfflineAudioContext;
    if (!C || leggero()) return Promise.resolve(null);
    return new Promise((fatto) => {
      libero(() => {
        if (!serve() || leggero()) { fatto(null); return; }
        let ac = null;
        for (const tasso of [8000, 22050]) {
          try { ac = new C(1, 1, tasso); break; } catch { /* questo browser vuole un altro tasso */ }
        }
        if (!ac) { fatto(null); return; }
        const decodificato = (b) => inviluppoAPezzi(b.getChannelData(0), 1, b.sampleRate, 1, serve).then(fatto);
        try {
          const r = ac.decodeAudioData(buf, decodificato, () => fatto(null));
          if (r && r.catch) r.catch(() => fatto(null));
        } catch {
          fatto(null);
        }
      }, 1000);
    });
  }

  const inviluppi = new WeakMap(); // Blob -> Promise<{ valori, durata } | null>: lo stesso audio si calcola una volta
  function inviluppoDi(r) {
    const blob = r.blob;
    let lavoro = inviluppi.get(blob);
    if (!lavoro) {
      const serve = () => (corrente && !corrente.chiuso && corrente.blob === blob) || (sospeso && sospeso.blob === blob);
      lavoro = (blob.arrayBuffer ? blob.arrayBuffer() : new Response(blob).arrayBuffer()).then((buf) => {
        const w = leggiWav(buf);
        if (w) return inviluppoAPezzi(w.dati, w.canali, w.tasso, 1 / 32768, serve);
        return blob.size <= MAX_COMPRESSO ? inviluppoCompresso(buf, serve) : null;
      }).catch(() => null);
      inviluppi.set(blob, lavoro);
      lavoro.then((x) => { if (!x) inviluppi.delete(blob); }); // interrotto o non riuscito: la prossima volta si riprova
    }
    lavoro.then((x) => {
      if (!x) return;
      if (!r.chiuso) { r.inviluppo = x.valori; r.durata = r.durata || x.durata; }
      if (sospeso && sospeso.blob === blob) { sospeso.inviluppo = x.valori; sospeso.durata = sospeso.durata || x.durata; }
    });
  }

  // --- Comandi del telefono bloccato e delle cuffie (Media Session) ---------------------------------------------------
  const sessione = "mediaSession" in navigator ? navigator.mediaSession : null;
  let comandiAccesi = false, spegnimento = 0;
  function gestore(azione, fn) {
    try { sessione.setActionHandler(azione, fn); } catch { /* questo browser non ha quel comando */ }
  }
  function accendiComandi(stato) {
    if (!sessione) return;
    clearTimeout(spegnimento);
    try {
      if (!comandiAccesi) {
        comandiAccesi = true;
        if (window.MediaMetadata) {
          sessione.metadata = new MediaMetadata({ title: "Jack", artwork: [{ src: "/static/icons/jack-192.png", sizes: "192x192", type: "image/png" }] });
        }
        gestore("play", () => { riprendi().catch(() => {}); });
        // Pausa o stop dalle cuffie o dal telefono bloccato: come una pausa del sistema (chi aspetta va avanti e non passa
        // da solo alla frase dopo). Con pausa i comandi restano per riprendere, con stop spariscono.
        gestore("pause", () => { const r = corrente; if (r && !r.chiuso && !r.inPausa) pausaEsterna(r); });
        gestore("stop", () => { const r = corrente; if (r && !r.chiuso) pausaEsterna(r); spegniComandi(true); });
      }
      sessione.playbackState = stato;
    } catch { /* senza comandi la voce suona lo stesso */ }
  }
  function statoComandi(stato) {
    if (!sessione || !comandiAccesi) return;
    try { sessione.playbackState = stato; } catch { /* niente da aggiornare */ }
  }
  // Finita la voce i comandi spariscono, ma con un attimo di calma: tra una frase e l'altra non devono lampeggiare.
  function spegniComandi(subito) {
    if (!sessione || !comandiAccesi) return;
    clearTimeout(spegnimento);
    const spegni = () => {
      if (!subito && ((corrente && !corrente.chiuso) || sospeso)) return;
      comandiAccesi = false;
      try {
        for (const azione of ["play", "pause", "stop"]) gestore(azione, null);
        sessione.metadata = null;
        sessione.playbackState = "none";
      } catch { /* niente da spegnere */ }
    };
    if (subito) spegni();
    else spegnimento = setTimeout(spegni, 1000);
  }

  window.JackAudio = {
    sblocca,
    suona,
    ferma,
    pausa,
    riprendi,
    inCorso: () => !!(corrente && !corrente.chiuso),
    livello,
    avanzamento,
  };
})();
