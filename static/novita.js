/* «Novità»: dopo un aggiornamento Jack fa un piccolo giro guidato. Illumina il punto preciso,
   apre quello che c'e' di nuovo e lo spiega. Ogni novità compare UNA volta sola: quelle viste
   sono ricordate sull'account (vale per PC, telefono e sito).
   A OGNI MODIFICA CHE SI VEDE: aggiungi un passo con un `id` NUOVO (frasi brevi, parole semplici)
   e togli quelli vecchi. Non riusare un id e non cambiarlo: ricomparirebbe.
   `dove` = cosa illuminare, `apri` = cosa mostrare prima, `chiudi` = come rimetterlo a posto. */
(() => {
  const $ = (s) => document.querySelector(s);
  // Le Impostazioni si aprono per il giro e si richiudono dopo.
  const apriSezione = (id) => () => { $("#btn-impostazioni")?.click(); setTimeout(() => $(`[data-sezione="${id}"]`)?.click(), 60); };
  const chiudiImpostazioni = () => $('[aria-label="Chiudi le impostazioni"]')?.click();
  // Il menu a scomparsa si apre il tempo di indicarne una voce (senza cambiare la scelta salvata).
  let menuAperto = false;
  const apriMenu = () => { const m = $("#sidebar"); if (m?.classList.contains("chiusa")) { m.classList.remove("chiusa"); menuAperto = true; } };
  const chiudiMenu = () => { if (menuAperto) $("#sidebar")?.classList.add("chiusa"); menuAperto = false; };
  const PASSI = [
    { id: "pensa-e-ricorda", dove: "#input-messaggio", titolo: "Jack pensa prima di rispondere, e ricorda meglio",
      testo: "Sulle domande difficili ora Jack ci pensa su prima di scrivere (vedi «Ci penso su…»), sempre gratis. Sui conti e sulle scelte un secondo modello risolve lo stesso problema per conto suo e alla fine le due soluzioni si confrontano: se non coincidono, Jack ricontrolla. E ritrova le chat passate per significato: se chiedi dell'abbonamento in palestra, si ricorda di quando gli hai detto che ti eri iscritto al fitness." },
    { id: "cervello-claude", dove: "#input-messaggio", titolo: "Un cervello più forte, quando serve",
      testo: "Jack ora può ragionare con Claude, uno dei modelli più bravi che ci siano, proprio dove fa la differenza: domande difficili, Jack Code e lavori lunghi in sottofondo. Ci pensa prima di risponderti e, se un problema resiste, glielo passa da solo. Si accende solo se aggiungi la chiave Anthropic (è a pagamento, con un tetto di spesa al mese): senza, Jack resta gratuito come prima." },
    { id: "ragiona-meglio", dove: "#input-messaggio", titolo: "Jack ragiona meglio",
      testo: "Sulle domande difficili (decisioni, conti, confronti) Jack ora controlla i fatti e fa i conti con gli strumenti invece di andare a memoria, e prima di risponderti un secondo modello rilegge la risposta. Se un passo va storto cerca un'altra strada da solo: lo vedi nel «Ragionamento» sopra la risposta." },
    { id: "lavori-in-sottofondo", dove: "#input-messaggio", titolo: "Lavori lunghi in sottofondo",
      testo: "Chiedi qualcosa di grosso, per esempio «fammi in sottofondo una ricerca completa sulle auto elettriche»: Jack ci lavora da solo, anche più cose insieme, e intanto puoi scrivergli d'altro. In alto vedi «Jack sta lavorando»: toccalo per seguire i passi o fermarlo. Quando finisce trovi il risultato nella chat e ti arriva una notifica." },
    { id: "grafica-rifinita", dove: "#form-invio", titolo: "Jack, più pulito",
      testo: "Un solo carattere in tutta l'app (anche nelle risposte: quello elegante si rimette in Impostazioni → Aspetto), la sfumatura solo sui tuoi messaggi, testi più leggibili, un logo nuovo (l'atomo con i suoi elettroni) e, sul telefono, suggerimenti in fila, la casella senza doppio bordo e il menu arrotondato come sul computer." },
    { id: "grafica-dinamica", dove: "#form-invio", titolo: "Torna la grafica di prima, e la scegli tu",
      testo: "Via il cielo dietro la chat: torna Jack com'era, con le luci colorate che si muovono, i pannelli di vetro e i tuoi messaggi con la sfumatura. Adesso puoi cambiare i colori come vuoi (anche chiari) e la grafica resta viva: in Impostazioni → Aspetto scegli un tema o i colori su misura, e in «Stile» se la grafica è dinamica o semplice e se i messaggi sono ariosi o a bolle. E l'icona dell'app ora è una sola: l'atomo bianco su sfondo nero, come la sigla d'apertura, che adesso è semplice e veloce." },
    { id: "logo-di-vetro", dove: "#form-invio", titolo: "Il nuovo logo e la sigla",
      testo: "Jack ha il suo logo: l'atomo di vetro sul mare al tramonto. Quando apri l'app parte la sigla col nome (un tocco la salta). In Impostazioni → Aspetto → Cambia icona ne trovi altre 19, tutte diverse." },
    { id: "vocali-nuovi", dove: "#btn-mic", titolo: "Il microfono, rifatto",
      testo: "Mentre parli il testo si scrive da solo, con l'onda della tua voce e il tempo. Puoi annullare, tenere il testo o inviarlo subito. Con la freccetta accanto scegli il microfono, la lingua, «tieni premuto per registrare» e «invia appena finisco». E in Jack Code il menu chiuso si riapre dal tasto in alto a sinistra." },
    { id: "pulizia-menu-e-messaggi", dove: "#form-invio", titolo: "Più pulito",
      testo: "Passa il mouse su un tuo messaggio: vedi quando l'hai scritto e i tasti Modifica, Copia e Reinvia (sul telefono basta un tocco). Il menu chiuso ora sparisce del tutto: avvicinati al bordo sinistro e ricompare. E il pannello del codice mostra solo il codice, senza le cartelle del PC, lasciando sempre spazio alla chat." },
    { id: "pannello-file", dove: "#form-invio", titolo: "Il pannello diventa un editor",
      testo: "Il browser a fianco non c'è più. Ora il pannello è come un piccolo editor: si apre da solo quando Jack crea un sito, del codice o un file; lo vedi, lo modifichi e lo salvi lì. Python, JavaScript e SQL li provi con «Avvia» e vedi il risultato sotto. Per riaprirlo scrivi «mostramelo»." },
    { id: "cerca-nel-browser", dove: "#form-invio", titolo: "Cerca come si deve",
      testo: "Jack legge più fonti tutte insieme, parte dal sito ufficiale e ti dice da dove viene la risposta; se le cifre non coincidono te lo dice." },
    { id: "pc-per-tutti", dove: "#btn-impostazioni", titolo: "Il computer, per tutti",
      testo: "Ogni account può collegare il proprio Windows o Mac e farlo usare a Jack, anche dal telefono: Impostazioni → Dispositivi, dal computer. Nessuno vede i computer degli altri." },
    { id: "mac-e-iphone", dove: "#btn-impostazioni", titolo: "Ora anche su Mac",
      testo: "Puoi collegare un Mac: apri Jack da lì, Impostazioni → Dispositivi → Scarica. Su iPhone la pagina non si ingrandisce più quando scrivi e la barra in alto segue il tema." },
    { id: "finisce-il-lavoro", dove: "#form-invio", titolo: "Più svelto, e finisce",
      testo: "Sul PC Jack usa prima i servizi rapidi, non si ferma a chiedere «vuoi che proceda?» e se una strada non va ne prova un'altra. Quello che gli dici di mandare, pubblicare o buttare nel Cestino non te lo richiede." },
    { id: "whatsapp-lampo", dove: "#form-invio", titolo: "WhatsApp in un colpo",
      testo: "Scrivi «manda a mamma: arrivo» e Jack apre la chat, controlla il nome e invia in pochi secondi, senza permessi. La prima volta per «la mia ragazza» ti chiede come si chiama su WhatsApp." },
    { id: "invio-diretto", dove: "#form-invio", titolo: "Messaggi senza intoppi",
      testo: "Se chiedi «manda un messaggio a…», Jack lo invia senza chiederti il permesso. Se WhatsApp Web è già aperto usa quello. Quando gli serve un «Consenti» per altro, la finestra di Jack torna davanti, suona e ti avvisa." },
    { id: "icone-nuove", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Icone nuove", testo: "Nuove icone per progetti, nuova sessione, Jack Code e pannello del browser. Ho tolto il tasto che non serviva e gli esempi dentro le caselle." },
    { id: "browser-vivo", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Il browser si muove", testo: "In Jack Code le pagine ora sono scure come Jack (la luna nella barra le rimette chiare), la nuova scheda è animata e quando Jack clicca vedi il suo puntatore. Sa anche scorrere, tornare indietro, usare le schede e i menu a tendina." },
    { id: "cartelle-code", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Progetti e «+»", testo: "In Jack Code le sessioni si dividono in progetti, ognuno col suo colore, il suo «+» e, se vuoi, il posto sul PC. Anche qui in chat ora c'è il «+» accanto a «Recenti»." },
    { id: "piano-spunte", dove: "#form-invio", titolo: "Il piano con le spunte",
      testo: "Nei lavori sul PC o di codice più lunghi vedi in chat l'elenco dei passi, che si spuntano man mano." },
    { id: "cursore-condiviso", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Il cursore è anche tuo", testo: "Mentre Jack usa il PC muovi pure il mouse: lui si ferma, aspetta 2 secondi e riprende. Se hai chiuso o abbassato la finestra, la riapre. Accanto al cursore e in alto a destra leggi cosa sta facendo." },
    { id: "pc-controlla", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Controlla il suo lavoro", testo: "Sul PC ora dice il piano, riguarda lo schermo prima di dire che ha fatto e sa annullare una modifica a un file. La cornice si vede su tutti gli schermi." },
    { id: "schermo-diretta-2", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Lo schermo in diretta", testo: "In Jack Code apri il pannello, tasto «PC» (o scrivi «mostrami lo schermo»): vedi il PC dal vivo, con scritto cosa sta facendo Jack. Tocca per ingrandire un punto." },
    { id: "grafica-aurora", dove: "#form-invio", titolo: "Jack ha una grafica nuova",
      testo: "Si chiama Aurora: luci che si muovono, pannelli di vetro e messaggi colorati. Se preferivi prima, è in Impostazioni → Aspetto." },
    { id: "fotocamera-e-modifica", dove: "#btn-allega", titolo: "Scatta e registra da qui",
      testo: "Nel «+» ora ci sono «Scatta una foto» e «Registra un video». Rifatti anche l'invio e la modifica dei messaggi." },
    { id: "tante-foto", dove: "#btn-allega", titolo: "Tante foto insieme, senza blocchi",
      testo: "Puoi allegarne anche decine: si alleggeriscono da sole, Jack le guarda numerate e il messaggio resta nella chat anche se la risposta tarda." },
    { id: "pulsanti-veri", dove: "#btn-jack-code", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Clicca senza sbagliare mira", testo: "Sul PC ora Jack legge i nomi veri di pulsanti e campi invece di indovinarli dalla foto dello schermo. Per inviare o eliminare ti chiede prima." },
    { id: "file-e-orari", dove: "#input-messaggio",
      titolo: "PowerPoint e lavori a orario", testo: "Prova: «fammi un PowerPoint sul mare» oppure «ogni mattina alle 8 preparami le notizie». Lo trovi pronto." },
    { id: "due-passaggi", dove: '[data-sezione="profilo"]', apri: apriSezione("profilo"), chiudi: chiudiImpostazioni,
      titolo: "Accesso in due passaggi", testo: "Se vuoi, oltre alla password Jack chiede il codice del telefono. Le password nuove hanno almeno 8 caratteri." },
    { id: "voce-mani-libere", dove: '[data-sezione="personalizza"]', apri: apriSezione("personalizza"), chiudi: chiudiImpostazioni,
      titolo: "A voce senza toccare", testo: "Qui puoi accendere «Interrompimi parlando» e, sul computer, «Ehi Jack». Sono spenti finché non li accendi." },
    { id: "risposta-pronta", dove: "#btn-utente", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Ti avvisa lui", testo: "Se chiudi Jack mentre risponde, con le notifiche attive ti avvisa quando ha finito. E in alto ti dice se manca la rete." },
  ];
  const CHIAVE = "jack_novita_viste";
  const viste = new Set();
  try {
    JSON.parse(localStorage.getItem(CHIAVE) || "[]").forEach((id) => viste.add(id));
    // Il modo vecchio di ricordarle (un solo codice per tutto il giro).
    const vecchio = localStorage.getItem("jack_novita_vista") || "";
    if (vecchio === "2026-12-13-l") viste.add("pc-pronto");
    if (/^2026-12-13-[hil]$/.test(vecchio)) ["voce-veloce", "dettatura-casella"].forEach((id) => viste.add(id));
  } catch {}
  let daVedere = [];

  // Segnate appena il giro compare: chiudere Jack a meta' non lo fa tornare.
  function segna(ids) {
    ids.forEach((id) => viste.add(id));
    try { localStorage.setItem(CHIAVE, JSON.stringify([...viste])); } catch {}
    fetch("/api/novita", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ viste: [...viste] }) }).catch(() => {});
  }

  const visibile = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight;
  };

  let saltata = false;
  window.saltaNovita = () => {
    saltata = true;
    segna(PASSI.map((p) => p.id));
    $("#novita")?.chiudi();
  };

  function mostra() {
    if (saltata) return;
    // Prima vengono le richieste obbligatorie (password, email, PIN): si aspetta.
    if ($(".overlay-conferma:not([hidden])")) return setTimeout(mostra, 1500);
    segna(daVedere.map((p) => p.id));
    const giro = document.createElement("div");
    giro.id = "novita";
    giro.className = "novita";
    giro.innerHTML = `
      <div class="novita-luce"></div>
      <div class="novita-scheda" role="dialog" aria-modal="true" aria-labelledby="novita-titolo">
        <button type="button" class="novita-x" aria-label="Chiudi">✕</button>
        <div class="novita-etichetta">✦ Novità <span></span></div>
        <h2 id="novita-titolo"></h2>
        <p></p>
        <button type="button" class="novita-ok"></button>
      </div>`;
    // I tocchi sul giro non devono arrivare alla pagina (chiuderebbero il menu che sto mostrando).
    for (const tipo of ["pointerdown", "mousedown", "click"]) giro.addEventListener(tipo, (e) => e.stopPropagation());
    const luce = giro.querySelector(".novita-luce");
    const scheda = giro.querySelector(".novita-scheda");
    const ok = giro.querySelector(".novita-ok");
    let n = -1;
    let timer = null;

    function posiziona() {
      const el = $(daVedere[n].dove);
      const r = visibile(el) ? el.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2, width: 0, height: 0 };
      const m = r.width ? 6 : 0;
      // Se il punto non e' sullo schermo, niente alone: solo la scheda al centro.
      Object.assign(luce.style, { left: r.left - m + "px", top: (r.width ? r.top - m : -200) + "px", width: r.width + m * 2 + "px", height: r.height + m * 2 + "px" });
      // La scheda va dalla parte dove c'e' piu' spazio, senza uscire dallo schermo.
      const alta = scheda.offsetHeight, larga = scheda.offsetWidth;
      const sotto = r.top + r.height / 2 < innerHeight / 2;
      let y = sotto ? r.top + r.height + m + 14 : r.top - m - 14 - alta;
      y = Math.max(12, Math.min(y, innerHeight - alta - 12));
      const x = Math.max(12, Math.min(r.left + r.width / 2 - larga / 2, innerWidth - larga - 12));
      scheda.style.left = x + "px";
      scheda.style.top = y + "px";
    }

    function vai(i) {
      daVedere[n]?.chiudi?.();
      n = i;
      const p = daVedere[n];
      p.apri?.();
      scheda.classList.remove("pronta");
      clearTimeout(timer);
      timer = setTimeout(() => { // si aspetta che menu e barra abbiano finito di aprirsi
        giro.querySelector(".novita-etichetta span").textContent = `${n + 1} di ${daVedere.length}`;
        giro.querySelector("h2").textContent = p.titolo;
        giro.querySelector("p").textContent = p.testo;
        ok.textContent = n === daVedere.length - 1 ? "OK" : "Avanti";
        posiziona();
        scheda.classList.add("pronta");
        ok.focus({ preventScroll: true });
      }, 280);
    }

    const esc = (e) => { if (e.key === "Escape") chiudi(); };
    const rimisura = () => posiziona();
    function chiudi() {
      if (!giro.id) return;
      giro.removeAttribute("id"); // gia' chiuso: resta solo l'uscita animata
      giro.classList.add("esce");
      clearTimeout(timer);
      daVedere[n]?.chiudi?.();
      document.removeEventListener("keydown", esc);
      window.removeEventListener("resize", rimisura);
      setTimeout(() => giro.remove(), 220);
    }
    giro.chiudi = chiudi; // per il tasto Indietro
    giro.querySelector(".novita-x").addEventListener("click", chiudi);
    ok.addEventListener("click", () => (n < daVedere.length - 1 ? vai(n + 1) : chiudi()));
    document.addEventListener("keydown", esc);
    window.addEventListener("resize", rimisura);
    document.body.appendChild(giro);
    vai(0);
  }
  // Prima si chiede all'account cosa e' gia' stato visto (su un altro dispositivo, o qui).
  async function avvia() {
    try {
      const r = await fetch("/api/novita");
      if (r.ok) (await r.json()).viste.forEach((id) => viste.add(id));
    } catch {}
    daVedere = PASSI.filter((p) => !viste.has(p.id));
    if (daVedere.length && !saltata) mostra();
  }
  setTimeout(avvia, 900);
})();
