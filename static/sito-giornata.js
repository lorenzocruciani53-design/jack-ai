// La pagina iniziale del sito: le tue prossime 24 ore (scripts/sito/giornata.html, static/sito-giornata.css).
// Scorri e il sole attraversa la giornata, partendo dall'ora vera del tuo orologio; ti fermi, e Jack lavora sotto la linea.
// Lo scorrimento e' quello normale del browser: qui si legge soltanto. Un solo giro di fotogrammi, che si ferma appena niente si muove.
// Se questo file non parte, la classe «viva» se ne va e resta la pagina ferma, completa.
(() => {
  const radice = document.documentElement, S = document.getElementById("giornata");
  if (!S) return;
  const scena = document.getElementById("g-scena"), dialogo = document.getElementById("g-dialogo"), $ = (id) => document.getElementById(id);
  const q = (s, d = scena) => d.querySelector(s), qq = (s, d = scena) => [...d.querySelectorAll(s)];
  const crea = (tag, testo, classe) => { const e = document.createElement(tag); if (testo) e.textContent = testo; if (classe) e.className = classe; return e; };
  const limita = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), dolce = (x) => { const k = limita(x); return k * k * (3 - 2 * k); };
  const poco = matchMedia("(min-height: 480px)"), calmo = matchMedia("(prefers-reduced-motion: reduce)");

  const eroe = q(".g-eroe"), slogan = q(".g-slogan"), sotto = q(".g-sotto"), cenno = q(".g-cue"), orologio = q(".g-orologio"), oraEl = q("time"), parolaEl = q(".g-orologio span");
  const sole = q(".g-sole"), brace = q(".g-brace"), luce = q(".g-terra i"), cieloDi = q(".g-di"), tela = q(".g-punti"), cx = tela.getContext("2d");
  const fogli = q(".g-fogli"), sera = q(".g-sera"), storia = q(".g-storia"), colonne = q(".g-colonne");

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
  const frasi = Object.fromEntries(qq("[data-vita]").map((e) => [e.dataset.vita, e])), lavori = Object.fromEntries(qq(".g-atto").map((a) => [a.dataset.lavoro, a]));
  Object.values(lavori).forEach((a) => { a.hidden = true; });
  const G = momenti(N).map(([vita, t, lavoro], i) => {
    const a = lavori[lavoro], notte = lavoro === "volo";
    a.hidden = false; a.classList.toggle("g-guida", vita === "guidi"); q(".g-su", a).replaceChildren(frasi[vita]); scena.insertBefore(a, q(".g-banca"));
    const b = crea("button", "", "g-foglio" + (notte ? " g-scuro" : "")); b.type = "button"; b.tabIndex = -1; b.style.setProperty("--i", i);
    b.setAttribute("aria-label", q(notte ? ".g-jack" : ".g-testa b", a).textContent);
    b.append(...(notte ? [q(".g-avviso", a), q(".g-prezzi", a)] : [q(".g-carta > *", a)]).map((x) => x.cloneNode(true)));
    b.onclick = () => apri(b); fogli.append(b);
    return { a, t, fine: t + (notte ? 355 : 0), notte, foglio: b, righe: notte ? qq(".g-prezzi p", a) : [...q(".g-conv ul", a).children], pezzi: notte ? [] : [...q(".g-carta > *", a).children], dida: q(".g-dida", a), fatto: false };
  });
  const parola = (m) => { const g = Math.floor(m / 1440), h = (m / 60) % 24; return g <= 0 && N >= 5 ? (h >= 18 ? "Stasera" : "Oggi") : h < 5 ? "Stanotte" : h < 12 ? "Domattina" : "Domani"; };
  let detta = ""; // la parola accanto all'orologio lo segue: fissa sulla scena, all'alba diceva «08:53 Stanotte»
  const dici = (t) => { if (t !== detta) parolaEl.textContent = detta = t; };

  function apri(b) {
    dialogo.querySelector("div").replaceChildren(...[...b.children].map((x) => x.cloneNode(true)));
    dialogo.classList.toggle("g-scuro", b.classList.contains("g-scuro")); dialogo.setAttribute("aria-label", b.getAttribute("aria-label")); dialogo.showModal();
  }
  dialogo.querySelector(".g-chiudi").onclick = () => dialogo.close();
  dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });

  // ── La storia vera: un puntino per ogni cosa nuova della pagina Novità, negli ultimi dieci giorni ──
  let DATI = []; try { DATI = JSON.parse($("g-dati").textContent); } catch { /* pagina non generata: niente colonne */ }
  const QUANTI = 10, GIORNO = 864e5, ultimo_ = DATI.length ? Date.parse(DATI[DATI.length - 1][0]) : 0;
  const giorni = DATI.length ? Array.from({ length: QUANTI }, (_, k) => { const iso = new Date(ultimo_ - (QUANTI - 1 - k) * GIORNO).toISOString().slice(0, 10), v = DATI.find((x) => x[0] === iso); return { iso, n: v ? v[1] : 0, titoli: v ? v[2] : [] }; }) : [];
  const punti = giorni.flatMap((g, k) => Array.from({ length: g.n }, (_, j) => [k, j])), n = punti.length, alta = Math.max(1, ...giorni.map((g) => g.n));

  // Chi usa gia' Jack su questo dispositivo: l'app lascia scritto solo da che giorno e con quale piano (nessun nome, nessuna email)
  let tessera = null; try { tessera = JSON.parse(localStorage.getItem("jack-tessera") || "null"); } catch { /* niente */ }
  const giornoVero = (x) => /^\d{4}-\d{2}-\d{2}$/.test(x || "");
  let mio = "", pago = "";
  if (tessera && giornoVero(tessera.g)) {
    mio = tessera.g; const breve = data(mio), lunga = data(mio, true), nuove = DATI.reduce((s, x) => s + (x[0] >= mio ? x[1] : 0), 0);
    $("g-tu-dal").textContent = conApostrofo(breve) ? `Tu, dall'${breve}` : `Tu, dal ${breve}`; $("g-da").textContent = conApostrofo(lunga) ? `Con Jack dall'${lunga}.` : `Con Jack dal ${lunga}.`;
    if (nuove) $("g-mie").textContent = nuove === 1 ? "Da quando ci sei è arrivata una cosa nuova." : `Da quando ci sei sono arrivate ${nuove} cose nuove.`;
    const piano = { plus: "Plus", pro: "Pro", max: "Max" }[tessera.p];
    if (piano && giornoVero(tessera.dal)) {
      pago = tessera.dal; $("g-tuo-piano").textContent = `Il tuo piano è ${piano}.`;
    } else radice.classList.remove("paga");
  } else radice.classList.remove("mio", "paga");

  let scelto = -1;
  function scegli(k, fuoco) {
    if (k === scelto || !giorni[k] || !giorni[k].n) return;
    scelto = k; const g = giorni[k];
    q(".g-giorno b").textContent = data(g.iso); q(".g-giorno ul").replaceChildren(...g.titoli.map((t) => crea("li", t)));
    [...colonne.children].forEach((b, j) => { b.setAttribute("aria-pressed", String(j === k)); b.tabIndex = j === k ? 0 : -1; if (j === k && fuoco) b.focus(); });
    sveglia();
  }
  colonne.append(...giorni.map((g, k) => {
    const b = crea("button"); b.type = "button"; b.disabled = !g.n; b.style.setProperty("--n", g.n); b.append(crea("span", String(+g.iso.slice(8))));
    b.setAttribute("aria-label", g.n === 1 ? `${data(g.iso)}: una cosa nuova` : `${data(g.iso)}: ${g.n} cose nuove`);
    b.onclick = () => scegli(k); b.onpointerenter = (e) => { if (e.pointerType === "mouse") scegli(k); }; return b;
  }));
  colonne.addEventListener("keydown", (e) => {
    const verso = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!verso) return;
    e.preventDefault(); let k = scelto + verso; while (giorni[k] && !giorni[k].n) k += verso; scegli(k, true);
  });

  // ── Misure: si prendono una volta, e di nuovo solo se cambiano finestra, carattere o lingua. Mai a ogni fotogramma. ──
  let W = 0, H = 0, hz = 0, larga = true, viva = false, cima = 0, corsa = 1, rx = 0, ry = 0, rg = 0, dpr = 1, banda = 220, casa = [], salitaOra = 0, sferaX = 0, sferaY = 0, sferaR = 0, bocca = [0, 0], c0 = 0, cl = 44, passoP = 11, grosso = 3.4;
  const px = new Float32Array(n), py = new Float32Array(n), al = new Float32Array(n), lena = Float32Array.from({ length: n }, (_, i) => 5 + ((i * 7919) % 97) / 97 * 5);
  const sfera = Array.from({ length: n }, (_, i) => { const y = 1 - (2 * (i + .5)) / n, r = Math.sqrt(1 - y * y), a = i * 2.399963; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
  const riga = (i) => W * (.04 + .92 * ((i * .61803 + .11) % 1));
  const larghezza = (e) => { const c = document.createRange(); c.selectNodeContents(e); return c.getBoundingClientRect().width; };
  const corpo = (e) => parseFloat(getComputedStyle(e).fontSize), basso = (e) => e.offsetTop + e.offsetHeight;
  // Prima si scrive tutto, poi si legge tutto: cosi' il browser rifa' i conti tre volte sole
  function misura() {
    viva = radice.classList.contains("viva"); W = scena.clientWidth; H = viva ? scena.clientHeight : eroe.offsetHeight; larga = W > 900; hz = Math.round(H / 2);
    const tutte = qq(".g-frase"), righe = qq("b", slogan), prima = G[0].a;
    tutte.forEach((f) => f.classList.remove("g-lunga")); for (const [k, v] of [["--w", W + "px"], ["--oriz", hz + "px"], ["--fit", 1]]) S.style.setProperty(k, v);
    // Le frasi lunghe (certe lingue) scendono di misura e lo slogan entra sempre in larghezza
    rx = larga ? Math.min(W / 2 - 34, 700) : W * .445;
    const lunghe = tutte.filter((f) => f.offsetHeight > corpo(f) * 2.3), fit = Math.min(1, (larga ? Math.min(W - 80, rx * 1.84) : W - 40) / Math.max(...righe.map((b) => b.offsetWidth)));
    lunghe.forEach((f) => f.classList.add("g-lunga")); S.style.setProperty("--fit", fit.toFixed(3));
    // ─ da qui si legge soltanto ─
    cima = S.offsetTop; corsa = Math.max(1, S.offsetHeight - H);
    const su = G.map((g) => basso(q(".g-su", g.a))), sottoTu = Math.max(...su), sx = larga ? Math.max(40, W / 2 - 580) : 20;
    ry = larga ? Math.min(H * .41, hz - 78) : Math.max(150, hz - sottoTu - 28); rg = larga ? ry : Math.min(H * .37, H - hz - 40);
    // Quanto deve spostarsi ogni meta' dello slogan: «Tu» e «Jack» finiscono esattamente dove cominciano le frasi, e da li' cambia solo il resto
    const corpoTu = corpo(q(".g-tu", prima)), giu0 = q(".g-giu", prima).offsetTop, su0 = q(".g-su", prima).offsetTop + corpoTu;
    casa = righe.map((b, i) => { const c = b.parentElement, y = c.offsetTop + b.offsetTop, x = larga ? (W - b.offsetWidth) / 2 : 20; return { b, dx: sx - x, dy: (i ? giu0 : su0 - b.offsetHeight) - y, k: corpoTu / corpo(b) }; });
    salitaOra = larga ? 0 : 74 - orologio.offsetTop;
    // I fogli: alti quanto lo spazio libero sopra la linea; di notte dalla linea spunta solo la notifica. La sera stanno in fila accanto alle parole.
    const fin = Math.min(620, W * .5 - 120), dx = larga ? Math.min(W * .5 + 300, W - 24 - fin / 2) : W / 2, fl = larga ? 340 : 270;
    const inizioFila = larga ? 40 + sx + larghezza(q(".g-tu", sera)) : 20, scala = limita((W - 20 - inizioFila - 36) / (3 * fl), .24, .57), passoFila = fl * scala + 18, centro = larga ? Math.min(dx + 16, W - 20 - passoFila - fl * scala / 2) : W / 2;
    G.forEach((g, i) => {
      const alto = g.foglio.offsetHeight, fs = Math.min(1, (larga ? hz - 92 : hz - sottoTu - 14) / alto), nascosto = g.notte ? q(".g-prezzi", g.foglio).offsetHeight + (larga ? 14 : 10) : 0, cx = centro + (i - 1) * passoFila;
      g.zona = [dx - fl * fs / 2, hz - (g.notte ? alto - nascosto : alto * fs), dx + fl * fs / 2, hz]; g.zonaSera = [cx - fl * scala / 2, hz - alto * scala, cx + fl * scala / 2, hz];
      g.vesti = { fs: fs.toFixed(3), sotto: nascosto + "px", finY: q(".g-giu", g.a).offsetTop + q(".g-jack", g.a).offsetHeight + 14 };
      g.finestra = g.notte ? null : larga ? [dx - fin / 2, hz + 26, dx + fin / 2, hz + Math.min(426, H / 2 - 44)] : [20, g.vesti.finY, W - 20, g.vesti.finY + q(".g-fin", g.a).offsetHeight];
    });
    const prezziX = larga ? Math.min(dx + 40, W - 270) : 20;
    bocca = [dx - fin / 2, dx + fin / 2]; sferaR = larga ? 84 : 46; sferaX = larga ? prezziX - 170 : Math.min(W - 92, 360); sferaY = larga ? hz + Math.min(190, (H - hz) * .48) : hz + Math.min(196, (H - hz) * .56);
    cl = larga ? Math.min(44, (W / 2 - 190) / QUANTI) : (W - 40 - 34) / QUANTI; c0 = larga ? W / 2 + 84 : 20;
    const spazio = hz - basso(q(".g-su", storia)) - 30; passoP = larga ? Math.min(13, (hz - 110) / alta, 198 / alta) : limita(spazio / alta, 5.6, 10); grosso = larga ? passoP * .31 : Math.min(3, passoP * .31);
    // Dove stanno le parole in ogni fase: il sole, se ci finisce sopra, sbiadisce
    const r = (e, largo) => { let x = 0, y = 0; for (let k = e; k && k !== scena; k = k.offsetParent) { x += k.offsetLeft; y += k.offsetTop; } const l = largo || e.offsetWidth; if (!larga && radice.dir === "rtl") x += e.offsetWidth - l; return [x, y, x + l, y + e.offsetHeight]; };
    const colonna = (d) => [q(".g-su", d), q(".g-giu", d)].map((e) => r(e, Math.max(...qq(".g-frase", e).map(larghezza))));
    const prezzi = (g) => { const y = larga ? hz + 60 : g.vesti.finY; return [prezziX, y, prezziX + (larga ? 230 : 190), y + q(".g-prezzi", g.a).offsetHeight]; };
    zone = [[...righe, ...qq("p, .azioni a", sotto), ...(larga ? [] : [orologio])].filter((e) => e.offsetHeight).map((e) => r(e)), ...G.map((g) => (g.notte ? [...colonna(g.a), prezzi(g)] : colonna(g.a))), colonna(sera), []];
    // ─ e da qui si scrive soltanto ─
    q(".g-orbita path").setAttribute("d", `M${W / 2 - rx} ${hz}A${rx} ${ry} 0 0 1 ${W / 2 + rx} ${hz}A${rx} ${rg} 0 0 1 ${W / 2 - rx} ${hz}`);
    for (const [k, v] of [["--f-scala", scala.toFixed(3)], ["--f-passo", passoFila + "px"], ["--f-dx", centro - dx + "px"], ["--prezzi-x", prezziX + "px"]]) S.style.setProperty(k, v);
    G.forEach((g) => { g.foglio.style.setProperty("--fs", g.vesti.fs); g.foglio.style.setProperty("--sotto", g.vesti.sotto); g.a.style.setProperty("--fin-y", g.vesti.finY + "px"); });
    for (const [k, v] of [["--c-x", c0 + "px"], ["--c-l", cl + "px"], ["--c-h", alta * passoP + 14 + "px"], ["--c-n", QUANTI]]) storia.style.setProperty(k, v);
    dpr = Math.min(devicePixelRatio || 1, 1.5); banda = larga ? 220 : 200; tela.width = Math.round(W * dpr); tela.height = Math.round((larga ? 540 : 440) * dpr);
  }

  let zone = [], opaco = 1, opacoP = 1, sfuma = false;
  const libero = (x, y) => { let d = 99; const g = G[fase - 1], f = fase === 4 ? G.map((k) => k.zonaSera) : g ? [passo !== "chiede" && g.finestra, passo === "pronto" && g.zona].filter(Boolean) : []; for (const [a, b, c, e] of [...(zone[fase] || []), ...f]) d = Math.min(d, Math.hypot(Math.max(a - x, 0, x - c), Math.max(b - y, 0, y - e))); return limita((d - 13) / 16); };

  // ── Il cielo e il sole ──
  let oraMostrata = -1, caldoP = -1, chiaroP = -1, arrivoSole = 0;
  const campana = (h, c, l) => Math.exp(-(((h - c) / l) ** 2));
  function cielo(m) {
    const h = (((m / 60) % 24) + 24) % 24, a = ((h - 6) / 24) * Math.PI * 2, s = Math.sin(a), x0 = W / 2 - rx * Math.cos(a), y0 = hz - (s > 0 ? ry : rg) * s;
    const ax = c0 + cl * QUANTI + (larga ? 30 : 15), x = x0 + (ax - x0) * arrivoSole, y = y0 + (hz - y0) * arrivoSole;
    const caldo = Math.min(1, campana(h, 6.3, 1.5) + campana(h, 18.2, 1.6)), chiaro = limita(Math.min((h - 6) / 2.5, (18.6 - h) / 2.2));
    sole.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`;
    { const o = viva && aperto === 1 ? libero(x, y) : 1; opaco += (o - opaco) * (viva ? .22 : 1); if (Math.abs(o - opaco) < .02) opaco = o; if (opaco !== opacoP) { opacoP = opaco; sole.style.opacity = opaco.toFixed(2); } sfuma = opaco !== o; }
    if (Math.abs(caldo - caldoP) > .015) { caldoP = caldo; sole.style.setProperty("--caldo", caldo.toFixed(2)); brace.style.opacity = caldo.toFixed(2); }
    if (caldo > .015) brace.style.transform = `translate3d(${x.toFixed(1)}px,0,0)`;
    if (Math.abs(chiaro - chiaroP) > .01) { chiaroP = chiaro; cieloDi.style.opacity = chiaro.toFixed(2); luce.style.opacity = (1 - chiaro).toFixed(2); }
    const mm = ((Math.round(m) % 1440) + 1440) % 1440;
    if (mm !== oraMostrata) { oraMostrata = mm; oraEl.textContent = String(Math.floor(mm / 60)).padStart(2, "0") + ":" + String(mm % 60).padStart(2, "0"); if (G[fase - 1]) dici(parola(Math.round(m))); }
    return x;
  }

  // ── Regia: 0 apertura, 1-3 i tre momenti, 4 la sera dopo, 5 la storia vera (parti dello scorrimento utile) ──
  const T = [0, .08, .29, .5, .71, .87, 1];
  let fase = -1, passo = "chiede", p = 0, inizio = 0, entrato = 0, fermoDa = 0, fermato = false, tempo = N, aperto = 0, apre = 0, vista = true, gira = 0, ultimo = 0, raggio = 1.2;
  const metti = (v) => { passo = v; scena.dataset.passo = v; };
  const completa = (g, si) => { g.righe.forEach((r) => { r.classList.toggle("g-si", si); r.classList.remove("g-adesso"); }); g.pezzi.forEach((x) => x.classList.toggle("g-si", si)); };
  function cambia(s) {
    const prima = fase; fase = s;
    // Lasciare una scena la conclude: chi la salta la trova gia' fatta, chi torna indietro anche
    G.forEach((g, i) => { if (s > i + 1 || (prima === i + 1 && passo !== "chiede")) g.fatto = true; });
    entrato = performance.now(); fermato = false; const i = s - 1, g = G[i];
    metti(g && g.fatto ? "pronto" : "chiede"); scena.dataset.fase = s;
    G.forEach((x, k) => { x.a.classList.toggle("g-ora-si", k === i); completa(x, x.fatto); });
    sera.classList.toggle("g-ora-si", s === 4); storia.classList.toggle("g-ora-si", s === 5); sera.inert = s !== 4; storia.inert = s !== 5;
    dici(s === 0 ? (N >= 30 && N < 300 ? "Neanche Jack dorme." : "Adesso") : g ? parola(tempo) : s === 4 ? "Domani, a quest'ora" : "Oggi");
    fogliPosto();
  }
  function fogliPosto() {
    G.forEach((g, i) => {
      const c = g.foglio.classList; c.remove("g-in", "g-via-su", "g-fila", "g-giu-tutti");
      if (fase === 4) c.add("g-fila"); else if (fase === 5) c.add("g-giu-tutti"); else if (fase - 1 > i) c.add("g-via-su"); else if (fase - 1 === i && passo === "pronto") c.add("g-in");
      g.foglio.tabIndex = fase === 4 ? 0 : -1;
    });
  }
  // Il lavoro di una scena: parte quando ti fermi (o dopo un secondo e mezzo), poi va da solo coi suoi tempi
  const quanto = (ora) => (passo === "pronto" ? 1 : passo === "lavora" ? limita((ora - inizio - 200) / 2600) : 0);
  function avanza(ora) {
    const g = G[fase - 1]; if (!g) return;
    const fermo = ora - fermoDa > 240, da = ora - entrato;
    if (passo === "chiede" && da > 420 && (fermo || da > 1500)) { inizio = ora; fermato = fermo; metti("lavora"); }
    if (passo !== "lavora") return;
    if (ora - fermoDa < 60) fermato = false;
    const t = ora - inizio;
    g.righe.forEach((r, k) => {
      const suo = g.notte ? [300, 1480, 2700][k] : 500 + k * 600;
      if (t > suo && !r.classList.contains("g-si")) { g.righe[k - 1]?.classList.remove("g-adesso"); r.classList.add("g-si", "g-adesso"); }
    });
    g.pezzi.forEach((x, k) => { if (t > 500 + k * 280) x.classList.add("g-si"); });
    if (t > 2950) {
      completa(g, true); g.fatto = true; if (g === G[0] && fermato) g.dida.textContent = "Tu ti fermi. Jack no.";
      metti("pronto"); g.foglio.classList.add("g-in"); onda(larga ? (bocca[0] + bocca[1]) / 2 : W / 2);
    }
  }
  // L'ora mostrata: fra un momento e l'altro segue lo scorrimento, dentro un momento sta ferma (di notte corre mentre Jack controlla)
  function meta(ora) {
    for (let j = 3; j >= 0; j--) {
      const da = T[j + 1] - (j ? .05 : .07), a = T[j + 1] + .03; if (p <= da) continue;
      const parte = j ? G[j - 1].fine : N, arriva = j < 3 ? G[j].t : N + 1440, k = dolce((p - da) / (a - da));
      return k < 1 || j === 3 ? parte + (arriva - parte) * k : arriva + (G[j].fine - arriva) * (G[j].fatto ? 1 : fase === j + 1 ? quanto(ora) : 0);
    }
    return N;
  }
  function leggi() {
    p = limita((scrollY - cima) / corsa);
    const s = p < T[1] ? 0 : p < T[2] ? 1 : p < T[3] ? 2 : p < T[4] ? 3 : p < T[5] ? 4 : 5; if (s !== fase) cambia(s);
    // Lo slogan gigante si rimpicciolisce e va dove nasce la prima frase
    if (p > T[1] + .02 && pUltimo > T[1] + .02) return; pUltimo = p;
    const u = dolce(p / T[1] / .9), o = 1 - limita(p / T[1] / .55); for (const e of [sotto, cenno]) { e.style.opacity = o.toFixed(3); e.style.visibility = o ? "" : "hidden"; }
    for (const c of casa) c.b.style.transform = u ? `translate3d(${(c.dx * u).toFixed(2)}px,${(c.dy * u).toFixed(2)}px,0) scale(${(1 - (1 - c.k) * u).toFixed(4)})` : "";
    orologio.style.transform = salitaOra && u ? `translate3d(0,${(salitaOra * u).toFixed(1)}px,0)` : "";
  }
  let pUltimo = 0;

  // ── I puntini: fermi sulla linea, corrono verso la finestra quando Jack lavora, di notte diventano la sua sfera, alla fine le colonne vere ──
  const onde = []; const onda = (x) => { onde.push({ x, t: performance.now() }); sveglia(); };
  const mouse = { x: 0, meta: 0, f: 0, su: 0 };
  let bx = 0, by = 0, ba = 0, salta = false, giroSfera = 2.6;
  function bersaglio(i, ora) {
    const g = G[fase - 1]; salta = !larga;
    if (g && g.notte && passo !== "chiede") {
      const lavora = passo === "lavora", a = lavora ? (giroSfera = (ora - inizio) / 1000 * .9) : giroSfera, s = sfera[i], c = Math.cos(a), d = Math.sin(a), x = s[0] * c + s[2] * d, z = s[2] * c - s[0] * d, k = 1.55 / (1.7 - z * .45), v = lavora ? 1 + .05 * Math.sin(ora / 260 + i) : 1;
      bx = sferaX + x * sferaR * k * v; by = sferaY + s[1] * sferaR * k * v; ba = (.28 + .36 * (z + 1)) * (lavora ? 1 : .8); salta = salta || px[i] < W / 2; return;
    }
    if (fase === 5) {
      const [k, j] = punti[i], suo = mio && giorni[k].iso >= mio; bx = c0 + (k + .5) * cl; by = hz - 13 - j * passoP; ba = k === scelto ? 1 : suo ? .8 : mio ? .3 : .42; return;
    }
    bx = riga(i); by = hz; ba = .5;
    if (larga && g && !g.notte && passo === "lavora") {
      // Verso la finestra di Jack, 140 px al secondo; arrivati li' spariscono e ripartono dal bordo
      const sin = bx < (bocca[0] + bocca[1]) / 2, da = sin ? W * .04 : W * .96, a = sin ? bocca[0] + 60 : bocca[1] - 60, lungo = Math.abs(a - da), fatta = (Math.abs(bx - da) + (ora - inizio) * .14) % lungo;
      bx = da + (sin ? 1 : -1) * fatta; ba = .9 * Math.min(1, fatta / 60, (lungo - fatta) / 60);
    }
  }
  function posa() { for (let i = 0; i < n; i++) { bersaglio(i, 0); px[i] = bx; py[i] = by; al[i] = ba; } }
  const secchi = [[], [], []], ambra = [];
  function dipingi(ora) {
    cx.setTransform(dpr, 0, 0, dpr, 0, (banda - hz) * dpr); cx.clearRect(0, hz - banda, W, 600);
    secchi.forEach((v) => { v.length = 0; }); ambra.length = 0;
    for (let i = 0; i < n; i++) if (al[i] > .06) (pago && fase === 5 && giorni[punti[i][0]].iso >= pago ? ambra : secchi[al[i] > .75 ? 2 : al[i] > .45 ? 1 : 0]).push(i);
    const alza = (x) => { let y = mouse.f > .01 ? 24 * mouse.f * Math.exp(-(((x - mouse.x) / 58) ** 2)) : 0; for (const o of onde) { const da = ora - o.t; y += 15 * Math.exp(-(((Math.abs(x - o.x) - da * .85) / 44) ** 2)) * limita(1 - da / 1500); } return y; };
    const mosse = mouse.f > .01 || onde.length;
    [...secchi, ambra].forEach((v, b) => {
      if (!v.length) return;
      cx.globalAlpha = [.32, .56, 1, 1][b]; cx.fillStyle = b === 3 ? "#e39a6b" : "#ececec"; cx.beginPath();
      for (const i of v) { const y = mosse && Math.abs(py[i] - hz) < 1 ? py[i] - alza(px[i]) : py[i]; cx.moveTo(px[i] + raggio, y); cx.arc(px[i], y, raggio, 0, 6.2832); }
      cx.fill();
    });
  }

  function giro(ora) {
    gira = 0; const dt = Math.min(50, Math.max(0, ora - ultimo)) / 1000; ultimo = ora; let vivo = false;
    try {
      leggi(); avanza(ora);
      if (aperto < 1) {  // l'apertura: il sole parte dall'alba e arriva alla tua ora
        apre = apre || ora; aperto = p > .02 ? 1 : limita((ora - apre - 260) / 1250); const e = 1 - (1 - aperto) ** 4; tempo = ore(6) + ((N < ore(6) ? N + 1440 : N) - ore(6)) * e; vivo = true;
        if (aperto === 1) { tempo = N; scena.classList.add("g-aperta"); }
      } else { const d = meta(ora) - tempo; tempo += Math.abs(d) < .4 ? d : d * (1 - Math.exp(-dt * 11)); if (Math.abs(d) > .4) vivo = true; }
      { const d = (fase === 5 ? 1 : 0) - arrivoSole; arrivoSole += Math.abs(d) < .002 ? d : d * (1 - Math.exp(-dt * 5)); if (d) vivo = true; }
      const xs = cielo(tempo); if (sfuma) vivo = true; if (aperto === 1 && !salutato) { salutato = true; if (p < .02) onda(xs); }
      // I puntini
      const atto = G[fase - 1], r = fase === 5 ? grosso : atto && atto.notte && passo !== "chiede" ? (larga ? 2.6 : 2) : atto && passo === "lavora" ? 1.6 : 1.2, mossa = Math.abs(r - raggio) > .02; let mossi = mossa || onde.length > 0;
      raggio = mossa ? raggio + (r - raggio) * (1 - Math.exp(-dt * 7)) : r;
      { const m = mouse.su - mouse.f; mouse.f += Math.abs(m) < .01 ? m : m * (1 - Math.exp(-dt * 8)); const x = mouse.meta - mouse.x; mouse.x += Math.abs(x) < .3 ? x : x * (1 - Math.exp(-dt * 12)); if (mouse.f > .01 && (Math.abs(m) >= .01 || Math.abs(x) >= .3) || m) mossi = true; }
      for (let i = 0; i < n; i++) {
        bersaglio(i, ora); const k = 1 - Math.exp(-dt * lena[i]), lontano = Math.abs(bx - px[i]) + Math.abs(by - py[i]);
        if (lontano > 60 && (salta || (passo === "lavora" && fase !== 5 && by === hz))) { al[i] -= al[i] * (1 - Math.exp(-dt * 14)); if (al[i] < .05) { px[i] = bx; py[i] = by; al[i] = 0; } mossi = true; continue; }
        px[i] += (bx - px[i]) * k; py[i] += (by - py[i]) * k; const da = ba - al[i]; al[i] += da * k; if (lontano > .4 || Math.abs(da) > .02) mossi = true;
      }
      while (onde.length && ora - onde[0].t > 1500) onde.shift();
      if (mossi || daDipingere) { dipingi(ora); daDipingere = mossi; vivo = true; }
      if (G[fase - 1] && passo !== "pronto") vivo = true;
    } catch (e) { radice.classList.remove("viva"); console.error(e); return; }
    if (vivo) sveglia();
  }
  let salutato = false, daDipingere = true;
  function sveglia() { if (gira || !viva || !vista || document.hidden) return; if (performance.now() - ultimo > 60) ultimo = performance.now(); gira = requestAnimationFrame(giro); }

  // ── Versione ferma: la stessa pagina, senza movimento ──
  function ferma() {
    cancelAnimationFrame(gira); gira = 0; fase = 0; metti("pronto"); tempo = N; aperto = 1; arrivoSole = 0;
    for (const e of [sotto, cenno]) e.style.opacity = e.style.visibility = ""; orologio.style.transform = ""; casa.forEach((c) => { c.b.style.transform = ""; });
    sera.inert = storia.inert = false; dici("Adesso"); cielo(N); posa(); dipingi(0); fase = -1;
  }
  function rimisura() { misura(); if (viva) { daDipingere = true; pUltimo = 0; if (!n || px[0] === 0) posa(); sveglia(); } else ferma(); }
  const cambiaModo = () => { radice.classList.toggle("viva", poco.matches && !calmo.matches); rimisura(); };

  try {
    rimisura(); if (viva) { leggi(); cielo(p > .02 ? N : ore(6)); }
    orologio.classList.add("g-pieno"); scena.classList.add("g-pronta");
    scegli(giorni.reduce((m, g, k) => (g.titoli.length > 2 ? k : m), giorni.length - 1));
  } catch (e) { radice.classList.remove("viva"); console.error(e); return; }

  addEventListener("scroll", () => { fermoDa = performance.now(); if (!scena.classList.contains("g-mosso")) scena.classList.add("g-mosso", "g-aperta"); sveglia(); }, { passive: true });
  new IntersectionObserver((v) => { vista = v[0].isIntersecting; sveglia(); }).observe(S);
  for (const m of [poco, calmo]) m.addEventListener?.("change", cambiaModo);
  // Col mouse la linea risponde: i puntini si alzano dove passi
  if (matchMedia("(hover: hover) and (pointer: fine)").matches) {
    scena.addEventListener("pointermove", (e) => {
      if (!viva || fase === 5) { mouse.su = 0; return; }
      const y = e.clientY - scena.getBoundingClientRect().top; mouse.su = limita(1 - Math.abs(y - hz) / 130); if (mouse.f < .02) mouse.x = e.clientX; mouse.meta = e.clientX; if (mouse.su || mouse.f) sveglia();
    }, { passive: true });
    scena.addEventListener("pointerleave", () => { mouse.su = 0; sveglia(); });
  }
  // Se cambi scheda o blocchi il telefono, Jack non si ferma: quando torni il lavoro è finito
  let viaDa = 0;
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { viaDa = performance.now(); return; }
    const g = G[fase - 1]; if (viva && g && passo !== "pronto" && performance.now() - viaDa > 2500) { inizio = performance.now() - 2200; fermoDa = 0; fermato = false; g.dida.textContent = "Eri via. Jack no."; metti("lavora"); }
    sveglia();
  });
  let dopo = 0, primo = true; const occhio = new ResizeObserver(() => { if (primo) { primo = false; return; } clearTimeout(dopo); dopo = setTimeout(rimisura, 90); });
  [scena, ...qq(".g-frase, .g-slogan b")].forEach((x) => occhio.observe(x));
  if (document.fonts && document.fonts.status !== "loaded") document.fonts.ready.then(rimisura);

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
