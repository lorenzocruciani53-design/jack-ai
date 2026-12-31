// Fotocamera dentro Jack: scatta foto e registra video senza uscire dall'app. Se il telefono
// non lascia usare la fotocamera alla pagina, si apre quella del telefono con un tocco.
(() => {
  // Quanto si puo' registrare: il limite dei video del piano (Impostazioni › Piano), al massimo 10 minuti
  // (finche' non parte, il video resta nella memoria del telefono). Con questa qualita' un minuto pesa
  // circa 14 MB. Senza limiti letti (la chat non li ha ancora chiesti): 1 minuto e 20 MB, come prima.
  const limiti = () => window.limitiAllegatiJack?.()?.mio;
  const pesoMassimo = () => (limiti()?.video_mb || 20) * 1024 * 1024;
  const durataMassima = () => {
    const l = limiti();
    return l ? Math.max(30, Math.min(l.video_minuti * 60, Math.floor(pesoMassimo() / 245000), 600)) : 60;
  };
  let aperta = null;

  // Il flash: automatico (si accende se nell'inquadratura c'e' poca luce), acceso o spento. Resta come lo lasci.
  const FLASH = { auto: "Automatico", acceso: "Acceso", spento: "Spento" };
  const BUIO = 60; // luce media dell'inquadratura, da 0 a 255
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
    bFlash.hidden = true; // compare solo se questa fotocamera ce l'ha (davanti di solito no)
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
    sfondo.append(vista, anteprima, lampo, tempo, avviso, chiudi, bFlash, modi, comandi, scelta);
    document.body.appendChild(sfondo);

    let flusso = null;
    let lato = "environment";
    let registratore = null;
    let orologio = null;
    let preso = null; // il file appena scattato, da confermare
    let indirizzo = "";
    let finita = false;
    let accensioni = 0; // solo l'ultima accensione tiene la fotocamera: le altre si spengono appena arrivano

    const spegni = () => { accensioni += 1; flusso?.getTracks().forEach((t) => t.stop()); flusso = null; };
    function chiusa() {
      if (finita) return;
      finita = true;
      clearInterval(orologio);
      if (registratore?.state === "recording") { registratore.onstop = null; registratore.stop(); }
      spegni();
      if (indirizzo) URL.revokeObjectURL(indirizzo);
      document.removeEventListener("keydown", tasti, true);
      sfondo.remove();
      aperta = null;
    }
    const tasti = (e) => { if (e.key === "Escape") { e.stopPropagation(); chiusa(); } };
    document.addEventListener("keydown", tasti, true);
    aperta = sfondo;

    function non(testo) {
      spegni();
      vista.hidden = true;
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
      bFlash.hidden = true;
      for (const attesa of [0, 300, 700, 1500]) {
        await new Promise((ok) => setTimeout(ok, attesa));
        if (finita || mia !== accensioni || preso) return;
        if (flusso?.getVideoTracks()[0]?.getCapabilities?.().torch) { bFlash.hidden = false; return; }
      }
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
    // Accende la luce se serve, e aspetta che la fotocamera ci si abitui. Se non ci riesce si scatta lo stesso.
    async function illumina() {
      const scelto = flashScelto();
      if (bFlash.hidden || scelto === "spento" || (scelto === "auto" && !pocaLuce())) return;
      try {
        await flusso.getVideoTracks()[0].applyConstraints({ advanced: [{ torch: true }] });
        await new Promise((ok) => setTimeout(ok, 500));
      } catch { /* si scatta senza */ }
    }

    // Due tocchi veloci (Foto/Video, Gira, Chiudi) fanno partire piu' richieste insieme: ogni
    // fotocamera ottenuta dopo un'altra accensione, uno spegnimento o la chiusura si spegne subito.
    async function accendi() {
      spegni();
      const mia = accensioni;
      try {
        const nuovo = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: lato, width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: modo === "video",
        });
        if (finita || mia !== accensioni) return nuovo.getTracks().forEach((t) => t.stop());
        flusso = nuovo;
        vista.srcObject = nuovo;
        vista.classList.toggle("specchio", lato === "user");
        vista.play().catch(() => {});
        cercaFlash(mia);
      } catch {
        if (!finita && mia === accensioni) non("Non posso usare la fotocamera da qui (permesso negato o nessuna fotocamera).");
      }
    }

    function scegliModo(nuovo) {
      if (registratore?.state === "recording") return;
      modo = nuovo;
      bFoto.setAttribute("aria-pressed", String(modo === "foto"));
      bVideo.setAttribute("aria-pressed", String(modo === "video"));
      scatta.classList.toggle("video", modo === "video");
      scatta.setAttribute("aria-label", modo === "video" ? "Registra" : "Scatta");
      accendi();
    }

    function mostraPreso(file) {
      preso = file;
      indirizzo = URL.createObjectURL(file);
      const e = crea(file.type.startsWith("video") ? "video" : "img");
      e.src = indirizzo;
      if (e.tagName === "VIDEO") { e.controls = true; e.playsInline = true; e.autoplay = true; e.loop = true; }
      anteprima.replaceChildren(e);
      anteprima.hidden = scelta.hidden = false;
      vista.hidden = comandi.hidden = modi.hidden = bFlash.hidden = true;
      spegni(); // la luce della fotocamera non resta accesa
    }

    // Un tocco alla volta: mentre la luce si accende, il secondo non conta.
    let inScatto = false;
    async function conLuce(fai) {
      if (inScatto) return;
      inScatto = true;
      const mia = accensioni;
      try { await illumina(); } finally { inScatto = false; }
      if (!finita && mia === accensioni) fai();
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
      if (registratore?.state === "recording") return registratore.stop();
      if (!flusso || !window.MediaRecorder) return non("Qui non si possono registrare video.");
      const tipo = ["video/mp4", "video/webm;codecs=vp9,opus", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
      const pezzi = [];
      registratore = new MediaRecorder(flusso, { mimeType: tipo, videoBitsPerSecond: 1800000, audioBitsPerSecond: 96000 });
      registratore.ondataavailable = (e) => { if (e.data.size) pezzi.push(e.data); };
      registratore.onstop = () => {
        clearInterval(orologio);
        tempo.hidden = true;
        sfondo.classList.remove("registra");
        const base = (tipo || "video/webm").split(";")[0];
        mostraPreso(new File(pezzi, nomeFile("video", base.endsWith("mp4") ? "mp4" : "webm"), { type: base }));
      };
      registratore.start(500);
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
    };
    segnaFlash();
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
      accendi();
    };
    ok.onclick = () => { const f = preso; chiusa(); if (f) usa(f); };
    scegliModo(modo);
  }

  window.JackFotocamera = { apri };
})();
