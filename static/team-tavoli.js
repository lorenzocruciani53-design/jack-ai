// Jack Team: i Tavoli (app/team_tavoli.py). Un obiettivo, le persone, i loro Jack che ne parlano in sottofondo;
// le persone intervengono quando vogliono; poi la sintesi con le proposte, il voto (soci) o la decisione del
// titolare (azienda), il verbale con i compiti. Mentre i Jack parlano la pagina si aggiorna da sola.
(() => {
  "use strict";
  const T = window.JackTeam;
  const { h, api, avviso } = T;
  let timer = 0;
  const NOMI_STATO = { discussione: "I Jack ne parlano", sintesi: "Da decidere", deciso: "Deciso", chiuso: "Chiuso" };
  const COLORE = { discussione: "blu", sintesi: "giallo", deciso: "verde", chiuso: "" };

  T.viste.tavoli = ([vid]) => (vid ? apri(vid) : elenco());
  window.addEventListener("hashchange", () => { if (!location.hash.startsWith("#tavoli/")) clearTimeout(timer); });

  async function elenco() {
    clearTimeout(timer);
    T.metti("Tavoli", h("div", { class: "tm-caricamento" }));
    let d;
    try { d = await api("/api/team/tavoli"); } catch (e) { return T.metti("Tavoli", h("p", { class: "tm-muto", testo: e.message })); }
    const parti = [h("p", { class: "tm-muto", testo: "Un obiettivo, le persone giuste: i vostri Jack ne discutono, ognuno dal punto di vista della sua persona. Voi intervenite quando volete, poi arriva la sintesi da decidere." })];
    if (d.puo_aprire) parti.push(h("div", { class: "tm-azioni tm-azioni-sinistra" }, h("button", { type: "button", class: "tm-bottone", testo: "Nuovo Tavolo", onclick: () => nuovo(d.persone, d.massimo) })));
    if (!d.tavoli.length) parti.push(h("p", { class: "tm-vuoto", testo: d.puo_aprire ? "Ancora nessun Tavolo. Per esempio: «Come recuperiamo i clienti che non chiamano da un anno?»" : "Nessun Tavolo per te, per ora." }));
    else {
      parti.push(h("div", { class: "tm-righe" }, h("table", { class: "tm-tabella" },
        h("thead", {}, h("tr", {}, ["Obiettivo", "Persone", "Stato"].map((x) => h("th", { testo: x })))),
        h("tbody", {}, d.tavoli.map((v) => h("tr", { tabindex: "0", onclick: () => { location.hash = "tavoli/" + v.id; }, onkeydown: (e) => { if (e.key === "Enter") location.hash = "tavoli/" + v.id; } },
          h("td", { class: "tm-td-titolo", "data-nome": "Obiettivo", testo: v.obiettivo }),
          h("td", { "data-nome": "Persone", testo: v.persone.join(", ") }),
          h("td", { "data-nome": "Stato" }, h("span", { class: "tm-stato " + (COLORE[v.stato] || ""), testo: NOMI_STATO[v.stato] || v.stato }))))))));
    }
    T.metti("Tavoli", ...parti);
  }

  function nuovo(persone, massimo) {
    const obiettivo = h("textarea", { class: "tm-campo", rows: "3", placeholder: "Per esempio: compriamo il furgone nuovo o teniamo quello vecchio un altro anno?" });
    const scelte = persone.map((p) => ({ p, c: h("input", { type: "checkbox", checked: p.sempre, disabled: p.sempre }) }));
    const soci = persone.some((p) => p.sempre) ? h("p", { class: "tm-muto tm-piccolo", testo: "I soci ci sono sempre: sono loro a votare." }) : null;
    // Il tetto lo fa rispettare il server: qui lo si dice prima, solo nei Team dove si potrebbe superare.
    const tetto = massimo && persone.length + 1 > massimo
      ? h("p", { class: "tm-muto tm-piccolo", testo: `A un Tavolo siedono al massimo ${massimo} persone in tutto.` }) : null;
    const giri = h("select", { class: "tm-campo" }, [1, 2, 3].map((n) => h("option", { value: String(n), testo: n === 1 ? "1 giro (veloce)" : `${n} giri` })));
    giri.value = "3";
    const f = h("dialog", { class: "tm-finestra" }, h("h2", { testo: "Nuovo Tavolo" }),
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Obiettivo" }), obiettivo),
      h("div", { class: "tm-etichetta-campo" }, h("span", { testo: "Chi partecipa" }),
        h("div", { class: "tm-procedura" }, scelte.map(({ p, c }) => h("label", { class: "tm-spunta" }, c, h("span", { testo: p.nome })))), soci, tetto),
      h("label", { class: "tm-etichetta-campo" }, h("span", { testo: "Quanto discutono" }), giri),
      h("div", { class: "tm-azioni" },
        h("button", { type: "button", class: "tm-bottone-leggero", testo: "Annulla", onclick: () => f.close() }),
        h("button", { type: "button", class: "tm-bottone", testo: "Apri il Tavolo", onclick: async (e) => {
          e.target.disabled = true;
          try {
            const { tavolo } = await api("/api/team/tavoli", { azione: "apri", obiettivo: obiettivo.value, persone: scelte.filter((x) => x.c.checked).map((x) => x.p.id), giri: Number(giri.value) });
            f.close(); location.hash = "tavoli/" + tavolo.id;
          } catch (err) { avviso(err.message, true); e.target.disabled = false; }
        } })));
    f.addEventListener("close", () => f.remove());
    document.body.append(f);
    f.showModal();
    obiettivo.focus();
  }

  const azione = async (corpo) => {
    try { const { tavolo } = await api("/api/team/tavoli", corpo); disegna(tavolo); return tavolo; }
    catch (e) { avviso(e.message, true); return null; }
  };

  async function apri(vid) {
    clearTimeout(timer);
    T.metti("Tavolo", h("div", { class: "tm-caricamento" }));
    try { const { tavolo } = await api(`/api/team/tavoli/${encodeURIComponent(vid)}`); disegna(tavolo); }
    catch (e) { avviso(e.message, true); location.hash = "tavoli"; }
  }

  function disegna(v) {
    clearTimeout(timer);
    const nome = (u) => v.nomi[u] || u;
    const parti = [h("a", { class: "tm-indietro", href: "#tavoli", testo: "‹ Tavoli" }),
      h("div", { class: "tm-doc-testa" }, h("span", { class: "tm-stato " + (COLORE[v.stato] || ""), testo: NOMI_STATO[v.stato] }),
        h("span", { class: "tm-muto tm-piccolo", testo: v.partecipanti.map(nome).join(", ") }))];

    // La discussione: giro per giro, con gli interventi delle persone dove sono stati fatti
    const discussione = h("div", { class: "tm-tavolo-discussione" });
    const persone = (dopo) => v.interventi.filter((x) => x.dopo_giro === dopo).map((x) =>
      h("div", { class: "tm-tavolo-voce persona" }, h("div", { class: "tm-tavolo-chi", testo: nome(x.chi) }), h("div", { class: "tm-bolla-testo", testo: x.testo })));
    discussione.append(...persone(0));
    v.giri.forEach((g, i) => {
      discussione.append(h("div", { class: "tm-chat-giorno", testo: `Giro ${g.n}` }),
        ...g.voci.map((x) => h("div", { class: "tm-tavolo-voce" }, h("div", { class: "tm-tavolo-chi", testo: `Jack di ${nome(x.di)}` }), h("div", { class: "tm-bolla-testo", testo: x.testo }))),
        ...persone(i + 1));
    });
    if (v.stato === "discussione" && v.team_fermo) {
      discussione.append(h("p", { class: "tm-muto", testo: "Il Team è fermo: i Jack riprendono a parlare quando riparte." }));
    } else if (v.stato === "discussione") {
      discussione.append(h("div", { class: "tm-tavolo-attesa" }, h("span", { class: "tm-caricamento tm-caricamento-piccolo" }),
        h("span", { class: "tm-muto", testo: v.giri.length < v.giri_previsti ? `Giro ${v.giri.length + 1} di ${v.giri_previsti}: i Jack stanno parlando` : "Preparo la sintesi" })));
    }
    if (!v.giri.length && !v.interventi.length && v.stato !== "discussione") discussione.append(h("p", { class: "tm-muto", testo: "Fermato prima che i Jack parlassero." }));
    parti.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "La discussione" }), discussione));

    if (["discussione", "sintesi"].includes(v.stato)) {
      const testo = h("textarea", { class: "tm-campo", rows: "2", placeholder: v.stato === "sintesi" ? "Vuoi aggiungere qualcosa? Riapre un giro." : "Di' la tua, o «insistete su…»" });
      parti.push(h("div", { class: "tm-tavolo-intervieni" }, testo, h("div", { class: "tm-azioni" },
        v.stato === "discussione" ? h("button", { type: "button", class: "tm-bottone-leggero", testo: "Basta, fate la sintesi", onclick: () => azione({ azione: "ferma", id: v.id }) }) : null,
        h("button", { type: "button", class: "tm-bottone", testo: "Intervieni", onclick: () => { if (testo.value.trim()) { inviato = true; azione({ azione: "intervieni", id: v.id, testo: testo.value }).then((r) => { if (!r) inviato = false; }); } } }))));
    }

    // Sintesi e decisione
    const s = v.sintesi;
    if (s) {
      const sezione = h("section", { class: "tm-sezione" }, h("h2", { testo: "Sintesi" }), h("p", { class: "tm-testo-lungo", testo: s.riassunto }));
      const mio = v.voti?.[v.io];
      s.proposte.forEach((p, i) => {
        const voti = Object.entries(v.voti || {}).filter(([, x]) => x === i).map(([u]) => nome(u));
        const pareri = Object.entries(v.pareri || {}).filter(([, x]) => x.proposta === i);
        const scelta = v.decisione?.proposta === i;
        const bottoni = [];
        if (v.stato === "sintesi") {
          if (v.modo === "voto" && v.posso_decidere) bottoni.push(h("button", { type: "button", class: mio === i ? "tm-bottone" : "tm-bottone-leggero", testo: mio === i ? "Il tuo voto" : "Voto questa", onclick: () => azione({ azione: "vota", id: v.id, proposta: i }) }));
          else if (v.modo === "titolare" && v.posso_decidere) bottoni.push(h("button", { type: "button", class: "tm-bottone", testo: "Decido questa", onclick: async () => {
            const nota = await chiediTesto({ titolo: "Una nota per il verbale (facoltativa)", ok: "Decido questa", facoltativo: true, lungo: true });
            if (nota !== null) azione({ azione: "decidi", id: v.id, proposta: i, nota });
          } }));
          else bottoni.push(h("button", { type: "button", class: v.pareri?.[v.io]?.proposta === i ? "tm-bottone" : "tm-bottone-leggero", testo: "La consiglio", onclick: async () => {
            const parere = await chiediTesto({ titolo: "Perché? (facoltativo: lo legge chi decide)", ok: "La consiglio", facoltativo: true, lungo: true });
            if (parere !== null) azione({ azione: "vota", id: v.id, proposta: i, parere });
          } }));
        }
        sezione.append(h("div", { class: "tm-proposta" + (scelta ? " scelta" : "") },
          h("strong", { testo: `${i + 1}. ${p.titolo}` }),
          p.pro.length ? h("ul", { class: "tm-pro" }, p.pro.map((x) => h("li", { testo: x }))) : null,
          p.contro.length ? h("ul", { class: "tm-contro" }, p.contro.map((x) => h("li", { testo: x }))) : null,
          voti.length ? h("div", { class: "tm-muto tm-piccolo", testo: "Votata da " + voti.join(", ") }) : null,
          ...pareri.map(([u, x]) => h("div", { class: "tm-muto tm-piccolo", testo: `${nome(u)} la consiglia${x.testo ? ": «" + x.testo + "»" : ""}` })),
          bottoni.length ? h("div", { class: "tm-azioni tm-azioni-sinistra" }, bottoni) : null));
      });
      if (s.da_decidere?.length) sezione.append(h("h2", { testo: "Domande aperte" }), h("ul", {}, s.da_decidere.map((x) => h("li", { testo: x }))));
      if (v.stato === "sintesi" && v.modo === "voto") {
        sezione.append(h("p", { class: "tm-muto tm-piccolo", testo: v.regola_voto === "tutti" ? "Si decide quando siete tutti d'accordo." : "Si decide a maggioranza dei soci al Tavolo." }));
      }
      if (v.stato === "sintesi" && v.posso_decidere) {
        sezione.append(h("div", { class: "tm-azioni tm-azioni-sinistra" }, h("button", { type: "button", class: "tm-bottone-leggero", testo: "Nessuna di queste",
          onclick: () => (v.modo === "voto" ? azione({ azione: "vota", id: v.id, proposta: null }) : azione({ azione: "decidi", id: v.id, proposta: null })) })));
      }
      parti.push(sezione);
    }

    // Verbale: decisione e compiti
    if (v.decisione) {
      const d = v.decisione;
      const sezione = h("section", { class: "tm-sezione" }, h("h2", { testo: "Decisione" }),
        h("p", { testo: (d.titolo || "Nessuna proposta scelta") + (d.come === "voto" ? " (a voto)" : " (decisa dal titolare)") }),
        d.nota ? h("p", { class: "tm-muto", testo: d.nota }) : null, h("h2", { testo: "Compiti" }));
      const compiti = h("div", { class: "tm-compiti" });
      v.compiti.forEach((c, i) => {
        const chi = h("select", { class: "tm-campo" }, h("option", { value: "", testo: "Chi?" }), v.partecipanti.map((u) => h("option", { value: u, testo: nome(u) })));
        chi.value = c.chi || "";
        const quando = h("input", { class: "tm-campo", type: "date", value: (c.scadenza || "").slice(0, 10) });
        const fatto = h("input", { type: "checkbox" });
        fatto.checked = !!c.fatto;
        chi.addEventListener("change", () => azione({ azione: "compito", id: v.id, indice: i, chi: chi.value }));
        quando.addEventListener("change", () => azione({ azione: "compito", id: v.id, indice: i, scadenza: quando.value }));
        fatto.addEventListener("change", () => azione({ azione: "compito", id: v.id, indice: i, fatto: fatto.checked }));
        compiti.append(h("div", { class: "tm-compito" + (c.fatto ? " fatto" : "") }, fatto, h("span", { class: "tm-compito-testo", testo: c.testo }), chi, quando,
          c.promemoria ? h("span", { class: "tm-muto tm-piccolo", title: "Le arriva un promemoria" }, segno("sveglia")) : null));
      });
      const nuovo = h("input", { class: "tm-campo", placeholder: "Aggiungi un compito" });
      nuovo.addEventListener("keydown", (e) => { if (e.key === "Enter" && nuovo.value.trim()) azione({ azione: "compito", id: v.id, testo: nuovo.value }); });
      sezione.append(compiti, nuovo, h("p", { class: "tm-muto tm-piccolo", testo: "Con una persona e una scadenza, le arriva un promemoria." }),
        h("div", { class: "tm-azioni tm-azioni-sinistra" },
          h("a", { class: "tm-bottone-leggero", href: `/api/team/tavoli/${v.id}/verbale`, target: "_blank", rel: "noopener", testo: "Verbale" }),
          v.stato === "deciso" ? h("button", { type: "button", class: "tm-bottone-leggero", testo: "Chiudi il Tavolo", onclick: () => azione({ azione: "chiudi", id: v.id }) }) : null));
      parti.push(sezione);
    }
    // Quello che si stava scrivendo resta, e la pagina non salta.
    const scritto = document.querySelector(".tm-tavolo-intervieni textarea")?.value || "";
    const scroll = document.querySelector(".tm-contenuto")?.scrollTop || 0;
    T.metti(v.obiettivo, ...parti);
    document.querySelector(".tm-contenuto").scrollTop = scroll;
    const area = document.querySelector(".tm-tavolo-intervieni textarea");
    if (area && scritto && !inviato) area.value = scritto;
    inviato = false;
    if (v.stato === "discussione" && !v.team_fermo) aspetta(v);  // a Team fermo non c'e' niente da aspettare
  }
  let inviato = false;
  const impronta = (v) => `${v.stato}|${v.giri.length}|${v.interventi.length}`;
  function aspetta(v) {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      if (!location.hash.startsWith("#tavoli/" + v.id)) return;
      if (document.hidden) return aspetta(v);
      try {
        const { tavolo } = await api(`/api/team/tavoli/${v.id}`);
        if (impronta(tavolo) !== impronta(v)) disegna(tavolo); else aspetta(v);
      } catch { aspetta(v); }
    }, 5000);
  }
})();
