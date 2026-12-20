// Sito: Jack che disegna in Paint, passo per passo. I tratti NON sono finti: sono il piano vero che
// Jack usa sul PC (app/disegno.py, pianifica() con dettaglio «alto»), salvato in static/sito-img/tratti-*.bin.
// Jack passa i colori uno alla volta (prima quelli con più tratti) e per ogni colore tutte le righe:
// qui si vede proprio così, solo più veloce.
//
// Due scene, con le schede sopra: «Da una foto» (ricopia la Gioconda) e «Da una frase» (prima crea l'opera,
// poi la dipinge in Paint). Gira solo quando si vede; con «riduci movimento» mostra il disegno finito.
(() => {
  const box = document.getElementById("paint-demo");
  if (!box) return;
  const $ = (s) => box.querySelector(s);
  const FERMO = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const SCENE = [
    { nome: "Da una foto", tratti: "/static/sito-img/tratti-gioconda.bin", richiesta: "Ricopiami questa in Paint", foto: "/static/sito-img/gioconda-originale.webp",
      passi: [[0, "Apro Paint sul tuo PC e prendo la matita"], [1, "La ricopio, colore per colore"], [2, "Fatto: è in Paint, sul tuo PC"]], durata: 15000 },
    { nome: "A voce, in macchina", tratti: "/static/sito-img/tratti-faro.bin", richiesta: "Dipingimi in Paint un faro al tramonto, a olio", opera: "/static/sito-img/faro-klein.webp", voce: true,
      passi: [[0, "Creo l'opera"], [1, "La dipingo in Paint sul tuo PC"], [2, "Fatto: la trovi in Paint quando arrivi"]], durata: 17000 },
  ];

  // ── Il disegno: file binario con w, h, passo, strati (colore + tratti [x0, x1, y]) ──
  const cache = new Map();
  async function carica(url) {
    if (cache.has(url)) return cache.get(url);
    const b = await (await fetch(url)).arrayBuffer(), v = new DataView(b);
    const d = { w: v.getUint16(0, true), h: v.getUint16(2, true), passo: v.getUint16(4, true), strati: [] };
    let o = 8, tot = 0;
    for (let i = 0, n = v.getUint16(6, true); i < n; i++) {
      const colore = `rgb(${v.getUint8(o)},${v.getUint8(o + 1)},${v.getUint8(o + 2)})`, quanti = v.getUint32(o + 4, true);
      d.strati.push({ colore, tratti: new Uint16Array(b.slice(o + 8, o + 8 + quanti * 6)) });
      o += 8 + quanti * 6; tot += quanti;
    }
    d.totale = tot;
    cache.set(url, d);
    return d;
  }

  const tela = $(".pd-tela"), ctx = tela.getContext("2d"), matita = $(".pd-matita");
  const colore1 = $(".pd-colore"), stato = $(".pd-stato"), schede = [...box.querySelectorAll(".pd-schede button")];
  const chat = $(".pd-chat"), anteprima = $(".pd-anteprima");
  let partito = false, scena = 0, giro = 0, inizio = 0, visibile = false, disegno = null, fatto = 0, strato = 0, indice = 0, fase = -1, opera = null;

  function pulisci() {
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, tela.width, tela.height);
    fatto = 0; strato = 0; indice = 0; fase = -1;
    matita.style.opacity = 0;
  }

  async function avviaScena(i) {
    scena = i;
    schede.forEach((b, k) => b.setAttribute("aria-selected", String(k === i)));
    const s = SCENE[i];
    chat.innerHTML = `<div class="b-tu">${s.foto ? `<img src="${s.foto}" alt="">` : ""}${s.voce ? '<span class="mic"></span>' : ""}<span></span></div><div class="b-jack"><span class="stato-j pd-passo"></span></div>`;
    chat.querySelector(".b-tu span:last-child").textContent = s.richiesta;
    const tel = box.querySelector(".tel");
    tel?.classList.toggle("tel-guida", !!s.voce);
    box.querySelector(".pd-chi").textContent = s.voce ? "Modalità guida" : "Jack";
    const casella = box.querySelector(".tel-casella span");
    if (casella) casella.textContent = s.voce ? "Parla pure, ti ascolto" : "Scrivi a Jack…";
    anteprima.hidden = !s.opera;
    disegno = null; // finché non c'è tutto, l'animazione aspetta (anche se si cambia scheda a metà)
    const d = await carica(s.tratti);
    if (scena !== i) return;
    if (s.opera) opera = opera || await new Promise((ok) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(null); im.src = s.opera; });
    if (scena !== i) return;
    disegno = d;
    if (scena !== i) return;
    tela.width = disegno.w; tela.height = disegno.h;
    pulisci();
    if (FERMO) { disegnaFino(disegno.totale); passo(2); return; }
    inizio = performance.now();
    if (!giro && visibile) giro = requestAnimationFrame(anima);
  }

  function passo(n) {
    if (n === fase) return;
    fase = n;
    const t = SCENE[scena].passi.find((p) => p[0] === n);
    const el = chat.querySelector(".pd-passo");
    el.textContent = t ? t[1] : "";
    el.classList.toggle("ok", n === 2);
  }

  // Disegna i tratti fino al numero «fino», continuando da dove era arrivato
  function disegnaFino(fino) {
    const p = disegno.passo, mezzo = p >> 1;
    let x = 0, y = 0;
    while (fatto < fino && strato < disegno.strati.length) {
      const s = disegno.strati[strato];
      if (indice === 0) { ctx.fillStyle = s.colore; colore1.style.background = s.colore; }
      const t = s.tratti, k = indice * 3;
      x = t[k + 1]; y = t[k + 2];
      ctx.fillRect(t[k], y - mezzo, t[k + 1] - t[k] + 1, p);
      fatto++; indice++;
      if (indice * 3 >= t.length) { strato++; indice = 0; }
    }
    if (fatto) {
      matita.style.opacity = fatto < disegno.totale ? 1 : 0;
      matita.style.left = `${(x / disegno.w) * 100}%`;
      matita.style.top = `${(y / disegno.h) * 100}%`;
    }
    stato.textContent = fatto < disegno.totale
      ? `Colore ${Math.min(strato + 1, disegno.strati.length)} di ${disegno.strati.length} · ${fatto.toLocaleString("it-IT")} tratti di ${disegno.totale.toLocaleString("it-IT")}`
      : `Finito · ${disegno.strati.length} colori, ${disegno.totale.toLocaleString("it-IT")} tratti`;
  }

  // L'opera che nasce dal rumore, come la crea Jack prima di dipingerla
  const rumore = document.createElement("canvas");
  rumore.width = 96; rumore.height = 54;
  (() => { const r = rumore.getContext("2d"), d = r.createImageData(96, 54); for (let i = 0; i < d.data.length; i += 4) { const g = Math.random() * 255; d.data[i] = g; d.data[i + 1] = g * .9; d.data[i + 2] = g * 1.1; d.data[i + 3] = 255; } r.putImageData(d, 0, 0); })();
  const ant = anteprima.querySelector("canvas"), actx = ant.getContext("2d");
  // Senza «filter» del canvas (Safari non lo ha): l'opera si fa nitida passando da poche celle a tante.
  const piccola = document.createElement("canvas"), pctx = piccola.getContext("2d");
  function creaOpera(p) {
    if (!opera) return;
    const passi = 24, q = Math.floor(p * passi) / passi; // a scatti, come i passi veri della generazione
    const lato = Math.max(4, Math.round(4 + Math.pow(q, 2.2) * (ant.width - 4)));
    piccola.width = lato; piccola.height = Math.max(3, Math.round(lato * ant.height / ant.width));
    pctx.drawImage(opera, 0, 0, piccola.width, piccola.height);
    actx.imageSmoothingEnabled = true; actx.imageSmoothingQuality = "high";
    actx.globalAlpha = 1;
    actx.drawImage(piccola, 0, 0, ant.width, ant.height);
    actx.globalAlpha = Math.pow(1 - q, 1.3) * 0.9;
    actx.drawImage(rumore, 0, 0, ant.width, ant.height);
    actx.globalAlpha = 1;
    anteprima.querySelector("small").textContent = q < 1 ? `Passo ${Math.round(q * passi)} di ${passi}` : "Pronta · creata con l'IA";
  }

  function anima(ora) {
    giro = 0;
    if (!visibile || !disegno) return;
    const s = SCENE[scena], t = ora - inizio;
    const prima = s.opera ? 4200 : 1400; // quanto aspetta prima di cominciare a disegnare
    if (s.opera) creaOpera(Math.min(1, Math.max(0, (t - 600) / 3200)));
    if (t < prima) passo(0);
    else if (t < prima + s.durata) {
      passo(1);
      // all'inizio va piano (i primi tratti si vedono), poi accelera
      const k = (t - prima) / s.durata, e = k * k * (3 - 2 * k);
      disegnaFino(Math.floor(disegno.totale * (0.15 * k + 0.85 * e)));
    } else {
      disegnaFino(disegno.totale); passo(2);
      if (t > prima + s.durata + 4500) { avviaScena((scena + 1) % SCENE.length); return; }
    }
    giro = requestAnimationFrame(anima);
  }

  schede.forEach((b, i) => b.addEventListener("click", () => { if (i !== scena) avviaScena(i); }));
  new IntersectionObserver(([e]) => {
    visibile = e.isIntersecting;
    if (visibile && !partito) { partito = true; avviaScena(0); }
    else if (visibile && disegno && !giro && !FERMO) { inizio = performance.now() - 0; pulisci(); giro = requestAnimationFrame(anima); }
  }, { threshold: 0.25 }).observe(box);
})();
