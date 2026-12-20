// Il sito di Jack: parti comuni a tutte le pagine (sezioni che entrano, animazioni solo quando si vedono,
// testata con la riga sotto, sottomenu che segue la lettura, voci, primo lavoro).
(() => {
  const $ = (id) => document.getElementById(id);

  const os = new IntersectionObserver((v) => v.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("vista-ok"); os.unobserve(e.target); } }), { threshold: 0.12 });
  document.querySelectorAll(".entra").forEach((e) => os.observe(e));
  const ov = new IntersectionObserver((v) => v.forEach((e) => e.target.classList.toggle("in-vista", e.isIntersecting)), { threshold: 0.2 });
  document.querySelectorAll(".vivo").forEach((e) => ov.observe(e));
  addEventListener("scroll", () => $("testa").classList.toggle("giu", scrollY > 10), { passive: true });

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

  // Le voci (le stesse di Jack)
  if ($("nomi")) {
    const VOCI = [["Sofia", "f"], ["Giulia", "f"], ["Marta", "f"], ["Elena", "f"], ["Luca", "m"], ["Marco", "m"], ["Pietro", "m"], ["Nico", "m"]];
    const nomi = VOCI.map(([n, g], i) => {
      const b = document.createElement("button"); b.textContent = n; if (!i) b.classList.add("scelta");
      b.onclick = () => { nomi.forEach((x) => x.classList.remove("scelta")); b.classList.add("scelta"); $("nome-voce").textContent = n; $("tipo-voce").textContent = g === "f" ? "voce femminile" : "voce maschile"; };
      $("nomi").appendChild(b); return b;
    });
  }

  // Il primo lavoro: lo si tiene da parte per ritrovarlo dopo la registrazione
  $("primo")?.addEventListener("submit", () => { try { sessionStorage.setItem("jack_primo_lavoro", $("primo-testo").value.trim().slice(0, 500)); } catch {} });
})();
