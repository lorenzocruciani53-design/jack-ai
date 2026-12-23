// La sigla si vede quando apri Jack, non passando da una pagina all'altra: l'icona e il nome sullo sfondo dell'app. Se ne
// va appena la chat sotto e' pronta (jackPronto, lo dice chat-avvio.js), dopo almeno mezzo secondo: piu' corta sarebbe un
// lampo. Prima durava sempre un secondo e mezzo, anche con la chat gia' pronta. Un tocco la salta.
// «#aperta»: arriva dalla finestra del programma, che il logo ce l'ha gia' a schermo, qui (desktop/sigla.py): non rientra.
(() => {
  const segue = location.hash === "#aperta";
  if (segue) history.replaceState(history.state, "", location.pathname + location.search);
  const velo = document.getElementById("apertura");
  if (!velo) return;
  let vista = false;
  try { vista = sessionStorage.getItem("jack_apertura") === "1"; sessionStorage.setItem("jack_apertura", "1"); } catch { /* modalita' privata */ }
  if (vista) { velo.remove(); return; }
  velo.classList.toggle("segue", segue);
  const inizio = performance.now();
  let andata = false;
  const via = () => {
    if (andata) return;
    andata = true;
    velo.classList.add("via");
    setTimeout(() => velo.remove(), 300);
  };
  velo.addEventListener("click", via);
  window.jackPronto = () => setTimeout(via, Math.max(0, 480 - (performance.now() - inizio)));
  setTimeout(via, 2600); // il server ci mette: sotto c'e' la sagoma della chat, non il vuoto
})();
