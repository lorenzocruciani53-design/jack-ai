/* «Novità»: dopo un aggiornamento Jack fa un piccolo giro guidato. Illumina il punto preciso,
   apre quello che c'e' di nuovo e lo spiega. Ogni novità compare UNA volta sola: quelle viste
   sono ricordate sull'account (vale per PC, telefono e sito).
   A OGNI MODIFICA CHE SI VEDE: aggiungi un passo con un `id` NUOVO (frasi brevi, parole semplici)
   e togli quelli vecchi. Non riusare un id e non cambiarlo: ricomparirebbe.
   `dove` = cosa illuminare, `apri` = cosa mostrare prima, `chiudi` = come rimetterlo a posto. */
(() => {
  const $ = (s) => document.querySelector(s);
  // Le Impostazioni si aprono per il giro e si richiudono dopo.
  const apriDispositivi = () => { $("#btn-impostazioni")?.click(); setTimeout(() => $('[data-sezione="dispositivi"]')?.click(), 60); };
  const chiudiImpostazioni = () => $('[aria-label="Chiudi le impostazioni"]')?.click();
  const PASSI = [
    { id: "cursore-condiviso", dove: "#btn-jack-code",
      titolo: "Il cursore è anche tuo", testo: "Mentre Jack usa il PC muovi pure il mouse: lui si ferma, aspetta 2 secondi e riprende. Se hai chiuso o abbassato la finestra, la riapre. Accanto al cursore e in alto a destra leggi cosa sta facendo." },
    { id: "voce-italiano", dove: "#btn-voce",
      titolo: "Ti capisce in italiano", testo: "Quando parli ora scrive sempre in italiano, con più precisione, e aspetta un attimo in più prima di risponderti." },
    { id: "siti-aperti", dove: "#btn-jack-code",
      titolo: "Lavora nei tuoi siti", testo: "Se in un sito sei già entrato (per esempio Canva), Jack ci prova direttamente dallo schermo del PC." },
    { id: "novita-una-volta", dove: "#btn-impostazioni",
      titolo: "Novità una volta sola", testo: "Quello che hai già visto non ricompare, su nessuno dei tuoi dispositivi." },
    { id: "pc-pronto", dove: '[data-sezione="dispositivi"]', apri: apriDispositivi, chiudi: chiudiImpostazioni,
      titolo: "PC sempre pronto", testo: "I tuoi computer si collegano e si usano da soli. Dal telefono, in alto, vedi un piccolo monitor col nome del PC acceso." },
    { id: "voce-veloce", dove: "#btn-voce",
      titolo: "Risponde molto prima", testo: "Parla e Jack ti risponde in un paio di secondi. Le voci hanno nomi nuovi: Miele, Brezza, Vulcano..." },
    { id: "dettatura-casella", dove: "#btn-mic",
      titolo: "Dettatura nella casella", testo: "Le parole e le onde compaiono qui in basso, al posto della casella." },
  ];
  const CHIAVE = "jack_novita_viste";
  const viste = new Set();
  try {
    JSON.parse(localStorage.getItem(CHIAVE) || "[]").forEach((id) => viste.add(id));
    // Il modo vecchio di ricordarle (un solo codice per tutto il giro).
    const vecchio = localStorage.getItem("jack_novita_vista") || "";
    if (vecchio === "2026-12-13-l") viste.add("pc-pronto");
    if (/^2026-12-13-[hil]$/.test(vecchio)) ["voce-veloce", "dettatura-casella"].forEach((id) => viste.add(id));
  } catch {}
  let daVedere = [];

  // Segnate appena il giro compare: chiudere Jack a meta' non lo fa tornare.
  function segna(ids) {
    ids.forEach((id) => viste.add(id));
    try { localStorage.setItem(CHIAVE, JSON.stringify([...viste])); } catch {}
    fetch("/api/novita", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ viste: [...viste] }) }).catch(() => {});
  }

  const visibile = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight;
  };

  let saltata = false;
  window.saltaNovita = () => {
    saltata = true;
    segna(PASSI.map((p) => p.id));
    $("#novita")?.chiudi();
  };

  function mostra() {
    if (saltata) return;
    // Prima vengono le richieste obbligatorie (password, email, PIN): si aspetta.
    if ($(".overlay-conferma:not([hidden])")) return setTimeout(mostra, 1500);
    segna(daVedere.map((p) => p.id));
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
      const el = $(daVedere[n].dove);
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
      daVedere[n]?.chiudi?.();
      n = i;
      const p = daVedere[n];
      p.apri?.();
      scheda.classList.remove("pronta");
      clearTimeout(timer);
      timer = setTimeout(() => { // si aspetta che menu e barra abbiano finito di aprirsi
        giro.querySelector(".novita-etichetta span").textContent = `${n + 1} di ${daVedere.length}`;
        giro.querySelector("h2").textContent = p.titolo;
        giro.querySelector("p").textContent = p.testo;
        ok.textContent = n === daVedere.length - 1 ? "OK" : "Avanti";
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
      daVedere[n]?.chiudi?.();
      document.removeEventListener("keydown", esc);
      window.removeEventListener("resize", rimisura);
      setTimeout(() => giro.remove(), 220);
    }
    giro.chiudi = chiudi; // per il tasto Indietro
    giro.querySelector(".novita-x").addEventListener("click", chiudi);
    ok.addEventListener("click", () => (n < daVedere.length - 1 ? vai(n + 1) : chiudi()));
    document.addEventListener("keydown", esc);
    window.addEventListener("resize", rimisura);
    document.body.appendChild(giro);
    vai(0);
  }
  // Prima si chiede all'account cosa e' gia' stato visto (su un altro dispositivo, o qui).
  async function avvia() {
    try {
      const r = await fetch("/api/novita");
      if (r.ok) (await r.json()).viste.forEach((id) => viste.add(id));
    } catch {}
    daVedere = PASSI.filter((p) => !viste.has(p.id));
    if (daVedere.length && !saltata) mostra();
  }
  setTimeout(avvia, 900);
})();
