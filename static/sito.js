// Il sito di Jack: parti comuni a tutte le pagine (sezioni che entrano, animazioni solo quando si vedono,
// testata con la riga sotto, sottomenu che segue la lettura, voci, primo lavoro).
(() => {
  const $ = (id) => document.getElementById(id);

  const os = new IntersectionObserver((v) => v.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("vista-ok"); os.unobserve(e.target); } }), { rootMargin: "0px 0px 12% 0px" });
  document.querySelectorAll(".entra").forEach((e) => os.observe(e));
  const ov = new IntersectionObserver((v) => v.forEach((e) => e.target.classList.toggle("in-vista", e.isIntersecting)), { threshold: 0.2 });
  document.querySelectorAll(".vivo").forEach((e) => ov.observe(e));
  // Gli schermi disegnati si fermano da soli quando non si vedono (content-visibility in sito.css); dove il browser non lo sa fare, ci pensa questo
  if (!window.CSS?.supports?.("content-visibility", "auto")) {
    const lontane = new IntersectionObserver((v) => v.forEach((e) => e.target.classList.toggle("fuori", !e.isIntersecting)), { rootMargin: "120px" });
    document.querySelectorAll(".riga-f, .banco").forEach((e) => lontane.observe(e));
  } else {
    // La prima volta impaginarli e' un lavoro lungo: farlo mentre ci arrivi col dito darebbe uno scatto. Si preparano prima, uno alla
    // volta, quando il browser non ha altro da fare (mentre scorri ha meno di un fotogramma libero: allora si aspetta)
    const scene = [...document.querySelectorAll(".scena-disp .tel-vetro, .mem-demo .tel-vetro, .banco .tel-vetro, .pw, .jc-vano")], calma = window.requestIdleCallback || ((f) => setTimeout(f, 200));
    const prepara = (d) => { if (!d || d.timeRemaining() > 17) scene.shift().querySelector("*")?.getBoundingClientRect(); if (scene.length) setTimeout(() => calma(prepara), 100); };
    if (scene.length) addEventListener("load", () => calma(prepara), { once: true });
  }
  // La testata prende il suo sfondo appena scorri: lo dice una sentinella in cima, cosi' mentre scorri non gira nessun calcolo
  // (prima a ogni passo si chiedeva «dove sono?», e un telefono lento rifaceva i conti di tutta la pagina)
  const cima = document.createElement("i");
  cima.style.cssText = "position:absolute;top:0;left:0;width:1px;height:11px;pointer-events:none";
  document.body.prepend(cima);
  new IntersectionObserver((v) => $("testa").classList.toggle("giu", !v[v.length - 1].isIntersecting)).observe(cima);

  // Menu «Per chi»: si apre col passaggio del mouse (CSS) e, sui touch, col tocco
  document.querySelectorAll(".menu-per").forEach((m) => {
    const b = m.querySelector("button");
    b.onclick = (e) => { e.stopPropagation(); const si = !m.classList.contains("aperto"); m.classList.toggle("aperto", si); b.setAttribute("aria-expanded", String(si)); };
    document.addEventListener("click", (e) => { if (!m.contains(e.target)) { m.classList.remove("aperto"); b.setAttribute("aria-expanded", "false"); } });
    addEventListener("keydown", (e) => { if (e.key === "Escape") { m.classList.remove("aperto"); b.setAttribute("aria-expanded", "false"); } });
  });

  // La lingua del sito (static/lingua.js traduce la pagina, come nell'app): la scelta vale anche per l'app.
  const sceltaLingua = $("lingua-sito");
  if (sceltaLingua && window.LINGUE_APP && window.cambiaLinguaApp) {
    for (const [codice, nome] of Object.entries(window.LINGUE_APP)) sceltaLingua.add(new Option(nome, codice, false, codice === window.LINGUA_APP));
    sceltaLingua.onchange = () => window.cambiaLinguaApp(sceltaLingua.value);
    sceltaLingua.parentElement.hidden = false;
  }

  // Menu a tendina sul telefono
  const apri = $("apri-menu"), tendina = $("tendina");
  if (apri && tendina) {
    const chiudi = () => { tendina.hidden = true; apri.setAttribute("aria-expanded", "false"); };
    apri.onclick = (e) => { e.stopPropagation(); tendina.hidden = !tendina.hidden; apri.setAttribute("aria-expanded", String(!tendina.hidden)); };
    document.addEventListener("click", (e) => { if (!tendina.hidden && !tendina.contains(e.target)) chiudi(); });
    addEventListener("keydown", (e) => { if (e.key === "Escape") chiudi(); });
    tendina.querySelectorAll("a").forEach((a) => a.addEventListener("click", chiudi));
  }

  // Sottomenu: illumina la sezione che si sta leggendo
  const voci = [...document.querySelectorAll(".sottomenu a")];
  if (voci.length) {
    const sezioni = voci.map((a) => document.querySelector(a.getAttribute("href")));
    const segui = new IntersectionObserver((v) => v.forEach((e) => {
      if (!e.isIntersecting) return;
      voci.forEach((a, i) => a.classList.toggle("attiva", sezioni[i] === e.target));
      voci[sezioni.indexOf(e.target)]?.scrollIntoView({ block: "nearest", inline: "center" });
    }), { rootMargin: "-45% 0px -50% 0px" });
    sezioni.forEach((s) => s && segui.observe(s));
  }

  // I puntini della voce (static/puntini-voce.js), gli stessi della conversazione a voce di Jack
  const nuvole = new Map();
  window.__nuvole = nuvole; // anche le scene della pagina Funzioni (sito-dispositivi.js) ci parlano
  if (window.PuntiniVoce) document.querySelectorAll("canvas.puntini").forEach((c) => nuvole.set(c, window.PuntiniVoce(c, { colori: c.dataset.colori.split(","), stato: c.dataset.stato })));

  // Le voci vere di Jack: lo stesso audio con cui si presentano nell'app («Ciao, sono…»), da static/voci.
  // Mentre parla, i puntini seguono il volume vero dell'audio.
  const VOCI = [["gemini-Achernar", "Sofia", "Dolce e tranquilla", "#f4b6c8", "#b7a6f0"], ["gemini-Sulafat", "Giulia", "Calda e accogliente", "#ffb37a", "#f2708a"],
    ["gemini-Laomedeia", "Marta", "Allegra e vivace", "#ffe07a", "#ff9f5a"], ["gemini-Kore", "Elena", "Decisa e diretta", "#9ad0ff", "#5a6cf0"],
    ["gemini-Achird", "Luca", "Amichevole, alla mano", "#8fe3b0", "#3fb6a8"], ["gemini-Charon", "Marco", "Chiaro e preciso", "#b8f0ff", "#4aa8e8"],
    ["gemini-Algenib", "Pietro", "Profondo e pacato", "#8a7cf0", "#3a2f8f"], ["gemini-Puck", "Nico", "Energico e brillante", "#ff8a5c", "#e8458b"]];
  // Cosa dice ogni voce (trascritto dai file audio)
  const FRASI = {"gemini-Achernar": "Ciao, sono Sofia. Mi piace parlare con calma, senza fretta. Dimmi pure, ti ascolto.", "gemini-Sulafat": "Ciao, sono Giulia. Raccontami com'è andata la giornata. Io sono qui.", "gemini-Laomedeia": "Eccomi, sono Marta. Hai qualcosa da fare oggi? Dai, la facciamo insieme!", "gemini-Kore": "Ciao, sono Elena. Vado dritta al punto. Dimmi cosa ti serve e lo sistemiamo.", "gemini-Achird": "Ehi, ciao, sono Luca. Facciamo due chiacchiere? Dimmi tutto.", "gemini-Charon": "Ciao, sono Marco. Ti spiego le cose in modo semplice e chiaro, un passo alla volta.", "gemini-Algenib": "Ciao, sono Pietro. Prenditi un momento. Quando vuoi, parliamo.", "gemini-Puck": "Ciao, sono Nico. Pronto a partire? Chiedimi qualsiasi cosa."};
  // L'audio suona con un normale lettore (funziona su ogni telefono, anche col tasto silenzioso su iPhone).
  // Sul telefono ogni attesa si sente: le voci (piccole, 35-70 KB) si scaricano UNA volta, appena la sezione
  // si avvicina, e si suonano dalla memoria: niente viaggio fino al server a ogni tocco, niente scatti.
  // Il volume per i puntini si ricava a parte dallo stesso file, quando il telefono è libero.
  let audio = null, misura = 0, chiParla = null, fine = null, turno = 0;
  const pronte = new Map(), inArrivo = new Map(), profili = new Map();
  const indirizzo = (id) => `/static/voci/${id}.mp3?v=3`;
  function prepara(id) {
    if (!inArrivo.has(id)) inArrivo.set(id, fetch(indirizzo(id)).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject())).then((dati) => {
      pronte.set(id, URL.createObjectURL(new Blob([dati], { type: "audio/mpeg" })));
      const C = window.OfflineAudioContext || window.webkitOfflineAudioContext;
      const quando = window.requestIdleCallback || ((f) => setTimeout(f, 300));
      if (C) quando(() => {
        try {
          const ac = new C(1, 22050, 22050), ok = (buf) => {
            const ch = buf.getChannelData(0), passo = Math.floor(buf.sampleRate / 50), out = new Float32Array(Math.ceil(ch.length / passo));
            let max = 0;
            for (let i = 0; i < out.length; i++) { let q = 0; const f = Math.min(ch.length, (i + 1) * passo); for (let j = i * passo; j < f; j++) q += ch[j] * ch[j]; out[i] = Math.sqrt(q / passo); if (out[i] > max) max = out[i]; }
            if (max) for (let i = 0; i < out.length; i++) out[i] = Math.min(1, out[i] / max * 1.1);
            profili.set(id, out);
          };
          const r = ac.decodeAudioData(dati, ok, () => {}); r?.catch?.(() => {});
        } catch {} // senza profilo i puntini «parlano» da soli
      });
    }).catch(() => inArrivo.delete(id)));
    return inArrivo.get(id);
  }
  function ferma() {
    turno++;
    if (!audio) return;
    audio.pause(); clearTimeout(misura);
    chiParla?.stato("presenta"); chiParla = null; const f = fine; fine = null; f?.();
  }
  function suona(id, nome, nuvola, quandoFinisce) {
    ferma();
    const mio = ++turno;
    if (!audio) { audio = new Audio(); audio.preload = "auto"; audio.setAttribute("playsinline", ""); }
    const chiudi = () => { if (mio !== turno) return; ferma(); };
    chiParla = nuvola; fine = quandoFinisce;
    audio.src = pronte.get(id) || indirizzo(id);
    audio.onended = audio.onerror = chiudi;
    nuvola?.stato("parla");
    // play() subito, dentro il tocco. Un «no» arrivato tardi da una voce di prima non deve fermare questa.
    audio.play().catch((e) => { if (mio === turno && e?.name !== "AbortError") chiudi(); });
    prepara(id);
    const segui = () => {
      if (mio !== turno || !chiParla) return;
      const env = profili.get(id);
      if (env && !audio.paused) chiParla.livello(env[Math.min(env.length - 1, Math.floor(audio.currentTime * 50))] || 0);
      misura = setTimeout(segui, 40);
    };
    segui();
  }
  // Le voci si preparano quando la sezione si avvicina (prima quella che si vede, poi le altre, una alla volta)
  const daPreparare = document.querySelector("#nomi, [data-voce]");
  if (daPreparare) {
    let via = false;
    const tutte = () => { if (via) return; via = true; VOCI.reduce((catena, [id]) => catena.then(() => prepara(id)), Promise.resolve()); };
    new IntersectionObserver((v, o) => { if (v.some((e) => e.isIntersecting)) { o.disconnect(); tutte(); } }, { rootMargin: "700px 0px" }).observe(daPreparare);
    addEventListener("load", () => setTimeout(tutte, 4000), { once: true }); // comunque, poco dopo: sono 400 KB in tutto
  }

  if ($("nomi")) {
    const nuvola = nuvole.get($("puntini-voce")), detto = $("detto"), tasto = $("ascolta-voce");
    let scelta = 0;
    const mostra = (i, si) => { detto.textContent = si ? `«${FRASI[VOCI[i][0]]}»` : ""; detto.classList.toggle("si", si); };
    const nomi = VOCI.map(([id, n, d, a, b], i) => {
      const t = document.createElement("button"); t.type = "button"; t.textContent = n; t.style.setProperty("--c", a); if (!i) t.classList.add("scelta");
      const T = window.traduciTesto || String; t.setAttribute("aria-label", `${T(`Ascolta ${n}`)}: ${T(d)}`);
      t.onclick = () => {
        scelta = i;
        ferma(); // prima si chiude la voce di prima, poi parte questa
        nomi.forEach((x) => x.classList.remove("scelta", "suona")); t.classList.add("scelta", "suona");
        $("nome-voce").textContent = n; $("tipo-voce").textContent = d;
        nuvola?.colori([a, b]); mostra(i, true);
        suona(id, n, nuvola, () => { t.classList.remove("suona"); mostra(i, false); });
      };
      $("nomi").appendChild(t); return t;
    });
    const etichetta = (suona) => { tasto.querySelector("span").textContent = suona ? "Ferma" : `Ascolta ${VOCI[scelta][1]}`;
      tasto.querySelector("svg").innerHTML = suona ? '<rect x="6" y="6" width="12" height="12" rx="2"/>' : '<path d="M8 5v14l11-7z"/>'; };
    tasto.onclick = () => (audio && !audio.paused ? ferma() : nomi[scelta].click());
    nuvola && new MutationObserver(() => etichetta(!!document.querySelector("#nomi .suona"))).observe($("nomi"), { subtree: true, attributes: true, attributeFilter: ["class"] });
  }
  // Altrove (la pagina Scarica): un telefono con i puntini che, toccato, si presenta
  document.querySelectorAll("[data-voce]").forEach((el) => {
    const v = VOCI.find((x) => x[0] === el.dataset.voce), nuvola = nuvole.get(el.querySelector("canvas.puntini"));
    el.addEventListener("click", () => suona(v[0], v[1], nuvola, () => nuvola?.stato("parla")));
  });

  // Il primo lavoro: quello che si scrive qui aspetta dentro Jack. Resta solo su questo dispositivo (jack_primo_lavoro:
  // testo e quando), per 7 giorni: la pagina d'accesso lo fa rivedere, l'app lo mette nella casella e lo toglie.
  // Se nessuno la riprende sparisce da sola: la prima pagina del sito aperta dopo la scadenza la butta.
  try {
    const p = JSON.parse(localStorage.getItem("jack_primo_lavoro"));
    if (p && !(Date.now() - p.q < 7 * 86400000)) localStorage.removeItem("jack_primo_lavoro");
  } catch {}
  const primo = $("primo"), casella = $("primo-testo");
  if (primo && casella) {
    const modo = primo.querySelector('input[name="modo"]');
    if (modo && document.documentElement.classList.contains("mio")) modo.value = "accedi"; // ha già l'account
    // data-manda: la frase intera, quando nella casella se ne vede solo un pezzo. Chi riscrive a mano comanda lui.
    document.addEventListener("input", (e) => { if (e.isTrusted && e.target === casella) delete casella.dataset.manda; }, true);
    primo.addEventListener("submit", () => {
      const t = (casella.dataset.manda || casella.value).replace(/\s+/g, " ").trim().slice(0, 200).trim();
      if (!t) return;
      try { localStorage.setItem("jack_primo_lavoro", JSON.stringify({ t: t[0].toLocaleUpperCase() + t.slice(1), q: Date.now() })); } catch {}
    });
    // Le frasi d'esempio della pagina: toccate, finiscono nella casella. Chi legge in un'altra lingua trova la sua.
    const inLingua = (it) => {
      if (window.LINGUA_APP === "it" || !window.traduciTesto) return it;
      const v = window.traduciTesto(`«${it}»`);
      return v === `«${it}»` ? window.traduciTesto(it) : v.replace(/^[«»„“”"‹›「『]+|[«»“”"‹›」』]+$/g, "").trim();
    };
    document.addEventListener("click", (e) => {
      const b = e.target.closest?.("[data-chiedi]");
      if (!b) return;
      casella.value = inLingua(b.dataset.chiedi);
      delete casella.dataset.manda;
      primo.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      // Sul telefono niente tastiera che salta su da sola: la frase è già scritta, basta mandarla
      if (matchMedia("(hover: hover) and (pointer: fine)").matches) casella.focus({ preventScroll: true });
    });
  }
})();

// Piani: «Per te / Per il tuo team» e «Mensile / Annuale»
(() => {
  const schede = document.querySelectorAll(".scelta-piani [data-vista]");
  schede.forEach((b) => b.addEventListener("click", () => {
    const v = b.dataset.vista;
    schede.forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    document.querySelectorAll("[data-vede]").forEach((el) => { el.hidden = el.dataset.vede !== v; });
  }));
  if (location.hash === "#team") document.querySelector('.scelta-piani [data-vista="team"]')?.click();
  document.querySelectorAll("[data-periodo]").forEach((g) => g.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    const p = b.dataset.p;
    document.querySelectorAll("[data-periodo] button").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.p === p)));
    document.querySelectorAll(".prezzo[data-m]").forEach((el) => { el.innerHTML = p === "a" ? el.dataset.a : el.dataset.m; });
  })));
})();
