// Jack Code: pannello laterale.
// - PC: compare SOLO se su questo computer il collegamento automatico non e' riuscito.
// - Browser: un browser dentro l'app, accanto alla chat.
// - Attività: le sessioni di codice su cui Jack sta lavorando (continuano anche se chiudi l'app).
(function () {
  "use strict";
  if (!document.body.classList.contains("modo-code")) return;

  const pannello = document.getElementById("pannello-code");
  const viste = pannello.querySelectorAll(".pc-vista");
  const tab = pannello.querySelector(".pc-tab");
  const vistaPc = pannello.querySelector('[data-vista="pc"]');
  const vistaAtt = pannello.querySelector('[data-vista="attivita"]');
  const iframe = document.getElementById("pc-iframe");
  const urlEl = document.getElementById("pc-url");
  const esterno = document.getElementById("pc-url-esterno");
  let timer = null;
  let browserPronto = false;
  let serveCollegare = false;
  const tabPc = tab.querySelector('[data-val="pc"]');
  tabPc.hidden = true;
  const schedaScelta = () => {
    const t = localStorage.getItem("jack_code_tab") || "browser";
    return t === "pc" && !serveCollegare ? "browser" : t;
  };
  async function controllaCollegamento() {
    try {
      const s = await (await fetch("/api/pc/collegamento")).json();
      serveCollegare = Boolean(s.pc_qui && !s.agente?.configurato);
    } catch {
      return;
    }
    tabPc.hidden = !serveCollegare;
    if (!pannello.hidden && serveCollegare) mostra("pc");
  }

  document.querySelector(".benvenuto-testo").textContent = "Cosa programmiamo oggi?";

  // --- Schermo in diretta ---------------------------------------------------------------
  const img = document.getElementById("diretta-img");
  const statoDiretta = document.getElementById("diretta-stato");
  const sceltaPc = document.getElementById("diretta-pc");
  let diretta = 0; // il giro in corso: cambiarlo ferma quello vecchio
  let impronta = "";

  async function elencoPc() {
    try {
      const s = await (await fetch("/api/pc/stato")).json();
      const accesi = (s.remoto?.computer || []).filter((c) => c.acceso).map((c) => c.nome);
      const prima = sceltaPc.value;
      sceltaPc.replaceChildren(...accesi.map((n) => new Option(n, n)));
      if (accesi.includes(prima)) sceltaPc.value = prima;
      sceltaPc.hidden = accesi.length < 2;
    } catch { /* lo dira' il primo fotogramma */ }
  }

  function fermaDiretta() {
    diretta += 1;
    document.body.classList.remove("diretta-aperta");
  }

  async function avviaDiretta() {
    fermaDiretta();
    const mia = diretta;
    document.body.classList.add("diretta-aperta");
    impronta = "";
    statoDiretta.textContent = "Mi collego…";
    await elencoPc();
    // Un fotogramma alla volta: il prossimo si chiede solo quando questo e' arrivato.
    while (mia === diretta) {
      let pausa = 450;
      if (document.hidden) pausa = 1000;
      else {
        try {
          const q = new URLSearchParams({ pc_nome: sceltaPc.value || "", h: impronta });
          const r = await fetch("/api/pc/diretta?" + q);
          if (mia !== diretta) return;
          if (r.status === 200) {
            const dati = await r.blob();
            const vecchio = img.src;
            img.src = URL.createObjectURL(dati);
            if (vecchio.startsWith("blob:")) URL.revokeObjectURL(vecchio);
            img.hidden = false;
          }
          if (r.ok) {
            impronta = r.headers.get("X-Impronta") || "";
            statoDiretta.textContent = `● In diretta${sceltaPc.value ? " · " + sceltaPc.value : ""}`;
          } else {
            statoDiretta.textContent = (await r.json().catch(() => ({}))).error || "Schermo non disponibile.";
            img.hidden = true;
            impronta = "";
            pausa = 4000;
            elencoPc();
          }
        } catch {
          statoDiretta.textContent = "Senza rete: riprovo…";
          pausa = 3000;
        }
      }
      await new Promise((ok) => setTimeout(ok, pausa));
    }
  }
  sceltaPc.addEventListener("change", () => { impronta = ""; img.hidden = true; });
  document.getElementById("diretta-grande").addEventListener("click", () => document.body.classList.toggle("diretta-grande"));
  // «Mostrami lo schermo»: il pannello si apre da solo, mentre Jack risponde.
  document.addEventListener("submit", (e) => {
    const casella = e.target.querySelector?.("#input-messaggio");
    if (casella && /(mostra|fammi vedere|visualizza|apri|guardare|vedere)[^.?!]{0,25}schermo/i.test(casella.value)) {
      apri(true);
      mostra("schermo");
    }
  }, true);

  function mostra(nome) {
    if (nome === "schermo") avviaDiretta();
    else fermaDiretta();
    for (const v of viste) v.hidden = v.dataset.vista !== nome;
    for (const b of tab.children) b.classList.toggle("attivo", b.dataset.val === nome);
    localStorage.setItem("jack_code_tab", nome);
    if (nome === "pc") aggiornaPc();
    if (nome === "attivita") aggiornaAttivita();
    if (nome === "browser" && !iframe.srcdoc && !browserPronto) {
      browserPronto = true;
      vaiA(localStorage.getItem("jack_code_url") || "https://it.wikipedia.org", { storia: false });
    }
  }
  function apri(si) {
    pannello.hidden = !si;
    document.body.classList.toggle("pannello-code-aperto", si);
    localStorage.setItem("jack_code_pannello", si ? "1" : "0");
    clearInterval(timer);
    if (!si) fermaDiretta();
    if (si) {
      mostra(schedaScelta());
      timer = setInterval(() => {
        if (document.hidden) return;
        const t = schedaScelta();
        if (t === "pc") aggiornaPc();
        else if (t === "attivita") aggiornaAttivita();
      }, 8000);
    }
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
      tabPc.hidden = true;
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
  // La pagina la scarica il server (/api/code/pagina) e arriva senza script: cosi' si aprono
  // anche i siti che vietano di essere mostrati dentro un'altra app. Link e ricerche dentro
  // la pagina ripassano da qui.
  const caricamento = document.getElementById("pc-caricamento");
  const cronologia = [];
  let richiesta = 0;

  function normalizza(testo) {
    let url = (testo || "").trim();
    if (!url) return "";
    if (/^https?:\/\//i.test(url) || url.startsWith("cerca:")) return url;
    if (/^[\w-]+(\.[\w-]+)+(:\d+)?(\/|$)/.test(url)) return "https://" + url;
    return "cerca:" + url;
  }

  async function vaiA(testo, { storia = true } = {}) {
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
        } else vaiA(href);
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
      vaiA(dest.href);
    });
  });
  pannello.querySelector(".pc-barra-url").addEventListener("submit", (e) => { e.preventDefault(); vaiA(urlEl.value); });
  document.getElementById("pc-indietro").addEventListener("click", () => {
    const prima = cronologia.pop();
    if (prima) vaiA(prima, { storia: false });
  });
  // I link nelle risposte di Jack Code si aprono nel browser laterale (tenendo premuto Ctrl: nuova scheda).
  document.getElementById("messaggi").addEventListener("click", (e) => {
    const a = e.target.closest("a[target=_blank]");
    if (!a || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    apri(true);
    mostra("browser");
    vaiA(a.href);
  });

  // --- Attività --------------------------------------------------------------------------
  async function aggiornaAttivita() {
    let d;
    try {
      d = await (await fetch("/api/code/attivita")).json();
    } catch {
      return;
    }
    const voci = d.attivita || [];
    if (!voci.length) {
      vistaAtt.replaceChildren(el("p", "pc-testo", "Nessun lavoro in corso. Quando chiedi qualcosa a Jack, il lavoro continua sul server anche se chiudi l'app o cambi dispositivo: lo ritrovi qui e nella sessione."));
      return;
    }
    vistaAtt.replaceChildren(...voci.map((v) => {
      const b = el("button", "pc-attivita");
      b.append(el("span", "pc-rotella"), el("strong", "", v.titolo || "Sessione senza titolo"), el("small", "", `da ${Math.max(1, Math.round(v.secondi / 60))} min`));
      b.onclick = () => window.apriSessioneCode?.(v.id);
      return b;
    }));
  }

  tab.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) mostra(b.dataset.val); });
  document.getElementById("btn-pannello-code").addEventListener("click", () => apri(pannello.hidden));
  document.getElementById("pc-chiudi").addEventListener("click", () => apri(false));

  if (localStorage.getItem("jack_code_pannello") === "1" && window.innerWidth > 900) apri(true);
  controllaCollegamento();
})();
