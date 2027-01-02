// Jack in diretta su tutti i dispositivi, come Claude (app/diretta.py). Scrivi dal telefono e qui, con Jack aperto,
// compaiono subito il tuo messaggio, i passaggi («Cerco sul web…») e la risposta mentre Jack la scrive, senza
// ricaricare la pagina. Anche l'elenco delle chat si aggiorna da solo (chat nuove, titoli, chat eliminate o rinominate).
//
// La pagina tiene aperta una connessione /api/diretta (eventi dal server). Per non tenere sveglio il server a vuoto si
// chiude quando la pagina resta nascosta (30 s) o nessuno la tocca per 30 minuti, e si riapre al primo tocco o tornando
// sulla pagina: appena ricollegata si rimette in pari (risposta in corso, messaggi arrivati, elenco).
// Prima la chat si aggiornava solo riaprendola, e a meta' risposta si vedeva «Sto pensando» senza il testo.
(() => {
  const PAGINA = (window.crypto?.randomUUID?.() || `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`).slice(0, 36);
  window.JACK_PAGINA = PAGINA; // va con ogni invio: questa pagina riceve la sua risposta dall'invio, non da qui
  if (!window.EventSource) return; // browser vecchissimo: resta come prima (si aggiorna riaprendo la chat)

  const RIPOSO = 30 * 60000; // senza tocchi per 30 minuti la connessione si chiude
  const NASCOSTA = 30000; // pagina nascosta da 30 s: si chiude
  let fonte = null;
  let collegata = false;
  let giaCollegata = false;
  let tentativi = 0;
  let riprova = null;
  let ultimaMossa = Date.now();
  let nascostaDal = 0;
  let timerNascosta = null;
  let seguita = null; // la risposta che questa pagina sta mostrando in diretta
  let recenti = []; // pezzi arrivati prima di cominciare a seguire (mentre si chiedeva l'istantanea)
  let sfuggita = null; // un inizio, o una fine, arrivati mentre si chiedeva al server se in questa chat Jack sta rispondendo
  // Piu' chat aperte insieme (finestre.js): la connessione e' una sola, della pagina che contiene i riquadri, e gli eventi li
  // passa lei. Dove il collegamento e' quello vecchio (HTTP/1.1: Jack in locale, certe reti di uffici) il browser ne tiene al
  // massimo sei per volta: una a testa le occupava quasi tutte.
  const figli = new Set();
  const madre = (() => { try { return (RIQUADRO && window.parent.Diretta) || null; } catch { return null; } })();

  function apri() {
    clearTimeout(riprova);
    riprova = null;
    if (madre || fonte || document.hidden || Date.now() - ultimaMossa > RIPOSO) return;
    const f = new EventSource(`/api/diretta?pagina=${encodeURIComponent(PAGINA)}`);
    fonte = f;
    f.onmessage = (m) => {
      let e;
      try { e = JSON.parse(m.data); } catch { return; }
      tuttiQui(e);
      for (const f of figli) {
        if (f.finestra.closed) figli.delete(f);
        else f.arriva(e);
      }
    };
    f.onerror = () => {
      collegata = false;
      if (f.readyState !== EventSource.CLOSED || fonte !== f) return; // si ricollega da solo (rete caduta un attimo)
      // Rifiutata (server che si aggiorna, uscita dall'account): si riprova con calma, sempre piu' di rado.
      fonte = null;
      tentativi++;
      riprova = setTimeout(apri, Math.min(60000, 2000 * 2 ** Math.min(tentativi, 5)));
    };
  }

  function tuttiQui(e) {
    try { gestisci(e); } catch (err) { console.warn("diretta:", err); }
  }

  function chiudi() {
    fonte?.close();
    fonte = null;
    collegata = false;
  }

  function mossa() {
    if (madre) { madre.mossa(); return; }
    ultimaMossa = Date.now();
    if (!fonte && !riprova) apri();
  }
  for (const tipo of ["pointerdown", "keydown", "wheel", "touchstart", "focus"]) {
    window.addEventListener(tipo, mossa, { passive: true, capture: true });
  }
  window.addEventListener("pointermove", () => { if (!fonte) mossa(); else ultimaMossa = Date.now(); }, { passive: true });
  setInterval(() => { if (fonte && Date.now() - ultimaMossa > RIPOSO) chiudi(); }, 60000);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      nascostaDal = Date.now();
      clearTimeout(timerNascosta);
      timerNascosta = setTimeout(chiudi, NASCOSTA);
      return;
    }
    clearTimeout(timerNascosta);
    // Rimasta nascosta a lungo (telefono in tasca): la connessione puo' essere morta senza saperlo. Si rifa'.
    if (nascostaDal && Date.now() - nascostaDal > NASCOSTA - 5000) chiudi();
    nascostaDal = 0;
    mossa();
  });
  // Passando a un'altra pagina il browser puo' tenere da parte questa, per «Indietro», e con lei la connessione: dove ce ne
  // sono solo sei, passando in fretta fra Chat, Code e Team si riempivano e la pagina dopo restava ad aspettare.
  window.addEventListener("pagehide", chiudi);
  window.addEventListener("pageshow", (e) => { if (e.persisted) { chiudi(); mossa(); } });

  // --- Eventi -------------------------------------------------------------------------------------------------

  let elencoTimer = null;
  function elencoPresto(ritardo = 350) {
    clearTimeout(elencoTimer);
    elencoTimer = setTimeout(async () => {
      if (typeof ricaricaElenco !== "function") return;
      await ricaricaElenco(true);
      // La chat aperta qui e' stata eliminata da un altro dispositivo: si passa a un'altra.
      const id = conversazioneAttivaId;
      if (id && !inviandoOra && !conversazioni.some((c) => c.id === id)) apriLaPrimaDisponibile();
    }, ritardo);
  }

  function gestisci(e) {
    window.StatoChat?.arriva(e); // il segno nel menu: al lavoro, finita, tocca a te
    if (madre && inviandoOra && chatSeguita !== e.c && e.c === conversazioneAttivaId && !["fine", "attesa-chiusa", "opera", "corretta"].includes(e.t)) return; // la risposta che questa pagina sta gia' ricevendo
    switch (e.t) {
      case "pronto": return suPronto(e);
      case "inizio": return suInizio(e);
      case "testo": case "reset": case "stato": case "schermo": return suPezzo(e);
      case "file-pc": case "comando-pc": case "anteprima": case "editor": case "sezione": case "attivita": return suPannello(e);
      case "fine": return suFine(e);
      case "corretta": return suCorretta(e); // Jack ha riletto una sua risposta e c'era un errore
      case "elenco": return elencoPresto();
      case "risveglio": window.dispatchEvent(new Event("jack-attivita")); return risvegliaJack(e.c); // un programma in sottofondo e' finito (veglia.py)
      case "attesa": return window.Attese?.arriva(e); // Jack ha bisogno di te: un permesso, il PIN, una scelta (attese.js)
      case "attesa-chiusa": return window.Attese?.chiusa(e);
      case "opera": return window.JackOpera?.arriva(e); // un sito o un'app: finito, cambiato, o qualcuno ha prenotato (opera.js)
    }
  }

  function suPronto(e) {
    const prima = giaCollegata;
    giaCollegata = collegata = true;
    tentativi = 0;
    const inCorso = Array.isArray(e.in_corso) ? e.in_corso : [];
    // La risposta seguita e' finita mentre la connessione mancava: si chiude subito, senza aspettare il controllo.
    if (seguita && !inCorso.includes(seguita.conv)) finisci(seguita);
    window.Attese?.inAttesa(e.attese);
    if (!prima) return; // all'apertura della pagina ci pensa chat-avvio.js
    elencoPresto(0);
    const c = conversazioneAttivaId;
    if (!c || inviandoOra) return;
    if (inCorso.includes(c)) seguiRispostaInCorso(c);
    else aggiornaSeCambiata(c);
  }

  function suInizio(e) {
    recenti = recenti.filter((x) => x.c !== e.c);
    elencoPresto();
    if (siStaChiedendo(e)) { sfuggita = e; return; }
    if (e.c !== conversazioneAttivaId || seguita?.conv === e.c || inviandoOra || chatSeguita === e.c) return;
    comincia(e);
  }

  // Chat appena aperta, e dal telefono parte una domanda: il server aveva gia' detto «qui non sta rispondendo», e l'inizio arrivava mentre la pagina
  // aspettava quel no. Si perdeva, e la risposta compariva solo al pezzo dopo (una prova rossa ogni tanto, 2/1/2027).
  function siStaChiedendo(e) {
    return e.c === conversazioneAttivaId && chatSeguita === e.c && !inviandoOra && (seguita?.conv !== e.c || seguita.finita);
  }

  function riprendi(conv) {
    const e = sfuggita;
    sfuggita = null;
    if (!e || e.c !== conv || conv !== conversazioneAttivaId || inviandoOra || chatSeguita === conv) return;
    if (e.t === "fine") aggiornaSeCambiata(conv);
    else comincia(e);
  }

  function comincia(e) {
    window.JackLimite.togliRigaInAttesa();
    if (Number.isInteger(e.da)) {
      // Un messaggio riscritto dall'altro dispositivo: da li' in poi la chat riparte.
      for (const r of messaggiEl.querySelectorAll(".riga[data-indice]")) if (Number(r.dataset.indice) >= e.da) r.remove();
      numMessaggi = Math.min(numMessaggi, e.da);
    }
    seguiRispostaInCorso(e.c, undefined,
      { in_corso: true, testo: e.u || "", parziale: "", g: 0, n: 0, passi: [], privata: !("u" in e) });
  }

  function suPezzo(e) {
    if (seguita && seguita.conv === e.c && sfuggita?.c !== e.c) {
      if (seguita.riallinea) seguita.inCoda.push(e);
      else applica(seguita, e);
      return;
    }
    const adesso = Date.now();
    recenti.push({ ...e, quando: adesso });
    recenti = recenti.filter((x) => adesso - x.quando < 15000).slice(-400);
    // Una risposta nella chat aperta qui che non si sta seguendo (connessione arrivata a meta'): si comincia.
    if (e.c === conversazioneAttivaId && !inviandoOra && chatSeguita !== e.c) seguiRispostaInCorso(e.c);
  }

  // Il pannello di Jack Code: gli stessi avvisi che dal suo invio ha gia' la pagina che ha scritto (chat-invio.js).
  function suPannello(e) {
    if (e.c !== conversazioneAttivaId || (inviandoOra && chatSeguita !== e.c)) return;
    if (chatSeguita !== e.c) seguiRispostaInCorso(e.c);
    window.dispatchEvent(new CustomEvent("jack-" + e.t, { detail: e.d }));
  }

  function suFine(e) {
    recenti = recenti.filter((x) => x.c !== e.c);
    elencoPresto();
    // Il titolo di una chat nuova si scrive dopo la risposta: arriva da solo nell'elenco.
    if (!conversazioni.find((c) => c.id === e.c)?.title) { elencoPresto(3000); setTimeout(() => elencoPresto(0), 9000); }
    if (siStaChiedendo(e)) { sfuggita = e; return; }
    if (seguita?.conv === e.c) return finisci(seguita);
    // Cambiata senza che la si seguisse (Stop salvato dopo, risposta finita mentre la pagina era altrove).
    if (e.c === conversazioneAttivaId && !inviandoOra && chatSeguita !== e.c) aggiornaSeCambiata(e.c);
  }

  // Una risposta gia' a schermo riletta e corretta (app/rilettura.py): cambia solo lei, e quello che stai leggendo resta fermo.
  // e.zitta: solo qualche parola scritta meglio (app/bozze.py), poco dopo la fine: si aspetta che la pagina abbia finito con quella risposta, e non si dice niente.
  async function suCorretta(e) {
    if (e.c !== conversazioneAttivaId) return;
    if (e.zitta && (inviandoOra || chatSeguita === e.c)) { setTimeout(() => suCorretta(e), 1500); return; }
    const r = await api(`/api/conversations/${e.c}/messages`);
    const msgs = (r.ok && (await r.json()).messages) || [];
    const m = msgs[e.i];
    const riga = messaggiEl.querySelector(`.riga.jack[data-indice="${e.i}"]`);
    if (e.c !== conversazioneAttivaId || m?.role !== "assistant" || !riga) return;
    const scelto = window.getSelection();
    if (scelto && !scelto.isCollapsed && riga.contains(scelto.anchorNode)) { setTimeout(() => suCorretta(e), 5000); return; } // la stai copiando
    if (!inviandoOra) salvaMessaggiInCache(e.c, msgs);
    const x = m.extra || {};
    const cambia = () => {
      aggiungiMessaggio("assistant", m.content, e.i, x.passi, x.fonti, m.created_at, x.ai, x.ricevute, { tempi: x.tempi, secondi: x.pensato, posto: riga });
      if (!inviandoOra) aggiornaPulsantiRigenera();
    };
    if (riga.getBoundingClientRect().top >= messaggiEl.getBoundingClientRect().top) {
      conScivolo(cambia);
      Fondo.accompagna();
      return;
    }
    // L'inizio e' piu' su, fuori dallo schermo: niente si sposta, e una riga dice dove guardare.
    const sotto = messaggiEl.scrollHeight - messaggiEl.scrollTop;
    cambia();
    messaggiEl.scrollTop = messaggiEl.scrollHeight - sotto;
    Fondo.qui();
    if (!e.zitta) avviso("Ho ricontrollato e corretto una risposta: in cima c'è scritto che cosa è cambiato.", 7000);
  }

  // La chat mostrata qui non e' piu' quella salvata (sono arrivati messaggi mentre la pagina non ascoltava).
  async function aggiornaSeCambiata(conv) {
    const r = await api(`/api/conversations/${conv}/messages`);
    if (!r.ok || conv !== conversazioneAttivaId || inviandoOra || chatSeguita === conv) return;
    const dati = await r.json();
    const msgs = dati.messages || [];
    const ultima = Array.from(messaggiEl.querySelectorAll(".riga[data-indice]")).pop();
    const uguale = msgs.length === numMessaggi && (!msgs.length || Number(ultima?.dataset.indice) === msgs.length - 1);
    if (uguale) return;
    apriConversazione(conv);
    window.dispatchEvent(new Event("jack-seguita")); // e il pannello di Jack Code si rimette in pari
  }

  // --- La risposta seguita in diretta (la usa seguiRispostaInCorso in chat-invio.js) ---------------------------

  function nuovaVista() {
    return { riga: null, div: null, testo: "", mostrato: 0, pronto: false };
  }

  const scrivi = (h, pezzo) => arrivaTesto(h.vista, h.riga, pezzo);
  const ricomincia = (h) => ricominciaRisposta(h.vista, h.riga);

  function applica(h, e) {
    if (e.t === "stato") {
      aggiungiPassoPensiero(h.riga, e.d);
    } else if (e.t === "schermo") {
      window.SchermoVivo?.apri(h.riga, e.d); // Jack usa un PC: sul telefono si vede dal vivo
    } else if (e.t === "reset") {
      if (e.g <= h.g) return; // gia' compreso nell'istantanea
      h.g = e.g;
      h.n = 0;
      ricomincia(h);
    } else if (e.t === "testo") {
      if (e.g < h.g || (e.g === h.g && e.n < h.n)) return; // gia' scritto
      if (e.g > h.g || e.n > h.n) return riallinea(h); // ne manca un pezzo: si riprende tutto il testo
      h.n++;
      scrivi(h, e.d);
    }
  }

  async function riallinea(h) {
    if (h.riallinea) return;
    h.riallinea = true;
    try {
      const r = await fetch(`/api/chat/in-corso?conv=${encodeURIComponent(h.conv)}`);
      const s = r.ok ? await r.json() : null;
      if (s?.in_corso && !s.privata && seguita === h) {
        h.g = s.g || 0;
        h.n = s.n || 0;
        riparti(h, s.parziale || "");
      }
    } catch { /* si riprova al prossimo pezzo */ }
    h.riallinea = false;
    const coda = h.inCoda.splice(0);
    if (seguita === h) for (const e of coda) applica(h, e);
  }

  // Il testo com'e' adesso sul server. Se quello a schermo ne e' l'inizio (quasi sempre) si aggiunge solo il resto.
  function riparti(h, parziale) {
    if (h.vista.riga && h.vista.testo && parziale.startsWith(h.vista.testo)) {
      const resto = parziale.slice(h.vista.testo.length);
      if (resto) scrivi(h, resto);
      return;
    }
    if (h.vista.riga) ricomincia(h);
    else h.vista.testo = ""; // arrivato ma non ancora mostrato: e' gia' in «parziale»
    if (!parziale) return;
    scrivi(h, parziale);
    h.vista.forza = true; // quello che era gia' scritto si vede subito tutto: a flusso esce solo il nuovo
  }

  function finisci(h) {
    h.finita = true;
    for (const ok of h.attese.splice(0)) ok(true);
  }

  // La risposta finita prende il posto di quella in arrivo, senza ridisegnare la chat (niente scatti). Se lo schermo
  // non combacia con la chat salvata, false: chi chiama la ricarica intera.
  async function concludi(h) {
    const r = await api(`/api/conversations/${h.conv}/messages`);
    if (!r.ok || h.conv !== conversazioneAttivaId || inviandoOra) return false;
    const dati = await r.json();
    await finisciDiScrivere(h.vista); // il testo che esce a flusso arriva in fondo prima di diventare definitivo
    if (h.conv !== conversazioneAttivaId || inviandoOra) return false;
    const msgs = dati.messages || [];
    const n = msgs.length;
    const ultimo = msgs[n - 1];
    const domanda = msgs[n - 2];
    const righe = Array.from(messaggiEl.querySelectorAll(".riga[data-indice]"));
    const rigaUtente = righe[righe.length - 1];
    const primaDi = righe[righe.length - 2];
    const combacia = ultimo?.role === "assistant" && domanda?.role === "user" && rigaUtente?.classList.contains("utente")
      && Number(rigaUtente.dataset.indice) === n - 2 && (rigaUtente._testoCompleto || "").trim() === String(domanda.content || "").trim()
      && (n === 2 ? !primaDi : Number(primaDi?.dataset.indice) === n - 3);
    if (!combacia) return false;
    const x = ultimo.extra || {};
    risolviRisposta(h.vista, h.riga, ultimo.content, n - 1, x.passi, x.fonti, ultimo.created_at, x.ai, x.ricevute);
    numMessaggi = n;
    salvaMessaggiInCache(h.conv, msgs);
    return true;
  }

  // stato: la risposta in corso come la da' /api/chat/in-corso (o l'evento «inizio»); rigaCaricamento: «Sto pensando».
  // vista: il testo che questa pagina stava gia' mostrando (connessione caduta a meta' risposta): si continua da li'.
  function segui(conv, stato, rigaCaricamento, vista) {
    const h = {
      conv, riga: rigaCaricamento, g: stato.g || 0, n: stato.n || 0, vista: vista || nuovaVista(),
      finita: false, attese: [], riallinea: false, inCoda: [],
    };
    if (!stato.privata) {
      const fatti = contoPensiero(rigaCaricamento).passi;
      for (const p of stato.passi || []) if (!fatti.includes(p)) aggiungiPassoPensiero(rigaCaricamento, p);
      if (stato.schermo && !rigaCaricamento._pensiero?.schermo) window.SchermoVivo?.apri(rigaCaricamento, stato.schermo);
      riparti(h, stato.parziale || "");
    }
    seguita = h;
    if (sfuggita?.c === conv && sfuggita.t === "fine") finisci(h); // finita mentre il server diceva «sta rispondendo»
    sfuggita = null;
    // Pezzi arrivati mentre si chiedeva a che punto era la risposta: si tengono quelli che mancano.
    const prima = recenti.filter((x) => x.c === conv);
    recenti = recenti.filter((x) => x.c !== conv);
    for (const e of prima) applica(h, e);
    return {
      inDiretta: () => (madre ? madre.collegata() : collegata),
      // true appena la risposta e' finita, false se passano ms senza notizie (allora si controlla col server)
      aspetta: (ms) => new Promise((ok) => {
        if (h.finita) return ok(true);
        const t = setTimeout(() => { h.attese = h.attese.filter((f) => f !== fatto); ok(false); }, ms);
        const fatto = () => { clearTimeout(t); ok(true); };
        h.attese.push(fatto);
      }),
      concludi: () => concludi(h),
      chiudi: () => {
        finisci(h); // chi aspettava riparte adesso
        if (seguita === h) seguita = null;
        if (h.vista.riga && !h.vista.riga._definitiva) h.vista.riga.remove();
      },
    };
  }

  window.Diretta = { segui, riprendi, mossa, figli, collegata: () => collegata };
  if (madre) {
    const io = { finestra: window, arriva: tuttiQui };
    giaCollegata = true;
    madre.figli.add(io);
    window.addEventListener("pagehide", () => madre.figli.delete(io));
  }
  apri();
})();
