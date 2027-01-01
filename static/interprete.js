// Interprete a tavola: il telefono in mezzo fra due persone che parlano lingue diverse.
// Lo schermo è diviso in due: la metà di sopra è girata verso chi ti sta di fronte. Ognuno tocca il suo
// microfono e parla nella sua lingua; Jack scrive la traduzione sul lato dell'altro e la dice ad alta voce
// con una voce madrelingua. Al computer (schermo largo) le due metà stanno affiancate, senza girarle.
(() => {
  const CHIAVE = "jack-interprete-lingue";
  const MIC = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';
  const SCAMBIA = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16M7 20l-4-4M7 20l4-4M17 20V4M17 4l-4 4M17 4l4 4"/></svg>';
  const CHIUDI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>';
  // Cosa dice lo schermo, nella lingua di chi lo legge (le altre lingue vedono l'inglese).
  const FRASI = {
    it: { tocca: "Tocca il microfono e parla", ascolto: "Ti ascolto", traduco: "Traduco", detto: "Hai detto" },
    en: { tocca: "Tap the microphone and speak", ascolto: "Listening", traduco: "Translating", detto: "You said" },
    es: { tocca: "Toca el micrófono y habla", ascolto: "Te escucho", traduco: "Traduciendo", detto: "Has dicho" },
    fr: { tocca: "Touchez le micro et parlez", ascolto: "Je vous écoute", traduco: "Traduction", detto: "Vous avez dit" },
    de: { tocca: "Tippe aufs Mikrofon und sprich", ascolto: "Ich höre zu", traduco: "Übersetze", detto: "Du hast gesagt" },
    pt: { tocca: "Toque no microfone e fale", ascolto: "Estou a ouvir", traduco: "A traduzir", detto: "Disse" },
  };
  const frase = (l, k) => (FRASI[l] || FRASI.en)[k];
  const crea = (tag, classe, testo) => { const e = document.createElement(tag); if (classe) e.className = classe; if (testo) e.textContent = testo; return e; };

  let aperto = null;
  let lingue = null;

  async function caricaLingue() {
    if (lingue) return lingue;
    const r = await fetch("/api/interprete/lingue");
    if (!r.ok) throw new Error("Interprete non disponibile.");
    lingue = (await r.json()).lingue;
    return lingue;
  }

  async function apri() {
    if (aperto) return;
    try { await caricaLingue(); } catch (e) { return window.avviso?.(e.message); }
    aperto = costruisci();
  }

  function costruisci() {
    let scelte = { mio: "it", loro: "en" };
    try { scelte = { ...scelte, ...JSON.parse(localStorage.getItem(CHIAVE) || "{}") }; } catch { /* scelte di prima rovinate */ }
    const dlg = crea("dialog", "interprete");
    dlg.setAttribute("aria-label", "Interprete");
    const lati = {};
    let ascolto = null;
    let voce = null; // la traduzione che si sta dicendo (la Promise di JackAudio.suona), finche' suona
    let chiuso = false;
    // Un giro per lato: toccando il microfono dell'altro, la frase di chi parlava finisce e si
    // traduce lo stesso (prima un giro unico la buttava via).
    const giri = { mio: 0, loro: 0 };

    // La traduzione si dice dall'altoparlante unico di Jack (audio.js), sbloccato nel tocco del microfono: su iPhone
    // un audio creato dopo l'attesa della traduzione restava muto. Si ferma solo se sta dicendo la nostra.
    function fermaVoce() {
      if (!voce) return;
      voce = null;
      window.JackAudio?.ferma();
    }

    function lato(chi) {
      const box = crea("section", `int-lato int-${chi}`);
      const scegli = crea("button", "int-lingua");
      scegli.type = "button";
      scegli.setAttribute("aria-haspopup", "menu");
      const nomeDi = (l) => (l.nativo === l.nome ? l.nome : `${l.nativo} · ${l.nome}`);
      const nome = crea("span");
      scegli.append(nome);
      scegli.insertAdjacentHTML("beforeend", '<svg viewBox="0 0 24 24" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>');
      const chiE = chi === "mio" ? "La tua lingua" : "La lingua dell'altra persona";
      const grande = crea("p", "int-grande");
      const piccolo = crea("p", "int-piccolo");
      const mic = crea("button", "int-mic");
      mic.type = "button";
      mic.innerHTML = MIC;
      box.append(scegli, crea("div", "int-testi"), mic);
      box.querySelector(".int-testi").append(grande, piccolo);
      const l = { box, grande, piccolo, mic, lingua: () => scelte[chi] };
      const etichette = () => {
        const ora = lingue.find((x) => x.id === scelte[chi]) || lingue[0];
        nome.textContent = nomeDi(ora);
        scegli.setAttribute("aria-label", `${window.traduciTesto?.(chiE) || chiE}: ${nome.textContent}`);
        mic.setAttribute("aria-label", frase(l.lingua(), "tocca"));
        if (!grande.dataset.pieno) grande.textContent = frase(l.lingua(), "tocca");
      };
      l.cambia = (id) => {
        scelte[chi] = id;
        localStorage.setItem(CHIAVE, JSON.stringify(scelte));
        etichette();
      };
      scegli.addEventListener("click", () => {
        const r = scegli.getBoundingClientRect();
        mostraMenu(r.left, r.bottom + 6, lingue.map((x) => ({ testo: nomeDi(x), scelta: x.id === scelte[chi], azione: () => l.cambia(x.id) })), { titolo: chiE });
        const m = document.getElementById("menu-contestuale");
        m?.classList.add("lingue");
        m?.querySelector(".scelta")?.scrollIntoView({ block: "center" });
      });
      mic.addEventListener("click", () => parla(chi));
      etichette();
      return l;
    }

    // Una persona parla dal suo lato: si ascolta nella sua lingua, si traduce, si scrive e si dice all'altra.
    function parla(chi) {
      window.JackAudio?.sblocca(); // nel tocco, prima di ogni attesa
      const io = lati[chi], altro = lati[chi === "mio" ? "loro" : "mio"];
      if (ascolto) {
        // Chi stava parlando ha finito: la sua frase si chiude e va tradotta (stop, non annulla).
        const prima = ascolto;
        ascolto = null;
        prima.stop();
        if (io.mic.classList.contains("attivo")) return; // ritoccato il proprio: ho finito
      }
      fermaVoce();
      for (const l of Object.values(lati)) l.mic.classList.remove("attivo");
      io.mic.classList.add("attivo");
      const da = io.lingua(), a = altro.lingua();
      io.piccolo.textContent = "";
      io.grande.dataset.pieno = "";
      io.grande.textContent = frase(da, "ascolto");
      const mio = ++giri[chi];
      const giro = () => giri[chi];
      const comando = window.JackAscolto?.avvia({
        lingua: da,
        silenzio: 1100,
        attesa: 10000,
        parole: (t) => { if (t && mio === giro()) io.grande.textContent = t; },
        fine: async (testo) => {
          if (ascolto === comando) ascolto = null;
          io.mic.classList.remove("attivo");
          if (chiuso || mio !== giro()) return;
          if (!testo) { delete io.grande.dataset.pieno; io.grande.textContent = frase(da, "tocca"); return; }
          io.grande.textContent = testo;
          io.piccolo.textContent = "";
          altro.grande.dataset.pieno = "1";
          altro.grande.textContent = frase(a, "traduco");
          altro.piccolo.textContent = "";
          try {
            const r = await fetch("/api/interprete/traduci", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo, da, a }) });
            const d = await r.json().catch(() => ({}));
            if (!r.ok) throw new Error(d.error || "Non riesco a tradurre: riprova.");
            if (chiuso || mio !== giro()) return;
            io.piccolo.textContent = "";
            altro.grande.textContent = d.traduzione;
            altro.piccolo.textContent = testo;
            altro.box.classList.remove("nuovo"); void altro.box.offsetWidth; altro.box.classList.add("nuovo");
            await dici(d.traduzione, a);
          } catch (e) {
            if (!chiuso && mio === giro()) altro.grande.textContent = e.message;
          }
        },
        errore: (m) => { if (ascolto === comando) ascolto = null; io.mic.classList.remove("attivo"); io.grande.textContent = m; },
      });
      ascolto = comando;
    }

    // La voce per oggi e' finita (429): lo si dice una volta, con la frase del server, invece di restare zitti.
    let finitaDetta = false;
    async function dici(testo, lingua) {
      try {
        const r = await fetch("/api/interprete/parla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo, lingua }) });
        if (r.status === 429 && !finitaDetta && !chiuso) {
          finitaDetta = true;
          const d = await r.json().catch(() => ({}));
          if (d.error) window.avviso?.(d.error, 7000);
        }
        if (!r.ok || chiuso) return;
        const blob = await r.blob();
        // Intanto qualcuno ha ripreso a parlare: la voce finirebbe nel suo microfono, la traduzione resta scritta.
        if (chiuso || ascolto || !window.JackAudio) return;
        const p = window.JackAudio.suona(blob); // prende il posto di quella di prima, se suona ancora
        const finita = () => { if (voce === p) voce = null; };
        voce = p;
        p.then(finita, finita);
      } catch { /* senza voce resta scritto */ }
    }

    lati.loro = lato("loro");
    lati.mio = lato("mio");
    const centro = crea("div", "int-centro");
    const chiudi = crea("button", "int-tondo");
    chiudi.type = "button"; chiudi.innerHTML = CHIUDI; chiudi.setAttribute("aria-label", "Chiudi l'interprete");
    const scambia = crea("button", "int-tondo");
    scambia.type = "button"; scambia.innerHTML = SCAMBIA; scambia.setAttribute("aria-label", "Scambia le lingue");
    centro.append(chiudi, crea("span", "int-nome", "Interprete"), scambia);
    dlg.append(lati.loro.box, centro, lati.mio.box);
    document.body.append(dlg);
    dlg.show();
    dlg.tabIndex = -1;
    dlg.focus({ preventScroll: true });

    scambia.addEventListener("click", () => {
      const { mio, loro } = scelte;
      lati.mio.cambia(loro);
      lati.loro.cambia(mio);
    });

    function esci() {
      if (chiuso) return;
      chiuso = true;
      giri.mio++; giri.loro++;
      ascolto?.annulla();
      fermaVoce();
      document.removeEventListener("keydown", tasti);
      window.chiudiMenu?.();
      dlg.classList.add("esce");
      setTimeout(() => dlg.remove(), 170);
      aperto = null;
    }
    const tasti = (e) => { if (e.key === "Escape" && !document.getElementById("menu-contestuale")) { e.preventDefault(); esci(); } };
    document.addEventListener("keydown", tasti);
    dlg.addEventListener("cancel", (e) => e.preventDefault());
    chiudi.addEventListener("click", esci);
    return { esci };
  }

  window.JackInterprete = { apri, chiudi: () => aperto?.esci() };
  document.querySelector("#menu-piu [data-interprete]")?.addEventListener("click", () => {
    document.getElementById("menu-piu").hidden = true;
    apri();
  });
})();
