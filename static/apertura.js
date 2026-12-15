// La sigla si vede quando apri Jack, non passando da una pagina all'altra. Un tocco la salta.
// Il cielo cambia con l'ora (alba, giorno, tramonto, sera, notte); il logo arriva con un'onda
// di luce e una pioggia di scintille, un elettrone gli gira intorno, il nome si scrive e brilla,
// poi la sigla si apre a cerchio sull'app.
(() => {
  const velo = document.getElementById("apertura");
  if (!velo) return;
  let vista = false;
  try { vista = sessionStorage.getItem("jack_apertura") === "1"; sessionStorage.setItem("jack_apertura", "1"); } catch { /* modalita' privata */ }
  if (vista) { velo.remove(); return; }
  const ora = new Date().getHours();
  velo.dataset.ora = ora >= 5 && ora < 8 ? "alba" : ora < 17 && ora >= 8 ? "giorno" : ora >= 17 && ora < 20 ? "tramonto" : ora >= 20 && ora < 23 ? "sera" : "notte";
  const saluto = document.getElementById("apertura-saluto");
  if (saluto) saluto.textContent = ora >= 5 && ora < 13 ? "Buongiorno" : ora >= 13 && ora < 18 ? "Buon pomeriggio" : ora >= 18 && ora < 23 ? "Buonasera" : "Buonanotte";
  const scintille = velo.querySelector(".apertura-scintille");
  if (scintille) {
    for (let i = 0; i < 26; i++) {
      const s = document.createElement("i");
      s.style.setProperty("--a", `${(i / 26) * 360 + Math.random() * 10}deg`);
      s.style.setProperty("--d", `${110 + Math.random() * 90}px`);
      s.style.setProperty("--r", `${(Math.random() * 0.25).toFixed(2)}s`);
      scintille.append(s);
    }
  }
  const via = () => velo.remove();
  velo.addEventListener("click", () => velo.classList.add("salta"));
  velo.addEventListener("animationend", (e) => { if (e.target === velo && (e.animationName === "apertura-iride" || e.animationName === "apertura-salta")) via(); });
  setTimeout(via, 4600); // se le animazioni sono ferme
})();
