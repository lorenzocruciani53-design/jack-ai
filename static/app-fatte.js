// Gli attrezzi delle app e dei giochi fatti da Jack (app/siti.py li mette nella pagina, prima del codice dell'AI): la memoria che non
// si rompe nella cornice isolata, lo schermo di gioco nitido, le frecce per tastiera e dito, il ritmo che si ferma se la pagina e' nascosta.
const J = (() => {
  const app = document.getElementById("app"), memoria = {};
  const leggi = (nome, se = null) => { try { const v = localStorage.getItem("jack:" + nome); return v === null ? se : JSON.parse(v); } catch { return nome in memoria ? memoria[nome] : se; } };
  const scrivi = (nome, valore) => { memoria[nome] = valore; try { localStorage.setItem("jack:" + nome, JSON.stringify(valore)); } catch { /* resta finche' la pagina e' aperta */ } return valore; };
  const colore = (nome) => getComputedStyle(document.querySelector(".sito")).getPropertyValue("--" + nome).trim() || nome;
  const caso = (n) => Math.floor(Math.random() * n);
  // Mischia la lista stessa e la ritorna: chi scrive «J.mischia(carte)» senza usare quello che torna si ritrovava le carte in ordine (31/12/2026).
  const mischia = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = caso(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const nuovo = (tag, classe = "", testo = "") => { const e = document.createElement(tag); if (tag === "button") e.type = "button"; if (classe) e.className = classe; if (testo !== "") e.textContent = testo; return e; };
  const soldi = (n, moneta = "EUR") => new Intl.NumberFormat(document.documentElement.lang || "it", { style: "currency", currency: moneta }).format(n || 0);
  const giorno = (d = new Date()) => `${d.getFullYear()}-${`${d.getMonth() + 1}`.padStart(2, "0")}-${`${d.getDate()}`.padStart(2, "0")}`; // il giorno di chi la usa, non quello di Londra
  const campo = () => app.querySelector(".gioco") || app.appendChild(nuovo("div", "gioco"));

  function punti(nome, valore) {
    let fila = app.querySelector(".punti");
    if (!fila) app.prepend((fila = nuovo("div", "punti")));
    let c = [...fila.children].find((x) => x.dataset.nome === nome || x.textContent.trim().toLowerCase().startsWith(nome.toLowerCase()));
    if (!c?.querySelector("b")) { c?.remove(); c = nuovo("div", "", nome); c.append(nuovo("b")); fila.append(c); }
    c.dataset.nome = nome;
    c.querySelector("b").textContent = valore;
    c.querySelector("b").classList.toggle("lungo", `${valore}`.length > 7);
    return valore;
  }
  function record(valore, vinceIlMinore = false) {
    const prima = leggi("record", null);
    if (valore === undefined) return prima ?? 0;
    return prima === null || (vinceIlMinore ? valore < prima : valore > prima) ? scrivi("record", valore) : prima;
  }
  let schermo = null; // l'ultima J.tela: J.tocco ci trova la casella
  function tela(colonne, righe, disegna) {
    const box = campo(), tela = box.appendChild(nuovo("canvas")), c = tela.getContext("2d"), t = { c, colonne, righe, lato: 1 };
    box.style.aspectRatio = colonne + " / " + righe;
    t.pulisci = () => c.clearRect(0, 0, colonne * t.lato, righe * t.lato);
    t.quadro = (x, y, col = colore("a"), pieno = 0.88, tondo = 0.24) => { const l = t.lato * pieno, m = (t.lato - l) / 2; c.fillStyle = colore(col); c.beginPath(); c.roundRect(x * t.lato + m, y * t.lato + m, l, l, l * tondo); c.fill(); };
    // Anche «centro e raggio» (x, y, 0.35, "c"), come lo scrive chi pensa alla tela normale.
    t.cerchio = (x, y, col = colore("a"), pieno = 0.8) => { if (typeof col === "number") [x, y, col, pieno] = [x - 0.5, y - 0.5, typeof pieno === "string" ? pieno : "a", col * 2]; c.fillStyle = colore(col); c.beginPath(); c.arc((x + 0.5) * t.lato, (y + 0.5) * t.lato, (t.lato * pieno) / 2, 0, 7); c.fill(); };
    t.rettangolo = (x, y, larga, alta, col = colore("a"), tondo = 0.2) => { c.fillStyle = colore(col); c.beginPath(); c.roundRect(x * t.lato, y * t.lato, larga * t.lato, alta * t.lato, Math.min(larga, alta) * t.lato * tondo); c.fill(); };
    t.testo = (x, y, testo, col = colore("testo"), grande = 1) => { c.fillStyle = colore(col); c.font = `700 ${t.lato * grande}px Inter, system-ui, sans-serif`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(testo, x * t.lato, y * t.lato); };
    const misura = () => {
      const r = box.getBoundingClientRect(), d = Math.min(3, devicePixelRatio || 1);
      if (!r.width) return;
      t.lato = r.width / colonne;
      tela.width = Math.round(r.width * d);
      tela.height = Math.round(r.height * d);
      c.setTransform(d, 0, 0, d, 0, 0);
      try { disegna?.(t); } catch { /* il gioco non e' ancora partito */ }
    };
    schermo = { tela, colonne, righe };
    new ResizeObserver(misura).observe(box);
    queueMicrotask(misura);
    return t;
  }
  function frecce(fai, bottoni = true) {
    const tasti = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0], w: [0, -1], s: [0, 1], a: [-1, 0], d: [1, 0] };
    addEventListener("keydown", (e) => { const v = tasti[e.key]; if (v && !/^(input|textarea|select)$/i.test(e.target.tagName || "")) { e.preventDefault?.(); fai(...v); } });
    const box = campo();
    let da = null;
    box.addEventListener("pointerdown", (e) => { da = [e.clientX, e.clientY]; });
    box.addEventListener("pointermove", (e) => {
      if (!da) return;
      const x = e.clientX - da[0], y = e.clientY - da[1];
      if (Math.max(Math.abs(x), Math.abs(y)) < 22) return;
      fai(...(Math.abs(x) > Math.abs(y) ? [Math.sign(x), 0] : [0, Math.sign(y)]));
      da = [e.clientX, e.clientY];
    });
    for (const fine of ["pointerup", "pointercancel"]) addEventListener(fine, () => { da = null; });
    if (!bottoni || app.querySelector(".frecce")) return;
    const p = nuovo("div", "frecce");
    for (const [posto, giro, v] of [["su", 0, [0, -1]], ["sx", -90, [-1, 0]], ["giu", 180, [0, 1]], ["dx", 90, [1, 0]]]) {
      const b = nuovo("button");
      b.type = "button";
      b.style.gridArea = posto;
      b.setAttribute("aria-label", { su: "↑", sx: "←", giu: "↓", dx: "→" }[posto]);
      b.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" style="transform:rotate(${giro}deg)"><path d="M12 19V5M5.500 11.500 12 5l6.500 6.500"/></svg>`;
      b.addEventListener("pointerdown", (e) => { e.preventDefault(); fai(...v); });
      b.addEventListener("click", (e) => { if (!e.detail) fai(...v); });
      p.append(b);
    }
    box.after(p);
  }
  // Un tocco sullo schermo di gioco, spazio o invio. Chi vuole sapere dove, «J.tocco((x, y) => …)», riceve la casella toccata.
  function tocco(fai) {
    const dove = fai.length > 1;
    campo().addEventListener("pointerdown", (e) => {
      if (e.target.closest(".cartello")) return;
      if (!dove) return fai(e);
      if (!schermo) return;
      const r = schermo.tela.getBoundingClientRect(), qui = (da, lungo, quante) => Math.max(0, Math.min(quante - 1, Math.floor((da / lungo) * quante)));
      if (r.width && r.height) fai(qui(e.clientX - r.left, r.width, schermo.colonne), qui(e.clientY - r.top, r.height, schermo.righe));
    });
    if (!dove) addEventListener("keydown", (e) => { if ((e.key === " " || e.key === "Enter") && !/^(input|textarea|select|button)$/i.test(e.target.tagName || "")) { e.preventDefault?.(); fai(e); } });
  }
  function giro(ms, fai) {
    let timer = 0, ogni = ms;
    const g = {
      parti(nuovoRitmo) { g.ferma(); if (nuovoRitmo) ogni = nuovoRitmo; timer = setInterval(() => { if (!document.hidden) fai(); }, ogni); return g; },
      ferma() { clearInterval(timer); timer = 0; return g; },
      ritmo(m) { ogni = m; return timer ? g.parti() : g; },
    };
    return g;
  }
  function fotogrammi(fai) {
    let id = 0, prima = 0;
    const passo = (ora) => { id = requestAnimationFrame(passo); const dt = Math.min(0.05, (ora - prima) / 1000 || 0); prima = ora; fai(dt); };
    const g = { parti() { g.ferma(); prima = performance.now(); id = requestAnimationFrame(passo); return g; }, ferma() { cancelAnimationFrame(id); id = 0; return g; } };
    return g;
  }
  function cartello(titolo, testo, bottone, fai) {
    document.querySelector(".cartello")?.remove();
    const dove = app.querySelector(".gioco") || app.parentElement, c = nuovo("div", "cartello"), b = nuovo("button", "", bottone || "OK");
    if (dove === app.parentElement) c.style.cssText = `background:var(--fondo);top:${-dove.getBoundingClientRect().top}px;bottom:auto;height:${innerHeight}px;padding:18px`; // tutto lo schermo
    c.setAttribute("role", "status");
    b.type = "button";
    c.append(nuovo("strong", "", titolo || ""), nuovo("p", "", testo || ""), b);
    b.addEventListener("click", () => { c.remove(); fai?.(); });
    dove.append(c);
    return c;
  }
  return { app, leggi, scrivi, colore, caso, mischia, nuovo, soldi, giorno, punti, record, tela, frecce, tocco, giro, fotogrammi, cartello };
})();
