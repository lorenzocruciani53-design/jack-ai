// Jack Code: pannello laterale.
// - Browser: quello vero, sul PC, a schede (vedi navigatore.py). Se il PC non c'e' resta la
//   vista semplice scaricata dal server.
// - Schermo del PC: si apre dal «+».
// - PC: compare SOLO se su questo computer il collegamento automatico non e' riuscito.
(function () {
  "use strict";
  if (!document.body.classList.contains("modo-code")) return;

  const pannello = document.getElementById("pannello-code");
  const viste = pannello.querySelectorAll(".pc-vista");
  const vistaPc = pannello.querySelector('[data-vista="pc"]');
  const iframe = document.getElementById("pc-iframe");
  const urlEl = document.getElementById("pc-url");
  const esterno = document.getElementById("pc-url-esterno");
  let timer = null;
  let serveCollegare = false;
  let vista = "browser"; // browser | schermo | pc
  async function controllaCollegamento() {
    try {
      const s = await (await fetch("/api/pc/collegamento")).json();
      serveCollegare = Boolean(s.pc_qui && !s.agente?.configurato);
    } catch {
      return;
    }
    if (!pannello.hidden && serveCollegare) mostra("pc");
  }

  document.querySelector(".benvenuto-testo").textContent = "Cosa programmiamo oggi?";

  // --- Schermo in diretta ---------------------------------------------------------------
  const img = document.getElementById("diretta-img");
  const statoDiretta = document.getElementById("diretta-stato");
  const live = document.getElementById("diretta-live");
  const monitor = document.getElementById("diretta-monitor");
  const vetro = document.getElementById("diretta-vetro");
  const attesa = document.getElementById("diretta-attesa");
  const azione = document.getElementById("diretta-azione");
  const elencoSchermi = document.getElementById("diretta-pcs");
  let diretta = 0; // il giro in corso: cambiarlo ferma quello vecchio
  let impronta = "";
  let pcScelto = "";

  function segnaPc() {
    for (const b of elencoSchermi.children) b.setAttribute("aria-checked", String(b.textContent === pcScelto));
  }
  function scollegato(testo) {
    live.classList.remove("acceso");
    statoDiretta.textContent = "";
    img.hidden = true;
    attesa.hidden = false;
    attesa.lastElementChild.textContent = testo;
    impronta = "";
  }

  async function elencoPc() {
    try {
      const s = await (await fetch("/api/pc/stato")).json();
      const accesi = (s.remoto?.computer || []).filter((c) => c.acceso).map((c) => c.nome);
      if (!accesi.includes(pcScelto)) pcScelto = accesi[0] || "";
      elencoSchermi.replaceChildren(...accesi.map((n) => {
        const b = el("button", "", n);
        b.type = "button";
        b.setAttribute("role", "radio");
        b.onclick = () => { if (n === pcScelto) return; pcScelto = n; segnaPc(); togliZoom(); scollegato(`Passo a ${n}…`); };
        return b;
      }));
      elencoSchermi.hidden = accesi.length < 2;
      segnaPc();
    } catch { /* lo dira' il primo fotogramma */ }
  }

  function fermaDiretta() {
    diretta += 1;
    togliZoom();
    document.body.classList.remove("diretta-aperta");
  }

  async function avviaDiretta() {
    fermaDiretta();
    const mia = diretta;
    document.body.classList.add("diretta-aperta");
    scollegato("Cerco il tuo PC…");
    await elencoPc();
    // Un fotogramma alla volta: il prossimo si chiede solo quando questo e' arrivato.
    while (mia === diretta) {
      let pausa = monitor.classList.contains("lavora") ? 250 : 500; // piu' fluida mentre Jack agisce
      if (document.hidden) pausa = 1000;
      else {
        try {
          const chiesto = pcScelto;
          const r = await fetch("/api/pc/diretta?" + new URLSearchParams({ pc_nome: chiesto, h: impronta }));
          if (mia !== diretta) return;
          if (chiesto !== pcScelto) continue; // nel frattempo ha cambiato computer
          if (r.status === 200) {
            const dati = await r.blob();
            const vecchio = img.src;
            img.src = URL.createObjectURL(dati);
            if (vecchio.startsWith("blob:")) URL.revokeObjectURL(vecchio);
            img.hidden = false;
            attesa.hidden = true;
          }
          if (r.ok) {
            impronta = r.headers.get("X-Impronta") || "";
            live.classList.add("acceso");
            statoDiretta.textContent = pcScelto || "Questo PC";
          } else {
            scollegato((await r.json().catch(() => ({}))).error || "Schermo non disponibile.");
            pausa = 4000;
            elencoPc();
          }
        } catch {
          scollegato("Senza rete: riprovo…");
          pausa = 3000;
        }
      }
      await new Promise((ok) => setTimeout(ok, pausa));
    }
  }

  // Cosa sta facendo Jack, scritto sopra lo schermo mentre lo fa; la cornice si anima.
  window.addEventListener("jack-passo", (e) => {
    monitor.classList.add("lavora");
    azione.hidden = false;
    azione.lastElementChild.textContent = String(e.detail || "").replace(/…$/, "");
    azione.style.animation = "none";
    void azione.offsetWidth; // riparte l'entrata a ogni passo
    azione.style.animation = "";
  });
  window.addEventListener("jack-invio-finito", () => { monitor.classList.remove("lavora"); azione.hidden = true; });

  // Tocco sullo schermo: ingrandisce quel punto, un altro tocco torna intero.
  function togliZoom() { vetro.classList.remove("zoom"); img.style.transform = ""; }
  img.addEventListener("click", (e) => {
    if (vetro.classList.contains("zoom")) return togliZoom();
    const r = img.getBoundingClientRect();
    img.style.transformOrigin = `${((e.clientX - r.left) / r.width) * 100}% ${((e.clientY - r.top) / r.height) * 100}%`;
    img.style.transform = "scale(2.4)";
    vetro.classList.add("zoom");
  });
  document.getElementById("diretta-grande").addEventListener("click", () => document.body.classList.toggle("diretta-grande"));
  document.getElementById("diretta-intero").addEventListener("click", () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (monitor.requestFullscreen) monitor.requestFullscreen().catch(() => {});
    else document.body.classList.toggle("diretta-grande");
  });
  // Le idee pronte riempiono la casella: si inviano solo se lo decide chi scrive.
  document.getElementById("diretta-idee").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    const casella = document.getElementById("input-messaggio");
    if (!b || !casella) return;
    casella.value = (pcScelto && !elencoSchermi.hidden ? `Su ${pcScelto}: ` : "") + b.textContent;
    casella.dispatchEvent(new Event("input", { bubbles: true }));
    casella.focus();
  });
  // «Mostrami lo schermo»: il pannello si apre da solo, mentre Jack risponde.
  document.addEventListener("submit", (e) => {
    const casella = e.target.querySelector?.("#input-messaggio");
    if (casella && /(mostra|fammi vedere|visualizza|apri|guardare|vedere)[^.?!]{0,25}schermo/i.test(casella.value)) {
      apri(true);
      mostra("schermo");
    }
  }, true);

  function mostra(nome) {
    vista = nome;
    if (nome === "schermo") avviaDiretta();
    else fermaDiretta();
    for (const v of viste) v.hidden = v.dataset.vista !== nome;
    disegnaSchede();
    if (nome === "pc") aggiornaPc();
    if (nome === "browser") avviaBrowser();
    else fermaBrowser();
  }
  function apri(si) {
    pannello.hidden = !si;
    document.body.classList.toggle("pannello-code-aperto", si);
    localStorage.setItem("jack_code_pannello", si ? "1" : "0");
    clearInterval(timer);
    if (!si) { fermaDiretta(); fermaBrowser(); return; }
    mostra(serveCollegare ? "pc" : vista === "pc" ? "browser" : vista);
    timer = setInterval(() => { if (!document.hidden && vista === "pc") aggiornaPc(); }, 8000);
  }

  // --- PC -------------------------------------------------------------------------------
  function el(tag, cls, testo) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (testo != null) e.textContent = testo;
    return e;
  }

  const postJson = (url, corpo) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });

  async function aggiornaPc() {
    // Non ridisegnare mentre si sta scrivendo nel modulo (nome e password).
    if (vistaPc.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;
    let s;
    try {
      s = await (await fetch("/api/pc/collegamento")).json();
    } catch {
      return;
    }
    if (!s.pc_qui || s.agente?.configurato) {
      serveCollegare = false;
      return mostra("browser");
    }
    const f = el("form", "pc-form");
    const srv = el("input"); srv.value = "https://jack-ai-koka.onrender.com"; srv.setAttribute("aria-label", "Indirizzo di Jack online");
    const nome = el("input"); nome.placeholder = "Nome utente"; nome.autocomplete = "username";
    const pw = el("input"); pw.type = "password"; pw.placeholder = "Password"; pw.autocomplete = "current-password";
    const err = el("p", "pc-errore"); err.hidden = true;
    const vai = el("button", "pc-btn primario", "Collega questo PC");
    f.append(nome, pw, err, vai, el("small", "pc-testo", "Jack online: "), srv);
    f.onsubmit = async (e) => {
      e.preventDefault();
      vai.disabled = true;
      vai.textContent = "Mi collego… (può volerci un minuto)";
      const r = await postJson("/api/pc/collega-a-server", { server: srv.value, username: nome.value, password: pw.value });
      pw.value = "";
      vai.disabled = false;
      vai.textContent = "Collega questo PC";
      if (!r.ok) { err.textContent = (await r.json()).error || "Non riuscito"; err.hidden = false; return; }
      document.activeElement?.blur();
      setTimeout(controllaCollegamento, 2500);
    };
    vistaPc.replaceChildren(
      el("p", "pc-testo", "Di solito questo PC si collega da solo quando entri. Stavolta non è riuscito (per esempio perché online hai una password diversa): collegalo qui una volta sola. Nome e password non vengono salvati."),
      f,
    );
  }

  // --- Browser ---------------------------------------------------------------------------
  const barra = pannello.querySelector(".pc-barra-url");
  const vistaNav = document.getElementById("nav-vista");
  const navImg = document.getElementById("nav-img");
  const tastiera = document.getElementById("nav-tastiera");
  const btnScrivi = document.getElementById("nav-scrivi");
  const nota = document.getElementById("nav-nota");
  const caricamento = document.getElementById("pc-caricamento");
  const elencoSchede = document.getElementById("nav-schede");
  const suggerimenti = document.getElementById("nav-suggerimenti");
  const navAzione = document.getElementById("nav-azione");
  const btnPcVista = document.getElementById("nav-pc");
  const avanzamento = document.getElementById("nav-avanzamento");
  const segno = document.getElementById("nav-segno");
  const svuota = document.getElementById("nav-svuota");
  const TOCCO = window.matchMedia("(pointer: coarse)").matches;

  let vero = true; // il browser del PC risponde; altrimenti vista semplice
  let giroNav = 0;
  let sveglia = () => {};
  let foto = { h: "", w: 900, h_px: 700, attiva: "", url: "", schede: [] };
  let svelto = 0; // dopo un tocco si guarda piu' spesso
  let fila = Promise.resolve(); // le azioni partono una alla volta, nell'ordine in cui le fai

  async function chiama(corpo) {
    const r = await postJson("/api/navigatore", { ...corpo, pc_nome: pcScelto });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || "Il browser del PC non risponde.");
    return d;
  }
  let attesaPagina = 0;
  function caricaPagina(si) {
    clearTimeout(attesaPagina);
    avanzamento.classList.toggle("attivo", si);
    if (si) attesaPagina = setTimeout(() => caricaPagina(false), 12000);
  }
  function azioneNav(corpo) {
    if (["vai", "indietro", "avanti", "ricarica", "nuova"].includes(corpo.azione)) caricaPagina(true);
    const esito = fila.then(() => chiama({ scheda: foto.attiva, ...corpo })).then((d) => {
      svelto = Date.now() + 4000;
      sveglia();
      return d;
    }).catch((e) => { nota.textContent = e.message; caricaPagina(false); return null; });
    fila = esito;
    return esito;
  }

  function fermaBrowser() { giroNav += 1; sveglia(); }

  function modoVero(si, perche) {
    vero = si;
    vistaNav.hidden = !si || !foto.h;
    iframe.hidden = si;
    for (const id of ["nav-avanti", "nav-ricarica"]) document.getElementById(id).hidden = !si;
    nota.textContent = si ? "" : `${perche} Intanto vedi le pagine in modo semplice (senza accessi).`;
    disegnaSchede();
    if (!si && !iframe.srcdoc) vaiSemplice(localStorage.getItem("jack_code_url") || "https://it.wikipedia.org", { storia: false });
  }

  // Di sera le pagine si vedono scure come il resto di Jack; il tasto in alto le rimette chiare.
  const temaNav = document.getElementById("nav-tema");
  function pagineScure() {
    const scelta = localStorage.getItem("jack_nav_scuro");
    const si = scelta ? scelta === "1" : !getComputedStyle(document.documentElement).colorScheme.includes("light");
    temaNav.classList.toggle("scuro", si);
    temaNav.title = temaNav.ariaLabel = si ? "Pagine scure: tocca per vederle come sono" : "Rendi scure le pagine";
    return si;
  }
  temaNav.addEventListener("click", () => {
    localStorage.setItem("jack_nav_scuro", pagineScure() ? "0" : "1");
    pagineScure();
    foto.h = ""; // la prossima immagine va ridisegnata
    svelto = Date.now() + 4000;
    sveglia();
  });

  // Il puntatore di Jack: si vede dove sta cliccando e cosa sta facendo.
  const manoJack = document.getElementById("nav-jack");
  let ultimaMossa = 0;
  let viaMano = 0;
  function mostraJack(m) {
    if (!m || m.t === ultimaMossa) return;
    ultimaMossa = m.t;
    const r = navImg.getBoundingClientRect(), v = vistaNav.getBoundingClientRect();
    const x = r.left - v.left + (m.x / foto.w) * r.width, y = r.top - v.top + (m.y / foto.h_px) * r.height;
    manoJack.hidden = false;
    manoJack.querySelector("span").textContent = m.cosa;
    manoJack.classList.toggle("a-sinistra", x > r.width - 170);
    requestAnimationFrame(() => { manoJack.style.transform = `translate(${x}px, ${y}px)`; });
    manoJack.classList.remove("preme");
    void manoJack.offsetWidth; // fa ripartire il cerchio del clic
    manoJack.classList.add("preme");
    svelto = Date.now() + 5000;
    clearTimeout(viaMano);
    viaMano = setTimeout(() => { manoJack.hidden = true; }, 4500);
  }

  async function avviaBrowser() {
    fermaBrowser();
    const mio = giroNav;
    let guasti = 0; // un intoppo solo non basta per passare alla vista semplice
    if (!foto.h) { caricamento.hidden = false; caricamento.textContent = "Accendo il browser sul PC…"; }
    // Una richiesta alla volta: la prossima parte solo quando questa e' arrivata.
    while (mio === giroNav) {
      let pausa = Date.now() < svelto ? 150 : 700;
      if (document.hidden) pausa = 1500;
      else {
        try {
          const zona = vero && !vistaNav.hidden ? vistaNav : pannello.querySelector('[data-vista="browser"]');
          const d = await chiama({ azione: "guarda", w: Math.round(zona.clientWidth), h_px: Math.round(vistaNav.hidden ? zona.clientHeight - 90 : zona.clientHeight), impronta: foto.h, scuro: pagineScure(), nitido: Math.min(window.devicePixelRatio || 1, TOCCO ? 1.6 : 2) });
          if (mio !== giroNav) return;
          guasti = 0;
          const cambiata = d.attiva !== foto.attiva || d.url !== foto.url;
          foto = { ...foto, ...d };
          if (d.img) navImg.src = "data:image/jpeg;base64," + d.img;
          mostraJack(d.mossa);
          if (Date.now() > svelto - 3200) caricaPagina(false);
          if (!vero) modoVero(true);
          vistaNav.hidden = false;
          caricamento.hidden = true;
          if (cambiata || !elencoSchede.children.length) {
            if (document.activeElement !== urlEl) urlEl.value = d.url === "about:blank" ? "" : d.url;
            mostraSegno(d.url);
            esterno.href = /^https?:/.test(d.url) ? d.url : "#";
            if (cambiata) ricorda(d.url, d.titolo);
          }
          disegnaSchede();
          disegnaInizio(d.url === "about:blank");
        } catch (e) {
          if (mio !== giroNav) return;
          guasti += 1;
          if (guasti < 3 && vero) pausa = 700;
          else {
            caricamento.hidden = true;
            if (vero) modoVero(false, e.message);
            pausa = 6000;
          }
        }
      }
      await new Promise((ok) => { const t = setTimeout(ok, pausa); sveglia = () => { clearTimeout(t); ok(); }; });
    }
  }

  const ICONE = {
    cerca: '<svg viewBox="0 0 24 24" class="icona"><circle cx="11" cy="11" r="7.5"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    sicuro: '<svg viewBox="0 0 24 24" class="icona"><rect x="4.5" y="11" width="15" height="10" rx="2"/><path d="M8 11V7.5a4 4 0 0 1 8 0V11"/></svg>',
    mondo: '<svg viewBox="0 0 24 24" class="icona"><circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/></svg>',
    ora: '<svg viewBox="0 0 24 24" class="icona"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>',
  };
  function disegnoIcona(nome, classe) {
    const s = el("span", classe);
    s.innerHTML = ICONE[nome]; // disegni fissi scritti qui, mai testo di un sito
    return s;
  }
  function mostraSegno(url) {
    segno.innerHTML = ICONE[/^https:/.test(url || "") ? "sicuro" : /^http:/.test(url || "") ? "mondo" : "cerca"];
  }
  mostraSegno("");

  // L'iconcina del sito nella scheda; se non c'e', un mappamondo.
  function iconaSito(url) {
    let origine = "";
    try { if (/^https?:/.test(url)) origine = new URL(url).origin; } catch {}
    const riparo = disegnoIcona("mondo", "nav-fav");
    if (!origine) return riparo;
    const img = el("img", "nav-fav");
    img.alt = "";
    img.referrerPolicy = "no-referrer";
    img.onerror = () => img.replaceWith(riparo);
    img.src = origine + "/favicon.ico";
    return img;
  }

  // Le schede in alto: quelle del browser del PC, col «+» subito dopo.
  let firmaSchede = "";
  let ordine = []; // le schede nuove vanno a destra, come in un browser
  function inOrdine(schede) {
    ordine = ordine.filter((id) => schede.some((s) => s.id === id));
    ordine.push(...schede.map((s) => s.id).filter((id) => !ordine.includes(id)).reverse());
    return [...schede].sort((a, b) => ordine.indexOf(a.id) - ordine.indexOf(b.id));
  }
  function disegnaSchede() {
    btnPcVista.setAttribute("aria-pressed", String(vista === "schermo"));
    const voci = (vero && foto.schede.length ? inOrdine(foto.schede) : [{ id: "", titolo: "", url: "" }]).map((s) => ({
      id: s.id, url: s.url,
      nome: s.titolo && s.titolo !== "about:blank" ? s.titolo : s.url && s.url !== "about:blank" ? s.url.replace(/^https?:\/\/(www\.)?/, "") : "Nuova scheda",
      attiva: vista === "browser" && (!s.id || s.id === foto.attiva), chiudi: Boolean(vero && s.id),
    }));
    const firma = JSON.stringify(voci);
    if (firma === firmaSchede) return;
    firmaSchede = firma;
    elencoSchede.replaceChildren(...voci.map((v) => {
      const s = el("div", "nav-scheda" + (v.attiva ? " attiva" : ""));
      const b = el("button", "nav-scheda-nome");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(v.attiva));
      b.title = v.nome;
      b.append(iconaSito(v.url), el("span", "", v.nome));
      const chiudi = () => {
        if (foto.schede.length > 1) foto = { ...foto, schede: foto.schede.filter((t) => t.id !== v.id), attiva: v.id === foto.attiva ? "" : foto.attiva };
        foto = { ...foto, h: "" };
        azioneNav({ azione: "chiudi", scheda: v.id });
        disegnaSchede();
      };
      b.onclick = () => {
        if (v.id && v.id !== foto.attiva) { foto = { ...foto, attiva: v.id, h: "" }; azioneNav({ azione: "attiva", scheda: v.id }); }
        mostra("browser");
      };
      b.onauxclick = (e) => { if (e.button === 1 && v.chiudi) chiudi(); };
      s.append(b);
      if (v.chiudi) {
        const x = el("button", "nav-scheda-chiudi", "✕");
        x.type = "button";
        x.title = "Chiudi la scheda";
        x.setAttribute("aria-label", "Chiudi " + v.nome);
        x.onclick = chiudi;
        s.append(x);
      }
      return s;
    }));
    elencoSchede.querySelector(".attiva")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  async function nuovaScheda(url) {
    mostra("browser");
    if (!vero) { urlEl.value = url || ""; return url ? vaiSemplice(url) : urlEl.focus(); }
    const d = await azioneNav({ azione: "nuova", url });
    if (d) { foto = { ...foto, attiva: d.attiva, h: "" }; if (!url) { urlEl.value = ""; if (!TOCCO) urlEl.focus(); } }
  }
  document.getElementById("nav-piu").addEventListener("click", () => nuovaScheda(""));
  btnPcVista.addEventListener("click", () => mostra(vista === "schermo" ? "browser" : "schermo"));
  document.getElementById("nav-inizio-cerca").addEventListener("click", () => urlEl.focus());

  // --- Barra degli indirizzi: ultime ricerche e proposte mentre scrivi ---------------------
  const NOTI = [["Classeviva", "web.spaggiari.eu"]]; // il nome non somiglia all'indirizzo
  const recenti = () => { try { return JSON.parse(localStorage.getItem("jack_nav_recenti")) || []; } catch { return []; } };
  function ricorda(url, titolo) {
    if (!/^https?:/.test(url || "")) return;
    localStorage.setItem("jack_nav_recenti", JSON.stringify([[titolo || url, url], ...recenti().filter((r) => r[1] !== url)].slice(0, 20)));
  }
  let proposte = [];
  let scelta = -1;
  let chiedo = 0;
  function voceSuggerita(icona, nome, sotto, dove) {
    const b = el("button");
    b.type = "button";
    b.setAttribute("role", "option");
    const testi = el("span", "nav-voce");
    testi.append(el("strong", "", nome));
    if (sotto) testi.append(el("small", "", sotto));
    b.append(disegnoIcona(icona, "nav-voce-icona"), testi);
    b.dataset.dove = dove;
    b.addEventListener("pointerdown", (e) => e.preventDefault()); // la barra non perde il fuoco prima del clic
    b.onclick = () => { urlEl.value = dove; vaiDa(dove); };
    return b;
  }
  function disegnaSuggerimenti() {
    const testo = urlEl.value.trim();
    const q = /^https?:/.test(testo) && testo === foto.url ? "" : testo.toLowerCase(); // appena toccata: le ultime
    const visti = new Set();
    const siti = [...recenti(), ...(q ? NOTI : [])]
      .filter(([n, u]) => (!q || n.toLowerCase().includes(q) || u.toLowerCase().includes(q)) && !visti.has(u) && visti.add(u))
      .slice(0, q ? 3 : 6);
    const voci = [];
    if (q) voci.push(voceSuggerita("cerca", testo, "", testo));
    voci.push(...siti.map(([n, u]) => voceSuggerita(q ? "mondo" : "ora", n, u.replace(/^https?:\/\//, ""), u)));
    if (q) voci.push(...proposte.filter((p) => p.toLowerCase() !== q).map((p) => voceSuggerita("cerca", p, "", p)));
    scelta = -1;
    suggerimenti.replaceChildren(...voci);
    suggerimenti.hidden = !voci.length;
    svuota.hidden = !urlEl.value;
  }
  let pausaProposte = 0;
  function chiediProposte() {
    clearTimeout(pausaProposte);
    const testo = urlEl.value.trim();
    const mia = ++chiedo;
    if (!vero || testo.length < 2 || /^https?:|\.[a-z]{2,}(\/|$)/i.test(testo)) { proposte = []; return; }
    pausaProposte = setTimeout(async () => {
      try {
        const d = await chiama({ azione: "suggerisci", testo });
        if (mia !== chiedo || document.activeElement !== urlEl) return;
        proposte = d.proposte || [];
        disegnaSuggerimenti();
      } catch {}
    }, 180);
  }
  const inizio = document.getElementById("nav-inizio");
  const scrittaInizio = document.getElementById("nav-inizio-scritta");
  const FRASI = ["Dove andiamo?", "Cerco io, o cerchi tu?", "Apriamo un sito insieme?", "Dimmi cosa ti serve.", "Guardiamo qualcosa di nuovo?"];
  let frase = 0;
  let battuta = 0;
  // La frase si scrive da sola, resta un attimo, poi ne arriva un'altra. Gira solo quando si vede.
  function scriviFrase(lettere = 0) {
    const testo = FRASI[frase];
    scrittaInizio.textContent = testo.slice(0, lettere);
    if (lettere < testo.length) battuta = setTimeout(() => scriviFrase(lettere + 1), 45);
    else battuta = setTimeout(() => { frase = (frase + 1) % FRASI.length; scriviFrase(1); }, 2800);
  }
  function disegnaInizio(si) {
    if (inizio.hidden !== si) return;
    inizio.hidden = !si;
    clearTimeout(battuta);
    if (si) scriviFrase(1);
  }
  function vaiDa(testo) {
    suggerimenti.hidden = true;
    proposte = [];
    chiedo += 1;
    urlEl.blur();
    if (!testo.trim()) return;
    disegnaInizio(false);
    if (vero) { nota.textContent = ""; azioneNav({ azione: "vai", url: testo }); }
    else vaiSemplice(testo);
  }
  urlEl.addEventListener("focus", () => { urlEl.select(); proposte = []; disegnaSuggerimenti(); });
  urlEl.addEventListener("input", () => { disegnaSuggerimenti(); chiediProposte(); });
  urlEl.addEventListener("blur", () => { suggerimenti.hidden = true; svuota.hidden = true; });
  urlEl.addEventListener("keydown", (e) => {
    if (e.key === "Escape") return urlEl.blur();
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const voci = [...suggerimenti.children];
    if (!voci.length) return;
    scelta = (scelta + (e.key === "ArrowDown" ? 1 : -1) + voci.length) % voci.length;
    voci.forEach((v, i) => v.classList.toggle("scelta", i === scelta));
    urlEl.value = voci[scelta].dataset.dove;
  });
  svuota.addEventListener("pointerdown", (e) => e.preventDefault());
  svuota.addEventListener("click", () => { urlEl.value = ""; urlEl.focus(); proposte = []; disegnaSuggerimenti(); });
  barra.addEventListener("submit", (e) => { e.preventDefault(); vaiDa(urlEl.value); });
  document.getElementById("nav-avanti").addEventListener("click", () => azioneNav({ azione: "avanti" }));
  document.getElementById("nav-ricarica").addEventListener("click", () => azioneNav({ azione: "ricarica" }));
  document.getElementById("pc-indietro").addEventListener("click", () => {
    if (vero) return azioneNav({ azione: "indietro" });
    const prima = cronologia.pop();
    if (prima) vaiSemplice(prima, { storia: false });
  });

  // --- Toccare, scorrere e scrivere nella pagina ------------------------------------------
  function punto(e) {
    const r = navImg.getBoundingClientRect();
    return { x: Math.round(((e.clientX - r.left) / r.width) * foto.w), y: Math.round(((e.clientY - r.top) / r.height) * foto.h_px), r };
  }
  navImg.addEventListener("click", (e) => {
    const { x, y, r } = punto(e);
    const onda = el("span", "nav-onda");
    onda.style.left = `${e.clientX - r.left}px`;
    onda.style.top = `${e.clientY - r.top}px`;
    vistaNav.appendChild(onda);
    setTimeout(() => onda.remove(), 500);
    azzeraTastiera();
    if (!TOCCO) tastiera.focus({ preventScroll: true });
    tastiera.type = "text";
    azioneNav({ azione: "tocco", x, y }).then((d) => { if (d?.segreto) tastiera.type = "password"; });
  });
  let rotella = 0;
  let rotellaDove = null;
  function scorri(dy, x, y) {
    rotella += dy;
    rotellaDove = { x, y };
    if (scorri.inCorso) return;
    scorri.inCorso = true;
    setTimeout(() => {
      const quanto = Math.round(rotella);
      rotella = 0;
      scorri.inCorso = false;
      if (quanto) azioneNav({ azione: "rotella", dy: quanto, ...rotellaDove });
    }, 90);
  }
  navImg.addEventListener("wheel", (e) => { e.preventDefault(); const p = punto(e); scorri(e.deltaY, p.x, p.y); }, { passive: false });
  let dito = null;
  navImg.addEventListener("touchstart", (e) => { dito = e.touches[0].clientY; }, { passive: true });
  navImg.addEventListener("touchmove", (e) => {
    if (dito === null) return;
    e.preventDefault();
    const p = punto(e.touches[0]);
    scorri((dito - e.touches[0].clientY) * (foto.h_px / p.r.height), p.x, p.y);
    dito = e.touches[0].clientY;
  }, { passive: false });

  // La casella nascosta: si manda solo la differenza, cosi' funziona anche col correttore del telefono.
  let scritto = " ";
  function azzeraTastiera() { tastiera.value = scritto = " "; }
  azzeraTastiera();
  tastiera.addEventListener("input", () => {
    const ora = tastiera.value;
    let comune = 0;
    while (comune < scritto.length && comune < ora.length && scritto[comune] === ora[comune]) comune++;
    for (let i = comune; i < scritto.length; i++) azioneNav({ azione: "tasto", tasto: "Backspace" });
    if (ora.length > comune) azioneNav({ azione: "scrivi", testo: ora.slice(comune).replace(/\n/g, "") });
    scritto = ora;
    if (!ora) azzeraTastiera();
  });
  tastiera.addEventListener("keydown", (e) => {
    if (!["Enter", "Tab", "Escape", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Delete"].includes(e.key)) return;
    e.preventDefault();
    azioneNav({ azione: "tasto", tasto: e.key });
    azzeraTastiera();
  });
  btnScrivi.addEventListener("click", () => { azzeraTastiera(); tastiera.focus({ preventScroll: true }); });

  // Jack usa il browser: il pannello si apre da solo e scrive sopra cosa sta facendo.
  window.addEventListener("jack-passo", (e) => {
    const passo = String(e.detail || "");
    if (!/browser di Jack/i.test(passo)) return;
    if (pannello.hidden) { vista = "browser"; apri(true); } else mostra("browser");
    svelto = Date.now() + 15000;
    sveglia();
    navAzione.hidden = false;
    navAzione.lastElementChild.textContent = passo.replace(/…$/, "");
  });
  // Sul telefono il pannello copre la chat: se Jack chiede un permesso, si toglie di mezzo.
  window.addEventListener("jack-conferma", () => { if (!pannello.hidden && window.innerWidth <= 900) apri(false); });
  window.addEventListener("jack-invio-finito", () => { navAzione.hidden = true; svelto = Date.now() + 2000; sveglia(); });

  // --- Vista semplice (PC spento) ----------------------------------------------------------
  // La pagina la scarica il server (/api/code/pagina) e arriva senza script.
  const cronologia = [];
  let richiesta = 0;

  function normalizza(testo) {
    let url = (testo || "").trim();
    if (!url) return "";
    if (/^https?:\/\//i.test(url) || url.startsWith("cerca:")) return url;
    if (/^[\w-]+(\.[\w-]+)+(:\d+)?(\/|$)/.test(url)) return "https://" + url;
    return "cerca:" + url;
  }

  async function vaiSemplice(testo, { storia = true } = {}) {
    const url = normalizza(testo);
    if (!url) return;
    const mia = ++richiesta;
    const ricerca = url.startsWith("cerca:") ? url.slice(6) : "";
    const esternoUrl = ricerca ? "https://duckduckgo.com/?q=" + encodeURIComponent(ricerca) : url;
    urlEl.value = ricerca || url;
    esterno.href = esternoUrl;
    caricamento.hidden = false;
    caricamento.textContent = "Carico la pagina…";
    try {
      const r = await fetch("/api/code/pagina?" + (ricerca ? "q=" + encodeURIComponent(ricerca) : "url=" + encodeURIComponent(url)));
      const d = await r.json();
      if (mia !== richiesta) return;
      if (!r.ok) throw new Error(d.error || "Pagina non disponibile.");
      const dove = d.url || url;
      if (storia && localStorage.getItem("jack_code_url") && localStorage.getItem("jack_code_url") !== dove) {
        cronologia.push(localStorage.getItem("jack_code_url"));
      }
      urlEl.value = d.url || ricerca;
      esterno.href = d.url || esternoUrl;
      localStorage.setItem("jack_code_url", dove);
      iframe.srcdoc = d.html;
      caricamento.hidden = true;
    } catch (e) {
      if (mia !== richiesta) return;
      caricamento.textContent = e.message + " Puoi aprirla con ↗.";
    }
  }

  iframe.addEventListener("load", () => {
    const doc = iframe.contentDocument;
    if (!doc) return;
    doc.addEventListener("click", (e) => {
      const a = e.target.closest && e.target.closest("a[href]");
      if (!a) return;
      e.preventDefault();
      const href = a.href;
      if (/^https?:/i.test(href)) {
        if (href.split("#")[0] === (localStorage.getItem("jack_code_url") || "").split("#")[0] && href.includes("#")) {
          doc.getElementById(decodeURIComponent(href.split("#")[1]))?.scrollIntoView();
        } else vaiSemplice(href);
      }
    });
    doc.addEventListener("submit", (e) => {
      const f = e.target;
      e.preventDefault();
      if ((f.method || "get").toLowerCase() !== "get") {
        caricamento.hidden = false;
        caricamento.textContent = "Questo modulo funziona solo sul sito vero: aprilo con ↗.";
        return;
      }
      const dest = new URL(f.action || doc.baseURI, doc.baseURI);
      new FormData(f).forEach((v, k) => typeof v === "string" && dest.searchParams.set(k, v));
      vaiSemplice(dest.href);
    });
  });
  // I link nelle risposte di Jack Code si aprono in una scheda del pannello (con Ctrl: fuori).
  document.getElementById("messaggi").addEventListener("click", (e) => {
    const a = e.target.closest("a[target=_blank]");
    if (!a || e.ctrlKey || e.metaKey || !/^https?:/.test(a.href)) return;
    e.preventDefault();
    if (pannello.hidden) { vista = "browser"; apri(true); }
    nuovaScheda(a.href);
  });

  document.getElementById("btn-pannello-code").addEventListener("click", () => apri(pannello.hidden));
  document.getElementById("pc-chiudi").addEventListener("click", () => apri(false));

  if (localStorage.getItem("jack_code_pannello") === "1" && window.innerWidth > 900) apri(true);
  controllaCollegamento();
})();
