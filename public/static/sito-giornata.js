// La pagina iniziale del sito: le tue prossime 24 ore (scripts/sito/giornata.html, static/sito-giornata.css).
// La giornata va avanti da sola, un momento dopo l'altro, partendo dall'ora vera di chi guarda. La pagina scorre sempre libera:
// qui lo scorrimento non si legge e non si tocca (il 22/12 la giornata si faceva girando la rotella, e dava sui nervi).
// Lo script dice solo a che punto siamo (data-fase, data-passo): il movimento lo fanno gli stili, con transform e opacity.
// Un solo timer, fermo quando la scena non si vede, la scheda e' nascosta o si preme pausa. Nessuna misura della pagina.
(() => {
  const radice = document.documentElement, S = document.getElementById("giornata");
  if (!S) return;
  const $ = (id) => document.getElementById(id), q = (s, d = S) => d.querySelector(s), qq = (s, d = S) => [...d.querySelectorAll(s)];
  const crea = (tag, classe, testo) => { const e = document.createElement(tag); if (classe) e.className = classe; if (testo) e.textContent = testo; return e; };
  const calmo = matchMedia("(prefers-reduced-motion: reduce)"), dialogo = $("g-dialogo"), banco = q(".g-banco"), fila = q(".g-fila"), ore_ = q(".g-ore");

  // ── Date nella lingua di chi legge. In italiano davanti a 8 e 11 ci vuole «dall'», per questo le frasi sono doppie. ──
  const data = (iso, anno) => new Intl.DateTimeFormat(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", ...(anno && { year: "numeric" }), timeZone: "UTC" }).format(new Date(iso + "T12:00:00Z"));
  const conApostrofo = (d) => /^(8|11)\b/.test(d);

  // ── La giornata: tre momenti tuoi, dall'ora di adesso in avanti, mai nel passato. I minuti si contano dalla mezzanotte di oggi. ──
  const ore = (h, m = 0) => h * 60 + m, NOTTE = ore(24, 5), DOMANI = ore(24);
  const quando = new Date(), N = quando.getHours() * 60 + quando.getMinutes();
  function momenti(n) {
    if (n < 5) return [["dormi", 5, "volo"], ["colazione", ore(7, 40), "preventivo"], ["pranzi", ore(13, 5), "sito"]];
    if (n < ore(5)) return [["colazione", ore(7, 40), "preventivo"], ["pranzi", ore(13, 5), "sito"], ["dormi", NOTTE, "volo"]];
    if (n < ore(11, 40)) return [["guidi", n + 18, "preventivo"], ["pranzi", ore(13, 5), "appunti"], ["dormi", NOTTE, "volo"]];
    if (n < ore(14)) return [["pranzi", n + 12, "preventivo"], ["spesa", ore(17, 30), "sito"], ["dormi", NOTTE, "volo"]];
    if (n < ore(19)) return [["guidi", n + 18, "preventivo"], ["ceni", Math.max(ore(20, 30), n + 90), "sito"], ["dormi", NOTTE, "volo"]];
    if (n < ore(23)) return [["film", Math.max(ore(20, 45), n + 20), "preventivo"], ["dormi", NOTTE, "volo"], ["colazione", DOMANI + ore(7, 40), "appunti"]];
    return [["dormi", NOTTE, "volo"], ["colazione", DOMANI + ore(7, 40), "preventivo"], ["pranzi", DOMANI + ore(13, 5), "sito"]];
  }
  const parola = (m) => { const g = Math.floor(m / 1440), h = (m / 60) % 24; return g <= 0 && N >= 5 ? (h >= 18 ? "Stasera" : "Oggi") : h < 5 ? "Stanotte" : h < 12 ? "Domattina" : "Domani"; };
  const cifre = (m) => { const x = ((Math.round(m) % 1440) + 1440) % 1440; return String(Math.floor(x / 60)).padStart(2, "0") + ":" + String(x % 60).padStart(2, "0"); };
  // Le frasi lunghe (certe lingue) scendono di misura: si contano le lettere, cosi' il browser non deve rifare i conti della pagina
  const lunghezza = (t) => [...t].reduce((s, c) => s + (/[　-鿿가-힯＀-￯]/.test(c) ? 1.9 : 1), 0);
  const veste = (e, t) => { const l = lunghezza(t); e.classList.toggle("g-lunga", l > 25 && l <= 38); e.classList.toggle("g-lunghissima", l > 38); };

  // In italiano l'articolo resta attaccato alla sua parola: mai «Jack fa il / preventivo»
  const unito = (t) => (/^it/.test(radice.lang || "it") ? t.replace(/ (il|lo|la|gli|le|i|un|una) (?=\S+$)/, " $1\u00a0") : t);
  function mezza(classe, testo) { const s = crea("span", classe), b = crea("b", "", unito(testo)); s.append(b); return s; }
  function foglio(corpo, notte, i, titolo) {
    const b = crea("button", "g-foglio" + (notte ? " g-scuro" : "")); b.type = "button"; b.style.setProperty("--i", i); b.setAttribute("aria-label", titolo);
    const avviso = q(".g-avviso").cloneNode(true); avviso.hidden = false;
    b.append(...(notte ? [avviso, q(".g-prezzi", corpo).cloneNode(true)] : [q(".g-carta > *", corpo).cloneNode(true)]));
    b.onclick = () => apri(b); b.onpointerenter = (e) => { if (e.pointerType === "mouse") { sopra = true; controlla(); } }; b.onpointerleave = () => { if (sopra) { sopra = false; controlla(); } };
    return b;
  }
  const G = momenti(N).map(([vita, t, lavoro], i) => {
    const notte = lavoro === "volo", corpo = q(`.g-corpo[data-lavoro="${lavoro}"]`), chat = q(`.g-chat[data-lavoro="${lavoro}"]`), jack = q(`[data-fa="${lavoro}"]`).textContent;
    const detto = crea("p", "g-detto"); detto.id = "g-detto-" + (i + 1); detto.append(mezza("g-tu", q(`[data-vita="${vita}"]`).textContent), " ", mezza("g-jack", jack)); q(".g-sera").before(detto);
    chat.classList.toggle("g-guida", vita === "guidi");
    const titolo = notte ? jack : q(".g-testa b", corpo).textContent;
    return { t, fine: t + (notte ? 355 : 0), notte, corpo, chat, detto, sale: null, posato: null, crea: () => foglio(corpo, notte, i, titolo), dida: [q(".g-dida", corpo), q(".g-esito", chat)] };
  });
  qq(".g-corpo, .g-chat").forEach((e) => { if (!G.some((x) => x.corpo === e || x.chat === e)) e.remove(); }); // il lavoro che oggi non si racconta
  // I fogli nascono quando servono, o quando il telefono non ha altro da fare: all'apertura non pesano
  // Dove le righe vanno a capo (certe lingue) il foglio e' piu' alto: gli stili devono saperlo, o salirebbe sopra il titolo
  const adatta = (f) => f.style.setProperty("--alto", Math.max(22.6, f.offsetHeight / parseFloat(getComputedStyle(f).fontSize)).toFixed(1));
  const sorge = (g) => { if (!g.sale) { banco.insertBefore(g.sale = g.crea(), fila); document.fonts.ready.then(() => adatta(g.sale)); } return g.sale; }, posa = () => G.forEach((g) => { if (!g.posato) fila.append(g.posato = g.crea()); });
  const quandoPuoi = (f) => (window.requestIdleCallback ? requestIdleCallback(f, { timeout: 1500 }) : setTimeout(f, 300));
  // La sera, sotto ogni foglio: che ora era, cosa facevi tu e cosa faceva Jack
  q(".g-fatti").append(...G.map((g) => { const li = crea("li"), ora = crea("time", "", cifre(g.t)), [tu, jack] = g.detto.querySelectorAll("b"); ora.dataset.noTraduci = ""; li.append(ora, crea("span", "", tu.textContent), crea("b", "", jack.textContent)); return li; }));
  const sera = q(".g-sera"); sera.id = "g-detto-4";
  const detti = [q("h1"), ...G.map((g) => g.detto), sera];
  detti.forEach((d) => [...d.children].forEach((x) => veste(x, x.textContent)));
  // Sul telefono sopra la linea sta una riga e sotto due, in ogni lingua: qui si dice quanto sono larghe le parole (in «em»), la misura la scelgono gli stili
  const penna = crea("canvas").getContext("2d");
  if (penna) {
    penna.font = 700 + " 100px " + "inter,system-ui,sans-serif"; // (a pezzi e minuscolo: intero finirebbe fra le frasi da tradurre)
    const em = (t) => penna.measureText(t).width / 100 - (/[\u0600-\u06ff\u0900-\u0e7f]/.test(t) ? 0 : .05 * t.length);
    const inDue = (p) => (p.length < 2 ? em(p[0]) : Math.min(...p.slice(1).map((_, i) => Math.max(em(p.slice(0, i + 1).join(" ")), em(p.slice(i + 1).join(" "))))));
    S.style.setProperty("--em", Math.max(...detti.flatMap((d) => { const [tu, jack] = [...d.querySelectorAll("b")].map((b) => b.textContent); return [em(tu), inDue(jack.split(" "))]; })).toFixed(2));
  }

  function apri(b) {
    dialogo.querySelector("div").replaceChildren(...[...b.children].map((x) => x.cloneNode(true)));
    dialogo.classList.toggle("g-scuro", b.classList.contains("g-scuro")); dialogo.setAttribute("aria-label", b.getAttribute("aria-label")); dialogo.showModal(); controlla();
  }
  dialogo.querySelector(".g-chiudi").onclick = () => dialogo.close();
  dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });
  dialogo.addEventListener("close", () => controlla());

  // ── Il cielo ── Per ogni ora: dove sta il sole, quanto e' caldo, quanto e' chiaro. Il viaggio da un'ora all'altra lo fa il browser da solo.
  const oraEl = q(".g-orologio time"), parolaEl = q(".g-orologio span"), oraTel = q(".g-tel-ora"), sole = q(".g-sole"), pezzi = { caldo: [q(".g-sole i"), q(".g-brace")], di: q(".g-di"), stelle: q(".g-stelle"), luce: q(".g-terra i") };
  let larga = 1200, alta = 300, rx = 520, ry = 220;
  const limita = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), dolce = (k) => k * k * (3 - 2 * k), campana = (h, c, l) => Math.exp(-(((h - c) / l) ** 2));
  function cielo(m) {
    const h = (((m / 60) % 24) + 24) % 24, a = ((h - 6) / 24) * Math.PI * 2, x = (larga / 2 - rx * Math.cos(a)).toFixed(1), chiaro = limita(Math.min((h - 6) / 2.5, (18.6 - h) / 2.2));
    return { sole: `translate3d(${x}px,${(alta - ry * Math.sin(a)).toFixed(1)}px,0)`, brace: `translate3d(${x}px,0,0)`, caldo: Math.min(1, campana(h, 6.8, 1.5) + campana(h, 18.2, 1.6)).toFixed(3), chiaro: chiaro.toFixed(3), stelle: limita(Math.max((5.6 - h) / 1.4, (h - 18.8) / 1.4)).toFixed(3) };
  }
  let mostrata = ore(6), verso = N, scritta = "", giro = 0, raddrizza = null;
  function scrivi(m) { mostrata = m; const c = cifre(m); if (c !== scritta) oraEl.textContent = oraTel.textContent = scritta = c; }
  function viaggia(a, ms) {
    verso = a; const da = mostrata, c = cielo(a), n = Math.max(6, Math.min(16, Math.round(Math.abs(a - da) / 40))), tappe = () => Array.from({ length: n + 1 }, (_, i) => cielo(da + (a - da) * dolce(i / n))), passi = tappe(); clearTimeout(giro);
    const porta = (e, prop, v) => { e.style[prop] = v(c); return ms && !calmo.matches && e.animate ? e.animate(passi.map((p) => ({ [prop]: v(p) })), { duration: ms }) : null; };
    const strade = [[porta(sole, "transform", (p) => p.sole), "sole"], [porta(pezzi.caldo[1], "transform", (p) => p.brace), "brace"]];
    // Le misure dello schermo arrivano (o cambiano) a viaggio cominciato: va avanti da dov'e', ma sulla strada giusta
    raddrizza = () => { for (const [v, chi] of strade) if (v?.playState === "running") v.effect.setKeyframes(tappe().map((p) => ({ transform: p[chi] }))); };
    pezzi.caldo.forEach((e) => porta(e, "opacity", (p) => p.caldo));
    porta(pezzi.di, "opacity", (p) => p.chiaro); porta(pezzi.luce, "opacity", (p) => 1 - p.chiaro); porta(pezzi.stelle, "opacity", (p) => p.stelle);
    if (!ms || calmo.matches) { scrivi(a); return; }
    // l'orologio cambia venti volte al secondo: all'occhio corre uguale, al telefono costa un terzo
    const t0 = performance.now(), avanti = () => { const k = limita((performance.now() - t0) / ms); scrivi(da + (a - da) * dolce(k)); if (k < 1) giro = setTimeout(avanti, 50); }; avanti();
  }

  // ── Regia ── 0 lo slogan (intanto arriva la prima richiesta), 1-3 i tre momenti, 4 la sera: i tre lavori in fila
  const TEMPI = { chiede: 1700, lavora: 3400, pronto: 3700 }, APRE = 2900, SERA = 6800, GIRI = 3;
  let fase = 0, giri = 0, fermo = false, finito = false, vista = true, sopra = false, andava = true, poi = null, resta = 0, scade = 0, timer = 0;
  const tacche = [...G.map((g) => g.t), N + 1440].map((t, i) => {
    const b = crea("button", "g-tacca"), s = crea("span", "", cifre(t)); s.dataset.noTraduci = ""; b.type = "button"; b.append(crea("i"), s); b.setAttribute("aria-labelledby", "g-detto-" + (i + 1)); b.onclick = () => tocca(i + 1); ore_.append(b); return b;
  });
  const pausa = crea("button", "g-pausa"); pausa.type = "button"; ore_.append(pausa);
  pausa.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>';
  pausa.onclick = () => { if (finito) { giri = 0; finito = false; fermo = false; vai(0); } else fermo = !fermo; controlla(); };

  const corre = () => vista && !sopra && !document.hidden && !fermo && !finito && !calmo.matches && !dialogo.open;
  function conta() { clearTimeout(timer); scade = performance.now() + resta; timer = setTimeout(() => { const f = poi; poi = null; f(); }, resta); }
  function fra(ms, f) { poi = f; resta = ms; if (corre()) conta(); }
  function controlla() { // riparte o si ferma, senza perdere il punto
    const si = corre(); S.classList.toggle("g-ferma", !si && !finito); S.classList.toggle("g-fermata", fermo || finito); pausa.setAttribute("aria-label", finito ? "Rivedi" : fermo ? "Riprendi" : "Pausa");
    if (si === andava) return; andava = si;
    if (si) { if (poi) conta(); } else { clearTimeout(timer); if (poi) resta = Math.max(0, scade - performance.now()); }
  }
  const metti = (p) => { S.dataset.passo = p; };
  function passa(p) {
    const g = G[fase - 1]; metti(p);
    if (p === "lavora" && g.notte) viaggia(g.fine, TEMPI.lavora);
    if (calmo.matches) return;
    if (p === "chiede") fra(TEMPI.chiede, () => passa("lavora")); else if (p === "lavora") fra(TEMPI.lavora, () => passa("pronto")); else fra(TEMPI.pronto, () => vai(fase + 1));
  }
  function vai(k, p = "chiede") {
    const g = G[Math.max(0, k - 1)]; fase = k; clearTimeout(timer);
    detti.forEach((d, i) => d.classList.toggle("g-ora", i === k));
    if (k === 4) posa(); else if (k) sorge(g);
    G.forEach((x) => { for (const e of [x.corpo, x.chat, x.sale]) e?.classList.toggle("g-ora", x === g); });
    S.toggleAttribute("data-notte", !!g?.notte); S.dataset.fase = k;
    const dura = k === 4 ? SERA : TEMPI.lavora + TEMPI.pronto + (p === "chiede" ? TEMPI.chiede : 0);
    tacche.forEach((t, i) => { t.classList.remove("g-ora"); t.classList.toggle("g-fatta", i < k - 1); }); const t = tacche[k - 1]; tacche.forEach((x) => x.toggleAttribute("aria-current", x === t));
    if (!k) { parolaEl.textContent = N >= 30 && N < 300 ? "Neanche Jack dorme." : "Adesso"; if (mostrata > N + 720) mostrata -= 1440; viaggia(N, 1500); if (calmo.matches) metti("pronto"); else { metti("chiede"); fra(APRE, () => vai(1, "lavora")); } return; }
    t.style.setProperty("--dura", dura + "ms"); t.getBoundingClientRect(); t.classList.add("g-ora"); // riletta una volta: la barra riparte da zero
    if (g) { g.dida.forEach((d, i) => { d.textContent = d.dataset.vero || (d.dataset.vero = d.textContent); }); parolaEl.textContent = parola(g.t); if (mostrata > g.t + 720) mostrata -= 1440; viaggia(g.t, 1500); passa(calmo.matches ? "pronto" : p); return; }
    parolaEl.textContent = "Domani, a quest'ora"; viaggia(N + 1440, 1500); metti("pronto");
    if (!calmo.matches) fra(SERA, () => { giri += 1; if (giri < GIRI) vai(0); else { finito = true; controlla(); } });
  }
  // Un'ora toccata parte subito da quel momento; se era in pausa, resta sul lavoro finito
  function tocca(k) { finito = false; giri = 0; if (fermo && k < 4) { vai(k); clearTimeout(timer); metti("pronto"); if (G[k - 1].notte) viaggia(G[k - 1].fine, 0); poi = () => vai(k + 1); resta = TEMPI.pronto; } else vai(k); controlla(); }

  // Col dito: di lato si passa al momento dopo o a quello prima. In su e in giu' scorre la pagina, sempre.
  let x0 = 0, y0 = 0;
  S.addEventListener("touchstart", (e) => { const t = e.touches[0]; x0 = t.clientX; y0 = t.clientY; }, { passive: true });
  S.addEventListener("touchend", (e) => { const t = e.changedTouches[0], dx = t.clientX - x0; if (Math.abs(dx) < 50 || Math.abs(dx) < Math.abs(t.clientY - y0) * 1.8) return; tocca(limita(fase + (dx < 0 ? 1 : -1), 1, 4)); }, { passive: true });

  new IntersectionObserver((v) => {
    const prima = vista; vista = v[v.length - 1].isIntersecting;
    if (vista && !prima && finito) { finito = false; giri = 0; vai(0); } // la giornata era finita e torni a guardarla: ricomincia
    controlla();
  }, { threshold: .25 }).observe(S);
  // Se cambi scheda o blocchi il telefono Jack non si ferma: quando torni il lavoro è finito
  let viaDa = 0;
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { viaDa = performance.now(); controlla(); return; }
    const g = G[fase - 1]; controlla();
    if (g && !fermo && !calmo.matches && S.dataset.passo !== "pronto" && performance.now() - viaDa > 2500) { clearTimeout(timer); if (g.notte) viaggia(g.fine, 600); passa("pronto"); g.dida.forEach((d) => { d.textContent = "Eri via. Jack no."; }); }
  });
  calmo.addEventListener?.("change", () => { radice.classList.toggle("viva", !calmo.matches); controlla(); vai(fase || 1); });
  // I fogli in fila la sera stanno nella larghezza che c'e': la misura arriva dal browser quando cambia, non si chiede
  new ResizeObserver((v) => { const { width: w, height: h } = v[0].contentRect; if (w) fila.style.setProperty("--k", Math.min((w - (w > 420 ? 36 : 24)) / 1020, (h - 14) / 274).toFixed(4)); }).observe(banco);

  // Il sole sta sull'arco disegnato: le misure sono quelle del foglio di stile, che le cambia da solo con lo schermo e con la lingua
  const arco = q(".g-arco"), volta = new ResizeObserver((v) => {
    for (const { target, contentRect: { width: w, height: h } } of v) { if (!w) return; if (target === arco) { rx = w / 2 + 1; ry = h / 2 + 1; } else { larga = w; alta = h; } }
    const p = cielo(verso); sole.style.transform = p.sole; pezzi.caldo[1].style.transform = p.brace; raddrizza?.();
  });
  volta.observe(q(".g-volta")); volta.observe(arco);
  for (const f of [...G.map((g) => () => sorge(g)), posa]) quandoPuoi(f);

  // Si parte: il sole sale dall'alba alla tua ora, intanto sul telefono arriva la prima richiesta
  if (N < ore(6)) mostrata -= 1440; // chi apre di notte vede il sole tramontare fino alla sua ora
  vai(0); requestAnimationFrame(() => S.classList.add("g-parte")); controlla();

  // ── La storia vera: un puntino per ogni cosa nuova della pagina Novità, negli ultimi dieci giorni ──
  let DATI = []; try { DATI = JSON.parse($("g-dati").textContent); } catch { /* pagina non generata: niente colonne */ }
  const QUANTI = 10, GIORNO = 864e5, ultimo = DATI.length ? Date.parse(DATI[DATI.length - 1][0]) : 0, colonne = q(".g-colonne", document);
  const giorni = DATI.length ? Array.from({ length: QUANTI }, (_, k) => { const iso = new Date(ultimo - (QUANTI - 1 - k) * GIORNO).toISOString().slice(0, 10), v = DATI.find((x) => x[0] === iso); return { iso, n: v ? v[1] : 0, titoli: v ? v[2] : [] }; }) : [];

  // Chi usa gia' Jack su questo dispositivo: l'app lascia scritto solo da che giorno e con quale piano (nessun nome, nessuna email)
  let tessera = null; try { tessera = JSON.parse(localStorage.getItem("jack-tessera") || "null"); } catch { /* niente */ }
  const giornoVero = (x) => /^\d{4}-\d{2}-\d{2}$/.test(x || "");
  let mio = "", pago = "";
  if (tessera && giornoVero(tessera.g)) {
    mio = tessera.g; const breve = data(mio), lunga = data(mio, true), nuove = DATI.reduce((s, x) => s + (x[0] >= mio ? x[1] : 0), 0);
    $("g-tu-dal").textContent = conApostrofo(breve) ? `Tu, dall'${breve}` : `Tu, dal ${breve}`; $("g-da").textContent = conApostrofo(lunga) ? `Con Jack dall'${lunga}.` : `Con Jack dal ${lunga}.`;
    if (nuove) $("g-mie").textContent = nuove === 1 ? "Da quando ci sei è arrivata una cosa nuova." : `Da quando ci sei sono arrivate ${nuove} cose nuove.`;
    const piano = { plus: "Plus", pro: "Pro", max: "Max" }[tessera.p];
    if (piano && giornoVero(tessera.dal)) { pago = tessera.dal; $("g-tuo-piano").textContent = `Il tuo piano è ${piano}.`; } else radice.classList.remove("paga");
  } else radice.classList.remove("mio", "paga");

  let scelto = -1;
  const detto_ = q(".g-giorno", document);
  function scegli(k, fuoco) {
    if (k === scelto || !giorni[k] || !giorni[k].n) return;
    scelto = k; const g = giorni[k]; q("b", detto_).textContent = data(g.iso); q("ul", detto_).replaceChildren(...g.titoli.map((t) => crea("li", "", t)));
    [...colonne.children].forEach((b, j) => { b.setAttribute("aria-pressed", String(j === k)); b.tabIndex = j === k ? 0 : -1; if (j === k && fuoco) b.focus(); });
  }
  colonne.style.setProperty("--alta", Math.max(1, ...giorni.map((g) => g.n)));
  quandoPuoi(() => { colonne.append(...giorni.map((g, k) => {
    const b = crea("button", [mio && g.iso >= mio && "g-mia", pago && g.iso >= pago && "g-pagata"].filter(Boolean).join(" ")); b.type = "button"; b.disabled = !g.n; b.style.setProperty("--n", g.n); b.append(crea("span", "", String(+g.iso.slice(8))));
    b.setAttribute("aria-label", g.n === 1 ? `${data(g.iso)}: una cosa nuova` : `${data(g.iso)}: ${g.n} cose nuove`);
    b.onclick = () => scegli(k); b.onpointerenter = (e) => { if (e.pointerType === "mouse") scegli(k); }; return b;
  })); scegli(giorni.reduce((m, g, k) => (g.titoli.length > 2 ? k : m), giorni.length - 1)); });
  colonne.addEventListener("keydown", (e) => {
    const verso = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!verso) return;
    e.preventDefault(); let k = scelto + verso; while (giorni[k] && !giorni[k].n) k += verso; scegli(k, true);
  });

  // ── «Finisci tu la frase»: un esempio riempie la casella; quello che arriva a Jack e' la richiesta scritta bene ──
  const casella = $("primo-testo");
  document.querySelectorAll(".g-idee button").forEach((b) => {
    b.onclick = () => {
      const [detto, manda] = b.children; casella.value = detto.textContent; casella.dataset.manda = manda.textContent;
      if (matchMedia("(hover: hover)").matches) { casella.focus(); casella.setSelectionRange(casella.value.length, casella.value.length); }
    };
  });
  casella?.addEventListener("input", () => { delete casella.dataset.manda; });
})();
