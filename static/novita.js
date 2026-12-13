/* Riquadro «Novità»: compare una volta, la prima volta che si apre Jack dopo un aggiornamento.
   A OGNI MODIFICA CHE SI VEDE: cambia `id` e riscrivi `voci` (frasi brevi, parole semplici). */
(() => {
  const NOVITA = {
    id: "2026-12-13-b",
    voci: [
      ["Animazioni più morbide", "Menu e riquadri si aprono e si chiudono in dissolvenza."],
      ["Tasto Indietro", "Chiude il riquadro aperto. Sull'app Android serve reinstallarla."],
      ["Niente più errori dopo un invio fallito", "Puoi sempre modificare o rimandare il messaggio."],
      ["Risposte anche ad app chiusa", "Jack finisce e le ritrovi quando riapri."],
      ["Programmazione più attenta", "Si ricontrolla e ti dice subito cosa non va."],
    ],
  };
  const CHIAVE = "jack_novita_vista";
  let visto = null;
  try { visto = localStorage.getItem(CHIAVE); } catch {}
  if (visto === NOVITA.id) return;

  function mostra() {
    // Prima vengono le richieste obbligatorie (password, email, PIN): si aspetta.
    if (document.querySelector(".overlay-conferma:not([hidden])")) return setTimeout(mostra, 1500);
    const velo = document.createElement("div");
    velo.id = "novita";
    velo.className = "novita";
    velo.innerHTML = `
      <div class="novita-scheda" role="dialog" aria-modal="true" aria-labelledby="novita-titolo">
        <button type="button" class="novita-x" aria-label="Chiudi">✕</button>
        <div class="novita-stella" aria-hidden="true">✦</div>
        <h2 id="novita-titolo">Novità</h2>
        <ul></ul>
        <button type="button" class="novita-ok">OK</button>
      </div>`;
    const elenco = velo.querySelector("ul");
    NOVITA.voci.forEach(([titolo, testo], i) => {
      const li = document.createElement("li");
      li.style.setProperty("--n", i);
      const b = document.createElement("strong");
      b.textContent = titolo;
      const s = document.createElement("span");
      s.textContent = testo;
      li.append(b, s);
      elenco.appendChild(li);
    });
    const esc = (e) => { if (e.key === "Escape") chiudi(); };
    function chiudi() {
      if (!velo.id) return;
      velo.removeAttribute("id"); // gia' chiuso: resta solo l'uscita animata
      velo.classList.add("esce");
      document.removeEventListener("keydown", esc);
      try { localStorage.setItem(CHIAVE, NOVITA.id); } catch {}
      setTimeout(() => velo.remove(), 220);
    }
    velo.chiudi = chiudi; // per il tasto Indietro
    velo.querySelector(".novita-x").addEventListener("click", chiudi);
    velo.querySelector(".novita-ok").addEventListener("click", chiudi);
    velo.addEventListener("click", (e) => { if (e.target === velo) chiudi(); });
    document.addEventListener("keydown", esc);
    document.body.appendChild(velo);
    velo.querySelector(".novita-ok").focus({ preventScroll: true });
  }
  setTimeout(mostra, 700);
})();
