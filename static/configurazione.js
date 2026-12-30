// Primo accesso: quattro passaggi per sistemare l'account (nome e foto, a cosa serve Jack,
// come rispondere, aspetto), poi il benvenuto. Ogni passaggio si salta; alla fine Jack
// scrive il suo primo messaggio in una chat nuova.
// Usa da chat.js: window.configurazioneFinita(idChat); da aspetto.js: COLORI_APP,
// caricaAspetto, applicaAspetto, salvaAspetto.

(function () {
  "use strict";

  // La prima richiesta, scritta nella casella del sito prima di entrare: static/sito.js la lascia nella memoria del
  // browser come {t: testo, q: quando}. Vale 7 giorni; scaduta o scritta male si butta. La mostrano il benvenuto qui
  // sotto e chat-avvio.js, che poi la tolgono: in Jack si ritrova una volta sola. (La pagina d'accesso la fa solo
  // vedere, con lo stesso controllo.) Nelle chat in finestra questo file non c'e': li' non si tocca.
  const CHIAVE_PRIMO = "jack_primo_lavoro";
  window.primoLavoroJack = {
    leggi() {
      let p = null;
      try { p = JSON.parse(localStorage.getItem(CHIAVE_PRIMO)); } catch { /* scritta male: si butta qui sotto */ }
      const testo = typeof p?.t === "string" ? p.t.trim().slice(0, 200) : "";
      const eta = Date.now() - Number(p?.q || NaN); // un orologio appena corretto puo' dare una data poco piu' avanti
      if (testo && eta > -86400000 && eta < 7 * 86400000) return testo;
      this.togli();
      return "";
    },
    togli() {
      try { localStorage.removeItem(CHIAVE_PRIMO); } catch { /* niente */ }
    },
  };

  const disegno = (corpo) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${corpo}</svg>`;
  const USI = [
    ["studio", disegno('<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.6V16c1.5 1.5 3.5 2.2 5.5 2.2s4-.7 5.5-2.2v-4.4M21.5 9.5v5"/>'), "Studio", "Capire, ripassare, esercitarsi"],
    ["lavoro", disegno('<rect x="3" y="7.5" width="18" height="12.5" rx="2.5"/><path d="M8.5 7.5V6A2 2 0 0 1 10.5 4h3a2 2 0 0 1 2 2v1.5M3 12.5h18"/>'), "Lavoro", "Email, documenti, organizzazione"],
    ["scrittura", disegno('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>'), "Scrittura", "Testi, post, storie"],
    ["programmazione", disegno('<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14"/>'), "Programmazione", "Codice ed errori"],
    ["quotidiano", disegno('<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>'), "Tutti i giorni", "Ricette, viaggi, consigli"],
  ];
  const LUNGHEZZE = [
    ["breve", "Brevi", "Vado dritto al punto."],
    ["equilibrato", "Equilibrate", "Il giusto, con qualche esempio."],
    ["dettagliato", "Dettagliate", "Spiego tutto per bene."],
  ];
  const TONI = [["", "Lo decide Jack"], ["amichevole", "Amichevole"], ["formale", "Formale"]];
  // [id, nome, sfondo, fumetto, righe] per l'anteprima del tema.
  const TEMI = [
    ["chiaro", "Chiaro", "#ffffff", "#f1f1f0", "rgba(0,0,0,.14)"],
    ["scuro", "Scuro", "#1b1b1b", "#2c2c2c", "rgba(255,255,255,.2)"],
    ["auto", "Automatico", "linear-gradient(90deg,#ffffff 50%,#1b1b1b 50%)", "#8a8a8a", "rgba(127,127,127,.4)"],
  ];
  const ESEMPI = {
    studio: ["Spiegami la fotosintesi come se avessi 12 anni", "Fammi 5 domande per ripassare la Rivoluzione francese"],
    lavoro: ["Scrivi una email per chiedere un giorno di ferie", "Organizzami la settimana di lavoro"],
    scrittura: ["Scrivi l'inizio di un racconto giallo ambientato a Venezia", "Dammi 5 idee per un post su Instagram"],
    programmazione: ["Spiegami cos'è un'API con un esempio", "Scrivi una funzione Python che ordina una lista di nomi"],
    quotidiano: ["Cosa cucino stasera con uova, zucchine e parmigiano?", "Organizzami un weekend a Firenze"],
  };

  // h("div", { class, onclick }, ...figli)
  function h(tag, props, ...figli) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") el.className = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (k === "html") el.innerHTML = v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const f of figli.flat()) if (f !== null && f !== undefined && f !== false) el.append(f);
    return el;
  }

  const salva = (campi) => fetch("/api/preferenze", {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(campi),
  }).then((r) => (r.ok ? r.json() : null)).catch(() => null);

  function fotoPiccola(file) {
    return new Promise((ok, no) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        const c = document.createElement("canvas");
        c.width = c.height = 160;
        const s = Math.max(160 / img.width, 160 / img.height);
        c.getContext("2d").drawImage(img, (160 - img.width * s) / 2, (160 - img.height * s) / 2, img.width * s, img.height * s);
        URL.revokeObjectURL(url);
        ok(c.toDataURL("image/jpeg", 0.85));
      };
      img.onerror = () => { URL.revokeObjectURL(url); no(); };
      img.src = url;
    });
  }

  window.avviaConfigurazione = async function (account) {
    if (document.getElementById("conf")) return;
    let prefs = {};
    try { prefs = (await (await fetch("/api/preferenze")).json()).preferenze || {}; } catch { /* si parte dai valori vuoti */ }
    const scelte = {
      nome: prefs.nome_preferito || "",
      foto: prefs.foto_profilo || "",
      usi: new Set(prefs.usi || []),
      stile: prefs.stile_risposte || "equilibrato",
      tono: prefs.tono || "",
      tema: caricaAspetto().tema,
      app: caricaAspetto().app,
    };
    let passo = 0;
    // Ogni account nuovo parte con la prova di Plus: lo si dice nel benvenuto.
    const provaInCorso = !!(account?.prova && new Date(account.prova.fino) > new Date() && account.piano !== "gratis");
    const giorniProva = account?.giorni_prova || 7;

    const corpo = h("div", { class: "conf-corpo" });
    const puntini = h("div", { class: "conf-puntini", "aria-hidden": "true" }, [0, 1, 2, 3].map(() => h("span")));
    const indietro = h("button", { type: "button", class: "conf-link", onclick: () => vai(passo - 1) }, "Indietro");
    const salta = h("button", { type: "button", class: "conf-link", onclick: () => vai(passo + 1) }, "Salta");
    const avanti = h("button", { type: "button", class: "conf-avanti", onclick: () => avanza() }, "Avanti");
    const piede = h("div", { class: "conf-piede" }, indietro, h("span", { class: "conf-spazio" }), salta, avanti);
    const scheda = h("div", { class: "conf-scheda", role: "dialog", "aria-modal": "true", "aria-labelledby": "conf-titolo" },
      h("div", { class: "conf-testa" }, h("img", { src: "/static/icons/jack-logo.webp", alt: "", width: 36, height: 36, class: "conf-logo" }), puntini),
      corpo, piede);
    const velo = h("div", { id: "conf", class: "conf" }, scheda);
    document.body.append(velo);

    const titolo = (t, sotto) => [h("h2", { id: "conf-titolo" }, t), sotto && h("p", { class: "conf-sotto" }, sotto)];

    // --- 1. nome e foto
    function passoNome() {
      const input = h("input", { class: "conf-input", type: "text", maxlength: 40, placeholder: "Il tuo nome", value: scelte.nome, autocomplete: "given-name" });
      input.addEventListener("input", () => (scelte.nome = input.value));
      input.addEventListener("keydown", (e) => { if (e.key === "Enter") avanza(); });
      const fileInput = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", hidden: true });
      const tondo = h("button", { type: "button", class: "conf-foto", "aria-label": "Aggiungi una foto" });
      const disegnaFoto = () => tondo.replaceChildren(scelte.foto
        ? h("img", { src: scelte.foto, alt: "" })
        : h("span", { class: "conf-foto-vuota" }, (scelte.nome.trim()[0] || "+").toUpperCase()));
      input.addEventListener("input", disegnaFoto);
      tondo.addEventListener("click", () => fileInput.click());
      fileInput.addEventListener("change", async () => {
        const f = fileInput.files[0];
        fileInput.value = "";
        if (!f) return;
        try { scelte.foto = await fotoPiccola(f); disegnaFoto(); } catch { /* immagine non leggibile: si resta senza */ }
      });
      disegnaFoto();
      setTimeout(() => input.focus(), 60);
      return [titolo("Come vuoi che ti chiami?", "Jack ti chiamerà così. Se vuoi, aggiungi anche una foto."),
        h("div", { class: "conf-nome" }, tondo, fileInput, input)];
    }

    // --- 2. a cosa serve
    function passoUsi() {
      return [titolo("Per cosa userai Jack?", "Scegli quanto vuoi: Jack ne terrà conto nei consigli e negli esempi."),
        h("div", { class: "conf-griglia" }, USI.map(([id, icona, nome, descr]) => h("button", {
          type: "button", class: "conf-carta" + (scelte.usi.has(id) ? " scelta" : ""), "aria-pressed": String(scelte.usi.has(id)),
          onclick: (e) => {
            if (scelte.usi.has(id)) scelte.usi.delete(id); else scelte.usi.add(id);
            e.currentTarget.classList.toggle("scelta", scelte.usi.has(id));
            e.currentTarget.setAttribute("aria-pressed", String(scelte.usi.has(id)));
          },
        }, h("span", { class: "conf-icona", html: icona }), h("strong", {}, nome), h("span", {}, descr))))];
    }

    // --- 3. risposte
    function passoRisposte() {
      const gruppo = (opzioni, chiave, classe) => {
        const bottoni = opzioni.map(([v, nome, descr]) => h("button", {
          type: "button", class: classe + (scelte[chiave] === v ? " scelta" : ""),
          onclick: () => { scelte[chiave] = v; bottoni.forEach((b, i) => b.classList.toggle("scelta", opzioni[i][0] === v)); },
        }, h("strong", {}, nome), descr && h("span", {}, descr)));
        return bottoni;
      };
      return [titolo("Come preferisci le risposte?", "Puoi cambiarlo quando vuoi in Impostazioni → Personalizzazione."),
        h("div", { class: "conf-etichetta" }, "Lunghezza"),
        h("div", { class: "conf-righe" }, gruppo(LUNGHEZZE, "stile", "conf-opzione")),
        h("div", { class: "conf-etichetta" }, "Tono"),
        h("div", { class: "conf-pillole" }, gruppo(TONI, "tono", "conf-pillola"))];
    }

    // --- 4. aspetto (si vede subito)
    function passoAspetto() {
      const cambia = (modifica) => {
        const a = { ...caricaAspetto(), ...modifica };
        applicaAspetto(a);
        salvaAspetto(a);
        segna();
      };
      const carte = TEMI.map(([id, nome, sfondo, fumetto, righe]) => h("button", {
        type: "button", class: "conf-tema", "data-id": id, onclick: () => { scelte.tema = id; cambia({ tema: id }); },
      }, h("span", { class: "conf-tema-anteprima", style: `background:${sfondo}` },
        h("span", { style: `background:${fumetto}` }), h("i", { style: `background:${righe}` }), h("i", { style: `background:${righe}` })),
      h("strong", {}, nome)));
      const tondi = COLORI_APP.map(([id, nome]) => h("button", {
        type: "button", class: "imp-tondo", title: nome, "aria-label": nome, "data-id": id,
        html: '<svg viewBox="0 0 24 24" class="icona"><path d="M5 12.5l4.5 4.5L19 7"/></svg>',
        onclick: () => { scelte.app = id; cambia({ app: id }); },
      }));
      function segna() {
        for (const c of carte) c.classList.toggle("scelta", c.dataset.id === scelte.tema);
        const scuro = document.documentElement.dataset.tema === "scuro";
        tondi.forEach((t, i) => {
          const c = COLORI_APP[i][scuro ? 3 : 2];
          t.style.setProperty("--c", c);
          t.style.setProperty("--su", luminanza(c) > 0.4 ? "#111" : "#fff");
          t.classList.toggle("scelto", t.dataset.id === scelte.app);
        });
      }
      segna();
      return [titolo("Scegli il tuo stile", "Lo vedi subito. Puoi cambiarlo quando vuoi in Impostazioni › Aspetto."),
        h("div", { class: "conf-temi" }, carte),
        h("div", { class: "conf-etichetta conf-colori" }, "Colore"),
        h("div", { class: "imp-tondi" }, tondi)];
    }

    // --- benvenuto
    function passoBenvenuto() {
      const nome = scelte.nome.trim();
      const primo = window.primoLavoroJack.leggi(); // quello che avevi scritto sul sito: e' il primo esempio
      const esempi = [];
      for (const u of [...scelte.usi, "quotidiano", "studio", "lavoro"]) for (const e of ESEMPI[u] || []) if (e !== primo && !esempi.includes(e)) esempi.push(e);
      const freccia = () => h("span", { class: "conf-freccia", "aria-hidden": "true" }, "→");
      return [h("img", { class: "conf-benvenuto", src: "/static/icons/jack-logo.webp", alt: "", width: 72, height: 72 }),
        // Due frasi, due pezzi di testo: unite in una sola il traduttore della pagina non le riconosceva
        // (e chi ha Jack in un'altra lingua leggeva il benvenuto in italiano).
        titolo(nome ? `Ciao ${nome}, Jack è pronto!` : "Jack è pronto!",
          [provaInCorso && (account.vendita_aperta ? `Ti abbiamo regalato Plus per ${giorniProva} giorni, Jack Code compreso: l'ultimo giorno scegli se restare su Plus o tornare a Gratis. `
            : `Ti abbiamo regalato Plus per ${giorniProva} giorni, Jack Code compreso: poi torni a Gratis, senza pagare niente. `),
            "Ecco qualche idea per cominciare. Oppure scrivigli quello che vuoi."]),
        h("div", { class: "conf-esempi" },
          primo && h("button", { type: "button", class: "conf-esempio conf-tuo", onclick: () => fine(primo) },
            h("span", {}, h("small", {}, "Avevi iniziato da qui"), h("span", { "data-no-traduci": true, dir: "auto" }, primo)), freccia()),
          esempi.slice(0, primo ? 2 : 3).map((e) => h("button", {
            type: "button", class: "conf-esempio", onclick: () => fine(e),
          }, h("span", {}, e), freccia())))];
    }

    const PASSI = [passoNome, passoUsi, passoRisposte, passoAspetto, passoBenvenuto];

    // Si va avanti subito e si salva intanto (prima ogni «Avanti» aspettava il server); alla fine si aspetta che sia
    // arrivato tutto, perche' il primo messaggio di Jack usa queste scelte.
    let salvataggi = Promise.resolve();
    const inFila = (campi) => { salvataggi = salvataggi.then(() => salva(campi)); };
    function avanza() {
      if (passo === 0) inFila({ nome_preferito: scelte.nome.trim().slice(0, 40), ...(scelte.foto ? { foto_profilo: scelte.foto } : {}) });
      if (passo === 1) inFila({ usi: [...scelte.usi] });
      if (passo === 2) inFila({ stile_risposte: scelte.stile, tono: scelte.tono });
      if (passo === PASSI.length - 1) return fine();
      vai(passo + 1);
    }

    function vai(n) {
      passo = Math.max(0, Math.min(PASSI.length - 1, n));
      corpo.replaceChildren(...PASSI[passo]().flat());
      corpo.classList.remove("entra");
      void corpo.offsetWidth; // riparte l'animazione
      corpo.classList.add("entra");
      const ultimo = passo === PASSI.length - 1;
      puntini.hidden = ultimo;
      [...puntini.children].forEach((p, i) => p.classList.toggle("attivo", i <= passo));
      indietro.style.visibility = passo && !ultimo ? "visible" : "hidden";
      salta.hidden = ultimo;
      avanti.textContent = ultimo ? "Inizia" : "Avanti";
      scheda.classList.toggle("conf-ultimo", ultimo);
    }

    let finito = false;
    async function fine(esempio) {
      if (finito) return;
      finito = true;
      avanti.disabled = true;
      let idChat = null;
      try {
        await salvataggi;
        const r = await fetch("/api/configurazione/fatta", { method: "POST" });
        if (r.ok) idChat = (await r.json()).conversazione;
      } catch { /* si entra comunque */ }
      velo.classList.add("esce");
      setTimeout(() => velo.remove(), 260);
      await window.configurazioneFinita?.(idChat, esempio);
      // Scelto un esempio, la frase del sito ha gia' fatto il suo giro. Senza, l'ha messa nella casella chat-avvio.js.
      if (esempio) window.primoLavoroJack.togli();
    }

    vai(0);
  };
})();
