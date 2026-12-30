// Jack Team: preventivi e fatture (app/team_fatture.py). Elenco con «da incassare», un documento con le righe e i
// conti che si aggiornano mentre scrivi, PDF, link per il cliente (legge e accetta senza account), fattura dal
// preventivo con un tocco, emissione col controllo di cosa manca, incassi, nota di credito, file per la fattura
// elettronica, import delle fatture vecchie. In «Oggi» i solleciti pronti: li mandi tu dalla tua posta.
(() => {
  "use strict";
  const T = window.JackTeam;
  const { h, api, avviso } = T;
  const NOMI = { preventivo: "Preventivo", fattura: "Fattura", nota: "Nota di credito" };
  const ALIQUOTE = [22, 10, 5, 4, 0];
  const NATURE = { "N2.2": "Non soggetta", "N4": "Esente", "N3.1": "Esportazione", "N3.2": "Cessione UE", "N3.3": "San Marino",
    "N6.3": "Reverse charge subappalto edile", "N6.7": "Reverse charge edilizia", "N1": "Esclusa art. 15", "N5": "Regime del margine" };
  const stato = { m: null, tipo: "preventivo", cerca: "", clienti: null };
  const euro = (n) => T.formatoEuro(n);
  const corta = (iso) => (iso ? new Date(iso + "T12:00:00").toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "short", year: "numeric" }) : "");
  const numero = (v) => {  // all'italiana: «1.450,50», «1.450» (migliaia), «40,5», «40.5»
    let t = String(v ?? "").trim().replace(/\s|€/g, "");
    if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
    else if (/^[1-9]\d{0,2}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, "");  // «0.500» resta mezzo
    const n = parseFloat(t);
    return Number.isFinite(n) ? n : 0;
  };
  // <conti della pagina>
  // Gli stessi conti del server (app/team_fatture.py, totali): IVA per aliquota, bollo solo sulle operazioni senza IVA
  // che lo richiedono e nel totale solo se e' a carico del cliente, cassa e ritenuta senza le spese anticipate (N1).
  // `d.conti` 1: un documento uscito col conto di prima, che resta com'era.
  const quanti = (r) => (r.quantita === "" || r.quantita == null ? 1 : numero(r.quantita));  // vuota = 1, zero resta zero
  function contiPagina(d, regime, righe, cassa, rt) {
    const cent = (x) => Math.round((x + 1e-9) * 100) / 100;
    const forfettario = regime === "forfettario", vecchi = d.conti === 1;
    const aliquota = (r) => (forfettario ? 0 : Number(r.iva ?? 22));
    const natura = (r) => (aliquota(r) ? "" : forfettario && (r.natura !== "N1" || vecchi) ? "N2.2" : r.natura || "N2.2");
    const senzaBollo = ["N6.1", "N6.3", "N6.7", "N3.1", "N3.2", "N3.3"];
    let imponibile = 0, senza = 0, compensi = 0;
    const perAliquota = {};
    const conta = (importo, aliq, nat) => {
      imponibile = cent(imponibile + importo);
      perAliquota[aliq] = cent((perAliquota[aliq] || 0) + importo);
      if (!aliq && !senzaBollo.includes(nat)) senza = cent(senza + importo);
    };
    const prestazione = (r) => vecchi || natura(r) !== "N1";
    for (const r of righe) {
      const importo = cent(quanti(r) * numero(r.prezzo) * (1 - numero(r.sconto) / 100));
      conta(importo, aliquota(r), natura(r));
      if (prestazione(r)) compensi = cent(compensi + importo);
    }
    const spese = cent(imponibile - compensi);
    const contributo = cassa?.aliquota ? cent(compensi * cassa.aliquota / 100) : 0;
    if (contributo) {  // con l'IVA piu' alta delle prestazioni (in forfettario senza IVA)
      const valide = righe.filter((r) => String(r.descrizione || "").trim() && prestazione(r));
      const aliq = forfettario ? 0 : valide.length ? Math.max(...valide.map(aliquota)) : 22;
      conta(contributo, aliq, aliq ? "" : forfettario ? "N2.2" : natura(valide.find((r) => !aliquota(r)) || {}));
    }
    const iva = cent(Object.entries(perAliquota).reduce((s, [a, imp]) => s + cent(imp * Number(a) / 100), 0));
    const ritenuta = rt?.aliquota && !forfettario ? cent((compensi + (cassa?.tipo === "TC22" ? contributo : 0)) * (rt.base || 100) / 100 * rt.aliquota / 100) : 0;
    let bollo = senza > 77.47 && d.bollo !== false ? 2 : 0;
    let alCliente = d.bollo_al_cliente === false ? 0 : bollo;
    if (d.tipo === "nota" && d.rif_fattura?.resta != null) {  // il bollo si rende solo con la nota che chiude la fattura
      const b = d.rif_fattura.bollo || 0;
      alCliente = b && Math.abs(d.rif_fattura.resta - cent(Math.max(0, imponibile + iva - ritenuta)) - b) <= 0.005 ? b : 0;
      bollo = alCliente;
    }
    return { compensi, contributo, spese, imponibile, iva, bollo, ritenuta, totale: cent(imponibile + iva + alCliente) };
  }
  // </conti della pagina>
  const COLORE = { bozza: "", mandato: "blu", accettato: "verde", fatturato: "verde", rifiutato: "rosso", scaduto: "rosso",
    emessa: "blu", pagata: "verde", "in parte": "giallo", scaduta: "rosso", storico: "", stornata: "" };
  const pillola = (s, nome) => h("span", { class: "tm-stato " + (COLORE[s] || ""), testo: nome });

  T.disegnaFatture = async (m) => {
    stato.m = m;
    const voluta = location.hash.split("/")[2];
    // Ristoranti, bar, negozi: i preventivi non servono, si parte dalle fatture (la scheda compare appena ce n'e' uno)
    if (m.livello === "gestisce" && (voluta === "fattura" || (!voluta && T.team.senza_preventivi))) stato.tipo = "fattura";
    else if (voluta === "preventivo" || m.livello !== "gestisce") stato.tipo = "preventivo";
    const doc = location.hash.split("/")[3];
    if (doc) return apri(doc);
    await elenco();
  };

  // ------------------------------------------------------------------ elenco
  async function elenco() {
    const m = stato.m;
    T.metti(m.nome, h("div", { class: "tm-caricamento" }));
    let dati;
    try {
      dati = await api(`/api/team/documenti?${new URLSearchParams({ tipo: stato.tipo === "fattura" ? "" : "preventivo", cerca: stato.cerca })}`);
    } catch (e) { return T.metti(m.nome, h("p", { class: "tm-muto", testo: e.message })); }
    const documenti = stato.tipo === "fattura" ? dati.documenti.filter((d) => d.tipo !== "preventivo") : dati.documenti;
    const parti = [];
    const soloFatture = T.team.senza_preventivi && stato.tipo === "fattura" && !stato.cerca && !dati.documenti.some((d) => d.tipo === "preventivo");
    if (m.livello === "gestisce") {
      if (!soloFatture) parti.push(h("div", { class: "tm-schede", role: "tablist" }, [["preventivo", "Preventivi"], ["fattura", "Fatture"]].map(([id, nome]) => h("button", {
        type: "button", role: "tab", class: "tm-scheda" + (stato.tipo === id ? " attiva" : ""), "aria-selected": String(stato.tipo === id), testo: nome,
        onclick: () => { stato.tipo = id; stato.cerca = ""; history.replaceState(null, "", `#modulo/${m.id}/${id}`); elenco(); },
      }))));
      const r = dati.riassunto || {};
      if (stato.tipo === "fattura" && (r.da_incassare || r.scadute)) {
        parti.push(h("div", { class: "tm-cifre" },
          h("div", { class: "tm-cifra" }, h("span", { class: "tm-muto", testo: "Da incassare" }), h("strong", { testo: euro(r.da_incassare) })),
          r.scadute ? h("div", { class: "tm-cifra rossa" }, h("span", { class: "tm-muto", testo: r.n_scadute === 1 ? "1 scaduta" : `${r.n_scadute} scadute` }), h("strong", { testo: euro(r.scadute) })) : null));
      }
    }
    const cerca = h("input", { class: "tm-campo", type: "search", placeholder: "Cerca cliente, numero, voce", "aria-label": "Cerca", value: stato.cerca });
    let timer = 0;
    cerca.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { stato.cerca = cerca.value; elenco().then(() => document.querySelector(".tm-barra .tm-campo")?.focus()); }, 260); });
    const barra = h("div", { class: "tm-barra" }, cerca,
      h("button", { type: "button", class: "tm-bottone", testo: stato.tipo === "fattura" ? "Nuova fattura" : "Nuovo preventivo", onclick: () => nuovo(stato.tipo) }));
    if (m.livello === "gestisce") {
      barra.append(h("details", { class: "tm-altro" }, h("summary", { class: "tm-bottone-leggero", testo: "Altro", "aria-label": "Altre azioni" }),
        h("div", { class: "tm-altro-menu" },
          h("button", { type: "button", testo: "Importa le fatture vecchie (XML o ZIP)", onclick: (e) => { e.target.closest("details").open = false; storico(); } }),
          h("button", { type: "button", testo: `Numerazione (la prossima è la ${dati.riassunto?.prossimo_numero || 1})`, onclick: async (e) => {
            e.target.closest("details").open = false;
            const ultimo = await chiediTesto({ frase: "Hai già fatto fatture quest'anno fuori da Jack? Scrivi il numero dell'ultima: Jack riparte dal successivo.", ok: "Salva" });
            if (ultimo === null) return;
            try { const r = await api("/api/team/documenti", { azione: "numerazione", ultimo }); avviso(`La prossima fattura sarà la ${r.prossimo}/${r.anno}`); elenco(); }
            catch (err) { avviso(err.message, true); }
          } }))));
    }
    const lista = h("div", { class: "tm-righe" });
    if (!documenti.length) {
      lista.append(h("p", { class: "tm-vuoto", testo: stato.cerca ? "Niente trovato." : stato.tipo === "fattura"
        ? (soloFatture ? "Ancora nessuna fattura." : "Ancora nessuna fattura. Falla da un preventivo accettato, o tocca Nuova fattura.")
        : "Ancora nessun preventivo. Tocca Nuovo preventivo, o chiedilo a Jack." }));
    } else {
      lista.append(h("table", { class: "tm-tabella" },
        h("thead", {}, h("tr", {}, ["Numero", "Data", "Cliente", "Totale", "Stato"].map((t) => h("th", { testo: t })))),
        h("tbody", {}, documenti.map((d) => h("tr", { tabindex: "0", onclick: () => apri(d.id), onkeydown: (e) => { if (e.key === "Enter") apri(d.id); } },
          h("td", { class: "tm-td-titolo", "data-nome": "Numero", testo: (d.tipo === "nota" ? "NC " : "") + (d.numero_leggibile === "bozza" ? "—" : d.numero_leggibile) }),
          h("td", { "data-nome": "Data", testo: corta(d.data) }),
          h("td", { "data-nome": "Cliente", testo: d.cliente || "—" }),
          h("td", { "data-nome": "Totale", class: "tm-num", testo: euro(d.totale) }),
          h("td", { "data-nome": "Stato" }, pillola(d.stato, d.nome_stato)))))));
    }
    T.metti(m.nome, ...parti, barra, lista, T.esempi(m));
  }

  // ------------------------------------------------------------------ un documento
  let creando = false;  // un doppio tocco faceva due bozze
  async function nuovo(tipo) {
    if (creando) return;
    creando = true;
    try {
      const { documento } = await api("/api/team/documenti", { azione: "crea", tipo, dati: {} });
      history.replaceState(null, "", `#modulo/${stato.m.id}/${tipo === "preventivo" ? "preventivo" : "fattura"}/${documento.id}`);
      editor(documento);
    } catch (e) { avviso(e.message, true); } finally { creando = false; }
  }
  async function apri(id) {
    T.metti(stato.m.nome, h("div", { class: "tm-caricamento" }));
    try {
      const { documento } = await api(`/api/team/documenti?id=${encodeURIComponent(id)}`);
      history.replaceState(null, "", `#modulo/${stato.m.id}/${documento.tipo === "preventivo" ? "preventivo" : "fattura"}/${documento.id}`);
      editor(documento);
    } catch (e) { avviso(e.message, true); elenco(); }
  }
  async function clienti() {
    if (!stato.clienti) {
      try { stato.clienti = await api("/api/team/scelte?rif=clienti.clienti"); } catch { stato.clienti = []; }
      if (!Array.isArray(stato.clienti)) stato.clienti = stato.clienti.scelte || [];
    }
    return stato.clienti;
  }

  async function editor(d) {
    const m = stato.m;
    const modificabile = d.puo_modificare;
    const regime = d.regime || T.team.regime || "ordinario";  // quello del documento: una fattura gia' uscita non cambia col Team
    const torna = () => { history.replaceState(null, "", `#modulo/${m.id}/${d.tipo === "preventivo" ? "preventivo" : "fattura"}`); stato.tipo = d.tipo === "preventivo" ? "preventivo" : "fattura"; elenco(); };
    const parti = [h("button", { type: "button", class: "tm-indietro", onclick: torna }, h("span", { testo: "‹ " + (d.tipo === "preventivo" ? "Preventivi" : "Fatture") }))];
    parti.push(h("div", { class: "tm-doc-testa" }, pillola(d.stato_attuale, d.nome_stato),
      d.accettazione ? h("span", { class: "tm-muto tm-piccolo", testo: `Accettato da ${d.accettazione.nome} il ${T.formatoData(d.accettazione.quando)}` }) : null,
      d.rif_fattura ? h("span", { class: "tm-muto tm-piccolo", testo: `Storna la fattura ${d.rif_fattura.numero}` }) : null));
    // Il Team ha cambiato regime dopo aver scritto il documento: gli importi non si toccano da soli, si rimettono con un tocco
    if (d.regime_cambiato && modificabile) {
      parti.push(h("div", { class: "tm-fascia" }, h("span", { testo: d.avviso_regime }), " ", h("button", { type: "button", class: "tm-bottone-leggero",
        testo: d.regime_cambiato === "forfettario" ? "Togli l'IVA" : "Rimetti l'IVA", onclick: async () => {
          try {
            const r = await api("/api/team/documenti", { azione: "modifica", id: d.id, dati: { ...dati(), iva_di_adesso: true } });
            avviso("Fatto: controlla le righe e il totale"); editor(r.documento);
          } catch (e) { avviso(e.message, true); }
        } })));
    }

    // Cliente: dalla scheda Clienti (si copia nel documento)
    const sceltaCliente = h("select", { class: "tm-campo", disabled: !modificabile },
      h("option", { value: "", testo: d.cliente?.nome ? d.cliente.nome : "Scegli il cliente" }));
    const anagrafica = await clienti();
    for (const c of anagrafica) sceltaCliente.append(h("option", { value: c.id, testo: c.nome }));
    if (d.cliente?.id && anagrafica.some((c) => c.id === d.cliente.id)) sceltaCliente.value = d.cliente.id;
    const oggetto = h("input", { class: "tm-campo", value: d.oggetto || "", placeholder: "Per esempio: caldaia nuova", disabled: !modificabile });
    const data = h("input", { class: "tm-campo", type: "date", value: d.data || "", disabled: !modificabile });
    const scadenza = h("input", { class: "tm-campo", type: "date", value: (d.tipo === "preventivo" ? d.valido_fino : d.scadenza) || "", disabled: !modificabile });
    parti.push(h("div", { class: "tm-griglia-campi" },
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Cliente" }), sceltaCliente),
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Oggetto" }), oggetto),
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Data" }), data),
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: d.tipo === "preventivo" ? "Valido fino al" : "Da pagare entro" }), scadenza)));
    if (!anagrafica.length && modificabile) parti.push(h("p", { class: "tm-muto tm-piccolo" }, "Nessun cliente ancora: ", h("a", { href: "#modulo/clienti", testo: "aggiungilo in Clienti" }), "."));

    // Righe
    const righe = (d.righe || []).map((r) => ({ ...r }));
    if (!righe.length && modificabile) righe.push({ descrizione: "", quantita: 1, unita: "", prezzo: "", sconto: 0, iva: regime === "forfettario" ? 0 : T.team.iva?.aliquota ?? 22, natura: regime === "forfettario" ? "" : T.team.iva?.natura || "" });
    const corpoRighe = h("div", { class: "tm-doc-righe" });
    const conti = h("div", { class: "tm-doc-conti" });
    // Ritenuta d'acconto e cassa previdenziale: gli stessi casi del server (CASSE e CAUSALI_RITENUTA in team_fatture.py)
    const RITENUTE = { prof: [20, 100, "A", "Professionista: 20%"], agente: [23, 50, "R", "Agente: 23% sul 50%"],
      agente_dip: [23, 20, "R", "Agente con dipendenti: 23% sul 20%"], condominio: [4, 100, "W", "Lavori per un condominio: 4%"] };
    const ritenuta = h("select", { class: "tm-campo", disabled: !modificabile, "aria-label": "Ritenuta d'acconto" },
      h("option", { value: "", testo: "Nessuna" }), Object.entries(RITENUTE).map(([k, v]) => h("option", { value: k, testo: v[3] })));
    const rd = d.ritenuta;
    if (rd?.aliquota) {
      const k = Object.keys(RITENUTE).find((x) => RITENUTE[x][0] === rd.aliquota && RITENUTE[x][1] === (rd.base || 100));
      if (k) ritenuta.value = k;
      else { ritenuta.append(h("option", { value: "altra", testo: `${rd.aliquota}% sul ${rd.base || 100}%` })); ritenuta.value = "altra"; }
    }
    const leggiRitenuta = () => ritenuta.value === "altra" ? rd : (RITENUTE[ritenuta.value]
      ? { aliquota: RITENUTE[ritenuta.value][0], base: RITENUTE[ritenuta.value][1], causale: RITENUTE[ritenuta.value][2] } : null);
    const CASSE = { TC22: ["Rivalsa INPS", 4], TC01: ["Cassa forense", 4], TC02: ["Cassa dottori commercialisti", 4],
      TC03: ["Cassa geometri", 5], TC04: ["Inarcassa", 4], TC21: ["ENPAP", 2], TC17: ["EPPI", 5] };
    const cassa = h("select", { class: "tm-campo", disabled: !modificabile, "aria-label": "Cassa previdenziale" },
      h("option", { value: "", testo: "Nessuna" }), Object.entries(CASSE).map(([k, v]) => h("option", { value: k, testo: `${v[0]} ${v[1]}%` })));
    cassa.value = d.cassa?.tipo && CASSE[d.cassa.tipo] ? d.cassa.tipo : "";
    const aliquotaCassa = () => (cassa.value === d.cassa?.tipo && d.cassa?.aliquota) || CASSE[cassa.value]?.[1] || 0;
    const disegnaRighe = () => {
      corpoRighe.replaceChildren(h("div", { class: "tm-doc-riga tm-doc-intestazione", "aria-hidden": "true" },
        ["Descrizione", "Q.tà", "Prezzo", "Sc. %", "IVA", ""].map((t) => h("span", { testo: t }))));
      righe.forEach((r, i) => {
        const campo = (k, attr = {}) => {
          const valore = ["prezzo", "quantita", "sconto"].includes(k) && typeof r[k] === "number"
            ? (k === "prezzo" ? r[k].toLocaleString("it-IT", { minimumFractionDigits: 2, maximumFractionDigits: 4 }) : String(r[k]).replace(".", ",")) : (r[k] ?? "");
          const el = h("input", { class: "tm-campo", value: valore, disabled: !modificabile, "aria-label": attr.etichetta, inputmode: attr.inputmode, placeholder: attr.placeholder });
          el.addEventListener("input", () => { r[k] = el.value; aggiornaConti(); });
          return el;
        };
        const iva = h("select", { class: "tm-campo", disabled: !modificabile || regime === "forfettario", "aria-label": "IVA" },
          ALIQUOTE.map((a) => h("option", { value: String(a), testo: a ? a + "%" : "0%" })));
        iva.value = String(r.iva ?? 22);
        const natura = h("select", { class: "tm-campo", disabled: !modificabile, "aria-label": "Perché senza IVA", hidden: Number(iva.value) !== 0 || (regime === "forfettario" && r.natura !== "N1") },
          Object.entries(NATURE).filter(([k]) => regime !== "forfettario" || ["N1", "N2.2"].includes(k)).map(([k, v]) => h("option", { value: k, testo: v })));
        natura.value = r.natura || "N2.2";
        iva.addEventListener("change", () => { r.iva = Number(iva.value); natura.hidden = r.iva !== 0; aggiornaConti(); });
        natura.addEventListener("change", () => { r.natura = natura.value; aggiornaConti(); });
        corpoRighe.append(h("div", { class: "tm-doc-riga" },
          h("div", { class: "tm-doc-descr" }, campo("descrizione", { etichetta: "Descrizione", placeholder: "Cosa" }), natura),
          campo("quantita", { etichetta: "Quantità", inputmode: "decimal" }),
          campo("prezzo", { etichetta: "Prezzo", inputmode: "decimal", placeholder: "0,00" }),
          campo("sconto", { etichetta: "Sconto %", inputmode: "decimal" }),
          iva,
          modificabile ? h("button", { type: "button", class: "tm-x", "aria-label": "Togli la riga", testo: "×", onclick: () => { righe.splice(i, 1); disegnaRighe(); aggiornaConti(); } }) : h("span")));
      });
    };
    const aggiornaConti = () => {
      const rt = leggiRitenuta();
      const { compensi, contributo, spese, imponibile, iva, bollo, totale, ritenuta: rit } =
        contiPagina(d, regime, righe, cassa.value ? { tipo: cassa.value, aliquota: aliquotaCassa() } : null, rt);
      const voce = (nome, v, forte) => h("div", { class: "tm-doc-voce" + (forte ? " forte" : "") }, h("span", { testo: nome }), h("span", { testo: v }));
      conti.replaceChildren(...[contributo ? voce("Compensi", euro(compensi)) : null, contributo ? voce(`${CASSE[cassa.value][0]} ${aliquotaCassa()}%`, euro(contributo)) : null,
        contributo && spese ? voce("Spese anticipate", euro(spese)) : null, voce("Imponibile", euro(imponibile)), iva ? voce("IVA", euro(iva)) : null, bollo ? voce("Bollo", euro(bollo)) : null,
        voce("Totale", euro(totale), true), rit ? voce(`Ritenuta ${rt.aliquota}%${(rt.base || 100) < 100 ? ` sul ${rt.base}%` : ""}`, "− " + euro(rit)) : null, rit ? voce("Netto a pagare", euro(totale - rit), true) : null,
        d.tipo === "fattura" && d.totali.pagato ? voce("Già incassato", euro(d.totali.pagato)) : null].filter(Boolean));
    };
    disegnaRighe();
    aggiornaConti();
    parti.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "Righe" }), corpoRighe,
      modificabile ? h("button", { type: "button", class: "tm-bottone-leggero", testo: "+ Aggiungi una riga", onclick: () => {
        righe.push({ descrizione: "", quantita: 1, unita: "", prezzo: "", sconto: 0, iva: regime === "forfettario" ? 0 : (righe.at(-1)?.iva ?? T.team.iva?.aliquota ?? 22), natura: righe.at(-1)?.natura || "" });
        disegnaRighe(); aggiornaConti(); corpoRighe.querySelector(".tm-doc-riga:last-child input")?.focus();
      } }) : null, conti));
    ritenuta.addEventListener("change", aggiornaConti);
    cassa.addEventListener("change", aggiornaConti);
    const note = h("textarea", { class: "tm-campo", rows: "3", placeholder: "Condizioni, tempi, garanzia…", disabled: !modificabile });
    note.value = d.note || "";
    parti.push(h("div", { class: "tm-griglia-campi" },
      regime !== "forfettario" && (modificabile || ritenuta.value) ? h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Ritenuta d'acconto (se il cliente è un'azienda)" }), ritenuta) : null,
      modificabile || cassa.value ? h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Cassa previdenziale" }), cassa) : null,
      modificabile || note.value ? h("label", { class: "tm-etichetta-campo tm-largo" }, h("span", { testo: "Note" }), note) : null));

    const dati = () => ({
      ...(sceltaCliente.value ? { cliente_id: sceltaCliente.value } : {}),
      oggetto: oggetto.value, data: data.value, [d.tipo === "preventivo" ? "valido_fino" : "scadenza"]: scadenza.value, note: note.value,
      righe: righe.filter((r) => String(r.descrizione || "").trim()).map((r) => ({ ...r, quantita: quanti(r), prezzo: numero(r.prezzo), sconto: numero(r.sconto) })),
      ritenuta: leggiRitenuta(),
      cassa: cassa.value ? { tipo: cassa.value, aliquota: aliquotaCassa() } : null,
    });
    const salva = async (silenzioso) => {
      if (!modificabile) return d;
      const r = await api("/api/team/documenti", { azione: "modifica", id: d.id, dati: dati() });
      if (!silenzioso) avviso("Salvato");
      return r.documento;
    };
    const azione = async (corpo, messaggio) => {
      try {
        await salva(true);
        const r = await api("/api/team/documenti", { id: d.id, ...corpo });
        if (messaggio) avviso(messaggio);
        if (r.documento) { history.replaceState(null, "", `#modulo/${m.id}/${r.documento.tipo === "preventivo" ? "preventivo" : "fattura"}/${r.documento.id}`); editor(r.documento); }
        return r;
      } catch (e) { avviso(e.message, true); return null; }
    };

    // Bottoni: quelli che servono a questo documento in questo stato
    const b = (testo, fai, classe = "tm-bottone-leggero") => h("button", { type: "button", class: classe, testo, onclick: fai });
    const bottoni = [];
    const pdf = () => salva(true).then(() => window.open(`/api/team/documenti/${d.id}/pdf?vedi=1`, "_blank", "noopener")).catch((e) => avviso(e.message, true));
    if (modificabile) bottoni.push(b("Salva", () => salva().then((x) => { d = x; }).catch((e) => avviso(e.message, true)), "tm-bottone"));
    bottoni.push(b("PDF", pdf));
    if (d.tipo === "preventivo") {
      bottoni.push(b("Link per il cliente", async () => {
        const r = await azione({ azione: "link" });
        if (!r) return;
        const url = location.origin + r.link;
        if (navigator.share) navigator.share({ title: "Preventivo", url }).catch(() => {});
        else { await navigator.clipboard?.writeText(url).catch(() => {}); avviso("Link copiato: mandalo al cliente. Lo apre, lo legge e accetta."); }
        apri(d.id);
      }));
      if (["bozza", "mandato", "scaduto"].includes(d.stato_attuale)) bottoni.push(b("Segna accettato", () => azione({ azione: "stato", stato: "accettato" }, "Accettato")));
      if (d.stato_attuale === "mandato") bottoni.push(b("Rifiutato", () => azione({ azione: "stato", stato: "rifiutato" })));
      if (m.livello === "gestisce" && d.stato !== "fatturato") bottoni.push(b("Fai la fattura", () => azione({ azione: "fattura" }, "Fattura pronta in bozza: controlla e emetti")));
    } else if (d.stato === "bozza") {
      bottoni.push(b("Emetti", async () => {
        try {
          const salvato = await salva(true);
          if (salvato.avviso_regime) return avviso(salvato.avviso_regime, true);
          const { manca } = await api("/api/team/documenti", { azione: "controlla", id: d.id });
          if (manca.length) return avviso("Per emetterla manca: " + manca.join("; ") + ".", true);
          if (!await chiediConferma({ frase: `Emettere ${NOMI[d.tipo].toLowerCase()}? Prende il numero e non si potrà più cambiare.`, ok: "Emetti" })) return;
          await azione({ azione: "emetti" }, "Emessa");
        } catch (e) { avviso(e.message, true); }
      }, "tm-bottone"));
    } else if (d.stato === "emessa") {
      if (d.tipo === "fattura" && d.totali.resta > 0) bottoni.unshift(b("Segna incassata", () => incasso(d), "tm-bottone"));
      if (d.solo_carta) parti.push(h("p", { class: "tm-muto", testo: "Le prestazioni mediche a un privato non vanno in fattura elettronica: consegna il PDF e comunica la spesa al Sistema Tessera Sanitaria." }));
      else bottoni.push(h("a", { class: "tm-bottone-leggero", href: `/api/team/documenti/${d.id}/xml`, testo: "File per la fattura elettronica" }));
      if (d.tipo === "fattura") bottoni.push(b("Nota di credito", async () => { if (await chiediConferma({ frase: "Fare una nota di credito che storna questa fattura?", ok: "Nota di credito" })) azione({ azione: "nota" }, "Nota di credito in bozza"); }));
      if (m.livello === "gestisce" && !d.numero_esterno) bottoni.push(b("Scartata dallo SDI", async () => {
        const motivo = await chiediTesto({ frase: "Lo SDI l'ha scartata? Scrivi il motivo della ricevuta di scarto (facoltativo). Poi la correggi e la rimandi con lo stesso numero e la stessa data.", ok: "Conferma", facoltativo: true, lungo: true });
        if (motivo !== null) azione({ azione: "scartata", motivo }, "Segnata scartata: correggila e rimandala");
      }));
    } else if (d.stato === "scartata") {
      bottoni.push(b("Rimanda", async () => {
        try {
          await salva(true);
          await azione({ azione: "rimanda" }, "Pronta da rimandare: scarica il file nuovo per la fattura elettronica");
        } catch (e) { avviso(e.message, true); }
      }, "tm-bottone"));
    }
    if (modificabile && (d.tipo === "preventivo" || d.stato === "bozza") && m.livello === "gestisce") {
      bottoni.push(b("Elimina", async () => {
        if (!await chiediConferma({ frase: "Eliminare questo documento?", ok: "Elimina", pericolo: true })) return;
        try { await api("/api/team/documenti", { azione: "elimina", id: d.id }); avviso("Eliminato"); torna(); } catch (e) { avviso(e.message, true); }
      }, "tm-bottone-leggero tm-pericolo"));
    }
    parti.push(h("div", { class: "tm-azioni tm-azioni-sinistra" }, bottoni));
    if (d.link_cliente) parti.push(h("p", { class: "tm-muto tm-piccolo" }, "Link del cliente: ", h("a", { href: d.link_cliente, target: "_blank", rel: "noopener", testo: location.origin + d.link_cliente })));
    if (d.stato === "scartata") {
      const ultimo = d.scarti?.[d.scarti.length - 1];
      parti.push(h("p", { class: "tm-muto tm-piccolo", testo: `Scartata dallo SDI${ultimo?.motivo ? ": " + ultimo.motivo : ""}. Correggi quello che serve e premi «Rimanda» entro il ${corta(d.rimandare_entro)}: numero e data restano gli stessi.` }));
    }
    if (d.stato === "emessa" && d.tipo === "fattura") {
      parti.push(h("p", { class: "tm-muto tm-piccolo", testo: "Il file per la fattura elettronica si carica nel programma che usi per mandarle allo SDI (quello della banca, del commercialista, o il portale dell'Agenzia delle Entrate)." }));
    }
    if (d.pagamenti?.length) {
      parti.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "Incassi" }),
        h("ul", { class: "tm-incassi" }, d.pagamenti.map((p, i) => h("li", {}, h("span", { testo: `${corta(p.data)} · ${euro(p.importo)} · ${p.metodo}` }),
          h("button", { type: "button", class: "tm-x", "aria-label": "Togli", testo: "×", onclick: async () => { if (await chiediConferma({ frase: "Togliere questo incasso?", ok: "Togli", pericolo: true })) azione({ azione: "togli_pagamento", indice: i }); } }))))));
    }
    const titolo = d.numero ? `${NOMI[d.tipo]} ${d.numero_leggibile}` : `${NOMI[d.tipo]} (bozza)`;
    T.metti(titolo, ...parti);
  }

  function incasso(d) {
    const importo = h("input", { class: "tm-campo", inputmode: "decimal", value: d.totali.resta.toLocaleString("it-IT", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) });
    const quando = h("input", { class: "tm-campo", type: "date", value: new Date().toISOString().slice(0, 10) });
    const metodo = h("select", { class: "tm-campo" }, ["bonifico", "contanti", "carta", "assegno", "altro"].map((x) => h("option", { value: x, testo: x })));
    const finestra = h("dialog", { class: "tm-finestra" },
      h("h2", { testo: "Segna un incasso" }),
      h("div", { class: "tm-griglia-campi" },
        h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Importo" }), importo),
        h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Quando" }), quando),
        h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Come" }), metodo)),
      h("div", { class: "tm-azioni" },
        h("button", { type: "button", class: "tm-bottone-leggero", testo: "Annulla", onclick: () => finestra.close() }),
        h("button", { type: "button", class: "tm-bottone", testo: "Segna", onclick: async () => {
          try {
            const r = await api("/api/team/documenti", { azione: "pagamento", id: d.id, importo: numero(importo.value), quando: quando.value, metodo: metodo.value });
            finestra.close();
            avviso(r.documento.totali.resta > 0 ? `Segnato. Mancano ${euro(r.documento.totali.resta)}` : "Pagata tutta");
            apri(d.id);
          } catch (e) { avviso(e.message, true); }
        } })));
    finestra.addEventListener("close", () => finestra.remove());
    document.body.append(finestra);
    finestra.showModal();
    importo.select();
  }

  function storico() {
    const scelta = h("input", { type: "file", accept: ".xml,.p7m,.zip", hidden: true });
    scelta.addEventListener("change", async () => {
      const file = scelta.files[0];
      if (!file) return;
      avviso("Leggo le fatture", 60000);
      try {
        const r = await api(`/api/team/storico?nome=${encodeURIComponent(file.name)}`, await file.arrayBuffer(), { headers: { "Content-Type": "application/octet-stream" } });
        const pezzi = [`${r.fatture} ${r.fatture === 1 ? "fattura" : "fatture"}`, `${r.clienti_nuovi} ${r.clienti_nuovi === 1 ? "cliente nuovo" : "clienti nuovi"}`];
        if (r.gia_presenti) pezzi.push(`${r.gia_presenti} già presenti`);
        if (r.ricevute) pezzi.push(`${r.ricevute} ricevute dai fornitori (saltate)`);
        if (r.illeggibili) pezzi.push(`${r.illeggibili} illeggibili`);
        avviso("Importate: " + pezzi.join(", "));
        stato.clienti = null;
        stato.tipo = "fattura";
        elenco();
      } catch (e) { avviso(e.message, true); }
    });
    document.body.append(scelta);
    scelta.click();
    setTimeout(() => scelta.remove(), 60000);
  }

  // ------------------------------------------------------------------ «Oggi»: solleciti e preventivi fermi, pronti
  T.proposteOggi = (dove, proposte) => {
    if (!proposte?.length) return;
    const sezione = h("section", { class: "tm-sezione" }, h("h2", { testo: "Soldi da far entrare" }));
    for (const p of proposte.slice(0, 8)) {
      const fatto = async (esito) => {
        try { await api("/api/team/documenti", { azione: "proposta", id: p.doc, proposta: p.id, esito }); carta.remove(); if (!sezione.querySelector(".tm-proposta")) sezione.remove(); }
        catch (e) { avviso(e.message, true); }
      };
      const oggetto = p.tipo === "sollecito" ? `Promemoria pagamento` : `Il nostro preventivo`;
      const mail = p.email ? `mailto:${encodeURIComponent(p.email)}?subject=${encodeURIComponent(oggetto)}&body=${encodeURIComponent(p.testo)}` : "";
      const carta = h("div", { class: "tm-proposta" },
        h("div", {}, h("strong", { testo: p.titolo }), h("div", { class: "tm-muto tm-piccolo", testo: p.dettaglio })),
        h("details", { class: "tm-proposta-testo" }, h("summary", { testo: "Vedi il messaggio" }), h("pre", { testo: p.testo })),
        h("div", { class: "tm-azioni tm-azioni-sinistra" },
          mail ? h("a", { class: "tm-bottone", href: mail, testo: "Scrivi l'email", onclick: () => setTimeout(() => fatto("fatto"), 400) })
            : h("button", { type: "button", class: "tm-bottone", testo: "Copia il messaggio", onclick: async () => { await navigator.clipboard?.writeText(p.testo).catch(() => {}); avviso("Copiato"); fatto("fatto"); } }),
          h("a", { class: "tm-bottone-leggero", href: `#modulo/fatture/${p.tipo === "sollecito" ? "fattura" : "preventivo"}/${p.doc}`, testo: "Apri" }),
          h("button", { type: "button", class: "tm-bottone-leggero", testo: "Non ora", onclick: () => fatto("ignora") })));
      sezione.append(carta);
    }
    dove.prepend(sezione);
  };
})();
