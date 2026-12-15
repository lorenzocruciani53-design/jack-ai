// Impostazioni di Jack.
//
// Struttura:
//  - DATI: chiama() non lancia mai eccezioni; preferenze.salva() e' "ottimistica" (la UI
//    cambia subito, se il server rifiuta si torna indietro e si spiega il perche').
//  - UI: piccoli componenti (gruppo, riga, interruttore, segmenti, campo...) usati da
//    tutte le sezioni, cosi' ogni sezione e' solo una descrizione di cosa mostrare.
//  - SEZIONI: ognuna chiede al server solo i dati che le servono, quando la apri.
//  - FINESTRA: su computer menu a sinistra; su telefono elenco -> pagina, col tasto
//    indietro del telefono che funziona come ci si aspetta.
// Usa da chat.js: api, avviso, statoAccount, statoPin, impostaOCambiaPin, impostaSaluto,
// impostaAvatarGlobale, caricaElencoConversazioni, apriLaPrimaDisponibile, memoriaPersistente.

(function () {
  "use strict";

  // ---------------------------------------------------------------- icone
  const svg = (corpo) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${corpo}</svg>`;
  const IC = {
    profilo: svg('<circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-6 8-6s8 2 8 6"/>'),
    aspetto: svg('<path d="M12 3a9 9 0 1 0 0 18c1.1 0 1.6-.9 1.2-1.8-.5-1-.1-2.2 1.2-2.2H17a4 4 0 0 0 4-4c0-5.5-4-10-9-10z"/><circle cx="7.5" cy="11" r="1.1"/><circle cx="10.5" cy="7" r="1.1"/><circle cx="15" cy="7.5" r="1.1"/>'),
    personalizza: svg('<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.7 1.8 1.8.7-1.8.7L19 20l-.7-1.8-1.8-.7 1.8-.7z"/>'),
    internet: svg('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.5 3.8 5.5 3.8 9s-1.3 6.5-3.8 9c-2.5-2.5-3.8-5.5-3.8-9S9.5 5.5 12 3z"/>'),
    notifiche: svg('<path d="M6 16v-5a6 6 0 1 1 12 0v5l1.5 2h-15z"/><path d="M10 20a2 2 0 0 0 4 0"/>'),
    privacy: svg('<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>'),
    benessere: svg('<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>'),
    dispositivi: svg('<rect x="2.5" y="4" width="14" height="10" rx="2"/><path d="M6.5 18h6"/><rect x="16" y="9" width="5.5" height="11" rx="1.5"/>'),
    freccia: svg('<path d="M9 6l6 6-6 6"/>'),
    fotocamera: svg('<path d="M4 8h3l2-2.5h6L17 8h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>'),
    spunta: svg('<path d="M5 12.5l4.5 4.5L19 7"/>'),
    chiudi: svg('<line x1="17" y1="7" x2="7" y2="17"/><line x1="7" y1="7" x2="17" y2="17"/>'),
  };

  // ---------------------------------------------------------------- DOM
  const $ = (id) => document.getElementById(id);

  // h("button", { class, onclick, ... }, ...figli): crea un elemento. "html" solo per le icone qui sopra.
  function h(tag, props, ...figli) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "html") el.innerHTML = v;
      else if (k === "dataset") Object.assign(el.dataset, v);
      else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
      else if (["value", "checked", "disabled", "hidden", "selected"].includes(k)) el[k] = v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const f of figli.flat(Infinity)) {
      if (f === null || f === undefined || f === false) continue;
      el.append(f instanceof Node ? f : String(f));
    }
    return el;
  }

  // ---------------------------------------------------------------- dati
  // Non lancia mai: { ok, stato, dati, errore }.
  async function chiama(url, opzioni) {
    try {
      const r = await api(url, opzioni);
      let dati = null;
      try { dati = await r.json(); } catch { /* risposta senza JSON */ }
      return { ok: r.ok, stato: r.status, dati, errore: r.ok ? null : (dati && dati.error) || "Qualcosa non ha funzionato, riprova." };
    } catch {
      return { ok: false, stato: 0, dati: null, errore: "Connessione assente: riprova tra poco." };
    }
  }

  const inCorso = new Map();
  // Una sola richiesta alla volta per lo stesso indirizzo (aprire e richiudere in fretta non le moltiplica).
  // Ultima risposta buona per ogni indirizzo: riaprendo una sezione si vede subito,
  // e intanto si rinfresca in sottofondo (online ogni richiesta puo' costare un secondo).
  const ultime = new Map();
  function leggi(url) {
    if (!inCorso.has(url)) {
      inCorso.set(url, chiama(url).then((r) => { if (r.ok) ultime.set(url, r); return r; }).finally(() => inCorso.delete(url)));
    }
    return inCorso.get(url);
  }
  function leggiSubito(url) {
    if (ultime.has(url)) { leggi(url); return Promise.resolve(ultime.get(url)); }
    return leggi(url);
  }
  // Appena si aprono le impostazioni si chiede tutto insieme, in parallelo.
  function precarica() {
    for (const u of ["/api/voce/voci", "/api/memoria", "/api/pc/stato", "/api/telefono/stato", "/api/schermo/stato"]) leggi(u);
  }

  const preferenze = {
    dati: null,
    // Se le ho gia', le uso subito e le rinfresco in sottofondo.
    carica() {
      if (this.dati) { this.aggiorna(); return Promise.resolve(this.dati); }
      return this.aggiorna();
    },
    async aggiorna() {
      const r = await leggi("/api/preferenze");
      if (r.ok && r.dati) this.dati = r.dati.preferenze;
      return this.dati;
    },
    // Ottimistica: aggiorna subito, ripristina se il server dice di no. true = salvato.
    async salva(parziale) {
      const prima = this.dati;
      this.dati = { ...(this.dati || {}), ...parziale };
      const r = await chiama("/api/preferenze", { method: "PATCH", json: parziale });
      if (r.ok && r.dati) {
        this.dati = r.dati.preferenze;
        segnalaSalvato();
        return true;
      }
      this.dati = prima;
      avviso(r.errore);
      return false;
    },
  };

  let timerSalvato = 0;
  function segnalaSalvato() {
    const el = $("imp-salvato");
    el.replaceChildren(h("span", { html: IC.spunta }), "Salvato");
    el.classList.add("visibile");
    clearTimeout(timerSalvato);
    timerSalvato = setTimeout(() => el.classList.remove("visibile"), 1600);
  }

  // ---------------------------------------------------------------- componenti
  const ui = {
    gruppo(titolo, ...contenuto) {
      const opz = contenuto[0] && contenuto[0].constructor === Object ? contenuto.shift() : {};
      return h("section", { class: "imp-gruppo", hidden: opz.nascosto },
        titolo && h("h4", { class: "imp-gruppo-titolo" }, titolo),
        h("div", { class: "imp-scheda" }, contenuto),
        opz.nota && h("p", { class: "imp-nota" }, opz.nota)
      );
    },

    testo(titolo, descr) {
      return h("div", { class: "imp-riga-testo" },
        h("span", { class: "imp-riga-titolo" }, titolo),
        descr && h("span", { class: "imp-riga-descr" }, descr)
      );
    },

    riga(titolo, descr, ...controlli) {
      const c = controlli.filter(Boolean);
      return h("div", { class: "imp-riga" }, ui.testo(titolo, descr), c.length ? h("div", { class: "imp-riga-controlli" }, c) : null);
    },

    // Riga con interruttore: tutta la riga e' toccabile. cambia(nuovo) -> false per annullare.
    interruttore(titolo, descr, valore, cambia) {
      const input = h("input", { type: "checkbox", role: "switch", class: "imp-switch-input", checked: !!valore });
      input.addEventListener("change", async () => {
        const nuovo = input.checked;
        input.disabled = true;
        let ok = false;
        try { ok = await cambia(nuovo); } finally { input.disabled = false; }
        if (ok === false) input.checked = !nuovo;
      });
      const riga = h("label", { class: "imp-riga imp-riga-tocca" }, ui.testo(titolo, descr), input, h("span", { class: "imp-switch", "aria-hidden": "true" }));
      riga.imposta = (v) => (input.checked = !!v);
      return riga;
    },

    // Scelta a segmenti. opzioni: [[valore, etichetta], ...]. cambia(valore) -> false per annullare.
    segmenti(opzioni, valore, cambia, etichettaAccessibile) {
      const el = h("div", { class: "imp-segmenti", role: "radiogroup", "aria-label": etichettaAccessibile || "" });
      const pulsanti = opzioni.map(([v, testo]) => h("button", {
        type: "button", role: "radio", class: "imp-segmento", dataset: { val: v },
        onclick: async () => {
          if (el.dataset.attuale === v || el.classList.contains("disattivo")) return;
          const prima = el.dataset.attuale;
          el.imposta(v);
          if ((await cambia(v)) === false) el.imposta(prima);
        },
      }, testo));
      el.append(...pulsanti);
      el.imposta = (v) => {
        el.dataset.attuale = v;
        for (const b of pulsanti) {
          const sel = b.dataset.val === v;
          b.classList.toggle("selezionato", sel);
          b.setAttribute("aria-checked", sel ? "true" : "false");
        }
      };
      el.disattiva = (si) => {
        el.classList.toggle("disattivo", !!si);
        for (const b of pulsanti) b.disabled = !!si;
      };
      el.imposta(valore);
      return el;
    },

    selettore(opzioni, valore, cambia, etichetta) {
      const s = h("select", { class: "imp-select", "aria-label": etichetta || "" },
        opzioni.map(([v, testo]) => h("option", { value: v }, testo)));
      s.value = String(valore);
      s.addEventListener("change", () => cambia(s.value));
      return s;
    },

    // Campo di testo salvato quando esci dal campo o premi Invio (non a ogni lettera).
    campo({ etichetta, valore, segnaposto, max, tipo = "text", righe, salva, autocomplete }) {
      const id = "imp-campo-" + Math.random().toString(36).slice(2, 8);
      const attr = { id, class: "imp-input", placeholder: segnaposto || "", maxlength: max, autocomplete: autocomplete || "off", value: valore || "" };
      const input = righe ? h("textarea", { ...attr, rows: righe }) : h("input", { ...attr, type: tipo });
      let ultimo = input.value;
      const contatore = max && righe ? h("span", { class: "imp-contatore" }) : null;
      const aggiornaContatore = () => contatore && (contatore.textContent = `${input.value.length}/${max}`);
      aggiornaContatore();
      input.addEventListener("input", aggiornaContatore);
      if (salva) {
        input.addEventListener("change", async () => {
          if (input.value === ultimo) return;
          const valoreNuovo = input.value;
          if ((await salva(valoreNuovo)) === false) input.value = ultimo;
          else ultimo = valoreNuovo;
          aggiornaContatore();
        });
        if (!righe) input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
      }
      const el = h("div", { class: "imp-campo" },
        etichetta && h("label", { class: "imp-etichetta", for: id }, etichetta), input, contatore);
      el.input = input;
      return el;
    },

    bottone(testo, onClick, variante = "secondario", extra = {}) {
      const b = h("button", { type: "button", class: "imp-btn imp-btn-" + variante, ...extra }, testo);
      b.addEventListener("click", async () => {
        if (b.disabled) return;
        b.disabled = true;
        try { await onClick(b); } finally { b.disabled = false; }
      });
      return b;
    },

    // Elenco di "pillole" rimovibili (siti, cartelle).
    pillole(elementi, rimuovi, vuoto) {
      if (!elementi.length) return h("p", { class: "imp-vuoto" }, vuoto);
      return h("div", { class: "imp-pillole" }, elementi.map((testo) =>
        h("span", { class: "imp-pillola" },
          h("span", { class: "imp-pillola-testo", title: testo }, testo),
          h("button", { type: "button", class: "imp-pillola-x", "aria-label": "Togli " + testo, html: IC.chiudi, onclick: () => rimuovi(testo) }))));
    },

    // Campo + pulsante "Aggiungi" con errore sotto.
    aggiungi({ segnaposto, testoBtn = "Aggiungi", aggiungi, extra }) {
      const input = h("input", { class: "imp-input", type: "text", placeholder: segnaposto, autocomplete: "off", autocapitalize: "off", spellcheck: "false" });
      const errore = h("p", { class: "imp-errore", hidden: true });
      const invia = async () => {
        const v = input.value.trim();
        if (!v) return;
        errore.hidden = true;
        const err = await aggiungi(v);
        if (err) { errore.textContent = err; errore.hidden = false; } else input.value = "";
      };
      input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); invia(); } });
      return h("div", { class: "imp-aggiungi" },
        h("div", { class: "imp-aggiungi-riga" }, input, ui.bottone(testoBtn, invia), extra),
        errore);
    },

    caricamento() {
      return h("div", { class: "imp-scheletro", "aria-label": "Caricamento" }, h("span"), h("span"), h("span"));
    },

    errore(testo, riprova) {
      return h("div", { class: "imp-stato-errore" }, h("p", {}, testo), riprova && ui.bottone("Riprova", riprova));
    },
  };

  // Mostra lo scheletro finche' i dati non arrivano, poi disegna (solo se la sezione e' ancora aperta).
  async function conDati(el, viva, carica, disegna) {
    const segnaposto = ui.caricamento();
    const timer = setTimeout(() => el.append(segnaposto), 120); // niente lampo per risposte veloci
    const dati = await carica();
    clearTimeout(timer);
    segnaposto.remove();
    if (!viva()) return;
    if (dati === null || dati === undefined) {
      el.append(ui.errore("Non riesco a caricare queste impostazioni.", () => { el.replaceChildren(); return conDati(el, viva, carica, disegna); }));
      return;
    }
    disegna(dati);
  }

  // ================================================================ SEZIONI

  // ---------------------------------------------------------------- Profilo
  function sezioneProfilo(el, viva) {
    const utente = (statoAccount && statoAccount.username) || "";
    const avatar = h("button", { type: "button", class: "imp-avatar", "aria-label": "Cambia la foto del profilo" });
    const inputFoto = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", hidden: true });
    const nome = h("div", { class: "imp-profilo-nome" });
    const sotto = h("div", { class: "imp-profilo-sotto" }, "@" + utente);
    const uso = h("div", { class: "imp-profilo-sotto" });
    const togliFoto = h("button", { type: "button", class: "imp-link", hidden: true }, "Rimuovi foto");

    function aggiornaTesta() {
      const d = preferenze.dati || {};
      const iniziale = (d.nome_preferito || utente || "J").trim()[0].toUpperCase();
      avatar.replaceChildren(
        d.foto_profilo ? h("img", { src: d.foto_profilo, alt: "" }) : h("span", { class: "imp-avatar-iniziale" }, iniziale),
        h("span", { class: "imp-avatar-modifica", html: IC.fotocamera })
      );
      nome.textContent = d.nome_preferito || d.nome_completo || utente;
      togliFoto.hidden = !d.foto_profilo;
      impostaAvatarGlobale(d.foto_profilo || "");
      impostaSaluto(utente, d.nome_preferito);
    }

    avatar.addEventListener("click", () => inputFoto.click());
    inputFoto.addEventListener("change", async () => {
      const file = inputFoto.files[0];
      inputFoto.value = "";
      if (!file) return;
      let dataUrl;
      try { dataUrl = await ridimensionaFoto(file); } catch { return avviso("Non riesco a leggere questa immagine."); }
      if (await preferenze.salva({ foto_profilo: dataUrl })) aggiornaTesta();
    });
    togliFoto.addEventListener("click", async () => {
      if (await preferenze.salva({ foto_profilo: "" })) aggiornaTesta();
    });

    el.append(h("div", { class: "imp-profilo" }, avatar, inputFoto,
      h("div", { class: "imp-profilo-testo" }, nome, sotto, uso, togliFoto)));
    aggiornaTesta();

    leggi("/api/mio-utilizzo").then((r) => {
      if (!r.ok || !viva()) return;
      uso.textContent = `Oggi: ${durata(r.dati.uso.oggi)} · ${r.dati.messaggi_oggi} messaggi`;
      campoEmail.input.value = r.dati.email || "";
    });

    const campoEmail = ui.campo({ tipo: "email", segnaposto: "nome@esempio.it", autocomplete: "email" });
    const erroreEmail = h("p", { class: "imp-errore", hidden: true });
    const statoEmail = h("p", { class: "imp-nota imp-nota-dentro" });
    const btnProvaEmail = ui.bottone("Invia email di prova", async () => {
      const r = await chiama("/api/email-prova", { json: {} });
      statoEmail.textContent = r.ok ? r.dati.messaggio : r.errore;
      statoEmail.classList.toggle("imp-errore", !r.ok);
    }, "testo");
    leggi("/api/whoami").then((r) => {
      if (!r.ok || !viva()) return;
      if (!r.dati.email_attiva) {
        statoEmail.textContent = "L'invio delle email sul server non è ancora attivo: l'indirizzo viene salvato, ma il messaggio di recupero non partirebbe.";
        btnProvaEmail.hidden = true;
      }
    });
    const pw = {
      attuale: ui.campo({ tipo: "password", etichetta: "Password attuale", autocomplete: "current-password" }),
      nuova: ui.campo({ tipo: "password", etichetta: "Nuova password", segnaposto: "Almeno 8 caratteri", autocomplete: "new-password" }),
    };
    const errorePw = h("p", { class: "imp-errore", hidden: true });
    const formPw = h("div", { class: "imp-sottoform", hidden: true }, pw.attuale, pw.nuova, errorePw,
      h("div", { class: "imp-azioni" },
        ui.bottone("Annulla", () => { formPw.hidden = true; btnPw.hidden = false; }, "testo"),
        ui.bottone("Cambia password", async () => {
          errorePw.hidden = true;
          const r = await chiama("/api/cambia-password", { json: { attuale: pw.attuale.input.value, nuova: pw.nuova.input.value } });
          if (!r.ok) { errorePw.textContent = r.errore; errorePw.hidden = false; return; }
          pw.attuale.input.value = pw.nuova.input.value = "";
          formPw.hidden = true; btnPw.hidden = false;
          avviso("Password cambiata.");
        }, "primario")));
    const btnPw = ui.bottone("Cambia", () => { formPw.hidden = false; btnPw.hidden = true; pw.attuale.input.focus(); });
    const btnPin = ui.bottone(statoPin.impostato ? "Cambia" : "Imposta", async () => {
      await impostaOCambiaPin();
      btnPin.textContent = statoPin.impostato ? "Cambia" : "Imposta";
    });

    const sezNome = h("div");
    el.append(sezNome);
    conDati(sezNome, viva, () => preferenze.carica(), (d) => {
      const rifai = ui.bottone("Compila di nuovo da solo", async () => {
        rifai.disabled = true;
        rifai.textContent = "Ci penso…";
        const r = await chiama("/api/profilo/compila", { json: { rifai: true } });
        rifai.disabled = false;
        rifai.textContent = "Compila di nuovo da solo";
        if (!r.ok || !r.dati.trovato) return avviso("Dal tuo account non riesco a capire il nome: scrivilo tu.");
        const campi = sezNome.querySelectorAll("input");
        campi[0].value = d.nome_completo = r.dati.preferenze.nome_completo;
        campi[1].value = d.nome_preferito = r.dati.preferenze.nome_preferito;
        Object.assign(preferenze.dati, r.dati.preferenze);
        aggiornaTesta();
        segnalaSalvato();
      }, "testo");
      sezNome.append(ui.gruppo("Il tuo nome", { nota: "Jack li ricava dal tuo account: puoi correggerli quando vuoi." },
        h("div", { class: "imp-riga imp-riga-campi" },
          ui.campo({ etichetta: "Nome completo", valore: d.nome_completo, segnaposto: "Facoltativo", max: 80,
            salva: async (v) => { const ok = await preferenze.salva({ nome_completo: v }); if (ok) aggiornaTesta(); return ok; } }),
          ui.campo({ etichetta: "Come vuoi che Jack ti chiami", valore: d.nome_preferito, segnaposto: "Facoltativo", max: 40,
            salva: async (v) => { const ok = await preferenze.salva({ nome_preferito: v }); if (ok) aggiornaTesta(); return ok; } })),
        h("div", { class: "imp-riga" }, rifai)));
      aggiornaTesta();
    });

    el.append(
      ui.gruppo("Accesso e sicurezza",
        h("div", { class: "imp-riga imp-riga-colonna" },
          ui.testo("Email di recupero", "Serve per rientrare in Jack se dimentichi la password."),
          h("div", { class: "imp-aggiungi-riga" }, campoEmail, ui.bottone("Salva", async () => {
            erroreEmail.hidden = true;
            const email = campoEmail.input.value.trim();
            const r = await chiama("/api/mia-email", { json: { email } });
            if (!r.ok) { erroreEmail.textContent = r.errore; erroreEmail.hidden = false; return; }
            statoAccount.email = email;
            segnalaSalvato();
          })),
          erroreEmail,
          h("div", { class: "imp-riga-interna" }, statoEmail, btnProvaEmail)),
        h("div", { class: "imp-riga imp-riga-colonna" },
          h("div", { class: "imp-riga-interna" }, ui.testo("Password", "Cambiala quando vuoi: ti serve quella attuale."), btnPw),
          formPw),
        riquadroDuePassaggi(),
        ui.riga("PIN per chat e progetti", "Apre l'area con le chat e i progetti bloccati. Uscendo si richiude da sola. Vale su tutti i dispositivi.", btnPin)),
      ui.gruppo(null,
        h("a", { href: "/logout", class: "imp-riga imp-riga-tocca imp-riga-pericolo", onclick: () => window.svuotaCacheJack?.() }, ui.testo("Esci da Jack"), h("span", { class: "imp-chevron", html: IC.freccia })))
    );
  }

  // Accesso in due passaggi: oltre alla password, il codice di un'app come Google Authenticator.
  function riquadroDuePassaggi() {
    const corpo = h("div", { class: "imp-sottoform", hidden: true });
    const errore = h("p", { class: "imp-errore", hidden: true });
    const tasto = ui.bottone("…", () => {});
    let acceso = false;
    const password = ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" });
    const codice = ui.campo({ etichetta: "Codice a sei cifre", autocomplete: "one-time-code" });
    const azioni = (testo, fai) => h("div", { class: "imp-azioni" }, ui.bottone("Annulla", chiudi, "testo"), ui.bottone(testo, fai, "primario"));
    const mostra = (...cose) => { errore.hidden = true; corpo.replaceChildren(...cose, errore); corpo.hidden = false; tasto.hidden = true; };
    const sbaglio = (r) => { errore.textContent = r.errore; errore.hidden = false; };

    function segna(si) { acceso = si; tasto.textContent = si ? "Spegni" : "Attiva"; }
    function chiudi() {
      corpo.hidden = true; tasto.hidden = false; corpo.replaceChildren();
      password.input.value = codice.input.value = "";
    }
    async function inizia() {
      const r = await chiama("/api/due-passaggi/inizia", { json: { password: password.input.value } });
      if (!r.ok) return sbaglio(r);
      codice.input.value = "";
      mostra(
        h("p", {}, "Nell'app dei codici (Google Authenticator, Microsoft Authenticator…) aggiungi un account con questa chiave:"),
        h("p", { class: "imp-chiave" }, r.dati.segreto.match(/.{1,4}/g).join(" ")),
        h("p", {}, h("a", { href: r.dati.link }, "Sei sul telefono? Tocca qui per aggiungerla da sola")),
        codice, azioni("Conferma", conferma));
    }
    async function conferma() {
      const r = await chiama("/api/due-passaggi/conferma", { json: { codice: codice.input.value } });
      if (!r.ok) return sbaglio(r);
      segna(true);
      mostra(
        h("p", {}, "Acceso. Salva questi codici di riserva in un posto sicuro: servono se perdi il telefono, ognuno vale una volta e non li rivedrai."),
        h("p", { class: "imp-chiave" }, r.dati.recuperi.join("   ")),
        h("div", { class: "imp-azioni" }, ui.bottone("Li ho salvati", chiudi, "primario")));
    }
    async function spegni() {
      const r = await chiama("/api/due-passaggi/spegni", { json: { password: password.input.value, codice: codice.input.value } });
      if (!r.ok) return sbaglio(r);
      segna(false);
      chiudi();
      avviso("Due passaggi spenti.");
    }
    tasto.addEventListener("click", () => (acceso ? mostra(password, codice, azioni("Spegni", spegni)) : mostra(password, azioni("Continua", inizia))));
    leggi("/api/due-passaggi").then((r) => segna(!!(r.ok && r.dati.attivo)));
    return h("div", { class: "imp-riga imp-riga-colonna" },
      h("div", { class: "imp-riga-interna" }, ui.testo("Accesso in due passaggi", "Oltre alla password chiede il codice del telefono: chi scopre la password non entra."), tasto),
      corpo);
  }

  function ridimensionaFoto(file) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        const lato = 160;
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = lato;
        const scala = Math.max(lato / img.width, lato / img.height);
        const w = img.width * scala, hh = img.height * scala;
        canvas.getContext("2d").drawImage(img, (lato - w) / 2, (lato - hh) / 2, w, hh);
        URL.revokeObjectURL(url);
        resolve(canvas.toDataURL("image/jpeg", 0.85));
      };
      img.onerror = () => { URL.revokeObjectURL(url); reject(); };
      img.src = url;
    });
  }

  // ---------------------------------------------------------------- Aspetto (salvato nel browser)
  let aspetto = caricaAspetto();
  let fotogramma = 0;
  // Al massimo un salvataggio per fotogramma: trascinando colore o dimensione arrivano decine di eventi.
  function aggiornaAspetto() {
    applicaAspetto(aspetto);
    if (fotogramma) return;
    fotogramma = requestAnimationFrame(() => {
      fotogramma = 0;
      salvaAspetto(aspetto);
      segnalaSalvato();
    });
  }
  let sincronizzaAspetto = () => {};
  window.addEventListener("jack-aspetto-esterno", () => {
    aspetto = caricaAspetto();
    sincronizzaAspetto();
  });

  const FONT = [["moderno", "Semplice"], ["elegante", "Da libro"], ["leggibile", "Più leggibile"], ["monospazio", "Da programmatore"]];
  const GRANDEZZE = [["14", "Piccolo"], ["15.5", "Normale"], ["17", "Grande"], ["19", "Enorme"]];

  // Colori pronti al posto del selettore di sistema (diverso e scomodo su ogni telefono).
  const ACCENTI = ["#4285F4", "#0f7c9c", "#10a37f", "#b07a2a", "#e2574c", "#c2577a", "#7c5cd6", "#64748b"];
  const SFONDI = ["#ffffff", "#f1f6f9", "#f7f4ee", "#f6f4fb", "#000000", "#0f1623", "#1a1b1e", "#1e1c17"];

  const hsl = (tono, sat, luce) => {
    sat /= 100; luce /= 100;
    const k = (n) => (n + tono / 30) % 12;
    const a = sat * Math.min(luce, 1 - luce);
    const f = (n) => luce - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
    return "#" + [f(0), f(8), f(4)].map((x) => Math.round(x * 255).toString(16).padStart(2, "0")).join("");
  };

  // Tavolozza: tondini toccabili + una barra per una sfumatura qualsiasi.
  function tavolozza(chiave, colori, barra) {
    const tondi = colori.map((c) => h("button", {
      type: "button", class: "imp-tondo", style: `--c:${c}`, dataset: { c }, "aria-label": "Colore " + c,
      onclick: () => scegli(c),
    }));
    const cursore = h("input", { type: "range", class: "imp-range imp-range-colore " + barra.classe, min: 0, max: barra.max, step: 1, value: 0, "aria-label": barra.etichetta });
    cursore.addEventListener("input", () => scegli(barra.colore(Number(cursore.value)), true));
    function scegli(c, daBarra) {
      aspetto[chiave] = c;
      aspetto.preset = "";
      aggiornaAspetto();
      if (!daBarra) sincronizzaAspetto(); else segna();
    }
    const segna = () => {
      for (const t of tondi) t.classList.toggle("selezionato", t.dataset.c.toLowerCase() === String(aspetto[chiave]).toLowerCase());
    };
    const el = h("div", { class: "imp-tavolozza" }, h("div", { class: "imp-tondi" }, tondi),
      h("div", { class: "imp-barra-colore" }, h("span", { class: "imp-barra-etichetta" }, barra.etichetta), cursore));
    el.segna = segna;
    return el;
  }

  function sezioneAspetto(el, viva) {
    const schede = Object.entries(TEMI_PRESET).map(([chiave, tema]) => {
      const scuro = luminanza(tema.sfondo) < 0.5;
      const anteprima = h("span", { class: "imp-tema-anteprima", style: `background:${tema.sfondo}` },
        h("span", { class: "imp-tema-bolla", style: `background:${tema.accento}` }),
        h("span", { class: "imp-tema-riga", style: `background:${scuro ? "rgba(255,255,255,.22)" : "rgba(0,0,0,.12)"}` }),
        h("span", { class: "imp-tema-riga corta", style: `background:${scuro ? "rgba(255,255,255,.14)" : "rgba(0,0,0,.08)"}` }));
      return h("button", {
        type: "button", class: "imp-tema", dataset: { tema: chiave }, "aria-label": "Tema " + tema.nome,
        onclick: () => {
          aspetto.preset = chiave;
          aspetto.accento = tema.accento;
          aspetto.sfondo = tema.sfondo;
          aspetto.stile = tema.stile || "classico";
          aggiornaAspetto();
          sincronizzaAspetto();
        },
      }, anteprima, h("span", { class: "imp-tema-nome" }, tema.nome), h("span", { class: "imp-tema-spunta", html: IC.spunta }));
    });

    const accenti = tavolozza("accento", ACCENTI, {
      etichetta: "Sfumatura", classe: "arcobaleno", max: 359, colore: (v) => hsl(v, 72, 52),
    });
    const sfondi = tavolozza("sfondo", SFONDI, {
      etichetta: "Luminosità", classe: "luminosita", max: 100, colore: (v) => hsl(225, 12, v),
    });

    const grandezza = ui.segmenti(GRANDEZZE, "15.5", (v) => {
      aspetto.dimensione = Number(v);
      aggiornaAspetto();
    }, "Dimensione del testo");
    const vicina = () => GRANDEZZE.map(([v]) => v).reduce((m, v) => (Math.abs(v - aspetto.dimensione) < Math.abs(m - aspetto.dimensione) ? v : m));
    const anteprimaTesto = h("div", { class: "imp-anteprima-testo", "aria-hidden": "true" },
      h("span", { class: "imp-anteprima-tu" }, "Che tempo fa domani?"),
      h("span", { class: "imp-anteprima-jack" }, "Sole, con 14 gradi a mezzogiorno."));

    const scelta = (chiave) => (v) => { aspetto[chiave] = v; aggiornaAspetto(); sincronizzaAspetto(); };
    const larghezza = ui.segmenti([["stretta", "Stretta"], ["media", "Media"], ["ampia", "Ampia"], ["piena", "Piena"]], aspetto.larghezza, scelta("larghezza"), "Larghezza della chat");
    const densita = ui.segmenti([["compatta", "Compatta"], ["comoda", "Comoda"], ["ampia", "Ampia"]], aspetto.densita, scelta("densita"), "Spaziatura");
    const forma = ui.segmenti([["arrotondate", "Arrotondati"], ["squadrate", "Squadrati"]], aspetto.forma, scelta("forma"), "Angoli dei messaggi");
    const font = ui.selettore(FONT, aspetto.font, scelta("font"), "Carattere dell'interfaccia");
    const fontRisposte = ui.selettore([["uguale", "Come l'interfaccia"], ...FONT], aspetto.fontRisposte, scelta("fontRisposte"), "Carattere delle risposte");
    const colonna = (titolo, descr, controllo) => h("div", { class: "imp-riga imp-riga-colonna" }, ui.testo(titolo, descr), controllo);

    sincronizzaAspetto = () => {
      for (const s of schede) s.classList.toggle("selezionato", s.dataset.tema === aspetto.preset);
      accenti.segna();
      sfondi.segna();
      grandezza.imposta(vicina());
      larghezza.imposta(aspetto.larghezza);
      densita.imposta(aspetto.densita);
      forma.imposta(aspetto.forma);
      font.value = aspetto.font;
      fontRisposte.value = aspetto.fontRisposte;
    };

    const temiDi = (scuri) => h("div", { class: "imp-temi" },
      schede.filter((s) => (luminanza(TEMI_PRESET[s.dataset.tema].sfondo) < 0.5) === scuri));
    el.append(
      ui.gruppo("Temi chiari", temiDi(false)),
      ui.gruppo("Temi scuri", { nota: "Ogni dispositivo può avere il suo tema." }, temiDi(true)),
      ui.gruppo("Testo",
        h("div", { class: "imp-riga imp-riga-colonna" }, anteprimaTesto, ui.testo("Dimensione", null), grandezza),
        ui.riga("Carattere dei menu", null, font),
        ui.riga("Carattere delle risposte", null, fontRisposte)),
      ui.gruppo("Chat",
        colonna("Spazio tra i messaggi", null, densita),
        colonna("Angoli dei messaggi", null, forma),
        h("div", { class: "imp-solo-grande" }, colonna("Larghezza", null, larghezza))),
      h("details", { class: "imp-piu" }, h("summary", {}, "Colori su misura"),
        ui.gruppo(null,
          colonna("Colore principale", "Pulsanti, link e dettagli.", accenti),
          colonna("Sfondo", "Il testo cambia colore da solo per restare leggibile.", sfondi))),
      gruppoAtmosfera(),
      rigaIconaApp(viva),
      h("div", { class: "imp-fondo" }, ui.bottone("Ripristina l'aspetto predefinito", () => {
        aspetto = { ...PREDEFINITI };
        aggiornaAspetto();
        sincronizzaAspetto();
      }, "testo"))
    );
    sincronizzaAspetto();
  }

  // ---------------------------------------------------------------- Atmosfera viva
  function gruppoAtmosfera() {
    const A = window.JackAtmosfera;
    if (!A) return null;
    const s = A.scelte();
    const adesso = h("span", { class: "imp-riga-descr imp-atmosfera-ora" }, A.descrivi());
    const aggiorna = () => setTimeout(() => { adesso.textContent = A.descrivi(); }, 50);
    const prova = ui.selettore(A.PROVE, s.prova, async (v) => { await A.imposta({ prova: v }); aggiorna(); }, "Prova un'atmosfera");
    return ui.gruppo("Atmosfera", { nota: "Il meteo arriva da Open-Meteo (gratuito). Sole, Luna, fasi ed eclissi sono calcolati da Jack con le formule astronomiche. Senza la tua posizione usa il tuo fuso orario (in Italia, Roma)." },
      h("div", { class: "imp-riga imp-riga-colonna" }, h("div", { class: "imp-riga-testo" }, h("span", { class: "imp-riga-titolo" }, "Adesso nel cielo"), adesso)),
      ui.interruttore("Atmosfera viva", "Il cielo vero dietro la chat: Sole e Luna dove sono davvero, fasi ed eclissi, pioggia, neve che si posa sui messaggi (e lo spazzaneve), fiori, sabbia, foglie, feste.",
        s.viva, async (v) => { await A.imposta({ viva: v }); aggiorna(); }),
      ui.interruttore("Meteo di dove sei", "Usa la tua posizione: se piove o nevica da te, lo vedi anche qui; Sole e Luna sono esattamente dove li vedresti tu.",
        s.posizione, async (v) => {
          const ok = await A.imposta({ posizione: v });
          if (!ok) avviso("Non ho il permesso di sapere dove sei: consentilo nel browser e riprova.");
          aggiorna();
          return ok;
        }),
      ui.interruttore("Un po' di neve tutto l'inverno", "Qualche fiocco d'inverno anche quando non nevica davvero. Spegnilo per vedere solo il meteo vero.",
        s.neveInverno, async (v) => { await A.imposta({ neveInverno: v }); aggiorna(); }),
      h("div", { class: "imp-riga imp-riga-colonna" }, ui.testo("Prova un'atmosfera", "Per vedere com'è un'altra ora, stagione o festa. «Automatica» torna al cielo vero."), prova));
  }

  // ---------------------------------------------------------------- Icona dell'app
  let promessaIcone = null;
  function caricaIcone() {
    if (window.ICONE_APP) return Promise.resolve(window.ICONE_APP);
    if (!promessaIcone) {
      promessaIcone = new Promise((ok) => {
        const s = document.createElement("script");
        s.src = "/static/icone-app.js";
        s.onload = () => ok(window.ICONE_APP || null);
        s.onerror = () => { promessaIcone = null; ok(null); };
        document.head.append(s);
      });
    }
    return promessaIcone;
  }

  // Riga con l'icona attuale: toccandola si apre la raccolta, si sceglie e si preme Applica.
  function rigaIconaApp(viva) {
    const anteprima = h("span", { class: "imp-icona-mini" });
    const nome = h("span", { class: "imp-riga-descr" }, "Atomo");
    let attuale = "atomo";
    const mostra = async (id) => {
      attuale = id;
      const icone = await caricaIcone();
      const ic = icone && (icone.find((i) => i.id === id) || icone[0]);
      if (ic) { anteprima.innerHTML = ic.svg; nome.textContent = ic.nome; }
    };
    const riga = h("button", { type: "button", class: "imp-riga imp-riga-tocca imp-riga-icona", onclick: () => apriRaccolta() },
      anteprima,
      h("div", { class: "imp-riga-testo" }, h("span", { class: "imp-riga-titolo" }, "Cambia icona"), nome),
      h("span", { class: "imp-freccia", html: IC.freccia }));
    preferenze.carica().then((p) => { if (viva()) mostra((p && p.icona_app) || "atomo"); });

    async function apriRaccolta() {
      const icone = await caricaIcone();
      if (!icone) { avviso("Non riesco a caricare le icone: riprova."); return; }
      let scelta = attuale;
      const applica = h("button", { type: "button", class: "imp-btn imp-btn-primario", disabled: true }, "Applica");
      const bottoni = icone.map((ic) => h("button", {
        type: "button", class: "imp-icona-app", dataset: { icona: ic.id }, "aria-label": ic.nome, title: ic.nome,
        onclick: () => { scelta = ic.id; segna(); },
      }, h("span", { class: "icona-app", html: ic.svg }), h("span", { class: "imp-icona-app-nome" }, ic.nome), h("span", { class: "imp-tema-spunta", html: IC.spunta })));
      const segna = () => {
        for (const b of bottoni) b.classList.toggle("selezionato", b.dataset.icona === scelta);
        applica.disabled = scelta === attuale;
      };
      const chiudi = () => foglio.remove();
      const foglio = h("div", { class: "imp-foglio", role: "dialog", "aria-label": "Scegli l'icona dell'app" },
        h("div", { class: "imp-foglio-pannello" },
          h("div", { class: "imp-foglio-testa" },
            h("strong", null, "Icona dell'app"),
            h("button", { type: "button", class: "imp-foglio-x", "aria-label": "Chiudi", html: IC.chiudi, onclick: chiudi })),
          h("p", { class: "imp-nota" }, "Scegli, premi Applica ed esci dall'app: la nuova icona compare sulla schermata Home."),
          h("div", { class: "imp-icone-app" }, bottoni),
          h("div", { class: "imp-foglio-piede" }, applica)));
      foglio.addEventListener("click", (e) => { if (e.target === foglio) chiudi(); });
      applica.addEventListener("click", async () => {
        applica.disabled = true;
        const prima = attuale;
        window.applicaIconaApp?.(scelta);
        if (await preferenze.salva({ icona_app: scelta })) {
          mostra(scelta);
          chiudi();
          avviso("Icona applicata: esci dall'app per vederla sulla schermata Home.");
        } else {
          window.applicaIconaApp?.(prima);
          applica.disabled = false;
        }
      });
      segna();
      document.body.append(foglio);
    }

    return ui.gruppo("Icona dell'app", riga);
  }

  // ---------------------------------------------------------------- Personalizzazione
  let voci = [];
  const pref = (chiave) => (v) => preferenze.salva({ [chiave]: v });

  function sezionePersonalizza(el, viva) {
    conDati(el, viva, async () => {
      const [d, v] = await Promise.all([preferenze.carica(), leggiSubito("/api/voce/voci")]);
      voci = v.ok ? v.dati.voci : [];
      return d;
    }, (d) => {
      el.append(
        ui.gruppo("Istruzioni personali", { nota: "Valgono in tutte le chat, su tutti i tuoi dispositivi." },
          h("div", { class: "imp-riga imp-riga-colonna" },
            ui.testo("Come vuoi che Jack ti risponda", "Tono, lingua, cose da evitare."),
            ui.campo({ righe: 4, max: 1500, valore: d.istruzioni_personali, segnaposto: "Es. Dammi del tu, spiegami con esempi pratici e niente elenchi lunghi.", salva: pref("istruzioni_personali") }))),
        ui.gruppo("Stile delle risposte",
          h("div", { class: "imp-riga imp-riga-colonna" },
            ui.segmenti([["breve", "Brevi"], ["equilibrato", "Equilibrate"], ["dettagliato", "Dettagliate"]], d.stile_risposte, pref("stile_risposte"), "Stile delle risposte"))),
        ui.gruppo("Cosa può fare Jack", { nota: "Una funzione spenta non viene usata nemmeno se gliela chiedi." },
          ui.interruttore("Immagini e video", "Crea immagini e brevi video quando glielo chiedi.", d.immagini_video, pref("immagini_video")),
          ui.interruttore("Memoria", "Ricorda cose su di te da una chat all'altra. Le vedi e le cancelli in «I miei dati».", d.memoria, pref("memoria")),
          ui.interruttore("Cerca nelle chat passate", "Può rileggere le tue conversazioni precedenti (mai quelle protette dal PIN).", d.cerca_chat, pref("cerca_chat"))),
        ui.gruppo("Voce di Jack", { nota: "Tocca ▶ per sentirla. Per parlare con Jack usa il pulsante con le onde accanto al microfono." },
          elencoVoci(d)),
        ui.gruppo("A voce senza toccare", { nota: "Valgono solo su questo dispositivo." },
          ui.interruttore("Interrompimi parlando", "Se parli mentre Jack legge, si zittisce e ti ascolta. Con casse alte può scattare da solo.",
            localStorage.getItem("jack_voce_interrompi") === "1", (v) => localStorage.setItem("jack_voce_interrompi", v ? "1" : "0")),
          ui.interruttore("«Ehi Jack»", "Sul computer: con Jack aperto, dillo e parte la voce. Il microfono resta in ascolto (tramite il browser).",
            localStorage.getItem("jack_voce_chiama") === "1", (v) => {
              localStorage.setItem("jack_voce_chiama", v ? "1" : "0");
              window.dispatchEvent(new Event("jack-voce-opzioni"));
            })),
        ui.gruppo("Velocità della voce",
          h("div", { class: "imp-riga imp-riga-colonna" },
            ui.segmenti([["lenta", "Piano"], ["normale", "Normale"], ["veloce", "Veloce"]], d.velocita_voce || "normale", pref("velocita_voce"), "Velocità della voce")))
      );
    });
  }

  // Un solo lettore: toccando un'altra voce la prova precedente si ferma.
  let lettoreProva = null;
  async function prova(voce) {
    lettoreProva = lettoreProva || new Audio();
    lettoreProva.pause();
    // File gia' pronti: la voce si sente subito.
    lettoreProva.src = `/static/voci/${voce}.mp3?v=2`;
    try { await lettoreProva.play(); } catch { /* toccata un'altra voce nel frattempo */ }
  }

  function elencoVoci(d) {
    const righe = voci.map((v) => {
      const ascolta = h("button", { type: "button", class: "imp-voce-prova", "aria-label": "Ascolta " + v.nome }, "▶");
      const scegli = h("button", { type: "button", class: "imp-voce-scegli", role: "radio" },
        h("span", { class: "imp-riga-titolo" }, v.nome), h("span", { class: "imp-riga-descr" }, v.descr));
      const riga = h("div", { class: "imp-riga imp-voce-riga", dataset: { voce: v.id } }, ascolta, scegli, h("span", { class: "imp-voce-spunta", html: IC.spunta }));
      ascolta.addEventListener("click", () => prova(v.id));
      scegli.addEventListener("click", async () => {
        segna(v.id);
        prova(v.id);
        if ((await preferenze.salva({ voce: v.id })) === false) segna(d.voce);
        else d.voce = v.id;
      });
      return riga;
    });
    const segna = (id) => {
      for (const r of righe) {
        const si = r.dataset.voce === id;
        r.classList.toggle("selezionata", si);
        r.querySelector(".imp-voce-scegli").setAttribute("aria-checked", si ? "true" : "false");
      }
    };
    segna(d.voce);
    return h("div", { role: "radiogroup", "aria-label": "Voce di Jack" }, righe);
  }

  // ---------------------------------------------------------------- Internet
  function sezioneInternet(el, viva) {
    conDati(el, viva, () => preferenze.carica(), (d) => {
      const elenco = h("div");
      const disegnaSiti = () => elenco.replaceChildren(ui.pillole(preferenze.dati.siti_consentiti || [],
        async (sito) => { if (await preferenze.salva({ siti_consentiti: preferenze.dati.siti_consentiti.filter((s) => s !== sito) })) disegnaSiti(); },
        "Nessun limite: Jack può leggere qualsiasi sito."));
      disegnaSiti();
      el.append(
        ui.gruppo("Web",
          ui.interruttore("Cerca su Internet", "Fa ricerche sul web per darti informazioni aggiornate.", d.ricerca_web, pref("ricerca_web")),
          ui.interruttore("Leggi i link", "Apre e legge le pagine e i PDF di cui gli dai l'indirizzo.", d.leggi_link, pref("leggi_link"))),
        ui.gruppo("Siti consentiti", { nota: "Con l'elenco vuoto Jack legge qualsiasi sito; se aggiungi dei siti, legge solo quelli (e i loro sottodomini)." },
          h("div", { class: "imp-riga imp-riga-colonna" },
            ui.aggiungi({
              segnaposto: "es. wikipedia.org",
              aggiungi: async (sito) => {
                const r = await chiama("/api/preferenze", { method: "PATCH", json: { siti_consentiti: [...(preferenze.dati.siti_consentiti || []), sito] } });
                if (!r.ok) return r.errore;
                preferenze.dati = r.dati.preferenze;
                segnalaSalvato();
                disegnaSiti();
                return null;
              },
            }),
            elenco))
      );
    });
  }

  // ---------------------------------------------------------------- Notifiche
  const LINK_APK = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-android/app-debug.apk";

  function sezioneNotifiche(el, viva) {
    const A = window.JackAvvisi;
    const gruppo = h("div");
    el.append(gruppo);
    const disegna = async () => {
      const stato = await A.stato();
      if (!viva()) return;
      gruppo.replaceChildren();
      if (stato === "vecchia") {
        gruppo.append(ui.gruppo("Avvisi", ui.riga("Aggiorna l'app per avere le notifiche",
          "Disinstalla Jack dal telefono, poi scarica e installa la versione nuova.",
          h("a", { class: "imp-btn imp-btn-primario", href: LINK_APK }, "Scarica"))));
        return;
      }
      if (stato === "no") {
        gruppo.append(ui.gruppo("Avvisi", ui.riga("Questo browser non supporta le notifiche", "Usa Chrome, Edge o l'app di Jack sul telefono.")));
        return;
      }
      if (stato === "bloccate") {
        gruppo.append(ui.gruppo("Avvisi", ui.riga("Le notifiche sono bloccate", A.nellApp()
          ? "Sul telefono apri Impostazioni › App › Jack › Notifiche e accendile, poi torna qui."
          : "Clicca il lucchetto accanto all'indirizzo in alto, metti Notifiche su Consenti e ricarica la pagina.",
          ui.bottone("Ho fatto", disegna))));
        return;
      }
      // Chiede il permesso la prima volta che si accende un avviso.
      const permesso = async () => {
        const ok = await A.chiedi();
        if (!ok) { avviso("Permesso negato."); setTimeout(disegna, 0); }
        return ok;
      };
      const risposte = ui.interruttore("Quando Jack risponde", "Ti avvisa se intanto sei in un'altra app o scheda.",
        stato === "si" && localStorage.getItem(A.CH_RISPOSTE) === "1", async (v) => {
          if (v && !(await permesso())) return false;
          localStorage.setItem(A.CH_RISPOSTE, v ? "1" : "0");
          segnalaSalvato();
          return true;
        });
      const promemoria = h("div");
      gruppo.append(ui.gruppo("Avvisi", risposte, promemoria));
      gruppo.append(h("div", { class: "imp-fondo" }, ui.bottone("Mandami una notifica di prova", async () => {
        if (!(await permesso())) return;
        if (!(await A.mostra("Jack", "Le notifiche funzionano."))) avviso("La notifica non è partita.");
        disegna();
      })));
      const spiega = "Quando chiedi a Jack di ricordarti qualcosa, ti arriva una notifica anche a Jack chiuso.";

      if (A.nellApp()) {
        promemoria.append(ui.interruttore("Promemoria", spiega, stato === "si" && localStorage.getItem(A.CH_PROMEMORIA) === "1", async (v) => {
          if (v && !(await permesso())) return false;
          localStorage.setItem(A.CH_PROMEMORIA, v ? "1" : "0");
          await A.programma();
          segnalaSalvato();
          return true;
        }));
        return;
      }
      if (!("serviceWorker" in navigator && "PushManager" in window)) {
        promemoria.append(ui.riga("Promemoria", "Questo browser non supporta le notifiche dei promemoria."));
        return;
      }
      const r = await leggi("/api/push/stato");
      if (!viva()) return;
      if (!r.ok || !r.dati.disponibile) {
        promemoria.append(ui.riga("Promemoria", "Non ancora disponibili su questo server."));
        return;
      }
      let iscritto = false;
      try {
        const reg = await navigator.serviceWorker.ready;
        iscritto = !!(await reg.pushManager.getSubscription()) && stato === "si";
      } catch { /* resta spento */ }
      if (!viva()) return;
      promemoria.append(ui.interruttore("Promemoria", spiega, iscritto, (v) => (v ? attivaPush(r.dati.chiave_pubblica) : disattivaPush())));
    };
    disegna();
  }

  function base64UrlABuffer(base64Url) {
    const base64 = (base64Url + "=".repeat((4 - (base64Url.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
    return Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  }
  async function attivaPush(chiave) {
    try {
      if ((await Notification.requestPermission()) !== "granted") {
        avviso("Permesso negato: puoi cambiarlo dalle impostazioni del browser.");
        return false;
      }
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: base64UrlABuffer(chiave) });
      // Se il server non la registra, si annulla anche nel browser: niente iscrizioni "fantasma".
      const r = await chiama("/api/push/sottoscrivi", { json: sub.toJSON() });
      if (!r.ok) {
        try { await sub.unsubscribe(); } catch { /* gia' annullata */ }
        avviso(r.errore);
        return false;
      }
      segnalaSalvato();
      return true;
    } catch (e) {
      avviso("Non riesco ad attivare i promemoria: " + (e?.message || e));
      return false;
    }
  }
  async function disattivaPush() {
    try {
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.getSubscription();
      if (sub) {
        // Prima il server, poi il browser: cosi' il server non continua a mandare a un indirizzo morto.
        await chiama("/api/push/annulla", { json: { endpoint: sub.endpoint } });
        await sub.unsubscribe();
      }
    } catch { /* se fallisce, la prossima notifica fallira' e il server la togliera' da solo */ }
    segnalaSalvato();
    return true;
  }

  window.notificaRisposta = function (testo) {
    window.JackAvvisi.programma(); // nella risposta puo' essere nato un promemoria
    if (localStorage.getItem(window.JackAvvisi.CH_RISPOSTE) !== "1" || !document.hidden) return;
    window.JackAvvisi.mostra("Jack ha risposto", window.markdownInTesto(testo || "").replace(/\s+/g, " ").trim().slice(0, 120));
  };

  // ---------------------------------------------------------------- Privacy e dati
  function sezionePrivacy(el, viva) {
    const memoria = h("div", { class: "imp-memoria" });
    const btnCancellaMemoria = ui.bottone("Cancella tutta la memoria", async () => {
      const ok = await modalePassword({
        titolo: "Cancellare tutta la memoria?",
        testo: "Jack dimenticherà tutto quello che sa di te. Per sicurezza inserisci la password.",
        azione: async (password) => { const r = await chiama("/api/memoria/cancella-tutto", { json: { password } }); return r.ok ? null : r.errore; },
      });
      if (ok) { avviso("Memoria cancellata."); ultime.delete("/api/memoria"); caricaMemoria(); }
    }, "pericolo");

    // Si mostra subito l'ultima copia (se c'e') e si ridisegna solo se il server ha di nuovo.
    async function caricaMemoria() {
      const r0 = ultime.get("/api/memoria");
      if (r0) disegnaMemoria(r0);
      else memoria.replaceChildren(ui.caricamento());
      const r = await leggi("/api/memoria");
      if (!viva()) return;
      if (r0 && r.ok && JSON.stringify(r.dati) === JSON.stringify(r0.dati)) return;
      disegnaMemoria(r);
    }
    function disegnaMemoria(r) {
      if (!r.ok) { memoria.replaceChildren(ui.errore(r.errore, caricaMemoria)); return; }
      const fatti = r.dati.fatti || [];
      btnCancellaMemoria.hidden = !fatti.length;
      memoria.replaceChildren(fatti.length
        ? h("ul", { class: "imp-elenco-memoria" }, fatti.map((f) => h("li", {},
          h("span", {}, f.testo),
          h("button", {
            type: "button", class: "imp-pillola-x", "aria-label": "Dimentica: " + f.testo, title: "Dimentica", html: IC.chiudi,
            onclick: async (e) => {
              const li = e.currentTarget.closest("li");
              li.classList.add("in-uscita");
              const rr = await chiama(`/api/memoria/${encodeURIComponent(f.id)}`, { method: "DELETE" });
              if (!rr.ok) { li.classList.remove("in-uscita"); avviso(rr.errore); return; }
              li.remove();
              ultime.delete("/api/memoria");
              if (!memoria.querySelector("li")) caricaMemoria();
            },
          }))))
        : h("p", { class: "imp-vuoto" }, "Jack non ricorda ancora nulla di te."));
    }

    el.append(
      ui.gruppo("Cosa ricorda Jack di te", h("div", { class: "imp-riga imp-riga-colonna" }, memoria, h("div", { class: "imp-azioni" }, btnCancellaMemoria))),
      ui.gruppo("I tuoi dati",
        ui.riga("Scarica i miei dati", "Un file con account, preferenze, memoria, progetti e chat (quelle col PIN solo se l'hai inserito).",
          h("a", { href: "/api/esporta", class: "imp-btn imp-btn-secondario", download: "" }, "Scarica")),
        ui.riga("Cancella tutte le chat", "Elimina tutte le conversazioni; i progetti restano. Non si può annullare.",
          ui.bottone("Cancella", async () => {
            let esito = null;
            const ok = await modalePassword({
              titolo: "Cancellare tutte le chat?",
              testo: "Verranno eliminate tutte le tue conversazioni (i progetti restano). Non si può annullare. Inserisci la password.",
              azione: async (password) => {
                const r = await chiama("/api/cancella-chat", { json: { password } });
                if (!r.ok) return r.errore;
                esito = r.dati;
                return null;
              },
            });
            if (!ok || !esito) return;
            conversazioneAttivaId = null;
            await caricaElencoConversazioni();
            await apriLaPrimaDisponibile();
            avviso(`Chat eliminate: ${esito.eliminate}.` + (esito.saltate ? ` ${esito.saltate} protette dal PIN non sono state toccate.` : ""));
          }, "pericolo")))
    );
    caricaMemoria();
  }

  // Chiede la password per le azioni delicate (usa la finestra overlay-password di chat.html).
  function modalePassword({ titolo, testo, azione }) {
    return new Promise((risolvi) => {
      const ov = $("overlay-password");
      const campo = $("password-campo");
      const errEl = $("password-errore");
      const ok = $("btn-password-ok");
      const annulla = $("btn-password-annulla");
      $("password-titolo").textContent = titolo;
      $("password-testo").textContent = testo;
      campo.value = "";
      errEl.hidden = true;
      ov.hidden = false;
      campo.focus();
      const chiudiPw = (esito) => {
        ov.hidden = true;
        ok.onclick = annulla.onclick = campo.onkeydown = null;
        risolvi(esito);
      };
      ok.onclick = async () => {
        if (!campo.value || ok.disabled) return;
        ok.disabled = true;
        const err = await azione(campo.value);
        ok.disabled = false;
        if (err) { errEl.textContent = err; errEl.hidden = false; campo.value = ""; campo.focus(); }
        else chiudiPw(true);
      };
      annulla.onclick = () => chiudiPw(false);
      campo.onkeydown = (e) => {
        if (e.key === "Enter") ok.click();
        if (e.key === "Escape") { e.stopPropagation(); chiudiPw(false); }
      };
    });
  }

  // ---------------------------------------------------------------- Benessere
  const CH_PAUSA = "jack_pausa";
  let secondiAttivi = 0;

  const durata = (secondi) => {
    const minuti = Math.round((secondi || 0) / 60);
    return minuti < 1 ? "0 min" : minuti < 60 ? `${minuti} min` : `${Math.floor(minuti / 60)} h ${minuti % 60} min`;
  };

  function graficoUtilizzo(uso, messaggiOggi) {
    const massimo = Math.max(60, ...uso.giorni.map((g) => g.secondi));
    const cifra = (nome, secondi) => h("div", { class: "imp-cifra" }, h("strong", {}, durata(secondi)), h("span", {}, nome));
    return h("div", { class: "imp-riga imp-riga-colonna" },
      h("div", { class: "imp-cifre" }, cifra("Oggi", uso.oggi), cifra("Ultimi 7 giorni", uso.settimana), cifra("Ultimi 30 giorni", uso.mese)),
      h("div", { class: "imp-grafico" }, uso.giorni.map((g) => h("div", { class: "imp-barra", title: durata(g.secondi) },
        h("span", { class: "imp-barra-piena", style: `height:${Math.round((g.secondi / massimo) * 100)}%` }),
        h("span", { class: "imp-barra-giorno" }, new Date(g.data + "T12:00").toLocaleDateString("it-IT", { weekday: "short" }))))),
      h("span", { class: "imp-riga-descr" }, `Oggi hai scritto ${messaggiOggi} messaggi.`));
  }

  function sezioneBenessere(el, viva) {
    const uso = h("div", {}, ui.caricamento());
    el.append(
      ui.gruppo("Ore di utilizzo", { nota: "Conta il tempo in cui stai usando Jack, su tutti i tuoi dispositivi, a partire da oggi." }, uso),
      ui.gruppo("Pause",
        ui.riga("Ricordami di fare una pausa", "Un piccolo avviso per staccare gli occhi dallo schermo.", ui.selettore(
          [["0", "Mai"], ["30", "Ogni 30 minuti"], ["45", "Ogni 45 minuti"], ["60", "Ogni ora"], ["90", "Ogni 90 minuti"]],
          localStorage.getItem(CH_PAUSA) || "0",
          (v) => { localStorage.setItem(CH_PAUSA, v); secondiAttivi = 0; segnalaSalvato(); },
          "Promemoria pausa")))
    );
    leggi("/api/mio-utilizzo").then((r) => {
      if (!viva()) return;
      uso.replaceChildren(r.ok ? graficoUtilizzo(r.dati.uso, r.dati.messaggi_oggi)
        : ui.riga("Non disponibile al momento", null));
    });
  }

  // Battito: conta il tempo solo se Jack e' in primo piano e lo stai davvero usando.
  let ultimaMossa = Date.now();
  for (const evento of ["pointerdown", "pointermove", "keydown", "scroll", "touchstart"]) {
    window.addEventListener(evento, () => (ultimaMossa = Date.now()), { passive: true, capture: true });
  }
  async function presenza(secondi) {
    try {
      const r = await fetch("/api/presenza", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ secondi }) });
      if (r.status === 401) location.href = "/"; // dispositivo scollegato da un altro
    } catch { /* senza rete: si riprova al prossimo giro */ }
  }
  presenza(0);
  setInterval(() => { if (!document.hidden && Date.now() - ultimaMossa < 5 * 60000) presenza(60); }, 60000);

  function gruppoCollegati(viva) {
    const corpo = h("div", {}, ui.caricamento());
    const quando = (iso) => new Date(iso).toLocaleString("it-IT", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
    const disegna = async () => {
      const r = await leggi("/api/dispositivi");
      if (!viva()) return;
      if (!r.ok) return corpo.replaceChildren(ui.riga("Elenco non disponibile al momento", null));
      corpo.replaceChildren(...r.dati.dispositivi.map((d) => ui.riga(d.nome,
        d.questo ? "Questo dispositivo" : "Ultimo uso: " + quando(d.ultimo),
        d.questo ? null : ui.bottone("Scollega", async () => {
          const x = await chiama("/api/dispositivi/" + encodeURIComponent(d.id), { method: "DELETE" });
          if (!x.ok) return avviso(x.errore);
          disegna();
        }))));
    };
    disegna();
    return ui.gruppo("Dove sei collegato",
      { nota: "Se non riconosci un dispositivo, scollegalo e cambia la password in Profilo." }, corpo);
  }

  window.contaPausaSecondi = function (secondi) {
    const minuti = parseInt(localStorage.getItem(CH_PAUSA) || "0", 10);
    if (!minuti) return;
    secondiAttivi += secondi;
    if (secondiAttivi >= minuti * 60) {
      secondiAttivi = 0;
      avviso("Stai usando Jack da un po': fai una pausa, stiracchiati e bevi un bicchiere d'acqua. 🙂", 14000);
    }
  };
  setInterval(() => { if (!document.hidden) window.contaPausaSecondi(30); }, 30000);

  // ---------------------------------------------------------------- Dispositivi
  let promptInstalla = null;
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); promptInstalla = e; });
  window.addEventListener("appinstalled", () => (promptInstalla = null));

  const NOTE_CONFERMA = {
    rischiose: "Fa tutto da solo. Chiede solo prima di cancellare, spedire, spegnere o toccare il sistema.",
    sempre: "Chiede conferma prima di ogni azione (tranne leggere e cercare file).",
    mai: "Non chiede quasi mai, nemmeno per cancellare. Resta la richiesta per spegnere, riavviare e amministratore.",
  };

  function sezioneDispositivi(el, viva) {
    const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const suQuestoPc = ["127.0.0.1", "localhost"].includes(location.hostname);
    const descrApp = suQuestoPc
      ? "Su questo computer Jack si apre dall'icona «Jack» sul desktop, in una finestra tutta sua."
      : standalone ? "Stai già usando Jack come app."
        : promptInstalla ? "Avrai l'icona e una finestra tutta sua."
          : /iPhone|iPad/.test(navigator.userAgent) ? "Tocca il tasto Condividi di Safari, poi «Aggiungi alla schermata Home»."
          : /Macintosh/.test(navigator.userAgent) ? "In Safari: menu File → «Aggiungi al Dock»."
            : "Dal menu del browser scegli «Installa app» o «Aggiungi alla schermata Home».";
    const btnInstalla = promptInstalla && !standalone && !suQuestoPc
      ? ui.bottone("Installa", async (b) => {
        promptInstalla.prompt();
        await promptInstalla.userChoice;
        promptInstalla = null;
        b.remove();
      }, "primario")
      : null;

    el.append(gruppoCollegati(viva), ui.gruppo("App",
      ui.riga("Installa Jack come app", descrApp, btnInstalla),
      ui.riga("Dove sono salvati i tuoi dati", memoriaPersistente
        ? "In modo permanente: chat, account e memoria restano anche dopo un riavvio."
        : "Attenzione: nessun salvataggio permanente attivo, chat e account si perdono al riavvio.")));

    const resto = h("div");
    el.append(resto);
    conDati(resto, viva, async () => {
      const [tel, schermo, pc] = await Promise.all([leggiSubito("/api/telefono/stato"), leggiSubito("/api/schermo/stato"), leggiSubito("/api/pc/stato")]);
      if (pc.ok && (pc.dati.disponibile || pc.dati.remoto?.collegato)) await preferenze.carica();
      return { tel: tel.ok ? tel.dati : null, schermo: schermo.ok ? schermo.dati : null, pc: pc.ok ? pc.dati : null };
    }, (stato) => {
      const remoto = stato.pc && !stato.pc.disponibile && stato.pc.remoto;
      if (remoto) { // account sviluppatore, su Jack online
        resto.append(gruppoComputer(remoto.computer || []));
        if (remoto.collegato && preferenze.dati) resto.append(gruppoPcRemoto(remoto));
        return;
      }
      const qualcuno = [stato.tel, stato.schermo, stato.pc].some((s) => s && s.disponibile);
      if (!qualcuno) {
        resto.append(ui.gruppo("Computer", ui.riga("Lavorare sul tuo PC da qui",
          "Apri Jack Code (nella barra laterale) → pannello PC: da lì colleghi il computer e Jack può lavorarci sopra anche da questo dispositivo.",
          h("a", { class: "imp-link", href: "/code" }, "Apri Jack Code"))));
        return;
      }
      if (stato.tel && stato.tel.disponibile) resto.append(gruppoTelefono(stato.tel, viva));
      if (stato.schermo && stato.schermo.disponibile) resto.append(gruppoSchermo(stato.schermo, viva));
      if (stato.pc && stato.pc.disponibile && preferenze.dati) resto.append(gruppoPc(stato.pc, viva));
    });
  }

  function gruppoTelefono(stato, viva) {
    const dettagli = h("div", { class: "imp-dettagli" });
    const disegna = (s) => {
      dettagli.replaceChildren();
      if (s.richiesto && !s.attivo) {
        dettagli.append(h("p", { class: "imp-nota" }, "Attivato. Chiudi e riapri Jack: qui compariranno indirizzo e codice QR. La prima volta Windows chiede se consentire Jack sulla rete: scegli «Reti private»."));
      } else if (s.richiesto && s.attivo) {
        dettagli.append(h("p", { class: "imp-nota" }, s.url
          ? `Sul telefono (stessa Wi-Fi) apri ${s.url} oppure inquadra il codice. Dal telefono Jack non può toccare questo computer.`
          : "Attivo, ma non trovo l'indirizzo del computer sulla rete: controlla il Wi-Fi."));
        if (s.qr) dettagli.append(h("div", { class: "imp-qr", html: s.qr }));
      } else if (!s.richiesto && s.attivo) {
        dettagli.append(h("p", { class: "imp-nota" }, "Spento: dal prossimo riavvio Jack non sarà più visibile in rete."));
      }
    };
    disegna(stato);
    return ui.gruppo("Jack sul telefono",
      ui.interruttore("Usa Jack dal telefono", "Dal telefono collegato alla stessa Wi-Fi di casa, con lo stesso nome utente e password.", stato.richiesto, async (v) => {
        const r = await chiama("/api/telefono/imposta", { json: { attivo: v } });
        if (!r.ok) { avviso(r.errore); return false; }
        segnalaSalvato();
        const nuovo = await leggi("/api/telefono/stato");
        if (nuovo.ok && viva()) disegna(nuovo.dati);
        return true;
      }),
      h("div", { class: "imp-riga imp-riga-colonna imp-solo-se-pieno" }, dettagli));
  }

  function gruppoSchermo(stato, viva) {
    const dettagli = h("div", { class: "imp-dettagli" });
    const disegna = (s) => {
      dettagli.replaceChildren();
      if (s.attivo && !s.telefono_attivo) {
        dettagli.append(h("p", { class: "imp-nota" }, "Accendi anche «Usa Jack dal telefono» (e riapri Jack) per collegarti."));
      } else if (s.attivo && s.qr) {
        dettagli.append(h("p", { class: "imp-nota" }, "Sul telefono (stessa Wi-Fi) accedi a Jack e apri /schermo-remoto, oppure inquadra il codice:"), h("div", { class: "imp-qr", html: s.qr }));
      }
    };
    disegna(stato);
    return ui.gruppo("Schermo remoto",
      ui.interruttore("Vedi e controlla questo PC dal telefono", "Schermo in diretta: tocchi per cliccare, scorrere e scrivere. Chi si collega può fare tutto ciò che vede: attivalo solo se ti serve.", stato.attivo, async (v) => {
        const r = await chiama("/api/schermo/imposta", { json: { attivo: v } });
        if (!r.ok) { avviso(r.errore); return false; }
        segnalaSalvato();
        const nuovo = await leggi("/api/schermo/stato");
        if (nuovo.ok && viva()) disegna(nuovo.dati);
        return true;
      }),
      h("div", { class: "imp-riga imp-riga-colonna imp-solo-se-pieno" }, dettagli));
  }

  // Da telefono (o da un altro computer): il PC collegato al tuo account.
  // I computer dell'account, ognuno con un nome da usare parlando con Jack.
  function gruppoComputer(iniziali) {
    const corpo = h("div");
    const disegna = (elenco) => {
      corpo.replaceChildren(...elenco.map((c) => {
        const indirizzo = "/api/pc/computer/" + encodeURIComponent(c.host);
        const campo = ui.campo({ valore: c.nome, max: 30, salva: async (nome) => {
          const r = await chiama(indirizzo, { method: "PATCH", json: { nome } });
          if (!r.ok) { avviso(r.errore); return false; }
          segnalaSalvato();
          return true;
        } });
        campo.input.setAttribute("aria-label", "Nome del computer " + c.host);
        return h("div", { class: "imp-riga imp-computer" },
          h("span", { class: "imp-pallino" + (c.acceso ? " acceso" : "") }),
          h("div", { class: "imp-riga-testo" }, campo,
            h("span", { class: "imp-riga-descr" }, `${c.host} · ${c.acceso ? "acceso" : "spento"}`)),
          c.acceso ? null : ui.bottone("Togli", async () => {
            const r = await chiama(indirizzo, { method: "DELETE" });
            if (r.ok) disegna(r.dati.computer);
          }, "testo"));
      }));
      // L'iPad si presenta come un Mac: lo distingue il tocco.
      const mac = /Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints < 2;
      if (/Windows/.test(navigator.userAgent)) {
        corpo.append(ui.riga("Collega questo computer",
          "Scarica il file e aprilo: fa tutto da solo, una volta sola. Non darlo a nessuno.",
          h("a", { class: "imp-btn imp-btn-primario", href: "/api/pc/installa?sistema=windows" }, "Scarica")));
      } else if (mac) {
        corpo.append(ui.riga("Collega questo Mac",
          "Scarica, apri lo zip, poi clic destro su «Collega-questo-Mac» → Apri. Se il Mac lo blocca: Impostazioni di Sistema → Privacy e sicurezza → Apri comunque. Non darlo a nessuno.",
          h("a", { class: "imp-btn imp-btn-primario", href: "/api/pc/installa?sistema=mac" }, "Scarica")));
      } else if (!elenco.length) {
        corpo.append(ui.riga("Nessun computer collegato",
          "Il collegamento si fa dal computer: apri Jack su quel Mac o PC, poi Impostazioni → Dispositivi → Scarica."));
      }
    };
    disegna(iniziali);
    return ui.gruppo("I tuoi computer",
      { nota: "Il nome serve per dire a Jack dove agire: «alza il volume su PC2», «chiudi Chrome su tutti i PC»." }, corpo);
  }

  function gruppoPcRemoto(remoto) {
    const d = preferenze.dati;
    const nota = h("p", { class: "imp-nota" }, NOTE_CONFERMA[d.pc_conferma] || "");
    return ui.gruppo("Permessi sui tuoi computer",
      { nota: "Valgono per tutti i computer. Per scollegarne uno: Jack Code → pannello PC, oppure dall'app su quel computer." },
      h("div", { class: "imp-riga imp-riga-colonna" },
        ui.testo("Quando chiedere conferma"),
        ui.segmenti([["sempre", "Chiedi sempre"], ["rischiose", "Automatico"], ["mai", "Libero"]], d.pc_conferma, async (v) => {
          const ok = await preferenze.salva({ pc_conferma: v });
          if (ok) nota.textContent = NOTE_CONFERMA[v] || "";
          return ok;
        }, "Quando chiedere conferma"),
        nota),
      ui.interruttore("Tutto il computer",
        "Jack lavora in tutto il computer. Restano esclusi Windows, Programmi, AppData e la sua cartella. Password e chiavi le usa senza leggerle.",
        !(d.cartelle_pc || []).length || d.cartelle_pc[0] === "*", async (v) => {
          const c = v ? null : (await leggi("/api/pc/stato")).dati;
          return preferenze.salva({ cartelle_pc: v ? [] : (c && c.cartelle_solite) || [] });
        }));
  }

  function gruppoPc(statoIniziale, viva) {
    let stato = statoIniziale;
    const d = preferenze.dati;
    const opzioni = h("div", { hidden: !d.controllo_pc });
    const notaConferma = h("p", { class: "imp-nota" }, NOTE_CONFERMA[d.pc_conferma] || "");
    const cartelle = h("div");

    const salvaCartelle = async (elenco) => {
      const r = await chiama("/api/preferenze", { method: "PATCH", json: { cartelle_pc: elenco } });
      if (!r.ok) return r.errore;
      preferenze.dati = r.dati.preferenze;
      segnalaSalvato();
      const nuovo = await leggi("/api/pc/stato");
      if (nuovo.ok) stato = nuovo.dati;
      if (viva()) disegnaCartelle();
      return null;
    };
    const disegnaCartelle = () => cartelle.replaceChildren(
      h("p", { class: "imp-nota" }, stato.cartelle_predefinite
        ? "Per ora tutto il computer."
        : "Jack legge e modifica file solo qui dentro."),
      ui.pillole(stato.cartelle || [], async (c) => { const err = await salvaCartelle(stato.cartelle.filter((x) => x !== c)); if (err) avviso(err); }, "Nessuna cartella."));
    disegnaCartelle();

    const btnScegli = ui.bottone("Scegli…", async () => {
      const r = await chiama("/api/pc/scegli-cartella", { method: "POST" });
      if (!r.ok) { avviso(r.errore); return; }
      if (r.dati.percorso) { const err = await salvaCartelle([...(stato.cartelle || []), r.dati.percorso]); if (err) avviso(err); }
    });

    const sceltaCartelle = h("div", { class: "imp-riga imp-riga-colonna" },
      ui.testo("Cartelle in cui può lavorare"),
      ui.aggiungi({ segnaposto: "Percorso, es. C:\\Users\\…\\Documenti\\Scuola", aggiungi: (v) => salvaCartelle([...(stato.cartelle || []).filter(() => (preferenze.dati.cartelle_pc || [])[0] !== "*"), v]), extra: btnScegli }),
      cartelle);
    sceltaCartelle.hidden = !(d.cartelle_pc || []).length || d.cartelle_pc[0] === "*";

    opzioni.append(
      h("div", { class: "imp-riga imp-riga-colonna" },
        ui.testo("Quando chiedere conferma"),
        ui.segmenti([["sempre", "Chiedi sempre"], ["rischiose", "Automatico"], ["mai", "Libero"]], d.pc_conferma, async (v) => {
          const ok = await preferenze.salva({ pc_conferma: v });
          if (ok) notaConferma.textContent = NOTE_CONFERMA[v] || "";
          return ok;
        }, "Quando chiedere conferma"),
        notaConferma),
      ui.interruttore("Tutto il computer",
        "Jack lavora in tutto il computer. Restano esclusi Windows, Programmi, AppData e la sua cartella. Password e chiavi le usa senza leggerle.",
        !(d.cartelle_pc || []).length || d.cartelle_pc[0] === "*", async (v) => {
          const err = await salvaCartelle(v ? [] : stato.cartelle_solite || []);
          if (err) { avviso(err); return false; }
          sceltaCartelle.hidden = v;
          return true;
        }),
      sceltaCartelle,
      stato.proprietario && ui.interruttore("Può modificare anche il proprio codice",
        "Rischioso: Jack potrà cambiare i file di Jack stesso senza che qualcuno li controlli prima. Restano protetti .git, .env e le credenziali; ogni file modificato ha una copia di sicurezza.",
        d.jack_modifica_se_stesso, pref("jack_modifica_se_stesso")),
      h("div", { class: "imp-riga imp-riga-colonna" },
        ui.testo("Browser e account trovati", (stato.browser || []).length ? null : "Nessun browser noto: userò quello predefinito."),
        (stato.browser || []).map((b) => h("p", { class: "imp-nota" }, b.nome + (b.profili.length ? ": " + b.profili.map((p) => p.nome + (p.email ? ` (${p.email})` : "")).join(", ") : ""))))
    );

    return ui.gruppo("Controllo del computer", { nota: "I file modificati vengono prima copiati in dati_locali/backup_pc: puoi sempre tornare indietro." },
      ui.interruttore("Lascia che Jack usi questo computer", "Vedere lo schermo e usare mouse e tastiera, aprire siti e programmi, eseguire comandi nel terminale, leggere e modificare file e documenti Word/Excel/PDF. Mai chiavi o password. Per fermare mouse e tastiera all'istante: sposta il mouse nell'angolo in alto a sinistra.", d.controllo_pc, async (v) => {
        const ok = await preferenze.salva({ controllo_pc: v });
        if (ok) opzioni.hidden = !v;
        return ok;
      }),
      opzioni);
  }

  // ================================================================ FINESTRA

  const SEZIONI = [
    { id: "profilo", titolo: "Profilo", descr: "Nome, foto, password e PIN", disegna: sezioneProfilo },
    { id: "aspetto", titolo: "Aspetto", descr: "Tema, colori e testo", disegna: sezioneAspetto },
    { id: "personalizza", titolo: "Personalizzazione", descr: "Come ti risponde Jack e la sua voce", disegna: sezionePersonalizza },
    { id: "internet", titolo: "Internet", descr: "Ricerca web e siti", disegna: sezioneInternet },
    { id: "notifiche", titolo: "Notifiche", descr: "Risposte e promemoria", disegna: sezioneNotifiche },
    { id: "privacy", titolo: "I miei dati", descr: "Cosa ricorda Jack, scaricare, cancellare", disegna: sezionePrivacy },
    { id: "benessere", titolo: "Benessere", descr: "Ore di utilizzo e pause", disegna: sezioneBenessere },
    { id: "dispositivi", titolo: "Dispositivi", descr: "Dove sei collegato, app e PC", disegna: sezioneDispositivi },
  ];

  const radice = $("imp");
  const nav = $("imp-nav");
  const contenuto = $("imp-contenuto");
  const titoloPagina = $("imp-pagina-titolo");
  const mobile = window.matchMedia("(max-width: 760px)");
  let attuale = null;
  let giro = 0;
  let livelliStoria = 0;
  let chiusuraInCorso = false;

  const vociNav = SEZIONI.map((s) => h("button", {
    type: "button", class: "imp-voce", dataset: { sezione: s.id },
    onclick: () => mostra(s.id, true),
  },
    h("span", { class: "imp-voce-icona", html: IC[s.id] }),
    h("span", { class: "imp-voce-testo" }, h("span", { class: "imp-voce-titolo" }, s.titolo), h("span", { class: "imp-voce-descr" }, s.descr)),
    h("span", { class: "imp-voce-chevron", html: IC.freccia })));
  nav.append(...vociNav);

  function mostra(id, daUtente) {
    const sez = SEZIONI.find((s) => s.id === id) || SEZIONI[0];
    const stessa = attuale === sez.id && contenuto.childElementCount;
    attuale = sez.id;
    for (const v of vociNav) {
      const sel = v.dataset.sezione === sez.id;
      v.classList.toggle("attiva", sel);
      if (sel) v.setAttribute("aria-current", "page"); else v.removeAttribute("aria-current");
    }
    if (mobile.matches) {
      if (!radice.classList.contains("in-pagina") && daUtente) spingiStoria();
      radice.classList.add("in-pagina");
    }
    if (stessa) return;
    titoloPagina.textContent = sez.titolo;
    const mio = ++giro;
    const viva = () => mio === giro && !radice.hidden;
    sincronizzaAspetto = () => {};
    contenuto.replaceChildren();
    contenuto.scrollTop = 0;
    sez.disegna(contenuto, viva);
  }

  function tornaAllElenco() {
    radice.classList.remove("in-pagina");
  }

  function spingiStoria() {
    history.pushState({ jackImpostazioni: true }, "");
    livelliStoria++;
  }

  function apri(sezione) {
    if (!radice.hidden) { if (sezione) mostra(sezione, true); return; }
    aspetto = caricaAspetto();
    radice.hidden = false;
    document.body.classList.add("imp-aperte");
    radice.classList.remove("in-pagina");
    spingiStoria();
    if (mobile.matches && !sezione) {
      attuale = null;
      contenuto.replaceChildren();
      for (const v of vociNav) v.classList.remove("attiva");
      (vociNav[0]).focus({ preventScroll: true });
    } else {
      mostra(sezione || attuale || "profilo", false);
      if (mobile.matches) { radice.classList.add("in-pagina"); spingiStoria(); }
      (vociNav.find((v) => v.classList.contains("attiva")) || vociNav[0]).focus({ preventScroll: true });
    }
    preferenze.aggiorna(); // in sottofondo: le sezioni che ne hanno bisogno la trovano gia' pronta
    precarica();
  }

  function chiudiDavvero() {
    radice.hidden = true;
    document.body.classList.remove("imp-aperte");
    radice.classList.remove("in-pagina");
    giro++;
    livelliStoria = 0;
    chiusuraInCorso = false;
  }

  function chiudi() {
    if (radice.hidden) return;
    if (livelliStoria > 0) {
      chiusuraInCorso = true;
      history.go(-livelliStoria); // il popstate qui sotto chiude davvero
    } else {
      chiudiDavvero();
    }
  }

  window.addEventListener("popstate", () => {
    if (radice.hidden) return;
    if (chiusuraInCorso) { chiudiDavvero(); return; }
    livelliStoria = Math.max(0, livelliStoria - 1);
    if (mobile.matches && radice.classList.contains("in-pagina") && livelliStoria > 0) { tornaAllElenco(); return; }
    chiudiDavvero();
  });

  $("imp-indietro").addEventListener("click", () => {
    if (livelliStoria > 1) history.back(); else tornaAllElenco();
  });
  for (const b of radice.querySelectorAll("[data-imp-chiudi]")) b.addEventListener("click", chiudi);
  radice.addEventListener("mousedown", (e) => { if (e.target === radice) chiudi(); });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || radice.hidden) return;
    if (document.querySelector(".overlay-conferma:not([hidden])")) return;
    chiudi();
  });
  // Passando da telefono a computer (rotazione, finestra allargata) la pagina resta coerente.
  mobile.addEventListener("change", () => {
    if (radice.hidden) return;
    if (!mobile.matches && !attuale) mostra("profilo", false);
  });

  $("btn-impostazioni").addEventListener("click", () => apri());
  window.apriImpostazioni = apri;

  // Pre-carica le preferenze quando il browser e' libero: aprire le Impostazioni e' immediato.
  if (window.requestIdleCallback) window.requestIdleCallback(() => preferenze.carica(), { timeout: 5000 });
  else setTimeout(() => preferenze.carica(), 2500);
})();
