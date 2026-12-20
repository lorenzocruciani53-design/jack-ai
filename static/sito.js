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

  // Le voci (le stesse di Jack, con i loro colori): toccandone una, i puntini prendono i suoi colori
  if ($("nomi")) {
    const VOCI = [["Sofia", "Dolce e tranquilla", "#f4b6c8", "#b7a6f0"], ["Giulia", "Calda e accogliente", "#ffb37a", "#f2708a"], ["Marta", "Allegra e vivace", "#ffe07a", "#ff9f5a"], ["Elena", "Decisa e diretta", "#9ad0ff", "#5a6cf0"],
      ["Luca", "Amichevole, alla mano", "#8fe3b0", "#3fb6a8"], ["Marco", "Chiaro e preciso", "#b8f0ff", "#4aa8e8"], ["Pietro", "Profondo e pacato", "#8a7cf0", "#3a2f8f"], ["Nico", "Energico e brillante", "#ff8a5c", "#e8458b"]];
    const nuvola = nuvole.get($("puntini-voce"));
    const nomi = VOCI.map(([n, d, a, b], i) => {
      const t = document.createElement("button"); t.type = "button"; t.textContent = n; t.style.setProperty("--c", a); if (!i) t.classList.add("scelta");
      t.onclick = () => { nomi.forEach((x) => x.classList.remove("scelta")); t.classList.add("scelta"); $("nome-voce").textContent = n; $("tipo-voce").textContent = d; nuvola?.colori([a, b]); };
      $("nomi").appendChild(t); return t;
    });
  }

  // Il primo lavoro: lo si tiene da parte per ritrovarlo dopo la registrazione
  $("primo")?.addEventListener("submit", () => { try { sessionStorage.setItem("jack_primo_lavoro", $("primo-testo").value.trim().slice(0, 500)); } catch {} });
})();
