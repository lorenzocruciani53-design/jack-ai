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
    if (r.status === 401) { location.href = "/"; throw new Error("non autenticato"); }
    const dati = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(dati.error || "Non è andata: riprova tra poco.");
    return dati;
  }
  let timerAvviso = 0;
  function avviso(testo, errore = false) {
    const el = $("tm-avviso");
    el.textContent = testo;
    el.classList.toggle("errore", errore);
    el.hidden = false;
    clearTimeout(timerAvviso);
    timerAvviso = setTimeout(() => { el.hidden = true; }, errore ? 5000 : 2600);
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
      for (const m of team.moduli) menu.append(voce("modulo/" + m.id, m.nome, m.id === "fatture" ? "fatture" : "modulo"));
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
    team = dati.team;
    inviti = dati.inviti || [];
    disegnaMenu();
    mostra();
  }
  function aggiorna(nuovo) { team = nuovo; disegnaMenu(); mostra(); }
  function aggiornaDa(dati) { team = dati.team; inviti = dati.inviti || []; disegnaMenu(); mostra(); }

  // ------------------------------------------------------------------ inviti (per chi non e' ancora in un Team)
  function mostraInviti() {
    $("tm-cambia").hidden = false;
    const schede = inviti.map((i) => h("section", { class: "tm-sezione" },
      h("h2", { testo: i.nome_team }),
      h("p", { testo: `${i.da} ti ha invitato come ${i.nome_ruolo.toLowerCase()}.` }),
      h("p", { class: "tm-muto tm-piccolo", testo: i.tipo === "soci" ? "Un Team di soci: le decisioni importanti si votano."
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
    contenuto.replaceChildren(...schede, h("p", { class: "tm-muto tm-piccolo" }, "Preferisci un Team tuo? ",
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
        h("span", { testo: team.io.soldi ? " Scegli una fascia per ripartire: i dati sono tutti lì." : " Chi si occupa del pagamento può farlo ripartire: i dati sono tutti lì." })));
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
        h("div", { class: "tm-carta-titolo" }, icona(m.id === "fatture" ? "fatture" : "modulo"), h("span", { testo: m.nome })),
        h("p", { testo: m.descrizione }),
        m.livello === "usa" ? h("span", { class: "tm-etichetta", testo: "Lo usi" }) : null));
    }
    const daFare = h("div");
    sezioni.push(daFare, h("section", { class: "tm-sezione" }, h("h2", { testo: "I vostri moduli" }), griglia));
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
      if (team.io.titolare && (p.ruolo === "dipendente" || p.ruolo === "amministratore")) {
        riga.append(h("button", { type: "button", class: "tm-bottone-leggero", onclick: () => permessi(p), testo: "Permessi" }));
      }
      if (p.si_toglie) {
        riga.append(h("button", { type: "button", class: "tm-bottone-leggero", testo: "Togli", "aria-label": `Togli ${p.nome} dal Team`, onclick: async () => {
          if (!confirm(`Togliere ${p.nome} dal Team? Non vedrà più niente del Team; quello che ha scritto resta.`)) return;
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
          if (!confirm(`Uscire dal Team «${team.nome}»? Per rientrare servirà un nuovo invito.`)) return;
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
    metti(p.nome,
      h("a", { class: "tm-indietro", href: "#persone" }, icona("indietro"), h("span", { testo: "Persone" })),
      h("p", { class: "tm-muto", testo: p.ruolo === "amministratore"
        ? "Gli amministratori gestiscono tutti i moduli, come te. Pagamento e permessi restano tuoi."
        : "Cosa può fare in ogni modulo. Il suo Jack ha esattamente gli stessi permessi." }),
      h("section", { class: "tm-sezione" }, ...righe),
      h("div", { class: "tm-azioni" }, ruolo));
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
        h("p", { class: "tm-muto", testo: team.tipo === "azienda"
          ? "Fuori orario le notifiche del Team aspettano il giorno dopo per i dipendenti (diritto alla disconnessione)."
          : "Fuori orario le notifiche del Team aspettano il giorno dopo, se non sono urgenti." }),
        h("div", { class: "tm-riga" }, h("span", { testo: "Dalle" }), dalle, h("span", { testo: "alle" }), alle),
        h("div", { class: "tm-giorni" }, giorni)];
      let voto = null;
      const scelte = {};
      if (team.tipo === "soci") {
        voto = h("select", { class: "tm-campo", "aria-label": "Come si decide" },
          h("option", { value: "maggioranza", testo: "Basta la maggioranza" }), h("option", { value: "tutti", testo: "Tutti d'accordo" }));
        voto.value = imp.voto;
        parti.push(h("h2", { testo: "Decisioni nei Tavoli" }), voto);
      } else {
        parti.push(h("h2", { testo: "Cosa possono fare i dipendenti" }));
        for (const [k, t] of [["dipendenti_aprono_gruppi", "Creare gruppi di chat"], ["dipendenti_aprono_tavoli", "Aprire un Tavolo"]]) {
          scelte[k] = h("input", { type: "checkbox" });
          scelte[k].checked = !!imp[k];
          parti.push(h("label", { class: "tm-spunta" }, scelte[k], h("span", { testo: t })));
        }
      }
      parti.push(h("div", { class: "tm-azioni" }, h("button", { type: "button", class: "tm-bottone", testo: "Salva", onclick: () => {
        const nuove = { orario: { dalle: +dalle.value, alle: +alle.value,
          giorni: giorni.map((l) => l.querySelector("input")).filter((c) => c.checked).map((c) => +c.value) } };
        if (voto) nuove.voto = voto.value;
        for (const k of Object.keys(scelte)) nuove[k] = scelte[k].checked;
        salvaImpostazioni(nuove);
      } })));
      sezioni.push(h("section", { class: "tm-sezione" }, ...parti));
      sezioni.push(sezioneModuli());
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

  // ------------------------------------------------------------------ avvio guidato: 4 schermate
  async function caricaCatalogo() {
    if (!catalogo) catalogo = await api("/api/team/catalogo");
    return catalogo;
  }
  const bozza = { passo: 0, nome: "", tipo: "", settore: "", descrizione: "", azienda: {}, moduli: null, logo: null };
  async function avvioGuidato() {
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
      tipo("azienda", "Azienda con dipendenti", "Un titolare decide chi vede cosa: per esempio le fatture solo lui."));
    const vai_ = h("button", { type: "button", class: "tm-bottone", testo: "Avanti", disabled: !(bozza.nome && bozza.tipo),
      onclick: () => { bozza.nome = nome.value.trim(); if (bozza.nome && bozza.tipo) avanti(); } });
    nome.addEventListener("input", () => { vai_.disabled = !(nome.value.trim() && bozza.tipo); });
    nome.addEventListener("keydown", (e) => { if (e.key === "Enter" && !vai_.disabled) vai_.click(); });
    return h("div", {}, h("h2", { class: "tm-avvio-titolo", testo: "Come si chiama il Team?" }), nome,
      h("h2", { class: "tm-avvio-titolo", testo: "Chi siete?" }), tipi,
      h("p", { class: "tm-muto tm-piccolo", testo: `${catalogo.giorni_prova} giorni di prova gratuita, senza carta.` }),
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
        vai("oggi");
        avviso("Il Team è pronto");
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
    team = dati.team;
    disegnaMenu();
    mostra();
    if (team) caricaCatalogo().catch(() => {});
  }).catch((e) => {
    contenuto.replaceChildren(h("p", { class: "tm-muto", testo: e.message }));
  });
})();
