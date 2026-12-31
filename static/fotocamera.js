// Fotocamera dentro Jack: scatta foto e registra video senza uscire dall'app. Se il telefono
// non lascia usare la fotocamera alla pagina, si apre quella del telefono con un tocco.
(() => {
  // Quanto si puo' registrare: il limite dei video del piano (Impostazioni › Piano), al massimo 10 minuti
  // (finche' non parte, il video resta nella memoria del telefono). Con questa qualita' un minuto pesa
  // circa 19 MB. Senza limiti letti (la chat non li ha ancora chiesti): 1 minuto e 20 MB, come prima.
  const limiti = () => window.limitiAllegatiJack?.()?.mio;
  const pesoMassimo = () => (limiti()?.video_mb || 20) * 1024 * 1024;
  const durataMassima = () => {
    const l = limiti();
    return l ? Math.max(30, Math.min(l.video_minuti * 60, Math.floor(pesoMassimo() / 330000), 600)) : 60;
  };
  let aperta = null;

  // Il flash: automatico (si accende se nell'inquadratura c'e' poca luce), acceso o spento. Resta come lo lasci.
  const FLASH = { auto: "Automatico", acceso: "Acceso", spento: "Spento" };
  const BUIO = 75; // luce media dell'inquadratura, da 0 a 255
  let conTorcia = false; // questo telefono ha la luce dietro: saputo una volta, il pulsante compare subito
  // Il suono di un video e' quello che c'e' nella stanza: i filtri delle telefonate (eco, rumore) lo rendevano ovattato e a scatti.
  const SUONO = { echoCancellation: false, noiseSuppression: false, autoGainControl: true, sampleRate: { ideal: 48000 } };
  // Prima il formato che il telefono registra col suo chip (H.264): gli altri li fa il processore, e il video andava a scatti.
  const guasti = new Set(); // i formati che su questo telefono non partono
  const FORMATI = ["video/mp4;codecs=avc1.42E01F,mp4a.40.2", "video/mp4;codecs=avc1.42E01F,opus", "video/webm;codecs=h264,opus", "video/webm;codecs=vp8,opus", "video/mp4", "video/webm"];
  const flashScelto = () => { try { const v = localStorage.getItem("jack_flash"); return FLASH[v] ? v : "auto"; } catch { return "auto"; } };

  const ICONE = {
    chiudi: '<svg viewBox="0 0 24 24"><path d="M18 6 6 18M6 6l12 12"/></svg>',
    gira: '<svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 0 0-14.9-3M4 4v4h4M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4"/></svg>',
    flash: '<svg viewBox="0 0 24 24"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/><path class="cam-barrato" d="M4 4l16 16"/></svg>',
  };

  function crea(tag, classe, testo) {
    const e = document.createElement(tag);
    if (classe) e.className = classe;
    if (testo) e.textContent = testo;
    return e;
  }
  function bottone(classe, etichetta, html) {
    const b = crea("button", classe);
    b.type = "button";
    b.setAttribute("aria-label", etichetta);
    b.title = etichetta;
    if (html) b.innerHTML = html;
    return b;
  }
  const nomeFile = (inizio, est) => `${inizio}-${new Date().toISOString().slice(0, 19).replace(/[T:]/g, "-")}.${est}`;

  // La fotocamera del telefono (o la scelta di un file, al computer).
  function fotocameraDelTelefono(modo, usa) {
    const input = crea("input");
    input.type = "file";
    input.accept = modo === "video" ? "video/*" : "image/*";
    input.capture = "environment";
    // Dentro la pagina: cosi' app-nuova.js sa che stai scegliendo (non ricarica), e l'iPhone non se lo dimentica prima della foto.
    input.hidden = true;
    document.body.appendChild(input);
    input.addEventListener("cancel", () => input.remove());
    input.addEventListener("change", () => {
      input.remove();
      const f = input.files?.[0];
      if (!f) return;
      if (f.size > pesoMassimo()) {
        const mb = Math.round(pesoMassimo() / 1048576);
        return window.avviso?.(`Il video è troppo lungo: con il tuo piano arriva a ${mb >= 1024 ? Math.round(mb / 1024) + " GB" : mb + " MB"}.`);
      }
      usa(f);
    });
    input.click();
  }

  function apri({ modo = "foto", usa }) {
    if (aperta) return;
    if (!navigator.mediaDevices?.getUserMedia) return fotocameraDelTelefono(modo, usa);

    const sfondo = crea("div", "cam");
    sfondo.setAttribute("role", "dialog");
    sfondo.setAttribute("aria-label", "Fotocamera");
    const vista = crea("video", "cam-vista");
    vista.muted = true;
    vista.playsInline = true;
    vista.autoplay = true;
    const fermo = crea("canvas", "cam-fermo"); // l'ultima immagine, sfocata, mentre la fotocamera si gira
    fermo.hidden = true;
    const anteprima = crea("div", "cam-anteprima");
    anteprima.hidden = true;
    const lampo = crea("div", "cam-lampo");
    const tempo = crea("div", "cam-tempo");
    tempo.hidden = true;
    const avviso = crea("div", "cam-avviso");
    avviso.hidden = true;
    const chiudi = bottone("cam-tondo cam-chiudi", "Chiudi la fotocamera", ICONE.chiudi);
    const bFlash = bottone("cam-flash", "Flash", ICONE.flash);
    const scrittaFlash = crea("span");
    bFlash.append(scrittaFlash);
    bFlash.hidden = true; // dietro compare solo se la luce c'e'; davanti sempre: illumina lo schermo
    const modi = crea("div", "cam-modi");
    const bFoto = crea("button", "", "Foto");
    const bVideo = crea("button", "", "Video");
    bFoto.type = bVideo.type = "button";
    modi.append(bFoto, bVideo);
    const scatta = bottone("cam-scatta", "Scatta");
    const gira = bottone("cam-tondo", "Gira la fotocamera", ICONE.gira);
    const comandi = crea("div", "cam-comandi");
    comandi.append(crea("span", "cam-vuoto"), scatta, gira);
    const scelta = crea("div", "cam-scelta");
    scelta.hidden = true;
    const rifai = crea("button", "", "Rifai");
    const ok = crea("button", "primario", "Usa");
    rifai.type = ok.type = "button";
    scelta.append(rifai, ok);
    sfondo.append(vista, fermo, anteprima, lampo, tempo, avviso, chiudi, bFlash, modi, comandi, scelta);
    document.body.appendChild(sfondo);
    document.activeElement?.blur?.(); // la tastiera del telefono copriva mezza fotocamera

    // La fotocamera resta accesa mentre passi da Foto a Video: per il video si aggiunge solo il microfono. Prima si spegneva e
    // ripartiva da capo a ogni tocco, e si sentiva.
    let flusso = null;       // solo l'immagine
    let voce = null;         // il microfono, solo in Video
    let voceInArrivo = null;
    let rifiutata = false;   // il permesso del microfono negato: si dice una volta sola
    let lato = "environment";
    let registratore = null;
    let fermato = false;     // il video l'ha fermato chi lo gira, non il telefono
    let orologio = null;
    let preso = null; // il file appena scattato, da confermare
    let indirizzo = "";
    let finita = false;
    let accensioni = 0; // solo l'ultima accensione tiene la fotocamera: le altre si spengono appena arrivano
    let accesa = false;      // la luce, adesso
    let guardaLuce = null;

    const senzaVoce = () => { voceInArrivo = null; voce?.stop(); voce = null; };
    const spegni = () => {
      accensioni += 1;
      accesa = false;
      sfondo.classList.remove("schermo-luce");
      flusso?.getTracks().forEach((t) => t.stop());
      flusso = null;
    };
    function chiusa() {
      if (finita) return;
      finita = true;
      clearInterval(orologio);
      clearInterval(guardaLuce);
      if (registratore?.state === "recording") { registratore.onstop = null; registratore.stop(); }
      spegni();
      senzaVoce();
      if (indirizzo) URL.revokeObjectURL(indirizzo);
      document.removeEventListener("keydown", tasti, true);
      document.removeEventListener("visibilitychange", tornata);
      sfondo.remove();
      aperta = null;
    }
    const tasti = (e) => { if (e.key === "Escape") { e.stopPropagation(); chiusa(); } };
    document.addEventListener("keydown", tasti, true);
    // Uscendo dall'app il telefono puo' spegnere la fotocamera: al ritorno si riaccende, invece di restare ferma.
    const tornata = () => {
      if (document.visibilityState === "visible" && !finita && !preso && flusso?.getVideoTracks()[0]?.readyState === "ended" && registratore?.state !== "recording") accendi();
    };
    document.addEventListener("visibilitychange", tornata);
    aperta = sfondo;

    function non(testo) {
      spegni();
      senzaVoce();
      vista.hidden = fermo.hidden = true;
      comandi.hidden = modi.hidden = bFlash.hidden = true;
      avviso.hidden = false;
      const b = crea("button", "primario", "Apri la fotocamera del telefono");
      b.type = "button";
      b.onclick = () => { const m = modo; chiusa(); fotocameraDelTelefono(m, usa); };
      avviso.replaceChildren(crea("p", "", testo), b);
    }

    function segnaFlash() {
      const v = flashScelto();
      bFlash.dataset.flash = v;
      scrittaFlash.textContent = FLASH[v];
    }
    // Il telefono dice se la luce c'e' solo un momento dopo aver acceso la fotocamera: si guarda piu' volte.
    async function cercaFlash(mia) {
      if (lato === "user") { bFlash.hidden = false; return regolaLuce(); }
      bFlash.hidden = !conTorcia;
      for (const attesa of [0, 300, 700, 1500]) {
        await new Promise((ok) => setTimeout(ok, attesa));
        if (finita || mia !== accensioni) return;
        if (flusso?.getVideoTracks()[0]?.getCapabilities?.().torch) {
          conTorcia = true;
          bFlash.hidden = !!preso;
          return regolaLuce();
        }
      }
      conTorcia = false;
      bFlash.hidden = true;
    }
    // Dietro e' la luce del telefono; davanti lo schermo diventa bianco intorno all'immagine e ti illumina.
    async function luce(vuoi) {
      if (vuoi === accesa || !flusso || bFlash.hidden && vuoi) return;
      const mia = accensioni;
      accesa = vuoi;
      if (lato === "user") return void sfondo.classList.toggle("schermo-luce", vuoi);
      try { await flusso.getVideoTracks()[0].applyConstraints({ advanced: [{ torch: vuoi }] }); } catch { if (mia === accensioni) accesa = false; /* si va avanti senza */ }
    }
    // «Acceso» si accende subito e si vede. «Automatico»: in un video appena c'e' poca luce (e poi resta, se no
    // lampeggerebbe), in una foto solo per lo scatto.
    function regolaLuce() {
      if (finita || preso || !flusso) return;
      const scelto = flashScelto();
      if (scelto === "acceso") return luce(true);
      if (scelto === "spento" || modo === "foto") return luce(false);
      if (!accesa && vista.videoWidth && pocaLuce()) return luce(true);
    }
    function pocaLuce() {
      const t = crea("canvas");
      t.width = t.height = 24;
      const p = t.getContext("2d", { willReadFrequently: true });
      p.drawImage(vista, 0, 0, 24, 24);
      const d = p.getImageData(0, 0, 24, 24).data;
      let luce = 0;
      for (let i = 0; i < d.length; i += 4) luce += 0.21 * d[i] + 0.72 * d[i + 1] + 0.07 * d[i + 2];
      return luce / 576 < BUIO;
    }
    // Per una foto col flash automatico: accende se serve, e aspetta che la fotocamera ci si abitui.
    async function illumina() {
      if (modo !== "foto" || flashScelto() !== "auto" || bFlash.hidden || !pocaLuce()) return;
      await luce(true);
      if (accesa) await new Promise((ok) => setTimeout(ok, 500));
    }

    // Mentre la fotocamera si gira si vede l'ultima immagine sfocata (piccola e ingrandita: non costa niente), poi la nuova.
    function congela() {
      if (!vista.videoWidth || vista.hidden) return;
      fermo.width = 36;
      fermo.height = Math.max(1, Math.round((36 * vista.videoHeight) / vista.videoWidth));
      fermo.getContext("2d").drawImage(vista, 0, 0, fermo.width, fermo.height);
      fermo.classList.toggle("specchio", vista.classList.contains("specchio"));
      fermo.classList.remove("via");
      fermo.hidden = false;
    }
    function scongela(mia) {
      const fatto = () => { if (!finita && mia === accensioni) fermo.classList.add("via"); };
      if (vista.requestVideoFrameCallback) vista.requestVideoFrameCallback(fatto);
      else vista.addEventListener("playing", fatto, { once: true });
      setTimeout(fatto, 2500);
    }

    // Due tocchi veloci (Gira, Chiudi) fanno partire piu' richieste insieme: ogni fotocamera ottenuta dopo
    // un'altra accensione, uno spegnimento o la chiusura si spegne subito.
    async function accendi() {
      congela();
      spegni();
      const mia = accensioni;
      try {
        const nuovo = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: lato, width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } },
        });
        if (finita || mia !== accensioni) return nuovo.getTracks().forEach((t) => t.stop());
        flusso = nuovo;
        vista.srcObject = nuovo;
        vista.classList.toggle("specchio", lato === "user");
        scongela(mia);
        vista.play().catch(() => {});
        cercaFlash(mia);
        if (modo === "video") prendiVoce(); // dopo l'immagine, mai insieme: l'app Android sa chiedere un permesso alla volta
      } catch {
        if (!finita && mia === accensioni) non("Non posso usare la fotocamera da qui (permesso negato o nessuna fotocamera).");
      }
    }
    function prendiVoce() {
      if (voce?.readyState === "ended") voce = null; // una telefonata, o l'app lasciata: se n'e' andato
      if (voce || voceInArrivo || rifiutata) return voceInArrivo;
      const mia = voceInArrivo = navigator.mediaDevices.getUserMedia({ audio: SUONO }).then((f) => {
        const t = f.getAudioTracks()[0];
        if (finita || voceInArrivo !== mia) return t?.stop();
        voce = t;
        voceInArrivo = null;
      }, () => { // il video si fa lo stesso, muto: si dice
        if (voceInArrivo !== mia) return;
        voceInArrivo = null;
        rifiutata = true;
        if (!finita) window.avviso?.("Manca il permesso del microfono");
      });
      return mia;
    }

    function scegliModo(nuovo) {
      if (registratore?.state === "recording") return;
      modo = nuovo;
      bFoto.setAttribute("aria-pressed", String(modo === "foto"));
      bVideo.setAttribute("aria-pressed", String(modo === "video"));
      scatta.classList.toggle("video", modo === "video");
      scatta.setAttribute("aria-label", modo === "video" ? "Registra" : "Scatta");
      if (modo === "foto") senzaVoce();
      else if (flusso) prendiVoce();
      regolaLuce();
    }

    function mostraPreso(file) {
      preso = file;
      indirizzo = URL.createObjectURL(file);
      const e = crea(file.type.startsWith("video") ? "video" : "img");
      e.src = indirizzo;
      if (e.tagName === "VIDEO") { e.controls = true; e.playsInline = true; e.autoplay = true; e.loop = true; }
      anteprima.replaceChildren(e);
      anteprima.hidden = scelta.hidden = false;
      vista.hidden = fermo.hidden = comandi.hidden = modi.hidden = bFlash.hidden = true;
      // Dopo una foto la fotocamera resta pronta («Rifai» e' subito), senza luce; dopo un video si spegne: c'e' il video da guardare.
      if (e.tagName === "VIDEO") { spegni(); senzaVoce(); } else luce(false);
    }

    // Un tocco alla volta: mentre la luce si accende, il secondo non conta.
    let inScatto = false;
    async function conLuce(fai) {
      if (inScatto) return;
      inScatto = true;
      const mia = accensioni, come = modo;
      try {
        // Il microfono si aspetta, cosi' il primo secondo non resta muto; se non risponde nessuno si registra lo stesso.
        if (come === "video") await Promise.race([prendiVoce(), new Promise((ok) => setTimeout(ok, 4000))]);
        else await illumina();
      } finally { inScatto = false; }
      if (!finita && mia === accensioni && come === modo) fai();
    }

    function foto() {
      if (!vista.videoWidth) return;
      const tela = crea("canvas");
      tela.width = vista.videoWidth;
      tela.height = vista.videoHeight;
      tela.getContext("2d").drawImage(vista, 0, 0);
      lampo.classList.remove("via");
      void lampo.offsetWidth;
      lampo.classList.add("via");
      tela.toBlob((b) => { if (b && !finita) mostraPreso(new File([b], nomeFile("foto", "jpg"), { type: "image/jpeg" })); }, "image/jpeg", 0.9);
    }

    function registra() {
      if (registratore?.state === "recording") { fermato = true; return registratore.stop(); }
      if (!flusso || !window.MediaRecorder) return non("Qui non si possono registrare video.");
      fermato = false;
      const tipo = FORMATI.find((t) => !guasti.has(t) && MediaRecorder.isTypeSupported(t));
      const pezzi = [];
      const insieme = new MediaStream([...flusso.getVideoTracks(), ...(voce ? [voce] : [])]);
      registratore = new MediaRecorder(insieme, { mimeType: tipo, videoBitsPerSecond: 2400000, audioBitsPerSecond: 128000 });
      registratore.ondataavailable = (e) => { if (e.data.size) pezzi.push(e.data); };
      registratore.onstop = () => {
        clearInterval(orologio);
        tempo.hidden = true;
        sfondo.classList.remove("registra");
        // Certi telefoni dicono di saper fare un formato e poi si fermano subito, a mani vuote: si passa al prossimo.
        if (!pezzi.length && !fermato && !finita) {
          if (!tipo) return non("Qui non si possono registrare video.");
          guasti.add(tipo);
          return registra();
        }
        if (!pezzi.length) return; // fermato prima che ci fosse un'immagine: si resta alla fotocamera
        const base = (tipo || "video/webm").split(";")[0];
        mostraPreso(new File(pezzi, nomeFile("video", base.endsWith("mp4") ? "mp4" : "webm"), { type: base }));
      };
      registratore.start(1000);
      sfondo.classList.add("registra");
      const inizio = Date.now();
      const segna = () => {
        const s = Math.floor((Date.now() - inizio) / 1000);
        tempo.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
        if (s >= durataMassima() && registratore.state === "recording") registratore.stop();
      };
      tempo.hidden = false;
      segna();
      orologio = setInterval(segna, 250);
    }

    chiudi.onclick = chiusa;
    bFoto.onclick = () => scegliModo("foto");
    bVideo.onclick = () => scegliModo("video");
    scatta.onclick = () => {
      if (registratore?.state === "recording") return registra(); // si ferma subito
      if (vista.videoWidth) conLuce(modo === "video" ? registra : foto);
    };
    bFlash.onclick = () => {
      const giro = Object.keys(FLASH);
      try { localStorage.setItem("jack_flash", giro[(giro.indexOf(flashScelto()) + 1) % giro.length]); } catch { /* resta com'e' */ }
      segnaFlash();
      if (flashScelto() === "auto") luce(false); // si riparte da quello che c'e' nella stanza
      setTimeout(regolaLuce, flashScelto() === "auto" ? 600 : 0);
    };
    segnaFlash();
    guardaLuce = setInterval(() => { if (modo === "video" && flashScelto() === "auto" && !accesa) regolaLuce(); }, 700);
    gira.onclick = () => {
      if (registratore?.state === "recording") return;
      lato = lato === "environment" ? "user" : "environment";
      accendi();
    };
    rifai.onclick = () => {
      URL.revokeObjectURL(indirizzo);
      indirizzo = "";
      preso = null;
      anteprima.replaceChildren();
      anteprima.hidden = scelta.hidden = true;
      vista.hidden = comandi.hidden = modi.hidden = false;
      if (flusso?.getVideoTracks()[0]?.readyState !== "live") return accendi();
      vista.play().catch(() => {});
      bFlash.hidden = lato !== "user" && !conTorcia;
      regolaLuce();
    };
    ok.onclick = () => { const f = preso; chiusa(); if (f) usa(f); };
    scegliModo(modo);
    accendi();
  }

  window.JackFotocamera = { apri };
})();
