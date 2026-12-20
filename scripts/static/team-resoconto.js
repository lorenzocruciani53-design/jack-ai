// Jack Team: il resoconto del mese (app/team_resoconto.py) e l'esportazione completa.
// Solo numeri misurati nei moduli; il tempo risparmiato e' una stima, e la pagina dice come e' fatta.
(() => {
  "use strict";
  const T = window.JackTeam;
  const { h, api, avviso, formatoEuro } = T;
  const numero = (n) => Number(n || 0).toLocaleString(window.LOCALE_APP || "it-IT");

  // In «Oggi», nei primi giorni del mese
  T.resocontoOggi = (dove, r) => {
    dove.prepend(h("a", { class: "tm-fascia tm-fascia-link-intera", href: `#resoconto/${r.mese}` },
      h("strong", { testo: `Il resoconto di ${r.nome_mese} è pronto` }), h("span", { class: "tm-muto", testo: " · quanto avete fatturato, incassato e fatto con Jack" })));
  };

  T.viste.resoconto = async ([mese]) => {
    T.metti("Resoconto", h("div", { class: "tm-caricamento" }));
    let r;
    try { r = await api("/api/team/resoconto" + (mese ? `?mese=${encodeURIComponent(mese)}` : "")); }
    catch (e) { return T.metti("Resoconto", h("p", { class: "tm-muto", testo: e.message })); }
    const [anno, m] = r.mese.split("-").map(Number);
    const sposta = (d) => { const x = new Date(anno, m - 1 + d, 1); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}`; };
    const adesso = new Date();
    const questo = `${adesso.getFullYear()}-${String(adesso.getMonth() + 1).padStart(2, "0")}`;
    const parti = [h("div", { class: "tm-riga tm-resoconto-mesi" },
      h("a", { class: "tm-bottone-leggero", href: `#resoconto/${sposta(-1)}`, "aria-label": "Mese prima", testo: "‹" }),
      h("strong", { class: "tm-resoconto-mese", testo: r.nome_mese }),
      sposta(1) <= questo ? h("a", { class: "tm-bottone-leggero", href: `#resoconto/${sposta(1)}`, "aria-label": "Mese dopo", testo: "›" }) : null)];
    const cifra = (nome, valore, nota) => h("div", { class: "tm-cifra" }, h("span", { class: "tm-muto tm-piccolo", testo: nome }), h("strong", { testo: valore }), nota ? h("span", { class: "tm-muto tm-piccolo", testo: nota }) : null);
    if (r.soldi) {
      const s = r.soldi;
      parti.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "Soldi" }), h("div", { class: "tm-cifre" },
        cifra("Fatturato", formatoEuro(s.fatturato), "imponibile, note di credito tolte"),
        cifra("Incassato", formatoEuro(s.incassato)),
        cifra("Recuperato dopo un sollecito", formatoEuro(s.recuperato), `${numero(s.solleciti)} solleciti mandati`),
        cifra("Preventivi", `${numero(s.accettati)} accettati su ${numero(s.preventivi)}`, s.valore_accettati ? formatoEuro(s.valore_accettati) : ""))));
    }
    if (r.schede.length) {
      parti.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "Il lavoro nei moduli" }),
        h("table", { class: "tm-tabella" }, h("thead", {}, h("tr", {}, ["Scheda", "Nuove", "Aggiornate"].map((x) => h("th", { testo: x })))),
          h("tbody", {}, r.schede.map((x) => h("tr", {}, h("td", { "data-nome": "Scheda", testo: x.modulo === x.scheda ? x.scheda : `${x.modulo} · ${x.scheda}` }),
            h("td", { "data-nome": "Nuove", testo: numero(x.nuove) }), h("td", { "data-nome": "Aggiornate", testo: numero(x.aggiornate) })))))));
    }
    if (r.tavoli.decisi) {
      parti.push(h("section", { class: "tm-sezione" }, h("h2", { testo: "Tavoli" }),
        h("p", { testo: `${numero(r.tavoli.decisi)} decisioni prese, ${numero(r.tavoli.compiti)} compiti dati (${numero(r.tavoli.fatti)} già fatti).` }),
        // Chi si occupa solo del pagamento non vede i titoli delle discussioni: niente elenco vuoto.
        (r.tavoli.titoli || []).length ? h("ul", {}, r.tavoli.titoli.map((x) => h("li", { testo: x }))) : null));
    }
    const fine = [h("h2", { testo: "Tempo e costo" }), h("div", { class: "tm-cifre" },
      cifra("Tempo risparmiato (stima)", `circa ${numero(r.stima_ore)} ore`),
      r.costo ? cifra("Costo del Team", `${formatoEuro(r.costo)} al mese`) : null),
      h("p", { class: "tm-muto tm-piccolo", testo: r.stima_come + " Tutti gli altri numeri sono misurati nei vostri moduli." })];
    if (r.vuoto) parti.push(h("p", { class: "tm-vuoto", testo: "In questo mese non c'è ancora niente da contare." }));
    parti.push(h("section", { class: "tm-sezione" }, ...fine));
    T.metti(`Resoconto di ${r.nome_mese}`, ...parti);
  };

  // «Esporta tutto»: si scarica dalla pagina, cosi' un errore diventa un messaggio (non un file di errore scaricato).
  async function esportaTutto(ev) {
    const bottone = ev.currentTarget;
    bottone.disabled = true;
    const prima = bottone.textContent;
    bottone.textContent = "Preparo l'archivio…";
    try {
      const r = await fetch("/api/team/esporta");
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Non è andata: riprova tra poco.");
      const nome = decodeURIComponent((r.headers.get("Content-Disposition") || "").split("UTF-8''")[1] || "jack-team.zip");
      const url = URL.createObjectURL(await r.blob());
      const a = h("a", { href: url, download: nome });
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (e) { T.avviso(e.message, true); }
    finally { bottone.disabled = false; bottone.textContent = prima; }
  }

  // In Impostazioni: «Esporta tutto»
  T.sezioneEsporta = () => h("section", { class: "tm-sezione" }, h("h2", { testo: "I vostri dati" }),
    h("p", { class: "tm-muto", testo: "Un archivio con un Excel per ogni scheda, i PDF di preventivi e fatture, i file per la fattura elettronica, i verbali dei Tavoli e le chat che puoi leggere. I dati sono vostri: si scaricano anche col Team fermo." }),
    h("div", { class: "tm-azioni tm-azioni-sinistra" },
      h("button", { type: "button", class: "tm-bottone-leggero", testo: "Esporta tutto", onclick: esportaTutto }),
      h("a", { class: "tm-bottone-leggero", href: "#resoconto", testo: "Resoconti dei mesi" })));
})();
