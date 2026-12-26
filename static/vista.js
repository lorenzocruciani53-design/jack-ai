// «Jack guarda dal vivo»: la fotocamera a tutto schermo e si parla con Jack mentre guarda.
// - Chiedi: parli, Jack guarda l'inquadratura di quel momento e risponde a voce (poi riascolta da solo).
// - Rumore: registra 8 secondi di suono (senza filtri anti-rumore) e Jack dice cosa può essere.
// - Scrivi in aria: muovi il dito o la penna davanti alla fotocamera (o scegli un video) e Jack legge cosa
//   hai scritto. Il movimento della mano lo segue MediaPipe, nel telefono: niente video mandato in giro,
//   solo il disegno finale. MediaPipe si scarica solo la prima volta che si usa.
// Tutto finisce in una chat «Dal vivo»: chiudendo, la si ritrova aperta.
(() => {
  const MP = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14";
  const MODELLO_MANO = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
  const SECONDI_RUMORE = 8;
  const ICONE = {
    chiudi: '<path d="M18 6 6 18M6 6l12 12"/>',
    gira: '<path d="M20 11a8 8 0 0 0-14.9-3M4 4v4h4M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    onde: '<path d="M2 12h2M6 8v8M10 5v14M14 8v8M18 10v4M22 12h0"/>',
    penna: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    video: '<polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>',
    cestino: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>',
    invia: '<path d="M12 19V5M5 12l7-7 7 7"/>',
  };
  const svg = (n) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONE[n]}</svg>`;
  const crea = (tag, classe, testo) => { const e = document.createElement(tag); if (classe) e.className = classe; if (testo) e.textContent = testo; return e; };
  const bottone = (classe, etichetta, icona, testo) => {
    const b = crea("button", classe);
    b.type = "button";
    b.setAttribute("aria-label", etichetta);
    b.title = etichetta;
    b.innerHTML = svg(icona) + (testo ? `<span>${testo}</span>` : "");
    return b;
  };
  // Il testo da leggere ad alta voce: niente simboli del markdown, link, codice.
  const parlabile = (t) => t.replace(/```[\s\S]*?```/g, " ").replace(/!\[[^\]]*\]\([^)]*\)/g, "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/[*_#>`|~]+/g, "").replace(/\n{2,}/g, ". ").replace(/\s+/g, " ").trim();

  let aperta = null;

  function apri() {
    if (aperta) return;
    if (!navigator.mediaDevices?.getUserMedia) return window.avviso?.("Questo dispositivo non lascia usare la fotocamera dalla pagina: aggiorna il browser o usa l'app.");
    aperta = costruisci();
  }

  function costruisci() {
    const dlg = crea("dialog", "vista");
    dlg.setAttribute("aria-label", "Jack guarda dal vivo");
    const video = crea("video", "vista-video");
    video.muted = true; video.playsInline = true; video.autoplay = true;
    const tela = crea("canvas", "vista-tela"); // la scrittura in aria, sopra il video
    const chiudi = bottone("cam-tondo vista-chiudi", "Chiudi", "chiudi");
    const gira = bottone("cam-tondo vista-gira", "Cambia fotocamera", "gira");
    const stato = crea("div", "vista-stato", "Inquadra e chiedi");
    const risposta = crea("div", "vista-risposta");
    risposta.hidden = true;
    risposta.setAttribute("aria-live", "polite");
    const rumore = bottone("vista-btn", "Fai sentire un rumore", "onde", "Rumore");
    const chiedi = bottone("vista-mic", "Parla con Jack", "mic");
    const aria = bottone("vista-btn", "Scrivi in aria", "penna", "Scrivi");
    const comandi = crea("div", "vista-comandi");
    comandi.append(rumore, chiedi, aria);
    // Comandi della scrittura in aria
    const comandiAria = crea("div", "vista-comandi vista-comandi-aria");
    comandiAria.hidden = true;
    const daVideo = bottone("vista-btn", "Da un video", "video", "Da video");
    const leggi = bottone("vista-mic", "Fai leggere a Jack", "invia");
    const cancella = bottone("vista-btn", "Ricomincia", "cestino", "Cancella");
    comandiAria.append(daVideo, leggi, cancella);
    dlg.append(video, tela, chiudi, gira, stato, risposta, comandi, comandiAria);
    document.body.append(dlg);
    dlg.show();
    dlg.tabIndex = -1;
    dlg.focus({ preventScroll: true }); // niente contorno acceso sulla X all'apertura
    document.body.classList.add("vista-aperta");

    let flusso = null;
    let fronte = false;
    let conv = "";
    let ascolto = null;
    let lettore = null;
    let inCorso = null;    // la richiesta a Jack in corso (AbortController)
    let continua = true;   // dopo la risposta riascolta da solo
    let chiusa = false;
    let modoAria = false;

    const mostraStato = (t) => { stato.textContent = t; stato.hidden = !t; };

    // Due tocchi veloci su «Cambia fotocamera» (o la chiusura mentre si accende) fanno arrivare
    // piu' fotocamere: tiene solo l'ultima, le altre si spengono subito.
    let accensioni = 0;
    async function accendi() {
      const mia = ++accensioni;
      flusso?.getTracks().forEach((t) => t.stop());
      flusso = null;
      let nuovo;
      try {
        nuovo = await navigator.mediaDevices.getUserMedia({ video: { facingMode: fronte ? "user" : "environment", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
      } catch {
        if (!chiusa && mia === accensioni) mostraStato("Serve il permesso della fotocamera: consentilo e riprova.");
        return;
      }
      if (chiusa || mia !== accensioni) return nuovo.getTracks().forEach((t) => t.stop());
      flusso = nuovo;
      video.srcObject = flusso;
      video.classList.toggle("specchio", fronte);
      tela.classList.toggle("specchio", fronte);
    }

    // L'inquadratura di adesso, rimpicciolita: basta e avanza per farla guardare a Jack.
    function scatto(lato = 1024) {
      if (!video.videoWidth) return Promise.resolve(null);
      const k = Math.min(1, lato / Math.max(video.videoWidth, video.videoHeight));
      const c = crea("canvas");
      c.width = Math.round(video.videoWidth * k); c.height = Math.round(video.videoHeight * k);
      c.getContext("2d").drawImage(video, 0, 0, c.width, c.height);
      return new Promise((ok) => c.toBlob((b) => ok(b && new File([b], "dal-vivo.jpg", { type: "image/jpeg" })), "image/jpeg", 0.82));
    }

    function fermaVoce() {
      if (lettore) { lettore.onended = lettore.onerror = null; lettore.pause(); URL.revokeObjectURL(lettore.src); lettore = null; }
    }

    async function parla(testo) {
      const frase = parlabile(testo).slice(0, 900);
      if (!frase || chiusa) return;
      try {
        const r = await fetch("/api/voce/parla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo: frase }) });
        if (!r.ok || chiusa) return;
        const blob = await r.blob();
        if (chiusa) return;
        await new Promise((fatto) => {
          fermaVoce();
          lettore = new Audio(URL.createObjectURL(blob));
          lettore.onended = lettore.onerror = fatto;
          lettore.play().catch(fatto);
        });
      } catch { /* senza voce resta il testo sullo schermo */ }
    }

    // Manda a Jack testo + allegati, come la chat (stessa coda, crediti e memoria), e mostra la risposta.
    async function manda(testo, files) {
      inCorso?.abort();
      fermaVoce();
      const controllo = new AbortController();
      inCorso = controllo;
      const corpo = new FormData();
      corpo.append("message", testo);
      corpo.append("conversation_id", conv);
      corpo.append("stream", "1");
      corpo.append("vocale", "1");
      corpo.append("id_invio", Math.random().toString(36).slice(2));
      if (window.JACK_PAGINA) corpo.append("pagina", window.JACK_PAGINA); // la chat sotto non la ridisegna in diretta
      for (const f of files) if (f) corpo.append("file", f);
      let scritto = "";
      risposta.hidden = false;
      risposta.textContent = "";
      risposta.classList.add("attesa");
      mostraStato("Jack guarda");
      try {
        const r = await fetch("/api/chat", { method: "POST", body: corpo, signal: controllo.signal });
        let fine = null;
        if ((r.headers.get("content-type") || "").startsWith("text/event-stream")) {
          const lettura = r.body.getReader();
          const dec = new TextDecoder();
          let resto = "";
          for (;;) {
            const { done, value } = await lettura.read();
            if (done) break;
            resto += dec.decode(value, { stream: true });
            let i;
            while ((i = resto.indexOf("\n\n")) >= 0) {
              const blocco = resto.slice(0, i);
              resto = resto.slice(i + 2);
              if (!blocco.startsWith("data:")) continue;
              let e;
              try { e = JSON.parse(blocco.slice(5)); } catch { continue; }
              if (e.t === "conv" && !conv) conv = e.d;
              else if (e.t === "stato") mostraStato(String(e.d).slice(0, 80));
              else if (e.t === "testo") { scritto += e.d; risposta.classList.remove("attesa"); risposta.textContent = parlabile(scritto); risposta.scrollTop = risposta.scrollHeight; }
              else if (e.t === "reset") scritto = "";
              else if (e.t === "fine") fine = e.d;
            }
          }
          if (fine && fine.status >= 400) throw new Error(fine.corpo?.error || "Non sono riuscito a rispondere.");
          if (fine?.corpo?.conversation_id) conv = fine.corpo.conversation_id;
          if (fine?.corpo?.reply) scritto = fine.corpo.reply;
        } else {
          const d = await r.json().catch(() => ({}));
          if (!r.ok) throw new Error(d.error || "Non sono riuscito a rispondere.");
          conv = d.conversation_id || conv;
          scritto = d.reply || "";
        }
        if (inCorso !== controllo || chiusa) return;
        inCorso = null;
        risposta.classList.remove("attesa");
        risposta.textContent = parlabile(scritto) || "…";
        mostraStato("");
        await parla(scritto);
        if (continua && !chiusa && !modoAria) ascolta();
        else mostraStato(modoAria ? "Scrivi nell'aria, poi tocca la freccia" : "Tocca il microfono per parlare");
      } catch (e) {
        if (controllo.signal.aborted || chiusa) return;
        inCorso = null;
        risposta.classList.remove("attesa");
        risposta.textContent = e.message || "Non sono riuscito a rispondere.";
        mostraStato("Tocca il microfono per riprovare");
      }
    }

    // Ascolta una domanda; quando smetti di parlare la manda con l'inquadratura di quel momento.
    function ascolta() {
      if (ascolto || chiusa || !window.JackAscolto) return;
      fermaVoce();
      continua = true;
      chiedi.classList.add("attivo");
      mostraStato("Ti ascolto");
      ascolto = window.JackAscolto.avvia({
        lingua: "it",
        attesa: 12000,
        continua: true,
        parole: (t) => t && mostraStato(t),
        fine: async (testo) => {
          ascolto = null;
          chiedi.classList.remove("attivo");
          if (chiusa) return;
          if (!testo) { continua = false; return mostraStato("Tocca il microfono per parlare"); }
          const foto = await scatto();
          manda(foto ? testo + "\n\n(Te lo chiedo inquadrando con la fotocamera: guarda la foto di questo momento.)" : testo, [foto]);
        },
        errore: (m) => { ascolto = null; chiedi.classList.remove("attivo"); mostraStato(m); },
      });
    }

    chiedi.addEventListener("click", () => {
      if (ascolto) { ascolto.stop(); return; }            // «ho finito di parlare»
      if (lettore || inCorso) {                            // interrompe Jack e torna ad ascoltare
        fermaVoce(); inCorso?.abort(); inCorso = null;
      }
      ascolta();
    });

    let regRumore = null; // la registrazione del rumore in corso: si ferma anche chiudendo
    // Rumore: il suono così com'è (senza filtri che lo pulirebbero) + una foto di cosa fa rumore.
    rumore.addEventListener("click", async () => {
      if (rumore.disabled) return;
      ascolto?.annulla(); ascolto = null; chiedi.classList.remove("attivo");
      fermaVoce(); continua = false;
      rumore.disabled = true; // subito: due tocchi veloci aprivano due microfoni
      let mic;
      try {
        mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
      } catch {
        rumore.disabled = false;
        return mostraStato("Serve il permesso del microfono.");
      }
      if (chiusa) return mic.getTracks().forEach((t) => t.stop()); // chiusa mentre chiedeva il microfono
      const tipo = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"].find((t) => window.MediaRecorder?.isTypeSupported?.(t)) || "";
      let reg;
      try {
        reg = new MediaRecorder(mic, tipo ? { mimeType: tipo } : undefined);
      } catch {
        mic.getTracks().forEach((t) => t.stop());
        rumore.disabled = false;
        return mostraStato("Qui non si può registrare il suono.");
      }
      regRumore = reg;
      const pezzi = [];
      reg.ondataavailable = (e) => e.data.size && pezzi.push(e.data);
      const foto = scatto();
      rumore.classList.add("attivo");
      let resta = SECONDI_RUMORE;
      mostraStato(`Ascolto il rumore… ${resta}`);
      const conta = setInterval(() => { resta--; if (resta > 0) mostraStato(`Ascolto il rumore… ${resta}`); }, 1000);
      reg.onstop = async () => {
        clearInterval(conta);
        mic.getTracks().forEach((t) => t.stop());
        rumore.disabled = false;
        rumore.classList.remove("attivo");
        if (chiusa) return;
        const t = reg.mimeType || tipo || "audio/webm";
        const audio = new File([new Blob(pezzi, { type: t })], t.includes("mp4") ? "rumore.m4a" : "rumore.webm", { type: t.split(";")[0] });
        manda("Senti questo rumore (e guarda la foto di cosa lo fa): cosa può essere? Se è un guasto, cosa si è rotto probabilmente e cosa controllo?", [await foto, audio]);
      };
      reg.start();
      setTimeout(() => reg.state === "recording" && reg.stop(), SECONDI_RUMORE * 1000);
    });

    // ------------------------------------------------------------ Scrivi in aria
    const traccia = [];       // punti [x, y] (0..1) o null = penna alzata
    let mano = null;          // HandLandmarker di MediaPipe
    let giro = 0;
    let liscio = null;

    async function preparaMano() {
      if (mano) return mano;
      mostraStato("Preparo la lettura della mano… (solo la prima volta)");
      const { FilesetResolver, HandLandmarker } = await import(`${MP}/vision_bundle.mjs`);
      const files = await FilesetResolver.forVisionTasks(`${MP}/wasm`);
      const opzioni = (delegate) => ({ baseOptions: { modelAssetPath: MODELLO_MANO, delegate }, runningMode: "VIDEO", numHands: 1 });
      mano = await HandLandmarker.createFromOptions(files, opzioni("GPU")).catch(() => HandLandmarker.createFromOptions(files, opzioni("CPU")));
      return mano;
    }

    // Dito steso = la punta e' piu' lontana dal polso della nocca di mezzo.
    const steso = (p, punta, nocca) => Math.hypot(p[punta].x - p[0].x, p[punta].y - p[0].y) > Math.hypot(p[nocca].x - p[0].x, p[nocca].y - p[0].y) * 1.15;

    function segui(p) {
      if (!p) { if (traccia.length && traccia[traccia.length - 1]) traccia.push(null); liscio = null; return; }
      // Mano aperta (4 dita stese) = penna alzata; altrimenti la punta dell'indice (o della penna) scrive.
      const aperta = [8, 12, 16, 20].filter((t) => steso(p, t, t - 2)).length >= 4;
      if (aperta) { if (traccia.length && traccia[traccia.length - 1]) traccia.push(null); liscio = null; return; }
      const x = p[8].x, y = p[8].y;
      liscio = liscio ? [liscio[0] * 0.55 + x * 0.45, liscio[1] * 0.55 + y * 0.45] : [x, y];
      const ultimo = traccia[traccia.length - 1];
      if (!ultimo || Math.hypot(ultimo[0] - liscio[0], ultimo[1] - liscio[1]) > 0.004) traccia.push(liscio.slice());
    }

    function disegna() {
      const w = tela.clientWidth, h = tela.clientHeight, dpr = Math.min(2, devicePixelRatio || 1);
      if (tela.width !== Math.round(w * dpr)) { tela.width = Math.round(w * dpr); tela.height = Math.round(h * dpr); }
      const c = tela.getContext("2d");
      c.setTransform(dpr, 0, 0, dpr, 0, 0);
      c.clearRect(0, 0, w, h);
      // Il video e' «contain»: i punti vanno nel suo riquadro, non in tutto lo schermo.
      const vw = video.videoWidth || 16, vh = video.videoHeight || 9, k = Math.min(w / vw, h / vh);
      const ox = (w - vw * k) / 2, oy = (h - vh * k) / 2;
      c.lineWidth = 6; c.lineCap = c.lineJoin = "round"; c.strokeStyle = "#ffd60a";
      c.shadowColor = "rgba(0,0,0,0.5)"; c.shadowBlur = 4;
      c.beginPath();
      let su = true;
      for (const pt of traccia) {
        if (!pt) { su = true; continue; }
        const X = ox + pt[0] * vw * k, Y = oy + pt[1] * vh * k;
        if (su) { c.moveTo(X, Y); su = false; } else c.lineTo(X, Y);
      }
      c.stroke();
    }

    async function cicloMano(sorgente, mio) {
      let ultimo = -1;
      const passo = () => {
        if (mio !== giro || chiusa) return;
        if (sorgente.readyState >= 2 && sorgente.currentTime !== ultimo) {
          ultimo = sorgente.currentTime;
          try {
            const r = mano.detectForVideo(sorgente, performance.now());
            segui(r.landmarks?.[0] || null);
          } catch { /* un fotogramma perso non conta */ }
          if (sorgente === video) disegna();
        }
        if (sorgente !== video && sorgente.ended) return;
        requestAnimationFrame(passo);
      };
      requestAnimationFrame(passo);
    }

    async function modoScrittura(si) {
      modoAria = si;
      dlg.classList.toggle("aria", si);
      comandi.hidden = si;
      comandiAria.hidden = !si;
      giro++;
      ascolto?.annulla(); ascolto = null; chiedi.classList.remove("attivo");
      if (!si) { traccia.length = 0; disegna(); return mostraStato("Inquadra e chiedi"); }
      fermaVoce(); continua = false;
      try {
        await preparaMano();
      } catch {
        modoScrittura(false);
        return mostraStato("Non riesco a scaricare la lettura della mano: controlla la connessione.");
      }
      if (!modoAria || chiusa) return;
      mostraStato("Scrivi nell'aria con il dito o la penna. Mano aperta = stacca");
      cicloMano(video, giro);
    }

    aria.addEventListener("click", () => modoScrittura(true));
    cancella.addEventListener("click", () => { traccia.length = 0; disegna(); });

    // La traccia come un foglio bianco con la scritta nera, ritagliata attorno al disegno.
    function foglio(vw = video.videoWidth || 16, vh = video.videoHeight || 9, specchiato = fronte) {
      const punti = traccia.filter(Boolean);
      if (punti.length < 8) return null;
      const xs = punti.map((p) => (specchiato ? 1 - p[0] : p[0]) * vw), ys = punti.map((p) => p[1] * vh);
      const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
      const larg = Math.max(maxX - minX, 40), alt = Math.max(maxY - minY, 40), bordo = 0.12 * Math.max(larg, alt);
      const k = Math.min(1000 / (larg + 2 * bordo), 700 / (alt + 2 * bordo));
      const c = crea("canvas");
      c.width = Math.round((larg + 2 * bordo) * k); c.height = Math.round((alt + 2 * bordo) * k);
      const g = c.getContext("2d");
      g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
      g.strokeStyle = "#111"; g.lineWidth = Math.max(5, c.width / 120); g.lineCap = g.lineJoin = "round";
      g.beginPath();
      let su = true, i = 0;
      for (const pt of traccia) {
        if (!pt) { su = true; continue; }
        const X = (xs[i] - minX + bordo) * k, Y = (ys[i] - minY + bordo) * k;
        i++;
        if (su) { g.moveTo(X, Y); su = false; } else g.lineTo(X, Y);
      }
      g.stroke();
      return new Promise((ok) => c.toBlob((b) => ok(b && new File([b], "scritto-in-aria.png", { type: "image/png" })), "image/png"));
    }

    leggi.addEventListener("click", async () => {
      const f = await foglio();
      if (!f) return mostraStato("Non vedo ancora niente di scritto: scrivi davanti alla fotocamera.");
      manda("Ho scritto nell'aria con il dito (o con la penna) e questa è la traccia del movimento: un tratto continuo, un po' tremolante, " +
        "che si stacca solo dove si interrompe. Cosa c'è scritto? Rispondi con il testo letto; se non sei sicuro, dai le alternative più probabili.", [f]);
    });

    // Da un video già registrato: lo «guarda» qui nel telefono e ne ricava la traccia.
    daVideo.addEventListener("click", () => {
      const input = crea("input");
      input.type = "file"; input.accept = "video/*";
      input.addEventListener("change", async () => {
        const file = input.files?.[0];
        if (!file) return;
        try { await preparaMano(); } catch { return mostraStato("Non riesco a scaricare la lettura della mano."); }
        traccia.length = 0;
        const v = crea("video");
        v.muted = true; v.playsInline = true; v.src = URL.createObjectURL(file);
        const mio = ++giro;
        mostraStato("Guardo il video");
        v.onended = async () => {
          URL.revokeObjectURL(v.src);
          if (mio !== giro || chiusa) return;
          const f = await foglio(v.videoWidth || 16, v.videoHeight || 9, false);
          traccia.length = 0;
          if (!f) return mostraStato("Nel video non ho visto una mano che scrive.");
          manda("Questo è il movimento della mano (o della penna) in un video: qualcuno ha scritto nell'aria e questa è la traccia. " +
            "Cosa c'è scritto? Rispondi con il testo letto; se non sei sicuro, dai le alternative più probabili.", [f]);
        };
        await v.play().catch(() => mostraStato("Non riesco a leggere questo video."));
        cicloMano(v, mio);
      });
      input.click();
    });

    // ------------------------------------------------------------ Chiudere
    function esci() {
      if (chiusa) return;
      chiusa = true;
      giro++;
      ascolto?.annulla();
      inCorso?.abort();
      fermaVoce();
      accensioni += 1;
      flusso?.getTracks().forEach((t) => t.stop());
      if (regRumore?.state === "recording") regRumore.stop(); // il suo onstop spegne il microfono
      document.removeEventListener("keydown", tasti);
      document.body.classList.remove("vista-aperta");
      dlg.remove();
      aperta = null;
      if (conv) window.apriConversazioneJack?.(conv);
    }
    const tasti = (e) => {
      if (e.key !== "Escape") return;
      e.preventDefault();
      if (modoAria) modoScrittura(false); else esci();
    };
    document.addEventListener("keydown", tasti);
    dlg.addEventListener("cancel", (e) => e.preventDefault());
    chiudi.addEventListener("click", () => (modoAria ? modoScrittura(false) : esci()));
    gira.addEventListener("click", () => { fronte = !fronte; traccia.length = 0; accendi(); });

    accendi();
    return { esci };
  }

  window.JackVista = { apri, chiudi: () => aperta?.esci() };
  // Dal menu «+» della chat.
  document.querySelector("#menu-piu [data-vista]")?.addEventListener("click", () => {
    document.getElementById("menu-piu").hidden = true;
    apri();
  });
})();
