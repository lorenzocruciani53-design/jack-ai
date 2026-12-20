// I puntini della voce di Jack: una nuvola di puntini a forma di sfera che gira piano e respira.
// Ascolta: si allarga con la tua voce. Pensa: si stringe e gira più svelta. Parla: ondeggia.
// In pausa: piccola e lenta. Usata nella conversazione a voce, nella scelta della voce e sul sito.
//
//   const p = PuntiniVoce(canvas, { colori: ["#f4b6c8", "#b7a6f0"] });
//   p.stato("ascolto" | "pensa" | "parla" | "pausa" | "presenta");  p.livello(0..1);  p.colori([a, b]);  p.attivo(true)
//   p.livello() in «parla»: se arriva il volume vero dell'audio, la nuvola segue quello invece del respiro finto.
//
// Fluidità: un solo giro di animazione per tutte le nuvole, e si disegna solo quella che si vede
// davvero (se nessuna si vede il giro si ferma). 200 puntini: pochissimo lavoro per il telefono.
(() => {
  if (window.PuntiniVoce) return;
  const TUTTE = new Set();
  let giro = 0, ultimo = 0;
  const FERMO = matchMedia("(prefers-reduced-motion: reduce)");

  // Come si comporta la nuvola in ogni stato: raggio, quanto ondeggia, quanto gira, quanto si vede
  const STATI = {
    spento:   { r: 0.30, onda: 0.03, gira: 0.12, luce: 0.55 },
    pausa:    { r: 0.30, onda: 0.03, gira: 0.12, luce: 0.55 },
    ascolto:  { r: 0.36, onda: 0.05, gira: 0.30, luce: 1 },
    pensa:    { r: 0.27, onda: 0.04, gira: 1.30, luce: 0.9 },
    parla:    { r: 0.37, onda: 0.09, gira: 0.40, luce: 1 },
    presenta: { r: 0.36, onda: 0.07, gira: 0.35, luce: 1 },
    riposo:   { r: 0.35, onda: 0.05, gira: 0.22, luce: 0.9 },
  };

  function esadecimale(c) {
    const m = /^#?([0-9a-f]{6})$/i.exec(c || "");
    const n = m ? parseInt(m[1], 16) : 0xffffff;
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function avvia() { if (!giro) { ultimo = performance.now(); giro = requestAnimationFrame(passo); } }
  function passo(ora) {
    giro = 0;
    const dt = Math.min(0.05, (ora - ultimo) / 1000);
    ultimo = ora;
    let qualcuna = false;
    for (const n of TUTTE) {
      if (!n.canvas.isConnected) { TUTTE.delete(n); continue; }
      if (n.visibile()) { n.disegna(dt, ora / 1000); qualcuna = true; }
    }
    if (qualcuna && !document.hidden) giro = requestAnimationFrame(passo);
    else setTimeout(avvia, 400); // niente da disegnare: si ricontrolla piano, senza consumare
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden) avvia(); });

  window.PuntiniVoce = function (canvas, opzioni = {}) {
    const ctx = canvas.getContext("2d");
    const N = opzioni.punti || 200;
    // Punti distribuiti in modo uniforme su una sfera (spirale di Fibonacci)
    const P = [];
    for (let i = 0; i < N; i++) {
      const y = 1 - (i + 0.5) * (2 / N), r = Math.sqrt(1 - y * y), a = i * 2.39996323;
      P.push([Math.cos(a) * r, y, Math.sin(a) * r, Math.random() * 6.28]);
    }
    let colA = esadecimale(opzioni.colori?.[0]), colB = esadecimale(opzioni.colori?.[1] || opzioni.colori?.[0]);
    let stato = opzioni.stato || "riposo", livello = 0, attivo = opzioni.attivo !== false, livelloVero = 0;
    const ora = { ...STATI[stato] };
    let angolo = Math.random() * 6, voce = 0, larghezza = 0, altezza = 0, dpr = 1;

    function misura() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      larghezza = canvas.clientWidth; altezza = canvas.clientHeight;
      canvas.width = Math.round(larghezza * dpr); canvas.height = Math.round(altezza * dpr);
    }
    new ResizeObserver(misura).observe(canvas);
    misura();

    const nuvola = {
      canvas,
      visibile() {
        if (!attivo || !larghezza || !altezza) return false;
        const r = canvas.getBoundingClientRect();
        return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
      },
      disegna(dt, t) {
        const meta = STATI[stato] || STATI.riposo, k = 1 - Math.exp(-dt * 3.2);
        for (const c in meta) ora[c] += (meta[c] - ora[c]) * k;
        // La voce di Jack, quando parla, non è un audio da misurare: un respiro irregolare che sembra parlato
        const parlato = stato === "parla" || stato === "presenta"
          ? 0.5 + 0.5 * Math.sin(t * 7.3) * Math.sin(t * 2.9 + 1) * Math.sin(t * 1.3 + 2) : 0;
        // Se arriva il volume vero di chi parla (l'audio che suona), si segue quello
        const vero = performance.now() - livelloVero < 300;
        voce += ((stato === "ascolto" || vero ? livello : parlato) - voce) * (1 - Math.exp(-dt * 10));
        angolo += dt * ora.gira;

        const w = larghezza * dpr, h = altezza * dpr, lato = Math.min(w, h);
        ctx.clearRect(0, 0, w, h);
        const cx = w / 2, cy = h / 2;
        const raggio = lato * ora.r * (1 + voce * (stato === "ascolto" ? 0.35 : 0.12)) * (stato === "pensa" ? 1 + 0.05 * Math.sin(t * 3) : 1);
        const onda = ora.onda + voce * 0.16;
        const ca = Math.cos(angolo), sa = Math.sin(angolo), inc = 0.35 + 0.15 * Math.sin(t * 0.21);
        const ci = Math.cos(inc), si = Math.sin(inc);
        const fuori = [];
        for (const [x0, y0, z0, fase] of P) {
          // Onde morbide sulla superficie: la nuvola respira e si deforma piano
          const d = 1 + onda * (Math.sin(x0 * 3.1 + t * 1.7 + fase * 0.15) * Math.sin(y0 * 2.6 - t * 1.3) + 0.6 * Math.sin(z0 * 3.7 + t * 2.1));
          let x = x0 * d, y = y0 * d, z = z0 * d;
          const x1 = x * ca - z * sa, z1 = x * sa + z * ca;      // giro attorno all'asse verticale
          const y2 = y * ci - z1 * si, z2 = y * si + z1 * ci;    // un po' inclinata verso chi guarda
          const prof = (z2 + 1.3) / 2.6;                         // 0 dietro, 1 davanti
          const s = 1 / (1.9 - z2 * 0.5);
          fuori.push([cx + x1 * raggio * s * 1.4, cy + y2 * raggio * s * 1.4, prof]);
        }
        fuori.sort((a, b) => a[2] - b[2]);
        // Un alone appena accennato, del colore della voce: più forte quando qualcuno parla
        const alone = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.min(raggio * 1.9, lato * 0.5));
        alone.addColorStop(0, `rgba(${colB[0]},${colB[1]},${colB[2]},${(0.10 + voce * 0.14) * ora.luce})`);
        alone.addColorStop(1, `rgba(${colB[0]},${colB[1]},${colB[2]},0)`);
        ctx.fillStyle = alone;
        ctx.fillRect(0, 0, w, h);
        const base = lato * 0.0092;
        for (const [x, y, p] of fuori) {
          const r = Math.round(colB[0] + (colA[0] - colB[0]) * p), g = Math.round(colB[1] + (colA[1] - colB[1]) * p), b = Math.round(colB[2] + (colA[2] - colB[2]) * p);
          ctx.fillStyle = `rgba(${r},${g},${b},${(0.18 + 0.82 * p * p) * ora.luce})`;
          ctx.beginPath();
          ctx.arc(x, y, base * (0.45 + 0.9 * p), 0, 6.2832);
          ctx.fill();
        }
      },
    };
    TUTTE.add(nuvola);
    if (FERMO.matches) STATI.parla.onda = STATI.presenta.onda = 0.04;
    avvia();
    return {
      stato(s) { if (STATI[s]) stato = s; },
      livello(v) { livello = Math.max(0, Math.min(1, +v || 0)); livelloVero = performance.now(); },
      colori([a, b] = []) { colA = esadecimale(a); colB = esadecimale(b || a); },
      attivo(si) { attivo = !!si; if (attivo) avvia(); },
    };
  };
})();
