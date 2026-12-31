// «Jack ha bisogno di te» (app/attese.py): permessi, PIN del PC e scelte da fare mentre Jack lavora. La scheda compare nella
// chat su tutti i dispositivi, si ritrova riaprendola e, quando rispondi da uno, si chiude sugli altri. Se sei in un'altra
// chat c'e' un avviso in alto con «Apri»; se non hai Jack davanti arriva la notifica (il server la manda solo se nessuna
// pagina dice «l'ho vista»). Le schede dei permessi e del PIN le disegna jackcode.js; qui ci sono quella con le scelte e «Tocca a te».
(() => {
  const TELEFONO = !!window.matchMedia?.("(pointer: coarse)").matches;
  const PRESENTE = 60000; // su un computer: hai toccato qualcosa da meno di un minuto
  const lista = () => document.getElementById("messaggi");
  const percorso = () => (typeof APP_CODE !== "undefined" && APP_CODE ? "/code" : "/chat");
  const quellaChe = (id) => lista()?.querySelector(`[data-attesa="${CSS.escape(String(id))}"]`) || null;
  const manda = (dove, corpo) => fetch(dove, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });

  // --- L'ho davanti: la notifica non serve ---------------------------------------------------------------------
  const daVedere = new Set();
  // Chat affiancate: stanno nella stessa finestra, il mouse mosso in un riquadro vale per tutti.
  const cima = (() => { try { return window.parent.Attese ? window.parent : window; } catch { return window; } })();
  const mosso = () => { cima.jackMosso = Date.now(); };
  mosso();
  let riguarda = 0;
  function guarda() {
    if (daVedere.size && !document.hidden && (TELEFONO || Date.now() - cima.jackMosso < PRESENTE)) {
      for (const id of daVedere) manda("/api/attesa/vista", { id }).catch(() => {});
      daVedere.clear();
    }
    if (!daVedere.size) riguarda = clearInterval(riguarda);
  }
  for (const tipo of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"]) {
    window.addEventListener(tipo, () => { mosso(); if (daVedere.size) guarda(); }, { passive: true, capture: true });
  }
  document.addEventListener("visibilitychange", guarda);
  function vista(id) {
    daVedere.add(id);
    guarda();
    if (daVedere.size) riguarda ||= setInterval(guarda, 2000); // solo finche' c'e' qualcosa da vedere
  }

  // --- Le schede nella chat ------------------------------------------------------------------------------------
  // Sopra «Sto pensando», non sotto: a lavoro finito l'ultima cosa resta la risposta, coi suoi pulsanti.
  function posa(riga, id) {
    if (id) {
      if (quellaChe(id)) return false;
      riga.dataset.attesa = id;
      riga._dal = Date.now();
    }
    const l = lista();
    const viva = l?.querySelector(".riga .ragiona.vivo")?.closest(".riga");
    if (viva?.parentNode === l) l.insertBefore(riga, viva);
    else l?.appendChild(riga);
    riga.scrollIntoView({ block: "nearest", behavior: "smooth" });
    if (id) {
      vista(id);
      window.StatoChat?.arriva({ t: "attesa", id, c: conversazioneAttivaId }); // questa pagina non la riceve dalla diretta
    }
    return true;
  }

  function mostra(tipo, dati) {
    if (!dati?.id) return;
    togliAvviso(dati.id);
    if (tipo === "tocca") return tocca(dati);
    if (quellaChe(dati.id)) return;
    if (tipo === "scelta") return creaScelta(dati);
    window.dispatchEvent(new CustomEvent(`jack-${tipo}`, { detail: JSON.stringify(dati) }));
  }

  const SPUNTA = '<svg viewBox="0 0 24 24" class="jk-freccia jk-fatta" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  function creaScelta(d) {
    const { el, piano } = window.JackPezzi;
    const riga = el("div", "riga jack riga-consenso riga-scelta");
    const box = el("div", "jk-scelta jk-attesa");
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", piano(d.titolo || ""));
    const testa = el("div", "jk-scelta-domanda");
    testa.textContent = d.titolo || "";
    const nota = el("div", "jk-attesa-nota");
    nota.textContent = d.nota || "";
    const opzioni = el("div", "jk-scelta-opzioni");
    for (const o of d.opzioni || []) {
      const b = el("button", "jk-opzione");
      b.dataset.valore = o.v;
      const testi = el("span", "jk-opzione-testo");
      const nome = el("b");
      nome.textContent = o.t;
      testi.append(nome);
      if (o.v === d.consigliata) {
        const consiglio = el("i", "jk-consigliata");
        consiglio.textContent = "Consigliata";
        testi.append(consiglio);
      }
      const sotto = el("small");
      sotto.textContent = o.n || "";
      testi.append(sotto);
      b.append(testi);
      b.insertAdjacentHTML("beforeend", '<svg viewBox="0 0 24 24" class="jk-freccia" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>');
      opzioni.append(b);
    }
    box.append(testa, nota, opzioni);
    riga.append(box);
    riga._consigliata = d.consigliata;
    opzioni.addEventListener("click", async (ev) => {
      const b = ev.target.closest(".jk-opzione");
      if (!b || box.classList.contains("chiusa")) return;
      decisa(riga, b.dataset.valore);
      let bene = null;
      try {
        const r = await manda("/api/attesa/scegli", { id: d.id, valore: b.dataset.valore });
        bene = r.ok && (await r.json()).ok;
      } catch { /* senza rete */ }
      if (bene) return;
      if (bene === null) { // la scelta non e' arrivata: si puo' ritoccare
        box.classList.remove("chiusa");
        b.classList.remove("scelto");
        nota.textContent = d.nota || "";
        avviso("Connessione assente: la scelta non è arrivata, riprova.");
      } else nota.textContent = "Avevo già finito: è rimasta quella di prima.";
    });
    posa(riga, d.id);
  }
  // La scelta fatta (qui o da un altro dispositivo): resta da leggere, con quella presa in evidenza.
  function decisa(riga, valore) {
    const box = riga.querySelector(".jk-attesa");
    const b = [...box.querySelectorAll(".jk-opzione")].find((x) => x.dataset.valore === valore);
    if (!b) return;
    box.classList.add("chiusa");
    b.classList.add("scelto");
    b.querySelector(".jk-freccia")?.remove();
    b.insertAdjacentHTML("beforeend", SPUNTA);
    box.querySelector(".jk-attesa-nota").textContent = valore === riga._consigliata ? "Perfetto, continuo così." : "Va bene, cambio da qui in poi.";
  }

  // --- «Tocca a te» (app/tocca_a_te.py): una pagina del browser di Jack aspetta una cosa che puoi fare solo tu, un accesso o «non sono un robot». Una scheda sola per tutto
  // l'accesso: dall'email alla password cambia scritta al suo posto. Se la pagina va avanti si chiude da sola; se no la chiudono «Fatto», o la stessa parola scritta o detta.
  const GLOBO = '<svg class="icona" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.5 3.6 5.3 3.6 8.5s-1.2 6-3.6 8.5c-2.4-2.5-3.6-5.3-3.6-8.5s1.2-6 3.6-8.5z"/></svg>';
  const FATTA = '<svg class="icona" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  const quiCe = (d) => !!window.JackCode?.stato?.().pcs?.some((p) => p.questo && p.id === d.pc);
  function tocca(d) {
    let riga = quellaChe(d.id);
    const nuova = !riga;
    if (nuova) {
      const { el } = window.JackPezzi;
      riga = el("div", "riga jack riga-consenso riga-tocca");
      const box = el("div", "code-consenso cs-tocca");
      box.setAttribute("role", "group");
      box.innerHTML = `<div class="cs-testa"><span class="cs-domanda"></span></div><div class="cs-perche"></div>
        <button type="button" class="cs-dove">${GLOBO}<span dir="ltr" data-no-traduci></span></button><div class="cs-poi"></div>
        <div class="cs-azioni"><button type="button" class="btn-annulla" data-parola="non adesso">Non adesso</button><button type="button" class="btn-confermo" data-parola="fatto">Fatto</button></div>`;
      if (window.StatoChat) box.querySelector(".cs-testa").prepend(window.StatoChat.segno("serve"));
      riga.append(box);
      riga._chat = conversazioneAttivaId;
      box.querySelector(".cs-dove").addEventListener("click", () => document.getElementById("pannello-pc")?.dispatchEvent(new CustomEvent("mostra-vista", { detail: { vista: "anteprima", tu: true } })));
      box.querySelector(".cs-azioni").addEventListener("click", (ev) => { const b = ev.target.closest("button[data-parola]"); if (b && !b.disabled) dillo(riga, b); });
    }
    const box = riga.querySelector(".cs-tocca"), qui = quiCe(d), dove = box.querySelector(".cs-dove");
    box.setAttribute("aria-label", d.titolo || "");
    box.querySelector(".cs-domanda").textContent = d.titolo || "";
    box.querySelector(".cs-perche").textContent = d.nota || "";
    dove.hidden = !d.sito;
    dove.disabled = !qui; // da un altro dispositivo dice dov'e' la pagina, e basta
    dove.lastElementChild.textContent = [d.sito, qui ? "" : d.pc_nome].filter(Boolean).join(" · ");
    box.querySelector(".cs-poi").textContent = "Quando hai fatto scrivimi «fatto», e vado avanti io.";
    pronta(riga);
    if (nuova) posa(riga, d.id);
    window.GuidaJack?.nelSito(riga._chat, true); // quello che scrivi adesso e' per quella pagina, anche da un altro dispositivo
  }
  const tasti = (riga) => riga.querySelectorAll(".cs-azioni button");
  function pronta(riga) {
    clearTimeout(riga._aspetta);
    for (const b of tasti(riga)) { b.disabled = false; b.classList.remove("premuto"); }
  }
  async function dillo(riga, b) {
    for (const x of tasti(riga)) x.disabled = true;
    b.classList.add("premuto");
    let preso = null;
    try {
      const r = await manda("/api/chat/guida", { conv_id: riga._chat, testo: b.dataset.parola });
      preso = r.ok ? !!(await r.json()).preso : null;
    } catch { /* senza rete */ }
    if (preso === false) return riga.remove(); // la pagina non aspettava piu'
    if (preso) riga._aspetta = setTimeout(() => pronta(riga), 15000); // la risposta arriva da se': la scheda si chiude, o cambia scritta
    else { pronta(riga); avviso("Connessione assente: la scelta non è arrivata, riprova."); }
  }
  function finitaTocca(riga, esito) {
    clearTimeout(riga._aspetta);
    if (esito !== "fatto") return riga.remove();
    const box = riga.querySelector(".cs-tocca"), detto = document.createElement("span");
    box.classList.add("deciso", "concesso");
    detto.className = "cs-esito";
    detto.innerHTML = FATTA;
    detto.append("Fatto, vado avanti");
    box.querySelector(".cs-azioni").replaceChildren(detto);
  }

  const ESITI = {
    scaduta: "Tempo scaduto: non è stato fatto niente.", finita: "Non serve più.",
    si: "Hai già risposto da un altro dispositivo.", sempre: "Hai già risposto da un altro dispositivo.", no: "Hai già detto di no da un altro dispositivo.",
  };
  function chiusa(e) {
    togliAvviso(e.id);
    daVedere.delete(e.id);
    const riga = quellaChe(e.id);
    if (!riga) return;
    if (riga.classList.contains("riga-tocca")) return finitaTocca(riga, e.esito);
    if (riga.querySelector(".jk-attesa")) {
      if (riga.querySelector(".jk-attesa.chiusa")) return; // scelta fatta da qui
      if (e.esito in ESITI) riga.remove(); // il lavoro e' finito senza una scelta: la domanda non serve piu'
      else decisa(riga, e.esito);
      return;
    }
    // Un permesso o il PIN: se la risposta e' partita da qui la scheda lo dice gia'.
    setTimeout(() => {
      const card = riga.querySelector(".code-consenso");
      if (!card || card.classList.contains("deciso") || card.querySelector(".premuto")) return;
      card.classList.add("deciso", e.esito === "si" || e.esito === "sempre" ? "concesso" : "negato");
      card.querySelector(".cs-pin")?.remove();
      const esito = document.createElement("span");
      esito.className = "cs-esito";
      esito.textContent = ESITI[e.esito] || ESITI.finita;
      card.querySelector(".cs-azioni")?.replaceChildren(esito);
    }, 400);
  }

  // --- Sei in un'altra chat: un avviso in alto, uno solo ---------------------------------------------------------
  let avvisata = null; // {id, el}
  function togliAvviso(id) {
    if (!avvisata || (id && avvisata.id !== id)) return;
    avvisata.el.remove();
    avvisata = null;
  }
  function avvisa(e) {
    if (avvisata?.id === e.id) return;
    togliAvviso();
    const box = document.createElement("div");
    box.className = "avviso-promemoria avviso-attesa";
    box.setAttribute("role", "status");
    const testi = document.createElement("span");
    const titolo = document.createElement("strong");
    titolo.textContent = "Jack ha bisogno di te";
    const dove = document.createElement("small");
    dove.setAttribute("data-no-traduci", "");
    dove.textContent = (typeof conversazioni !== "undefined" && conversazioni.find((c) => c.id === e.c && !c.protetta)?.title) || "";
    testi.append(titolo, dove);
    const apri = document.createElement("button");
    apri.type = "button";
    apri.textContent = "Apri";
    apri.addEventListener("click", () => { togliAvviso(); vai(e.url || `${percorso()}?c=${encodeURIComponent(e.c)}`); });
    box.append(segno("jack"), testi, apri);
    document.body.append(box);
    avvisata = { id: e.id, el: box };
    vista(e.id);
  }

  // Apre la chat di un indirizzo «/chat?c=…» senza ricaricare la pagina, nel riquadro che stai usando.
  function vai(url) {
    const c = new URL(url, location.origin).searchParams.get("c");
    const conv = c && conversazioni.find((x) => x.id === c);
    if (c && c === conversazioneAttivaId) riprendi(c);
    else if (conv) apriDaElenco(conv);
    else location.href = url;
  }

  // Le schede di una chat aperta qui, chieste al server (chat col PIN, o connessione caduta mentre arrivavano).
  async function riprendi(c) {
    try {
      const r = await fetch(`/api/chat/in-corso?conv=${encodeURIComponent(c)}`);
      const s = r.ok ? await r.json() : null;
      if (c === conversazioneAttivaId) for (const a of s?.attese || []) mostra(a.k, a.d);
    } catch { /* senza rete: arrivano quando torna */ }
  }

  // --- Dal server (diretta.js) -----------------------------------------------------------------------------------
  function arriva(e) {
    if (e.c === conversazioneAttivaId) return e.d ? mostra(e.k, e.d) : riprendi(e.c);
    if (typeof RIQUADRO !== "undefined" && RIQUADRO) return; // un riquadro accanto: l'avviso lo da' la pagina
    if (typeof chatAltrove === "function" && chatAltrove(e.c)) return;
    avvisa(e);
  }
  // Appena ricollegati: quelle ancora aperte si mostrano, quelle chiuse mentre non c'eravamo si chiudono.
  function inAttesa(elenco) {
    if (!Array.isArray(elenco)) return;
    const vive = new Set(elenco.map((a) => a.id));
    if (avvisata && !vive.has(avvisata.id)) togliAvviso();
    // Una scheda appena comparsa puo' non esserci ancora in questo elenco (partito un attimo prima): non si tocca.
    for (const riga of lista()?.querySelectorAll("[data-attesa]") || []) {
      if (!vive.has(riga.dataset.attesa) && Date.now() - (riga._dal || 0) > 8000) chiusa({ id: riga.dataset.attesa, esito: "finita" });
    }
    for (const a of elenco) if (!quellaChe(a.id)) arriva(a);
  }

  window.addEventListener("jack-scelta", (e) => { try { mostra("scelta", JSON.parse(e.detail)); } catch { /* evento rotto */ } });
  window.addEventListener("jack-tocca", (e) => { try { mostra("tocca", JSON.parse(e.detail)); } catch { /* evento rotto */ } });
  // Toccata la notifica con Jack gia' aperto: la chat si apre qui, senza ricaricare la pagina (sw.js).
  navigator.serviceWorker?.addEventListener("message", (e) => {
    if (e.data?.tipo !== "apri-chat" || (typeof RIQUADRO !== "undefined" && RIQUADRO)) return;
    const u = new URL(String(e.data.url || ""), location.origin);
    const qui = u.pathname === percorso() && !!u.searchParams.get("c");
    e.ports[0]?.postMessage(qui);
    if (qui) vai(u.pathname + u.search);
  });

  window.Attese = { mostra, posa, arriva, chiusa, inAttesa, vista };
})();
