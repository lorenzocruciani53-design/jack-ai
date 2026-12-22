// Piu' chat aperte insieme, in finestre che si sovrappongono (22/12/2026, Lorenzo: «le chat le posso sovrapporre, nel
// senso che si possono aprire piu' finestre»).
// - Computer: ogni finestra si sposta dalla barra col titolo, si ridimensiona dai bordi e va davanti con un clic.
// - Telefono: la finestra e' un foglio sopra la chat; le altre restano ridotte in alto. Si riduce trascinandola giu'.
// - Ridotta, resta una linguetta sopra la chat: gira mentre Jack ci lavora, ha un punto quando la risposta e' pronta.
// Dentro ogni finestra c'e' la chat vera (/chat?finestra=1), senza menu, novita', promemoria e Impostazioni: il server
// toglie quegli script (rotte_accesso.py), cosi' si apre in fretta e pesa poco. Le finestre si parlano gia' con la
// diretta (diretta.js): un messaggio scritto in una si vede anche dove la stessa chat e' aperta.
// Questo file gira in tutte e due le parti: nella pagina principale (fuori) e dentro la finestra (dentro).
(() => {
  if (document.documentElement.classList.contains("finestra")) dentro();
  else if (!document.body.classList.contains("app-code")) fuori();

  // ---------------------------------------------------------------- dentro la finestra
  function dentro() {
    const madre = (() => { try { return window.parent !== window ? window.parent.JackFinestre : null; } catch { return null; } })();
    if (!madre) { location.replace("/chat"); return; } // aperta da sola (indirizzo copiato): la chat normale
    const niente = () => {};
    // Quello che riguarda tutta l'app lo fa la pagina principale, una volta sola.
    window.apriSidebar = window.chiudiSidebar = window.compilaProfilo = window.chiediEmail = niente;
    window.apriImpostazioni = (...a) => window.parent.apriImpostazioni?.(...a);
    history.pushState = niente; // il tasto Indietro e' della pagina principale
    // La chat e' stata eliminata o non c'e' piu': la finestra si chiude, non passa a un'altra chat.
    window.apriLaPrimaDisponibile = async () => madre.chiudi(window, true);

    const invia = document.getElementById("btn-invia");
    let prima = "";
    function segnala() {
      const id = conversazioneAttivaId;
      const c = conversazioni.find((x) => x.id === id);
      if (c && (c.locked || c.protetta || c.nascosta)) { madre.chiudi(window, true); return; } // bloccata col PIN mentre era qui
      const stato = { id, titolo: c?.title || "", vuota: numMessaggi === 0 && !inviandoOra, lavora: /stop|occupato/.test(invia.className) };
      const ora = JSON.stringify(stato);
      if (!id || ora === prima) return;
      prima = ora;
      madre.stato(window, stato);
    }
    window.renderizzaConversazioni = segnala; // l'elenco qui non si vede: niente lavoro, solo il titolo aggiornato
    new MutationObserver(segnala).observe(invia, { attributes: true, attributeFilter: ["class"] });
    new MutationObserver(segnala).observe(document.getElementById("messaggi"), { childList: true });
    addEventListener("pointerdown", () => madre.davanti(window), { capture: true, passive: true });
    addEventListener("focus", () => madre.davanti(window));
    // I link alle pagine di Jack si aprono nella pagina principale, non dentro la finestra.
    addEventListener("click", (e) => {
      const a = e.target.closest?.("a[href]");
      if (a && a.origin === location.origin && !a.target && !a.hasAttribute("download") && !a.pathname.startsWith("/media/")) a.target = "_top";
    }, true);
    madre.pronta(window);
    segnala();
  }

  // ---------------------------------------------------------------- la pagina principale
  function fuori() {
    const TELEFONO = window.matchMedia("(max-width: 760px)");
    const MASSIMO = window.JACK_DISPOSITIVO_LEGGERO ? 3 : 5;
    const MIN_L = 300, MIN_A = 320, MARGINE = 8;
    const MEMORIA = "jack-finestre"; // solo per questa scheda del browser: ricaricando la pagina tornano dov'erano
    const fermo = () => document.documentElement.dataset.animazioni === "off" || !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const CURVA = "cubic-bezier(0.2, 0.8, 0.2, 1)";
    const svg = (d) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${d}</svg>`;
    const RIDUCI = svg('<line x1="6" y1="18" x2="18" y2="18"/>');
    const INTERA = svg('<polyline points="14 4 20 4 20 10"/><polyline points="10 20 4 20 4 14"/><line x1="20" y1="4" x2="14" y2="10"/><line x1="4" y1="20" x2="10" y2="14"/>');
    const CHIUDI = svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>');

    const strato = document.createElement("div");
    strato.id = "finestre";
    document.body.append(strato);
    const linguette = document.createElement("div");
    linguette.id = "finestre-ridotte";
    linguette.setAttribute("role", "group");
    linguette.setAttribute("aria-label", "Chat ridotte");
    linguette.hidden = true;
    document.getElementById("messaggi").before(linguette);

    let finestre = []; // dalla piu' indietro alla piu' avanti: {id, titolo, x, y, l, a, ridotta, lavora, novita, vuota, el, telaio, linguetta}
    const di = (w) => finestre.find((f) => f.telaio?.contentWindow === w);
    const conId = (id) => finestre.find((f) => f.id === id);
    const inVista = () => finestre.filter((f) => !f.ridotta);

    function salva() {
      try {
        sessionStorage.setItem(MEMORIA, JSON.stringify(finestre.filter((f) => !f.vuota)
          .map(({ id, titolo, x, y, l, a, ridotta }) => ({ id, titolo, x, y, l, a, ridotta }))));
      } catch { /* memoria spenta: al prossimo caricamento non tornano, tutto qui */ }
    }

    // --- Posto e misura (sul telefono li decide il CSS) ---
    function aPosto(f) {
      const L = innerWidth, A = innerHeight;
      f.l = Math.round(Math.max(Math.min(MIN_L, L - 2 * MARGINE), Math.min(f.l, L - 2 * MARGINE)));
      f.a = Math.round(Math.max(Math.min(MIN_A, A - 2 * MARGINE), Math.min(f.a, A - 2 * MARGINE)));
      // Puo' uscire dai lati, ma la barra col titolo resta sempre raggiungibile.
      f.x = Math.round(Math.max(120 - f.l, Math.min(f.x, L - 120)));
      f.y = Math.round(Math.max(0, Math.min(f.y, A - 48)));
      f.el.style.left = `${f.x}px`;
      f.el.style.top = `${f.y}px`;
      f.el.style.width = `${f.l}px`;
      f.el.style.height = `${f.a}px`;
    }
    function postoNuovo(f) {
      f.l = Math.min(440, innerWidth - 2 * MARGINE);
      f.a = Math.min(600, innerHeight - 2 * 24);
      // Una dietro l'altra, a scaletta, partendo da destra: si vede sempre che ce ne sono altre sotto.
      for (let i = 0; i < 12; i++) {
        f.x = innerWidth - f.l - 24 - 34 * i;
        f.y = 24 + 34 * (i % 5);
        if (!inVista().some((g) => g !== f && Math.abs(g.x - f.x) < 20 && Math.abs(g.y - f.y) < 20)) return;
      }
    }

    function ordina() {
      finestre.forEach((f, i) => { f.el.style.zIndex = i + 1; });
      const prima = inVista().pop();
      for (const f of finestre) f.el.classList.toggle("jf-davanti", f === prima);
    }
    function davanti(f) {
      if (!f || finestre[finestre.length - 1] === f) return;
      finestre = [...finestre.filter((g) => g !== f), f];
      ordina();
      salva();
    }

    function tasto(icona, titolo, fai) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "jf-tasto";
      b.innerHTML = icona;
      b.title = titolo;
      b.setAttribute("aria-label", titolo);
      b.addEventListener("click", (e) => { e.stopPropagation(); fai(); });
      return b;
    }

    function disegna(f) {
      const titolo = f.titolo || "Nuova chat";
      f.scritta.textContent = titolo;
      f.telaio.title = titolo;
      f.el.setAttribute("aria-label", titolo);
      f.el.classList.toggle("jf-lavora", !!f.lavora);
      if (f.linguetta) {
        f.linguetta.querySelector("span").textContent = titolo;
        f.linguetta.classList.toggle("jf-lavora", !!f.lavora);
        f.linguetta.classList.toggle("jf-risposta", !!f.novita);
      }
    }

    function carica(f) {
      if (f.caricata) return;
      f.caricata = true;
      // replace, non src: se no l'apertura diventa un passo della cronologia e Indietro torna li' invece di ridurre.
      f.telaio.contentWindow.location.replace(`/chat?finestra=1&c=${encodeURIComponent(f.id)}`);
    }

    function rotta(f) {
      const box = document.createElement("div");
      box.className = "jf-rotta";
      const p = document.createElement("p");
      p.textContent = "Adesso non riesco ad aprire questa chat.";
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = "Riprova";
      b.addEventListener("click", () => { box.remove(); f.caricata = false; f.el.classList.remove("jf-pronta"); carica(f); });
      box.append(p, b);
      f.el.querySelector(".jf-rotta")?.remove();
      f.el.append(box);
    }

    function monta(f) {
      const el = f.el = document.createElement("section");
      el.className = "jf";
      el.setAttribute("role", "dialog");
      const barra = document.createElement("header");
      barra.className = "jf-barra";
      f.scritta = document.createElement("span");
      f.scritta.className = "jf-titolo";
      barra.append(f.scritta,
        tasto(RIDUCI, "Riduci", () => riduci(f)),
        tasto(INTERA, "Apri a pagina intera", () => intera(f)),
        tasto(CHIUDI, "Chiudi", () => chiudi(f)));
      const t = f.telaio = document.createElement("iframe");
      t.className = "jf-telaio";
      t.allow = "microphone; camera; clipboard-read; clipboard-write; autoplay; fullscreen";
      t.addEventListener("load", () => {
        if (!f.caricata) return;
        el.classList.add("jf-pronta");
        let doc = null;
        try { doc = t.contentDocument; } catch { /* la pagina d'errore del browser: senza rete */ }
        if (doc?.getElementById("messaggi")) return;
        // Usciti dall'account: ci pensa la pagina principale. Altrimenti (senza rete, server che si aggiorna) si puo'
        // riprovare da qui; mai ricaricare tutto da soli, se no senza rete non si smetterebbe piu'.
        if (doc?.location?.pathname === "/") location.reload();
        else rotta(f);
      });
      el.append(barra, t);
      for (const lato of ["n", "s", "e", "w", "ne", "nw", "se", "sw"]) {
        const m = document.createElement("div");
        m.className = `jf-bordo jf-${lato}`;
        m.addEventListener("pointerdown", (e) => ridimensiona(f, lato, e));
        el.append(m);
      }
      barra.addEventListener("pointerdown", (e) => sposta(f, e));
      el.addEventListener("pointerdown", () => davanti(f), true);
      strato.append(el);
      disegna(f);
    }

    // --- Spostare e ridimensionare ---
    // Mentre si trascina si muove solo la trasformazione (la fa la scheda video, la chat dentro non si ridisegna) e le
    // finestre non prendono il mouse; la posizione vera si scrive alla fine.
    function trascina(e, muovi, fine) {
      const chi = e.currentTarget;
      const { clientX: x0, clientY: y0, pointerId } = e;
      let dx = 0, dy = 0, inCoda = false, mosso = false, finito = false;
      try { chi.setPointerCapture(pointerId); } catch { /* gia' rilasciato */ }
      document.body.classList.add("jf-in-mano");
      const passo = (ev) => {
        if (ev.pointerId !== pointerId) return;
        dx = ev.clientX - x0;
        dy = ev.clientY - y0;
        mosso ||= Math.abs(dx) + Math.abs(dy) > 3;
        if (!mosso || inCoda) return;
        inCoda = true;
        requestAnimationFrame(() => { inCoda = false; if (!finito) muovi(dx, dy); });
      };
      const basta = (ev) => {
        if (ev.pointerId !== pointerId) return;
        for (const [tipo, f] of [["pointermove", passo], ["pointerup", basta], ["pointercancel", basta]]) chi.removeEventListener(tipo, f);
        document.body.classList.remove("jf-in-mano");
        finito = true; // un fotogramma in ritardo non sposta piu' niente
        fine(mosso ? dx : 0, mosso ? dy : 0);
      };
      chi.addEventListener("pointermove", passo);
      chi.addEventListener("pointerup", basta);
      chi.addEventListener("pointercancel", basta);
    }

    function sposta(f, e) {
      if (e.button || e.target.closest("button")) return;
      davanti(f);
      if (TELEFONO.matches) {
        // Il foglio si tira giu' col dito: oltre un quarto si riduce, se no torna su.
        trascina(e, (dx, dy) => { f.el.style.transform = `translateY(${Math.max(0, dy)}px)`; }, (dx, dy) => {
          f.el.style.transform = "";
          if (dy > f.el.offsetHeight / 4 || dy > 160) riduci(f, dy);
          else if (dy > 0 && !fermo()) f.el.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], { duration: 240, easing: CURVA });
        });
        return;
      }
      e.preventDefault();
      trascina(e, (dx, dy) => { f.el.style.transform = `translate(${dx}px, ${Math.max(-f.y, dy)}px)`; }, (dx, dy) => {
        f.el.style.transform = "";
        f.x += dx;
        f.y += dy;
        aPosto(f);
        salva();
      });
    }

    function ridimensiona(f, lato, e) {
      if (e.button || TELEFONO.matches) return;
      e.preventDefault();
      e.stopPropagation();
      davanti(f);
      const { x, y, l, a } = f;
      const muovi = (dx, dy) => {
        if (lato.includes("e")) f.l = Math.max(MIN_L, l + dx);
        if (lato.includes("s")) f.a = Math.max(MIN_A, a + dy);
        if (lato.includes("w")) { f.l = Math.max(MIN_L, l - dx); f.x = x + l - f.l; }
        if (lato.includes("n")) { f.a = Math.max(MIN_A, a - Math.max(-y, dy)); f.y = y + a - f.a; }
        aPosto(f);
      };
      trascina(e, muovi, (dx, dy) => { muovi(dx, dy); salva(); });
    }

    // --- Aprire, ridurre, chiudere ---
    function compari(f, da) {
      f.el.hidden = false;
      if (fermo() || !f.el.animate) return;
      if (TELEFONO.matches) f.el.animate([{ transform: "translateY(60%)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 300, easing: CURVA });
      else {
        const r = f.el.getBoundingClientRect();
        const c = da?.width ? `translate(${da.left + da.width / 2 - r.left - r.width / 2}px, ${da.top - r.top - r.height / 2}px) scale(0.3)` : "translateY(14px) scale(0.96)";
        f.el.animate([{ transform: c, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: da ? 260 : 220, easing: CURVA });
      }
    }

    function mostra(f) {
      const da = f.linguetta?.getBoundingClientRect();
      if (TELEFONO.matches) for (const g of inVista()) if (g !== f) riduci(g); // un foglio alla volta
      f.ridotta = false;
      f.novita = false;
      togliLinguetta(f);
      carica(f);
      if (!TELEFONO.matches) aPosto(f);
      finestre = [...finestre.filter((g) => g !== f), f];
      compari(f, da);
      ordina();
      salva();
      if (!matchMedia("(pointer: coarse)").matches) f.telaio.contentWindow?.document.getElementById("input-messaggio")?.focus();
      avvisaIndietro();
    }

    function togliLinguetta(f) {
      f.linguetta?.remove();
      f.linguetta = null;
      linguette.hidden = !linguette.childElementCount;
    }

    function riduci(f, giaSceso = 0) {
      if (f.ridotta) return;
      f.ridotta = true;
      const chat = document.getElementById("messaggi");
      const inFondo = chat.scrollHeight - chat.scrollTop - chat.clientHeight < 60;
      const b = f.linguetta = document.createElement("button");
      b.type = "button";
      b.className = "jf-linguetta";
      b.append(document.createElement("i"), document.createElement("span"));
      b.addEventListener("click", () => mostra(f));
      linguette.append(b);
      linguette.hidden = false;
      if (inFondo) chat.scrollTop = chat.scrollHeight;
      disegna(f);
      ordina();
      salva();
      const via = () => { if (f.ridotta) f.el.hidden = true; };
      if (fermo() || !f.el.animate || f.el.hidden) { via(); } else {
        const r = f.el.getBoundingClientRect(), v = b.getBoundingClientRect();
        const verso = TELEFONO.matches ? "translateY(100%)" : `translate(${v.left + v.width / 2 - r.left - r.width / 2}px, ${v.top + v.height / 2 - r.top - r.height / 2}px) scale(0.12)`;
        f.el.animate([{ transform: `translateY(${giaSceso}px)`, opacity: 1 }, { transform: verso, opacity: 0 }], { duration: 220, easing: "ease-in" }).finished.then(via, via);
      }
      avvisaIndietro();
    }

    function chiudi(f, eliminata = false) {
      if (!finestre.includes(f)) return;
      // Aperta e mai usata: la chat vuota non resta nell'elenco (il server la toglie solo se e' davvero vuota).
      if (f.vuota && !eliminata) fetch(`/api/conversations/${f.id}?solo_vuota=1`, { method: "DELETE" }).then(() => ricaricaElenco()).catch(() => {});
      finestre = finestre.filter((g) => g !== f);
      togliLinguetta(f);
      ordina();
      salva();
      const via = () => f.el.remove();
      if (fermo() || !f.el.animate || f.el.hidden) via();
      else f.el.animate([{ transform: "none", opacity: 1 }, { transform: TELEFONO.matches ? "translateY(100%)" : "scale(0.96)", opacity: 0 }], { duration: 160, easing: "ease-in" }).finished.then(via, via);
      avvisaIndietro();
    }

    // Dalla finestra alla pagina principale. La risposta in corso continua: la pagina la riprende da dov'e'.
    async function intera(f) {
      const { id } = f;
      f.vuota = false;
      chiudi(f);
      if (!conversazioni.some((c) => c.id === id)) await ricaricaElenco();
      await apriConversazione(id);
    }

    function apri(conv, geometria) {
      const gia = conId(conv.id);
      if (gia) { mostra(gia); return gia; }
      if (finestre.length >= MASSIMO) {
        avviso(`Puoi tenere aperte ${MASSIMO} finestre insieme: chiudine una per aprirne un'altra.`);
        return null;
      }
      const f = { id: conv.id, titolo: conv.title || conv.titolo || "", x: 0, y: 0, l: 440, a: 600, ridotta: false, vuota: false, ...geometria };
      monta(f);
      if (!geometria) postoNuovo(f);
      f.el.hidden = true;
      finestre.push(f);
      return f;
    }

    async function apriChat(conv) {
      const eraQui = conv.id === conversazioneAttivaId;
      const f = apri(conv);
      if (!f) return;
      mostra(f);
      // Era la chat della pagina principale: passa nella finestra, e sotto se ne apre una nuova.
      if (eraQui) await nuovaConversazione(null);
    }

    let creando = false;
    async function nuova() {
      if (creando) return;
      if (finestre.length >= MASSIMO) { apri({ id: "" }); return; }
      creando = true;
      try {
        const r = await api("/api/conversations", { json: {} });
        if (!r.ok) { avviso(await erroreDa(r)); return; }
        const f = apri(await r.json());
        if (!f) return;
        f.vuota = true;
        mostra(f);
      } finally { creando = false; }
    }

    // --- Tasto Indietro del telefono: riduce il foglio (vedi chat-avvio.js) ---
    const foglio = () => (TELEFONO.matches ? inVista().pop() : null);
    function avvisaIndietro() { strato.classList.toggle("jf-foglio", !!foglio()); }

    window.JackFinestre = {
      apri: apriChat,
      nuova,
      // Toccando nell'elenco una chat che sta in una finestra, viene avanti quella.
      vaiA(id) {
        const f = conId(id);
        if (f) mostra(f);
        return !!f;
      },
      foglioAperto: () => !!foglio(),
      riduciFoglio: () => { const f = foglio(); if (f) riduci(f); },
      // Dalle finestre
      davanti: (w) => davanti(di(w)),
      chiudi: (w, eliminata) => { const f = di(w); if (f) chiudi(f, eliminata); },
      pronta: (w) => {
        const f = di(w);
        if (!f) return;
        f.el.classList.add("jf-pronta");
        if (!f.ridotta && finestre[finestre.length - 1] === f && !matchMedia("(pointer: coarse)").matches) w.document.getElementById("input-messaggio")?.focus();
      },
      stato(w, s) {
        const f = di(w);
        if (!f) return;
        const finita = f.lavora && !s.lavora;
        Object.assign(f, s);
        if (finita && f.ridotta) f.novita = true;
        disegna(f);
        salva();
      },
    };

    // «Nuova chat in una finestra»: accanto a «Nuova chat».
    const nuovaChat = document.getElementById("btn-nuova-chat");
    if (nuovaChat) {
      const riga = document.createElement("div");
      riga.className = "riga-nuova-chat";
      nuovaChat.before(riga);
      const b = tasto(IC.finestra, "Nuova chat in una finestra", () => { if (isMobile()) chiudiSidebar(); nuova(); });
      b.id = "btn-nuova-finestra";
      b.className = "icona-azione";
      riga.append(nuovaChat, b);
    }

    // Una chat trascinata dall'elenco alla pagina si apre in una finestra li' dove la lasci.
    const area = document.querySelector(".area-principale");
    const TIPO = "application/x-jack-chat";
    document.getElementById("elenco-conversazioni").addEventListener("dragstart", (e) => {
      const voce = e.target.closest?.(".voce-conversazione");
      if (!voce?.draggable) return;
      e.dataTransfer.setData(TIPO, voce.dataset.id);
      e.dataTransfer.effectAllowed = "copy";
    });
    const chatInMano = (e) => [...(e.dataTransfer?.types || [])].includes(TIPO);
    area.addEventListener("dragover", (e) => { if (chatInMano(e)) { e.preventDefault(); e.stopPropagation(); e.dataTransfer.dropEffect = "copy"; } }, true);
    area.addEventListener("drop", (e) => {
      if (!chatInMano(e)) return;
      e.preventDefault();
      e.stopPropagation();
      const conv = conversazioni.find((c) => c.id === e.dataTransfer.getData(TIPO));
      if (!conv) return;
      const { clientX, clientY } = e;
      apriChat(conv);
      const f = conId(conv.id);
      if (!f || TELEFONO.matches) return;
      f.x = Math.max(MARGINE, Math.min(clientX - f.l / 2, innerWidth - f.l - MARGINE)); // tutta dentro la pagina
      f.y = Math.max(MARGINE, Math.min(clientY - 20, innerHeight - f.a - MARGINE));
      aPosto(f);
      salva();
    }, true);

    // La pagina cambia misura (o si gira il telefono): le finestre restano raggiungibili.
    let attesa = 0;
    addEventListener("resize", () => {
      cancelAnimationFrame(attesa);
      attesa = requestAnimationFrame(() => {
        if (TELEFONO.matches) { for (const f of inVista().slice(0, -1)) riduci(f); }
        else for (const f of inVista()) aPosto(f);
        avvisaIndietro();
      });
    });
    // Tastiera del telefono aperta: il foglio si accorcia, cosi' la casella resta sopra la tastiera.
    const vista = window.visualViewport;
    const misura = () => {
      strato.style.setProperty("--jf-sopra", `${Math.max(0, Math.round(vista.offsetTop))}px`);
      strato.style.setProperty("--jf-sotto", `${Math.max(0, Math.round(innerHeight - vista.height - vista.offsetTop))}px`);
    };
    if (vista) for (const tipo of ["resize", "scroll"]) vista.addEventListener(tipo, () => { if (TELEFONO.matches) misura(); });

    // Ricaricata la pagina: le finestre tornano dov'erano, con calma, dopo la chat principale. Sul telefono, ridotte.
    let salvate = [];
    try { salvate = JSON.parse(sessionStorage.getItem(MEMORIA) || "[]"); } catch { /* niente */ }
    if (salvate.length) {
      addEventListener("load", () => setTimeout(() => {
        for (const s of salvate.slice(-MASSIMO)) {
          if (!s?.id || conId(s.id)) continue;
          const f = apri(s, { x: s.x || 0, y: s.y || 0, l: s.l || 440, a: s.a || 600 });
          if (!f) break;
          if (s.ridotta || TELEFONO.matches) riduci(f);
          else mostra(f);
        }
      }, 600), { once: true });
    }
  }
})();
