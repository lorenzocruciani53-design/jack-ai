// Conversazione vocale con Jack: parli, Jack risponde a voce, e si ricomincia da solo.
//
// - Ascolto: vedi ascolto.js (parole mentre parli, si ferma quando smetti).
// - Voce: Jack comincia a parlare mentre sta ancora scrivendo. La risposta arriva a pezzi
//   (evento "jack-pezzo" da chat.js), si divide in frasi e ogni frase diventa un mp3
//   (/api/voce/parla) preparato mentre suona la precedente.
// - Un solo lettore audio, sbloccato al primo tocco: su iPhone l'audio che non parte da
//   un tocco viene bloccato, ed era per questo che Jack a volte non parlava.
// - Sullo schermo: la sfera, cosa sta facendo Jack e, piccoli sotto, i sottotitoli (le tue parole
//   mentre parli, la frase che Jack sta dicendo). Domande e risposte restano scritte in chat.

(function () {
  "use strict";

  const btn = document.getElementById("btn-voce");
  if (!btn) return;

  const leggero = !!window.JACK_DISPOSITIVO_LEGGERO;
  // Le frasi fisse che Jack dice a voce: nella lingua dell'app, come quelle scritte (in italiano restano come sono).
  const tr = (frase) => (window.traduciTesto ? window.traduciTesto(frase) : frase);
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
  // Modalita' guida: schermo grande e scuro, risposte di una frase, «portami a…» apre subito il navigatore.
  let guida = false;
  const RE_NAVIGA = /^(?:jack[, ]+)?(?:portami|accompagnami|naviga|andiamo|voglio andare|come arrivo)\s+(?:verso\s+|fino\s+)?(?:(?:a|al|allo|alla|ai|agli|alle|in|nel|nella|da|dal|dalla|verso)\s+|all')(.{2,60}?)[.!?]*$/i;
  let turno = 0; // ogni domanda ha il suo numero: l'audio di un turno vecchio non parla piu'
  let lettore = null;
  let ascolto = null;
  let voci = null;
  let vocePref = null;

  const el = document.createElement("div");
  el.className = "voce-schermo";
  el.hidden = true;
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-label", "Conversazione vocale con Jack");
  el.innerHTML = `
    <div class="voce-alto">
      <span class="voce-titolo">Parla con Jack</span>
      <button type="button" class="voce-pill" data-azione="voci" aria-label="Scegli la voce">
        <i class="voce-pill-sfera"></i><span class="voce-pill-nome">Voce</span>
        <svg viewBox="0 0 24 24" class="icona"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
    </div>
    <div class="voce-centro">
      <button type="button" class="voce-sfera" data-azione="sfera" aria-label="Tocca per parlare o interrompere">
        <canvas class="voce-puntini" aria-hidden="true"></canvas>
      </button>
      <p class="voce-stato" aria-live="polite">Parla pure</p>
      <p class="voce-sottotitolo"></p>
    </div>
    <div class="voce-basso">
      <div class="voce-comando">
        <button type="button" class="voce-tasto" data-azione="muto" aria-label="Pausa">
          <svg viewBox="0 0 24 24" class="icona"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/></svg>
        </button>
        <span class="voce-etichetta" data-etichetta="muto">Pausa</span>
      </div>
      <div class="voce-comando">
        <button type="button" class="voce-tasto voce-chiudi" data-azione="chiudi" aria-label="Termina">
          <svg viewBox="0 0 24 24" class="icona"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
        <span class="voce-etichetta" data-etichetta="chiudi">Termina</span>
      </div>
    </div>
    `;
  document.body.appendChild(el);
  if (leggero) el.classList.add("statica");
  const $ = (sel) => el.querySelector(sel);
  const testoStato = $(".voce-stato");
  // I puntini al centro (static/puntini-voce.js): prendono i colori della voce scelta.
  // Se il file dei puntini non c'è (una pagina vecchia rimasta in memoria), la voce funziona lo stesso, senza puntini.
  const SENZA_PUNTINI = { stato() {}, livello() {}, colori() {}, attivo() {} };
  const nuovaNuvola = (cv, o) => (window.PuntiniVoce ? window.PuntiniVoce(cv, o) : SENZA_PUNTINI);
  const puntini = nuovaNuvola($(".voce-puntini"), { colori: ["#ffffff", "#7aa2ff"], stato: "pausa", punti: leggero ? 100 : 200 });
  const sottotitolo = $(".voce-sottotitolo");

  // Sottotitolo piccolo sotto lo stato: "tu" (le tue parole) o "jack" (la frase che dice).
  function sottotitola(testo, chi = "") {
    sottotitolo.textContent = testo || "";
    sottotitolo.dataset.chi = chi;
  }

  function imposta(nuovo, messaggio) {
    stato = nuovo;
    el.dataset.stato = nuovo;
    puntini.stato(nuovo);
    const etichettaMuto = $('[data-etichetta="muto"]');
    if (etichettaMuto) etichettaMuto.textContent = nuovo === "pausa" ? "Riprendi" : "Pausa";
    $('[data-azione="muto"]')?.setAttribute("aria-label", nuovo === "pausa" ? "Riprendi" : "Pausa");
    testoStato.textContent = messaggio || {
      ascolto: "Ti ascolto…",
      pensa: "…",
      parla: "Tocca per interrompere",
      pausa: "In pausa: tocca per parlare",
    }[nuovo] || "";
    if (nuovo === "parla" || nuovo === "pensa") ascoltaSeMiInterrompe(); // mentre pensa impara il rumore della stanza
    else smettiDiControllare();
    aggiornaRichiamo();
  }

  // --- Interrompere Jack parlandogli sopra (si accende in Impostazioni) -----------------------
  // Il microfono resta aperto mentre Jack pensa e parla. Mentre pensa si misura il rumore della
  // stanza; nei primi istanti in cui parla, quanto della sua voce rientra nel microfono (l'eco).
  // Un suono ben piu' forte di entrambi per un terzo di secondo: sei tu che parli.
  const CH_INTERROMPI = "jack_voce_interrompi";
  const CH_CHIAMA = "jack_voce_chiama";
  let controlloVoce = null; // {annulla()}

  function smettiDiControllare() {
    controlloVoce?.annulla();
    controlloVoce = null;
  }

  // Volume (0..1) di un analizzatore.
  function misura(analisi, campioni) {
    analisi.getByteTimeDomainData(campioni);
    let somma = 0;
    for (const v of campioni) { const x = (v - 128) / 128; somma += x * x; }
    return Math.sqrt(somma / campioni.length);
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
      flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    } catch {
      return;
    }
    if (annullato || controlloVoce !== mio) { flusso.getTracks().forEach((t) => t.stop()); return; }
    contesto = new (window.AudioContext || window.webkitAudioContext)();
    if (contesto.state === "suspended") contesto.resume().catch(() => {});
    const analisi = contesto.createAnalyser();
    analisi.fftSize = 1024;
    contesto.createMediaStreamSource(flusso).connect(analisi);
    const campioni = new Uint8Array(analisi.fftSize);
    let ambiente = 0.006; // rumore della stanza, a Jack zitto
    let eco = 0; // la voce di Jack che rientra nel microfono
    let giri = 0; // da quanto Jack sta parlando (giri da 60 ms)
    let sopra = 0;
    timer = setInterval(() => {
      const v = misura(analisi, campioni);
      if (stato !== "parla") { ambiente = ambiente * 0.9 + v * 0.1; giri = 0; sopra = 0; return; }
      giri += 1;
      if (giri <= 12) { eco = Math.max(eco, v); return; } // i primi 0,7 s: si impara l'eco
      eco *= 0.999; // la voce di Jack non e' sempre uguale: l'eco imparato cala piano piano
      const soglia = Math.max(0.025, ambiente * 4, eco * 1.8);
      sopra = v > soglia ? sopra + 1 : Math.max(0, sopra - 1);
      if (sopra >= 5) { smettiDiControllare(); interrompi(); } // circa 0,3 s di voce
    }, 60);
  }

  // --- «Ehi Jack» per aprire la voce senza toccare (solo sul computer) ---------------------------
  // Si ascolta solo il volume, qui sul dispositivo: finche' nessuno parla non parte niente. Quando
  // si sente una voce (abbastanza forte per almeno un quarto di secondo) si registra quella frase
  // e solo le frasi brevi, da mezzo secondo a due e mezzo, vanno al server per sapere se era
  // «Ehi Jack». (Il riconoscimento del browser invece mandava fuori tutto l'audio della stanza.)
  const SU_TELEFONO = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  // Come la trascrizione scrive «Ehi Jack»: "Ehi Jack", "Hey Jack!", "Ajak", "e Jack"...
  const NOME = "(jack|jak|jac|jach|jeck|jek|jeff|giac|giak|gek|jeik)";
  const SOLO_RICHIAMO = new RegExp(`^(ehi|hey|hei|ei|ehy|ok|okay|ciao|ai|e|i|a)?${NOME}$`);
  const lettere = (testo) => (testo || "").toLowerCase().normalize("NFD").replace(/[^a-z]/g, "");
  let richiamo = null; // {ferma()}
  let microfonoOccupato = false;
  let guastiRichiamo = 0; // il microfono si e' spento o non parte: dopo 3 volte ci si ferma
  let pausaRichiamoFino = 0; // troppe frasi mandate (limite del server): si aspetta un po'

  function richiamoServe() {
    return !SU_TELEFONO && localStorage.getItem(CH_CHIAMA) === "1" && stato === "spento" && !document.hidden && !microfonoOccupato;
  }

  function aggiornaRichiamo() {
    if (!richiamoServe()) {
      if (richiamo) { const r = richiamo; richiamo = null; r.ferma(); }
      if (localStorage.getItem(CH_CHIAMA) !== "1" && statoRichiamo !== "permesso" && statoRichiamo !== "microfono") segnaRichiamo("spento");
      else if (statoRichiamo === "attivo") segnaRichiamo("fermo"); // acceso ma in pausa (voce aperta, scheda nascosta...)
      return;
    }
    if (richiamo) return;
    richiamo = richiamoColVolume();
  }

  function guastoRichiamo(comando) {
    if (richiamo !== comando) return;
    richiamo = null;
    guastiRichiamo += 1;
    if (guastiRichiamo >= 3) { segnaRichiamo("microfono"); return; } // niente giri infiniti senza microfono
    segnaRichiamo("fermo");
    setTimeout(aggiornaRichiamo, 1500 * guastiRichiamo);
  }

  function richiamoColVolume() {
    let fermo = false;
    let flusso = null;
    let contesto = null;
    let timer = null;
    let reg = null;
    let ultimoInvio = 0;
    const comando = {
      ferma() {
        fermo = true;
        clearInterval(timer);
        try { if (reg?.state === "recording") { reg.onstop = null; reg.stop(); } } catch { /* gia' ferma */ }
        flusso?.getTracks().forEach((t) => { t.onended = null; t.stop(); });
        contesto?.close().catch(() => {});
      },
    };
    const guasto = () => { if (fermo) return; comando.ferma(); guastoRichiamo(comando); };
    (async () => {
      try {
        flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      } catch (e) {
        if (fermo) return;
        const nome = e?.name || "";
        if (["NotAllowedError", "SecurityError", "NotFoundError", "OverconstrainedError"].includes(nome)) {
          if (richiamo === comando) richiamo = null;
          segnaRichiamo(nome === "NotAllowedError" || nome === "SecurityError" ? "permesso" : "microfono");
        } else guastoRichiamo(comando); // microfono occupato o altro: si riprova poche volte
        return;
      }
      if (fermo) { flusso.getTracks().forEach((t) => t.stop()); return; }
      // Microfono staccato o preso da un altro programma: si riprova poche volte, poi ci si ferma.
      flusso.getAudioTracks().forEach((t) => { t.onended = guasto; });
      try {
        contesto = new (window.AudioContext || window.webkitAudioContext)();
      } catch {
        guasto();
        return;
      }
      if (contesto.state === "suspended") contesto.resume().catch(() => {});
      segnaRichiamo("attivo");
      const analisi = contesto.createAnalyser();
      analisi.fftSize = 1024;
      contesto.createMediaStreamSource(flusso).connect(analisi);
      const campioni = new Uint8Array(analisi.fftSize);
      const tipo = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"].find((x) => window.MediaRecorder?.isTypeSupported?.(x)) || "";
      let rumore = 0.006;
      let quieto = 0;
      let frase = null; // {inizio, forti}: forti = istanti da 60 ms con la voce sopra il rumore
      timer = setInterval(() => {
        const v = misura(analisi, campioni);
        const forte = v > Math.max(0.018, rumore * 3.5);
        if (!reg) {
          if (!forte) { rumore = rumore * 0.97 + v * 0.03; return; }
          if (Date.now() < pausaRichiamoFino) return;
          const pezzi = [];
          const questa = (frase = { inizio: performance.now(), forti: 1 });
          quieto = 0;
          try { reg = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined); } catch { guasto(); return; }
          reg.ondataavailable = (e) => e.data.size && pezzi.push(e.data);
          reg.onstop = () => {
            const durata = performance.now() - questa.inizio;
            const ora = Date.now();
            // Un colpo (porta, tazza) non e' una voce: serve almeno un quarto di secondo sopra il rumore.
            if (fermo || questa.forti < 4 || durata < 450 || durata > 2700 || ora - ultimoInvio < 2500) return;
            ultimoInvio = ora;
            guastiRichiamo = 0; // il microfono funziona
            controllaRichiamo(new Blob(pezzi, { type: tipo || "audio/webm" }), tipo);
          };
          reg.start();
          return;
        }
        if (forte) frase.forti += 1;
        quieto = forte ? 0 : quieto + 60;
        if (quieto >= 420 || performance.now() - frase.inizio > 3000) { const r = reg; reg = null; try { r.stop(); } catch { /* gia' ferma */ } }
      }, 60);
    })();
    return comando;
  }

  async function controllaRichiamo(blob, tipo) {
    const dati = new FormData();
    dati.append("lingua", "auto");
    dati.append("richiamo", "1");
    dati.append("audio", blob, (tipo || "").includes("mp4") ? "voce.m4a" : "voce.webm");
    try {
      const r = await fetch("/api/voce/trascrivi", { method: "POST", body: dati });
      if (r.status === 429) { pausaRichiamoFino = Date.now() + 60000; return; } // troppe frasi: un minuto di pausa
      const d = await r.json().catch(() => ({}));
      if (r.ok && SOLO_RICHIAMO.test(lettere(d.testo)) && richiamoServe()) apri();
    } catch { /* senza rete si riprova alla prossima frase */ }
  }

  // Le Impostazioni sanno se «Ehi Jack» sta davvero ascoltando: spento | attivo | fermo (acceso,
  // in pausa) | permesso (manca il permesso) | microfono (nessun microfono che funzioni).
  // E il pulsante della voce ha un puntino finche' il microfono ascolta.
  let statoRichiamo = "spento";
  function segnaRichiamo(s) {
    statoRichiamo = s;
    if (s === "permesso" || s === "microfono") localStorage.setItem(CH_CHIAMA, "0");
    btn.classList.toggle("richiamo-attivo", s === "attivo");
    btn.title = s === "attivo" ? "Parla con Jack · «Ehi Jack» ti ascolta" : "Parla con Jack";
    window.dispatchEvent(new CustomEvent("jack-richiamo", { detail: s }));
  }
  window.JackVoce = {
    apri: (opzioni) => apri(opzioni),
    statoRichiamo: () => (SU_TELEFONO ? "telefono" : statoRichiamo),
    // Dalle Impostazioni, dentro un tocco: chiede il permesso del microfono subito.
    async permessoMicrofono() {
      try {
        const f = await navigator.mediaDevices.getUserMedia({ audio: true });
        f.getTracks().forEach((t) => t.stop());
        return true;
      } catch {
        return false;
      }
    },
    suTelefono: SU_TELEFONO,
    // Dalle Impostazioni: apre le carte delle voci (anche senza conversazione).
    scegliVoce: () => apriGalleria(),
  };

  // --- Voci -----------------------------------------------------------------------------
  async function caricaVoci() {
    if (voci) return voci;
    try {
      const [rv, rp] = await Promise.all([fetch("/api/voce/voci"), fetch("/api/preferenze")]);
      const datiVoci = await rv.json();
      voci = datiVoci.voci || [];
      if (datiVoci.riserva) avvisaRiserva();
      const prefs = (await rp.json()).preferenze || {};
      vocePref = prefs.voce || voci[0]?.id;
      preparaAttimo();
    } catch {
      voci = [];
    }
    aggiornaPill();
    return voci;
  }
  function aggiornaPill() {
    const v = (voci || []).find((x) => x.id === vocePref);
    $(".voce-pill-nome").textContent = v ? v.nome : "Voce";
    if (v?.colori) { $(".voce-pill-sfera").style.background = sferaColori(v.colori); puntini.colori(v.colori); }
  }
  const sferaColori = ([a, b]) => `radial-gradient(circle at 30% 28%, #fff8 0, transparent 38%), linear-gradient(140deg, ${a}, ${b})`;

  // --- Scegli la voce: carte da scorrere, ognuna con la sua sfera, e si presenta da sola ------
  // Si apre dal nome della voce in alto nella conversazione (o dalle Impostazioni). Mentre e' aperta
  // la conversazione resta in pausa; si riprende chiudendo.
  const galleria = document.createElement("div");
  galleria.className = "voce-galleria";
  galleria.hidden = true;
  galleria.setAttribute("role", "dialog");
  galleria.setAttribute("aria-label", "Scegli la voce");
  galleria.innerHTML = `
    <div class="vg-alto">
      <button type="button" class="vg-chiudi" aria-label="Chiudi"><svg viewBox="0 0 24 24" class="icona"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
      <span class="vg-titolo">Scegli la voce</span><span class="vg-vuoto"></span>
    </div>
    <div class="vg-corpo">
      <button type="button" class="vg-freccia" data-passo="-1" aria-label="Voce precedente"><svg viewBox="0 0 24 24" class="icona"><polyline points="15 18 9 12 15 6"/></svg></button>
      <div class="vg-pista"></div>
      <button type="button" class="vg-freccia" data-passo="1" aria-label="Voce successiva"><svg viewBox="0 0 24 24" class="icona"><polyline points="9 18 15 12 9 6"/></svg></button>
    </div>
    <div class="vg-punti" aria-hidden="true"></div>
    <button type="button" class="vg-scegli">Scegli</button>`;
  document.body.appendChild(galleria);
  const pista = galleria.querySelector(".vg-pista");
  const punti = galleria.querySelector(".vg-punti");
  const tastoScegli = galleria.querySelector(".vg-scegli");
  let lettoreProva = null;
  let indiceGalleria = -1;
  let riprendiDopo = false;
  let fermaScorri = 0;
  let nuvole = []; // i puntini di ogni carta
  const accendiCarta = (i) => nuvole.forEach((n, k) => { n.attivo(k === i); n.stato(k === i ? "presenta" : "riposo"); });

  function provaVoce(v) {
    if (!lettoreProva) { lettoreProva = new Audio(); lettoreProva.setAttribute("playsinline", ""); }
    lettoreProva.pause();
    const voluta = v.id;
    audioVoce(v.id, `/static/voci/${v.id}.mp3?v=3`, `Ciao, sono ${v.nome}. Se ti piace la mia voce, parliamo così.`).then((src) => {
      if (!src || voci[indiceGalleria]?.id !== voluta) return;
      lettoreProva.src = src;
      lettoreProva.play().catch(() => {});
    });
  }
  function evidenzia(i, suona) {
    if (i === indiceGalleria || !voci[i]) return;
    indiceGalleria = i;
    [...pista.children].forEach((c, k) => c.classList.toggle("attiva", k === i));
    [...punti.children].forEach((c, k) => c.classList.toggle("attivo", k === i));
    accendiCarta(i);
    tastoScegli.textContent = voci[i].id === vocePref ? `Continua con ${voci[i].nome}` : `Scegli ${voci[i].nome}`;
    if (suona) provaVoce(voci[i]);
  }
  function vaiA(i, liscio = true) {
    const c = pista.children[Math.max(0, Math.min(voci.length - 1, i))];
    if (c) pista.scrollTo({ left: c.offsetLeft - (pista.clientWidth - c.clientWidth) / 2, behavior: liscio ? "smooth" : "auto" });
  }
  function centrale() {
    const mezzo = pista.scrollLeft + pista.clientWidth / 2;
    let migliore = 0, distanza = Infinity;
    [...pista.children].forEach((c, k) => {
      const d = Math.abs(c.offsetLeft + c.clientWidth / 2 - mezzo);
      if (d < distanza) { distanza = d; migliore = k; }
    });
    return migliore;
  }
  pista.addEventListener("scroll", () => {
    clearTimeout(fermaScorri);
    // Mentre scorri si accende la carta al centro; la voce parte quando ti fermi.
    const i = centrale();
    if (i !== indiceGalleria) {
      [...pista.children].forEach((c, k) => c.classList.toggle("attiva", k === i));
      [...punti.children].forEach((c, k) => c.classList.toggle("attivo", k === i));
      accendiCarta(i);
    }
    fermaScorri = setTimeout(() => evidenzia(centrale(), true), 140);
  }, { passive: true });

  async function apriGalleria() {
    await caricaVoci();
    if (!voci.length) return;
    // In pausa la conversazione (se c'e'): niente microfono ne' voce di Jack mentre scegli.
    riprendiDopo = !el.hidden && stato !== "pausa" && stato !== "spento";
    if (!el.hidden) { turno += 1; smettiDiAscoltare(); fermaAudio(); imposta("pausa", "In pausa"); }
    pista.replaceChildren(...voci.map((v, k) => {
      const c = document.createElement("button");
      c.type = "button";
      c.className = "vg-carta";
      c.style.setProperty("--sfera", sferaColori(v.colori || ["#999", "#555"]));
      c.innerHTML = `<span class="vg-sfera"><canvas aria-hidden="true"></canvas></span><strong></strong><span class="vg-descr"></span>`;
      c.querySelector("strong").textContent = v.nome;
      c.querySelector(".vg-descr").textContent = v.descr;
      c.addEventListener("click", () => (k === indiceGalleria ? provaVoce(v) : vaiA(k)));
      return c;
    }));
    punti.replaceChildren(...voci.map(() => document.createElement("i")));
    nuvole = [...pista.querySelectorAll(".vg-sfera canvas")].map((cv, k) => nuovaNuvola(cv, { colori: voci[k].colori || ["#999999", "#555555"], attivo: false, punti: leggero ? 90 : 170 }));
    galleria.hidden = false;
    document.body.classList.add("galleria-voci-aperta");
    indiceGalleria = -1;
    const i = Math.max(0, voci.findIndex((v) => v.id === vocePref));
    requestAnimationFrame(() => { vaiA(i, false); evidenzia(i, true); });
  }
  function chiudiGalleria() {
    if (galleria.hidden) return;
    galleria.hidden = true;
    nuvole.forEach((n) => n.attivo(false));
    document.body.classList.remove("galleria-voci-aperta");
    lettoreProva?.pause();
    if (riprendiDopo && !el.hidden) { sbloccaAudio(); ascolta(); }
    riprendiDopo = false;
  }
  galleria.addEventListener("click", (e) => {
    if (e.target.closest(".vg-chiudi")) chiudiGalleria();
    const passo = e.target.closest(".vg-freccia")?.dataset.passo;
    if (passo) vaiA(indiceGalleria + Number(passo));
  });
  galleria.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); vaiA(indiceGalleria + (e.key === "ArrowLeft" ? -1 : 1)); }
    if (e.key === "Escape") { e.stopPropagation(); chiudiGalleria(); }
  });
  tastoScegli.addEventListener("click", () => {
    const v = voci[indiceGalleria];
    if (v && v.id !== vocePref) {
      vocePref = v.id;
      preparaAttimo();
      aggiornaPill();
      fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ voce: v.id }) })
        .catch(() => { /* senza rete: la voce scelta vale comunque per questa conversazione */ });
      window.dispatchEvent(new CustomEvent("jack-voce-scelta", { detail: v }));
    }
    chiudiGalleria();
  });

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

  // Chi aspetta la fine della frase in corso: fermando l'audio la si chiude comunque, se no la
  // lettura della risposta restava ferma per sempre (es. scegliendo una voce mentre Jack parlava).
  let finePendente = null;
  function fermaAudio() {
    if (!lettore) return;
    lettore.onended = lettore.onerror = lettore.onpause = null;
    lettore.pause();
    if (lettore.src.startsWith("blob:") && lettore.src !== SILENZIO) URL.revokeObjectURL(lettore.src);
    const fine = finePendente;
    finePendente = null;
    fine?.();
  }

  // La voce di riserva (le voci naturali ora non possono parlare): lo si dice una volta per conversazione,
  // invece di cambiare voce in silenzio. Il server lo fa sapere da /api/voce/voci e con l'intestazione X-Jack-Voce.
  let riservaDetta = false;
  function avvisaRiserva() {
    if (riservaDetta) return;
    riservaDetta = true;
    const frase = "In questo momento Jack parla con una voce di riserva: la tua voce torna appena possibile.";
    if (typeof window.avviso === "function") window.avviso(frase, 7000);
    else sottotitola(tr(frase));
  }
  // La voce di oggi e' finita (429 con limite «giorno»): per questa conversazione non si chiede altro audio.
  let voceFinita = "";

  async function mp3(testo, tentativo = 0) {
    let r;
    try {
      r = await fetch("/api/voce/parla", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ testo, voce: vocePref }),
      });
      if (r.ok && r.headers?.get("X-Jack-Voce") === "riserva") avvisaRiserva();
      if (r.ok) return await r.blob();
    } catch {
      // Una richiesta caduta per strada (connessione chiusa proprio in quel momento) si riprova subito, una volta:
      // prima la frase si saltava, e Jack diceva solo meta' della risposta.
      if (!tentativo) return mp3(testo, 1);
      // Senza rete il browser da' un errore in inglese («Failed to fetch»), che finiva nei sottotitoli.
      throw new Error("Connessione assente: riprova tra poco.");
    }
    const dati = await r.json().catch(() => ({}));
    const errore = dati.error || "Voce non disponibile.";
    if (r.status === 429 && dati.limite === "giorno") voceFinita = errore;
    throw new Error(errore);
  }

  // Suona un indirizzo; la promessa finisce quando l'audio finisce, si rompe o viene fermato.
  // Le frasi fisse delle voci (presentazione, «un attimo») sono registrate in italiano. In un'altra lingua le dice
  // la voce stessa la prima volta (una richiesta), e restano nel telefono: dalla seconda volta partono subito.
  async function audioVoce(idVoce, fileItaliano, fraseItaliana) {
    const lingua = window.LINGUA_APP || "it";
    if (lingua === "it") return fileItaliano;
    const chiave = `/voce-frase/${lingua}/${idVoce}/${encodeURIComponent(fraseItaliana)}`;
    try {
      const cassetto = "caches" in window ? await caches.open("jack-voci-lingue") : null;
      let risposta = cassetto && await cassetto.match(chiave);
      if (!risposta) {
        const r = await fetch("/api/voce/parla", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ voce: idVoce, testo: window.traduciTesto(fraseItaliana) }) });
        if (!r.ok) return null;
        risposta = new Response(await r.blob(), { headers: { "Content-Type": r.headers.get("Content-Type") || "audio/wav" } });
        if (cassetto) await cassetto.put(chiave, risposta.clone());
      }
      return URL.createObjectURL(await risposta.blob());
    } catch { return null; }
  }
  // «Un attimo» della voce scelta, pronto prima che serva (in italiano e' un file, nelle altre lingue si prepara).
  let attimoPronto = null;
  function preparaAttimo() {
    attimoPronto = null;
    const per = vocePref;
    audioVoce(per, `/static/voci/${per}-attimo.mp3?v=3`, "Un attimo…").then((src) => { if (per === vocePref) attimoPronto = src; });
  }

  function suonaFile(indirizzo) {
    return new Promise((fatto) => {
      fermaAudio();
      lettore.src = indirizzo;
      let finita = false;
      const fine = () => {
        if (finita) return;
        finita = true;
        if (finePendente === fine) finePendente = null;
        if (lettore.onended === fine) lettore.onended = lettore.onerror = null;
        fatto();
      };
      finePendente = fine;
      lettore.onended = lettore.onerror = fine;
      lettore.play().catch(fine);
    });
  }
  const suona = (blob) => suonaFile(URL.createObjectURL(blob));

  // --- Risposta letta a frasi --------------------------------------------------------------
  // tutto: il testo arrivato finora; letto: fin dove e' gia' stato diviso in frasi.
  let risposta = null;

  // «Un attimo» solo quando Jack deve davvero fare qualcosa (cercare sul web, il meteo, un promemoria...):
  // lo dice il server con uno «stato». A «ciao, come stai?» o «come ti chiami?» risponde e basta, anche
  // se ci mette un secondo in piu' (prima partiva a tempo, e sembrava che ci pensasse sopra a tutto).
  const ATTESA_PRIMA_DI_AVVISARE = 1200;
  function avvisaSeTarda(r) {
    r.avvisabile = true;
  }
  window.addEventListener("jack-stato", (e) => { if (!chiamata) suStato(e.detail); });
  function suStato(dettaglio) {
    const r = risposta;
    if (!r?.avvisabile || r.avvisoDato || /penso|ragion|pensier/i.test(String(dettaglio || ""))) return;
    r.avvisoDato = true;
    setTimeout(() => {
      if (r !== risposta || r.turno !== turno || stato !== "pensa" || r.detto || r.frasi.length) return;
      if (attimoPronto) r.avviso = suonaFile(attimoPronto);
    }, ATTESA_PRIMA_DI_AVVISARE);
  }

  function nuovaRisposta() {
    // partita: la domanda e' davvero partita (prima si aspetta che si fermi la risposta interrotta,
    // e i pezzi di quella non devono finire qui). pezzi: quante frasi sono state tagliate finora.
    risposta = { turno, tutto: "", letto: 0, codice: false, frasi: [], pezzi: 0, finita: false, inCorso: false, avvisa: null, detto: false, partita: false };
  }

  // Le prossime frasi si preparano appena arrivano, fino a due in anticipo. Prima la prossima si chiedeva solo quando
  // quella in corso era gia' pronta: se arrivava un attimo dopo, aspettava che Jack finisse di dire la frase prima, e
  // tra le due restava un silenzio lungo quanto la voce ci metteva a prepararla (misurato: piu' di un secondo).
  const IN_ANTICIPO = 2;
  // Con la voce finita per oggi non si chiede altro audio: resta la frase del server.
  function prepara(f) {
    if (f && !f.audio) f.audio = voceFinita ? Promise.resolve(new Error(voceFinita)) : mp3(f.testo).catch((e) => e);
  }
  function preparaProssime(r) {
    if (r.turno === turno && stato !== "spento") r.frasi.slice(0, IN_ANTICIPO).forEach(prepara);
  }

  // Divide il testo in frasi da leggere, saltando i blocchi di codice.
  function estraiFrasi(finale, r = risposta) {
    if (!r) return;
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
      // Fine frase: punto, ! ? … seguiti da spazio, oppure un a capo. I primi due pezzi si tagliano anche alla
      // virgola: corti, sono pronti presto (il primo per parlare subito; il secondo deve essere pronto quando il primo,
      // magari solo «Certo.», e' gia' finito). Poi le frasi si raggruppano (meno richieste), ma se dopo quella che Jack
      // sta dicendo non c'e' niente in coda si taglia alla prima frase finita: la prossima e' pronta quando questa
      // finisce. E se Jack ha gia' detto tutto quello che era pronto e aspetta, basta una frase qualsiasi («Va bene.»).
      const indice = r.pezzi + nuove.length;
      const vuota = !r.frasi.length && !nuove.length;
      const minimo = indice === 0 ? 6 : r.avvisa ? 1 : vuota || indice === 1 ? 20 : 60;
      let taglio = -1;
      const re = indice <= 1 ? /[.!?…:;,](?=\s)|\n+/g : /[.!?…:;](?=\s)|\n+/g;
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
        nuove.push(tr("Il codice te l'ho scritto in chat."));
      }
    }
    for (const f of nuove) if (/[\p{L}\p{N}]/u.test(f)) { r.frasi.push({ testo: f, audio: null }); r.pezzi += 1; }
    if (finale) r.finita = true;
    if (r.inCorso) preparaProssime(r);
    // Chi aspetta si sveglia solo se c'e' qualcosa di nuovo da dire (o la risposta e' finita).
    if (r.avvisa && (r.frasi.length || r.finita)) { const a = r.avvisa; r.avvisa = null; a(); }
    if (!r.inCorso && r.frasi.length) leggiRisposta(r);
  }

  async function leggiRisposta(r) {
    r.inCorso = true;
    while (r.turno === turno && stato !== "spento") {
      if (!r.frasi.length) {
        if (r.finita) break;
        const arrivo = new Promise((ok) => { r.avvisa = ok; });
        estraiFrasi(false, r); // una frase corta rimasta in attesa si dice adesso, invece di aspettarne altre
        await arrivo;
        continue;
      }
      const frase = r.frasi.shift();
      prepara(frase);
      preparaProssime(r); // le prossime si preparano mentre suona questa
      const audio = await frase.audio;
      if (r.turno !== turno || stato === "spento") return;
      if (audio instanceof Error) { sottotitola(audio.message); continue; }
      await r.avviso; // non si parla sopra «un attimo»
      if (r.turno !== turno || stato === "spento") return;
      imposta("parla");
      sottotitola(frase.testo, "jack");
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

  const rispostaAttesa = () => risposta && stato !== "spento" && risposta.turno === turno && risposta.partita;
  window.addEventListener("jack-pezzo", (e) => { if (!chiamata) suPezzo(e.detail); });
  function suPezzo(testo) {
    if (!rispostaAttesa()) return;
    risposta.tutto += testo || "";
    estraiFrasi(false);
  }
  window.addEventListener("jack-pezzo-reset", () => { if (!chiamata) suRicomincia(); });
  function suRicomincia() {
    // Jack ricomincia la risposta (ha cambiato servizio AI): si riparte da capo, in silenzio.
    if (!rispostaAttesa()) return;
    if (!risposta.detto && !risposta.letto) { risposta.tutto = ""; return; } // non aveva ancora detto niente
    fermaAudio();
    turno += 1;
    nuovaRisposta();
    risposta.partita = true; // e' la stessa domanda, gia' partita
    imposta("pensa");
  }
  window.addEventListener("jack-risposta", (e) => { if (!chiamata) suRisposta(e.detail); });
  function suRisposta(testo) {
    if (!rispostaAttesa()) return;
    // Se il testo non e' arrivato a pezzi (o era diverso), si legge quello finale.
    if (!risposta.tutto.trim()) risposta.tutto = testo || "";
    estraiFrasi(true);
  }
  window.addEventListener("jack-invio-finito", () => {
    // Deve essere la fine della domanda di adesso: quella di una risposta interrotta arriva
    // prima che la nuova parta, e non conta.
    if (chiamata || !rispostaAttesa()) return;
    const r = risposta;
    setTimeout(() => {
      if (r !== risposta || !rispostaAttesa() || risposta.finita) return;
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
    sottotitola("");
    imposta("ascolto");
    window.JackAscolto.suono(true);
    ascolto = window.JackAscolto.avvia({
      silenzio: 950, // con meno ti tagliava la frase a meta'
      tieni: inChiamata, // in chiamata il microfono resta aperto: l'inizio della frase non si perde piu'
      chiuso() {
        if (mio !== turno || stato !== "ascolto") return;
        window.JackAscolto.suono(false);
        el.style.setProperty("--livello", "0"); puntini.livello(0);
        imposta("pensa");
      },
      livello(v) {
        el.style.setProperty("--livello", v.toFixed(3));
        puntini.livello(v);
      },
      parole(testo) {
        if (mio === turno && stato === "ascolto") sottotitola(testo, "tu");
      },
      fine(testo) {
        if (mio !== turno || (stato !== "ascolto" && stato !== "pensa")) return;
        ascolto = null;
        if (testo) invia(testo);
        else if (inChiamata) setTimeout(() => { if (mio === turno && !el.hidden && inChiamata) ascolta(); }, 250);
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
    el.style.setProperty("--livello", "0"); puntini.livello(0);
    ascolto?.annulla();
    ascolto = null;
  }

  // --- Domanda e risposta ------------------------------------------------------------------
  // Se Jack stava ancora scrivendo la risposta di prima (l'hai interrotto), chat.js la ferma e
  // poi manda questa: partito() dice a voce.js da quando i pezzi in arrivo sono della nuova.
  function invia(testo) {
    smettiDiAscoltare();
    sottotitola(testo, "tu");
    const meta = guida && testo.trim().match(RE_NAVIGA);
    if (meta) return naviga(meta[1]);
    turno += 1;
    nuovaRisposta();
    const r = risposta;
    imposta("pensa");
    avvisaSeTarda(r);
    if (chiamata) return inviaInChiamata(chiamata, testo, r);
    window.inviaMessaggioJack(testo, { vocale: true, guida, interrompi: true, partito: () => { r.partita = true; } });
  }

  // --- La chiamata ha una chat sua, temporanea ----------------------------------------------
  // Rispondendo a «Jack ti chiama» si parla in una chat creata apposta (/api/chiamata/conversazione), non in quella
  // aperta: non compare nell'elenco e si elimina riattaccando. Le chiamate non restano nelle chat.
  let chiamata = null; // { conv: Promise<id|null>, invio: { controllo, id } | null }
  function iniziaChiamata(verifica) {
    const c = { invio: null };
    c.conv = fetch("/api/chiamata/conversazione", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(verifica || {}) })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => d?.id || null)
      .catch(() => null);
    chiamata = c;
  }

  // Ferma la risposta che Jack sta ancora scrivendo nella chiamata (gli hai parlato sopra o hai riagganciato).
  async function fermaInChiamata(c) {
    const invio = c?.invio;
    if (!invio) return;
    c.invio = null;
    invio.controllo.abort();
    const id = await c.conv;
    if (id) await fetch("/api/chat/ferma", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: invio.id, conv_id: id }) }).catch(() => {});
  }

  async function chiudiChiamata() {
    const c = chiamata;
    chiamata = null;
    if (!c) return;
    window.JackAscolto.rilascia(); // il microfono si chiude con la chiamata
    await fermaInChiamata(c);
    const id = await c.conv;
    if (id) fetch(`/api/conversations/${id}`, { method: "DELETE", keepalive: true }).catch(() => {});
  }

  async function leggiEventi(r, suEvento) {
    const lettore = r.body.getReader();
    const decodifica = new TextDecoder();
    let resto = "";
    for (;;) {
      const { done, value } = await lettore.read();
      if (done) return null;
      resto += decodifica.decode(value, { stream: true });
      let i;
      while ((i = resto.indexOf("\n\n")) >= 0) {
        const blocco = resto.slice(0, i);
        resto = resto.slice(i + 2);
        if (!blocco.startsWith("data:")) continue;
        let e;
        try { e = JSON.parse(blocco.slice(5)); } catch { continue; }
        if (e.t === "fine") return e.d;
        suEvento(e);
      }
    }
  }

  async function inviaInChiamata(c, testo, r) {
    await fermaInChiamata(c); // una risposta ancora in corso si ferma prima
    const id = await c.conv;
    if (c !== chiamata || r !== risposta) return;
    if (!id) {
      imposta("pausa", "Non riesco a sentire Jack: controlla la connessione, poi tocca per riprovare.");
      iniziaChiamata({}); // al prossimo tocco si riprova a collegarsi
      return;
    }
    const controllo = new AbortController();
    const idInvio = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
    c.invio = { controllo, id: idInvio };
    const corpo = new FormData();
    corpo.append("message", testo);
    corpo.append("conversation_id", id);
    corpo.append("stream", "1");
    corpo.append("vocale", "1");
    corpo.append("id_invio", idInvio);
    if (SU_TELEFONO) corpo.append("dispositivo", "telefono");
    r.partita = true;
    try {
      const risp = await fetch("/api/chat", { method: "POST", body: corpo, signal: controllo.signal });
      let fine;
      if (risp.ok && risp.body) {
        fine = await leggiEventi(risp, (e) => {
          if (r !== risposta) return;
          if (e.t === "testo") suPezzo(e.d);
          else if (e.t === "reset") suRicomincia();
          else if (e.t === "stato") suStato(e.d);
        });
      } else fine = { corpo: await risp.json().catch(() => ({})) };
      if (r !== risposta || c !== chiamata) return;
      const dati = fine?.corpo || {};
      // Anche un errore (crediti finiti, servizi occupati) Jack lo dice a voce, invece di restare muto.
      suRisposta(dati.reply || dati.error || "Scusa, non ti ho sentito bene: ripeti?");
    } catch {
      if (controllo.signal.aborted || r !== risposta) return;
      imposta("pausa", "La linea è caduta: tocca per riprovare.");
    } finally {
      if (c.invio?.id === idInvio) c.invio = null;
    }
  }

  // In guida «portami a…» non passa dall'AI: si apre subito il navigatore (sul telefono, l'app delle mappe).
  async function naviga(dove) {
    turno += 1;
    const mio = turno;
    const link = "https://www.google.com/maps/dir/?api=1&travelmode=driving&destination=" + encodeURIComponent(dove);
    imposta("parla");
    sottotitola(`Apro il navigatore per ${dove}`, "jack");
    try { const audio = await mp3(tr(`Ti porto a ${dove}.`)); if (mio === turno) await suona(audio); } catch { /* il navigatore si apre lo stesso */ }
    if (mio !== turno) return;
    window.open(link, "_blank", "noopener");
    imposta("pausa", "Navigatore aperto. Tocca per parlare.");
  }

  // Interrompere Jack (tocco sulla sfera o parlandogli sopra): si zittisce, si ferma anche la
  // risposta che stava ancora scrivendo, e si ascolta la domanda nuova.
  function interrompi() {
    const r = risposta;
    fermaAudio();
    if (r?.partita && !r.finita) {
      if (chiamata) fermaInChiamata(chiamata);
      else window.fermaRispostaJack?.();
    }
    ascolta();
  }

  // --- Apri / chiudi -----------------------------------------------------------------------
  function apri(opzioni = {}) {
    guida = !!opzioni.guida;
    el.classList.toggle("voce-guida", guida);
    $(".voce-titolo").textContent = guida ? "Modalità guida" : opzioni.dice ? "In chiamata con Jack" : "Parla con Jack";
    chiamataInCorso(!!opzioni.dice);
    if (chiamata) chiudiChiamata(); // una chiamata nuova mentre eri in linea: la chat di quella prima se ne va
    if (opzioni.dice) iniziaChiamata(opzioni.verifica);
    el.hidden = false;
    document.body.classList.add("voce-attiva");
    window.JACK_VOCE_ATTIVA = true;
    riservaDetta = false; // una conversazione nuova: l'avviso della voce di riserva si puo' ridare
    voceFinita = "";
    sbloccaAudio();
    window.JackAscolto.sblocca();
    caricaVoci();
    if (opzioni.dice) parlaPrima(opzioni.dice);
    else ascolta();
  }

  // In chiamata: il tasto rosso diventa «Riaggancia» con la cornetta, e sotto il titolo scorre il tempo della chiamata.
  // La linea resta aperta finche' non riagganci tu: se resti zitto Jack continua ad ascoltare, non si mette in pausa.
  let inChiamata = false;
  let orologio = null;
  const CORNETTA = '<path transform="rotate(135 12 12)" d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>';
  const CROCE = '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>';
  function chiamataInCorso(si) {
    inChiamata = si;
    el.classList.toggle("in-chiamata", si);
    clearInterval(orologio);
    orologio = null;
    $('[data-etichetta="chiudi"]').textContent = si ? "Riaggancia" : "Termina";
    $('[data-azione="chiudi"]').setAttribute("aria-label", si ? "Riaggancia" : "Termina");
    $('[data-azione="chiudi"] svg').innerHTML = si ? CORNETTA : CROCE;
    let tempo = $(".voce-tempo");
    if (!tempo) {
      tempo = document.createElement("span");
      tempo.className = "voce-tempo";
      $(".voce-titolo").after(tempo);
    }
    tempo.hidden = !si;
    if (!si) return;
    const inizio = Date.now();
    const scrivi = () => {
      const sec = Math.floor((Date.now() - inizio) / 1000);
      tempo.textContent = `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;
    };
    scrivi();
    orologio = setInterval(scrivi, 1000);
  }

  // «Jack ti chiama»: appena rispondi Jack dice il suo messaggio con la tua voce scelta, poi ti ascolta, come al
  // telefono. Toccando mentre parla lo interrompi e parli tu.
  async function parlaPrima(frase) {
    fermaAudio();
    smettiDiAscoltare();
    turno += 1;
    const mio = turno;
    risposta = null;
    imposta("parla");
    sottotitola(frase, "jack");
    try {
      await caricaVoci();
      const blob = await mp3(frase);
      if (mio !== turno || el.hidden) return;
      await suona(blob);
    } catch {
      // Senza voce la frase resta scritta: il tempo di leggerla, poi si ascolta.
      await new Promise((fatto) => setTimeout(fatto, 2500));
    }
    if (mio === turno && !el.hidden) ascolta();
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
    guida = false;
    el.classList.remove("voce-guida");
    if (inChiamata) chiamataInCorso(false);
    chiudiChiamata();
  }

  el.addEventListener("click", (e) => {
    const azione = e.target.closest("[data-azione]")?.dataset.azione;
    if (azione === "chiudi") chiudi();
    else if (azione === "voci") apriGalleria();
    else if (azione === "muto") {
      if (stato === "ascolto") { smettiDiAscoltare(); imposta("pausa"); }
      else if (stato === "parla" || stato === "pensa") { turno += 1; fermaAudio(); imposta("pausa"); }
      else if (stato === "pausa") { sbloccaAudio(); ascolta(); }
    } else if (azione === "sfera") {
      sbloccaAudio();
      if (stato === "parla") interrompi(); // interrompi Jack e parla tu
      else if (stato === "ascolto") {
        // Tocco mentre ascolto: "ho finito di parlare".
        ascolto?.stop();
      } else if (stato === "pausa") ascolta();
    }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !el.hidden && galleria.hidden) chiudi(); });
  btn.addEventListener("click", () => apri());
  window.addEventListener("jack-microfono", (e) => { microfonoOccupato = !!e.detail; aggiornaRichiamo(); });
  window.addEventListener("jack-voce-opzioni", () => { guastiRichiamo = 0; pausaRichiamoFino = 0; aggiornaRichiamo(); });
  document.addEventListener("visibilitychange", aggiornaRichiamo);
  aggiornaRichiamo();
})();
