// Jack Team: il pagamento a fasce e il monte crediti (app/team_pagamenti.py), in Impostazioni.
// Lo vede solo chi si occupa dei soldi (soci, titolare, chi paga).
(() => {
  "use strict";
  const T = window.JackTeam;
  const { h, api, avviso, formatoData, formatoEuro } = T;
  const numero = (n) => Number(n || 0).toLocaleString(window.LOCALE_APP || "it-IT");
  // Frasi intere («{} al mese»), cosi' le altre lingue le traducono come un pezzo solo
  const prezzo = (euro, periodo) => (periodo === "anno" ? `${formatoEuro(euro)} all'anno` : `${formatoEuro(euro)} al mese`);
  const STATI = { trialing: "in prova, paga dal", active: "attivo, si rinnova il", past_due: "rinnovo non pagato" };

  // Ritorno dalla pagina di Stripe: si chiede al server com'e' andata, poi si pulisce l'indirizzo.
  const qs = new URLSearchParams(location.search);
  if (qs.get("pagamento")) {
    const sessione = qs.get("sessione");
    history.replaceState(null, "", location.pathname + location.hash);
    if (sessione) {
      api("/api/team/pagamento", { azione: "conferma", sessione }).then((r) => {
        avviso(r.tipo === "crediti" ? (r.pagato ? "Fatto: uso extra aggiunto al Team." : "Il pagamento non è andato a buon fine.")
          : (r.attivo ? "Fatto: il Team è attivo." : "Il pagamento non è andato a buon fine."), !(r.pagato || r.attivo));
        T.ricarica?.();
      }).catch((e) => avviso(e.message, true));
    } else if (qs.get("pagamento") === "annullato") avviso("Nessun pagamento fatto.");
  }

  const vaiA = async (corpo, bottone) => {
    if (bottone) bottone.disabled = true;
    try {
      const r = await api("/api/team/pagamento", corpo);
      if (r.url) { location.href = r.url; return; }
      avviso(r.testo || "Fatto", r.fatto === false);
      T.ricarica?.();
    } catch (e) { avviso(e.message, true); }
    if (bottone) bottone.disabled = false;
  };

  T.sezionePagamento = () => {
    const s = h("section", { class: "tm-sezione" }, h("h2", { testo: "Pagamento" }), h("div", { class: "tm-caricamento" }));
    api("/api/team/pagamento").then((d) => disegna(s, d)).catch((e) => s.replaceChildren(h("h2", { testo: "Pagamento" }), h("p", { class: "tm-muto", testo: e.message })));
    return s;
  };

  function disegna(s, d) {
    const ab = d.abbonamento && ["active", "trialing", "past_due"].includes(d.abbonamento.stato) ? d.abbonamento : null;
    const poiMese = ab && ab.periodo === "anno" && ab.programma && !ab.disdetto;  // ha chiesto di tornare al mese
    const parti = [h("h2", { testo: "Pagamento" })], negozio = !!window.dalNegozio?.(); // dall'app del Play Store si vede e si disdice, non si compra
    if (ab) {
      parti.push(h("p", {}, h("strong", { testo: `Fino a ${ab.persone} persone` }),
        h("span", { testo: " · " }), h("span", { testo: prezzo(ab.prezzo / 100, ab.periodo) }), h("span", { testo: " · " }),
        h("span", { class: ab.stato === "past_due" ? "tm-rosso" : "tm-muto", testo: ab.disdetto ? `disdetto, funziona fino al ${formatoData(ab.fine)}`
          : poiMese ? `anno pagato fino al ${formatoData(ab.fine)}, poi ogni mese`
          : `${STATI[ab.stato] || ab.stato}${ab.stato === "past_due" ? "" : " " + formatoData(ab.fine)}` })));
    } else {
      parti.push(h("p", { class: "tm-muto", testo: d.in_prova ? `Siete in prova gratuita fino al ${formatoData(d.prova_fino)}. Scegliete una fascia: si paga solo quando la prova finisce.`
        : "Scegliete una fascia per far funzionare il Team." }));
      if (negozio) parti.length = 0;
    }
    // Le fasce
    let periodo = ab?.periodo || "mese";
    const fasce = h("div", { class: "tm-fasce" });
    const disegnaFasce = () => fasce.replaceChildren(...d.fasce.map((f, i) => {
      const attuale = ab && ab.persone === f.persone && ab.periodo === periodo;
      const troppo = d.persone > f.persone;
      return h("div", { class: "tm-fascia-scelta" + (attuale ? " attuale" : "") + (f.persone === d.consigliata && !ab ? " consigliata" : "") },
        h("strong", { testo: `Fino a ${f.persone} persone` }),
        h("div", { class: "tm-fascia-prezzo", testo: prezzo((periodo === "anno" ? f.anno : f.mese) / 100, periodo) }),
        periodo === "anno" ? h("div", { class: "tm-muto tm-piccolo", testo: "1 mese gratis" }) : null,
        h("div", { class: "tm-muto tm-piccolo", testo: i ? `Ragionamento profondo in comune: ${String(+(f.monte / d.fasce[i - 1].monte).toFixed(1)).replace(".", ",")} volte la fascia sotto` : "Ragionamento profondo in comune per tutto il Team" }),
        attuale && poiMese ? h("button", { type: "button", class: "tm-bottone-leggero", testo: "Restate all'anno", onclick: (e) => scegli(f.persone, e.target) })
          : attuale ? h("span", { class: "tm-stato verde", testo: "La vostra" })
          : poiMese && periodo === "mese" && f.persone === (ab.poi_persone || ab.persone) ? h("span", { class: "tm-stato verde", testo: `Dal ${formatoData(ab.fine)}` })
          : f.in_vendita === false ? h("span", { class: "tm-muto tm-piccolo", testo: "Per ora non disponibile" })
          : h("button", { type: "button", class: "tm-bottone" + (ab ? "-leggero" : ""), disabled: troppo || !d.pagamenti_attivi ? "" : null,
            title: troppo ? `Siete in ${d.persone}` : "", testo: ab ? "Passa a questa" : "Scegli",
            onclick: (e) => scegli(f.persone, e.target) }));
    }));
    const interruttore = h("div", { class: "tm-schede" }, ["mese", "anno"].map((p) => h("button", { type: "button", class: "tm-scheda" + (p === periodo ? " attiva" : ""),
      testo: p === "mese" ? "Al mese" : "All'anno", onclick: (e) => {
        periodo = p;
        interruttore.querySelectorAll("button").forEach((b) => b.classList.toggle("attiva", b === e.target));
        disegnaFasce();
      } })));
    disegnaFasce();
    const accetto = h("input", { type: "checkbox" });
    async function scegli(persone, bottone) {
      if (!ab && !accetto.checked) return avviso("Per continuare accetta le condizioni del Team.", true);
      if (ab && !await chiediConferma({ frase: ab.persone === persone && ab.periodo === periodo ? `Restare all'anno? Il ${formatoData(ab.fine)} si rinnova per un altro anno.`
        : ab.periodo === "anno" && periodo === "mese" ? `Tornare a pagare ogni mese? L'anno che avete pagato resta fino al ${formatoData(ab.fine)}: da quel giorno pagate ogni mese. Adesso non pagate niente.`
        : ab.periodo === "mese" && periodo === "anno" ? "Passare all'anno? Pagate adesso l'anno, meno i giorni di questo mese che non avete ancora usato. L'anno parte da oggi."
        : `Passare alla fascia fino a ${persone} persone? Se costa di più, la differenza per i giorni che restano si paga subito.`, ok: "Conferma" })) return;
      // Due abbonamenti insieme no: il piano che paga da solo non si rinnova piu', e lo conferma prima di pagare.
      if (!ab && d.piano_suo && !await chiediConferma({ frase: `Hai già ${d.piano_suo.nome}, e due abbonamenti insieme non si possono avere. Se paghi il Team, ${d.piano_suo.nome} non si rinnova più: resta attivo fino al ${d.piano_suo.fino}, poi finisce.`, ok: "Passa a Jack Team" })) return;
      vaiA({ azione: "scegli", persone, periodo, accetto: accetto.checked, lascia_piano: !!d.piano_suo }, bottone);
    }
    if (!negozio) parti.push(interruttore, fasce);
    if (!d.pagamenti_attivi && !negozio) parti.push(h("p", { class: "tm-muto tm-piccolo", testo: "I pagamenti non sono ancora attivi." }));
    if (!ab) {
      if (!negozio) parti.push(h("label", { class: "tm-spunta" }, accetto, h("span", {}, h("span", { testo: "Accetto le " }),
        h("a", { href: "/condizioni-team", target: "_blank", rel: "noopener", testo: "condizioni del Team" }),
        h("span", { testo: " (per aziende e professionisti: nella pagina di pagamento potete mettere la partita IVA)." }))));
    } else {
      parti.push(h("div", { class: "tm-azioni tm-azioni-sinistra" },
        negozio ? null : h("button", { type: "button", class: "tm-bottone-leggero", testo: "Carta e fatture", onclick: (e) => vaiA({ azione: "portale" }, e.target) }),
        negozio && ab.disdetto ? null : h("button", { type: "button", class: "tm-bottone-leggero", testo: ab.disdetto ? "Riattiva" : "Disdici", onclick: async ({ target }) => {
          if (!ab.disdetto && !await chiediConferma({ frase: "Disdire? Il Team funziona fino alla fine del periodo pagato, poi avete 30 giorni per scaricare tutto.", ok: "Disdici", pericolo: true })) return;
          vaiA({ azione: "disdici", riattiva: ab.disdetto }, target);
        } })));
    }

    // Il monte in comune: si mostra in percentuale, mai in crediti (i numeri sono nelle condizioni del Team).
    const m = d.monte;
    const quota = m.settimana ? Math.min(100, Math.round((m.usati / m.settimana) * 100)) : 0;
    const parte = (n) => (m.settimana ? `${Math.round((n / m.settimana) * 100)}%` : "0%");
    parti.push(h("h2", { testo: "Uso del Team" }),
      h("p", { class: "tm-muto", testo: "Ognuno ha Jack con le funzioni di Plus, senza limite a ore. Quello che Jack usa si prende da una scorta in comune che riparte ogni lunedì. Chi ha un posto potenziato o un suo piano usa il suo." }),
      h("div", { class: "tm-monte", role: "progressbar", "aria-valuenow": String(quota), "aria-valuemin": "0", "aria-valuemax": "100" },
        h("div", { class: "tm-monte-pieno" + (quota >= 80 ? " quasi" : ""), style: `width:${quota}%` })),
      h("p", { class: "tm-piccolo", testo: `${quota}% usato questa settimana` + (m.extra ? " · più l'uso extra comprato" : "") }));
    if (d.uso_diviso?.persone) {
      // Senza nomi (niente classifiche dei dipendenti): quante persone, quanto la più attiva, e la tua parte.
      parti.push(h("details", {}, h("summary", { testo: "Com'è diviso" }),
        h("ul", {}, h("li", { testo: `Usato da ${d.uso_diviso.persone} ${d.uso_diviso.persone === 1 ? "persona" : "persone"} questa settimana` }),
          h("li", { testo: `Chi ne usa di più: ${parte(d.uso_diviso.piu_alto)}` }),
          h("li", { testo: `Tu: ${parte(m.mio || 0)}` }))));
    }
    // Il limite il server lo tiene in crediti: qui si sceglie in percentuale della scorta settimanale.
    const limite = h("input", { class: "tm-campo tm-campo-corto", type: "number", min: "0", max: "100", step: "5",
      value: String(m.settimana && m.limite_persona ? Math.min(100, Math.round((m.limite_persona / m.settimana) * 100)) : 0), "aria-label": "Limite per persona, in percentuale" });
    parti.push(h("div", { class: "tm-riga" }, h("span", { testo: "Al massimo per persona, a settimana (%)" }), limite,
      h("button", { type: "button", class: "tm-bottone-leggero", testo: "Salva", onclick: async () => {
        try { T.aggiorna((await api("/api/team", { azione: "impostazioni", impostazioni: { limite_persona: Math.round((Math.min(100, Math.max(0, Number(limite.value) || 0)) / 100) * (m.settimana || 0)) } })).team); avviso("Salvato"); }
        catch (e) { avviso(e.message, true); }
      } })), h("p", { class: "tm-muto tm-piccolo", testo: m.limite_scelto ? "0 = nessun limite." : "Se non lo cambiate, ognuno può usare al massimo un quarto della scorta. 0 = nessun limite." }));
    // Posti potenziati: 2,5 volte l'uso di Plus tutto suo, senza toccare la scorta.
    const pot = d.potenziato;
    if (pot && pot.membri && !negozio) {
      const prezzoPot = prezzo((ab?.periodo === "anno" ? pot.anno : pot.mese) / 100, ab?.periodo || "mese");
      parti.push(h("h2", { testo: "Posti potenziati" }),
        h("p", { class: "tm-muto", testo: `Per chi lavora tanto con Jack: 2,5 volte l'uso di Plus tutto suo, che non tocca la scorta del Team. ${prezzoPot} in più a posto.` }));
      if (ab?.stato !== "active") {
        parti.push(h("p", { class: "tm-muto tm-piccolo", testo: "Si possono dare quando il Team è attivo e pagato." }));
      } else {
        parti.push(h("div", { class: "tm-potenziati" }, pot.membri.map((p) => {
          const si = pot.scelti.includes(p.username);
          return h("div", { class: "tm-riga" }, h("span", { testo: p.nome || p.username }),
            si ? h("span", { class: "tm-stato verde", testo: "Potenziato" }) : null,
            h("button", { type: "button", class: "tm-bottone-leggero", testo: si ? "Togli" : "Dai il posto potenziato", onclick: async ({ target }) => {
              if (!await chiediConferma({ ok: si ? "Togli" : "Dai il posto potenziato", frase: si ? `Togliere il posto potenziato a ${p.nome || p.username}? I giorni non usati vengono scalati dal prossimo rinnovo.`
                : `Dare un posto potenziato a ${p.nome || p.username}? Costa ${prezzoPot} in più; la parte per i giorni che restano si paga adesso.` })) return;
              vaiA({ azione: "potenziato", persona: p.username, si: !si }, target);
            } }));
        })));
        const liberi = (pot.pagati || 0) - pot.scelti.length;
        if (liberi > 0) {
          parti.push(h("div", { class: "tm-riga" }, h("span", { class: "tm-muto", testo: liberi === 1 ? "1 posto potenziato pagato è libero (chi lo aveva è uscito dal Team)." : `${liberi} posti potenziati pagati sono liberi (chi li aveva è uscito dal Team).` }),
            h("button", { type: "button", class: "tm-bottone-leggero", testo: "Togli i posti liberi", onclick: async ({ target }) => {
              if (await chiediConferma({ frase: "Togliere i posti potenziati liberi? I giorni non usati vengono scalati dal prossimo rinnovo.", ok: "Togli i posti liberi" })) vaiA({ azione: "potenziato", persona: "", si: false }, target);
            } })));
        }
      }
    } else if (pot?.mio) {
      parti.push(h("p", { class: "tm-piccolo", testo: "Hai un posto potenziato: 2,5 volte l'uso di Plus tutto tuo." }));
    }
    if (ab && d.pagamenti_attivi && !negozio) {
      parti.push(h("div", { class: "tm-azioni tm-azioni-sinistra" }, d.pacchetti.map((p) => h("button", { type: "button", class: "tm-bottone-leggero",
        testo: `Uso extra · ${formatoEuro(p.euro)}`, onclick: async ({ target }) => {
          if (await chiediConferma({ frase: `Comprare uso extra per il Team a ${formatoEuro(p.euro)}? Non scade.`, ok: "Conferma" })) vaiA({ azione: "crediti", euro: p.euro, ok: true }, target);
        } }))));
    }
    s.replaceChildren(...parti);
  }
})();
