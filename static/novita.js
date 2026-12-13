/* «Novità»: dopo un aggiornamento Jack fa un piccolo giro guidato. Illumina il punto preciso,
   apre quello che c'e' di nuovo e lo spiega. Compare una volta.
   A OGNI MODIFICA CHE SI VEDE: cambia `id` e riscrivi `passi` (frasi brevi, parole semplici).
   `dove` = cosa illuminare, `apri` = cosa mostrare prima, `chiudi` = come rimetterlo a posto. */
(() => {
  const $ = (s) => document.querySelector(s);
  // Le Impostazioni si aprono per il giro e si richiudono dopo.
  const apriDispositivi = () => { $("#btn-impostazioni")?.click(); setTimeout(() => $('[data-sezione="dispositivi"]')?.click(), 60); };
  const chiudiImpostazioni = () => $('[aria-label="Chiudi le impostazioni"]')?.click();
  const NOVITA = {
    id: "2026-12-13-i",
    passi: [
      { dove: "#btn-jack-code",
        titolo: "Il controllo del PC si vede", testo: "Se sul computer il controllo è spento, il pannello PC di Jack Code ora lo dice e c'è il pulsante Attiva." },
      { dove: "#btn-voce",
        titolo: "Risponde molto prima", testo: "Parla e Jack ti risponde in un paio di secondi. Le voci hanno nomi nuovi: Miele, Brezza, Vulcano..." },
      { dove: "#btn-mic",
        titolo: "Dettatura nella casella", testo: "Le parole e le onde compaiono qui in basso, al posto della casella." },
      { dove: '[data-sezione="dispositivi"]', apri: apriDispositivi, chiudi: chiudiImpostazioni,
        titolo: "I tuoi computer", testo: "Danne il nome e dì a Jack «su PC2» o «su tutti i PC»." },
    ],
  };
  const CHIAVE = "jack_novita_vista";
  let visto = null;
  try { visto = localStorage.getItem(CHIAVE); } catch {}
  if (visto === NOVITA.id) return;

  const visibile = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight;
  };

  let saltata = false;
  window.saltaNovita = () => {
    saltata = true;
    try { localStorage.setItem(CHIAVE, NOVITA.id); } catch {}
    $("#novita")?.chiudi();
  };

  function mostra() {
    if (saltata) return;
    // Prima vengono le richieste obbligatorie (password, email, PIN): si aspetta.
    if ($(".overlay-conferma:not([hidden])")) return setTimeout(mostra, 1500);
    const giro = document.createElement("div");
    giro.id = "novita";
    giro.className = "novita";
    giro.innerHTML = `
      <div class="novita-luce"></div>
      <div class="novita-scheda" role="dialog" aria-modal="true" aria-labelledby="novita-titolo">
        <button type="button" class="novita-x" aria-label="Chiudi">✕</button>
        <div class="novita-etichetta">✦ Novità <span></span></div>
        <h2 id="novita-titolo"></h2>
        <p></p>
        <button type="button" class="novita-ok"></button>
      </div>`;
    // I tocchi sul giro non devono arrivare alla pagina (chiuderebbero il menu che sto mostrando).
    for (const tipo of ["pointerdown", "mousedown", "click"]) giro.addEventListener(tipo, (e) => e.stopPropagation());
    const luce = giro.querySelector(".novita-luce");
    const scheda = giro.querySelector(".novita-scheda");
    const ok = giro.querySelector(".novita-ok");
    let n = -1;
    let timer = null;

    function posiziona() {
      const el = $(NOVITA.passi[n].dove);
      const r = visibile(el) ? el.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2, width: 0, height: 0 };
      const m = r.width ? 6 : 0;
      // Se il punto non e' sullo schermo, niente alone: solo la scheda al centro.
      Object.assign(luce.style, { left: r.left - m + "px", top: (r.width ? r.top - m : -200) + "px", width: r.width + m * 2 + "px", height: r.height + m * 2 + "px" });
      // La scheda va dalla parte dove c'e' piu' spazio, senza uscire dallo schermo.
      const alta = scheda.offsetHeight, larga = scheda.offsetWidth;
      const sotto = r.top + r.height / 2 < innerHeight / 2;
      let y = sotto ? r.top + r.height + m + 14 : r.top - m - 14 - alta;
      y = Math.max(12, Math.min(y, innerHeight - alta - 12));
      const x = Math.max(12, Math.min(r.left + r.width / 2 - larga / 2, innerWidth - larga - 12));
      scheda.style.left = x + "px";
      scheda.style.top = y + "px";
    }

    function vai(i) {
      NOVITA.passi[n]?.chiudi?.();
      n = i;
      const p = NOVITA.passi[n];
      p.apri?.();
      scheda.classList.remove("pronta");
      clearTimeout(timer);
      timer = setTimeout(() => { // si aspetta che menu e barra abbiano finito di aprirsi
        giro.querySelector(".novita-etichetta span").textContent = `${n + 1} di ${NOVITA.passi.length}`;
        giro.querySelector("h2").textContent = p.titolo;
        giro.querySelector("p").textContent = p.testo;
        ok.textContent = n === NOVITA.passi.length - 1 ? "OK" : "Avanti";
        posiziona();
        scheda.classList.add("pronta");
        ok.focus({ preventScroll: true });
      }, 280);
    }

    const esc = (e) => { if (e.key === "Escape") chiudi(); };
    const rimisura = () => posiziona();
    function chiudi() {
      if (!giro.id) return;
      giro.removeAttribute("id"); // gia' chiuso: resta solo l'uscita animata
      giro.classList.add("esce");
      clearTimeout(timer);
      NOVITA.passi[n]?.chiudi?.();
      document.removeEventListener("keydown", esc);
      window.removeEventListener("resize", rimisura);
      try { localStorage.setItem(CHIAVE, NOVITA.id); } catch {}
      setTimeout(() => giro.remove(), 220);
    }
    giro.chiudi = chiudi; // per il tasto Indietro
    giro.querySelector(".novita-x").addEventListener("click", chiudi);
    ok.addEventListener("click", () => (n < NOVITA.passi.length - 1 ? vai(n + 1) : chiudi()));
    document.addEventListener("keydown", esc);
    window.addEventListener("resize", rimisura);
    document.body.appendChild(giro);
    vai(0);
  }
  setTimeout(mostra, 900);
})();
