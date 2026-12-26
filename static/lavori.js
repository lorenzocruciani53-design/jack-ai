/* Lavori in sottofondo (vedi app/lavori.py). In alto compare una pillola «Jack sta lavorando» con un
   anello che gira: toccandola si apre la scheda con ogni lavoro, le sue parti fatte in parallelo, gli
   ultimi passi, «Apri la chat» e «Ferma». Quando un lavoro finisce e la sua chat e' aperta, la chat si
   aggiorna da sola. Per restare leggero chiede lo stato al server solo ogni tanto (piu' spesso solo
   mentre un lavoro gira e la pagina e' davanti) e mai a pagina nascosta. */
(() => {
  const VISTI = "jack_lavori_visti";
  let lavori = [];
  let aperto = false;
  let timer = null;
  const statiPrima = new Map();
  let visti = new Set();
  try { visti = new Set(JSON.parse(localStorage.getItem(VISTI) || "[]")); } catch {}
  const salvaVisti = () => { try { localStorage.setItem(VISTI, JSON.stringify([...visti].slice(-60))); } catch {} };

  const el = (tag, cls, testo) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (testo != null) e.textContent = testo;
    return e;
  };
  const NOMI = { in_corso: "In corso", fatto: "Finito", fallito: "Non riuscito", fermato: "Fermato", interrotto: "Riparte a breve", attesa: "In attesa", pausa: "In pausa" };
  const gira = (l) => l.stato === "in_corso" || l.stato === "interrotto";
  // Lo stato sta in una riga con la durata («Finito · 3 min»): il traduttore della pagina non la riconosce
  // intera, quindi il nome dello stato si traduce qui (in italiano resta com'e').
  const tr = (frase) => (window.traduciTesto ? window.traduciTesto(frase) : frase);

  const pillola = el("button", "lavori-pillola");
  pillola.type = "button";
  pillola.hidden = true;
  pillola.setAttribute("aria-haspopup", "dialog");
  pillola.innerHTML = '<span class="lavori-anello" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/></svg></span><span class="lavori-pillola-testo"></span>';
  const scheda = el("section", "lavori-scheda");
  scheda.hidden = true;
  scheda.setAttribute("role", "dialog");
  scheda.setAttribute("aria-label", "Lavori in sottofondo");
  document.body.append(pillola, scheda);

  const durata = (l) => {
    const sec = Math.max(0, Math.round((l.finito || Date.now() / 1000) - l.inizio));
    return sec < 60 ? `${sec}s` : sec < 3600 ? `${Math.floor(sec / 60)} min` : `${Math.floor(sec / 3600)} h ${Math.floor((sec % 3600) / 60)} min`;
  };

  // Al centro della zona della chat (non della finestra): col menu aperto resta sopra i messaggi.
  function centra() {
    const area = document.querySelector(".area-principale");
    const r = area?.getBoundingClientRect();
    const x = r && r.width ? r.left + r.width / 2 : window.innerWidth / 2;
    pillola.style.left = scheda.style.left = `${Math.round(x)}px`;
  }
  window.addEventListener("resize", centra, { passive: true });

  function disegnaPillola() {
    centra();
    const inCorso = lavori.filter(gira);
    const nuovi = lavori.filter((l) => !gira(l) && !visti.has(l.id));
    const nuoviFiniti = nuovi.filter((l) => l.stato !== "pausa");
    pillola.hidden = !inCorso.length && !nuovi.length && !aperto;
    pillola.classList.toggle("gira", inCorso.length > 0);
    pillola.classList.toggle("pronto", !inCorso.length && nuoviFiniti.length > 0);
    pillola.querySelector(".lavori-pillola-testo").textContent = inCorso.length
      ? (inCorso.length === 1 ? "Jack sta lavorando" : `Jack sta facendo ${inCorso.length} lavori`)
      : nuoviFiniti.length ? (nuoviFiniti.length === 1 ? "Lavoro finito" : `${nuoviFiniti.length} lavori finiti`)
      : nuovi.length ? "Lavoro in pausa" : "Lavori";
  }

  function disegnaScheda() {
    scheda.replaceChildren();
    const testa = el("header", "lavori-testa");
    testa.append(el("h3", "", "Lavori in sottofondo"));
    const chiudi = el("button", "lavori-chiudi", "×");
    chiudi.type = "button";
    chiudi.setAttribute("aria-label", "Chiudi");
    chiudi.onclick = () => apri(false);
    testa.append(chiudi);
    scheda.append(testa);
    if (!lavori.length) {
      scheda.append(el("p", "lavori-vuoto", "Nessun lavoro. Chiedi per esempio: «fammi in sottofondo una ricerca completa su…»."));
      return;
    }
    const lista = el("div", "lavori-lista");
    for (const l of lavori) {
      const card = el("article", `lavoro stato-${l.stato}`);
      const riga = el("div", "lavoro-riga");
      riga.append(el("span", "lavoro-titolo", l.titolo), el("span", "lavoro-stato", `${tr(NOMI[l.stato] || l.stato)} · ${durata(l)}`));
      card.append(riga);
      if (l.parti.length > 1) {
        const parti = el("div", "lavoro-parti");
        for (const p of l.parti) parti.append(el("span", `lavoro-parte parte-${p.stato}`, p.titolo));
        card.append(parti);
      }
      if ((l.stato === "in_corso" || l.stato === "pausa") && l.passi.length) {
        const passi = el("ul", "lavoro-passi");
        l.passi.slice(l.stato === "pausa" ? -1 : -3).forEach((p, i, a) => passi.append(el("li", i === a.length - 1 ? "ultimo" : "", p)));
        card.append(passi);
      } else if (l.anteprima) {
        card.append(el("p", "lavoro-anteprima", l.anteprima + "…"));
      }
      const azioni = el("div", "lavoro-azioni");
      const vai = el("button", "lavoro-btn", l.stato === "in_corso" || l.stato === "pausa" ? "Apri la chat" : "Leggi il risultato");
      vai.type = "button";
      vai.onclick = () => {
        visti.add(l.id); salvaVisti(); apri(false);
        if (typeof apriDaElenco === "function") apriDaElenco(conversazioni.find((c) => c.id === l.conv_id) || { id: l.conv_id });
      };
      azioni.append(vai);
      if (l.stato === "in_corso" || l.stato === "pausa") {
        const ferma = el("button", "lavoro-btn ferma", "Ferma");
        ferma.type = "button";
        ferma.onclick = async () => {
          ferma.disabled = true;
          await fetch(`/api/lavori/${encodeURIComponent(l.id)}/ferma`, { method: "POST", credentials: "same-origin" }).catch(() => {});
          aggiorna();
        };
        azioni.append(ferma);
      }
      card.append(azioni);
      lista.append(card);
    }
    scheda.append(lista);
  }

  function apri(si) {
    aperto = si;
    scheda.hidden = !si;
    pillola.setAttribute("aria-expanded", String(si));
    if (si) {
      lavori.filter((l) => l.stato !== "in_corso").forEach((l) => visti.add(l.id));
      salvaVisti();
      disegnaScheda();
      aggiorna();
    }
    disegnaPillola();
  }
  pillola.onclick = () => apri(!aperto);
  document.addEventListener("keydown", (e) => { if (aperto && e.key === "Escape") apri(false); });
  document.addEventListener("pointerdown", (e) => {
    if (aperto && !scheda.contains(e.target) && !pillola.contains(e.target)) apri(false);
  });

  // Stai correggendo un messaggio (o rinominando una chat): ricaricare la chat cancellerebbe quello che scrivi.
  const staiModificando = () => !!document.querySelector("#messaggi .in-modifica, .input-rinomina");

  function appenaFinito(l, tentativi = 0) {
    // La chat del lavoro e' quella aperta: si ricarica per far comparire il risultato.
    try {
      if (typeof conversazioneAttivaId !== "undefined" && conversazioneAttivaId === l.conv_id
          && !(typeof inviandoOra !== "undefined" && inviandoOra) && typeof apriConversazione === "function") {
        // Si aspetta che finisci (fino a 10 minuti), poi si ricarica. Il testo nella casella non si tocca mai.
        if (staiModificando()) {
          if (tentativi < 300) setTimeout(() => appenaFinito(l, tentativi + 1), 2000);
          return;
        }
        apriConversazione(l.conv_id);
        visti.add(l.id); salvaVisti();
      }
    } catch {}
  }

  async function aggiorna() {
    clearTimeout(timer);
    // Pagina nascosta: ci si ferma del tutto (niente richieste a vuoto); tornando si riparte subito (visibilitychange).
    if (document.hidden) return;
    try {
      const r = await fetch("/api/lavori", { credentials: "same-origin" });
      if (r.ok) {
        lavori = (await r.json()).lavori || [];
        for (const l of lavori) {
          const prima = statiPrima.get(l.id);
          if (prima === "in_corso" && (l.stato === "fatto" || l.stato === "pausa")) appenaFinito(l);
          if (prima === "in_corso" && l.stato === "pausa") window.JackUso?.presto(0); // la scheda del limite, con «Finiscilo adesso»
          statiPrima.set(l.id, l.stato);
        }
        disegnaPillola();
        if (aperto) disegnaScheda();
      }
    } catch {}
    // Spesso solo se un lavoro e' davvero in corso; se no un giro ogni 2 minuti (prima ogni 30 secondi, anche a vuoto).
    timer = setTimeout(aggiorna, lavori.some(gira) ? (aperto ? 3000 : 6000) : 120000);
  }

  // Dopo un messaggio Jack puo' aver appena avviato un lavoro: si guarda una volta mentre risponde e appena
  // ha finito di rispondere, senza aspettare il giro (prima erano quattro controlli a ogni messaggio).
  document.getElementById("form-invio")?.addEventListener("submit", () => { setTimeout(aggiorna, 8000); });
  window.addEventListener("jack-risposta", () => { setTimeout(aggiorna, 1500); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) aggiorna(); });
  window.JackLavori = { aggiorna };
  aggiorna();
})();
