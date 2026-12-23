// Sito: Jack che disegna in Paint, passo per passo. I tratti NON sono finti: sono il piano vero che
// Jack usa sul PC (app/disegno.py, pianifica() con dettaglio «alto»), salvato in static/sito-img/tratti-*.bin.
// Jack passa i colori uno alla volta e per ogni colore tutte le righe: qui si vede proprio così, solo più veloce.
//
// Lo schermo è quello vero: Paint di Windows 11 a tutto schermo e, sopra, la cornice che Jack mostra quando usa
// il PC (app/cornice.py): bordo colorato che gira, «Jack sta usando il tuo PC», i passaggi in alto a destra,
// «Ferma Jack», il suo cursore col fumetto. Tutto disegnato a misura fissa e rimpicciolito: identico su ogni schermo.
// Due scene: «Da una foto» (ricopia la Gioconda) e «A voce» (prima crea l'opera, poi la dipinge).
// Gira solo quando si vede; con «riduci movimento» mostra il disegno finito.
(() => {
  const box = document.getElementById("paint-demo");
  if (!box) return;
  const $ = (s) => box.querySelector(s);
  const FERMO = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const SCENE = [
    { tratti: "/static/sito-img/tratti-gioconda.bin", richiesta: "Ricopiami questa in Paint", foto: "/static/sito-img/gioconda-originale.webp",
      passi: ["Apro Paint sul tuo PC", "La ricopio, colore per colore", "Fatto: è in Paint, sul tuo PC"], fumetto: "Ricopio la foto, colore per colore", durata: 15000 },
    { tratti: "/static/sito-img/tratti-faro.bin", richiesta: "Dipingimi in Paint un faro al tramonto, a olio", opera: "/static/sito-img/faro-klein.webp", voce: true,
      passi: ["Creo l'opera", "La dipingo in Paint sul tuo PC", "Fatto: la trovi in Paint quando arrivi"], fumetto: "Dipingo il faro, colore per colore", durata: 16000 },
  ];

  // ── Il disegno: file binario con w, h, passo, strati (colore + tratti [x0, x1, y]) ──
  const cache = new Map();
  function carica(url) {
    if (!cache.has(url)) cache.set(url, fetch(url).then((r) => r.arrayBuffer()).then((b) => {
      const v = new DataView(b), d = { w: v.getUint16(0, true), h: v.getUint16(2, true), passo: v.getUint16(4, true), strati: [] };
      let o = 8, tot = 0;
      for (let i = 0, n = v.getUint16(6, true); i < n; i++) {
        const hex = "#" + [v.getUint8(o), v.getUint8(o + 1), v.getUint8(o + 2)].map((x) => x.toString(16).padStart(2, "0")).join("");
        const quanti = v.getUint32(o + 4, true);
        d.strati.push({ colore: hex, tratti: new Uint16Array(b.slice(o + 8, o + 8 + quanti * 6)) });
        o += 8 + quanti * 6; tot += quanti;
      }
      d.totale = tot;
      return d;
    }));
    return cache.get(url);
  }
  const immagine = (src) => new Promise((ok) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(null); im.src = src; });

  // ── Lo schermo, a misura fissa ──
  const pw = $(".pw"), scala = $(".pw-scala");
  const tela = $(".pw-tela"), ctx = tela.getContext("2d"), c1 = $(".pw-c1 i"), pos = $(".pw-pos b");
  const cursore = $(".jk-cursore"), fumetto = $(".jk-fumetto"), onda = $(".jk-onda"), righe = $(".jk-righe");
  const titolo = $(".jk-titolo"), tempo = $(".jk-tempo"), frase = $(".jk-frase");
  let k = 1, foglio = null; // foglio: dove sta la tela e in che scala
  const adatta = () => {
    foglio = null;
    const w = pw.clientWidth; if (!w) return;
    const stretto = w < 470, base = stretto ? 640 : 1024;
    pw.classList.toggle("pw-stretto", stretto);
    k = w / base;
    scala.style.width = `${base}px`; scala.style.height = `${pw.clientHeight / k}px`; scala.style.transform = `scale(${k})`;
  };
  new ResizeObserver(adatta).observe(pw); adatta();
  // dove sta un elemento, nelle misure dello schermo disegnato
  const dove = (el, fx = 0.5, fy = 0.5) => {
    const a = el.getBoundingClientRect(), b = scala.getBoundingClientRect();
    return [(a.left - b.left + a.width * fx) / k, (a.top - b.top + a.height * fy) / k];
  };
  // Un testo uguale a prima non si riscrive: riscriverlo rifa' i conti della pagina a ogni fotogramma
  const scrivi = (el, t) => { if (el._detto !== t) el.textContent = el._detto = t; };
  const vai = (x, y, piano) => { cursore.classList.toggle("va", !!piano); cursore.style.transform = `translate(${x}px, ${y}px)`; };
  const clic = (x, y) => { onda.style.transform = `translate(${x}px, ${y}px)`; onda.classList.remove("via"); void onda.offsetWidth; onda.classList.add("via"); };
  function riga(testo, fatta) {
    righe.querySelectorAll(".jk-riga.ora").forEach((r) => r.classList.remove("ora"));
    const r = document.createElement("div"); r.className = "jk-riga" + (fatta ? "" : " ora"); r.textContent = testo;
    righe.append(r); while (righe.children.length > 5) righe.firstChild.remove();
    return r;
  }

  // ── Il telefono ──
  const schede = [...box.querySelectorAll(".pd-schede button")], chat = $(".pd-chat"), anteprima = $(".pd-anteprima");
  const ant = anteprima.querySelector("canvas"), actx = ant.getContext("2d");
  let scena = 0;
  function passoTel(n) {
    const el = chat.querySelector(".pd-passo"); if (!el || el.dataset.n === String(n)) return;
    el.dataset.n = n; el.textContent = SCENE[scena].passi[n]; el.classList.toggle("ok", n === 2);
  }
  // L'opera che nasce dal rumore, come la crea Jack prima di dipingerla (senza «filter» del canvas: Safari non lo ha)
  const rumore = document.createElement("canvas"); rumore.width = 96; rumore.height = 54;
  (() => { const r = rumore.getContext("2d"), d = r.createImageData(96, 54); for (let i = 0; i < d.data.length; i += 4) { const g = Math.random() * 255; d.data[i] = g; d.data[i + 1] = g * .9; d.data[i + 2] = g * 1.1; d.data[i + 3] = 255; } r.putImageData(d, 0, 0); })();
  const piccola = document.createElement("canvas"), pctx = piccola.getContext("2d");
  let opera = null, passoOpera = -1;
  function creaOpera(p) {
    const q = Math.floor(p * 24) / 24;
    if (!opera || q === passoOpera) return; // ventiquattro passi, non sessanta ridisegni al secondo
    passoOpera = q;
    const lato = Math.max(4, Math.round(4 + Math.pow(q, 2.2) * (ant.width - 4)));
    piccola.width = lato; piccola.height = Math.max(3, Math.round(lato * ant.height / ant.width));
    pctx.drawImage(opera, 0, 0, piccola.width, piccola.height);
    actx.imageSmoothingEnabled = true; actx.globalAlpha = 1; actx.drawImage(piccola, 0, 0, ant.width, ant.height);
    actx.globalAlpha = Math.pow(1 - q, 1.3) * 0.9; actx.drawImage(rumore, 0, 0, ant.width, ant.height); actx.globalAlpha = 1;
    scrivi(anteprima.querySelector("small"), q < 1 ? `Passo ${Math.round(q * 24)} di 24` : "Pronta · creata con l'IA");
  }

  // ── La scena ──
  let giro = 0, inizio = 0, visibile = false, disegno = null, partito = false;
  let fatto = 0, strato = 0, indice = 0, fase = "", rigaColore = null, ultimoTesto = 0;
  function azzera() {
    foglio = null; passoOpera = -1; tempo._detto = "";
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, tela.width, tela.height);
    fatto = strato = indice = 0; fase = ""; rigaColore = null;
    pw.classList.remove("aperto", "jack", "mano", "matita", "finito");
    righe.replaceChildren(); titolo.textContent = "Jack al lavoro"; frase.textContent = "Jack sta usando il tuo PC"; tempo.textContent = "0:00";
    fumetto.classList.remove("si"); c1.style.background = "#000"; pos.textContent = "0, 0px";
  }
  async function avvia(i) {
    scena = i; disegno = null;
    schede.forEach((b, n) => b.setAttribute("aria-selected", String(n === i)));
    const s = SCENE[i];
    chat.innerHTML = `<div class="b-tu">${s.foto ? `<img src="${s.foto}" alt="">` : ""}${s.voce ? '<span class="mic"></span>' : ""}<span></span></div><div class="b-jack"><span class="stato-j pd-passo"></span></div>`;
    chat.querySelector(".b-tu span:last-child").textContent = s.richiesta;
    box.querySelector(".tel")?.classList.toggle("tel-guida", !!s.voce);
    $(".pd-chi").textContent = s.voce ? "A voce" : "Jack";
    const casella = $(".tel-casella span"); if (casella) casella.textContent = s.voce ? "Parla pure, ti ascolto" : "Scrivi a Jack…";
    anteprima.hidden = !s.opera;
    azzera();
    const d = await carica(s.tratti);
    if (s.opera && !opera) opera = await immagine(s.opera);
    if (scena !== i) return;
    disegno = d; tela.width = d.w; tela.height = d.h; azzera();
    if (FERMO) { creaOpera(1); disegnaFino(d.totale); fine(true); return; }
    inizio = performance.now();
    if (!giro && visibile) giro = requestAnimationFrame(anima);
  }
  function disegnaFino(fino) {
    const p = disegno.passo, mezzo = p >> 1; let x = -1, y = 0;
    while (fatto < fino && strato < disegno.strati.length) {
      const s = disegno.strati[strato], t = s.tratti, q = indice * 3;
      if (indice === 0) { ctx.fillStyle = s.colore; c1.style.background = s.colore; }
      x = t[q + 1]; y = t[q + 2];
      ctx.fillRect(t[q], y - mezzo, t[q + 1] - t[q] + 1, p);
      fatto++; indice++;
      if (indice * 3 >= t.length) { strato++; indice = 0; }
    }
    return x < 0 ? null : [x, y];
  }
  const testoColore = () => {
    const n = Math.min(strato + 1, disegno.strati.length);
    return `Colore ${n} di ${disegno.strati.length} (${disegno.strati[n - 1].colore}), ${Math.floor(100 * fatto / disegno.totale)}% fatto`;
  };
  function fine(subito) {
    pw.classList.add("aperto", "jack", "finito", "matita"); pw.classList.remove("mano");
    if (subito) { riga("Apro un foglio nuovo in Paint", 1); riga("Prendo la matita", 1); rigaColore = riga("", 1); }
    rigaColore.textContent = `Colore ${disegno.strati.length} di ${disegno.strati.length}, 100% fatto`; rigaColore.classList.remove("ora");
    titolo.textContent = "Ho finito"; frase.textContent = "Fatto"; fumetto.classList.remove("si");
    passoTel(2);
  }
  // Tempi (ms). La scena a voce prima crea l'opera sul telefono, poi passa al PC.
  function anima(ora) {
    giro = 0;
    if (!visibile || !disegno) return;
    const s = SCENE[scena], t = ora - inizio, zero = s.opera ? 4300 : 500, tt = t - zero;
    if (s.opera) creaOpera(Math.min(1, Math.max(0, (t - 500) / 3400)));
    const tappa = (nome, quando, fai) => { if (tt >= quando && !fase.includes(`|${nome}`)) { fase += `|${nome}`; fai(); } };
    if (t < zero) passoTel(0);
    else {
      scrivi(tempo, `${Math.floor(tt / 20000)}:${String(Math.floor(tt / 1000) * 3 % 60).padStart(2, "0")}`);
      tappa("jack", 0, () => { passoTel(s.opera ? 1 : 0); pw.classList.add("jack"); riga("Apro un foglio nuovo in Paint");
        const [x, y] = dove(pw, 0.5, 0.55); vai(x, y); });
      tappa("apri", 500, () => pw.classList.add("aperto", "mano"));
      tappa("verso", 1300, () => { righe.lastChild.classList.remove("ora"); riga("Prendo la matita");
        const [x, y] = dove($(".pw-matita")); vai(x - 2, y - 3, true); });
      tappa("clic", 2000, () => { const [x, y] = dove($(".pw-matita")); clic(x, y); pw.classList.add("matita"); });
      tappa("tela", 2500, () => { rigaColore = riga(testoColore()); passoTel(1);
        const [x, y] = dove(tela, 0.25, 0.2); vai(x, y, true); fumetto.textContent = s.fumetto; fumetto.classList.add("si"); });
      const via = 3200;
      if (tt >= via && tt < via + s.durata) {
        // all'inizio va piano (i primi tratti si vedono), poi accelera
        const q = (tt - via) / s.durata, e = q * q * (3 - 2 * q);
        const p = disegnaFino(Math.floor(disegno.totale * (0.12 * q + 0.88 * e)));
        if (p) {
          if (!foglio) foglio = [...dove(tela, 0, 0), tela.getBoundingClientRect().width / k / disegno.w];
          const [ox, oy, sc] = foglio;
          vai(ox + p[0] * sc, oy + p[1] * sc);
          if (ora - ultimoTesto > 140) { ultimoTesto = ora; rigaColore.textContent = testoColore(); pos.textContent = `${p[0]}, ${p[1]}px`; }
        }
        if (tt - via > 2600) fumetto.classList.remove("si");
      } else if (tt >= via + s.durata) {
        tappa("fine", via + s.durata, () => { disegnaFino(disegno.totale); fine(); });
        if (tt > via + s.durata + 2400) pw.classList.remove("jack");
        if (tt > via + s.durata + 5200) { avvia((scena + 1) % SCENE.length); return; }
      }
    }
    giro = requestAnimationFrame(anima);
  }

  schede.forEach((b, i) => b.addEventListener("click", () => avvia(i)));
  new IntersectionObserver(([e]) => {
    visibile = e.isIntersecting; pw.classList.toggle("in-vista", visibile);
    if (visibile && !partito) { partito = true; avvia(0); }
    else if (visibile && disegno && !giro && !FERMO) avvia(scena); // si riparte pulita, non da metà
  }, { threshold: 0.25 }).observe(box);
})();
