// Jack Team: le schede dei moduli (app/team_schede.py). Un solo disegno per tutti i moduli: elenco con ricerca,
// scheda di una riga con i campi generati dal catalogo, foto dalla fotocamera, firma col dito, procedure da
// spuntare, «Fatto» per le scadenze che tornano, import da Excel/CSV ed export. Senza rete (rapportini, cantieri...)
// quello che salvi resta in coda sul telefono e parte appena torna il segnale.
(() => {
  "use strict";
  const T = window.JackTeam;
  const { h, api, avviso } = T;
  const CODA = "jack_team_coda";
  const stato = { modulo: null, schede: [], scheda: null, righe: [], totale: 0, etichette: {}, cerca: "" };

  const leggiCoda = () => { try { return JSON.parse(localStorage.getItem(CODA)) || []; } catch { return []; } };
  // Ognuno manda solo le schede scritte da lui, e nel Team dove le ha scritte: sul telefono dell'officina entrano in tanti.
  const mia = (x) => (!x.chi || x.chi === T.team?.io?.id) && (!x.team || x.team === T.team?.id);
  const scriviCoda = (c) => { try { localStorage.setItem(CODA, JSON.stringify(c)); } catch { avviso("Il telefono è pieno: non riesco a tenere la scheda da parte.", true); } };

  // ------------------------------------------------------------------ modulo: schede in alto, elenco sotto
  T.disegnaModulo = async (m) => {
    if (m.speciale === "code") {
      return T.metti(m.nome, h("p", { class: "tm-muto", testo: m.descrizione }),
        h("div", { class: "tm-azioni tm-azioni-sinistra" }, h("a", { class: "tm-bottone", href: "/code", testo: "Apri Jack Code" })), T.esempi(m));
    }
    if (m.speciale === "fatture" && T.disegnaFatture) return T.disegnaFatture(m);
    T.metti(m.nome, h("div", { class: "tm-caricamento" }));
    try {
      const { schede } = await api("/api/team/schede/" + m.id);
      stato.modulo = m;
      stato.schede = schede;
      if (!schede.length) return T.metti(m.nome, h("p", { class: "tm-muto", testo: m.descrizione }), T.esempi(m));
      const voluta = (location.hash.split("/")[2] || "");
      stato.scheda = schede.find((s) => s.id === voluta) || schede[0];
      stato.cerca = "";
      await caricaRighe();
      disegnaElenco();
    } catch (e) {
      T.metti(m.nome, h("p", { class: "tm-muto", testo: e.message }));
    }
  };

  async function caricaRighe() {
    const q = new URLSearchParams({ cerca: stato.cerca, limite: "200" });
    let r;
    try { r = await api(`/api/team/righe/${stato.modulo.id}/${stato.scheda.id}?${q}`); }
    catch (e) { avviso(e.message, true); r = { righe: [], totale: 0, etichette: {} }; }  // la pagina resta in piedi
    stato.righe = r.righe;
    stato.totale = r.totale;
    stato.etichette = r.etichette || {};
  }

  function valoreLeggibile(campo, v) {
    if (v === null || v === undefined || v === "" || (Array.isArray(v) && !v.length)) return "";
    switch (campo.tipo) {
      case "euro": return T.formatoEuro(v);
      case "data": return T.formatoData(v);
      case "data_ora": return T.formatoData(v, true);
      case "spunta": return v ? "Sì" : "";
      case "rif": case "persona": return stato.etichette[v] || "";
      case "foto": return `${v.length} foto`;
      case "firma": return "Firmato";
      default: return String(v);
    }
  }
  // Le colonne dell'elenco: il titolo e poi i primi campi corti che hanno qualcosa da dire.
  function colonne(scheda) {
    const corte = scheda.campi.filter((c) => c.id !== scheda.titolo && !["testo_lungo", "foto", "firma"].includes(c.tipo));
    const piene = corte.filter((c) => stato.righe.some((r) => valoreLeggibile(c, r.valori[c.id])));
    return [scheda.campi.find((c) => c.id === scheda.titolo), ...(piene.length ? piene : corte).slice(0, 4)];
  }

  function disegnaElenco() {
    const { modulo: m, scheda } = stato;
    const parti = [];
    if (stato.schede.length > 1) {
      parti.push(h("div", { class: "tm-schede", role: "tablist" }, stato.schede.map((s) => h("button", {
        type: "button", role: "tab", class: "tm-scheda" + (s === scheda ? " attiva" : ""), "aria-selected": String(s === scheda), testo: s.nome,
        onclick: async () => { stato.scheda = s; stato.cerca = ""; history.replaceState(null, "", `#modulo/${m.id}/${s.id}`); await caricaRighe(); disegnaElenco(); },
      }))));
    }
    const cerca = h("input", { class: "tm-campo", type: "search", placeholder: "Cerca", "aria-label": "Cerca", value: stato.cerca });
    let timer = 0;
    cerca.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(async () => { stato.cerca = cerca.value; await caricaRighe(); disegnaRighe(lista); conta.textContent = contaTesto(); }, 220);
    });
    const azioni = h("div", { class: "tm-barra" }, cerca,
      h("button", { type: "button", class: "tm-bottone", testo: "Aggiungi", onclick: () => apriRiga(null) }));
    if (m.livello === "gestisce") {
      azioni.append(h("details", { class: "tm-altro" }, h("summary", { class: "tm-bottone-leggero", testo: "Altro", "aria-label": "Altre azioni" }),
        h("div", { class: "tm-altro-menu" },
          h("button", { type: "button", testo: "Importa da Excel o CSV", onclick: (e) => { e.target.closest("details").open = false; importa(); } }),
          h("a", { href: `/api/team/esporta/${m.id}/${scheda.id}`, testo: "Scarica in Excel" }),
          h("a", { href: `/team/pdf/${m.id}/${scheda.id}`, testo: "Scarica in PDF",
            onclick: (e) => { e.currentTarget.href = `/team/pdf/${m.id}/${scheda.id}${stato.cerca ? "?cerca=" + encodeURIComponent(stato.cerca) : ""}`; } }))));
    }
    const contaTesto = () => (stato.totale === 1 ? "1 riga" : `${stato.totale} righe`);
    const conta = h("div", { class: "tm-muto tm-piccolo tm-conta", testo: contaTesto() });
    const lista = h("div", { class: "tm-righe" });
    disegnaRighe(lista);
    const inCoda = leggiCoda().filter((x) => mia(x) && x.modulo === m.id && x.scheda === scheda.id);
    if (inCoda.length) parti.push(h("div", { class: "tm-fascia", testo: `${inCoda.length} da mandare appena torna la rete.` }));
    const controllo = h("div");
    if (m.livello === "gestisce" && m.id === "conti") controllaConti(controllo, m, lista, conta);
    T.metti(m.nome, ...parti, controllo, azioni, conta, lista, T.esempi(m));
    if (matchMedia("(hover: hover)").matches) cerca.focus({ preventScroll: true });
  }

  // I Conti: che cosa falsa i numeri (app/team_conti.py) e chi vede questi dati. Un tocco mostra le righe da sistemare.
  const COSE_DEI_CONTI = {
    vuoto: () => ["Da dove si comincia", "Importa l'estratto conto da Altro, poi scrivi le spese fisse e il costo delle persone."],
    senza_verso: (c) => [`Movimenti senza entrata o uscita: ${c.n}`, "Non entrano nei conti finché non lo scrivi."],
    senza_importo: (c) => [`Movimenti senza importo: ${c.n}`, "Non entrano nei conti finché non lo scrivi."],
    senza_data: (c) => [`Movimenti senza data: ${c.n}`, "Non entrano nei conti finché non lo scrivi."],
    doppioni: (c) => [`Movimenti che sembrano doppi: ${c.n}`, `Se sono doppi, i conti sbagliano di ${T.formatoEuro(c.euro)}.`],
    strani: (c) => [`Importi molto più alti del solito: ${c.n}`, "Può essere una virgola persa: controllali."],
    futuri: (c) => [`Movimenti con una data futura: ${c.n}`, "Controlla l'anno."],
    mesi_vuoti: (c) => [`Mesi senza niente: ${c.mesi.map(mese).join(", ")}`, "Se in quei mesi avete lavorato, mancano dei movimenti."],
    senza_uscite: (c) => [`Mesi senza nessuna spesa: ${c.mesi.map(mese).join(", ")}`, "Finché mancano le spese, quei mesi restano fuori dalla media."],
    incassi_fuori: (c) => [`Incassi che mancano nei Conti: ${T.formatoEuro(c.euro)}`, "Le fatture risultano pagate, ma l'entrata non è scritta qui."],
    senza_tasse: () => ["Mancano tasse e contributi", "Senza, sembra che resti più di quello che resta davvero."],
    senza_stipendi: () => ["Mancano gli stipendi", "Scrivi quanto costa ogni persona in «Costo delle persone»."],
    costo_persone: (c) => [`Persone di cui manca il costo vero: ${c.n}`, "Lo stipendio non basta: chiedi al consulente del lavoro quanto costano in tutto."],
    bilancio: (c) => [`Il bilancio ${c.anno} non torna`, `Ricavi meno costi non fa l'utile scritto: ballano ${T.formatoEuro(Math.abs(c.euro))}.`],
  };
  const mese = (g) => new Date(g + "T12:00").toLocaleDateString(document.documentElement.lang || "it", { month: "long", year: "numeric" });
  async function controllaConti(dove, m, lista, conta) {
    let r;
    try { r = await api("/api/team/conti"); } catch { return; }   // la pagina si usa lo stesso
    const cose = r.cose.filter((c) => COSE_DEI_CONTI[c.tipo]);
    const parti = [];
    if (cose.length) {
      parti.push(h("h2", { testo: "Per avere conti giusti" }), h("div", { class: "tm-scadenze" }, cose.map((c) => {
        const [titolo, perche] = COSE_DEI_CONTI[c.tipo](c);
        const testo = [h("strong", { testo: titolo }), h("span", { class: "tm-muto", testo: perche })];
        if (!c.righe.length) return h("div", { class: "tm-scadenza tm-conto" }, testo);
        return h("button", { type: "button", class: "tm-scadenza tm-conto", onclick: () => {
          const s = stato.schede.find((x) => x.id === (c.tipo === "bilancio" ? "bilanci" : "movimenti"));
          if (s !== stato.scheda) { stato.scheda = s; disegnaElenco(); lista = document.querySelector(".tm-righe"); conta = document.querySelector(".tm-conta"); }
          stato.righe = c.righe; stato.totale = c.n; disegnaRighe(lista); conta.textContent = titolo; conta.scrollIntoView({ block: "start", behavior: "smooth" });
        } }, testo);
      })));
    } else {
      parti.push(h("h2", { testo: "I conti tornano" }), h("p", { class: "tm-muto", testo: "Nessun buco e nessun doppione nei movimenti." }));
    }
    parti.push(h("p", { class: "tm-muto tm-piccolo tm-chi-vede" }, h("span", { testo: "Questi dati li vedono solo:" }), " ", h("strong", { testo: r.vedono.join(", ") }), ". ",
      h("span", { testo: "Le AI che li leggono non li conservano e non li usano per addestrarsi." })));
    dove.append(h("section", { class: "tm-sezione" }, parti));
  }

  function disegnaRighe(lista) {
    const cols = colonne(stato.scheda);
    if (stato.modulo.id === "incassi") cols.splice(1, 0, { id: "_totale", nome: "Totale", tipo: "euro" });   // la chiusura di cassa: il totale del giorno accanto alla data
    const valore = (r, c) => c.id === "_totale" ? ["contanti", "carte", "altro"].reduce((s, k) => s + (r.valori[k] || 0), 0) : r.valori[c.id];
    lista.replaceChildren();
    if (!stato.righe.length) {
      lista.append(h("p", { class: "tm-vuoto", testo: stato.cerca ? "Niente trovato." : `Ancora niente in «${stato.scheda.nome}». Tocca Aggiungi, o importa un Excel.` }));
      return;
    }
    const tabella = h("table", { class: "tm-tabella" },
      h("thead", {}, h("tr", {}, cols.map((c) => h("th", { testo: c.nome })))),
      h("tbody", {}, stato.righe.map((r) => h("tr", { tabindex: "0", onclick: () => apriRiga(r),
        onkeydown: (e) => { if (e.key === "Enter") apriRiga(r); } },
        cols.map((c, i) => h("td", { "data-nome": c.nome, class: i ? (["euro", "numero", "data", "data_ora"].includes(c.tipo) ? "tm-td-dato" : "") : "tm-td-titolo", testo: valoreLeggibile(c, valore(r, c)) || (i ? "" : "(senza nome)") }))))));
    lista.append(tabella);
    if (stato.totale > stato.righe.length) lista.append(h("p", { class: "tm-muto tm-piccolo", testo: `Le prime ${stato.righe.length}: cerca per trovare le altre.` }));
  }

  // ------------------------------------------------------------------ una riga: i campi generati dal catalogo
  async function apriRiga(riga) {
    const { modulo: m, scheda } = stato;
    const nuova = !riga;
    const campi = {};
    const parti = [h("button", { type: "button", class: "tm-indietro", onclick: disegnaElenco }, h("span", { testo: "‹ " + scheda.nome }))];
    const griglia = h("div", { class: "tm-griglia-campi" });
    for (const c of scheda.campi) {
      const ctrl = await controllo(c, riga?.valori[c.id]);
      campi[c.id] = ctrl;
      griglia.append(h("label", { class: "tm-etichetta-campo" + (["testo_lungo", "foto", "firma"].includes(c.tipo) ? " tm-largo" : "") },
        h("span", { testo: c.nome + (c.obbligatorio ? " *" : "") }), ctrl.el));
    }
    parti.push(griglia);
    const salva = h("button", { type: "button", class: "tm-bottone", testo: nuova ? "Aggiungi" : "Salva", onclick: async () => {
      salva.disabled = true;
      try {
        const valori = {};
        for (const [k, ctrl] of Object.entries(campi)) valori[k] = await ctrl.valore();
        await manda(nuova ? { azione: "aggiungi", valori } : { azione: "modifica", id: riga.id, valori }, scheda.offline);
      } catch (e) { avviso(e.message, true); } finally { salva.disabled = false; }
    } });
    const bottoni = [salva];
    if (!nuova && m.livello === "gestisce") {
      bottoni.unshift(h("button", { type: "button", class: "tm-bottone-leggero tm-pericolo", testo: "Elimina", onclick: async () => {
        if (!await chiediConferma({ frase: "Eliminare questa riga? Non si può annullare.", ok: "Elimina", pericolo: true })) return;
        try { await api(`/api/team/righe/${m.id}/${scheda.id}`, { azione: "elimina", id: riga.id }); avviso("Eliminata"); await caricaRighe(); disegnaElenco(); }
        catch (e) { avviso(e.message, true); }
      } }));
    }
    if (!nuova) bottoni.unshift(h("a", { class: "tm-bottone-leggero", href: `/team/pdf/${m.id}/${scheda.id}/${riga.id}`, testo: "PDF", title: "Scarica in PDF" }));
    if (!nuova && scheda.ripeti.length) {
      bottoni.unshift(h("button", { type: "button", class: "tm-bottone-leggero", testo: "Fatto oggi", onclick: async () => {
        try {
          const r = await api(`/api/team/righe/${m.id}/${scheda.id}`, { azione: "fatto", id: riga.id });
          avviso(`Fatto. La prossima: ${T.formatoData(r.riga.valori[scheda.ripeti[0].campo])}`);
          await caricaRighe(); disegnaElenco();
        } catch (e) { avviso(e.message, true); }
      } }));
    }
    parti.push(h("div", { class: "tm-azioni" }, bottoni));
    if (!nuova) for (const p of scheda.procedure) parti.push(procedura(p, riga));
    if (!nuova && m.livello === "gestisce") {
      const storia = h("details", { class: "tm-sezione tm-registro" }, h("summary", { testo: "Chi ha cambiato cosa" }));
      storia.addEventListener("toggle", async () => {
        if (!storia.open || storia.dataset.caricato) return;
        storia.dataset.caricato = "1";
        let registro;
        try { ({ registro } = await api(`/api/team/righe/${m.id}/${scheda.id}`, { azione: "registro", id: riga.id })); }
        catch (e) { storia.dataset.caricato = ""; avviso(e.message, true); return; }
        storia.append(h("ul", {}, registro.map((r) => h("li", {}, h("span", { class: "tm-muto", testo: T.formatoData(r.quando, true) + " · " }), h("span", { testo: `${r.nome} ${r.cosa}` })))));
      });
      parti.push(storia);
    }
    const titoloRiga = nuova ? `Nuova: ${scheda.nome.toLowerCase()}` : (valoreLeggibile(scheda.campi.find((c) => c.id === scheda.titolo), riga.valori[scheda.titolo]) || scheda.nome);
    T.metti(titoloRiga, ...parti);
    griglia.querySelector("input, textarea, select")?.focus({ preventScroll: true });
  }

  function procedura(p, riga) {
    const fatti = riga.procedure?.[p.nome] || [];
    return h("section", { class: "tm-sezione" }, h("h2", { testo: p.nome }),
      h("div", { class: "tm-procedura" }, p.passi.map((passo, i) => {
        const c = h("input", { type: "checkbox" });
        c.checked = !!fatti[i];
        c.addEventListener("change", async () => {
          try { await api(`/api/team/righe/${stato.modulo.id}/${stato.scheda.id}`, { azione: "procedura", id: riga.id, procedura: p.nome, passo: i, fatto: c.checked }); }
          catch (e) { c.checked = !c.checked; avviso(e.message, true); }
        });
        return h("label", { class: "tm-spunta" }, c, h("span", { testo: passo }));
      })));
  }

  // Le foto e la firma fatte senza rete sono rimaste nel telefono come «data:»: si caricano prima della scheda,
  // perche' dentro la scheda il server accetta solo gli id dei file (il resto lo scarta in silenzio).
  // Solo i veri «data:...;base64,» (quelli che fa il telefono): un testo scritto a mano come «data: 21/12» resta testo.
  const RIMASTA = /^data:[^,\s]*;base64,/;
  async function caricaRimaste(valori) {
    for (const [k, v] of Object.entries(valori || {})) {
      if (Array.isArray(v)) valori[k] = await Promise.all(v.map((f) => (RIMASTA.test(String(f)) ? caricaDataUrl(f, "foto") : f)));
      else if (RIMASTA.test(String(v))) valori[k] = await caricaDataUrl(v, "firma");
    }
  }

  // Il server l'ha letta e non la vuole: rimandarla uguale non serve. Tutto il resto passa (niente rete, che ogni browser dice a modo suo;
  // il server che riparte; l'accesso da rifare), e la scheda si tiene: con le sue foto esiste solo qui.
  const rifiutata = (e) => [400, 403, 404, 413].includes(e.stato);

  // Salva; senza rete (e nei moduli da usare fuori) la mette in coda e la manda dopo.
  async function manda(corpo, offline) {
    const { modulo: m, scheda } = stato;
    try {
      await caricaRimaste(corpo.valori); // se la rete e' tornata prima di «Salva»
      await api(`/api/team/righe/${m.id}/${scheda.id}`, corpo);
      avviso(corpo.azione === "aggiungi" ? "Aggiunta" : "Salvato");
    } catch (e) {
      if (!offline || rifiutata(e)) throw e;
      scriviCoda([...leggiCoda(), { modulo: m.id, scheda: scheda.id, corpo, quando: Date.now(), chi: T.team?.io?.id, team: T.team?.id }]);
      avviso("Niente rete: la mando appena torna il segnale.");
    }
    await caricaRighe().catch(() => {});
    disegnaElenco();
  }
  let mando = false, attese = 0, riprova = 0;
  async function svuotaCoda() {
    if (mando || !leggiCoda().length || navigator.onLine === false) return;
    if (!T.team) { // non si sa ancora chi c'e': si aspetta
      if (++attese < 30) setTimeout(svuotaCoda, 2000);
      return;
    }
    mando = true;
    clearTimeout(riprova);
    let partite = 0;
    const DUE_MESI = 60 * 86400e3; // quelle di chi non e' piu' tornato non restano sul telefono per sempre
    scriviCoda(leggiCoda().filter((x) => mia(x) || Date.now() - x.quando < DUE_MESI));
    for (const x of leggiCoda().filter(mia)) {
      const altre = () => leggiCoda().filter((y) => y.quando !== x.quando); // riletta: intanto puoi averne salvata un'altra
      try {
        // Le foto fatte senza rete sono rimaste nel telefono: si caricano adesso.
        await caricaRimaste(x.corpo.valori);
        await api(`/api/team/righe/${x.modulo}/${x.scheda}`, x.corpo);
        scriviCoda(altre());
        partite++;
      } catch (e) {
        if (!rifiutata(e)) {
          scriviCoda([...altre(), x]); // le foto gia' caricate non si rifanno
          if (!e.stato) continue;
          riprova = setTimeout(svuotaCoda, 60000); // il server c'e' ma adesso non puo': anche le altre dopo
          break;
        }
        scriviCoda(altre());
        avviso(`Una scheda non è partita: ${e.message}`, true);
      }
    }
    mando = false;
    if (partite) avviso(`Mandate ${partite} schede salvate senza rete.`);
  }
  window.addEventListener("online", svuotaCoda);
  setTimeout(svuotaCoda, 1500);

  // ------------------------------------------------------------------ i controlli, uno per tipo di campo
  async function controllo(c, v) {
    const semplice = (el, leggi = () => el.value) => ({ el, valore: async () => leggi() });
    switch (c.tipo) {
      case "testo_lungo": { const el = h("textarea", { class: "tm-campo", rows: "3", maxlength: "5000" }); el.value = v || ""; return semplice(el); }
      case "numero": case "euro": {
        const el = h("input", { class: "tm-campo", type: "number", step: c.tipo === "euro" ? "0.01" : "any", inputmode: "decimal" });
        el.value = v ?? ""; return semplice(el);
      }
      case "data": { const el = h("input", { class: "tm-campo", type: "date" }); el.value = v || ""; return semplice(el); }
      case "data_ora": { const el = h("input", { class: "tm-campo", type: "datetime-local" }); el.value = v || ""; return semplice(el); }
      case "telefono": { const el = h("input", { class: "tm-campo", type: "tel", autocomplete: "off" }); el.value = v || ""; return semplice(el); }
      case "email": { const el = h("input", { class: "tm-campo", type: "email", autocomplete: "off" }); el.value = v || ""; return semplice(el); }
      case "spunta": { const el = h("input", { type: "checkbox", class: "tm-casella" }); el.checked = !!v; return semplice(el, () => el.checked); }
      case "scelta": {
        const el = h("select", { class: "tm-campo" }, h("option", { value: "", testo: "—" }), c.opzioni.map((o) => h("option", { value: o, testo: o })));
        el.value = v || ""; return semplice(el);
      }
      case "persona": {
        const el = h("select", { class: "tm-campo" }, h("option", { value: "", testo: "—" }), T.team.membri.map((p) => h("option", { value: p.id, testo: p.nome })));
        el.value = v || ""; return semplice(el);
      }
      case "rif": {
        const el = h("select", { class: "tm-campo" }, h("option", { value: "", testo: "—" }));
        try {
          const { scelte } = await api("/api/team/scelte?rif=" + encodeURIComponent(c.a));
          for (const s of scelte) el.append(h("option", { value: s.id, testo: s.nome }));
        } catch { el.disabled = true; }
        el.value = v || ""; return semplice(el);
      }
      case "foto": return controlloFoto(v || []);
      case "firma": return controlloFirma(v || "");
      default: { const el = h("input", { class: "tm-campo", type: "text", maxlength: "300" }); el.value = v || ""; return semplice(el); }
    }
  }

  async function caricaFile(blob, tipo) {
    return (await api(`/api/team/file?tipo=${tipo}`, blob, { headers: { "Content-Type": blob.type || "application/octet-stream" } })).id;
  }
  async function caricaDataUrl(url, tipo) { return caricaFile(await (await fetch(url)).blob(), tipo); }
  const comeDataUrl = (blob) => new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(blob); });
  // Le foto si rimpiccioliscono nel telefono prima di partire: meno attesa, meno dati.
  async function rimpicciolisci(file) {
    try {
      const img = await createImageBitmap(file);
      const scala = Math.min(1, 1600 / Math.max(img.width, img.height));
      const tela = Object.assign(document.createElement("canvas"), { width: Math.round(img.width * scala), height: Math.round(img.height * scala) });
      tela.getContext("2d").drawImage(img, 0, 0, tela.width, tela.height);
      return await new Promise((ok) => tela.toBlob((b) => ok(b || file), "image/jpeg", 0.85));
    } catch { return file; }
  }

  function controlloFoto(iniziali) {
    const foto = [...iniziali];
    const file = h("input", { type: "file", accept: "image/*", multiple: true, hidden: true });
    const scatta = h("input", { type: "file", accept: "image/*", capture: "environment", hidden: true });
    const galleria = h("div", { class: "tm-foto" });
    const disegna = () => {
      galleria.replaceChildren(...foto.map((f, i) => h("div", { class: "tm-foto-voce" },
        h("img", { src: String(f).startsWith("data:") ? f : "/api/team/file/" + encodeURIComponent(f), alt: "", loading: "lazy" }),
        h("button", { type: "button", class: "tm-x", "aria-label": "Togli la foto", testo: "×", onclick: () => { foto.splice(i, 1); disegna(); } }))));
      if (foto.length < 8) {
        galleria.append(h("button", { type: "button", class: "tm-foto-aggiungi", testo: "Scatta", onclick: () => scatta.click() }),
          h("button", { type: "button", class: "tm-foto-aggiungi", testo: "Scegli", onclick: () => file.click() }));
      }
    };
    const aggiungi = async (lista) => {
      for (const f of [...lista].slice(0, 8 - foto.length)) {
        const piccola = await rimpicciolisci(f);
        try { foto.push(await caricaFile(piccola, "foto")); }
        catch (e) {
          if (e instanceof TypeError) foto.push(await comeDataUrl(piccola));  // senza rete: resta nel telefono e parte dopo
          else avviso(e.message, true);  // il server l'ha rifiutata: lo si dice, niente foto persa in silenzio
        }
        disegna();
      }
    };
    file.addEventListener("change", () => aggiungi(file.files));
    scatta.addEventListener("change", () => aggiungi(scatta.files));
    disegna();
    return { el: h("div", {}, galleria, file, scatta), valore: async () => foto };
  }

  function controlloFirma(iniziale) {
    let id = iniziale;
    let tracciata = false;
    const tela = h("canvas", { class: "tm-firma", width: "600", height: "220", "aria-label": "Firma col dito" });
    const ctx = tela.getContext("2d");
    const vista = h("img", { class: "tm-firma-vista", alt: "Firma", hidden: !id });
    if (id) vista.src = "/api/team/file/" + encodeURIComponent(id);
    tela.hidden = !!id;
    const pulisci = () => { ctx.clearRect(0, 0, tela.width, tela.height); tracciata = false; };
    let giu = false;
    const punto = (e) => { const r = tela.getBoundingClientRect(); return [(e.clientX - r.left) * tela.width / r.width, (e.clientY - r.top) * tela.height / r.height]; };
    tela.addEventListener("pointerdown", (e) => { giu = true; tela.setPointerCapture(e.pointerId); ctx.beginPath(); ctx.moveTo(...punto(e)); });
    tela.addEventListener("pointermove", (e) => {
      if (!giu) return;
      ctx.lineWidth = 2.6; ctx.lineCap = "round"; ctx.strokeStyle = "#111";
      ctx.lineTo(...punto(e)); ctx.stroke(); tracciata = true;
    });
    tela.addEventListener("pointerup", () => { giu = false; });
    const rifai = h("button", { type: "button", class: "tm-bottone-leggero", testo: "Rifai la firma", onclick: () => {
      id = ""; vista.hidden = true; tela.hidden = false; pulisci();
    } });
    return { el: h("div", { class: "tm-firma-box" }, vista, tela, rifai), valore: async () => {
      if (!tracciata) return id;
      const blob = await new Promise((ok) => tela.toBlob(ok, "image/png"));
      try { id = await caricaFile(blob, "firma"); } catch { id = await comeDataUrl(blob); }
      tracciata = false;
      return id;
    } };
  }

  // ------------------------------------------------------------------ import da Excel o CSV: si guarda, si conferma
  function importa() {
    const { modulo: m, scheda } = stato;
    const scelta = h("input", { type: "file", accept: ".xlsx,.csv,.txt", hidden: true });
    scelta.addEventListener("change", async () => {
      const f = scelta.files[0];
      if (!f) return;
      try {
        const percorso = `/api/team/importa/${m.id}/${scheda.id}?nome=${encodeURIComponent(f.name)}`;
        const a = await api(percorso, f, { headers: { "Content-Type": "application/octet-stream" } });
        const scelte = a.colonne.map((col, i) => {
          const sel = h("select", { class: "tm-campo tm-campo-stretto", "aria-label": col },
            h("option", { value: "", testo: "Non importare" }), a.campi.map((c) => h("option", { value: c.id, testo: c.nome })));
          sel.value = a.abbinamento[String(i)] || "";
          const esempio = a.esempi.map((r) => r[i]).filter(Boolean).slice(0, 2).join(", ");
          return { i, sel, riga: h("label", { class: "tm-riga-permesso" }, h("span", {}, h("strong", { testo: col || `Colonna ${i + 1}` }), h("br"), h("span", { class: "tm-muto tm-piccolo", testo: esempio })), sel) };
        });
        const vai = h("button", { type: "button", class: "tm-bottone", testo: `Importa ${a.righe} righe`, onclick: async () => {
          vai.disabled = true;
          const abbinamento = Object.fromEntries(scelte.filter((s) => s.sel.value).map((s) => [String(s.i), s.sel.value]));
          try {
            const r = await api(percorso + "&abbinamento=" + encodeURIComponent(JSON.stringify(abbinamento)), f, { headers: { "Content-Type": "application/octet-stream" } });
            avviso(`Aggiunte ${r.aggiunte} righe` + (r.gia ? `, ${r.gia} c'erano già` : "") + (r.saltate ? `, ${r.saltate} saltate (${r.motivi.join("; ")})` : ""), !!r.saltate);
            await caricaRighe(); disegnaElenco();
          } catch (e) { vai.disabled = false; avviso(e.message, true); }
        } });
        T.metti(`Importa in «${scheda.nome}»`,
          h("button", { type: "button", class: "tm-indietro", onclick: disegnaElenco }, h("span", { testo: "‹ " + scheda.nome })),
          h("p", { class: "tm-muto", testo: "Per ogni colonna del file scegli dove va. Le abbiamo già abbinate dove il nome era chiaro." }),
          h("section", { class: "tm-sezione" }, scelte.map((s) => s.riga)), h("div", { class: "tm-azioni" }, vai));
      } catch (e) { avviso(e.message, true); }
    });
    document.body.append(scelta);
    scelta.click();
    setTimeout(() => scelta.remove(), 60000);
  }

  // ------------------------------------------------------------------ «Oggi»: le scadenze vicine sopra i moduli
  T.scadenzeOggi = async (dove) => {
    try {
      const { scadenze, proposte, resoconto } = await api("/api/team/oggi");
      T.proposteOggi?.(dove, proposte);
      if (resoconto) T.resocontoOggi?.(dove, resoconto);
      if (!scadenze.length) return;
      const quando = (s) => (s.mancano < 0 ? `scaduta da ${-s.mancano} ${-s.mancano === 1 ? "giorno" : "giorni"}`
        : s.mancano === 0 ? "oggi" : s.mancano === 1 ? "domani" : `tra ${s.mancano} giorni`);
      dove.prepend(h("section", { class: "tm-sezione" }, h("h2", { testo: "Da fare" }),
        h("div", { class: "tm-scadenze" }, scadenze.slice(0, 12).map((s) => h("a", { class: "tm-scadenza" + (s.mancano < 0 ? " passata" : ""), href: `#modulo/${s.modulo}/${s.scheda}` },
          h("span", { class: "tm-scadenza-quando", testo: quando(s) }),
          h("span", {}, h("strong", { testo: s.testo }), h("span", { class: "tm-muto", testo: ` · ${s.titolo}` })))))));
    } catch { /* «Oggi» si vede lo stesso */ }
  };
})();
