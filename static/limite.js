/* Finito il limite ci si ferma, e si riparte da soli (app/riparte.py). Qui c'e' quello che si vede nella chat:
   - la scheda sopra la casella: quale limite, quando riparte e, se hai scritto qualcosa, «Rispondimi appena riparte». Chi ha un piano
     e non vuole aspettare paga dal credito (credito.py): «Continua subito», o «Finiscilo adesso» se in questa chat c'e' un lavoro fermo
     a meta'. A chi ha appena chiesto un sito o un'app, senza abbastanza credito, la scheda dice quanto costa;
   - il messaggio che aspetta la risposta, con «Annulla»: testo e allegati tornano nella casella;
   - la risposta non riuscita, con «Riprova».
   Hanno tutte la stessa forma (.scheda-jack, sistema.css). I conti dell'uso li porta uso.js. */
window.JackLimite = (() => {
  const crea = (tag, classe, testo) => {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (testo) n.textContent = testo;
    return n;
  };
  function tasto(testo, azione, classe = "") {
    const b = crea("button", `scheda-tasto ${classe}`.trim(), testo);
    b.type = "button";
    b.addEventListener("click", () => azione(b));
    return b;
  }
  function scheda(davanti, titolo, sotto, ...tasti) {
    const el = crea("div", "scheda-jack"), testo = crea("span", "scheda-testo", titolo ? "" : sotto);
    if (titolo) testo.append(crea("strong", "", titolo), crea("small", "", sotto));
    el.append(davanti, testo, ...tasti);
    return el;
  }

  // ---- quando riparte, nella lingua e nell'ora di chi guarda (le usa anche uso.js)
  const lingua = () => window.LOCALE_APP || "it-IT";
  const traGiorni = (d) => Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 86400000);
  // Lo scrive il browser nella lingua dell'app; se quella lingua non la sa, meglio niente che in inglese.
  function traQuanto(ts) {
    const minuti = Math.ceil((ts - Date.now()) / 60000);
    if (!(minuti >= 1) || !Intl.RelativeTimeFormat.supportedLocalesOf(lingua()).length) return "";
    const [n, unita] = minuti < 60 ? [minuti, "minute"] : minuti < 1440 ? [Math.round(minuti / 60), "hour"] : [traGiorni(ts), "day"];
    return new Intl.RelativeTimeFormat(lingua()).format(n, unita);
  }
  function tornaAZero(ts) {
    const ora = new Date(ts).toLocaleTimeString(lingua(), { hour: "2-digit", minute: "2-digit" });
    return traGiorni(ts) < 1 ? `Torna a zero alle ${ora}` : `Torna a zero domani alle ${ora}`;
  }
  function riparte(ts) {
    const d = new Date(ts);
    if (ts <= Date.now()) return "Riparte a breve";
    if (traGiorni(ts) > 1) return "Riparte lunedì"; // piu' lontana di domani c'e' solo la settimana
    return d.getHours() + d.getMinutes() === 0 ? "Riparte a mezzanotte" : tornaAZero(ts);
  }

  // ---- la scheda sopra la casella
  const FINITO = { giorno: "Hai finito l'uso di oggi", ore: "Hai finito l'uso di queste ore", settimana: "Hai finito l'uso di questa settimana" };
  const casella = document.querySelector(".barra-inferiore");
  let fermo = null; // { quale, ts }
  let piano = "";
  let mia = null, timer = 0;
  let continua = null; // { prezzo, lavori }: quanto costa non aspettare. Lo dice il server; null = non si puo'
  let chiesto = null;  // { prezzo, manca, testo }: il lavoro appena chiesto, che col credito si puo' fare lo stesso
  let chat = null;     // quella per cui e' disegnata la scheda
  let comunque = false; // «Rispondimi appena riparte» anche per quello

  const euro = (c) => window.JackOpera.E(c);
  const inviaTesto = () => { if (inputEl.value.trim()) formEl.requestSubmit(); };
  // Il lavoro fermo di questa chat: gli altri si finiscono dalla loro.
  const lavoroFermo = () => continua?.lavori.find((l) => l.conv === conversazioneAttivaId);
  function spiegaLavoro(l) {
    if (l.parti < 2) return `${l.titolo}: è a metà.`;
    return `${l.titolo}: fatte ${l.parti - l.mancano.length} parti su ${l.parti}. Mancano: ${l.mancano.join(", ")}.`;
  }

  // Si paga dal credito. Se non basta si apre «Aggiungi credito» e poi si riprova da soli: pagando davvero si passa dalla pagina di
  // Stripe, e al ritorno ci pensa tornato(), con quello che stavi scrivendo di nuovo nella casella.
  async function compra(url, dopo, lavoro, bottone) {
    if (bottone) inCorso(bottone);
    const r = await api(url, { json: {} }), d = await r.json().catch(() => ({}));
    if (bottone?.isConnected) inCorso(bottone, false);
    if (d.manca) return ricarica(d.manca, lavoro, () => compra(url, dopo, lavoro));
    if (!r.ok) { window.JackUso?.presto(0); return avviso(d.error || "Non è andata: riprova.", 6000); }
    window.JackCredito?.rileggi();
    dopo();
  }
  function ricarica(manca, lavoro, poi) {
    window.JackCredito.aggiungi({ manca, lavoro, poi, conv: conversazioneAttivaId || "", prima: () => {
      try { if (inputEl.value.trim()) sessionStorage.setItem("jack-bozza", inputEl.value); } catch { /* il testo resta solo qui */ }
    } });
  }
  function continuaSubito(bottone) {
    compra("/api/credito/continua", () => {
      libera();
      avviso("Fatto: puoi continuare.");
      inviaTesto();
    }, "continua", bottone);
  }
  function finisciAdesso(id, bottone) {
    compra(`/api/lavori/${id}/finisci`, () => {
      if (continua) continua.lavori = continua.lavori.filter((l) => l.id !== id);
      disegna();
      window.JackLavori?.aggiorna();
      avviso("Fatto: lo finisco adesso. Se non ci riesco non lo paghi.", 6000);
    }, `finisci-${id}`, bottone);
  }
  function libera() { // il limite non ferma piu': chi aspettava ha la risposta
    fermo = continua = chiesto = null;
    disegna();
    sveglia(0);
    window.JackUso?.presto();
  }
  // Tornati da Stripe col credito arrivato (credito.js).
  function tornato(lavoro) {
    if (lavoro === "continua") continuaSubito();
    else if (lavoro === "scrivi") inviaTesto();
    else finisciAdesso(lavoro.slice(8));
  }

  function disegna() {
    clearTimeout(timer);
    const vecchia = mia;
    mia = null;
    chat = conversazioneAttivaId;
    if (fermo && fermo.ts <= Date.now()) fermo = null;
    if (fermo) {
      const uso = window.JackUso, tra = traQuanto(fermo.ts); // uso.js non c'e' nei riquadri accanto (finestre.js): li' basta il disegno fermo
      const paga = !!window.JackCredito, l = paga && lavoroFermo(), negozio = !!window.dalNegozio?.(); // dall'app del Play Store si usa il credito che c'e', non si compra
      const basta = (prezzo) => window.JackCredito.basta(prezzo);
      mia = scheda(uso ? uso.piccola() : orbitaFerma(), FINITO[fermo.quale] || FINITO.giorno, "");
      mia.querySelector("small").append(crea("i", "", riparte(fermo.ts)), tra && crea("i", "limite-tra", ` · ${tra}`));
      const dice = (testo) => mia.querySelector(".scheda-testo").append(crea("small", "limite-dice", testo));
      const compro = (testo, azione) => { mia.classList.add("compra"); mia.append(tasto(testo, azione, "pieno")); };
      if (chiesto && paga && !negozio) {
        dice("Questo lavoro lo puoi avere subito, col credito. Lo paghi solo se ti piace.");
        compro(`Fallo adesso · ${euro(chiesto.prezzo)}`, () => ricarica(chiesto.manca, "scrivi", inviaTesto));
      } else if (l && basta(l.prezzo)) {
        dice(spiegaLavoro(l));
        compro(`Finiscilo adesso · ${euro(l.prezzo)}`, (b) => finisciAdesso(l.id, b));
      } else if (paga && continua && basta(continua.prezzo)) compro(`Continua subito · ${euro(continua.prezzo)}`, continuaSubito);
      const vende = mia.classList.contains("compra");
      if (vende && continua?.dal_team) dice("Lo paghi tu, col tuo credito: non tocca quello del Team.");
      if (!APP_CODE) mia.append(tasto("Rispondimi appena riparte", () => { comunque = !!chiesto; chiesto = null; formEl.requestSubmit(); comunque = false; }, `${vende ? "" : "pieno "}limite-aspetta`));
      if (piano !== "max" && !vende && !negozio) mia.append(tasto("Vedi i piani", () => window.apriImpostazioni?.("abbonamento"), "limite-piani"));
      mia.classList.add("limite");
      mia.setAttribute("role", "status");
      uso?.segna(mia, 1);
      timer = setTimeout(() => { disegna(); uso?.presto(); }, fermo.ts - Date.now() + 1000);
    }
    if (vecchia && mia) vecchia.replaceWith(mia);
    else if (mia) { mia.classList.add("entra"); casella.prepend(mia); }
    else vecchia?.remove();
  }
  // I conti appena letti (uso.js). Se il limite non c'e' piu' (e' ripartito, o hai cambiato piano) chi aspettava ha la risposta subito.
  function aggiorna(crediti, suoPiano) {
    const f = crediti?.fermo, prima = fermo, comeEra = JSON.stringify(continua);
    piano = suoPiano || "";
    fermo = f ? { quale: f.quale, ts: f.riparte_ts * 1000 } : null;
    continua = (fermo && crediti.continua) || null;
    if (!fermo) chiesto = null;
    if (prima?.ts !== fermo?.ts || !!fermo !== !!mia || comeEra !== JSON.stringify(continua)) disegna();
    if (prima && !fermo) sveglia(0);
  }
  // Il server ha appena detto di no (429): dice lui quale limite e quando riparte.
  function mostra(d) {
    if (d.riparte_ts) fermo = { quale: d.quale, ts: d.riparte_ts * 1000 };
    chiesto = d.lavoro ? { ...d.lavoro, testo: inputEl.value.trim() } : null;
    disegna();
    window.JackUso?.presto();
  }

  inputEl.addEventListener("input", () => { // ha cambiato richiesta: il prezzo era per quella di prima
    if (chiesto && inputEl.value.trim() !== chiesto.testo) { chiesto = null; disegna(); }
  });
  addEventListener("DOMContentLoaded", () => { if (fermo) disegna(); }); // i prezzi li scrive credito.js, che si carica dopo
  // Cambiata chat: il lavoro fermo e' di un'altra.
  new MutationObserver(() => {
    if (conversazioneAttivaId === chat || !fermo) return;
    chiesto = null;
    disegna();
  }).observe(document.getElementById("messaggi"), { childList: true });

  // ---- il messaggio che aspetta (messages.extra.attesa): la riga sotto l'ultimo messaggio
  const ORBITA = '<svg class="scheda-orbita" viewBox="0 0 40 28" aria-hidden="true"><path d="M36.4 6.8A18 8.6 -24 1 0 37 7.6"/><circle cx="20" cy="14" r="2.6"/><circle cx="35.6" cy="6.4" r="3.4"/></svg>';
  const orbitaFerma = () => {
    const c = crea("div");
    c.innerHTML = ORBITA;
    return c.firstChild;
  };
  let inCoda = null; // { conv, ts, perche } di quella a schermo
  let timerSveglia = 0;
  function rigaInAttesa(conv, attesa) {
    const pieno = attesa.perche === "pieno", riga = crea("div", "riga riga-nota riga-attesa");
    riga.dataset.perche = attesa.perche;
    riga.append(scheda(orbitaFerma(), pieno ? "Ora c'è molta richiesta" : "Ti rispondo appena riparte",
      pieno ? "Ti rispondo appena si libera un posto." : riparte(attesa.ts * 1000), tasto("Annulla", (b) => annulla(conv, b))));
    inCoda = { conv, ts: attesa.ts * 1000, perche: attesa.perche };
    if (!pieno) sveglia(inCoda.ts);
    return riga;
  }
  const togliRigaInAttesa = () => document.querySelector("#messaggi .riga-attesa")?.remove();

  // Riparte il limite con questa chat davanti: si risponde subito, senza aspettare il giro del server (ne' tutti insieme).
  function sveglia(ts) {
    clearTimeout(timerSveglia);
    timerSveglia = setTimeout(riparti, ts > Date.now() ? ts - Date.now() + 2000 + 15000 * Math.random() : 600);
  }
  async function riparti() {
    const c = inCoda;
    if (!c || c.perche === "pieno" || c.conv !== conversazioneAttivaId || document.hidden || inviandoOra || !document.querySelector("#messaggi .riga-attesa")) return;
    const r = await api("/api/chat/riparti", { json: { conv_id: c.conv } });
    if (r.ok && (await r.json()).ok) setTimeout(() => { if (c.conv === conversazioneAttivaId && !inviandoOra) seguiRispostaInCorso(c.conv); }, 900);
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden && inCoda && inCoda.ts <= Date.now()) sveglia(0); });

  async function annulla(conv, bottone) {
    inCorso(bottone);
    const r = await api("/api/chat/annulla-attesa", { json: { conv_id: conv } });
    if (!r.ok) {
      inCorso(bottone, false);
      return avviso(await erroreDa(r));
    }
    const d = await r.json();
    if (conv !== conversazioneAttivaId) return;
    if (d.tolto) {
      inputEl.value = [d.testo, inputEl.value.trim()].filter(Boolean).join("\n");
      ridimensionaInputMessaggio();
      if (d.allegati.length) rimettiAllegati(d.allegati);
    }
    if (d.chat_tolta) {
      conversazioni = conversazioni.filter((c) => c.id !== conv);
      conversazioneAttivaId = null;
      numMessaggi = 0;
      renderizzaConversazioni();
      await cambiaMessaggi(() => {});
    } else {
      await apriConversazione(conv, true); // tolto, o la risposta e' arrivata proprio adesso
    }
    if (!TASTIERA_TOUCH) inputEl.focus();
  }

  // ---- la risposta non riuscita, salvata nella chat dal server: «_Non sono riuscito a rispondere: il motivo._»
  function nonRiuscita(testo) {
    const motivo = /^_Non sono riuscito a rispondere: ([\s\S]+?)_$/.exec(String(testo || "").trim())?.[1];
    return motivo ? scheda(segno("attento"), "Non sono riuscito a rispondere", perBene(motivo)) : null;
  }

  // In un riquadro accanto i conti arrivano con l'account, e poi dalla pagina principale (JackFinestre.limite).
  if (document.documentElement.classList.contains("finestra")) addEventListener("jack-account", (e) => aggiorna(e.detail.crediti, e.detail.piano));

  return {
    aggiorna, mostra, rigaInAttesa, togliRigaInAttesa, nonRiuscita, scheda, tasto, traGiorni, traQuanto, tornaAZero,
    tornato, aspetta: () => (APP_CODE ? "" : comunque ? "comunque" : fermo ? "limite" : "pieno"),
  };
})();
