// Piu' chat aperte insieme sul computer, una accanto all'altra (rifatto il 22/12/2026: ordinate, e dappertutto, non piu'
// solo nella chat).
// Prima erano finestrelle che si accavallavano e coprivano la chat, con quattro tasti a testa, e solo nella chat. Adesso:
// - la pagina si divide in riquadri ordinati, fino a quattro, che si spartiscono lo spazio accanto al menu; niente copre
//   niente. La linea fra due riquadri si trascina, il titolo si trascina per cambiargli posto;
// - vale nella chat, in Jack Code e nel Team, anche mescolati (una chat accanto a una sessione di Code);
// - il menu e «Cerca» lavorano sul riquadro che stai usando. Con una chat sola la pagina e' quella di sempre.
// Solo sul computer: su telefoni e tablet non c'e' proprio («la multi scheda si apre solo sul PC»).
// Un riquadro e' la pagina stessa; gli altri sono la pagina vera (/chat o /code, con finestra=1) in una cornice, senza
// menu, novita', promemoria e Impostazioni: il server toglie quegli script (rotte_accesso.py), cosi' si aprono in fretta.
// Questo file gira in tutte e due le parti: nella pagina che contiene i riquadri (fuori) e in ognuno di loro (dentro).
(() => {
  "use strict";
  const radice = document.documentElement;
  const APP = document.body.classList.contains("app-code") ? "code" : document.body.classList.contains("pagina-team") ? "team" : "chat";
  const TEAM = APP === "team";
  const perId = (id) => document.getElementById(id);
  const svg = (d) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${d}</svg>`;
  const ICONE = {
    accanto: svg('<rect x="3" y="4" width="18" height="16" rx="3"/><line x1="12" y1="4" x2="12" y2="20"/><line x1="14.8" y1="12" x2="18.2" y2="12"/><line x1="16.5" y1="10.3" x2="16.5" y2="13.7"/>'),
    grande: svg('<polyline points="14 4 20 4 20 10"/><polyline points="10 20 4 20 4 14"/><line x1="20" y1="4" x2="14" y2="10"/><line x1="4" y1="20" x2="10" y2="14"/>'),
    piccolo: svg('<polyline points="20 10 14 10 14 4"/><polyline points="4 14 10 14 10 20"/><line x1="14" y1="10" x2="20" y2="4"/><line x1="10" y1="14" x2="4" y2="20"/>'),
    chiudi: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>'),
    cerca: svg('<circle cx="11" cy="11" r="7"/><line x1="20.5" y1="20.5" x2="16" y2="16"/>'),
  };

  function tasto(icona, titolo, fai, classe = "icona-azione") {
    const b = document.createElement("button");
    b.type = "button";
    b.className = classe;
    b.innerHTML = icona;
    b.title = titolo;
    b.setAttribute("aria-label", titolo);
    b.addEventListener("click", (e) => { e.stopPropagation(); fai(); });
    return b;
  }

  // Segue il mouse da quando premi a quando lasci: «muovi» al massimo una volta per fotogramma. Esc annulla. Finche' non ti
  // sei mosso di qualche pixel resta un clic.
  function segui(e, { soglia = 5, inizio, muovi, fine }) {
    const { pointerId, clientX: x0, clientY: y0, currentTarget: chi } = e;
    let x = x0, y = y0, partito = false, coda = 0;
    const mosso = (ev) => {
      if (ev.pointerId !== pointerId) return;
      x = ev.clientX;
      y = ev.clientY;
      if (!partito) {
        if (Math.hypot(x - x0, y - y0) < soglia) return;
        partito = true;
        try { chi.setPointerCapture(pointerId); } catch { /* gia' lasciato */ }
        inizio?.(x0, y0);
      }
      coda ||= requestAnimationFrame(() => { coda = 0; muovi(x, y); });
    };
    const basta = (buono) => {
      cancelAnimationFrame(coda);
      for (const [tipo, f] of ascolti) removeEventListener(tipo, f, true);
      if (partito) fine(buono, x, y);
    };
    const ascolti = [
      ["pointermove", mosso],
      ["pointerup", (ev) => { if (ev.pointerId === pointerId) { mosso(ev); basta(true); } }],
      ["pointercancel", (ev) => { if (ev.pointerId === pointerId) basta(false); }],
      ["keydown", (ev) => { if (partito && ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); basta(false); } }],
    ];
    for (const [tipo, f] of ascolti) addEventListener(tipo, f, true);
  }

  // ---------------------------------------------------------------- quello che ogni riquadro ha, anche la pagina principale
  // La barra in cima (uguale in tutti) e i comandi con cui chi li contiene li guida.
  function riquadro(M) {
    const barra = document.querySelector(TEAM ? ".tm-testata" : ".area-principale > header");
    const grande = tasto(ICONE.grande, "Ingrandisci", () => M.ingrandisci(window));
    grande.classList.add("rq-tasto-grande");
    const tasti = document.createElement("div");
    tasti.className = "rq-tasti";
    tasti.append(grande, tasto(ICONE.chiudi, "Chiudi", () => M.chiudi(window)));
    barra.append(tasti);
    if (!TEAM) {
      // Ancora vuoto: si sceglie se e' una chat o una sessione di Code, oppure si cerca una chat gia' fatta.
      const scelta = document.createElement("div");
      scelta.className = "rq-scelta";
      scelta.setAttribute("role", "group");
      for (const [app, nome] of [["chat", "Chat"], ["code", "Code"]]) {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = nome;
        b.setAttribute("aria-pressed", String(app === APP));
        b.addEventListener("click", () => { if (app !== APP) M.cambia(window, app); });
        scelta.append(b);
      }
      const nuova = document.createElement("span");
      nuova.className = "rq-nuova";
      nuova.textContent = APP === "code" ? "Nuova sessione" : "Nuova chat";
      perId("btn-menu").after(scelta, nuova);
      const cerca = tasto(ICONE.cerca, "Cerca una chat", () => { if (!M.cerca(window)) apriCerca(); });
      cerca.classList.add("rq-tasto-cerca");
      tasti.prepend(cerca);
    }
    const fuoriDaiTasti = (e) => !e.target.closest("button:not(#titolo-chat), a, input");
    barra.addEventListener("dblclick", (e) => { if (radice.classList.contains("rq") && fuoriDaiTasti(e)) M.ingrandisci(window); });
    barra.addEventListener("pointerdown", (e) => {
      if (e.button || e.pointerType !== "mouse" || !radice.classList.contains("rq") || !fuoriDaiTasti(e)) return;
      segui(e, {
        inizio: (x, y) => M.sposta(window, "prendi", x, y),
        muovi: (x, y) => M.sposta(window, "muovi", x, y),
        fine: (buono, x, y) => M.sposta(window, buono ? "lascia" : "annulla", x, y),
      });
    });
    if (!TEAM) {
      const conCode = () => { try { radice.classList.toggle("rq-code", APP === "code" || localStorage.getItem("jack_code_ok") === "1"); } catch { /* senza memoria: niente scelta */ } };
      conCode();
      addEventListener("jack-account", () => setTimeout(conCode));
    }
    addEventListener("jack-audio", (e) => { if (e.detail?.stato === "suona") M.suona(window); });
    window.JackRiquadro = {
      grande(si) {
        const titolo = si ? "Mostra anche le altre chat" : "Ingrandisci";
        if (grande.title === titolo) return;
        grande.innerHTML = si ? ICONE.piccolo : ICONE.grande;
        grande.title = titolo;
        grande.setAttribute("aria-label", titolo);
        grande.setAttribute("aria-pressed", String(si));
      },
      fuoco: () => { if (!TEAM) document.querySelector("#input-messaggio")?.focus({ preventScroll: true }); },
      voce: () => M.voce(window), // si apre la conversazione a voce qui
      zitta: () => document.querySelector(".voce-schermo:not([hidden], .in-chiamata) [data-azione='chiudi']")?.click(),
      inPausa: () => { if (window.JackAudio?.inCorso?.()) window.JackAudio.pausa(); },
      ...(TEAM ? {} : {
        apri: (id) => { window.JackCode?.esciHome?.(); return apriConversazione(id); },
        nuova: (progetto) => nuovaConversazione(progetto),
        // Quello che stavi scrivendo (e in Code i file non salvati): se la chat passa alla pagina principale, passa anche lui.
        bozza: () => ({ testo: inputEl.value, file: fileInAttesa.map((f) => f.file), editor: window.JackCode?.portaVia?.() }),
        // Ricaricando la pagina adesso, qui si perderebbe qualcosa?
        libero: () => !inviandoOra && !fileInAttesa.length && !codaMessaggi.length && !inputEl.value.trim()
          && !document.body.matches(".scrivendo, .voce-attiva, .trascinando, .lavagna-aperta, .file-da-salvare")
          && ![...document.querySelectorAll("#messaggi .in-modifica, .overlay-conferma, .imp-foglio, dialog[open]")]
            .some((el) => !el.hidden && el.getClientRects().length),
      }),
    };
  }

  // Che chat c'e' in questa pagina, e cosa sta facendo.
  const statoOra = TEAM ? () => ({ id: "", titolo: "Team", vuota: false, lavora: false }) : () => {
    const id = conversazioneAttivaId || "", c = id && conversazioni.find((x) => x.id === id);
    return {
      id,
      titolo: c?.title || "",
      vuota: numMessaggi === 0 && !inviandoOra && !chatUsata(c) && (!id || chatDaContare !== id),
      lavora: /stop|occupato/.test(perId("btn-invia").className),
      privata: !!(c && (c.locked || c.protetta || c.nascosta)),
    };
  };
  // Si guarda quando cambia il tasto d'invio (comincia e finisce una risposta) e quando arrivano o spariscono i messaggi.
  function tieniDOcchio(fai) {
    new MutationObserver(fai).observe(perId("btn-invia"), { attributes: true, attributeFilter: ["class"] });
    new MutationObserver(fai).observe(perId("messaggi"), { childList: true });
  }

  // ---------------------------------------------------------------- dentro un riquadro accanto
  function dentro() {
    const madre = (() => { try { return window.parent !== window ? window.parent.JackFinestre : null; } catch { return null; } })();
    if (!madre) { // aperta da sola (indirizzo copiato): la pagina normale
      if (window.parent === window) location.replace(`/${APP}`);
      return;
    }
    const niente = () => {};
    // Quello che riguarda tutta l'app lo fa la pagina principale, una volta sola.
    window.apriSidebar = () => madre.menu();
    window.chiudiSidebar = window.compilaProfilo = window.chiediEmail = niente;
    window.apriImpostazioni = (...a) => madre.impostazioni(...a);
    history.pushState = niente; // il tasto Indietro e' della pagina principale
    // La chat e' stata eliminata o non c'e' piu': il riquadro si chiude, non passa a un'altra chat.
    window.apriLaPrimaDisponibile = async () => {
      if (APP === "code" && !conversazioneAttivaId && document.body.classList.contains("code-home")) return; // la schermata iniziale di Code
      madre.chiudi(window, true);
    };
    const ingrandisciFoto = window.apriOverlayMedia; // foto, video e PDF a tutta pagina, non dentro il riquadro
    window.apriOverlayMedia = (...a) => { if (!madre.media(...a)) ingrandisciFoto(...a); };

    let prima = "";
    function segnala() {
      const stato = statoOra(), ora = JSON.stringify(stato);
      if (stato.privata) { madre.chiudi(window, true); return; } // bloccata col PIN mentre era qui
      if (ora === prima) return;
      prima = ora;
      madre.stato(window, stato);
    }
    // L'elenco qui non si vede: niente lavoro, solo il titolo in alto e (in Code) la sessione aperta.
    window.renderizzaConversazioni = () => {
      segnalaProgettoAttivo();
      window.JackCode?.cambiata?.();
      aggiornaBriciola();
      segnala();
    };
    tieniDOcchio(segnala);
    addEventListener("pointerdown", () => madre.davanti(window), { capture: true, passive: true });
    addEventListener("focus", () => madre.davanti(window));
    addEventListener("keydown", (e) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
      if (e.key === "\\") { e.preventDefault(); madre.nuova(); }
      else if (e.key.toLowerCase() === "k" && madre.cerca(window)) { e.preventDefault(); e.stopImmediatePropagation(); }
    }, true);
    // La conversazione a voce c'e' anche qui, dentro il riquadro: i suoi file (grossi) arrivano la prima volta che la chiedi.
    const voce = perId("btn-voce");
    voce?.addEventListener("click", async () => {
      const porta = (nome) => new Promise((ok, no) => {
        const s = document.createElement("script");
        s.src = window.parent.document.querySelector(`script[src*="/static/${nome}"]`)?.src || `/static/${nome}`; // lo stesso indirizzo: e' gia' in memoria
        s.onload = ok;
        s.onerror = no;
        document.head.append(s);
      });
      try {
        if (!window.PuntiniVoce) await porta("puntini-voce.js");
        await porta("voce.js");
        window.JackVoce.apri({ daTasto: true });
      } catch { avviso("Non c'è rete: riprova tra poco."); }
    }, { once: true });
    addEventListener("jack-risposta", () => window.parent.JackUso?.presto()); // l'orbita dell'uso sta nel suo menu
    // «Ehi Jack» ascolta solo nella pagina principale: quando qui si usa il microfono si fa da parte.
    addEventListener("jack-microfono", (e) => madre.microfono(!!e.detail));
    // I link alle pagine di Jack si aprono nella pagina principale, non dentro il riquadro.
    addEventListener("click", (e) => {
      const a = e.target.closest?.("a[href]");
      if (a && a.origin === location.origin && !a.target && !a.hasAttribute("download") && !a.pathname.startsWith("/media/")) a.target = "_top";
    }, true);
    riquadro(madre);
    // Si mostra appena c'e' qualcosa da vedere: la chat gia' sul dispositivo (chat-avvio.js) o la schermata iniziale.
    let detto = false;
    const pronta = window.jackPronto = () => { if (!detto) { detto = true; madre.pronta(window); } };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", pronta, { once: true });
    else pronta();
  }

  // ---------------------------------------------------------------- la pagina che contiene i riquadri
  function fuori() {
    const MASSIMO = window.JACK_DISPOSITIVO_LEGGERO ? 3 : 4;
    const SPAZIO = 8;                  // fra un riquadro e l'altro, e dai bordi della pagina
    const MIN_L = 340, MIN_A = 300;    // sotto queste misure una chat non si legge piu'
    const LARGA = 760, TESTATA = 45;   // da qui in su un pannello ci sta di fianco alla chat; l'altezza della barra col titolo
    const CURVA = "cubic-bezier(0.2, 0.8, 0.2, 1)";
    const chiave = (app) => `jack-riquadri-${app}`; // solo per questa scheda del browser: ricaricando la pagina tornano dov'erano
    const area = document.querySelector(TEAM ? "#tm-principale" : ".area-principale");
    const menu = perId(TEAM ? "tm-lato" : "sidebar");
    const elenco = perId("elenco-conversazioni");
    const pannelli = () => document.querySelectorAll("body > :is(.pannello-code, .lavagna)"); // di fianco alla chat: codice, anteprima, lavagna
    const fermo = () => radice.dataset.animazioni === "off" || !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const daDestra = () => radice.dir === "rtl";
    const dillo = (testo) => { // nel riquadro che stai usando
      if (!attivo.qui && attivo.pronta) attivo.telaio.contentWindow.avviso(testo);
      else if (TEAM) window.JackTeam?.avviso?.(testo);
      else avviso(testo);
    };

    const strato = document.createElement("div");
    strato.id = "riquadri";
    const ombra = document.createElement("div"); // dove andra' a mettersi quello che stai trascinando
    ombra.className = "rq-dove";
    strato.append(ombra);
    document.body.append(strato);
    const davantiAQui = document.createElement("div"); // spinge la chat della pagina al suo posto
    davantiAQui.className = "rq-spinta";
    area.before(davantiAQui);

    // Un riquadro: {id e app della chat, titolo, vuota, lavora, el e telaio (non per la pagina stessa), posto}.
    const qui = { qui: true, app: APP, id: "", titolo: "", vuota: false, lavora: false, pronta: true };
    // Colonne una accanto all'altra, ognuna con uno o due riquadri, uno sotto l'altro. I pesi dicono come si dividono lo spazio.
    let colonne = [{ peso: 1, righe: [{ peso: 1, p: qui }] }];
    let attivo = qui, grande = null, giro = 0;
    let acceso = false; // c'e' piu' di un riquadro

    // Appena ricaricata, la pagina non ha ancora aperto la sua chat (lo fa chat-avvio.js, che lo chiede a daRiaprire): fino ad
    // allora vale quella di prima, se no tornerebbe la piu' recente al posto di quella che avevi davanti.
    let tornando = false;
    function guardaQui() {
      const s = statoOra();
      if (tornando && !s.id) return;
      tornando = false;
      Object.assign(qui, s);
    }
    const siApre = window.jackPronto;
    window.jackPronto = () => {
      if (tornando) { tornando = false; segna(); salva(); } // non c'e' piu', o nel frattempo ne hai aperta un'altra
      siApre?.();
    };

    const tutti = (c = colonne) => c.flatMap((k) => k.righe.map((r) => r.p));
    const di = (w) => (w === window ? qui : tutti().find((p) => p.telaio?.contentWindow === w));
    const conChat = (id) => (id ? tutti().find((p) => p.id === id) : undefined);
    const comandi = (p) => { try { return (p.qui ? window : p.telaio.contentWindow).JackRiquadro; } catch { return undefined; } };
    const radiceDi = (p) => { try { return p.qui ? radice : p.pronta ? p.telaio.contentDocument.documentElement : null; } catch { return null; } };
    const appDi = (conv) => conv.app || (!TEAM && chatDiCodice(conv) ? "code" : "chat");

    // Il Browser di Jack Code sta solo nella pagina, non nei riquadri: il programma deve sapere quali sessioni sono qui, se no Jack ci aprirebbe i siti
    // in una scheda che non si vede da nessuna parte. Una notizia alla volta: due insieme potrebbero arrivare al contrario.
    let dette = "", detta = Promise.resolve();
    function diceAlProgramma() {
      const quali = tutti().filter((p) => !p.qui && p.id).map((p) => p.id);
      if (quali.join() === dette) return;
      dette = quali.join();
      detta = detta.then(() => alProgramma({ fai: "accanto", chat: quali }));
    }

    function salva() {
      diceAlProgramma();
      try {
        const come = larghe || colonne, insieme = tutti(come); // com'erano prima che la finestra si stringesse
        if (!acceso) { sessionStorage.removeItem(chiave(APP)); return; }
        sessionStorage.setItem(chiave(APP), JSON.stringify({
          colonne: come.map((k) => ({ peso: k.peso, righe: k.righe.map(({ peso, p }) => ({ peso, id: p.id, app: p.app, titolo: p.titolo, qui: !!p.qui })) })),
          attivo: insieme.indexOf(attivo), grande: insieme.indexOf(grande),
        }));
      } catch { /* memoria spenta: al prossimo caricamento non tornano, tutto qui */ }
    }

    // --- La geometria -------------------------------------------------------------------------------------------
    // Tutto lo spazio accanto al menu (dove sta il menu, non dove passa mentre scorre: niente getBoundingClientRect).
    function zona() {
      const m = { left: menu.offsetLeft, right: menu.offsetLeft + menu.offsetWidth };
      const aperto = !menu.classList.contains("chiusa") && m.right > m.left && getComputedStyle(menu).position !== "fixed";
      const da = aperto && !daDestra() ? m.right : SPAZIO, a = aperto && daDestra() ? m.left : innerWidth - SPAZIO;
      return { x: da, y: SPAZIO, l: a - da, a: innerHeight - 2 * SPAZIO, menu: aperto && m };
    }
    // Divide «tot» secondo i pesi, in pixel interi; nessuno scende sotto il minimo finche' c'e' posto per tutti.
    function spartisci(tot, pesi, minimo) {
      const somma = pesi.reduce((s, p) => s + p, 0);
      let parti = pesi.map((p) => (tot * p) / somma);
      if (tot >= minimo * pesi.length) {
        for (let i = 0; i < pesi.length; i++) {
          const manca = parti.reduce((s, v) => s + Math.max(0, minimo - v), 0), avanza = parti.reduce((s, v) => s + Math.max(0, v - minimo), 0);
          if (manca < 0.5) break;
          parti = parti.map((v) => (v < minimo ? minimo : v - ((v - minimo) / avanza) * manca));
        }
      }
      let resto = Math.round(tot);
      return parti.map((v, i) => { const n = i === parti.length - 1 ? resto : Math.round(v); resto -= n; return n; });
    }
    function calcola(c, z) {
      const posti = new Map();
      const base = spartisci(z.l - SPAZIO * (c.length - 1), c.map((k) => k.peso), MIN_L);
      let x = 0;
      c.forEach((k, i) => {
        const alte = spartisci(z.a - SPAZIO * (k.righe.length - 1), k.righe.map((r) => r.peso), MIN_A);
        let y = z.y;
        k.righe.forEach((r, j) => {
          posti.set(r.p, { x: daDestra() ? z.x + z.l - x - base[i] : z.x + x, y, l: base[i], a: alte[j] });
          y += alte[j] + SPAZIO;
        });
        x += base[i] + SPAZIO;
      });
      return posti;
    }
    const siLegge = (c, z, l = MIN_L) => z.l >= c.length * l + (c.length - 1) * SPAZIO
      && c.every((k) => z.a >= k.righe.length * MIN_A + (k.righe.length - 1) * SPAZIO);

    // La finestra di Jack si e' stretta: invece di nasconderne qualcuno, due colonne diventano una (uno sotto l'altro). Com'erano
    // prima si ricorda, e quando c'e' di nuovo posto tornano cosi'. False: non c'e' proprio modo di tenerli tutti a vista.
    let larghe = null;
    function adatta(z) {
      if (larghe && siLegge(larghe, z)) { colonne = larghe; larghe = null; }
      if (window.matchMedia("(max-width: 760px)").matches) return false;
      if (siLegge(colonne, z, MIN_L - 60)) return true;
      const c = copia(colonne);
      while (!siLegge(c, z)) {
        let i = c.length - 2;
        while (i >= 0 && c[i].righe.length + c[i + 1].righe.length > 2) i--;
        if (i < 0) return false;
        c.splice(i, 2, { peso: (c[i].peso + c[i + 1].peso) / 2, righe: [c[i].righe[0], c[i + 1].righe[0]].map(({ p }) => ({ peso: 1, p })) });
      }
      larghe ||= colonne;
      colonne = c;
      return true;
    }
    const riordina = (c) => { colonne = c; larghe = null; }; // l'hai deciso tu: vale questo

    // --- Mettere e togliere (su una copia, cosi' si puo' anche solo provare) ---
    const copia = (c) => c.map((k) => ({ peso: k.peso, righe: k.righe.map((r) => ({ ...r })) }));
    const media = (v) => v.reduce((s, x) => s + x.peso, 0) / v.length;
    const colonnaDi = (c, p) => c.findIndex((k) => k.righe.some((r) => r.p === p));
    function togli(c, p) {
      for (const k of c) k.righe = k.righe.filter((r) => r.p !== p);
      return c.filter((k) => k.righe.length);
    }
    // dove: {colonna: true, di: riquadro, dopo} una colonna nuova accanto a lui; {riga: true, di, dopo} sopra o sotto di lui.
    function metti(c, p, dove) {
      const i = colonnaDi(c, dove.di);
      if (dove.colonna) c.splice(i < 0 ? c.length : i + (dove.dopo ? 1 : 0), 0, { peso: c.length ? media(c) : 1, righe: [{ peso: 1, p }] });
      else {
        const righe = c[i].righe;
        righe.splice(righe.findIndex((r) => r.p === dove.di) + (dove.dopo ? 1 : 0), 0, { peso: media(righe), p });
      }
      return c;
    }
    // Il posto migliore per uno nuovo: una colonna accanto a quello che usi; se sarebbero troppo strette, sotto a uno.
    function postoNuovo() {
      const z = zona(), nuovo = {};
      const prove = [{ colonna: true, di: attivo, dopo: true }];
      for (const p of [attivo, ...tutti().reverse()]) prove.push({ riga: true, di: p, dopo: true });
      return prove.find((dove) => {
        if (dove.riga && colonne[colonnaDi(colonne, dove.di)].righe.length > 1) return false;
        return siLegge(metti(copia(colonne), nuovo, dove), z);
      });
    }

    // --- Disegnare ----------------------------------------------------------------------------------------------
    function scivola(p, da, a) {
      const dx = da.x - a.x, dy = da.y - a.y;
      if (Math.abs(dx) + Math.abs(dy) < 1) return;
      for (const el of p.qui ? [area, ...pannelli()] : [p.el]) el.animate?.([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }], { duration: 240, easing: CURVA });
    }
    // La pagina stessa: la spinta davanti, il resto in fondo, sopra e sotto. Il codice, l'anteprima e la lavagna le stanno di
    // fianco se il riquadro e' largo; se e' stretto le stanno sopra, sotto la barra del titolo.
    const LIBERI = ["position", "left", "top", "width", "height", "maxWidth", "marginTop", "marginBottom"];
    function mettiQui(r) {
      const { menu: m } = zona();
      const inizio = daDestra() ? (m ? m.left : innerWidth) - r.x - r.l : r.x - (m ? m.right : 0);
      davantiAQui.style.width = `${inizio}px`;
      document.body.style.paddingInlineEnd = `${daDestra() ? r.x : innerWidth - r.x - r.l}px`;
      const sopra = { marginTop: `${r.y}px`, marginBottom: `${innerHeight - r.y - r.a}px` };
      Object.assign(area.style, sopra);
      const voce = document.querySelector("body > .voce-schermo");
      if (voce) for (const k in r) voce.style.setProperty(`--rq-${k}`, `${r[k]}px`);
      for (const el of pannelli()) {
        for (const k of LIBERI) el.style[k] = "";
        Object.assign(el.style, r.l < LARGA ? { position: "fixed", left: `${r.x + 1}px`, top: `${r.y + TESTATA}px`, width: `${r.l - 2}px`, height: `${r.a - TESTATA - 1}px` }
          : { ...sopra, maxWidth: `${r.l - MIN_L}px` });
      }
    }
    // Nel Team tabelle, documenti e chat in un riquadro stretto si dispongono come sul telefono: le stesse regole del suo foglio
    // di stile («fino a 760 pixel»), copiate per html.rq-media; non quelle del menu e della barra.
    let comeSulTelefono = null;
    function daStretto() {
      const s = document.createElement("style");
      const foglio = [...document.styleSheets].find((f) => /stile-team/.test(f.href || ""));
      s.textContent = [...(foglio?.cssRules || [])].filter((r) => r.media?.mediaText === "(max-width: 760px)").flatMap((r) => [...r.cssRules])
        .filter((r) => r.selectorText && !/:root|\.tm-(lato|testata|icona|titolo|voce)\b/.test(r.selectorText))
        .map((r) => `@media all { html.rq-media :is(${r.selectorText}) { ${r.style.cssText} } }`).join("\n");
      document.head.append(s);
      return s;
    }
    function accendi(si) {
      acceso = si;
      radice.classList.toggle("rq", si);
      if (!si) {
        radice.classList.remove("rq-attiva", "rq-grande", "rq-sola", "rq-menu", "rq-media", "rq-stretta", "rq-avviso", "rq-senza-qui", "rq-qui-nascosta");
        davantiAQui.style.width = document.body.style.paddingInlineEnd = "";
        for (const el of [area, ...pannelli()]) for (const k of LIBERI) el.style[k] = "";
        qui.posto = null;
        comandi(qui)?.grande(false);
        dispatchEvent(new Event("jack-riquadro"));
      } else if (TEAM && !comeSulTelefono) comeSulTelefono = daStretto();
      if (!TEAM) aggiornaBriciola(); // in Code il titolo della sessione si vede solo coi riquadri
    }

    // Quello che si vede da solo: ingrandito da te, o perche' tutti insieme non ci starebbero.
    let solo = null;
    function disponi({ anima = true } = {}) {
      const insieme = tutti(), ceQui = insieme.includes(qui);
      const prima = acceso;
      if ((insieme.length > 1 || !ceQui) !== acceso) accendi(!acceso);
      if (acceso) {
        const z = zona(), ciStanno = adatta(z), posti = calcola(colonne, z);
        solo = grande || (ciStanno ? null : attivo);
        radice.classList.toggle("rq-senza-qui", !ceQui);
        radice.classList.toggle("rq-qui-nascosta", !!solo && !solo.qui);
        for (const p of insieme) {
          const nascosto = !!solo && solo !== p, prima = p.nascosto ? null : p.posto;
          p.nascosto = nascosto;
          if (p.el) p.el.classList.toggle("rq-nascosto", nascosto);
          if (nascosto && p.posto) continue; // resta della misura che aveva: tornando si ritrova com'era
          const r = p.posto = solo === p ? { x: z.x, y: z.y, l: z.l, a: z.a } : posti.get(p);
          if (p.qui) mettiQui(r);
          else Object.assign(p.el.style, { left: `${r.x}px`, top: `${r.y}px`, width: `${r.l}px`, height: `${r.a}px` });
          if (anima && prima && !fermo()) scivola(p, prima, r);
        }
        vesti(z);
      } else solo = null;
      disegnaLinee();
      if (prima !== acceso) segna();
      salva();
    }
    // Le classi che ogni pagina usa per disegnarsi: quanto e' larga, se e' quella che usi, se le tocca il tasto del menu.
    function vesti(z = zona()) {
      const primo = solo || colonne[0].righe[0].p, novita = tutti().some((p) => p.novita);
      for (const p of tutti()) {
        p.el?.classList.toggle("rq-attivo", p === attivo);
        const classi = radiceDi(p)?.classList;
        if (!classi || !p.posto) continue;
        classi.toggle("rq-attiva", p === attivo);
        classi.toggle("rq-grande", p === grande);
        classi.toggle("rq-sola", !!solo && !grande); // non ce ne stanno altre: «Ingrandisci» non serve
        classi.toggle("rq-avviso", p === grande && novita);
        classi.toggle("rq-menu", p === primo && !z.menu);
        const stretto = p.posto.l < LARGA;
        if (stretto !== classi.contains("rq-media")) { classi.toggle("rq-media", stretto); (p.qui ? window : p.telaio.contentWindow).dispatchEvent(new Event("jack-riquadro")); }
        classi.toggle("rq-stretta", p.posto.l < 560);
        comandi(p)?.grande(p === grande);
      }
    }

    // --- Le linee da trascinare, fra un riquadro e l'altro ---
    let linee = [];
    function disegnaLinee() {
      const servono = [];
      if (acceso && !solo) {
        colonne.forEach((k, i) => {
          const r = k.righe[0].p.posto, fondo = k.righe[k.righe.length - 1].p.posto;
          if (i < colonne.length - 1) {
            servono.push({ gruppo: colonne, i, orizzontale: false,
              posto: { left: daDestra() ? r.x - SPAZIO : r.x + r.l, top: r.y, width: SPAZIO, height: fondo.y + fondo.a - r.y } });
          }
          k.righe.slice(0, -1).forEach(({ p }, j) => servono.push({ gruppo: k.righe, i: j, orizzontale: true,
            posto: { left: r.x, top: p.posto.y + p.posto.a, width: r.l, height: SPAZIO } }));
        });
      }
      while (linee.length > servono.length) linee.pop().remove();
      while (linee.length < servono.length) linee.push(nuovaLinea());
      servono.forEach((s, n) => {
        const el = linee[n];
        el.dati = s;
        el.classList.toggle("rq-linea-orizzontale", s.orizzontale);
        el.setAttribute("aria-orientation", s.orizzontale ? "horizontal" : "vertical");
        const [a, b] = misure(s);
        el.setAttribute("aria-valuenow", String(Math.round((100 * a) / (a + b))));
        for (const k in s.posto) el.style[k] = `${s.posto[k]}px`;
      });
    }
    // Quanto sono larghi (o alti) adesso i due vicini della linea.
    const misure = ({ gruppo, i, orizzontale }) => [gruppo[i], gruppo[i + 1]].map((v) => {
      const p = (v.righe ? v.righe[0].p : v.p).posto;
      return orizzontale ? p.a : p.l;
    });
    function nuovaLinea() {
      const el = document.createElement("div");
      el.className = "rq-linea";
      el.tabIndex = 0;
      el.setAttribute("role", "separator");
      el.setAttribute("aria-label", "Trascina per allargare o stringere");
      // I pesi diventano i pixel di adesso: cosi' spostarne uno non muove gli altri.
      const inPixel = ({ gruppo, orizzontale }) => {
        for (const v of gruppo) { const p = (v.righe ? v.righe[0].p : v.p).posto; v.peso = orizzontale ? p.a : p.l; }
      };
      const porta = (d, da = misure(el.dati)) => {
        const { gruppo, i, orizzontale } = el.dati, minimo = orizzontale ? MIN_A : MIN_L, somma = da[0] + da[1];
        const a = Math.max(Math.min(minimo, somma / 2), Math.min(somma - Math.min(minimo, somma / 2), da[0] + d));
        gruppo[i].peso = a;
        gruppo[i + 1].peso = somma - a;
        larghe = null;
      };
      el.addEventListener("pointerdown", (e) => {
        if (e.button) return;
        e.preventDefault();
        const { orizzontale } = el.dati, verso = !orizzontale && daDestra() ? -1 : 1, x0 = e.clientX, y0 = e.clientY;
        let da, prima, ultimo = 0, ogni = 1, conta = 0;
        segui(e, {
          soglia: 1,
          inizio() {
            inPixel(el.dati);
            da = misure(el.dati);
            prima = colonne.map((k) => [k.peso, k.righe.map((r) => r.peso)]);
            radice.classList.add("rq-in-mano");
            el.classList.add("rq-presa");
          },
          muovi(x, y) {
            // Le chat dentro si riscrivono a ogni passo: se il computer non ce la fa a tenere il ritmo si aggiornano un
            // fotogramma si' e uno no (o meno), e la mano resta fluida.
            const adesso = performance.now(), passo = adesso - ultimo;
            ultimo = adesso;
            if (passo < 200) ogni = passo > 30 ? Math.min(4, ogni + 1) : passo < 19 ? Math.max(1, ogni - 0.25) : ogni;
            if (++conta % Math.round(ogni)) return;
            porta(verso * (orizzontale ? y - y0 : x - x0), da);
            disponi({ anima: false });
          },
          fine(buono, x, y) {
            radice.classList.remove("rq-in-mano");
            el.classList.remove("rq-presa");
            if (buono) porta(verso * (orizzontale ? y - y0 : x - x0), da);
            else colonne.forEach((k, i) => { k.peso = prima[i][0]; k.righe.forEach((r, j) => { r.peso = prima[i][1][j]; }); });
            disponi({ anima: false });
          },
        });
      });
      const pari = () => { // doppio clic: meta' e meta'
        inPixel(el.dati);
        const { gruppo, i } = el.dati, meta = (gruppo[i].peso + gruppo[i + 1].peso) / 2;
        gruppo[i].peso = gruppo[i + 1].peso = meta;
        larghe = null;
        disponi();
      };
      el.addEventListener("dblclick", pari);
      el.addEventListener("keydown", (e) => {
        const passo = { ArrowLeft: daDestra() ? 1 : -1, ArrowRight: daDestra() ? -1 : 1, ArrowUp: -1, ArrowDown: 1 }[e.key];
        if (e.key === "Enter") { e.preventDefault(); pari(); return; }
        if (!passo || el.dati.orizzontale !== /Up|Down/.test(e.key)) return;
        e.preventDefault();
        inPixel(el.dati);
        porta(passo * 32);
        disponi({ anima: false });
      });
      strato.append(el);
      return el;
    }

    // --- Un riquadro accanto ------------------------------------------------------------------------------------
    function crea(dati) {
      const p = { id: "", app: "chat", titolo: "", vuota: false, lavora: false, pronta: false, ...dati };
      const el = p.el = document.createElement("section");
      el.className = "rq-foglio";
      // Mentre arriva: il titolo e la forma della chat, gia' al loro posto.
      const attesa = document.createElement("div");
      attesa.className = "rq-attesa";
      attesa.innerHTML = "<b></b><p></p><p></p><p></p><i></i>";
      attesa.append(tasto(ICONE.chiudi, "Chiudi", () => chiudi(p))); // si vede solo se ci mette troppo
      const t = p.telaio = document.createElement("iframe");
      t.className = "rq-telaio";
      t.allow = "microphone; camera; clipboard-read; clipboard-write; autoplay; fullscreen";
      t.addEventListener("load", () => {
        if (!p.chiesta) return;
        let doc = null;
        try { doc = t.contentDocument; } catch { /* la pagina d'errore del browser: senza rete */ }
        if (doc?.getElementById("messaggi")) return;
        // Usciti dall'account: ci pensa la pagina principale. Altrimenti (senza rete, server che si aggiorna) si puo'
        // riprovare da qui; mai ricaricare tutto da soli, se no senza rete non si smetterebbe piu'.
        if (doc?.location?.pathname === "/") location.reload();
        else nonArriva(p);
      });
      el.append(attesa, t);
      strato.append(el);
      nomina(p);
      return p;
    }
    function nomina(p) {
      const nome = p.titolo || (p.app === "code" ? "Nuova sessione" : "Nuova chat");
      p.el.querySelector(".rq-attesa b").textContent = nome;
      p.telaio.title = nome;
      p.el.setAttribute("aria-label", nome);
      p.el.classList.toggle("rq-vuoto", !p.id);
    }
    function carica(p) {
      p.pronta = false;
      p.chiesta = true;
      p.el.classList.remove("rq-pronta");
      p.el.querySelector(".rq-rotta")?.remove();
      nomina(p);
      // Il server e' occupato o la rete non va: non si resta ad aspettare senza fine. (Se poi arriva, si vede lei.)
      clearTimeout(p.pazienza);
      p.pazienza = setTimeout(() => { if (!p.pronta && tutti().includes(p)) nonArriva(p); }, 12000);
      // replace, non src: se no l'apertura diventa un passo della cronologia e Indietro torna li'.
      p.telaio.contentWindow.location.replace(`/${p.app}?finestra=1${p.id ? `&c=${encodeURIComponent(p.id)}` : p.app === "chat" ? "&nuova=1" : ""}`);
    }
    function nonArriva(p) {
      const box = document.createElement("div");
      box.className = "rq-rotta";
      const s = document.createElement("p");
      s.textContent = "Adesso non riesco ad aprire questa chat.";
      const riprova = document.createElement("button");
      riprova.type = "button";
      riprova.textContent = "Riprova";
      riprova.addEventListener("click", () => carica(p));
      const via = tasto(ICONE.chiudi, "Chiudi", () => chiudi(p));
      box.append(via, s, riprova);
      p.el.querySelector(".rq-rotta")?.remove();
      p.el.append(box);
    }
    function entra(p) {
      if (!fermo()) p.el.animate?.([{ transform: `translateX(${daDestra() ? -28 : 28}px)`, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 240, easing: CURVA });
    }
    function esce(p) {
      const via = () => p.el.remove();
      p.el.classList.add("rq-esce");
      if (fermo() || !p.el.animate || p.nascosto) via();
      else p.el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 130, easing: "ease-in" }).finished.then(via, via);
    }

    // --- Quale stai usando --------------------------------------------------------------------------------------
    function attiva(p, { fuoco = false } = {}) {
      if (!p) return;
      p.usato = ++giro;
      p.novita = false;
      const cambia = attivo !== p;
      attivo = p;
      if (acceso) {
        if ((solo && solo !== p) || (grande && grande !== p)) { if (grande) grande = p; disponi(); }
        else if (cambia) { vesti(); salva(); }
        if (cambia) segna();
      }
      if (fuoco) comandi(p)?.fuoco(); // se sta ancora arrivando ci pensa «pronta»
    }
    // Nell'elenco: la chat che stai usando, e (piu' leggere) quelle aperte accanto.
    function segna() {
      if (!elenco) return;
      guardaQui();
      const scelta = acceso ? attivo.id : conversazioneAttivaId;
      for (const v of document.querySelectorAll(".voce-conversazione")) {
        v.classList.toggle("attiva", !!scelta && v.dataset.id === scelta);
        v.classList.toggle("rq-aperta", acceso && v.dataset.id !== scelta && !!conChat(v.dataset.id));
      }
    }

    // --- Aprire -------------------------------------------------------------------------------------------------
    function aggiungi(dati, dove) {
      if (tutti().length >= MASSIMO) {
        dillo(`Puoi tenere aperte ${MASSIMO} chat insieme: chiudine una per aprirne un'altra.`);
        return null;
      }
      dove ||= postoNuovo();
      if (!dove) { dillo("Qui non c'è posto per un'altra chat: allarga la finestra di Jack."); return null; }
      if (!acceso) guardaQui();
      // La pagina e' libera (l'avevi chiusa) ed e' dell'app giusta: si usa lei, che e' gia' pronta.
      const riusa = dati.app === APP && !TEAM && !tutti().includes(qui);
      const p = riusa ? qui : crea(dati);
      grande = null;
      riordina(metti(copia(colonne), p, dove));
      p.posto = null;
      p.usato = ++giro;
      attivo = p;
      disponi();
      if (riusa) {
        if (dati.id) apriConversazione(dati.id); else nuovaConversazione(null);
        comandi(qui).fuoco();
      } else {
        entra(p);
        carica(p);
      }
      segna();
      return p;
    }
    const nuova = () => aggiungi({ app: TEAM ? "chat" : APP });
    // Una chat dell'elenco, accanto a quella che stai guardando.
    function accanto(conv, dove) {
      const gia = conChat(conv.id) || (!TEAM && !acceso && conv.id === conversazioneAttivaId && qui);
      if (gia) { attiva(gia, { fuoco: true }); return; }
      aggiungi({ app: appDi(conv), id: conv.id, titolo: conv.title || "" }, dove);
    }
    // Un altro riquadro al posto di questo, nello stesso punto (una chat al posto di una sessione di Code, per esempio).
    function sostituisci(p, nuovo) {
      for (const c of [colonne, larghe || []]) for (const k of c) for (const r of k.righe) if (r.p === p) r.p = nuovo;
      nuovo.usato = p.usato;
      if (attivo === p) attivo = nuovo;
      if (grande === p) grande = nuovo;
      nuovo.posto = null;
      if (p.el) esce(p);
      disponi({ anima: false });
    }
    // La chat si apre in quel riquadro. False: ci deve pensare la pagina, come sempre.
    function apriIn(p, conv) {
      const app = appDi(conv);
      attiva(p, { fuoco: true });
      if (p.qui && app === APP) return false;
      const dati = { app, id: conv.id, titolo: conv.title || "" };
      if (p.qui) { const n = crea(dati); sostituisci(qui, n); carica(n); }
      else if (p.app === app && p.pronta) comandi(p).apri(conv.id);
      else { Object.assign(p, dati); carica(p); }
      segna();
      return true;
    }
    // Il riquadro che tocca a un'app: quello che usi se e' suo, se no il suo ultimo usato, se no comunque quello che usi.
    const perApp = (app) => (attivo.app === app ? attivo : tutti().filter((p) => p.app === app).sort((a, b) => (b.usato || 0) - (a.usato || 0))[0] || attivo);

    // --- Chiudere -----------------------------------------------------------------------------------------------
    function chiudi(p, eliminata = false) {
      if (!p || !tutti().includes(p) || !acceso) return false;
      if (p.vuota && p.id && !eliminata && !p.qui) { // aperta e mai usata: non resta nell'elenco (il server la toglie solo se e' davvero vuota)
        fetch(`/api/conversations/${p.id}?solo_vuota=1`, { method: "DELETE" }).then(() => { if (!TEAM) ricaricaElenco(); }).catch(() => {});
      }
      if (grande === p) grande = null;
      const resto = tutti().filter((x) => x !== p).sort((a, b) => (b.usato || 0) - (a.usato || 0));
      if (!resto.length) { // era l'unico, e la pagina era chiusa: torna lei
        sostituisci(p, qui);
        attiva(qui);
        if (!TEAM) apriLaPrimaDisponibile();
        return true;
      }
      riordina(togli(copia(colonne), p));
      if (attivo === p) attivo = resto[0];
      if (p.el) esce(p);
      if (resto.length === 1 && !resto[0].qui) { restaSolo(resto[0]); return true; }
      disponi();
      segna();
      if (acceso || !TEAM) comandi(attivo)?.fuoco();
      return true;
    }
    // E' rimasta una chat sola, in una cornice: torna a essere la pagina, tale e quale (con quello che stavi scrivendo).
    async function restaSolo(p) {
      if (p.app !== APP || TEAM) { diventa(p); return; }
      const { testo = "", file = [], editor } = comandi(p)?.bozza?.() || {};
      window.JackCode?.rimetti?.(editor); // prima di aprire la sua sessione: la trova gia' con le sue schede
      disponi();
      const id = p.id;
      // Sotto si prepara la chat vera, a pagina intera; la cornice resta davanti finche' non c'e'.
      const vecchia = p.el;
      vecchia.classList.add("rq-lascia");
      riordina([{ peso: 1, righe: [{ peso: 1, p: qui }] }]);
      attivo = qui;
      grande = null;
      disponi({ anima: false });
      const arrivo = id ? apriConversazione(id) : nuovaConversazione(null);
      await Promise.race([Promise.resolve(arrivo).catch(() => {}), new Promise((ok) => setTimeout(ok, 1500))]);
      if (testo && !inputEl.value.trim()) {
        inputEl.value = testo;
        inputEl.dispatchEvent(new Event("input", { bubbles: true }));
      }
      if (file.length && !fileInAttesa.length) aggiungiFiles(file);
      esce(p);
      segna();
      inputEl.focus({ preventScroll: true });
    }
    // Resta solo roba dell'altra app (o del Team non ne resta): la pagina diventa quella.
    function diventa(p) {
      const { testo, editor } = comandi(p)?.bozza?.() || {};
      try {
        sessionStorage.removeItem(chiave(APP));
        sessionStorage.removeItem(chiave(p.app));
        if (testo) sessionStorage.setItem("jack-bozza", testo);
        if (editor?.length) { sessionStorage.setItem("jack-editor", JSON.stringify(editor)); p.telaio.contentWindow.JackCode.consegnato(); }
      } catch { /* si perde solo quello che stavi scrivendo; per i file non salvati chiede il browser */ }
      location.href = `/${p.app}${p.id ? `?c=${encodeURIComponent(p.id)}` : ""}`;
    }
    // La pagina principale serve (i progetti, l'area protetta, una chat aperta da un avviso): se l'avevi chiusa torna.
    function mostraQui() {
      if (!acceso) return;
      if (!tutti().includes(qui)) {
        const dove = tutti().length < MASSIMO && postoNuovo();
        qui.posto = null;
        if (dove) { riordina(metti(copia(colonne), qui, dove)); grande = null; disponi(); }
        else sostituisci(attivo, qui);
      }
      attiva(qui);
    }

    // --- Trascinare: un titolo per cambiargli posto, una chat dell'elenco per aprirla dove la lasci ----------------
    // Dove cadrebbe: vicino a un bordo ci si mette di fianco (o sopra, o sotto), in mezzo si scambia o si apre li'.
    function bersaglio(x, y, mano) {
      const z = zona();
      const base = solo ? [{ peso: 1, righe: [{ peso: 1, p: solo }] }] : colonne;
      const posti = calcola(base, z);
      let vicino = null, minima = Infinity;
      for (const [p, r] of posti) {
        const d = Math.hypot(Math.max(r.x - x, 0, x - r.x - r.l), Math.max(r.y - y, 0, y - r.y - r.a));
        if (d < minima) { minima = d; vicino = p; }
      }
      const r = posti.get(vicino);
      let u = Math.max(0, Math.min(1, (x - r.x) / r.l));
      if (daDestra()) u = 1 - u;
      const v = Math.max(0, Math.min(1, (y - r.y) / r.a));
      const prove = [[u, { colonna: true, dopo: false }], [1 - u, { colonna: true, dopo: true }], [v, { riga: true, dopo: false }], [1 - v, { riga: true, dopo: true }]];
      const portato = mano || { nuovo: true };
      for (const [quanto, dove] of prove.sort((a, b) => a[0] - b[0])) {
        if (quanto > 0.27) break;
        if (solo && dove.riga) continue;
        let c = copia(colonne);
        dove.di = vicino;
        if (mano) {
          if (vicino === mano) { // sul suo stesso bordo: puo' solo uscire dalla colonna che divide con un altro
            dove.di = colonne[colonnaDi(colonne, mano)].righe.map((k) => k.p).find((p) => p !== mano);
            if (!dove.di || dove.riga) continue;
          }
          c = togli(c, mano);
        } else if (tutti().length >= MASSIMO) break;
        if (dove.riga && c[colonnaDi(c, dove.di)].righe.length > 1) continue;
        c = metti(c, portato, dove);
        if (!siLegge(c, z)) continue;
        if (mano && ordine(c) === ordine(colonne)) return null; // e' gia' li'
        return { dove, colonne: c, r: calcola(c, z).get(portato) };
      }
      return vicino === mano ? null : { centro: vicino, r };
    }
    const ordine = (c) => c.map((k) => k.righe.map((r) => tutti().indexOf(r.p)).join("/")).join("|");
    function mostraDove(b) {
      ombra.classList.toggle("rq-si-vede", !!b);
      if (b) Object.assign(ombra.style, { left: `${b.r.x}px`, top: `${b.r.y}px`, width: `${b.r.l}px`, height: `${b.r.a}px` });
    }
    let mano = null, fantasma = null, meta = null;
    function sposta(w, fase, x, y) {
      const p = di(w);
      if (!p || (!mano && fase !== "prendi")) return;
      const c = p.qui ? { left: 0, top: 0 } : p.telaio.getBoundingClientRect(); // le coordinate del riquadro diventano della pagina
      x += c.left;
      y += c.top;
      if (fase === "prendi") {
        if (grande) return; // ingrandito non c'e' dove spostarlo
        mano = p;
        fantasma = document.createElement("div");
        fantasma.className = "rq-fantasma";
        fantasma.textContent = p.titolo || (p.app === "code" ? "Nuova sessione" : "Nuova chat");
        document.body.append(fantasma);
        radice.classList.add("rq-in-mano");
        (p.el || area).classList.add("rq-portato");
      }
      if (fase === "prendi" || fase === "muovi") {
        fantasma.style.transform = `translate(${x + 14}px, ${y + 12}px)`;
        meta = bersaglio(x, y, mano);
        mostraDove(meta);
        return;
      }
      radice.classList.remove("rq-in-mano");
      (p.el || area).classList.remove("rq-portato");
      fantasma.remove();
      mostraDove(null);
      const m = meta, chi = mano;
      mano = fantasma = meta = null;
      if (fase !== "lascia" || !m) return;
      if (m.centro) { // si scambiano di posto
        for (const k of colonne) for (const r of k.righe) r.p = r.p === chi ? m.centro : r.p === m.centro ? chi : r.p;
        larghe = null;
      } else riordina(m.colonne);
      disponi();
    }

    if (elenco) {
      const TIPO = "application/x-jack-chat";
      const inMano = (e) => [...(e.dataTransfer?.types || [])].includes(TIPO);
      elenco.addEventListener("dragstart", (e) => {
        const voce = e.target.closest?.(".voce-conversazione");
        if (!voce?.draggable) return;
        e.dataTransfer.setData(TIPO, voce.dataset.id);
        e.dataTransfer.effectAllowed = "copy";
        radice.classList.add("rq-in-mano"); // le cornici non si prendono il mouse
      });
      elenco.addEventListener("dragend", () => { radice.classList.remove("rq-in-mano"); mostraDove(null); });
      let ultima = "";
      addEventListener("dragover", (e) => {
        if (!inMano(e)) return;
        if (e.target.closest?.("#sidebar")) { mostraDove(null); ultima = ""; return; }
        e.preventDefault();
        e.stopPropagation();
        e.dataTransfer.dropEffect = "copy";
        const dove = `${e.clientX},${e.clientY}`; // il browser lo ripete anche a mano ferma
        if (dove !== ultima) mostraDove(bersaglio(e.clientX, e.clientY, null));
        ultima = dove;
      }, true);
      addEventListener("drop", (e) => {
        if (!inMano(e) || e.target.closest?.("#sidebar")) return;
        e.preventDefault();
        e.stopPropagation();
        mostraDove(null);
        radice.classList.remove("rq-in-mano");
        const conv = conversazioni.find((x) => x.id === e.dataTransfer.getData(TIPO));
        const b = conv && bersaglio(e.clientX, e.clientY, null);
        if (!b) return;
        if (b.centro && !conChat(conv.id)) { if (!apriIn(b.centro, conv)) apriConversazione(conv.id); }
        else accanto(conv, b.dove);
      }, true);
    }

    // --- Quello che gli altri file e gli altri riquadri chiedono qui -----------------------------------------------
    window.JackFinestre = {
      // Dai riquadri
      pronta(w) {
        const p = di(w);
        if (!p || p.pronta) return;
        p.pronta = true;
        clearTimeout(p.pazienza);
        p.el.querySelector(".rq-rotta")?.remove();
        p.el.classList.add("rq-pronta");
        vesti();
        p.poi?.();
        p.poi = null;
        if (p === attivo && !p.nascosto && (document.activeElement === document.body || document.activeElement === p.telaio || !inputPieno())) comandi(p).fuoco();
      },
      stato(w, s) {
        const p = di(w);
        if (!p) return;
        const finita = p.lavora && !s.lavora, altra = p.id !== s.id || p.vuota !== s.vuota;
        Object.assign(p, s);
        if (finita && p.nascosto) { p.novita = true; vesti(); }
        nomina(p);
        salva();
        if (TEAM) return;
        const c = s.id && conversazioni.find((x) => x.id === s.id);
        // Il titolo appena nato e' gia' nel riquadro: nell'elenco va subito, il server lo da' qualche secondo dopo.
        const battezzata = s.titolo && !c?.title;
        if (battezzata) {
          titoliInSospeso.set(s.id, s.titolo);
          setTimeout(() => titoliInSospeso.get(s.id) === s.titolo && titoliInSospeso.delete(s.id), 15000);
          if (c) c.title = s.titolo;
        }
        if (s.id && !c) { if (altra || battezzata) ricaricaElenco(true); } // nata adesso, col primo messaggio: entra nell'elenco
        else if (altra || battezzata) renderizzaConversazioni(true);
      },
      davanti: (w) => attiva(di(w)),
      chiudi: async (w, eliminata) => {
        const p = di(w);
        // I file non salvati se ne vanno col riquadro. La pagina principale no: resta sotto, com'e'.
        if (!eliminata && p && !p.qui && w.JackCode?.daSalvare?.()) {
          if (!(await w.chiediConferma({ titolo: "Chiudere questa sessione?",
            testo: "Ha modifiche non salvate: se la chiudi adesso le perdi.", ok: "Chiudi senza salvare", pericolo: true }))) return false;
          w.JackCode.consegnato();
          w.renderizzaConversazioni(); // se c'erano solo quelle adesso e' una sessione vuota (stato, qui sopra), e non resta nell'elenco
        }
        return chiudi(p, eliminata);
      },
      ingrandisci(w) {
        const p = di(w);
        if (!acceso || !p) return;
        grande = grande ? null : p;
        for (const x of tutti()) if (!grande) x.novita = false;
        attiva(p);
        disponi();
      },
      sposta,
      cambia(w, app) { // la scelta Chat | Code di un riquadro ancora vuoto
        const p = di(w);
        if (!p) return;
        if (p.qui) { const n = crea({ app }); sostituisci(qui, n); carica(n); }
        else {
          if (p.vuota && p.id) fetch(`/api/conversations/${p.id}?solo_vuota=1`, { method: "DELETE" }).catch(() => {});
          Object.assign(p, { app, id: "", titolo: "", vuota: true });
          carica(p);
        }
        segna();
        salva();
      },
      cerca(w) { // «Cerca» e' uno solo, al centro della pagina: apre nel riquadro da cui l'hai chiesto
        if (TEAM) return false;
        attiva(di(w));
        focus();
        apriCerca();
        return true;
      },
      voce(w) { // si parla con una chat alla volta
        if (!acceso) return;
        if (w === window) mostraQui();
        for (const p of tutti()) if (p !== di(w)) comandi(p)?.zitta();
      },
      suona(w) { for (const p of tutti()) if (p !== di(w)) comandi(p)?.inPausa(); }, // una sola voce di Jack alla volta
      // I conti dell'uso li legge la pagina principale (uso.js): un limite finito, o ripartito, si vede in ogni riquadro (limite.js).
      limite(crediti, piano) { for (const p of tutti()) if (!p.qui && p.pronta) p.telaio.contentWindow.JackLimite?.aggiorna(crediti, piano); },
      microfono: (usato) => dispatchEvent(new CustomEvent("jack-microfono", { detail: usato })),
      menu: () => (TEAM ? perId("tm-apri-menu")?.click() : apriSidebar()),
      impostazioni: (...a) => { if (window.apriImpostazioni) window.apriImpostazioni(...a); else location.href = `/chat?impostazioni=${a[0] || ""}`; },
      media: (...a) => { if (TEAM) return false; apriOverlayMedia(...a); return true; },
      // Dalla pagina
      nuova,
      accanto,
      guida(conv) { // una chat scelta dall'elenco o da «Cerca»
        if (!acceso) return false;
        const gia = conChat(conv.id);
        if (gia) { attiva(gia, { fuoco: true }); return true; }
        return apriIn(perApp(appDi(conv)), conv);
      },
      nuovaQui(progetto) { // «Nuova chat» e i «+» del menu
        if (!acceso || TEAM || modoProtetto) return false;
        const p = perApp(APP);
        attiva(p, { fuoco: true });
        if (p.qui) return false;
        if (p.app === APP && p.pronta) comandi(p).nuova(progetto);
        else { Object.assign(p, { app: APP, id: "", titolo: "", vuota: true }); carica(p); }
        return true;
      },
      nuovaIn(cartella) { // «+» su una cartella o un progetto di Code
        const p = acceso && perApp("code");
        if (!p || p.qui) return false;
        attiva(p, { fuoco: true });
        const fai = () => p.telaio.contentWindow.JackCode.nuovaIn(cartella);
        if (p.app === "code" && p.pronta) fai();
        else { p.poi = fai; if (p.app !== "code") { Object.assign(p, { app: "code", id: "", titolo: "", vuota: true }); carica(p); } }
        return true;
      },
      apreQui: (id) => !acceso || (!conChat(id) && !!perApp(APP).qui), // una voce del menu cambia questa pagina, o un altro riquadro?
      // La stessa domanda al server da piu' riquadri: una sola, e la risposta vale per tutti (finche' non e' piu' vecchia di «ms»).
      unaVolta(url, ms = 0) {
        const gia = prese.get(url);
        if (gia && Date.now() - gia.quando < Math.max(ms, 300)) return gia.arrivo.then((dai) => dai());
        const arrivo = fetch(url).then((r) => (r.ok ? r.text() : "null"), () => "null").then((t) => () => JSON.parse(t)); // a ognuno la sua copia
        prese.set(url, { quando: Date.now(), arrivo });
        return arrivo.then((dai) => dai());
      },
      tolta(id) { // eliminata o archiviata dal menu: il suo riquadro si chiude
        return chiudi(conChat(id), true);
      },
      // C'e' un Jack nuovo e la pagina vuole ricaricarsi (app-nuova.js): si puo' solo se in nessun riquadro c'e' qualcosa a meta'.
      liberi: () => tutti().every((p) => p.qui || comandi(p)?.libero?.() !== false),
      aperti: () => acceso,
      altrove: (id) => tutti().some((p) => !p.qui && p.id === id),
      vuota: (id) => acceso && tutti().some((p) => !p.qui && p.id === id && p.vuota),
      segna,
      mostraQui,
      daRiaprire: () => (acceso && tutti().includes(qui) ? qui.id : ""),
    };
    const prese = new Map();
    const inputPieno = () => !TEAM && document.activeElement === inputEl && !!inputEl.value.trim();
    riquadro(window.JackFinestre);

    // --- I tasti per aprirne una --- (in Jack Code no: accanto alla sessione c'e' il pannello, Lorenzo 26/12/2026)
    const nome = "Apri una chat accanto", conTasti = APP !== "code";
    const nuovaChat = perId("btn-nuova-chat");
    if (nuovaChat) {
      const riga = document.createElement("div");
      riga.className = "riga-nuova-chat";
      nuovaChat.before(riga);
      const b = conTasti && tasto(ICONE.accanto, nome, nuova);
      if (b) b.id = "btn-accanto";
      riga.append(nuovaChat, ...[window.JackTemporanee?.tastoMenu(), b].filter(Boolean));
    }
    const inAlto = tasto(ICONE.accanto, nome, nuova, "icona-azione rq-accanto-in-alto");
    if (TEAM) document.querySelector(".tm-testata .rq-tasti").before(inAlto);
    else if (conTasti) perId("btn-nuova-chat-header").before(inAlto);
    addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key === "\\" && conTasti) { e.preventDefault(); nuova(); }
    });

    // --- Tenere tutto al passo ---
    addEventListener("pointerdown", (e) => { if (acceso && e.target.closest?.("#tm-principale, .area-principale, .pannello-code, .lavagna")) attiva(qui); }, { capture: true, passive: true });
    area.addEventListener("focusin", () => { if (acceso && !attivo.qui && !radice.classList.contains("rq-senza-qui")) attiva(qui); });
    if (TEAM) menu.addEventListener("click", (e) => { if (e.target.closest("button, a")) mostraQui(); });
    else {
      tieniDOcchio(() => {
        const prima = qui.id, eraVuota = qui.vuota, lavorava = qui.lavora;
        guardaQui();
        if (lavorava && !qui.lavora && qui.nascosto && acceso) { qui.novita = true; vesti(); }
        if (acceso && (prima !== qui.id || eraVuota !== qui.vuota)) { segna(); salva(); }
      });
    }
    let attesa = 0;
    addEventListener("resize", () => {
      if (!acceso) return;
      attesa ||= requestAnimationFrame(() => { // le pagine nelle cornici misurano la larghezza su questa (aspetto.js)
        attesa = 0;
        for (const p of tutti()) { try { p.telaio?.contentWindow.misuraSullaMadre?.(); } catch { /* sta arrivando */ } }
        disponi({ anima: false });
      });
    });
    // Il menu si apre o si chiude: i riquadri scivolano al loro posto nuovo insieme a lui (coi riquadri il menu non ha la sua
    // dissolvenza dei margini: farebbe riscrivere tutte le chat a ogni fotogramma).
    let menuAperto = !menu.classList.contains("chiusa");
    new MutationObserver(() => {
      const adesso = !menu.classList.contains("chiusa");
      if (adesso === menuAperto) return;
      menuAperto = adesso;
      if (!acceso) return;
      const l = menu.offsetWidth * (daDestra() ? -1 : 1);
      disponi();
      if (!fermo()) menu.animate?.([{ transform: `translateX(${adesso ? -l : l}px)` }, { transform: "none" }], { duration: 240, easing: CURVA });
    }).observe(menu, { attributes: true, attributeFilter: ["class"] });
    new MutationObserver(() => { if (acceso && qui.posto) mettiQui(qui.posto); }).observe(document.body, { childList: true }); // un pannello appena nato

    // --- Ricaricata la pagina: ognuno torna dov'era --------------------------------------------------------------
    // Le misure subito, prima ancora di disegnare; le pagine nelle cornici con calma, dopo la chat di questa pagina.
    (() => {
      let s = null;
      try { s = JSON.parse(sessionStorage.getItem(chiave(APP)) || "null"); } catch { /* niente */ }
      if (!Array.isArray(s?.colonne)) return;
      const chiesta = new URLSearchParams(location.search).get("c"); // una chat chiesta apposta va in questa pagina
      const voci = s.colonne.flatMap((k) => k.righe);
      let mia = voci.find((v) => v.qui) || (TEAM ? null : voci.find((v) => v.app === APP));
      if (chiesta && !mia) mia = voci[0];
      const visti = new Set([chiesta || (mia?.id || "")]);
      const nuove = [];
      for (const k of s.colonne) {
        const righe = [];
        for (const v of k.righe) {
          if (v !== mia && ((v.id && visti.has(v.id)) || !["chat", "code"].includes(v.app))) continue;
          if (v.id) visti.add(v.id);
          righe.push({ v, peso: v.peso > 0 ? v.peso : 1 });
        }
        if (righe.length) nuove.push({ peso: k.peso > 0 ? k.peso : 1, righe });
      }
      if (nuove.reduce((n, k) => n + k.righe.length, 0) < 2) return;
      const fatti = new Map();
      colonne = nuove.map((k) => ({ peso: k.peso, righe: k.righe.map(({ v, peso }) => {
        const p = v === mia ? Object.assign(qui, { id: chiesta || v.id || "", titolo: v.titolo || "" }) : crea({ app: v.app, id: v.id || "", titolo: v.titolo || "" });
        fatti.set(v, p);
        return { peso, p };
      }) }));
      tornando = !TEAM && !!qui.id;
      attivo = fatti.get(voci[s.attivo]) || tutti()[0];
      grande = fatti.get(voci[s.grande]) || null;
      attivo.usato = ++giro;
      disponi({ anima: false });
      const parti = () => {
        const daFare = tutti().filter((p) => p.el).sort((a, b) => (b === attivo) - (a === attivo));
        daFare.forEach((p, i) => setTimeout(() => { if (tutti().includes(p) && !p.chiesta) carica(p); }, i * 250));
      };
      if (document.readyState === "complete") parti(); else addEventListener("load", () => setTimeout(parti, 60), { once: true });
    })();
  }

  if (radice.classList.contains("finestra")) dentro();
  else if (radice.classList.contains("computer")) fuori();
})();
