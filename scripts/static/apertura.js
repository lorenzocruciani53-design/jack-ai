// La sigla si vede quando apri Jack, non passando da una pagina all'altra: sfondo nero, l'icona
// e il nome, poi sparisce in dissolvenza (in tutto un secondo e mezzo). Un tocco la salta.
(() => {
  const velo = document.getElementById("apertura");
  if (!velo) return;
  let vista = false;
  try { vista = sessionStorage.getItem("jack_apertura") === "1"; sessionStorage.setItem("jack_apertura", "1"); } catch { /* modalita' privata */ }
  if (vista) { velo.remove(); return; }
  const via = () => velo.remove();
  velo.addEventListener("click", () => velo.classList.add("salta"));
  velo.addEventListener("animationend", (e) => { if (e.target === velo && e.animationName === "apertura-via") via(); });
  setTimeout(via, 2500); // se le animazioni sono ferme
})();
