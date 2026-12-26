// Ascolto della voce: conversazione a voce, microfono della chat (dettatura e vocali), interprete e «Jack guarda».
//
// Registra sempre l'audio (funziona ovunque, anche nell'app Android). Le parole mentre parli
// arrivano solo dal riconoscimento del browser, se c'e'. Al server va UNA richiesta per frase,
// quando hai finito di parlare: prima partivano richieste a ogni pausa e ogni 3 secondi, e la
// quota gratuita di trascrizione (la stessa per tutti) finiva e bloccava la voce.
// Il testo finale lo fa il server; se non risponde, valgono solo le parole che il browser ha dato per certe.
//
// Il volume si controlla ogni 70 ms. Conta come voce solo un suono che dura: almeno 3 controlli su 8 sopra la soglia
// (una porta che sbatte o un colpo di tosse no, un «sì» sì), oppure 5 su 8 appena sopra il rumore: una voce bassa, o il
// telefono lontano. Prima quella si buttava («Non ti ho sentito»), ma il server la capisce benissimo (26/12). Il rumore di fondo si segue sempre, anche quando resta
// alto (TV, musica, macchina), e ogni frase ha un tetto: l'ascolto finisce comunque.
(() => {
  "use strict";

  const Riconoscimento = window.SpeechRecognition || window.webkitSpeechRecognition;
  // L'iPad si presenta come un Mac: lo tradisce lo schermo a tocco.
  const SU_TELEFONO = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  const OGNI = 70;  // ms tra un controllo del volume e il successivo
  const BIP = 250;  // ms dopo «pronto»: li' suona il bip, che non conta come voce e non insegna il rumore
  const CODA = 320; // ms che si registrano ancora dopo uno stop a mano: l'ultima sillaba non si taglia
  let contesto = null;
  let attivi = 0;   // ascolti in corso
  let aperti = 0;   // microfoni aperti: «jack-microfono» false solo quando si chiude l'ultimo
  let riposo = 0;
  // In chiamata il microfono resta aperto tra una frase e l'altra (avvia({ tieni: true })): riaprirlo ogni volta
  // costava mezzo secondo e si perdeva l'inizio di quello che dicevi («ciao Jack» diventava «cia»).
  let tenuto = null; // { flusso, dispositivo }
  const sessioni = new Set(); // gli ascolti in corso, col loro microfono
  const vivo = (flusso) => flusso.getAudioTracks().some((t) => t.readyState === "live");
  const chiudiFlusso = (flusso) => flusso?.getTracks().forEach((x) => x.stop());
  // La chiamata e' finita: il microfono tenuto si chiude e quello che stava ascoltando li' si annulla.
  function rilascia() {
    const t = tenuto;
    tenuto = null;
    if (!t) return;
    for (const s of [...sessioni]) if (s.flusso === t.flusso) s.annulla();
    chiudiFlusso(t.flusso);
  }
  // Il microfono tenuto aperto in chiamata (per «interrompimi parlando»), o null.
  const flussoTenuto = () => (tenuto && vivo(tenuto.flusso) ? tenuto.flusso : null);

  // Il motore audio condiviso: bip e volume del microfono (lo usano anche lo squillo, la voce di Jack e la
  // conversazione a voce). Va ripreso con sblocca() prima di usarlo: chiuso o sospeso, qui riparte.
  function audio() {
    if (!contesto || contesto.state === "closed") contesto = new (window.AudioContext || window.webkitAudioContext)();
    if (contesto.state !== "running") contesto.resume().catch(() => {});
    riposa();
    return contesto;
  }
  // Dieci secondi dopo l'ultimo uso il motore audio si sospende: non tiene sveglio l'audio del telefono e non consuma
  // batteria. Mai mentre si ascolta o mentre lo usano la conversazione a voce, lo squillo o la voce di Jack.
  function riposa() {
    clearTimeout(riposo);
    riposo = setTimeout(() => {
      if (!contesto || contesto.state !== "running") return;
      if (attivi || document.body?.classList.contains("voce-attiva") || document.querySelector(".chiamata") || window.JackAudio?.inCorso?.()) { riposa(); return; }
      contesto.suspend().catch(() => {});
    }, 10000);
  }
  // Sul telefono la pressione del dito non sblocca l'audio, il rilascio si': se intanto si ascolta, il motore riparte li'.
  for (const tipo of ["pointerup", "touchend", "keydown"]) {
    window.addEventListener(tipo, () => { if (attivi && contesto && contesto.state !== "running") contesto.resume().catch(() => {}); }, { capture: true, passive: true });
  }

  // Un tocco leggerissimo dove il telefono sa vibrare (su iPhone non c'e').
  function vibra() {
    try { if (navigator.userActivation?.hasBeenActive !== false) navigator.vibrate?.(10); } catch { /* niente vibrazione */ }
  }

  // Un solo suono morbido e basso: sale quando Jack comincia ad ascoltare, scende quando ha capito.
  function suono(inizio = true) {
    try {
      const c = audio();
      const t = c.currentTime + 0.005;
      const o = c.createOscillator();
      const g = c.createGain();
      o.type = "sine";
      o.frequency.setValueAtTime(inizio ? 660 : 990, t);
      o.frequency.exponentialRampToValueAtTime(inizio ? 990 : 660, t + 0.12);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.07, t + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.2);
      o.connect(g).connect(c.destination);
      o.start(t);
      o.stop(t + 0.21);
    } catch {
      /* senza audio si ascolta lo stesso */
    }
    vibra();
  }

  // Volume in decibel, da 0 a 1: una stanza zitta ~0,15, una voce normale 0,45-0,8 (lineare era piatto o pieno).
  const inDecibel = (v) => (v > 0 ? Math.max(0, Math.min(1, (20 * Math.log10(v) + 52) / 40)) : 0);
  const contaUno = (m) => { let n = 0; for (; m; m &= m - 1) n += 1; return n; };
  // Il volume (RMS, da 0 a 1) degli ultimi ~20 ms di microfono. Coi numeri decimali anche una stanza zitta ha un valore.
  function misuratore(a) {
    if (typeof a.getFloatTimeDomainData === "function") {
      const dati = new Float32Array(a.fftSize);
      const misura = () => { a.getFloatTimeDomainData(dati); let s = 0; for (let i = 0; i < dati.length; i++) s += dati[i] * dati[i]; return Math.sqrt(s / dati.length); };
      misura.precisa = true;
      return misura;
    }
    const dati = new Uint8Array(a.fftSize);
    return () => { a.getByteTimeDomainData(dati); let s = 0; for (let i = 0; i < dati.length; i++) { const x = (dati[i] - 128) / 128; s += x * x; } return Math.sqrt(s / dati.length); };
  }
  let LETTERA;
  try { LETTERA = new RegExp("[\\p{L}\\p{N}]", "u"); } catch { LETTERA = /[0-9A-Za-z\u00c0-\u024f]/; }
  // Una trascrizione fatta solo di punteggiatura («.», «…») non e' una domanda.
  const haParole = (t) => LETTERA.test(t || "");
  const unisci = (...pezzi) => pezzi.join(" ").replace(/\s+/g, " ").trim();
  // Perche' il microfono non si apre, detto giusto (prima era sempre «serve il permesso»).
  function perche(e) {
    const nome = String(e?.name || "");
    if (!navigator.mediaDevices?.getUserMedia) return "Questo dispositivo non riesce a registrare l'audio.";
    if (/NotFound|DevicesNotFound|Overconstrained/.test(nome)) return "Non trovo un microfono su questo dispositivo.";
    if (/NotReadable|TrackStart|AbortError/.test(nome)) return "Il microfono è usato da un'altra app o da una chiamata: chiudila e riprova.";
    return "Serve il permesso del microfono: consentilo e riprova.";
  }
  // Un registratore che non serve piu': niente piu' pezzi ne' avvisi, e si ferma.
  function scarta(r) {
    if (!r) return;
    r.ondataavailable = r.onstop = r.onerror = r.onstart = null;
    try { if (r.state !== "inactive") r.stop(); } catch { /* gia' fermo */ }
  }
  // Il formato che questo browser sa registrare (su iPhone mp4).
  const tipoRegistrazione = () => ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"].find((t) => window.MediaRecorder?.isTypeSupported?.(t)) || "";

  // --- Parlare sopra a Jack: l'inizio della frase non si perde --------------------------------------------------------
  // Chi controlla se interrompi Jack (voce.js) accende questo registratore al primo suono forte, sul microfono che gia'
  // ascolta. Quando e' sicuro che sei tu (circa 0,3 s dopo), avvia({ anticipo }) continua con lo stesso microfono e la
  // stessa registrazione. Prima il microfono si chiudeva e se ne apriva un altro, e si perdeva da mezzo secondo a quasi
  // un secondo di quello che dicevi («ciao Jack, aspetta» diventava «aspetta»). Se era solo un rumore, butta() lo ferma
  // e al server non va niente.
  function anticipa(flusso) {
    if (!flusso || !vivo(flusso) || !window.MediaRecorder) return null;
    const tipo = tipoRegistrazione();
    let r;
    try { r = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined); } catch { return null; }
    const preso = { flusso, registratore: r, pezzi: [], tipo, partito: 0, butta() { scarta(preso.registratore); preso.registratore = null; } };
    r.ondataavailable = (e) => { if (e.data?.size) preso.pezzi.push(e.data); };
    r.onstart = () => { preso.partito = performance.now(); };
    r.onerror = () => preso.butta(); // l'ascolto, se arriva, ne fa partire uno suo sullo stesso microfono
    try { r.start(250); } catch { return null; }
    return preso;
  }
  // Il microfono passato all'ascolto che poi non e' partito (muto, app in sfondo): via la registrazione, e si chiude il
  // microfono, se non e' quello tenuto aperto per la chiamata.
  function molla(preso) {
    if (!preso) return;
    preso.butta?.();
    if (preso.flusso && preso.flusso !== tenuto?.flusso) chiudiFlusso(preso.flusso);
  }

  // --- I puntini della tua voce ---------------------------------------------------------------------------------------
  // Un campo di puntini fermi, appena visibili: la voce ci passa dentro da destra a sinistra come un'onda morbida, e i
  // puntini che tocca crescono e si accendono (dal colore di Jack, adesso, a quello del testo). Nel silenzio respira solo la
  // riga di mezzo. Sono gli stessi puntini della sfera di Jack (26/12/2026: prima era una linea, e
  // sembrava un battito del cuore). Disegna col motore unico delle animazioni (JackAnima); se manca (una pagina vecchia
  // rimasta in memoria), a ogni campione. Con «riduci movimento» o le animazioni spente stanno fermi e solo la loro
  // opacita' segue la voce.
  // onde() restituisce { el, livello(v) }, con v da 0 a 1 ogni ~70 ms; il numero che si passava (le barre) non serve.
  const fermoOra = () => (window.JackAnima ? !!window.JackAnima.fermo
    : !!(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.animazioni === "off"));
  // Il volume di una stanza zitta (~0,15) non muove i puntini.
  const ampiezza = (v) => Math.max(0, Math.min(1, (v - 0.25) / 0.6));

  function onde() {
    const el = document.createElement("canvas");
    el.className = "onde filo";
    el.setAttribute("aria-hidden", "true");
    let q = window.JackAnima?.qualita ?? (window.JACK_DISPOSITIVO_LEGGERO ? 0 : 2);
    let punti = q === 0 ? 32 : 64; // 64 campioni = 4,5 s di voce; al livello leggero 32
    let valori = new Float32Array(punti);
    let ultimo = -1e9;
    let larga = 0, alta = 0, dpr = 1, unoAUno = false, uguali = 0;
    let g = null, colore = "", sfuma = null, tinta = null, campo = null;
    let inCiclo = false;

    // Il colore del testo del tema di adesso, come lo scrive il CSS (il canvas capisce ogni colore CSS).
    const valido = (c) => { if (!c) return false; g.fillStyle = "#010203"; g.fillStyle = c; return g.fillStyle !== "#010203"; };
    const leggiColore = () => {
      const s = getComputedStyle(el);
      const c = s.getPropertyValue("--testo").trim();
      return valido(c) ? c : valido(s.color) ? s.color : "#808080";
    };
    // Misure e pennello: al ridimensionamento, all'inizio di ogni ascolto e se cambia la qualita'.
    const liscio = (i) => ampiezza(0.25 * valori[i > 0 ? i - 1 : i] + 0.5 * valori[i] + 0.25 * valori[i < punti - 1 ? i + 1 : i]);
    const prepara = () => {
      if (larga < 1 || alta < 1) return false;
      dpr = unoAUno ? 1 : Math.min(window.devicePixelRatio || 1, q >= 2 ? 2 : q === 1 ? 1.5 : 1);
      const L = Math.max(1, Math.min(4096, Math.round(larga * dpr))), A = Math.max(1, Math.min(512, Math.round(alta * dpr)));
      if (el.width !== L || el.height !== A) { el.width = L; el.height = A; sfuma = null; }
      campo = null;
      g = g || el.getContext("2d");
      if (!g) return false;
      if (!colore) colore = leggiColore();
      if (!sfuma) {
        // Da destra il colore di Jack (quello che dici adesso), che andando via diventa quello del testo.
        const accento = getComputedStyle(el).getPropertyValue("--accento").trim();
        tinta = g.createLinearGradient(0, 0, L, 0);
        tinta.addColorStop(0, colore);
        tinta.addColorStop(0.35, colore);
        tinta.addColorStop(1, valido(accento) ? accento : colore);
        // Il primo 18% a sinistra sfuma: i puntini vengono dal nulla. Il gradiente si rifa' solo qui.
        sfuma = g.createLinearGradient(0, 0, L * 0.18, 0);
        sfuma.addColorStop(0, "rgba(0,0,0,1)");
        sfuma.addColorStop(1, "rgba(0,0,0,0)");
      }
      return true;
    };
    // f: da 0 a 1, quanto e' scivolato a sinistra dall'ultimo campione. Il campione nuovo entra da destra.
    const disegna = (f) => {
      if (!g || !colore || !el.width) return;
      const L = el.width, A = el.height, meta = A / 2;
      g.clearRect(0, 0, L, A);
      const fermo = fermoOra(), n = punti, passo = 6 * dpr, colonne = Math.floor(L / passo), margine = (L - (colonne - 1) * passo) / 2;
      const file = Math.max(1, Math.floor((meta / dpr - 2.4) / 6)); // quante file di puntini stanno sopra quella di mezzo
      const largo = Math.max(passo, L / (n - 4)); // quanto spazio prende un campione (70 ms) mentre scorre
      const tempo = performance.now() / 1000;
      // Il campo a riposo: uguale a ogni fotogramma, si disegna una volta e poi si incolla.
      if (!campo) {
        campo = document.createElement("canvas");
        campo.width = L; campo.height = A;
        const c = campo.getContext("2d");
        c.fillStyle = colore;
        for (let r = -file; r <= file; r++) {
          c.globalAlpha = 0.17 * (1 - 0.55 * Math.abs(r) / file);
          c.beginPath();
          for (let k = 0; k < colonne; k++) { const x = margine + k * passo, y = meta + r * passo; c.moveTo(x + 0.9 * dpr, y); c.arc(x, y, 0.9 * dpr, 0, 6.2832); }
          c.fill();
        }
      }
      g.drawImage(campo, 0, 0);
      g.fillStyle = tinta || colore;
      g.globalAlpha = 0.92;
      g.beginPath();
      for (let k = 0; k < colonne; k++) {
        const x = margine + k * passo;
        // Il livello in questo punto, tra un campione e l'altro senza scalini.
        const s = fermo ? -1 : n - 2 - (L - x) / largo + f, i = Math.floor(s), q0 = s - i, w = q0 * q0 * (3 - 2 * q0);
        const v = i < 0 ? 0 : liscio(i) * (1 - w) + liscio(Math.min(n - 1, i + 1)) * w;
        const alto = v * (file + 0.9), respiro = fermo ? 1.1 : 1.25 + 0.25 * Math.sin(tempo * 2.6 - k * 0.32);
        for (let r = 0; r <= file; r++) {
          const quanto = Math.min(1, Math.max(0, alto - r + 0.35)); // il puntino in cima cresce, non compare di colpo
          const raggio = Math.max(r ? 0 : respiro, (2.35 - 0.95 * r / (file + 1)) * quanto) * dpr;
          if (raggio < 0.9 * dpr) break;
          for (let y = meta - r * passo; ; y = meta + r * passo) {
            g.moveTo(x + raggio, y); g.arc(x, y, raggio, 0, 6.2832);
            if (y >= meta) break;
          }
        }
      }
      g.fill();
      g.globalAlpha = 1;
      if (sfuma) {
        g.globalCompositeOperation = "destination-out";
        g.fillStyle = sfuma;
        g.fillRect(0, 0, Math.ceil(L * 0.18), A);
        g.globalCompositeOperation = "source-over";
      }
    };
    const cambiaQualita = (nuova) => {
      q = nuova;
      const n = q === 0 ? 32 : 64;
      if (n !== punti) {
        const altri = new Float32Array(n), quanti = Math.min(n, punti);
        altri.set(valori.subarray(punti - quanti), n - quanti);
        valori = altri;
        punti = n;
      }
      prepara();
    };
    // Un fotogramma del motore: scorre finche' arrivano campioni, poi si ferma da solo.
    const giro = (dt, ora, qq) => {
      if (qq !== undefined && qq !== q) cambiaQualita(qq);
      disegna(Math.min(1, Math.max(0, (ora - ultimo) / OGNI)));
      if (ora - ultimo < 250 && !fermoOra()) return true;
      inCiclo = false;
      return false;
    };

    if (window.ResizeObserver) {
      new ResizeObserver((voci) => {
        const r = voci[voci.length - 1].contentRect;
        // Se nessuno stile da' la misura al canvas, la sua larghezza segue i pixel disegnati e crescerebbe a ogni giro
        // (due misure di fila uguali ai pixel): allora si resta a un pixel per punto.
        if (!unoAUno) {
          uguali = (window.devicePixelRatio || 1) > 1 && Math.round(r.width) === el.width ? uguali + 1 : 0;
          if (uguali >= 2) unoAUno = true;
        }
        larga = r.width;
        alta = r.height;
        if (larga < 1 || alta < 1) { valori.fill(0); return; } // nascosto: la prossima volta riparte dritto
        if (prepara()) disegna(1);
      }).observe(el);
    }

    return {
      el,
      livello(v) {
        const ora = performance.now();
        if (ora - ultimo > 1000) {
          // Un ascolto nuovo: si riparte da una riga sola, col colore del tema di adesso.
          valori.fill(0);
          colore = "";
          sfuma = null;
          // La misura non e' ancora arrivata (il canvas e' appena comparso): la si prende adesso, una volta.
          if ((larga < 1 || alta < 1) && el.isConnected) { const r = el.getBoundingClientRect(); larga = r.width; alta = r.height; }
          if (prepara()) disegna(1);
        }
        valori.copyWithin(0, 1);
        valori[punti - 1] = v > 0 ? Math.min(1, v) : 0;
        ultimo = ora;
        if (fermoOra()) {
          el.style.opacity = (0.35 + 0.65 * ampiezza(v)).toFixed(2);
          return;
        }
        if (el.style.opacity) el.style.opacity = "";
        const anima = window.JackAnima;
        if (!anima?.aggiungi) { disegna(1); return; }
        if (!inCiclo) { inCiclo = true; anima.aggiungi(giro); }
      },
    };
  }

  // contesto: le ultime parole dette (da Jack o da te): aiutano il server a scrivere giusti i nomi e le parole dubbie.
  async function trascrivi(pezzi, tipo, lingua = "auto", contesto = "") {
    const dati = new FormData();
    dati.append("lingua", lingua);
    if (contesto) dati.append("contesto", contesto.slice(-300));
    dati.append("audio", new Blob(pezzi, { type: tipo || "audio/webm" }), tipo.includes("mp4") ? "voce.m4a" : "voce.webm");
    const manda = () => fetch("/api/voce/trascrivi", { method: "POST", body: dati });
    let r;
    try {
      // Un buco della rete del telefono non butta la frase: si riprova una volta, un attimo dopo.
      r = await manda().catch(() => new Promise((fatto) => setTimeout(fatto, 600)).then(manda));
    } catch {
      // Senza rete il browser da' un errore in inglese («Failed to fetch»), che finiva sullo schermo.
      throw new Error("Connessione assente: riprova tra poco.");
    }
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || "Non ho capito.");
    return (d.testo || "").trim();
  }

  // La frase e' rimasta a meta'? «Domani devo andare a», «perché», una virgola: chi parla sta solo pensando.
  const A_META = new Set(("e ed o od oppure ma però che di del dello della dei degli delle a ad al allo alla ai agli alle da dal dalla dai dalle in nel nello nella nei nelle con col su sul sulla sui sulle per tra fra " +
    "il lo gli le un uno una un' se quando perché perche siccome mentre cioè cioe tipo quindi allora anche non mi ti si mio mia tuo tua suo sua questo questa quel quella ogni ehm uhm mmm eh " +
    "and or but the of with for because my your this that y pero porque el los las et mais que les des und oder aber weil der das").split(" "));
  function aMeta(testo) {
    const t = (testo || "").trim();
    if (/[,;:…–-]$|\.\.\.$/.test(t)) return true;
    if (/[?!]$/.test(t)) return false;
    const parole = t.toLowerCase().replace(/[.\s]+$/, "").split(/\s+/);
    return parole.length > 1 && A_META.has(parole[parole.length - 1].replace(/’/g, "'"));
  }
  const PENSA = 2600; // ms in piu' che si aspettano se la frase e' rimasta a meta'
  // Una voce appena sopra il rumore si manda. Se pero' il server non ci trova parole (un ventilatore, la TV di la') la
  // prossima volta serve un suono piu' forte: in chiamata un rumore non consuma i minuti di ascolto.
  let prudenza = 1;

  // opzioni, tutte facoltative:
  //   silenzio: ms di pausa dopo cui si ferma da solo; attesa: ms senza sentire nulla prima di smettere (con tieni si
  //   ricomincia in silenzio, senza bip e senza trascrizioni); tetto: ms al massimo per una frase;
  //   dispositivo, lingua, tieni (il microfono resta aperto: in chiamata);
  //   registra: true -> niente trascrizione, si chiama fine({ blob, tipo, durata (secondi), livelli (da 0 a 1, uno ogni
  //   70 ms), parlato }): e' il vocale;
  //   anticipo: da anticipa(), oppure { flusso }: un microfono gia' aperto (e magari gia' in registrazione) da usare
  //   invece di aprirne uno nuovo; avvia() lo prende in carico: lo chiude, o lo lascia alla chiamata se e' quello tenuto;
  //   continua: true -> alla pausa la frase va a trascrivere ma il microfono resta acceso: se riprendi a parlare il pezzo
  //   nuovo si aggiunge, se la frase e' rimasta a meta' si aspetta ancora un po';
  //   contesto: testo, o funzione che lo da': le ultime parole di Jack;
  //   pronto(): la registrazione e' partita davvero (MediaRecorder onstart). Il bip e «Ti ascolto…» vanno messi li';
  //   silenzio(frazione) oppure anello(frazione), se silenzio e' una funzione (e allora la pausa in ms va in «pausa»):
  //   0 mentre parli, poi sale fino a 1 quando l'ascolto sta per chiudersi;
  //   parole(testo), livello(v) (da 0 a 1, in decibel), chiuso(), errore(messaggio),
  //   fine(testo, info): info = { riserva: true } se il testo e' quello del browser (il server non ha risposto).
  function avvia(opzioni = {}) {
    window.JackAudio?.ferma?.(); // la voce di Jack (e la lettura ad alta voce) non finisce nella registrazione
    // Il motore audio riparte adesso, dentro il tocco che ha avviato l'ascolto (su iPhone dopo non si potrebbe).
    try { audio(); } catch { /* senza audio si registra lo stesso */ }
    const registra = !!opzioni.registra;
    const preso = opzioni.anticipo || null; // il microfono di chi ti sentiva parlare sopra a Jack (anticipa)
    const continua = !!opzioni.continua && !registra;
    const contestoDi = () => { try { return String((typeof opzioni.contesto === "function" ? opzioni.contesto() : opzioni.contesto) || ""); } catch { return ""; } };
    const { dispositivo = "", lingua = "auto", tieni = false, parole, pronto = () => {}, livello = () => {}, chiuso = () => {}, fine = () => {}, errore = () => {} } = opzioni;
    const silenzio = typeof opzioni.silenzio === "number" ? opzioni.silenzio : typeof opzioni.pausa === "number" ? opzioni.pausa : registra ? Infinity : 1300;
    const quasiFine = [opzioni.silenzio, opzioni.anello].find((f) => typeof f === "function") || null;
    const attesa = typeof opzioni.attesa === "number" ? opzioni.attesa : registra ? Infinity : 9000;
    // Quando decide il dito (tieni premuto, vocale) conta anche una voce bassa.
    const premuto = registra || silenzio >= 60000;
    // Con la TV accesa o in macchina il silenzio puo' non arrivare mai: ogni frase ha un tetto (prima 5 minuti per
    // tutti, un quarto dei minuti gratuiti del giorno).
    const tetto = typeof opzioni.tetto === "number" ? opzioni.tetto : silenzio <= 2000 ? 60000 : silenzio <= 10000 ? 120000 : 300000;

    let flusso = null;
    let sorgente = null;
    let misura = null;
    let registratore = null;
    let daScartare = null; // in chiamata, il registratore del giro prima finche' il nuovo non e' partito
    let tipo = "";
    let pezzi = [];
    let controllo = 0;
    let coda = 0;
    let annullato = false;
    let fermato = false;
    let aMano = false;
    let finito = false;
    let microfonoChiuso = false;
    let alFermoGia = false;
    let tAvvio = 0;
    let tPronto = 0;
    let inizioGiro = 0;
    // Il rilevatore della voce
    let fondo = 0.008;
    let maschera = 0;
    let deboli = 0;       // gli ultimi 8 controlli appena sopra il rumore
    let soloDebole = false; // la voce si e' sentita solo cosi'
    let massimo = 0;      // il volume piu' alto dell'ascolto
    let parlato = false;
    // La frase a pezzi (continua): i testi gia' chiesti al server, in ordine
    const parti = [];     // { testo, sbaglio, arrivato: Promise }
    let inVolo = 0;
    let inPausa = false;  // l'ultimo pezzo e' partito e tu non hai ripreso a parlare
    let ultimoSuono = 0;
    let picco = 0;
    let muti = 0;
    let cieco = false;
    const storia = new Float32Array(22); // ~1,5 s di volumi: il fondo e' il piu' basso
    let pos = 0;
    let pieni = 0;
    const livelli = [];
    // Il riconoscimento del browser (solo sul computer)
    let ric = null;
    let dalBrowser = "";
    let fissato = "";
    let certe = "";
    let ultimaParola = 0;
    let riavvii = 0;
    let ricNegato = false;
    let ricFinito = true;
    let risolviRic = null;

    const voce = { get flusso() { return flusso; }, annulla: () => comando.annulla() };
    sessioni.add(voce);
    attivi += 1;

    // Tutto finito: niente piu' callback.
    const termina = () => {
      if (finito) return false;
      finito = true;
      chiudiRic();
      sessioni.delete(voce);
      attivi = Math.max(0, attivi - 1);
      riposa();
      return true;
    };
    const daiFine = (...a) => { if (termina()) fine(...a); };
    const daiErrore = (m) => { if (termina()) errore(m); };

    // Smette di misurare e chiude il microfono (quello tenuto per la chiamata resta aperto).
    const chiudiMicrofono = (subito = false) => {
      clearInterval(controllo);
      controllo = 0;
      clearTimeout(coda);
      try { sorgente?.disconnect(); } catch { /* gia' staccata */ }
      sorgente = null;
      misura = null;
      if (microfonoChiuso) return;
      microfonoChiuso = true;
      livello(0);
      quasiFine?.(0);
      const f = flusso;
      const libera = () => {
        if (f && f !== tenuto?.flusso) chiudiFlusso(f);
        aperti = Math.max(0, aperti - 1);
        if (!aperti) window.dispatchEvent(new CustomEvent("jack-microfono", { detail: false }));
      };
      // Senza fretta il microfono si chiude un attimo dopo: il bip di fine (in chiuso) suona ancora a microfono aperto,
      // e su iPhone col silenzioso cosi' si sente.
      if (subito || !f || f === tenuto?.flusso) libera();
      else setTimeout(libera, 300);
    };

    // --- Riconoscimento del browser: le parole in tempo reale sul computer, e una riserva se il server non risponde.
    const chiudiRic = () => {
      const r = ric;
      ric = null;
      ricFinito = true;
      risolviRic?.();
      if (!r) return;
      r.onend = r.onresult = r.onerror = null;
      try { r.abort(); } catch { /* gia' fermo */ }
    };
    const fermaRiconoscimento = () => {
      if (!ric || ricFinito) return;
      try { ric.stop(); } catch { ricFinito = true; } // stop, non abort: arrivano ancora le parole sicure
    };
    // Le parole che il browser ha dato per certe (mai quelle provvisorie: «cia» invece di «ciao Jack»).
    // Si aspetta che il riconoscimento finisca, al massimo 700 ms.
    const paroleSicure = () => new Promise((fatto) => {
      const testo = () => unisci(fissato, certe);
      if (!ric || ricFinito) { fatto(testo()); return; }
      const t = setTimeout(() => { risolviRic = null; fatto(testo()); }, 700);
      risolviRic = () => { clearTimeout(t); risolviRic = null; fatto(testo()); };
    });
    const avviaRiconoscimento = () => {
      try {
        ric = new Riconoscimento();
        // Lingua automatica: il testo vero lo fa il server; le parole in tempo reale seguono la lingua di Jack.
        ric.lang = { it: "it-IT", en: "en-US", es: "es-ES", fr: "fr-FR", de: "de-DE", pt: "pt-PT", ro: "ro-RO", sq: "sq-AL", pl: "pl-PL", uk: "uk-UA", ru: "ru-RU", nl: "nl-NL", tr: "tr-TR", ar: "ar-EG", zh: "zh-CN", ja: "ja-JP", hi: "hi-IN", bn: "bn-BD" }[lingua] || window.LOCALE_APP || navigator.language || "it-IT";
        ric.interimResults = true;
        ric.continuous = true;
        ric.onresult = (e) => {
          let tutte = "", sicure = "";
          for (let i = 0; i < e.results.length; i++) {
            const r = e.results[i], t = r[0]?.transcript || "";
            tutte += " " + t;
            if (r.isFinal) sicure += " " + t;
          }
          certe = unisci(sicure);
          dalBrowser = unisci(fissato, tutte);
          ultimaParola = performance.now();
          if (dalBrowser && !fermato) parole?.(dalBrowser);
        };
        ric.onerror = (e) => { if (e.error === "not-allowed" || e.error === "service-not-allowed") ricNegato = true; };
        ric.onend = () => {
          fissato = unisci(fissato, certe);
          certe = "";
          // Il browser lo chiude da solo dopo una pausa lunga o dopo circa un minuto: riparte, al massimo 5 volte.
          if (ric && !fermato && !annullato && !ricNegato && riavvii < 5) {
            riavvii += 1;
            try { ric.start(); return; } catch { /* non riparte: restano le parole avute */ }
          }
          ricFinito = true;
          risolviRic?.();
        };
        ricFinito = false;
        ric.start();
      } catch {
        ric = null;
        ricFinito = true;
      }
    };

    const segnaPronto = (ora) => {
      if (tPronto) return;
      tPronto = inizioGiro = ora;
      if (annullato || finito) return;
      if (registra) vibra(); // il vocale non ha il bip: basta un tocco leggero
      pronto();
    };

    // Fine decisa dall'ascolto (silenzio, attesa, tetto): niente coda, la pausa c'e' gia' stata.
    const ferma = () => {
      if (fermato) return;
      fermato = true;
      try { if (registratore?.state === "recording") registratore.stop(); else alFermo(); } catch { alFermo(); }
    };

    // In chiamata, se l'attesa scade senza voce, si ricomincia in silenzio: un registratore nuovo sullo stesso
    // microfono e solo dopo via il vecchio coi suoi pezzi. Nessun buco, nessun bip, nessuna trascrizione: il silenzio
    // non va al server e non conta nei minuti.
    const riarma = (ora) => {
      const vecchio = registratore, pezziVecchi = pezzi, suoi = [];
      let nuovo;
      try {
        nuovo = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined);
        nuovo.ondataavailable = (e) => { if (e.data?.size) suoi.push(e.data); };
        nuovo.onstop = alFermo;
        nuovo.onstart = () => { if (daScartare === vecchio) daScartare = null; scarta(vecchio); };
        nuovo.onerror = () => {
          if (daScartare !== vecchio || registratore !== nuovo) return;
          // Il nuovo non parte: si torna al vecchio e il giro si chiude come una volta.
          scarta(nuovo);
          registratore = vecchio;
          pezzi = pezziVecchi;
          daScartare = null;
          ferma();
        };
        nuovo.start(250);
      } catch {
        scarta(nuovo);
        ferma();
        return;
      }
      daScartare = vecchio;
      registratore = nuovo;
      pezzi = suoi;
      inizioGiro = ora;
      maschera = deboli = 0;
      riavvii = 0;
    };

    // Il testo dei pezzi arrivati fin qui, e una richiesta per un pezzo.
    const detto = () => unisci(...parti.map((p) => p.testo || ""));
    const chiedi = (fermo, audioPezzi, audioTipo) => {
      const p = { testo: "", sbaglio: null };
      const prima = detto() || contestoDi();
      parti.push(p);
      inVolo += 1;
      p.arrivato = fermo
        .then(() => (annullato || finito ? "" : trascrivi(audioPezzi, audioTipo, lingua, prima)))
        .then((t) => { if (haParole(t)) p.testo = t; }, (e) => { p.sbaglio = e; })
        .then(() => { inVolo -= 1; });
      return p.arrivato;
    };
    // La pausa e' arrivata ma il microfono resta acceso: un registratore nuovo parte, e solo dopo quello di prima si
    // ferma e il suo audio va al server (come riarma, nessun buco). Prima chi riprendeva a parlare un attimo dopo la
    // pausa perdeva tutto quello che diceva da li' in poi.
    const taglia = () => {
      const vecchio = registratore, pezziVecchi = pezzi, suoi = [];
      let nuovo, passato = false, attesaAvvio = 0;
      const passa = () => {
        if (passato) return;
        passato = true;
        clearTimeout(attesaAvvio);
        if (finito || annullato) { scarta(vecchio); return; }
        try { vecchio.stop(); } catch { /* gia' fermo: vale quello che c'e' */ }
      };
      try {
        nuovo = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined);
        nuovo.ondataavailable = (e) => { if (e.data?.size) suoi.push(e.data); };
        nuovo.onstop = alFermo;
        nuovo.onstart = passa;
        nuovo.onerror = passa;
        nuovo.start(250);
      } catch {
        scarta(nuovo);
        ferma();
        return;
      }
      chiedi(new Promise((fermo) => { vecchio.onstop = fermo; }), pezziVecchi, vecchio.mimeType || tipo)
        .then(() => { const t = detto(); if (t && !fermato && !finito) parole?.(t); });
      attesaAvvio = setTimeout(passa, 400); // se il nuovo non dice di essere partito si va avanti lo stesso
      registratore = nuovo;
      pezzi = suoi;
      maschera = deboli = 0;
      parlato = false;
      inPausa = true;
    };
    // Hai finito davvero: si chiude col testo che c'e' gia'. L'audio dopo l'ultimo pezzo e' solo silenzio.
    const concludi = () => {
      if (fermato) return;
      fermato = true;
      const r = registratore;
      registratore = null;
      scarta(r);
      alFermo();
    };

    const controlla = () => {
      const ora = performance.now();
      let v = 0;
      try { v = misura ? misura() : 0; } catch { v = 0; }
      const l = inDecibel(v);
      livello(l);
      if (!tPronto) {
        if (ora - tAvvio < 2000) return;
        segnaPronto(ora); // il registratore non l'ha detto: si va avanti lo stesso
      }
      if (registra) livelli.push(l);
      // Il motore audio fermo o un microfono che da' solo zeri: il volume non si puo' leggere.
      muti = !misura || contesto?.state !== "running" || (misura.precisa && v === 0) ? muti + 1 : 0;
      if (muti >= 15) cieco = true;
      if (fermato || ora - tPronto < BIP) return;

      // Il fondo e' il volume piu' basso dell'ultimo secondo e mezzo: scende subito, sale piano (al massimo +5% a
      // controllo), cosi' segue anche un rumore che resta sopra la soglia.
      storia[pos] = v;
      pos = (pos + 1) % storia.length;
      if (pieni < storia.length) pieni += 1;
      let minimo = storia[0];
      for (let i = 1; i < pieni; i++) if (storia[i] < minimo) minimo = storia[i];
      fondo = minimo < fondo ? minimo : Math.min(minimo, fondo * 1.05);
      // La soglia ha un tetto: se parli appena premi, la tua voce non diventa "rumore".
      const soglia = Math.min(0.045, Math.max(premuto ? 0.006 : 0.012, fondo * (premuto ? 1.5 : 2.2)));
      const appena = Math.min(soglia, Math.max(0.0032 * prudenza, fondo * 2));
      maschera = ((maschera << 1) | (v > soglia ? 1 : 0)) & 0xff;
      deboli = ((deboli << 1) | (v > appena ? 1 : 0)) & 0xff;
      massimo = Math.max(massimo, v);
      const forte = contaUno(maschera) >= 3;
      if (!parlato && (forte || contaUno(deboli) >= 5)) { parlato = true; soloDebole = !forte && !parti.length; inPausa = false; ultimoSuono = ora; picco = v; }
      if (parlato) {
        if (forte) soloDebole = false;
        picco = Math.max(v, picco * 0.995);
        // Con un fondo forte (TV, musica, strada) la frase finisce quando cala la tua voce, anche se il rumore resta. In
        // una stanza zitta contano anche le ultime sillabe, che si dicono piano: prima lo zitto partiva da li'.
        if (v > (fondo > 0.01 ? Math.max(soglia, picco * 0.18, fondo * 2) : Math.max(appena, Math.min(soglia, picco * 0.1)))) ultimoSuono = ora;
      }
      if (inPausa) {
        // La frase e' gia' al server e il microfono e' ancora acceso: se riprendi a parlare torna «parlato» e si continua.
        const zitto = ora - ultimoSuono;
        const comincia = contaUno(maschera) >= 1 || contaUno(deboli) >= 3;
        quasiFine?.(1);
        if (!inVolo && ((!comincia && !aMeta(detto())) || zitto > silenzio + PENSA)) concludi();
        else if (ora - inizioGiro > tetto) ferma();
        return;
      }
      // Le parole del browser valgono come voce se il volume non l'ha sentita (una voce bassa).
      const sentito = parlato || !!dalBrowser;
      const da = parlato ? ultimoSuono : ultimaParola;
      quasiFine?.(sentito ? Math.max(0, Math.min(1, (ora - da - 250) / Math.max(1, silenzio - 250))) : 0);
      if (sentito && ora - da > silenzio) { if (continua && parlato && ora - inizioGiro < tetto - 3000) taglia(); else ferma(); }
      else if (ora - inizioGiro > tetto) ferma();
      else if (!sentito && ora - inizioGiro > attesa) {
        if (!tieni || flusso !== tenuto?.flusso) ferma();
        // Una voce che sta cominciando non si taglia: si riarma al primo controllo zitto.
        else if (!(maschera & 7)) riarma(ora);
      }
    };

    const alFermo = async () => {
      if (alFermoGia) return;
      alFermoGia = true;
      const tFine = performance.now();
      if (daScartare) { scarta(daScartare); daScartare = null; }
      const mieiPezzi = pezzi;
      const mioTipo = registratore?.mimeType || tipo;
      fermaRiconoscimento();
      chiudiMicrofono();
      if (annullato || finito) { termina(); return; }
      if (registra) {
        daiFine({ blob: new Blob(mieiPezzi, { type: mioTipo || "audio/webm" }), tipo: mioTipo || "audio/webm", durata: tPronto ? (tFine - tPronto) / 1000 : 0, livelli: livelli.slice(), parlato: parlato || cieco });
        return;
      }
      // Tenendo premuto con l'audio del telefono ancora bloccato il volume non si legge: si manda lo stesso.
      const allaCieca = cieco && aMano && tPronto > 0 && tFine - tPronto >= 600;
      // «Ho finito» toccato da te e qualche suono c'era: decide il server se erano parole.
      const nelDubbio = aMano && tPronto > 0 && tFine - tPronto >= 600 && massimo > Math.max(0.0025, fondo * 2);
      if (!parlato && !dalBrowser && !allaCieca && !nelDubbio && !parti.length) { daiFine(""); return; }
      chiuso();
      // L'ultimo pezzo si chiede solo se dentro c'e' voce: negli altri casi il testo c'e' gia'.
      if (!parti.length || (parlato && mieiPezzi.length)) chiedi(Promise.resolve(), mieiPezzi, mioTipo);
      await Promise.all(parti.map((p) => p.arrivato));
      if (annullato || finito) { termina(); return; }
      const testo = detto();
      const sbaglio = parti.find((p) => p.sbaglio)?.sbaglio || null;
      if (testo) { prudenza = 1; daiFine(testo); return; }
      if (!sbaglio && soloDebole && !aMano) prudenza = Math.min(4, prudenza * 1.6);
      // Il server non ha dato parole: vale solo quello che il browser ha capito per certo.
      const sicuro = await paroleSicure();
      if (annullato || finito) { termina(); return; }
      if (haParole(sicuro)) daiFine(sicuro, { riserva: true });
      else if (sbaglio) daiErrore(sbaglio.message || "Non ho capito.");
      else daiFine("");
    };

    const comando = {
      // «Ho finito» (rilascio, ✓, ↑, tocco sulla sfera): si registra ancora un attimo, l'ultima sillaba non si perde.
      stop() {
        if (fermato || finito) return;
        fermato = true;
        aMano = true;
        if (registratore?.state === "recording") {
          coda = setTimeout(() => { try { if (registratore?.state === "recording") registratore.stop(); else alFermo(); } catch { alFermo(); } }, CODA);
        } else {
          annullato = true;
          chiudiMicrofono(true);
          daiFine("");
        }
      },
      // Annulla subito, anche durante la coda: niente richieste e niente callback.
      annulla() {
        if (finito) return;
        annullato = true;
        fermato = true;
        clearTimeout(coda);
        if (daScartare) { scarta(daScartare); daScartare = null; }
        if (registratore?.state === "recording") {
          registratore.ondataavailable = null;
          try { registratore.stop(); } catch { /* gia' fermo */ }
        }
        chiudiMicrofono(true);
        termina();
      },
    };

    aperti += 1;
    window.dispatchEvent(new CustomEvent("jack-microfono", { detail: true })); // chi aspetta «Ehi Jack» si fa da parte

    (async () => {
      // Il microfono gia' aperto di chi ti sentiva parlare sopra a Jack: niente attesa. In chiamata, se non ce n'e' ancora
      // uno tenuto, diventa quello della chiamata. Un microfono scelto a mano (dispositivo) se ne apre sempre uno suo.
      const usaPreso = !!preso?.flusso && vivo(preso.flusso) && !dispositivo && (!tieni || !tenuto || preso.flusso === tenuto.flusso);
      try {
        if (usaPreso) {
          await null; // come col microfono nuovo: avvia() torna prima di qualsiasi avviso
          flusso = preso.flusso;
          if (tieni && !tenuto) tenuto = { flusso, dispositivo };
        } else {
          molla(preso);
          if (tieni && tenuto && tenuto.dispositivo === dispositivo && vivo(tenuto.flusso)) flusso = tenuto.flusso;
          else {
            if (tenuto) { chiudiFlusso(tenuto.flusso); tenuto = null; }
            flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, ...(dispositivo ? { deviceId: { ideal: dispositivo } } : {}) } });
            if (tieni) tenuto = { flusso, dispositivo };
          }
        }
      } catch (e) {
        // Anche qui il microfono si dichiara libero: «Ehi Jack» non resta spento.
        chiudiMicrofono(true);
        if (annullato || finito) termina();
        else daiErrore(perche(e));
        return;
      }
      if (annullato || finito) {
        if (usaPreso) preso.butta?.();
        if (flusso !== tenuto?.flusso) chiudiFlusso(flusso);
        termina();
        return;
      }
      // Registrava gia' (l'inizio di quello che hai detto sopra a Jack): si continua con quello, coi suoi pezzi.
      const giaInCorso = usaPreso && preso.registratore?.state === "recording";
      const partito = giaInCorso ? preso.partito : 0;
      if (giaInCorso) {
        registratore = preso.registratore;
        preso.registratore = null; // adesso e' di questo ascolto: un butta() rimasto in giro non lo ferma
        pezzi = preso.pezzi;
        tipo = preso.tipo || ""; // quello di sempre (in chiamata i registratori dei giri dopo si fanno con questo)
      } else {
        if (usaPreso) preso.butta?.();
        tipo = tipoRegistrazione();
        try {
          registratore = new MediaRecorder(flusso, tipo ? { mimeType: tipo } : undefined);
        } catch {
          chiudiMicrofono(true);
          daiErrore("Questo dispositivo non riesce a registrare l'audio.");
          return;
        }
      }
      try {
        const c = audio();
        const analizzatore = c.createAnalyser();
        analizzatore.fftSize = 1024;
        sorgente = c.createMediaStreamSource(flusso);
        sorgente.connect(analizzatore);
        misura = misuratore(analizzatore);
      } catch {
        misura = null; // senza volume si registra lo stesso
      }
      const primi = pezzi;
      registratore.ondataavailable = (e) => { if (e.data?.size) primi.push(e.data); };
      registratore.onstart = () => segnaPronto(performance.now());
      registratore.onstop = alFermo;
      registratore.onerror = () => {
        if (tPronto) return; // dopo la partenza si ferma da solo: si trascrive quello che c'e'
        chiudiMicrofono(true);
        daiErrore("Questo dispositivo non riesce a registrare l'audio.");
      };

      // Riconoscimento del browser: solo per le parole in tempo reale sul computer (sente solo il microfono predefinito).
      if (Riconoscimento && !SU_TELEFONO && !dispositivo && !registra) avviaRiconoscimento();

      tAvvio = performance.now();
      controllo = setInterval(controlla, OGNI);
      if (giaInCorso) {
        // Registra da quando hai cominciato a parlare: pronto subito (se non era ancora partito, lo dira' onstart).
        if (partito) segnaPronto(partito);
        return;
      }
      try {
        registratore.start(250);
      } catch {
        chiudiMicrofono(true);
        daiErrore("Questo dispositivo non riesce a registrare l'audio.");
      }
    })();

    return comando;
  }

  // contesto(): il motore audio condiviso se c'e' gia', senza crearlo ne' svegliarlo (audio.js ne legge il ritardo
  // dell'uscita, per far andare la Sfera e il karaoke insieme a quello che si sente davvero).
  // anticipa(flusso) e molla(anticipo): l'inizio della frase quando parli sopra a Jack (voce.js).
  window.JackAscolto = { avvia, suono, onde, sblocca: audio, contesto: () => contesto, rilascia, flussoTenuto, anticipa, molla };
})();
