// Jack Code: pannello laterale.
// - File: siti .html (anteprima + codice), codice, .env... da vedere e modificare. Si apre da solo
//   quando Jack crea o mostra un file. Niente browser: il pannello non e' per navigare sui siti.
// - Schermo del PC: tasto «PC» in alto.
// - PC: compare SOLO se su questo computer il collegamento automatico non e' riuscito.
(function () {
  "use strict";
  if (!document.body.classList.contains("modo-code")) return;

  const pannello = document.getElementById("pannello-code");
  const viste = pannello.querySelectorAll(".pc-vista");
  const vistaPc = pannello.querySelector('[data-vista="pc"]');
  let timer = null;
  let serveCollegare = false;
  let vista = "file"; // file | schermo | pc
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
  }
  function apri(si) {
    pannello.hidden = !si;
    document.body.classList.toggle("pannello-code-aperto", si);
    localStorage.setItem("jack_code_pannello", si ? "1" : "0");
    clearInterval(timer);
    if (!si) { fermaDiretta(); return; }
    mostra(serveCollegare ? "pc" : vista === "pc" ? "file" : vista);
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
      return mostra("file");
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

  // --- File ---------------------------------------------------------------------------------
  const elencoSchede = document.getElementById("nav-schede");
  const btnPcVista = document.getElementById("nav-pc");
  const flNome = document.getElementById("fl-nome");
  const flStato = document.getElementById("fl-stato");
  const flModi = document.getElementById("fl-modi");
  const flPagina = document.getElementById("fl-anteprima");
  const flCodice = document.getElementById("fl-codice");
  const flSalva = document.getElementById("fl-salva");
  const flEditor = document.getElementById("fl-editor");
  const flRighe = document.getElementById("fl-righe");
  const flTesto = document.getElementById("fl-testo");
  const flVista = document.getElementById("fl-vista");
  const flVuoto = document.getElementById("fl-vuoto");
  const flNota = document.getElementById("fl-nota");
  const flAvvia = document.getElementById("fl-avvia");
  const flUscita = document.getElementById("fl-uscita");
  const flUscitaTitolo = document.getElementById("fl-uscita-titolo");
  const flUscitaCorpo = document.getElementById("fl-uscita-corpo");

  const aperti = []; // {percorso, nome, pc, originale, testo, sola, motivo, modo}
  let corrente = null;
  let timerAnteprima = 0;
  let timerStato = 0;
  const PAGINE = /\.(html?|svg)$/i;
  const LINGUAGGIO = (nome) => (/\.pyw?$/i.test(nome) ? "python" : /\.(m?js)$/i.test(nome) ? "javascript" : /\.sql$/i.test(nome) ? "sql" : "");
  const rientro = (f) => (/\.(py|pyw)$/i.test(f.nome) ? "    " : "  ");
  const sporco = (f) => f.testo !== f.originale;

  function iconaFile(nome) {
    const s = el("span", "nav-fav fl-icona", PAGINE.test(nome) ? "◧" : /\.(py|js|ts|json|css|sh|ps1|bat)$/i.test(nome) ? "{ }" : "≡");
    return s;
  }

  function disegnaSchede() {
    btnPcVista.setAttribute("aria-pressed", String(vista === "schermo"));
    elencoSchede.replaceChildren(...aperti.map((f) => {
      const attiva = vista === "file" && f === corrente;
      const s = el("div", "nav-scheda" + (attiva ? " attiva" : ""));
      const b = el("button", "nav-scheda-nome");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(attiva));
      b.title = f.percorso;
      b.append(iconaFile(f.nome), el("span", "", f.nome + (sporco(f) ? " •" : "")));
      b.onclick = () => { corrente = f; mostra("file"); disegnaFile(); };
      b.onauxclick = (e) => { if (e.button === 1) chiudiFile(f); };
      const x = el("button", "nav-scheda-chiudi", "✕");
      x.type = "button";
      x.title = "Chiudi il file";
      x.setAttribute("aria-label", "Chiudi " + f.nome);
      x.onclick = () => chiudiFile(f);
      s.append(b, x);
      return s;
    }));
    elencoSchede.querySelector(".attiva")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  function numeraRighe() {
    const n = flTesto.value.split("\n").length;
    if (flRighe.dataset.n !== String(n)) {
      flRighe.dataset.n = String(n);
      flRighe.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
    }
    flRighe.style.transform = `translateY(${-flTesto.scrollTop}px)`;
  }

  // Un indirizzo temporaneo locale (blob): la pagina resta isolata (sandbox) ma il server non la blocca.
  let indirizzoAnteprima = "";
  function disegnaAnteprima() {
    if (!corrente || corrente.modo !== "pagina") return;
    const tipo = /\.svg$/i.test(corrente.nome) ? "image/svg+xml" : "text/html";
    const nuovo = URL.createObjectURL(new Blob([corrente.testo], { type: tipo + ";charset=utf-8" }));
    flVista.src = nuovo;
    if (indirizzoAnteprima) URL.revokeObjectURL(indirizzoAnteprima);
    indirizzoAnteprima = nuovo;
  }

  function disegnaFile() {
    const f = corrente;
    flVuoto.hidden = Boolean(f);
    flEditor.hidden = !f || f.modo !== "codice";
    flVista.hidden = !f || f.modo !== "pagina";
    flModi.hidden = !f || !PAGINE.test(f.nome);
    flSalva.hidden = !f;
    flAvvia.hidden = !f || !LINGUAGGIO(f.nome);
    if (!f) flUscita.hidden = true;
    flNome.textContent = f ? f.nome : "";
    flNota.textContent = f ? f.motivo || "" : "";
    if (!f) { flStato.textContent = ""; flSalva.disabled = true; disegnaSchede(); return; }
    flPagina.setAttribute("aria-selected", String(f.modo === "pagina"));
    flCodice.setAttribute("aria-selected", String(f.modo === "codice"));
    if (flTesto.value !== f.testo) flTesto.value = f.testo;
    flTesto.readOnly = f.sola;
    flTesto.classList.toggle("sola", f.sola);
    if (f.modo === "pagina" && (flVista.dataset.file !== f.percorso || flVista.dataset.testo !== f.testo)) {
      flVista.dataset.file = f.percorso;
      flVista.dataset.testo = f.testo;
      disegnaAnteprima();
    }
    aggiornaStato();
    numeraRighe();
    disegnaSchede();
  }

  // --- Avvia: Python sul PC, JavaScript in una pagina isolata, SQL in un database in memoria ----------
  function uscita(titolo, nodo, errore) {
    flUscitaTitolo.textContent = titolo;
    flUscita.classList.toggle("errore", Boolean(errore));
    flUscitaCorpo.replaceChildren(nodo);
    flUscita.hidden = false;
  }
  const testoUscita = (t, cls) => el("pre", "fl-testo-uscita" + (cls ? " " + cls : ""), t);

  function tabella(r) {
    const t = el("table", "fl-tabella");
    const testa = el("tr");
    for (const c of r.colonne) testa.append(el("th", "", c));
    t.append(testa);
    for (const riga of r.righe) {
      const tr = el("tr");
      for (const v of riga) tr.append(el("td", v === null ? "nullo" : "", v === null ? "NULL" : String(v)));
      t.append(tr);
    }
    return t;
  }

  async function avviaSql(f) {
    const r = await postJson("/api/pannello/sql", { testo: f.testo });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) return uscita("SQL", testoUscita(d.error || "Non riesco a eseguirlo.", "errore"), true);
    const corpo = el("div");
    for (const x of d.risultati) {
      corpo.append(el("div", "fl-sql", x.sql));
      if (x.messaggio) corpo.append(testoUscita(x.messaggio));
      else {
        corpo.append(tabella(x));
        corpo.append(el("div", "fl-nota-righe", `${x.righe.length} righe${x.troncato ? " (ce ne sono altre: mostro le prime 200)" : ""}`));
      }
    }
    if (d.errore) corpo.append(testoUscita(d.errore, "errore"));
    if (!d.risultati.length && !d.errore) corpo.append(testoUscita("Niente da eseguire."));
    uscita("SQL", corpo, Boolean(d.errore));
  }

  async function avviaPython(f) {
    const corpo = new FormData();
    corpo.set("codice", f.testo);
    corpo.set("linguaggio", "python");
    const r = await fetch("/api/pc/esegui-codice", { method: "POST", body: corpo });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) return uscita("Python", testoUscita(d.error || "Non riesco ad avviarlo.", "errore"), true);
    const c = el("div");
    if (d.stdout) c.append(testoUscita(d.stdout));
    if (d.stderr) c.append(testoUscita(d.stderr, "errore"));
    if (!d.stdout && !d.stderr) c.append(testoUscita("(nessun output)"));
    c.append(el("div", "fl-nota-righe", d.codice_uscita === 0 ? "Finito senza errori" : d.codice_uscita == null ? "Interrotto" : `Finito con errore (codice ${d.codice_uscita})`));
    uscita("Python", c, d.codice_uscita !== 0);
  }

  let ascoltoJs = null;
  function avviaJs(f) {
    // Pagina isolata (sandbox, senza accesso a Jack): il testo della console torna qui con postMessage.
    const pagina = `<!doctype html><meta charset="utf-8"><body><script>
      const manda = (tipo, ...a) => parent.postMessage({ jackConsole: tipo, testo: a.map((x) => { try { return typeof x === "string" ? x : JSON.stringify(x); } catch { return String(x); } }).join(" ") }, "*");
      for (const k of ["log", "info", "warn", "error"]) console[k] = (...a) => manda(k, ...a);
      addEventListener("error", (e) => manda("error", e.message + " (riga " + e.lineno + ")"));
      addEventListener("unhandledrejection", (e) => manda("error", String(e.reason)));
    <\/script><script>` + f.testo.replace(/<\/script/gi, "<\\/script") + `<\/script>`;
    const righe = [];
    const c = el("div");
    uscita("JavaScript", c, false);
    if (ascoltoJs) window.removeEventListener("message", ascoltoJs.fn);
    document.getElementById("fl-js-iframe")?.remove();
    const fr = document.createElement("iframe");
    fr.id = "fl-js-iframe";
    fr.hidden = true;
    fr.setAttribute("sandbox", "allow-scripts");
    const fn = (e) => {
      if (e.source !== fr.contentWindow || !e.data || !e.data.jackConsole) return;
      righe.push(testoUscita(e.data.testo, e.data.jackConsole === "error" ? "errore" : e.data.jackConsole === "warn" ? "avviso" : ""));
      c.replaceChildren(...righe);
      flUscita.classList.toggle("errore", righe.some((x) => x.classList.contains("errore")));
    };
    ascoltoJs = { fn };
    window.addEventListener("message", fn);
    document.body.append(fr);
    fr.src = URL.createObjectURL(new Blob([pagina], { type: "text/html;charset=utf-8" }));
    setTimeout(() => { if (!righe.length) c.replaceChildren(testoUscita("(nessun output: usa console.log per scrivere qui)")); }, 1200);
  }

  async function avvia() {
    const f = corrente;
    const l = f && LINGUAGGIO(f.nome);
    if (!l) return;
    flAvvia.disabled = true;
    flAvvia.classList.add("in-corso");
    try {
      uscita(l === "python" ? "Python" : l === "sql" ? "SQL" : "JavaScript", testoUscita("In corso…"), false);
      if (l === "python") await avviaPython(f);
      else if (l === "sql") await avviaSql(f);
      else avviaJs(f);
    } catch (e) {
      uscita("Errore", testoUscita(String(e.message || e), "errore"), true);
    }
    flAvvia.disabled = false;
    flAvvia.classList.remove("in-corso");
  }
  flAvvia.addEventListener("click", avvia);
  document.getElementById("fl-uscita-chiudi").addEventListener("click", () => { flUscita.hidden = true; });

  function aggiornaStato(msg) {
    const f = corrente;
    clearTimeout(timerStato);
    flSalva.disabled = !f || f.sola || !sporco(f);
    flStato.classList.toggle("sporco", Boolean(f && sporco(f)));
    if (msg) {
      flStato.textContent = msg;
      timerStato = setTimeout(() => aggiornaStato(), 2600);
      return;
    }
    flStato.textContent = !f ? "" : f.sola ? "Solo lettura" : sporco(f) ? "Modifiche non salvate" : "";
  }

  async function salva() {
    const f = corrente;
    if (!f || f.sola || !sporco(f)) return;
    flSalva.disabled = true;
    const inviato = f.testo;
    try {
      const r = await postJson("/api/pannello/file", { percorso: f.percorso, testo: inviato, pc: f.pc });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || "Non sono riuscito a salvare.");
      f.originale = inviato;
      aggiornaStato("Salvato ✓");
    } catch (e) {
      aggiornaStato();
      flNota.textContent = e.message;
    }
    disegnaSchede();
  }

  function chiudiFile(f) {
    if (sporco(f) && !f.sola && !confirm(`«${f.nome}» ha modifiche non salvate. Chiudere lo stesso?`)) return;
    const i = aperti.indexOf(f);
    aperti.splice(i, 1);
    if (corrente === f) corrente = aperti[Math.min(i, aperti.length - 1)] || null;
    disegnaFile();
  }

  // Apre (o ricarica) un file. Un file che stai modificando non viene sovrascritto da quello di Jack.
  async function apriFile(percorso, pcNome) {
    let d;
    try {
      const r = await fetch("/api/pannello/file?percorso=" + encodeURIComponent(percorso) + "&pc_nome=" + encodeURIComponent(pcNome || ""));
      d = await r.json();
      if (!r.ok) throw new Error(d.error || "Non riesco ad aprire il file.");
    } catch (e) {
      flNota.textContent = e.message;
      return;
    }
    let f = aperti.find((x) => x.percorso === d.percorso);
    if (!f) {
      f = { percorso: d.percorso, nome: d.nome, pc: d.pc || "", modo: PAGINE.test(d.nome) ? "pagina" : "codice" };
      aperti.push(f);
    }
    if (f.testo !== undefined && sporco(f)) {
      f.motivo = "Jack ha cambiato questo file mentre lo modificavi: salva o chiudi per vedere la sua versione.";
    } else {
      Object.assign(f, { originale: d.testo, testo: d.testo, sola: d.sola_lettura, motivo: d.motivo });
    }
    corrente = f;
    if (pannello.hidden) { vista = "file"; apri(true); }
    else mostra("file");
    disegnaFile();
  }

  flTesto.addEventListener("input", () => {
    if (!corrente || corrente.sola) return;
    corrente.testo = flTesto.value;
    aggiornaStato();
    numeraRighe();
    disegnaSchede();
  });
  flTesto.addEventListener("scroll", numeraRighe);
  flTesto.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); salva(); return; }
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && corrente && LINGUAGGIO(corrente.nome)) { e.preventDefault(); avvia(); return; }
    if (e.key === "Tab" && corrente && !corrente.sola) {
      e.preventDefault();
      const r = rientro(corrente), a = flTesto.selectionStart, b = flTesto.selectionEnd;
      flTesto.setRangeText(r, a, b, "end");
      flTesto.dispatchEvent(new Event("input"));
    }
  });
  flSalva.addEventListener("click", salva);
  flPagina.addEventListener("click", () => { if (corrente) { corrente.modo = "pagina"; disegnaFile(); } });
  flCodice.addEventListener("click", () => { if (corrente) { corrente.modo = "codice"; disegnaFile(); } });
  btnPcVista.addEventListener("click", () => mostra(vista === "schermo" ? "file" : "schermo"));
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s" && !pannello.hidden && vista === "file" && corrente) { e.preventDefault(); salva(); }
  });
  window.addEventListener("beforeunload", (e) => { if (aperti.some((f) => sporco(f) && !f.sola)) { e.preventDefault(); e.returnValue = ""; } });

  // Jack crea, modifica o mostra un file: il pannello si apre da solo su quel file.
  window.addEventListener("jack-file", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    if (d && d.percorso) apriFile(d.percorso, d.pc);
  });
  // Sul telefono il pannello copre la chat: se Jack chiede un permesso, si toglie di mezzo.
  window.addEventListener("jack-conferma", () => { if (!pannello.hidden && window.innerWidth <= 900) apri(false); });

  document.getElementById("btn-pannello-code").addEventListener("click", () => apri(pannello.hidden));
  document.getElementById("pc-chiudi").addEventListener("click", () => apri(false));

  disegnaFile();
  if (localStorage.getItem("jack_code_pannello") === "1" && window.innerWidth > 900) apri(true);
  controllaCollegamento();
})();
