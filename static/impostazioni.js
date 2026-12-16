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
// impostaAvatarGlobale, caricaElencoConversazioni, apriLaPrimaDisponibile.

(function () {
  "use strict";

  // ---------------------------------------------------------------- icone
  const svg = (corpo) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${corpo}</svg>`;
  const IC = {
    account: svg('<circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-6 8-6s8 2 8 6"/>'),
    abbonamento: svg('<path d="M12 3l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.3 6.8 19.1l1-5.8L3.5 9.2l5.9-.8z"/>'),
    memoria: svg('<path d="M9 4a3 3 0 0 0-3 3v.3A3 3 0 0 0 4 10a3 3 0 0 0 1 2.2A3 3 0 0 0 6 17a3 3 0 0 0 3 3 3 3 0 0 0 3-3V7a3 3 0 0 0-3-3z"/><path d="M15 4a3 3 0 0 1 3 3v.3A3 3 0 0 1 20 10a3 3 0 0 1-1 2.2A3 3 0 0 1 18 17a3 3 0 0 1-3 3 3 3 0 0 1-3-3"/>'),
    funzioni: svg('<rect x="3.5" y="3.5" width="7" height="7" rx="2"/><rect x="13.5" y="3.5" width="7" height="7" rx="2"/><rect x="3.5" y="13.5" width="7" height="7" rx="2"/><path d="M17 13.5v7M13.5 17h7"/>'),
    assistenza: svg('<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7"/><circle cx="12" cy="17" r=".6"/>'),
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
    for (const u of ["/api/voce/voci", "/api/memoria"]) leggi(u);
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

  let account = {}; // da /api/whoami: email, password, Google, piano...
  async function caricaAccount() {
    const r = await leggi("/api/whoami");
    if (r.ok) { account = r.dati; Object.assign(statoAccount, r.dati); }
    return r.ok ? account : null;
  }

  // Finestrella sopra le impostazioni (conferme, form brevi). Ritorna la funzione per chiuderla.
  function foglio(titolo, ...contenuto) {
    const chiudi = () => el.remove();
    const el = h("div", { class: "imp-foglio", role: "dialog", "aria-label": titolo },
      h("div", { class: "imp-foglio-pannello" },
        h("div", { class: "imp-foglio-testa" },
          h("strong", null, titolo),
          h("button", { type: "button", class: "imp-foglio-x", "aria-label": "Chiudi", html: IC.chiudi, onclick: chiudi })),
        h("div", { class: "imp-foglio-corpo" }, contenuto)));
    el.addEventListener("mousedown", (e) => { if (e.target === el) chiudi(); });
    el.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); chiudi(); } });
    document.body.append(el);
    setTimeout(() => el.querySelector("input")?.focus(), 30);
    return chiudi;
  }

  // ---------------------------------------------------------------- Account
  function sezioneAccount(el, viva) {
    conDati(el, viva, async () => {
      const [p, a] = await Promise.all([preferenze.carica(), caricaAccount()]);
      return p && a ? { p, a } : null;
    }, ({ a }) => {
      el.append(testaProfilo(a), gruppoNome(), gruppoAccesso(a, viva), gruppoUscita());
    });
  }

  function testaProfilo(a) {
    const avatar = h("button", { type: "button", class: "imp-avatar", "aria-label": "Cambia la foto del profilo" });
    const inputFoto = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", hidden: true });
    const nome = h("div", { class: "imp-profilo-nome" });
    const togliFoto = h("button", { type: "button", class: "imp-link", hidden: true }, "Rimuovi foto");
    const aggiorna = () => {
      const d = preferenze.dati || {};
      const base = d.nome_preferito || d.nome_completo || a.username || "J";
      avatar.replaceChildren(
        d.foto_profilo ? h("img", { src: d.foto_profilo, alt: "" }) : h("span", { class: "imp-avatar-iniziale" }, base.trim()[0].toUpperCase()),
        h("span", { class: "imp-avatar-modifica", html: IC.fotocamera }));
      nome.textContent = base;
      togliFoto.hidden = !d.foto_profilo;
      impostaAvatarGlobale(d.foto_profilo || "");
      impostaSaluto(a.username, d.nome_preferito);
    };
    avatar.addEventListener("click", () => inputFoto.click());
    inputFoto.addEventListener("change", async () => {
      const file = inputFoto.files[0];
      inputFoto.value = "";
      if (!file) return;
      let dataUrl;
      try { dataUrl = await ridimensionaFoto(file); } catch { return avviso("Non riesco a leggere questa immagine."); }
      if (await preferenze.salva({ foto_profilo: dataUrl })) aggiorna();
    });
    togliFoto.addEventListener("click", async () => { if (await preferenze.salva({ foto_profilo: "" })) aggiorna(); });
    aggiorna();
    testaProfilo.aggiorna = aggiorna;
    return h("div", { class: "imp-profilo" }, avatar, inputFoto,
      h("div", { class: "imp-profilo-testo" }, nome,
        h("div", { class: "imp-profilo-sotto" }, a.email || "@" + a.username),
        h("div", { class: "imp-profilo-pillole" }, h("span", { class: "imp-pillola-piano" }, "Piano Gratis"), togliFoto)));
  }

  function gruppoNome() {
    const d = preferenze.dati || {};
    const salvaNome = (chiave) => async (v) => {
      const ok = await preferenze.salva({ [chiave]: v });
      if (ok) testaProfilo.aggiorna?.();
      return ok;
    };
    return ui.gruppo("Profilo",
      h("div", { class: "imp-riga imp-riga-campi" },
        ui.campo({ etichetta: "Come vuoi che Jack ti chiami", valore: d.nome_preferito, segnaposto: "Es. Marco", max: 40, salva: salvaNome("nome_preferito") }),
        ui.campo({ etichetta: "Nome completo", valore: d.nome_completo, segnaposto: "Facoltativo", max: 80, salva: salvaNome("nome_completo") })));
  }

  function gruppoAccesso(a, viva) {
    // Email: si vede, si cambia con un link al nuovo indirizzo.
    const notaEmail = h("p", { class: "imp-nota imp-nota-dentro", hidden: !a.email_in_attesa },
      a.email_in_attesa ? `In attesa di conferma: ${a.email_in_attesa}. Apri il link che ti abbiamo mandato.` : "");
    const rigaEmail = h("div", { class: "imp-riga imp-riga-colonna" },
      h("div", { class: "imp-riga-interna" }, ui.testo("Email", a.email || "Nessuna"), ui.bottone("Cambia", () => cambiaEmail(notaEmail))),
      notaEmail);

    // Password: chi entra solo con Google puo' crearne una.
    const rigaPassword = a.ha_password
      ? ui.riga("Password", "Ti serve quella attuale per cambiarla.", ui.bottone("Cambia", cambiaPassword))
      : ui.riga("Password", "Non ne hai una: entri con Google. Creala per entrare anche con l'email.", ui.bottone("Crea", async () => {
        const r = await chiama("/api/crea-password", { json: {} });
        avviso(r.ok ? r.dati.messaggio : r.errore);
      }));

    // Google collegato.
    const rigaGoogle = a.google
      ? ui.riga("Google", "Collegato: puoi entrare con «Continua con Google».", a.ha_password ? ui.bottone("Scollega", async () => {
        const r = await chiama("/api/scollega-google", { json: {} });
        if (!r.ok) return avviso(r.errore);
        avviso("Google scollegato.");
        ultime.delete("/api/whoami");
        mostra("account", false, true);
      }) : null)
      : a.google_attivo ? ui.riga("Google", "Collegalo per entrare con un tocco.",
        h("a", { class: "imp-btn imp-btn-secondario", href: "/auth/google?collega=1" }, "Collega")) : null;

    const btnPin = ui.bottone(statoPin.impostato ? "Cambia" : "Imposta", async () => {
      await impostaOCambiaPin();
      btnPin.textContent = statoPin.impostato ? "Cambia" : "Imposta";
    });
    return ui.gruppo("Accesso e sicurezza", rigaEmail, rigaPassword, rigaGoogle, riquadroDuePassaggi(a),
      ui.riga("PIN per chat e progetti", "Protegge le chat e i progetti che blocchi. Vale su tutti i dispositivi.", btnPin));
  }

  function cambiaEmail(nota) {
    const campo = ui.campo({ tipo: "email", etichetta: "Nuova email", segnaposto: "nome@esempio.it", autocomplete: "email" });
    const errore = h("p", { class: "imp-errore", hidden: true });
    const chiudi = foglio("Cambia email",
      h("p", { class: "imp-nota" }, "Ti mandiamo un link al nuovo indirizzo: l'email cambia solo quando lo apri."),
      campo, errore,
      h("div", { class: "imp-azioni" }, ui.bottone("Annulla", () => chiudi(), "testo"), ui.bottone("Manda il link", async () => {
        errore.hidden = true;
        const email = campo.input.value.trim();
        const r = await chiama("/api/mia-email", { json: { email } });
        if (!r.ok) { errore.textContent = r.errore; errore.hidden = false; return; }
        chiudi();
        ultime.delete("/api/whoami");
        if (r.dati.in_attesa) { nota.textContent = r.dati.messaggio; nota.hidden = false; }
        else { avviso("Email aggiornata."); mostra("account", false, true); }
      }, "primario")));
  }

  function cambiaPassword() {
    const attuale = ui.campo({ tipo: "password", etichetta: "Password attuale", autocomplete: "current-password" });
    const nuova = ui.campo({ tipo: "password", etichetta: "Nuova password", segnaposto: "Almeno 8 caratteri", autocomplete: "new-password" });
    const errore = h("p", { class: "imp-errore", hidden: true });
    const chiudi = foglio("Cambia password", attuale, nuova, errore,
      h("p", { class: "imp-nota" }, h("a", { href: "/password-dimenticata" }, "Non ricordi quella attuale?")),
      h("div", { class: "imp-azioni" }, ui.bottone("Annulla", () => chiudi(), "testo"), ui.bottone("Cambia", async () => {
        errore.hidden = true;
        const r = await chiama("/api/cambia-password", { json: { attuale: attuale.input.value, nuova: nuova.input.value } });
        if (!r.ok) { errore.textContent = r.errore; errore.hidden = false; return; }
        chiudi();
        avviso("Password cambiata.");
      }, "primario")));
  }

  function gruppoUscita() {
    return ui.gruppo(null,
      h("a", { href: "/logout", class: "imp-riga imp-riga-tocca", onclick: () => window.svuotaCacheJack?.() },
        ui.testo("Esci da Jack"), h("span", { class: "imp-chevron", html: IC.freccia })),
      h("button", { type: "button", class: "imp-riga imp-riga-tocca imp-riga-pericolo", onclick: eliminaAccount },
        ui.testo("Elimina l'account", "Cancella per sempre l'account, le chat, la memoria e le impostazioni."),
        h("span", { class: "imp-chevron", html: IC.freccia })));
  }

  function eliminaAccount() {
    const password = account.ha_password ? ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" }) : null;
    const parola = ui.campo({ etichetta: "Scrivi ELIMINA per confermare", autocomplete: "off" });
    const errore = h("p", { class: "imp-errore", hidden: true });
    const chiudi = foglio("Eliminare l'account?",
      h("p", { class: "imp-nota" }, "Spariscono per sempre le chat, i progetti, la memoria e le impostazioni. Non si può annullare. Se vuoi tenerne una copia, prima usa «Scarica i miei dati» in Dati e privacy."),
      password, parola, errore,
      h("div", { class: "imp-azioni" }, ui.bottone("Annulla", () => chiudi(), "testo"), ui.bottone("Elimina per sempre", async () => {
        errore.hidden = true;
        const r = await chiama("/api/elimina-account", { json: { password: password ? password.input.value : "", conferma: parola.input.value } });
        if (!r.ok) { errore.textContent = r.errore; errore.hidden = false; return; }
        window.svuotaCacheJack?.();
        location.href = "/?ok=account-eliminato";
      }, "pericolo")));
  }

  // Accesso in due passaggi: oltre alla password, il codice di un'app come Google Authenticator.
  function riquadroDuePassaggi(a) {
    const corpo = h("div", { class: "imp-sottoform", hidden: true });
    const errore = h("p", { class: "imp-errore", hidden: true });
    const tasto = ui.bottone("…", () => {});
    let acceso = false;
    const password = ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" });
    const conPassword = a.ha_password ? [password] : [];
    const codice = ui.campo({ etichetta: "Codice a sei cifre", autocomplete: "one-time-code" });
    const azioni = (testo, fai) => h("div", { class: "imp-azioni" }, ui.bottone("Annulla", chiudi, "testo"), ui.bottone(testo, fai, "primario"));
    const mostraCorpo = (...cose) => { errore.hidden = true; corpo.replaceChildren(...cose, errore); corpo.hidden = false; tasto.hidden = true; };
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
      mostraCorpo(
        h("p", {}, "Nell'app dei codici (Google Authenticator, Microsoft Authenticator…) aggiungi un account con questa chiave:"),
        h("p", { class: "imp-chiave" }, r.dati.segreto.match(/.{1,4}/g).join(" ")),
        h("p", {}, h("a", { href: r.dati.link }, "Sei sul telefono? Tocca qui per aggiungerla da sola")),
        codice, azioni("Conferma", conferma));
    }
    async function conferma() {
      const r = await chiama("/api/due-passaggi/conferma", { json: { codice: codice.input.value } });
      if (!r.ok) return sbaglio(r);
      segna(true);
      mostraCorpo(
        h("p", {}, "Acceso. Salva questi codici di riserva in un posto sicuro: servono se perdi il telefono, ognuno vale una volta e non li rivedrai."),
        h("p", { class: "imp-chiave" }, r.dati.recuperi.join("   ")),
        h("div", { class: "imp-azioni" }, ui.bottone("Li ho salvati", chiudi, "primario")));
    }
    async function spegni() {
      const r = await chiama("/api/due-passaggi/spegni", { json: { password: password.input.value, codice: codice.input.value } });
      if (!r.ok) return sbaglio(r);
      segna(false);
      chiudi();
      avviso("Verifica in due passaggi spenta.");
    }
    tasto.addEventListener("click", () => (acceso ? mostraCorpo(...conPassword, codice, azioni("Spegni", spegni))
      : a.ha_password ? mostraCorpo(password, azioni("Continua", inizia)) : inizia()));
    leggi("/api/due-passaggi").then((r) => segna(!!(r.ok && r.dati.attivo)));
    return h("div", { class: "imp-riga imp-riga-colonna" },
      h("div", { class: "imp-riga-interna" }, ui.testo("Verifica in due passaggi", "All'accesso chiede anche il codice del telefono."), tasto),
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

  // ---------------------------------------------------------------- Abbonamento
  const PIANI = [
    { id: "gratis", nome: "Gratis", prezzo: "0 €", punti: ["Chat con il modello veloce", "Ricerca web e file", "Memoria tra le chat"] },
    { id: "plus", nome: "Plus", prezzo: "20 €/mese", punti: ["Molti più messaggi", "Il modello più bravo", "Ricerca approfondita"] },
    { id: "pro", nome: "Pro", prezzo: "100 €/mese", punti: ["Il modello migliore", "Ragionamento profondo", "Lavori lunghi in sottofondo"] },
    { id: "max", nome: "Max", prezzo: "200 €/mese", punti: ["Tutto senza pensieri", "I limiti più alti", "Novità in anteprima"] },
  ];

  function sezioneAbbonamento(el, viva) {
    const uso = h("div", {}, ui.caricamento());
    el.append(
      h("div", { class: "imp-piano-attuale" },
        h("div", {}, h("span", { class: "imp-piano-etichetta" }, "Il tuo piano"), h("strong", {}, "Gratis")),
        h("p", {}, "Per ora Jack è gratis per tutti. I piani a pagamento arriveranno presto: chi c'è adesso li vedrà per primo.")),
      ui.gruppo("Oggi", uso),
      ui.gruppo("I piani", { nota: "Prezzi IVA inclusa. Si potrà disdire quando vuoi." },
        h("div", { class: "imp-piani" }, PIANI.map((p) => h("div", { class: "imp-piano" + (p.id === "gratis" ? " attuale" : "") },
          h("div", { class: "imp-piano-testa" }, h("strong", {}, p.nome), h("span", {}, p.prezzo)),
          h("ul", {}, p.punti.map((x) => h("li", { html: IC.spunta + `<span>${x}</span>` }))),
          h("span", { class: "imp-piano-stato" }, p.id === "gratis" ? "Il tuo piano" : "In arrivo"))))));
    leggi("/api/mio-utilizzo").then((r) => {
      if (!viva()) return;
      uso.replaceChildren(r.ok
        ? ui.riga(`${r.dati.messaggi_oggi} messaggi`, `Hai usato Jack per ${durata(r.dati.uso.oggi)}.`)
        : ui.riga("Non disponibile al momento", null));
    });
  }

  // ---------------------------------------------------------------- Aspetto (salvato nel browser)
  let aspetto = caricaAspetto();
  let fotogramma = 0;
  // Al massimo un salvataggio per fotogramma: trascinando un colore arrivano decine di eventi.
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

  const GRANDEZZE = [["14", "Piccolo"], ["15.5", "Normale"], ["17", "Grande"], ["19", "Enorme"]];
  const ACCENTI = ["#4285F4", "#0f7c9c", "#10a37f", "#b07a2a", "#e2574c", "#c2577a", "#7c5cd6", "#64748b"];
  const hsl = (tono, sat, luce) => {
    sat /= 100; luce /= 100;
    const k = (n) => (n + tono / 30) % 12;
    const a = sat * Math.min(luce, 1 - luce);
    const f = (n) => luce - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
    return "#" + [f(0), f(8), f(4)].map((x) => Math.round(x * 255).toString(16).padStart(2, "0")).join("");
  };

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
          Object.assign(aspetto, { preset: chiave, accento: tema.accento, sfondo: tema.sfondo, stile: tema.stile || "classico" });
          aggiornaAspetto();
          sincronizzaAspetto();
        },
      }, anteprima, h("span", { class: "imp-tema-nome" }, tema.nome), h("span", { class: "imp-tema-spunta", html: IC.spunta }));
    });
    const tondi = ACCENTI.map((c) => h("button", {
      type: "button", class: "imp-tondo", style: `--c:${c}`, dataset: { c }, "aria-label": "Colore " + c,
      onclick: () => { aspetto.accento = c; aspetto.preset = ""; aggiornaAspetto(); sincronizzaAspetto(); },
    }));
    const barra = h("input", { type: "range", class: "imp-range imp-range-colore arcobaleno", min: 0, max: 359, step: 1, value: 0, "aria-label": "Sfumatura" });
    barra.addEventListener("input", () => { aspetto.accento = hsl(Number(barra.value), 72, 52); aspetto.preset = ""; aggiornaAspetto(); segnaTondi(); });
    const segnaTondi = () => { for (const t of tondi) t.classList.toggle("selezionato", t.dataset.c.toLowerCase() === String(aspetto.accento).toLowerCase()); };
    const grandezza = ui.segmenti(GRANDEZZE, "15.5", (v) => { aspetto.dimensione = Number(v); aggiornaAspetto(); }, "Dimensione del testo");
    const vicina = () => GRANDEZZE.map(([v]) => v).reduce((m, v) => (Math.abs(v - aspetto.dimensione) < Math.abs(m - aspetto.dimensione) ? v : m));
    const grafica = ui.segmenti([["dinamica", "Dinamica"], ["semplice", "Semplice"]], aspetto.grafica || "dinamica",
      (v) => { aspetto.grafica = v; aggiornaAspetto(); }, "Grafica");
    const colonna = (titolo, descr, controllo) => h("div", { class: "imp-riga imp-riga-colonna" }, ui.testo(titolo, descr), controllo);

    sincronizzaAspetto = () => {
      for (const s of schede) s.classList.toggle("selezionato", s.dataset.tema === aspetto.preset);
      segnaTondi();
      grandezza.imposta(vicina());
      grafica.imposta(aspetto.grafica || "dinamica");
    };
    const temiDi = (scuri) => h("div", { class: "imp-temi" }, schede.filter((s) => (luminanza(TEMI_PRESET[s.dataset.tema].sfondo) < 0.5) === scuri));
    el.append(
      ui.gruppo("Tema", { nota: "Ogni dispositivo può avere il suo tema." },
        colonna("Chiari", null, temiDi(false)), colonna("Scuri", null, temiDi(true))),
      ui.gruppo("Colore principale",
        h("div", { class: "imp-riga imp-riga-colonna" }, h("div", { class: "imp-tondi" }, tondi),
          h("div", { class: "imp-barra-colore" }, h("span", { class: "imp-barra-etichetta" }, "Sfumatura"), barra))),
      ui.gruppo("Testo e grafica",
        colonna("Dimensione del testo", null, grandezza),
        colonna("Grafica", "Dinamica: luci che si muovono e pannelli di vetro. Semplice: tutto fermo, più leggera.", grafica)),
      rigaIconaApp(viva),
      h("div", { class: "imp-fondo" }, ui.bottone("Ripristina l'aspetto predefinito", () => {
        aspetto = { ...PREDEFINITI };
        aggiornaAspetto();
        sincronizzaAspetto();
      }, "testo")));
    sincronizzaAspetto();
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

  function rigaIconaApp(viva) {
    const anteprima = h("span", { class: "imp-icona-mini" });
    const nome = h("span", { class: "imp-riga-descr" }, "Atomo");
    let attuale = "atomo";
    const mostraIcona = async (id) => {
      attuale = id;
      const icone = await caricaIcone();
      const ic = icone && (icone.find((i) => i.id === id) || icone[0]);
      if (ic) { anteprima.innerHTML = ic.svg; nome.textContent = ic.nome; }
    };
    const riga = h("button", { type: "button", class: "imp-riga imp-riga-tocca imp-riga-icona", onclick: () => apriRaccolta() },
      anteprima,
      h("div", { class: "imp-riga-testo" }, h("span", { class: "imp-riga-titolo" }, "Icona dell'app"), nome),
      h("span", { class: "imp-freccia", html: IC.freccia }));
    preferenze.carica().then((p) => { if (viva()) mostraIcona((p && p.icona_app) || "atomo"); });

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
      const chiudi = foglio("Icona dell'app",
        h("p", { class: "imp-nota" }, "Scegli, premi Applica ed esci dall'app: la nuova icona compare sulla schermata Home."),
        h("div", { class: "imp-icone-app" }, bottoni),
        h("div", { class: "imp-foglio-piede" }, applica));
      applica.addEventListener("click", async () => {
        applica.disabled = true;
        const prima = attuale;
        window.applicaIconaApp?.(scelta);
        if (await preferenze.salva({ icona_app: scelta })) {
          mostraIcona(scelta);
          chiudi();
          avviso("Icona applicata: esci dall'app per vederla sulla schermata Home.");
        } else {
          window.applicaIconaApp?.(prima);
          applica.disabled = false;
        }
      });
      segna();
    }
    return ui.gruppo(null, riga);
  }

  // ---------------------------------------------------------------- Personalizzazione
  let voci = [];
  const pref = (chiave) => (v) => preferenze.salva({ [chiave]: v });
  const USI = [["studio", "Studio"], ["lavoro", "Lavoro"], ["scrittura", "Scrittura"], ["programmazione", "Programmazione"], ["quotidiano", "Tutti i giorni"]];

  // Scelte multiple a pillole (a cosa serve Jack).
  function sceltaMultipla(opzioni, valori, cambia) {
    const scelti = new Set(valori || []);
    const bottoni = opzioni.map(([v, testo]) => h("button", {
      type: "button", class: "imp-chip" + (scelti.has(v) ? " selezionato" : ""), "aria-pressed": String(scelti.has(v)),
      onclick: async (e) => {
        const b = e.currentTarget;
        if (scelti.has(v)) scelti.delete(v); else scelti.add(v);
        b.classList.toggle("selezionato", scelti.has(v));
        b.setAttribute("aria-pressed", String(scelti.has(v)));
        await cambia([...scelti]);
      },
    }, testo));
    return h("div", { class: "imp-chips" }, bottoni);
  }

  function sezionePersonalizza(el, viva) {
    conDati(el, viva, async () => {
      const [d, v] = await Promise.all([preferenze.carica(), leggiSubito("/api/voce/voci")]);
      voci = v.ok ? v.dati.voci : [];
      return d;
    }, (d) => {
      const colonna = (titolo, descr, controllo) => h("div", { class: "imp-riga imp-riga-colonna" }, ui.testo(titolo, descr), controllo);
      el.append(
        ui.gruppo("Come ti risponde",
          colonna("Lunghezza delle risposte", null,
            ui.segmenti([["breve", "Brevi"], ["equilibrato", "Equilibrate"], ["dettagliato", "Dettagliate"]], d.stile_risposte, pref("stile_risposte"), "Lunghezza delle risposte")),
          colonna("Tono", null,
            ui.segmenti([["", "Lo decide Jack"], ["amichevole", "Amichevole"], ["formale", "Formale"]], d.tono || "", pref("tono"), "Tono")),
          colonna("A cosa ti serve Jack", "Jack ne tiene conto negli esempi e nei consigli.", sceltaMultipla(USI, d.usi, pref("usi")))),
        ui.gruppo("Istruzioni personali", { nota: "Valgono in tutte le chat, su tutti i tuoi dispositivi." },
          h("div", { class: "imp-riga imp-riga-colonna" },
            ui.campo({ righe: 4, max: 1500, valore: d.istruzioni_personali, segnaposto: "Es. Sono uno studente di medicina: spiegami con esempi pratici e niente elenchi lunghi.", salva: pref("istruzioni_personali") }))),
        ui.gruppo("Voce di Jack", { nota: "Tocca ▶ per sentirla. Per parlare con Jack usa il pulsante con le onde accanto al microfono." },
          elencoVoci(d),
          colonna("Velocità", null,
            ui.segmenti([["lenta", "Piano"], ["normale", "Normale"], ["veloce", "Veloce"]], d.velocita_voce || "normale", pref("velocita_voce"), "Velocità della voce")),
          ui.interruttore("Interrompimi parlando", "Se parli mentre Jack legge, si zittisce e ti ascolta. Vale solo su questo dispositivo.",
            localStorage.getItem("jack_voce_interrompi") === "1", (v) => localStorage.setItem("jack_voce_interrompi", v ? "1" : "0")),
          ui.interruttore("«Ehi Jack»", "Sul computer, con Jack aperto: dillo e parte la voce. Vale solo su questo dispositivo.",
            localStorage.getItem("jack_voce_chiama") === "1", (v) => {
              localStorage.setItem("jack_voce_chiama", v ? "1" : "0");
              window.dispatchEvent(new Event("jack-voce-opzioni"));
            })));
    });
  }

  // Un solo lettore: toccando un'altra voce la prova precedente si ferma.
  let lettoreProva = null;
  async function prova(voce) {
    lettoreProva = lettoreProva || new Audio();
    lettoreProva.pause();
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

  // ---------------------------------------------------------------- Memoria
  function sezioneMemoria(el, viva) {
    const memoria = h("div", { class: "imp-memoria" });
    const btnCancella = ui.bottone("Cancella tutta la memoria", async () => {
      const ok = await modalePassword({
        titolo: "Cancellare tutta la memoria?",
        testo: "Jack dimenticherà tutto quello che sa di te.",
        azione: async (password) => { const r = await chiama("/api/memoria/cancella-tutto", { json: { password } }); return r.ok ? null : r.errore; },
      });
      if (ok) { avviso("Memoria cancellata."); ultime.delete("/api/memoria"); caricaMemoria(); }
    }, "pericolo");

    async function caricaMemoria() {
      const r0 = ultime.get("/api/memoria");
      if (r0) disegna(r0); else memoria.replaceChildren(ui.caricamento());
      const r = await leggi("/api/memoria");
      if (!viva()) return;
      if (r0 && r.ok && JSON.stringify(r.dati) === JSON.stringify(r0.dati)) return;
      disegna(r);
    }
    function disegna(r) {
      if (!r.ok) { memoria.replaceChildren(ui.errore(r.errore, caricaMemoria)); return; }
      const fatti = r.dati.fatti || [];
      btnCancella.hidden = !fatti.length;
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
        : h("p", { class: "imp-vuoto" }, "Jack non ricorda ancora nulla di te. Puoi dirgli «ricordati che…»."));
    }

    conDati(el, viva, () => preferenze.carica(), (d) => {
      el.append(
        ui.gruppo(null,
          ui.interruttore("Ricorda tra una chat e l'altra", "Jack si segna le cose importanti che gli dici (gusti, studi, lavoro).", d.memoria, pref("memoria")),
          ui.interruttore("Cerca nelle chat passate", "Può rileggere le tue conversazioni precedenti, mai quelle protette dal PIN.", d.cerca_chat, pref("cerca_chat"))),
        ui.gruppo("Cosa ricorda di te", { nota: "Tocca la × per fargli dimenticare una cosa." },
          h("div", { class: "imp-riga imp-riga-colonna" }, memoria, h("div", { class: "imp-azioni" }, btnCancella))));
      caricaMemoria();
    });
  }

  // ---------------------------------------------------------------- Funzioni
  function sezioneFunzioni(el, viva) {
    conDati(el, viva, () => preferenze.carica(), (d) => {
      const elenco = h("div");
      const disegnaSiti = () => elenco.replaceChildren(ui.pillole(preferenze.dati.siti_consentiti || [],
        async (sito) => { if (await preferenze.salva({ siti_consentiti: preferenze.dati.siti_consentiti.filter((s) => s !== sito) })) disegnaSiti(); },
        "Nessun limite: Jack può leggere qualsiasi sito."));
      disegnaSiti();
      el.append(
        ui.gruppo("Cosa può fare Jack", { nota: "Una funzione spenta non viene usata nemmeno se gliela chiedi." },
          ui.interruttore("Cerca su Internet", "Per notizie, prezzi e informazioni aggiornate, con le fonti.", d.ricerca_web, pref("ricerca_web")),
          ui.interruttore("Leggi i link", "Apre le pagine e i PDF che gli mandi.", d.leggi_link, pref("leggi_link")),
          ui.interruttore("Immagini e video", "Crea immagini e brevi video quando glielo chiedi.", d.immagini_video, pref("immagini_video"))),
        ui.gruppo("Siti consentiti", { nota: "Vuoto: Jack legge qualsiasi sito. Se ne aggiungi, legge solo quelli." },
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
            elenco)));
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

  // ---------------------------------------------------------------- Dati e privacy
  function sezioneDati(el) {
    const punto = (titolo, testo) => h("li", {}, h("strong", {}, titolo), h("span", {}, testo));
    el.append(
      ui.gruppo("I tuoi dati",
        ui.riga("Scarica i miei dati", "Un file con account, preferenze, memoria, progetti e chat (quelle col PIN solo se l'hai inserito).",
          h("a", { href: "/api/esporta", class: "imp-btn imp-btn-secondario", download: "" }, "Scarica")),
        ui.riga("Cancella tutte le chat", "Elimina tutte le conversazioni; i progetti restano. Non si può annullare.",
          ui.bottone("Cancella", async () => {
            let esito = null;
            const ok = await modalePassword({
              titolo: "Cancellare tutte le chat?",
              testo: "Verranno eliminate tutte le tue conversazioni (i progetti restano). Non si può annullare.",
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
          }, "pericolo"))),
      ui.gruppo("Cosa salviamo",
        h("div", { class: "imp-riga imp-riga-colonna" }, h("ul", { class: "imp-elenco-info" },
          punto("Account", "email, nome e foto, per farti entrare e riconoscerti."),
          punto("Chat e progetti", "per ritrovarli su tutti i tuoi dispositivi. Li vedi e li cancelli solo tu."),
          punto("Memoria", "le cose che Jack si segna su di te: le vedi e le cancelli in Memoria."),
          punto("Dispositivi e ore di utilizzo", "per mostrarti dove sei collegato e quanto usi Jack."),
          punto("Cosa non facciamo", "non vendiamo i tuoi dati e non li usiamo per la pubblicità.")))));
  }

  // Chiede la password per le azioni delicate (usa la finestra overlay-password di chat.html).
  function modalePassword({ titolo, testo, azione }) {
    return new Promise((risolvi) => {
      const ov = $("overlay-password");
      const campo = $("password-campo");
      const errEl = $("password-errore");
      const ok = $("btn-password-ok");
      const annulla = $("btn-password-annulla");
      // Chi entra solo con Google non ha una password: basta confermare.
      const senzaPassword = statoAccount.ha_password === false;
      $("password-titolo").textContent = titolo;
      $("password-testo").textContent = testo;
      campo.hidden = senzaPassword;
      campo.value = "";
      errEl.hidden = true;
      ov.hidden = false;
      (senzaPassword ? ok : campo).focus();
      const chiudiPw = (esito) => {
        ov.hidden = true;
        ok.onclick = annulla.onclick = campo.onkeydown = null;
        risolvi(esito);
      };
      ok.onclick = async () => {
        if ((!campo.value && !senzaPassword) || ok.disabled) return;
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
    const esciTutti = ui.bottone("Esci da tutti gli altri", async () => {
      const x = await chiama("/api/esci-ovunque", { json: {} });
      if (!x.ok) return avviso(x.errore);
      avviso(x.dati.scollegati ? `Scollegati ${x.dati.scollegati} dispositivi.` : "Eri collegato solo qui.");
      disegna();
    }, "pericolo");
    return ui.gruppo("Dove sei collegato",
      { nota: "Se non riconosci un dispositivo, scollegalo e cambia la password in Account." }, corpo,
      h("div", { class: "imp-riga imp-riga-fine" }, esciTutti));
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

    el.append(gruppoCollegati(viva), ui.gruppo("App", ui.riga("Installa Jack come app", descrApp, btnInstalla)));

  }

  // ---------------------------------------------------------------- Assistenza
  const DOMANDE = [
    ["Jack si ricorda quello che gli dico?", "Sì, se la Memoria è accesa: si segna le cose importanti. In Impostazioni → Memoria vedi tutto e puoi fargli dimenticare quello che vuoi."],
    ["Come proteggo una chat?", "Tieni premuta la chat (o passa il mouse) e scegli «Blocca»: si apre solo col PIN, che imposti in Account."],
    ["Jack può sbagliare?", "Sì, come tutte le intelligenze artificiali. Sulle cose importanti (salute, soldi, leggi) controlla sempre le fonti che ti indica."],
    ["Ho dimenticato la password", "Nella pagina d'accesso tocca «Password dimenticata?»: ti arriva un link per sceglierne una nuova."],
    ["Come installo Jack sul telefono?", "Vai in Dispositivi → «Installa Jack come app»: avrai l'icona sulla schermata Home."],
  ];

  function sezioneAssistenza(el, viva) {
    const contatto = h("div", {}, ui.caricamento());
    el.append(
      ui.gruppo("Domande frequenti", h("div", { class: "imp-domande" }, DOMANDE.map(([d, r]) =>
        h("details", { class: "imp-domanda" }, h("summary", {}, d, h("span", { class: "imp-chevron", html: IC.freccia })), h("p", {}, r))))),
      ui.gruppo("Serve altro?", contatto,
        ui.riga("Le ultime novità", "Rivedi il giro delle cose nuove arrivate in Jack.", ui.bottone("Mostra", () => { chiudi(); setTimeout(() => window.rivediNovita?.(), 250); }))),
      h("p", { class: "imp-versione" }, "Jack · versione beta"));
    caricaAccount().then((a) => {
      if (!viva()) return;
      const email = a && a.supporto_email;
      contatto.replaceChildren(email
        ? ui.riga("Scrivici", "Ti rispondiamo per email, di solito entro un giorno.", h("a", { class: "imp-btn imp-btn-secondario", href: `mailto:${email}?subject=${encodeURIComponent("Aiuto con Jack")}` }, "Scrivi"))
        : ui.riga("Scrivici", "Il contatto dell'assistenza arriva a breve."));
    });
  }

  // ================================================================ FINESTRA

  const SEZIONI = [
    { id: "account", titolo: "Account", descr: "Profilo, email, password e sicurezza", disegna: sezioneAccount },
    { id: "abbonamento", titolo: "Abbonamento", descr: "Il tuo piano e quanto usi Jack", disegna: sezioneAbbonamento },
    { id: "aspetto", titolo: "Aspetto", descr: "Tema, colore e testo", disegna: sezioneAspetto },
    { id: "personalizza", titolo: "Personalizzazione", descr: "Come ti risponde e la sua voce", disegna: sezionePersonalizza },
    { id: "memoria", titolo: "Memoria", descr: "Cosa ricorda Jack di te", disegna: sezioneMemoria },
    { id: "funzioni", titolo: "Funzioni", descr: "Internet, link, immagini", disegna: sezioneFunzioni },
    { id: "notifiche", titolo: "Notifiche", descr: "Risposte e promemoria", disegna: sezioneNotifiche },
    { id: "privacy", titolo: "Dati e privacy", descr: "Scarica o cancella i tuoi dati", disegna: sezioneDati },
    { id: "dispositivi", titolo: "Dispositivi", descr: "Dove sei collegato e app", disegna: sezioneDispositivi },
    { id: "benessere", titolo: "Benessere", descr: "Ore di utilizzo e pause", disegna: sezioneBenessere },
    { id: "assistenza", titolo: "Assistenza", descr: "Domande, contatti e novità", disegna: sezioneAssistenza },
  ];
  // Nomi vecchi delle sezioni (link e giri delle novità di prima).
  const ALIAS = { profilo: "account", internet: "funzioni" };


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

  function mostra(id, daUtente, forza) {
    id = ALIAS[id] || id;
    const sez = SEZIONI.find((s) => s.id === id) || SEZIONI[0];
    const stessa = !forza && attuale === sez.id && contenuto.childElementCount;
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
      mostra(sezione || attuale || "account", false);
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
    if (!mobile.matches && !attuale) mostra("account", false);
  });

  $("btn-impostazioni").addEventListener("click", () => apri());
  window.apriImpostazioni = apri;

  // Pre-carica le preferenze quando il browser e' libero: aprire le Impostazioni e' immediato.
  if (window.requestIdleCallback) window.requestIdleCallback(() => preferenze.carica(), { timeout: 5000 });
  else setTimeout(() => preferenze.carica(), 2500);
})();
