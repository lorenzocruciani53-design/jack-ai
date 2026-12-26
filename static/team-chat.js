// Jack Team: le chat (app/team_chat.py). A sinistra le chat (Tutto il Team, i gruppi, le chat a due, la
// Bacheca), a destra i messaggi. Mentre la chat è aperta e la pagina si vede, chiede ogni 4 secondi solo i
// messaggi nuovi (la risposta arriva dalla memoria del server: leggera). @Jack chiama Jack; «Cosa mi sono
// perso» fa un riassunto privato di quello che non hai letto. Sul telefono: prima l'elenco, poi la chat.
(() => {
  "use strict";
  const T = window.JackTeam;
  const { h, api, avviso } = T;
  const OGNI = 4000;
  const st = { elenco: null, cid: "", n: 0, timer: 0, lista: null, messaggi: new Map(), primo: 0, altriPrima: false };

  const ora = (iso) => new Date(iso).toLocaleTimeString(window.LOCALE_APP || "it-IT", { hour: "2-digit", minute: "2-digit" });
  const giorno = (iso) => {
    const d = new Date(iso), oggi = new Date();
    const ieri = new Date(); ieri.setDate(oggi.getDate() - 1);
    if (d.toDateString() === oggi.toDateString()) return "Oggi";
    if (d.toDateString() === ieri.toDateString()) return "Ieri";
    return d.toLocaleDateString(window.LOCALE_APP || "it-IT", { weekday: "long", day: "numeric", month: "long" });
  };
  const iniziali = (nome) => (nome || "?").split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase();

  T.viste.chat = async ([cid]) => {
    fermaAggiornamento();
    T.metti("Chat", h("div", { class: "tm-caricamento" }));
    try { st.elenco = await api("/api/team/chat"); } catch (e) { return T.metti("Chat", h("p", { class: "tm-muto", testo: e.message })); }
    const conv = st.elenco.conversazioni.find((c) => c.id === cid);
    const stretto = matchMedia("(max-width: 760px)").matches || document.documentElement.classList.contains("rq-media"); // o in un riquadro stretto
    const pannello = h("div", { class: "tm-chat" + (conv && stretto ? " solo-chat" : "") });
    pannello.append(disegnaElenco(cid));
    const destra = h("div", { class: "tm-chat-destra" });
    pannello.append(destra);
    T.metti("Chat", pannello);
    document.querySelector(".tm-contenuto")?.classList.add("tm-contenuto-chat");
    if (conv) apriChat(conv, destra);
    else if (!stretto && st.elenco.conversazioni[0]) apriChat(st.elenco.conversazioni[0], destra);
    else destra.append(h("p", { class: "tm-vuoto", testo: "Scegli una chat." }));
  };
  // Uscendo dalla vista chat: niente più aggiornamenti, il contenuto torna normale.
  window.addEventListener("hashchange", () => {
    if (!location.hash.startsWith("#chat")) { fermaAggiornamento(); document.querySelector(".tm-contenuto")?.classList.remove("tm-contenuto-chat"); }
  });

  function disegnaElenco(attiva) {
    const { conversazioni, puo_creare_gruppi, persone } = st.elenco;
    const voci = conversazioni.map((c) => h("a", { class: "tm-chat-voce" + (c.id === attiva ? " attiva" : ""), href: "#chat/" + c.id },
      h("span", { class: "tm-chat-avatar" + (c.tipo === "bacheca" ? " jack" : ""), "aria-hidden": "true", testo: c.tipo === "tutti" ? "T" : c.tipo === "bacheca" ? "J" : iniziali(c.nome) }),
      h("span", { class: "tm-chat-voce-testo" },
        h("span", { class: "tm-chat-voce-nome" }, h("span", { testo: c.nome }), c.silenziata ? h("span", { class: "tm-muto", title: "Silenziata", testo: " · muta" }) : null),
        h("span", { class: "tm-chat-voce-anteprima", testo: c.anteprima || (c.tipo === "bacheca" ? "Quello che succede nei moduli" : "Nessun messaggio") })),
      c.non_letti ? h("span", { class: "tm-chat-contatore", testo: c.non_letti > 99 ? "99+" : String(c.non_letti) }) : null));
    // Una chat temporanea (temporanee.js): sta su questo dispositivo, nel Team non passa e qui non se ne sa niente.
    if (st.elenco.jack_in_privato) {
      voci.unshift(h("a", { class: "tm-chat-voce", href: "/chat?privata=1" },
        h("span", { class: "tm-chat-avatar jack", "aria-hidden": "true", testo: "J" }),
        h("span", { class: "tm-chat-voce-testo" }, h("span", { class: "tm-chat-voce-nome" }, h("span", { testo: "Jack, in privato" })),
          h("span", { class: "tm-chat-voce-anteprima", testo: "Il Team non la legge, e poi sparisce" }))));
    }
    const nuovo = h("details", { class: "tm-altro tm-chat-nuova" }, h("summary", { class: "tm-bottone-leggero", testo: "Nuova chat" }),
      h("div", { class: "tm-altro-menu" },
        persone.map((p) => h("button", { type: "button", testo: p.nome, onclick: async () => {
          try { const { conversazione } = await api("/api/team/chat", { azione: "due", persona: p.id }); location.hash = "chat/" + conversazione.id; } catch (e) { avviso(e.message, true); }
        } })),
        puo_creare_gruppi && persone.length > 1 ? h("button", { type: "button", class: "tm-separato", testo: "Nuovo gruppo", onclick: nuovoGruppo }) : null));
    const perso = h("button", { type: "button", class: "tm-bottone-leggero", testo: "Cosa mi sono perso", onclick: async () => {
      inCorso(perso);
      try { const { riassunto } = await api("/api/team/chat", { azione: "perso" }); finestra("Cosa ti sei perso", riassunto); }
      catch (e) { avviso(e.message, true); } finally { inCorso(perso, false); }
    } });
    const cerca = h("input", { class: "tm-campo", type: "search", placeholder: "Cerca nelle chat", "aria-label": "Cerca nelle chat" });
    cerca.addEventListener("keydown", async (e) => {
      if (e.key !== "Enter" || !cerca.value.trim()) return;
      try {
        const { trovati } = await api("/api/team/chat", { azione: "cerca", testo: cerca.value });
        finestra(`«${cerca.value}»`, trovati.length ? null : "Niente trovato.", trovati.map((m) => h("a", { class: "tm-chat-trovato", href: "#chat/" + m.conversazione, onclick: () => document.querySelector(".tm-finestra")?.close() },
          h("span", { class: "tm-muto tm-piccolo", testo: `${m.nome_conversazione} · ${m.nome} · ${giorno(m.quando)} ${ora(m.quando)}` }), h("span", { testo: m.testo }))));
      } catch (err) { avviso(err.message, true); }
    });
    return h("div", { class: "tm-chat-elenco" }, h("div", { class: "tm-chat-strumenti" }, cerca, h("div", { class: "tm-azioni tm-azioni-sinistra" }, nuovo, perso)), h("nav", {}, voci));
  }

  function finestra(titolo, testo, figli = []) {
    const f = h("dialog", { class: "tm-finestra tm-finestra-larga" }, h("h2", { testo: titolo }),
      testo ? h("div", { class: "tm-testo-lungo", testo }) : null, ...figli,
      h("div", { class: "tm-azioni" }, h("button", { type: "button", class: "tm-bottone", testo: "Chiudi", onclick: () => f.close() })));
    f.addEventListener("close", () => f.remove());
    document.body.append(f);
    f.showModal();
  }

  function nuovoGruppo() {
    document.querySelector(".tm-chat-nuova")?.removeAttribute("open");
    const nome = h("input", { class: "tm-campo", placeholder: "Per esempio: Cantiere Verdi" });
    const scelte = st.elenco.persone.map((p) => ({ p, c: h("input", { type: "checkbox" }) }));
    const f = h("dialog", { class: "tm-finestra" }, h("h2", { testo: "Nuovo gruppo" }),
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Nome" }), nome),
      h("div", { class: "tm-procedura" }, scelte.map(({ p, c }) => h("label", { class: "tm-spunta" }, c, h("span", { testo: p.nome })))),
      h("div", { class: "tm-azioni" },
        h("button", { type: "button", class: "tm-bottone-leggero", testo: "Annulla", onclick: () => f.close() }),
        h("button", { type: "button", class: "tm-bottone", testo: "Crea", onclick: async () => {
          try {
            const { conversazione } = await api("/api/team/chat", { azione: "gruppo", nome: nome.value, persone: scelte.filter((x) => x.c.checked).map((x) => x.p.id) });
            f.close(); location.hash = "chat/" + conversazione.id;
          } catch (e) { avviso(e.message, true); }
        } })));
    f.addEventListener("close", () => f.remove());
    document.body.append(f);
    f.showModal();
    nome.focus();
  }

  // ------------------------------------------------------------------ una chat
  async function apriChat(c, dove) {
    st.cid = c.id; st.n = 0; st.messaggi.clear();
    const lista = h("div", { class: "tm-chat-messaggi", role: "log", "aria-live": "polite" });
    st.lista = lista;
    const testa = h("div", { class: "tm-chat-testa" },
      h("a", { class: "tm-chat-torna", href: "#chat", "aria-label": "Tutte le chat", testo: "‹" }),
      h("div", { class: "tm-chat-testa-nome" }, h("strong", { testo: c.nome }),
        c.membri.length ? h("span", { class: "tm-muto tm-piccolo", testo: c.membri.map((m) => m.nome).join(", ") }) : null),
      c.tipo !== "bacheca" ? h("button", { type: "button", class: "tm-bottone-leggero", testo: c.silenziata ? "Riattiva" : "Silenzia",
        title: c.silenziata ? "Riattiva le notifiche" : "Niente notifiche (le menzioni arrivano lo stesso)", onclick: async (e) => {
          try { await api(`/api/team/chat/${c.id}`, { azione: "silenzia", si: !c.silenziata }); c.silenziata = !c.silenziata; e.target.textContent = c.silenziata ? "Riattiva" : "Silenzia"; avviso(c.silenziata ? "Silenziata" : "Notifiche riattivate"); }
          catch (err) { avviso(err.message, true); }
        } }) : null);
    const parti = [testa, lista];
    if (c.tipo !== "bacheca") parti.push(casella(c));
    dove.replaceChildren(...parti);
    await carica(true);
    avviaAggiornamento();
  }

  function casella(c) {
    const testo = h("textarea", { class: "tm-campo tm-chat-scrivi", rows: "1", placeholder: "Scrivi (anche a @Jack)", "aria-label": "Messaggio" });
    const io = T.team.io;
    const urgente = io.ruolo === "titolare" || io.ruolo === "socio" ? h("input", { type: "checkbox", title: "Urgente: arriva anche fuori orario" }) : null;
    const foto = h("input", { type: "file", accept: "image/*", hidden: true });
    const invia = async (allegato) => {
      const t = testo.value.trim();
      if (!t && !allegato) return;
      testo.value = ""; testo.style.height = "";
      try {
        const { messaggio } = await api(`/api/team/chat/${c.id}`, { testo: t, file: allegato, urgente: urgente?.checked || false });
        if (urgente) urgente.checked = false;
        aggiungi([messaggio]);
        st.n = Math.max(st.n, messaggio.id);
      } catch (e) { testo.value = t; avviso(e.message, true); }
    };
    testo.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); invia(); } });
    testo.addEventListener("input", () => { testo.style.height = "auto"; testo.style.height = Math.min(testo.scrollHeight, 160) + "px"; });
    foto.addEventListener("change", async () => {
      const f = foto.files[0];
      if (!f) return;
      try {
        const { id } = await api("/api/team/file?tipo=foto", f, { headers: { "Content-Type": f.type || "application/octet-stream" } });
        await invia({ id, nome: f.name, tipo: "foto" });
      } catch (e) { avviso(e.message, true); }
      foto.value = "";
    });
    return h("div", { class: "tm-chat-casella" },
      h("button", { type: "button", class: "tm-chat-tasto", "aria-label": "Manda una foto", title: "Foto", onclick: () => foto.click(), testo: "+" }), foto,
      testo,
      urgente ? h("label", { class: "tm-chat-urgente", title: "Urgente: arriva anche fuori orario" }, urgente, h("span", { testo: "Urgente" })) : null,
      h("button", { type: "button", class: "tm-bottone", testo: "Invia", onclick: () => invia() }));
  }

  async function carica(prima = false) {
    const cid = st.cid;
    const q = prima ? "" : `?dal=${st.n}`;
    const r = await api(`/api/team/chat/${cid}${q}`).catch(() => null);
    if (!r || cid !== st.cid) return;
    if (prima) { st.altriPrima = r.altri_prima; st.primo = r.messaggi[0]?.id || 0; }
    for (const m of r.cambiati || []) aggiorna(m);
    aggiungi(r.messaggi, prima);
    st.n = Math.max(st.n, r.n);
  }

  function aggiungi(messaggi, prima = false) {
    const lista = st.lista;
    if (!lista) return;
    const inFondo = lista.scrollHeight - lista.scrollTop - lista.clientHeight < 80;
    if (prima && st.altriPrima) lista.append(h("button", { type: "button", class: "tm-bottone-leggero tm-chat-prima", testo: "Messaggi precedenti", onclick: precedenti }));
    if (prima && !messaggi.length) lista.append(h("p", { class: "tm-vuoto", testo: "Ancora nessun messaggio. Scrivi il primo." }));
    for (const m of messaggi) {
      if (st.messaggi.has(m.id)) { aggiorna(m); continue; }
      lista.querySelector(".tm-vuoto")?.remove();
      const ultimo = [...st.messaggi.values()].at(-1);
      if (!ultimo || giorno(ultimo.dati.quando) !== giorno(m.quando)) lista.append(h("div", { class: "tm-chat-giorno", testo: giorno(m.quando) }));
      const el = bolla(m, ultimo?.dati);
      st.messaggi.set(m.id, { el, dati: m });
      lista.append(el);
    }
    if (prima || inFondo || messaggi.some((m) => m.mio)) lista.scrollTop = lista.scrollHeight;
  }
  async function precedenti(e) {
    const r = await api(`/api/team/chat/${st.cid}?prima_di=${st.primo}`).catch(() => null);
    if (!r) return;
    e.target.remove();
    const lista = st.lista, altezza = lista.scrollHeight;
    const pezzi = [];
    if (r.altri_prima) pezzi.push(h("button", { type: "button", class: "tm-bottone-leggero tm-chat-prima", testo: "Messaggi precedenti", onclick: precedenti }));
    let prec = null;
    for (const m of r.messaggi) {
      if (st.messaggi.has(m.id)) continue;
      if (!prec || giorno(prec.quando) !== giorno(m.quando)) pezzi.push(h("div", { class: "tm-chat-giorno", testo: giorno(m.quando) }));
      const el = bolla(m, prec);
      st.messaggi.set(m.id, { el, dati: m });
      pezzi.push(el);
      prec = m;
    }
    st.primo = r.messaggi[0]?.id || st.primo;
    lista.prepend(...pezzi);
    lista.scrollTop = lista.scrollHeight - altezza;
  }
  function aggiorna(m) {
    const voce = st.messaggi.get(m.id);
    if (!voce) return;
    const nuovo = bolla(m, null, voce.el.classList.contains("continua"));
    voce.el.replaceWith(nuovo);
    st.messaggi.set(m.id, { el: nuovo, dati: m });
  }

  function testoConMenzioni(testo) {
    return testo.split(/(@[\wÀ-ÿ.'-]+)/g).map((p) => (p.startsWith("@") ? h("span", { class: "tm-menzione", testo: p }) : p));
  }
  function bolla(m, prec, continua) {
    const di_seguito = continua ?? (prec && prec.autore === m.autore && !prec.cancellato && (new Date(m.quando) - new Date(prec.quando)) < 5 * 60000);
    const corpo = h("div", { class: "tm-bolla-corpo" });
    if (m.cancellato) corpo.append(h("em", { class: "tm-muto", testo: "Messaggio cancellato" }));
    else {
      if (m.file?.tipo === "foto") corpo.append(h("a", { href: `/api/team/file/${encodeURIComponent(m.file.id)}`, target: "_blank", rel: "noopener" }, h("img", { class: "tm-bolla-foto", src: `/api/team/file/${encodeURIComponent(m.file.id)}`, alt: m.file.nome || "Foto", loading: "lazy" })));
      if (m.testo) corpo.append(h("div", { class: "tm-bolla-testo" }, testoConMenzioni(m.testo)));
    }
    const piede = h("div", { class: "tm-bolla-piede" }, m.urgente ? h("span", { class: "tm-stato rosso", testo: "Urgente" }) : null,
      h("span", { testo: ora(m.quando) + (m.modificato ? " · modificato" : "") }));
    if (m.si_modifica && !m.cancellato) {
      piede.append(h("button", { type: "button", class: "tm-bolla-azione", testo: "Modifica", onclick: async () => {
        const nuovo = await chiediTesto({ titolo: "Modifica il messaggio", valore: m.testo, ok: "Salva", lungo: true });
        if (nuovo === null || nuovo === m.testo) return;
        try { const r = await api(`/api/team/chat/${st.cid}`, { azione: "modifica", id: m.id, testo: nuovo }); aggiorna(r.messaggio); } catch (e) { avviso(e.message, true); }
      } }), h("button", { type: "button", class: "tm-bolla-azione", testo: "Cancella", onclick: async () => {
        if (!await chiediConferma({ frase: "Cancellare il messaggio?", ok: "Cancella", pericolo: true })) return;
        try { const r = await api(`/api/team/chat/${st.cid}`, { azione: "cancella", id: m.id }); aggiorna(r.messaggio); } catch (e) { avviso(e.message, true); }
      } }));
    }
    return h("div", { class: "tm-bolla" + (m.mio ? " mia" : "") + (m.autore === "jack" ? " jack" : "") + (di_seguito ? " continua" : "") },
      !m.mio && !di_seguito ? h("div", { class: "tm-bolla-nome", testo: m.nome }) : null, corpo, piede);
  }

  // ------------------------------------------------------------------ aggiornamento: solo a pagina visibile
  // Ogni avvio ha il suo numero: un giro rimasto in attesa della risposta, se intanto si e' cambiata chat,
  // non riparte (se no si accumulano aggiornamenti ogni 4 secondi che non si fermano piu').
  let generazione = 0;
  function avviaAggiornamento() {
    fermaAggiornamento();
    const mia = generazione;
    const giro = async () => {
      if (!document.hidden && st.cid && location.hash.startsWith("#chat")) await carica();
      if (mia === generazione) st.timer = setTimeout(giro, OGNI);
    };
    st.timer = setTimeout(giro, OGNI);
  }
  function fermaAggiornamento() { generazione++; clearTimeout(st.timer); st.timer = 0; }
  document.addEventListener("visibilitychange", () => { if (!document.hidden && st.timer && st.cid) carica(); });

  // Il numero dei non letti accanto a «Chat» nel menu (all'apertura e ogni minuto, se la pagina si vede).
  async function contaNonLetti() {
    if (document.hidden) return;
    try {
      const { non_letti } = await api("/api/team/chat/non_letti");
      const voce = document.querySelector('.tm-voce[data-dove="chat"]');
      if (!voce) return;
      let b = voce.querySelector(".tm-chat-contatore");
      if (!non_letti) { b?.remove(); return; }
      if (!b) { b = h("span", { class: "tm-chat-contatore" }); voce.append(b); }
      b.textContent = non_letti > 99 ? "99+" : String(non_letti);
    } catch { /* il numero non e' essenziale */ }
  }
  setTimeout(contaNonLetti, 1500);
  setInterval(() => { if (!document.hidden) contaNonLetti(); }, 60000);  // in sottofondo no: si aggiorna tornando
  document.addEventListener("visibilitychange", () => { if (!document.hidden) contaNonLetti(); });
})();
