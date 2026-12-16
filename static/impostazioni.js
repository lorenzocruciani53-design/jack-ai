// Impostazioni di Jack, rifatte da zero: poche sezioni chiare, ognuna con solo quello che serve.
//
//  Account            foto, nome, email, password, Google, esci, elimina
//  Aspetto            tema, colore dell'app, colore dei miei messaggi, testo, icona
//  Personalizzazione  lunghezza, tono, a cosa serve, istruzioni
//  Voce               voce di Jack, velocita', mani libere
//  Chat               archiviate, link condivisi, archivia tutto
//  Memoria            cosa ricorda, aggiungi un ricordo, cosa puo' rileggere
//  Funzioni           internet, link, immagini, siti consentiti
//  Notifiche          risposte, promemoria, pause
//  Privacy e sicurezza  verifica in due passaggi, PIN, dispositivi, i tuoi dati
//  Abbonamento        piano e utilizzo
//  Assistenza         domande, contatti, novita'
//
// Regole: chiama() non lancia mai; le preferenze si salvano "ottimiste" (la UI cambia
// subito, se il server rifiuta torna com'era). Ogni sezione chiede solo i dati che le servono.
// Usa da chat.js: api, avviso, statoAccount, statoPin, impostaOCambiaPin, impostaSaluto,
// impostaAvatarGlobale, caricaElencoConversazioni, apriLaPrimaDisponibile.
// Usa da aspetto.js: caricaAspetto, salvaAspetto, applicaAspetto, COLORI_APP, COLORI_MESSAGGI, DIMENSIONI_TESTO.

(function () {
  "use strict";

  // ================================================================ icone
  const svg = (corpo) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${corpo}</svg>`;
  const IC = {
    account: svg('<circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-6 8-6s8 2 8 6"/>'),
    aspetto: svg('<path d="M12 3a9 9 0 1 0 0 18c1.1 0 1.6-.9 1.2-1.8-.5-1-.1-2.2 1.2-2.2H17a4 4 0 0 0 4-4c0-5.5-4-10-9-10z"/><circle cx="7.5" cy="11" r="1.1"/><circle cx="10.5" cy="7" r="1.1"/><circle cx="15" cy="7.5" r="1.1"/>'),
    personalizza: svg('<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>'),
    voce: svg('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>'),
    chat: svg('<path d="M20 12a8 8 0 0 1-11.6 7.1L4 20l1-4.2A8 8 0 1 1 20 12z"/>'),
    cestino: svg('<path d="M4 7h16M10 11v6M14 11v6"/><path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>'),
    memoria: svg('<path d="M9 4a3 3 0 0 0-3 3v.3A3 3 0 0 0 4 10a3 3 0 0 0 1 2.2A3 3 0 0 0 6 17a3 3 0 0 0 3 3 3 3 0 0 0 3-3V7a3 3 0 0 0-3-3z"/><path d="M15 4a3 3 0 0 1 3 3v.3A3 3 0 0 1 20 10a3 3 0 0 1-1 2.2A3 3 0 0 1 18 17a3 3 0 0 1-3 3 3 3 0 0 1-3-3"/>'),
    funzioni: svg('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.5 3.8 5.5 3.8 9s-1.3 6.5-3.8 9c-2.5-2.5-3.8-5.5-3.8-9S9.5 5.5 12 3z"/>'),
    notifiche: svg('<path d="M6 16v-5a6 6 0 1 1 12 0v5l1.5 2h-15z"/><path d="M10 20a2 2 0 0 0 4 0"/>'),
    privacy: svg('<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>'),
    abbonamento: svg('<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M3 10h18M7 15h4"/>'),
    assistenza: svg('<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7"/><circle cx="12" cy="17" r=".6"/>'),
    freccia: svg('<path d="M9 6l6 6-6 6"/>'),
    piu: svg('<path d="M12 6v12M6 12h12"/>'),
    spunta: svg('<path d="M5 12.5l4.5 4.5L19 7"/>'),
    chiudi: svg('<line x1="17" y1="7" x2="7" y2="17"/><line x1="7" y1="7" x2="17" y2="17"/>'),
  };

  // ================================================================ DOM
  const $ = (id) => document.getElementById(id);

  // h("button", { class, onclick, ... }, ...figli). "html" solo per le icone qui sopra.
  function h(tag, props, ...figli) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "html") el.innerHTML = v;
      else if (k === "dataset") Object.assign(el.dataset, v);
      else if (k === "style") el.style.cssText = v;
      else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
      else if (["value", "checked", "disabled", "hidden"].includes(k)) el[k] = v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const f of figli.flat(Infinity)) {
      if (f === null || f === undefined || f === false) continue;
      el.append(f instanceof Node ? f : String(f));
    }
    return el;
  }

  // ================================================================ dati
  // Non lancia mai: { ok, stato, dati, errore }.
  async function chiama(url, opzioni) {
    try {
      const r = await api(url, opzioni);
      let dati = null;
      try { dati = await r.json(); } catch { /* senza JSON */ }
      return { ok: r.ok, stato: r.status, dati, errore: r.ok ? null : (dati && dati.error) || "Qualcosa non ha funzionato, riprova." };
    } catch {
      return { ok: false, stato: 0, dati: null, errore: "Connessione assente: riprova tra poco." };
    }
  }

  // Una richiesta alla volta per indirizzo; l'ultima risposta buona resta pronta per la prossima apertura.
  const inCorso = new Map();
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

  const preferenze = {
    dati: null,
    carica() {
      if (this.dati) { this.aggiorna(); return Promise.resolve(this.dati); }
      return this.aggiorna();
    },
    async aggiorna() {
      const r = await leggi("/api/preferenze");
      if (r.ok && r.dati) this.dati = r.dati.preferenze;
      return this.dati;
    },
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
  const pref = (chiave) => (v) => preferenze.salva({ [chiave]: v });

  let account = {};
  async function caricaAccount() {
    const r = await leggi("/api/whoami");
    if (r.ok) { account = r.dati; Object.assign(statoAccount, r.dati); }
    return r.ok ? account : null;
  }

  let timerSalvato = 0;
  function segnalaSalvato() {
    const el = $("imp-salvato");
    el.textContent = "Salvato";
    el.classList.add("visibile");
    clearTimeout(timerSalvato);
    timerSalvato = setTimeout(() => el.classList.remove("visibile"), 1500);
  }

  // ================================================================ componenti
  const ui = {
    // Gruppo con titolo sopra, righe in una scheda e nota sotto.
    gruppo(titolo, righe, nota) {
      return h("section", { class: "imp-gruppo" },
        titolo && h("h4", { class: "imp-gruppo-titolo" }, titolo),
        h("div", { class: "imp-scheda" }, righe),
        nota && h("p", { class: "imp-nota" }, nota));
    },

    testo(titolo, descr) {
      return h("div", { class: "imp-testo" },
        h("span", { class: "imp-titolo" }, titolo),
        descr && h("span", { class: "imp-descr" }, descr));
    },

    riga(titolo, descr, ...controlli) {
      return h("div", { class: "imp-riga" }, ui.testo(titolo, descr), controlli);
    },

    // Titolo sopra, controllo sotto a tutta larghezza.
    colonna(titolo, descr, ...controlli) {
      return h("div", { class: "imp-riga imp-colonna" }, titolo && ui.testo(titolo, descr), controlli);
    },

    // Riga che si tocca tutta (apre qualcosa).
    tocca(titolo, descr, azione, opz = {}) {
      return h("button", { type: "button", class: "imp-riga imp-tocca" + (opz.pericolo ? " imp-pericolo" : ""), onclick: azione },
        opz.prima, ui.testo(titolo, descr), h("span", { class: "imp-chevron", html: IC.freccia }));
    },

    // Interruttore: tutta la riga e' toccabile. cambia(nuovo) -> false per annullare.
    interruttore(titolo, descr, valore, cambia) {
      const input = h("input", { type: "checkbox", role: "switch", class: "interruttore-base", checked: !!valore, "aria-label": titolo });
      input.addEventListener("change", async () => {
        const nuovo = input.checked;
        input.disabled = true;
        let ok;
        try { ok = await cambia(nuovo); } finally { input.disabled = false; }
        if (ok === false) input.checked = !nuovo;
      });
      return h("label", { class: "imp-riga imp-tocca" }, ui.testo(titolo, descr), input);
    },

    // Scelta a segmenti: [[valore, etichetta], ...]. cambia(valore) -> false per annullare.
    segmenti(opzioni, valore, cambia, etichetta) {
      const el = h("div", { class: "imp-segmenti", role: "radiogroup", "aria-label": etichetta || "" });
      const bottoni = opzioni.map(([v, testo]) => h("button", {
        type: "button", role: "radio", dataset: { val: v },
        onclick: async () => {
          if (el.dataset.attuale === v) return;
          const prima = el.dataset.attuale;
          el.imposta(v);
          if ((await cambia(v)) === false) el.imposta(prima);
        },
      }, testo));
      el.append(...bottoni);
      el.imposta = (v) => {
        el.dataset.attuale = v;
        for (const b of bottoni) {
          const si = b.dataset.val === v;
          b.classList.toggle("scelto", si);
          b.setAttribute("aria-checked", String(si));
        }
      };
      el.imposta(valore);
      return el;
    },

    // Pillole a scelta multipla.
    pillole(opzioni, valori, cambia) {
      const scelti = new Set(valori || []);
      return h("div", { class: "imp-pillole" }, opzioni.map(([v, testo]) => h("button", {
        type: "button", class: "imp-pillola" + (scelti.has(v) ? " scelta" : ""), "aria-pressed": String(scelti.has(v)),
        onclick: (e) => {
          const b = e.currentTarget;
          if (scelti.has(v)) scelti.delete(v); else scelti.add(v);
          b.classList.toggle("scelta", scelti.has(v));
          b.setAttribute("aria-pressed", String(scelti.has(v)));
          cambia([...scelti]);
        },
      }, testo)));
    },

    // Campo salvato all'uscita o con Invio (non a ogni lettera).
    campo({ etichetta, valore, segnaposto, max, tipo = "text", righe, salva, autocomplete }) {
      const id = "imp-c-" + Math.random().toString(36).slice(2, 8);
      const attr = { id, class: "imp-input", placeholder: segnaposto || "", maxlength: max, autocomplete: autocomplete || "off", value: valore || "" };
      const input = righe ? h("textarea", { ...attr, rows: righe }) : h("input", { ...attr, type: tipo });
      if (salva) {
        let ultimo = input.value;
        input.addEventListener("change", async () => {
          if (input.value === ultimo) return;
          const nuovo = input.value;
          if ((await salva(nuovo)) === false) input.value = ultimo; else ultimo = nuovo;
        });
        if (!righe) input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
      }
      const el = h("div", { class: "imp-campo" }, etichetta && h("label", { class: "imp-etichetta", for: id }, etichetta), input);
      el.input = input;
      return el;
    },

    bottone(testo, azione, variante = "", extra = {}) {
      const b = h("button", { type: "button", class: "imp-btn" + (variante ? " imp-btn-" + variante : ""), ...extra }, testo);
      b.addEventListener("click", async () => {
        if (b.disabled) return;
        b.disabled = true;
        try { await azione(b); } finally { b.disabled = false; }
      });
      return b;
    },

    caricamento() { return h("div", { class: "imp-caricamento" }, "Un attimo…"); },
    errore(testo, riprova) {
      return h("div", { class: "imp-caricamento" }, h("p", {}, testo), riprova && ui.bottone("Riprova", riprova));
    },
  };

  // Mostra "Un attimo…" solo se i dati tardano, poi disegna (se la sezione e' ancora aperta).
  async function conDati(el, viva, carica, disegna) {
    const attesa = ui.caricamento();
    const timer = setTimeout(() => el.append(attesa), 150);
    const dati = await carica();
    clearTimeout(timer);
    attesa.remove();
    if (!viva()) return;
    if (dati == null) {
      el.append(ui.errore("Non riesco a caricare queste impostazioni.", () => { el.replaceChildren(); return conDati(el, viva, carica, disegna); }));
      return;
    }
    disegna(dati);
  }

  // Finestrella sopra le impostazioni. Ritorna la funzione che la chiude.
  function foglio(titolo, ...contenuto) {
    const chiudi = () => el.remove();
    const el = h("div", { class: "imp-foglio", role: "dialog", "aria-label": titolo },
      h("div", { class: "imp-foglio-pannello" },
        h("div", { class: "imp-foglio-testa" }, h("strong", null, titolo),
          h("button", { type: "button", class: "imp-icona-btn", "aria-label": "Chiudi", html: IC.chiudi, onclick: chiudi })),
        h("div", { class: "imp-foglio-corpo" }, contenuto)));
    el.addEventListener("mousedown", (e) => { if (e.target === el) chiudi(); });
    el.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); chiudi(); } });
    document.body.append(el);
    setTimeout(() => el.querySelector("input")?.focus(), 30);
    return chiudi;
  }

  // Modulo breve in un foglio: campi, errore sotto, Annulla + azione.
  function modulo(titolo, { nota, campi = [], testo, variante = "primario", invia }) {
    const errore = h("p", { class: "imp-errore", hidden: true });
    const chiudi = foglio(titolo,
      nota && h("p", { class: "imp-nota" }, nota),
      campi, errore,
      h("div", { class: "imp-azioni" },
        ui.bottone("Annulla", () => chiudi(), "testo"),
        ui.bottone(testo, async () => {
          errore.hidden = true;
          const err = await invia(chiudi);
          if (err) { errore.textContent = err; errore.hidden = false; }
        }, variante)));
    for (const c of campi) c.input?.addEventListener("keydown", (e) => { if (e.key === "Enter") c.closest(".imp-foglio-corpo").querySelector(".imp-azioni .imp-btn:last-child").click(); });
    return chiudi;
  }

  // Chiede la password per le azioni delicate (finestra overlay-password di chat.html).
  function modalePassword({ titolo, testo, azione }) {
    return new Promise((risolvi) => {
      const ov = $("overlay-password");
      const campo = $("password-campo");
      const errEl = $("password-errore");
      const ok = $("btn-password-ok");
      const annulla = $("btn-password-annulla");
      const senzaPassword = statoAccount.ha_password === false; // entra solo con Google
      $("password-titolo").textContent = titolo;
      $("password-testo").textContent = testo;
      campo.hidden = senzaPassword;
      campo.value = "";
      errEl.hidden = true;
      ov.hidden = false;
      (senzaPassword ? ok : campo).focus();
      const fine = (esito) => {
        ov.hidden = true;
        ok.onclick = annulla.onclick = campo.onkeydown = null;
        risolvi(esito);
      };
      ok.onclick = async () => {
        if ((!campo.value && !senzaPassword) || ok.disabled) return;
        ok.disabled = true;
        const err = await azione(campo.value);
        ok.disabled = false;
        if (err) { errEl.textContent = err; errEl.hidden = false; campo.value = ""; campo.focus(); } else fine(true);
      };
      annulla.onclick = () => fine(false);
      campo.onkeydown = (e) => {
        if (e.key === "Enter") ok.click();
        if (e.key === "Escape") { e.stopPropagation(); fine(false); }
      };
    });
  }

  // ================================================================ Account
  function sezioneAccount(el, viva) {
    conDati(el, viva, async () => {
      const [p, a] = await Promise.all([preferenze.carica(), caricaAccount()]);
      return p && a ? a : null;
    }, (a) => {
      el.append(
        profilo(a),
        ui.gruppo("Nome", [h("div", { class: "imp-riga imp-due" },
          ui.campo({ etichetta: "Come ti chiama Jack", valore: preferenze.dati.nome_preferito, segnaposto: "Es. Marco", max: 40, salva: salvaNome("nome_preferito") }),
          ui.campo({ etichetta: "Nome completo", valore: preferenze.dati.nome_completo, segnaposto: "Facoltativo", max: 80, salva: salvaNome("nome_completo") }))]),
        ui.gruppo("Accesso", righeAccesso(a)),
        ui.gruppo(null, [
          h("a", { href: "/logout", class: "imp-riga imp-tocca", onclick: () => window.svuotaCacheJack?.() },
            ui.testo("Esci da Jack"), h("span", { class: "imp-chevron", html: IC.freccia })),
          ui.tocca("Elimina l'account", "Cancella per sempre account, chat, memoria e impostazioni.", eliminaAccount, { pericolo: true }),
        ]));
    });
  }

  const salvaNome = (chiave) => async (v) => {
    const ok = await preferenze.salva({ [chiave]: v });
    if (ok) profilo.aggiorna?.();
    return ok;
  };

  function profilo(a) {
    const avatar = h("button", { type: "button", class: "imp-avatar", "aria-label": "Cambia la foto del profilo" });
    const file = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", hidden: true });
    const nome = h("div", { class: "imp-profilo-nome" });
    const togli = h("button", { type: "button", class: "imp-link", hidden: true }, "Togli la foto");
    const aggiorna = () => {
      const d = preferenze.dati || {};
      const base = (d.nome_preferito || d.nome_completo || a.username || "J").trim();
      avatar.replaceChildren(
        d.foto_profilo ? h("img", { src: d.foto_profilo, alt: "" }) : h("span", {}, base[0].toUpperCase()),
        h("span", { class: "imp-avatar-piu", html: IC.piu }));
      nome.textContent = base;
      togli.hidden = !d.foto_profilo;
      impostaAvatarGlobale(d.foto_profilo || "");
      impostaSaluto(a.username, d.nome_preferito);
    };
    avatar.addEventListener("click", () => file.click());
    file.addEventListener("change", async () => {
      const f = file.files[0];
      file.value = "";
      if (!f) return;
      let dataUrl;
      try { dataUrl = await ridimensionaFoto(f); } catch { return avviso("Non riesco a leggere questa immagine."); }
      if (await preferenze.salva({ foto_profilo: dataUrl })) aggiorna();
    });
    togli.addEventListener("click", async () => { if (await preferenze.salva({ foto_profilo: "" })) aggiorna(); });
    aggiorna();
    profilo.aggiorna = aggiorna;
    return h("div", { class: "imp-profilo" }, avatar, file,
      h("div", {}, nome, h("div", { class: "imp-profilo-sotto" }, a.email || "@" + a.username), togli));
  }

  function righeAccesso(a) {
    const righe = [];
    const notaEmail = h("span", { class: "imp-descr", hidden: !a.email_in_attesa }, a.email_in_attesa ? `In attesa di conferma: ${a.email_in_attesa}` : "");
    righe.push(h("div", { class: "imp-riga" },
      h("div", { class: "imp-testo" }, h("span", { class: "imp-titolo" }, "Email"), h("span", { class: "imp-descr" }, a.email || "Nessuna"), notaEmail),
      ui.bottone("Cambia", () => modulo("Cambia email", {
        nota: "Ti mandiamo un link al nuovo indirizzo: l'email cambia solo quando lo apri.",
        campi: [ui.campo({ tipo: "email", etichetta: "Nuova email", segnaposto: "nome@esempio.it", autocomplete: "email" })],
        testo: "Manda il link",
        invia: async (chiudi) => {
          const email = document.querySelector(".imp-foglio input").value.trim();
          const r = await chiama("/api/mia-email", { json: { email } });
          if (!r.ok) return r.errore;
          chiudi();
          ultime.delete("/api/whoami");
          if (r.dati.in_attesa) { notaEmail.textContent = r.dati.messaggio; notaEmail.hidden = false; } else { avviso("Email aggiornata."); mostra("account", false, true); }
          return null;
        },
      }))));

    righe.push(a.ha_password
      ? ui.riga("Password", null, ui.bottone("Cambia", cambiaPassword))
      : ui.riga("Password", "Entri con Google. Creane una per entrare anche con l'email.", ui.bottone("Crea", async () => {
        const r = await chiama("/api/crea-password", { json: {} });
        avviso(r.ok ? r.dati.messaggio : r.errore);
      })));

    if (a.google) {
      righe.push(ui.riga("Google", "Collegato", a.ha_password ? ui.bottone("Scollega", async () => {
        const r = await chiama("/api/scollega-google", { json: {} });
        if (!r.ok) return avviso(r.errore);
        avviso("Google scollegato.");
        ultime.delete("/api/whoami");
        mostra("account", false, true);
      }) : null));
    } else if (a.google_attivo) {
      righe.push(ui.riga("Google", "Entra con un tocco", h("a", { class: "imp-btn", href: "/auth/google?collega=1" }, "Collega")));
    }
    return righe;
  }

  function cambiaPassword() {
    const attuale = ui.campo({ tipo: "password", etichetta: "Password attuale", autocomplete: "current-password" });
    const nuova = ui.campo({ tipo: "password", etichetta: "Nuova password", segnaposto: "Almeno 8 caratteri", autocomplete: "new-password" });
    modulo("Cambia password", {
      campi: [attuale, nuova, h("a", { class: "imp-nota", href: "/password-dimenticata" }, "Non ricordi quella attuale?")],
      testo: "Cambia",
      invia: async (chiudi) => {
        const r = await chiama("/api/cambia-password", { json: { attuale: attuale.input.value, nuova: nuova.input.value } });
        if (!r.ok) return r.errore;
        chiudi();
        avviso("Password cambiata.");
        return null;
      },
    });
  }

  function eliminaAccount() {
    const password = account.ha_password ? ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" }) : null;
    const parola = ui.campo({ etichetta: "Scrivi ELIMINA per confermare" });
    modulo("Eliminare l'account?", {
      nota: "Spariscono per sempre chat, progetti, memoria e impostazioni. Non si può annullare. Se vuoi una copia, prima usa «Scarica i miei dati» in Privacy e sicurezza.",
      campi: [password, parola].filter(Boolean),
      testo: "Elimina per sempre",
      variante: "pericolo",
      invia: async () => {
        const r = await chiama("/api/elimina-account", { json: { password: password ? password.input.value : "", conferma: parola.input.value } });
        if (!r.ok) return r.errore;
        window.svuotaCacheJack?.();
        location.href = "/?ok=account-eliminato";
        return null;
      },
    });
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

  // ================================================================ Aspetto (salvato su questo dispositivo)
  let aspetto = caricaAspetto();
  let sincronizzaAspetto = () => {};
  function cambiaAspetto(modifica) {
    Object.assign(aspetto, modifica);
    applicaAspetto(aspetto);
    salvaAspetto(aspetto);
    segnalaSalvato();
    sincronizzaAspetto();
  }
  window.addEventListener("jack-aspetto-esterno", () => { aspetto = caricaAspetto(); sincronizzaAspetto(); });

  // Fila di tondi colorati. colori: [[id, nome, chiaro, scuro]]. Il colore mostrato segue il tema attuale.
  function tondi(colori, chiave, etichetta, colorePer) {
    const fila = h("div", { class: "imp-tondi", role: "radiogroup", "aria-label": etichetta });
    const bottoni = colori.map(([id, nome]) => h("button", {
      type: "button", role: "radio", class: "imp-tondo", title: nome, "aria-label": nome, dataset: { id },
      html: IC.spunta, onclick: () => cambiaAspetto({ [chiave]: id }),
    }));
    fila.append(...bottoni);
    fila.aggiorna = () => {
      const scuro = document.documentElement.dataset.tema === "scuro";
      for (const b of bottoni) {
        const c = colorePer(b.dataset.id, scuro);
        b.style.setProperty("--c", c);
        b.style.setProperty("--su", luminanza(c) > 0.4 ? "#111" : "#fff");
        const si = aspetto[chiave] === b.dataset.id;
        b.classList.toggle("scelto", si);
        b.setAttribute("aria-checked", String(si));
      }
    };
    return fila;
  }

  function sezioneAspetto(el, viva) {
    const colApp = (id, scuro) => { const c = COLORI_APP.find((x) => x[0] === id); return scuro ? c[3] : c[2]; };
    const colMsg = (id, scuro) => {
      if (id === "grigio") return scuro ? "#2c2c2c" : "#f1f1f0";
      const c = COLORI_MESSAGGI.find((x) => x[0] === id);
      return scuro ? c[3] : c[2];
    };
    const tema = ui.segmenti([["chiaro", "Chiaro"], ["scuro", "Scuro"], ["auto", "Automatico"]], aspetto.tema, (v) => cambiaAspetto({ tema: v }), "Tema");
    const app = tondi(COLORI_APP, "app", "Colore dell'app", colApp);
    const messaggi = tondi(COLORI_MESSAGGI, "messaggi", "Colore dei miei messaggi", colMsg);
    const testo = ui.segmenti(DIMENSIONI_TESTO.map(([id, nome]) => [id, nome]), aspetto.testo, (v) => cambiaAspetto({ testo: v }), "Dimensione del testo");
    const anteprima = h("div", { class: "imp-anteprima", "aria-hidden": "true" },
      h("div", { class: "imp-anteprima-tu" }, "Mi consigli un libro per l'estate?"),
      h("div", { class: "imp-anteprima-jack" }, "Certo! Ti propongo tre titoli, uno per ogni umore. ", h("a", {}, "Vedi di più")));

    const leggero = !!window.JACK_DISPOSITIVO_LEGGERO;
    const animazioni = ui.interruttore("Riduci le animazioni", leggero ? "Già ridotte: questo dispositivo è più lento, così Jack resta fluido." : "Niente comparse e dissolvenze: tutto appare subito.",
      leggero || aspetto.animazioni === "off", (v) => { if (leggero) return false; cambiaAspetto({ animazioni: v ? "off" : "on" }); return true; });
    if (leggero) animazioni.querySelector("input").disabled = true;
    sincronizzaAspetto = () => {
      if (!leggero) animazioni.querySelector("input").checked = aspetto.animazioni === "off";
      tema.imposta(aspetto.tema);
      testo.imposta(aspetto.testo);
      app.aggiorna();
      messaggi.aggiorna();
    };
    el.append(
      ui.gruppo(null, [ui.colonna(null, null, anteprima)]),
      ui.gruppo("Tema", [ui.colonna(null, null, tema)], "Automatico segue il chiaro o scuro del telefono o del computer."),
      ui.gruppo("Colori", [
        ui.colonna("Colore dell'app", "Pulsanti, link e interruttori.", app),
        ui.colonna("Colore dei miei messaggi", "Il fumetto dei messaggi che mandi.", messaggi),
      ]),
      ui.gruppo("Testo", [ui.colonna(null, null, testo)]),
      ui.gruppo("Movimento", [animazioni]),
      rigaIconaApp(viva),
      h("div", { class: "imp-azioni" }, ui.bottone("Ripristina", () => cambiaAspetto({ tema: "auto", app: "blu", messaggi: "grigio", testo: "normale", animazioni: "on" }), "testo")),
      h("p", { class: "imp-versione" }, "L'aspetto vale solo su questo dispositivo."));
    sincronizzaAspetto();
  }

  // Icona dell'app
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
    const mini = h("span", { class: "imp-icona-mini" });
    const nome = h("span", { class: "imp-descr" }, "Atomo");
    let attuale = "atomo";
    const mostraIcona = async (id) => {
      attuale = id;
      const icone = await caricaIcone();
      const ic = icone && (icone.find((i) => i.id === id) || icone[0]);
      if (ic) { mini.innerHTML = ic.svg; nome.textContent = ic.nome; }
    };
    preferenze.carica().then((p) => { if (viva()) mostraIcona((p && p.icona_app) || "atomo"); });

    async function raccolta() {
      const icone = await caricaIcone();
      if (!icone) return avviso("Non riesco a caricare le icone: riprova.");
      let scelta = attuale;
      const applica = h("button", { type: "button", class: "imp-btn imp-btn-primario", disabled: true }, "Applica");
      const bottoni = icone.map((ic) => h("button", {
        type: "button", class: "imp-icona-app", dataset: { icona: ic.id }, title: ic.nome,
        onclick: () => { scelta = ic.id; segna(); },
      }, h("span", { class: "icona-app", html: ic.svg }), ic.nome));
      const segna = () => {
        for (const b of bottoni) b.classList.toggle("scelta", b.dataset.icona === scelta);
        applica.disabled = scelta === attuale;
      };
      const chiudi = foglio("Icona dell'app",
        h("p", { class: "imp-nota" }, "Scegli e premi Applica: la nuova icona compare sulla schermata Home quando esci dall'app."),
        h("div", { class: "imp-icone-app" }, bottoni),
        h("div", { class: "imp-azioni" }, applica));
      applica.addEventListener("click", async () => {
        applica.disabled = true;
        const prima = attuale;
        window.applicaIconaApp?.(scelta);
        if (await preferenze.salva({ icona_app: scelta })) { mostraIcona(scelta); chiudi(); avviso("Icona applicata."); }
        else { window.applicaIconaApp?.(prima); applica.disabled = false; }
      });
      segna();
    }
    const sezione = ui.gruppo("Icona", [ui.tocca("Icona dell'app", null, raccolta, { prima: mini })]);
    sezione.querySelector(".imp-testo").append(nome);
    // Con una sola icona non c'e' niente da scegliere: la riga compare quando ce n'e' piu' di una.
    sezione.hidden = true;
    caricaIcone().then((icone) => { sezione.hidden = !(icone && icone.length > 1); });
    return sezione;
  }

  // ================================================================ Personalizzazione
  const USI = [["studio", "Studio"], ["lavoro", "Lavoro"], ["scrittura", "Scrittura"], ["programmazione", "Programmazione"], ["quotidiano", "Tutti i giorni"]];

  function sezionePersonalizza(el, viva) {
    conDati(el, viva, () => preferenze.carica(), (d) => {
      el.append(
        ui.gruppo("Risposte", [
          ui.colonna("Lunghezza", null, ui.segmenti([["breve", "Brevi"], ["equilibrato", "Giuste"], ["dettagliato", "Dettagliate"]], d.stile_risposte, pref("stile_risposte"), "Lunghezza delle risposte")),
          ui.colonna("Tono", null, ui.segmenti([["", "Naturale"], ["amichevole", "Amichevole"], ["formale", "Formale"]], d.tono || "", pref("tono"), "Tono")),
          ui.riga("Lingua", "Quella in cui ti risponde Jack.", sceltaLingua(d.lingua || "")),
        ]),
        ui.gruppo("A cosa ti serve Jack", [ui.colonna(null, null, ui.pillole(USI, d.usi, pref("usi")))], "Jack ne tiene conto negli esempi e nei consigli."),
        ui.gruppo("Istruzioni per Jack", [
          ui.colonna(null, null, ui.campo({ righe: 5, max: 1500, valore: d.istruzioni_personali, segnaposto: "Es. Sono uno studente di medicina: spiegami con esempi pratici.", salva: pref("istruzioni_personali") })),
        ], "Valgono in tutte le chat, su tutti i tuoi dispositivi."));
    });
  }

  const LINGUE = [["", "Come scrivo io"], ["it", "Italiano"], ["en", "English"], ["es", "Español"], ["fr", "Français"], ["de", "Deutsch"], ["pt", "Português"]];
  function sceltaLingua(valore) {
    const sel = h("select", { class: "imp-input imp-select", "aria-label": "Lingua delle risposte" },
      LINGUE.map(([v, nome]) => h("option", { value: v, selected: v === valore }, nome)));
    let prima = valore;
    sel.addEventListener("change", async () => {
      if (await preferenze.salva({ lingua: sel.value })) prima = sel.value; else sel.value = prima;
    });
    return sel;
  }

  // ================================================================ Voce
  let lettoreProva = null;
  async function prova(voce) {
    lettoreProva = lettoreProva || new Audio();
    lettoreProva.pause();
    lettoreProva.src = `/static/voci/${voce}.mp3?v=2`;
    try { await lettoreProva.play(); } catch { /* toccata un'altra voce nel frattempo */ }
  }

  function sezioneVoce(el, viva) {
    conDati(el, viva, async () => {
      const [d, v] = await Promise.all([preferenze.carica(), leggiSubito("/api/voce/voci")]);
      return d ? { d, voci: v.ok ? v.dati.voci : [] } : null;
    }, ({ d, voci }) => {
      const righe = voci.map((v) => {
        const riga = h("div", { class: "imp-riga imp-scelta-riga imp-voce-carta", role: "radio", tabindex: "0", dataset: { voce: v.id } },
          h("button", { type: "button", class: "imp-voce-prova", "aria-label": "Ascolta " + v.nome, onclick: (e) => { e.stopPropagation(); prova(v.id); } }, "▶"),
          ui.testo(v.nome, v.descr),
          h("span", { class: "imp-spunta", html: IC.spunta }));
        const scegli = async () => {
          segna(v.id);
          prova(v.id);
          if (await preferenze.salva({ voce: v.id })) d.voce = v.id; else segna(d.voce);
        };
        riga.addEventListener("click", scegli);
        riga.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); scegli(); } });
        return riga;
      });
      const segna = (id) => { for (const r of righe) { const si = r.dataset.voce === id; r.classList.toggle("scelta", si); r.setAttribute("aria-checked", String(si)); } };
      segna(d.voce);
      el.append(
        ui.gruppo("Come parla", [
          ui.colonna("Velocità", null, ui.segmenti([["lenta", "Piano"], ["normale", "Normale"], ["veloce", "Veloce"]], d.velocita_voce || "normale", pref("velocita_voce"), "Velocità della voce")),
          ui.interruttore("Interrompimi parlando", "Se parli mentre Jack legge, si ferma e ti ascolta.",
            localStorage.getItem("jack_voce_interrompi") === "1", (v) => { localStorage.setItem("jack_voce_interrompi", v ? "1" : "0"); segnalaSalvato(); }),
          ui.interruttore("«Ehi Jack»", "Sul computer, con Jack aperto: dillo e parte la conversazione a voce.",
            localStorage.getItem("jack_voce_chiama") === "1", (v) => {
              localStorage.setItem("jack_voce_chiama", v ? "1" : "0");
              window.dispatchEvent(new Event("jack-voce-opzioni"));
              segnalaSalvato();
            }),
        ], "Questi due interruttori valgono solo su questo dispositivo."),
        h("section", { class: "imp-gruppo" }, h("h4", { class: "imp-gruppo-titolo" }, "Voce di Jack"),
          righe.length ? h("div", { class: "imp-voci", role: "radiogroup", "aria-label": "Voce di Jack" }, righe)
            : h("p", { class: "imp-vuoto" }, "Voci non disponibili al momento."),
          h("p", { class: "imp-nota" }, "Tocca ▶ per sentirla.")));
    });
  }

  // ================================================================ Memoria
  function sezioneMemoria(el, viva) {
    const scheda = h("div", { class: "imp-scheda" }, ui.caricamento());
    const btnCancella = ui.bottone("Cancella tutta la memoria", async () => {
      const ok = await modalePassword({
        titolo: "Cancellare tutta la memoria?",
        testo: "Jack dimenticherà tutto quello che sa di te.",
        azione: async (password) => { const r = await chiama("/api/memoria/cancella-tutto", { json: { password } }); return r.ok ? null : r.errore; },
      });
      if (ok) { avviso("Memoria cancellata."); ultime.delete("/api/memoria"); carica(); }
    }, "pericolo", { hidden: true });

    async function carica() {
      const prima = ultime.get("/api/memoria");
      if (prima) disegna(prima);
      const r = await leggi("/api/memoria");
      if (viva()) disegna(r);
    }
    function disegna(r) {
      if (!r.ok) return scheda.replaceChildren(ui.errore(r.errore, carica));
      const fatti = r.dati.fatti || [];
      btnCancella.hidden = !fatti.length;
      scheda.replaceChildren(fatti.length
        ? h("ul", { class: "imp-elenco" }, fatti.map((f) => h("li", {}, h("span", { class: "imp-ricordo", title: "Tocca per correggere", onclick: (e) => correggi(e.currentTarget, f) }, f.testo),
          h("button", {
            type: "button", class: "imp-x", title: "Dimentica", "aria-label": "Dimentica: " + f.testo, html: IC.chiudi,
            onclick: async (e) => {
              const li = e.currentTarget.closest("li");
              li.style.opacity = "0.4";
              const x = await chiama(`/api/memoria/${encodeURIComponent(f.id)}`, { method: "DELETE" });
              if (!x.ok) { li.style.opacity = ""; return avviso(x.errore); }
              li.remove();
              ultime.delete("/api/memoria");
              if (!scheda.querySelector("li")) carica();
            },
          }))))
        : h("p", { class: "imp-vuoto" }, "Jack non ricorda ancora nulla di te. Puoi dirgli «ricordati che…»."));
    }

    // Tocca un ricordo per correggerlo: Invio salva, Esc annulla.
    function correggi(span, f) {
      if (span.querySelector("input")) return;
      const input = h("input", { class: "imp-input", value: f.testo, maxlength: "300", "aria-label": "Correggi il ricordo" });
      span.replaceChildren(input);
      input.focus();
      input.select();
      let fatto = false;
      const fine = async (salva) => {
        if (fatto) return;
        fatto = true;
        const testo = input.value.trim();
        if (!salva || !testo || testo === f.testo) return span.replaceChildren(f.testo);
        const r = await chiama(`/api/memoria/${encodeURIComponent(f.id)}`, { method: "PATCH", json: { testo } });
        if (!r.ok) { avviso(r.errore); return span.replaceChildren(f.testo); }
        segnalaSalvato();
        ultime.delete("/api/memoria");
        carica();
      };
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); fine(true); }
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); fine(false); }
      });
      input.addEventListener("blur", () => fine(true));
    }

    conDati(el, viva, () => preferenze.carica(), (d) => {
      el.append(
        ui.gruppo(null, [
          ui.interruttore("Ricorda tra una chat e l'altra", "Si segna le cose importanti che gli dici.", d.memoria, pref("memoria")),
          ui.interruttore("Rileggi le chat passate", "Può cercare nelle conversazioni di prima, mai in quelle protette dal PIN.", d.cerca_chat, pref("cerca_chat")),
        ]),
        h("section", { class: "imp-gruppo" }, h("h4", { class: "imp-gruppo-titolo" }, "Cosa ricorda di te"), scheda,
          h("p", { class: "imp-nota" }, "Tocca un ricordo per correggerlo, la × per fargliela dimenticare.")),
        nuovoRicordo(carica),
        h("div", { class: "imp-azioni" }, btnCancella));
      carica();
    });
  }

  // Un ricordo scritto a mano: Jack lo usa come quelli che si segna da solo.
  function nuovoRicordo(ricarica) {
    const input = h("input", { class: "imp-input", placeholder: "es. Lavoro come grafico", maxlength: "300" });
    const errore = h("p", { class: "imp-errore", hidden: true });
    const aggiungi = async () => {
      const testo = input.value.trim();
      if (!testo) return input.focus();
      errore.hidden = true;
      const r = await chiama("/api/memoria", { json: { testo } });
      if (!r.ok) { errore.textContent = r.errore; errore.hidden = false; return; }
      input.value = "";
      segnalaSalvato();
      ultime.delete("/api/memoria");
      ricarica();
    };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); aggiungi(); } });
    return ui.gruppo("Aggiungi un ricordo", [ui.colonna(null, null, h("div", { class: "imp-in-linea" }, input, ui.bottone("Aggiungi", aggiungi)), errore)],
      "Scrivi una cosa di te che Jack deve sapere sempre.");
  }

  // ================================================================ Chat
  // Archiviate (si riprendono o si eliminano) e link pubblici attivi (si copiano o si revocano).
  function sezioneChat(el, viva) {
    const quando = (iso) => (iso ? new Date(iso).toLocaleDateString("it-IT", { day: "numeric", month: "long", year: "numeric" }) : "");
    const archiviate = h("div", {}, ui.caricamento());
    const condivise = h("div", {}, ui.caricamento());
    const revocaTutti = ui.tocca("Revoca tutti i link", "Chi li ha ricevuti non vedrà più le chat.", async () => {
      if (!(await confermaDecidi("Tutti i link pubblici smetteranno di funzionare. Le chat restano tue.", { titolo: "Revocare tutti i link?" }))) return;
      const r = await chiama("/api/condivisioni", { method: "DELETE" });
      if (!r.ok) return avviso(r.errore);
      avviso(r.dati.revocati === 1 ? "Link revocato." : `Link revocati: ${r.dati.revocati}.`);
      disegnaCondivise();
    }, { pericolo: true });
    revocaTutti.hidden = true;

    function disegnaArchiviate() {
      const elenco = conversazioni.filter((c) => c.archived && !c.nascosta);
      archiviate.replaceChildren(elenco.length
        ? h("ul", { class: "imp-elenco" }, elenco.map((c) => h("li", {},
          h("span", { class: "imp-voce-chat" }, h("span", { class: "imp-titolo" }, c.title || "Chat senza titolo"), h("span", { class: "imp-descr" }, quando(c.updated_at))),
          ui.bottone("Riprendi", async () => {
            if (!(await archiviaConversazione(c, false))) return;
            disegnaArchiviate();
            chiudi();
            setTimeout(() => apriConversazione(c.id), 200);
          }),
          h("button", {
            type: "button", class: "imp-x", title: "Elimina", "aria-label": "Elimina: " + (c.title || "chat"), html: IC.cestino,
            onclick: async () => {
              if (!(await confermaDecidi("Eliminare questa chat archiviata? Non si può annullare.", { titolo: "Eliminare la chat?" }))) return;
              const r = await chiama(`/api/conversations/${c.id}`, { method: "DELETE" });
              if (!r.ok) return avviso(r.errore);
              conversazioni = conversazioni.filter((x) => x.id !== c.id);
              disegnaArchiviate();
            },
          }))))
        : h("p", { class: "imp-vuoto" }, "Nessuna chat archiviata. Dal menu ⋯ di una chat scegli «Archivia»."));
    }

    async function disegnaCondivise() {
      const r = await chiama("/api/condivisioni");
      if (!viva()) return;
      if (!r.ok) return condivise.replaceChildren(ui.errore(r.errore, disegnaCondivise));
      const elenco = r.dati.condivisioni;
      revocaTutti.hidden = elenco.length < 2;
      condivise.replaceChildren(elenco.length
        ? h("ul", { class: "imp-elenco" }, elenco.map((v) => h("li", {},
          h("span", { class: "imp-voce-chat" }, h("span", { class: "imp-titolo" }, v.titolo),
            h("span", { class: "imp-descr" }, v.attivo ? "Visibile a chi ha il link" : "Bloccata col PIN: nessuno la vede")),
          ui.bottone("Copia", async () => {
            try { await navigator.clipboard.writeText(v.url); avviso("Link copiato."); } catch { avviso(v.url, 9000); }
          }),
          h("button", {
            type: "button", class: "imp-x", title: "Revoca il link", "aria-label": "Revoca il link: " + v.titolo, html: IC.chiudi,
            onclick: async () => {
              const x = await chiama(`/api/conversations/${v.conv_id}/condividi`, { method: "DELETE" });
              if (!x.ok) return avviso(x.errore);
              avviso("Link revocato.");
              disegnaCondivise();
            },
          }))))
        : h("p", { class: "imp-vuoto" }, "Nessun link attivo. Dal menu ⋯ di una chat scegli «Condividi»."));
    }

    const archiviaTutte = ui.tocca("Archivia tutte le chat", "Le togli dall'elenco senza cancellarle. I progetti restano dove sono.", async () => {
      if (!(await confermaDecidi("Tutte le chat fuori dai progetti andranno in archivio. Puoi riprenderle quando vuoi.", { titolo: "Archiviare tutte le chat?" }))) return;
      const r = await chiama("/api/archivia-tutte", { json: {} });
      if (!r.ok) return avviso(r.errore);
      await caricaElencoConversazioni();
      renderizzaConversazioni();
      if (!conversazioni.some((c) => c.id === conversazioneAttivaId && !c.archived)) { conversazioneAttivaId = null; await apriLaPrimaDisponibile(); }
      avviso(r.dati.archiviate ? `Chat archiviate: ${r.dati.archiviate}.` : "Non c'era niente da archiviare.");
      if (viva()) disegnaArchiviate();
    });

    el.append(
      h("section", { class: "imp-gruppo" }, h("h4", { class: "imp-gruppo-titolo" }, "Chat archiviate"), h("div", { class: "imp-scheda" }, archiviate),
        h("p", { class: "imp-nota" }, "Restano intere e Jack può ancora rileggerle. «Riprendi» la rimette nell'elenco.")),
      h("section", { class: "imp-gruppo" }, h("h4", { class: "imp-gruppo-titolo" }, "Link condivisi"), h("div", { class: "imp-scheda" }, condivise, revocaTutti),
        h("p", { class: "imp-nota" }, "Chi ha il link vede la chat in sola lettura. Revocandolo smette di funzionare.")),
      ui.gruppo("Scrittura", [
        ui.interruttore("Invio manda il messaggio", "Spento, Invio va a capo e si manda con Ctrl+Invio (⌘+Invio sul Mac). Sul telefono si manda sempre col pulsante.",
          localStorage.getItem("jack_invio_manda") !== "0", (v) => { localStorage.setItem("jack_invio_manda", v ? "1" : "0"); segnalaSalvato(); return true; }),
      ], "Vale solo su questo dispositivo."),
      ui.gruppo(null, [archiviaTutte]));
    disegnaArchiviate();
    caricaElencoConversazioni().then(() => { if (viva()) disegnaArchiviate(); });
    disegnaCondivise();
  }

  // ================================================================ Funzioni
  function sezioneFunzioni(el, viva) {
    conDati(el, viva, () => preferenze.carica(), (d) => {
      const siti = h("div", { class: "imp-etichette" });
      const disegnaSiti = () => {
        const elenco = preferenze.dati.siti_consentiti || [];
        siti.replaceChildren(...(elenco.length ? elenco.map((s) => h("span", { class: "imp-etichetta-sito" }, s,
          h("button", {
            type: "button", "aria-label": "Togli " + s, html: IC.chiudi,
            onclick: async () => { if (await preferenze.salva({ siti_consentiti: elenco.filter((x) => x !== s) })) disegnaSiti(); },
          }))) : [h("span", { class: "imp-descr" }, "Nessun limite: Jack può leggere qualsiasi sito.")]));
      };
      const input = h("input", { class: "imp-input", placeholder: "es. wikipedia.org", autocapitalize: "off", spellcheck: "false" });
      const errore = h("p", { class: "imp-errore", hidden: true });
      const aggiungi = async () => {
        const sito = input.value.trim();
        if (!sito) return;
        errore.hidden = true;
        const r = await chiama("/api/preferenze", { method: "PATCH", json: { siti_consentiti: [...(preferenze.dati.siti_consentiti || []), sito] } });
        if (!r.ok) { errore.textContent = r.errore; errore.hidden = false; return; }
        preferenze.dati = r.dati.preferenze;
        input.value = "";
        segnalaSalvato();
        disegnaSiti();
      };
      input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); aggiungi(); } });
      disegnaSiti();
      el.append(
        ui.gruppo("Cosa può fare Jack", [
          ui.interruttore("Cerca su Internet", "Notizie, prezzi e informazioni aggiornate, con le fonti.", d.ricerca_web, pref("ricerca_web")),
          ui.interruttore("Leggi i link", "Apre le pagine e i PDF che gli mandi.", d.leggi_link, pref("leggi_link")),
          ui.interruttore("Immagini e video", "Li crea quando glielo chiedi.", d.immagini_video, pref("immagini_video")),
        ], "Una funzione spenta non si usa nemmeno se gliela chiedi."),
        ui.gruppo("Siti consentiti", [
          ui.colonna(null, null, h("div", { class: "imp-in-linea" }, input, ui.bottone("Aggiungi", aggiungi)), errore, siti),
        ], "Se ne aggiungi, Jack legge solo quei siti."));
    });
  }

  // ================================================================ Notifiche
  const LINK_APK = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-android/app-debug.apk";
  const CH_PAUSA = "jack_pausa";
  let secondiAttivi = 0;

  function sezioneNotifiche(el, viva) {
    const A = window.JackAvvisi;
    const avvisi = h("div");
    const pausa = ui.gruppo("Pause", [ui.colonna("Ricordami di fare una pausa", "Un piccolo avviso per staccare gli occhi dallo schermo.",
      ui.segmenti([["0", "Mai"], ["30", "30 min"], ["60", "1 ora"], ["90", "90 min"]], localStorage.getItem(CH_PAUSA) || "0",
        (v) => { localStorage.setItem(CH_PAUSA, v); secondiAttivi = 0; segnalaSalvato(); }, "Promemoria pausa"))]);
    const programmati = h("div", {}, ui.caricamento());
    el.append(avvisi, ui.gruppo("In programma", [programmati], "Per crearne uno basta chiederlo a Jack: «ricordami domani alle 9 di chiamare Luca»."), pausa);

    const RIPETI = { giorno: "ogni giorno", settimana: "ogni settimana", lavorativi: "dal lunedì al venerdì" };
    const quandoProm = (iso) => new Date(iso).toLocaleString("it-IT", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    const disegnaProgrammati = async () => {
      const r = await chiama("/api/promemoria");
      if (!viva()) return;
      if (!r.ok) return programmati.replaceChildren(ui.errore(r.errore, disegnaProgrammati));
      const elenco = r.dati.promemoria;
      programmati.replaceChildren(elenco.length
        ? h("ul", { class: "imp-elenco" }, elenco.map((p) => h("li", {},
          h("span", { class: "imp-voce-chat" }, h("span", { class: "imp-titolo" }, p.testo),
            h("span", { class: "imp-descr" }, (p.attivita ? "Lo fa Jack · " : "") + quandoProm(p.quando) + (p.ripeti ? " · " + RIPETI[p.ripeti] : ""))),
          h("button", {
            type: "button", class: "imp-x", title: "Elimina", "aria-label": "Elimina: " + p.testo, html: IC.chiudi,
            onclick: async (e) => {
              const li = e.currentTarget.closest("li");
              li.style.opacity = "0.4";
              const x = await chiama(`/api/promemoria/${encodeURIComponent(p.id)}`, { method: "DELETE" });
              if (!x.ok) { li.style.opacity = ""; return avviso(x.errore); }
              disegnaProgrammati();
              window.JackAvvisi?.programma?.();
            },
          }))))
        : h("p", { class: "imp-vuoto" }, "Nessun promemoria in programma."));
    };
    disegnaProgrammati();

    const disegna = async () => {
      const stato = await A.stato();
      if (!viva()) return;
      const metti = (...righe) => avvisi.replaceChildren(ui.gruppo("Avvisi", righe));
      if (stato === "vecchia") return metti(ui.riga("Aggiorna l'app per le notifiche", "Disinstalla Jack dal telefono e installa la versione nuova.", h("a", { class: "imp-btn imp-btn-primario", href: LINK_APK }, "Scarica")));
      if (stato === "no") return metti(ui.riga("Questo browser non supporta le notifiche", "Usa Chrome, Edge o l'app di Jack."));
      if (stato === "bloccate") {
        return metti(ui.riga("Le notifiche sono bloccate", A.nellApp()
          ? "Sul telefono: Impostazioni › App › Jack › Notifiche, poi torna qui."
          : "Clicca il lucchetto accanto all'indirizzo, metti Notifiche su Consenti e ricarica.", ui.bottone("Ho fatto", disegna)));
      }
      const permesso = async () => {
        const ok = await A.chiedi();
        if (!ok) { avviso("Permesso negato."); setTimeout(disegna, 0); }
        return ok;
      };
      const risposte = ui.interruttore("Quando Jack risponde", "Se intanto sei in un'altra app o scheda.",
        stato === "si" && localStorage.getItem(A.CH_RISPOSTE) === "1", async (v) => {
          if (v && !(await permesso())) return false;
          localStorage.setItem(A.CH_RISPOSTE, v ? "1" : "0");
          segnalaSalvato();
          return true;
        });
      const promemoria = h("div");
      const provaBtn = ui.riga("Notifica di prova", null, ui.bottone("Manda", async () => {
        if (!(await permesso())) return;
        if (!(await A.mostra("Jack", "Le notifiche funzionano."))) avviso("La notifica non è partita.");
      }));
      metti(risposte, promemoria, provaBtn);
      const spiega = "Quando gli chiedi di ricordarti qualcosa, anche a Jack chiuso.";
      if (A.nellApp()) {
        promemoria.replaceWith(ui.interruttore("Promemoria", spiega, stato === "si" && localStorage.getItem(A.CH_PROMEMORIA) === "1", async (v) => {
          if (v && !(await permesso())) return false;
          localStorage.setItem(A.CH_PROMEMORIA, v ? "1" : "0");
          await A.programma();
          segnalaSalvato();
          return true;
        }));
        return;
      }
      if (!("serviceWorker" in navigator && "PushManager" in window)) return promemoria.replaceWith(ui.riga("Promemoria", "Non supportati da questo browser."));
      const r = await leggi("/api/push/stato");
      if (!viva()) return;
      if (!r.ok || !r.dati.disponibile) return promemoria.replaceWith(ui.riga("Promemoria", "Non ancora disponibili."));
      let iscritto = false;
      try {
        const reg = await navigator.serviceWorker.ready;
        iscritto = !!(await reg.pushManager.getSubscription()) && stato === "si";
      } catch { /* resta spento */ }
      if (viva()) promemoria.replaceWith(ui.interruttore("Promemoria", spiega, iscritto, (v) => (v ? attivaPush(r.dati.chiave_pubblica) : disattivaPush())));
    };
    disegna();
  }

  function base64UrlABuffer(b64) {
    const base64 = (b64 + "=".repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
    return Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  }
  async function attivaPush(chiave) {
    try {
      if ((await Notification.requestPermission()) !== "granted") { avviso("Permesso negato: puoi cambiarlo dalle impostazioni del browser."); return false; }
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: base64UrlABuffer(chiave) });
      const r = await chiama("/api/push/sottoscrivi", { json: sub.toJSON() });
      if (!r.ok) { try { await sub.unsubscribe(); } catch { /* gia' annullata */ } avviso(r.errore); return false; }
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
      if (sub) { await chiama("/api/push/annulla", { json: { endpoint: sub.endpoint } }); await sub.unsubscribe(); }
    } catch { /* il server la togliera' da solo alla prima consegna fallita */ }
    segnalaSalvato();
    return true;
  }

  window.notificaRisposta = function (testo) {
    window.JackAvvisi.programma(); // nella risposta puo' essere nato un promemoria
    if (localStorage.getItem(window.JackAvvisi.CH_RISPOSTE) !== "1" || !document.hidden) return;
    window.JackAvvisi.mostra("Jack ha risposto", window.markdownInTesto(testo || "").replace(/\s+/g, " ").trim().slice(0, 120));
  };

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

  // ================================================================ Privacy e sicurezza
  let promptInstalla = null;
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); promptInstalla = e; });
  window.addEventListener("appinstalled", () => (promptInstalla = null));

  function sezionePrivacy(el, viva) {
    const btnPin = ui.bottone(statoPin.impostato ? "Cambia" : "Imposta", async () => {
      await impostaOCambiaPin();
      btnPin.textContent = statoPin.impostato ? "Cambia" : "Imposta";
    });
    caricaAccount().then((a) => {
      if (!viva()) return;
      el.prepend(ui.gruppo("Sicurezza", [
        duePassaggi(a || {}),
        ui.riga("PIN per chat e progetti", "Protegge quelli che blocchi, su tutti i dispositivi.", btnPin),
      ]));
    });
    el.append(gruppoDispositivi(viva), gruppoDati(), gruppoApp());
  }

  // Verifica in due passaggi: oltre alla password, il codice di un'app come Google Authenticator.
  function duePassaggi(a) {
    const tasto = ui.bottone("…", () => {});
    let acceso = false;
    const segna = (si) => { acceso = si; tasto.textContent = si ? "Spegni" : "Attiva"; };
    leggi("/api/due-passaggi").then((r) => segna(!!(r.ok && r.dati.attivo)));
    const passwordCampo = () => (a.ha_password ? [ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" })] : []);

    async function inizia(password) {
      const r = await chiama("/api/due-passaggi/inizia", { json: { password } });
      if (!r.ok) return r.errore;
      const codice = ui.campo({ etichetta: "Codice a sei cifre", autocomplete: "one-time-code" });
      setTimeout(() => modulo("Verifica in due passaggi", {
        campi: [
          h("p", { class: "imp-nota" }, "Nell'app dei codici (Google Authenticator, Microsoft Authenticator…) aggiungi un account con questa chiave:"),
          h("p", { class: "imp-chiave" }, r.dati.segreto.match(/.{1,4}/g).join(" ")),
          h("a", { class: "imp-nota", href: r.dati.link }, "Sei sul telefono? Tocca qui per aggiungerla da sola"),
          codice,
        ],
        testo: "Conferma",
        invia: async (chiudi) => {
          const x = await chiama("/api/due-passaggi/conferma", { json: { codice: codice.input.value } });
          if (!x.ok) return x.errore;
          chiudi();
          segna(true);
          const fine = foglio("Codici di riserva",
            h("p", { class: "imp-nota" }, "Salvali in un posto sicuro: servono se perdi il telefono. Ognuno vale una volta e non li rivedrai."),
            h("p", { class: "imp-chiave" }, x.dati.recuperi.join("   ")),
            h("div", { class: "imp-azioni" }, ui.bottone("Li ho salvati", () => fine(), "primario")));
          return null;
        },
      }), 0);
      return null;
    }

    tasto.addEventListener("click", () => {
      if (acceso) {
        const pw = passwordCampo();
        const codice = ui.campo({ etichetta: "Codice dall'app", autocomplete: "one-time-code" });
        modulo("Spegnere la verifica?", {
          campi: [...pw, codice], testo: "Spegni", variante: "pericolo",
          invia: async (chiudi) => {
            const r = await chiama("/api/due-passaggi/spegni", { json: { password: pw[0] ? pw[0].input.value : "", codice: codice.input.value } });
            if (!r.ok) return r.errore;
            chiudi();
            segna(false);
            avviso("Verifica in due passaggi spenta.");
            return null;
          },
        });
      } else if (a.ha_password) {
        const pw = passwordCampo();
        modulo("Verifica in due passaggi", {
          nota: "All'accesso, oltre alla password, ti chiederemo il codice del telefono.",
          campi: pw, testo: "Continua",
          invia: async (chiudi) => { const err = await inizia(pw[0].input.value); if (!err) chiudi(); return err; },
        });
      } else {
        inizia("").then((err) => err && avviso(err));
      }
    });
    return ui.riga("Verifica in due passaggi", "All'accesso chiede anche un codice dal telefono.", tasto);
  }

  function gruppoDispositivi(viva) {
    const corpo = h("div", {}, ui.caricamento());
    const quando = (iso) => new Date(iso).toLocaleString("it-IT", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
    const disegna = async () => {
      const r = await leggi("/api/dispositivi");
      if (!viva()) return;
      if (!r.ok) return corpo.replaceChildren(ui.riga("Elenco non disponibile al momento"));
      corpo.replaceChildren(...r.dati.dispositivi.map((d) => ui.riga(d.nome,
        d.questo ? "Questo dispositivo" : "Ultimo uso: " + quando(d.ultimo),
        d.questo ? null : ui.bottone("Scollega", async () => {
          const x = await chiama("/api/dispositivi/" + encodeURIComponent(d.id), { method: "DELETE" });
          if (!x.ok) return avviso(x.errore);
          disegna();
        }))));
    };
    disegna();
    return ui.gruppo("Dove sei collegato", [corpo, ui.tocca("Esci da tutti gli altri dispositivi", null, async () => {
      const x = await chiama("/api/esci-ovunque", { json: {} });
      if (!x.ok) return avviso(x.errore);
      avviso(x.dati.scollegati ? `Scollegati ${x.dati.scollegati} dispositivi.` : "Eri collegato solo qui.");
      disegna();
    }, { pericolo: true })], "Se non riconosci un dispositivo, scollegalo e cambia la password.");
  }

  function gruppoDati() {
    return ui.gruppo("I tuoi dati", [
      ui.riga("Scarica i miei dati", "Account, preferenze, memoria, progetti e chat in un file.",
        h("a", { href: "/api/esporta", class: "imp-btn", download: "" }, "Scarica")),
      ui.riga("Cancella tutte le chat", "I progetti restano. Non si può annullare.", ui.bottone("Cancella", async () => {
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
      }, "pericolo")),
    ], "Non vendiamo i tuoi dati e non li usiamo per la pubblicità.");
  }

  function gruppoApp() {
    const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const locale = ["127.0.0.1", "localhost"].includes(location.hostname);
    const descr = locale ? "Su questo computer Jack si apre dall'icona sul desktop."
      : standalone ? "Stai già usando Jack come app."
        : promptInstalla ? "Avrai l'icona e una finestra tutta sua."
          : /iPhone|iPad/.test(navigator.userAgent) ? "In Safari: Condividi › «Aggiungi alla schermata Home»."
            : "Dal menu del browser scegli «Installa app».";
    const btn = promptInstalla && !standalone && !locale ? ui.bottone("Installa", async (b) => {
      promptInstalla.prompt();
      await promptInstalla.userChoice;
      promptInstalla = null;
      b.remove();
    }, "primario") : null;
    return ui.gruppo("App", [ui.riga("Installa Jack", descr, btn)]);
  }

  // Battito: conta il tempo solo se Jack e' in primo piano e lo stai usando davvero.
  let ultimaMossa = Date.now();
  for (const ev of ["pointerdown", "pointermove", "keydown", "scroll", "touchstart"]) {
    window.addEventListener(ev, () => (ultimaMossa = Date.now()), { passive: true, capture: true });
  }
  async function presenza(secondi) {
    try {
      const r = await fetch("/api/presenza", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ secondi }) });
      if (r.status === 401) location.href = "/"; // dispositivo scollegato da un altro
    } catch { /* senza rete: si riprova al prossimo giro */ }
  }
  presenza(0);
  setInterval(() => { if (!document.hidden && Date.now() - ultimaMossa < 5 * 60000) presenza(60); }, 60000);

  // ================================================================ Abbonamento
  const PIANI = [
    { id: "gratis", nome: "Gratis", prezzo: "0 €", punti: ["Chat con il modello veloce", "Ricerca web e file", "Memoria tra le chat"] },
    { id: "plus", nome: "Plus", prezzo: "20 €/mese", punti: ["Molti più messaggi", "Il modello più bravo", "Ricerca approfondita", "Jack Code"] },
    { id: "pro", nome: "Pro", prezzo: "100 €/mese", punti: ["Il modello migliore", "Ragionamento profondo", "Lavori lunghi in sottofondo", "Jack Code"] },
    { id: "max", nome: "Max", prezzo: "200 €/mese", punti: ["Tutto senza pensieri", "I limiti più alti", "Novità in anteprima", "Jack Code"] },
  ];
  const durata = (s) => {
    const m = Math.round((s || 0) / 60);
    return m < 1 ? "0 min" : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
  };

  function sezioneAbbonamento(el, viva) {
    const uso = h("div", {}, ui.caricamento());
    const piano = (typeof statoAccount !== "undefined" && statoAccount?.piano) || "gratis";
    const nomePiano = PIANI.find((p) => p.id === piano)?.nome || "Gratis";
    el.append(
      h("section", { class: "imp-gruppo" }, h("div", { class: "imp-scheda" }, h("div", { class: "imp-piano" },
        h("div", { class: "imp-testo" }, h("span", { class: "imp-descr" }, "Il tuo piano"), h("span", { class: "imp-piano-nome" }, nomePiano)),
        h("span", { class: "imp-piano-badge" }, "Beta"))),
        h("p", { class: "imp-nota" }, "Per ora Jack è gratis per tutti. I piani a pagamento arriveranno presto.")),
      ui.gruppo("Utilizzo", [uso]),
      h("section", { class: "imp-gruppo" }, h("h4", { class: "imp-gruppo-titolo" }, "Piani"),
        h("div", { class: "imp-piani" }, PIANI.map((p) => h("div", { class: "imp-piano-carta" + (p.id === piano ? " attuale" : "") },
          h("header", {}, h("strong", {}, p.nome), h("span", {}, p.prezzo)),
          h("ul", {}, p.punti.map((x) => h("li", {}, x))),
          h("small", {}, p.id === piano ? "Attivo" : "In arrivo")))),
        h("p", { class: "imp-nota" }, "Prezzi IVA inclusa. Si potrà disdire quando vuoi.")));
    leggi("/api/mio-utilizzo").then((r) => {
      if (!viva()) return;
      if (!r.ok) return uso.replaceChildren(ui.riga("Non disponibile al momento"));
      const u = r.dati.uso;
      const massimo = Math.max(60, ...u.giorni.map((g) => g.secondi));
      const cifra = (nome, valore) => h("div", { class: "imp-cifra" }, h("strong", {}, valore), h("span", {}, nome));
      uso.replaceChildren(
        ui.colonna(null, null, h("div", { class: "imp-cifre" },
          cifra("Messaggi oggi", String(r.dati.messaggi_oggi)), cifra("Tempo oggi", durata(u.oggi)), cifra("Ultimi 7 giorni", durata(u.settimana)))),
        ui.colonna(null, null, h("div", { class: "imp-barre" }, u.giorni.map((g) => h("div", { class: "imp-barra", title: durata(g.secondi) },
          h("i", { style: `height:${Math.round((g.secondi / massimo) * 100)}%` }),
          h("span", {}, new Date(g.data + "T12:00").toLocaleDateString("it-IT", { weekday: "short" })))))));
    });
  }

  // ================================================================ Assistenza
  const DOMANDE = [
    ["Jack si ricorda quello che gli dico?", "Sì, se la Memoria è accesa. In Impostazioni › Memoria vedi tutto e puoi fargli dimenticare quello che vuoi."],
    ["Come proteggo una chat?", "Tieni premuta la chat (o passa il mouse) e scegli «Blocca»: si apre solo col PIN, che imposti in Privacy e sicurezza."],
    ["Come cambio i colori?", "In Aspetto scegli il tema, il colore dell'app e quello dei tuoi messaggi."],
    ["Jack può sbagliare?", "Sì, come tutte le intelligenze artificiali. Sulle cose importanti (salute, soldi, leggi) controlla le fonti che ti indica."],
    ["Ho dimenticato la password", "Nella pagina d'accesso tocca «Password dimenticata?»: ti arriva un link per sceglierne una nuova."],
    ["Come archivio una chat?", "Dal menu ⋯ della chat scegli «Archivia»: sparisce dall'elenco ma resta intera. La ritrovi in Impostazioni › Chat, dove puoi riprenderla."],
    ["Chi vede le chat che condivido?", "Chiunque abbia il link, in sola lettura. In Impostazioni › Chat vedi tutti i link attivi e puoi revocarli quando vuoi."],
    ["Come imposto un promemoria?", "Chiedilo a Jack, per esempio «ricordami venerdì alle 18 di comprare il pane». Li vedi e li cancelli in Impostazioni › Notifiche."],
    ["Jack può rispondermi in un'altra lingua?", "Sì: in Personalizzazione scegli la lingua delle risposte, oppure scrivigli direttamente nella lingua che vuoi."],
    ["Cos'è Jack Code?", "Uno spazio per creare siti, giochi e programmi insieme a Jack: scrive i file e li provi subito nel browser. È compreso dal piano Plus in su."],
    ["Come scarico o cancello i miei dati?", "In Privacy e sicurezza trovi «Scarica i miei dati» e «Cancella tutte le chat». L'account si elimina da Account, in fondo."],
  ];

  function segnalaProblema() {
    let tipo = "problema";
    const tipi = ui.segmenti([["problema", "Qualcosa non va"], ["idea", "Un'idea"], ["altro", "Altro"]], tipo, (v) => { tipo = v; }, "Tipo di segnalazione");
    const testo = ui.campo({ righe: 5, max: 2000, segnaposto: "Racconta cosa è successo o cosa vorresti. Più dettagli ci dai, prima lo sistemiamo." });
    modulo("Scrivici", {
      nota: "Non scrivere password o dati sensibili.",
      campi: [tipi, testo],
      testo: "Manda",
      invia: async (chiudi) => {
        const r = await chiama("/api/segnalazioni", { json: { tipo, testo: testo.input.value, dove: navigator.userAgent.slice(0, 200) } });
        if (!r.ok) return r.errore;
        chiudi();
        avviso("Grazie! La tua segnalazione è arrivata.");
        return null;
      },
    });
  }

  function sezioneAssistenza(el, viva) {
    const contatto = h("div", {}, ui.caricamento());
    el.append(
      ui.gruppo("Domande frequenti", DOMANDE.map(([d, r]) => h("details", { class: "imp-domanda" }, h("summary", {}, d, h("span", { html: IC.freccia })), h("p", {}, r)))),
      ui.gruppo("Serve altro?", [contatto,
        ui.tocca("Segnala un problema o un'idea", "Arriva direttamente a chi sviluppa Jack.", segnalaProblema),
        ui.tocca("Le ultime novità", "Rivedi il giro delle cose nuove.", () => { chiudi(); setTimeout(() => window.rivediNovita?.(), 250); })]),
      ui.gruppo("Documenti", [
        ui.tocca("Informativa privacy", "Quali dati usa Jack, a chi li manda e i tuoi diritti.", () => window.open("/privacy", "_blank", "noopener")),
        ui.tocca("Termini di servizio", "Le regole per usare Jack.", () => window.open("/termini", "_blank", "noopener"))]),
      h("p", { class: "imp-versione" }, "Jack · versione beta"));
    caricaAccount().then((a) => {
      if (!viva()) return;
      const email = a && a.supporto_email;
      if (!email) return contatto.remove();
      contatto.replaceChildren(ui.riga("Email dell'assistenza", "Ti rispondiamo per email, di solito entro un giorno.",
        h("a", { class: "imp-btn", href: `mailto:${email}?subject=${encodeURIComponent("Aiuto con Jack")}` }, "Scrivi")));
    });
  }

  // ================================================================ FINESTRA
  const SEZIONI = [
    { id: "account", titolo: "Account", disegna: sezioneAccount },
    { id: "aspetto", titolo: "Aspetto", disegna: sezioneAspetto },
    { id: "personalizza", titolo: "Personalizzazione", disegna: sezionePersonalizza },
    { id: "voce", titolo: "Voce", disegna: sezioneVoce },
    { id: "chat", titolo: "Chat", disegna: sezioneChat },
    { id: "memoria", titolo: "Memoria", disegna: sezioneMemoria },
    { id: "funzioni", titolo: "Funzioni", disegna: sezioneFunzioni },
    { id: "notifiche", titolo: "Notifiche", disegna: sezioneNotifiche },
    { id: "privacy", titolo: "Privacy e sicurezza", disegna: sezionePrivacy },
    { id: "abbonamento", titolo: "Abbonamento", disegna: sezioneAbbonamento },
    { id: "assistenza", titolo: "Assistenza", disegna: sezioneAssistenza },
  ];
  // Nomi vecchi (link e giri delle novita' di prima).
  const ALIAS = { profilo: "account", internet: "funzioni", dispositivi: "privacy", benessere: "notifiche" };

  const radice = $("imp");
  const nav = $("imp-nav");
  const contenuto = $("imp-contenuto");
  const titoloPagina = $("imp-pagina-titolo");
  const mobile = window.matchMedia("(max-width: 760px)");
  let attuale = null;
  let giro = 0;
  let livelliStoria = 0;
  let chiusuraInCorso = false;

  const vociNav = SEZIONI.map((s) => h("button", { type: "button", class: "imp-voce", dataset: { sezione: s.id }, onclick: () => mostra(s.id, true) },
    h("span", { class: "imp-voce-icona", html: IC[s.id] }),
    h("span", { class: "imp-voce-testo" }, s.titolo),
    h("span", { class: "imp-voce-chevron", html: IC.freccia })));
  nav.append(...vociNav);

  function mostra(id, daUtente, forza) {
    id = ALIAS[id] || id;
    const sez = SEZIONI.find((s) => s.id === id) || SEZIONI[0];
    const stessa = !forza && attuale === sez.id && contenuto.childElementCount;
    attuale = sez.id;
    for (const v of vociNav) {
      const si = v.dataset.sezione === sez.id;
      v.classList.toggle("attiva", si);
      if (si) v.setAttribute("aria-current", "page"); else v.removeAttribute("aria-current");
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
    } else {
      mostra(sezione || attuale || "account", false);
      if (mobile.matches) { radice.classList.add("in-pagina"); spingiStoria(); }
    }
    // Il fuoco va sulla finestra (non su una voce, che resterebbe col contorno acceso).
    const finestra = radice.querySelector(".imp-finestra");
    finestra.tabIndex = -1;
    finestra.focus({ preventScroll: true });
    preferenze.aggiorna();
    leggi("/api/memoria");
    leggi("/api/voce/voci");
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
    if (livelliStoria > 0) { chiusuraInCorso = true; history.go(-livelliStoria); } else chiudiDavvero();
  }

  window.addEventListener("popstate", () => {
    if (radice.hidden) return;
    if (chiusuraInCorso) return chiudiDavvero();
    livelliStoria = Math.max(0, livelliStoria - 1);
    if (mobile.matches && radice.classList.contains("in-pagina") && livelliStoria > 0) { radice.classList.remove("in-pagina"); return; }
    chiudiDavvero();
  });

  $("imp-indietro").addEventListener("click", () => { if (livelliStoria > 1) history.back(); else radice.classList.remove("in-pagina"); });
  for (const b of radice.querySelectorAll("[data-imp-chiudi]")) b.addEventListener("click", chiudi);
  radice.addEventListener("mousedown", (e) => { if (e.target === radice) chiudi(); });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || radice.hidden) return;
    if (document.querySelector(".overlay-conferma:not([hidden]), .imp-foglio")) return;
    chiudi();
  });
  mobile.addEventListener("change", () => { if (!radice.hidden && !mobile.matches && !attuale) mostra("account", false); });

  $("btn-impostazioni").addEventListener("click", () => apri());
  window.apriImpostazioni = apri;

  // Le preferenze arrivano quando il browser e' libero: aprire le Impostazioni e' immediato.
  if (window.requestIdleCallback) window.requestIdleCallback(() => preferenze.carica(), { timeout: 5000 });
  else setTimeout(() => preferenze.carica(), 2500);
})();
