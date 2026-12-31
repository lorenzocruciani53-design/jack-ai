// Jack Code: un'app a parte (/code), come Claude Code accanto a Claude.
// - In alto nel menu si passa da Chat a Code. Le sessioni di codice stanno solo qui, divise per
//   cartella; nelle chat normali non compaiono.
// - «Nuova sessione» apre la schermata iniziale: sotto la casella si sceglie su quale PC e in quale
//   cartella lavorare (o «Nel browser», coi file su Jack e «Avvia»). Il primo messaggio crea la
//   sessione; le sessioni nella stessa cartella stanno insieme.
// - Un account puo' avere piu' PC (anche insieme): dal telefono si sceglie su quale lavorare.
// - Accanto alla chat, il pannello «Anteprima» mostra i siti che Jack costruisce (si aggiorna da
//   solo) e «Modifiche» i file cambiati in questa sessione, riga per riga, con «Annulla».
// - Quando a Jack serve un permesso, in chat compare la domanda in parole semplici, con il comando vero sotto.
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const svg = (d) => `<svg viewBox="0 0 24 24" class="icona">${d}</svg>`;
  const IC = {
    cestino: svg('<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'),
    codice: svg('<polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="13.5" y1="5" x2="10.5" y2="19"/>'),
    chat: svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'),
    pc: svg('<rect x="3" y="4" width="18" height="12" rx="2"/><line x1="8" y1="20" x2="16" y2="20"/><line x1="12" y1="16" x2="12" y2="20"/>'),
    cartella: svg('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'),
    giu: svg('<polyline points="6 9 12 15 18 9"/>'),
    destra: svg('<polyline points="9 18 15 12 9 6"/>'),
    indietro: svg('<polyline points="15 18 9 12 15 6"/>'),
    browser: svg('<circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18z"/>'),
    piu: svg('<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>'),
    terminale: svg('<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>'),
    spunta: svg('<polyline points="20 6 9 17 4 12"/>'),
    x: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>'),
    copia: svg('<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'),
    scarica: svg('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>'),
    matita: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/>'),
    stella: svg('<path d="M12 3l2.6 5.6 6 .6-4.5 4 1.3 6-5.4-3.2-5.4 3.2 1.3-6-4.5-4 6-.6z"/>'),
    lato: svg('<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="15" y1="3" x2="15" y2="21"/>'),
    ricarica: svg('<polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>'),
    fuori: svg('<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>'),
    annulla: svg('<polyline points="9 14 4 9 9 4"/><path d="M20 20v-7a4 4 0 0 0-4-4H4"/>'),
    tastiera: svg('<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>'),
    schermo: svg('<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/><polygon points="10.5 7.5 14.5 10 10.5 12.5"/>'),
    mouse: svg('<rect x="6" y="3" width="12" height="18" rx="6"/><line x1="12" y1="7" x2="12" y2="11"/>'),
    play: svg('<polygon points="7 4 19 12 7 20 7 4"/>'),
    lucchetto: svg('<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>'),
    file: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/>'),
    lampo: svg('<polygon points="13 2 4 14 11 14 10 22 20 9 13 9 13 2"/>'),
    mano: svg('<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12"/><path d="M11 11.5v-7a1.5 1.5 0 0 1 3 0V12"/><path d="M14 10.5a1.5 1.5 0 0 1 3 0V12"/><path d="M17 11.5a1.5 1.5 0 0 1 3 0V16a6 6 0 0 1-6 6h-2a6 6 0 0 1-5-2.7L4.3 15.4a1.6 1.6 0 0 1 2.6-1.9L8 15"/>'),
    piano: svg('<path d="M9 6h11"/><path d="M9 12h11"/><path d="M9 18h11"/><circle cx="4.5" cy="6" r="1.2"/><circle cx="4.5" cy="12" r="1.2"/><circle cx="4.5" cy="18" r="1.2"/>'),
    avviso: svg('<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>'),
    scudo: svg('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'),
    accendi: svg('<path d="M12 3v8"/><path d="M6.4 6.6a8 8 0 1 0 11.2 0"/>'),
    luce: svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'),
    espandi: svg('<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>'),
    riduci: svg('<polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/>'),
    su: svg('<polyline points="18 15 12 9 6 15"/>'),
    telefono: svg('<rect x="7" y="2" width="10" height="20" rx="2.5"/><line x1="11" y1="18.5" x2="13" y2="18.5"/>'),
    modifiche: svg('<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M12 7v6M9 10h6M9 17h6"/>'),
    attivita: svg('<path d="M3 12h4l3-8 4 16 3-8h4"/>'),
    altro: svg('<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>'),
    pausa: svg('<line x1="9" y1="6" x2="9" y2="18"/><line x1="15" y1="6" x2="15" y2="18"/>'),
  };

  const APP_CODE = document.body.classList.contains("app-code");
  // In un riquadro accanto agli altri (RIQUADRO, finestre.js) servono la sessione e i permessi. Il menu, il collegamento di
  // questo PC e le domande su altri computer sono della pagina che li contiene, una volta sola.
  const leggi = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const mobile = () => window.matchMedia("(max-width: 760px)").matches;
  // Editor e pannello Codice/Anteprima/Modifiche: solo sui computer, mai su telefono e tablet.
  const COMPUTER = typeof JACK_COMPUTER === "undefined" || JACK_COMPUTER;
  const nomeCartella = (p) => String(p || "").replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;

  let account = null;
  let pcCercato = false;
  const btnSidebar = $("btn-jack-code");

  // Il selettore Chat | Code in alto nel menu, e il passaggio da una pagina all'altra, stanno in passaggio.js.
  function aggiornaAccount(a) {
    account = a;
    if (RIQUADRO) return;
    const ok = !!a?.jack_code;
    localStorage.setItem("jack_code_ok", ok ? "1" : "0");
    localStorage.setItem("jack_team_ok", a?.team ? "1" : "0");
    Passaggio.voci(ok, !!a?.team);
    collegaDaSolo();
    if (ok && !COMPUTER && !pcCercato) { pcCercato = true; setTimeout(() => window.controllaPromemoria?.(), 1500); }
  }
  window.addEventListener("jack-account", (e) => {
    aggiornaAccount(e.detail);
    if (APP_CODE && account?.jack_code) caricaPc();
  });

  // Dentro Jack.exe (o nell'app di Jack sul PC): la prima volta che entri con un account la pagina chiede
  // «Avviare la connessione?», qui e sui telefoni dell'account; basta un si' da una parte. Da li' in poi il PC
  // si collega da solo. Se l'hai scollegato per sempre non lo chiede piu': si rifa' da «I tuoi PC».
  const ponte = () => { // in un riquadro si passa dalla pagina che lo contiene: il programma parla solo con quella
    try { const p = (RIQUADRO ? window.parent : window).pywebview?.api; return p?.collega_pc ? p : null; } catch { return null; }
  };
  const aspetta = (ms) => new Promise((ok) => setTimeout(ok, ms));
  // Password cambiata o «Esci da tutti»: il server non accetta piu' il codice di questo computer. Il programma lo tiene
  // ancora, e quindi si crede collegato, ma va ricollegato da qui. La frase e' quella di ws_pc (rotte_code.py).
  const daRifare = (st) => !!st?.configurato && st.stato === "errore" && /non più valido/i.test(st.messaggio || "");
  const nomeSistema = (s) => (/darwin|mac/i.test(s || "") ? "Mac" : /windows/i.test(s || "") ? (/\d/.test(s) ? s : "Windows") : s || "");
  async function elencoPc() {
    try { const r = await fetch("/api/code/pc"); return r.ok ? await r.json() : null; } catch { return null; }
  }
  // Aspetta che un PC compaia in linea (si e' collegato davvero).
  async function aspettaPc(id, secondi) {
    for (const fine = Date.now() + secondi * 1000; Date.now() < fine;) {
      const pc = (await elencoPc())?.pc?.find((x) => x.id === id);
      if (pc?.in_linea) return pc;
      await aspetta(1200);
    }
    return null;
  }
  // Collega questo computer all'account aperto. Ritorna {nome, id} oppure {errore}.
  async function collegaQuesto() {
    const p = ponte();
    try {
      if (p) {
        const st = (await p.stato_pc()) || {};
        const r = await api("/api/code/pc/codice", { json: { pc_id: st.pc_id || "" } });
        if (!r.ok) return { errore: await erroreDa(r) };
        let dopo = await p.collega_pc(location.origin, (await r.json()).codice);
        // Jack.exe di prima del 20/12/2026: conosce solo il codice senza «.p<periodo>». Si riprova con quello,
        // e appena collegato il server gli manda il codice nuovo (intanto Jack.exe si aggiorna da solo).
        if (dopo && dopo.stato === "errore" && /codice non valido/i.test(dopo.messaggio || "")) {
          const r2 = await api("/api/code/pc/codice", { json: { pc_id: st.pc_id || "", formato: "vecchio" } });
          if (!r2.ok) return { errore: await erroreDa(r2) };
          dopo = await p.collega_pc(location.origin, (await r2.json()).codice);
        }
        // La prima volta per un account lo chiede anche il programma, con una finestrella sua: li' hanno detto di no.
        if (dopo && dopo.annullato) return { errore: dopo.messaggio || "Collegamento annullato su questo computer." };
        if (dopo && !dopo.configurato) return { errore: dopo.messaggio || "Non riesco a collegare questo PC." };
        const pc = await aspettaPc(st.pc_id, 25);
        if (pc) return { nome: pc.nome, id: pc.id };
        // Il server l'ha rifiutato (es. account senza Jack Code): si dice il motivo vero, non «ci sta mettendo».
        let ora = {};
        try { ora = (await p.stato_pc()) || {}; } catch { /* resta il messaggio generico */ }
        return { errore: ora.stato === "errore" && ora.messaggio ? ora.messaggio : "Ci sta mettendo più del solito: appena è pronto lo trovi in «I tuoi PC»." };
      }
      const r = await api("/api/code/online/auto", { json: { manuale: true } });
      if (!r.ok) return { errore: await erroreDa(r) };
      const o = await r.json();
      return o.stato === "collegato" ? { nome: o.nome } : { errore: o.messaggio || "Jack online non risponde: riprova tra poco." };
    } catch { return { errore: "Non riesco a collegare questo PC: riprova tra poco." }; }
  }
  // Una domanda alla volta: mai sopra il giro delle Novità, la prima configurazione, la voce o un'altra
  // finestra, e mai mentre stai scrivendo.
  const OCCUPATO = ".novita, .conf, .voce-schermo, .cam, .foglio-selezione, .imp-foglio, .overlay-conferma, .overlay-media, .overlay-cerca, #imp"
    .split(", ").map((s) => s + ":not([hidden])").join(", ");
  let ultimoTasto = 0;
  document.addEventListener("keydown", () => { ultimoTasto = Date.now(); }, { capture: true, passive: true });
  async function quandoLibero() {
    while (document.hidden || Date.now() - ultimoTasto < 3000 || document.querySelector(OCCUPATO)) await aspetta(800);
  }

  // La scheda «Avviare la connessione?»: i due dispositivi e il filo che si accende quando si collegano.
  const LATO_PC = svg('<rect x="3" y="4" width="18" height="12" rx="2"/><line x1="8" y1="20" x2="16" y2="20"/><line x1="12" y1="16" x2="12" y2="20"/>');
  const LATO_TELEFONO = svg('<rect x="7" y="2.5" width="10" height="19" rx="2.4"/><line x1="11" y1="18.5" x2="13" y2="18.5"/>');
  function schedaConnessione({ testo, nota = "", avvia, nonOra }) {
    const ov = el("div", "overlay-conferma finestra-app filo");
    ov.innerHTML = `<div class="pannello-conferma" role="dialog" aria-modal="true" aria-labelledby="filo-titolo" tabindex="-1">
      <div class="filo-riga" aria-hidden="true"><span class="filo-lato">${LATO_TELEFONO}</span><span class="filo-punti"><i></i><i></i><i></i></span><span class="filo-lato">${LATO_PC}</span></div>
      <h3 id="filo-titolo">Avviare la connessione?</h3>
      <p class="filo-testo" aria-live="polite">${testo}</p>${nota ? `<p class="filo-nota">${nota}</p>` : ""}
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Non ora</button><button type="button" class="btn-confermo">Avvia</button></div></div>`;
    document.body.appendChild(ov);
    const titolo = ov.querySelector("h3"), corpo = ov.querySelector(".filo-testo"), azioni = ov.querySelector(".pannello-conferma-azioni");
    const ok = azioni.querySelector(".btn-confermo");
    let finita = false, inCorso = false;
    const chiudi = () => {
      if (finita) return;
      finita = true;
      document.removeEventListener("keydown", suEsc);
      ov.classList.add("esce");
      setTimeout(() => ov.remove(), 160);
    };
    const rimanda = () => { if (!inCorso && !finita) { chiudi(); nonOra(); } };
    const suEsc = (e) => { if (e.key === "Escape") rimanda(); };
    const scheda = {
      chiudi,
      aperta: () => !finita,
      occupata: () => inCorso,
      fatto(nome) {
        if (finita) return;
        inCorso = true;
        ov.classList.remove("in-corso");
        ov.classList.add("collegati");
        ov.querySelector(".filo-nota")?.remove();
        titolo.textContent = "Collegati";
        corpo.innerHTML = nome ? `In Jack Code lo trovi come <b>${esc(nome)}</b>.` : "Lo trovi in Jack Code, in «I tuoi PC».";
        azioni.hidden = true;
        setTimeout(chiudi, 2200);
      },
      async parti() {
        if (inCorso || finita) return;
        inCorso = true;
        ov.classList.add("in-corso");
        titolo.textContent = "Mi collego";
        azioni.hidden = true;
        const esito = await avvia();
        if (finita) return;
        if (!esito.errore) { scheda.fatto(esito.nome); return; }
        inCorso = false;
        ov.classList.remove("in-corso");
        titolo.textContent = "Non si è collegato";
        corpo.textContent = esito.errore;
        ok.textContent = "Riprova";
        azioni.hidden = false;
      },
    };
    document.addEventListener("keydown", suEsc);
    azioni.querySelector(".btn-annulla").addEventListener("click", rimanda);
    ok.addEventListener("click", scheda.parti);
    // Compare da sola: il fuoco va sulla scheda, non su «Avvia» (un Invio di troppo non deve collegare niente).
    setTimeout(() => ov.firstElementChild.focus({ preventScroll: true }), 30);
    return scheda;
  }

  // --- su questo computer
  const RIMANDATO = "jack_pc_rimandato"; // «Non ora»: per una settimana non si richiede
  const rimandato = () => { const x = leggi(RIMANDATO, null); return !!x && x.u === account?.username && Date.now() - x.t < 7 * 86400e3; };
  let collegamentoTentato = false;
  let idQui = ""; // l'identita' di questo computer, quando Jack e' aperto come app
  // Ci vuole sempre, anche quando il PC e' collegato da giorni: senza, Jack offriva di guardare lo schermo che hai davanti (26/12/2026).
  async function chiSono() {
    try { idQui = (await ponte()?.stato_pc?.())?.pc_id || idQui; } catch { /* il programma non risponde: resta com'era */ }
    if (idQui) window.dispatchEvent(new CustomEvent("jack-code-pc"));
  }
  async function collegaDaSolo() {
    if (RIQUADRO) return;
    const p = ponte();
    if (collegamentoTentato || !account?.jack_code || !account?.username || (!p && !account.pc_locale)) return;
    collegamentoTentato = true;
    let mio = {}, altro = false;
    if (p) {
      let st = {};
      try { st = (await p.stato_pc()) || {}; } catch { return; }
      if (st.rifiutato || !st.pc_id) return;
      altro = !!st.configurato && !daRifare(st);
      if (altro && (!st.utente || st.utente === account.username)) { // gia' collegato a questo account
        if (st.stato !== "collegato") window.jackRicollegaPc(); // o quasi: il server puo' ancora dire di no
        return;
      }
      idQui = st.pc_id;
      mio = { pc_id: st.pc_id, sistema: nomeSistema(st.sistema), host: st.host || "" };
    } else {
      // App di Jack sul PC: se e' gia' collegata si assicura che resti accesa, se no risponde «proposta».
      try {
        const r = await api("/api/code/online/auto", { json: {} });
        if (!r.ok) return;
        const o = await r.json();
        if (!o.proposta) { window.dispatchEvent(new CustomEvent("jack-pc-collegato")); return; }
        altro = !!o.configurato;
      } catch { return; }
    }
    proponiQuesto(mio, altro);
  }
  // Per due minuti guarda se il server ha detto di no a questo computer (password appena cambiata, o «Esci da tutti»: vedi
  // impostazioni.js). Se si', la domanda torna da sola, senza dover riaprire Jack.
  let guardo = false;
  window.jackRicollegaPc = async () => {
    if (guardo) return;
    guardo = true;
    let no = false;
    try {
      for (let i = 0; i < 40 && !no && ponte(); i++) {
        await aspetta(3000);
        no = daRifare(await ponte().stato_pc());
      }
    } catch { /* la finestra si sta chiudendo */ }
    guardo = false;
    if (!no) return;
    collegamentoTentato = false;
    collegaDaSolo();
  };
  async function proponiQuesto(mio, altro) {
    let scheda = null, finito = false, giri = 0;
    const collega = async () => {
      const esito = await collegaQuesto();
      if (!esito.errore) { finito = true; window.dispatchEvent(new CustomEvent("jack-pc-collegato")); }
      return esito;
    };
    const rispondi = (si) => api(`/api/code/pc/proposta/${encodeURIComponent(mio.pc_id)}`, { json: { si } }).catch(() => {});
    // Lo annuncia (cosi' la domanda esce anche sul telefono) e ascolta se da li' hanno detto di si'.
    const annuncia = async () => {
      if (finito) return;
      let stato = "";
      try {
        const r = await api("/api/code/pc/proposta", { json: mio });
        if (r.ok) { const d = await r.json(); stato = d.stato; mio.pc_id = idQui = d.pc_id; }
      } catch { /* senza rete si riprova */ }
      if (finito) return;
      if (stato === "collegato") { finito = true; scheda?.fatto(""); return; }
      if (stato === "si" && !scheda?.occupata()) {
        if (scheda?.aperta()) await scheda.parti();
        else {
          const esito = await collega();
          avviso(esito.errore || `Questo computer è collegato: si chiama ${esito.nome || "PC"}.`);
        }
        if (!finito) await rispondi(false); // non riuscito: niente tentativi a ripetizione
      }
      if (!finito) setTimeout(annuncia, ++giri < 40 ? 5000 : 20000);
    };
    annuncia();
    if (rimandato()) return;
    await quandoLibero();
    if (finito) return;
    scheda = schedaConnessione({
      testo: altro ? "Questo computer adesso è collegato a un altro account di Jack: se avvii, passa a questo."
        : "Collega questo computer al tuo account: Jack ci lavora anche quando gli scrivi dal telefono. Lo scolleghi quando vuoi.",
      avvia: collega,
      nonOra() {
        localStorage.setItem(RIMANDATO, JSON.stringify({ u: account.username, t: Date.now() }));
        if (mio.pc_id) rispondi(false);
        avviso("Va bene. Quando vuoi lo colleghi da Jack Code, in «I tuoi PC».");
      },
    });
  }

  // --- sul telefono (e sul tablet): un computer ha aperto Jack con questo account
  window.jackChiediPc = () => !COMPUTER && !!account?.jack_code; // chat.js lo chiede insieme ai promemoria
  let domandaAperta = false;
  const giaChiesti = new Set();
  async function domandaDalTelefono(pc) {
    if (COMPUTER || domandaAperta || !pc?.id || giaChiesti.has(pc.id)) return;
    domandaAperta = true;
    await quandoLibero();
    giaChiesti.add(pc.id);
    const tipo = nomeSistema(pc.sistema);
    const scheda = schedaConnessione({
      testo: `Hai aperto Jack su ${pc.host ? `<b>${esc(pc.host)}</b>` : `un computer ${esc(tipo)}`.trim()}. Collegalo: Jack ci lavora anche quando gli scrivi da qui.`,
      nota: "Non sei stato tu? Non collegarlo e cambia la password.",
      avvia: () => collegaDaLontano(pc),
      nonOra() { api(`/api/code/pc/proposta/${encodeURIComponent(pc.id)}`, { json: { si: false } }).catch(() => {}); },
    });
    // Se intanto rispondi dal computer, la domanda qui si chiude da sola.
    while (scheda.aperta()) {
      await aspetta(4000);
      if (!scheda.aperta() || scheda.occupata() || document.hidden) continue;
      const d = await elencoPc();
      if (!d || scheda.occupata()) continue;
      const fatto = (d.pc || []).find((x) => x.id === pc.id && x.in_linea);
      if (fatto) scheda.fatto(fatto.nome);
      else if (!(d.proposte || []).some((x) => x.id === pc.id && !x.rimandata)) scheda.chiudi();
    }
    domandaAperta = false;
    window.dispatchEvent(new CustomEvent("jack-pc-collegato"));
  }
  window.addEventListener("jack-pc-proposto", (e) => domandaDalTelefono(e.detail));
  // Dice di si' a un computer che aspetta, e guarda che si colleghi davvero.
  async function collegaDaLontano(pc) {
    try {
      const r = await api(`/api/code/pc/proposta/${encodeURIComponent(pc.id)}`, { json: { si: true } });
      if (!r.ok) return { errore: await erroreDa(r) };
      const fatto = await aspettaPc(pc.id, 60);
      return fatto ? { nome: fatto.nome } : { errore: "Il computer non risponde: controlla che Jack sia ancora aperto lì." };
    } catch { return { errore: "Non c'è rete: riprova tra poco." }; }
  }
  window.addEventListener("pywebviewready", () => { chiSono(); collegaDaSolo(); });
  if (ponte()) chiSono();
  btnSidebar?.addEventListener("click", () => { location.href = "/code"; });

  // ------------------------------------------------------------------ permessi (secondo la modalita') e avvisi
  // Valgono anche nella chat normale: li' Jack chiede prima di mandare una mail o cambiare qualcosa nelle app collegate.
  const listaMessaggi = () => $("messaggi");
  // Nella chat, una volta sola, e il server sa che qualcuno ce l'ha davanti (attese.js).
  const posaScheda = (riga, id) => {
    if (window.Attese) return window.Attese.posa(riga, id);
    listaMessaggi()?.appendChild(riga);
    return true;
  };
  // La domanda la scrive il server in parole semplici, mai l'AI (app/domande.py): «Aggiorno Firefox sul Portatile?». Qui, se serve, si traduce.
  const domandaDi = (p) => window.traduciModello?.(...(p.modello || [])) || p.titolo || (window.traduciTesto || String)("Posso andare avanti?");
  // Le chat da eliminare: i primi titoli e quante altre.
  const elencoChat = (d) => `<div class="cs-messaggio" dir="auto" data-no-traduci>${(Array.isArray(d.titoli) ? d.titoli : []).map((t) => esc(t)).join("\n")}</div>` +
    (Number(d.altre) > 0 ? `<div class="cs-dove"><span>… e altre ${Number(d.altre)}</span></div>` : "");
  const messaggioDi = (d) => `<div class="cs-messaggio" dir="auto" data-no-traduci>${esc(d.comando)}</div>`;
  window.addEventListener("jack-consenso", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const { tipo } = d;
    const p = d.parole || { testo: d.comando, mono: true, luogo: d.dove || d.cartella }; // un permesso di un tipo che il server non sa ancora dire
    const pericoloso = d.rischio === "pericoloso", messaggio = tipo === "messaggio", elimina = tipo === "elimina";
    // Le app collegate si riconoscono dalla loro icona vera (solo quelle di Jack, mai indirizzi esterni).
    const icona = typeof d.icona === "string" && /^\/static\/connettori\/[\w-]+\.(svg|png)(\?v=\w+)?$/.test(d.icona) ? `<img src="${esc(d.icona)}" alt="" width="15" height="15">` : "";
    const nota = tipo === "accendi" ? "Il segnale lo manda un altro tuo PC acceso in casa: ci vogliono 1-2 minuti."
      : tipo !== "schermo" ? "" : /darwin|mac/i.test(d.sistema || "") ? "Lo fermi quando vuoi con lo Stop qui."
      : "Sul PC vedi cosa fa. Lo fermi quando vuoi: con Esc sul PC, oppure con lo Stop qui.";
    // «Sempre a Ennio» c'e' solo se il server ha letto quel nome in cima alla chat (d.sempre_a): vale per quella persona, in questa chat di Jack.
    const sempre = pericoloso || d.una_volta ? "" : messaggio ? d.sempre_a && `Sempre a ${esc(String(d.sempre_a).slice(0, 24))}` : "Sempre in questa chat";
    const riga = el("div", "riga jack riga-consenso");
    const card = el("div", "code-consenso" + (pericoloso ? " pericoloso" : ""), `
      <div class="cs-testa"><span class="cs-domanda" data-no-traduci>${esc(domandaDi(p))}</span></div>
      ${pericoloso ? `<div class="cs-rischio">${esc(p.rischio || "Comando pericoloso: può cancellare o cambiare molte cose.")}</div>` : ""}
      ${d.avviso ? `<div class="cs-perche cs-avviso">${esc(d.avviso)}</div>` : ""}
      ${d.perche ? `<div class="cs-perche" dir="auto">${esc(d.perche)}</div>` : ""}
      ${nota ? `<div class="cs-perche">${nota}</div>` : elimina ? elencoChat(d) : messaggio ? messaggioDi(d)
        : p.testo ? (p.mono ? `<pre class="cs-comando" dir="ltr"><code>${esc(p.testo)}</code></pre>` : messaggioDi({ comando: p.testo })) : ""}
      ${p.luogo ? `<div class="cs-dove">${icona}<span dir="auto" data-no-traduci>${esc(p.luogo)}</span></div>` : ""}
      <div class="cs-azioni">
        <button type="button" class="btn-annulla" data-scelta="no">No</button>
        <button type="button" class="btn-confermo${pericoloso ? " btn-pericolo" : ""}" data-scelta="si">${esc(p.si || "Sì")}</button>
        ${sempre ? `<button type="button" class="cs-sempre" data-scelta="sempre">${sempre}</button>` : ""}
      </div>`);
    card.setAttribute("role", "group");
    card.setAttribute("aria-label", domandaDi(p));
    if (window.StatoChat) card.querySelector(".cs-testa").prepend(window.StatoChat.segno("serve"));
    riga.appendChild(card);
    if (!posaScheda(riga, d.id)) return; // c'e' gia' (arrivata anche dalla diretta)
    // Prima del «sì» si deve poter leggere tutto: se il testo non ci sta, lo si dice.
    requestAnimationFrame(() => {
      const testo = card.querySelector(".cs-messaggio, .cs-comando");
      if (testo && testo.scrollHeight > testo.clientHeight + 6) testo.insertAdjacentHTML("afterend", `<div class="cs-perche cs-scorri">Scorri per leggere tutto.</div>`);
    });
    card.querySelector(".cs-azioni").addEventListener("click", async (ev) => {
      const b = ev.target.closest("button[data-scelta]");
      if (!b) return;
      const scelta = b.dataset.scelta;
      card.querySelectorAll(".cs-azioni button").forEach((x) => { x.disabled = true; });
      b.classList.add("premuto");
      const r = await api("/api/code/consenso", { json: { id: d.id, scelta } });
      if (!r.ok) {
        // Senza rete, o rifiutata dal server, la scelta non vale: la scheda resta da decidere, si puo' ripremere.
        card.querySelectorAll(".cs-azioni button").forEach((x) => { x.disabled = false; });
        b.classList.remove("premuto");
        avviso(r.status ? await erroreDa(r) : "Connessione assente: la scelta non è arrivata, riprova.");
        return;
      }
      const esito = await r.json(), valido = esito.ok;
      const vale = valido ? scelta : esito.gia || "no"; // decisa intanto da un altro dispositivo: conta quella risposta
      card.classList.add("deciso", vale === "no" ? "negato" : "concesso");
      card.querySelector(".cs-azioni").innerHTML = !valido && esito.gia
        ? `<span class="cs-esito">${esito.gia === "no" ? "Hai già detto di no da un altro dispositivo." : "Hai già risposto da un altro dispositivo."}</span>`
        : !valido
        ? `<span class="cs-esito">Richiesta scaduta: non è stato fatto niente.</span>`
        : scelta === "no" ? `<span class="cs-esito">${IC.x}${messaggio ? "No: Jack non lo manda" : elimina ? "No: Jack non le elimina" : "No: Jack non lo fa"}</span>`
        : `<span class="cs-esito">${IC.spunta}${messaggio && scelta === "sempre" ? `Ok: in questa chat scrive a ${esc(String(d.sempre_a).slice(0, 24))} senza chiedertelo` : messaggio ? "Ok: Jack lo manda e controlla che arrivi" : elimina ? "Ok: Jack le elimina" : scelta === "sempre" ? "Consentito per tutta la chat" : "Consentito"}</span>`;
    });
  });
  // «Ignora autorizzazioni»: un comando pericoloso fatto senza chiedere si vede bene; uno distruttivo e' bloccato.
  window.addEventListener("jack-avvertenza", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const bloccato = d.tipo === "bloccato";
    const riga = el("div", "riga jack riga-consenso");
    if (d.tipo === "messaggio") {
      riga.appendChild(el("div", "code-avvertenza", `
      <div class="ca-testa">${IC.chat}<span>Messaggio mandato senza chiedere${d.a ? ` a <b>${esc(d.a)}</b>` : ""}</span></div>
      ${messaggioDi(d)}
      <div class="cs-dove"><span data-no-traduci>${esc([d.pc, d.app].filter(Boolean).join(" · "))}</span></div>
      <div class="ca-nota">Modalità «Ignora autorizzazioni»</div>`));
      listaMessaggi()?.appendChild(riga);
      riga.scrollIntoView({ block: "nearest", behavior: "smooth" });
      return;
    }
    riga.appendChild(el("div", "code-avvertenza" + (bloccato ? " bloccato" : ""), `
      <div class="ca-testa">${bloccato ? IC.scudo : IC.avviso}<span>${bloccato ? "Bloccato: potrebbe distruggere il sistema o cancellare tutti i tuoi file" : "Comando pericoloso eseguito senza chiedere"}</span></div>
      <pre class="cs-comando"><code>${esc(d.comando)}</code></pre>
      <div class="ca-nota">${bloccato ? "Jack non lo esegue in nessuna modalità." : `Modalità «Ignora autorizzazioni»${d.pc ? " · " + esc(d.pc) : ""}`}</div>`));
    listaMessaggi()?.appendChild(riga);
    riga.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });

  // «Accesso da lontano»: la casella per il PIN di Windows. Il PIN va solo al PC (/api/code/accesso-pc): non resta
  // nella pagina, non va nella chat ne' al modello.
  window.addEventListener("jack-accesso-pc", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const riga = el("div", "riga jack riga-consenso");
    const rimasti = Number(d.rimasti) || 0;
    const card = el("div", "code-consenso code-accesso", `
      <div class="cs-testa"><span class="cs-icona">${IC.scudo}</span><span>${d.stato === "bloccato" ? `Sblocca <b>${esc(d.pc)}</b>` : `Entra in Windows su <b>${esc(d.pc)}</b>`}</span></div>
      <div class="cs-nota">Scrivi il PIN o la password di Windows: va solo al PC. Jack non lo salva e non lo legge.${rimasti && rimasti < 3 ? ` Tentativi rimasti: ${rimasti}.` : ""}</div>
      <div class="cs-pin"><input type="password" maxlength="128" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="PIN o password" aria-label="PIN o password di Windows"></div>
      <div class="cs-azioni">
        <button type="button" class="btn-annulla" data-scelta="annulla">Annulla</button>
        <button type="button" class="btn-confermo" data-scelta="entra">Entra</button>
      </div>`);
    riga.appendChild(card);
    if (!posaScheda(riga, d.id)) return;
    const campo = card.querySelector(".cs-pin input");
    setTimeout(() => campo.focus({ preventScroll: true }), 60);
    const pulsanti = (si) => card.querySelectorAll(".cs-azioni button").forEach((x) => { x.disabled = !si; });
    const manda = async (entra) => {
      const pin = entra ? campo.value : "";
      if (entra && !pin) { campo.focus(); return; }
      campo.value = "";
      campo.disabled = true;
      pulsanti(false);
      const r = await api("/api/code/accesso-pc", { json: { id: d.id, pin } });
      if (r.status === 0) {
        campo.disabled = false;
        pulsanti(true);
        avviso("Connessione assente: il PIN non è arrivato, riscrivilo.");
        return;
      }
      const valido = r.ok && (await r.json()).ok;
      card.classList.add("deciso", entra && valido ? "concesso" : "negato");
      card.querySelector(".cs-pin")?.remove();
      card.querySelector(".cs-azioni").innerHTML = !valido
        ? `<span class="cs-esito">Richiesta scaduta: non è stato fatto niente.</span>`
        : entra ? `<span class="cs-esito">${IC.spunta}Mandato al PC: Jack ti dice qui se è entrato</span>`
        : `<span class="cs-esito">${IC.x}Annullato</span>`;
    };
    card.querySelector(".cs-azioni").addEventListener("click", (ev) => {
      const b = ev.target.closest("button[data-scelta]");
      if (b && !b.disabled) manda(b.dataset.scelta === "entra");
    });
    campo.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") { ev.preventDefault(); if (!campo.disabled) manda(true); }
    });
  });

  // ------------------------------------------------------------------ la memoria delle pagine in prova
  // Una pagina isolata non puo' tenere niente: al posto di localStorage trova _MEMORIA (app/pubblicate.py), e i suoi dati li tiene chi ce l'ha in
  // cornice. Qui, per «Avvia» (code.js) e per l'anteprima sul PC; in una scheda sua, static/app-online.js. Una voce per progetto, che dura finche'
  // questa scheda resta aperta, anche se Jack si ricarica: una prova cambia di continuo, e riaprendola si riparte puliti.
  // Ascolta solo quel riquadro. Quella che ritorna dice di chi e' la pagina che ci va, e come comincia il suo indirizzo.
  window.tieniRicordi = (cornice) => {
    let mia = "", suo = "", dati = new Map(), tra = 0, aperta = false;
    const leggi = () => { try { return new Map(JSON.parse(sessionStorage.getItem(mia).slice(13))); } catch { return null; } };
    const scrivi = () => {
      clearTimeout(tra);
      tra = 0;
      try { sessionStorage.setItem(mia, Date.now() + JSON.stringify([...dati])); } catch {
        try { sessionStorage.removeItem(mia); } catch { /* idem */ } // non c'e' posto: restano qui finche' non si passa a un altro progetto
      }
    };
    window.addEventListener("message", (e) => {
      const d = mia && e.source === cornice.contentWindow && e.data;
      if (!d) return;
      if (typeof d.ricordi === "string" && d.ricordi.startsWith(suo)) {
        if (tra) scrivi();
        dati = leggi() || dati;
        aperta = true;
        e.source.postMessage({ ricordi: [...dati] }, "*");
      } else if (aperta && Array.isArray(d.ricorda) && typeof d.ricorda[0] === "string" && (d.ricorda[1] === null || typeof d.ricorda[1] === "string")) {
        const [k, v] = d.ricorda;
        if (v === null) dati.delete(k); else dati.set(k, v);
        tra = tra || setTimeout(scrivi, 200); // un gioco puo' salvare a ogni passo: si scrive ogni tanto, e Jack resta fluido
      }
    });
    return (progetto, indirizzo) => {
      if (mia !== "jack-prova:" + progetto) {
        if (tra) scrivi();
        mia = "jack-prova:" + progetto;
        dati = leggi() || new Map();
        aperta = false; // scrive solo chi ha chiesto i dati di questo: la pagina del progetto di prima, se c'e' ancora, no
      }
      suo = indirizzo;
    };
  };

  if (!APP_CODE) {
    if (typeof statoAccount !== "undefined" && statoAccount?.username) aggiornaAccount(statoAccount);
    window.JackCode = { apriHome: () => { location.href = "/code"; } };
    return;
  }

  // =================================================================== da qui: l'app Jack Code
  let pcs = [];            // [{id, nome, acceso, questo, sistema, pausa, in_linea, da_ricollegare, torna}]
  let inAttesa = [];       // computer con Jack aperto che aspettano «Avviare la connessione?»
  let programma = null;    // dentro Jack.exe: che cosa sa di questo computer (ponte().stato_pc)
  let rifaccio = "";       // il PC che si sta ricollegando adesso, dopo un tocco
  let locale = false;      // il server e' questo PC (app di Jack sul computer)
  let online = null;       // app sul PC: collegamento a Jack online
  let home = false;
  let creando = false;
  let sessione = null;     // {id, nome, luogo} della sessione aperta, se e' su un PC
  let timerStato = 0;
  let pcScelto = localStorage.getItem("jack_code_pc") || "";
  // La cartella e' facoltativa: di base «Nessuna cartella». Se la scegli vale solo per la prossima
  // sessione (non resta appiccicata alle volte dopo).
  let temporanea = false;                             // la prossima sessione lavora su una copia (temporanee.js)
  let cartellaScelta = null;                          // {pc, cartella}
  let recenti = leggi("jack_code_recenti", []);      // [{pc, cartella}]
  const chiusi = new Set(leggi("jack_code_chiusi", []));  // gruppi del menu chiusi

  const benvenuto = $("benvenuto");
  const barra = document.querySelector(".barra-inferiore");
  const form = $("form-invio");
  const input = $("input-messaggio");
  const messaggi = $("messaggi");
  if (!benvenuto || !barra || !form || !input) return;
  const segnaposto = input.placeholder;

  // Le scritte di Jack Code al posto di quelle della chat.
  const etichetta = $("btn-nuova-chat")?.querySelector("span");
  if (etichetta) etichetta.textContent = "Nuova sessione";
  $("btn-nuova-chat-header")?.setAttribute("title", "Nuova sessione");
  const marchioTesta = document.querySelector("header .marchio");
  if (marchioTesta) marchioTesta.textContent = "Jack Code";
  $("cerca-input")?.setAttribute("placeholder", "Cerca nelle sessioni e nelle chat…");

  // ------------------------------------------------------------------ pezzi della schermata
  const testa = el("div", "code-testa", `<div class="code-orbite" aria-hidden="true"><span></span><span><i><b></b></i></span></div>
    <div class="code-nome">Jack Code</div>
    <div class="code-sotto">Jack lavora sui file del tuo computer: legge, modifica e prova. Tu guardi e decidi.</div>`);
  benvenuto.appendChild(testa);
  // Attorno alla casella passano due orbite; un pianeta ne percorre una in un minuto, e solo finche' si vede (giraSeSiVede, moto.js).
  const pianeta = testa.querySelector(".code-orbite i"); // grande come l'orbita: spostarlo di meta' della sua misura vuol dire stare sulla linea
  if (!senzaMoto()) giraSeSiVede(pianeta, [pianeta.animate?.(Array.from({ length: 73 }, (_, k) => {
    const t = Math.PI * (0.62 + k / 36); // parte in basso a sinistra: li' si vede anche dove l'orbita esce dal foglio (stile-piani-code.css)
    return { transform: `translate(${(50 * Math.cos(t)).toFixed(2)}%, ${(50 * Math.sin(t)).toFixed(2)}%)` };
  }), { duration: 60000, iterations: Infinity })]);
  const luogoEl = el("div", "code-luogo");
  luogoEl.id = "code-luogo";
  luogoEl.hidden = true;
  form.after(luogoEl); // attaccato sotto la casella: ne esce come una vaschetta
  const pill = el("button", "code-pill");
  pill.type = "button";
  pill.hidden = true;
  ($("pill-protetta") || marchioTesta)?.after(pill);

  // ------------------------------------------------------------------ modalita' di autorizzazione (come Claude Code)
  // Il pulsante nella casella: decide cosa Jack fa da solo e cosa ti chiede. Maiusc+Tab la cambia al volo.
  const MODI = [
    { id: "auto", nome: "Auto", testo: "Fa subito quello che gli chiedi sul PC. Ti chiede il permesso prima di mandare un messaggio, di usare un comando insolito o di fare una cosa rischiosa. Blocca le cose distruttive.", icona: IC.lampo },
    { id: "manuale", nome: "Manuale", testo: "Ti chiede conferma prima di modificare i file e prima di quasi ogni comando.", icona: IC.mano },
    { id: "accetta", nome: "Accetta modifiche", testo: "Crea, modifica ed elimina i file della sessione senza chiedere; per i comandi chiede.", icona: IC.matita },
    { id: "piano", nome: "Pianificazione", testo: "Esplora e ti presenta un piano: non cambia niente finché non lo approvi.", icona: IC.piano },
    { id: "ignora", nome: "Ignora autorizzazioni", testo: "Esegue tutto senza chiedere, anche i comandi pericolosi. Ti avvisa quando lo fa.", icona: IC.avviso, pericolo: true },
  ];
  // «Ignora autorizzazioni» non si ricorda: vale per la sessione in cui la accendi (accesa dalla schermata
  // iniziale, per la sessione che apri da li'). Riaprendo Jack o cambiando sessione si torna alla modalita' di prima.
  const modoSalvato = localStorage.getItem("jack_code_modo");
  if (modoSalvato === "ignora") localStorage.removeItem("jack_code_modo"); // salvata dalle versioni di prima
  let modoCode = MODI.some((m) => m.id === modoSalvato && !m.pericolo) ? modoSalvato : "auto";
  let modoPrimaDelPiano = modoCode === "piano" ? "auto" : modoCode;
  let modoPrimaDiIgnora = modoCode;
  let sessioneIgnora = "";
  let modoInviato = "";
  const btnModo = el("button", "code-modo");
  btnModo.type = "button";
  btnModo.setAttribute("aria-haspopup", "menu");
  form.querySelector(".piu-wrap")?.after(btnModo);
  function disegnaModo() {
    const m = MODI.find((x) => x.id === modoCode);
    btnModo.dataset.modo = m.id;
    btnModo.innerHTML = `${m.icona}<span>${esc(m.nome)}</span>${IC.giu}`;
    btnModo.title = `${m.nome}: ${m.testo}`;
    btnModo.setAttribute("aria-label", `Modalità: ${m.nome}`);
  }
  async function scegliModo(id) {
    if (id === modoCode) return true;
    if (id === "ignora" && !(await window.chiediConferma({
      titolo: "Ignorare le autorizzazioni?",
      testo: "Jack eseguirà ogni comando senza chiederti niente, anche quelli che cancellano file, installano programmi o cambiano il PC. Restano bloccati solo quelli che distruggerebbero il sistema o cancellerebbero tutta la tua cartella utente.\nUsala solo se sai cosa stai facendo.",
      ok: "Attiva", pericolo: true,
    }))) return false;
    if (id === "piano") modoPrimaDelPiano = modoCode;
    if (id === "ignora") { modoPrimaDiIgnora = modoCode; sessioneIgnora = conversazioneAttivaId || ""; }
    modoCode = id;
    if (id !== "ignora") localStorage.setItem("jack_code_modo", id);
    disegnaModo();
    btnModo.classList.remove("cambiato"); void btnModo.offsetWidth; btnModo.classList.add("cambiato");
    return true;
  }
  // Chiamata quando cambia la sessione aperta, e subito prima di ogni invio.
  function controllaIgnora() {
    if (modoCode !== "ignora") return;
    const qui = conversazioneAttivaId || "";
    if (!sessioneIgnora) { sessioneIgnora = qui; return; }
    if (qui === sessioneIgnora) return;
    modoCode = modoPrimaDiIgnora;
    sessioneIgnora = "";
    disegnaModo();
    avviso("«Ignora autorizzazioni» vale solo per la sessione in cui l'hai accesa: qui Jack torna alla modalità di prima.");
  }
  window.addEventListener("jack-progetto", controllaIgnora);
  const fuoriMenuModi = (e) => { if (!e.target.closest("#code-menu-modi, .code-modo")) chiudiMenuModi(); };
  const escMenuModi = (e) => { if (e.key === "Escape") { chiudiMenuModi(); btnModo.focus(); } };
  function chiudiMenuModi() {
    const m = $("code-menu-modi");
    if (m) { m.classList.add("esce"); m._velo?.classList.add("esce"); setTimeout(() => { m.remove(); m._velo?.remove(); }, m._velo ? 210 : 140); m.id = ""; }
    btnModo.classList.remove("aperto");
    document.removeEventListener("pointerdown", fuoriMenuModi);
    document.removeEventListener("keydown", escMenuModi);
  }
  function menuModi() {
    if ($("code-menu-modi")) { chiudiMenuModi(); return; }
    const m = el("div", "code-menu-modi");
    m.id = "code-menu-modi";
    m.setAttribute("role", "menu");
    m.innerHTML = `<div class="cmm-titolo">${IC.scudo}<span>Cosa può fare Jack da solo</span></div>` + MODI.map((x) => `
      <button type="button" class="cmm-voce${x.id === modoCode ? " scelta" : ""}" data-modo="${x.id}" role="menuitemradio" aria-checked="${x.id === modoCode}">
        <span class="cmm-icona">${x.icona}</span><span class="cmm-testi"><b>${esc(x.nome)}</b><small>${esc(x.testo)}</small></span>
        <span class="cmm-spunta">${IC.spunta}</span></button>`).join("")
      + (COMPUTER ? `<div class="cmm-nota"><kbd>Maiusc</kbd> + <kbd>Tab</kbd> nella casella per cambiare al volo</div>` : "");
    if (mobile()) { // telefono: sale dal basso come gli altri menu (stile-code-extra.css)
      m._velo = el("div", "menu-velo code-velo-modi");
      document.body.appendChild(m._velo);
    }
    document.body.appendChild(m);
    const r = btnModo.getBoundingClientRect();
    const largoPagina = document.documentElement.clientWidth;
    const largo = Math.min(360, largoPagina - 16);
    m.style.width = largo + "px";
    m.style.left = Math.max(8, Math.min(r.left, largoPagina - largo - 8)) + "px";
    // Sopra il pulsante; se sopra non c'e' posto (casella in mezzo alla pagina), sotto.
    const alto = m.offsetHeight, sopra = r.top - 16, sotto = window.innerHeight - r.bottom - 16;
    if (alto <= sopra || sopra >= sotto) {
      m.style.bottom = window.innerHeight - r.top + 8 + "px";
      m.style.maxHeight = sopra + "px";
    } else {
      m.style.top = r.bottom + 8 + "px";
      m.style.maxHeight = sotto + "px";
      m.classList.add("sotto");
    }
    btnModo.classList.add("aperto");
    m.addEventListener("click", async (e) => {
      const b = e.target.closest(".cmm-voce");
      if (!b) return;
      chiudiMenuModi();
      if (await scegliModo(b.dataset.modo) && !mobile()) input.focus();
    });
    setTimeout(() => document.addEventListener("pointerdown", fuoriMenuModi), 0);
    document.addEventListener("keydown", escMenuModi);
    m.querySelector(".cmm-voce.scelta")?.focus({ preventScroll: true });
  }
  btnModo.addEventListener("click", (e) => { e.stopPropagation(); menuModi(); });
  // Con l'editor aperto la casella si stringe: allora del pulsante resta solo l'icona.
  new ResizeObserver(([v]) => btnModo.classList.toggle("stretto", v.contentRect.width < 520)).observe(form);
  input.addEventListener("keydown", (e) => {
    if (e.key !== "Tab" || !e.shiftKey || e.ctrlKey || e.altKey || e.metaKey) return;
    e.preventDefault();
    // Maiusc+Tab gira tra le modalita'; «Ignora» si sceglie solo dal menu (con l'avviso).
    const giro = MODI.filter((x) => !x.pericolo);
    const i = giro.findIndex((x) => x.id === modoCode);
    scegliModo(giro[(i + 1) % giro.length].id);
  });
  // Il piano si approva con un tocco: si passa alla modalita' di prima e Jack procede.
  form.addEventListener("submit", () => { controllaIgnora(); modoInviato = modoCode; $("code-piano-ok")?.remove(); }, true);
  window.addEventListener("jack-risposta", () => {
    if (modoInviato !== "piano" || modoCode !== "piano") return;
    $("code-piano-ok")?.remove();
    const dopo = MODI.find((x) => x.id === (modoPrimaDelPiano === "piano" ? "auto" : modoPrimaDelPiano)) || MODI[0];
    const riga = el("div", "riga jack code-piano", `<div class="cp-scheda">
      <div class="cp-testa"><span class="cp-icona">${IC.piano}</span><span><b>Approvi il piano?</b><small>Jack procede in modalità «${esc(dopo.nome)}».</small></span></div>
      <div class="cp-azioni"><button type="button" class="btn-confermo" data-va="${dopo.id}">${IC.spunta}<span>Sì, procedi</span></button>
        <button type="button" class="btn-annulla" data-va="manuale">Sì, ma chiedimi prima</button>
        <button type="button" class="btn-annulla cp-ancora" data-va="">Continua a pianificare</button></div></div>`);
    riga.id = "code-piano-ok";
    messaggi.appendChild(riga);
    riga.scrollIntoView({ block: "nearest", behavior: "smooth" });
    riga.addEventListener("click", async (e) => {
      const b = e.target.closest("button[data-va]");
      if (!b) return;
      riga.classList.add("esce");
      setTimeout(() => riga.remove(), 160);
      if (!b.dataset.va) { input.focus(); return; }
      await scegliModo(b.dataset.va);
      input.value = "Il piano va bene: procedi.";
      input.dispatchEvent(new Event("input"));
      form.requestSubmit();
    });
  });
  disegnaModo();

  const salvaScelte = () => {
    localStorage.setItem("jack_code_pc", pcScelto);
    localStorage.setItem("jack_code_recenti", JSON.stringify(recenti.slice(0, 12)));
  };

  // Su quale PC si lavora: quello scelto, se e' acceso; se no questo computer o il primo acceso;
  // se nessuno e' acceso, nel browser (i file stanno su Jack). Cosi' si scrive e si invia e basta.
  function luogoAttuale() {
    if (pcScelto === "browser") return { id: "browser" };
    const scelto = pcs.find((p) => p.id === pcScelto && (p.acceso || p.torna)); // sta rientrando: il server lo aspetta
    return scelto || pcs.find((p) => p.questo) || pcs.find((p) => p.acceso) || pcs.find((p) => p.id === idQui && sta(p) === "torna") || { id: "browser" };
  }
  const cartellaDi = (l) => (cartellaScelta && cartellaScelta.pc === l.id ? cartellaScelta.cartella : "");

  // ------------------------------------------------------------------ PC: elenco e stato
  window.addEventListener("jack-pc-collegato", () => caricaPc());
  window.addEventListener("pywebviewready", () => caricaPc());
  // Come sta un PC, per chi lo guarda: acceso | pausa | rifare | torna | spento.
  // «rifare»: il suo codice non vale piu' (password cambiata, «Esci da tutti») o Jack e' aperto li' e chiede di collegarsi: puo' anche
  // essere acceso, ma aspetta un tocco. «torna»: rientra da solo in pochi secondi. Il computer su cui sei non e' MAI spento.
  const chiede = (p) => inAttesa.find((x) => x.id === p.id);
  function sta(p) {
    if (p.acceso) return "acceso";
    if (rifaccio === p.id) return "torna";
    const qui = p.id === idQui ? programma : null;
    const vale = qui?.configurato && !daRifare(qui) && (!qui.utente || qui.utente === account?.username);
    if (p.da_ricollegare || chiede(p) || (qui && !vale)) return "rifare";
    return p.pausa ? "pausa" : p.torna || qui ? "torna" : "spento";
  }
  const daToccare = (p) => ["pausa", "rifare"].includes(sta(p));
  function mostraPc() {
    if (home) disegnaLuogo();
    if (sessione) disegnaPill();
    window.dispatchEvent(new CustomEvent("jack-code-pc", { detail: pcs }));
  }
  // Con piu' riquadri aperti il giro di controllo e' uno solo per tutti: la pagina che li contiene lo chiede e lo passa.
  async function caricaPc(diGiro = false) {
    try {
      const [d, st] = await Promise.all([riquadri()?.unaVolta("/api/code/pc", diGiro === true ? 14000 : 0) ?? elencoPc(),
        ponte()?.stato_pc().catch(() => null)]);
      if (st) { programma = st; idQui = st.pc_id || idQui; }
      if (!d) return;
      pcs = d.pc || [];
      inAttesa = d.proposte || [];
      locale = !!d.locale;
      online = d.online || null;
    } catch { return; }
    mostraPc();
    pcTornato();
    const nuovo = inAttesa.find((x) => !x.rimandata);
    if (nuovo) domandaDalTelefono(nuovo);
  }
  function sorveglia() {
    clearInterval(timerStato);
    if (home || sessione) timerStato = setInterval(() => { if (!document.hidden) caricaPc(true); }, 15000);
  }

  // ------------------------------------------------------------------ il menu: sessioni per cartella
  function quando(iso) {
    const t = Date.parse(iso || "");
    if (!t) return "";
    const s = (Date.now() - t) / 1000;
    if (s < 60) return "ora";
    if (s < 3600) return `${Math.floor(s / 60)} min`;
    if (s < 86400) return `${Math.floor(s / 3600)} h`;
    if (s < 172800) return "ieri";
    if (s < 604800) return `${Math.floor(s / 86400)} g`;
    return new Date(t).toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "short" });
  }

  // Che cos'e' una sessione (dal server): "sessione" (nessuna cartella), "progetto", "cartella".
  const tipoCode = (p) => p.code || (p.luogo ? (p.luogo.tipo || "cartella") : "sessione");

  // Aperta e ancora mai usata: nel menu comparira' col primo messaggio, il primo file o il primo comando.
  const appenaAperta = (c) => c.id === conversazioneAttivaId && numMessaggi === 0 && !inviandoOra && !chatUsata(c);

  // Il menu di Code, come quello della chat ma senza blocchi: «Nessuna cartella» (le sessioni
  // normali), poi le cartelle scelte da te, poi i Progetti.
  window.disegnaMenuCode = function (nav) {
    const tutte = typeof conversazioni !== "undefined" ? conversazioni : [];
    const libere = [], cartelleG = [], progettiG = [];
    for (const p of (typeof progetti !== "undefined" ? progetti : [])) {
      if (p.tipo !== "codice" || p.locked || p.nascosto || p.temporaneo) continue;
      const chat = tutte.filter((c) => c.project_id === p.id && !c.archived && !c.nascosta && !appenaAperta(c) && !window.JackFinestre?.vuota(c.id));
      chat.sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
      const tipo = tipoCode(p);
      if (tipo === "progetto") progettiG.push({ p, chat });
      else if (!chat.length) continue;
      else if (tipo === "cartella") cartelleG.push({ p, chat });
      else libere.push(...chat);
    }
    const temporanee = tutte.filter((c) => c.temporanea && chatDiCodice(c) && !appenaAperta(c));
    if (temporanee.length) {
      const s = el("div", "sezione-lista temporanee", '<div class="sezione-titolo">Temporanee</div>');
      s.append(...temporanee.map((c) => nodoConv(c)));
      nav.appendChild(s);
    }
    const recente = (g) => String(g.chat[0]?.updated_at || "");
    cartelleG.sort((a, b) => recente(b).localeCompare(recente(a)));
    progettiG.sort((a, b) => recente(b).localeCompare(recente(a)) || String(a.p.name).localeCompare(String(b.p.name)));
    libere.sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));

    const conOra = (c) => {
      const n = nodoConv(c);
      n.querySelector(".azioni-conversazione")?.before(el("span", "code-quando", esc(quando(c.updated_at))));
      return n;
    };

    const gruppo = (g, nome, sotto, icona, titolo, tipNuova) => {
      const { p, chat } = g;
      const attivo = chat.some((c) => c.id === conversazioneAttivaId);
      const chiuso = chiusi.has(p.id) && !attivo;
      const box = el("div", "code-gruppo" + (chiuso ? " chiuso" : ""));
      const t = el("div", "code-gruppo-testa", `${IC.giu}${icona}<span class="code-gruppo-nome">${esc(nome)}</span>
        <span class="code-gruppo-pc">${esc(sotto)}</span>`);
      t.setAttribute("role", "button");
      t.tabIndex = 0;
      if (titolo) t.title = titolo;
      const nuova = el("button", "icona-azione code-gruppo-nuova", IC.piu);
      nuova.type = "button";
      nuova.dataset.tip = tipNuova;
      nuova.addEventListener("click", (e) => { e.stopPropagation(); nuovaInCartella(p); });
      t.appendChild(nuova);
      const gira = () => {
        if (chiusi.has(p.id)) chiusi.delete(p.id); else chiusi.add(p.id);
        localStorage.setItem("jack_code_chiusi", JSON.stringify([...chiusi]));
        box.classList.toggle("chiuso", chiusi.has(p.id));
      };
      t.addEventListener("click", gira);
      t.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); gira(); } });
      const corpo = el("div", "code-gruppo-sessioni");
      for (const c of chat) corpo.appendChild(conOra(c));
      if (!chat.length) corpo.appendChild(el("div", "lista-vuota code-gruppo-vuoto", "Ancora nessuna sessione"));
      box.append(t, corpo);
      return box;
    };


    // Come nella chat: in alto «Progetti», poi le cartelle, poi «Nessuna cartella»; i titoli
    // si chiudono toccandoli (freccia) e il + accanto crea un progetto o una sessione nuova.
    const doveSta = (p) => (p.luogo ? p.luogo.pc_nome || "PC" : "Nel browser");
    const posti = new Set(progettiG.map((g) => doveSta(g.p))); // il nome dello stesso PC accanto a ogni progetto non dice niente
    const nodiP = progettiG.map((g) => gruppo(g, g.p.name, posti.size > 1 ? doveSta(g.p) : "", IC.cartella, "", "Nuova sessione nel progetto"));
    if (!progettiG.length) {
      const nuovo = el("button", "voce-fondo-progetti", `${IC.piu}<span>Nuovo progetto</span>`);
      nuovo.type = "button";
      nuovo.addEventListener("click", nuovoProgettoCode);
      nodiP.push(nuovo);
    }
    const sp = sezioneApribile("Progetti", "jack_code_sez_progetti", "Nuovo progetto", nuovoProgettoCode, nodiP);
    sp.classList.add("code-sessioni");
    nav.appendChild(sp);

    if (cartelleG.length) {
      const s = sezioneApribile("Cartelle", "jack_code_sez_cartelle", "Nuova sessione", () => nuovaDaMenu(null),
        cartelleG.map((g) => gruppo(g, nomeCartella(g.p.luogo.cartella), g.p.luogo.pc_nome || "PC", IC.cartella, g.p.luogo.cartella, "Nuova sessione in questa cartella")));
      s.classList.add("code-sessioni");
      nav.appendChild(s);
    }

    const nodiL = libere.map(conOra);
    if (!libere.length) {
      const nuova = el("button", "voce-fondo-progetti", `${IC.piu}<span>Nuova sessione</span>`);
      nuova.type = "button";
      nuova.addEventListener("click", () => nuovaDaMenu(null));
      nodiL.push(nuova);
    }
    const sez = sezioneApribile("Nessuna cartella", "jack_code_sez_libere", "Nuova sessione", () => nuovaDaMenu(null), nodiL);
    sez.classList.add("code-sessioni");
    nav.appendChild(sez);
  };

  function nuovoProgettoCode() {
    const l = luogoAttuale();
    const f = finestra("code-nuovo-progetto", `
      <h3>Nuovo progetto</h3>
      <p class="code-f-sotto">Più sessioni sugli stessi file. ${l.id === "browser" ? "I file stanno su Jack." : `I file stanno su <b>${esc(l.nome)}</b>, nello spazio di Jack Code.`}</p>
      <input type="text" class="campo-pieno" maxlength="60" placeholder="Nome del progetto" autocomplete="off">
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="button" class="btn-confermo">Crea</button></div>`);
    const campo = f.pan.querySelector("input");
    const ok = f.pan.querySelector(".btn-confermo");
    f.pan.querySelector(".btn-annulla").addEventListener("click", f.chiudi);
    const vai = async () => {
      const nome = campo.value.trim();
      if (!nome) { campo.focus(); return; }
      ok.disabled = true;
      const r = await api("/api/code/sessioni", { json: { pc: l.id, progetto: nome } });
      ok.disabled = false;
      if (!r.ok) { avviso(await erroreDa(r)); return; }
      const p = await r.json();
      if (p.avviso) avviso(p.avviso);
      f.chiudi();
      chiusi.delete(p.id);
      await ricaricaElenco();
      nuovaInCartella(p);
    };
    ok.addEventListener("click", vai);
    campo.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); vai(); } });
    setTimeout(() => campo.focus(), 30);
  }

  function nuovaInCartella(p) {
    if (window.JackFinestre?.nuovaIn(p)) return; // stai usando un altro riquadro: nasce li'
    if (p.luogo && (p.luogo.tipo || "cartella") === "cartella") {
      pcScelto = p.luogo.pc;
      cartellaScelta = { pc: p.luogo.pc, cartella: p.luogo.cartella };
      salvaScelte();
      if (isMobile()) chiudiSidebar();
      apriHome();
    } else {
      // Un progetto (sul PC o nel browser): una sessione nuova dentro, con gli stessi file.
      if (isMobile()) chiudiSidebar();
      esciHome();
      nuovaConversazione(p.id);
    }
  }

  // Su che cosa e' aperto Jack: il riquadro «Collega» spiega la cosa giusta (Mac, Windows, Linux o telefono).
  function dispositivo() {
    const ua = navigator.userAgent;
    if (/iPhone|iPad|iPod|Android/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return "telefono";
    if (/Macintosh|Mac OS X/.test(ua)) return "mac";
    if (/Windows/.test(ua)) return "windows";
    if (/Linux/.test(ua) && !/CrOS/.test(ua)) return "linux";
    return "altro";
  }
  // I Mac con Intel (prima del 2020) si riconoscono dalla scheda grafica, quando il browser la dice.
  let intel = null;
  function macConIntel() {
    if (intel !== null) return intel;
    intel = false;
    try {
      const gl = document.createElement("canvas").getContext("webgl");
      const info = gl && gl.getExtension("WEBGL_debug_renderer_info");
      intel = !!info && /Intel|AMD|Radeon|NVIDIA/i.test(String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL) || ""));
    } catch { intel = false; }
    return intel;
  }
  function etichettaCollega() {
    const dove = dispositivo();
    return dove === "mac" ? "Collega questo Mac" : dove === "windows" || dove === "linux" ? "Collega questo PC" : "Collega un computer";
  }

  // ------------------------------------------------------------------ barra sotto la casella
  function disegnaLuogo() {
    const l = luogoAttuale();
    luogoEl.innerHTML = "";
    const chipPc = el("button", "code-chip");
    chipPc.type = "button";
    chipPc.dataset.chip = "pc"; // i nomi per la guida (guida_pulsanti.py): l'ordine cambia, con un PC e senza
    if (l.id === "browser") {
      chipPc.innerHTML = `${IC.browser}<span>Nel browser</span>${IC.giu}`;
      chipPc.dataset.tip = "I file stanno su Jack e li provi con «Avvia»";
    } else {
      chipPc.innerHTML = `${puntoPc(l)}${IC.pc}<span>${esc(l.nome)}</span>${IC.giu}`;
      chipPc.dataset.tip = l.acceso ? `${l.nome} è collegato` : perche(l);
    }
    chipPc.addEventListener("click", () => menuPc(chipPc));
    luogoEl.appendChild(chipPc);
    if (l.id !== "browser") {
      const c = cartellaDi(l);
      const chipC = el("button", "code-chip" + (c ? "" : " code-chip-tenue"));
      chipC.type = "button";
      chipC.dataset.chip = "cartella";
      chipC.innerHTML = `${IC.cartella}<span>${c ? esc(nomeCartella(c)) : "Nessuna cartella"}</span>${IC.giu}`;
      chipC.dataset.tip = c || "Facoltativa: Jack tiene i file della sessione in uno spazio suo. Tocca per lavorare in una tua cartella.";
      chipC.addEventListener("click", () => {
        if (!c) { sceltaCartella(l); return; }
        const r = chipC.getBoundingClientRect();
        mostraMenu(r.left, r.bottom + 6, [
          { icona: IC.cartella, testo: "Cambia cartella", azione: () => sceltaCartella(l) },
          { icona: IC.x, testo: "Nessuna cartella", azione: () => { cartellaScelta = null; disegnaLuogo(); } },
        ]);
      });
      luogoEl.appendChild(chipC);
    }
    if (!puoCopia()) temporanea = false;
    const chipT = el("button", "code-chip code-chip-prova" + (temporanea ? " da-scegliere" : " code-chip-tenue"), `${window.JackTemporanee.icona}<span>Temporanea</span>`);
    chipT.type = "button";
    chipT.setAttribute("aria-label", "Temporanea"); // sul telefono la scritta non ci sta
    chipT.setAttribute("aria-pressed", String(temporanea));
    chipT.dataset.tip = "Prova su una copia"; // corto: un suggerimento lungo sul telefono allarga la pagina
    chipT.addEventListener("click", () => {
      temporanea = !temporanea;
      if (temporanea) avviso("Jack lavora su una copia: alla fine applichi le modifiche o butti via tutto");
      disegnaLuogo();
      input.focus();
    });
    chipT.hidden = !puoCopia();
    luogoEl.appendChild(chipT);
    window.JackTemporanee.vesti();
    const fermo = pcs.find((p) => p.id !== l.id && (rifaccio ? p.id === rifaccio : daToccare(p)));
    if (fermo) {
      const b = el("button", "code-chip code-chip-tenue", rifaccio ? `${puntoPc(fermo)}<span>Mi collego</span>` : `${IC.ricarica}<span>Ricollega ${esc(fermo.nome)}</span>`);
      b.type = "button";
      b.disabled = !!rifaccio;
      if (!rifaccio) b.dataset.tip = perche(fermo);
      b.addEventListener("click", async () => { b.disabled = true; if (!(await ricollega(fermo)) && home) disegnaLuogo(); });
      luogoEl.appendChild(b);
    }
    if (!pcs.some((p) => !p.questo) && !(locale && online?.configurato)) {
      const collega = el("button", "code-chip code-chip-tenue", `${IC.piu}<span>${locale ? "Collega al telefono" : etichettaCollega()}</span>`);
      collega.type = "button";
      collega.dataset.chip = "collega";
      collega.addEventListener("click", apriCollega);
      luogoEl.appendChild(collega);
    }
  }

  function menuPc(ancora) {
    const voci = pcs.map((p) => ({
      icona: puntoPc(p),
      testo: daToccare(p) ? `Ricollega ${p.nome}` : sta(p) === "spento" ? `${p.nome} · spento` : p.nome,
      azione: async () => {
        if (daToccare(p)) { if (await ricollega(p)) { pcScelto = p.id; salvaScelte(); disegnaLuogo(); } return; }
        if (!p.acceso) { avviso(perche(p, true)); return; }
        pcScelto = p.id; salvaScelte(); disegnaLuogo();
      },
      id: p.id,
    }));
    voci.push({ icona: IC.browser, testo: "Nel browser (senza PC)", azione: () => { pcScelto = "browser"; salvaScelte(); disegnaLuogo(); }, id: "browser" });
    voci.push({ separatore: true });
    voci.push({ icona: IC.piu, testo: pcs.some((p) => !p.questo) ? "Collega o gestisci i PC" : (locale ? "Questo PC e il telefono" : etichettaCollega()), azione: apriCollega });
    const r = ancora.getBoundingClientRect();
    mostraMenu(r.left, r.bottom + 6, voci);
    const menu = $("menu-contestuale");
    const attuale = luogoAttuale().id;
    menu?.querySelectorAll(".voce-menu").forEach((b, i) => { if (voci[i]?.id === attuale) b.classList.add("code-scelta"); });
    // Sotto la casella al centro c'e' spazio; se il menu esce dallo schermo va sopra.
    if (menu) {
      const m = menu.getBoundingClientRect();
      if (r.bottom + 6 + m.height > window.innerHeight - 8) menu.style.top = Math.max(8, r.top - m.height - 6) + "px";
    }
  }

  // ------------------------------------------------------------------ scelta della cartella
  function finestra(classe, html, allaChiusura = null) {
    const ov = el("div", "overlay-conferma code-finestra-sfondo");
    const pan = el("div", "pannello-conferma pannello-largo " + classe, html);
    ov.appendChild(pan);
    document.body.appendChild(ov);
    const chiudi = () => { ov.remove(); document.removeEventListener("keydown", esc_); allaChiusura?.(); };
    // Con due finestre una sull'altra Esc chiude solo quella davanti.
    const esc_ = (e) => { if (e.key === "Escape" && [...document.querySelectorAll(".overlay-conferma:not([hidden]):not(.esce)")].pop() === ov) { e.stopImmediatePropagation(); chiudi(); } };
    document.addEventListener("keydown", esc_);
    ov.addEventListener("mousedown", (e) => { if (e.target === ov) chiudi(); });
    return { ov, pan, chiudi };
  }

  function sceltaCartella(pc) {
    if (!pc.acceso) { avviso(sta(pc) === "spento" ? `${pc.nome} è spento: accendilo e apri Jack, poi scegli la cartella.` : perche(pc, true)); return; }
    const f = finestra("code-cartelle", `
      <h3>Lavora in una tua cartella</h3>
      <p class="code-f-sotto">Facoltativo: Jack lavorerà solo dentro questa cartella di <b>${esc(pc.nome)}</b>.</p>
      <div class="code-percorso"><button type="button" class="icona-azione code-su" title="Cartella sopra">${IC.indietro}</button><span class="code-percorso-testo"></span></div>
      <div class="code-elenco" role="listbox"></div>
      <p class="errore-conferma code-motivo" hidden></p>
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="button" class="btn-confermo">Usa questa cartella</button></div>`);
    const elenco = f.pan.querySelector(".code-elenco");
    const testoPercorso = f.pan.querySelector(".code-percorso-testo");
    const btnSu = f.pan.querySelector(".code-su");
    const btnOk = f.pan.querySelector(".btn-confermo");
    const motivo = f.pan.querySelector(".code-motivo");
    let dove = { percorso: "", su: null, valida: false };
    f.pan.querySelector(".btn-annulla").addEventListener("click", f.chiudi);

    async function vai(percorso) {
      elenco.classList.add("in-caricamento");
      const r = await api("/api/code/cartelle", { json: { pc: pc.id, percorso } });
      elenco.classList.remove("in-caricamento");
      if (!r.ok) { motivo.textContent = await erroreDa(r); motivo.hidden = false; return; }
      dove = await r.json();
      testoPercorso.textContent = dove.percorso || "Inizio";
      testoPercorso.title = dove.percorso || "";
      btnSu.disabled = !dove.percorso;
      btnOk.disabled = !dove.valida;
      motivo.hidden = !dove.percorso || dove.valida;
      motivo.textContent = dove.motivo || "";
      elenco.innerHTML = "";
      if (!dove.percorso) {
        const miei = recenti.filter((x) => x.pc === pc.id).slice(0, 5);
        if (miei.length) {
          elenco.appendChild(el("div", "code-elenco-titolo", "Usate di recente"));
          for (const x of miei) elenco.appendChild(voce(nomeCartella(x.cartella), x.cartella, IC.stella, true));
          elenco.appendChild(el("div", "code-elenco-titolo", "Posti"));
        }
      }
      for (const c of dove.cartelle || []) elenco.appendChild(voce(c.nome, c.percorso, IC.cartella, false));
      if (!(dove.cartelle || []).length) elenco.appendChild(el("div", "code-elenco-vuoto", "Nessuna sottocartella."));
      elenco.scrollTop = 0;
    }
    function voce(nome, percorso, icona, mostraPercorso) {
      const b = el("button", "code-voce-cartella", `${icona}<span class="code-vc-nome">${esc(nome)}</span>${mostraPercorso ? `<span class="code-vc-percorso">${esc(percorso)}</span>` : ""}`);
      b.type = "button";
      b.addEventListener("click", () => vai(percorso));
      return b;
    }
    btnSu.addEventListener("click", () => vai(dove.su || ""));
    btnOk.addEventListener("click", () => {
      if (!dove.valida) return;
      cartellaScelta = { pc: pc.id, cartella: dove.percorso };
      pcScelto = pc.id;
      salvaScelte();
      f.chiudi();
      disegnaLuogo();
      input.focus();
    });
    vai(cartellaDi(pc));
  }

  function ricordaRecente(pc, cartella) {
    recenti = [{ pc, cartella }, ...recenti.filter((x) => !(x.pc === pc && x.cartella === cartella))].slice(0, 12);
    salvaScelte();
  }

  // ------------------------------------------------------------------ collegare, scollegare e ricollegare un PC
  const puntoPc = (p) => `<span class="code-punto${{ acceso: " acceso", pausa: " pausa", rifare: " pausa", torna: " attesa" }[sta(p)] || ""}"></span>`;
  // Perche' un PC adesso non si puo' usare (corto: sta accanto a un pulsante). Con avviso_ anche che cosa fare, in una frase intera.
  function perche(p, avviso_ = false) {
    const come = sta(p);
    if (come === "pausa") return "Scollegato per ora: un tocco e torna";
    if (come === "rifare") return avviso_ ? `Per sicurezza ${p.nome} va ricollegato: apri Jack su quel computer e tocca «Avvia».` : "Da ricollegare";
    if (come === "torna") return `${p.nome} si sta ricollegando`;
    return avviso_ ? `${p.nome} è spento: accendilo con Jack aperto.` : `${p.nome} è spento: accendilo con Jack aperto`;
  }
  // Il codice di quel PC non vale piu': lo rifa' solo lui. Basta un tocco se e' questo computer, o se Jack li' e' aperto e lo sta chiedendo.
  async function rifai(p) {
    const x = chiede(p);
    if (p.id !== idQui && !x) { avviso(perche(p, true), 8000); return false; }
    rifaccio = p.id;
    mostraPc();
    const esito = p.id === idQui ? await collegaQuesto() : await collegaDaLontano(x);
    rifaccio = "";
    await caricaPc();
    avviso(esito.errore || `${esito.nome || p.nome} è di nuovo collegato.`);
    return !esito.errore;
  }
  // Un tocco, da qualunque dispositivo: il PC si ricorda del collegamento.
  async function ricollega(p) {
    if (sta(p) === "rifare") return rifai(p);
    const r = await api(`/api/code/pc/${encodeURIComponent(p.id)}/pausa`, { json: { pausa: false } });
    if (!r.ok) { avviso(await erroreDa(r)); await caricaPc(); return false; }
    await caricaPc();
    const ora = pcs.find((x) => x.id === p.id);
    avviso(p.questo || ora?.acceso ? `${p.questo ? "Questo computer" : p.nome} è di nuovo collegato.` : `${p.nome} si ricollega da solo appena lo accendi.`);
    return true;
  }
  // «Per ora» o «Per sempre»: ritorna "ora", "sempre" o "".
  function chiediScollega(nome, qui) {
    return new Promise((risolvi) => {
      const f = finestra("code-scollega", `
        <h3>Scollegare ${esc(nome)}?</h3>
        <button type="button" class="cs-scelta" data-come="ora"><span class="cs-tondo">${IC.pausa}</span><span><b>Per ora</b><small>Jack non lo usa più, ma se lo ricorda: lo ricolleghi con un tocco da qui o da un altro dispositivo.</small></span></button>
        <button type="button" class="cs-scelta cs-sempre" data-come="sempre"><span class="cs-tondo">${IC.x}</span><span><b>Per sempre</b><small>Sparisce dall'elenco e Jack non te lo chiede più. ${qui ? "Per rimetterlo torni qui e tocchi «Collega»." : "Per rimetterlo apri Jack su quel computer, in «I tuoi PC»."}</small></span></button>
        <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button></div>`, () => risolvi(""));
      f.pan.addEventListener("click", (e) => {
        const b = e.target.closest("button");
        if (!b) return;
        risolvi(b.dataset.come || "");
        f.chiudi();
      });
    });
  }
  async function scollega(p, qui = false) {
    const come = await chiediScollega(p.questo || qui ? "questo computer" : p.nome, qui);
    if (!come) return false;
    if (come === "ora") {
      const r = await api(`/api/code/pc/${encodeURIComponent(p.id)}/pausa`, { json: { pausa: true } });
      if (!r.ok) { avviso(await erroreDa(r)); return false; }
    } else if (!(await togliPerSempre(p, qui))) { await caricaPc(); return false; }
    if (pcScelto === p.id && !p.questo) { pcScelto = ""; salvaScelte(); }
    await caricaPc();
    return true;
  }
  // Vero solo se il PC e' stato tolto davvero (senza rete o con un errore resta collegato e lo si dice).
  async function togliPerSempre(p, qui) {
    if (p.questo) {
      const r = await api("/api/code/online", { method: "DELETE" });
      if (!r.ok) { avviso(await erroreDa(r)); return false; }
      return true;
    }
    if (qui) { try { await ponte()?.scollega_pc(); } catch { /* ci pensa il server */ } }
    const r = await api(`/api/code/pc/${encodeURIComponent(p.id)}`, { method: "DELETE" });
    if (!r.ok) { avviso(await erroreDa(r)); return false; }
    return true;
  }

  async function apriCollega() {
    await caricaPc();
    const f = finestra("code-collega", `
      <h3>I tuoi PC</h3>
      <p class="code-f-sotto">Jack lavora sui PC collegati al tuo account, anche dal telefono: tocca solo la cartella che scegli e, prima di fare qualcosa, chiede il permesso come stabilisce la modalità che scegli (Auto, Manuale…).</p>
      <div class="code-elenco-pc"></div>
      <div class="code-collega-qui"></div>
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Chiudi</button></div>`);
    f.pan.querySelector(".btn-annulla").addEventListener("click", () => { f.chiudi(); if (home) disegnaLuogo(); });
    const elencoEl = f.pan.querySelector(".code-elenco-pc");
    const qui = f.pan.querySelector(".code-collega-qui");
    let mioId = idQui;       // dentro Jack.exe: quale dei PC e' questo computer
    let vista = "";          // l'ultimo elenco disegnato: se non cambia niente non si ridisegna

    const daDisegnare = () => JSON.stringify([pcs.map((p) => [p.id, p.nome, sta(p)]), inAttesa.map((x) => x.id), online?.stato, online?.pausa, online?.configurato]);
    // L'elenco si aggiorna da solo (un PC che si accende, o scollegato da un altro dispositivo), ma mai
    // mentre stai scrivendo un nome o aspettando un collegamento.
    const aggiorna = () => {
      if (!f.ov.isConnected) { window.removeEventListener("jack-code-pc", aggiorna); clearInterval(giro); return; }
      if (daDisegnare() === vista || f.pan.querySelector(".code-rp-campo, .in-corso, button:disabled")) return;
      disegnaElenco();
      disegnaQui();
    };
    window.addEventListener("jack-code-pc", aggiorna);
    const giro = setInterval(() => { if (!f.ov.isConnected) aggiorna(); else if (!document.hidden) caricaPc(); }, 5000);

    function disegnaElenco() {
      vista = daDisegnare();
      elencoEl.innerHTML = "";
      const altri = inAttesa.filter((x) => x.id !== mioId && !pcs.some((p) => p.id === x.id)); // questo computer ha gia' il suo riquadro qui sotto, gli altri PC la loro riga
      for (const x of altri) {
        const riga = el("div", "code-riga-pc", `<span class="code-punto attesa"></span><span class="code-rp-testi"><span class="code-rp-nome">${esc(x.host || "Un computer")}</span>
          <span class="code-rp-stato">Jack è aperto lì${x.sistema ? " · " + esc(nomeSistema(x.sistema)) : ""}</span></span>`);
        const b = el("button", "code-rp-btn", "Collega");
        b.type = "button";
        b.addEventListener("click", async () => {
          inCorso(b);
          riga.classList.add("in-corso");
          const esito = await collegaDaLontano(x);
          avviso(esito.errore || `Collegato: si chiama ${esito.nome}.`);
          await caricaPc();
          disegnaElenco();
        });
        riga.appendChild(b);
        elencoEl.appendChild(riga);
      }
      for (const p of pcs) {
        const riga = el("div", "code-riga-pc");
        const come = sta(p);
        const stato = p.questo ? "sempre pronto" : { acceso: "Collegato", pausa: "scollegato per ora", rifare: "Da ricollegare", torna: "Mi collego" }[come] || "Spento";
        riga.innerHTML = `${puntoPc(p)}<span class="code-rp-testi"><span class="code-rp-nome">${esc(p.nome)}</span>
          <span class="code-rp-stato"><span>${stato}</span>${p.id === mioId ? " · <span>questo computer</span>" : ""}${p.sistema && !daToccare(p) ? ` · <span>${esc(nomeSistema(p.sistema))}</span>` : ""}</span></span>`;
        if (daToccare(p) && p.id !== mioId) {
          const b = el("button", "code-rp-btn", "Ricollega");
          b.type = "button";
          b.addEventListener("click", async () => { b.disabled = true; await ricollega(p); disegnaElenco(); disegnaQui(); });
          riga.appendChild(b);
        }
        if (!p.questo && p.id !== mioId && p.acceso) {
          const vedi = el("button", "icona-azione", IC.schermo);
          vedi.type = "button";
          vedi.dataset.tip = "Guarda lo schermo";
          vedi.addEventListener("click", () => { f.chiudi(); apriSchermo(p); });
          riga.appendChild(vedi);
        }
        if (!p.questo) {
          const rin = el("button", "icona-azione", IC.matita);
          rin.type = "button";
          rin.dataset.tip = "Rinomina";
          rin.addEventListener("click", () => rinomina(riga, p));
          const via = el("button", "icona-azione", IC.x);
          via.type = "button";
          via.dataset.tip = daToccare(p) ? "Togli per sempre" : "Scollega";
          via.setAttribute("aria-label", `${daToccare(p) ? "Togli per sempre" : "Scollega"} ${p.nome}`);
          rin.setAttribute("aria-label", `Rinomina ${p.nome}`);
          via.addEventListener("click", async () => {
            const questo = p.id === mioId;
            if (daToccare(p)) { // e' gia' scollegato: resta solo «per sempre»
              if (!(await window.chiediConferma({ titolo: `Togliere ${p.nome} per sempre?`, testo: questo ? "Sparisce dall'elenco. Per rimetterlo torni qui e tocchi «Collega»." : "Sparisce dall'elenco. Per rimetterlo apri Jack su quel computer, in «I tuoi PC».", ok: "Togli", pericolo: true }))) return;
              await togliPerSempre(p, questo);
              await caricaPc();
            } else if (!(await scollega(p, questo))) return;
            disegnaElenco();
            disegnaQui();
          });
          riga.append(rin, via);
        }
        riga.dataset.pc = p.id;
        elencoEl.appendChild(riga);
      }
      elencoEl.hidden = !pcs.length && !altri.length;
    }
    function rinomina(riga, p) {
      const campo = el("input", "code-rp-campo");
      campo.value = p.nome;
      campo.maxLength = 30;
      riga.querySelector(".code-rp-nome").replaceWith(campo);
      campo.focus();
      campo.select();
      let fatto = false;
      const salva = async () => {
        if (fatto) return; fatto = true;
        const nome = campo.value.trim();
        if (nome && nome !== p.nome) {
          const r = await api(`/api/code/pc/${encodeURIComponent(p.id)}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nome }) });
          if (!r.ok) avviso(await erroreDa(r));
        }
        await caricaPc();
        disegnaElenco();
      };
      campo.addEventListener("keydown", (e) => { if (e.key === "Enter") salva(); if (e.key === "Escape") { e.stopPropagation(); fatto = true; disegnaElenco(); } });
      campo.addEventListener("blur", salva);
    }

    let disegno = 0;
    async function disegnaQui() {
      const mio = ++disegno;
      const p = ponte();
      if (p) {
        // Dentro Jack.exe: questo PC si collega con un tocco.
        let st = {};
        try { st = (await p.stato_pc()) || {}; } catch {}
        if (mio !== disegno) return; // intanto e' partito un disegno piu' nuovo
        qui.innerHTML = "";
        if (st.pc_id && st.pc_id !== mioId) { mioId = st.pc_id; disegnaElenco(); }
        const mioPc = pcs.find((x) => x.id === st.pc_id);
        const rifare = daRifare(st);
        const collegato = st.configurato && !rifare && (!st.utente || st.utente === account?.username);
        const pausa = collegato && (mioPc ? mioPc.pausa : st.pausa);
        const box = el("div", "code-box", `<div class="code-box-titolo">${IC.pc}<span>Questo computer</span></div>
          <p>${pausa ? "Scollegato per ora: Jack se lo ricorda, basta un tocco."
            : collegato ? (mioPc?.acceso ? `Collegato come <b>${esc(mioPc.nome)}</b>: Jack lo usa anche quando gli scrivi dal telefono.` : esc(scrittaPasso(st.messaggio || "Mi collego")))
            : st.configurato && !rifare ? "Adesso è collegato a un altro account di Jack." : "Collegalo per lavorarci con Jack, anche dal telefono."}</p>
          ${st.da_spostare ? `<p class="code-box-nota">Sposta <b>Jack</b> nella cartella <b>Applicazioni</b> e riaprilo da lì: così resta collegato quando accendi il Mac e si aggiorna da solo.</p>` : ""}`);
        const mac = st.sistema === "mac";
        const questo = mac ? "questo Mac" : "questo PC";
        const b = el("button", collegato && !pausa ? "btn-annulla" : "btn-confermo", `${pausa ? "Ricollega" : collegato ? "Scollega" : "Collega"} ${questo}`);
        b.type = "button";
        b.addEventListener("click", async () => {
          b.disabled = true;
          if (pausa) await ricollega(mioPc || { id: st.pc_id, nome: "Questo computer" });
          else if (collegato) await scollega(mioPc || { id: st.pc_id, nome: questo }, true);
          else {
            inCorso(b);
            const esito = await collegaQuesto();
            if (esito.errore) avviso(esito.errore);
            else { pcScelto = esito.id; salvaScelte(); }
          }
          await caricaPc();
          disegnaElenco();
          disegnaQui();
        });
        box.appendChild(b);
        qui.appendChild(box);
        return;
      }
      qui.innerHTML = "";
      if (locale) {
        // App di Jack sul PC: si collega a Jack online col tuo account (niente codici).
        const o = online || {};
        const box = el("div", "code-box", `<div class="code-box-titolo">${IC.pc}<span>Questo computer</span></div>`);
        const testo = el("p", "");
        const b = el("button", "btn-annulla", "");
        b.type = "button";
        const mioPc = pcs.find((x) => x.questo) || { id: "questo-pc", nome: "Questo PC", questo: true };
        if (o.configurato && o.pausa) {
          testo.textContent = "Scollegato per ora: Jack qui lavora lo stesso, ma dagli altri dispositivi no. Basta un tocco, qui o da lì.";
          b.className = "btn-confermo";
          b.textContent = "Ricollega questo PC";
          b.addEventListener("click", async () => { b.disabled = true; await ricollega(mioPc); disegnaElenco(); disegnaQui(); });
        } else if (o.configurato && !daRifare(o)) {
          testo.innerHTML = o.stato === "collegato"
            ? `Collegato come <b>${esc(o.nome || "PC")}</b>: dal telefono lo trovi in Jack Code, anche con Jack chiuso.`
            : esc(scrittaPasso(o.messaggio || "Mi collego a Jack online"));
          b.textContent = "Scollega questo PC";
          b.addEventListener("click", async () => { b.disabled = true; await scollega(mioPc, true); disegnaElenco(); disegnaQui(); });
        } else {
          testo.textContent = "Collegalo per usarlo con Jack anche dal telefono.";
          b.className = "btn-confermo";
          b.textContent = "Collega questo PC";
          b.addEventListener("click", async () => {
            inCorso(b);
            const esito = await collegaQuesto();
            if (esito.errore) avviso(esito.errore);
            await caricaPc();
            disegnaElenco();
            disegnaQui();
          });
        }
        box.append(testo, b);
        qui.appendChild(box);
        return;
      }
      // Sito o telefono: un computer si collega aprendoci l'app di Jack col tuo account. Nel
      // browser no (Safari, Chrome... non possono toccare file e schermo): per questo serve l'app.
      const dove = dispositivo();
      const azioni = el("div", "code-box-azioni");
      let box;
      if (dove === "mac") {
        box = el("div", "code-box", `<div class="code-box-titolo">${IC.piu}<span>Collega questo Mac</span></div>
          <p class="code-box-nota">Qui Jack è aperto nel browser, che non può lavorare sui file del Mac: serve l'app.</p>
          <ol class="code-passi"><li>Scarica <b>Jack per Mac</b> e trascina Jack in <b>Applicazioni</b>.</li><li>Aprilo. La prima volta macOS lo ferma: <b>Impostazioni di Sistema</b> › <b>Privacy e sicurezza</b> › <b>Apri comunque</b>.</li><li>Entra con questo account e tocca <b>Avvia</b>: da lì in poi si collega e si aggiorna da solo.</li></ol>`);
        const scarica = el("a", "btn-confermo code-link", `${IC.scarica}<span>${macConIntel() ? "Scarica per Mac (Intel)" : "Scarica per Mac"}</span>`);
        scarica.href = macConIntel() ? "/scarica/mac-intel" : "/scarica/mac";
        const altro = el("a", "code-link code-link-tenue", macConIntel() ? "Mac con chip Apple?" : "Mac con Intel?");
        altro.href = macConIntel() ? "/scarica/mac" : "/scarica/mac-intel";
        azioni.append(scarica, altro);
      } else if (dove === "windows") {
        box = el("div", "code-box", `<div class="code-box-titolo">${IC.piu}<span>Collega questo PC</span></div>
          <ol class="code-passi"><li>Scarica <b>Jack per Windows</b> e aprilo.</li><li>Entra con questo account.</li><li>Tocca <b>Avvia</b>: da lì in poi si collega da solo, anche con Jack chiuso, e si aggiorna da solo.</li></ol>`);
        const scarica = el("a", "btn-confermo code-link", `${IC.scarica}<span>Scarica per Windows</span>`);
        scarica.href = "/scarica/windows";
        azioni.append(scarica);
      } else if (dove === "linux") {
        box = el("div", "code-box", `<div class="code-box-titolo">${IC.piu}<span>Collega questo PC</span></div>
          <ol class="code-passi"><li>Scarica <b>Jack per Linux</b> e aprilo.</li><li>Entra con questo account.</li><li>Tocca <b>Avvia</b>: da lì in poi si collega da solo, anche con Jack chiuso, e si aggiorna da solo.</li></ol>`);
        const scarica = el("a", "btn-confermo code-link", `${IC.scarica}<span>Scarica per Linux</span>`);
        scarica.href = "/scarica#come";  // li' c'e' scritto come si apre: un file scaricato, su Linux, va prima permesso
        azioni.append(scarica);
      } else {
        box = el("div", "code-box", `<div class="code-box-titolo">${IC.piu}<span>Collega un computer</span></div>
          <ol class="code-passi"><li>Sul computer apri <b>${esc(location.host)}/scarica</b> e scarica Jack: c'è per Windows, Mac e Linux.</li><li>Aprilo ed entra con questo account.</li><li>Tocca <b>Avvia</b>, lì o qui: da quel momento si collega da solo, anche con Jack chiuso.</li></ol>`);
        const copia = el("button", "btn-confermo code-link", `${IC.copia}<span>Copia il link</span>`);
        copia.type = "button";
        copia.addEventListener("click", () => navigator.clipboard?.writeText(`${location.origin}/scarica`)
          .then(() => avviso("Link copiato: aprilo sul computer.")).catch(() => avviso(`${location.origin}/scarica`)));
        azioni.append(copia);
      }
      box.appendChild(azioni);
      qui.appendChild(box);
    }
    disegnaElenco();
    disegnaQui();
  }

  // ------------------------------------------------------------------ la schermata iniziale
  async function apriHome() {
    await window.svuotaChatAttiva?.();
    entraHome();
  }
  function entraHome() {
    home = true;
    document.body.classList.add("code-home");
    aggiornaBtnPannello?.();
    input.placeholder = window.matchMedia("(max-width: 560px)").matches ? "Cosa programmiamo?" : "Cosa programmiamo oggi?";
    luogoEl.hidden = false;
    disegnaLuogo();
    caricaPc();
    sorveglia();
    if (!window.matchMedia("(pointer: coarse)").matches) input.focus();
  }
  function esciHome() {
    if (!home) return;
    home = false;
    document.body.classList.remove("code-home");
    aggiornaBtnPannello?.();
    input.placeholder = segnaposto;
    luogoEl.hidden = true;
    sorveglia();
  }

  // Si esce dalla schermata aprendo una sessione (non col menu dei PC).
  document.addEventListener("click", (e) => {
    const v = home && e.target.closest(".voce-conversazione, .cerca-risultati, .voce-bloccata");
    if (v && !e.ctrlKey && !e.metaKey && !e.target.closest(".btn-altro") && window.JackFinestre?.apreQui(v.dataset.id) !== false) esciHome();
  }, true);
  new MutationObserver(() => { if (home && messaggi.querySelector(".riga")) esciHome(); }).observe(messaggi, { childList: true });

  // Il primo messaggio crea la sessione (sul PC scelto o nel browser) e la apre come una chat.
  // Vale anche fuori dalla schermata iniziale se non c'e' una sessione aperta: da Code non deve
  // mai partire una chat normale.
  form.addEventListener("submit", (e) => {
    if (!home && (conversazioneAttivaId || chatNascente)) return;
    if (!home) entraHome();
    e.preventDefault();
    e.stopImmediatePropagation();
    const testo = input.value.trim();
    if ((!testo && !fileInAttesa.length) || creando) return;
    const l = luogoAttuale();
    const cartella = cartellaDi(l);
    creando = true;
    const provvisoria = temporanea;
    // Il messaggio parte subito e la sessione si crea intanto (chat-messaggi.js, nasceChat): prima si restava fermi su questa
    // schermata per tutto il tempo che server e PC ci mettevano a rispondere. Se non riesce si torna qui, col testo nella casella.
    nasceChat(async () => {
      try {
        const r = await api("/api/code/sessioni", { json: provvisoria ? { pc: l.id, cartella, temporanea: true } : { pc: l.id, cartella, testo: (testo || "Nuova sessione").slice(0, 80) } });
        if (!r.ok) throw new Error(await erroreDa(r));
        const p = await r.json();
        if (p.avviso) avviso(p.avviso);
        if (cartella) ricordaRecente(l.id, cartella);
        cartellaScelta = null;
        temporanea = false;
        chiusi.delete(p.id);
        await ricaricaElenco();
        return p.id;
      } finally {
        creando = false;
      }
    }, entraHome, provvisoria);
    mandaDallaCasella(testo, fileInAttesa.map((f) => f.file), esciHome);
  }, true);

  // ------------------------------------------------------------------ dentro una sessione su un PC
  function disegnaPill() {
    if (!sessione) { pill.hidden = true; return; }
    const l = sessione.luogo;
    const pc = pcs.find((x) => x.id === l.pc);
    const acceso = pc ? pc.acceso : true, nome = pc?.nome || l.pc_nome || "PC";
    pill.hidden = false;
    const tipo = l.tipo || "cartella";
    // Senza una cartella scelta da te la cartella non si nomina: e' lo spazio di Jack per la sessione.
    const dove = tipo === "cartella" ? `<span class="code-pill-sep">·</span>${IC.cartella}<span>${esc(nomeCartella(l.cartella))}</span>`
      : tipo === "progetto" ? `<span class="code-pill-sep">·</span><span>${esc(sessione.nome || "Progetto")}</span>` : "";
    pill.innerHTML = `${puntoPc(pc || { acceso })}<span>${esc(nome)}</span>${dove}`;
    pill.dataset.tip = !acceso ? perche(pc) : tipo === "cartella" ? l.cartella : "I file della sessione stanno sul PC, nello spazio di Jack Code";
  }
  pill.addEventListener("click", () => {
    if (!sessione) return;
    const l = sessione.luogo;
    const r = pill.getBoundingClientRect();
    const tipo = l.tipo || "cartella";
    const pc = pcs.find((x) => x.id === l.pc);
    mostraMenu(r.left, r.bottom + 6, [
      ...(pc && daToccare(pc) ? [{ icona: IC.ricarica, testo: `Ricollega ${pc.nome}`, azione: () => ricollega(pc) }] : []),
      ...(tipo === "cartella" ? [
        { icona: IC.copia, testo: "Copia il percorso", azione: () => navigator.clipboard?.writeText(l.cartella).then(() => avviso("Percorso copiato.")) },
        { icona: IC.piu, testo: "Nuova sessione qui", azione: () => nuovaInCartella({ luogo: l }) },
      ] : tipo === "progetto" ? [{ icona: IC.piu, testo: "Nuova sessione nel progetto", azione: () => nuovaInCartella({ id: sessione.id, luogo: l }) }] : []),
      { icona: IC.schermo, testo: `Schermo di ${pcs.find((x) => x.id === l.pc)?.nome || l.pc_nome || "PC"}`, azione: () => apriSchermo(pcs.find((x) => x.id === l.pc) || { id: l.pc, nome: l.pc_nome || "PC" }) },
      { icona: IC.pc, testo: "I tuoi PC", azione: apriCollega },
    ]);
  });
  window.addEventListener("jack-progetto", (e) => {
    const p = e.detail;
    if (p) esciHome();
    const prima = sessione?.id;
    sessione = p && p.luogo ? { id: p.id, nome: p.nome, luogo: p.luogo } : null;
    document.body.classList.toggle("code-sessione", !!sessione);
    disegnaPill();
    if (sessione) caricaPc();
    sorveglia();
    if (sessione?.id !== prima) entraPannello();
  });

  // ------------------------------------------------------------------ pannello: Anteprima | Modifiche
  const pannello = el("aside", "pannello-code pannello-pc");
  pannello.id = "pannello-pc";
  pannello.hidden = true;
  pannello.setAttribute("aria-label", "Pannello laterale");
  pannello.innerHTML = `
    <div class="pc-testa">
      <div class="pp-schede" role="tablist"></div>
      <span class="pp-spazio"></span>
      <button type="button" class="icona-azione pp-ricarica" data-tip="Ricarica">${IC.ricarica}</button>
      <button type="button" class="icona-azione pp-fuori" data-tip="Apri in una scheda">${IC.fuori}</button>
      <button type="button" class="icona-azione pp-chiudi" data-tip="Chiudi">${IC.x}</button>
    </div>
    <div class="pp-vista pp-anteprima">
      <div class="pb-schede" role="tablist"></div>
      <form class="pb-barra">
        <button type="button" class="icona-azione" data-fai="indietro" data-tip="Indietro">${IC.indietro}</button>
        <button type="button" class="icona-azione" data-fai="avanti" data-tip="Avanti">${IC.destra}</button>
        <button type="button" class="icona-azione" data-fai="ricarica" data-tip="Ricarica">${IC.ricarica}</button>
        <input type="text" aria-label="Indirizzo" placeholder="Cerca o scrivi un indirizzo" autocomplete="off" autocapitalize="off" spellcheck="false">
        <button type="button" class="icona-azione" data-fai="altro" data-tip="Altro">${IC.altro}</button>
      </form>
      <div class="pb-area"><img alt="" aria-hidden="true"><div class="pb-casa" hidden>
        <div class="pp-vuoto-icona">${IC.browser}</div><div class="pp-vuoto-titolo">Cerca o scrivi un indirizzo</div>
        <div class="pp-vuoto-testo">Naviga tu, o chiedi a Jack di farlo.</div><div class="pb-voci"></div></div></div>
      <div class="pp-barra"><button type="button" class="pp-pagina">${IC.browser}<span>index.html</span>${IC.giu}</button></div>
      <div class="pp-foglio">
        <iframe title="Anteprima del sito" sandbox="allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads" hidden></iframe>
        <div class="pp-vuoto"></div>
      </div>
    </div>
    <div class="pp-vista pp-modifiche" hidden>
      <div class="pp-elenco"></div>
      <div class="pp-diff" hidden></div>
    </div>
    <div class="pp-vista pp-codice" hidden>
      <nav class="ec-albero" aria-label="File della cartella"></nav>
      <div class="ec-lavoro">
        <div class="ec-barra">
          <div class="ec-schede" role="tablist"></div>
          <button type="button" class="ec-esegui" hidden data-tip="Esegui (Ctrl+Invio)">${IC.play}<span>Esegui</span></button>
          <button type="button" class="icona-azione ec-finestra" hidden data-tip="Avvia in una finestra sul PC">${IC.fuori}</button>
        </div>
        <div class="ec-corpo fl-colori">
          <div class="ed" hidden>
            <div class="ed-righe"><pre></pre></div>
            <div class="ed-area"><pre class="ed-colori" aria-hidden="true"></pre><textarea spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off" aria-label="Codice"></textarea></div>
          </div>
          <div class="pp-vuoto ec-vuoto"><div class="pp-vuoto-icona">${IC.codice}</div><div class="pp-vuoto-titolo">Il tuo codice</div>
            <div class="pp-vuoto-testo">Scrivi un file tuo, oppure chiedi a Jack «creami un programma e mostramelo»: lo vedi qui e lo avvii con «Esegui».</div>
            <div class="ec-vuoto-azioni"><button type="button" class="btn-confermo ec-nuovo">${IC.piu}<span>Nuovo file</span></button>
            <button type="button" class="btn-annulla ec-chiedi">${IC.chat}<span>Chiedi a Jack</span></button></div></div>
        </div>
        <div class="ec-stato">
          <span class="pp-spazio"></span><span class="ec-pos"></span><span class="ec-lingua"></span><span class="ec-salvato"></span></div>
      </div>
    </div>
    <div class="pp-vista pt" hidden>
      <div class="pt-testa"><div class="pt-schede" role="tablist"></div><span class="pp-spazio"></span>
        <button type="button" class="pt-stop" hidden>Ferma</button></div>
      <div class="pt-uscita ec-uscita" aria-live="polite" data-no-traduci></div>
      <form class="pt-riga ec-riga"><span data-no-traduci>›</span><input type="text" aria-label="Comando" autocomplete="off" autocapitalize="off" spellcheck="false"></form>
    </div>
    <div class="pp-vista pa" hidden></div>
    <div class="pp-maniglia" aria-hidden="true"></div>`;
  document.body.appendChild(pannello);
  const btnPannello = el("button", "icona-azione", IC.lato);
  btnPannello.id = "btn-pannello-pc";
  btnPannello.type = "button";
  btnPannello.dataset.tip = "Pannello";
  btnPannello.setAttribute("aria-label", "Pannello");
  btnPannello.setAttribute("aria-haspopup", "menu");
  btnPannello.hidden = true;
  document.querySelector("header .header-azioni")?.prepend(btnPannello);

  // Salvare un file o accendere un programma: da li' la sessione conta, anche senza messaggi (usaSessione).
  const apiCode = (url, opzioni) => (["salva", "avvia", "attivita_avvia"].includes(opzioni.json?.azione) ? usaSessione(opzioni.json.chat, () => api(url, opzioni)) : api(url, opzioni));
  const pan = window.PannelloCode.crea({ pannello, sessione: () => sessione, nasci: async (comando) => {
    if (luogoAttuale().id === "browser" && pcScelto !== "browser") await caricaPc(); // l'elenco dei PC magari sta ancora arrivando
    if (luogoAttuale().id === "browser") { avviso("Il terminale lavora su un computer: collegane uno."); return false; }
    return sessioneDaPannello(comando.slice(0, 60), "terminale");
  }, chat: () => conversazioneAttivaId,
    puoMostrare: () => COMPUTER && !!(sessione || home) && !mobile() && !riquadroStretto(), stretta: () => COMPUTER && !!(sessione || home) && mobile() && !riquadroStretto(), api: apiCode, erroreDa, IC, avviso: (t) => avviso(t), esc, el });
  const cornice = pannello.querySelector("iframe");
  const ricordi = window.tieniRicordi(cornice);
  const vuoto = pannello.querySelector(".pp-vuoto");
  const btnPagina = pannello.querySelector(".pp-pagina");
  const elencoMod = pannello.querySelector(".pp-elenco");
  const diffEl = pannello.querySelector(".pp-diff");
  let vista = "anteprima";
  let base = "", baseQuando = 0, pagine = [], pagina = "";
  const perIndirizzo = (p) => encodeURI(p).replace(/[?#]/g, encodeURIComponent); // «lista #1.html»: senza, l'indirizzo si fermava al #
  let daVedere = null;      // «pagina» va messa davanti appena si puo': true se l'hai chiesta ("tua": con «Esegui»), false se la mostra Jack da solo
  let scelta = "";          // la pagina che hai scelto tu: nella cornice quella che Jack rimostra dopo ogni modifica non prende il suo posto
  const nate = new Set();   // le pagine appena create, che non ti ha ancora fatto vedere: queste si'
  let cambiata = false;     // e' cambiato un file da quando l'anteprima e' stata caricata
  let chiusoDaTe = false;   // il pannello, in questa sessione
  let haScritto = false;    // Jack, in questa risposta: quello che apre lo apre da solo, non perche' gliel'hai chiesto
  let modificheViste = [];
  let contateDi = "";       // la chat di cui si sa gia' quante modifiche ci sono
  let nonTutte = false;     // qualche comando ha cambiato file che il PC non ha potuto seguire (DaUnComando in pc_strumenti.py)
  const fallite = new Set(); // le sezioni che il PC, spento, non ha potuto riempire
  let pcCera = false;
  let ultimaConv = null;
  let timerRicarica = 0;
  const WEB = /\.(html?|css|m?js|json|svg|png|jpe?g|gif|webp|avif|ico|woff2?|ttf)$/i;

  // Le sezioni del pannello: ci sono sempre tutte e cinque, anche prima di scrivere a Jack (nasconderne qualcuna li' sembrava averle tolte,
  // 26/12/2026). Fino al 31/12 si chiudevano con una x e si riaprivano con un +: due pulsanti per togliere una parola. L'ultimo nome e' quello corto.
  const VISTE = { anteprima: ["Browser", IC.browser, ".pp-anteprima"], modifiche: ["Modifiche", IC.modifiche, ".pp-modifiche"], codice: ["File", IC.file, ".pp-codice"],
    terminale: ["Terminale", IC.terminale, ".pt"], attivita: ["Attività in background", IC.attivita, ".pa", "Attività"] };
  let accese = 0;
  const novita = new Set(); // le sezioni dove Jack ha messo qualcosa mentre scrivevi in un'altra
  const schedePan = pannello.querySelector(".pp-schede");
  function disegnaViste() {
    schedePan.replaceChildren(...Object.entries(VISTE).map(([v, [nome, icona, , corto = nome]]) => {
      const b = el("div", "pp-scheda-vista" + (v === vista ? " selezionato" : "") + (novita.has(v) ? " novita" : ""),
        `<button type="button" role="tab" aria-selected="${v === vista}" data-vista="${v}" title="${nome}">${icona}<span>${corto}</span></button>`);
      const n = v === "modifiche" ? modificheViste.length : v === "attivita" ? accese : 0;
      if (n) b.firstChild.appendChild(el("span", "pp-conta", String(n)));
      return b;
    }));
  }
  // Una sezione che si apre senza passare dal menu. tu: l'hai chiesto con un clic. Se e' Jack il cursore resta dov'e'; se stai scrivendo in un'altra
  // sezione non te la cambia sotto le dita, e un pannello che avevi chiuso la prossima volta si trova chiuso. true: adesso e' davanti.
  function apriSezione(v, tu) {
    if (!COMPUTER || mobile() || riquadroStretto()) return false;
    if (!tu && v !== vista && (scriviQui() || (laSegue() && pan.sito()))) { novita.add(v); disegnaViste(); return false; }
    mostraVista(v, tu);
    if (!aperto()) mostraPannello(true, localStorage.getItem("jack_code_pannello") !== "0", tu);
    return true;
  }
  const scriviQui = () => document.hasFocus() && pannello.contains(document.activeElement) && document.activeElement.matches("input, textarea");
  // La risposta l'hai chiesta dal telefono o da un'altra finestra, o eri andato in un'altra sessione: arriva dalla diretta (diretta.js). Il pannello la
  // segue, ma qui stai magari facendo altro: un sito che guardi non si copre, e un pannello che hai chiuso resta chiuso.
  const laSegue = () => !!chatSeguita && chatSeguita === conversazioneAttivaId;
  const daSolo = () => haScritto || laSegue();
  pannello.addEventListener("mostra-vista", ({ detail: d }) => apriSezione(d.vista || d, d.tu)); // solo il nome: e' Jack
  pannello.addEventListener("conta-attivita", (e) => { if (e.detail === accese) return; accese = e.detail; disegnaViste(); });
  window.addEventListener("jack-attivita", (e) => { if (!e.detail) qualcosaCambiato(); }); // e' finito un programma, tuo o di Jack; col numero, ne ha acceso uno

  const aperto = () => !pannello.hidden;
  // Un pulsante solo, al computer: apre il menu delle sezioni (26/12/2026: «Editor» accanto a un altro pulsante erano troppi).
  function aggiornaBtnPannello() {
    btnPannello.hidden = !COMPUTER || !(home || sessione);
  }
  let tornera = false; // l'ha chiuso un riquadro diventato stretto, non tu
  function mostraPannello(si, ricorda = true, tu = false) {
    tornera = false;
    chiusoDaTe = !si && ricorda;
    if (si && (!COMPUTER || (!sessione && !home))) si = false;
    segnaScorsoEd();
    pannello.hidden = !si;
    document.body.classList.toggle("con-anteprima", si);
    btnPannello.classList.toggle("attiva", si);
    btnPannello.classList.remove("novita-file");
    if (ricorda && !mobile() && !riquadroStretto()) localStorage.setItem("jack_code_pannello", si ? "1" : "0");
    if (si && vista === "codice" && mobile()) { mostraVista("anteprima"); return; }
    pan.vista(vista, si, tu);
    if (si) { disegnaViste(); misuraPannello(); scorriEd(scorsoEd); carica(); }
  }
  const carica = () => {
    if (!sessione) {
      if (vista === "anteprima") mostraVuoto("Ancora nessuna pagina", "Chiedi a Jack di creare un sito o una pagina web: la vedi qui mentre la costruisce.");
      if (vista === "modifiche") { chiudiDiff(); nessunaModifica(); }
      if (vista !== "codice") return;
      azzeraEditor();
      albero.innerHTML = `<div class="ec-nota">Qui compaiono i file della sessione.</div>`;
      return;
    }
    if (vista === "anteprima") caricaAnteprima(); else if (vista === "modifiche") caricaModifiche(); else if (vista === "codice") caricaEditor();
    contaModifiche();
  };
  // Il numero sulla linguetta Modifiche si chiede una volta per chat, col pannello aperto e il PC acceso; poi lo aggiornano i file che cambiano.
  const pcAcceso = () => pcs.some((p) => p.id === sessione?.luogo.pc && p.acceso);
  function contaModifiche() {
    if (sessione && aperto() && contateDi !== conversazioneAttivaId && pcAcceso()) leggiModifiche(true);
  }
  // Il PC della sessione e' tornato: si riprova quello che non aveva potuto dire. Solo quello, o ogni 15 secondi si chiuderebbe il confronto che leggi.
  function pcTornato() {
    const c = pcAcceso(), torna = c && !pcCera;
    pcCera = c;
    if (!torna || !aperto()) return;
    if (fallite.has(vista)) carica(); else contaModifiche();
  }
  btnPannello.addEventListener("click", () => {
    const r = btnPannello.getBoundingClientRect();
    mostraMenu(r.right - 220, r.bottom + 6, Object.keys(VISTE).map((v) => {
      const qui = aperto() && vista === v;
      return { icona: VISTE[v][1], testo: VISTE[v][0], scelta: qui, azione: () => { // quella aperta si richiude
        if (qui) { mostraPannello(false); return; }
        mostraVista(v, true);
        if (!aperto()) mostraPannello(true, true, true);
      } };
    }));
  });
  // Aperta un'altra chat accanto (finestre.js) il pannello coprirebbe questa: si fa da parte, e torna quando c'e' di nuovo posto.
  window.addEventListener("jack-riquadro", () => {
    if (riquadroStretto() && aperto()) { mostraPannello(false, false); tornera = true; }
    else if (!riquadroStretto() && tornera) mostraPannello(true, false);
  });
  pannello.querySelector(".pp-chiudi").addEventListener("click", () => mostraPannello(false));
  pannello.querySelector(".pp-schede").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-vista]");
    if (b) mostraVista(b.dataset.vista, true);
  });
  function mostraVista(v, tu) {
    if (v === "codice" && mobile()) v = "anteprima";  // l'editor c'e' solo al computer
    segnaScorsoEd();
    vista = v;
    novita.delete(v);
    disegnaViste();
    for (const [k, x] of Object.entries(VISTE)) pannello.querySelector(x[2]).hidden = k !== v;
    pannello.querySelector(".pp-ricarica").hidden = v === "terminale" || v === "attivita" || (v === "anteprima" && pan.vero());
    pannello.querySelector(".pp-fuori").hidden = v !== "anteprima" || pan.vero();
    pannello.classList.toggle("largo", v === "codice");
    misuraPannello();
    pan.vista(v, aperto(), tu);
    if (aperto()) { scorriEd(scorsoEd); carica(); }
  }
  pannello.querySelector(".pp-ricarica").addEventListener("click", () => {
    if (vista === "anteprima") { baseQuando = 0; caricaAnteprima(true); } else if (vista === "modifiche") caricaModifiche(); else if (vista === "codice") { cartelleEd = new Map(); caricaEditor(); }
  });

  // Larghezza del pannello: si trascina il bordo sinistro (una per l'editor, una per il resto).
  const maniglia = pannello.querySelector(".pp-maniglia");
  const chiaveLargo = () => "jack_code_largo_" + (pannello.classList.contains("largo") ? "editor" : "pannello");
  const lato = () => document.querySelector(".sidebar:not(.chiusa)")?.getBoundingClientRect().right || 0;
  // Lo spazio della chat col suo pannello: tutta la pagina, o il riquadro se ce ne sono altri accanto (finestre.js).
  function spazio() {
    const p = pannello.getBoundingClientRect(), c = document.querySelector(".area-principale")?.getBoundingClientRect();
    if (document.documentElement.classList.contains("rq") && p.width && c?.width && p.right > c.right) return { fine: p.right, tutto: p.right - c.left, editor: 0.62 * (p.right - c.left) };
    const fra = mobile() ? 0 : 8; // fra un foglio e l'altro, e dal bordo della finestra (--fra, stile-base.css)
    return { fine: window.innerWidth - fra, tutto: window.innerWidth - lato() - 2 * fra, editor: 0.56 * window.innerWidth };
  }
  function limitaLargo(w) {
    return Math.round(Math.max(340, Math.min(w, spazio().tutto - 320)));
  }
  function misuraPannello() {
    if (mobile()) { pannello.style.removeProperty("--pc-largo"); return; }
    const w = Number(localStorage.getItem(chiaveLargo()))
      || (pannello.classList.contains("largo") ? Math.min(spazio().editor, spazio().tutto - 460) : 0);
    if (w) pannello.style.setProperty("--pc-largo", limitaLargo(w) + "px");
    else pannello.style.removeProperty("--pc-largo");
  }
  maniglia.addEventListener("pointerdown", (e) => {
    if (mobile() || e.button !== 0) return;
    e.preventDefault();
    maniglia.setPointerCapture(e.pointerId);
    document.body.classList.add("pp-trascino");
    const muovi = (ev) => pannello.style.setProperty("--pc-largo", limitaLargo(spazio().fine - ev.clientX) + "px");
    const fine = () => {
      maniglia.removeEventListener("pointermove", muovi);
      document.body.classList.remove("pp-trascino");
      localStorage.setItem(chiaveLargo(), String(pannello.getBoundingClientRect().width | 0));
    };
    maniglia.addEventListener("pointermove", muovi);
    maniglia.addEventListener("pointerup", fine, { once: true });
    maniglia.addEventListener("pointercancel", fine, { once: true });
  });
  // Quanto e' larga la colonna della chat: stretta = via le scritte nella riga in alto.
  const colonna = document.querySelector(".area-principale");
  if (colonna && window.ResizeObserver) {
    new ResizeObserver(([v]) => {
      const w = v.contentRect.width;
      document.body.classList.toggle("colonna-stretta", w < 560);
      document.body.classList.toggle("colonna-strettissima", w < 420);
    }).observe(colonna);
  }
  maniglia.addEventListener("dblclick", () => { localStorage.removeItem(chiaveLargo()); misuraPannello(); });
  window.addEventListener("resize", () => { if (aperto()) misuraPannello(); }, { passive: true });
  window.matchMedia("(max-width: 760px)").addEventListener("change", () => { if (vista === "codice" && mobile()) mostraVista("anteprima"); });
  pannello.querySelector(".pp-fuori").addEventListener("click", () => {
    if (base && pagina) window.open(base + perIndirizzo(pagina), "_blank", "noopener");
  });

  // Un'altra chat: il numero, l'elenco dei file e i segni di prima non sono i suoi. Le schede dell'editor restano, sono della cartella.
  function daCapoPannello() {
    ultimaConv = conversazioneAttivaId;
    chiusoDaTe = haScritto = false;
    modificheViste = []; contateDi = ""; nonTutte = false;
    cartelleEd = new Map();
    novita.clear(); fallite.clear();
    pcCera = pcAcceso();
    chiudiDiff();
    disegnaViste();
    pan.cambiata();
  }
  function entraPannello() {
    base = ""; baseQuando = 0; pagine = []; pagina = scelta = "";
    daVedere = null; cambiata = false;
    nate.clear();
    cornice.hidden = true;
    cornice.removeAttribute("src");
    daCapoPannello();
    pan.pagine([]);
    aggiornaBtnPannello();
    btnPannello.classList.remove("novita-file");
    if (!sessione) { mostraPannello(false, false); return; }
    pagina = localStorage.getItem("jack_code_pagina_" + sessione.id) || "";
    if (!mobile() && !riquadroStretto() && localStorage.getItem("jack_code_pannello") === "1") mostraPannello(true, false);
    else mostraPannello(false, false);
  }

  // L'inizio della sessione aperta: «Modifiche» mostra solo cosa e' cambiato da li'.
  function inizioSessione() {
    const c = (typeof conversazioni !== "undefined" ? conversazioni : []).find((x) => x.id === conversazioneAttivaId);
    const t = Date.parse(c?.created_at || "");
    return t ? t / 1000 - 5 : 0;
  }
  // Le modifiche di questa sessione: quelle di questa chat e le tue nell'editor, non quelle di altre chat nella stessa cartella.
  const chiediModifiche = (extra = {}) => api("/api/code/modifiche",
    { json: { progetto: sessione.id, da: inizioSessione(), chat: conversazioneAttivaId, ...extra } });
  function sessioneCambiata() {
    segnaDaSalvare(); // una sessione eliminata non ha piu' niente da salvare
    if (conversazioneAttivaId === ultimaConv) return;
    daCapoPannello();
    controllaIgnora();
    if (sessione && aperto() && vista !== "anteprima") carica(); else contaModifiche();
  }

  function mostraVuoto(titolo, testo) {
    cornice.hidden = true;
    vuoto.hidden = false;
    vuoto.innerHTML = `<div class="pp-vuoto-icona">${IC.browser}</div><div class="pp-vuoto-titolo">${esc(titolo)}</div><div class="pp-vuoto-testo">${esc(testo)}</div>`;
  }

  async function caricaAnteprima(ricarica) {
    if (!sessione) return;
    const id = sessione.id;
    if (!base || Date.now() - baseQuando > 3 * 3600 * 1000 || ricarica) {
      pannello.classList.add("in-caricamento");
      const r = await api("/api/code/anteprima", { json: { progetto: id } });
      pannello.classList.remove("in-caricamento");
      if (sessione?.id !== id) return;
      base = ""; baseQuando = 0;
      fallite.add("anteprima");
      if (!r.ok) { mostraVuoto("Anteprima non disponibile", await erroreDa(r)); return; }
      const d = await r.json();
      if (!d.acceso) {
        const nome = sessione.luogo.pc_nome || "Il PC";
        const pc = pcs.find((x) => x.id === sessione.luogo.pc);
        if (pc && daToccare(pc)) mostraVuoto(`${nome} è scollegato per ora`, "Ricollegalo con un tocco sul suo nome, in alto, per vedere l'anteprima dei siti.");
        else mostraVuoto(`${nome} non risponde`, "Accendilo con Jack aperto per vedere l'anteprima dei siti.");
        return;
      }
      fallite.delete("anteprima");
      base = d.base; baseQuando = Date.now(); pagine = d.pagine || [];
    }
    const mostra = daVedere, vecchia = cambiata;
    daVedere = null; cambiata = false;
    if (mostra !== null && !pagine.includes(pagina)) pagine = [...pagine, pagina]; // appena nata, o .htm
    if (!pagine.includes(pagina)) pagina = pagine[0] || "";
    pan.pagine(pagine.map((p) => ({ nome: p, url: location.origin + base + perIndirizzo(p) })));
    if (pan.vero()) { // le schede ci sono gia': davanti ci va solo quella che Jack ti fa vedere
      if (mostra || (mostra === false && !(laSegue() && pan.sito()))) mostraPagina(pagina, mostra); else if (vecchia) pan.rinfresca(location.origin + base);
      return;
    }
    if (!pagina) {
      btnPagina.hidden = true;
      mostraVuoto("Ancora nessuna pagina", "Chiedi a Jack di creare un sito o una pagina web: la vedi qui mentre la costruisce.");
      return;
    }
    mostraPagina(pagina);
  }
  function mostraPagina(p, chiesta) {
    pagina = p;
    const nata = nate.delete(p);
    if (sessione) localStorage.setItem("jack_code_pagina_" + sessione.id, p);
    if (pan.vero()) { pan.pagina(location.origin + base, perIndirizzo(p), chiesta, nata); return; }
    btnPagina.hidden = false;
    btnPagina.querySelector("span").textContent = p;
    vuoto.hidden = true;
    cornice.hidden = false;
    if (sessione) ricordi(sessione.id, base);
    // Lo stesso indirizzo non ricarica: un segno diverso alla fine (il server non lo guarda).
    cornice.src = `${base}${perIndirizzo(p)}?v=${Date.now()}`;
  }
  btnPagina.addEventListener("click", () => {
    const r = btnPagina.getBoundingClientRect();
    const voci = pagine.map((p) => ({ icona: IC.file, testo: p, azione: () => { scelta = p; mostraPagina(p); } }));
    if (!voci.length) return;
    mostraMenu(r.left, r.bottom + 6, voci);
  });

  let letto = "", giroDiff = 0;                        // il file del confronto aperto; «giro»: una risposta arrivata tardi non copre quella dopo
  let giroMod = 0, disegnatoMod = 0, timerMod = 0;
  let tolto = null;                                    // {chat, percorso, nuovo}: appena fatto «Annulla». Finche' il file resta cosi' si rimette da qui
  const cambiatiMod = new Set();
  function chiudiDiff() { // davanti torna l'elenco
    letto = "";
    giroDiff++;
    diffEl.hidden = true;
    elencoMod.hidden = false;
  }
  function nessunaModifica() {
    elencoMod.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-icona">${IC.file}</div><div class="pp-vuoto-titolo">Nessuna modifica</div>
        <div class="pp-vuoto-testo">Quando Jack cambia un file in questa sessione lo trovi qui, con le righe aggiunte e tolte.</div></div>`;
  }
  // Aprendo la sezione, con Ricarica, dopo «Annulla» e cambiando chat si riparte dall'elenco.
  // «+9 −0» di un file nuovo: lo zero non dice niente
  const piuMeno = (piu, meno) => `${piu || !meno ? `<span class="pp-piu">+${piu || 0}</span>` : ""}${meno ? `<span class="pp-meno">−${meno}</span>` : ""}`;
  async function caricaModifiche() {
    if (!sessione) return;
    chiudiDiff();
    pannello.classList.add("in-caricamento");
    await leggiModifiche();
    pannello.classList.remove("in-caricamento");
  }
  // Che cosa e' cambiato in questa chat: aggiorna il numero e ritorna "" (o perche' il PC non l'ha detto). null: intanto ne hai aperta un'altra.
  async function modificheOra() {
    const id = sessione.id, chat = conversazioneAttivaId, giro = ++giroMod;
    contateDi = chat;
    const r = await chiediModifiche(), errore = r.ok ? "" : await erroreDa(r), d = r.ok ? await r.json() : {};
    if (sessione?.id !== id || conversazioneAttivaId !== chat) return null;
    if (errore) { contateDi = ""; return errore; }
    if (giro > disegnatoMod) { disegnatoMod = giro; modificheViste = d.file || []; nonTutte = d.mancano; aggiornaConta(); chiudiEliminatiEd(); }
    return "";
  }
  // Di quello che elimina, Jack tiene una copia. Un Jack.exe di prima, che non dice nemmeno se ne manca qualcuno, non lo distingue da uno tolto da altri.
  const eliminatoDaJack = (f) => f.stato === "eliminato" && !f.sparito && nonTutte !== undefined;
  // Rilegge elenco e numero senza cambiare quello che hai davanti. dietro: non l'hai chiesto tu, e se il PC non risponde resta com'era.
  async function leggiModifiche(dietro) {
    const errore = await modificheOra();
    if (errore === null || (dietro && errore)) return false;
    fallite[errore ? "add" : "delete"]("modifiche");
    if (errore) { elencoMod.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-testo">${esc(errore)}</div></div>`; return false; }
    const manca = nonTutte ? [el("div", "ec-nota", "Può mancare qualche file cambiato da un comando.")] : [];
    if (!modificheViste.length) { nessunaModifica(); elencoMod.append(...manca); offriRimetti(); return true; }
    const tot = modificheViste.reduce((s, f) => [s[0] + (f.piu || 0), s[1] + (f.meno || 0)], [0, 0]);
    const nuovo = document.createDocumentFragment();
    nuovo.appendChild(el("div", "pp-riassunto", `${modificheViste.length} ${modificheViste.length === 1 ? "file cambiato" : "file cambiati"}
      ${piuMeno(tot[0], tot[1])}`));
    for (const f of modificheViste) {
      const cartellaFile = f.percorso.includes("/") ? f.percorso.slice(0, f.percorso.lastIndexOf("/")) : "";
      const nome = f.percorso.split("/").pop();
      const b = el("button", `pp-file ${f.stato}`, `${f.cartella ? IC.cartella : IC.file}<span class="pp-file-nome">${esc(nome)}</span>
        <span class="pp-file-dove">${esc(cartellaFile)}</span>
        ${f.anche ? '<span class="pp-stato pp-anche">anche altre chat</span>' : ""}
        ${f.stato !== "modificato" ? `<span class="pp-stato">${f.stato}</span>` : ""}
        <span class="pp-numeri">${f.piu != null ? piuMeno(f.piu, f.meno) : ""}</span>${IC.destra}`);
      b.type = "button";
      b.title = f.percorso;
      b.addEventListener("click", () => apriDiff(f));
      nuovo.appendChild(b);
    }
    elencoMod.replaceChildren(nuovo, ...manca);
    offriRimetti();
    return true;
  }
  // Jack cambia dei file mentre guardi Modifiche: l'elenco si aggiorna dietro. Il confronto che stai leggendo resta li', e si rifa' solo se e' suo.
  function modifichePresto(p) {
    if (tolto?.percorso === p && tolto.chat === conversazioneAttivaId) tolto = null;
    cambiatiMod.add(p);
    clearTimeout(timerMod);
    timerMod = setTimeout(async () => {
      const suoi = [...cambiatiMod];
      cambiatiMod.clear();
      if (!sessione || !(await leggiModifiche(true)) || !suoi.some((x) => letto === x || letto.startsWith(x + "/"))) return;
      const f = modificheViste.find((x) => x.percorso === letto);
      if (f) apriDiff(f, true);
      else chiudiDiff(); // e' tornato com'era all'inizio
    }, 400);
  }
  // E' finito un programma, e non si sa che cosa ha cambiato: si rilegge quello che hai davanti, il resto quando lo apri.
  function qualcosaCambiato() {
    contateDi = "";
    if (!sessione || !aperto()) return;
    if (vista === "codice") ridisegnaAlberoPresto(); else if (letto) modifichePresto(letto); else contaModifiche();
  }
  function aggiornaConta() {
    disegnaViste();
  }
  function contaAnche(p) { // un file cambiato adesso, da Jack o da te nell'editor
    if (tolto?.percorso === p && tolto.chat === conversazioneAttivaId) tolto = null;
    if (modificheViste.some((f) => f.percorso === p)) return;
    modificheViste = [...modificheViste, { percorso: p }];
    aggiornaConta();
  }

  async function apriDiff(f, dietro) { // dietro: e' gia' aperto, e resta alla riga che stai leggendo
    if (!sessione) return;
    const giro = ++giroDiff;
    const r = await chiediModifiche({ azione: "differenze", percorso: f.percorso });
    if (giro !== giroDiff) return; // intanto ne hai aperto un altro, o sei tornato all'elenco
    if (!r.ok) { if (!dietro) avviso(await erroreDa(r)); return; }
    const d = await r.json();
    const { scrollTop: su, scrollLeft: lato } = (dietro && diffEl.querySelector(".pd-corpo")) || { scrollTop: 0, scrollLeft: 0 };
    letto = f.percorso;
    elencoMod.hidden = true;
    diffEl.hidden = false;
    diffEl.innerHTML = `<div class="pd-testa">
        <button type="button" class="icona-azione pd-indietro" data-tip="Tutte le modifiche">${IC.indietro}</button>
        <span class="pd-nome" title="${esc(d.percorso)}">${esc(d.percorso)}</span>
        ${d.binario ? "" : piuMeno(d.piu, d.meno)}
        ${d.comando ? "" : `<button type="button" class="pd-annulla">${IC.annulla}<span>Annulla</span></button>`}
      </div><div class="pd-corpo"></div>`;
    diffEl.querySelector(".pd-indietro").addEventListener("click", chiudiDiff);
    diffEl.querySelector(".pd-annulla")?.addEventListener("click", () => riporta({ ...f, anche: d.anche }));
    const corpo = diffEl.querySelector(".pd-corpo");
    if (d.anche) {
      const titoli = d.anche.map((n) => /^la chat («.*»)$/.exec(n)?.[1]).filter(Boolean).join(", ");  // i titoli non si traducono
      corpo.before(el("div", "pd-anche", esc(titoli ? `Ci hanno lavorato anche altre chat (${titoli}): qui vedi tutte le modifiche insieme.`
        : "Ci hanno lavorato anche altre chat: qui vedi tutte le modifiche insieme.")));
    }
    if (d.binario) {
      const nota = d.cartella ? "Cartella eliminata: con «Annulla» torna al suo posto, con dentro tutto."
        : d.era ? `Prima era ${esc(d.era)}: per rimetterlo lì chiedilo a Jack.`
        : d.ora ? `Adesso è ${esc(d.ora)}.`
        : d.comando ? (f.stato === "eliminato" ? "L'ha tolto un comando, e una copia non c'è." : "L'ha cambiato un comando: com'era prima non si sa.")
        : "File troppo grande o non di testo: niente confronto riga per riga.";
      corpo.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-testo">${nota}</div></div>`;
      return;
    }
    // Numeri di riga dalle intestazioni @@ -a,b +c,d @@
    let vecchia = 0, nuova = 0;
    const righe = [];
    for (const r of d.righe || []) {
      const m = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(r);
      if (m) { vecchia = +m[1]; nuova = +m[2]; righe.push(`<div class="pd-riga pd-salto"><span class="pd-n"></span><span class="pd-n"></span><code>⋯</code></div>`); continue; }
      const segno = r[0], testo = esc(r.slice(1)) || " ";
      if (segno === "+") righe.push(`<div class="pd-riga pd-piu"><span class="pd-n"></span><span class="pd-n">${nuova++}</span><code>${testo}</code></div>`);
      else if (segno === "-") righe.push(`<div class="pd-riga pd-meno"><span class="pd-n">${vecchia++}</span><span class="pd-n"></span><code>${testo}</code></div>`);
      else righe.push(`<div class="pd-riga"><span class="pd-n">${vecchia++}</span><span class="pd-n">${nuova++}</span><code>${testo}</code></div>`);
    }
    corpo.innerHTML = righe.join("");
    corpo.scrollTo(lato, su);
  }

  // La sessione di adesso. Se mentre il PC lavora ne apri un'altra, quello che resta da fare o da chiedere non e' suo.
  function ancoraQui() {
    const id = sessione?.id, chat = conversazioneAttivaId;
    return () => sessione?.id === id && conversazioneAttivaId === chat;
  }
  async function riporta(f) {
    const testo = f.stato === "nuovo" ? (f.comando ? `Togliere ${f.percorso}? L'ha creato un comando in questa sessione.` : `Togliere ${f.percorso}? L'ha creato Jack in questa sessione.`)
      : f.comando ? `Riportare ${f.percorso} com'era prima che ci scrivesse Jack?` : `Riportare ${f.percorso} com'era all'inizio della sessione?`;
    const altre = "Ci hanno lavorato anche altre chat: si perdono anche le loro modifiche. La versione di adesso resta tra le copie di Jack.";
    const fuori = "Dopo Jack l'ha cambiato anche un altro programma: si perdono anche quelle modifiche. La versione di adesso resta tra le copie di Jack.";
    const chiedi = (perche) => window.chiediConferma({ titolo: testo, pericolo: !!perche, ok: f.stato === "nuovo" ? "Togli" : "Riporta",
      testo: perche || "La versione di adesso resta tra le copie di Jack." });
    const chat = conversazioneAttivaId, qui = ancoraQui(), manda = (forza) => chiediModifiche({ azione: "riporta", percorso: f.percorso, forza });
    if (!(await chiedi(f.anche && altre)) || !qui()) return;
    let r = await manda(false);
    const no = r.status === 409 && qui() ? await r.clone().json().catch(() => ({})) : {};
    if (no.conflitto) { // ci ha messo mano qualcun altro: si chiede ancora, ma solo per quello che non hai gia' letto
      if (!f.anche && (no.anche?.length ?? 1) && !(await chiedi(altre))) return;
      if (no.fuori && !(await chiedi(fuori))) return;
      if (!qui()) return;
      r = await manda(true);
    }
    if (!r.ok) { avviso(await erroreDa(r)); return; }
    const d = await r.json(), nuovo = f.stato === "nuovo";
    avviso(`${f.percorso}: ${d.esito || "fatto"}.`);
    tolto = d.rimettibile ? { chat, percorso: f.percorso, nuovo } : null;
    if (qui()) await cambiatoQui(f.percorso, nuovo);
  }
  async function cambiatoQui(p, via) {
    fileCambiatoEd(p, via, true);
    await caricaModifiche();
    if (WEB.test(p)) ricaricaPresto();
  }
  function offriRimetti() {
    if (tolto?.chat !== conversazioneAttivaId) return;
    const p = tolto.percorso, riga = el("div", "pp-file pp-tolto", `${IC.file}<span class="pp-file-nome">${esc(p.split("/").pop())}</span>
      <span class="pp-file-dove">${tolto.nuovo ? "tolto" : "modifiche annullate"}</span>
      <button type="button" class="pd-annulla">${IC.annulla}<span>Rimetti</span></button>`);
    riga.title = p;
    riga.querySelector("button").addEventListener("click", () => rimetti(p), { once: true });
    elencoMod.prepend(riga);
  }
  async function rimetti(p) {
    const qui = ancoraQui(), r = await chiediModifiche({ azione: "rimetti", percorso: p });
    if (r.ok || r.status === 409) tolto = null; // 409: intanto e' cambiato, e non c'e' piu' niente da rimettere
    if (!r.ok) avviso(await erroreDa(r));
    if (!qui()) return;
    if (r.ok) await cambiatoQui(p); else await caricaModifiche();
  }

  // L'anteprima si rinfresca dov'e'. Se non la stai guardando lo fa quando ci torni.
  function ricaricaPresto() {
    cambiata = true;
    clearTimeout(timerRicarica);
    timerRicarica = setTimeout(() => { if (cambiata && aperto() && vista === "anteprima") caricaAnteprima(); }, 350);
  }
  // Jack ti fa vedere una pagina. Dopo aver cambiato dei file lo fa ogni volta (glielo dicono le sue istruzioni): un pannello che hai chiuso tu non si
  // riapre, resta il segno sul pulsante, e la trovi davanti quando lo riapri. Se non ha cambiato niente gliel'hai chiesta tu.
  function faVedere(p) {
    daVedere = !daSolo();
    if (daVedere || nate.has(p)) scelta = "";
    pagina = !pan.vero() && pagine.includes(scelta) ? scelta : p; // nel programma la pagina che guardi la sa la scheda (pan.pagina)
    if (mobile() || riquadroStretto() || (chiusoDaTe && daSolo())) btnPannello.classList.add("novita-file");
    else apriSezione("anteprima");
  }
  window.addEventListener("jack-invio-finito", () => { haScritto = false; });
  // Finita una risposta che arrivava dalla diretta. Quello che Jack ha cambiato mentre eri altrove qui non l'ha detto nessuno: si chiede adesso al PC,
  // e vale come detto adesso. Col pannello chiuso si rilegge aprendolo.
  window.addEventListener("jack-seguita", async () => {
    haScritto = false;
    if (!sessione) return;
    if (!aperto()) { contateDi = ""; cartelleEd = new Map(); baseQuando = 0; cambiata = true; return; }
    const prima = new Map(modificheViste.map((f) => [f.percorso, f.quando]));
    if (!(await leggiModifiche(true))) return;
    const ora = new Map(modificheViste.map((f) => [f.percorso, f]));
    for (const p of new Set([...prima.keys(), ...ora.keys()])) {
      const f = ora.get(p);
      if (f?.quando !== prima.get(p)) fileDiJack({ percorso: p, azione: f?.stato !== "eliminato" ? "" : eliminatoDaJack(f) ? "elimina_file" : "sparito" });
    }
    haScritto = false;
  });

  // Jack ha cambiato un file: l'anteprima si aggiorna da sola; una pagina nuova si apre da sola, se non ce n'e' gia' una.
  window.addEventListener("jack-file-pc", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    if (sessione) fileDiJack(d);
  });
  // Un suo comando e' finito, e il PC dice quali file ha cambiato. Uno tolto cosi' non ha una copia: se e' aperto la scheda resta, e lo dice.
  window.addEventListener("jack-comando-pc", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    if (!sessione) return;
    if (!d.cambiati) { qualcosaCambiato(); return; }
    for (const [percorso, azione, ora] of d.cambiati) {
      if (sessioneEd === sessione.id && fileEd.has(percorso)) fileEd.get(percorso).ora = ora;
      fileDiJack({ percorso, azione });
    }
  });
  function fileDiJack(d) {
    const p = String(d.percorso || "");
    const via = d.azione === "elimina_file" || d.azione === "sparito", html = /\.html?$/i.test(p) && !via;
    haScritto = true;
    fileCambiatoEd(p, d.azione === "elimina_file", true);
    if (aperto() && (vista === "modifiche" || laSegue())) modifichePresto(p); else contaAnche(p); // seguendo, il numero giusto lo sa solo il PC
    if (!WEB.test(p) || !COMPUTER) return;
    if (via) pagine = pagine.filter((x) => x !== p);
    if (html && (d.nuovo || d.azione === "nato")) nate.add(p);
    if (html && d.nuovo && (!aperto() || (vista === "anteprima" && !pagine.includes(pagina)))) { faVedere(p); return; }
    if (html && !pagine.includes(p)) pagine = [...pagine, p];
    if (!aperto()) btnPannello.classList.add("novita-file");
    ricaricaPresto();
  }
  // Jack chiede di mostrare una pagina (strumento mostra_anteprima).
  window.addEventListener("jack-anteprima", (e) => {
    if (!sessione || !COMPUTER) return;
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    faVedere(String(d.percorso || "index.html"));
  });

  // ------------------------------------------------------------------ Editor (al computer): file, codice, terminale
  const ED = window.JackEditor;
  const vistaCodice = pannello.querySelector(".pp-codice");
  const albero = vistaCodice.querySelector(".ec-albero");
  const schedeEd = vistaCodice.querySelector(".ec-schede");
  const edBox = vistaCodice.querySelector(".ed");
  const edTesto = edBox.querySelector("textarea");
  const edColori = edBox.querySelector(".ed-colori");
  const edRighe = edBox.querySelector(".ed-righe pre");
  const edVuoto = vistaCodice.querySelector(".ec-vuoto");
  const btnEsegui = vistaCodice.querySelector(".ec-esegui");
  vistaCodice.querySelector(".ec-nuovo").addEventListener("click", () => nuovoFileEd());
  vistaCodice.querySelector(".ec-chiedi").addEventListener("click", () => {
    input.placeholder = "Es. creami il gioco del tris in Python e mostramelo";
    input.focus();
    input.addEventListener("blur", () => { input.placeholder = segnaposto; }, { once: true });
  });
  // Ogni tipo di file ha il suo segno colorato, nell'albero e sulle schede.
  const TIPI_FILE = {
    py: ["py", "#3b82f6"], pyw: ["py", "#3b82f6"], js: ["js", "#d4a106"], mjs: ["js", "#d4a106"], cjs: ["js", "#d4a106"],
    jsx: ["jsx", "#06b6d4"], ts: ["ts", "#2563eb"], tsx: ["tsx", "#2563eb"], html: ["<>", "#ea580c"], htm: ["<>", "#ea580c"],
    css: ["#", "#8b5cf6"], scss: ["#", "#db2777"], json: ["{}", "#78716c"], md: ["M↓", "#64748b"], txt: ["≡", "#64748b"],
    java: ["J", "#dc2626"], c: ["C", "#2563eb"], h: ["H", "#7c3aed"], cpp: ["C+", "#2563eb"], cs: ["C#", "#7c3aed"],
    go: ["go", "#0891b2"], rs: ["rs", "#c2410c"], php: ["php", "#6366f1"], rb: ["rb", "#dc2626"], sh: ["$", "#16a34a"],
    bat: ["$", "#16a34a"], cmd: ["$", "#16a34a"], ps1: ["ps", "#2563eb"], sql: ["db", "#0d9488"], csv: ["≡", "#16a34a"],
    xml: ["<>", "#78716c"], yml: ["yml", "#78716c"], yaml: ["yml", "#78716c"], toml: ["≡", "#78716c"], svg: ["svg", "#f59e0b"],
    png: ["img", "#a855f7"], jpg: ["img", "#a855f7"], jpeg: ["img", "#a855f7"], gif: ["img", "#a855f7"], ico: ["img", "#a855f7"],
  };
  const segnoFile = (nome) => {
    const est = String(nome).toLowerCase().split(".").pop();
    const x = String(nome).includes(".") && TIPI_FILE[est];
    return x ? `<span class="ec-tipo" style="--c:${x[1]}">${esc(x[0])}</span>` : `<span class="ec-tipo ec-tipo-vuoto">${IC.file}</span>`;
  };
  const btnFinestra = vistaCodice.querySelector(".ec-finestra");
  let cartelleEd = new Map();     // cartella -> voci
  let aperteEd = new Set([""]);    // cartelle aperte nell'albero
  let fileEd = new Map();          // percorso -> {testo, salvato, impronta (la versione che hai aperto), sparito (sul PC non c'e' piu'), ora (ha un altro nome), chat (dove l'hai aperto, o ci hai scritto)}
  let ordineEd = [];               // schede aperte
  let postiEd = new Map();         // percorso -> dov'eri: [testo, inizio e fine della selezione, scorrimento]
  let scorsoEd = [0, 0];           // lo scorrimento della casella: con File nascosto lei non lo dice e non lo cambia, si rimette quando torna davanti
  const novitaEd = new Set();      // quelle arrivate mentre scrivevi in un'altra
  let attivoEd = "";
  let volutoEd = "";               // il file scelto per ultimo: uno che arriva dal PC piu' tardi non gli passa davanti
  let sessioneEd = null;
  let timerColoriEd = 0, timerAlberoEd = 0;
  let consegnatoEd = false;        // il non salvato di questo riquadro non e' piu' suo: l'ha preso la pagina che va al suo posto, o hai scelto di perderlo
  const nonSalvato = (f) => !!f && f.testo !== f.salvato;
  const sporco = (p) => nonSalvato(fileEd.get(p));
  const perso = (f) => !!f?.sparito && !f.ora;            // tolto da un comando, o da te: il suo testo c'e' solo qui
  const soloQui = (f) => nonSalvato(f) || perso(f);
  const chiamaEditor = (azione, extra = {}) => api("/api/code/editor", { json: { progetto: sessione.id, azione, ...extra } });

  // Le schede delle altre sessioni: cambiando sessione si mettono da parte cosi' come sono (un salvataggio che stava andando finisce li'), e tornando si
  // ritrovano subito. Quelle salvate si rileggono quando le guardi, come sempre.
  const daParteEd = new Map();     // sessione -> {file, ordine, attivo, aperte, posti}
  function mettiDaParteEd() {
    ricordaPostoEd();
    if (sessioneEd && ordineEd.length) daParteEd.set(sessioneEd, { file: fileEd, ordine: ordineEd, attivo: attivoEd || volutoEd, aperte: aperteEd, posti: postiEd });
  }
  // La casella e' una sola: cambiandole il testo il cursore andrebbe in fondo e la vista in cima.
  function ricordaPostoEd() {
    segnaScorsoEd();
    if (fileEd.has(attivoEd)) postiEd.set(attivoEd, [edTesto.value, edTesto.selectionStart, edTesto.selectionEnd, scorsoEd]);
  }
  const segnaScorsoEd = () => { if (aperto() && vista === "codice") scorsoEd = [edTesto.scrollTop, edTesto.scrollLeft]; };
  const scorriEd = (dove) => { [edTesto.scrollTop, edTesto.scrollLeft] = scorsoEd = dove; sincronizzaEd(); };
  // Qualcosa che c'e' solo qui, in questa sessione o in un'altra. Quelle eliminate non contano: la domanda tornerebbe per sempre.
  // di: solo quello di quella chat, o di una che non c'e' piu' (senno' non lo terrebbe nessuno).
  const daSalvareEd = (di) => !consegnatoEd && [[sessioneEd, fileEd], ...[...daParteEd].map(([id, x]) => [id, x.file])].some(([id, file]) => (!di || di.project_id === id)
    && [...file.values()].some((f) => soloQui(f) && (!di || f.chat === di.id || !conversazioni.some((c) => c.id === f.chat))) && conversazioni.some((c) => c.project_id === id));
  // La pagina non si ricarica da sola (app-nuova.js, finestre.js) finche' c'e' qualcosa da salvare.
  const segnaDaSalvare = () => document.body.classList.toggle("file-da-salvare", daSalvareEd());
  // Una sessione senza messaggi con qualcosa da salvare non e' vuota (chatUsata in chat-base.js): il menu si ridisegna quando comincia, e quando smette.
  const nelMenuEd = () => { if (conversazioneAttivaId && numMessaggi === 0) renderizzaConversazioni(); };

  function azzeraEditor() {
    mettiDaParteEd();
    sessioneEd = sessione?.id || null;
    const mie = daParteEd.get(sessioneEd) || { file: new Map(), ordine: [], attivo: "", aperte: new Set([""]) };
    daParteEd.delete(sessioneEd);
    fileEd = mie.file; ordineEd = mie.ordine; aperteEd = mie.aperte; postiEd = mie.posti || new Map(); cartelleEd = new Map();
    attivoEd = "";
    novitaEd.clear();
    albero.innerHTML = "";
    mostraFileEd(volutoEd = mie.attivo);
    chiudiEliminatiEd();
    apriVolutoEd();
  }
  // Quello che era davanti, se il suo testo qui non c'e' ancora: viene da un riquadro, o il PC non rispondeva.
  const apriVolutoEd = () => { if (!attivoEd && ordineEd.includes(volutoEd)) apriFileEd(volutoEd, false); };
  // Un riquadro diventa la pagina (finestre.js): porta con se' le sue schede e quello che c'e' solo qui.
  function portaViaEd() {
    mettiDaParteEd();
    return [...daParteEd].map(([id, x]) => [id, { file: [...x.file].filter(([, f]) => soloQui(f)), ordine: x.ordine, attivo: x.attivo, aperte: [...x.aperte] }]);
  }
  function rimettiEd(dati) {
    if (!dati?.length) return;
    mettiDaParteEd();
    for (const [id, x] of dati) {
      const mie = daParteEd.get(id) || { file: new Map(), ordine: [], aperte: [] };
      for (const [p, f] of x.file) {
        if (nonSalvato(mie.file.get(p)) && !nonSalvato(f)) continue; // di la' non c'e' piu' sul PC e basta: qui ci hai scritto
        if (nonSalvato(mie.file.get(p)) && mie.file.get(p).testo !== f.testo) avviso(`${p.split("/").pop()} era cambiato in due riquadri: ho tenuto le modifiche di quello rimasto aperto.`, 8000);
        mie.file.set(p, { ...f });
      }
      daParteEd.set(id, { file: mie.file, ordine: [...new Set([...mie.ordine, ...x.ordine])], attivo: x.attivo, aperte: new Set([...mie.aperte, ...x.aperte]) });
    }
    sessioneEd = null; // si riprende da li', anche se la sessione e' questa
    azzeraEditor();
    if (aperto() && vista === "codice") carica();
  }

  async function caricaCartellaEd(percorso) {
    const id = sessione?.id;
    const r = await chiamaEditor("voci", { percorso });
    if (sessione?.id !== id) return false;
    if (!r.ok) { if (!percorso) alberoFallito(await erroreDa(r)); return false; }
    cartelleEd.set(percorso, (await r.json()).voci || []);
    return true;
  }
  // Un elenco che c'era gia' resta, se il PC sparisce mentre lo si rilegge da soli.
  function alberoFallito(errore) {
    fallite.add("codice");
    if (!cartelleEd.has("")) albero.innerHTML = `<div class="ec-nota">${esc(errore)}</div>`;
  }

  // Nell'editor non si girano le cartelle del computer: ci sono solo i file della sessione.
  // - senza cartella (o in un progetto): lo spazio di Jack della sessione, che contiene solo quelli;
  // - in una cartella scelta da te: i file che Jack ha creato o cambiato qui, e quelli che hai aperto o creato.
  const inCartellaTua = () => (sessione?.luogo?.tipo || "cartella") === "cartella";
  async function caricaFileSessione() {
    const errore = await modificheOra();
    if (errore) alberoFallito(errore);
    if (errore !== "") return;
    const cambiati = modificheViste.filter((f) => f.stato !== "eliminato").map((f) => f.percorso);
    const tutti = [...new Set([...cambiati, ...ordineEd])].sort((a, b) => a.localeCompare(b));
    cartelleEd.set("", tutti.map((x) => ({ nome: x, percorso: x, cartella: false })));
  }

  // Ogni volta che entri in File, e quando cambia qualcosa mentre ci sei: l'elenco e il file davanti (le altre schede quando le tocchi). Dei file li
  // crea e li toglie anche un comando di Jack, o un tuo programma.
  async function caricaEditor() {
    if (!sessione) return;
    const id = sessione.id;
    if (sessioneEd !== id) azzeraEditor();
    ricaricaFileEd(attivoEd);
    if (!cartelleEd.has("")) albero.classList.add("in-caricamento");
    fallite.delete("codice");
    if (inCartellaTua()) await caricaFileSessione();
    else for (const c of [...aperteEd]) {
      if (await caricaCartellaEd(c)) continue;
      if (!c || sessione?.id !== id) break; // il PC non risponde: le cartelle aperte restano segnate per quando torna
      aperteEd.delete(c);
    }
    albero.classList.remove("in-caricamento");
    if (!cartelleEd.has("")) return;
    disegnaAlbero();
    apriVolutoEd();
  }

  function disegnaAlbero() {
    if (!sessione || !cartelleEd.has("")) return;
    const frammento = document.createDocumentFragment();
    const nomeTesta = sessione.luogo.tipo === "progetto" ? (sessione.nome || "Progetto") : "File della sessione";
    const testa = el("div", "ec-albero-testa", `<span>${esc(nomeTesta)}</span>`);
    const nuovo = el("button", "icona-azione", IC.piu);
    nuovo.type = "button";
    nuovo.dataset.tip = "Nuovo file";
    nuovo.addEventListener("click", nuovoFileEd);
    testa.appendChild(nuovo);
    frammento.appendChild(testa);
    const giro = (cartella, livello) => {
      for (const v of cartelleEd.get(cartella) || []) {
        if (fileEd.get(v.percorso)?.sparito) continue;
        const b = el("button", "ec-voce" + (v.ignorata ? " ignorata" : "") + (v.percorso === attivoEd ? " attivo" : "") + (sporco(v.percorso) ? " sporco" : ""));
        b.type = "button";
        b.title = v.percorso;
        b.style.paddingLeft = 6 + livello * 13 + "px";
        if (v.cartella) {
          const aperta = aperteEd.has(v.percorso);
          b.innerHTML = `<span class="ec-freccia${aperta ? " aperta" : ""}">${IC.destra}</span>${IC.cartella}<span class="ec-nome">${esc(v.nome)}</span>`;
          b.addEventListener("click", async () => {
            if (aperteEd.has(v.percorso)) aperteEd.delete(v.percorso);
            else {
              aperteEd.add(v.percorso);
              if (!cartelleEd.has(v.percorso) && !(await caricaCartellaEd(v.percorso))) aperteEd.delete(v.percorso);
            }
            disegnaAlbero();
          });
          frammento.appendChild(b);
          if (aperta) giro(v.percorso, livello + 1);
        } else {
          b.innerHTML = `<span class="ec-freccia"></span>${v.segreto ? IC.lucchetto : segnoFile(v.nome)}<span class="ec-nome">${esc(v.nome)}</span>`;
          b.addEventListener("click", () => {
            if (v.segreto) { avviso("File riservato (chiavi, password): per sicurezza si apre solo direttamente sul PC."); return; }
            apriFileEd(v.percorso);
          });
          frammento.appendChild(b);
        }
      }
    };
    giro("", 0);
    if (!(cartelleEd.get("") || []).length) frammento.appendChild(el("div", "ec-nota", "Ancora nessun file: crealo con + o chiedi a Jack."));
    albero.replaceChildren(frammento);
  }
  const ridisegnaAlberoPresto = () => { clearTimeout(timerAlberoEd); timerAlberoEd = setTimeout(() => { if (aperto() && vista === "codice") carica(); }, 400); };

  // Dalla schermata iniziale «Nuovo file» e il primo comando nel Terminale fanno nascere la sessione, sul PC e nella cartella scelti.
  async function sessioneDaPannello(nome, v) {
    if (creando) return false;
    const l = luogoAttuale();
    creando = true;
    try {
      const r = await api("/api/code/sessioni", { json: { pc: l.id, cartella: cartellaDi(l), testo: nome } });
      if (!r.ok) { avviso(await erroreDa(r)); return false; }
      const p = await r.json();
      if (p.avviso) avviso(p.avviso);
      cartellaScelta = null;
      const scritto = input.value; // quello che stavi scrivendo a Jack resta nella casella
      await ricaricaElenco();
      await nuovaConversazione(p.id);
      esciHome();
      if (scritto && !input.value) { input.value = scritto; input.dispatchEvent(new Event("input", { bubbles: true })); }
      if (!sessione) return false; // nel browser: i file li gestisce il pannello del browser
      mostraVista(v, true);
      if (!aperto()) mostraPannello(true, true, true);
      return true;
    } finally {
      creando = false;
    }
  }

  async function nuovoFileEd() {
    const nome = await window.chiediTesto({ titolo: "Nuovo file", testo: "Anche dentro una cartella, per esempio src/app.py.",
      segnaposto: "app.py", ok: "Crea", controlla: (v) => (/[<>:"|?*]/.test(v.replace(/^[a-z]:/i, "")) ? "Il nome non può contenere < > : \" | ? *" : "") });
    const p = String(nome || "").trim().replace(/\\/g, "/").replace(/^\/+/, "");
    if (!p) return;
    if (!sessione && !(await sessioneDaPannello(p.replace(/\.[^./]+$/, ""), "codice"))) return;
    if (fileEd.has(p)) { apriFileEd(p); return; }
    fileEd.set(p, { testo: "", salvato: null, impronta: "", chat: conversazioneAttivaId });
    apriFileEd(p);
    salvaEd(p).then(ridisegnaAlberoPresto);
  }

  // Come sul PC (_testo_e_forma in pc_strumenti.py): se non e' UTF-8 ha gli accenti di una volta di Windows (un CSV di Excel, un .bat), e
  // salvandolo il PC glieli lascia. Con uno zero fra i byte non e' un testo.
  function decodifica(b64) {
    const byte = Uint8Array.from(atob(b64 || ""), (c) => c.charCodeAt(0));
    if (byte.includes(0)) return null;
    let testo;
    try { testo = new TextDecoder("utf-8", { fatal: true }).decode(byte); } catch { testo = new TextDecoder("windows-1252").decode(byte); }
    return testo.replace(/\r\n/g, "\n");
  }
  // Oltre i due milioni di byte il PC non salva (MAX_SCRITTURA): un file cosi' si legge e basta. Si contano solo se il testo e' gia' lungo.
  const troppoGrande = (testo) => testo.length > 2e6 / 3 && new Blob([testo]).size > 2e6;

  // vista: la versione che hai gia' aperto. Se e' ancora quella, o il file non c'e' piu', ritorna solo «sparito».
  // null: non si aprira' (non c'e' piu', o non e' di testo). undefined: adesso no (il PC non risponde, o hai aperto un'altra sessione).
  async function leggiFileEd(p, vista) {
    const id = sessione.id;
    const r = await chiamaEditor("apri", { percorso: p, vista });
    if (sessione?.id !== id || sessioneEd !== id) return undefined;
    if (!r.ok) {
      const errore = await erroreDa(r), via = / non esiste\.$/.test(errore); // risolvi in pc_strumenti.py
      if (!vista) avviso(errore);
      return !via ? undefined : vista ? { sparito: true } : null;
    }
    const d = await r.json();
    if (d.uguale) return { sparito: false };
    const testo = decodifica(d.b64);
    if (testo === null) { avviso("Questo file non è di testo: non si apre nell'editor."); return null; }
    return { testo, salvato: testo, impronta: d.impronta, sparito: false };
  }

  async function apriFileEd(p, fuoco = true) {
    if (!sessione) return;
    const nuova = !ordineEd.includes(p), cursore = document.activeElement;
    volutoEd = p;
    if (!fileEd.has(p)) {
      const letto = await leggiFileEd(p);
      if (letto === null) { if (!nuova) chiudiFileEd(p, true); ridisegnaAlberoPresto(); }
      if (!letto || !(nuova || ordineEd.includes(p))) return; // la scheda intanto l'hai chiusa
      if (!fileEd.has(p)) fileEd.set(p, { ...letto, chat: conversazioneAttivaId }); // chiesto due volte di fila: vale la prima, ci stai magari gia' scrivendo
    } else ricaricaFileEd(p);
    if (!ordineEd.includes(p)) ordineEd.push(p);
    // Intanto ne hai aperto un altro, o ti sei rimesso a scrivere in quello che hai davanti: la casella e' una sola, e non si cambia sotto le dita.
    if (volutoEd !== p) { if (nuova) novitaEd.add(p); disegnaSchedeEd(); return; }
    mostraFileEd(p);
    if (fuoco && (document.activeElement === cursore || !document.activeElement?.matches("input, textarea"))) edTesto.focus({ preventScroll: true }); // non se intanto scrivi a Jack
  }

  // Un file aperto si rilegge quando lo guardi: intanto puo' averlo cambiato Jack, un'altra chat o un altro programma.
  async function ricaricaFileEd(p) {
    const f = fileEd.get(p), vista = f?.impronta;
    if (!vista) return;
    const letto = await leggiFileEd(p, vista);
    if (!letto || fileEd.get(p) !== f || f.impronta !== vista) return;
    const era = f.sparito;
    f.sparito = letto.sparito;
    // Se ci hai scritto resta la tua, che e' piu' nuova: quella del PC si unisce salvando.
    if (letto.testo !== undefined && !nonSalvato(f)) { Object.assign(f, letto); testoNuovoEd(p, letto.testo); }
    if (!!era === f.sparito) return;
    disegnaAlbero();
    if (p === attivoEd) statoEd(); else segnaDaSalvare();
    nelMenuEd();
  }
  // Il file aperto e' cambiato: il testo nuovo al posto del vecchio, con il cursore dov'era.
  function testoNuovoEd(p, testo) {
    if (p !== attivoEd || edTesto.value === testo) return;
    const prima = edTesto.value, su = edTesto.scrollTop;
    const a = ED.segui(prima, testo, edTesto.selectionStart), b = ED.segui(prima, testo, edTesto.selectionEnd);
    edTesto.value = testo;
    edTesto.setSelectionRange(a, Math.max(a, b));
    edTesto.scrollTop = su;
    coloraEd();
    statoEd();
  }

  window.addEventListener("focus", () => { if (sessione && aperto() && vista === "codice") ricaricaFileEd(attivoEd); });

  // Le altre finestre su questa cartella (chat affiancate, altre schede): chi cambia un file lo dice alle altre.
  const radio = window.BroadcastChannel ? new BroadcastChannel("jack-file-pc") : null;
  const dilloAlleAltre = (p, eliminato) => radio?.postMessage({ pc: sessione.luogo.pc, cartella: sessione.luogo.cartella, p, eliminato });
  radio?.addEventListener("message", ({ data: d }) => {
    if (sessione && d.pc === sessione.luogo.pc && d.cartella === sessione.luogo.cartella) fileCambiatoEd(d.p, d.eliminato);
  });

  // Jack (o «Annulla» in Modifiche) ha cambiato un file: l'editor lo rilegge, se non lo stai modificando tu.
  function fileCambiatoEd(p, eliminato, qui) {
    if (qui) dilloAlleAltre(p, eliminato);
    if (!sessione || sessioneEd !== sessione.id) return;
    if (ordineEd.includes(p) && !sporco(p)) {
      if (eliminato) chiudiFileEd(p, true);
      else ricaricaFileEd(p);
    }
    ridisegnaAlberoPresto();
  }

  function mostraFileEd(p) {
    const prima = attivoEd;
    ricordaPostoEd();
    attivoEd = p && fileEd.has(p) ? p : "";
    novitaEd.delete(p);
    edBox.hidden = !attivoEd;
    edVuoto.hidden = !!attivoEd;
    const cmd = attivoEd ? comandoPer(attivoEd) : "";
    btnEsegui.hidden = !cmd;
    btnFinestra.hidden = !cmd || cmd === "anteprima" || !suWindows(); // altrove una finestra per le scritte non c'e', e quelle dei giochi si aprono lo stesso
    const testo = fileEd.get(attivoEd)?.testo;
    if (attivoEd && (attivoEd !== prima || edTesto.value !== testo)) { // quello che hai gia' davanti resta dov'e'
      const [era, da, a, scorso] = postiEd.get(attivoEd) || ["", 0, 0, [0, 0]];
      edTesto.value = testo;
      edTesto.setSelectionRange(ED.segui(era, testo, da), ED.segui(era, testo, a));
      scorriEd(scorso);
      coloraEd();
    }
    statoEd();
    disegnaSchedeEd();
    disegnaAlbero();
  }

  function disegnaSchedeEd() {
    schedeEd.innerHTML = "";
    for (const p of ordineEd) {
      const s = el("div", "ec-scheda" + (p === attivoEd ? " attiva" : "") + (sporco(p) ? " sporca" : "") + (novitaEd.has(p) ? " novita" : ""));
      s.setAttribute("role", "tab");
      s.title = p;
      s.innerHTML = `${segnoFile(p.split("/").pop())}<span class="ec-scheda-nome">${esc(p.split("/").pop())}</span>`;
      const x = el("button", "ec-scheda-x", IC.x);
      x.type = "button";
      x.setAttribute("aria-label", "Chiudi " + p);
      x.addEventListener("click", (e) => { e.stopPropagation(); chiudiFileEd(p); });
      s.appendChild(x);
      s.addEventListener("click", () => apriFileEd(p));
      s.addEventListener("auxclick", (e) => { if (e.button === 1) chiudiFileEd(p); });
      schedeEd.appendChild(s);
    }
    schedeEd.querySelector(".attiva")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  // I file che Jack ha eliminato mentre eri in un'altra sessione: la scheda si chiude, come quando lo fa sotto i tuoi occhi (con «Annulla» tornano).
  function chiudiEliminatiEd() {
    if (sessioneEd !== sessione?.id) return;
    for (const f of modificheViste) if (eliminatoDaJack(f) && ordineEd.includes(f.percorso) && !sporco(f.percorso)) chiudiFileEd(f.percorso, true);
  }

  async function chiudiFileEd(p, senzaChiedere) {
    const f = fileEd.get(p);
    if (!senzaChiedere && soloQui(f) && !(await window.chiediConferma({ titolo: `Chiudere ${p.split("/").pop()}?`, ok: "Chiudi senza salvare", pericolo: true,
      testo: perso(f) ? "Sul PC non c'è più: se lo chiudi adesso lo perdi." : "Ha modifiche non salvate: se lo chiudi adesso le perdi." }))) return;
    ordineEd = ordineEd.filter((x) => x !== p);
    fileEd.delete(p);
    postiEd.delete(p);
    nelMenuEd();
    if (attivoEd && attivoEd !== p) { segnaDaSalvare(); disegnaSchedeEd(); return; }
    const accanto = ordineEd.at(-1) || "";
    mostraFileEd(accanto);
    if (accanto && !attivoEd) apriFileEd(accanto, false); // una che Jack ha aperto dietro, mai guardata: il testo si legge adesso
  }

  function coloraEd() {
    if (!attivoEd) return;
    const t = edTesto.value;
    if (ED) ED.dipingi(edColori, t, ED.lingua(attivoEd.split("/").pop()));
    else edColori.textContent = t + "\n";
    const n = t.split("\n").length;
    if (edRighe.dataset.n !== String(n)) {
      edRighe.dataset.n = String(n);
      edRighe.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
      edBox.style.setProperty("--cifre", String(String(n).length));
    }
    sincronizzaEd();
  }
  function sincronizzaEd() {
    edColori.style.transform = `translate(${-edTesto.scrollLeft}px, ${-edTesto.scrollTop}px)`;
    edRighe.style.transform = `translateY(${-edTesto.scrollTop}px)`;
  }
  function statoEd() {
    segnaDaSalvare();
    const pos = vistaCodice.querySelector(".ec-pos");
    const lingua = vistaCodice.querySelector(".ec-lingua");
    const salvato = vistaCodice.querySelector(".ec-salvato");
    if (!attivoEd) { pos.textContent = lingua.textContent = salvato.textContent = ""; return; }
    if (ED) {
      const [r, c] = ED.riga_colonna(edTesto.value, edTesto.selectionStart);
      pos.textContent = `Riga ${r}, col ${c}`;
      lingua.textContent = ED.ETICHETTE?.[ED.lingua(attivoEd.split("/").pop())] || "";
    }
    const mio = sporco(attivoEd), grande = troppoGrande(edTesto.value), sparito = !!fileEd.get(attivoEd)?.sparito;
    edTesto.readOnly = grande && !mio;
    salvato.textContent = grande ? (mio ? "Troppo grande: così non si salva" : "Troppo grande: si può solo leggere")
      : sparito ? "Non c'è più · Ctrl+S per rimetterlo" : mio ? "Non salvato · Ctrl+S" : "Salvato";
    salvato.classList.toggle("da-salvare", mio || sparito);
  }

  // Un salvataggio alla volta per file: se ne arriva un altro intanto, riparte alla fine con il testo nuovo.
  const salvataggi = new Map();
  function salvaEd(p = attivoEd) {
    const f = fileEd.get(p);
    if (!f || !sessione) return Promise.resolve(true);
    // La sessione di adesso: se intanto ne apri un'altra, il file resta di questa.
    const dove = { progetto: sessione.id, azione: "salva", percorso: p, chat: conversazioneAttivaId };
    const prima = salvataggi.get(p) || Promise.resolve(true);
    const ora = prima.then(() => salvaOra(p, f, dove));
    salvataggi.set(p, ora);
    ora.finally(() => { if (salvataggi.get(p) === ora) salvataggi.delete(p); });
    return ora;
  }
  async function salvaOra(p, f, dove) {
    if (!nonSalvato(f) && !f.sparito) return true;
    const e = await ED.salva(f, p, (dati) => apiCode("/api/code/editor", { json: { ...dove, ...dati } }));
    if (e.ok && f.sparito) { f.sparito = false; ridisegnaAlberoPresto(); }
    if (fileEd.get(p) !== f) { // hai aperto un'altra sessione, o chiuso il file
      segnaDaSalvare();
      if (e.errore) avviso(`${p.split("/").pop()} non salvato: ${e.errore}`);
      return !!e.ok;
    }
    if (e.conflitto === "esiste") { // «Nuovo file» col nome di uno che c'e' gia': si apre quello
      fileEd.delete(p);
      await apriFileEd(p);
      avviso("Questo file c'era già: l'ho aperto.");
      return false;
    }
    if (!e.ok) {
      if (e.errore) avviso(`${p.split("/").pop()} non salvato: ${e.errore}`);
      return false;
    }
    dilloAlleAltre(p);
    if (dove.chat === conversazioneAttivaId) contaAnche(p);
    if (e.testo !== undefined) testoNuovoEd(p, e.testo);
    if (p === attivoEd) statoEd();
    disegnaSchedeEd();
    disegnaAlbero();
    if (WEB.test(p)) ricaricaPresto();
    return true;
  }

  function applicaEd(r) {
    if (!r || edTesto.readOnly) return;
    edTesto.setSelectionRange(r.da, r.a);
    let fatto = false;
    try { fatto = document.execCommand("insertText", false, r.inserisci); } catch { /* si ripiega sotto */ }
    if (!fatto || edTesto.value.slice(r.da, r.da + r.inserisci.length) !== r.inserisci) edTesto.setRangeText(r.inserisci, r.da, r.a, "end");
    if (r.sel) edTesto.setSelectionRange(r.sel[0], r.sel[1]);
    edTesto.dispatchEvent(new Event("input"));
  }

  edTesto.addEventListener("input", () => {
    if (!attivoEd) return;
    const f = fileEd.get(attivoEd), eraPulito = !nonSalvato(f);
    f.testo = edTesto.value;
    f.chat = conversazioneAttivaId;
    cancelAnimationFrame(timerColoriEd);
    timerColoriEd = requestAnimationFrame(coloraEd);
    statoEd();
    if (eraPulito === sporco(attivoEd)) { disegnaSchedeEd(); disegnaAlbero(); nelMenuEd(); }
  });
  for (const ev of ["focus", "input"]) edTesto.addEventListener(ev, () => { volutoEd = attivoEd; });
  edTesto.addEventListener("scroll", sincronizzaEd, { passive: true });
  for (const ev of ["keyup", "click"]) edTesto.addEventListener(ev, statoEd);
  edTesto.addEventListener("keydown", (e) => {
    if (!attivoEd || e.isComposing) return;
    const mod = e.ctrlKey || e.metaKey, k = e.key;
    if (mod && k.toLowerCase() === "s") { e.preventDefault(); salvaEd(); return; }
    if (mod && k === "Enter") { e.preventDefault(); eseguiEd(); return; }
    if (!ED) return;
    const a = edTesto.selectionStart, b = edTesto.selectionEnd, t = edTesto.value, nome = attivoEd.split("/").pop();
    let r = null;
    if (mod && k === "/") r = ED.commento(t, a, b, nome);
    else if (mod && k.toLowerCase() === "d") r = ED.duplica(t, a, b);
    else if (e.altKey && (k === "ArrowUp" || k === "ArrowDown")) r = ED.sposta(t, a, b, k === "ArrowUp");
    else if (k === "Tab" && !mod) r = ED.tab(t, a, b, nome, e.shiftKey);
    else if (k === "Enter" && !mod && !e.shiftKey) r = ED.invio(t, a, b, nome);
    else if (k === "Backspace" && !mod) r = ED.backspace(t, a, b);
    else if (k.length === 1 && !mod && !e.altKey) r = ED.carattere(t, a, b, k);
    if (r) { e.preventDefault(); applicaEd(r); }
  });
  // Ctrl+S anche fuori dalla casella, quando l'editor e' aperto.
  document.addEventListener("keydown", (e) => {
    if (e.defaultPrevented) return;
    if (vista === "codice" && aperto() && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); salvaEd(); }
  });
  window.addEventListener("beforeunload", (e) => { if (daSalvareEd()) { e.preventDefault(); e.returnValue = ""; } });

  // Come si avvia un file, dall'estensione. Le pagine web si aprono nell'Anteprima. Su Mac e Linux «python» di solito non c'e': c'e' «python3».
  const suWindows = () => /\\|^[a-z]:/i.test(sessione?.luogo?.cartella || "");
  function comandoPer(p) {
    const win = suWindows();
    const q = `"${win ? p.replace(/\//g, "\\") : p}"`;
    const est = (p.split(".").pop() || "").toLowerCase();
    return ({
      py: `python${win ? "" : "3"} ${q}`, pyw: `python${win ? "w" : "3"} ${q}`, js: `node ${q}`, mjs: `node ${q}`, cjs: `node ${q}`, ts: `npx --yes tsx ${q}`,
      bat: q, cmd: q, ps1: `powershell -NoProfile -ExecutionPolicy Bypass -File ${q}`, sh: `bash ${q}`, rb: `ruby ${q}`,
      php: `php ${q}`, go: `go run ${q}`, java: `java ${q}`, lua: `lua ${q}`, r: `Rscript ${q}`, html: "anteprima", htm: "anteprima",
    })[est] || "";
  }

  async function eseguiEd(inFinestra) {
    if (!attivoEd) return;
    const p = attivoEd, id = sessione.id, cmd = comandoPer(p);
    if (!cmd) { avviso("Questo tipo di file non si avvia da qui: usa il Terminale."); return; }
    // Anche gli altri file: il programma, o la pagina, puo' usarli. Uno alla volta; se uno non si salva ci si ferma.
    for (const x of ordineEd.filter(sporco)) if (!(await salvaEd(x)) || sessione?.id !== id) return;
    if (cmd === "anteprima") {
      pagina = scelta = p;
      daVedere = "tua";
      mostraVista("anteprima");
      return;
    }
    lancia(inFinestra ? "avvia" : "comando", cmd);
  }
  btnEsegui.addEventListener("click", () => eseguiEd(false));
  btnFinestra.addEventListener("click", () => eseguiEd(true));

  // Il programma va nel Terminale, dove gli si puo' anche rispondere. «In una finestra»: i giochi e i programmi con finestre loro.
  async function lancia(azione, comando) {
    if (!sessione) return;
    if (azione === "comando") { mostraVista("terminale", true); pan.lancia(comando); return; }
    const r = await apiCode("/api/code/editor", { json: { progetto: sessione.id, azione, comando, chat: conversazioneAttivaId } }).catch(() => null);
    avviso(!r || r.status === 0 ? "Connessione assente: riprova." : r.ok ? `Aperto in una finestra su ${sessione.luogo.pc_nome || "PC"}.` : await erroreDa(r));
  }

  // Jack apre una sezione del pannello (strumento mostra_sezione).
  window.addEventListener("jack-sezione", (e) => {
    let d = e.detail;
    try { if (typeof d === "string") d = JSON.parse(d); } catch { return; }
    const v = { modifiche: "modifiche", terminale: "terminale", attivita: "attivita", browser: "anteprima", file: "codice" }[d?.sezione];
    if (!v || !sessione) return;
    if (chiusoDaTe && laSegue()) btnPannello.classList.add("novita-file");
    else if (v === "terminale" && d.numero && COMPUTER && !mobile() && !riquadroStretto() && !scriviQui()) pan.mostraProgramma(Number(d.numero));
    else apriSezione(v);
  });
  // Jack apre un file nell'editor (strumento mostra_nell_editor): al computer si apre da solo.
  window.addEventListener("jack-editor", async (e) => {
    if (!sessione || !COMPUTER) return;
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const p = String(d.percorso || "").replace(/^\/+/, "");
    if (!p) return;
    if (mobile()) { btnPannello.classList.add("novita-file"); return; }
    const scrivi = document.activeElement === edTesto && scriviQui();
    if ((chiusoDaTe && daSolo()) || riquadroStretto()) btnPannello.classList.add("novita-file"); // un programma nuovo lo apre da solo: come faVedere
    else apriSezione("codice");
    if (sessioneEd !== sessione.id) azzeraEditor();
    if (attivoEd === p) { volutoEd = p; return; }
    if (!attivoEd || !scrivi) { apriFileEd(p, false); return; }
    // La casella e' una sola per tutti i file: se ci stai scrivendo il testo non cambia sotto le dita, e quello nuovo e' una scheda in piu'.
    if (!ordineEd.includes(p)) ordineEd.push(p);
    novitaEd.add(p);
    disegnaSchedeEd();
  });

  // ------------------------------------------------------------------ lo schermo di un PC: una tendina in cima alla chat
  // Si guarda e basta: il PC lo comanda Jack dalla chat («abbassa la luminosità del PC1»). Al computer si apre solo col pulsante,
  // che c'e' se hai un ALTRO computer acceso. Sul telefono si apre anche da sola mentre Jack usa mouse e tastiera, e si richiude
  // quando ha finito; se la chiudi tu, in quella chat non torna.
  let tendina = null;
  const btnSchermo = el("button", "icona-azione btn-schermo-code", IC.schermo);
  btnSchermo.id = "btn-schermo-code";
  btnSchermo.type = "button";
  btnSchermo.hidden = true;
  btnSchermo.dataset.tip = "Schermo del PC";
  document.querySelector("header .header-azioni")?.prepend(btnSchermo);
  // Dal browser non si sa quale dei PC hai davanti: se ce n'e' uno solo e' quasi sempre quello, e non si offre.
  const pcDaGuardare = () => {
    const altri = pcs.filter((p) => p.acceso && !p.questo && p.id !== idQui);
    return COMPUTER && !idQui && !pcs.some((p) => p.questo) && altri.length < 2 ? [] : altri;
  };
  const chiuseDaTe = new Set(); // le chat dove hai chiuso lo schermo
  let daSola = false;           // l'ha aperta Jack, non tu
  function aggiornaBtnSchermo() {
    btnSchermo.hidden = !pcDaGuardare().length && !tendina;
    tendina?.pc();
  }
  window.addEventListener("jack-code-pc", aggiornaBtnSchermo);
  btnSchermo.addEventListener("click", () => {
    if (tendina) { tendina.chiudi(true); return; }
    daSola = false;
    const l = sessione?.luogo;
    const lista = pcDaGuardare();
    apriSchermo(lista.find((p) => p.id === l?.pc) || lista[0]);
  });
  window.addEventListener("jack-schermo-pc", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const p = pcs.find((x) => x.id === d.pc) || { id: d.pc, nome: d.nome || "PC", acceso: true };
    if (COMPUTER || p.questo || p.id === idQui || chiuseDaTe.has(conversazioneAttivaId)) return;
    if (!tendina) daSola = true;
    apriSchermo(p);
  });
  window.addEventListener("jack-invio-finito", () => { if (daSola) tendina?.chiudi(); });

  function apriSchermo(p) {
    if (!p?.id) return;
    if (tendina) { tendina.vai(p); return; }
    const t = el("section", "code-tendina");
    t.setAttribute("aria-label", "Schermo del PC");
    t.innerHTML = `
      <div class="ct-testa">
        <span class="ct-punto"></span>
        <div class="ct-pc"></div>
        <span class="ct-stato"></span>
        <span class="pp-spazio"></span>
        <button type="button" class="ct-btn ct-grande" aria-label="Più grande">${IC.espandi}</button>
        <button type="button" class="ct-btn ct-piega" aria-label="Piega">${IC.su}</button>
        <button type="button" class="ct-btn ct-chiudi" aria-label="Chiudi">${IC.x}</button>
      </div>
      <div class="ct-corpo">
        <img class="ct-img" alt="" draggable="false" hidden>
        <div class="ct-attesa"><span class="sr-giro"></span><span class="ct-attesa-testo"></span></div>
      </div>`;
    document.body.appendChild(t);
    const corpo = t.querySelector(".ct-corpo");
    const img = t.querySelector(".ct-img");
    const attesa = t.querySelector(".ct-attesa");
    const statoEl = t.querySelector(".ct-stato");
    const scelta = t.querySelector(".ct-pc");
    let vivo = true, piegata = false, impronta = "", sveglia = null, attuale = p, errori = 0;
    const dormi = (ms) => new Promise((ok) => { const x = setTimeout(ok, ms); sveglia = () => { clearTimeout(x); ok(); }; });
    const presto = () => { const s = sveglia; sveglia = null; s?.(); };

    // Sta sopra la chat, centrata nella colonna dei messaggi (anche con l'editor aperto accanto).
    function posiziona() {
      const zona = messaggi.getBoundingClientRect();
      const testaH = document.querySelector("header")?.getBoundingClientRect().bottom || 0;
      const largo = Math.min(t.classList.contains("grande") ? 980 : 560, zona.width - 24);
      t.style.width = largo + "px";
      t.style.left = zona.left + (zona.width - largo) / 2 + "px";
      t.style.top = Math.max(8, testaH + 8) + "px";
      faiPosto();
    }
    // I messaggi cominciano sotto la tendina: in una chat corta copriva la risposta («Ho chiuso WhatsApp») e sembrava che
    // Jack non avesse fatto niente (22/12/2026). Chi e' in fondo alla chat ci resta.
    function faiPosto() {
      const posto = vivo ? Math.max(0, Math.round(t.offsetTop + t.offsetHeight + 12 - messaggi.getBoundingClientRect().top)) : 0;
      if (messaggi.style.getPropertyValue("--posto-tendina") === posto + "px") return;
      const inFondo = messaggi.scrollHeight - messaggi.scrollTop - messaggi.clientHeight < 40;
      messaggi.style.setProperty("--posto-tendina", posto + "px");
      messaggi.classList.toggle("con-tendina", posto > 0);
      if (inFondo) messaggi.scrollTop = messaggi.scrollHeight;
    }
    t.querySelector(".ct-corpo").addEventListener("transitionend", (e) => { if (e.propertyName === "max-height") faiPosto(); });
    const osserva = new ResizeObserver(posiziona);
    osserva.observe(messaggi);
    window.addEventListener("resize", posiziona, { passive: true });

    function disegnaScelta() {
      const lista = pcDaGuardare();
      if (!lista.some((x) => x.id === attuale.id)) lista.unshift(attuale);
      scelta.innerHTML = lista.length > 1
        ? lista.map((x) => `<button type="button" class="ct-pc-voce${x.id === attuale.id ? " scelto" : ""}" data-pc="${esc(x.id)}">${esc(x.nome)}</button>`).join("")
        : `<b>${esc(attuale.nome || "PC")}</b>`;
    }
    scelta.addEventListener("click", (e) => {
      const b = e.target.closest(".ct-pc-voce");
      if (b && b.dataset.pc !== attuale.id) vai(pcs.find((x) => x.id === b.dataset.pc));
    });
    function messaggio(testo) {
      attesa.hidden = false;
      attesa.innerHTML = `<span class="ct-attesa-testo">${esc(testo)}</span>`;
      t.classList.remove("in-diretta");
      statoEl.textContent = "Non collegato";
    }
    function vai(nuovo) {
      if (!nuovo) return;
      attuale = nuovo;
      impronta = "";
      img.hidden = true;
      attesa.hidden = false;
      attesa.innerHTML = `<span class="sr-giro"></span><span class="ct-attesa-testo"></span>`;
      statoEl.textContent = "";
      t.classList.remove("in-diretta");
      if (piegata) piega(false);
      disegnaScelta();
      presto();
    }
    function piega(si) {
      piegata = si;
      t.classList.toggle("piegata", si);
      t.querySelector(".ct-piega").innerHTML = si ? IC.giu : IC.su;
      t.querySelector(".ct-piega").setAttribute("aria-label", si ? "Apri" : "Piega");
      setTimeout(faiPosto, 400); // dove le animazioni sono spente «transitionend» non arriva
      if (!si) presto();
    }
    async function ciclo() {
      while (vivo) {
        if (document.hidden || piegata) { await dormi(700); continue; }
        const t0 = performance.now();
        const pc = attuale;
        const largo = Math.round(Math.min(1400, Math.max(480, corpo.clientWidth * Math.min(2, window.devicePixelRatio || 1))));
        let r = null;
        try { r = await api("/api/code/schermo", { json: { pc: pc.id, h: impronta, largo, qualita: mobile() ? 50 : 58 } }); } catch { /* rete */ }
        if (!vivo) return;
        if (pc !== attuale) continue;
        if (!r || !r.ok) {
          const testo = r && r.status !== 0 ? await erroreDa(r) : "Connessione persa: riprovo";
          errori++;
          if (errori >= 2 || img.hidden) messaggio(testo);
          await dormi(Math.min(8000, 1500 * errori));
          continue;
        }
        errori = 0;
        const d = await r.json();
        if (d.img) {
          img.src = "data:image/jpeg;base64," + d.img;
          img.hidden = false;
        }
        impronta = d.h || "";
        attesa.hidden = true;
        t.classList.add("in-diretta");
        statoEl.textContent = "In diretta";
        await dormi(Math.max(0, (d.img ? 110 : 240) - (performance.now() - t0)));
      }
    }
    function chiudi(tu = false) {
      if (!vivo) return;
      if (tu === true) chiuseDaTe.add(conversazioneAttivaId);
      vivo = false;
      presto();
      osserva.disconnect();
      window.removeEventListener("resize", posiziona);
      faiPosto();
      t.classList.add("esce");
      setTimeout(() => t.remove(), 200);
      btnSchermo.classList.remove("attiva");
      tendina = null;
      daSola = false;
      aggiornaBtnSchermo();
    }
    const grande = () => { daSola = false; t.classList.toggle("grande"); posiziona(); presto(); };
    t.querySelector(".ct-chiudi").addEventListener("click", () => chiudi(true));
    t.querySelector(".ct-piega").addEventListener("click", () => piega(!piegata));
    t.querySelector(".ct-grande").addEventListener("click", grande);
    t.querySelector(".ct-testa").addEventListener("click", (e) => { if (piegata && !e.target.closest("button")) piega(false); });
    img.addEventListener("click", grande);
    tendina = { vai: (x) => { vai(x); if (piegata) piega(false); }, chiudi, pc: disegnaScelta };
    btnSchermo.classList.add("attiva");
    disegnaScelta();
    posiziona();
    ciclo();
  }

  // ------------------------------------------------------------------ avvio
  if (typeof statoAccount !== "undefined" && statoAccount?.username) { aggiornaAccount(statoAccount); caricaPc(); }
  // Su una copia si lavora coi file online, o con un computer che la sa fare (collegamento_pc.VERSIONE_COPIA).
  function puoCopia() {
    const l = home || !sessione ? luogoAttuale() : sessione.luogo, id = l?.pc || l?.id;
    return !id || id === "browser" || !!pcs.find((p) => p.id === id)?.copia;
  }
  window.JackCode = {
    puoCopia, apriHome, esciHome, nuovaIn: nuovaInCartella, apriCollega, caricaPc, apriSchermo,
    modo: () => { controllaIgnora(); return modoCode; }, // «Ignora» vale solo nella sessione in cui e' stata accesa
    // La pagina davanti nel Browser qui accanto. Se la sessione lavora su un altro computer Jack non ci arriva: allora niente.
    guardata: () => { const l = home || !sessione ? luogoAttuale() : sessione.luogo, id = l?.pc || l?.id; return id && (id === idQui || pcs.some((p) => p.id === id && p.questo)) ? pan.guardata?.() : null; },
    // «Temporanea»: su una copia del progetto della sessione aperta; dalla schermata iniziale, per la sessione che stai per cominciare.
    temporanea: async () => {
      const p = progetti.find((x) => x.id === conversazioni.find((c) => c.id === conversazioneAttivaId)?.project_id && x.tipo === "codice");
      if (!p || p.temporaneo) {
        if (!home) await apriHome();
        if (isMobile()) chiudiSidebar();
        temporanea = true;
        disegnaLuogo();
        input.focus();
        return;
      }
      const r = await api("/api/code/sessioni", { json: { temporanea: true, da: p.id } });
      if (!r.ok) return avviso(await erroreDa(r), 8000);
      const nuovo = await r.json();
      await ricaricaElenco();
      await window.JackTemporanee.apriVuota({ progetto: nuovo.id });
    },
    inviaDaCapo: () => { if (!home) entraHome(); form.requestSubmit(); },
    cambiata: sessioneCambiata,
    // Per i riquadri accanto (finestre.js): i file non salvati di quello che si chiude. daSalvare(c): quelli di una chat sola (chatUsata).
    daSalvare: daSalvareEd, portaVia: portaViaEd, rimetti: rimettiEd, consegnato: () => { consegnatoEd = true; },
    stato: () => ({ home, pcs, sessione, luogo: luogoAttuale(), pannello: aperto(), vista, pagina }),
  };
  // Il menu puo' essere stato disegnato prima che questo file fosse pronto: si ridisegna.
  if (typeof renderizzaConversazioni === "function") renderizzaConversazioni();
  // Quello che avevi aperto nell'editor di un riquadro diventato questa pagina.
  try {
    if (!RIQUADRO) { rimettiEd(JSON.parse(sessionStorage.getItem("jack-editor"))); sessionStorage.removeItem("jack-editor"); }
  } catch { /* senza memoria non c'e' niente da riprendere */ }
  // La schermata iniziale non ha bisogno del server: c'e' gia' al primo sguardo (chat-avvio.js dice se va aperta).
  if (window.JACK_HOME_SUBITO) apriHome();
})();
