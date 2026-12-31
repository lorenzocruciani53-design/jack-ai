// La voce di Jack che si vede. In questo file, per l'app e per il sito:
//
// JackAnima: un solo ciclo di animazione (requestAnimationFrame) per tutto quello che si muove: la Sfera, il Filo
// della dettatura, la Luce di «Leggi ad alta voce», le bolle dei vocali.
//   const togli = JackAnima.aggiungi((dt, ora, q) => { …; return true; }); // true: vuole altri fotogrammi
//   dt: secondi dall'ultimo fotogramma (da 0 a 0,05); ora: performance.now(); q: qualità, 0, 1 o 2.
//   Chi restituisce false esce dal ciclo e ci rientra con un nuovo aggiungi o con JackAnima.sveglia().
//   Il ciclo si ferma da solo quando nessuno ha niente da fare o la pagina è nascosta: zero risvegli a vuoto.
//   JackAnima.qualita: 2 pieno, 1, 0 leggero (30 fotogrammi al secondo e meno puntini). Al massimo 0 sui dispositivi
//   leggeri; per il resto la decide il regolatore, da quanto durano davvero i fotogrammi.
//   JackAnima.fermo: true con «riduci movimento» o con le animazioni spente (html[data-animazioni="off"]);
//   JackAnima.ridotto: solo «riduci movimento».
//   Con localStorage.jack_misure = "1": i tempi di ogni fotogramma (performance.measure) e un riassunto ogni 10 s.
//
// PuntiniVoce: la Sfera, una nuvola di puntini che gira piano e respira. È la voce di Jack.
//   const p = PuntiniVoce(canvas, { colori: ["#f4b6c8", "#b7a6f0"], stato: "pausa", tema: "auto" });
//   p.stato("prepara" | "ascolto" | "pensa" | "parla" | "pausa" | "errore" | "muto" | "presenta" | "riposo")
//   p.livello(0..1)      il volume: la tua voce mentre ascolta; in «parla», se arriva, quello dell'audio che suona
//   p.voce(() => 0..1)   in «parla» la nuvola segue la voce vera, letta a ogni fotogramma; null la toglie
//   p.colori([a, b]);  p.attivo(true | false)
//   p.anello(0..1 | null)  l'anello del silenzio: parte da ore 12 e si chiude in senso orario; null lo toglie
//   p.disegnaUnaVolta()  un fotogramma fermo, anche se la nuvola non è attiva (le carte della galleria)
//   tema "auto": colori adattati al tema chiaro o scuro (e alla chiamata, sempre scura), aggiornati se cambia
//   html[data-tema]. Mentre prepara, ascolta o è muta la nuvola è neutra (il colore del testo): la tua voce non ha
//   colore, quella di Jack sì. Senza tema (il sito) i colori restano quelli dati, come prima.
//   PuntiniVoce.adatta([a, b], "chiaro" | "scuro" | "chiamata") → [davanti, dietro], ben visibili su quel fondo.
//
// Fluidità: posizioni in array fissi e niente oggetti nuovi a ogni fotogramma; 8 fasce di profondità, ognuna con un
// solo tracciato e un solo riempimento; l'alone preparato una volta fuori schermo; si disegna solo quello che si vede.
// Con «riduci movimento» la sfera sta ferma: un fotogramma quando cambia qualcosa, poi più niente.
(() => {
  if (window.PuntiniVoce) return;
  const radice = document.documentElement;
  const RIDOTTO = window.matchMedia ? matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
  const ridotto = () => RIDOTTO.matches;
  const leggero = () => !!window.JACK_DISPOSITIVO_LEGGERO || radice.dataset.animazioni === "off";
  const massimo = () => (leggero() ? 0 : 2);

  // ══ JackAnima: il motore ══════════════════════════════════════════════════════════════════════════════
  const iscritti = new Map(); // funzione → sveglia (true: la si chiama al prossimo fotogramma)
  let giro = 0, dentro = false, ultimo = 0, accumulo = 0, primo = true;
  let qualita = massimo(), fissata = null;
  // Il regolatore: le durate degli ultimi 128 fotogrammi, controllate ogni 2 s di animazione
  const durate = new Float32Array(128);
  let quante = 0, testa = 0, tempoAttivo = 0, prossimoControllo = 2000, buoneDa = -1, cadute = 0;

  function cambiaQualita(q) { qualita = q; quante = testa = 0; buoneDa = -1; }
  function regola(intervallo) {
    if (!(intervallo > 0 && intervallo <= 100)) return; // oltre 100 ms: pagina appena tornata in primo piano
    durate[testa] = intervallo; testa = (testa + 1) & 127;
    if (quante < 128) quante++;
    tempoAttivo += intervallo;
    if (tempoAttivo < prossimoControllo) return;
    prossimoControllo = tempoAttivo + 2000;
    const max = massimo();
    if (qualita > max) return cambiaQualita(max);
    if (fissata !== null || quante < 32) return;
    let lenti = 0;
    for (let i = 0; i < quante; i++) if (durate[i] > 20) lenti++;
    const quota = lenti / quante;
    if (quota > 0.2) { buoneDa = -1; if (qualita > 0) { cadute++; cambiaQualita(qualita - 1); } } // troppi persi: giù
    else if (quota >= 0.05) buoneDa = -1;
    else if (buoneDa < 0) buoneDa = tempoAttivo;
    // 10 s lisci: su di un livello. Dopo ogni discesa ne servono di più (al massimo 60 s), così non si fa su e giù
    else if (tempoAttivo - buoneDa >= Math.min(60000, 10000 * (1 + cadute)) && qualita < max) cambiaQualita(qualita + 1);
  }

  // Senza oggetti nuovi a ogni fotogramma: forEach con funzioni fatte una volta sola
  let svegli = false, dtGiro = 0, oraGiro = 0;
  const guarda = (sveglio) => { if (sveglio) svegli = true; };
  const qualcunoSveglio = () => { svegli = false; iscritti.forEach(guarda); return svegli; };
  const segnala = (e) => { try { if (window.reportError) reportError(e); else console.error(e); } catch {} };
  function chiama(sveglio, fn) {
    if (!sveglio) return;
    let vuole = false;
    try { vuole = !!fn(dtGiro, oraGiro, qualita); } catch (e) { segnala(e); }
    if (!vuole && iscritti.has(fn)) iscritti.set(fn, false); // esce dal ciclo finché qualcuno non lo risveglia
  }

  function passo(ora) {
    giro = 0; dentro = true;
    try {
      const intervallo = ora - ultimo, risveglio = primo;
      ultimo = ora; primo = false;
      if (!risveglio) regola(intervallo); // il primo intervallo dopo un risveglio non dice niente sul dispositivo
      accumulo += intervallo > 0 ? intervallo : 0;
      // Livello 0: 30 fotogrammi al secondo, se ne salta uno su due (se lo schermo va già a 30, nessuno). Negli altri
      // livelli al massimo circa 60: sugli schermi a 120 Hz se ne salta uno su due. Mai il primo dopo un risveglio.
      if (!risveglio && accumulo < (qualita === 0 ? 26 : 10)) return;
      dtGiro = Math.min(0.05, accumulo / 1000); oraGiro = ora;
      accumulo = 0;
      const t0 = misure ? performance.now() : 0;
      iscritti.forEach(chiama);
      if (misure) registra(t0);
    } finally {
      dentro = false;
      // Un altro fotogramma solo se qualcuno lo vuole (anche chi è stato svegliato o aggiunto durante questo)
      if (!giro && !document.hidden && qualcunoSveglio()) giro = requestAnimationFrame(passo);
    }
  }
  function parti() {
    if (giro || dentro || document.hidden || !qualcunoSveglio()) return;
    ultimo = performance.now(); accumulo = 0; primo = true;
    giro = requestAnimationFrame(passo);
  }
  function sveglia(fn) {
    if (typeof fn === "function") { if (iscritti.has(fn)) iscritti.set(fn, true); }
    else for (const k of iscritti.keys()) iscritti.set(k, true);
    parti();
  }
  function aggiungi(fn) {
    if (typeof fn !== "function") return () => {};
    iscritti.set(fn, true);
    parti();
    return () => { iscritti.delete(fn); };
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden) parti(); });
  window.addEventListener("pageshow", (e) => { if (e.persisted) { cancelAnimationFrame(giro); giro = 0; parti(); } });

  // Misure (spente di serie): quanto script costa ogni fotogramma
  let misure = null;
  try { if (localStorage.getItem("jack_misure") === "1") misure = { tempi: new Float32Array(1200), n: 0, da: performance.now() }; } catch {}
  function registra(t0) {
    const t1 = performance.now(), m = misure;
    m.tempi[m.n % 1200] = t1 - t0; m.n++;
    try { performance.measure("jack-anima", { start: t0, end: t1 }); } catch {}
    if (t1 - m.da < 10000) return;
    const v = Array.from(m.tempi.subarray(0, Math.min(m.n, 1200))).sort((a, b) => a - b);
    console.info(`JackAnima: qualità ${qualita}, ${m.n} fotogrammi in ${((t1 - m.da) / 1000).toFixed(1)} s, script p50 ${v[v.length >> 1].toFixed(2)} ms, p95 ${v[Math.floor(v.length * 0.95)].toFixed(2)} ms`);
    try { performance.clearMeasures("jack-anima"); } catch {}
    m.n = 0; m.da = t1;
  }

  window.JackAnima = {
    aggiungi, sveglia,
    get qualita() { return qualita; },
    // Per le prove e le misure: fissa un livello (mai sopra il massimo del dispositivo); null torna al regolatore
    set qualita(v) {
      if (v == null || v === "") { fissata = null; return; }
      fissata = Math.max(0, Math.min(massimo(), Math.round(+v) || 0));
      cambiaQualita(fissata);
      sveglia();
    },
    get fermo() { return ridotto() || radice.dataset.animazioni === "off"; },
    get ridotto() { return ridotto(); },
    get acceso() { return !!giro; }, // c'è un fotogramma in arrivo
  };

  // ══ Colori: adattati al fondo, con tinta e saturazione ferme ═══════════════════════════════════════════
  const FONDI = { chiaro: [255, 255, 255], scuro: [17, 20, 28], chiamata: [16, 16, 18] };   // --bg (stile-base.css)
  const TESTO = { chiaro: [18, 21, 29], scuro: [237, 240, 247], chiamata: [237, 240, 247] }; // --testo
  const ALONE = { chiaro: 0.12, scuro: 0.18, chiamata: 0.18 }; // quanto si vede la luce della voce su ogni fondo

  function rgb(c) {
    let m = /^#?([0-9a-f]{6})$/i.exec(c || ""), n = 0xffffff; // un colore che non si capisce: bianco, come prima
    if (m) n = parseInt(m[1], 16);
    else if ((m = /^#?([0-9a-f])([0-9a-f])([0-9a-f])$/i.exec(c || ""))) n = parseInt(m[1] + m[1] + m[2] + m[2] + m[3] + m[3], 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  const esa = (c) => "#" + c.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
  function luminanza(c) {
    let l = 0;
    for (let i = 0; i < 3; i++) {
      const v = c[i] / 255;
      l += [0.2126, 0.7152, 0.0722][i] * (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
    }
    return l;
  }
  const contrasto = (a, b) => { const x = luminanza(a), y = luminanza(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  function aHls(c) {
    const r = c[0] / 255, g = c[1] / 255, b = c[2] / 255, max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2;
    if (max === min) return [0, l, 0];
    const d = max - min, s = l <= 0.5 ? d / (max + min) : d / (2 - max - min);
    const rc = (max - r) / d, gc = (max - g) / d, bc = (max - b) / d;
    const h = r === max ? bc - gc : g === max ? 2 + rc - bc : 4 + gc - rc;
    return [(((h / 6) % 1) + 1) % 1, l, s];
  }
  function daHls(h, l, s) {
    if (s === 0) return [l * 255, l * 255, l * 255];
    const m2 = l <= 0.5 ? l * (1 + s) : l + s - l * s, m1 = 2 * l - m2;
    const v = (x) => {
      x = ((x % 1) + 1) % 1;
      if (x < 1 / 6) return m1 + (m2 - m1) * x * 6;
      if (x < 0.5) return m2;
      if (x < 2 / 3) return m1 + (m2 - m1) * (2 / 3 - x) * 6;
      return m1;
    };
    return [v(h + 1 / 3) * 255, v(h) * 255, v(h - 1 / 3) * 255];
  }
  // Schiarisce (passo > 0) o scurisce (passo < 0) dell'1% alla volta finché il contrasto col fondo arriva al minimo.
  // Il contrasto si misura sul colore arrotondato: è proprio quello che si disegna.
  function verso(c, fondo, minimo, passo) {
    const [h, l0, s] = aHls(c);
    for (let l = l0; ; l += passo) {
      const x = daHls(h, l, s).map((v) => Math.round(Math.max(0, Math.min(255, v))));
      if (contrasto(x, fondo) >= minimo || (passo < 0 ? l <= 0.05 : l >= 0.95)) return x;
    }
  }
  // [davanti, dietro]. Chiaro: davanti il più scuro dei due, almeno 3:1, dietro almeno 1,6:1 (mescolarli col testo
  // li spegnerebbe). Scuro e chiamata: davanti il primo colore, almeno 3:1, dietro almeno 1,8:1.
  const adattati = new Map();
  function adatta(colori, tema) {
    const t = FONDI[tema] ? tema : "chiaro", a = colori?.[0], b = colori?.[1] || a, chiave = `${a}|${b}|${t}`;
    let v = adattati.get(chiave);
    if (!v) {
      const A = rgb(a), B = rgb(b), fondo = FONDI[t];
      if (t === "chiaro") {
        const [d, r] = luminanza(A) <= luminanza(B) ? [A, B] : [B, A];
        v = [esa(verso(d, fondo, 3, -0.01)), esa(verso(r, fondo, 1.6, -0.01))];
      } else v = [esa(verso(A, fondo, 3, 0.01)), esa(verso(B, fondo, 1.8, 0.01))];
      if (adattati.size >= 100) adattati.clear();
      adattati.set(chiave, v);
    }
    return v.slice();
  }

  // L'alone: un gradiente disegnato una volta sola per colore, poi solo incollato (drawImage) e scalato
  const ALONI = new Map();
  function alone(c) {
    const chiave = c.join();
    let tela = ALONI.get(chiave);
    if (!tela) {
      tela = document.createElement("canvas");
      tela.width = tela.height = 96;
      const x = tela.getContext("2d"), gr = x.createRadialGradient(48, 48, 0, 48, 48, 48);
      gr.addColorStop(0, `rgba(${c[0]},${c[1]},${c[2]},1)`);
      gr.addColorStop(1, `rgba(${c[0]},${c[1]},${c[2]},0)`);
      x.fillStyle = gr;
      x.fillRect(0, 0, 96, 96);
      if (ALONI.size >= 40) ALONI.delete(ALONI.keys().next().value);
      ALONI.set(chiave, tela);
    }
    return tela;
  }

  // ══ PuntiniVoce: la Sfera ══════════════════════════════════════════════════════════════════════════════
  // Come si comporta la nuvola in ogni stato: raggio, quanto ondeggia, quanto gira, quanto si vede
  const STATI = {
    spento:   { r: 0.30, onda: 0.03, gira: 0.12, luce: 0.55 },
    pausa:    { r: 0.30, onda: 0.03, gira: 0.12, luce: 0.55 },
    ascolto:  { r: 0.36, onda: 0.05, gira: 0.30, luce: 1 },
    pensa:    { r: 0.27, onda: 0.04, gira: 1.30, luce: 0.9 },
    parla:    { r: 0.37, onda: 0.09, gira: 0.40, luce: 1 },
    presenta: { r: 0.36, onda: 0.07, gira: 0.35, luce: 1 },
    riposo:   { r: 0.35, onda: 0.05, gira: 0.22, luce: 0.9 },
    prepara:  { r: 0.30, onda: 0.02, gira: 0, luce: 0.6 },    // il microfono si sta aprendo: neutra, ferma
    muto:     { r: 0.30, onda: 0.03, gira: 0.12, luce: 0.4 }, // in chiamata, microfono spento
  };
  STATI.errore = STATI.pausa;
  const NEUTRI = new Set(["prepara", "ascolto", "muto"]); // la tua voce: senza colore e senza alone (con tema)
  const PUNTI = [90, 140, 200], DPR = [1, 1.5, 2], FASCE = 8, GIRO = 6.283185307179586, POSA = 0.9;
  // Progresso di una dissolvenza, con partenza e arrivo morbidi
  const quanto = (t0, durata, adesso) => {
    if (!(durata > 0)) return 1;
    const x = (adesso - t0) / durata;
    return x >= 1 ? 1 : x <= 0 ? 0 : x * x * (3 - 2 * x);
  };
  const misto = (x, y, e) => [0, 1].map((i) => x[i].map((v, k) => v + (y[i][k] - v) * e));
  const uguali = (x, y) => x[0].every((v, k) => v === y[0][k]) && x[1].every((v, k) => v === y[1][k]);

  // Gli osservatori condivisi: la misura (anche quando una nuvola nascosta compare) e cosa si vede davvero
  const SFERE = new Set(), DI = new WeakMap();
  let io = null, ro = null, temi = null;
  function osserva(canvas) {
    if (!io && window.IntersectionObserver) io = new IntersectionObserver((voci) => { for (const v of voci) DI.get(v.target)?.vista(v.isIntersecting); });
    if (!ro && window.ResizeObserver) ro = new ResizeObserver((voci) => { for (const v of voci) DI.get(v.target)?.misura(v.contentRect.width, v.contentRect.height); });
    io?.observe(canvas);
    ro?.observe(canvas);
  }
  function seguiTema() {
    if (temi || !window.MutationObserver) return;
    temi = new MutationObserver(() => { for (const s of SFERE) s.tema(); });
    temi.observe(radice, { attributes: true, attributeFilter: ["data-tema"] });
  }
  const suRidotto = () => { for (const s of SFERE) s.cambiato(); sveglia(); };
  if (RIDOTTO.addEventListener) RIDOTTO.addEventListener("change", suRidotto); else RIDOTTO.addListener?.(suRidotto);

  window.PuntiniVoce = function (canvas, opzioni) {
    opzioni = opzioni || {};
    const ctx = canvas?.getContext?.("2d");
    if (!ctx) return { stato() {}, livello() {}, colori() {}, attivo() {}, anello() {}, disegnaUnaVolta() {}, voce() {} };
    DI.get(canvas)?.distruggi(); // una nuvola sola per canvas
    for (const s of SFERE) s.pulisci(); // le nuvole rimaste su canvas tolti dalla pagina (le carte di prima)
    if (qualita > massimo()) cambiaQualita(massimo());

    const tema = opzioni.tema ? (FONDI[opzioni.tema] ? opzioni.tema : "auto") : null;
    const grana = Math.max(1, +opzioni.grana || 1); // puntini piu' grossi: serve quando la sfera e' piccola (il nome della voce, le Impostazioni)
    const voluti = Math.max(12, Math.round(+opzioni.punti) || 200);
    let stato = STATI[opzioni.stato] ? opzioni.stato : "riposo";
    let attivo = opzioni.attivo !== false, vista = !window.IntersectionObserver, collegata = canvas.isConnected, morta = false;
    let grezzi = [opzioni.colori?.[0], opzioni.colori?.[1] || opzioni.colori?.[0]], scena = "chiaro";
    let livello = 0, livelloVero = -1e9, voce = 0, fnVoce = null, vocePronta = false;
    const ora = { ...STATI[stato] };
    let angolo = Math.random() * 6, larghezza = 0, altezza = 0, qMia = -1, N = 0;
    let cambiato = true, muoveva = false, inSospeso = false, disegnata = false;
    let X, Y, Z, S1, C1, S2, C2, S3, C3, SX, SY, FA, ORD;
    const CONTA = new Uint16Array(FASCE), POS = new Uint16Array(FASCE);
    // Colori mostrati (in dissolvenza da colDa a colA), gli 8 stili delle fasce e l'alone (prima e adesso)
    let colDa = null, colA = null, colT0 = 0, colDur = 0, stiliFatti = false, stileAnello = "#000";
    const STILI = new Array(FASCE).fill("rgba(0,0,0,0)");
    let alonePrima = null, aloneOra = null, aloneChiave = null, aloneT0 = 0, aloneDur = 0;
    // L'anello del silenzio: frazione, velocità (per scorrere liscio tra un controllo e l'altro), visibilità
    let anF = 0, anVel = 0, anT = 0, anVis = 0, anVuoi = 0;

    // Punti distribuiti in modo uniforme su una sfera (spirale di Fibonacci). Con un altro numero di punti la spirale
    // si rifà da capo: i primi N punti di una spirale più lunga coprirebbero solo la parte alta.
    function generaPunti(n) {
      N = n;
      [X, Y, Z, S1, C1, S2, C2, S3, C3, SX, SY] = Array.from({ length: 11 }, () => new Float32Array(n));
      FA = new Uint8Array(n); ORD = new Uint16Array(n);
      for (let i = 0; i < n; i++) {
        const y = 1 - (i + 0.5) * (2 / n), r = Math.sqrt(1 - y * y), a = i * 2.39996323;
        const x = Math.cos(a) * r, z = Math.sin(a) * r, fase = Math.random() * 6.28;
        X[i] = x; Y[i] = y; Z[i] = z;
        // i seni delle onde, pronti: a ogni fotogramma basta sommarli con quelli del tempo (niente seni per punto)
        const u = x * 3.1 + fase * 0.15, w = y * 2.6, q = z * 3.7;
        S1[i] = Math.sin(u); C1[i] = Math.cos(u); S2[i] = Math.sin(w); C2[i] = Math.cos(w); S3[i] = Math.sin(q); C3[i] = Math.cos(q);
      }
    }
    function preparaQualita(q) {
      qMia = q;
      const n = Math.min(voluti, PUNTI[q]);
      if (n !== N) generaPunti(n);
    }
    // La misura del disegno (con la densità del livello); cambiarla svuota il canvas, e chi la chiama ridisegna subito
    function dimensiona() {
      if (!larghezza || !altezza) return false;
      const dpr = Math.min(DPR[qMia], window.devicePixelRatio || 1);
      const w = Math.max(1, Math.round(larghezza * dpr)), h = Math.max(1, Math.round(altezza * dpr));
      if (canvas.width === w && canvas.height === h) return false;
      canvas.width = w; canvas.height = h;
      return true;
    }

    function scenaAdesso() {
      if (tema !== "auto") return tema;
      if (canvas.closest?.(".in-chiamata, .chiamata")) return "chiamata";
      return radice.dataset.tema === "scuro" ? "scuro" : "chiaro";
    }
    // I colori da mostrare adesso: [davanti, dietro], ognuno [r, g, b, opacità]
    function obiettivo() {
      if (!tema) return [[...rgb(grezzi[0]), 1], [...rgb(grezzi[1]), 1]];
      if (NEUTRI.has(stato)) return [[...TESTO[scena], 1], [...TESTO[scena], 0.35]];
      const [d, b] = adatta(grezzi, scena);
      return [[...rgb(d), 1], [...rgb(b), 1]];
    }
    const mostrati = (adesso) => { const e = quanto(colT0, colDur, adesso); return e >= 1 ? colA : misto(colDa, colA, e); };
    // Nuovi colori: si sfuma in 320 ms (con «riduci movimento» i puntini cambiano di colpo e l'alone in 200 ms)
    function colora(subito) {
      if (tema) scena = scenaAdesso();
      const nuovi = obiettivo(), adesso = performance.now(), prima = !colA;
      if (!prima && uguali(nuovi, colA)) return false;
      const lento = !subito && !prima && attivo && vista;
      colDa = prima ? nuovi : mostrati(adesso);
      colA = nuovi; colT0 = adesso; colDur = lento && !ridotto() ? 320 : 0; stiliFatti = false;
      // L'alone ha il colore davanti (sul sito, come prima, quello dietro); la nuvola neutra non ha luce
      const c = tema ? (NEUTRI.has(stato) ? null : nuovi[0].slice(0, 3)) : nuovi[1].slice(0, 3);
      const chiave = c ? c.join() : "";
      if (chiave !== aloneChiave) {
        alonePrima = aloneOra; aloneOra = c ? alone(c) : null; aloneChiave = chiave;
        aloneT0 = adesso; aloneDur = lento ? (ridotto() ? 200 : 320) : 0;
      }
      cambiato = true;
      return true;
    }
    // Gli 8 stili delle fasce si rifanno solo mentre i colori cambiano
    function stili(adesso) {
      const e = quanto(colT0, colDur, adesso);
      if (stiliFatti && e >= 1) return;
      const [d, b] = e >= 1 ? colA : misto(colDa, colA, e);
      for (let f = 0; f < FASCE; f++) {
        const p = 0.15 + 0.1 * f, mix = (k) => Math.round(b[k] + (d[k] - b[k]) * p);
        STILI[f] = `rgba(${mix(0)},${mix(1)},${mix(2)},${((0.18 + 0.82 * p * p) * (b[3] + (d[3] - b[3]) * p)).toFixed(3)})`;
      }
      stileAnello = `rgb(${Math.round(d[0])},${Math.round(d[1])},${Math.round(d[2])})`;
      stiliFatti = e >= 1;
    }
    const forzaAlone = (v) => (tema ? ALONE[scena] * (0.55 + 0.45 * v) : 0.1 + 0.14 * v);

    // Un fotogramma: alone, puntini da dietro a davanti (una fascia di profondità per volta), anello
    function disegna(adesso, ang, inc, onda, raggio, luce, intensita, t, rStato) {
      const w = canvas.width, h = canvas.height, lato = Math.min(w, h), cx = w / 2, cy = h / 2;
      stili(adesso);
      ctx.clearRect(0, 0, w, h);
      if (intensita > 0.002) {
        const R = Math.min(raggio * 1.9, lato * 0.5), e = quanto(aloneT0, aloneDur, adesso);
        if (alonePrima && e < 1) { ctx.globalAlpha = intensita * (1 - e); ctx.drawImage(alonePrima, cx - R, cy - R, 2 * R, 2 * R); }
        if (aloneOra) { ctx.globalAlpha = intensita * e; ctx.drawImage(aloneOra, cx - R, cy - R, 2 * R, 2 * R); }
      }
      const ca = Math.cos(ang), sa = Math.sin(ang), ci = Math.cos(inc), si = Math.sin(inc);
      const c1 = Math.cos(t * 1.7), s1 = Math.sin(t * 1.7), c2 = Math.cos(t * 1.3), s2 = Math.sin(t * 1.3);
      const c3 = Math.cos(t * 2.1), s3 = Math.sin(t * 2.1), k = raggio * 1.4;
      CONTA.fill(0);
      for (let i = 0; i < N; i++) {
        // Onde morbide sulla superficie: sin(u + 1,7t)·sin(w − 1,3t) + 0,6·sin(q + 2,1t), coi seni già pronti
        const d = 1 + onda * ((S1[i] * c1 + C1[i] * s1) * (S2[i] * c2 - C2[i] * s2) + 0.6 * (S3[i] * c3 + C3[i] * s3));
        const x = X[i] * d, y = Y[i] * d, z = Z[i] * d;
        const x1 = x * ca - z * sa, z1 = x * sa + z * ca;   // giro attorno all'asse verticale
        const y2 = y * ci - z1 * si, z2 = y * si + z1 * ci; // un po' inclinata verso chi guarda
        const s = k / (1.9 - z2 * 0.5);
        SX[i] = cx + x1 * s; SY[i] = cy + y2 * s;
        const f = ((z2 + 1.3) * 3.8461538 - 1) | 0; // profondità (z2 + 1,3) / 2,6, da 0,1 a 0,9, in 8 fasce
        FA[i] = f < 0 ? 0 : f > 7 ? 7 : f;
        CONTA[FA[i]]++;
      }
      for (let f = 0, j = 0; f < FASCE; f++) { POS[f] = j; j += CONTA[f]; } // in ordine di fascia, senza sort
      for (let i = 0; i < N; i++) ORD[POS[FA[i]]++] = i;
      ctx.globalAlpha = luce;
      const base = lato * 0.0092 * grana;
      for (let f = 0, j = 0; f < FASCE; f++) {
        const fine = j + CONTA[f];
        if (j === fine) continue;
        const r = base * (0.45 + 0.9 * (0.15 + 0.1 * f));
        ctx.fillStyle = STILI[f];
        ctx.beginPath();
        for (; j < fine; j++) { const i = ORD[j], x = SX[i], y = SY[i]; ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, GIRO); }
        ctx.fill();
      }
      // L'anello del silenzio: 1,5 px, il colore davanti al 55%, da ore 12 in senso orario
      if (anVis > 0.001) {
        const fr = Math.min(1, anF + anVel * Math.min(100, Math.max(0, adesso - anT)));
        const spessore = 1.5 * (w / Math.max(1, larghezza));
        const ra = Math.min(lato * 0.5 - spessore, lato * rStato * (1.4 / 1.9) * 1.45);
        if (fr > 0.001 && ra > 0) {
          ctx.globalAlpha = 0.55 * anVis;
          ctx.strokeStyle = stileAnello;
          ctx.lineWidth = spessore;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.arc(cx, cy, ra, -GIRO / 4, -GIRO / 4 + GIRO * fr);
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
      disegnata = true;
    }
    function disegnaViva(adesso, q) {
      const t = adesso / 1000, lato = Math.min(canvas.width, canvas.height);
      const respiro = stato === "pensa" ? 1 + 0.05 * Math.sin(t * 3) : stato === "pausa" || stato === "errore" ? 1 + 0.02 * Math.sin(t * 1.5707963) : 1;
      const raggio = lato * ora.r * (1 + voce * (stato === "ascolto" ? 0.35 : 0.12)) * respiro;
      // Al livello 0 l'alone sta fermo: non segue la voce
      disegna(adesso, angolo, 0.35 + 0.15 * Math.sin(t * 0.21), ora.onda + voce * 0.16, raggio, ora.luce, forzaAlone(q === 0 ? 0 : voce) * ora.luce, t, ora.r);
    }
    // «Riduci movimento»: sempre la stessa posa. Niente giro, niente onde, niente respiro, niente scala col livello
    function disegnaFerma(adesso) {
      const lato = Math.min(canvas.width, canvas.height), m = STATI[stato];
      disegna(adesso, POSA, 0.35, 0, lato * 0.34, m.luce, forzaAlone(0) * m.luce, 0, 0.34);
    }
    function disegnaOra() {
      if (!larghezza || !altezza) return;
      if (qMia !== qualita) preparaQualita(qualita);
      dimensiona();
      const adesso = performance.now();
      if (ridotto()) disegnaFerma(adesso); else disegnaViva(adesso, qMia);
    }

    function avanzaStato(dt, adesso) {
      const m = STATI[stato], k = 1 - Math.exp(-dt * 3.2);
      ora.r += (m.r - ora.r) * k; ora.onda += (m.onda - ora.onda) * k; ora.gira += (m.gira - ora.gira) * k; ora.luce += (m.luce - ora.luce) * k;
      let v = 0;
      if (stato === "ascolto") v = livello;
      else if (stato === "parla" || stato === "presenta") {
        // La voce vera, se c'è; finché non arriva (o senza audio da misurare) un respiro irregolare che sembra parlato
        let vero = NaN;
        if (fnVoce) { try { vero = +fnVoce(); } catch { vero = NaN; } if (vero > 0.004) vocePronta = true; }
        if (vocePronta && vero >= 0) v = Math.min(1, vero);
        else if (adesso - livelloVero < 300) v = livello;
        else { const t = adesso / 1000; v = 0.5 + 0.5 * Math.sin(t * 7.3) * Math.sin(t * 2.9 + 1) * Math.sin(t * 1.3 + 2); }
      } else if (adesso - livelloVero < 300) v = livello;
      voce += (v - voce) * (1 - Math.exp(-dt / (v > voce ? 0.06 : 0.18))); // attacco 60 ms, rilascio 180 ms
      angolo += dt * ora.gira;
    }
    function muoviAnello(dt) { // compare in 120 ms e sparisce in 120 ms
      if (anVis < anVuoi) anVis = Math.min(anVuoi, anVis + dt / 0.12);
      else if (anVis > anVuoi) anVis = Math.max(anVuoi, anVis - dt / 0.12);
    }
    const inMovimento = (adesso) => quanto(colT0, colDur, adesso) < 1 || quanto(aloneT0, aloneDur, adesso) < 1
      || anVis !== anVuoi || (anVis > 0 && anVel > 0 && adesso - anT < 100);

    function fotogramma(dt, adesso, q) {
      if (!canvas.isConnected) { if (collegata) distruggi(); return false; }
      collegata = true;
      if (!attivo || !vista || !larghezza || !altezza) return false; // spenta, nascosta o fuori schermo: dorme
      if (q !== qMia) { preparaQualita(q); dimensiona(); cambiato = true; }
      muoviAnello(dt);
      if (ridotto()) {
        const ancora = inMovimento(adesso);
        if (cambiato || ancora || muoveva) disegnaFerma(adesso);
        muoveva = ancora; cambiato = false;
        return ancora;
      }
      avanzaStato(dt, adesso);
      disegnaViva(adesso, q);
      cambiato = false;
      return true;
    }
    const desta = () => { if (!morta) sveglia(fotogramma); };
    const aggiorna = () => { if (attivo) desta(); else if (disegnata && !morta) disegnaOra(); };

    function misura(w, h) {
      if (!canvas.isConnected) { if (collegata) distruggi(); return; }
      collegata = true;
      const ricompare = !(larghezza && altezza);
      larghezza = w; altezza = h;
      if (!w || !h) return;
      if (qMia !== qualita) preparaQualita(qualita);
      // La misura nuova svuota il canvas: si ridisegna subito, prima che lo schermo si aggiorni (niente sfera vuota,
      // né un fotogramma vecchio quando lo schermo della voce si riapre)
      const svuotata = dimensiona();
      if ((svuotata && (attivo || disegnata)) || (ricompare && attivo) || inSospeso) { inSospeso = false; disegnaOra(); }
      if (attivo) { cambiato = true; desta(); }
    }
    function distruggi() {
      if (morta) return;
      morta = true;
      iscritti.delete(fotogramma);
      io?.unobserve(canvas); ro?.unobserve(canvas);
      SFERE.delete(interna);
      if (DI.get(canvas) === interna) DI.delete(canvas);
    }
    function vivi() { // un canvas tolto e poi rimesso nella pagina (se nel frattempo non ha già un'altra sfera)
      if (!morta || !canvas.isConnected || DI.has(canvas)) return;
      morta = false; larghezza = altezza = 0;
      DI.set(canvas, interna); SFERE.add(interna);
      iscritti.set(fotogramma, true);
      osserva(canvas);
    }
    const interna = {
      distruggi, misura,
      vista(si) { vista = si; if (si) { cambiato = true; desta(); } },
      pulisci() { if (collegata && !canvas.isConnected) distruggi(); },
      tema() { if (tema === "auto" && colora(false)) aggiorna(); },
      cambiato() { cambiato = true; },
    };

    DI.set(canvas, interna);
    SFERE.add(interna);
    if (tema === "auto") seguiTema();
    preparaQualita(qualita);
    colora(true);
    aggiungi(fotogramma);
    osserva(canvas);
    if (!ro) misura(canvas.clientWidth, canvas.clientHeight);

    return {
      stato(s) {
        if (!STATI[s]) return;
        // Stesso stato: con tema "auto" si ricontrolla solo la scena (la chiamata può essere appena cominciata)
        if (s === stato) { if (tema === "auto" && colora(false)) aggiorna(); return; }
        vivi();
        stato = s; vocePronta = false;
        if (s !== "ascolto") { anVuoi = 0; anVel = 0; }
        colora(false);
        cambiato = true; desta();
      },
      livello(v) { livello = Math.max(0, Math.min(1, +v || 0)); livelloVero = performance.now(); },
      colori([a, b] = []) { vivi(); grezzi = [a, b || a]; if (colora(false)) aggiorna(); },
      attivo(si) {
        attivo = !!si;
        if (!attivo) return;
        vivi();
        if (!ro && !larghezza) misura(canvas.clientWidth, canvas.clientHeight);
        colora(false);
        cambiato = true; desta();
      },
      // frazione da 0 a 1 (0 o null: via). Arriva a ogni controllo dell'ascolto; in mezzo l'arco scorre da solo.
      anello(frazione) {
        const adesso = performance.now(), v = frazione == null ? 0 : Math.min(1, +frazione || 0);
        vivi();
        if (v > 0) {
          anVel = anVuoi && v >= anF && adesso - anT > 1 ? (v - anF) / (adesso - anT) : 0;
          anF = v; anT = adesso; anVuoi = 1;
        } else { anVuoi = 0; anVel = 0; }
        cambiato = true; desta();
      },
      disegnaUnaVolta() {
        vivi();
        if (morta) return; // il canvas adesso è di un'altra sfera
        colora(true);
        if (!larghezza || !altezza) {
          if (ro) { inSospeso = true; return; } // la misura arriva tra poco: si disegna lì
          misura(canvas.clientWidth, canvas.clientHeight);
        }
        disegnaOra();
      },
      voce(fn) { fnVoce = typeof fn === "function" ? fn : null; vocePronta = false; },
    };
  };
  window.PuntiniVoce.adatta = adatta;
  Object.defineProperty(window.PuntiniVoce, "quante", { get: () => SFERE.size }); // nuvole vive (per le prove)
})();
