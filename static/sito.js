// Il sito di Jack: parti comuni a tutte le pagine (sezioni che entrano, animazioni solo quando si vedono,
// testata con la riga sotto, sottomenu che segue la lettura, voci, primo lavoro).
(() => {
  const $ = (id) => document.getElementById(id);

  const os = new IntersectionObserver((v) => v.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("vista-ok"); os.unobserve(e.target); } }), { threshold: 0.12 });
  document.querySelectorAll(".entra").forEach((e) => os.observe(e));
  const ov = new IntersectionObserver((v) => v.forEach((e) => e.target.classList.toggle("in-vista", e.isIntersecting)), { threshold: 0.2 });
  document.querySelectorAll(".vivo").forEach((e) => ov.observe(e));
  addEventListener("scroll", () => $("testa").classList.toggle("giu", scrollY > 10), { passive: true });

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
  if (window.PuntiniVoce) document.querySelectorAll("canvas.puntini").forEach((c) => nuvole.set(c, window.PuntiniVoce(c, { colori: c.dataset.colori.split(","), stato: c.dataset.stato })));

  // Le voci vere di Jack: lo stesso audio con cui si presentano nell'app («Ciao, sono…»), da static/voci.
  // Mentre parla, i puntini seguono il volume vero dell'audio.
  const VOCI = [["gemini-Achernar", "Sofia", "Dolce e tranquilla", "#f4b6c8", "#b7a6f0"], ["gemini-Sulafat", "Giulia", "Calda e accogliente", "#ffb37a", "#f2708a"],
    ["gemini-Laomedeia", "Marta", "Allegra e vivace", "#ffe07a", "#ff9f5a"], ["gemini-Kore", "Elena", "Decisa e diretta", "#9ad0ff", "#5a6cf0"],
    ["gemini-Achird", "Luca", "Amichevole, alla mano", "#8fe3b0", "#3fb6a8"], ["gemini-Charon", "Marco", "Chiaro e preciso", "#b8f0ff", "#4aa8e8"],
    ["gemini-Algenib", "Pietro", "Profondo e pacato", "#8a7cf0", "#3a2f8f"], ["gemini-Puck", "Nico", "Energico e brillante", "#ff8a5c", "#e8458b"]];
  // Cosa dice ogni voce (trascritto dai file audio)
  const FRASI = {"gemini-Achernar": "Ciao, sono Sofia. Mi piace parlare con calma, senza fretta. Dimmi pure, ti ascolto.", "gemini-Sulafat": "Ciao, sono Giulia. Raccontami com'è andata la giornata. Io sono qui.", "gemini-Laomedeia": "Eccomi, sono Marta. Hai qualcosa da fare oggi? Dai, la facciamo insieme!", "gemini-Kore": "Ciao, sono Elena. Vado dritta al punto. Dimmi cosa ti serve e lo sistemiamo.", "gemini-Achird": "Ehi, ciao, sono Luca. Facciamo due chiacchiere? Dimmi tutto.", "gemini-Charon": "Ciao, sono Marco. Ti spiego le cose in modo semplice e chiaro, un passo alla volta.", "gemini-Algenib": "Ciao, sono Pietro. Prenditi un momento. Quando vuoi, parliamo.", "gemini-Puck": "Ciao, sono Nico. Pronto a partire? Chiedimi qualsiasi cosa."};
  let audio = null, analisi = null, campioni = null, misura = 0, chiParla = null, fine = null;
  function ferma() {
    if (!audio) return;
    audio.pause(); cancelAnimationFrame(misura);
    chiParla?.stato("presenta"); chiParla = null; fine?.(); fine = null;
  }
  function suona(id, nome, nuvola, quandoFinisce) {
    ferma();
    if (!audio) {
      audio = new Audio(); audio.preload = "auto"; audio.setAttribute("playsinline", "");
      // Su iPhone e iPad l'audio passato per Web Audio tace col tasto silenzioso: lì i puntini respirano da soli
      const ios = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
      if (!ios) try { // il volume vero, per i puntini (se il browser non lo permette, respirano da soli)
        const C = window.AudioContext || window.webkitAudioContext, ac = new C();
        const sorgente = ac.createMediaElementSource(audio); analisi = ac.createAnalyser(); analisi.fftSize = 512;
        sorgente.connect(analisi); analisi.connect(ac.destination); campioni = new Uint8Array(analisi.fftSize);
        suona.ac = ac;
      } catch { analisi = null; }
    }
    if (suona.ac && suona.ac.state === "suspended") suona.ac.resume(); // dentro il tocco, se no Safari resta muto
    chiParla = nuvola; fine = quandoFinisce;
    audio.src = `/static/voci/${id}.mp3?v=3`;
    audio.onended = audio.onerror = () => { const f = fine; fine = null; ferma(); f?.(); };
    nuvola?.stato("parla");
    audio.play().catch(() => { const f = fine; fine = null; ferma(); f?.(); });
    const segui = () => {
      if (analisi && chiParla) {
        analisi.getByteTimeDomainData(campioni);
        let somma = 0; for (const v of campioni) somma += ((v - 128) / 128) ** 2;
        chiParla.livello(Math.min(1, Math.sqrt(somma / campioni.length) * 4.5));
      }
      if (chiParla) misura = requestAnimationFrame(segui);
    };
    segui();
  }

  if ($("nomi")) {
    const nuvola = nuvole.get($("puntini-voce")), detto = $("detto"), tasto = $("ascolta-voce");
    let scelta = 0;
    const mostra = (i, si) => { detto.textContent = si ? `«${FRASI[VOCI[i][0]]}»` : ""; detto.classList.toggle("si", si); };
    const nomi = VOCI.map(([id, n, d, a, b], i) => {
      const t = document.createElement("button"); t.type = "button"; t.textContent = n; t.style.setProperty("--c", a); if (!i) t.classList.add("scelta");
      t.setAttribute("aria-label", `Ascolta ${n}, ${d.toLowerCase()}`);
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

  // Il primo lavoro: lo si tiene da parte per ritrovarlo dopo la registrazione
  $("primo")?.addEventListener("submit", () => { try { sessionStorage.setItem("jack_primo_lavoro", $("primo-testo").value.trim().slice(0, 500)); } catch {} });
})();
