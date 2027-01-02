// Impostazioni di Jack, rifatte da zero: poche sezioni chiare, ognuna con solo quello che serve.
//
//  Account            foto, nome, email, password, Google, esci, elimina
//  Aspetto            tema, colore dell'app, colore dei miei messaggi, testo, icona
//  Personalizzazione  lunghezza, tono, lingua, istruzioni, riconfigura Jack
//  Voce               voce di Jack, interrompere parlando, «Ehi Jack»
//  Chat               archiviate, link condivisi (solo se ce ne sono)
//  Memoria            cosa ricorda, aggiungi un ricordo, cosa puo' rileggere
//  Connettori         app collegate (Gmail, Drive, Spotify, Notion...), anche piu' account, e quelle da collegare
//  Notifiche          permesso guidato, risposte, i tuoi promemoria, pause
//  Privacy e sicurezza  verifica in due passaggi, PIN, dispositivi, i tuoi dati
//  Piano              piani a confronto e prova gratuita (l'utilizzo sta in Account)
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
    credito: svg('<path d="M19 8V6.5A2.5 2.5 0 0 0 16.5 4h-11a2 2 0 0 0 0 4H18a2.5 2.5 0 0 1 2.5 2.5v7A2.5 2.5 0 0 1 18 20H6a2.5 2.5 0 0 1-2.5-2.5V6"/><circle cx="16.2" cy="14" r="1.1"/>'),
    connettori: svg('<path d="M9 3v4M15 3v4"/><path d="M6.5 7h11v3.5a5.5 5.5 0 0 1-11 0z"/><path d="M12 16v5"/>'),
    gestione: svg('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'),
    assistenza: svg('<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7"/><circle cx="12" cy="17" r=".6"/>'),
    freccia: svg('<path d="M9 6l6 6-6 6"/>'),
    piu: svg('<path d="M12 6v12M6 12h12"/>'),
    spunta: svg('<path d="M5 12.5l4.5 4.5L19 7"/>'),
    chiudi: svg('<line x1="17" y1="7" x2="7" y2="17"/><line x1="7" y1="7" x2="17" y2="17"/>'),
    manda: svg('<path d="M12 19V5M6 11l6-6 6 6"/>'),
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
  const richieste = new Map();
  const ultime = new Map();
  function leggi(url) {
    if (!richieste.has(url)) {
      const questa = chiama(url).then((r) => {
        if (richieste.get(url) === questa) { richieste.delete(url); if (r.ok) ultime.set(url, r); }
        return r;
      });
      richieste.set(url, questa);
    }
    return richieste.get(url);
  }
  // Dopo aver cambiato qualcosa: una richiesta nuova, mai la risposta di una partita prima del cambio.
  function rileggi(url) {
    richieste.delete(url);
    return leggi(url);
  }
  function leggiSubito(url) {
    if (ultime.has(url)) { leggi(url); return Promise.resolve(ultime.get(url)); }
    return leggi(url);
  }
  // Subito la risposta dell'altra volta, se c'e' (riaprendo non si vedono le righe grigie), e un attimo dopo quella di adesso, se e' cambiata.
  function leggiEMostra(url, mostra) {
    const prima = ultime.get(url);
    if (prima) mostra(prima);
    return leggi(url).then((r) => { if (!prima || (r.ok && JSON.stringify(r.dati) !== JSON.stringify(prima.dati))) mostra(r); });
  }

  const preferenze = {
    dati: null,
    carica() {
      if (this.dati) { this.aggiorna(); return Promise.resolve(this.dati); }
      return this.aggiorna();
    },
    async aggiorna() {
      const r = await leggi("/api/preferenze");
      if (r.ok && r.dati) { this.dati = r.dati.preferenze; this.backup = !!r.dati.backup_disponibile; }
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
  // Voce scelta dalle carte (voce.js): la si tiene uguale anche qui, anche se le Impostazioni sono chiuse.
  window.addEventListener("jack-voce-scelta", (e) => { if (preferenze.dati) preferenze.dati.voce = e.detail.id; });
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
    // data-gruppo e data-riga: il titolo in italiano anche dove l'app e' tradotta, per la guida che li indica (guida.js, app/guida_pulsanti.py).
    gruppo(titolo, righe, nota) {
      return h("section", { class: "imp-gruppo", dataset: { gruppo: titolo || "" } },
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
      return h("div", { class: "imp-riga", dataset: { riga: titolo } }, ui.testo(titolo, descr), controlli);
    },

    // Titolo sopra, controllo sotto a tutta larghezza.
    colonna(titolo, descr, ...controlli) {
      return h("div", { class: "imp-riga imp-colonna", dataset: { riga: titolo || "" } }, titolo && ui.testo(titolo, descr), controlli);
    },

    // Riga che si tocca tutta (apre qualcosa).
    tocca(titolo, descr, azione, opz = {}) {
      return h("button", { type: "button", class: "imp-riga imp-tocca" + (opz.pericolo ? " imp-pericolo" : ""), dataset: { riga: titolo }, onclick: azione },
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
      return h("label", { class: "imp-riga imp-tocca", dataset: { riga: titolo } }, ui.testo(titolo, descr), input);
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

    // Tendina su misura: [[valore, nome, descrizione?]]. cambia(valore) -> false per annullare.
    tendina(opzioni, valore, cambia, etichetta) {
      const testo = h("span", { class: "imp-tendina-testo" });
      const btn = h("button", { type: "button", class: "imp-tendina", "aria-haspopup": "listbox", "aria-expanded": "false", "aria-label": etichetta },
        testo, h("span", { class: "imp-tendina-freccia", html: IC.freccia }));
      let attuale = valore;
      let lista = null;
      const segna = () => { testo.textContent = (opzioni.find((o) => o[0] === attuale) || opzioni[0])[1]; };
      const fuori = (e) => { if (lista && !lista.contains(e.target) && !btn.contains(e.target)) chiudiLista(); };
      const chiudiLista = () => {
        if (!lista) return;
        const l = lista;
        lista = null;
        btn.setAttribute("aria-expanded", "false");
        l.classList.add("via");
        l._velo?.classList.add("esce");
        setTimeout(() => { l.remove(); l._velo?.remove(); }, l._velo ? 220 : 150);
        document.removeEventListener("pointerdown", fuori, true);
        $("imp-contenuto")?.removeEventListener("scroll", chiudiLista);
      };
      const scegli = async (v) => {
        const prima = attuale;
        attuale = v;
        segna();
        chiudiLista();
        btn.focus();
        if ((await cambia(v)) === false) { attuale = prima; segna(); }
      };
      btn.addEventListener("click", () => {
        if (lista) return chiudiLista();
        lista = h("div", { class: "imp-tendina-lista", role: "listbox", "aria-label": etichetta },
          opzioni.map(([v, nome, descr]) => h("button", {
            type: "button", role: "option", class: "imp-tendina-voce" + (v === attuale ? " scelta" : ""), "aria-selected": String(v === attuale),
            onclick: () => scegli(v),
          }, h("span", { class: "imp-tendina-nome" }, nome, descr && h("small", {}, descr)), h("span", { class: "imp-spunta", html: IC.spunta }))));
        // Elenchi lunghi (lingue, paesi): in cima si scrive e restano solo quelli giusti.
        const cerca = opzioni.length > 12 && h("input", { type: "search", class: "imp-tendina-cerca", placeholder: "Cerca", "aria-label": "Cerca", autocomplete: "off", spellcheck: "false" });
        if (cerca) {
          const semplice = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
          cerca.addEventListener("input", () => {
            const q = semplice(cerca.value.trim());
            for (const v of lista.querySelectorAll(".imp-tendina-voce")) v.hidden = !!q && !semplice(v.textContent).includes(q);
          });
          cerca.addEventListener("keydown", (e) => {
            if (e.key === "Enter") { e.preventDefault(); lista.querySelector(".imp-tendina-voce:not([hidden])")?.click(); }
          });
          lista.prepend(cerca);
        }
        lista.addEventListener("keydown", (e) => {
          const voci = [...lista.querySelectorAll(".imp-tendina-voce:not([hidden])")];
          const i = voci.indexOf(document.activeElement);
          if (e.key === "Escape") { e.stopPropagation(); chiudiLista(); btn.focus(); }
          if (e.key === "ArrowDown") { e.preventDefault(); voci[Math.min(voci.length - 1, i + 1)]?.focus(); }
          if (e.key === "ArrowUp") { e.preventDefault(); (i <= 0 && cerca ? cerca : voci[Math.max(0, i - 1)])?.focus(); }
          if (e.key === "Tab") chiudiLista();
        });
        if (mobile.matches) { // telefono: un foglio dal basso, come gli altri menu
          lista.classList.add("foglio");
          lista.prepend(h("div", { class: "imp-tendina-titolo" }, etichetta));
          lista._velo = h("div", { class: "menu-velo imp-tendina-velo" });
          document.body.append(lista._velo, lista);
        } else {
          document.body.append(lista);
          const r = btn.getBoundingClientRect();
          const alta = Math.min(lista.scrollHeight, 320);
          const sotto = window.innerHeight - r.bottom > alta + 12;
          lista.style.left = `${Math.max(8, Math.min(r.right - lista.offsetWidth, window.innerWidth - lista.offsetWidth - 8))}px`;
          lista.style.top = `${sotto ? r.bottom + 6 : Math.max(8, r.top - alta - 6)}px`;
          lista.classList.toggle("sopra", !sotto);
        }
        btn.setAttribute("aria-expanded", "true");
        ((!mobile.matches && cerca) || lista.querySelector(".scelta") || lista.querySelector(".imp-tendina-voce")).focus({ preventScroll: true });
        lista.querySelector(".scelta")?.scrollIntoView({ block: "nearest" });
        document.addEventListener("pointerdown", fuori, true);
        $("imp-contenuto")?.addEventListener("scroll", chiudiLista, { once: true });
      });
      segna();
      return btn;
    },

    // Mentre i dati arrivano: tre righe chiare al posto del testo, cosi' la pagina ha gia' la sua forma.
    caricamento() { return h("div", { class: "imp-caricamento imp-scheletro", role: "status", "aria-label": "Caricamento" }, h("i"), h("i"), h("i")); },
    errore(testo, riprova) {
      const { scheda, tasto } = window.JackLimite;
      return scheda(segno("attento"), "", perBene(testo), riprova ? tasto("Riprova", (b) => { inCorso(b); riprova(); }) : "");
    },
  };

  // Le righe chiare (caricamento) solo se i dati tardano, poi si disegna (se la sezione e' ancora aperta).
  async function conDati(el, viva, carica, disegna) {
    const attesa = h("div", {}, [0, 1, 2].map(() => h("section", { class: "imp-gruppo" }, h("div", { class: "imp-scheda" }, ui.caricamento()))));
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

  // Le sezioni con dati gia' letti si aprono subito, senza aspettare il server; poi si chiedono quelli nuovi e si
  // ridisegna solo se e' cambiato qualcosa (mai mentre stai scrivendo in un campo).
  async function subitoEPoi(el, viva, pronti, carica, disegna) {
    if (pronti == null) return conDati(el, viva, carica, disegna);
    const prima = JSON.stringify(pronti);
    disegna(pronti);
    const nuovi = await carica();
    if (nuovi == null || !viva() || JSON.stringify(nuovi) === prima) return;
    const fuoco = document.activeElement;
    if (el.contains(fuoco) && /^(INPUT|TEXTAREA)$/.test(fuoco.tagName)) return;
    const scorso = el.scrollTop;
    el.classList.add("senza-entrata"); // e' la stessa pagina: niente animazione d'ingresso una seconda volta
    el.replaceChildren();
    disegna(nuovi);
    el.scrollTop = scorso;
    setTimeout(() => el.classList.remove("senza-entrata"), 500);
  }
  // L'account com'e' adesso, senza chiederlo: quello letto qui o, la prima volta, quello dell'avvio della pagina.
  const accountPronto = () => (account.username ? account : statoAccount.username ? statoAccount : null);

  // Finestrella sopra le impostazioni. Ritorna la funzione che la chiude.
  // titolo, o { titolo, fermo: true }: fermo si chiude solo dai suoi pulsanti (con un tocco fuori si perderebbero i codici di riserva).
  function foglio(opz, ...contenuto) {
    const { titolo, fermo } = typeof opz === "string" ? { titolo: opz } : opz;
    const chiudi = () => el.remove();
    const el = h("div", { class: "imp-foglio", role: "dialog", "aria-label": titolo },
      h("div", { class: "imp-foglio-pannello" },
        h("div", { class: "imp-foglio-testa" }, h("strong", null, titolo),
          !fermo && h("button", { type: "button", class: "imp-icona-btn", "aria-label": "Chiudi", html: IC.chiudi, onclick: chiudi })),
        h("div", { class: "imp-foglio-corpo" }, contenuto)));
    el.addEventListener("mousedown", (e) => { if (!fermo && e.target === el) chiudi(); });
    el.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); if (!fermo) chiudi(); } });
    document.body.append(el);
    setTimeout(() => el.querySelector("input")?.focus(), 30);
    return chiudi;
  }

  // Modulo breve in un foglio: campi, errore sotto, Annulla + azione.
  function modulo(titolo, opz) {
    const chiudi = foglio(titolo, dentroModulo(opz, () => chiudi()));
    return chiudi;
  }
  // Quello che sta dentro un modulo: nota, campi, errore e i due pulsanti. chiudi: quello che fa «Annulla».
  function dentroModulo({ nota, campi = [], testo, variante = "primario", annulla = "Annulla", sbaglio, invia }, chiudi) {
    const errore = h("p", { class: "imp-errore", hidden: !sbaglio }, sbaglio);
    for (const c of campi) c.input?.addEventListener("keydown", (e) => { if (e.key === "Enter") c.closest(".imp-foglio-corpo").querySelector(".imp-azioni .imp-btn:last-child").click(); });
    return [
      nota && h("p", { class: "imp-nota" }, nota),
      campi, errore,
      h("div", { class: "imp-azioni" },
        ui.bottone(annulla, () => chiudi(), "testo"),
        ui.bottone(testo, async () => {
          errore.hidden = true;
          const err = await invia(chiudi);
          if (err) { errore.textContent = err; errore.hidden = false; }
        }, variante)),
    ];
  }

  // Le modifiche importanti (password, email, eliminare l'account) chiedono un codice mandato all'email: il campo
  // compare solo quando il server lo chiede, e il bottone del foglio diventa «Conferma».
  function campoCodice() {
    const campo = ui.campo({ etichetta: "Codice dall'email", segnaposto: "6 cifre", max: 6, autocomplete: "one-time-code" });
    campo.input.inputMode = "numeric";
    const messaggio = h("p", { class: "imp-nota imp-codice-nota", "aria-live": "polite" });
    const rimanda = h("button", { type: "button", class: "imp-link" }, "Non è arrivato? Mandane un altro");
    const blocco = h("div", { class: "imp-codice", hidden: true }, messaggio, campo, rimanda);
    const bottone = () => blocco.closest(".imp-foglio-corpo")?.querySelector(".imp-azioni .imp-btn:last-child");
    let nuovo = false;
    blocco.input = campo.input;
    // Da unire alla richiesta: il codice scritto (niente, se serve un codice nuovo).
    blocco.dati = () => {
      if (blocco.hidden || nuovo) { nuovo = false; return {}; }
      return { codice: campo.input.value.replace(/\D/g, "") };
    };
    // Guarda la risposta: true quando il codice e' appena partito (il foglio resta aperto, senza errori).
    blocco.chiesto = (r) => {
      if (!r.dati?.serve_codice) return false;
      if (r.dati.messaggio) messaggio.textContent = r.dati.messaggio;
      if (blocco.hidden) {
        blocco.hidden = false;
        const b = bottone();
        if (b) b.textContent = "Conferma";
      }
      if (r.ok) campo.input.value = "";
      // Su un telefono piccolo il foglio diventa piu' alto dello schermo: si scorre fin dove si vede anche «Conferma».
      setTimeout(() => { campo.input.focus(); bottone()?.scrollIntoView({ block: "nearest" }); }, 0);
      return r.ok;
    };
    rimanda.onclick = () => { nuovo = true; bottone()?.click(); };
    return blocco;
  }

  // Prima di pagare: chi compra chiede di iniziare subito, sapendo cosa succede se recede (Codice del consumo, art. 59).
  function casellaConsenso(testo) {
    const input = h("input", { type: "checkbox" });
    const el = h("label", { class: "imp-consenso" }, input,
      h("span", {}, testo, " ", h("a", { href: "/vendita", target: "_blank", rel: "noopener" }, "Condizioni di vendita")));
    el.si = () => input.checked;
    el.input = input;
    return el;
  }
  const SPUNTA = "Per andare avanti spunta la casella.";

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
    subitoEPoi(el, viva, preferenze.dati && accountPronto(), async () => {
      const [p, a] = await Promise.all([preferenze.carica(), caricaAccount()]);
      return p && a ? a : null;
    }, (a) => {
      el.append(
        profilo(a),
        ui.gruppo("Nome", [h("div", { class: "imp-riga imp-due" },
          ui.campo({ etichetta: "Come ti chiama Jack", valore: preferenze.dati.nome_preferito, segnaposto: "Es. Marco", max: 40, salva: salvaNome("nome_preferito") }),
          ui.campo({ etichetta: "Nome completo", valore: preferenze.dati.nome_completo, segnaposto: "Facoltativo", max: 80, salva: salvaNome("nome_completo") }))]),
        ui.gruppo("Accesso", righeAccesso(a)),
        riepilogoSicurezza(viva),
        gruppoUtilizzo(viva),
        rigaPiano(a),
        ui.gruppo(null, [
          h("a", { href: "/logout", class: "imp-riga imp-tocca", onclick: () => window.svuotaCacheJack?.() },
            ui.testo("Esci da Jack"), h("span", { class: "imp-chevron", html: IC.freccia })),
          ui.tocca("Elimina l'account", "Cancella per sempre account, chat, memoria e impostazioni.", eliminaAccount, { pericolo: true }),
        ]));
    });
  }

  // Riassunto di privacy e sicurezza: ogni riga porta alla sezione completa.
  function riepilogoSicurezza(viva) {
    const vai = () => mostra("privacy", true);
    const stato = (testo, acceso) => h("span", { class: "imp-stato" + (acceso ? " acceso" : "") }, testo);
    const riga = (titolo, descr, s) => {
      const r = ui.tocca(titolo, descr, vai);
      r.querySelector(".imp-chevron").before(s);
      delete r.dataset.riga; // qui e' solo la porta: la riga col suo nome sta in «Privacy e sicurezza», e la guida (guida.js) cerca quella
      return r;
    };
    const due = stato("…");
    const disp = stato("…");
    leggi("/api/due-passaggi").then((r) => {
      if (!viva()) return;
      if (!r.ok) { due.textContent = "–"; return; } // senza rete non si sa: mai «Spenta» se magari e' accesa
      const on = !!r.dati.attivo;
      due.textContent = on ? "Attiva" : "Spenta";
      due.classList.toggle("acceso", on);
    });
    leggi("/api/dispositivi").then((r) => { if (viva()) disp.textContent = r.ok ? String(r.dati.dispositivi.length) : "–"; });
    return ui.gruppo("Privacy e sicurezza", [
      riga("Verifica in due passaggi", null, due),
      riga("PIN per chat e progetti", null, stato(statoPin.impostato ? "Impostato" : "Non impostato", statoPin.impostato)),
      riga("Dispositivi collegati", null, disp),
      riga("I tuoi dati", "Scarica una copia o cancella le chat.", stato("")),
    ]);
  }

  // Utilizzo: tempo e messaggi giorno per giorno. Passando sopra (o toccando) una colonna
  // si vede cosa hai fatto quel giorno.
  function gruppoUtilizzo(viva) {
    const corpo = h("div", { class: "imp-uso" }, ui.caricamento());
    let periodo = 7;
    let dati = null;
    let scelto = null;
    const scelta = ui.segmenti([["7", "7 giorni"], ["30", "30 giorni"]], "7", (v) => { periodo = Number(v); corpo.classList.remove("senza-entrata"); if (dati) disegna(); }, "Periodo");
    const giornoLungo = (d) => {
      const t = new Date(d + "T12:00").toLocaleDateString(window.LOCALE_APP || "it-IT", { weekday: "long", day: "numeric", month: "long" });
      return t.charAt(0).toUpperCase() + t.slice(1);
    };
    const giornoCorto = (d) => new Date(d + "T12:00").toLocaleDateString(window.LOCALE_APP || "it-IT", periodo === 7 ? { weekday: "short" } : { day: "numeric" });
    const cifra = (nome, valore) => h("div", { class: "imp-cifra" }, h("strong", {}, valore), h("span", {}, nome));

    function disegna() {
      const giorni = dati.uso.giorni.slice(-periodo);
      // L'altezza segue il tempo; se il tempo non c'e' (es. appena arrivati) segue i messaggi.
      const perTempo = giorni.some((g) => g.secondi > 0);
      const valore = (g) => (perTempo ? g.secondi : g.messaggi);
      const massimo = Math.max(perTempo ? 60 : 1, ...giorni.map(valore));
      if (!giorni.some((g) => g.data === scelto)) scelto = giorni[giorni.length - 1].data;
      const info = h("div", { class: "imp-uso-info", "aria-live": "polite" });
      const mostraInfo = (g) => {
        const msg = g.messaggi === 1 ? "1 messaggio" : `${g.messaggi} messaggi`;
        info.replaceChildren(
          h("div", { class: "imp-uso-info-testa" }, h("strong", {}, giornoLungo(g.data)), h("span", {}, durata(g.secondi), " · ", msg)),   // tre pezzi: uniti, in un'altra lingua restavano in italiano
          g.chat.length
            ? h("div", { class: "imp-uso-chat" }, g.chat.map((t) => h("span", {}, t)))
            : h("p", { class: "imp-descr" }, g.messaggi ? "Solo chat protette dal PIN." : "Nessuna chat quel giorno."));
      };
      const colonne = giorni.map((g, i) => {
        const etichetta = periodo === 7 || i % 5 === 4 || i === giorni.length - 1 ? giornoCorto(g.data) : "";
        const b = h("button", {
          type: "button", class: "imp-col" + (g.data === scelto ? " scelta" : ""), "aria-label": `${giornoLungo(g.data)}: ${durata(g.secondi)}`,
          style: `--h:${Math.max(0.025, valore(g) / massimo).toFixed(3)};--i:${i}`,
        }, h("span", { class: "imp-col-barra" }, h("i")), h("span", { class: "imp-col-giorno" }, etichetta));
        const attiva = () => {
          if (scelto === g.data) return;
          scelto = g.data;
          for (const x of grafico.querySelectorAll(".scelta")) x.classList.remove("scelta");
          b.classList.add("scelta");
          mostraInfo(g);
        };
        b.addEventListener("mouseenter", attiva);
        b.addEventListener("focus", attiva);
        b.addEventListener("click", attiva);
        return b;
      });
      const grafico = h("div", { class: "imp-grafico" + (periodo === 30 ? " fitto" : "") }, colonne);
      const secondi = giorni.reduce((s, g) => s + g.secondi, 0);
      const messaggi = giorni.reduce((s, g) => s + g.messaggi, 0);
      corpo.replaceChildren(
        h("div", { class: "imp-cifre" }, cifra("Oggi", durata(dati.uso.oggi)), cifra(periodo === 7 ? "In 7 giorni" : "In 30 giorni", durata(secondi)),
          cifra("Messaggi", String(messaggi))),
        grafico, info);
      mostraInfo(giorni.find((g) => g.data === scelto));
    }

    leggiEMostra("/api/mio-utilizzo", (r) => {
      if (!viva()) return;
      if (!r.ok) return corpo.replaceChildren(ui.riga("Non disponibile al momento"));
      corpo.classList.toggle("senza-entrata", !!dati); // le stesse colonne coi numeri di adesso: non ricrescono da capo
      dati = r.dati;
      disegna();
    });
    return ui.gruppo("Utilizzo", [ui.colonna(null, null, scelta, corpo)], "Il tempo conta solo quando Jack è aperto e lo stai usando.");
  }

  // Le funzioni di Plus gli arrivano dal Team: e' quello il suo piano (due abbonamenti insieme non si possono avere).
  const FRASE_TEAM = (a) => (a.paga_team ? "Paghi un abbonamento solo, quello del Team: dentro ci sono anche le funzioni di Plus." : "Hai le funzioni di Plus perché sei in un Team: non paghi niente.");

  function rigaPiano(a) {
    const nome = PIANI.find((p) => p.id === a.piano)?.nome || "Gratis";
    const prova = provaAttiva(a);
    const ab = a.pagamenti?.abbonamento;
    if (a.piano_dal_team) return ui.gruppo("Piano", [ui.tocca("Jack Team", FRASE_TEAM(a), () => mostra("abbonamento", true))]);
    const descr = a.amministratore ? "Amministratore: tutto compreso, senza pagare."
      : ab ? (ab.insoluto ? "Pagamento non riuscito: aggiorna la carta." : ab.disdetto ? `Disdetto: attivo fino al ${ab.termina}.` : `Si rinnova da solo il ${ab.rinnovo}.`)
      : prova ? `Prova gratuita: ${giorniRimasti(prova)}.`
        : a.piano === "gratis" ? "Scopri cosa comprendono gli altri piani."
          : "Il tuo abbonamento.";
    return ui.gruppo("Piano", [ui.tocca(`Piano ${nome}`, descr, () => mostra("abbonamento", true))]);
  }

  // «14 dicembre 2026», con l'ora italiana come il server. d: un giorno (AAAA-MM-GG) o un momento; vuoto se manca.
  const giornoIntero = (d) => {
    const t = new Date(d?.length === 10 ? d + "T12:00Z" : d || NaN);
    return isNaN(t) ? "" : t.toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Rome" });
  };
  // «dal 14 dicembre», ma «dall'8» e «dall'11 dicembre». Solo in italiano: le altre lingue traducono la frase con «dal».
  const conDal = (frase) => (window.LINGUA_APP === "it" ? frase.replace(/\bdal (?=(8|11) )/g, "dall'") : frase);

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
    const dal = giornoIntero(a.creato); // il giorno in cui sei arrivato: resta li', qualunque piano tu abbia
    return h("div", { class: "imp-profilo" }, avatar, file,
      h("div", {}, nome, h("div", { class: "imp-profilo-sotto" }, a.email || "@" + a.username),
        dal && h("div", { class: "imp-profilo-sotto" }, conDal(`Con Jack dal ${dal}`)), togli));
  }

  function righeAccesso(a) {
    const righe = [];
    const notaEmail = h("span", { class: "imp-descr", hidden: !a.email_in_attesa }, a.email_in_attesa ? `In attesa di conferma: ${a.email_in_attesa}` : "");
    righe.push(h("div", { class: "imp-riga" },
      h("div", { class: "imp-testo" }, h("span", { class: "imp-titolo" }, "Email"), h("span", { class: "imp-descr" }, a.email || "Nessuna"), notaEmail),
      ui.bottone("Cambia", () => cambiaEmail(notaEmail))));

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
    } else if (a.google_attivo && window.Capacitor?.isNativePlatform?.()) {
      // Nell'app Android Google si apre in Chrome, dove Jack non sa chi sei: collegarlo si fa dal sito.
      righe.push(ui.riga("Google", "Per collegarlo apri Jack dal browser, in Impostazioni › Account."));
    } else if (a.google_attivo) {
      righe.push(ui.riga("Google", "Entra con un tocco", ui.bottone("Collega", collegaGoogle)));
    }
    return righe;
  }

  // Da lì in poi si entra anche con quel Google: lo decide solo chi sa la password.
  async function collegaGoogle() {
    let vai = "";
    const ok = await modalePassword({
      titolo: "Collega Google", testo: "Scrivi la password di Jack: poi scegli l'account Google.",
      azione: async (password) => {
        const r = await chiama("/api/collega-accesso", { json: { fornitore: "google", password } });
        vai = r.dati?.vai || "";
        return r.ok ? null : r.errore;
      },
    });
    if (ok && vai) location.href = vai;
  }

  // Nuova email: prima il codice a quella di adesso, poi il link a quella nuova. nota: dove scrivere «in attesa».
  function cambiaEmail(nota) {
    const nuova = ui.campo({ tipo: "email", etichetta: "Nuova email", segnaposto: "nome@esempio.it", autocomplete: "email" });
    const codice = campoCodice();
    modulo("Cambia email", {
      nota: "Ti mandiamo un link al nuovo indirizzo: l'email cambia solo quando lo apri.",
      campi: [nuova, codice],
      testo: "Manda il link",
      invia: async (chiudi) => {
        const email = nuova.input.value.trim();
        const r = await chiama("/api/mia-email", { json: { email, ...codice.dati() } });
        if (codice.chiesto(r)) return null;
        if (!r.ok) return r.errore;
        chiudi();
        ultime.delete("/api/whoami");
        if (r.dati.in_attesa) {
          if (nota) { nota.textContent = r.dati.messaggio; nota.hidden = false; } else avviso(r.dati.messaggio, 9000);
        } else { avviso("Email aggiornata."); mostra("account", false, true); }
        return null;
      },
    });
  }

  // I campi per cambiarla. salva() -> { chiesto } se e' appena partito il codice via email, { errore }, o { nuova, scollegati } a cose fatte.
  function campiPassword() {
    const attuale = ui.campo({ tipo: "password", etichetta: "Password attuale", autocomplete: "current-password" });
    const nuova = ui.campo({ tipo: "password", etichetta: "Nuova password", segnaposto: "Almeno 8 caratteri", autocomplete: "new-password" });
    const codice = campoCodice();
    return {
      campi: [attuale, nuova, codice, h("a", { class: "imp-nota", href: "/password-dimenticata" }, "Non ricordi quella attuale?")],
      salva: async () => {
        const r = await chiama("/api/cambia-password", { json: { attuale: attuale.input.value, nuova: nuova.input.value, ...codice.dati() } });
        if (codice.chiesto(r)) return { chiesto: true };
        if (!r.ok) return { errore: r.errore };
        window.JackAvvisi?.riprendi?.(); // le notifiche si sono spente dappertutto: qui si riaccendono
        if (statoAccount.proteggi) statoAccount.proteggi = { password: false }; // la guida che aspettava non la chiede di nuovo
        return { nuova: nuova.input.value, scollegati: r.dati.scollegati };
      },
    };
  }
  function cambiaPassword() {
    const { campi, salva } = campiPassword();
    modulo("Cambia password", {
      campi, testo: "Cambia",
      invia: async (chiudi) => {
        const r = await salva();
        if (r.chiesto || r.errore) return r.errore;
        chiudi();
        window.jackRicollegaPc?.(); // questo computer si e' staccato: tra poco Jack chiede se ricollegarlo
        avviso(r.scollegati ? `Password cambiata. Per sicurezza sono usciti gli altri dispositivi (${r.scollegati}).` : "Password cambiata.", 7000);
        return null;
      },
    });
  }

  // Chi decide nel Team (il titolare, o l'unico socio) e non lascia nessuno che possa prendere il suo posto: prima
  // di eliminare l'account glielo diciamo, se no il Team resta senza chi decide (vedi team.nomina_capo_se_manca).
  async function avvisoTeamSenzaCapo() {
    const r = await leggiSubito("/api/team");
    const t = r.ok ? r.dati?.team : null;
    if (!t || !t.io) return "";
    const capo = t.tipo === "azienda" ? "titolare" : "socio";
    const altri = (t.membri || []).filter((m) => !m.io);
    if (t.io.ruolo !== capo || !altri.length || altri.some((m) => m.ruolo === capo || m.ruolo === "amministratore")) return "";
    return t.tipo !== "azienda"
      ? "Sei l'unico socio del tuo Team: se elimini l'account, il Team resta senza nessuno che decide. Prima aggiungi un altro socio nella pagina del Team."
      : "Sei il titolare del tuo Team e non c'è un amministratore: se elimini l'account, il Team resta senza nessuno che decide. Prima nomina un amministratore nella pagina del Team: prenderà il tuo posto.";
  }

  async function eliminaAccount() {
    const avvisoTeam = await avvisoTeamSenzaCapo();
    // L'avviso in un paragrafo suo (non attaccato alla nota): ogni frase resta un testo intero, e si traduce.
    const notaTeam = avvisoTeam ? h("p", { class: "imp-nota" }, avvisoTeam) : null;
    const vaiAlTeam = avvisoTeam ? h("a", { class: "imp-link", href: "/team" }, "Apri la pagina del Team") : null;
    const password = account.ha_password ? ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" }) : null;
    const parola = ui.campo({ etichetta: "Scrivi ELIMINA per confermare" });
    const codice = campoCodice();
    const abbonato = account.pagamenti?.abbonamento && !account.pagamenti.abbonamento.disdetto;
    modulo("Eliminare l'account?", {
      nota: "Spariscono per sempre chat, progetti, memoria e impostazioni. Non si può annullare. Se vuoi una copia, prima usa «Scarica i miei dati» in Privacy e sicurezza."
        + (abbonato ? " L'abbonamento si ferma subito e non paghi più niente." : ""),
      campi: [notaTeam, vaiAlTeam, password, parola, codice].filter(Boolean),
      testo: "Elimina per sempre",
      variante: "pericolo",
      invia: async () => {
        const r = await chiama("/api/elimina-account", { json: { password: password ? password.input.value : "", conferma: parola.input.value, ...codice.dati() } });
        if (codice.chiesto(r)) return null;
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

  // Tre schede col disegnino del tema: chiaro, scuro, automatico (meta' e meta').
  function schedeTema() {
    const mini = (cls) => h("span", { class: "imp-tema-mini " + cls, "aria-hidden": "true" },
      h("i", { class: "a" }), h("i", { class: "b" }), h("i", { class: "c" }));
    const voci = [["chiaro", "Chiaro", "chiaro"], ["scuro", "Scuro", "scuro"], ["auto", "Automatico", "auto"]];
    const el = h("div", { class: "imp-temi", role: "radiogroup", "aria-label": "Tema" });
    const bottoni = voci.map(([id, nome, cls]) => h("button", {
      type: "button", role: "radio", class: "imp-tema", dataset: { id }, onclick: () => cambiaAspetto({ tema: id }),
    }, mini(cls), h("span", { class: "imp-tema-nome" }, h("span", { class: "imp-tema-spunta", html: IC.spunta }), nome)));
    el.append(...bottoni);
    el.imposta = (v) => {
      for (const b of bottoni) {
        const si = b.dataset.id === v;
        b.classList.toggle("scelto", si);
        b.setAttribute("aria-checked", String(si));
      }
    };
    return el;
  }

  function sezioneAspetto(el, viva) {
    const colApp = (id, scuro) => { const c = COLORI_APP.find((x) => x[0] === id); return scuro ? c[3] : c[2]; };
    const colMsg = (id, scuro) => {
      if (id === "grigio") {   // il colore dell'app appena accennato: qui un po' piu' carico che nella chat, se no il tondo non si vede
        const [a, b, quanto] = [colApp(aspetto.app, scuro), scuro ? "#11141c" : "#ffffff", scuro ? 0.36 : 0.24];
        const pezzo = (c, i) => parseInt(c.slice(1 + i * 2, 3 + i * 2), 16);
        return "#" + [0, 1, 2].map((i) => Math.round(pezzo(a, i) * quanto + pezzo(b, i) * (1 - quanto)).toString(16).padStart(2, "0")).join("");
      }
      const c = COLORI_MESSAGGI.find((x) => x[0] === id);
      return scuro ? c[3] : c[2];
    };
    const tema = schedeTema();
    const app = tondi(COLORI_APP, "app", "Colore dell'app", colApp);
    const messaggi = tondi(COLORI_MESSAGGI, "messaggi", "Colore dei miei messaggi", colMsg);
    const testo = ui.segmenti(DIMENSIONI_TESTO.map(([id, nome]) => [id, nome]), aspetto.testo, (v) => cambiaAspetto({ testo: v }), "Dimensione del testo");
    const anteprima = h("div", { class: "imp-anteprima", "aria-hidden": "true" },
      h("div", { class: "imp-anteprima-tu" }, "Mi consigli un libro per l'estate?"),
      h("div", { class: "imp-anteprima-jack" }, "Certo! Ti propongo tre titoli, uno per ogni umore. ", h("a", {}, "Vedi di più")));

    sincronizzaAspetto = () => {
      tema.imposta(aspetto.tema);
      testo.imposta(aspetto.testo);
      app.aggiorna();
      messaggi.aggiorna();
    };
    el.append(
      h("section", { class: "imp-gruppo" }, anteprima),
      ui.gruppo("Tema", [ui.colonna(null, null, tema)], "Automatico segue il chiaro o lo scuro del telefono o del computer."),
      ui.gruppo("Colori", [
        ui.colonna("Colore dell'app", "Pulsanti, link e interruttori.", app),
        ui.colonna("Colore dei miei messaggi", "Il fumetto dei messaggi che mandi.", messaggi),
      ]),
      ui.gruppo("Dimensione del testo", [ui.colonna(null, null, testo)]),
      rigaIconaApp(viva),
      h("div", { class: "imp-azioni" }, ui.bottone("Ripristina", () => cambiaAspetto({ tema: "auto", app: "blu", messaggi: "grigio", testo: "normale" }), "testo")),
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
          ui.riga("Lingua dell'app", "Menu, pulsanti e messaggi di Jack.", sceltaLinguaApp()),
          ui.riga("Lingua delle risposte", "Quella in cui ti risponde Jack.", sceltaLingua(d.lingua || "")),
          ui.riga("Paese", "Dove vivi: tasse, documenti, numeri utili, feste e valuta del tuo paese.", sceltaPaese(d.paese || "")),
        ]),
        ui.gruppo("Istruzioni per Jack", [
          ui.colonna(null, null, ui.campo({ righe: 5, max: 1500, valore: d.istruzioni_personali, segnaposto: "Es. Sono uno studente di medicina: spiegami con esempi pratici.", salva: pref("istruzioni_personali") })),
        ], "Valgono in tutte le chat, su tutti i tuoi dispositivi."),
        ui.gruppo(null, [ui.tocca("Riconfigura Jack", "Rifai i primi passi: come ti chiama, a cosa ti serve, come risponde e l'aspetto.", () => {
          chiudi();
          setTimeout(() => window.avviaConfigurazione?.(statoAccount, { riconfigura: true }), 260);
        })]));
    });
  }

  // Le 50 lingue, ognuna scritta nella sua lingua (vedi lingua.js). I nomi delle lingue non si traducono.
  const LINGUE = [["", "Automatica", "Ti risponde nella lingua in cui scrivi"], ...Object.entries(window.LINGUE_APP || { it: "Italiano" })];
  // Tutti i paesi, col nome nella lingua del dispositivo (Intl): Jack conosce nel dettaglio i primi, per gli altri
  // sa comunque valuta, ora e regole generali.
  const PAESI = ("IT ES FR DE GB US PT NL BE AT CH IE GR PL SE NO DK FI CZ HU RO BG HR SI SK EE LV LT LU MT CY SM VA MC AD "
    + "AL RS BA ME MK UA MD TR RU IS CA MX BR AR CL CO PE VE EC UY PY BO CR PA DO CU AU NZ JP CN KR IN PK BD LK NP TH VN "
    + "MY SG ID PH HK TW IL AE SA QA KW EG MA DZ TN NG GH KE ET ZA SN CI CM").split(" ");
  function sceltaPaese(valore) {
    let nomi;
    try { nomi = new Intl.DisplayNames([window.LOCALE_APP || "it", "it"], { type: "region" }); } catch { nomi = null; }
    const nome = (c) => (nomi && nomi.of(c)) || c;
    const opzioni = [["", "Automatico", "Lo capisce dal tuo dispositivo"],
      ...PAESI.map((c) => [c, nome(c)]).sort((a, b) => a[1].localeCompare(b[1]))];
    if (valore && !PAESI.includes(valore)) opzioni.push([valore, nome(valore)]);
    return ui.tendina(opzioni, valore, (v) => {
      if (!v) localStorage.removeItem("jack-fuso"); // «Automatico»: al prossimo avvio si ricalcola dal dispositivo
      return preferenze.salva({ paese: v });
    }, "Paese");
  }
  function sceltaLinguaApp() {
    return ui.tendina(Object.entries(window.LINGUE_APP || { it: "Italiano" }), window.LINGUA_APP || "it", (v) => {
      preferenze.salva({ lingua_app: v }).finally(() => window.cambiaLinguaApp?.(v));
    }, "Lingua dell'app");
  }
  function sceltaLingua(valore) {
    return ui.tendina(LINGUE, valore, (v) => preferenze.salva({ lingua: v }), "Lingua delle risposte");
  }

  // ================================================================ Voce
  function sezioneVoce(el, viva) {
    conDati(el, viva, async () => {
      const [d, v] = await Promise.all([preferenze.carica(), leggiSubito("/api/voce/voci")]);
      return d ? { d, voci: v.ok ? v.dati.voci : [] } : null;
    }, ({ d, voci }) => {
      // La voce si sceglie dalle carte (le stesse della conversazione a voce): qui solo quella attuale.
      const attuale = () => voci.find((v) => v.id === d.voce) || voci[0];
      const sfera = h("canvas", { class: "imp-voce-puntini", "aria-hidden": "true" });
      let nuvola = null; // la voce sono i puntini, qui come nella conversazione
      const nome = h("strong");
      const descr = h("span", { class: "imp-voce-descr" });
      const disegnaAttuale = () => {
        const v = attuale();
        if (!v) return;
        nome.textContent = v.nome;
        descr.textContent = v.descr;
        nuvola ||= window.PuntiniVoce?.(sfera, { colori: v.colori, stato: "riposo", punti: 64, grana: 2.5, tema: "auto" });
        nuvola?.colori(v.colori);
      };
      disegnaAttuale();
      const alScegliere = (e) => {
        if (!viva()) return window.removeEventListener("jack-voce-scelta", alScegliere);
        d.voce = e.detail.id;
        disegnaAttuale();
        segnalaSalvato();
      };
      window.addEventListener("jack-voce-scelta", alScegliere);
      const rigaVoce = h("button", { type: "button", class: "imp-riga imp-voce-attuale", onclick: () => window.JackVoce?.scegliVoce?.() },
        sfera, h("span", { class: "imp-voce-testi" }, nome, descr), h("span", { class: "imp-voce-cambia" }, "Cambia"));
      const JV = window.JackVoce || {};
      // Accendendo, il permesso del microfono si chiede subito (serve un tocco per chiederlo).
      const conMicrofono = async (v) => {
        if (!v) return true;
        if (await JV.permessoMicrofono?.()) return true;
        avviso("Serve il permesso del microfono: consentilo dal lucchetto accanto all'indirizzo e riprova.", 7000);
        return false;
      };
      const interrompi = ui.interruttore("Interrompimi parlando", "Mentre Jack parla, cominci a parlare tu e lui si ferma ad ascoltarti. Con le cuffie funziona meglio.",
        localStorage.getItem("jack_voce_interrompi") === "1", async (v) => {
          if (!(await conMicrofono(v))) return false;
          localStorage.setItem("jack_voce_interrompi", v ? "1" : "0");
          segnalaSalvato();
          return true;
        });
      const statoEhi = h("span", { class: "imp-stato" });
      const scriviStatoEhi = () => {
        const s = JV.statoRichiamo?.() || "spento";
        statoEhi.textContent = { attivo: "In ascolto", permesso: "Manca il permesso del microfono", microfono: "Microfono non trovato: si è fermato" }[s] || "";
        statoEhi.classList.toggle("acceso", s === "attivo");
      };
      const ehi = ui.interruttore("«Ehi Jack»", JV.suTelefono ? "Solo sul computer: sul telefono tocca il pulsante della voce."
        : "Con Jack aperto sul computer, di' «Ehi Jack» e parte la conversazione a voce. Il microfono ascolta qui, e l'audio parte solo quando qualcuno parla.",
        !JV.suTelefono && localStorage.getItem("jack_voce_chiama") === "1", async (v) => {
          if (JV.suTelefono) return false;
          if (!(await conMicrofono(v))) return false;
          localStorage.setItem("jack_voce_chiama", v ? "1" : "0");
          window.dispatchEvent(new Event("jack-voce-opzioni"));
          segnalaSalvato();
          return true;
        });
      if (JV.suTelefono) ehi.querySelector("input").disabled = true;
      ehi.querySelector(".imp-testo")?.append(statoEhi);
      const aggiornaEhi = () => { if (!viva()) return window.removeEventListener("jack-richiamo", aggiornaEhi); scriviStatoEhi(); };
      window.addEventListener("jack-richiamo", aggiornaEhi);
      scriviStatoEhi();
      el.append(
        ui.gruppo("Conversazione a voce", [interrompi, ehi],
          "Jack capisce da solo la lingua in cui parli e risponde con un ritmo naturale. Questi interruttori valgono solo su questo dispositivo."),
        h("section", { class: "imp-gruppo" }, h("h4", { class: "imp-gruppo-titolo" }, "Voce di Jack"),
          h("div", { class: "imp-scheda" }, voci.length ? rigaVoce : h("p", { class: "imp-vuoto" }, "Voci non disponibili al momento.")),
          h("p", { class: "imp-nota" }, "8 voci, ognuna con il suo carattere: scorrile e ognuna si presenta. Parlano qualsiasi lingua.")));
    });
  }

  // ================================================================ Memoria
  function sezioneMemoria(el, viva) {
    const scheda = h("div", { class: "imp-mem" }, h("div", { class: "imp-scheda" }, ui.caricamento()));
    const conta = h("span", { class: "imp-mem-conta" });
    // Quello che Jack ha imparato a fare da solo (app/abilita.py): si vede solo se c'e' qualcosa.
    const elencoSa = h("ul", { class: "imp-elenco imp-scheda" });
    const gruppoSa = h("section", { class: "imp-gruppo", hidden: true }, h("h4", { class: "imp-gruppo-titolo" }, "Cosa ha imparato a fare"), h("div", { class: "imp-mem" }, elencoSa),
      h("p", { class: "imp-nota" }, "Jack l'ha imparato rispondendoti. Tocca la × per farglielo dimenticare."));
    const sa = (a) => h("li", {}, h("span", { class: "imp-ricordo", dir: "auto" }, a.testo), h("button", {
      type: "button", class: "imp-x", title: "Dimentica", "aria-label": "Dimentica: " + a.testo, html: IC.chiudi,
      onclick: async (e) => {
        const li = e.currentTarget.closest("li");
        li.style.opacity = "0.4";
        const x = await chiama(`/api/abilita/${encodeURIComponent(a.id)}`, { method: "DELETE" });
        if (!x.ok) { li.style.opacity = ""; return avviso(x.errore); }
        ultime.delete("/api/memoria");
        li.classList.add("via");
        setTimeout(carica, 180);
      },
    }));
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
    // I ricordi divisi per categoria, nell'ordine che da' il server.
    function disegna(r) {
      if (!r.ok) return scheda.replaceChildren(h("div", { class: "imp-scheda" }, ui.errore(r.errore, carica)));
      const fatti = r.dati.fatti || [];
      const categorie = r.dati.categorie || [{ id: "altro", nome: "Altro" }];
      const imparate = r.dati.abilita || [];
      gruppoSa.hidden = !imparate.length;
      elencoSa.replaceChildren(...imparate.map(sa));
      btnCancella.hidden = !fatti.length && !imparate.length;
      conta.textContent = fatti.length ? (fatti.length === 1 ? "1 ricordo" : `${fatti.length} ricordi`) : "";
      if (!fatti.length) {
        return scheda.replaceChildren(h("div", { class: "imp-scheda" }, h("p", { class: "imp-vuoto" },
          "Jack non ricorda ancora nulla di te. Quando gli racconti qualcosa di importante, se lo segna da solo.")));
      }
      const voce = (f) => h("li", {}, h("button", { type: "button", class: "imp-ricordo", title: "Tocca per correggere", onclick: (e) => correggi(e.currentTarget, f) }, f.testo),
        h("button", {
          type: "button", class: "imp-x", title: "Dimentica", "aria-label": "Dimentica: " + f.testo, html: IC.chiudi,
          onclick: async (e) => {
            const li = e.currentTarget.closest("li");
            li.style.opacity = "0.4";
            const x = await chiama(`/api/memoria/${encodeURIComponent(f.id)}`, { method: "DELETE" });
            if (!x.ok) { li.style.opacity = ""; return avviso(x.errore); }
            ultime.delete("/api/memoria");
            li.classList.add("via");
            setTimeout(() => {
              const gruppo = li.closest(".imp-mem-gruppo");
              li.remove();
              if (gruppo && !gruppo.querySelector("li")) gruppo.remove();
              if (!scheda.querySelector("li")) carica();
              else conta.textContent = `${scheda.querySelectorAll("li").length} ricordi`.replace(/^1 ricordi$/, "1 ricordo");
            }, 180);
          },
        }));
      scheda.replaceChildren(...categorie.map((c, i) => {
        const del = fatti.filter((f) => f.categoria === c.id);
        return del.length ? h("div", { class: "imp-mem-gruppo", style: `--i:${i}` },
          h("div", { class: "imp-mem-testa" }, h("span", {}, c.nome), h("span", { class: "imp-mem-n" }, String(del.length))),
          h("ul", { class: "imp-elenco imp-scheda" }, del.map(voce))) : null;
      }).filter(Boolean));
    }

    // Tocca un ricordo per correggerlo: Invio salva, Esc annulla.
    function correggi(span, f) {
      const input = h("input", { class: "imp-input", value: f.testo, maxlength: "300", "aria-label": "Correggi il ricordo" });
      span.replaceWith(input); // al posto del pulsante, non dentro: la barra spaziatrice lo premerebbe
      const comEra = () => input.replaceWith(span);
      input.focus();
      input.select();
      let fatto = false;
      const fine = async (salva) => {
        if (fatto) return;
        fatto = true;
        const testo = input.value.trim();
        if (!salva || !testo || testo === f.testo) return comEra();
        const r = await chiama(`/api/memoria/${encodeURIComponent(f.id)}`, { method: "PATCH", json: { testo } });
        if (!r.ok) { avviso(r.errore); return comEra(); }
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
          ui.interruttore("Ricorda tra una chat e l'altra", "Si segna da solo le cose importanti che racconti di te.", d.memoria, pref("memoria")),
          ui.interruttore("Rileggi le chat passate", "Può cercare nelle conversazioni di prima, mai in quelle protette dal PIN.", d.cerca_chat, pref("cerca_chat")),
        ]),
        h("section", { class: "imp-gruppo", dataset: { gruppo: "Cosa ricorda di te" } }, h("h4", { class: "imp-gruppo-titolo imp-mem-titolo" }, "Cosa ricorda di te", conta), scheda,
          h("p", { class: "imp-nota" }, "Tocca un ricordo per correggerlo, la × per farglielo dimenticare.")),
        nuovoRicordo(carica),
        gruppoSa,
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
    const quando = (iso) => (iso ? new Date(iso).toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", year: "numeric" }) : "");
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
            setTimeout(() => apriDaElenco(c), 200);
          }),
          h("button", {
            type: "button", class: "imp-x", title: "Elimina", "aria-label": "Elimina: " + (c.title || "chat"), html: IC.cestino,
            onclick: async () => {
              if (!(await confermaDecidi("Eliminare questa chat archiviata? Non si può annullare.", { titolo: "Eliminare la chat?" }))) return;
              const r = await chiama(`/api/conversations/${c.id}`, { method: "DELETE" });
              if (!r.ok) return avviso(r.errore);
              conversazioni = conversazioni.filter((x) => x.id !== c.id);
              chatVia([c.id]);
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
      gruppoLink.hidden = !elenco.length; // la sezione compare solo se hai condiviso qualcosa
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

    const gruppoLink = h("section", { class: "imp-gruppo", dataset: { gruppo: "Link condivisi" }, hidden: true }, h("h4", { class: "imp-gruppo-titolo" }, "Link condivisi"),
      h("div", { class: "imp-scheda" }, condivise, revocaTutti),
      h("p", { class: "imp-nota" }, "Chi ha il link vede la chat in sola lettura. Revocandolo smette di funzionare."));
    el.append(
      h("section", { class: "imp-gruppo", dataset: { gruppo: "Chat archiviate" } }, h("h4", { class: "imp-gruppo-titolo" }, "Chat archiviate"), h("div", { class: "imp-scheda" }, archiviate),
        h("p", { class: "imp-nota" }, "Restano intere e Jack può ancora rileggerle. «Riprendi» la rimette nell'elenco.")),
      gruppoLink);
    disegnaArchiviate();
    caricaElencoConversazioni().then(() => { if (viva()) disegnaArchiviate(); });
    disegnaCondivise();
  }

  // ================================================================ Notifiche
  const LINK_APK = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-android/app-debug.apk";
  const CH_PAUSA = "jack_pausa";
  let secondiAttivi = 0;

  // ================================================================ Connettori
  // Le app della persona (Gmail, Drive, Spotify, Notion...): anche più account dello stesso servizio.
  // «Collega» porta alla pagina del servizio; al ritorno la chat riapre qui e dice com'è andata.
  // Nell'app Android l'accesso si apre in Chrome: alla fine c'è un codice da scrivere qui (o «Torna su Jack»).
  const chiaro = (colore) => {
    const n = parseInt(String(colore).slice(1), 16);
    return ((n >> 16) * 299 + ((n >> 8) & 255) * 587 + (n & 255) * 114) / 1000 > 160;
  };
  // L'icona vera dell'app (static/connettori/). Il bollino con la sigla resta per i connettori scritti a mano.
  const iconaApp = (s, grande = false) => {
    const classe = "conn-icona" + (grande ? " grande" : "") + (s.piena ? " piena" : "");
    if (!s.icona) {
      return h("span", { class: classe + " sigla" + (chiaro(s.colore) ? " chiaro" : ""), style: `background:${s.colore}`, "aria-hidden": "true" }, s.sigla);
    }
    const lato = grande ? 56 : 36;
    return h("span", { class: classe, "aria-hidden": "true" },
      h("img", { src: s.icona, alt: "", width: lato, height: lato, loading: "lazy", decoding: "async", draggable: "false" }));
  };

  // «Collega»: la pagina del servizio (nell'app Android si apre in Chrome). Il bottone dice cosa sta succedendo.
  async function collegaConnettore(servizio, extra = {}, bottone = null) {
    const ripristina = () => inCorso(bottone, false);
    inCorso(bottone);
    const r = await chiama("/api/connettori/inizia", { json: { servizio, ...extra } });
    if (!r.ok) { ripristina(); avviso(r.errore, 6000); return false; }
    if (r.dati.fatto) { ripristina(); return true; }
    window.addEventListener("pageshow", ripristina, { once: true }); // tornando indietro il bottone torna normale
    window.location.href = r.dati.vai;
    return false;
  }

  function sezioneConnettori(el, viva) {
    let filtro = "";
    let linguetta = "";   // "" = tutte le categorie
    let evidenzia = null; // il collegamento appena fatto: si illumina per un attimo
    const disegna = async (dati) => {
      if (!viva()) return;
      if (dati.esito) {
        const e = dati.esito;
        avviso(e.esito === "fatto" ? `${e.nome || "App"} collegato${e.account ? ": " + e.account : ""}.` : (e.messaggio || "Collegamento non riuscito."), 6000);
        if (e.esito === "fatto") evidenzia = { servizio: e.servizio, account: e.account || "" };
      }
      const ricarica = async () => {
        const x = await chiama("/api/connettori");
        if (!x.ok) return;
        ultime.set("/api/connettori", { ...x, dati: { ...x.dati, esito: null } });
        if (viva()) { el.replaceChildren(); disegna(x.dati); }
      };
      const catalogo = dati.catalogo || [];
      const collegati = dati.collegati || [];
      const alexa = dati.alexa || {};
      const perServizio = {};
      for (const c of collegati) (perServizio[c.servizio] ||= []).push(c);
      const schede = {};
      for (const g of catalogo) for (const s of g.servizi) schede[s.id] = s;
      const quanteApp = Object.keys(schede).length;
      const collegata = (s) => (s.tipo === "alexa" ? !!alexa.collegata : !!perServizio[s.id]?.length);

      const intro = h("p", { class: "imp-nota conn-intro" },
        "Collega le tue app: Jack le usa quando glielo chiedi, anche con più account. Prima di mandare una mail o cambiare qualcosa ti chiede sempre.");
      // Con Gratis l'elenco si guarda e basta: al posto di «Collega» c'è la strada per i piani.
      const compresi = dati.compresi !== false;
      const aiPiani = (prima) => !window.dalNegozio?.() && h("div", { class: "imp-azioni conn-scheda-azioni" },
        ui.bottone("Vedi i piani", () => { prima?.(); mostra("abbonamento"); }, "primario"));
      const dalPlus = compresi ? "" : h("div", { class: "conn-dal-plus" }, h("p", { class: "imp-nota" }, "Le app collegate sono comprese dal piano Plus in su."), aiPiani());

      // Collegamento finito in Chrome: il codice da scrivere qui.
      let attesa = null;
      if (dati.in_attesa) {
        const campo = ui.campo({ segnaposto: "Codice di 6 cifre", max: 7, autocomplete: "one-time-code" });
        campo.input.inputMode = "numeric";
        const conferma = ui.bottone("Collega", async () => {
          const x = await chiama("/api/connettori/codice", { json: { codice: campo.input.value } });
          if (!x.ok) return avviso(x.errore);
          avviso(`${x.dati.nome} collegato${x.dati.account ? ": " + x.dati.account : ""}.`);
          evidenzia = { servizio: x.dati.servizio, account: x.dati.account || "" };
          ricarica();
        }, "primario");
        campo.input.addEventListener("keydown", (e) => { if (e.key === "Enter") conferma.click(); });
        attesa = ui.gruppo("Finisci il collegamento", [h("div", { class: "imp-riga conn-codice" }, campo, conferma)],
          "Scrivi il codice che vedi nella pagina dove hai dato il permesso.");
      }

      // Un account già collegato: nome («Lavoro»), ricollega, scollega.
      const apriCollegato = (c) => {
        const nome = ui.campo({ etichetta: "Nome, per distinguerlo dagli altri", valore: c.nome, segnaposto: "Es. Lavoro, Personale", max: 30 });
        const chiudi = foglio(c.nome_servizio + (c.account ? " · " + c.account : ""),
          nome,
          h("div", { class: "imp-azioni conn-azioni" },
            ui.bottone("Scollega", async () => {
              const x = await chiama("/api/connettori/" + encodeURIComponent(c.id), { method: "DELETE" });
              if (!x.ok) return avviso(x.errore);
              chiudi(); avviso(`${c.nome_servizio} scollegato.`); ricarica();
            }, "pericolo"),
            ui.bottone("Ricollega", (b) => collegaConnettore(c.servizio, { rifai: c.id, url: c.url || "" }, b)),
            ui.bottone("Salva", async () => {
              const x = await chiama("/api/connettori/" + encodeURIComponent(c.id), { method: "PATCH", json: { nome: nome.input.value } });
              if (!x.ok) return avviso(x.errore);
              chiudi(); segnalaSalvato(); ricarica();
            }, "primario")));
        return chiudi;
      };
      const rigaCollegato = (c, azione) => h("button", {
        type: "button", class: "imp-riga imp-tocca conn-riga", dataset: { servizio: c.servizio, account: c.account || "" },
        onclick: azione || (() => apriCollegato(c)),
      },
        iconaApp(c),
        ui.testo(c.nome_servizio + (c.nome ? ` · ${c.nome}` : ""), c.account || "Collegato"),
        c.rotto ? h("span", { class: "conn-stato rotto" }, "Da ricollegare") : null,
        h("span", { class: "imp-chevron", html: IC.freccia }));

      // Alexa: non si collega da qui ma dall'app Alexa. Qui lo stato e i passi.
      const parteAlexa = (chiudi) => {
        if (!alexa.attiva) {
          return h("p", { class: "conn-presto" }, "Presto: la skill di Jack per Alexa è in arrivo. Quando è pronta la trovi nell'app Alexa.");
        }
        if (alexa.collegata) {
          const dal = alexa.dal ? " dal " + new Date(alexa.dal).toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", year: "numeric" }) : "";
          return h("div", { class: "conn-alexa" },
            h("p", { class: "conn-presto ok" }, `Collegata${dal}. Di' «Alexa, apri Jack» e parla.`),
            h("div", { class: "imp-azioni" }, ui.bottone("Scollega Alexa", async () => {
              const x = await chiama("/api/alexa", { method: "DELETE" });
              if (!x.ok) return avviso(x.errore);
              chiudi(); avviso("Alexa scollegata."); ricarica();
            }, "pericolo")));
        }
        return h("div", { class: "conn-alexa" },
          h("h4", { class: "imp-gruppo-titolo" }, "Come si collega"),
          h("ol", { class: "conn-passi" }, [
            "Apri l'app Amazon Alexa sul telefono",
            "Vai in Più › Skill e giochi e cerca «Jack»",
            "Premi «Abilita» ed entra con il tuo account di Jack",
            "Di' «Alexa, apri Jack»",
          ].map((p) => h("li", {}, p))));
      };

      // La scheda di un'app: cosa sa fare Jack, gli account collegati, Collega.
      const apriScheda = (s) => {
        const gia = perServizio[s.id] || [];
        const puo = s.sa?.length ? s.sa
          : s.pubblico ? ["Non serve un account: si collega subito", `Usa ${s.nome} quando glielo chiedi`]
            : [`Usa gli strumenti che ${s.nome} mette a disposizione`, "Prima di creare o cambiare qualcosa ti chiede"];
        let chiudi = () => {};
        const stato = s.tipo === "alexa" || s.tipo === "pc" ? null
          : !s.attivo ? h("span", { class: "conn-pill" }, "Presto")
            : gia.length ? h("span", { class: "conn-pill ok" }, gia.length > 1 ? `${gia.length} account` : "Collegata") : null;
        const testa = h("div", { class: "conn-scheda-testa" }, iconaApp(s, true),
          h("div", { class: "conn-scheda-testo" }, h("p", {}, s.descr), stato));
        const cosa = h("div", {},
          h("h4", { class: "imp-gruppo-titolo" }, "Cosa può fare Jack"),
          h("ul", { class: "conn-sa" }, puo.map((x) => h("li", {}, h("span", { class: "conn-sa-segno", html: IC.spunta }), x))));
        const account = gia.length
          ? h("div", {}, h("h4", { class: "imp-gruppo-titolo" }, "Account collegati"),
            h("div", { class: "imp-scheda" }, gia.map((c) => rigaCollegato(c, () => { chiudi(); apriCollegato(c); }))))
          : null;
        let azione = null;
        let nota = null;
        if (s.tipo === "alexa") azione = parteAlexa(() => chiudi());
        else if (s.tipo === "pc") azione = h("p", { class: "conn-presto ok" }, "Non c’è niente da collegare: apri Jack Code sul PC dove usi WhatsApp e chiedi a Jack.");
        else if (!s.attivo) azione = h("p", { class: "conn-presto" }, `Presto: il collegamento con ${s.nome} è quasi pronto e comparirà qui da solo.`);
        else if (!compresi) {
          azione = aiPiani(() => chiudi());
          nota = h("p", { class: "imp-nota" }, "Le app collegate sono comprese dal piano Plus in su.");
        } else {
          azione = h("div", { class: "imp-azioni conn-scheda-azioni" },
            ui.bottone(gia.length ? "Collega un altro account" : `Collega ${s.nome}`, async (b) => {
              if (await collegaConnettore(s.id, {}, b)) {
                chiudi(); avviso(`${s.nome} collegato.`);
                evidenzia = { servizio: s.id, account: "" };
                ricarica();
              }
            }, "primario"));
          nota = h("p", { class: "imp-nota" }, s.pubblico
            ? "Non chiede nessun accesso: Jack lo usa per cercare quando glielo chiedi."
            : `Si apre la pagina di ${s.fornitore}: lì scegli l'account e dai il permesso.`);
        }
        chiudi = foglio(s.nome, testa, cosa, account, azione, nota);
      };

      const righe = collegati.map((c) => rigaCollegato(c));
      if (alexa.collegata && schede.alexa) {
        righe.unshift(rigaCollegato({ ...schede.alexa, servizio: "alexa", nome_servizio: "Alexa", nome: "", account: "Parli con Jack dai tuoi Echo" },
          () => apriScheda(schede.alexa)));
      }
      const gruppoCollegati = righe.length ? ui.gruppo("Collegate", righe) : null;

      // Il catalogo: riquadri con le icone vere, divisi per categoria; linguette e ricerca in cima.
      const riquadro = (s, g) => {
        const si = collegata(s);
        return h("button", {
          type: "button", class: "conn-riquadro" + (s.attivo || si ? "" : " spento"),
          dataset: { cerca: [s.nome, s.descr, g.breve, g.titolo, ...(s.sa || [])].join(" ").toLowerCase() },
          "aria-label": `${s.nome}: ${s.descr}${si ? " (collegata)" : s.attivo ? "" : " (presto)"}`,
          onclick: () => apriScheda(s),
        },
          h("span", { class: "conn-riquadro-testa" }, iconaApp(s),
            si ? h("span", { class: "conn-segno", html: IC.spunta }) : !s.attivo ? h("span", { class: "conn-pill" }, "Presto") : null),
          h("span", { class: "conn-riquadro-nome" }, s.nome),
          h("span", { class: "conn-riquadro-descr" }, s.descr));
      };
      // In ogni categoria prima quelle che si possono usare adesso, poi quelle in arrivo.
      const pronta = (s) => Number(!!s.attivo || collegata(s));
      const sezioni = catalogo.map((g) => h("section", { class: "conn-categoria", dataset: { breve: g.breve } },
        h("h4", { class: "imp-gruppo-titolo" }, g.titolo),
        h("div", { class: "conn-griglia" }, [...g.servizi].sort((a, b) => pronta(b) - pronta(a)).map((s) => riquadro(s, g)))));
      const nessuno = h("p", { class: "imp-nota conn-nessuno", hidden: true }, "Nessuna app con questo nome: prova con un connettore personalizzato qui sotto.");
      const cerca = h("input", { type: "search", class: "imp-input conn-cerca", placeholder: `Cerca fra ${quanteApp} app`, "aria-label": "Cerca un'app", value: filtro });
      const linguette = h("div", { class: "conn-linguette", role: "group", "aria-label": "Categorie" },
        [["", "Tutte"], ...catalogo.map((g) => [g.breve, g.breve])].map(([v, testo]) => h("button", {
          type: "button", class: "conn-linguetta", dataset: { val: v },
          onclick: (e) => {
            linguetta = v;
            if (filtro) { filtro = ""; cerca.value = ""; }
            filtra();
            e.currentTarget.scrollIntoView({ block: "nearest", inline: "nearest" });
            torna();
          },
        }, testo)));
      const barra = h("div", { class: "conn-cerca-riga" }, cerca, linguette);
      const inizio = h("div", { class: "conn-inizio" });
      // Cambiando categoria si riparte dall'inizio dell'elenco (se si era scesi più giù).
      const torna = () => {
        const c = $("imp-contenuto");
        if (!c) return;
        const sotto = inizio.getBoundingClientRect().top - c.getBoundingClientRect().top - barra.offsetHeight;
        if (sotto < 0) c.scrollTop += sotto;
      };
      const filtra = () => {
        const attiva = filtro ? "" : linguetta;
        for (const b of linguette.children) b.setAttribute("aria-pressed", String(b.dataset.val === attiva));
        let visibili = 0;
        for (const sez of sezioni) {
          const qui = !attiva || sez.dataset.breve === attiva;
          let n = 0;
          for (const r of sez.querySelectorAll(".conn-riquadro")) {
            const si = qui && (!filtro || r.dataset.cerca.includes(filtro));
            r.hidden = !si;
            if (si) n++;
          }
          sez.hidden = !n;
          visibili += n;
        }
        nessuno.hidden = visibili > 0;
      };
      cerca.addEventListener("input", () => { filtro = cerca.value.trim().toLowerCase(); filtra(); });

      // Un connettore MCP qualsiasi, dal suo indirizzo.
      const indirizzo = ui.campo({ segnaposto: "https://…", max: 500, tipo: "url" });
      const aggiungi = ui.bottone("Collega", async (b) => {
        const url = indirizzo.input.value.trim();
        if (!/^https:\/\//i.test(url)) return avviso("Scrivi un indirizzo che inizia con https://");
        if (await collegaConnettore("mcp", { url }, b)) { avviso("Collegato."); ricarica(); }
      });
      indirizzo.input.addEventListener("keydown", (e) => { if (e.key === "Enter") aggiungi.click(); });
      const personalizzato = ui.gruppo("Connettore personalizzato", [h("div", { class: "imp-riga conn-codice" }, indirizzo, aggiungi)],
        "L'indirizzo di un connettore MCP (lo trovi nelle istruzioni dell'app). Jack chiede il permesso all'app e poi ne usa gli strumenti.");

      el.append(intro, dalPlus, attesa || "", gruppoCollegati || "", barra, inizio, ...sezioni, nessuno, compresi ? personalizzato : "");
      filtra();
      if (evidenzia && gruppoCollegati) {
        const tutte = [...gruppoCollegati.querySelectorAll(".conn-riga")].filter((r) => r.dataset.servizio === evidenzia.servizio);
        const riga = tutte.find((r) => evidenzia.account && r.dataset.account === evidenzia.account) || tutte[tutte.length - 1];
        evidenzia = null;
        if (riga) {
          riga.classList.add("conn-nuovo");
          requestAnimationFrame(() => riga.scrollIntoView({ block: "center", behavior: "smooth" }));
          setTimeout(() => riga.classList.remove("conn-nuovo"), 2600);
        }
      }
    };
    // L'esito di un collegamento si dice una volta sola: nella copia pronta per la prossima apertura non c'e'.
    subitoEPoi(el, viva, ultime.get("/api/connettori")?.dati, async () => {
      const r = await leggi("/api/connettori");
      if (!r.ok) return null;
      ultime.set("/api/connettori", { ...r, dati: { ...r.dati, esito: null } });
      return r.dati;
    }, disegna);
  }

  function sezioneNotifiche(el, viva) {
    const A = window.JackAvvisi;
    const avvisi = h("div");
    const pausa = ui.gruppo("Pause", [ui.colonna("Ricordami di fare una pausa", "Un piccolo avviso per staccare gli occhi dallo schermo.",
      ui.segmenti([["0", "Mai"], ["30", "30 min"], ["60", "1 ora"], ["90", "90 min"]], localStorage.getItem(CH_PAUSA) || "0",
        (v) => { localStorage.setItem(CH_PAUSA, v); secondiAttivi = 0; segnalaSalvato(); }, "Promemoria pausa"))]);
    const programmati = h("div", {}, ui.caricamento());
    pausa.hidden = true; // compare solo con le notifiche permesse
    // Jack si fa vivo da solo (app/proattivo.py): al massimo una volta al giorno, tra le 9 e le 21.
    const fattoVivo = h("div");
    preferenze.carica().then((d) => {
      if (!d || !viva()) return;
      const tipi = [["pro_compleanni", "Compleanni e anniversari", "3 giorni prima e il giorno stesso, per quelli che Jack ricorda."],
        ["pro_progetti", "I tuoi progetti", "Jack li ricontrolla da solo dopo che ne hai parlato in una chat, e ti avvisa di un errore nuovo o di una scadenza vicina."],
        ["pro_eventi", "Com'è andata?", "Il giorno dopo un impegno: una visita, un esame, un colloquio."],
        ["pro_benessere", "Sonno e umore", "Se il diario dice che dormi poco o sei giù da qualche giorno."],
        ["pro_domenica", "La domenica sera", "La settimana che arriva: promemoria e compleanni."]];
      const singoli = tipi.map(([k, t, s]) => ui.interruttore(t, s, d[k] !== false, pref(k)));
      const mostra = (acceso) => singoli.forEach((s) => { s.hidden = !acceso; });
      mostra(d.proattivo !== false);
      fattoVivo.replaceChildren(ui.gruppo("Jack si fa vivo da solo", [
        ui.interruttore("Messaggi di Jack", "Ogni tanto Jack ti scrive per primo, quando c'è qualcosa che vale la pena dirti. Al massimo una volta al giorno, mai di notte.",
          d.proattivo !== false, (v) => { mostra(v); return pref("proattivo")(v); }),
        ...singoli], "Arrivano come notifica: toccala e rispondi a Jack nella chat."));
    });
    el.append(avvisi, ui.gruppo("I tuoi promemoria", [programmati], "Le cose che hai chiesto a Jack di ricordarti. Per aggiungerne uno basta dirglielo: «ricordami domani alle 9 di chiamare Luca»."), pausa, fattoVivo);

    const RIPETI = { giorno: "ogni giorno", settimana: "ogni settimana", lavorativi: "dal lunedì al venerdì", mese: "ogni mese", anno: "ogni anno", ore: "ogni 3 ore" };
    const quandoProm = (iso) => new Date(iso).toLocaleString(window.LOCALE_APP || "it-IT", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    const rileggiProgrammati = () => rileggi("/api/promemoria").then(disegnaProgrammati);
    const disegnaProgrammati = (r) => {
      if (!viva()) return;
      if (!r.ok) return programmati.replaceChildren(ui.errore(r.errore, rileggiProgrammati));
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
              rileggiProgrammati();
              window.JackAvvisi?.programma?.();
            },
          }))))
        : h("p", { class: "imp-vuoto" }, "Nessun promemoria. Chiedi a Jack di ricordarti qualcosa e lo vedrai qui."));
    };
    leggiEMostra("/api/promemoria", disegnaProgrammati);

    const disegna = async () => {
      const stato = await A.stato();
      if (!viva()) return;
      pausa.hidden = stato !== "si";
      const metti = (...righe) => avvisi.replaceChildren(ui.gruppo("Avvisi", righe));
      if (stato === "vecchia") return metti(ui.riga("Aggiorna l'app per le notifiche", "Disinstalla Jack dal telefono e installa la versione nuova.", h("a", { class: "imp-btn imp-btn-primario", href: LINK_APK }, "Scarica")));
      if (stato === "no" || stato === "bloccate") {
        const g = guidaNotifiche(stato);
        return avvisi.replaceChildren(h("section", { class: "imp-gruppo" }, h("div", { class: "imp-sblocca" },
          h("div", { class: "imp-sblocca-testa" }, h("span", { class: "imp-sblocca-icona", html: IC.notifiche }),
            h("div", {}, h("strong", {}, g.titolo), h("p", {}, g.sotto))),
          g.passi.length ? h("ol", { class: "imp-passi" }, g.passi.map((p) => h("li", {}, p))) : null,
          stato === "bloccate" ? h("div", { class: "imp-azioni" }, ui.bottone("Ho fatto, controlla", async () => {
            await disegna();
            if ((await A.stato()) === "bloccate") avviso("Ancora bloccate: se hai appena cambiato, ricarica la pagina.");
          }, "primario")) : null)));
      }
      if (stato === "chiedi") {
        return avvisi.replaceChildren(h("section", { class: "imp-gruppo" }, h("div", { class: "imp-sblocca imp-sblocca-invito" },
          h("div", { class: "imp-sblocca-testa" }, h("span", { class: "imp-sblocca-icona", html: IC.notifiche }),
            h("div", {}, h("strong", {}, "Attiva le notifiche"), h("p", {}, "Così Jack ti avvisa dei promemoria e quando finisce di rispondere mentre fai altro."))),
          h("div", { class: "imp-azioni" }, ui.bottone("Attiva", async () => {
            const fatto = await attivaTutto();
            if (fatto !== null) avviso(fatto ? "Notifiche attive." : "Permesso non dato.");
            disegna();
          }, "primario")))));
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
      if (A.nelMac()) {
        const { accese } = await A.sulMac("stato").catch(() => ({}));
        if (viva()) promemoria.replaceWith(ui.interruttore("Promemoria", spiega, stato === "si" && !!accese, async (v) => {
          if (v && !(await permesso())) return false;
          return accendiMac(v);
        }));
        return;
      }
      if (!("serviceWorker" in navigator && "PushManager" in window)) return promemoria.replaceWith(ui.riga("Promemoria", "Non supportati da questo browser."));
      const r = await leggi("/api/push/stato");
      if (!viva()) return;
      if (!r.ok || !r.dati.disponibile) return promemoria.replaceWith(ui.riga("Promemoria", "Non ancora disponibili."));
      let iscritto = false;
      try {
        const reg = await swPronto(), sub = await reg.pushManager.getSubscription();
        // Di un'altra persona, o fatta con una chiave che il server non ha piu': qui sono spente.
        iscritto = !!sub && stato === "si" && r.dati.qui !== false && A.conChiave(sub, r.dati.chiave_pubblica);
      } catch { /* resta spento */ }
      if (viva()) promemoria.replaceWith(ui.interruttore("Promemoria", spiega, iscritto, (v) => (v ? attivaPush(r.dati.chiave_pubblica) : disattivaPush())));
    };
    disegna();
  }

  // Come si sbloccano le notifiche, passo per passo, sul dispositivo che stai usando.
  function guidaNotifiche(stato) {
    const ua = navigator.userAgent;
    const A = window.JackAvvisi;
    const iOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    const android = /Android/.test(ua);
    const installata = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const edge = /Edg\//.test(ua);
    const firefox = /Firefox\//.test(ua);
    const safari = /Safari\//.test(ua) && !/Chrome|Chromium|Edg|CriOS|FxiOS|OPR/.test(ua);
    const titolo = stato === "no" ? "Qui le notifiche non sono disponibili" : "Le notifiche sono bloccate";
    if (A.nellApp()) {
      return { titolo, sotto: "Si sbloccano dalle impostazioni del telefono:", passi: ["Apri le Impostazioni del telefono", "Tocca App, poi Jack", "Tocca Notifiche e accendile", "Torna qui e premi «Ho fatto»"] };
    }
    if (A.nelMac() && stato === "bloccate") {
      return { titolo, sotto: "Si sbloccano dalle Impostazioni di Sistema del Mac:", passi: ["Apri Impostazioni di Sistema", "Scegli Notifiche, poi Jack", "Accendi «Consenti notifiche»", "Torna qui e premi «Ho fatto»"] };
    }
    if (iOS && !installata) {
      return { titolo: "Su iPhone serve Jack sulla schermata Home", sotto: "Safari manda le notifiche solo alle app aggiunte alla Home (iOS 16.4 o più recente):",
        passi: ["Tocca Condividi (il quadrato con la freccia)", "Scegli «Aggiungi alla schermata Home»", "Apri Jack dall'icona sulla Home", "Vai in Impostazioni › Notifiche e premi Attiva"] };
    }
    if (iOS) return { titolo, sotto: "Si sbloccano dalle impostazioni dell'iPhone:", passi: ["Apri Impostazioni", "Scorri fino a Jack e toccalo", "Tocca Notifiche e attiva «Consenti notifiche»"] };
    if (stato === "no") return { titolo, sotto: "Questo browser non le supporta. Apri Jack con Chrome, Edge, Firefox o Safari, oppure scarica l'app.", passi: [] };
    if (android) {
      return { titolo, sotto: "Si sbloccano da Chrome:", passi: ["Tocca l'icona a sinistra dell'indirizzo", "Tocca Autorizzazioni (o Impostazioni sito) › Notifiche", "Scegli Consenti, poi torna qui"] };
    }
    if (installata) {
      return { titolo, sotto: "Nella finestra dell'app di Jack:", passi: ["Clicca i tre puntini in alto a destra", "Scegli «Informazioni sull'app», poi Impostazioni", "Metti Notifiche su Consenti e riapri Jack"] };
    }
    if (safari) {
      return { titolo, sotto: "Su Safari per Mac:", passi: ["Nella barra in alto: Safari › Impostazioni › Siti web", "A sinistra scegli Notifiche", `Accanto a ${location.host} scegli Consenti`, "Ricarica la pagina"] };
    }
    if (firefox) {
      return { titolo, sotto: "Su Firefox:", passi: ["Clicca l'icona a sinistra dell'indirizzo", "Accanto a «Invio notifiche» clicca la × per togliere il blocco", "Ricarica la pagina e premi Attiva"] };
    }
    return { titolo, sotto: edge ? "Su Edge:" : "Su Chrome:", passi: ["Clicca l'icona a sinistra dell'indirizzo", edge ? "Apri «Autorizzazioni per questo sito»" : "Apri «Impostazioni sito»", "Metti Notifiche su Consenti", "Ricarica la pagina"] };
  }

  async function accendiMac(si) {
    const r = await window.JackAvvisi.sulMac(si ? "accendi" : "spegni").catch(() => ({ errore: "Connessione assente: riprova tra poco." }));
    if (r.ok) segnalaSalvato(); else avviso(r.errore);
    return !!r.ok;
  }

  // Chiede il permesso e accende insieme risposte e promemoria (anche con Jack chiuso, se si puo').
  async function attivaTutto() {
    const A = window.JackAvvisi;
    if (!(await A.chiedi())) return false;
    localStorage.setItem(A.CH_RISPOSTE, "1");
    if (A.nellApp()) {
      localStorage.setItem(A.CH_PROMEMORIA, "1");
      await A.programma();
      return true;
    }
    if (A.nelMac()) return (await accendiMac(true)) || null; // null: il perche' l'ha gia' detto lui
    if ("serviceWorker" in navigator && "PushManager" in window) {
      const r = await leggi("/api/push/stato");
      if (r.ok && r.dati.disponibile) await attivaPush(r.dati.chiave_pubblica);
    }
    return true;
  }

  // App installata (o app del telefono): alla prima apertura Jack chiede se mandare le notifiche. Al primo accesso dopo la
  // configurazione (davanti, copriva «Salta» e «Avanti»), e mai mentre scrivi o Jack risponde.
  async function invitoNotifiche() {
    const A = window.JackAvvisi;
    if (!A || localStorage.getItem("jack_notifiche_chieste")) return;
    const installata = A.nellApp() || A.nelMac() || window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    if (!installata || (await A.stato()) !== "chiedi") return;
    if (statoAccount.da_configurare || window.jackOccupato?.()) return void setTimeout(invitoNotifiche, 1500);
    localStorage.setItem("jack_notifiche_chieste", "1");
    const chiudiInvito = () => { scheda.classList.add("via"); setTimeout(() => scheda.remove(), 220); };
    const scheda = h("div", { class: "invito-notifiche", role: "dialog", "aria-label": "Notifiche di Jack" },
      h("span", { class: "imp-sblocca-icona", html: IC.notifiche }),
      h("div", { class: "invito-testo" }, h("strong", {}, "Vuoi le notifiche di Jack?"), h("span", {}, "Per i promemoria e quando finisce di rispondere.")),
      h("div", { class: "invito-azioni" },
        h("button", { type: "button", class: "imp-btn imp-btn-testo", onclick: chiudiInvito }, "Non ora"),
        h("button", { type: "button", class: "imp-btn imp-btn-primario", onclick: async () => { chiudiInvito(); const fatto = await attivaTutto(); if (fatto !== null) avviso(fatto ? "Notifiche attive." : "Va bene: puoi attivarle quando vuoi da Impostazioni › Notifiche."); } }, "Attiva")));
    document.body.append(scheda);
  }
  window.addEventListener("jack-account", () => setTimeout(invitoNotifiche, 4000), { once: true });

  // serviceWorker.ready non finisce mai se nessun service worker copre la pagina: meglio un errore chiaro.
  function swPronto() {
    return Promise.race([navigator.serviceWorker.ready, new Promise((_, no) => setTimeout(
      () => no(new Error("il servizio delle notifiche non è pronto: chiudi e riapri Jack, poi riprova")), 10000))]);
  }
  async function attivaPush(chiave) {
    try {
      if ((await Notification.requestPermission()) !== "granted") { avviso("Permesso negato: puoi cambiarlo dalle impostazioni del browser."); return false; }
      const reg = await swPronto();
      const sub = await window.JackAvvisi.iscrivi(reg, chiave);
      const r = await chiama("/api/push/sottoscrivi", { json: sub.toJSON() });
      if (!r.ok) { try { await sub.unsubscribe(); } catch { /* gia' annullata */ } avviso(r.errore); return false; }
      segnalaSalvato();
      return true;
    } catch (e) {
      console.warn("promemoria", e);
      avviso("Non riesco ad attivare i promemoria: chiudi e riapri Jack, poi riprova.");
      return false;
    }
  }
  async function disattivaPush() {
    try {
      const reg = await swPronto();
      const sub = await reg.pushManager.getSubscription();
      if (sub) { await chiama("/api/push/annulla", { json: { endpoint: sub.endpoint } }); await sub.unsubscribe(); }
    } catch { /* il server la togliera' da solo alla prima consegna fallita */ }
    localStorage.removeItem(window.JackAvvisi.CH_VECCHIA); // spente apposta: non si rifanno da sole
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
      avviso("Stai usando Jack da un po': fai una pausa, stiracchiati e bevi un bicchiere d'acqua.", 14000);
    }
  };
  setInterval(() => { if (!document.hidden) window.contaPausaSecondi(30); }, 30000);

  // ================================================================ Privacy e sicurezza
  // Il browser non mostra il suo banner «Installa»: si installa dalla pagina /scarica (menu dell'account).
  window.addEventListener("beforeinstallprompt", (e) => e.preventDefault());

  function sezionePrivacy(el, viva) {
    const btnPin = ui.bottone(statoPin.impostato ? "Cambia" : "Imposta", async () => {
      await impostaOCambiaPin();
      btnPin.textContent = statoPin.impostato ? "Cambia" : "Imposta";
    });
    // Il primo gruppo c'e' subito: prima arrivava dopo il server e spingeva giu' tutto il resto.
    const a = accountPronto() || {};
    el.append(ui.gruppo("Sicurezza", [
      duePassaggi(a),
      ui.riga("PIN per chat e progetti", "Protegge quelli che blocchi, su tutti i dispositivi.", btnPin),
    ]), gruppoDispositivi(viva), gruppoDati());
    caricaAccount().then((x) => { if (x && x !== a) a.ha_password = x.ha_password; });
  }

  // Mettere Jack nell'app dei codici: col computer si inquadra, dal telefono si tocca (che cosa si vede lo decide lo stile). In fondo il campo
  // per il codice che si legge li'. Il quadrato arriva gia' disegnato dal server: la chiave non passa da nessun altro.
  function campiApp(d) {
    const [svg, neri] = ["svg", "path"].map((x) => document.createElementNS("http://www.w3.org/2000/svg", x));
    svg.setAttribute("viewBox", `-4 -4 ${d.qr.lato + 8} ${d.qr.lato + 8}`); // quattro quadretti bianchi intorno: senza, il telefono non lo legge
    neri.setAttribute("d", d.qr.segno);
    svg.append(neri);
    const negozio = /iPhone|iPad|iPod/.test(navigator.userAgent) ? "https://apps.apple.com/app/google-authenticator/id388497605"
      : "https://play.google.com/store/apps/details?id=com.google.android.apps.authenticator2";
    const codice = ui.campo({ etichetta: "Codice a sei cifre", autocomplete: "one-time-code" });
    codice.input.inputMode = "numeric";
    return [
      h("div", { class: "imp-app-pc" },
        h("p", { class: "imp-nota" }, "Apri sul telefono un'app per i codici, per esempio Google Authenticator, e inquadra il QR qui sotto."),
        h("div", { class: "imp-qr", role: "img", "aria-label": "Codice QR da inquadrare col telefono" }, svg)),
      h("div", { class: "imp-app-telefono" },
        h("a", { class: "imp-btn", href: d.link }, "Aggiungi Jack all'app dei codici"),
        h("p", { class: "imp-nota" }, h("span", {}, "Serve un'app per i codici, per esempio Google Authenticator."), " ",
          h("a", { href: negozio, target: "_blank", rel: "noopener" }, "Scarica l'app"))),
      h("details", { class: "imp-a-mano" }, h("summary", {}, "Preferisci scrivere la chiave a mano?"),
        h("p", { class: "imp-chiave", dir: "ltr", "data-no-traduci": true }, d.segreto.match(/.{1,4}/g).join(" "))),
      codice,
    ];
  }

  // I codici di riserva si leggono solo adesso: il server ne tiene l'impronta. fine: quello che fa «Li ho salvati».
  function elencoRiserve(codici, fine) {
    const elenco = h("ul", { class: "imp-riserve", dir: "ltr", "data-no-traduci": true }, codici.map((c) => h("li", {}, c)));
    const copia = ui.bottone("Copia", async () => {
      try { await navigator.clipboard.writeText(codici.join("\n")); copia.textContent = "Copiato"; } catch { getSelection().selectAllChildren(elenco); }
    });
    return [
      h("p", { class: "imp-nota" }, "Salvali in un posto sicuro: servono se perdi il telefono. Ognuno vale una volta e non li rivedrai."),
      elenco,
      h("div", { class: "imp-azioni" }, copia, ui.bottone("Li ho salvati", () => fine(), "primario")),
    ];
  }

  // Verifica in due passaggi: oltre alla password, il codice di un'app come Google Authenticator.
  function duePassaggi(a) {
    const DOVE = "/api/due-passaggi";
    const tasto = ui.bottone("…", () => {});
    const riserva = ui.riga("Codici di riserva", "…", ui.bottone("Nuovi codici", () => rifai()));
    riserva.hidden = true;
    let acceso = false;
    const segna = (si, restano) => {
      acceso = si;
      if (si) statoAccount.proteggi = null; // accesa da qui: la guida non serve piu'
      tasto.textContent = si ? "Spegni" : "Attiva";
      riserva.hidden = !si;
      riserva.querySelector(".imp-descr").textContent = !restano ? "Li hai usati tutti: senza, se perdi il telefono resti fuori."
        : restano === 1 ? "Te ne resta 1: serve per entrare se perdi il telefono." : `Te ne restano ${restano}: servono per entrare se perdi il telefono.`;
    };
    leggiEMostra(DOVE, (r) => {
      if (r.ok) return segna(!!r.dati?.attivo, r.dati?.riserve);
      tasto.textContent = "–"; // senza rete non si sa se e' accesa
      avviso(r.errore);
    });
    const passwordCampo = () => (a.ha_password ? [ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password" })] : []);

    async function inizia(password) {
      const r = await chiama("/api/due-passaggi/inizia", { json: { password } });
      if (!r.ok) return r.errore;
      const campi = campiApp(r.dati);
      setTimeout(() => modulo("Verifica in due passaggi", {
        campi, testo: "Conferma",
        invia: async (chiudi) => {
          const x = await chiama("/api/due-passaggi/conferma", { json: { codice: campi.at(-1).input.value } });
          if (!x.ok) return x.errore;
          chiudi();
          mostraRiserve(x.dati.recuperi);
          return null;
        },
      }), 0);
      return null;
    }

    function mostraRiserve(codici) {
      segna(true, codici.length);
      rileggi(DOVE);
      const fine = foglio({ titolo: "Codici di riserva", fermo: true }, elencoRiserve(codici, () => fine()));
    }

    function rifai() {
      const pw = passwordCampo();
      const codice = ui.campo({ etichetta: "Codice dall'app", autocomplete: "one-time-code" });
      modulo("Nuovi codici di riserva", {
        nota: "Quelli di prima smettono di funzionare.",
        campi: [...pw, codice], testo: "Crea",
        invia: async (chiudi) => {
          const r = await chiama("/api/due-passaggi/riserve", { json: { password: pw[0] ? pw[0].input.value : "", codice: codice.input.value } });
          if (!r.ok) return r.errore;
          chiudi();
          mostraRiserve(r.dati.recuperi);
          return null;
        },
      });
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
            rileggi(DOVE);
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
    return [ui.riga("Verifica in due passaggi", "All'accesso chiede anche un codice dal telefono.", tasto), riserva];
  }

  // La guida che protegge l'account (app/protezione.py): chi ha un account da prima, aprendo Jack, mette una password nuova e accende il codice
  // dal telefono, un passo dopo l'altro. Mai mentre scrivi, parli o Jack risponde. «Più tardi»: quando torna lo decide il server.
  function proponiGuida() {
    if (!statoAccount.proteggi) return;
    if (window.jackOccupato?.()) return void setTimeout(proponiGuida, 1500);
    guidaProtezione(statoAccount.proteggi);
  }
  // manca: che cosa resta da fare. poi: che cosa si fa quando e' finita (la Gestione, che senza non si apre).
  function guidaProtezione(manca, poi) {
    statoAccount.proteggi = null;
    const TELEFONO = "Un codice dal telefono";
    const PERCHE = "Per entrare, oltre alla password, servirà un codice che leggi sul telefono. Così chi scopre la password resta fuori.";
    let password = "", staccato = false, fatti = 0;
    const titolo = h("strong", { id: "imp-guida-titolo" }), passi = Array.from({ length: manca.password ? 3 : 2 }, () => h("i"));
    let corpo = h("div");
    const el = h("div", { class: "imp-foglio imp-guida", role: "dialog", "aria-modal": "true", "aria-labelledby": "imp-guida-titolo" },
      h("div", { class: "imp-foglio-pannello" }, h("div", { class: "imp-guida-passi", "aria-hidden": "true" }, passi), h("div", { class: "imp-foglio-testa" }, titolo), corpo));
    const chiudi = () => {
      el.remove();
      if (staccato) window.jackRicollegaPc?.(); // con la password nuova questo computer si e' staccato: tra poco Jack chiede se ricollegarlo
    };
    const piuTardi = () => { chiudi(); chiama("/api/protezione/dopo", { method: "POST" }); };
    const mostra = (nome, dentro) => {
      titolo.textContent = nome;
      passi.forEach((p, i) => p.classList.toggle("fatto", i <= fatti));
      corpo.replaceWith(corpo = h("div", { class: "imp-foglio-corpo" }, dentro));
      if (!matchMedia("(pointer: coarse)").matches) corpo.querySelector("input")?.focus(); // sul telefono la tastiera coprirebbe tutto
    };

    // La chiave per l'app dei codici: null se e' andata (si passa a inquadrare), se no perche' no.
    async function prendiChiave() {
      const r = await chiama("/api/due-passaggi/inizia", { json: { password } });
      if (!r.ok) return r.errore;
      const campi = campiApp(r.dati);
      mostra(TELEFONO, dentroModulo({ nota: PERCHE, campi, testo: "Conferma", annulla: "Più tardi",
        invia: async () => {
          const x = await chiama("/api/due-passaggi/conferma", { json: { codice: campi.at(-1).input.value } });
          if (!x.ok) return x.errore;
          fatti++;
          mostra("Codici di riserva", elencoRiserve(x.dati.recuperi, () => { chiudi(); avviso("Fatto: ora il tuo account è più protetto.", 6000); poi?.(); }));
          return null;
        } }, piuTardi));
      return null;
    }
    // Appena cambiata, la password si sa gia'. Se no (l'aveva cambiata un'altra volta), o se il server dice di no, si scrive qui.
    async function codiceDalTelefono() {
      const sbaglio = password ? await prendiChiave() : "";
      if (sbaglio === null) return;
      const pw = ui.campo({ tipo: "password", etichetta: "La tua password", autocomplete: "current-password", valore: password });
      mostra(TELEFONO, dentroModulo({ nota: PERCHE, campi: [pw], testo: "Continua", annulla: "Più tardi", sbaglio,
        invia: () => { password = pw.input.value; return prendiChiave(); } }, piuTardi));
    }

    document.body.append(el);
    if (manca.password) {
      const { campi, salva } = campiPassword();
      mostra("Proteggi il tuo account", dentroModulo({ campi, testo: "Continua", annulla: "Più tardi",
        nota: "Scegli una password nuova, diversa da quelle che usi altrove. Gli altri tuoi dispositivi verranno scollegati: ci rientri con quella nuova.",
        invia: async () => {
          const r = await salva();
          if (r.chiesto || r.errore) return r.errore;
          password = r.nuova;
          staccato = true;
          fatti++;
          await codiceDalTelefono();
          return null;
        } }, piuTardi));
    } else codiceDalTelefono();
  }
  window.addEventListener("jack-account", () => setTimeout(proponiGuida, 700), { once: true });

  function gruppoDispositivi(viva) {
    const corpo = h("div", {}, ui.caricamento());
    const quando = (iso) => new Date(iso).toLocaleString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
    const DOVE = "/api/dispositivi";
    const disegna = (r) => {
      if (!r.ok) return corpo.replaceChildren(ui.riga("Elenco non disponibile al momento"));
      corpo.replaceChildren(...r.dati.dispositivi.map((d) => ui.riga(d.nome,
        d.questo ? "Questo dispositivo" : "Ultimo uso: " + quando(d.ultimo),
        d.questo ? null : ui.bottone("Scollega", async () => {
          const x = await chiama(`${DOVE}/${encodeURIComponent(d.id)}`, { method: "DELETE" });
          if (!x.ok) return avviso(x.errore);
          await aggiorna(rileggi);
        }))));
    };
    let chieste = 0; // conta solo l'ultima richiesta: una partita prima di «Scollega» rimetterebbe quello appena tolto
    const aggiorna = async (chiedi) => {
      const mia = ++chieste;
      const r = await chiedi(DOVE);
      if (mia === chieste && viva()) disegna(r);
    };
    if (ultime.has(DOVE)) disegna(ultime.get(DOVE));
    aggiorna(leggi);
    return ui.gruppo("Dove sei collegato", [corpo, ui.tocca("Esci da tutti gli altri dispositivi", null, async () => {
      const x = await chiama("/api/esci-ovunque", { json: {} });
      if (!x.ok) return avviso(x.errore);
      window.JackAvvisi?.riprendi?.();
      window.jackRicollegaPc?.();
      avviso(x.dati.scollegati ? `Scollegati ${x.dati.scollegati} dispositivi.` : "Eri collegato solo qui.");
      await aggiorna(rileggi);
    }, { pericolo: true })], "Se non riconosci un dispositivo, scollegalo e cambia la password. «Esci da tutti» stacca anche i PC collegati: per ricollegarli tocca «Collega» su ognuno.");
  }

  // Copia settimanale per email: compare solo se il server sa mandare email.
  function rigaBackup() {
    const posto = h("div");
    preferenze.carica().then((d) => {
      if (!d || !preferenze.backup) return posto.remove();
      posto.replaceWith(ui.interruttore("Copia ogni settimana per email",
        "I tuoi dati in un file zip, all'email del tuo account. La prima arriva subito.", !!d.backup_settimanale,
        pref("backup_settimanale")));
    });
    return posto;
  }

  function gruppoDati() {
    return ui.gruppo("I tuoi dati", [
      ui.riga("Scarica i miei dati", "Account, preferenze, memoria, progetti e chat in un file.",
        h("a", { href: "/api/esporta", class: "imp-btn", download: "" }, "Scarica")),
      rigaBackup(),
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
        const prima = conversazioni;
        conversazioneAttivaId = null;
        await caricaElencoConversazioni();
        chatVia(prima.filter((c) => !conversazioni.some((x) => x.id === c.id)).map((c) => c.id));
        await apriLaPrimaDisponibile();
        avviso(`Chat eliminate: ${esito.eliminate}.` + (esito.saltate ? ` ${esito.saltate} protette dal PIN non sono state toccate.` : ""));
      }, "pericolo")),
    ], "Non vendiamo i tuoi dati e non li usiamo per la pubblicità.");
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

  // ================================================================ Piano
  // «foto» e «video» si riempiono coi numeri del server (account.media), sempre allineati ai limiti veri.
  const PIANI = [
    { id: "gratis", nome: "Gratis", prezzo: "0 €", per: "Per conoscere Jack",
      punti: ["Chat, ricerca sul web e lettura di file", "crediti", "sito", "Scrive e corregge codice e programmi", "Siti, app e giochi: tre bozze gratis ogni volta", "foto", "allegati", "Memoria, promemoria e voce"] },
    // Dal Plus in su ogni carta dice cosa c'è IN PIÙ del piano sotto: le funzioni nuove e i numeri che crescono.
    { id: "plus", nome: "Plus", prezzo: "20 €", per: "Per chi lo usa ogni giorno", consigliato: true,
      aFondo: ["Ragiona a fondo sulle domande difficili"],
      funzioni: ["Jack Code: lavora sul tuo computer, nei tuoi file", "La squadra di Jack: 4 mani che lavorano insieme",
        "Collega le tue app: social, cose da fare, file e tante altre", "Siti, app e giochi compresi, e un sito sempre online"] },
    // I vantaggi di Pro e Max (21/12/2026): gli stessi numeri di ragionamento.SOGLIA_PIANO, lavori.MAX_ATTIVI_PIANO e squadra.MANI.
    { id: "pro", nome: "Pro", prezzo: "100 €", per: "Per lavori lunghi e difficili",
      aFondo: ["Ragiona a fondo più spesso, anche sulle domande a metà tra facili e difficili"],
      funzioni: ["Il limite delle ore riparte ogni 4 ore, non ogni 6", "Fino a 5 lavori in sottofondo insieme",
        "La squadra di Jack con 10 mani"] },
    { id: "max", nome: "Max", prezzo: "200 €", per: "Per usarlo senza pensieri",
      aFondo: ["Ragiona a fondo appena una domanda chiede di pensare"],
      funzioni: ["Nessun limite a ore: conta solo quello della settimana", "Fino a 8 lavori in sottofondo insieme", "La squadra di Jack con 20 mani"] },
  ];
  const fotoTesto = (f) => `${f.al_giorno} foto al giorno`;
  const videoTesto = (v) => `${v.a_settimana} video a settimana da ${v.secondi} secondi`;
  const numero = (n) => Number(n || 0).toLocaleString(window.LOCALE_APP || "it-IT");
  // I crediti non si mostrano mai: si parla di «uso», in percentuale o in confronto tra piani. I numeri sono nei Termini.
  // Gratis: i primi messaggi del giorno con le risposte migliori, poi piu' semplici (crediti.SOGLIA_RISERVE_GRATIS).
  // Il Gratis a gradini (app/gratis.py) ha la settimana e le 6 ore, non il giorno: lo dice il server, e i testi lo seguono.
  const gradini = (c) => !!c?.piani?.gratis?.extra;
  const limitiTesto = (c) => (gradini(c)
    ? "Gratis, Plus e Pro hanno due limiti: uno di poche ore (6 con Gratis e Plus, 4 con Pro), che si ricarica da solo, e uno della settimana, che riparte lunedì. Max ha solo quello della settimana. In «Il tuo uso» vedi a che punto sei, in percentuale. Le domande semplici consumano poco; il ragionamento profondo, i file lunghi e le chat lunghe di più. Le foto hanno i loro limiti a parte. Come si misura l'uso, piano per piano, è scritto nei Termini di servizio."
    : "Plus e Pro hanno due limiti: uno di poche ore (6 con Plus, 4 con Pro), che si ricarica da solo, e uno della settimana, che riparte lunedì. Max ha solo quello della settimana, il Gratis solo quello del giorno, che riparte a mezzanotte. In «Il tuo uso» vedi a che punto sei, in percentuale. Le domande semplici consumano poco; il ragionamento profondo, i file lunghi e le chat lunghe di più. Le foto hanno i loro limiti a parte. Come si misura l'uso, piano per piano, è scritto nei Termini di servizio.");
  const fermoTesto = (c) => (gradini(c)
    ? "Jack si ferma finché il limite riparte: quello delle ore dopo 6 ore con Gratis e Plus e dopo 4 con Pro, quello della settimana lunedì. Se hai scritto qualcosa, puoi chiedergli di risponderti appena riparte. I lavori lunghi vanno in pausa e riprendono da soli. Se non vuoi aspettare, con Plus, Pro e Max puoi continuare subito usando il credito: vedi il prezzo prima."
    : "Jack si ferma finché il limite riparte: quello delle ore dopo 6 ore con Plus e 4 con Pro, quello della settimana lunedì, quello di Gratis a mezzanotte. Se hai scritto qualcosa, puoi chiedergli di risponderti appena riparte. I lavori lunghi vanno in pausa e riprendono da soli. Se non vuoi aspettare, con Plus, Pro e Max puoi continuare subito usando il credito: vedi il prezzo prima.");
  const creditiTesto = (c) => (gradini(c) ? "Un uso di base ogni settimana, che riparte il lunedì"
    : c?.soglia_riserve && c.piani?.gratis?.giorno
    ? `${numero(c.soglia_riserve)} messaggi al giorno con le risposte migliori, poi più semplici fino a ${numero(c.piani.gratis.giorno)}`
    : "Un uso di base, che si ricarica da solo ogni poche ore");
  const volte = (r) => String(+r.toFixed(1)).replace(".", ",");
  // Allegati: «video di 1 ora (2 GB) e file fino a 500 MB, 25 GB per i tuoi file».
  const mbTesto = (mb) => (mb >= 1024 ? `${String(+(mb / 1024).toFixed(1)).replace(".", ",")} GB` : `${mb} MB`);
  const minutiTesto = (n) => (n >= 60 ? (n === 60 ? "1 ora" : `${n / 60} ore`) : `${n} minuti`);
  const allegatiTesto = (r, archivio) => `Allegati: video di ${minutiTesto(r.video_minuti)} (${mbTesto(r.video_mb)}), file fino a ${mbTesto(r.file_mb)}`
    + (archivio ? `, ${r.spazio_gb} GB di spazio` : "");
  // Gratis: cosa comprende. Dal Plus in su: «Tutto quello di X, e in più:» con le differenze vere, dai numeri del server.
  // Ogni voce è una frase intera, così si traduce bene in tutte le lingue.
  // profondo: il ragionamento profondo e' acceso sul server? Se no non si promette (piani.ragionamento_profondo_attivo).
  function puntiDi(p, m, c, al, profondo) {
    if (!p.funzioni) {
      return p.punti.map((x) => (x === "foto" ? m && fotoTesto(m.foto[p.id])
        : x === "allegati" ? al && allegatiTesto(al.piani[p.id], al.archivio)
        : x === "sito" ? gradini(c) && "Un sito a settimana con una modifica, finché c'è disponibilità nel mese"
        : x === "crediti" ? c && creditiTesto(c, p.id) : x)).filter(Boolean);
    }
    const sotto = PIANI[PIANI.findIndex((x) => x.id === p.id) - 1];
    const punti = [...(profondo ? p.aFondo : []), ...p.funzioni];
    if (c) {
      const r = c.piani[p.id].settimana / c.piani[sotto.id].settimana;
      punti.push(sotto.id === "gratis" ? (profondo ? "Molto più uso di Gratis, anche col ragionamento profondo" : "Molto più uso di Gratis")
        : r >= 2.05 ? `${volte(r)} volte l'uso di ${sotto.nome}`
        : r >= 1.95 ? `Il doppio dell'uso di ${sotto.nome}`
        : `Quasi il doppio dell'uso di ${sotto.nome}`);
    }
    if (m) {
      const f = m.foto[p.id], fs = m.foto[sotto.id];
      punti.push(`${fotoTesto(f)} (${sotto.nome}: ${fs.al_giorno})`);
      if (m.foto_qualita_attive && sotto.id === "gratis") punti.push("Foto top, col modello migliore: usano l'uso del piano");
      if (m.video_attivi) {
        const v = m.video[p.id], vs = m.video[sotto.id];
        punti.push(vs.a_settimana ? `${videoTesto(v)}, in ${v.qualita} (${sotto.nome}: ${vs.a_settimana} da ${vs.secondi} secondi)`
          : `Video creati da Jack: ${v.a_settimana} a settimana da ${v.secondi} secondi, in ${v.qualita}`);
      }
    }
    if (al) {
      const r = al.piani[p.id], rs = al.piani[sotto.id];
      if (al.archivio && r.video_minuti > rs.video_minuti) { // senza archivio ogni file si ferma a 20 MB: un'ora di video non ci sta
        punti.push(rs.video_un_giorno && !r.video_un_giorno
          ? `Video allegati fino a ${minutiTesto(r.video_minuti)}, che restano nella chat (${sotto.nome}: ${minutiTesto(rs.video_minuti)}, per un giorno)`
          : `Video allegati fino a ${minutiTesto(r.video_minuti)} (${sotto.nome}: ${minutiTesto(rs.video_minuti)})`);
      }
      if (r.file_mb > rs.file_mb) punti.push(`File allegati fino a ${mbTesto(r.file_mb)} (${sotto.nome}: ${mbTesto(rs.file_mb)})`);
      if (r.al_giorno > rs.al_giorno) punti.push(`${numero(r.al_giorno)} file allegati al giorno (${sotto.nome}: ${numero(rs.al_giorno)})`);
      if (al.archivio && r.spazio_gb > rs.spazio_gb) punti.push(`${r.spazio_gb} GB per i tuoi file (${sotto.nome}: ${rs.spazio_gb} GB)`);
    }
    return punti;
  }
  // [voce, gratis, plus, pro, max, arriva coi piani a pagamento?]
  function confronto(m, c, al, profondo) {
    const per = (f) => PIANI.map((p) => f(p.id));
    const allegati = al ? [
      ["Video allegati", ...per((id) => `${minutiTesto(al.piani[id].video_minuti)}, ${mbTesto(al.piani[id].video_mb)}`)],
      ["Documenti e audio", ...per((id) => `fino a ${mbTesto(al.piani[id].file_mb)}`)],
      ["File in un messaggio", ...per((id) => String(al.piani[id].per_messaggio))],
      ["File allegati al giorno", ...per((id) => numero(al.piani[id].al_giorno))],
      al.archivio && ["Spazio per i tuoi file", ...per((id) => `${al.piani[id].spazio_gb} GB`)],
    ].filter(Boolean) : [];
    const crediti = c ? [
      ["Uso incluso", ...per((id) => (id === "gratis" ? "Di base" : id === "plus" ? "Ampio"
        : `${volte(c.piani[id].settimana / c.piani.plus.settimana)} volte Plus`))],
      ["Limite a ore", ...per((id) => (c.piani[id].ore ? `Ogni ${c.piani[id].ore} ore` : "Nessuno"))],
    ] : [];
    const media = m ? [
      ["Foto create al giorno", ...per((id) => String(m.foto[id].al_giorno))],
      m.foto_qualita_attive && ["Foto top (modello migliore)", ...per((id) => (id === "gratis" ? 0 : "Con l'uso del piano"))],
      m.video_attivi && ["Video a settimana", ...per((id) => (m.video[id].a_settimana ? `${m.video[id].a_settimana} da ${m.video[id].secondi} s` : 0))],
    ].filter(Boolean) : [];
    // Una riga con una voce sola è il titolo di un gruppo, come nelle tabelle dei piani delle altre app.
    return [
      ["Funzioni"],
      ["Chat, ricerca sul web e lettura di file", 1, 1, 1, 1],
      ["Memoria e promemoria", 1, 1, 1, 1],
      ["Parla con Jack a voce", 1, 1, 1, 1],
      ["Scrive e corregge codice e programmi", 1, 1, 1, 1],
      ...(profondo ? [["Ragionamento profondo", 0, 1, 1, 1]] : []),
      ["Jack Code", 0, 1, 1, 1],
      ["App collegate", 0, 1, 1, 1],
      ...(crediti.length ? [["Uso"], ...crediti] : []),
      ["Siti, app e giochi creati da Jack"],
      ["Tre bozze da scegliere", 1, 1, 1, 1],
      ["Il lavoro finito", "A prezzo fisso", "Compreso", "Compreso", "Compreso", true],
      ["Un sito sempre online", "A prezzo fisso", 1, 1, 1, true],
      ...(media.length ? [[m.video_attivi ? "Foto e video creati da Jack" : "Foto create da Jack"], ...media] : []),
      ...(allegati.length ? [["File che alleghi"], ...allegati] : []),
    ];
  }
  // «Il tuo uso»: le stesse righe del riquadro accanto al nome (uso.js), ognuna con la sua orbita, la percentuale e quando riparte.
  // Le foto (oggi) e i video (questa settimana).
  function usoMedia({ media: m, crediti: c, piano }, limiti) {
    if (!m || m.senza_limiti) return null;
    const U = window.JackUso, v = m.video[piano], foto = limiti.find((x) => x.tipo === "foto");
    if (!foto) return null;
    // Le foto top non hanno un limite loro: usano l'uso del piano (qui sopra).
    if (m.foto_qualita_attive && piano !== "gratis") foto.nota = "Le foto top usano l'uso del piano; quando finisce sono in qualità standard.";
    return h("div", { class: "piani-uso" },
      U.scheda(foto),
      m.video_attivi && U.scheda(v.a_settimana ? { nome: "Video di questa settimana", quota: U.quota(m.video_usati, v.a_settimana), ...U.lunedi(c) }
        : { nome: "Video", valore: "Dal piano Plus", nota: `Con Plus ne crei ${m.video.plus.a_settimana} a settimana.` }));
  }
  // File allegati oggi e spazio occupato dai tuoi file. Lo spazio, se il server non l'ha ancora contato, arriva dopo.
  function usoAllegati({ allegati: al, crediti: c }) {
    if (!al || al.senza_limiti) return null;
    const U = window.JackUso, r = al.mio;
    const spazio = h("div", {});
    const disegnaSpazio = (usato) => {
      const totale = r.spazio_gb * 1073741824;
      const testo = usato >= 1073741824 ? `${String(+(usato / 1073741824).toFixed(1)).replace(".", ",")} GB` : `${Math.round(usato / 1048576)} MB`;
      spazio.replaceChildren(U.scheda({ nome: "Spazio per i tuoi file", quota: U.quota(usato, totale), quando: `${testo} di ${r.spazio_gb} GB`,
        nota: "Cancellando una chat se ne vanno anche i suoi file." + (r.video_un_giorno ? " I video allegati restano un giorno." : "") }));
    };
    if (al.archivio) {
      if (al.spazio_usato !== null && al.spazio_usato !== undefined) disegnaSpazio(al.spazio_usato);
      else fetch("/api/allegati/limiti").then((x) => (x.ok ? x.json() : null)).then((d) => d && d.spazio_usato !== null && disegnaSpazio(d.spazio_usato)).catch(() => {});
    }
    return h("div", { class: "piani-uso" },
      U.scheda({ nome: "File allegati oggi", quota: U.quota(al.usati_oggi, r.al_giorno), ...U.mezzanotte(c) }),
      al.archivio ? spazio : null);
  }
  function quantoAllegare(al) {
    const r = al.mio;
    return `Con il tuo piano: video fino a ${minutiTesto(r.video_minuti)} e ${mbTesto(r.video_mb)}, documenti e audio fino a ${mbTesto(r.file_mb)}, `
      + `foto fino a ${mbTesto(r.foto_mb)}; ${r.per_messaggio} file in un messaggio e ${numero(r.al_giorno)} al giorno.`
      + (al.archivio ? ` I tuoi file possono occupare ${r.spazio_gb} GB.` : "")
      + " Dei file lunghi Jack legge subito l'inizio e il resto quando serve, anche nei messaggi dopo."
      + (r.video_un_giorno ? " Con Gratis i video allegati restano un giorno, poi si cancellano da soli." : "")
      + " Cancellando una chat se ne vanno anche i suoi file.";
  }
  // I limiti del piano, solo quelli che possono fermarti davvero. Il credito in euro ha la sua pagina (credito.js).
  function usoCrediti({ crediti: c }, limiti) {
    if (!c || c.senza_limiti || c.batteria_rimasti === undefined) return null;
    const U = window.JackUso;
    return h("div", { class: "piani-uso" },
      limiti.filter((x) => x.tipo !== "foto").map(U.scheda), consumi(c));
  }
  // Cosa ha consumato di piu' questa settimana, e come far durare di piu' l'uso.
  function consumi(c) {
    const voci = c.per_tipo || [];
    const totale = voci.reduce((s, v) => s + v.crediti, 0);
    if (!totale) return null;
    return h("details", { class: "piani-consumi" },
      h("summary", {}, "Cosa consuma di più", h("span", { html: IC.freccia })),
      h("ul", {}, voci.map((v) => h("li", {}, h("span", {}, v.voce), h("b", {}, `${Math.round((v.crediti / totale) * 100)}%`)))),
      h("p", {}, "Per farlo durare di più: una chat nuova per ogni argomento (le chat lunghe costano di più a ogni risposta), "
        + "e le domande semplici in poche parole. Il ragionamento più profondo lavora sulle domande impegnative: lì vale la spesa."));
  }
  // ---------------------------------------------------------------- pagamenti (pagine di Stripe: Jack non vede mai la carta)
  const euro = (centesimi) => `${numero(Math.round((centesimi || 0) / 100))} €`;
  const nomePiano = (id) => PIANI.find((p) => p.id === id)?.nome || "Gratis";
  const ORDINE_PIANI = PIANI.map((p) => p.id);
  // Su una pagina di Stripe: il pulsante resta fermo mentre si apre.
  async function vaiA(url) {
    window.location.href = url;
    await new Promise((ok) => window.addEventListener("pageshow", ok, { once: true })); // tornando indietro torna normale
  }
  // Dopo un pagamento o un cambio: dati nuovi e menu allineato (Jack Code compare o sparisce).
  async function annunciaAccount() {
    await caricaAccount();
    window.dispatchEvent(new CustomEvent("jack-account", { detail: statoAccount }));
  }
  async function aggiornaPiano() {
    await annunciaAccount();
    if (!radice.hidden) mostra("abbonamento", false, true);
  }

  // Abbonamento: si apre la pagina di Stripe, oppure (se c'e' gia') si cambia piano subito.
  async function scegliPiano(id, extra = {}) {
    const r = await chiama("/api/pagamenti/piano", { json: { piano: id, ...extra } });
    if (!r.ok) return r.errore;
    if (r.dati.testo) avviso(r.dati.testo, 9000);
    if (r.dati.url) return vaiA(r.dati.url);
    await aggiornaPiano();
    return null;
  }
  // Abbonamento nuovo: prima il riepilogo e la casella con cui si chiede di iniziare subito.
  function chiediAbbonamento(p, pag) {
    const pagaDopo = p.id === "plus" && pag.plus_paghi_dal;
    // Ogni mese o ogni anno (un mese in regalo): la scelta e' qui, non sulle schede, per tenerle semplici.
    let annuale = false;
    const annoPrezzo = pag.prezzi_anno?.[p.id];
    const nota = h("p", { class: "imp-nota" });
    const scriviNota = () => {
      const periodo = annuale ? "anno" : "mese";
      nota.textContent = `${euro(annuale ? annoPrezzo : pag.prezzi?.[p.id])} ${annuale ? "all'anno" : "al mese"}, IVA inclusa. `
        + (pagaDopo ? `Non perdi la prova: paghi la prima volta il ${pag.plus_paghi_dal}. ` : `Paghi adesso il primo ${periodo}. `)
        + `Si rinnova da solo ogni ${periodo}; lo disdici quando vuoi, con un clic, e resta attivo fino alla fine del ${periodo} pagato.`
        + " Se hai un codice sconto, lo scrivi nella pagina di pagamento.";
    };
    scriviNota();
    const periodo = annoPrezzo ? ui.segmenti([["mese", "Ogni mese"], ["anno", "Ogni anno · 1 mese in regalo"]], "mese",
      (v) => { annuale = v === "anno"; scriviNota(); }, "Ogni quanto pagare") : null;
    const consenso = casellaConsenso(pagaDopo
      ? `Ho almeno 18 anni (o il permesso di un genitore). Voglio iniziare subito. So che il primo addebito è il ${pag.plus_paghi_dal} e che, se recedo entro 14 giorni, pago solo i giorni già avuti dopo quella data.`
      : "Ho almeno 18 anni (o il permesso di un genitore). Voglio iniziare subito. So che, se recedo entro 14 giorni, pago solo i giorni che ho già avuto e il resto mi viene rimborsato.");
    modulo(`Abbonarti a ${p.nome}?`, {
      campi: [periodo, nota, consenso].filter(Boolean),
      testo: "Vai al pagamento",
      invia: async (chiudi) => {
        if (!consenso.si()) return SPUNTA;
        const errore = await scegliPiano(p.id, { consenso: true, annuale });
        if (errore) return errore;
        chiudi();
        return null;
      },
    });
  }

  // «Recedi dal contratto qui» (Codice del consumo, art. 54-bis): nome, contratto, email per la ricevuta, poi
  // un bottone a parte, «Conferma recesso».
  function recedi(pag, emailAccount) {
    const contratti = pag.recesso || [];
    if (!contratti.length) return;
    const nome = ui.campo({ etichetta: "Nome e cognome", autocomplete: "name", max: 120 });
    const email = ui.campo({ tipo: "email", etichetta: "Email per la ricevuta", valore: emailAccount || "", autocomplete: "email" });
    let scelto = contratti[0].id;
    const spiega = h("p", { class: "imp-nota" });
    const descrivi = () => {
      spiega.textContent = scelto === "abbonamento"
        ? "L'abbonamento si chiude subito e torni a Gratis. Ti rimborsiamo la parte che non hai usato (se eri in prova non hai pagato niente)."
        : "Si toglie la parte di questo acquisto che non hai ancora usato, e ti rimborsiamo quella.";
    };
    const scelta = contratti.length === 1
      ? h("div", { class: "imp-recesso-contratto" }, h("span", { class: "imp-descr" }, "Contratto"), h("strong", {}, contratti[0].testo))
      : h("fieldset", { class: "imp-recesso-scelta" }, h("legend", { class: "imp-descr" }, "Da quale contratto?"),
        contratti.map((c, i) => h("label", {}, h("input", { type: "radio", name: "recesso", value: c.id, checked: i === 0,
          onchange: () => { scelto = c.id; descrivi(); } }), h("span", {}, c.testo, h("small", {}, ` · fino al ${c.fino}`)))));
    descrivi();
    modulo("Recedi dal contratto", {
      nota: "Hai 14 giorni per ripensarci, senza dare spiegazioni. Appena confermi ti mandiamo per email la ricevuta, con data e ora.",
      campi: [nome, email, scelta, spiega],
      testo: "Conferma recesso",
      variante: "pericolo",
      invia: async (chiudi) => {
        const r = await chiama("/api/pagamenti/recesso", { json: { contratto: scelto, nome: nome.input.value.trim(), email: email.input.value.trim() } });
        if (!r.ok) return r.errore;
        chiudi();
        avviso(r.dati.testo, 14000);
        await aggiornaPiano();
        return null;
      },
    });
  }

  function chiediCambio(ab, id, prezziMese, carta, prezziAnno) {
    // Chi paga ogni anno resta annuale anche cambiando piano.
    const prezzi = ab.annuale && prezziAnno ? prezziAnno : prezziMese;
    const nuovo = nomePiano(id), prezzo = ab.annuale && !ab.poi_mese ? `${euro(prezzi[id])} all'anno` : `${euro(prezziMese[id])} al mese`;
    const resta = id === ab.piano_ora;  // c'era un passaggio a un piano piu' basso: si annulla
    const sale = ORDINE_PIANI.indexOf(id) > ORDINE_PIANI.indexOf(ab.piano_ora);
    // Quanto si paga adesso salendo: la differenza di prezzo per la parte di mese che resta (come la calcola Stripe).
    const [inizio, fine] = (ab.periodo || []).map((x) => Date.parse(x));
    const pagatoOra = ab.piano === ab.piano_ora ? ab.prezzo : prezzi[ab.piano_ora];
    const differenza = inizio && fine > Date.now() ? (prezzi[id] - pagatoOra) * Math.min(1, (fine - Date.now()) / (fine - inizio)) : 0;
    const conCarta = carta ? `, con ${carta}` : "";
    let nota = resta ? `Annulli il passaggio a ${nomePiano(ab.piano)}: resti su ${nuovo} anche dopo il ${ab.rinnovo}, a ${prezzo}.`
      : sale && ab.in_prova ? `Passi subito a ${nuovo}. La prova gratuita finisce qui: adesso paghi ${euro(prezzi[id])}${conCarta}, e poi ogni ${ab.annuale ? "anno" : "mese"} da oggi.`
      : sale && differenza > 0 ? `Passi subito a ${nuovo}. Adesso paghi circa ${numero(Math.max(1, Math.round(differenza / 100)))} €${conCarta}: la differenza per i giorni che restano fino al ${ab.rinnovo}. Dal ${ab.rinnovo}, ${prezzo}.`
      : sale ? `Passi subito a ${nuovo}. Adesso paghi solo la differenza per i giorni che restano fino al ${ab.rinnovo}${conCarta}. Dal ${ab.rinnovo}, ${prezzo}.`
      : `Fino al ${ab.rinnovo} resti su ${nomePiano(ab.piano_ora)}, che hai già pagato. Poi passi a ${nuovo}: ${prezzo}.`;
    if (ab.disdetto) nota += " L'abbonamento si riattiva e si rinnova da solo.";
    modulo(resta ? `Restare su ${nuovo}?` : `Passare a ${nuovo}?`, {
      nota, testo: resta ? `Resta su ${nuovo}` : `Passa a ${nuovo}`,
      invia: async (chiudi) => {
        const errore = await scegliPiano(id);
        if (errore) return errore;
        chiudi();
      },
    });
  }
  // Lo stesso piano, pagato ogni anno (da subito) o ogni mese (quando finisce l'anno gia' pagato).
  function chiediPeriodo(ab, pag) {
    const anno = pag.prezzi_anno[ab.piano], mese = pag.prezzi[ab.piano], nome = nomePiano(ab.piano);
    const versoAnno = !ab.annuale || ab.poi_mese;
    const [inizio, fine] = (ab.periodo || []).map((x) => Date.parse(x));
    const resta = inizio && fine > Date.now() ? Math.round((ab.prezzo * Math.min(1, (fine - Date.now()) / (fine - inizio))) / 100) : 0;
    const conCarta = pag.carta ? `, con ${pag.carta}` : "";
    const nota = ab.poi_mese ? `Il ${ab.rinnovo} si rinnova per un altro anno, a ${euro(ab.prezzo)}. Lo disdici quando vuoi.`
      : ab.in_prova ? `Fino al ${ab.rinnovo} è ancora gratis. Poi paghi ${euro(versoAnno ? anno : mese)} ${versoAnno ? "all'anno" : "al mese"}, IVA inclusa.`
      : versoAnno ? `Adesso paghi circa ${numero(Math.max(1, Math.round(anno / 100) - resta))} €${conCarta}: ${euro(anno)} per un anno, meno i giorni di questo mese che non hai ancora usato. L'anno parte da oggi e si rinnova da solo; lo disdici quando vuoi e resta attivo fino alla fine.`
      : `L'anno che hai pagato resta fino al ${ab.rinnovo}. Da quel giorno paghi ${euro(mese)} al mese, IVA inclusa. Adesso non paghi niente.`;
    modulo(ab.poi_mese ? "Restare all'anno?" : versoAnno ? `Pagare ${nome} ogni anno?` : `Tornare a pagare ${nome} ogni mese?`, {
      nota, testo: ab.poi_mese ? "Resta all'anno" : versoAnno ? "Passa all'anno" : "Torna al mese",
      invia: async (chiudi) => {
        const r = await chiama("/api/pagamenti/periodo", { json: { annuale: versoAnno } });
        if (!r.ok) return r.errore;
        chiudi();
        if (r.dati.testo) avviso(r.dati.testo, 9000);
        if (r.dati.url) return vaiA(r.dati.url);
        await aggiornaPiano();
        return null;
      },
    });
  }

  function chiediDisdetta(ab) {
    const dal = giornoIntero(accountPronto()?.creato);
    modulo("Disdire l'abbonamento?", {
      nota: `Resti su ${nomePiano(ab.piano_ora)} fino al ${ab.rinnovo}, poi torni a Gratis. `
        + (ab.in_prova ? "Non paghi niente: sei ancora in prova. " : "Non ti verrà addebitato più niente. ")
        + "Chat, memoria, progetti e credito restano tutti, e ti riabboni quando vuoi.",
      campi: dal ? [h("p", { class: "imp-nota", style: "margin-top:0;text-wrap:balance" }, conDal(`Con Gratis resti comunque con Jack, dal ${dal}.`))] : [],
      testo: "Disdici", variante: "pericolo",
      invia: async (chiudi) => {
        const r = await chiama("/api/pagamenti/disdici", { json: {} });
        if (!r.ok) return r.errore;
        chiudi();
        avviso(r.dati.testo, 9000);
        await aggiornaPiano();
      },
    });
  }
  // Rinnovo non pagato e 7 giorni finiti (pag.sospeso): il piano e' gia' fermo, qui si chiude anche l'abbonamento.
  function chiediChiusura(sospeso) {
    modulo("Chiudere l'abbonamento?", {
      nota: `${nomePiano(sospeso.piano)} è già fermo. Chiudendo l'abbonamento non ti verrà più addebitato. Chat, memoria, progetti e credito restano tutti.`,
      testo: "Disdici", variante: "pericolo",
      invia: async (chiudi) => {
        const r = await chiama("/api/pagamenti/disdici", { json: {} });
        if (!r.ok) return r.errore;
        chiudi();
        avviso(r.dati.testo, 9000);
        await aggiornaPiano();
      },
    });
  }
  async function riattiva() {
    const r = await chiama("/api/pagamenti/disdici", { json: { riattiva: true } });
    if (!r.ok) return avviso(r.errore);
    avviso(r.dati.testo, 7000);
    await aggiornaPiano();
  }
  // «Carta e fatture»: il portale clienti di Stripe.
  async function apriPortale() {
    const r = await chiama("/api/pagamenti/portale", { json: {} });
    if (!r.ok) return avviso(r.errore);
    await vaiA(r.dati.url);
  }

  // «Grazie a te» (static/grazie.js), a tutto schermo per chi si e' appena abbonato: il file si carica solo al ritorno
  // dal pagamento, mentre Stripe risponde. Se non c'e' entro un secondo e mezzo vale il messaggio breve di sempre, e se
  // arriva dopo non si apre piu' niente. Risponde se la schermata si e' aperta davvero.
  let appenaAbbonato = false;
  const caricaGrazie = () => new Promise((ok) => document.head.append(h("script", {
    src: "/static/grazie.js", onload: () => ok(window.jackGrazie), onerror: () => ok(null),
  })));
  async function ringrazia(caricamento, d, ogni) {
    const mostraGrazie = await Promise.race([caricamento, new Promise((ok) => setTimeout(ok, 1500))]);
    if (!mostraGrazie) return false;
    const p = preferenze.dati || {};
    try {
      mostraGrazie({
        nome: (p.nome_preferito || "").trim() || (p.nome_completo || "").trim().split(/\s+/)[0],
        piano: nomePiano(d.piano), creato: account.creato, ogni, gratisFino: d.paghi_dal,
        lavoro: () => $("input-messaggio").focus(),
        idea: () => { segnalaProblema("", { tipo: "idea" }); document.querySelector(".imp-foglio textarea")?.focus(); },
      });
      return true;
    } catch { // un browser troppo vecchio: chi ha pagato deve comunque sapere com'e' andata
      document.querySelector("dialog.grazie")?.remove();
      return false;
    }
  }

  // Ritorno da una pagina di Stripe: Jack chiede a Stripe com'e' andata (non si fida dell'indirizzo) e lo dice.
  async function ritornoPagamento() {
    const q = new URLSearchParams(location.search);
    const tipo = ["crediti", "abbonamento", "carta", "pagamenti"].find((k) => q.has(k));
    if (!tipo) return;
    const esito = q.get(tipo);
    const sessione = q.get("sessione") || "", lavoro = q.get("lavoro") || "", stile = q.get("stile") || "";
    for (const k of [tipo, "sessione", "lavoro", "stile"]) q.delete(k);
    history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q : "") + location.hash);
    if (tipo === "pagamenti") {  // dal portale di Stripe: la carta o l'abbonamento possono essere cambiati
      await chiama("/api/pagamenti/sincronizza", { json: {} });
      await annunciaAccount();
      return apri("abbonamento");
    }
    if (esito !== "ok") {
      return avviso({
        crediti: "Pagamento annullato: non ti è stato addebitato niente.",
        abbonamento: "Abbonamento non attivato: non ti è stato addebitato niente.",
        carta: "Carta non salvata: la ricarica da sola resta spenta.",
      }[tipo], 6000);
    }
    appenaAbbonato = tipo === "abbonamento";
    const grazie = appenaAbbonato ? caricaGrazie() : null;
    if (appenaAbbonato) preferenze.carica(); // per chiamarti per nome
    for (let tentativo = 0; tentativo < 6; tentativo++) {
      const r = await chiama("/api/pagamenti/conferma", { json: { sessione } });
      if (!r.ok) return avviso(r.errore);
      const d = r.dati;
      if (d.pagato || d.attivo || d.salvata) {
        // Prima i dati freschi dell'account: dicono se l'abbonamento appena fatto si paga ogni anno o ogni mese
        // (prima il messaggio diceva sempre «ogni mese», anche a chi aveva appena scelto l'anno). Una lettura
        // partita prima della conferma direbbe ancora il piano di prima: la si lascia finire e si rilegge.
        await richieste.get("/api/whoami");
        const prima = account;
        await annunciaAccount();
        // Se la lettura fresca non riesce («account» resta quello di prima, magari col vecchio abbonamento) o non
        // dice l'abbonamento, il messaggio non dice ogni quanto si rinnova: mai una cosa che puo' essere falsa.
        if (d.tipo === "crediti") { window.JackCredito?.tornato(lavoro, stile); return lavoro ? undefined : apri("credito"); }
        const ab = d.tipo === "abbonamento" && account !== prima ? account?.pagamenti?.abbonamento : null;
        const ogni = !ab ? "" : ab.annuale ? "anno" : "mese";
        if (d.tipo === "abbonamento" && await ringrazia(grazie, d, ogni)) return; // le frasi qui sotto stanno anche in grazie.js
        avviso(d.tipo === "abbonamento" && ogni === "anno" ? (d.paghi_dal ? `Fatto: ora hai ${nomePiano(d.piano)}. Fino al ${d.paghi_dal} è ancora gratis, poi si rinnova da solo ogni anno. Lo disdici quando vuoi.`
            : `Fatto: ora hai ${nomePiano(d.piano)}. Si rinnova da solo ogni anno, e lo disdici quando vuoi.`)
          : d.tipo === "abbonamento" && ogni === "mese" ? (d.paghi_dal ? `Fatto: ora hai ${nomePiano(d.piano)}. Fino al ${d.paghi_dal} è ancora gratis, poi si rinnova da solo ogni mese. Lo disdici quando vuoi.`
            : `Fatto: ora hai ${nomePiano(d.piano)}. Si rinnova da solo ogni mese, e lo disdici quando vuoi.`)
          : d.tipo === "abbonamento" ? (d.paghi_dal ? `Fatto: ora hai ${nomePiano(d.piano)}. Fino al ${d.paghi_dal} è ancora gratis, poi si rinnova da solo. Lo disdici quando vuoi.`
            : `Fatto: ora hai ${nomePiano(d.piano)}. Si rinnova da solo, e lo disdici quando vuoi.`)
          : d.ricarica ? "Carta salvata: la ricarica da sola è accesa." : "Carta salvata.", 8000);
        return apri(d.ricarica ? "credito" : "abbonamento");
      }
      await new Promise((ok) => setTimeout(ok, 2000)); // alcuni metodi di pagamento confermano dopo qualche secondo
    }
    avviso(tipo === "crediti" ? "Il pagamento è in lavorazione: il credito arriva appena Stripe lo conferma."
      : tipo === "abbonamento" ? "Il pagamento è in lavorazione: il piano si attiva appena Stripe lo conferma."
      : "La carta non risulta salvata: riprova da Impostazioni › Credito.", 8000);
  }
  const durata = (s) => {
    const m = Math.round((s || 0) / 60);
    return m < 1 ? "0 min" : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
  };
  const provaAttiva = (a) => (a?.prova && new Date(a.prova.fino) > new Date() ? a.prova : null);
  function giorniRimasti(p) {
    const g = Math.ceil((new Date(p.fino) - Date.now()) / 86400000);
    return g <= 1 ? "ultimo giorno" : `mancano ${g} giorni`;
  }

  // L'ultimo giorno di prova si sceglie, una volta per account (ricordato su questo dispositivo). Quando finisce non si dice
  // niente: Jack va avanti con Gratis, e il piano si vede dove si sceglie.
  window.addEventListener("jack-account", (e) => {
    const a = e.detail || {};
    if (!a.prova || a.amministratore || a.da_configurare || !a.username) return;
    // Chi e' abbonato (o sta tornando adesso dal pagamento) ha gia' scelto: niente «Vuoi restare su Plus?», e «da domani
    // sei su Gratis» non sarebbe vero.
    if (a.pagamenti?.abbonamento || appenaAbbonato || window.dalNegozio?.()) return;
    const resta = new Date(a.prova.fino) - Date.now();
    if (resta <= 0 || resta >= 86400000) return;
    const chiave = `jack-prova-ultimo:${a.username}:${a.prova.fino}`;
    try { if (localStorage.getItem(chiave)) return; localStorage.setItem(chiave, "1"); } catch { return; }
    // Plus non si puo' ancora prendere: si torna a Gratis, e chi vuole lascia detto di avvisarlo.
    if (!a.vendita_aperta) {
      setTimeout(() => {
        const chiudi = foglio("Ultimo giorno di Plus gratis",
          h("p", { class: "imp-nota" }, "Domani torni a Gratis: chat, progetti e memoria restano. Plus non si può ancora prendere."),
          h("div", { class: "imp-azioni" },
            ui.bottone("Va bene", () => chiudi(), a.avvisami_plus ? "primario" : "testo"),
            !a.avvisami_plus && ui.bottone("Avvisami quando apre Plus", async () => { if (await chiediAvviso()) chiudi(); }, "primario")));
      }, 1200);
      return;
    }
    // Ultimo giorno: si sceglie, restare su Plus (abbonandosi) o tornare a Gratis.
    setTimeout(() => {
      const chiudi = foglio("Ultimo giorno di Plus gratis",
        h("p", { class: "imp-nota" }, "Domani la prova finisce. Vuoi restare su Plus (20 € al mese, disdici quando vuoi) "
          + "o tornare a Gratis? Chat, progetti e memoria restano in ogni caso."),
        h("div", { class: "imp-azioni" },
          ui.bottone("Torna a Gratis", () => { chiudi(); avviso("Va bene: da domani sei su Gratis. Puoi abbonarti quando vuoi da Impostazioni › Piano.", 6000); }, "testo"),
          ui.bottone("Resta su Plus", () => { chiudi(); apri("abbonamento"); }, "primario")));
    }, 1200);
  });

  // «Avvisami quando apre Plus» (app/avvisami.py): un'email sola, il giorno che gli abbonamenti aprono.
  async function chiediAvviso() {
    const r = await chiama("/api/avvisami-plus", { json: {} });
    if (!r.ok) { avviso(r.errore); return false; }
    avviso("Fatto: ti scriviamo quando apre Plus.", 5000);
    await caricaAccount();
    if (!radice.hidden) mostra("abbonamento", false, true);
    return true;
  }
  const avvisoPlus = (a) => (a.vendita_aperta || window.dalNegozio?.() ? null
    : a.avvisami_plus ? h("p", { class: "piani-carta-salvata" }, "Ti scriviamo quando apre Plus.")
    : ui.bottone("Avvisami quando apre Plus", chiediAvviso, "primario"));

  // Invita un amico: il link personale. Quando l'amico si registra con quel link e paga, 7 giorni di Plus in piu'.
  function invitaUnAmico(viva) {
    const corpo = h("div", { class: "imp-riga imp-colonna" }, ui.caricamento());
    leggiEMostra("/api/invito", (r) => {
      if (!viva()) return;
      if (!r.ok) return corpo.replaceChildren(h("p", { class: "imp-nota" }, r.errore));
      const d = r.dati;
      const campo = h("input", { class: "imp-input invito-link", readonly: true, value: d.link, "aria-label": "Il tuo link per invitare" });
      campo.addEventListener("focus", () => campo.select());
      const condividi = navigator.share
        ? ui.bottone("Condividi", async () => { try { await navigator.share({ title: "Jack", text: "Prova Jack, il mio assistente: si comincia gratis.", url: d.link }); } catch {} }, "primario")
        : null;
      const copia = ui.bottone("Copia il link", async () => {
        try { await navigator.clipboard.writeText(d.link); avviso("Link copiato."); } catch { campo.select(); avviso("Copialo dal campo: è già selezionato.", 5000); }
      }, condividi ? "" : "primario");
      const conti = d.invitati
        ? `Si sono registrati col tuo link: ${d.invitati}. Regali ricevuti: ${d.premi}.` + (d.regalo_fino ? ` Hai Plus regalato fino al ${new Date(d.regalo_fino).toLocaleDateString(window.LOCALE_APP || "it-IT")}.` : "")
        : "";
      corpo.replaceChildren(
        ui.testo("Il tuo link", `Quando un amico si registra con questo link e si abbona, ricevi ${d.giorni} giorni di Plus in più.`),
        h("div", { class: "invito-riga" }, campo, h("div", { class: "invito-bottoni" }, condividi, copia)),
        conti && h("p", { class: "imp-nota" }, conti));
    });
    return ui.gruppo("Invita un amico", [corpo]);
  }

  function sezioneAbbonamento(el, viva) {
    subitoEPoi(el, viva, accountPronto(), caricaAccount, (a) => {
      const piano = a.piano || "gratis";
      const prova = provaAttiva(a);
      const nome = PIANI.find((p) => p.id === piano)?.nome || "Gratis";
      const mio = a.piano_dal_team ? "team" : piano; // la carta «Il tuo piano»
      const pag = a.pagamenti || {};
      const ab = pag.abbonamento;
      // Puo' comprare davvero? Con le chiavi di prova no: niente «Abbonati» a chi poi non potrebbe pagare.
      // Dall'app del Play Store non si compra (app/play_store.py): si vede il proprio piano e quanto se ne usa, si disdice e si recede.
      const negozio = !!window.dalNegozio?.();
      const compra = !negozio && (ab || pag.sospeso ? pag.attivi : pag.si_compra ?? pag.attivi);

      // In alto: dove sei adesso. La prova ce l'ha solo chi l'aveva gia' il 30/12/2026: non ne partono di nuove.
      let testa;
      if (a.amministratore) {
        testa = h("div", { class: "piani-testa" }, h("span", { class: "piani-etichetta" }, "Amministratore"),
          h("strong", {}, "Hai tutto compreso"), h("p", {}, "Ogni funzione di Jack, come nel piano Max, senza pagare."));
      } else if (ab) {
        const frase = ab.insoluto ? `L'ultimo rinnovo non è stato pagato: aggiorna la carta in «Carta e fatture» entro il ${ab.insoluto_fino}, se no il piano si ferma.`
          : ab.disdetto && ab.in_prova ? `Disdetto: la prova gratuita finisce il ${ab.termina}, poi torni a Gratis. Non paghi niente.`
          : ab.disdetto && a.paga_team ? `Sei passato a Jack Team: ${nomePiano(ab.piano_ora)} non si rinnova più e resta attivo fino al ${ab.termina}.`
          : ab.disdetto ? `Disdetto: resta attivo fino al ${ab.termina}, poi torni a Gratis. Non ti verrà addebitato più niente.`
          : ab.in_prova ? `Gratis fino al ${ab.rinnovo}, il giorno del primo addebito; poi si rinnova da solo ogni ${ab.annuale ? "anno" : "mese"}. Se disdici prima, non paghi niente.`
          : ab.cambio_il ? `Dal ${ab.cambio_il} passi a ${nomePiano(ab.piano)}: ${euro(ab.prezzo)} ${ab.annuale ? "all'anno" : "al mese"}.`
          : ab.poi_mese ? `L'anno che hai pagato resta fino al ${ab.rinnovo}. Da quel giorno paghi ${euro(pag.prezzi[ab.piano])} al mese.`
          : `Si rinnova da solo il ${ab.rinnovo}. Lo disdici quando vuoi, con un clic.`;
        const puoPeriodo = !negozio && pag.attivi && pag.prezzi_anno && !ab.insoluto && !ab.disdetto && !ab.cambio_il && !a.paga_team;
        testa = h("div", { class: "piani-testa" + (ab.insoluto ? " piani-attenzione" : "") },
          h("span", { class: "piani-etichetta" }, ab.insoluto ? "Pagamento non riuscito" : ab.in_prova ? "Il tuo abbonamento · in prova" : "Il tuo abbonamento"),
          h("strong", {}, ab.cambio_il ? nomePiano(ab.piano_ora) : `${nomePiano(ab.piano_ora)} · ${euro(ab.prezzo)} ${ab.annuale ? "all'anno" : "al mese"}`),
          !(negozio && ab.insoluto) && h("p", {}, frase),
          pag.carta && !ab.disdetto && h("p", { class: "piani-carta-salvata" }, `Paghi con ${pag.carta}.`),
          h("div", { class: "piani-testa-azioni" },
            puoPeriodo && (!ab.annuale || ab.poi_mese) ? ui.bottone(ab.poi_mese ? "Resta all'anno" : `Passa all'anno · risparmi ${euro(12 * pag.prezzi[ab.piano] - pag.prezzi_anno[ab.piano])}`, () => chiediPeriodo(ab, pag), "primario") : null,
            !negozio && ui.bottone("Carta e fatture", apriPortale, ab.insoluto ? "primario" : ""),
            puoPeriodo && ab.annuale && !ab.poi_mese ? ui.bottone("Torna al mese", () => chiediPeriodo(ab, pag), "testo") : null,
            ab.disdetto && (a.paga_team || negozio) ? null : ab.disdetto ? ui.bottone("Riattiva", riattiva, "primario") : ui.bottone("Disdici", () => chiediDisdetta(ab), "testo", { id: "btn-disdici" })));
      } else if (pag.sospeso) {
        testa = h("div", { class: "piani-testa piani-attenzione" },
          h("span", { class: "piani-etichetta" }, "Pagamento non riuscito"),
          h("strong", {}, `${nomePiano(pag.sospeso.piano)} è fermo`),
          !negozio && h("p", {}, `L'ultimo rinnovo non è stato pagato. Per riavere ${nomePiano(pag.sospeso.piano)} aggiorna la carta in «Carta e fatture» e paga la fattura rimasta; se non ti serve più, disdici.`),
          h("div", { class: "piani-testa-azioni" },
            !negozio && ui.bottone("Carta e fatture", apriPortale, "primario"),
            ui.bottone("Disdici", () => chiediChiusura(pag.sospeso), "testo", { id: "btn-disdici" })));
      } else if (a.piano_dal_team) {
        testa = h("div", { class: "piani-testa" }, h("span", { class: "piani-etichetta" }, "Il tuo piano"),
          h("strong", {}, "Jack Team"), h("p", {}, FRASE_TEAM(a)));
      } else if (prova) {
        const totale = new Date(prova.fino) - new Date(prova.iniziata || Date.now());
        const fatto = Math.min(1, Math.max(0, 1 - (new Date(prova.fino) - Date.now()) / (totale || 1)));
        testa = h("div", { class: "piani-testa" }, h("span", { class: "piani-etichetta" }, "Prova gratuita"),
          h("strong", {}, `Stai provando Plus · ${giorniRimasti(prova)}`),
          h("div", { class: "piani-avanzamento", style: `--p:${fatto.toFixed(3)}` }, h("i")),
          !a.vendita_aperta ? h("p", {}, `Hai le funzioni di Plus, con ${a.crediti?.regola?.giorno || a.crediti?.piani?.gratis?.giorno || 50} messaggi al giorno. Alla fine torni a Gratis senza pagare niente: le chat e i progetti restano tutti.`)
          : h("p", {}, "Alla fine scegli tu: ti abboni, oppure resti su Gratis senza pagare niente. Le chat e i progetti restano tutti."
            + (!compra ? "" : pag.plus_paghi_dal ? ` Se ti abboni a Plus adesso non perdi la prova: paghi solo dal ${pag.plus_paghi_dal}.`
              : " Se ti abboni adesso, paghi da oggi.")),
          avvisoPlus(a));
      } else {
        testa = h("div", { class: "piani-testa" }, h("span", { class: "piani-etichetta" }, "Il tuo piano"),
          h("strong", {}, nome), (piano !== "gratis" || !negozio) && h("p", {}, piano !== "gratis" ? "Te l'ha dato chi gestisce Jack: non paghi niente."
            : compra ? "Quando vuoi di più, scegli un piano qui sotto."
            : "Per ora Jack è gratis per tutti. I piani a pagamento arriveranno più avanti."),
          piano === "gratis" && avvisoPlus(a));
      }

      const attivo = (testo) => h("span", { class: "piani-attivo" }, h("span", { html: IC.spunta }), testo);
      const abbonati = (p) => ui.bottone("Abbonati", () => chiediAbbonamento(p, pag), p.consigliato || p.id === piano ? "primario" : "");
      const bottonePer = (p) => {
        if (a.amministratore) return p.id === piano ? attivo("Il tuo piano") : null;
        // Due abbonamenti insieme no: chi paga il Team prima lo disdice. E Plus, nel Team, ce l'ha gia'.
        if (a.paga_team) return p.id === ab?.piano_ora ? attivo("Il tuo piano") : null;
        if (a.piano_dal_team && (p.id === "plus" || p.id === "gratis")) return null;
        if (pag.sospeso) return p.id === "gratis" && piano === "gratis" ? attivo("Il tuo piano") : null;  // prima si sistema quello che c'e'
        if (!compra) {
          if (p.id === piano) return attivo(prova ? "In prova" : "Il tuo piano");
          return p.id === "gratis" ? null : h("span", { class: "piani-presto" }, "In arrivo");
        }
        if (ab) {  // gia' abbonato: si cambia piano
          if (p.id === ab.piano_ora) {  // se ha chiesto di scendere, qui ci ripensa
            return ab.cambio_il ? ui.bottone(`Resta su ${p.nome}`, () => chiediCambio(ab, p.id, pag.prezzi, pag.carta, pag.prezzi_anno), "primario") : attivo("Il tuo piano");
          }
          if (p.id === "gratis") return null;
          if (p.id === ab.piano) return h("span", { class: "piani-presto" }, `Dal ${ab.cambio_il}`);
          return ui.bottone(`Passa a ${p.nome}`, () => chiediCambio(ab, p.id, pag.prezzi, pag.carta, pag.prezzi_anno), p.consigliato ? "primario" : "");
        }
        if (p.id === "gratis") return piano === "gratis" ? attivo("Il tuo piano") : null;
        if (p.id === piano && !prova) return attivo("Il tuo piano");
        if (!prova && ORDINE_PIANI.indexOf(p.id) < ORDINE_PIANI.indexOf(piano)) return null;  // piano regalato: sotto non serve
        return abbonati(p);  // anche durante la prova
      };
      // Fuori dall'euro: «circa 23 $ al cambio di oggi» sotto il prezzo (si paga in euro, o nella tua valuta se
      // Stripe la offre, al suo cambio del momento).
      const inValuta = (cambio, centesimi) => {
        if (!cambio || !centesimi) return null;
        const cifra = Math.round((centesimi / 100) * cambio.tasso);
        let testo;
        try { testo = new Intl.NumberFormat(window.LOCALE_APP || "it-IT", { style: "currency", currency: cambio.valuta, currencyDisplay: "narrowSymbol", maximumFractionDigits: 0 }).format(cifra); }
        catch { testo = `${numero(cifra)} ${cambio.simbolo}`; }
        return h("p", { class: "piani-valuta", title: `Cambio della Banca Centrale Europea${cambio.data ? ` del ${cambio.data.split("-").reverse().join("/")}` : ""}` },
          `circa ${testo} al cambio di oggi`);
      };
      const carte = h("div", { class: "piani-carte" }, PIANI.map((p, i) => h("article", {
        class: "piani-carta" + (p.consigliato ? " consigliato" : "") + (p.id === mio ? " attuale" : ""), style: `--i:${i}`,
      },
        p.consigliato && h("span", { class: "piani-nastro" }, "Consigliato"),
        h("header", {}, h("strong", {}, p.nome), h("span", { class: "piani-per" }, p.per)),
        h("div", { class: "piani-prezzo" }, h("b", {}, p.prezzo), p.id !== "gratis" && h("span", {}, "/mese")),
        p.id !== "gratis" && inValuta(a.cambio, a.pagamenti?.prezzi?.[p.id]),
        p.funzioni && h("p", { class: "piani-in-piu" }, `Tutto quello di ${PIANI[i - 1].nome}, e in più:`),
        h("ul", {}, puntiDi(p, a.media, a.crediti, a.allegati, a.ragionamento_profondo).map((x) => h("li", {}, h("span", { class: "piani-ok", html: IC.spunta }), x))),
        h("footer", {}, bottonePer(p)))));
      // Sul telefono le carte si scorrono di lato: si parte dal tuo piano (con Gratis, da quello consigliato).
      requestAnimationFrame(() => {
        const prima = carte.querySelector(piano === "gratis" ? ".consigliato" : ".attuale");
        if (prima && carte.scrollWidth > carte.clientWidth + 1) carte.scrollLeft = prima.offsetLeft - carte.offsetLeft - (carte.clientWidth - prima.offsetWidth) / 2;
      });

      const cella = (v) => (v === 1 ? h("span", { class: "piani-si", html: IC.spunta, "aria-label": "Sì" })
        : v === 0 ? h("span", { class: "piani-no", "aria-label": "No" }, "–") : h("span", {}, v));
      const tabella = h("details", { class: "piani-confronto" },
        h("summary", {}, "Confronta i piani", h("span", { html: IC.freccia })),
        h("div", { class: "piani-tabella-scorri" }, h("table", { class: "piani-tabella" },
          h("thead", {}, h("tr", {}, h("th", {}, ""), PIANI.map((p) => h("th", { class: p.id === mio ? "attuale" : "" }, p.nome)))),
          h("tbody", {}, confronto(a.media, a.crediti, a.allegati, a.ragionamento_profondo).map(([voce, ...resto]) => (!resto.length
            ? h("tr", { class: "piani-gruppo" }, h("th", { colspan: PIANI.length + 1, scope: "colgroup" }, voce)) : h("tr", {},
            h("th", { scope: "row" }, voce, resto[4] && h("small", {}, "coi piani a pagamento")),
            resto.slice(0, 4).map((v, i) => h("td", { class: PIANI[i].id === mio ? "attuale" : "" }, cella(v))))))))),
        h("p", { class: "imp-nota piani-nota-limiti" }, "Quanto dura l'uso dipende da quanto sono lunghe le chat, dai file che alleghi e da quanto Jack deve ragionare: una domanda semplice consuma poco, un lavoro lungo con il ragionamento profondo di più. Il dettaglio è nei Termini di servizio."));

      const conto = { ...a, piano }, limiti = window.JackUso.limiti(conto);
      const uso = [usoCrediti(conto, limiti), usoMedia(conto, limiti), usoAllegati(conto)].filter(Boolean);
      // Nei 14 giorni dopo un acquisto: il recesso, ben visibile e sempre nello stesso posto.
      const recessi = pag.recesso || [];
      const recesso = recessi.length && ui.gruppo("Diritto di recesso", [ui.riga(
        recessi.length === 1 ? recessi[0].testo : `${recessi.length} acquisti recenti`,
        recessi.length === 1 ? `Puoi ripensarci fino al ${recessi[0].fino}: ti rimborsiamo quello che non hai usato.`
          : "Puoi ripensarci entro 14 giorni da ogni acquisto: ti rimborsiamo quello che non hai usato.",
        ui.bottone("Recedi dal contratto qui", () => recedi(pag, a.email)))]);
      // Chi gestisce Jack: con la chiave vera di Stripe, senza i dati di chi vende, i pagamenti restano spenti.
      const mancaVenditore = a.amministratore && pag.manca_venditore && h("p", { class: "piani-avviso" },
        "I pagamenti veri sono spenti: per vendere servono nome, indirizzo e partita IVA di chi vende (TITOLARE_NOME, TITOLARE_INDIRIZZO, TITOLARE_PIVA e SUPPORTO_EMAIL nelle impostazioni del server).");
      // Jack Team: un abbonamento a parte, per tutto il Team (non compreso in Plus, Pro o Max). Si trova solo qui, tra i
      // piani: nel menu delle Impostazioni non c'e' (Lorenzo, 24/12). Chi e' invitato qui trova anche il suo invito.
      const fasceTeam = a.team_prezzi || [];
      const cartaTeam = !negozio && fasceTeam.length && h("article", { class: "piani-carta piani-team" + (mio === "team" ? " attuale" : ""), style: "--i:4" },
        h("header", {}, h("strong", {}, "Jack Team"), h("span", { class: "piani-per" }, "Per aziende, studi e soci")),
        h("ul", { class: "piani-team-cosa" }, ["Preventivi e fatture col vostro logo, anche per la fattura elettronica", "Clienti, scadenze e moduli del vostro mestiere già pronti",
          "Jack legge i vostri numeri e vi consiglia: chi sollecitare, cosa scade, cosa conviene", "Chat del Team con Jack, e Tavoli per decidere insieme"]
          .map((x) => h("li", {}, h("span", { class: "piani-ok", html: IC.spunta }), x))),
        h("ul", { class: "piani-team-fasce" }, fasceTeam.map((f) => h("li", {},
          h("span", {}, `Fino a ${f.persone} persone`),
          h("b", {}, `${euro(f.mese)} al mese`),
          h("small", {}, `oppure ${euro(f.anno)} all'anno`)))),
        h("p", { class: "piani-team-nota" }, "È un abbonamento a parte: Plus, Pro e Max non lo comprendono, e due abbonamenti insieme non si possono avere. Chi è nel Team usa Jack con le funzioni di Plus, senza limite a ore: conta solo quello della settimana. L'anno costa 11 mesi."),
        h("footer", {}, mio === "team" ? attivo("Il tuo piano") : !a.team && !pag.si_compra && h("span", { class: "piani-presto" }, "In arrivo"), ui.bottone(a.team ? "Apri il Team" : "Scopri Jack Team", () => { location.href = "/team"; }, "")));
      if (cartaTeam && !a.team) {
        const segnaInvito = (r) => {
          const invito = r.ok ? (r.dati.inviti || [])[0] : null;
          cartaTeam.querySelector(".piani-team-invito")?.remove();
          cartaTeam.querySelector("footer .imp-btn").textContent = invito ? "Vedi l'invito" : "Scopri Jack Team";
          if (invito) cartaTeam.querySelector(".piani-presto")?.remove();
          if (invito) cartaTeam.querySelector("header").after(h("p", { class: "piani-team-invito" }, `${invito.da} ti ha invitato nel Team «${invito.nome_team}»: non paghi niente.`));
        };
        if (ultime.has("/api/team")) segnaInvito(ultime.get("/api/team"));
        leggi("/api/team").then((r) => { if (viva()) segnaInvito(r); });
      }
      // Chi e' abbonato: da quando usa Jack e da quando ha il suo piano. Se il piano e' cambiato si dice solo da quando
      // c'e' l'abbonamento: «con Pro dal...» sarebbe il giorno sbagliato.
      const arrivato = giornoIntero(a.creato);
      const abbonatoDal = !a.amministratore && giornoIntero(ab?.dal);
      const daQuando = arrivato && abbonatoDal && h("p", { class: "imp-nota", style: "margin:0 2px 10px;text-wrap:balance" }, conDal(ab.piano_cambiato
        ? `Con Jack dal ${arrivato}, con l'abbonamento dal ${abbonatoDal}.`
        : `Con Jack dal ${arrivato}, con ${nomePiano(ab.piano_ora)} dal ${abbonatoDal}.`));
      el.append(
        h("section", { class: "imp-gruppo" }, mancaVenditore, daQuando, testa),
        recesso || "",
        uso.length ? ui.gruppo("Il tuo uso", uso) : "",  // append() scriverebbe «0» o «false»
        negozio ? "" : h("section", { class: "imp-gruppo" }, carte),
        cartaTeam ? h("section", { class: "imp-gruppo", "data-piano-team": "" }, cartaTeam) : "",
        negozio ? "" : h("section", { class: "imp-gruppo" }, tabella,
          h("p", { class: "imp-nota" }, (compra ? "Prezzi al mese, IVA inclusa. L'abbonamento si rinnova da solo ogni mese: lo disdici quando vuoi, con un clic, e resta attivo fino alla fine del mese pagato."
            : "Prezzi al mese, IVA inclusa. Si potrà disdire quando vuoi, con un clic.") + (gradini(a.crediti)
            ? " Il limite delle ore riparte dopo 6 ore con Gratis e Plus e dopo 4 con Pro; Max non ce l'ha. Quello della settimana riparte lunedì; le foto e i file allegati ogni giorno a mezzanotte"
            : " Il limite delle ore riparte dopo 6 ore con Plus e dopo 4 con Pro; Max non ce l'ha. Quello della settimana riparte lunedì; le foto e i file allegati ogni giorno a mezzanotte") + (a.media?.video_attivi ? ", i video ogni lunedì." : "."))),
        invitaUnAmico(viva),
        ui.gruppo("Domande", [
          ["Serve la carta per usare Jack?", "No. Il piano Gratis non chiede la carta e non scade."],
          ...(prova ? [["Cosa succede alla fine della prova?", !a.vendita_aperta ? "Torni a Gratis senza fare niente. Chat, memoria e progetti restano; i progetti di Jack Code li ritrovi quando prendi Plus. Per ora Plus non si può comprare: se vuoi, ti scriviamo quando apre." : "L'ultimo giorno Jack ti chiede cosa vuoi fare: ti abboni a Plus, oppure torni a Gratis senza fare niente. Chat, memoria e progetti restano; i progetti di Jack Code li ritrovi quando passi a Plus."]] : []),
          ["Cosa ottengo in più con Plus?", (a.ragionamento_profondo ? "Tutto quello di Gratis, più il ragionamento profondo per le domande difficili e Jack Code. " : "Tutto quello di Gratis, più Jack Code. ")
            + "I siti, le app e i giochi sono compresi, e un sito resta sempre online. "
            + `Hai molto più uso che con Gratis, e crescono anche ${a.media?.video_attivi ? "foto, video e file" : "foto e file"}.`],
          ["In cosa sono diversi Pro e Max?", "Hanno tutto quello di Plus, con limiti molto più alti: sono per chi usa Jack tutto il giorno o per lavori lunghi e difficili. "
            + (a.crediti ? `Pro ha ${volte(a.crediti.piani.pro.settimana / a.crediti.piani.plus.settimana)} volte l'uso di Plus, Max ${volte(a.crediti.piani.max.settimana / a.crediti.piani.plus.settimana)} volte. ` : "")
            + `Crescono anche le foto${a.media?.video_attivi ? ", i video" : ""} e i file al giorno. ` + (a.ragionamento_profondo ? "Jack ragiona a fondo più spesso. " : "")
            + "Fa più lavori in sottofondo insieme (5 con Pro, 8 con Max) e la sua squadra ha più mani (10 con Pro, 20 con Max)."],
          ["Jack Team è compreso nel mio piano?", `No. Jack Team è un abbonamento a parte, pagato una volta per tutto il Team (da ${fasceTeam[0] ? euro(fasceTeam[0].mese) : "49 €"} al mese). Due abbonamenti insieme non si possono avere: se hai Plus, Pro o Max e paghi il Team, il tuo piano non si rinnova più e resta fino alla fine del periodo già pagato. Chi è invitato in un Team non paga niente.`],
          ["Come funzionano i limiti d'uso?", limitiTesto(a.crediti)],
          ["Cosa succede quando raggiungo il limite?", fermoTesto(a.crediti)],
          ["Cosa succede quando finisco le foto?", a.media?.foto_qualita_attive
            ? "Da Plus in su le foto sono top, col modello migliore, e usano l'uso del piano come il ragionamento profondo: non c'è un numero fisso. Con un piano più alto hai più uso, quindi più foto top."
            : "Raggiunto il limite del giorno, le foto ripartono a mezzanotte. Con un piano più alto ne hai di più."],
          ...(a.allegati ? [["Quanto posso allegare?", quantoAllegare(a.allegati)]] : []),
          ...(compra ? [
            ...(prova ? [["Posso abbonarmi durante la prova?", "Sì. Se scegli Plus non perdi i giorni di prova che restano: paghi solo quando la prova finisce (negli ultimi 2 giorni si paga da subito). Pro e Max partono da subito."]] : []),
            ["Come disdico?", "In alto in questa pagina, «Disdici». Resti sul tuo piano fino alla fine del mese già pagato, poi torni a Gratis. Niente penali, e lo riattivi quando vuoi."],
            ["Se cambio piano, cosa pago?", "Se sali, passi subito al piano nuovo e paghi adesso solo la differenza per i giorni che restano del mese. Se scendi, tieni fino alla fine del mese il piano che hai già pagato, poi paghi il prezzo nuovo."],
            ["Cos'è il credito?", "Sono euro che carichi quando vuoi, come la ricarica del telefono, e non scadono. Servono per i lavori grossi, come un sito o un'app, quando il piano non li comprende: vedi il prezzo prima, e se il lavoro non ti piace non lo paghi. Lo trovi in Impostazioni › Credito."],
            ["E se un pagamento non va?", "Stripe riprova per qualche giorno e Jack te lo dice in chat. Intanto il piano resta attivo per 7 giorni: basta aggiornare la carta in «Carta e fatture»."],
            ["Dove trovo le fatture e come cambio carta?", "In «Carta e fatture», sulla pagina sicura di Stripe. Le ricevute ti arrivano anche per email."],
            ["Posso ripensarci dopo aver pagato?", "Sì, entro 14 giorni dall'acquisto, senza dare spiegazioni: in questa pagina compare «Recedi dal contratto qui». Per l'abbonamento paghi solo i giorni già avuti, per il credito ti rimborsiamo la parte non usata. Tutto nelle Condizioni di vendita."],
          ] : [["Quando arrivano i piani a pagamento?", "Più avanti. Se tocchi «Avvisami quando apre Plus» ti scriviamo quel giorno, e niente si attiva senza che tu lo scelga."]]),
        ].filter(([d]) => !negozio || ["Come funzionano i limiti d'uso?", "Quanto posso allegare?"].includes(d)) // le altre parlano di prezzi
          .map(([d, r]) => h("details", { class: "imp-domanda" }, h("summary", {}, d, h("span", { html: IC.freccia })), h("p", {}, r)))));
    });
  }

  // ================================================================ Assistenza
  // Le risposte pronte: subito, gratis e anche coi crediti finiti. Ognuna, dove serve, ha i bottoni per fare le cose
  // (link per la password, disdetta, recesso, eliminare l'account...). Le usa l'assistente e le Domande frequenti.
  const normale = (t) => " " + String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ").trim() + " ";

  function argomentiAssistenza(a) {
    const pag = a.pagamenti || {};
    const ab = pag.abbonamento;
    const recessi = pag.recesso || [];
    const email = a.email || "";
    const prova = provaAttiva(a);
    const apri = (id) => () => mostra(id, true);
    const documento = (url) => () => { window.open(url, "_blank", "noopener"); };
    const scarica = () => { h("a", { href: "/api/esporta", download: "" }).click(); return "Sto preparando il file: tra poco parte lo scaricamento."; };
    const link = async () => { const r = await chiama("/api/crea-password", { json: {} }); return r.ok ? `${r.dati.messaggio} Il link vale un'ora.` : r.errore; };
    const esciOvunque = async () => {
      const r = await chiama("/api/esci-ovunque", { json: {} });
      if (!r.ok) return r.errore;
      window.JackAvvisi?.riprendi?.(); // si sono spente dappertutto: qui si riaccendono
      window.jackRicollegaPc?.();
      return r.dati.scollegati ? `Fatto: ho scollegato ${r.dati.scollegati} ${r.dati.scollegati === 1 ? "dispositivo" : "dispositivi"}. Resti collegato solo qui.` : "Eri collegato solo qui: non c'era niente da scollegare.";
    };
    const esciQui = () => { window.svuotaCacheJack?.(); location.href = "/logout"; };
    const recedere = recessi.length ? [["Recedi dal contratto qui", () => recedi(pag, email), "pericolo"]] : [];
    const nomePianoOra = ab ? nomePiano(ab.piano_ora) : "";
    return senzaAcquisti([
      { id: "password-dimenticata", domanda: "Ho dimenticato la password", parole: ["dimentic", "non ricordo", "non mi ricordo", "recuper", "recuperare l account", "persa", "perso", "reimpost", "reset", "password", "non riesco a entrare", "non riesco ad entrare"],
        risposta: email ? `Nessun problema: ti mando un link a ${email} per sceglierne una nuova. Quando la cambi, per sicurezza escono gli altri dispositivi.`
          : "Al tuo account non è collegata un'email, quindi non posso mandarti il link. Aggiungila in Account › Email.",
        azioni: email ? [["Mandami il link", link, "primario"]] : [["Apri Account", apri("account")]], poi: ["codice", "cambia-password"] },
      { id: "cambia-password", domanda: "Cambiare la password", parole: ["password", "cambi", "modific", "nuova password", "parola d ordine"],
        risposta: a.ha_password ? "Ti chiedo quella attuale e quella nuova; poi, se il tuo account ha un'email, ti mando un codice per essere sicuri che sei tu. Gli altri dispositivi escono da soli."
          : "Entri con Google, quindi non hai ancora una password. Ti mando un link per crearne una: così entri anche con l'email.",
        azioni: a.ha_password ? [["Cambia password", cambiaPassword, "primario"]] : [["Crea una password", link, "primario"]], poi: ["password-dimenticata", "due-passaggi"] },
      { id: "cambia-email", domanda: "Cambiare l'email", parole: ["email", "mail", "indirizzo", "posta", "cambi", "modific", "nuova email"],
        risposta: "Scrivi quella nuova: ti mando prima un codice a quella di adesso, poi un link a quella nuova. L'email cambia solo quando apri il link.",
        azioni: [["Cambia email", () => cambiaEmail(), "primario"]], poi: ["codice"] },
      { id: "codice", domanda: "Il codice o l'email non arriva", parole: ["codice", "non arriva", "non e arrivat", "non mi arriva", "spam", "non ricevo"],
        risposta: "Di solito arriva in pochi secondi: guarda anche in Spam e Promozioni. Il codice vale 10 minuti, e dopo un minuto puoi chiederne un altro con «Mandane un altro»."
          + (email ? ` Lo mandiamo a ${email}: se non è più tua, scrivici.` : ""),
        azioni: [["Scrivici", () => segnalaProblema("Non mi arriva il codice via email.")]], poi: ["persona"] },
      { id: "elimina", domanda: "Eliminare l'account", parole: ["elimin", "cancell", "chiud", "account", "disiscriv", "rimuov", "togliermi", "il mio profilo"],
        risposta: "Si cancellano per sempre chat, progetti, memoria e impostazioni." + (ab && !ab.disdetto ? " L'abbonamento si ferma subito e non paghi più niente." : "")
          + (recessi.length ? " Sei ancora nei 14 giorni dall'acquisto: se vuoi il rimborso, prima usa «Recedi dal contratto qui»." : "")
          + " Ti chiedo la password, di scrivere ELIMINA e un codice per email. Se vuoi una copia, scarica prima i tuoi dati.",
        azioni: [["Scarica i miei dati", scarica], ...recedere, ["Elimina l'account", eliminaAccount, "pericolo"]], poi: ["dati"] },
      { id: "dati", domanda: "Scaricare i miei dati", parole: ["scaric", "copia", "esport", "backup", "i miei dati", "salvare le chat"],
        risposta: "Ti preparo un file con account, preferenze, memoria, progetti e chat.", azioni: [["Scarica i miei dati", scarica, "primario"]], poi: ["privacy"] },
      { id: "cancella-chat", domanda: "Cancellare le chat", parole: ["chat", "conversazion", "cancell", "elimin", "svuot", "cronologia"],
        risposta: "Una chat la cancelli dal suo menu ⋯. Per cancellarle tutte insieme vai in Privacy e sicurezza › «Cancella tutte le chat»: i progetti restano.",
        azioni: [["Apri Privacy e sicurezza", apri("privacy")]], poi: ["archivia"] },
      { id: "accesso-strano", domanda: "Qualcuno è entrato nel mio account", parole: ["qualcuno", "hacker", "hackerat", "rubat", "violat", "sospett", "non sono io", "non ero io", "nuovo accesso", "intrus", "entrato", "truffa"],
        risposta: "Fai subito così: cambia la password (gli altri dispositivi escono da soli), poi esci da tutti gli altri dispositivi e accendi la verifica in due passaggi. Se non riesci più a entrare, scrivici.",
        azioni: [...(a.ha_password ? [["Cambia password", cambiaPassword, "primario"]] : []), ["Esci dagli altri dispositivi", esciOvunque, "pericolo"], ["Verifica in due passaggi", apri("privacy")]], poi: ["persona"] },
      { id: "esci", domanda: "Uscire dai dispositivi", parole: ["esci", "uscire", "disconnett", "scolleg", "dispositiv", "logout", "telefono vecchio", "perso il telefono", "rubato il telefono", "telefono rubato", "computer"],
        risposta: "Posso farti uscire da tutti gli altri dispositivi (questo resta collegato), oppure da questo. Se hai perso un telefono o un computer, esci dagli altri e poi cambia la password.",
        azioni: [["Esci dagli altri dispositivi", esciOvunque, "pericolo"], ["Esci da qui", esciQui], ["Vedi i dispositivi", apri("privacy")]] },
      { id: "due-passaggi", domanda: "Verifica in due passaggi", parole: ["due passaggi", "2fa", "autenticator", "doppia", "verifica", "sicurezza", "codici di riserva", "codice di riserva"],
        risposta: "Oltre alla password, Jack ti chiede il codice di un'app come Google Authenticator: anche chi scopre la password non entra. La accendi in Privacy e sicurezza. Lì crei anche i codici di riserva, per entrare se perdi il telefono.",
        azioni: [["Apri Privacy e sicurezza", apri("privacy"), "primario"]], poi: ["accesso-strano"] },
      { id: "pin", domanda: "Ho dimenticato il PIN", parole: ["pin", "il pin", "dimenticato il pin", "non ricordo il pin", "cambiare il pin", "codice pin"],
        risposta: statoPin.impostato ? "Scegline uno nuovo: ti chiedo la password dell'account e un codice per email. Le chat bloccate restano bloccate, col PIN nuovo."
          : "Non hai ancora un PIN. Lo imposti in Privacy e sicurezza, poi blocchi le chat che vuoi.",
        azioni: statoPin.impostato ? [["Scegli un PIN nuovo", pinDimenticato, "primario"]] : [["Apri Privacy e sicurezza", apri("privacy")]], poi: ["proteggi"] },
      { id: "proteggi", domanda: "Proteggere una chat", parole: ["blocc", "protegg", "nascond", "privat", "lucchetto"],
        risposta: "Tieni premuta la chat (o passa il mouse) e scegli «Blocca»: si apre solo col PIN, che imposti in Privacy e sicurezza.", azioni: [["Apri Privacy e sicurezza", apri("privacy")]] },
      { id: "disdici", domanda: "Disdire l'abbonamento", parole: ["disdic", "disdir", "disdet", "disattiv", "annull", "abbonament", "smettere di pagare", "non voglio pagare", "rinnov"],
        risposta: !ab ? "Non hai abbonamenti attivi, quindi non paghi niente."
          : ab.disdetto ? `È già disdetto: resta attivo fino al ${ab.termina}, poi torni a Gratis. Non ti verrà addebitato più niente.`
          : `Si rinnova da solo il ${ab.rinnovo}. Se disdici resti su ${nomePianoOra} fino a quel giorno, poi torni a Gratis e non paghi più. Niente penali, e ti riabboni quando vuoi.`
            + (recessi.length ? " Sei ancora nei 14 giorni: se vuoi anche il rimborso, usa «Recedi dal contratto qui»." : ""),
        azioni: !ab ? [["Vedi i piani", apri("abbonamento")]] : ab.disdetto ? [["Riattiva", riattiva]]
          : [["Disdici", () => chiediDisdetta(ab), "pericolo"], ...recedere], poi: ["rimborso"] },
      { id: "rimborso", domanda: "Voglio un rimborso", parole: ["rimbors", "recess", "receder", "soldi indietro", "ripens", "restitu", "14 giorni", "pentit"],
        risposta: recessi.length ? "Sei ancora in tempo: entro 14 giorni dall'acquisto puoi recedere senza dare spiegazioni. Per l'abbonamento paghi solo i giorni già avuti, per il credito ti rimborsiamo la parte non usata. I soldi tornano sulla tua carta, e ti mandiamo la ricevuta per email."
          : ab || pag.cliente ? "Sono passati più di 14 giorni dall'acquisto, quindi il recesso non c'è più; puoi sempre disdire e non paghi i mesi dopo. Se c'è stato un errore, scrivici e lo guardiamo."
          : "Non risultano acquisti con questo account. Se hai pagato con un'altra email, entra con quella.",
        azioni: recessi.length ? recedere : [["Scrivici", () => segnalaProblema("Vorrei un rimborso: ")]], poi: ["addebito", "disdici", "documenti"] },
      { id: "addebito", domanda: "Non riconosco un addebito", parole: ["addebit", "non riconosco", "mi avete preso", "preso i soldi", "pagato due volte", "doppio pagamento", "soldi in piu", "prelev", "non ho comprato", "a mia insaputa"],
        risposta: (pag.cliente ? window.dalNegozio?.() ? "" : "Controlla data e cifra in «Carta e fatture»: può essere il rinnovo del piano, una ricarica del credito o l'acquisto di chi usa la tua stessa carta. "
          : "Con questo account non risultano pagamenti: guarda se hai un altro account Jack, o se la carta la usa qualcun altro in casa. ")
          + "Se non torna, scrivici data, cifra e ultime 4 cifre della carta, mai il numero intero. Se l'ha usata qualcuno senza permesso, bloccala subito con la tua banca.",
        azioni: [...(pag.cliente ? [["Carta e fatture", apriPortale, "primario"]] : []), ["Scrivici", () => segnalaProblema("Non riconosco un addebito. Data, cifra e ultime 4 cifre della carta: ")]], poi: ["rimborso", "fatture"] },
      { id: "piano", domanda: "Cambiare piano", parole: ["piano", "plus", "pro", "max", "passare a", "upgrade", "prezz", "quanto costa", "costo", "abbonarmi"],
        risposta: `Plus ${euro(pag.prezzi?.plus ?? 2000)}, Pro ${euro(pag.prezzi?.pro ?? 10000)}, Max ${euro(pag.prezzi?.max ?? 20000)} al mese, IVA inclusa. ` + (a.ragionamento_profondo ? "Plus aggiunge il ragionamento profondo e Jack Code. " : "Plus aggiunge Jack Code. ")
          + `Pro e Max hanno le stesse funzioni con limiti più alti. Se sali passi subito e paghi solo la differenza per i giorni che restano; se scendi, il prezzo nuovo vale dal rinnovo. Jack Team è un abbonamento a parte.`,
        azioni: [["Vedi i piani", apri("abbonamento"), "primario"]], poi: ["crediti", "prova"] },
      { id: "fatture", domanda: "Fatture e carta", parole: ["fattur", "ricevut", "carta", "pagament", "metodo di pagamento", "iban", "paypal"],
        risposta: pag.cliente ? "Le trovi in «Carta e fatture», sulla pagina sicura di Stripe: lì scarichi le ricevute e cambi carta. Le ricevute ti arrivano anche per email."
          : "Non hai ancora fatto pagamenti, quindi non ci sono fatture. Quando paghi, la ricevuta ti arriva per email.",
        azioni: pag.cliente ? [["Carta e fatture", apriPortale, "primario"]] : [], poi: ["pagamento-fallito"] },
      { id: "pagamento-fallito", domanda: "Il pagamento non è andato", parole: ["non e andato", "rifiutat", "non passa", "fallit", "insolut", "scadut", "non riesco a pagare"],
        risposta: "Succede se la carta è scaduta o non ha fondi. Stripe riprova per qualche giorno e il piano resta attivo per 7 giorni: basta aggiornare la carta in «Carta e fatture».",
        azioni: pag.cliente ? [["Carta e fatture", apriPortale, "primario"]] : [["Scrivici", () => segnalaProblema("Il pagamento non va: ")]] },
      { id: "crediti", domanda: "Ho raggiunto il limite", parole: ["limite", "finit", "esaurit", "messaggi rimasti", "non posso scrivere", "peggio", "semplice"],
        risposta: fermoTesto(a.crediti),
        azioni: [["Vedi il mio uso", apri("abbonamento"), "primario"]], poi: ["piano", "credito"] },
      { id: "credito", domanda: "Il credito e i prezzi dei lavori", parole: ["credit", "ricaric", "listino", "saldo", "extra", "quanto costa un sito", "quanto costa un app"],
        risposta: "Sono euro che carichi quando vuoi, come la ricarica del telefono, e non scadono. Servono per i lavori grossi, come un sito o un'app, quando il piano non li comprende: vedi il prezzo prima, e se il lavoro non ti piace non lo paghi. Lo trovi in Impostazioni › Credito.",
        azioni: [["Apri Credito", apri("credito"), "primario"]], poi: ["rimborso", "piano"] },
      { id: "allegati", domanda: "Quanto posso allegare?", parole: ["allega", "file grand", "video lung", "troppo grand", "troppo pesant", "pesa troppo", "caricare un file", "caricare un video", "pdf lung", "spazio", "dimensione", "megabyte", "giga"],
        risposta: a.allegati ? quantoAllegare(a.allegati) : "Quanto puoi allegare col tuo piano (peso dei file, durata dei video, file al giorno) lo vedi in Impostazioni › Piano.",
        azioni: [["Vedi il mio piano", apri("abbonamento"), "primario"]], poi: ["piano"] },
      { id: "prova", domanda: "La prova gratuita", parole: ["prova", "gratis", "gratuit", "trial"],
        risposta: prova ? `Stai provando Plus fino al ${giornoIntero(prova.fino)}. Alla fine torni a Gratis da solo: non paghi niente se non ti abboni.` + (a.vendita_aperta ? " Se ti abboni a Plus durante la prova, non perdi i giorni che restano." : "")
          : "Non ci sono prove gratuite di Plus o del Team. Il piano Gratis però non costa niente, non chiede la carta e non scade.",
        azioni: [["Vedi il mio piano", apri("abbonamento")]] },
      { id: "memoria", domanda: "Jack si ricorda quello che gli dico?", parole: ["memoria", "ricorda di me", "si ricorda", "fargli dimenticare", "sa di me"],
        risposta: "Sì, se la Memoria è accesa: si segna da solo le cose importanti che racconti di te. In Memoria le vedi divise per categoria, le correggi e gli fai dimenticare quello che vuoi.",
        azioni: [["Apri Memoria", apri("memoria")]] },
      { id: "archivia", domanda: "Archiviare una chat", parole: ["archiv", "ritrovare una chat", "chat sparita", "chat persa"],
        risposta: "Dal menu ⋯ della chat scegli «Archivia»: sparisce dall'elenco ma resta intera. La ritrovi in Impostazioni › Chat, dove puoi riprenderla.", azioni: [["Apri Chat", apri("chat")]] },
      { id: "condividi", domanda: "Chi vede le chat che condivido?", parole: ["condivi", "link", "mandare una chat"],
        risposta: "Chiunque abbia il link, in sola lettura. In Impostazioni › Chat vedi tutti i link attivi e puoi revocarli quando vuoi.", azioni: [["Apri Chat", apri("chat")]] },
      { id: "promemoria", domanda: "Promemoria e notifiche", parole: ["promemoria", "notific", "avvis", "ricordami", "sveglia"],
        risposta: "Chiedilo a Jack, per esempio «ricordami venerdì alle 18 di comprare il pane». Li vedi e li cancelli in Notifiche, dove scegli anche quali avvisi ricevere.", azioni: [["Apri Notifiche", apri("notifiche")]] },
      { id: "lingua", domanda: "Le risposte in un'altra lingua", parole: ["lingua", "inglese", "english", "tradu"],
        risposta: "In Personalizzazione scegli la lingua delle risposte, oppure scrivi a Jack direttamente nella lingua che vuoi.", azioni: [["Apri Personalizzazione", apri("personalizza")]] },
      { id: "aspetto", domanda: "Cambiare colori e tema", parole: ["color", "tema", "scuro", "chiaro", "sfondo", "grafica", "carattere", "aspetto"],
        risposta: "In Aspetto scegli il tema chiaro o scuro, il colore dell'app e quello dei tuoi messaggi.", azioni: [["Apri Aspetto", apri("aspetto")]] },
      { id: "voce", domanda: "La voce di Jack", parole: ["voce", "parla", "audio", "ascolt", "leggere ad alta voce"],
        risposta: "In Voce scegli con che voce Jack legge le risposte e come gli parli col microfono.", azioni: [["Apri Voce", apri("voce")]] },
      { id: "profilo", domanda: "Cambiare nome o foto", parole: ["nome", "foto", "profilo", "avatar", "come mi chiama"],
        risposta: "In Account cambi la foto e il nome con cui Jack ti chiama.", azioni: [["Apri Account", apri("account")]] },
      { id: "siti", domanda: "Fare un sito, un'app o un gioco", parole: ["creare un sito", "creare un app", "sito", "siti", "gioco", "giochi", "videogioc", "volantin", "invito"],
        risposta: "Scrivi «fammi il sito della trattoria»: Jack ti mostra tre bozze gratis, ne scegli una e la finisce. Poi lo accendi con un tocco, e le prenotazioni ti arrivano sul telefono.",
        azioni: [], poi: ["credito"] },
      { id: "code", domanda: "Cos'è Jack Code?", parole: ["jack code"],
        risposta: "Jack che lavora sul tuo computer, nei tuoi file, anche quando gli scrivi dal telefono. È compreso dal piano Plus in su. Per avere codice, siti e programmi basta la chat, con ogni piano.", azioni: [["Vedi i piani", apri("abbonamento")]] },
      // Il codice si scrive in chat, con ogni piano: prima chi cercava «programmare» leggeva che serviva Jack Code, da Plus in su (2/1/2027).
      { id: "programmare", domanda: "Jack può scrivere codice?", parole: ["programm", "sviluppa", "scrivere codice", "scrive codice", "scrivere il codice", "scrivermi un codice", "html", "python", "javascript"],
        risposta: "Sì, in chat e con ogni piano, anche Gratis: chiedigli il programma che ti serve, oppure incolla il tuo codice e digli cosa non va.", azioni: [] },
      { id: "sbaglia", domanda: "Jack può sbagliare?", parole: ["sbagli", "inventa", "affidabil", "falso", "bugi"],
        risposta: "Sì, come tutte le intelligenze artificiali. Sulle cose importanti (salute, soldi, leggi) controlla le fonti che ti indica.", azioni: [] },
      { id: "privacy", domanda: "Chi vede i miei dati?", parole: ["privacy", "dati personali", "chi vede", "gdpr", "vendete", "pubblicit", "sicuri i miei"],
        risposta: "Le tue chat le vedi solo tu. Jack non vende i dati e non ha pubblicità. Per rispondere, i messaggi passano dai fornitori di intelligenza artificiale, come spiega l'Informativa privacy.",
        azioni: [["Informativa privacy", documento("/privacy")], ["Scarica i miei dati", scarica]] },
      { id: "documenti", domanda: "Termini e condizioni", parole: ["termini", "condizion", "contratto", "legal", "regole", "garanzi", "vendita"],
        risposta: "Ci sono tre documenti: i Termini (le regole per usare Jack), le Condizioni di vendita (prezzi, rinnovo, disdetta, recesso in 14 giorni) e l'Informativa privacy.",
        azioni: [["Condizioni di vendita", documento("/vendita")], ["Termini", documento("/termini")], ["Privacy", documento("/privacy")]] },
      { id: "telefono", domanda: "Posso usare il numero di telefono?", parole: ["telefon", "cellulare", "numero", "sms", "whatsapp"],
        risposta: "Jack non ti chiede il numero di telefono: per la sicurezza bastano l'email (ti mandiamo i codici di conferma) e, se vuoi, la verifica in due passaggi con un'app. Così il tuo numero non lo dai a nessuno.",
        azioni: [["Verifica in due passaggi", apri("privacy")]] },
      { id: "segnala", domanda: "Qualcosa non funziona", parole: ["non funziona", "bug", "problema", "rotto", "si blocca", "lento", "errore", "crash", "non va", "non carica"],
        risposta: "Mi spiace! Raccontaci cosa è successo: arriva direttamente a chi sviluppa Jack. Più dettagli ci dai, prima lo sistemiamo.",
        azioni: [["Segnala un problema", () => segnalaProblema(), "primario"]] },
      { id: "persona", domanda: "Parlare con una persona", parole: ["persona", "umano", "operatore", "contatt", "assistenza", "parlare con", "scrivervi", "aiuto"],
        risposta: a.supporto_email ? `Scrivici a ${a.supporto_email}: ti risponde una persona, di solito entro un giorno. Oppure mandaci un messaggio da qui.`
          : "Mandaci un messaggio da qui: arriva direttamente a chi sviluppa Jack, e ti rispondiamo per email.",
        azioni: [...(a.supporto_email ? [["Scrivi un'email", () => { location.href = `mailto:${a.supporto_email}?subject=${encodeURIComponent("Aiuto con Jack")}`; }, "primario"]] : []),
          ["Manda un messaggio", () => segnalaProblema()]], poi: ["segnala"] },
      { id: "novita", domanda: "Le ultime novità", parole: ["novita", "nuovo", "aggiornament", "cosa c e di nuovo"],
        risposta: "Ti rifaccio vedere il giro delle cose nuove.", azioni: [["Rivedi le novità", () => { chiudi(); setTimeout(() => window.rivediNovita?.(), 250); }]] },
    ]);
  }
  // Dall'app del Play Store non si compra niente (app/play_store.py): via le domande sui prezzi e i pulsanti per pagare.
  const senzaAcquisti = (voci) => (!window.dalNegozio?.() ? voci
    : voci.filter((v) => !["piano", "credito", "fatture", "pagamento-fallito", "prova"].includes(v.id))
      .map((v) => ({ ...v, azioni: v.azioni.filter(([nome]) => !["Vedi i piani", "Carta e fatture", "Riattiva"].includes(nome)) })));

  // Le domande raccolte per argomento: sono le scelte dell'assistente e le Domande frequenti.
  const CATEGORIE_ASSISTENZA = [
    { id: "accesso", nome: "Accesso e password", argomenti: ["password-dimenticata", "cambia-password", "cambia-email", "codice", "pin", "telefono"] },
    { id: "pagamenti", nome: "Abbonamento e pagamenti", argomenti: ["piano", "disdici", "rimborso", "addebito", "fatture", "pagamento-fallito", "crediti", "credito", "prova", "allegati"] },
    { id: "sicurezza", nome: "Sicurezza e privacy", argomenti: ["accesso-strano", "due-passaggi", "esci", "proteggi", "privacy", "dati", "elimina", "documenti"] },
    { id: "uso", nome: "Chat e impostazioni", argomenti: ["cancella-chat", "archivia", "condividi", "memoria", "promemoria", "lingua", "aspetto", "voce", "profilo", "siti", "code", "sbaglia", "novita"] },
  ];
  const LIVELLI_PROBLEMA = { urgente: 0, attenzione: 1, consiglio: 2 };

  // La domanda piu' vicina: conta le parole chiave trovate (all'inizio di una parola), le piu' lunghe valgono di piu'.
  function cercaArgomento(testo, argomenti) {
    const t = normale(testo);
    return argomenti.map((x) => ({ x, punti: x.parole.reduce((n, p) => n + (t.includes(" " + p) ? p.length : 0), 0) }))
      .filter((r) => r.punti > 0).sort((a, b) => b.punti - a.punti);
  }

  // Il testo che scrive l'AI: righe e **grassetto**, mai HTML.
  const paragrafi = (testo) => String(testo || "").split("\n").map((r) => r.trim()).filter(Boolean)
    .map((riga) => h("p", {}, riga.replace(/^[-*•]\s+/, "• ").split(/\*\*(.+?)\*\*/).map((pezzo, i) => (i % 2 ? h("b", {}, pezzo) : pezzo))));

  // Quello che solo il browser sa (le notifiche bloccate), insieme al controllo del server.
  function problemiDelBrowser() {
    const fuori = [];
    if ("Notification" in window && Notification.permission === "denied") {
      fuori.push({ livello: "attenzione", titolo: "Notifiche bloccate", azione: "promemoria",
        testo: "Il browser blocca le notifiche di Jack, quindi i promemoria non ti arrivano. Riattivale dal lucchetto vicino all'indirizzo, o dalle impostazioni del telefono." });
    }
    return fuori;
  }

  // L'assistente: si sceglie tra le domande pronte (niente da scrivere); con «Altro…» si scrive e risponde l'AI,
  // che conosce le impostazioni e lo stato dell'account. Se l'AI non risponde, le risposte pronte per parole chiave.
  function assistente(a) {
    const argomenti = argomentiAssistenza(a);
    const perId = Object.fromEntries(argomenti.map((x) => [x.id, x]));
    const storia = h("div", { class: "assist-storia", role: "log", "aria-live": "polite", "aria-label": "Conversazione con l'assistenza" });
    const proposte = h("div", { class: "assist-proposte" });
    const campo = h("input", { class: "imp-input assist-campo", type: "text", maxlength: 500, autocomplete: "off",
      placeholder: "Scrivi cosa ti serve…", "aria-label": "Scrivi cosa ti serve" });
    const manda = h("button", { type: "submit", class: "assist-manda", "aria-label": "Manda", html: IC.manda });
    const scrivi = h("form", { class: "assist-scrivi", hidden: true }, campo, manda);
    const conversazione = [];  // {chi, testo}: per l'AI e per chi legge la segnalazione
    let occupato = false;
    let controllo = null;
    const giu = () => requestAnimationFrame(() => { storia.scrollTop = storia.scrollHeight; });

    const fumetto = (chi, ...contenuto) => {
      const el = h("div", { class: `assist-msg assist-${chi}` }, contenuto);
      storia.append(el);
      giu();
      return el;
    };
    const ricorda = (chi, testo) => {
      conversazione.push({ chi, testo: String(testo || "").slice(0, 600) });
      if (conversazione.length > 30) conversazione.shift();
    };
    const detto = (chi, testo) => { fumetto(chi, chi === "tu" ? testo : h("p", {}, testo)); ricorda(chi, testo); };
    const trascrizione = () => conversazione.map((m) => `${m.chi === "tu" ? "Utente" : "Assistenza"}: ${m.testo}`).join("\n");
    const scrivici = (tipo, testo = "") => segnalaProblema(testo, { tipo, conversazione: trascrizione() });
    const puntini = () => fumetto("jack", h("span", { class: "assist-puntini", "aria-label": "Sto scrivendo" }, h("i"), h("i"), h("i")));

    const chip = (etichetta, fai, extra = "") => h("button", { type: "button", class: `assist-chip ${extra}`.trim(), onclick: fai }, etichetta);
    const scelte = (...chips) => proposte.replaceChildren(...chips.filter(Boolean));
    const chipArgomento = (id) => perId[id] && chip(perId[id].domanda, () => scegli(perId[id]));
    const chipAltro = () => chip("Altro", apriScrittura, "assist-chip-altro");
    const chipInizio = () => chip("‹ Torna all'inizio", inizio, "assist-chip-muto");
    const bottoniDi = (x) => x.azioni.map(([etichetta, fai, variante]) => ui.bottone(etichetta, async () => {
      const esito = await fai();
      if (typeof esito === "string") detto("jack", esito);
    }, variante || ""));
    const conBottoni = (bottoni) => (bottoni.length ? h("div", { class: "assist-azioni" }, bottoni) : null);

    const menu = () => scelte(...CATEGORIE_ASSISTENZA.map((c) => chip(c.nome, () => categoria(c))),
      chip("Controlla il mio account", () => controlla(true)), chip("Qualcosa non funziona", nonFunziona), chipAltro());

    function rispondi(x) {
      fumetto("jack", h("p", {}, x.risposta), conBottoni(bottoniDi(x)));
      ricorda("jack", x.risposta);
    }
    function scegli(x) {
      detto("tu", x.domanda);
      rispondi(x);
      scelte(...[...(x.poi || []), "persona"].filter((id) => id !== x.id).slice(0, 3).map(chipArgomento), chipAltro(), chipInizio());
    }
    function categoria(c) {
      detto("tu", c.nome);
      detto("jack", "Su cosa ti serve aiuto?");
      scelte(...c.argomenti.map(chipArgomento), chipAltro(), chipInizio());
    }
    function inizio() {
      scrivi.hidden = true;
      detto("jack", "Di cos'altro hai bisogno?");
      menu();
    }
    function apriScrittura() {
      if (scrivi.hidden) {
        scrivi.hidden = false;
        detto("jack", "Scrivimi cosa ti serve, con parole tue: guardo anche come è messo il tuo account.");
      }
      scelte(chipInizio());
      campo.focus({ preventScroll: true });  // subito: se no i tasti finirebbero nella chat dietro
      giu();
    }

    // ---- il controllo dell'account
    const leggiControllo = () => (controllo ||= chiama("/api/assistenza/controllo").then((r) => (r.ok
      ? [...problemiDelBrowser(), ...(r.dati.problemi || [])].sort((x, y) => (LIVELLI_PROBLEMA[x.livello] ?? 3) - (LIVELLI_PROBLEMA[y.livello] ?? 3))
      : (controllo = null))));
    const problemaVisto = (p) => h("div", { class: `assist-problema assist-${p.livello}` },
      h("div", {}, h("b", {}, p.titolo), h("span", {}, p.testo)),
      perId[p.azione] ? h("button", { type: "button", class: "assist-sistema", onclick: () => scegli(perId[p.azione]) }, "Sistema") : null);
    const seri = (problemi) => problemi.filter((p) => p.livello !== "consiglio");

    async function controlla(chiesto) {
      if (chiesto) detto("tu", "Controlla il mio account");
      const attesa = chiesto ? puntini() : null;
      const problemi = await leggiControllo();
      attesa?.remove();
      if (!problemi) {
        if (chiesto) detto("jack", "Adesso non riesco a controllare il tuo account: riprova tra poco.");
        return;
      }
      const mostrati = chiesto ? problemi : seri(problemi);
      if (!mostrati.length) {
        if (chiesto) detto("jack", "Ho controllato il tuo account: è tutto a posto.");
        return;
      }
      fumetto("jack", h("p", {}, chiesto ? "Ho controllato il tuo account:" : "Ho dato un'occhiata al tuo account: c'è qualcosa da sistemare."),
        h("div", { class: "assist-problemi" }, mostrati.map(problemaVisto)));
      ricorda("jack", "Controllo dell'account: " + mostrati.map((p) => p.titolo).join("; "));
      if (chiesto) scelte(chipAltro(), chipInizio());
    }

    async function nonFunziona() {
      detto("tu", "Qualcosa non funziona");
      const attesa = puntini();
      const trovati = seri((await leggiControllo()) || []);
      attesa.remove();
      const testo = trovati.length ? "Ho guardato il tuo account: forse dipende da questo."
        : "Dal tuo account non vedo problemi. Raccontami cosa succede con «Altro…», oppure mandalo direttamente a chi sviluppa Jack: insieme arrivano il tuo piano e il tipo di dispositivo, così si capisce prima.";
      fumetto("jack", h("p", {}, testo), trovati.length ? h("div", { class: "assist-problemi" }, trovati.map(problemaVisto)) : null,
        conBottoni([ui.bottone("Segnala il problema", () => scrivici("problema"), "primario")]));
      ricorda("jack", testo);
      scelte(chipAltro(), chipInizio());
    }

    // ---- la domanda scritta: risponde l'AI, se no le risposte pronte
    function rispostaPronta(domanda) {
      const t = normale(domanda);
      const parole = t.split(" ").filter(Boolean).length;
      if (/^ (ciao|salve|buongiorno|buonasera|hey|ehi|hello)\b/.test(t) && parole <= 3) return "Ciao! Dimmi pure cosa ti serve.";
      if (/ (grazie|perfetto|ok|okay|va bene) /.test(t) && parole <= 4) return "Figurati! Se ti serve altro, sono qui.";
      return "";
    }
    function senzaAI(domanda) {
      const trovati = cercaArgomento(domanda, argomenti);
      if (!trovati.length) {
        fumetto("jack", h("p", {}, "Non ho una risposta pronta per questo. Prova con altre parole, oppure mandalo a noi: ti risponde una persona."),
          conBottoni([ui.bottone("Manda la domanda", () => scrivici("altro", domanda), "primario")]));
        ricorda("jack", "Nessuna risposta pronta.");
        return scelte(chipInizio());
      }
      const [primo, ...altri] = trovati;
      rispondi(primo.x);
      const vicini = altri.filter((r) => r.punti >= primo.punti * 0.7).map((r) => r.x.id);
      scelte(...[...vicini, ...(primo.x.poi || []), "persona"].filter((id) => id !== primo.x.id).slice(0, 3).map(chipArgomento), chipInizio());
    }
    async function chiediScritto(testo) {
      const domanda = String(testo || "").trim();
      if (!domanda || occupato) return;
      campo.value = "";
      const prima = conversazione.slice(-8);
      detto("tu", domanda);
      const pronta = rispostaPronta(domanda);
      if (pronta) return detto("jack", pronta);
      occupato = true;
      manda.disabled = true;
      const attesa = puntini();
      const r = await chiama("/api/assistenza/chiedi", { json: { domanda, storia: prima, bottoni: argomenti.map(({ id, domanda: d }) => ({ id, domanda: d })) } });
      attesa.remove();
      occupato = false;
      manda.disabled = false;
      if (!r.ok || !r.dati?.risposta) return senzaAI(domanda);
      // I bottoni scelti dall'AI; se non ne ha scelti, quelli della risposta pronta piu' vicina alla domanda.
      let azioni = (r.dati.azioni || []).map((id) => perId[id]).filter(Boolean);
      if (!azioni.length) azioni = cercaArgomento(domanda, argomenti).slice(0, 2).map((t) => t.x);
      const visti = new Set();
      const bottoni = azioni.flatMap((x) => bottoniDi(x).slice(0, 2)).filter((b) => !visti.has(b.textContent) && visti.add(b.textContent)).slice(0, 4);
      fumetto("jack", paragrafi(r.dati.risposta), conBottoni(bottoni));
      ricorda("jack", r.dati.risposta);
      scelte(chip("Non ho risolto: scrivi a una persona", () => scrivici("problema", domanda)), chipInizio());
    }
    scrivi.addEventListener("submit", (e) => { e.preventDefault(); chiediScritto(campo.value); });

    const nome = (preferenze.dati?.nome_preferito || "").trim();
    detto("jack", `Ciao${nome ? " " + nome : ""}! Sono l'assistenza di Jack. Scegli un argomento qui sotto; se non trovi quello che cerchi, tocca «Altro…» e scrivimi.`);
    menu();
    controlla(false);
    return h("section", { class: "imp-gruppo" }, h("div", { class: "imp-scheda assist" }, storia, proposte, scrivi));
  }

  // Le Domande frequenti, divise per argomento: da leggere con calma, senza la chat.
  function domandeFrequenti(a) {
    const perId = Object.fromEntries(argomentiAssistenza(a).map((x) => [x.id, x]));
    const freccia = () => h("span", { html: IC.freccia });
    return ui.gruppo("Domande frequenti", CATEGORIE_ASSISTENZA.map((c) => h("details", { class: "imp-domanda assist-faq" },
      h("summary", {}, c.nome, freccia()),
      h("div", { class: "assist-faq-elenco" }, c.argomenti.filter((id) => perId[id]).map((id) => h("details", { class: "imp-domanda" },
        h("summary", {}, perId[id].domanda, freccia()), h("p", {}, perId[id].risposta)))))));
  }

  // PIN dimenticato: password dell'account, PIN nuovo e codice via email.
  function pinDimenticato() {
    const password = account.ha_password ? ui.campo({ tipo: "password", etichetta: "Password dell'account", autocomplete: "current-password" }) : null;
    const pin = ui.campo({ tipo: "password", etichetta: "PIN nuovo", segnaposto: "4-8 cifre", max: 8, autocomplete: "new-password" });
    pin.input.inputMode = "numeric";
    const codice = campoCodice();
    modulo("Scegli un PIN nuovo", {
      nota: "Le chat bloccate restano bloccate: si aprono col PIN nuovo.",
      campi: [password, pin, codice].filter(Boolean),
      testo: "Salva il PIN",
      invia: async (chiudi) => {
        const r = await chiama("/api/pin/dimenticato", { json: { password: password ? password.input.value : "", pin: pin.input.value, ...codice.dati() } });
        if (codice.chiesto(r)) return null;
        if (!r.ok) return r.errore;
        chiudi();
        statoPin.impostato = true;
        avviso("PIN cambiato.");
        return null;
      },
    });
  }

  // «Scrivici»: problema, idea o altro. Arriva per email a chi sviluppa Jack, col piano e il tipo di dispositivo
  // (e la conversazione con l'assistenza, se si parte da li').
  const SEGNAPOSTO_SCRIVICI = {
    problema: "Cosa è successo? Dove eri, cosa hai toccato, cosa ti aspettavi. Più dettagli ci dai, prima lo sistemiamo.",
    idea: "Cosa vorresti che Jack sapesse fare, o cosa cambieresti?",
    altro: "Scrivi pure quello che vuoi dirci.",
  };
  function segnalaProblema(iniziale = "", { tipo: tipoIniziale = "problema", conversazione = "" } = {}) {
    let tipo = SEGNAPOSTO_SCRIVICI[tipoIniziale] ? tipoIniziale : "problema";
    const testo = ui.campo({ righe: 5, max: 2000, segnaposto: SEGNAPOSTO_SCRIVICI[tipo] });
    const tipi = ui.segmenti([["problema", "Qualcosa non va"], ["idea", "Un'idea"], ["altro", "Altro"]], tipo,
      (v) => { tipo = v; testo.input.placeholder = SEGNAPOSTO_SCRIVICI[v]; }, "Tipo di messaggio");
    testo.input.value = typeof iniziale === "string" ? iniziale : "";
    modulo("Scrivici", {
      nota: "Arriva a chi sviluppa Jack, insieme al tuo piano e al tipo di dispositivo"
        + (conversazione ? " e alla conversazione con l'assistenza" : "") + ". Se serve ti rispondiamo per email. Non scrivere password.",
      campi: [tipi, testo],
      testo: "Manda",
      invia: async (chiudi) => {
        const r = await chiama("/api/segnalazioni", { json: { tipo, testo: testo.input.value, conversazione, dove: navigator.userAgent.slice(0, 200) } });
        if (!r.ok) return r.errore;
        chiudi();
        avviso(tipo === "idea" ? "Grazie dell'idea! L'abbiamo ricevuta." : "Grazie! Il tuo messaggio è arrivato.");
        return null;
      },
    });
  }

  // «Risposta sbagliata» sotto una risposta (chat-messaggi.js): domanda e risposta partono solo se la persona le lascia allegate.
  function segnalaRisposta(domanda, risposta) {
    let cosa = "Dice una cosa falsa", allega = true;
    const tipi = ui.segmenti([["Dice una cosa falsa", "È falsa"], ["Non ha fatto quello che ho chiesto", "Non ha fatto"], ["È offensiva o pericolosa", "È offensiva"]], cosa, (v) => { cosa = v; }, "Cosa non va");
    const testo = ui.campo({ righe: 3, max: 1500, segnaposto: "Se vuoi, spiega qual era la risposta giusta." });
    const spunta = h("input", { type: "checkbox", checked: true, onchange: (e) => { allega = e.target.checked; } });
    modulo("Risposta sbagliata", {
      nota: "Arriva a chi sviluppa Jack, che la usa per correggerlo.",
      campi: [tipi, testo, h("label", { class: "imp-nota", style: "display:flex;gap:8px;align-items:center" }, spunta, "Manda anche la mia domanda e la risposta di Jack")],
      testo: "Manda",
      invia: async (chiudi) => {
        const r = await chiama("/api/segnalazioni", { json: { tipo: "problema", testo: `Risposta sbagliata. ${cosa}. ${testo.input.value}`.trim(),
          allegato: allega ? `Domanda: ${domanda.slice(0, 1200)}\n\nRisposta: ${risposta.slice(0, 2600)}` : "", dove: navigator.userAgent.slice(0, 200) } });
        if (!r.ok) return r.errore;
        chiudi();
        avviso("Grazie! Il tuo messaggio è arrivato.");
        return null;
      },
    });
  }
  window.segnalaRisposta = segnalaRisposta;

  function sezioneAssistenza(el, viva) {
    const contatto = h("div", {}, ui.caricamento());
    const chat = h("div", { class: "assist-posto" }, ui.caricamento());
    const faq = h("div", {});
    const disegna = (a) => {
      if (chat.isConnected) chat.replaceChildren(assistente(a));
      faq.replaceChildren(domandeFrequenti(a));
    };
    el.append(
      chat,
      faq,
      ui.gruppo("Scrivici", [
        ui.tocca("Qualcosa non va", "Raccontaci il problema: arriva direttamente a chi sviluppa Jack.", () => segnalaProblema("", { tipo: "problema" })),
        ui.tocca("Ho un'idea", "Una cosa che manca o che faresti diversa.", () => segnalaProblema("", { tipo: "idea" })),
        ui.tocca("Altro", "Qualsiasi altra cosa vuoi dirci.", () => segnalaProblema("", { tipo: "altro" })),
        contatto]),
      ui.gruppo("Documenti", [
        ui.tocca("Informativa privacy", "Quali dati usa Jack, a chi li manda e i tuoi diritti.", () => window.open("/privacy", "_blank", "noopener")),
        ui.tocca("Termini di servizio", "Le regole per usare Jack.", () => window.open("/termini", "_blank", "noopener")),
        ui.tocca("Condizioni di vendita", "Prezzi, rinnovo, disdetta e recesso entro 14 giorni.", () => window.open("/vendita", "_blank", "noopener")),
        ui.tocca("Le ultime novità", "Rivedi il giro delle cose nuove.", () => { chiudi(); setTimeout(() => window.rivediNovita?.(), 250); })]),
      h("p", { class: "imp-versione" }, "Jack · versione beta"));
    // L'assistente compare subito coi dati gia' letti; se non ci sono ancora, appena arrivano.
    let disegnato = false;
    if (account.username) { disegna(account); disegnato = true; }
    caricaAccount().then((a) => {
      if (!viva()) return;
      if (!disegnato) disegna(a || {});
      const email = a && a.supporto_email;
      if (!email) return contatto.remove();
      contatto.replaceChildren(ui.riga("Email dell'assistenza", "Ti risponde una persona, di solito entro un giorno.",
        h("a", { class: "imp-btn", href: `mailto:${email}?subject=${encodeURIComponent("Aiuto con Jack")}` }, "Scrivi")));
    });
  }

  // ================================================================ Gestione (solo chi gestisce Jack)
  // Numeri, utenti (cerca, scheda, azioni d'aiuto con conferma e registro), segnalazioni e stato del server.
  async function sezioneGestione(el, viva) {
    if (!account.username) { el.append(ui.caricamento()); await caricaAccount(); if (!viva()) return; el.replaceChildren(); }
    if (!account.amministratore) {
      el.append(h("p", { class: "imp-nota" }, "Questa sezione è solo per chi gestisce Jack."));
      return;
    }
    const numeri = h("div", { class: "gest-numeri" }, ui.caricamento());
    const campo = h("input", { class: "imp-input", type: "search", placeholder: "Cerca per nome, email o link di una pagina", "aria-label": "Cerca un utente", autocomplete: "off" });
    const utenti = h("div", { class: "gest-utenti" }, ui.caricamento());
    const segnalazioni = h("div", {}, ui.caricamento());
    const servizi = h("div", {}, ui.caricamento());
    const controlli = h("div", {});
    const messaggi = h("div", {});
    let tipo = "";
    const nota = (t) => h("p", { class: "imp-nota gest-vuoto" }, t);
    const quando = (iso) => (iso ? new Date(iso).toLocaleString(window.LOCALE_APP || "it-IT", { dateStyle: "medium", timeStyle: "short" }) : "");
    const NOMI_TIPO = { problema: "Problema", idea: "Idea", altro: "Messaggio" };

    el.append(
      numeri,
      controlli,
      ui.gruppo("Utenti", [h("div", { class: "imp-riga imp-colonna" }, campo), utenti]),
      ui.gruppo("Segnalazioni", [h("div", { class: "imp-riga imp-colonna" },
        ui.segmenti([["", "Tutte"], ["problema", "Problemi"], ["idea", "Idee"], ["altro", "Altro"]], "", (v) => { tipo = v; caricaSegnalazioni(); }, "Tipo di segnalazione")),
      segnalazioni]),
      messaggi,
      servizi);

    // ---- quante AI chiama un messaggio, per tipo di domanda (registro_ai.py): solo numeri, da quando il server è partito
    chiama("/api/gestione/servizi-ai").then((r) => {
      if (!viva() || !r.ok || !r.dati.messaggi?.length) return;
      const cifre = (v, d = 0) => Number(v).toLocaleString(window.LOCALE_APP || "it-IT", { maximumFractionDigits: d });
      const tutti = r.dati.messaggi.reduce((s, t) => s + t.messaggi, 0);
      const chiamate = r.dati.messaggi.reduce((s, t) => s + t.chiamate + t.chiamate_dopo, 0);
      messaggi.replaceChildren(ui.gruppo("Quanto lavora l'AI", r.dati.messaggi.map((t) => h("div", { class: "imp-riga" },
        ui.testo(`${{ delicato: "Salute, legge e soldi", code: "Jack Code", chiacchiera: "Chiacchiere", altro: "Altri messaggi" }[t.tipo] || t.tipo[0].toUpperCase() + t.tipo.slice(1)} · ${cifre(t.messaggi)}`, t.tipo === "senza AI" ? "Risposte date dal programma, senza chiamare nessuna AI." :
          `In media, chiamate prima della risposta: ${cifre(t.chiamate / t.messaggi, 1)}, dopo: ${cifre(t.chiamate_dopo / t.messaggi, 1)}. Token letti: ${cifre(t.entrati / t.messaggi)}, scritti: ${cifre(t.usciti / t.messaggi)}.`
          + (t.dalla_memoria ? ` Riletti a poco prezzo: ${cifre(100 * t.dalla_memoria / Math.max(1, t.entrati))}%.` : "") + (t.forte ? ` Modello più forte: ${cifre(t.forte)} volte.` : ""))))
        , `${cifre(tutti)} messaggi e ${cifre(chiamate)} chiamate da quando il server è partito. Si contano solo i numeri: né i testi né chi scrive.`));
    });

    // ---- numeri e stato del server
    chiama("/api/gestione/panoramica").then((r) => {
      if (!viva()) return;
      const riapri = () => viva() && mostra("gestione", false, true);
      // Serve la verifica in due passaggi: la accende la guida di quando si apre Jack; senza una password si fa dalle impostazioni.
      const manca = r.stato === 403 && r.dati?.proteggi;
      if (manca) return el.replaceChildren(ui.gruppo("", [ui.riga("Proteggi il tuo account", r.errore,
        ui.bottone("Attiva", () => ("password" in manca ? guidaProtezione(manca, riapri) : mostra("privacy", true)), "primario"))]));
      // Da un dispositivo nuovo serve prima il «Sì, sono io» dell'email: si legge una volta sola, non in ogni riquadro.
      if (r.stato === 403) return el.replaceChildren(nota(r.errore), ui.bottone("Riprova", riapri));
      if (!r.ok) { numeri.replaceChildren(nota(r.errore)); servizi.replaceChildren(); return; }
      const n = r.dati.numeri;
      const cifra = (v, t) => h("div", { class: "gest-cifra" }, h("b", {}, v ?? "—"), h("span", {}, t));
      const soldi = (v) => (v == null ? null : `${Number(v).toLocaleString(window.LOCALE_APP || "it-IT", { maximumFractionDigits: 2 })} €`);
      const abbonati = n.abbonati ? Object.values(n.abbonati).reduce((a, b) => a + b, 0) : null;
      numeri.replaceChildren(cifra(n.utenti, "account"), cifra(n.nuovi_7_giorni, "nuovi in 7 giorni"), cifra(n.segnalazioni_7_giorni, "segnalazioni in 7 giorni"),
        ...(n.abbonati ? [cifra(abbonati, Object.entries(n.abbonati).map(([p, q]) => `${q} ${p}`).join(" · ") || "abbonati"),
          cifra(soldi(n.al_mese), "abbonamenti al mese"), cifra(soldi(n.incassato_30_giorni), `incassati in 30 giorni${n.rimborsato_30_giorni ? ` (${soldi(n.rimborsato_30_giorni)} rimborsati)` : ""}`)] : []),
        cifra(n.spesa_mese == null ? null : `${n.spesa_mese} $`, `ragionamento a pagamento questo mese, su ${n.tetto_mese} $`),
        cifra(n.spesa_prove == null ? null : `${n.spesa_prove} $`, `per prove e regali questo mese, su ${n.tetto_prove} $`),
        ...(n.gratis ? [cifra(n.gratis.attivi_oggi, `con Gratis attivi oggi, su circa ${n.gratis.persone_che_reggono} che le AI gratuite reggono`)] : []),
        ...(n.posti && n.posti.liberi !== null ? [cifra(n.posti.liberi, "posti liberi per persone nuove"), cifra(n.posti.in_lista, "in lista d'attesa")] : []),
        ...(n.aspettano_plus ? [cifra(n.aspettano_plus, "vogliono sapere quando apre Plus")] : []),
        ...(n.aspettano_apertura ? [cifra(n.aspettano_apertura, "vogliono sapere quando apre Jack")] : []));
      if (n.gratis) numeri.after(contatoreGratis(n.gratis));
      if (n.gradini) numeri.after(massimoGratis(n.gradini));
      const elenco = [...r.dati.servizi].sort((a, b) => (a.acceso - b.acceso) || (b.importante - a.importante));
      const spenti = elenco.filter((s) => !s.acceso);
      servizi.replaceChildren(ui.gruppo("Stato del server", elenco.map((s) => h("div", { class: "imp-riga gest-servizio" },
        h("span", { class: `gest-pallino ${s.acceso ? "acceso" : s.importante ? "spento-importante" : "spento"}`, "aria-label": s.acceso ? "acceso" : "spento" }),
        ui.testo(s.nome, s.acceso ? s.serve : `${s.serve} Manca su Render: ${s.chiavi}.`))),
      spenti.length ? `${spenti.length} ${spenti.length === 1 ? "servizio spento" : "servizi spenti"}. Le chiavi vanno nel pannello di Render (Environment), mai in chat.`
        : "Tutto acceso."));
    });

    // ---- la sentinella (app/sentinella.py): ogni controllo verde o rosso e gli ultimi problemi. Si rilegge ogni minuto.
    const LIVELLI = { verde: ["acceso", "a posto"], rosso: ["spento-importante", "problema"], informativo: ["spento", "da sapere"] };
    function caricaControlli() {
      chiama("/api/gestione/controlli").then((r) => {
        if (!viva()) return;
        if (!r.ok) return controlli.replaceChildren();
        const d = r.dati;
        const ora = (t) => quando(new Date(t * 1000).toISOString());
        const righe = d.controlli.map((c) => h("div", { class: "imp-riga gest-servizio" },
          h("span", { class: `gest-pallino ${(LIVELLI[c.livello] || LIVELLI.verde)[0]}`, "aria-label": (LIVELLI[c.livello] || LIVELLI.verde)[1] }),
          ui.testo(c.nome, c.da ? `${c.testo} Dalle ${ora(c.da)}.` : c.testo)));
        const ultimi = d.ultimi.length ? h("details", { class: "imp-domanda gest-dettagli" },
          h("summary", {}, `Ultimi problemi (${d.ultimi.length})`, h("span", { html: IC.freccia })),
          h("ul", { class: "gest-elenco" }, d.ultimi.map((u) => h("li", {}, h("b", {}, `${ora(u.quando)} · ${u.nome}: `), u.testo)))) : null;
        const come = !d.invio_attivo ? "Su questo server gli avvisi sono spenti: partono solo da quello pubblico."
          : d.email && d.notifiche ? "Quando un controllo diventa rosso ti arrivano un'email e una notifica, al massimo una volta all'ora, e un altro avviso quando torna a posto."
          : d.email ? "Quando un controllo diventa rosso ti arriva un'email, al massimo una volta all'ora, e un'altra quando torna a posto."
          : d.notifiche ? "Quando un controllo diventa rosso ti arriva una notifica, al massimo una volta all'ora, e un'altra quando torna a posto."
          : "Gli avvisi non hanno dove arrivare: servono l'invio delle email con SUPPORTO_EMAIL, oppure le notifiche.";
        controlli.replaceChildren(ui.gruppo("Controlli", [...righe, ultimi].filter(Boolean),
          `${come} Se il server si spegne non può avvisarti: per quello serve un controllo da fuori su /salute.`));
      });
    }
    caricaControlli();
    const giroControlli = setInterval(() => (viva() ? caricaControlli() : clearInterval(giroControlli)), 60000);

    // ---- quanto si puo' spendere al mese per chi ha Gratis, tutti insieme (gratis.py)
    function massimoGratis(g) {
      const euro = (v) => `${Number(v).toLocaleString(window.LOCALE_APP || "it-IT", { maximumFractionDigits: 2 })} €`;
      const cifra = h("input", { type: "number", min: "0", max: "1000", step: "1", inputmode: "decimal", value: g.tetto || "", placeholder: "0", "aria-label": "Massimo al mese, in euro" });
      const come = !g.tetto ? "Spento: Gratis usa solo le AI gratuite. Scrivi quanto vuoi spendere al massimo in un mese per tutti insieme."
        : !g.chiave ? `Pronto con ${euro(g.tetto)} al mese, ma manca la chiave a pagamento: per ora non spende niente.`
        : !g.base ? `Finiti i ${euro(g.tetto)} di questo mese: fino al prossimo rispondono le AI gratuite.`
        : `Spesi ${euro(g.speso)} su ${euro(g.tetto)} questo mese. Siti gratis: ${g.siti ? "aperti" : "fermi"}. Messaggi in più: ${g.extra_aperti ? `aperti, restano ${euro(g.barattolo)}` : "chiusi"}.`;
      const salva = ui.bottone("Salva", async () => {
        const v = cifra.value.trim() === "" ? 0 : Number(cifra.value);
        const r = await chiama("/api/gestione/gratis", { json: { tetto: v } });
        if (!viva()) return;
        if (!r.ok) return avviso(r.errore, 6000);
        riquadro.replaceWith(massimoGratis(r.dati));
        avviso("Salvato.");
      }, "primario");
      const riquadro = ui.gruppo("Massimo al mese per il Gratis", [
        h("div", { class: "imp-riga imp-colonna" }, ui.testo(g.tetto ? `Al massimo ${euro(g.tetto)} al mese` : "Spento", come)),
        g.tetto && g.chiave ? h("div", { class: "piani-uso" }, h("div", { class: "piani-avanzamento", style: `--p:${Math.min(1, g.speso / g.tetto).toFixed(3)}` }, h("i"))) : "",
        h("div", { class: "imp-riga" }, cifra, salva)],
      "Vale per tutte le persone insieme. Metti lo stesso massimo anche sul sito del servizio a pagamento: è il blocco più sicuro.");
      return riquadro;
    }

    // ---- il contatore del Gratis: a che punto sono le AI gratuite oggi (uso_gratis.py)
    function contatoreGratis(g) {
      const FRASI = {
        ok: "Le AI gratuite bastano: il Gratis non ti costa niente.",
        attenzione: "Ti stai avvicinando al limite delle AI gratuite: è il momento di decidere un budget per il Gratis, o un tetto al giorno più basso.",
        pieno: "Oggi le AI gratuite sono finite: i messaggi aspettano, e Jack risponde da solo appena si libera un posto.",
      };
      const righe = g.servizi.map((s) => h("div", { class: "piani-uso-voce" },
        h("div", { class: "piani-uso-riga" }, h("span", {}, s.nome || s.servizio), h("b", {}, s.finito ? "finita per oggi" : `${numero(s.usate)} su circa ${numero(s.al_giorno)}`)),
        h("div", { class: "piani-avanzamento", style: `--p:${s.finito ? 1 : Math.min(1, s.usate / Math.max(1, s.al_giorno)).toFixed(3)}` }, h("i"))));
      return ui.gruppo("Gratis oggi", [
        h("div", { class: "imp-riga imp-colonna" },
          ui.testo(g.livello === "ok" ? "Tutto bene" : g.livello === "attenzione" ? "Vicino al limite" : "Limite raggiunto", FRASI[g.livello])),
        h("div", { class: "piani-uso" }, ...righe),
      ], `${g.nota ? g.nota + " " : ""}Oltre ${numero(g.soglia)} persone attive al giorno ti arriva un'email, al massimo una al giorno.`);
    }

    // ---- utenti
    let timer = 0;
    async function cerca() {
      const r = await chiama("/api/gestione/utenti?q=" + encodeURIComponent(campo.value.trim()));
      if (!viva()) return;
      if (!r.ok) return utenti.replaceChildren(nota(r.errore));
      utenti.replaceChildren(...(r.dati.utenti.length
        ? r.dati.utenti.map((u) => ui.tocca(u.username + (u.sospeso ? " · sospeso" : ""), `${u.email || "senza email"} · dal ${quando(u.creato)}`, () => apriUtente(u.username)))
        : [nota("Nessun utente trovato.")]));
    }
    campo.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(cerca, 250); });
    cerca();

    function chiediAzione(u, azione, titolo, spiegazione, testo, variante, dati = {}) {
      modulo(titolo, {
        nota: spiegazione, testo, variante,
        invia: async (chiudi) => {
          const r = await chiama(`/api/gestione/utenti/${encodeURIComponent(u.username)}/azione`, { json: { azione, ...dati } });
          if (!r.ok) return r.errore;
          chiudi();
          avviso(r.dati.esito);
          apriUtente(u.username);
          return null;
        },
      });
    }

    async function apriUtente(nome) {
      utenti.replaceChildren(ui.caricamento());
      utenti.closest(".imp-gruppo")?.scrollIntoView({ block: "start", behavior: "smooth" });
      const r = await chiama("/api/gestione/utenti/" + encodeURIComponent(nome));
      if (!viva()) return;
      if (!r.ok) return utenti.replaceChildren(nota(r.errore), ui.bottone("‹ Torna ai risultati", cerca, "testo"));
      const u = r.dati;
      const io = u.username === account.username;
      const azioni = [
        u.email && ui.bottone("Manda il link per la password", () => chiediAzione(u, "link-password", "Mandare il link?",
          `Arriva a ${u.email} e vale un'ora: con quello sceglie una password nuova.`, "Manda", "primario")),
        !io && ui.bottone("Esci da tutti i dispositivi", () => chiediAzione(u, "esci-ovunque", `Scollegare ${u.username}?`,
          "Esce da ogni telefono e computer: dovrà rientrare. Utile se ha perso un dispositivo.", "Scollega", "pericolo")),
        !io && u.due_passaggi && ui.bottone("Togli la verifica in due passaggi", () => chiediAzione(u, "togli-due-passaggi", "Togliere la verifica in due passaggi?",
          "Solo se hai verificato che è davvero lui (per esempio risponde dalla sua email) e ha perso l'app dei codici.", "Togli", "pericolo")),
        u.sospeso
          ? ui.bottone("Riattiva l'account", () => chiediAzione(u, "riattiva", `Riattivare ${u.username}?`, "Potrà entrare di nuovo.", "Riattiva", "primario"))
          : !io && ui.bottone("Sospendi l'account", () => chiediAzione(u, "sospendi", `Sospendere ${u.username}?`,
            "Non potrà più entrare finché non lo riattivi, ed esce subito da tutti i dispositivi. Le sue pagine e le chat che ha condiviso non si aprono più. I suoi dati restano.", "Sospendi", "pericolo")),
        u.regalo
          ? ui.bottone("Togli il piano regalato", () => chiediAzione(u, "togli-regalo", "Togliere il piano regalato?",
            "Torna al piano che aveva prima (o a quello che paga).", "Togli", "pericolo"))
          : !io && ui.bottone("Regala un piano per 30 giorni", () => {
            let pianoScelto = "plus";
            const scelta = ui.segmenti([["plus", "Plus"], ["pro", "Pro"], ["max", "Max"]], pianoScelto, (v) => { pianoScelto = v; }, "Piano da regalare");
            modulo(`Regalare un piano a ${u.username}?`, {
              nota: "Vale da subito per 30 giorni, poi torna da solo al piano di prima. Non paga niente.", campi: [scelta],
              testo: "Regala", variante: "primario",
              invia: async (chiudi) => {
                const r = await chiama(`/api/gestione/utenti/${encodeURIComponent(u.username)}/azione`, { json: { azione: "regala", piano: pianoScelto } });
                if (!r.ok) return r.errore;
                chiudi();
                avviso(r.dati.esito);
                apriUtente(u.username);
                return null;
              },
            });
          }),
      ].filter(Boolean);
      const elenco = (titolo, righe) => (righe.length ? h("details", { class: "imp-domanda gest-dettagli" },
        h("summary", {}, `${titolo} (${righe.length})`, h("span", { html: IC.freccia })), h("ul", { class: "gest-elenco" }, righe)) : null);
      utenti.replaceChildren(h("div", { class: "gest-scheda" },
        h("button", { type: "button", class: "assist-chip assist-chip-muto", onclick: cerca }, "‹ Torna ai risultati"),
        h("div", { class: "gest-nome" }, h("b", {}, u.username), u.sospeso ? h("span", { class: "gest-etichetta" }, "Sospeso") : null),
        h("p", { class: "imp-nota" }, `${u.email || "senza email"}${u.email && !u.email_confermata ? " (non confermata)" : ""}`
          + ` · entra con ${u.accesso.join(" e ") || "niente"} · dal ${quando(u.creato)}`),
        u.problemi.length ? h("div", { class: "assist-problemi" }, u.problemi.map((p) => h("div", { class: `assist-problema assist-${p.livello}` },
          h("div", {}, h("b", {}, p.titolo), h("span", {}, p.testo))))) : null,
        h("ul", { class: "gest-elenco" }, u.stato.map((riga) => h("li", {}, riga.replace(/^- /, "")))),
        h("div", { class: "assist-azioni" }, azioni),
        elenco("Pagine online", u.pagine.map((p) => h("li", {}, h("a", { href: p.url, target: "_blank", rel: "noopener" }, p.titolo), " ",
          h("button", { type: "button", class: "imp-link", onclick: () => chiediAzione(u, "togli-pagina", `Togliere «${p.titolo}»?`,
            "Il link smette subito di funzionare, per tutti. Non si può annullare.", "Togli", "pericolo", { pagina: p.id }) }, "Togli")))),
        elenco("Dispositivi", u.dispositivi.map((d) => h("li", {}, `${d.nome}${d.ultimo ? " · " + quando(d.ultimo) : ""}`))),
        elenco("Segnalazioni", u.segnalazioni.map((s) => h("li", {}, h("b", {}, `${NOMI_TIPO[s.tipo] || "Messaggio"} · ${quando(s.quando)}: `), s.testo))),
        elenco("Registro delle azioni", u.registro.map((v) => h("li", {}, `${quando(v.quando)} · ${v.chi}: ${v.azione}${v.nota ? " " + v.nota : ""}`)))));
    }

    // ---- segnalazioni
    async function caricaSegnalazioni() {
      segnalazioni.replaceChildren(ui.caricamento());
      const r = await chiama("/api/gestione/segnalazioni" + (tipo ? "?tipo=" + tipo : ""));
      if (!viva()) return;
      if (!r.ok) return segnalazioni.replaceChildren(nota(r.errore));
      const righe = r.dati.segnalazioni;
      if (!righe.length) return segnalazioni.replaceChildren(nota("Nessuna segnalazione."));
      segnalazioni.replaceChildren(...righe.map((s) => {
        const riga = h("div", { class: "imp-riga gest-segnalazione" + (s.letta ? " letta" : "") },
          h("div", { class: "gest-segn-testo" },
            h("span", { class: "imp-descr" }, `${NOMI_TIPO[s.tipo] || "Messaggio"} · ${s.username.replace(/^sito:/, "dal sito, ")} · ${quando(s.creata_at)}`),
            h("span", { class: "gest-segn-corpo" }, s.testo)),
          h("div", { class: "gest-segn-azioni" },
            s.username.startsWith("sito:") // ha scritto dal sito, senza entrare: si risponde per email
              ? h("a", { class: "imp-link", href: `mailto:${encodeURIComponent(s.username.slice(5))}?subject=${encodeURIComponent("Assistenza di Jack")}` }, "Rispondi")
              : h("button", { type: "button", class: "imp-link", onclick: () => apriUtente(s.username) }, "Utente"),
            h("button", { type: "button", class: "imp-link", onclick: async (e) => {
              s.letta = !s.letta;
              riga.classList.toggle("letta", s.letta);
              e.currentTarget.textContent = s.letta ? "Da leggere" : "Letta";
              await chiama(`/api/gestione/segnalazioni/${encodeURIComponent(s.id)}`, { json: { letta: s.letta } });
            } }, s.letta ? "Da leggere" : "Letta")));
        return riga;
      }));
    }
    caricaSegnalazioni();
  }

  // ================================================================ FINESTRA
  const SEZIONI = [
    { id: "account", titolo: "Account", disegna: sezioneAccount },
    { id: "aspetto", titolo: "Aspetto", disegna: sezioneAspetto },
    { id: "personalizza", titolo: "Personalizzazione", disegna: sezionePersonalizza },
    { id: "voce", titolo: "Voce", disegna: sezioneVoce },
    { id: "chat", titolo: "Chat", disegna: sezioneChat },
    { id: "memoria", titolo: "Memoria", disegna: sezioneMemoria },
    { id: "connettori", titolo: "Connettori", disegna: sezioneConnettori },
    { id: "notifiche", titolo: "Notifiche", disegna: sezioneNotifiche },
    { id: "privacy", titolo: "Privacy e sicurezza", disegna: sezionePrivacy },
    { id: "abbonamento", titolo: "Piano", disegna: sezioneAbbonamento },
    { id: "credito", titolo: "Credito", disegna: (el, viva) => window.JackCredito?.apri(el, viva) }, // static/credito.js
    { id: "assistenza", titolo: "Assistenza", disegna: sezioneAssistenza },
    { id: "gestione", titolo: "Gestione", disegna: sezioneGestione, soloGestori: true },
  ];
  // Nomi vecchi (link e giri delle novita' di prima).
  const ALIAS = { app: "connettori", profilo: "account", internet: "personalizza", funzioni: "personalizza", dispositivi: "privacy", benessere: "notifiche", piano: "abbonamento", team: "abbonamento", crediti: "credito", ricarica: "credito" };

  const radice = $("imp");
  const nav = $("imp-nav");
  const contenuto = $("imp-contenuto");
  const titoloPagina = $("imp-pagina-titolo");
  const mobile = window.matchMedia("(max-width: 760px)");
  let attuale = null;
  let giro = 0;
  let scritto = false; // in questa pagina ha scritto qualcosa: se chiude e riapre lo ritrova
  contenuto.addEventListener("input", (e) => { if (e.target.matches("textarea, input:not([type=checkbox]):not([type=radio]):not([type=range])")) scritto = true; });
  let livelliStoria = 0;
  let chiusuraInCorso = false;

  // Il menu e' a gruppi, cosi' si trova a colpo d'occhio. Sul telefono in cima c'e' il profilo (che apre Account) e
  // accanto a qualche voce si legge com'e' adesso: tema, voce, piano.
  const GRUPPI_NAV = [["account"], ["aspetto", "personalizza", "voce", "chat", "memoria"], ["connettori", "notifiche"], ["privacy", "abbonamento", "credito", "assistenza"]];
  const fotoNav = h("span", { class: "imp-voce-foto", "aria-hidden": "true" });
  const nomeNav = h("strong");
  const emailNav = h("small");
  const vociNav = SEZIONI.map((s) => h("button", { type: "button", class: "imp-voce" + (s.id === "account" ? " imp-voce-profilo" : ""), dataset: { sezione: s.id }, onclick: () => mostra(s.id, true) },
    s.id === "account" && [fotoNav, h("span", { class: "imp-voce-persona" }, nomeNav, emailNav)],
    h("span", { class: "imp-voce-icona", html: IC[s.id] }),
    h("span", { class: "imp-voce-testo" }, s.titolo),
    h("span", { class: "imp-voce-valore" }),
    h("span", { class: "imp-voce-chevron", html: IC.freccia })));
  const voceNav = (id) => vociNav.find((v) => v.dataset.sezione === id);
  // Passando (o appoggiando il dito) su queste voci i loro dati partono prima del clic: la pagina si apre gia' piena.
  for (const [id, url] of [["connettori", "/api/connettori"]]) {
    for (const ev of ["pointerenter", "pointerdown"]) voceNav(id).addEventListener(ev, () => { if (!ultime.has(url)) leggi(url); });
  }
  const senzaGruppo = SEZIONI.map((s) => s.id).filter((id) => !GRUPPI_NAV.flat().includes(id));
  nav.append(...[...GRUPPI_NAV, senzaGruppo].filter((g) => g.length).map((g) => h("div", { class: "imp-nav-gruppo" }, g.map(voceNav))));
  function aggiornaNav() {
    const d = preferenze.dati || {};
    const a = { ...statoAccount, ...account };
    const nome = (d.nome_preferito || d.nome_completo || a.username || "Jack").trim();
    fotoNav.replaceChildren(d.foto_profilo ? h("img", { src: d.foto_profilo, alt: "" }) : nome[0].toUpperCase());
    nomeNav.textContent = nome;
    emailNav.textContent = a.email || (a.username ? "@" + a.username : "");
    const voci = ultime.get("/api/voce/voci")?.dati?.voci || [];
    const valori = {
      aspetto: { auto: "Automatico", chiaro: "Chiaro", scuro: "Scuro" }[aspetto.tema],
      voce: (voci.find((v) => v.id === d.voce) || voci[0])?.nome,
      abbonamento: a.piano_dal_team ? "Team" : PIANI.find((p) => p.id === a.piano)?.nome,
      credito: window.JackCredito?.saldo(),
    };
    voceNav("credito").hidden = !!window.dalNegozio?.() && !valori.credito;
    for (const [id, valore] of Object.entries(valori)) voceNav(id).querySelector(".imp-voce-valore").textContent = valore || "";
  }
  // «Gestione» si vede solo a chi gestisce Jack (il server comunque risponde solo a loro).
  const vociSoloGestori = vociNav.filter((v) => SEZIONI.find((x) => x.id === v.dataset.sezione)?.soloGestori);
  const aggiornaVociGestori = () => {
    for (const v of vociSoloGestori) v.hidden = !(account.amministratore || statoAccount.amministratore);
    for (const g of nav.children) g.hidden = [...g.children].every((v) => v.hidden);
  };
  aggiornaVociGestori();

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
    scritto = false;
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
    aggiornaVociGestori();
    aggiornaNav();
    caricaAccount().then(() => { aggiornaVociGestori(); aggiornaNav(); });
    document.body.classList.add("imp-aperte");
    radice.classList.remove("in-pagina");
    spingiStoria();
    if (mobile.matches && !sezione) {
      attuale = null;
      giro++;
      contenuto.replaceChildren();
      for (const v of vociNav) v.classList.remove("attiva");
    } else {
      // La stessa pagina di prima si ridisegna: coi dati di allora un dispositivo appena scollegato restava nell'elenco. Resta com'era solo se
      // ci stava scrivendo, o parlando con l'assistenza.
      mostra(sezione || attuale || "account", false, !scritto && attuale !== "assistenza");
      if (mobile.matches) { radice.classList.add("in-pagina"); spingiStoria(); }
    }
    // Il fuoco va sulla finestra (non su una voce, che resterebbe col contorno acceso).
    const finestra = radice.querySelector(".imp-finestra");
    finestra.tabIndex = -1;
    finestra.focus({ preventScroll: true });
    preferenze.aggiorna().then(aggiornaNav);
    leggi("/api/memoria");
    leggi("/api/voce/voci").then(aggiornaNav);
  }

  function chiudiDavvero() {
    radice.hidden = true;
    document.body.classList.remove("imp-aperte");
    radice.classList.remove("in-pagina");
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
    if (mobile.matches && radice.classList.contains("in-pagina") && livelliStoria > 0) { radice.classList.remove("in-pagina"); aggiornaNav(); return; }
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
  ritornoPagamento();

  // Ritorno da Gmail, Spotify, Notion...: si riapre Connettori, che dice com'è andata. I piani: chiesti da una chat accanto al
  // Team, dove le Impostazioni non ci sono (finestre.js).
  const daAprire = new URLSearchParams(location.search);
  const pagina = daAprire.has("connettori") ? "connettori" : ["abbonamento", "credito"].find((x) => x === daAprire.get("impostazioni")) || "";
  if (pagina) {
    history.replaceState(history.state, "", location.pathname);
    setTimeout(() => apri(pagina), 200);
  }
  // App Android: «Torna su Jack» dalla pagina finale in Chrome riapre l'app col codice.
  window.Capacitor?.Plugins?.App?.addListener?.("appUrlOpen", async ({ url }) => {
    const m = /[?&]codice=(\d{6})/.exec(url || "");
    if (!m) return;
    const r = await chiama("/api/connettori/codice", { json: { codice: m[1] } });
    avviso(r.ok ? `${r.dati.nome} collegato${r.dati.account ? ": " + r.dati.account : ""}.` : r.errore, 6000);
    if (radice.hidden) apri("connettori"); else mostra("connettori", false, true);
  });
  // Tornando a Jack dopo aver dato il permesso in un'altra app (Chrome): Connettori si aggiorna da solo.
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && !radice.hidden && attuale === "connettori") mostra("connettori", false, true);
  });

  // Le preferenze arrivano quando il browser e' libero: aprire le Impostazioni e' immediato.
  if (window.requestIdleCallback) window.requestIdleCallback(() => preferenze.carica(), { timeout: 5000 });
  else setTimeout(() => preferenze.carica(), 2500);
})();
