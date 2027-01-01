// Conversazione vocale con Jack: parli, Jack risponde a voce, e si ricomincia da solo.
//
// - Ascolto: vedi ascolto.js (parole mentre parli, si ferma quando smetti). Il bip e «Ti ascolto» arrivano quando il
//   microfono e' davvero pronto: prima, a volte, le prime parole finivano nel vuoto.
// - Voce: Jack comincia a parlare mentre sta ancora scrivendo. La risposta arriva a pezzi
//   (evento "jack-pezzo" da chat.js), si divide in frasi e ogni frase diventa un audio
//   (/api/voce/parla) preparato mentre suona la precedente.
// - Un solo altoparlante per la voce di Jack in tutta l'app (audio.js, window.JackAudio), sbloccato dentro un tocco: su
//   iPhone l'audio che non parte da un tocco viene bloccato, ed era per questo che Jack a volte non parlava.
// - Sullo schermo: la sfera (la voce di Jack), cosa sta facendo e, piccoli sotto, i sottotitoli: le tue parole mentre
//   parli, la frase che Jack sta dicendo parola per parola. Domande e risposte restano scritte in chat.

(function () {
  "use strict";

  const btn = document.getElementById("btn-voce");
  if (!btn) return;

  const leggero = !!window.JACK_DISPOSITIVO_LEGGERO;
  // Le frasi fisse che Jack dice a voce: nella lingua dell'app, come quelle scritte (in italiano restano come sono).
  const tr = (frase) => (window.traduciTesto ? window.traduciTesto(frase) : frase);
  // Niente movimento con «riduci movimento» o con le animazioni spente; al livello 0 solo quello che serve.
  const fermo = () => (window.JackAnima ? window.JackAnima.fermo
    : !!(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.animazioni === "off"));
  const livelloZero = () => (window.JackAnima ? window.JackAnima.qualita === 0 : leggero);

  let stato = "spento"; // spento | prepara | ascolto | pensa | parla | pausa | muto
  // Modalita' guida: schermo grande e scuro, risposte di una frase, «portami a…» apre subito il navigatore.
  let guida = false;
  const RE_NAVIGA = /^(?:jack[, ]+)?(?:portami|accompagnami|naviga|andiamo|voglio andare|come arrivo)\s+(?:verso\s+|fino\s+)?(?:(?:a|al|allo|alla|ai|agli|alle|in|nel|nella|da|dal|dalla|verso)\s+|all')(.{2,60}?)[.!?]*$/i;
  let turno = 0; // ogni domanda ha il suo numero: l'audio di un turno vecchio non parla piu'
  let ascolto = null;
  let voci = null;
  let vocePref = null;
  let inChiamata = false; // in linea con «Jack ti chiama»
  let microfonoSpento = false; // in chiamata, «Muto»
  let daRichiamo = false; // aperta da «Ehi Jack»: se poi nessuno parla, si richiude da sola
  let attesaPronto = 0;

  const el = document.createElement("div");
  el.className = "voce-schermo";
  el.hidden = true;
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-label", "Conversazione vocale con Jack");
  el.innerHTML = `
    <div class="voce-alto">
      <span class="voce-titolo">Parla con Jack</span>
      <button type="button" class="voce-pill" data-azione="voci" aria-label="Scegli la voce">
        <canvas class="voce-pill-puntini" aria-hidden="true"></canvas><span class="voce-pill-nome">Voce</span>
        <svg viewBox="0 0 24 24" class="icona"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
    </div>
    <div class="voce-centro">
      <button type="button" class="voce-sfera" data-azione="sfera" aria-label="Tocca per parlare o interrompere">
        <canvas class="voce-puntini" aria-hidden="true"></canvas>
      </button>
      <p class="voce-stato" aria-live="polite">Parla pure</p>
      <p class="voce-sottotitolo" data-no-traduci><span class="voce-righe"></span></p>
      <div class="voce-foto" hidden></div>
    </div>
    <div class="voce-basso">
      <div class="voce-comando">
        <button type="button" class="voce-tasto" data-azione="muto" aria-label="Pausa">
          <svg viewBox="0 0 24 24" class="icona"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line class="voce-barra" x1="3" y1="3" x2="21" y2="21"/></svg>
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
  const $ = (sel) => el.querySelector(sel);
  const testoStato = $(".voce-stato");
  const sottotitolo = $(".voce-sottotitolo");
  const foto = $(".voce-foto");

  // --- L'altoparlante ------------------------------------------------------------------------------------------------
  // Tutto l'audio di Jack passa da audio.js (window.JackAudio): un lettore solo, sbloccato nei tocchi, che dice com'e'
  // finita ogni voce e quanto e' forte (la sfera la segue). Se manca (una pagina vecchia rimasta in memoria), un lettore
  // semplice qui sotto fa lo stesso lavoro, senza volume.
  let semplice = null;
  function voceJack() {
    if (window.JackAudio) return window.JackAudio;
    if (semplice) return semplice;
    const a = new Audio();
    a.setAttribute("playsinline", "");
    let fine = null;
    let indirizzo = "";
    const chiudiVoce = (motivo) => {
      const f = fine;
      fine = null;
      if (indirizzo) { URL.revokeObjectURL(indirizzo); indirizzo = ""; }
      f?.(motivo);
    };
    a.onended = () => chiudiVoce("fine");
    a.onerror = () => chiudiVoce("errore");
    semplice = {
      sblocca() {},
      suona(sorgente) {
        a.pause();
        chiudiVoce("fermato");
        if (sorgente instanceof Blob) indirizzo = URL.createObjectURL(sorgente);
        a.src = indirizzo || String(sorgente);
        return new Promise((si, no) => {
          fine = si;
          a.play().catch((e) => { if (fine !== si) return; fine = null; chiudiVoce(); no(e); });
        });
      },
      ferma() { a.pause(); chiudiVoce("fermato"); },
      inCorso: () => !!fine,
      livello: () => 0,
      avanzamento: () => ({ tempo: a.currentTime || 0, durata: Number.isFinite(a.duration) ? a.duration : 0 }),
    };
    return semplice;
  }

  // --- I colori della voce -------------------------------------------------------------------------------------------
  // Quelli dell'ultima voce usata, salvati qui: la sfera si apre gia' coi suoi colori (B21). La prima volta, Giulia.
  const CH_COLORI = "jack_voce_colori";
  const GIULIA = ["#ffb37a", "#f2708a"];
  const RE_COLORE = /^#[0-9a-f]{3}(?:[0-9a-f]{3})?$/i;
  function coloriSalvati() {
    try {
      const c = JSON.parse(localStorage.getItem(CH_COLORI) || "null");
      if (Array.isArray(c) && c.length >= 2 && RE_COLORE.test(c[0]) && RE_COLORE.test(c[1])) return [c[0], c[1]];
    } catch { /* niente di salvato */ }
    return GIULIA;
  }
  let coloriOra = coloriSalvati();
  // Fuori da qui (la Luce di «Leggi ad alta voce», la pillola) si usa il colore davanti della voce, adattato al tema:
  // --voce-chiaro e --voce-scuro sulla radice. Si riscrivono solo se cambiano (cambiarle ricalcola tutta la pagina).
  function coloriRadice(colori) {
    const adatta = window.PuntiniVoce?.adatta;
    if (!adatta) return;
    const s = document.documentElement.style;
    for (const [nome, tema] of [["--voce-chiaro", "chiaro"], ["--voce-scuro", "scuro"]]) {
      const v = adatta(colori, tema)[0];
      if (s.getPropertyValue(nome) !== v) s.setProperty(nome, v);
    }
  }
  coloriRadice(coloriOra);
  function ricordaColori(colori) {
    try { localStorage.setItem(CH_COLORI, JSON.stringify(colori)); } catch { /* memoria piena: valgono per questa pagina */ }
    coloriRadice(colori);
  }

  // I puntini al centro (static/puntini-voce.js): la sfera e' la voce di Jack, coi colori della voce scelta adattati al
  // tema. Mentre ascolta e' neutra (la tua voce non ha colore). Se il file dei puntini non c'e' (una pagina vecchia
  // rimasta in memoria), la voce funziona lo stesso, senza puntini.
  const SENZA_PUNTINI = { stato() {}, livello() {}, colori() {}, attivo() {}, anello() {}, disegnaUnaVolta() {}, voce() {} };
  const nuovaNuvola = (cv, o) => (window.PuntiniVoce ? window.PuntiniVoce(cv, o) : SENZA_PUNTINI);
  let puntini = null;
  let sferaScura = null;
  // In modalita' guida lo schermo e' sempre scuro: la sfera si colora per il fondo scuro, in tutti e due i temi.
  function preparaSfera(scura) {
    if (puntini && scura === sferaScura) return;
    sferaScura = scura;
    puntini = nuovaNuvola($(".voce-puntini"), { colori: coloriOra, stato: stato === "spento" ? "pausa" : stato, punti: leggero ? 100 : 200, tema: scura ? "scuro" : "auto", attivo: !el.hidden });
    // In «parla» la nuvola segue la voce vera, letta dall'altoparlante a ogni fotogramma.
    puntini.voce(() => voceJack().livello?.() || 0);
  }
  preparaSfera(false);

  // --- Lo stato e i sottotitoli --------------------------------------------------------------------------------------
  const TESTI = {
    prepara: "", // si prepara e pensa: lo dice la sfera, che si muove
    ascolto: "Ti ascolto",
    pensa: "",
    parla: "Tocca per interrompere",
    pausa: "In pausa: tocca per parlare",
    muto: "Microfono spento",
  };

  // Lo stato si riscrive solo quando cambia: un lettore di schermo non lo ripete a ogni frase (conv-e11).
  function scriviStato(testo) {
    const t = tr(testo || "");
    if (testoStato.textContent === t) return;
    testoStato.textContent = t;
    if (t && !el.hidden && !fermo()) testoStato.animate?.([{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }], { duration: 220, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
  }

  // Il tasto a sinistra: «Pausa»/«Riprendi»; in chiamata «Muto», che spegne il microfono senza chiudere la linea.
  function aggiornaTastoMuto() {
    const nome = tr(inChiamata ? "Muto" : stato === "pausa" ? "Riprendi" : "Pausa");
    const etichetta = $('[data-etichetta="muto"]');
    if (etichetta.textContent !== nome) etichetta.textContent = nome;
    const tasto = $('[data-azione="muto"]');
    if (tasto.getAttribute("aria-label") !== nome) tasto.setAttribute("aria-label", nome);
    if (inChiamata) tasto.setAttribute("aria-pressed", microfonoSpento ? "true" : "false");
    else tasto.removeAttribute("aria-pressed");
    el.classList.toggle("muto", inChiamata && microfonoSpento);
  }

  function imposta(nuovo, messaggio) {
    stato = nuovo;
    if (el.dataset.stato !== nuovo) el.dataset.stato = nuovo;
    puntini.stato(nuovo);
    aggiornaTastoMuto();
    scriviStato(messaggio ?? TESTI[nuovo] ?? "");
    if (nuovo === "parla" || nuovo === "pensa") ascoltaSeMiInterrompe(); // mentre pensa impara il rumore della stanza
    else smettiDiControllare();
    if (nuovo === "parla" && canto) window.JackAnima?.sveglia?.(canto.passo); // il karaoke riparte dopo una pausa
    schermoAcceso(nuovo);
    aggiornaRichiamo();
  }

  // Il sottotitolo ha dentro un blocco (.voce-righe) che sale di una riga alla volta: si vedono sempre 3 righe.
  // Il testo e' quello detto (da te o da Jack): il traduttore della pagina non lo tocca (data-no-traduci).
  let righe = $(".voce-righe");
  function nuoveRighe() {
    const r = document.createElement("span");
    r.className = "voce-righe";
    sottotitolo.replaceChildren(r);
    righe = r;
    return r;
  }
  const altezzaRiga = () => (parseFloat(getComputedStyle(sottotitolo).fontSize) || 16) * 1.45;

  // "tu" (le tue parole: si vedono le ultime 3 righe), "jack" (una frase di Jack, senza karaoke) o "" (un avviso).
  // intera: un testo lungo da leggere tutto, che scorre (la voce di oggi e' finita).
  function sottotitola(testo, chi = "", intera = false) {
    fermaKaraoke();
    // Le tue parole che crescono, o la risposta scritta che si allunga: stesso blocco, senza ripartire dalla dissolvenza.
    const stesso = sottotitolo.dataset.chi === chi && (chi === "tu" || (intera && sottotitolo.classList.contains("intera")));
    sottotitolo.dataset.chi = chi;
    sottotitolo.classList.toggle("intera", !!intera);
    if (!testo) {
      if (righe.firstChild) nuoveRighe();
      return;
    }
    const r = stesso && righe.firstChild ? righe : nuoveRighe();
    if (chi !== "tu") { r.textContent = testo; return; }
    const chiParla = document.createElement("span");
    chiParla.className = "voce-chi";
    chiParla.textContent = tr("Tu:") + " ";
    r.replaceChildren(chiParla, testo);
    // Le parole arrivano mentre parli (solo sul computer): il testo sale e restano a vista le ultime 3 righe.
    const n = Math.round(r.offsetHeight / altezzaRiga());
    r.style.transform = n > 3 ? `translateY(${-(n - 3) * 1.45}em)` : "";
  }

  // La frase che Jack sta dicendo, a karaoke (conv-e7): le parole dette nel colore del testo, le altre attenuate. Quanto
  // e' stato detto si legge dall'altoparlante (tempo / durata x caratteri) e la pagina cambia solo quando cambia la
  // parola. Quando la parola arriva alla terza riga, il testo sale di una riga. Al livello 0 niente parole separate: la
  // frase e' intera e sale a tempo. Gira nel ciclo unico delle animazioni (JackAnima), solo mentre Jack parla.
  let canto = null;
  function fermaKaraoke() {
    const c = canto;
    canto = null;
    c?.togli?.();
    if (c?.timer) clearInterval(c.timer);
  }
  function canta(testo) {
    fermaKaraoke();
    sottotitolo.dataset.chi = "jack";
    sottotitolo.classList.remove("intera");
    const r = nuoveRighe();
    const frase = parlabile(testo);
    if (!frase) return;
    const c = { attuale: -1, salita: 0, righe: 0, ultima: 0, riga: null, parole: null };
    if (livelloZero()) {
      r.textContent = frase;
      c.righe = Math.round(r.offsetHeight / altezzaRiga());
      if (c.righe <= 3) return; // sta tutta: niente da muovere
      c.ultima = c.righe - 1;
    } else {
      const pezzi = frase.split(" ");
      const tutto = document.createDocumentFragment();
      c.parole = [];
      c.fine = [];
      let conta = 0;
      pezzi.forEach((p, i) => {
        const s = document.createElement("span");
        s.className = "voce-parola";
        s.textContent = p;
        tutto.append(s);
        if (i < pezzi.length - 1) tutto.append(" ");
        conta += p.length + 1;
        c.parole.push(s);
        c.fine.push(conta);
      });
      c.totale = conta;
      r.append(tutto);
      // Su che riga sta ogni parola: una misura sola per frase, e solo se la frase non sta in 3 righe.
      if (r.offsetHeight > altezzaRiga() * 3.5) {
        let riga = 0;
        let alto = null;
        c.riga = c.parole.map((s) => {
          const t = s.offsetTop;
          if (alto !== null && t > alto + 2) riga += 1;
          alto = t;
          return riga;
        });
        c.ultima = riga;
      }
    }
    c.passo = () => {
      if (canto !== c) return false;
      if (stato !== "parla") return false; // in pausa si ferma; riparte con la voce (imposta)
      const { tempo = 0, durata = 0 } = voceJack().avanzamento?.() || {};
      if (!(durata > 0)) return true;
      const parte = Math.min(1, Math.max(0, tempo / durata));
      let rigaOra = -1;
      if (c.parole) {
        const detti = parte * c.totale;
        let k = Math.max(0, c.attuale);
        while (k < c.parole.length - 1 && c.fine[k] <= detti) k += 1;
        if (k > c.attuale) {
          for (let j = c.attuale + 1; j <= k; j++) c.parole[j].classList.add("detta");
          c.attuale = k;
          if (c.riga) rigaOra = c.riga[k];
        }
      } else {
        const k = Math.min(c.righe - 1, Math.floor(parte * c.righe));
        if (k !== c.attuale) { c.attuale = k; rigaOra = k; }
      }
      // La parola (o la riga) arriva alla terza riga a vista: il testo sale di una riga. In fondo si ferma: restano
      // sempre tre righe piene.
      const su = Math.min(rigaOra - 1, c.ultima - 2);
      if (rigaOra - c.salita >= 2 && su > c.salita) {
        c.salita = su;
        r.style.transform = `translateY(${-c.salita * 1.45}em)`;
      }
      return true;
    };
    canto = c;
    if (window.JackAnima) c.togli = window.JackAnima.aggiungi(c.passo);
    else c.timer = setInterval(c.passo, 120);
  }

  // Le foto chieste a voce («fammi una foto di un tramonto», conv-e1): piccole sotto i sottotitoli, un tocco le
  // ingrandisce. Restano finche' non parli di nuovo.
  const RE_FOTO = /!\[[^\]]*\]\((\/media\/[A-Za-z0-9._-]+\.(?:jpe?g|png|webp|gif))\)/i;
  function mostraFoto(testo) {
    const m = RE_FOTO.exec(testo || "");
    const sfera = $(".voce-sfera");
    const prima = el.hidden || fermo() || !m === foto.hidden ? null : sfera.getBoundingClientRect();
    const scivola = () => {
      const dopo = prima?.width ? sfera.getBoundingClientRect() : null;
      if (!dopo?.width || Math.abs(dopo.width - prima.width) < 2) return;
      const dy = prima.top + prima.height / 2 - (dopo.top + dopo.height / 2);
      anima(sfera, [{ transform: `translateY(${dy}px) scale(${prima.width / dopo.width})` }, { transform: "none" }], { duration: 340, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
    };
    if (!m) {
      if (!foto.hidden) { foto.hidden = true; foto.classList.remove("grande"); foto.replaceChildren(); scivola(); }
      return;
    }
    const img = document.createElement("img");
    img.src = m[1];
    img.alt = "";
    img.decoding = "async";
    foto.replaceChildren(img);
    foto.hidden = false;
    scivola();
  }
  foto.addEventListener("click", () => foto.classList.toggle("grande"));

  // --- Interrompere Jack parlandogli sopra (si accende in Impostazioni) -----------------------
  // Il microfono resta aperto mentre Jack pensa e parla. Mentre pensa si misura il rumore della
  // stanza; nei primi istanti di ogni frase, quanto della sua voce rientra nel microfono (l'eco).
  // Un suono ben piu' forte di entrambi per un terzo di secondo: sei tu che parli.
  const CH_INTERROMPI = "jack_voce_interrompi";
  const CH_CHIAMA = "jack_voce_chiama";
  let controlloVoce = null; // {annulla(), nuovaVoce()}
  // La voce di Jack esce davvero adesso (l'evento «jack-audio» dell'altoparlante): l'eco si impara da li', non da quando
  // lo schermo dice «parla» (prima a volte imparava un pezzo di silenzio, o «un attimo»).
  let suonaOra = false;
  window.addEventListener("jack-audio", (e) => {
    suonaOra = e.detail?.stato === "suona";
    if (suonaOra) controlloVoce?.nuovaVoce();
    // La frase fermata dal sistema riparte dai comandi delle cuffie o del telefono bloccato: lo schermo torna a «parla»
    // da solo, senza aspettare un tocco (piattaforme-b13).
    if (suonaOra && e.detail?.ripresa && sospesa?.daFuori && stato === "pausa") riprendiSospesa();
  });
  const parlaOra = () => (window.JackAudio ? suonaOra : stato === "parla");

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
    if (localStorage.getItem(CH_INTERROMPI) !== "1" || controlloVoce || microfonoSpento) return;
    let annullato = false;
    let flusso = null;
    let nostro = false;
    let sorgente = null;
    let timer = null;
    let giri = 0; // da quanto suona la frase di Jack (giri da 60 ms)
    let sopra = 0;
    // Al primo suono forte si comincia gia' a registrare (ascolto.js, anticipa): se poi sei davvero tu, la tua frase
    // parte da li' e il microfono passa all'ascolto cosi' com'e'. Prima si chiudeva e se ne apriva un altro: tra il
    // terzo di secondo per capire che parlavi e la riapertura, si perdeva da mezzo secondo a quasi un secondo.
    let anticipo = null;
    let anticipoDal = 0;
    let calmaFino = 0; // dopo un falso allarme un attimo di pausa: il registratore non si accende e spegne di continuo
    const butta = () => { anticipo?.butta(); anticipo = null; };
    const mio = (controlloVoce = {
      annulla() {
        annullato = true;
        clearInterval(timer);
        butta();
        try { sorgente?.disconnect(); } catch { /* gia' staccata */ }
        if (nostro) flusso?.getTracks().forEach((t) => t.stop());
      },
      // Parli tu: il microfono (e quello che ha gia' registrato) passa all'ascolto, invece di chiudersi.
      cedi() {
        annullato = true;
        clearInterval(timer);
        try { sorgente?.disconnect(); } catch { /* gia' staccata */ }
        const preso = anticipo || (flusso ? { flusso } : null);
        anticipo = null;
        return preso;
      },
      nuovaVoce() { giri = 0; sopra = 0; butta(); }, // una frase nuova: l'eco si reimpara dai suoi primi istanti
    });
    // In chiamata il microfono e' gia' aperto (lo tiene ascolto.js): si usa quello, senza chiederne un altro (B19).
    flusso = window.JackAscolto?.flussoTenuto?.() || null;
    if (!flusso) {
      try {
        // La cancellazione dell'eco toglie (quasi tutta) la voce di Jack da quello che si sente.
        flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
        nostro = true;
      } catch {
        return;
      }
      if (annullato || controlloVoce !== mio) { flusso.getTracks().forEach((t) => t.stop()); return; }
    }
    let analisi;
    try {
      // Il motore audio condiviso (ascolto.js), gia' sbloccato aprendo la voce: niente contesto nuovo a ogni frase.
      const contesto = window.JackAscolto.sblocca();
      analisi = contesto.createAnalyser();
      analisi.fftSize = 1024;
      sorgente = contesto.createMediaStreamSource(flusso);
      sorgente.connect(analisi);
    } catch {
      if (controlloVoce === mio) smettiDiControllare();
      return;
    }
    const campioni = new Uint8Array(analisi.fftSize);
    let ambiente = 0.006; // rumore della stanza, a Jack zitto
    let eco = 0; // la voce di Jack che rientra nel microfono
    timer = setInterval(() => {
      const v = misura(analisi, campioni);
      if (!parlaOra()) {
        // Il rumore della stanza si impara solo con l'altoparlante fermo: tra una frase e l'altra conta come stanza.
        if (!voceJack().inCorso?.()) ambiente = ambiente * 0.9 + v * 0.1;
        giri = 0;
        sopra = 0;
        butta();
        return;
      }
      giri += 1;
      if (giri <= 12) { eco = Math.max(eco, v); return; } // i primi 0,7 s di ogni frase: si impara l'eco
      eco *= 0.999; // la voce di Jack non e' sempre uguale: l'eco imparato cala piano piano
      const soglia = Math.max(0.025, ambiente * 4, eco * 1.8);
      sopra = v > soglia ? sopra + 1 : Math.max(0, sopra - 1);
      if (sopra >= 5) { // circa 0,3 s di voce: sei tu
        const preso = mio.cedi();
        if (controlloVoce === mio) controlloVoce = null;
        interrompi(true, preso);
        return;
      }
      const ora = performance.now();
      if (!sopra) {
        if (anticipo) { butta(); calmaFino = ora + 400; } // era solo un rumore
      } else if (anticipo ? ora - anticipoDal > 1500 : ora >= calmaFino) {
        // Il primo suono forte. Oppure un rumore che va e viene da un secondo e mezzo senza diventare voce: si
        // ricomincia, cosi' nella tua frase non finisce quello che c'era prima.
        butta();
        anticipo = window.JackAscolto?.anticipa?.(flusso) || null;
        anticipoDal = ora;
      }
    }, 60);
  }

  // --- «Ehi Jack» per aprire la voce senza toccare (solo sul computer) ---------------------------
  // Si ascolta solo il volume, qui sul dispositivo: finche' nessuno parla non parte niente. Quando
  // si sente una voce (abbastanza forte per almeno un terzo di secondo) si registra quella frase
  // e solo le frasi brevi, da mezzo secondo a un secondo e mezzo di voce, vanno al server per sapere se era
  // «Ehi Jack». (Il riconoscimento del browser invece mandava fuori tutto l'audio della stanza.)
  // Cinque frasi di fila che non lo erano (la TV, una telefonata): pause di 2, 4 e poi 8 minuti, ogni trascrizione costa.
  // L'iPad si presenta come un Mac: lo tradisce lo schermo a tocco (niente «Ehi Jack» nemmeno li').
  const SU_TELEFONO = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  // Come la trascrizione scrive «Ehi Jack»: "Ehi Jack", "Hey Jack!", "Ajak", "e Jack"... Il nome da solo non basta:
  // «Jack» detto in una frase qualsiasi non deve aprire niente.
  const NOME = "(jack|jak|jac|jach|jeck|jek|jeff|giac|giak|gek|jeik)";
  const SOLO_RICHIAMO = new RegExp(`^(ehi|hey|hei|ei|ehy|eh|ok|okay|ciao|ai|e|i|a)${NOME}$`);
  const lettere = (testo) => (testo || "").toLowerCase().normalize("NFD").replace(/[^a-z]/g, "");
  let richiamo = null; // {ferma()}
  let microfonoOccupato = false;
  let guastiRichiamo = 0; // il microfono si e' spento o non parte: dopo 3 volte ci si ferma
  let pausaRichiamoFino = 0; // troppe frasi mandate (limite del server) o troppe a vuoto: si aspetta un po'
  let mancati = 0; // frasi di fila che non erano «Ehi Jack»
  let pauseLunghe = 0; // pause di fila per frasi a vuoto: 2, 4, 8 minuti
  let ultimaFrase = 0;

  function richiamoServe() {
    // (con piu' chat aperte lo ascolta solo la pagina che contiene i riquadri: finestre.js)
    return !SU_TELEFONO && !document.documentElement.classList.contains("finestra") && localStorage.getItem(CH_CHIAMA) === "1" && stato === "spento" && !document.hidden && !microfonoOccupato;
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
    let fermato = false;
    let flusso = null;
    let contesto = null;
    let timer = null;
    let reg = null;
    let ultimoInvio = 0;
    const comando = {
      ferma() {
        fermato = true;
        clearInterval(timer);
        try { if (reg?.state === "recording") { reg.onstop = null; reg.stop(); } } catch { /* gia' ferma */ }
        flusso?.getTracks().forEach((t) => { t.onended = null; t.stop(); });
        contesto?.close().catch(() => {});
      },
    };
    const guasto = () => { if (fermato) return; comando.ferma(); guastoRichiamo(comando); };
    (async () => {
      try {
        flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      } catch (e) {
        if (fermato) return;
        const nome = e?.name || "";
        if (["NotAllowedError", "SecurityError", "NotFoundError", "OverconstrainedError"].includes(nome)) {
          if (richiamo === comando) richiamo = null;
          segnaRichiamo(nome === "NotAllowedError" || nome === "SecurityError" ? "permesso" : "microfono");
        } else guastoRichiamo(comando); // microfono occupato o altro: si riprova poche volte
        return;
      }
      if (fermato) { flusso.getTracks().forEach((t) => t.stop()); return; }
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
      let frase = null; // {inizio, ultimo, forti}: forti = istanti da 60 ms con la voce sopra il rumore
      timer = setInterval(() => {
        const v = misura(analisi, campioni);
        const forte = v > Math.max(0.018, rumore * 3.5);
        if (!reg) {
          if (!forte) { rumore = rumore * 0.97 + v * 0.03; return; }
          if (Date.now() < pausaRichiamoFino) return;
          const pezzi = [];
          const adesso = performance.now();
          const questa = (frase = { inizio: adesso, ultimo: adesso, forti: 1 });
          quieto = 0;
          try { reg = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined); } catch { guasto(); return; }
          reg.ondataavailable = (e) => e.data.size && pezzi.push(e.data);
          reg.onstop = () => {
            const voce = questa.ultimo - questa.inizio + 60;
            const ora = Date.now();
            // Un colpo (porta, tazza) non e' una voce, e «Ehi Jack» dura poco: almeno 6 istanti forti, da mezzo secondo
            // a un secondo e mezzo di voce. Il resto non va al server.
            if (fermato || questa.forti < 6 || voce < 500 || voce > 1600 || ora - ultimoInvio < 2500) return;
            if (ora - ultimoInvio > 60000) mancati = 0; // un minuto di calma: si ricomincia a contare
            if (ora - ultimaFrase > 30 * 60000) pauseLunghe = 0;
            ultimoInvio = ultimaFrase = ora;
            guastiRichiamo = 0; // il microfono funziona
            controllaRichiamo(new Blob(pezzi, { type: tipo || "audio/webm" }), tipo);
          };
          reg.start();
          return;
        }
        if (forte) { frase.forti += 1; frase.ultimo = performance.now(); }
        quieto = forte ? 0 : quieto + 60;
        if (quieto >= 420 || performance.now() - frase.inizio > 2400) { const r = reg; reg = null; try { r.stop(); } catch { /* gia' ferma */ } }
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
      const d = await r.json().catch(() => ({}));
      if (r.status === 429) {
        // Troppe frasi: un minuto di pausa. Finite quelle di oggi: fino a mezzanotte.
        const domani = new Date();
        domani.setHours(24, 0, 0, 0);
        pausaRichiamoFino = d.limite === "giorno" || /oggi/.test(d.error || "") ? domani.getTime() : Date.now() + 60000;
        return;
      }
      if (!r.ok) return;
      if (SOLO_RICHIAMO.test(lettere(d.testo))) {
        mancati = 0;
        pauseLunghe = 0;
        if (richiamoServe()) apri({ daRichiamo: true });
        return;
      }
      mancati += 1;
      if (mancati >= 5) {
        mancati = 0;
        pausaRichiamoFino = Date.now() + 120000 * 2 ** Math.min(pauseLunghe, 2);
        pauseLunghe += 1;
      }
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
    // «Jack ti chiama»: il saluto si chiede mentre squilla, cosi' rispondendo Jack parla subito (B18). Una richiesta sola,
    // la stessa che farebbe la chiamata: parlaPrima la usa se la frase e' la stessa.
    prepara: (frase) => preparaSaluto(frase),
  };

  // --- Voci -----------------------------------------------------------------------------
  // Una richiesta sola anche se la chiedono in due (lo schermo che si apre e le carte): la promessa si tiene, e se va
  // male si dimentica, cosi' la volta dopo si riprova (prima restava vuota fino a ricaricare la pagina).
  let promessaVoci = null;
  function caricaVoci() {
    if (!promessaVoci) {
      promessaVoci = (async () => {
        // Due richieste che non dipendono l'una dall'altra: se manca solo la voce scelta, le voci ci sono lo stesso (e
        // finche' vocePref e' vuota il server legge da se' la voce scelta, frase per frase).
        const [rv, rp] = await Promise.all([fetch("/api/voce/voci").catch(() => null), fetch("/api/preferenze").catch(() => null)]);
        const datiVoci = rv?.ok ? await rv.json().catch(() => ({})) : {};
        if (!Array.isArray(datiVoci.voci) || !datiVoci.voci.length) throw new Error("voci non arrivate");
        voci = datiVoci.voci;
        if (datiVoci.riserva) avvisaRiserva();
        const prefs = rp?.ok ? (await rp.json().catch(() => ({}))).preferenze || {} : {};
        if (prefs.voce) vocePref = prefs.voce;
        preparaAttimo();
        aggiornaPill();
        return voci;
      })().catch(() => {
        promessaVoci = null;
        return [];
      });
    }
    return promessaVoci;
  }
  // La voce con cui Jack parla. Se tra le preferenze c'e' una voce di prima (il server la cambia da se' con la piu'
  // simile) o le preferenze non sono arrivate, e' quella coi colori di adesso: gli ultimi usati, o Giulia.
  function voceAttuale() {
    const elenco = voci || [];
    return elenco.find((x) => x.id === vocePref) || elenco.find((x) => x.colori?.[0] === coloriOra[0] && x.colori?.[1] === coloriOra[1]) || null;
  }
  function aggiornaPill() {
    const v = voceAttuale();
    $(".voce-pill-nome").textContent = v ? v.nome : "Voce";
    if (v?.colori && (v.colori[0] !== coloriOra[0] || (v.colori[1] || v.colori[0]) !== coloriOra[1])) {
      coloriOra = [v.colori[0], v.colori[1] || v.colori[0]];
      puntini.colori(coloriOra);
      ricordaColori(coloriOra);
    }
    // Accanto al nome gli stessi puntini, piccoli e fermi, coi colori della scena (chiara, scura, in chiamata).
    const scena = el.classList.contains("in-chiamata") ? "chiamata" : guida || document.documentElement.dataset.tema === "scuro" ? "scuro" : "chiaro";
    if (!pillola || pillola.scena !== scena) {
      pillola = nuovaNuvola($(".voce-pill-puntini"), { colori: coloriOra, stato: "riposo", punti: 26, grana: 4.4, tema: scena, attivo: false });
      pillola.scena = scena;
    }
    pillola.colori(coloriOra);
    pillola.disegnaUnaVolta();
  }
  let pillola = null;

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
  let indiceGalleria = -1;
  let riprendiDopo = false;
  let fermaScorri = 0;
  let nuvole = []; // i puntini di ogni carta: si creano una volta sola e restano
  let provaDi = ""; // la voce che si sta presentando
  let togliCarte = null;
  // Si anima solo la carta al centro; le altre restano ferme sul loro disegno.
  const accendiCarta = (i) => nuvole.forEach((n, k) => { n.attivo(k === i); n.stato(k === i ? "presenta" : "riposo"); });

  // La presentazione passa dall'altoparlante di Jack (sbloccato nel tocco che ha aperto le carte): una voce alla volta.
  function provaVoce(v) {
    const voluta = (provaDi = v.id);
    if (voceJack().inCorso?.()) voceJack().ferma(); // quella di prima tace subito
    audioVoce(v.id, `/static/voci/${v.id}.mp3?v=3`, `Ciao, sono ${v.nome}. Se ti piace la mia voce, parliamo così.`).then((sorgente) => {
      if (!sorgente || galleria.hidden || provaDi !== voluta || voci[indiceGalleria]?.id !== voluta) return;
      suonaFile(sorgente);
    });
  }
  function evidenzia(i, suona) {
    if (i === indiceGalleria || !voci[i]) return;
    indiceGalleria = i;
    [...pista.children].forEach((c, k) => c.classList.toggle("attiva", k === i));
    [...punti.children].forEach((c, k) => c.classList.toggle("attivo", k === i));
    accendiCarta(i);
    tastoScegli.textContent = voci[i] === voceAttuale() ? `Continua con ${voci[i].nome}` : `Scegli ${voci[i].nome}`;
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

  // Le carte, una volta sola: riaprendo le carte si ritrovano gia' pronte.
  function preparaCarte() {
    if (nuvole.length === voci.length && pista.children.length === voci.length) return;
    pista.replaceChildren(...voci.map((v, k) => {
      const c = document.createElement("button");
      c.type = "button";
      c.className = "vg-carta";
      c.innerHTML = `<span class="vg-sfera"><canvas aria-hidden="true"></canvas></span><strong></strong><span class="vg-descr"></span>`;
      c.querySelector("strong").textContent = v.nome;
      c.querySelector(".vg-descr").textContent = v.descr;
      c.addEventListener("click", () => (k === indiceGalleria ? provaVoce(v) : vaiA(k)));
      return c;
    }));
    punti.replaceChildren(...voci.map(() => document.createElement("i")));
    nuvole = [...pista.querySelectorAll(".vg-sfera canvas")].map((cv, k) => {
      const n = nuovaNuvola(cv, { colori: voci[k].colori || ["#999999", "#555555"], attivo: false, stato: "riposo", tema: "auto", punti: leggero ? 90 : 170 });
      n.voce(() => voceJack().livello?.() || 0); // la carta che si presenta segue la sua voce
      return n;
    });
  }
  // Le carte ai lati: un disegno fermo ciascuna, una per fotogramma (tutte insieme sarebbero un blocco lungo).
  function disegnaCarteFerme() {
    togliCarte?.();
    togliCarte = null;
    const ferme = nuvole.filter((_, k) => k !== indiceGalleria);
    if (!window.JackAnima) { ferme.forEach((n) => n.disegnaUnaVolta()); return; }
    let i = 0;
    const passo = () => {
      if (galleria.hidden || i >= ferme.length) { togliCarte?.(); togliCarte = null; return false; }
      ferme[i++].disegnaUnaVolta();
      return true;
    };
    togliCarte = window.JackAnima.aggiungi(passo);
  }

  async function apriGalleria() {
    sbloccaAudio(); // dentro il tocco, prima di aspettare le voci: poi la presentazione suona anche su iPhone
    const elenco = await caricaVoci();
    if (galleria.classList.contains("esce")) galleriaVia(); // riaperta mentre svaniva
    if (!galleria.hidden) return;
    if (!elenco.length) {
      const frase = "Non riesco a caricare le voci: controlla la connessione.";
      if (typeof window.avviso === "function") window.avviso(frase, 6000);
      else if (!el.hidden) sottotitola(tr(frase));
      return;
    }
    // In pausa la conversazione (se c'e'): niente microfono ne' voce di Jack mentre scegli.
    riprendiDopo = !el.hidden && stato !== "pausa" && stato !== "spento";
    if (!el.hidden) { turno += 1; smettiDiAscoltare(); fermaAudio(); imposta("pausa", "In pausa"); }
    puntini.attivo(false); // la sfera dello schermo della voce, coperta dalle carte, si ferma (B6)
    preparaCarte();
    galleria.hidden = false;
    document.body.classList.add("galleria-voci-aperta");
    indiceGalleria = -1;
    const i = Math.max(0, voci.indexOf(voceAttuale()));
    requestAnimationFrame(() => {
      vaiA(i, false);
      evidenzia(i, true);
      disegnaCarteFerme();
      tastoScegli.focus({ preventScroll: true }); // le frecce della tastiera scorrono le carte
    });
  }
  let galleriaEsce = 0;
  function galleriaVia() {
    clearTimeout(galleriaEsce);
    galleria.hidden = true;
    galleria.classList.remove("esce");
  }
  function chiudiGalleria() {
    if (galleria.hidden || galleria.classList.contains("esce")) return;
    if (fermo()) galleriaVia();
    else {
      galleria.classList.add("esce");
      galleriaEsce = setTimeout(galleriaVia, 180);
    }
    togliCarte?.();
    togliCarte = null;
    nuvole.forEach((n) => n.attivo(false));
    document.body.classList.remove("galleria-voci-aperta");
    if (provaDi) { provaDi = ""; voceJack().ferma(); }
    if (!el.hidden && stato !== "spento") puntini.attivo(true);
    if (riprendiDopo && !el.hidden && stato !== "spento") { sbloccaAudio(); ascolta(); }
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
    if (v && (v.id !== vocePref || v !== voceAttuale())) {
      vocePref = v.id;
      preparaAttimo();
      aggiornaPill();
      fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ voce: v.id }) })
        .then((r) => { if (!r.ok) throw new Error(); })
        // La voce scelta vale comunque per questa conversazione, ma alla prossima tornerebbe quella di prima: lo si dice.
        .catch(() => window.avviso?.("Connessione assente: riprova tra poco.", 6000));
      window.dispatchEvent(new CustomEvent("jack-voce-scelta", { detail: v }));
    }
    chiudiGalleria();
  });

  // --- Audio ------------------------------------------------------------------------------
  // Dentro un tocco: da qui in poi l'altoparlante puo' suonare anche da solo (su iPhone serve).
  const sbloccaAudio = () => voceJack().sblocca();

  // Ferma la voce di Jack. Chi aspettava la fine della frase va avanti («fermato»): la lettura della risposta non resta
  // mai ferma per sempre (es. scegliendo una voce mentre Jack parlava). Anche una frase rimasta in pausa si lascia.
  function fermaAudio() {
    lasciaSospesa();
    voceJack().ferma();
  }

  // Suona un blob o un indirizzo. La promessa dice com'e' finita: «fine», «fermato», «errore», «pausa» (l'ha fermata
  // qualcun altro: il sistema, le cuffie, una telefonata, un altro audio) o «bloccato» (il browser non la fa partire).
  function suonaFile(sorgente) {
    let p;
    try { p = voceJack().suona(sorgente); } catch (e) { p = Promise.reject(e); }
    return Promise.resolve(p).catch((e) => (e?.name === "NotAllowedError" ? "bloccato" : "errore"));
  }
  const suona = suonaFile;

  // Una frase ferma (messa in pausa da fuori, o che il browser non ha lasciato partire): si resta in pausa e un tocco la
  // fa ripartire da dove era. Ripartire dentro il tocco serve su iPhone (conv-b13, piattaforme-b13).
  let sospesa = null; // { riparti(): Promise, ok({ promessa } | null), daFuori: messa in pausa dal sistema }
  function lasciaSospesa() {
    const s = sospesa;
    sospesa = null;
    s?.ok(null);
  }
  function riprendiSospesa() {
    const s = sospesa;
    sospesa = null;
    let p;
    try { p = Promise.resolve(s.riparti()); } catch (e) { p = Promise.reject(e); }
    s.ok({ promessa: p });
  }
  async function suonaFrase(sorgente, mio) {
    let esito = await suonaFile(sorgente);
    while ((esito === "pausa" || esito === "bloccato") && mio === turno && stato !== "spento") {
      const riparti = esito === "pausa" && voceJack().riprendi ? () => voceJack().riprendi() : () => voceJack().suona(sorgente);
      imposta("pausa", esito === "pausa" ? "In pausa: tocca per riprendere" : "Tocca per sentire Jack");
      const ripresa = await new Promise((ok) => { sospesa = { riparti, ok, daFuori: esito === "pausa" }; });
      if (!ripresa || mio !== turno || stato === "spento") return "fermato";
      imposta("parla");
      esito = await ripresa.promessa.then((x) => x, (e) => (e?.name === "NotAllowedError" ? "bloccato" : "errore"));
    }
    return esito;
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

  // info, se c'e': info.riserva dice se ha parlato la voce di riserva (quell'audio non si tiene: saluti della chiamata).
  async function mp3(testo, tentativo = 0, info = null) {
    let r;
    try {
      // Una voce che non arriva piu' (20 s, qualcosa in piu' per le frasi lunghe): meglio dirlo che restare fermi su «…».
      const scadenza = window.AbortSignal?.timeout ? AbortSignal.timeout(Math.min(100000, 20000 + String(testo).length * 30)) : undefined;
      r = await fetch("/api/voce/parla", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ testo, voce: vocePref }),
        signal: scadenza,
      });
      const riserva = r.ok && r.headers?.get("X-Jack-Voce") === "riserva";
      if (info) info.riserva = riserva;
      if (riserva) avvisaRiserva();
      if (r.ok) return await r.blob();
    } catch (e) {
      // Una richiesta caduta per strada (connessione chiusa proprio in quel momento) si riprova subito, una volta:
      // prima la frase si saltava, e Jack diceva solo meta' della risposta.
      if (!tentativo && e?.name !== "TimeoutError") return mp3(testo, 1, info);
      // Senza rete il browser da' un errore in inglese («Failed to fetch»), che finiva nei sottotitoli.
      throw new Error("Connessione assente: riprova tra poco.");
    }
    const dati = await r.json().catch(() => ({}));
    const errore = dati.error || "Voce non disponibile.";
    if (r.status === 429 && dati.limite === "giorno") voceFinita = errore;
    throw new Error(errore);
  }

  // Le frasi fisse delle voci (presentazione, «un attimo») sono registrate in italiano. In un'altra lingua le dice
  // la voce stessa la prima volta (una richiesta), e restano nel telefono: dalla seconda volta partono subito.
  // Restituisce l'indirizzo del file o l'audio (un Blob: l'altoparlante ne fa un indirizzo suo e poi lo libera).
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
      return await risposta.blob();
    } catch { return null; }
  }
  // «Un attimo» della voce scelta, pronto prima che serva (in italiano e' un file, nelle altre lingue si prepara). Resta
  // valido per tutte le volte che serve: l'altoparlante non lo consuma (prima, dalla seconda volta, taceva).
  let attimoPronto = null;
  let attimoDi = 0;
  function preparaAttimo() {
    attimoPronto = null;
    const per = voceAttuale()?.id;
    const mio = ++attimoDi;
    if (!per) return;
    audioVoce(per, `/static/voci/${per}-attimo.mp3?v=3`, "Un attimo…").then((src) => { if (mio === attimoDi) attimoPronto = src; });
  }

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
    // Quello che Jack sta facendo («Cerco sul web»), finche' non parla (conv-e4).
    const passo = String(dettaglio || "").trim();
    if (passo && r && r.turno === turno && stato === "pensa" && !r.detto) scriviStato(window.scrittaPasso?.(passo) ?? passo);
    if (!r?.avvisabile || r.avvisoDato || /penso|ragion|pensier/i.test(passo)) return;
    r.avvisoDato = true;
    setTimeout(() => {
      if (r !== risposta || r.turno !== turno || stato !== "pensa" || r.detto || r.frasi.length) return;
      if (attimoPronto) r.avviso = suonaFile(attimoPronto);
    }, ATTESA_PRIMA_DI_AVVISARE);
  }

  // Il testo e' arrivato ma dopo 4 secondi Jack non parla ancora: e' la linea (conv-e4). Lo si dice.
  function testoArrivato(r) {
    if (r.lenta || !r.tutto.trim()) return;
    r.lenta = setTimeout(() => {
      if (r === risposta && r.turno === turno && stato === "pensa" && !r.detto) scriviStato("La linea è lenta");
    }, 4000);
  }

  function nuovaRisposta() {
    // partita: la domanda e' davvero partita (prima si aspetta che si fermi la risposta interrotta,
    // e i pezzi di quella non devono finire qui). pezzi: quante frasi sono state tagliate finora.
    risposta = { turno, tutto: "", letto: 0, codice: false, frasi: [], pezzi: 0, finita: false, inCorso: false, avvisa: null, detto: false, partita: false, lenta: 0, scritta: "" };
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

  // Quello che la voce dice davvero (come testo_parlabile sul server): senza immagini, link, simboli e trattini degli
  // elenchi. Un pezzo che resta vuoto (solo un link, solo una foto) non diventa una frase: niente richiesta inutile
  // e niente «Niente da leggere.» nei sottotitoli (conv-b15).
  function parlabile(testo) {
    return String(testo || "")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
      .replace(/ ?\[[\w-]+(?:\.[\w-]+)+\]\([^)]*\)/g, "") // la fonte accanto a un dato si vede, non si legge
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/https?:\/\/\S+/g, " ")
      .replace(/[*_#>`|~]+/g, " ")
      .replace(/^\s*[-•]\s+/gm, "")
      .replace(/\s+/g, " ")
      .trim();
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
    for (const f of nuove) if (/[\p{L}\p{N}]/u.test(parlabile(f))) { r.frasi.push({ testo: f, audio: null }); r.pezzi += 1; }
    if (finale) r.finita = true;
    if (r.inCorso) preparaProssime(r);
    // Chi aspetta si sveglia solo se c'e' qualcosa di nuovo da dire (o la risposta e' finita).
    if (r.avvisa && (r.frasi.length || r.finita)) { const a = r.avvisa; r.avvisa = null; a(); }
    if (!r.inCorso && r.frasi.length) leggiRisposta(r);
  }

  // La voce di oggi e' finita: la risposta si legge qui, sullo schermo (la chat e' coperta), e si puo' continuare a
  // parlare: la trascrizione ha un tetto suo (conv-e5).
  function mostraScritta(r, testo) {
    const pezzo = parlabile(testo);
    if (!pezzo) return;
    r.scritta = r.scritta ? `${r.scritta} ${pezzo}` : pezzo;
    if (stato !== "pausa") imposta("pausa", "La voce di Jack riprende domani.");
    sottotitola(r.scritta, "jack", true);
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
      if (audio instanceof Error) {
        if (voceFinita) mostraScritta(r, frase.testo);
        else if (!/^Niente da leggere/.test(audio.message)) sottotitola(tr(audio.message));
        continue;
      }
      await r.avviso; // non si parla sopra «un attimo»
      if (r.turno !== turno || stato === "spento") return;
      imposta("parla");
      canta(frase.testo);
      r.detto = true;
      await suonaFrase(audio, r.turno);
    }
    r.inCorso = false;
    if (r.turno !== turno || stato === "spento") return;
    if (!r.detto) {
      if (r.scritta) imposta("pausa", "La voce riprende domani: tocca per parlare.");
      else imposta("pausa", "Non sono riuscito a risponderti a voce: tocca e riprova.");
      return;
    }
    ascolta();
  }

  const rispostaAttesa = () => risposta && stato !== "spento" && risposta.turno === turno && risposta.partita;
  window.addEventListener("jack-pezzo", (e) => { if (!chiamata) suPezzo(e.detail); });
  function suPezzo(testo) {
    if (!rispostaAttesa()) return;
    risposta.tutto += testo || "";
    testoArrivato(risposta);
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
    mostraFoto(testo);
    // Se il testo non e' arrivato a pezzi (o era diverso), si legge quello finale.
    if (!risposta.tutto.trim()) risposta.tutto = testo || "";
    testoArrivato(risposta);
    estraiFrasi(true);
    // Niente da dire a voce (solo una foto, solo un indirizzo): la foto e' gia' la risposta e si continua a parlare.
    if (risposta.pezzi || risposta.inCorso) return;
    if (!foto.hidden) ascolta();
    else imposta("pausa", "Non sono riuscito a risponderti a voce: tocca e riprova.");
  }
  // L'ultima riga della chat: se e' un errore (crediti finiti, limiti, servizi occupati), lo schermo della voce lo
  // scrive, invece di mandare a guardare una chat che copre (conv-e2).
  const messaggi = document.getElementById("messaggi");
  function ultimaRiga() {
    for (let n = messaggi?.lastElementChild; n; n = n.previousElementSibling) if (n.classList.contains("riga")) return n;
    return null;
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
        const riga = ultimaRiga();
        const errore = riga && riga !== r.rigaPrima && riga.classList.contains("errore") ? (riga.querySelector(".msg")?.textContent || "").trim() : "";
        if (errore) {
          imposta("pausa", "Jack non ha potuto rispondere: tocca per riprovare.");
          sottotitola(errore);
        } else imposta("pausa", "Qualcosa non ha funzionato: guarda la chat, poi tocca i puntini.");
      }
    }, 400);
  });

  // --- Ascoltare (vedi ascolto.js) ----------------------------------------------------------
  // «Tocca per mandare subito»: nelle prime 3 conversazioni, appena hai parlato (conv-e8). Il tocco risparmia l'attesa
  // del silenzio. Usato una volta, non compare piu'.
  const CH_SUGGERITO = "jack_voce_suggerito";
  let suggeritoQui = false;
  function suggerisciTocco() {
    if (!suggeritoQui) {
      let volte = 99;
      try { volte = Number(localStorage.getItem(CH_SUGGERITO)) || 0; } catch { /* senza memoria non si suggerisce */ }
      if (volte >= 3) return;
      suggeritoQui = true;
      try { localStorage.setItem(CH_SUGGERITO, String(volte + 1)); } catch { /* vale per questa conversazione */ }
    } else {
      try { if (Number(localStorage.getItem(CH_SUGGERITO)) >= 99) return; } catch { /* come prima */ }
    }
    scriviStato("Tocca per mandare subito");
  }
  function toccoUsato() {
    try { localStorage.setItem(CH_SUGGERITO, "99"); } catch { /* niente da ricordare */ }
  }

  // Pagina nascosta sul telefono (schermo bloccato, un'altra app): il microfono li' non sente piu'. Si mette in pausa,
  // e in chiamata si riprende da soli tornando qui (piattaforme-e1). La frase che Jack sta dicendo finisce.
  let inSfondo = false;
  function messoDaParte() {
    smettiDiAscoltare();
    clearTimeout(attesaPronto);
    if (inChiamata) window.JackAscolto?.rilascia?.();
    inSfondo = true;
    imposta("pausa");
  }

  let dettoDaJack = ""; // le ultime parole di Jack: aiutano a scrivere giusta la tua risposta
  async function ascolta(opzioni = {}) {
    const preso = opzioni.anticipo || null; // il microfono, e l'inizio della frase, di quando hai parlato sopra a Jack
    fermaAudio();
    smettiDiAscoltare();
    turno += 1;
    const mio = turno;
    if (risposta?.tutto) dettoDaJack = risposta.tutto.slice(-300);
    risposta = null;
    inSfondo = false;
    sottotitola("");
    clearTimeout(attesaPronto);
    if (inChiamata && microfonoSpento) { window.JackAscolto?.molla?.(preso); imposta("muto"); return; }
    if (SU_TELEFONO && document.hidden) { window.JackAscolto?.molla?.(preso); messoDaParte(); return; }
    if (!window.JackAscolto) { imposta("pausa", "Questo dispositivo non riesce a registrare l'audio."); return; }
    // Finche' il microfono non e' pronto non si dice «Ti ascolto» e non c'e' il bip: le prime parole andavano perse. Se
    // tarda piu' di 150 ms, «Un istante…» (in chiamata, col microfono gia' aperto, di solito non si vede).
    stato = "prepara";
    smettiDiControllare();
    attesaPronto = setTimeout(() => { if (mio === turno && stato === "prepara") imposta("prepara"); }, 150);
    const primoDaRichiamo = daRichiamo; // solo il primo ascolto dopo «Ehi Jack»
    daRichiamo = false;
    let suggerito = false;
    let sentito = false;
    ascolto = window.JackAscolto.avvia({
      silenzio: 950, // con meno ti tagliava la frase a meta'
      continua: true, // se riprendi a parlare subito dopo la pausa, il resto si aggiunge invece di perdersi
      contesto: () => dettoDaJack,
      tieni: inChiamata, // in chiamata il microfono resta aperto: l'inizio della frase non si perde piu'
      ...(primoDaRichiamo ? { attesa: 5000 } : {}),
      ...(preso ? { anticipo: preso } : {}),
      pronto() {
        if (mio !== turno || stato !== "prepara") return;
        clearTimeout(attesaPronto);
        if (!opzioni.senzaBip) window.JackAscolto.suono(true);
        imposta("ascolto");
      },
      // L'anello del silenzio attorno alla sfera: si chiude nei 700 ms che mancano all'invio.
      anello(f) {
        if (mio !== turno) return;
        puntini.anello(stato === "ascolto" ? f : null);
        if (f > 0 && stato === "ascolto" && !suggerito) { suggerito = true; suggerisciTocco(); }
      },
      chiuso() {
        if (mio !== turno || stato !== "ascolto") return;
        sentito = true;
        window.JackAscolto.suono(false);
        puntini.livello(0);
        puntini.anello(null);
        imposta("pensa");
      },
      livello(v) {
        if (mio === turno) puntini.livello(v);
      },
      parole(testo) {
        if (mio === turno && stato === "ascolto") sottotitola(testo, "tu");
      },
      fine(testo) {
        if (mio !== turno || (stato !== "ascolto" && stato !== "pensa" && stato !== "prepara")) return;
        ascolto = null;
        clearTimeout(attesaPronto);
        if (testo) invia(testo);
        // In chiamata si torna ad ascoltare in silenzio: niente bip a ogni giro (B2).
        else if (inChiamata) setTimeout(() => { if (mio === turno && !el.hidden && inChiamata) ascolta({ senzaBip: true }); }, 250);
        else if (primoDaRichiamo && !sentito) chiudi(); // «Ehi Jack» per sbaglio: nessuno parla, si richiude
        else imposta("pausa", sentito ? "Non ho capito: tocca e riprova." : "Non ti ho sentito: tocca e riprova.");
      },
      errore(messaggio) {
        if (mio !== turno) return;
        ascolto = null;
        clearTimeout(attesaPronto);
        imposta("pausa", messaggio);
      },
    });
  }

  function smettiDiAscoltare() {
    puntini.livello(0);
    puntini.anello(null);
    ascolto?.annulla();
    ascolto = null;
  }

  // --- Domanda e risposta ------------------------------------------------------------------
  // Se Jack stava ancora scrivendo la risposta di prima (l'hai interrotto), chat.js la ferma e
  // poi manda questa: partito() dice a voce.js da quando i pezzi in arrivo sono della nuova.
  function invia(testo) {
    smettiDiAscoltare();
    sottotitola(testo, "tu");
    mostraFoto("");
    const meta = guida && testo.trim().match(RE_NAVIGA);
    if (meta) return naviga(meta[1]);
    turno += 1;
    nuovaRisposta();
    const r = risposta;
    r.rigaPrima = ultimaRiga();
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
      // Caduta a meta' risposta: finisce le frasi che ha gia' e torna ad ascoltare (prima restava muto per sempre).
      if (r.detto || r.inCorso || r.frasi.length) return estraiFrasi(true);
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
  // risposta che stava ancora scrivendo, e si ascolta la domanda nuova. Mentre pensa vale lo stesso: «lascia stare,
  // ascoltami» (conv-e3). Parlandogli sopra il bip non serve: stai gia' parlando, e preso e' il microfono che ti ha
  // sentito, con l'inizio di quello che hai detto gia' registrato.
  function interrompi(daVoce = false, preso = null) {
    const r = risposta;
    fermaAudio();
    if (r?.partita && !r.finita) {
      if (chiamata) fermaInChiamata(chiamata);
      else window.fermaRispostaJack?.();
    }
    ascolta({ senzaBip: daVoce, anticipo: preso });
  }

  // --- Schermo acceso ------------------------------------------------------------------------
  // Mentre si parla con Jack lo schermo non si spegne (Wake Lock): un telefono che si spegneva a meta' risposta
  // chiudeva il microfono (piattaforme-b1). In pausa da due minuti puo' spegnersi; tornando sulla pagina si richiede.
  let bloccoSchermo = null;
  let chiedendoBlocco = false;
  let spegniDopo = 0;
  async function tieniAcceso() {
    clearTimeout(spegniDopo);
    if (bloccoSchermo || chiedendoBlocco || el.hidden || stato === "spento" || document.hidden || !navigator.wakeLock?.request) return;
    chiedendoBlocco = true;
    try {
      const b = await navigator.wakeLock.request("screen");
      if (el.hidden || stato === "spento") b.release().catch(() => {});
      else {
        bloccoSchermo = b;
        b.addEventListener?.("release", () => { if (bloccoSchermo === b) bloccoSchermo = null; });
      }
    } catch { /* non concesso (batteria scarsa, impostazioni): lo schermo si spegne come sempre */ }
    chiedendoBlocco = false;
  }
  function lasciaSpegnere() {
    clearTimeout(spegniDopo);
    const b = bloccoSchermo;
    bloccoSchermo = null;
    b?.release().catch(() => {});
  }
  function schermoAcceso(nuovo) {
    if (nuovo === "spento") { lasciaSpegnere(); return; }
    if (nuovo !== "pausa") { tieniAcceso(); return; }
    clearTimeout(spegniDopo);
    spegniDopo = setTimeout(lasciaSpegnere, 120000);
  }

  // --- Apri / chiudi -----------------------------------------------------------------------
  // Aprendo dal pulsante la sfera parte da li' e arriva al centro (FLIP, 320 ms), mentre lo schermo compare (220 ms).
  // Dalle altre strade solo la dissolvenza; in chiamata niente: sopra c'e' lo squillo che svanisce. Dopo 220 ms la chat
  // sotto non si disegna piu' (body.voce-coperta). Chiudendo lo schermo svanisce in 180 ms; riagganciando prima la sfera
  // si chiude (250 ms), con due note in discesa.
  let animazioni = [];
  let giro = 0; // l'ultima apertura o chiusura: un'animazione vecchia non tocca lo schermo riaperto
  function anima(nodo, fotogrammi, opzioni) {
    const a = nodo.animate?.(fotogrammi, opzioni);
    if (a) animazioni.push(a);
    return a;
  }
  function annullaAnimazioni() {
    const vecchie = animazioni;
    animazioni = [];
    for (const a of vecchie) a.cancel();
  }
  function entra(partenza, subito) {
    annullaAnimazioni();
    el.classList.remove("esce");
    const mio = ++giro;
    const copri = () => { if (mio === giro && !el.hidden && stato !== "spento") document.body.classList.add("voce-coperta"); };
    setTimeout(copri, 220);
    if (subito || fermo()) return;
    const curva = "cubic-bezier(0.2, 0.8, 0.2, 1)";
    anima(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 220, easing: curva });
    // Attorno alla sfera arrivano il titolo dall'alto, e dal basso i due tasti, uno dopo l'altro.
    anima($(".voce-alto"), [{ opacity: 0, transform: "translateY(-10px)" }, { opacity: 1, transform: "none" }], { duration: 300, delay: 60, easing: curva, fill: "backwards" });
    el.querySelectorAll(".voce-comando").forEach((t, i) => anima(t, [{ opacity: 0, transform: "translateY(26px) scale(0.86)" }, { opacity: 1, transform: "none" }], { duration: 360, delay: 90 + i * 45, easing: curva, fill: "backwards" }));
    if (!partenza?.width) return;
    const sfera = $(".voce-sfera");
    const arrivo = sfera.getBoundingClientRect();
    if (!arrivo.width) return;
    const dx = partenza.left + partenza.width / 2 - (arrivo.left + arrivo.width / 2);
    const dy = partenza.top + partenza.height / 2 - (arrivo.top + arrivo.height / 2);
    const scala = Math.max(0.05, partenza.width / arrivo.width);
    anima(sfera, [{ transform: `translate(${dx}px, ${dy}px) scale(${scala})` }, { transform: "none" }], { duration: 320, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
  }
  function esci(riaggancia) {
    annullaAnimazioni();
    el.classList.add("esce");
    const mio = ++giro;
    document.body.classList.remove("voce-coperta");
    const fine = () => { if (mio === giro) nascondi(); };
    if (riaggancia) window.JackAscolto?.suono?.(false); // la linea e' chiusa
    if (fermo()) { fine(); return; }
    setTimeout(fine, 900); // se un'animazione non finisce (pagina nascosta), lo schermo non resta davanti alla chat
    const uscita = { duration: 180, easing: "cubic-bezier(0.4, 0, 1, 1)", fill: "forwards" };
    const sfera = $(".voce-sfera");
    const svanisci = () => {
      if (mio !== giro) return;
      const a = anima(el, [{ opacity: 1 }, { opacity: 0 }], uscita);
      if (a) a.onfinish = fine; else fine();
    };
    if (riaggancia) {
      const a = anima(sfera, [{ transform: "scale(1)", opacity: 1 }, { transform: "scale(0)", opacity: 0 }], { ...uscita, duration: 250 });
      if (a) a.onfinish = svanisci; else svanisci();
    } else {
      // La sfera torna nel pulsante da cui era uscita, mentre la chat ricompare sotto.
      const casa = btn.getBoundingClientRect(), qui = sfera.getBoundingClientRect();
      if (casa.width && qui.width && !livelloZero()) {
        const dx = casa.left + casa.width / 2 - (qui.left + qui.width / 2), dy = casa.top + casa.height / 2 - (qui.top + qui.height / 2);
        anima(sfera, [{ transform: "none" }, { transform: `translate(${dx}px, ${dy}px) scale(${Math.max(0.05, casa.width / qui.width)})` }], { duration: 280, easing: "cubic-bezier(0.5, 0, 0.3, 1)", fill: "forwards" });
        for (const n of [$(".voce-alto"), $(".voce-basso"), testoStato, sottotitolo]) anima(n, [{ opacity: 1 }, { opacity: 0 }], { duration: 110, easing: "linear", fill: "forwards" });
        const a = anima(el, [{ backgroundColor: getComputedStyle(el).backgroundColor, opacity: 1 }, { opacity: 1, offset: 0.55 }, { backgroundColor: "transparent", opacity: 0 }], { duration: 290, easing: "linear", fill: "forwards" });
        if (a) a.onfinish = fine; else fine();
        return;
      }
      anima(sfera, [{ transform: "scale(1)" }, { transform: "scale(0.92)" }], uscita);
      svanisci();
    }
  }
  function nascondi() {
    if (el.hidden) return;
    const fuoco = el.contains(document.activeElement);
    el.hidden = true;
    el.classList.remove("esce", "voce-guida");
    annullaAnimazioni();
    puntini.attivo(false);
    if (!inChiamata) chiamataInCorso(false);
    fermaKaraoke();
    sottotitola("");
    mostraFoto("");
    window.dispatchEvent(new CustomEvent("jack-voce-chiusa"));
    // Il fuoco torna al pulsante della voce (mai alla casella: sul telefono aprirebbe la tastiera).
    if (fuoco && btn.getClientRects().length) btn.focus({ preventScroll: true });
  }

  function apri(opzioni = {}) {
    window.JackRiquadro?.voce?.(); // con piu' chat aperte si parla con una alla volta (finestre.js)
    const nascosto = el.hidden || stato === "spento";
    // Il FLIP si misura prima di mostrare lo schermo: una misura sola del pulsante e una della sfera.
    const partenza = nascosto && opzioni.daTasto && !opzioni.dice && !fermo() && !livelloZero() ? btn.getBoundingClientRect() : null;
    guida = !!opzioni.guida;
    daRichiamo = !!opzioni.daRichiamo;
    el.classList.toggle("voce-guida", guida);
    preparaSfera(guida);
    $(".voce-titolo").textContent = guida ? "Modalità guida" : opzioni.dice ? "In chiamata con Jack" : "Parla con Jack";
    microfonoSpento = false;
    chiamataInCorso(!!opzioni.dice);
    if (chiamata) chiudiChiamata(); // una chiamata nuova mentre eri in linea: la chat di quella prima se ne va
    if (opzioni.dice) iniziaChiamata(opzioni.verifica);
    el.hidden = false;
    document.body.classList.add("voce-attiva");
    window.JACK_VOCE_ATTIVA = true;
    riservaDetta = false; // una conversazione nuova: l'avviso della voce di riserva si puo' ridare
    voceFinita = "";
    suggeritoQui = false;
    mostraFoto("");
    sbloccaAudio();
    window.JackAscolto?.sblocca();
    puntini.attivo(true);
    aggiornaPill();
    caricaVoci();
    if (nascosto) entra(partenza, !!opzioni.dice);
    $(".voce-sfera").focus?.({ preventScroll: true });
    if (opzioni.dice) parlaPrima(opzioni.dice);
    else ascolta();
    tieniAcceso();
  }

  // In chiamata: il tasto rosso diventa «Riaggancia» con la cornetta, e sotto il titolo scorre il tempo della chiamata.
  // La linea resta aperta finche' non riagganci tu: se resti zitto Jack continua ad ascoltare, non si mette in pausa.
  // Lo schermo prende la scena scura dello squillo, in tutti e due i temi (B23).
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
    aggiornaTastoMuto();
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

  // In chiamata «Muto» spegne il microfono senza chiudere la linea: la traccia tenuta aperta da ascolto.js tace, la
  // sfera resta neutra e Jack, se sta parlando, finisce (piattaforme-b14).
  function cambiaMuto() {
    microfonoSpento = !microfonoSpento;
    window.JackAscolto?.flussoTenuto?.()?.getAudioTracks().forEach((t) => { t.enabled = !microfonoSpento; });
    if (microfonoSpento) {
      smettiDiControllare();
      // Una frase di Jack ferma (una telefonata, le cuffie) resta li': la sfera la fa ripartire, poi si torna al muto.
      if (stato === "ascolto" || stato === "prepara" || (stato === "pausa" && !sospesa)) {
        turno += 1;
        smettiDiAscoltare();
        clearTimeout(attesaPronto);
        imposta("muto");
      } else aggiornaTastoMuto();
    } else if (stato === "muto") ascolta();
    else {
      aggiornaTastoMuto();
      if (stato === "parla" || stato === "pensa") ascoltaSeMiInterrompe();
    }
  }

  // «Jack ti chiama»: appena rispondi Jack dice il suo messaggio con la tua voce scelta, poi ti ascolta, come al
  // telefono. Toccando mentre parla lo interrompi e parli tu. Fino alla sua voce lo schermo non scrive niente.
  let saluto = null; // { frase, audio: Promise<Blob | Error> }: il saluto chiesto mentre squillava
  function preparaSaluto(frase) {
    if (!frase || saluto?.frase === frase) return;
    saluto = { frase, audio: audioSaluto(frase).catch((e) => e) };
  }

  // Il saluto resta nel telefono, per voce e frase (gli ultimi 8). La sveglia o il promemoria che tornano, e il «Ciao,
  // sono Jack. Dimmi pure.», dalla seconda volta non chiedono piu' la voce al server: rifiutando non si spende niente,
  // e rispondendo Jack parla subito anche con la rete lenta. La prima volta resta una richiesta, mentre squilla: farla
  // solo rispondendo vorrebbe dire 1-2 secondi di silenzio. Un saluto tenuto con una voce che nel frattempo hai cambiato
  // (da un altro dispositivo) non si usa: mentre squilla arrivano le tue preferenze, e prima di dirlo si controlla.
  // Uscendo dall'account si cancellano (svuotaCacheJack, chat-messaggi.js): dentro c'e' il testo dei promemoria.
  const SALUTI = "jack-saluti";
  const CH_VOCE_SALUTI = "jack_voce_saluti"; // la voce dei saluti tenuti: per cercarli prima che arrivino le preferenze
  const chiaveSaluto = (voce, frase) => `/saluto/${encodeURIComponent(voce)}/${encodeURIComponent(frase)}`;
  async function cassettoSaluti() {
    try { return "caches" in window ? await caches.open(SALUTI) : null; } catch { return null; }
  }
  async function audioSaluto(frase) {
    // Senza la voce scelta (pagina appena aperta) le preferenze si chiedono adesso: rispondendo servono comunque.
    const voci = vocePref ? Promise.resolve() : Promise.race([caricaVoci(), new Promise((fatto) => setTimeout(fatto, 1500))]);
    let forse = vocePref;
    if (!forse) try { forse = localStorage.getItem(CH_VOCE_SALUTI); } catch { forse = null; }
    const cassetto = forse ? await cassettoSaluti() : null;
    const tenuto = cassetto ? await cassetto.match(chiaveSaluto(forse, frase)).catch(() => null) : null;
    if (tenuto) {
      if (forse !== vocePref) await voci; // era la voce dell'ultima volta: e' ancora la tua?
      // Se le preferenze non arrivano, meglio la voce di prima che il silenzio.
      if (!vocePref || vocePref === forse) {
        const audio = await tenuto.blob().catch(() => null);
        if (audio?.size) return audio;
      }
    }
    const info = {};
    const audio = await mp3(frase, 0, info);
    // Senza voce scelta il server ha parlato con quella delle tue preferenze: si tiene sotto quella. La voce di riserva no.
    if (!info.riserva) voci.then(() => { if (vocePref) conservaSaluto(vocePref, frase, audio); });
    return audio;
  }
  async function conservaSaluto(voce, frase, audio) {
    const cassetto = await cassettoSaluti();
    if (!cassetto || !audio?.size) return;
    try {
      await cassetto.put(chiaveSaluto(voce, frase), new Response(audio, { headers: { "Content-Type": audio.type || "audio/wav" } }));
      const tutti = await cassetto.keys(); // nell'ordine in cui sono entrati: via i piu' vecchi
      for (const vecchio of tutti.slice(0, Math.max(0, tutti.length - 8))) await cassetto.delete(vecchio);
      localStorage.setItem(CH_VOCE_SALUTI, voce);
    } catch { /* telefono pieno: la prossima volta si richiede */ }
  }
  async function parlaPrima(frase) {
    fermaAudio();
    smettiDiAscoltare();
    turno += 1;
    const mio = turno;
    risposta = null;
    sottotitola("");
    imposta("pensa");
    // Il saluto pronto parte subito; se no si prende dal telefono o si chiede adesso, senza aspettare l'elenco delle voci
    // (L2): con la voce ancora vuota il server usa da se' quella scelta.
    const pronto = saluto?.frase === frase ? saluto.audio : null;
    saluto = null;
    const audio = await (pronto || audioSaluto(frase).catch((e) => e));
    if (mio !== turno || el.hidden) return;
    let detto = false;
    if (!(audio instanceof Error)) {
      imposta("parla");
      canta(frase);
      detto = (await suonaFrase(audio, mio)) !== "errore";
    }
    if (mio !== turno || el.hidden) return;
    if (!detto) {
      // Senza voce la frase resta scritta: il tempo di leggerla, poi si ascolta.
      imposta("parla", "");
      sottotitola(frase, "jack");
      await new Promise((fatto) => setTimeout(fatto, 2500));
    }
    if (mio === turno && !el.hidden) ascolta();
  }

  function chiudi() {
    if (el.hidden || stato === "spento") return;
    const riaggancia = inChiamata;
    turno += 1;
    risposta = null;
    daRichiamo = false;
    clearTimeout(attesaPronto);
    imposta("spento", "");
    smettiDiAscoltare();
    fermaAudio();
    document.body.classList.remove("voce-attiva");
    window.JACK_VOCE_ATTIVA = false;
    guida = false;
    microfonoSpento = false;
    // L'aspetto della chiamata (scena scura, cornetta) resta fino alla fine dell'uscita: niente lampo bianco.
    if (inChiamata) { inChiamata = false; clearInterval(orologio); orologio = null; }
    chiudiChiamata();
    window.JackAscolto?.rilascia?.(); // il microfono tenuto aperto si chiude sempre con lo schermo
    esci(riaggancia);
  }

  el.addEventListener("click", (e) => {
    const azione = e.target.closest("[data-azione]")?.dataset.azione;
    if (!azione || stato === "spento") return;
    if (azione === "chiudi") { chiudi(); return; }
    if (azione === "voci") { apriGalleria(); return; }
    sbloccaAudio();
    // Una frase ferma (una telefonata, le cuffie, il browser): il tocco la fa ripartire da dove era.
    if (sospesa && stato === "pausa" && (azione === "sfera" || !inChiamata)) { riprendiSospesa(); return; }
    if (azione === "muto") {
      if (inChiamata) cambiaMuto();
      else if (stato === "ascolto" || stato === "prepara") { smettiDiAscoltare(); clearTimeout(attesaPronto); imposta("pausa"); }
      else if (stato === "parla" || stato === "pensa") { turno += 1; fermaAudio(); imposta("pausa"); }
      else if (stato === "pausa") ascolta();
    } else if (azione === "sfera") {
      if (stato === "parla" || stato === "pensa") interrompi(); // interrompi Jack e parla tu
      else if (stato === "ascolto") {
        // Tocco mentre ascolto: "ho finito di parlare".
        toccoUsato();
        ascolto?.stop();
      } else if (stato === "pausa") ascolta();
      else if (stato === "muto") cambiaMuto();
    }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !el.hidden && galleria.hidden) chiudi(); });
  btn.addEventListener("click", () => apri({ daTasto: true }));
  window.addEventListener("jack-microfono", (e) => { microfonoOccupato = !!e.detail; aggiornaRichiamo(); });
  window.addEventListener("jack-voce-opzioni", () => { guastiRichiamo = 0; pausaRichiamoFino = 0; mancati = 0; pauseLunghe = 0; aggiornaRichiamo(); });
  document.addEventListener("visibilitychange", aggiornaRichiamo);
  document.addEventListener("visibilitychange", () => {
    if (el.hidden || stato === "spento") return;
    if (document.hidden) {
      if (SU_TELEFONO && (stato === "ascolto" || stato === "prepara")) messoDaParte();
      return;
    }
    tieniAcceso();
    if (inSfondo && stato === "pausa") {
      inSfondo = false;
      if (inChiamata) ascolta();
    }
  });
  aggiornaRichiamo();
})();
