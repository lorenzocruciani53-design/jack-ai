// Jack Team: la pagina /team. Senza Team: l'avvio guidato in 4 schermate (nome e tipo, settore, dati
// dell'azienda, moduli). Con il Team: il menu a sinistra (Oggi, moduli, Persone, Impostazioni) e la vista scelta.
// Ognuno vede solo quello che gli spetta: lo decide il server (app/team.py, vista()); qui si disegna e basta.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const contenuto = $("tm-contenuto");
  const titolo = $("tm-titolo");
  const menu = $("tm-menu");
  const lato = $("tm-lato");
  const velo = $("tm-velo");

  let team = null;
  let catalogo = null;
  let inviti = [];          // chi non e' in un Team: gli inviti per la sua email confermata
  let siCrea = false;       // si puo' creare un Team nuovo? Solo se adesso si puo' pagare (app/team.py, si_crea)
  let creaComunque = false; // ha visto gli inviti e preferisce creare un Team suo
  const viste = {};  // nome -> funzione che disegna (team-schede.js e gli altri ne aggiungono)
  window.JackTeam = { viste, get team() { return team; }, api, h, avviso, vai, ricarica, formatoData, formatoEuro };

  // ------------------------------------------------------------------ piccoli attrezzi
  function h(tag, attributi, ...figli) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attributi || {})) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (k === "testo") el.textContent = v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const f of figli.flat()) if (f !== null && f !== undefined && f !== false) el.append(f.nodeType ? f : String(f));
    return el;
  }
  async function api(percorso, corpo, opzioni = {}) {
    const r = await fetch(percorso, corpo === undefined ? opzioni : {
      method: "POST", ...opzioni,
      headers: opzioni.headers || { "Content-Type": "application/json" },
      body: opzioni.headers ? corpo : JSON.stringify(corpo),
    });
    const no = (testo) => Object.assign(new Error(testo), { stato: r.status }); // senza «stato»: il server non ha proprio risposto
    if (r.status === 401) { location.href = "/"; throw no("non autenticato"); }
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw no(dati.error || "Non è andata: riprova tra poco.");
    return dati;
  }
  function formatoData(iso, conOra = false) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", year: "numeric",
      ...(conOra ? { hour: "2-digit", minute: "2-digit" } : {}) });
  }
  function formatoEuro(n) {
    return Number(n || 0).toLocaleString(window.LOCALE_APP || "it-IT", { style: "currency", currency: "EUR" });
  }
  const ICONE = {
    oggi: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    persone: '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.8c1.8.7 3 2.4 3.5 5.2"/></svg>',
    impostazioni: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    modulo: '<svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 9h8M8 13h8M8 17h5"/></svg>',
    fatture: '<svg viewBox="0 0 24 24"><path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4M9 12h7M9 16h7"/></svg>',
    chat: '<svg viewBox="0 0 24 24"><path d="M20 15a2 2 0 0 1-2 2H8l-4 4V5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2z"/></svg>',
    tavoli: '<svg viewBox="0 0 24 24"><ellipse cx="12" cy="11" rx="8" ry="3.5"/><path d="M7 14l-1.5 6M17 14l1.5 6M12 14.5V20"/></svg>',
    indietro: '<svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>',
    spunta: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  };
  const icona = (nome) => { const s = h("span", { class: "tm-ic", "aria-hidden": "true" }); s.innerHTML = ICONE[nome] || ICONE.modulo; return s; };
  // Un disegno per ogni modulo, cosi' nel menu si trovano a colpo d'occhio (prima avevano tutti lo stesso).
  const DISEGNI_MODULI = {
    clienti: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20c1-3.8 4-5.5 7.5-5.5s6.5 1.7 7.5 5.5"/>',
    da_pagare: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h4"/>',
    conti: '<path d="M4 4v16h16"/><path d="M7.5 14.5l3.5-4 3 2.5 5-6"/>',
    code: '<path d="M8.5 7.5L4 12l4.5 4.5M15.5 7.5L20 12l-4.5 4.5"/>',
    impianti: '<path d="M9 3v5M15 3v5M6.5 8h11v3a5.5 5.5 0 0 1-11 0zM12 16.5V21"/>',
    manutenzioni: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94z"/>',
    rapportini: '<rect x="5" y="4.5" width="14" height="16.5" rx="2"/><path d="M9 4.5V3h6v1.5M9 13l2 2 4-4"/>',
    sopralluoghi: '<path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    certificati: '<circle cx="12" cy="9" r="5.5"/><path d="M8.7 13.6L7.2 21l4.8-2.6 4.8 2.6-1.5-7.4"/>',
    cantieri: '<path d="M7 21V3.5M3.5 21h7M3 7.5h17.5M7 3.5l12 4M7 3.5l-4 4"/><path d="M17 7.5v4M14.8 11.5h4.4v4h-4.4z"/>',
    sal: '<path d="M4 20v-6h4v6M10 20V9h4v11M16 20V4h4v16"/>',
    computo: '<path d="M3 15.5L15.5 3 21 8.5 8.5 21z"/><path d="M7 11.5l2 2M10.5 8l2 2M14 4.5l2 2"/>',
    magazzino: '<path d="M12 3l8.5 4.5v9L12 21l-8.5-4.5v-9z"/><path d="M3.5 7.5L12 12l8.5-4.5M12 12v9"/>',
    listino: '<path d="M3.5 12.3V4.5a1 1 0 0 1 1-1h7.8l8 8a1.5 1.5 0 0 1 0 2.1l-6.7 6.7a1.5 1.5 0 0 1-2.1 0z"/><circle cx="8" cy="8" r="1.3"/>',
    ordini_fornitori: '<circle cx="9" cy="20" r="1.4"/><circle cx="18" cy="20" r="1.4"/><path d="M2.5 3.5h3l2.6 12h10.4l2-8H6.4"/>',
    garanzie: '<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    vendite: '<path d="M5.5 8h13l1 12.5h-15z"/><path d="M9 10.5V7a3 3 0 0 1 6 0v3.5"/>',
    ordini_clienti: '<path d="M5 3h14v18l-3.5-2-3.5 2-3.5-2L5 21z"/><path d="M9 8h6M9 12h6"/>',
    consegne: '<path d="M2.5 6H14v11H2.5zM14 10h4.5l3 3.5V17H14"/><circle cx="7" cy="18" r="2"/><circle cx="17.5" cy="18" r="2"/>',
    veicoli: '<path d="M3 16.5v-4l2-5.3a2 2 0 0 1 1.9-1.3h10.2A2 2 0 0 1 19 7.2l2 5.3v4z"/><path d="M4 12h16"/><circle cx="7.5" cy="17.5" r="1.8"/><circle cx="16.5" cy="17.5" r="1.8"/>',
    agenda: '<rect x="3.5" y="5" width="17" height="16" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    prenotazioni: '<rect x="3.5" y="5" width="17" height="16" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4M9 15.5l2 2 4-4"/>',
    menu: '<path d="M5 3v5.5a2.5 2.5 0 0 0 5 0V3M7.5 11v10"/><path d="M17.5 13H14v-2.5c0-3.5 1.2-6 3.5-7.5zM17.5 13v8"/>',
    food_cost: '<path d="M11 4a8.5 8.5 0 1 0 9 9h-9z"/><path d="M15 3.5A8.5 8.5 0 0 1 20.5 9H15z"/>',
    haccp: '<path d="M14 14.4V5a2.5 2.5 0 0 0-5 0v9.4a4.5 4.5 0 1 0 5 0z"/><path d="M11.5 9v8"/>',
    turni: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    abbonamenti: '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M3 10h18M7 15h4"/>',
    pratiche: '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h3.6l2 2.2h7.4A2.5 2.5 0 0 1 21 9.7v7.8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>',
    parcelle: '<circle cx="12" cy="12" r="9"/><path d="M15.6 8.9a4.3 4.3 0 1 0 0 6.2M7.5 11h5.2M7.5 13.2h5.2"/>',
    immobili: '<path d="M3.5 11.5L12 4l8.5 7.5"/><path d="M6 9.7V20h12V9.7M10 20v-5.5h4V20"/>',
    polizze: '<path d="M12 3v1.5M3.5 13a8.5 8.5 0 0 1 17 0z"/><path d="M12 13v5.5a2 2 0 0 0 4 0"/>',
    corsi: '<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.6V16c1.5 1.5 3.5 2.2 5.5 2.2s4-.7 5.5-2.2v-4.4M21.5 9.5v5"/>',
    campi: '<path d="M12 21v-9"/><path d="M12 12c0-4-3-6.5-7.5-6.5C4.5 10 7.5 12 12 12zM12 15c0-3 2.5-5 7.5-5 0 4-3 5-7.5 5z"/>',
    produzione: '<path d="M3 20V10l6 4v-4l6 4V5h5.5v15z"/><path d="M7 17h2M12.5 17h2"/>',
    progetti: '<rect x="3.5" y="4" width="17" height="16" rx="2.5"/><path d="M8 8v8M12 8v5M16 8v6.5"/>',
    assistenza: '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="2.8" y="13" width="4" height="6" rx="1.8"/><rect x="17.2" y="13" width="4" height="6" rx="1.8"/>',
    recensioni: '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9l-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"/>',
    documenti_modelli: '<path d="M8 3h8l4 4v10H8z"/><path d="M16 3v4h4M5 7v14h11"/>',
    pazienti_agenda: '<path d="M6 16v-5a6 6 0 1 1 12 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
  };
  DISEGNI_MODULI.lavori_officina = DISEGNI_MODULI.manutenzioni;
  for (const [nuovo, come] of [["documenti_azienda", "documenti_modelli"], ["incassi", "parcelle"], ["canoni", "abbonamenti"], ["mezzi", "consegne"], ["noleggi", "veicoli"],
    ["servizi_ncc", "veicoli"], ["ospiti", "immobili"], ["antiriciclaggio", "garanzie"], ["verbali", "ordini_clienti"]]) DISEGNI_MODULI[nuovo] = DISEGNI_MODULI[come];
  DISEGNI_MODULI.gomme = '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 3v5M12 16v5M3 12h5M16 12h5"/>';
  DISEGNI_MODULI.rifiuti = '<path d="M4.5 6.5h15M9 6.5V4h6v2.5M6.5 6.5l1 14h9l1-14"/><path d="M10 10.5v6M14 10.5v6"/>';
  for (const [id, disegno] of Object.entries(DISEGNI_MODULI)) ICONE["modulo-" + id] = `<svg viewBox="0 0 24 24">${disegno}</svg>`;
  ICONE["modulo-fatture"] = ICONE.fatture;
  ICONE["modulo-soci_quote"] = ICONE["modulo-personale"] = ICONE.persone;

  // ------------------------------------------------------------------ menu a sinistra (telefono: si apre col bottone)
  const apriMenu = (si) => { lato.classList.toggle("aperto", si); velo.hidden = !si; };
  $("tm-apri-menu").addEventListener("click", () => apriMenu(true));
  velo.addEventListener("click", () => apriMenu(false));

  function disegnaMenu() {
    menu.replaceChildren();
    $("tm-nome-team").textContent = team ? team.nome : "";
    if (!team) return;
    const voce = (dove, testo, ic) => h("a", { href: "#" + dove, class: "tm-voce", "data-dove": dove }, icona(ic), h("span", { testo }));
    // Chi si occupa solo del pagamento non ha chat ne' Tavoli (lo decide il server): le due voci non si mostrano.
    const lavora = team.io.ruolo !== "pagante";
    menu.append(voce("oggi", "Oggi", "oggi"));
    if (lavora) menu.append(voce("chat", "Chat", "chat"));
    if (team.moduli.length) {
      menu.append(h("div", { class: "tm-menu-titolo", testo: "Moduli" }));
      for (const m of team.moduli) menu.append(voce("modulo/" + m.id, m.nome, "modulo-" + m.id));
    }
    menu.append(h("div", { class: "tm-menu-titolo", testo: "Team" }));
    if (lavora) menu.append(voce("tavoli", "Tavoli", "tavoli"));
    menu.append(voce("persone", "Persone", "persone"));
    if (team.io.gestisce || team.io.soldi) menu.append(voce("impostazioni", "Impostazioni", "impostazioni"));
    segnaVoce();
  }
  function segnaVoce() {
    const dove = location.hash.slice(1) || "oggi";
    for (const a of menu.querySelectorAll(".tm-voce")) {
      const si = dove === a.dataset.dove || dove.startsWith(a.dataset.dove + "/");
      a.classList.toggle("attiva", si);
      if (si) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    }
  }

  // ------------------------------------------------------------------ navigazione tra le viste (#oggi, #modulo/x...)
  function vai(dove) {
    if (location.hash.slice(1) === dove) mostra(); else location.hash = dove;
  }
  window.addEventListener("hashchange", mostra);
  function mostra() {
    apriMenu(false);
    if (!team) return inviti.length && !creaComunque ? mostraInviti() : avvioGuidato();
    const [nome, ...resto] = (location.hash.slice(1) || "oggi").split("/");
    const disegna = viste[nome] || viste.oggi;
    contenuto.replaceChildren();
    contenuto.scrollTop = 0;
    segnaVoce();
    disegna(resto, contenuto);
  }
  function metti(titoloVista, ...figli) {
    titolo.textContent = titoloVista;
    document.title = `${titoloVista} · Jack Team`;
    contenuto.replaceChildren(...figli);
  }
  JackTeam.metti = metti;

  async function ricarica() {
    const dati = await api("/api/team");
    aggiornaDa(dati);
  }
  function aggiorna(nuovo) { team = nuovo; disegnaMenu(); mostra(); }
  function aggiornaDa(dati) { team = dati.team; inviti = dati.inviti || []; siCrea = !!dati.si_crea; disegnaMenu(); mostra(); }

  // ------------------------------------------------------------------ inviti (per chi non e' ancora in un Team)
  function mostraInviti() {
    $("tm-cambia").hidden = false;
    const schede = inviti.map((i) => h("section", { class: "tm-sezione" },
      h("h2", { testo: i.nome_team }),
      h("p", { testo: `${i.da} ti ha invitato come ${i.nome_ruolo.toLowerCase()}.` }),
      h("p", { class: "tm-muto tm-piccolo", testo: i.tipo === "soci" ? "Un Team di soci: le decisioni importanti si votano."
        : i.tipo === "misto" ? "Soci con dipendenti: i soci decidono insieme e scelgono cosa vede ognuno."
        : "Un'azienda: il titolare decide cosa vede ognuno." }),
      h("div", { class: "tm-azioni" },
        h("button", { type: "button", class: "tm-bottone-leggero", testo: "No, grazie", onclick: async () => {
          try { aggiornaDa(await api("/api/team", { azione: "rispondi_invito", team: i.team, id: i.id, accetta: false })); }
          catch (e) { avviso(e.message, true); }
        } }),
        h("button", { type: "button", class: "tm-bottone", testo: "Entra nel Team", onclick: async () => {
          try { aggiornaDa(await api("/api/team", { azione: "rispondi_invito", team: i.team, id: i.id, accetta: true })); vai("oggi"); avviso("Benvenuto nel Team"); }
          catch (e) { avviso(e.message, true); }
        } }))));
    titolo.textContent = inviti.length === 1 ? "Hai un invito" : "Hai degli inviti";
    document.title = "Inviti · Jack Team";
    contenuto.replaceChildren(...schede, !siCrea ? "" : h("p", { class: "tm-muto tm-piccolo" }, "Preferisci un Team tuo? ",
      h("button", { type: "button", class: "tm-link", testo: "Crealo", onclick: () => { creaComunque = true; mostra(); } })));
  }
  JackTeam.aggiorna = aggiorna;

  // ------------------------------------------------------------------ Oggi
  viste.oggi = () => {
    const sezioni = [];
    if (team.in_prova) {
      sezioni.push(h("div", { class: "tm-fascia" },
        h("strong", { testo: "Prova gratuita" }),
        h("span", { testo: ` fino al ${formatoData(team.prova_fino)}.` }),
        team.io.soldi && !team.abbonamento ? h("a", { class: "tm-fascia-link", href: "#impostazioni", testo: "Scegli la fascia" }) : null));
    } else if (!team.attivo) {
      sezioni.push(h("div", { class: "tm-fascia tm-fascia-ferma" },
        h("strong", { testo: "Il Team è fermo." }),
        h("span", { testo: team.io.soldi && !window.dalNegozio?.() ? " Scegli una fascia per ripartire: i dati sono tutti lì." : " Chi si occupa del pagamento può farlo ripartire: i dati sono tutti lì." })));
    }
    if (team.senza_capo) {
      // chi decideva ha eliminato l'account e nessuno poteva prenderne il posto: ognuno resta coi suoi permessi
      sezioni.push(h("div", { class: "tm-fascia tm-fascia-ferma" },
        h("strong", { testo: "Il Team non ha più chi decide." }),
        h("span", { testo: " Potete continuare a lavorare come prima; per nominare un nuovo responsabile scrivete all'assistenza di Jack." })));
    }
    const griglia = h("div", { class: "tm-griglia" });
    for (const m of team.moduli) {
      griglia.append(h("a", { class: "tm-carta", href: "#modulo/" + m.id },
        h("div", { class: "tm-carta-titolo" }, icona("modulo-" + m.id), h("span", { testo: m.nome })),
        h("p", { testo: m.descrizione }),
        m.livello === "usa" ? h("span", { class: "tm-etichetta", testo: "Lo usi" }) : null));
    }
    const daFare = h("div");
    // I consigli sull'attività: solo per chi ne è il padrone
    const padrone = team.io.ruolo === "socio" || team.io.ruolo === "titolare";
    const consigli = padrone && team.attivo ? h("section", { class: "tm-sezione" }, h("h2", { testo: "Consigli per la tua attività" }),
      h("ul", { class: "tm-esempi" }, [
        "Come va l'attività e dove posso guadagnare di più?",
        "Cosa manca ai concorrenti della mia zona?",
        "Vorrei comprare un furgone da 20.000 euro in 48 rate: me lo posso permettere?",
        "È arrivata una multa di 87 euro",
      ].map((e) => h("li", {}, h("a", { href: "/chat?testo=" + encodeURIComponent(e), testo: e }))))) : null;
    const altri = team.attivo && team.io.gestisce && team.consigliati?.length ? consigliatiOggi() : null;
    if (altri) sezioni.push(altri);
    sezioni.push(daFare, ...(consigli ? [consigli] : []), h("section", { class: "tm-sezione" }, h("h2", { testo: "I vostri moduli" }), griglia));
    JackTeam.scadenzeOggi?.(daFare);
    metti(`Ciao, ${(team.membri.find((x) => x.io) || {}).nome || ""}`.trim(), ...sezioni);
  };

  // ------------------------------------------------------------------ un modulo (le schede arrivano da team-schede.js)
  viste.modulo = ([mid]) => {
    const m = team.moduli.find((x) => x.id === mid);
    if (!m) return vai("oggi");
    if (JackTeam.disegnaModulo) return JackTeam.disegnaModulo(m);
    metti(m.nome, h("p", { class: "tm-muto", testo: m.descrizione }), esempi(m));
  };
  function esempi(m) {
    if (!m.esempi?.length) return null;
    return h("section", { class: "tm-sezione" }, h("h2", { testo: "Cosa puoi chiedere a Jack" }),
      h("ul", { class: "tm-esempi" }, m.esempi.map((e) => h("li", {}, h("a", { href: "/chat?testo=" + encodeURIComponent(e), testo: `«${e}»` })))));
  }
  JackTeam.esempi = esempi;

  // ------------------------------------------------------------------ Persone
  viste.persone = () => {
    const elenco = h("div", { class: "tm-elenco" });
    for (const p of team.membri) {
      const riga = h("div", { class: "tm-persona" },
        h("div", { class: "tm-avatar", "aria-hidden": "true", testo: (p.nome || "?").slice(0, 1).toUpperCase() }),
        h("div", { class: "tm-persona-testo" },
          h("div", {}, h("strong", { testo: p.nome }), p.io ? h("span", { class: "tm-muto", testo: " (tu)" }) : null),
          h("div", { class: "tm-muto", testo: p.nome_ruolo }),
          p.profilo ? h("div", { class: "tm-profilo", testo: p.profilo }) : null));
      if (team.io.da_i_permessi && (p.ruolo === "dipendente" || p.ruolo === "amministratore")) {
        riga.append(h("button", { type: "button", class: "tm-bottone-leggero", onclick: () => permessi(p), testo: "Permessi" }));
      }
      if (p.si_toglie) {
        riga.append(h("button", { type: "button", class: "tm-bottone-leggero", testo: "Togli", "aria-label": `Togli ${p.nome} dal Team`, onclick: async () => {
          if (!await chiediConferma({ frase: `Togliere ${p.nome} dal Team? Non vedrà più niente del Team; quello che ha scritto resta.`, ok: "Togli", pericolo: true })) return;
          try { aggiornaDa(await api("/api/team", { azione: "togli", persona: p.id })); avviso("Fatto"); } catch (e) { avviso(e.message, true); }
        } }));
      }
      elenco.append(riga);
    }
    const io = team.membri.find((x) => x.io) || {};
    const profilo = h("textarea", { class: "tm-campo", rows: "2", maxlength: "300", placeholder: "Per esempio: seguo i clienti e i preventivi" });
    profilo.value = io.profilo || "";
    const salvaProfilo = h("button", { type: "button", class: "tm-bottone", testo: "Salva", onclick: async () => {
      try { aggiorna((await api("/api/team", { azione: "profilo", testo: profilo.value })).team); avviso("Salvato"); }
      catch (e) { avviso(e.message, true); }
    } });
    const parti = [h("section", { class: "tm-sezione" }, elenco)];
    if (team.io.invita?.length) parti.push(sezioneInvita());
    metti("Persone", ...parti.concat([
      h("section", { class: "tm-sezione" }, h("h2", { testo: "Di cosa ti occupi" }),
        h("p", { class: "tm-muto", testo: "Lo leggono gli altri del Team e i Jack quando lavorano insieme." }),
        profilo, h("div", { class: "tm-azioni" }, salvaProfilo)),
      team.io.ruolo !== "titolare" ? h("div", { class: "tm-azioni" }, h("button", { type: "button", class: "tm-bottone-leggero tm-rosso", testo: "Esci dal Team",
        onclick: async () => {
          if (!await chiediConferma({ frase: `Uscire dal Team «${team.nome}»? Per rientrare servirà un nuovo invito.`, ok: "Esci dal Team", pericolo: true })) return;
          try { aggiornaDa(await api("/api/team", { azione: "esci" })); avviso("Sei uscito dal Team"); }
          catch (e) { avviso(e.message, true); }
        } })) : null]).filter(Boolean));
  };

  function sezioneInvita() {
    const email = h("input", { class: "tm-campo", type: "email", placeholder: "nome@esempio.it", autocomplete: "off", "aria-label": "Email di chi inviti" });
    const ruolo = h("select", { class: "tm-campo", "aria-label": "Ruolo" },
      team.io.invita.map((r) => h("option", { value: r, testo: { socio: "Socio", pagante: "Si occupa solo del pagamento", amministratore: "Amministratore", dipendente: "Dipendente" }[r] || r })));
    ruolo.value = team.io.invita.includes("dipendente") ? "dipendente" : team.io.invita[0];
    const manda = h("button", { type: "submit", class: "tm-bottone", testo: "Invita" });
    const modulo = h("form", { class: "tm-riga tm-invita" }, email, ruolo, manda);
    modulo.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!email.value.trim()) return email.focus();
      manda.disabled = true;
      try { aggiornaDa(await api("/api/team", { azione: "invita", email: email.value.trim(), ruolo: ruolo.value })); avviso("Invito mandato"); }
      catch (err) { avviso(err.message, true); }
      finally { manda.disabled = false; }
    });
    const attesa = (team.inviti || []).map((i) => h("div", { class: "tm-persona" },
      h("div", { class: "tm-avatar tm-avatar-attesa", "aria-hidden": "true", testo: "@" }),
      h("div", { class: "tm-persona-testo" }, h("div", { testo: i.email }),
        h("div", { class: "tm-muto", testo: `${i.nome_ruolo} · in attesa fino al ${formatoData(i.scade)}` })),
      h("button", { type: "button", class: "tm-bottone-leggero", testo: "Annulla", onclick: async () => {
        try { aggiornaDa(await api("/api/team", { azione: "annulla_invito", id: i.id })); } catch (err) { avviso(err.message, true); }
      } })));
    return h("section", { class: "tm-sezione" }, h("h2", { testo: "Fai entrare qualcuno" }),
      h("p", { class: "tm-muto", testo: `Scrivi la sua email: gli arriva un avviso, e l'invito lo vede solo chi entra in Jack con quell'indirizzo. Niente link da girare. Posti: ${team.membri.length + (team.inviti || []).length} di ${team.posti}.` }),
      modulo, attesa.length ? h("div", { class: "tm-elenco" }, attesa) : null);
  }

  function permessi(p) {
    const righe = [];
    const tutti = catalogoModuli();
    if (p.ruolo === "dipendente") {
      for (const mid of team.tutti_i_moduli || []) {
        const m = tutti[mid];
        if (!m) continue;
        const scelta = h("select", { class: "tm-campo tm-campo-stretto", "aria-label": m.nome },
          h("option", { value: "", testo: "Come tutti i dipendenti" }),
          h("option", { value: "gestisce", testo: "Gestisce" }),
          h("option", { value: "usa", testo: "Usa (senza i dati riservati)" }),
          h("option", { value: "niente", testo: "Non lo vede" }));
        scelta.value = p.permessi?.[mid] || "";
        scelta.addEventListener("change", async () => {
          // si resta nella pagina dei permessi: solo i dati del Team si aggiornano (e il menu)
          try { team = (await api("/api/team", { azione: "permesso", persona: p.id, modulo: mid, livello: scelta.value })).team; disegnaMenu(); avviso("Salvato"); }
          catch (e) { avviso(e.message, true); }
        });
        righe.push(h("label", { class: "tm-riga-permesso" }, h("span", { testo: m.nome }), scelta));
      }
    }
    const ruolo = h("button", { type: "button", class: "tm-bottone-leggero",
      testo: p.ruolo === "dipendente" ? "Rendi amministratore" : "Rendi dipendente",
      onclick: async () => {
        try {
          team = (await api("/api/team", { azione: "ruolo", persona: p.id, ruolo: p.ruolo === "dipendente" ? "amministratore" : "dipendente" })).team;
          disegnaMenu();
          const nuovo = (team.membri || []).find((x) => x.id === p.id);
          if (nuovo) permessi(nuovo); else mostra();
        }
        catch (e) { avviso(e.message, true); }
      } });
    const promuovi = team.tipo !== "misto" ? null : h("button", { type: "button", class: "tm-bottone-leggero", testo: "Rendi socio", onclick: async () => {
      if (!await chiediConferma({ frase: `Rendere ${p.nome} socio? Vedrà tutto, soldi compresi, e voterà come voi. Tornare indietro non si può: bisognerebbe togliere ${p.nome} dal Team.`, ok: "Rendi socio" })) return;
      try { team = (await api("/api/team", { azione: "ruolo", persona: p.id, ruolo: "socio" })).team; disegnaMenu(); avviso("Fatto"); vai("persone"); }
      catch (e) { avviso(e.message, true); }
    } });
    metti(p.nome,
      h("a", { class: "tm-indietro", href: "#persone" }, icona("indietro"), h("span", { testo: "Persone" })),
      h("p", { class: "tm-muto", testo: p.ruolo === "amministratore"
        ? (team.tipo === "misto" ? "Gli amministratori gestiscono tutti i moduli. Pagamento, permessi e voti restano ai soci."
          : "Gli amministratori gestiscono tutti i moduli, come te. Pagamento e permessi restano tuoi.")
        : "Cosa può fare in ogni modulo. Il suo Jack ha esattamente gli stessi permessi." }),
      h("section", { class: "tm-sezione" }, ...righe),
      h("div", { class: "tm-azioni" }, promuovi, ruolo));
  }

  // «Chi siete»: un Team gia' fatto passa a «soci con dipendenti» (o torna com'era) senza rifarlo.
  function sezioneTipo() {
    const conta = (r) => team.membri.filter((m) => m.ruolo === r).length;
    const soliSoci = !conta("dipendente") && !conta("amministratore");
    const cambi = team.tipo === "misto"
      ? [soliSoci && ["soci", "Siamo solo soci", "Passare a «Siamo soci»? Restano persone, dati e abbonamento. Per aggiungere dipendenti si può sempre tornare qui."],
        conta("socio") === 1 && !conta("pagante") && ["azienda", "Decide una persona sola", "Passare ad «Azienda con dipendenti»? Diventi il titolare e decidi tu. Restano persone, dati e abbonamento."]]
      : [["misto", team.tipo === "soci" ? "Aggiungi dipendenti" : "Aggiungi altri soci", team.tipo === "soci"
        ? "Passare a «Soci con dipendenti»? Voi soci continuate a votare, e potete invitare dipendenti che vedono solo quello che decidete. Restano persone, dati, prezzo e abbonamento."
        : "Passare a «Soci con dipendenti»? Da titolare diventi socio: chi farai diventare socio vedrà tutto, soldi compresi, e nei Tavoli voterete insieme. Restano persone, dati, prezzo e abbonamento."]];
    return h("section", { class: "tm-sezione" }, h("h2", { testo: "Chi siete" }),
      h("p", { class: "tm-muto", testo: { soci: "Siamo soci: tutti uguali, le decisioni importanti si votano.", azienda: "Azienda con dipendenti: decide il titolare.",
        misto: "Soci con dipendenti: i soci votano e vedono tutto, i dipendenti solo quello che decidete voi." }[team.tipo] }),
      h("div", { class: "tm-azioni tm-azioni-sinistra" }, cambi.filter(Boolean).map(([tipo, testo, frase]) => h("button", { type: "button", class: "tm-bottone-leggero", testo, onclick: async () => {
        if (!await chiediConferma({ frase, ok: "Cambia" })) return;
        try { aggiorna((await api("/api/team", { azione: "tipo", tipo })).team); avviso("Fatto"); }
        catch (e) { avviso(e.message, true); }
      } }))));
  }

  // ------------------------------------------------------------------ Impostazioni
  viste.impostazioni = () => {
    if (!team.io.gestisce && !team.io.soldi) return vai("oggi");
    const sezioni = [];
    const imp = team.impostazioni;
    // Nome (lo cambia chi gestisce il Team: chi si occupa solo del pagamento non lo vede, non potrebbe salvarlo)
    if (team.io.gestisce) {
      const nome = h("input", { class: "tm-campo", maxlength: "60", value: team.nome, "aria-label": "Nome del Team" });
      sezioni.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "Nome del Team" }), nome,
        h("div", { class: "tm-azioni" }, h("button", { type: "button", class: "tm-bottone", testo: "Salva",
          onclick: () => salvaImpostazioni({ nome: nome.value }) }))));
    }
    // Come lavorate
    if (team.io.gestisce) {
      const dalle = h("input", { class: "tm-campo tm-campo-ora", type: "number", min: "0", max: "23", value: imp.orario.dalle, "aria-label": "Dalle" });
      const alle = h("input", { class: "tm-campo tm-campo-ora", type: "number", min: "1", max: "24", value: imp.orario.alle, "aria-label": "Alle" });
      const giorni = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"].map((g, i) => {
        const c = h("input", { type: "checkbox", value: String(i) });
        c.checked = imp.orario.giorni.includes(i);
        return h("label", { class: "tm-giorno" }, c, h("span", { testo: g }));
      });
      const parti = [h("h2", { testo: "Orario di lavoro" }),
        h("p", { class: "tm-muto", testo: team.tipo !== "soci"
          ? "Fuori orario le notifiche del Team aspettano il giorno dopo per i dipendenti (diritto alla disconnessione)."
          : "Fuori orario le notifiche del Team aspettano il giorno dopo, se non sono urgenti." }),
        h("div", { class: "tm-riga" }, h("span", { testo: "Dalle" }), dalle, h("span", { testo: "alle" }), alle),
        h("div", { class: "tm-giorni" }, giorni)];
      let voto = null;
      const scelte = {};
      if (team.tipo !== "azienda" && team.io.ruolo === "socio") {
        voto = h("select", { class: "tm-campo", "aria-label": "Come si decide" },
          h("option", { value: "maggioranza", testo: "Basta la maggioranza" }), h("option", { value: "tutti", testo: "Tutti d'accordo" }));
        voto.value = imp.voto;
        parti.push(h("h2", { testo: "Decisioni nei Tavoli" }), voto);
      }
      if (team.tipo !== "soci") {
        parti.push(h("h2", { testo: "Cosa possono fare i dipendenti" }));
        for (const [k, t] of [["dipendenti_aprono_gruppi", "Creare gruppi di chat"], ["dipendenti_aprono_tavoli", "Aprire un Tavolo"]]) {
          scelte[k] = h("input", { type: "checkbox" });
          scelte[k].checked = !!imp[k];
          parti.push(h("label", { class: "tm-spunta" }, scelte[k], h("span", { testo: t })));
        }
      }
      scelte.jack_in_privato = h("input", { type: "checkbox" });
      scelte.jack_in_privato.checked = imp.jack_in_privato !== false;
      parti.push(h("h2", { testo: "Chat private con Jack" }),
        h("label", { class: "tm-spunta" }, scelte.jack_in_privato, h("span", { testo: "Ognuno può parlare con Jack in privato dei dati che può già vedere" })),
        h("p", { class: "tm-muto", testo: "Quelle chat restano sul dispositivo di chi le scrive: qui non le legge nessuno, nemmeno chi gestisce il Team." }));
      parti.push(h("div", { class: "tm-azioni" }, h("button", { type: "button", class: "tm-bottone", testo: "Salva", onclick: () => {
        const nuove = { orario: { dalle: +dalle.value, alle: +alle.value,
          giorni: giorni.map((l) => l.querySelector("input")).filter((c) => c.checked).map((c) => +c.value) } };
        if (voto) nuove.voto = voto.value;
        for (const k of Object.keys(scelte)) nuove[k] = scelte[k].checked;
        salvaImpostazioni(nuove);
      } })));
      sezioni.push(h("section", { class: "tm-sezione" }, ...parti));
      if (team.io.decide) sezioni.push(sezioneTipo());
      sezioni.push(sezioneModuli());
      const app = sezioneApp();
      if (app) sezioni.push(app);
      sezioni.push(sezioneMemoria());
    }
    if (team.io.soldi && JackTeam.sezionePagamento) sezioni.unshift(JackTeam.sezionePagamento());
    sezioni.push(sezioneAzienda());
    if (JackTeam.sezioneEsporta) sezioni.push(JackTeam.sezioneEsporta());
    if (team.registro?.length) {
      sezioni.push(h("details", { class: "tm-sezione tm-registro" }, h("summary", { testo: "Chi ha cambiato cosa" }),
        h("ul", {}, team.registro.map((r) => h("li", {}, h("span", { class: "tm-muto", testo: formatoData(r.quando, true) + " · " }),
          h("span", { testo: `${r.nome} ${r.cosa}` }))))));
    }
    metti("Impostazioni", ...sezioni);
  };
  async function salvaImpostazioni(impostazioni) {
    try { aggiorna((await api("/api/team", { azione: "impostazioni", impostazioni })).team); avviso("Salvato"); }
    catch (e) { avviso(e.message, true); }
  }
  function catalogoModuli() {
    const tutti = {};
    for (const m of catalogo?.moduli || []) tutti[m.id] = m;
    return tutti;
  }
  function sezioneModuli() {
    const s = h("section", { class: "tm-sezione" }, h("h2", { testo: "Moduli" }),
      h("p", { class: "tm-muto", testo: "Spegnendo un modulo i suoi dati restano: riaccendendolo li ritrovi." }));
    const elenco = h("div", { class: "tm-moduli-scelta" });
    if (team.consigliati?.length) s.append(riquadroConsigliati());
    s.append(elenco);
    caricaCatalogo().then(() => {
      for (const m of catalogo.moduli) {
        const acceso = team.tutti_i_moduli.includes(m.id);
        const c = h("input", { type: "checkbox", disabled: m.sempre });
        c.checked = acceso;
        c.addEventListener("change", async () => {
          try {
            aggiorna((await api("/api/team", { azione: "moduli", [c.checked ? "accendi" : "spegni"]: [m.id] })).team);
            avviso(c.checked ? "Modulo acceso" : "Modulo spento");
          } catch (e) { c.checked = !c.checked; avviso(e.message, true); }
        });
        elenco.append(h("label", { class: "tm-modulo-scelta" }, c,
          h("span", {}, h("strong", { testo: m.nome }), h("span", { class: "tm-muto", testo: m.descrizione }))));
      }
    });
    return s;
  }
  // Quello che serve al loro mestiere e non hanno ancora: chi ha creato il Team prima non lo saprebbe mai. Un tocco e c'e'.
  function riquadroConsigliati(chiudi) {
    const nomi = h("p", { testo: "" });
    caricaCatalogo().then(() => { const tutti = catalogoModuli(); nomi.textContent = team.consigliati.map((id) => tutti[id]?.nome).filter(Boolean).join(", "); });
    return h("div", { class: "tm-carta tm-consigliati" }, h("div", { class: "tm-carta-titolo", testo: "Servono anche al vostro mestiere" }), nomi,
      h("div", { class: "tm-azioni" },
        chiudi ? h("button", { type: "button", class: "tm-bottone-leggero", testo: "Non ora", onclick: chiudi }) : null,
        h("button", { type: "button", class: "tm-bottone", testo: "Aggiungili", onclick: async (e) => {
          e.target.disabled = true;
          try { aggiorna((await api("/api/team", { azione: "moduli", accendi: team.consigliati })).team); avviso("Fatto"); }
          catch (er) { e.target.disabled = false; avviso(er.message, true); }
        } })));
  }
  function consigliatiOggi() {
    const chiave = `jack_team_consigliati_${team.id}`;
    try { if (localStorage.getItem(chiave) === team.consigliati.join()) return null; } catch { /* senza memoria si mostra */ }
    const r = riquadroConsigliati(() => { try { localStorage.setItem(chiave, team.consigliati.join()); } catch { /* si richiude e basta */ } r.remove(); });
    return r;
  }
  // Le app piu' utili a questo mestiere, solo quelle che si possono collegare adesso
  function sezioneApp() {
    const app = (team.app || []).filter((a) => a.attivo);
    if (!app.length) return null;
    return h("section", { class: "tm-sezione" }, h("h2", { testo: "App utili al vostro lavoro" }),
      h("div", { class: "tm-moduli-scelta" }, app.map((a) => h("a", { class: "tm-modulo-scelta tm-app", href: "/chat?connettori=1" },
        h("span", {}, h("strong", { testo: a.nome }), h("span", { class: "tm-muto", testo: a.perche }))))));
  }
  function sezioneMemoria() {
    const campo = h("input", { class: "tm-campo", maxlength: "300", placeholder: "Per esempio: il sabato chiudiamo alle 13" });
    const elenco = h("ul", { class: "tm-memoria" }, team.memoria.map((m) => h("li", {}, h("span", { testo: m.testo }),
      h("button", { type: "button", class: "tm-x", "aria-label": "Togli", testo: "×", onclick: async () => {
        try { aggiorna((await api("/api/team", { azione: "dimentica", id: m.id })).team); } catch (e) { avviso(e.message, true); }
      } }))));
    const aggiungi = async () => {
      if (!campo.value.trim()) return;
      try { aggiorna((await api("/api/team", { azione: "ricorda", testo: campo.value })).team); avviso("Ora lo sanno tutti i Jack del Team"); }
      catch (e) { avviso(e.message, true); }
    };
    campo.addEventListener("keydown", (e) => { if (e.key === "Enter") aggiungi(); });
    return h("section", { class: "tm-sezione" }, h("h2", { testo: "Cose che tutti i Jack del Team sanno" }),
      h("p", { class: "tm-muto", testo: "Orari, regole, abitudini: il Jack di ognuno ne tiene conto." }),
      elenco, h("div", { class: "tm-riga" }, campo, h("button", { type: "button", class: "tm-bottone", testo: "Aggiungi", onclick: aggiungi })));
  }

  // ------------------------------------------------------------------ dati dell'azienda (anche nell'avvio guidato)
  const CAMPI_AZIENDA = [
    ["ragione_sociale", "Ragione sociale o nome", "text", "Rossi Impianti srl"],
    ["piva", "Partita IVA", "text", "11 cifre"],
    ["cf", "Codice fiscale", "text", "Se diverso dalla partita IVA"],
    ["indirizzo", "Indirizzo", "text", "Via Roma 1"],
    ["cap", "CAP", "text", ""], ["comune", "Comune", "text", ""], ["provincia", "Provincia", "text", "RM"],
    ["email", "Email", "email", ""], ["pec", "PEC", "email", ""], ["telefono", "Telefono", "tel", ""],
    ["iban", "IBAN (per farvi pagare)", "text", "IT.."], ["banca", "Banca", "text", ""],
    ["codice_sdi", "Il vostro codice destinatario", "text", "7 caratteri"],
  ];
  function moduloAzienda(dati) {
    const campi = {};
    const griglia = h("div", { class: "tm-griglia-campi" });
    for (const [k, etichetta, tipo, esempio] of CAMPI_AZIENDA) {
      campi[k] = h("input", { class: "tm-campo", type: tipo, placeholder: esempio, autocomplete: "off" });
      campi[k].value = dati?.[k] || "";
      griglia.append(h("label", { class: "tm-etichetta-campo" + (["cap", "provincia"].includes(k) ? " tm-corto" : "") },
        h("span", { testo: etichetta }), campi[k]));
    }
    campi.regime = h("select", { class: "tm-campo" }, h("option", { value: "ordinario", testo: "Ordinario" }),
      h("option", { value: "forfettario", testo: "Forfettario" }));
    campi.regime.value = dati?.regime || "ordinario";
    griglia.append(h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Regime fiscale" }), campi.regime));
    const leggi = () => Object.fromEntries(Object.entries(campi).map(([k, el]) => [k, el.value.trim()]));
    return { el: griglia, leggi };
  }
  function sceltaLogo(dopo) {
    const file = h("input", { type: "file", accept: "image/*", hidden: true });
    const anteprima = h("img", { class: "tm-logo", alt: "", hidden: !team?.ha_logo });
    if (team?.ha_logo) anteprima.src = "/api/team/logo?t=" + Date.now();
    const bottone = h("button", { type: "button", class: "tm-bottone-leggero", testo: team?.ha_logo ? "Cambia il logo" : "Scegli il logo",
      onclick: () => file.click() });
    file.addEventListener("change", () => {
      const f = file.files[0];
      if (!f) return;
      anteprima.src = URL.createObjectURL(f);
      anteprima.hidden = false;
      dopo(f);
    });
    return h("div", { class: "tm-riga tm-riga-logo" }, anteprima, bottone, file);
  }
  async function mandaLogo(f) {
    await api("/api/team/logo", f, { headers: { "Content-Type": f.type || "application/octet-stream" } });
  }
  function sezioneAzienda() {
    const m = moduloAzienda(team.azienda);
    const logo = sceltaLogo(async (f) => {
      try { await mandaLogo(f); await ricarica(); avviso("Logo salvato"); } catch (e) { avviso(e.message, true); }
    });
    return h("section", { class: "tm-sezione" }, h("h2", { testo: "Dati dell'azienda" }),
      h("p", { class: "tm-muto", testo: "Vanno su preventivi e fatture. I dipendenti non li vedono." }),
      logo, m.el,
      h("div", { class: "tm-azioni" }, h("button", { type: "button", class: "tm-bottone", testo: "Salva", onclick: async () => {
        try { aggiorna((await api("/api/team", { azione: "azienda", azienda: m.leggi() })).team); avviso("Salvato"); }
        catch (e) { avviso(e.message, true); }
      } })));
  }

  // Un Team nuovo parte pagando la fascia. Finche' non si puo' pagare lo si dice qui, prima di far compilare qualcosa.
  function nonAncora() {
    const negozio = !!window.dalNegozio?.(); // un Team si crea pagando: dall'app del Play Store no
    $("tm-cambia").hidden = false;
    titolo.textContent = "Jack Team";
    document.title = "Jack Team · Jack";
    contenuto.replaceChildren(h("div", { class: "tm-avvio" }, h("h2", { class: "tm-avvio-titolo", testo: negozio ? "Jack Team" : "Jack Team arriva presto" }),
      negozio ? null : h("p", { testo: "Per ora non si può creare un Team nuovo: Jack Team apre insieme agli abbonamenti." }),
      h("p", { class: "tm-muto", testo: "Se qualcuno ti invita nel suo Team, l'invito lo trovi qui." }),
      negozio ? null : h("div", { class: "tm-azioni" }, h("a", { class: "tm-bottone", href: "/scopri/team", testo: "Guarda cosa fa Jack Team" }))));
  }

  // ------------------------------------------------------------------ avvio guidato: 4 schermate
  async function caricaCatalogo() {
    if (!catalogo) catalogo = await api("/api/team/catalogo");
    return catalogo;
  }
  const bozza = { passo: 0, nome: "", tipo: "", settore: "", descrizione: "", azienda: {}, moduli: null, logo: null };
  async function avvioGuidato() {
    if (!siCrea) return nonAncora();
    $("tm-cambia").hidden = false;
    await caricaCatalogo();
    const passi = [passoNome, passoSettore, passoAzienda, passoModuli];
    const puntini = h("div", { class: "tm-puntini", "aria-hidden": "true" },
      passi.map((_, i) => h("span", { class: i === bozza.passo ? "attivo" : i < bozza.passo ? "fatto" : "" })));
    const corpo = passi[bozza.passo]();
    titolo.textContent = "Crea il tuo Team";
    document.title = "Crea il tuo Team · Jack";
    contenuto.replaceChildren(h("div", { class: "tm-avvio" }, puntini, corpo));
    contenuto.scrollTop = 0;
    corpo.querySelector("input, textarea")?.focus({ preventScroll: true });
  }
  const avanti = () => { bozza.passo += 1; avvioGuidato(); };
  const indietro = () => h("button", { type: "button", class: "tm-bottone-leggero", testo: "Indietro",
    onclick: () => { bozza.passo -= 1; avvioGuidato(); } });

  function passoNome() {
    const nome = h("input", { class: "tm-campo tm-campo-grande", maxlength: "60", placeholder: "Il nome della vostra attività" });
    nome.value = bozza.nome;
    const tipi = h("div", { class: "tm-tipi", role: "radiogroup", "aria-label": "Tipo di Team" });
    const tipo = (id, t, d) => {
      const b = h("button", { type: "button", role: "radio", class: "tm-tipo" + (bozza.tipo === id ? " scelto" : ""),
        "aria-checked": String(bozza.tipo === id), onclick: () => {
          bozza.tipo = id;
          for (const x of tipi.children) { x.classList.toggle("scelto", x === b); x.setAttribute("aria-checked", String(x === b)); }
          vai_.disabled = !nome.value.trim();
        } }, h("strong", { testo: t }), h("span", { testo: d }));
      return b;
    };
    tipi.append(tipo("soci", "Siamo soci", "Tutti uguali: le decisioni importanti si votano."),
      tipo("azienda", "Azienda con dipendenti", "Un titolare decide chi vede cosa: per esempio le fatture solo lui."),
      tipo("misto", "Soci con dipendenti", "I soci votano e vedono tutto; i dipendenti vedono solo quello che decidete voi."));
    const vai_ = h("button", { type: "button", class: "tm-bottone", testo: "Avanti", disabled: !(bozza.nome && bozza.tipo),
      onclick: () => { bozza.nome = nome.value.trim(); if (bozza.nome && bozza.tipo) avanti(); } });
    nome.addEventListener("input", () => { vai_.disabled = !(nome.value.trim() && bozza.tipo); });
    nome.addEventListener("keydown", (e) => { if (e.key === "Enter" && !vai_.disabled) vai_.click(); });
    return h("div", {}, h("h2", { class: "tm-avvio-titolo", testo: "Come si chiama il Team?" }), nome,
      h("h2", { class: "tm-avvio-titolo", testo: "Chi siete?" }), tipi,
      h("p", { class: "tm-muto tm-piccolo", testo: `Il Team parte quando scegliete e pagate una fascia, da ${catalogo.prezzo_da} € al mese.` }),
      h("p", { class: "tm-muto tm-piccolo", testo: "Jack Team è un abbonamento a parte: Plus, Pro e Max non lo comprendono." }),
      h("div", { class: "tm-azioni" }, vai_));
  }

  function passoSettore() {
    const cerca = h("input", { class: "tm-campo", type: "search", placeholder: "Cerca il vostro settore", "aria-label": "Cerca il settore" });
    const elenco = h("div", { class: "tm-settori", role: "radiogroup", "aria-label": "Settore" });
    const descrizione = h("textarea", { class: "tm-campo", rows: "3", maxlength: "400",
      placeholder: "Descrivi in due righe cosa fate: Jack sceglie i moduli giusti" });
    descrizione.value = bozza.descrizione;
    const altro = h("div", { hidden: bozza.settore !== "altro" }, descrizione);
    const vai_ = h("button", { type: "button", class: "tm-bottone", testo: "Avanti", disabled: !bozza.settore, onclick: async () => {
      bozza.descrizione = descrizione.value.trim();
      if (bozza.settore === "altro") {
        try { bozza.moduli = (await api("/api/team", { azione: "proponi_moduli", descrizione: bozza.descrizione })).moduli; }
        catch { bozza.moduli = [...catalogo.sempre]; }
      } else {
        bozza.moduli = catalogo.settori.flatMap((g) => g.settori).find((s) => s.id === bozza.settore).moduli;
      }
      avanti();
    } });
    function disegna() {
      const q = cerca.value.trim().toLowerCase();
      elenco.replaceChildren();
      for (const g of catalogo.settori) {
        const trovati = g.settori.filter((s) => !q || s.nome.toLowerCase().includes(q) || g.gruppo.toLowerCase().includes(q) || s.id === "altro");
        if (!trovati.length) continue;
        elenco.append(h("div", { class: "tm-gruppo", testo: g.gruppo }));
        for (const s of trovati) {
          elenco.append(h("button", { type: "button", role: "radio", "aria-checked": String(bozza.settore === s.id),
            class: "tm-settore" + (bozza.settore === s.id ? " scelto" : ""), testo: s.nome, onclick: () => {
              bozza.settore = s.id;
              altro.hidden = s.id !== "altro";
              vai_.disabled = false;
              disegna();
              if (s.id === "altro") descrizione.focus();
            } }));
        }
      }
    }
    cerca.addEventListener("input", disegna);
    disegna();
    return h("div", {}, h("h2", { class: "tm-avvio-titolo", testo: "Di cosa vi occupate?" }), cerca, elenco, altro,
      h("div", { class: "tm-azioni" }, indietro(), vai_));
  }

  function passoAzienda() {
    const m = moduloAzienda({ ragione_sociale: bozza.nome, ...bozza.azienda });
    const logo = sceltaLogo((f) => { bozza.logo = f; });
    const vai_ = h("button", { type: "button", class: "tm-bottone", testo: "Avanti", onclick: () => { bozza.azienda = m.leggi(); avanti(); } });
    return h("div", {}, h("h2", { class: "tm-avvio-titolo", testo: "I dati per preventivi e fatture" }),
      h("p", { class: "tm-muto", testo: "Puoi lasciarli vuoti e metterli dopo, nelle impostazioni." }),
      logo, m.el, h("div", { class: "tm-azioni" }, indietro(), vai_));
  }

  function passoModuli() {
    const scelti = new Set(bozza.moduli || catalogo.sempre);
    // Prima quelli gia' accesi; gli altri dietro «Aggiungi altri moduli», cosi' il bottone resta a portata.
    const riga = (m) => {
      const c = h("input", { type: "checkbox", disabled: m.sempre });
      c.checked = scelti.has(m.id);
      c.addEventListener("change", () => { if (c.checked) scelti.add(m.id); else scelti.delete(m.id); });
      return h("label", { class: "tm-modulo-scelta" }, c,
        h("span", {}, h("strong", { testo: m.nome }), h("span", { class: "tm-muto", testo: m.descrizione })));
    };
    const accesi = catalogo.moduli.filter((m) => scelti.has(m.id));
    const altri = catalogo.moduli.filter((m) => !scelti.has(m.id));
    const elenco = h("div", {}, h("div", { class: "tm-moduli-scelta" }, accesi.map(riga)),
      h("details", { class: "tm-altri-moduli" }, h("summary", { testo: `Aggiungi altri moduli (${altri.length})` }),
        h("div", { class: "tm-moduli-scelta" }, altri.map(riga))));
    const crea = h("button", { type: "button", class: "tm-bottone", testo: "Crea il Team", onclick: async () => {
      crea.disabled = true;
      try {
        const dati = await api("/api/team", { azione: "crea", nome: bozza.nome, tipo: bozza.tipo, settore: bozza.settore,
          descrizione: bozza.descrizione, azienda: bozza.azienda, moduli: [...scelti] });
        team = dati.team;
        if (bozza.logo) { try { await mandaLogo(bozza.logo); team.ha_logo = true; } catch (e) { avviso(e.message, true); } }
        disegnaMenu();
        vai("impostazioni");  // la' si sceglie la fascia: senza, il Team non parte
        avviso("Il Team è creato: scegli la fascia per farlo partire");
      } catch (e) {
        crea.disabled = false;
        avviso(e.message, true);
        if (/partita IVA|codice fiscale|IBAN|CAP|email|PEC|destinatario/i.test(e.message)) { bozza.passo = 2; avvioGuidato(); }
      }
    } });
    return h("div", {}, h("h2", { class: "tm-avvio-titolo", testo: "I moduli del vostro Team" }),
      h("p", { class: "tm-muto", testo: "Abbiamo già acceso quelli del vostro mestiere. Potrete cambiarli quando volete." }),
      elenco, h("div", { class: "tm-azioni" }, indietro(), crea));
  }

  // ------------------------------------------------------------------ partenza
  fetch("/api/whoami").then((r) => (r.ok ? r.json() : null)).then((a) => { if (a?.jack_code) $("tm-vai-code").hidden = false; }).catch(() => {});
  // I dati si chiedono subito, ma si disegna solo quando ci sono anche team-schede.js e team-fatture.js:
  // se la risposta arrivasse prima di loro, un modulo aperto da un link si vedrebbe senza le sue schede.
  const pronta = document.readyState === "loading" ? new Promise((r) => document.addEventListener("DOMContentLoaded", r, { once: true })) : null;
  Promise.all([api("/api/team"), pronta]).then(([dati]) => {
    aggiornaDa(dati);
    if (team) caricaCatalogo().catch(() => {});
  }).catch((e) => {
    contenuto.replaceChildren(h("p", { class: "tm-muto", testo: e.message }));
  });
})();
