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
    if (nome === "file") caricaEsploraSeServe();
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

  // --- File: un piccolo editor ---------------------------------------------------------------
  const E = window.JackEditor;
  const $ = (id) => document.getElementById(id);
  const elencoSchede = $("nav-schede");
  const btnPcVista = $("nav-pc");
  const flNome = $("fl-nome"), flStato = $("fl-stato"), flModi = $("fl-modi");
  const flPagina = $("fl-anteprima"), flDividi = $("fl-dividi"), flCodice = $("fl-codice");
  const flSalva = $("fl-salva"), flAvvia = $("fl-avvia"), flCercaTasto = $("fl-cerca-tasto"), flFormatta = $("fl-formatta");
  const flEditor = $("fl-editor"), flLavoro = $("fl-lavoro"), flRighe = $("fl-righe");
  const flTesto = $("fl-testo"), flColori = $("fl-colori"), flTrovati = $("fl-trovati"), flRigaCorrente = $("fl-riga-corrente");
  const flVista = $("fl-vista"), flVuoto = $("fl-vuoto"), flNota = $("fl-nota");
  const flUscita = $("fl-uscita"), flUscitaTitolo = $("fl-uscita-titolo"), flUscitaCorpo = $("fl-uscita-corpo");
  const flCorpo = $("fl-corpo"), flEsplora = $("fl-esplora"), flElenco = $("fl-elenco");
  const flCerca = $("fl-cerca"), flCercaTesto = $("fl-cerca-testo"), flSostTesto = $("fl-sostituisci-testo");
  const flConta = $("fl-cerca-conta");

  const LINGUAGGIO = (nome) => (/\.pyw?$/i.test(nome) ? "python" : /\.(m?js)$/i.test(nome) ? "javascript" : /\.sql$/i.test(nome) ? "sql" : "");
  const aperti = []; // {percorso, nome, pc, originale, testo, sola, motivo, modo, lingua}
  let corrente = null;
  let timerStato = 0, timerAuto = 0, timerColori = 0, timerAnteprima = 0, timerGrande = 0;
  const PAGINE = /\.(html?|svg)$/i;
  const sporco = (f) => f.testo !== f.originale;
  const memo = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } };

  // ---- Aspetto: grandezza del testo e larghezza del pannello ---------------------------------
  let corpo = Math.min(20, Math.max(11, Number(memo("jack_ed_corpo")) || 13));
  function applicaCorpo() {
    flCorpo.style.setProperty("--fl-corpo", corpo + "px");
    flCorpo.style.setProperty("--fl-riga", Math.round(corpo * 1.6) + "px");
    memo("jack_ed_corpo", String(corpo));
    flRigaCorrente.style.height = Math.round(corpo * 1.6) + "px";
    aggiornaCursore();
  }
  $("fl-meno").addEventListener("click", () => { corpo = Math.max(11, corpo - 1); applicaCorpo(); });
  $("fl-piu").addEventListener("click", () => { corpo = Math.min(20, corpo + 1); applicaCorpo(); });

  function larghezza(px) {
    const v = Math.max(420, Math.min(window.innerWidth - 360, px));
    pannello.style.setProperty("--pc-larghezza", v + "px");
    memo("jack_pannello_larg", String(Math.round(v)));
  }
  if (Number(memo("jack_pannello_larg")) && window.innerWidth > 900) larghezza(Number(memo("jack_pannello_larg")));
  $("fl-largo").addEventListener("click", () => {
    const attuale = pannello.getBoundingClientRect().width;
    larghezza(attuale > 700 ? 600 : Math.min(1000, window.innerWidth * 0.7));
  });
  {
    const m = $("fl-maniglia");
    let giu = false;
    m.addEventListener("pointerdown", (e) => { giu = true; m.setPointerCapture(e.pointerId); document.body.classList.add("sta-ridimensionando"); });
    m.addEventListener("pointermove", (e) => { if (giu) larghezza(window.innerWidth - e.clientX); });
    const su = () => { giu = false; document.body.classList.remove("sta-ridimensionando"); };
    m.addEventListener("pointerup", su);
    m.addEventListener("pointercancel", su);
  }

  // ---- Schede ----------------------------------------------------------------------------
  function iconaFile(nome) {
    const l = E.lingua(nome);
    const t = PAGINE.test(nome) ? "◧" : l === "python" ? "Py" : l === "javascript" ? "JS" : l === "sql" ? "SQL" : l === "json" ? "{}" : l === "css" ? "#" : l === "env" ? "⚙" : "≡";
    return el("span", "nav-fav fl-icona", t);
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
      b.append(iconaFile(f.nome), el("span", "", f.nome), el("i", "fl-punto"));
      b.classList.toggle("sporca", sporco(f));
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

  // ---- Colori, numeri di riga, riga corrente -------------------------------------------------
  function colora() {
    const f = corrente;
    if (!f) return;
    flColori.innerHTML = E.evidenzia(f.testo, f.lingua); // il testo e' sempre escapato dentro evidenzia()
    numeraRighe();
    segnaTrovati();
  }
  function coloraConCalma() {
    cancelAnimationFrame(timerColori);
    const grande = corrente && corrente.testo.length > 60000;
    if (grande) { clearTimeout(timerGrande); timerGrande = setTimeout(colora, 120); }
    else timerColori = requestAnimationFrame(colora);
  }
  function numeraRighe() {
    const n = flTesto.value.split("\n").length;
    if (flRighe.dataset.n !== String(n)) {
      flRighe.dataset.n = String(n);
      flRighe.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
      flEditor.style.setProperty("--fl-cifre", String(String(n).length));
    }
    sincronizza();
  }
  function sincronizza() {
    const x = flTesto.scrollLeft, y = flTesto.scrollTop;
    flColori.style.transform = flTrovati.style.transform = `translate(${-x}px, ${-y}px)`;
    flRighe.style.transform = `translateY(${-y}px)`;
    aggiornaCursore();
  }
  function aggiornaCursore() {
    if (!corrente) return;
    const lh = Math.round(corpo * 1.6);
    const [r, c] = E.riga_colonna(flTesto.value, flTesto.selectionStart);
    $("fl-posizione").textContent = `Riga ${r}, col ${c}` + (flTesto.selectionEnd > flTesto.selectionStart ? ` · ${flTesto.selectionEnd - flTesto.selectionStart} selezionati` : "");
    flRigaCorrente.style.transform = `translateY(${14 + (r - 1) * lh - flTesto.scrollTop}px)`;
    flRigaCorrente.hidden = flTesto.selectionEnd > flTesto.selectionStart;
  }

  // ---- Anteprima della pagina ----------------------------------------------------------------
  // Un indirizzo temporaneo locale (blob): la pagina resta isolata (sandbox) ma il server non la blocca.
  let indirizzoAnteprima = "";
  function disegnaAnteprima() {
    const f = corrente;
    if (!f || f.modo === "codice" || !PAGINE.test(f.nome)) return;
    const tipo = /\.svg$/i.test(f.nome) ? "image/svg+xml" : "text/html";
    const nuovo = URL.createObjectURL(new Blob([f.testo], { type: tipo + ";charset=utf-8" }));
    flVista.src = nuovo;
    if (indirizzoAnteprima) URL.revokeObjectURL(indirizzoAnteprima);
    indirizzoAnteprima = nuovo;
    flVista.dataset.file = f.percorso;
    flVista.dataset.testo = f.testo;
  }
  function anteprimaConCalma() {
    clearTimeout(timerAnteprima);
    if (corrente && corrente.modo === "insieme") timerAnteprima = setTimeout(disegnaAnteprima, 380);
  }

  // ---- Disegno del file corrente --------------------------------------------------------------
  function disegnaFile() {
    const f = corrente;
    flVuoto.hidden = Boolean(f);
    flLavoro.hidden = !f;
    flCerca.hidden = !f || flCerca.dataset.aperta !== "1";
    flSalva.hidden = !f;
    flAvvia.hidden = !f || !LINGUAGGIO(f.nome);
    flCercaTasto.hidden = !f;
    flFormatta.hidden = !f || f.lingua !== "json" || f.sola;
    flModi.hidden = !f || !PAGINE.test(f.nome);
    $("fl-piede").hidden = !f;
    flNome.textContent = f ? f.nome : "";
    flNota.textContent = f ? f.motivo || "" : "";
    if (!f) { flStato.textContent = ""; flSalva.disabled = true; flUscita.hidden = true; disegnaSchede(); return; }
    const pagina = PAGINE.test(f.nome);
    const modo = pagina ? f.modo : "codice";
    flLavoro.dataset.modo = modo;
    flEditor.hidden = modo === "pagina";
    flVista.hidden = modo === "codice";
    for (const [b, m] of [[flPagina, "pagina"], [flDividi, "insieme"], [flCodice, "codice"]]) b.setAttribute("aria-selected", String(modo === m));
    if (flTesto.value !== f.testo) flTesto.value = f.testo;
    flTesto.readOnly = f.sola;
    flTesto.classList.toggle("sola", f.sola);
    $("fl-lingua").textContent = E.ETICHETTE[f.lingua] || "Testo";
    if (modo !== "codice" && (flVista.dataset.file !== f.percorso || flVista.dataset.testo !== f.testo)) disegnaAnteprima();
    colora();
    aggiornaStato();
    disegnaSchede();
    segnaNelElenco();
  }

  function aggiornaStato(msg) {
    const f = corrente;
    clearTimeout(timerStato);
    flSalva.disabled = !f || f.sola || !sporco(f);
    flStato.classList.toggle("sporco", Boolean(f && sporco(f)));
    if (msg) { flStato.textContent = msg; timerStato = setTimeout(() => aggiornaStato(), 2600); return; }
    flStato.textContent = !f ? "" : f.sola ? "Solo lettura" : sporco(f) ? "Modifiche non salvate" : "";
  }

  // ---- Salvataggio ---------------------------------------------------------------------------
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
      flNota.textContent = f.motivo || "";
      aggiornaStato("Salvato ✓");
    } catch (e) {
      aggiornaStato();
      flNota.textContent = e.message;
    }
    disegnaSchede();
  }
  const autosalva = $("fl-autosalva");
  autosalva.checked = memo("jack_ed_auto") === "1";
  autosalva.addEventListener("change", () => { memo("jack_ed_auto", autosalva.checked ? "1" : "0"); if (autosalva.checked) salva(); });

  function chiudiFile(f) {
    if (sporco(f) && !f.sola && !confirm(`«${f.nome}» ha modifiche non salvate. Chiudere lo stesso?`)) return;
    const i = aperti.indexOf(f);
    aperti.splice(i, 1);
    if (corrente === f) corrente = aperti[Math.min(i, aperti.length - 1)] || null;
    ricordaAperti();
    disegnaFile();
  }
  function ricordaAperti() {
    memo("jack_ed_aperti", JSON.stringify({ file: aperti.map((f) => ({ p: f.percorso, pc: f.pc })), corrente: corrente?.percorso || "" }));
  }

  // ---- Aprire un file ------------------------------------------------------------------------
  // Apre (o ricarica) un file. Un file che stai modificando non viene sovrascritto da quello di Jack.
  async function apriFile(percorso, pcNome, { silenzioso = false } = {}) {
    let d;
    try {
      const r = await fetch("/api/pannello/file?percorso=" + encodeURIComponent(percorso) + "&pc_nome=" + encodeURIComponent(pcNome || ""));
      d = await r.json();
      if (!r.ok) throw new Error(d.error || "Non riesco ad aprire il file.");
    } catch (e) {
      if (!silenzioso) flNota.textContent = e.message;
      return null;
    }
    let f = aperti.find((x) => x.percorso === d.percorso);
    if (!f) {
      f = { percorso: d.percorso, nome: d.nome, pc: d.pc || "", modo: PAGINE.test(d.nome) ? "pagina" : "codice", lingua: E.lingua(d.nome) };
      aperti.push(f);
    }
    if (f.testo !== undefined && sporco(f)) {
      f.motivo = "Jack ha cambiato questo file mentre lo modificavi: salva o chiudi per vedere la sua versione.";
    } else {
      Object.assign(f, { originale: d.testo, testo: d.testo, sola: d.sola_lettura, motivo: d.motivo });
    }
    if (!silenzioso) {
      corrente = f;
      if (pannello.hidden) { vista = "file"; apri(true); } else mostra("file");
    } else if (!corrente) corrente = f;
    ricordaAperti();
    disegnaFile();
    if (!silenzioso) caricaCartella(cartellaDi(f.percorso), f.pc, true);
    return f;
  }

  // ---- Esploratore -----------------------------------------------------------------------------
  let cartella = { percorso: "", voci: [], su: "", pc: "" };
  const sep = (p) => (p.includes("\\") && !p.includes("/") ? "\\" : p.includes("/") && !/^[A-Za-z]:\\/.test(p) ? "/" : "\\");
  const unisci = (base, nome) => base.replace(/[\\/]+$/, "") + sep(base) + nome;
  const cartellaDi = (p) => p.replace(/[\\/][^\\/]*$/, "") || p;
  const nomeDi = (p) => p.replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;

  async function caricaCartella(percorso, pcNome, soloSeNuova) {
    if (soloSeNuova && cartella.percorso === percorso) { segnaNelElenco(); return; }
    try {
      const r = await fetch("/api/pannello/cartella?percorso=" + encodeURIComponent(percorso || "") + "&pc_nome=" + encodeURIComponent(pcNome || ""));
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || "Non riesco a leggere la cartella.");
      cartella = d;
      disegnaElenco();
    } catch (e) {
      flElenco.replaceChildren(el("li", "fl-elenco-msg", e.message));
    }
  }

  function voceElenco(v) {
    const li = el("li", "fl-voce" + (v.cartella ? " cartella" : ""));
    li.setAttribute("role", "treeitem");
    const pieno = unisci(cartella.percorso, v.nome);
    li.dataset.percorso = pieno;
    li.style.setProperty("--i", String(Math.min(cartella.voci.indexOf(v), 14)));
    const b = el("button", "fl-voce-nome");
    b.type = "button";
    b.title = pieno;
    b.append(v.cartella ? el("span", "fl-voce-ico", "❯") : iconaFile(v.nome), el("span", "fl-voce-testo", v.nome));
    b.onclick = () => (v.cartella ? caricaCartella(pieno, cartella.pc) : apriFile(pieno, cartella.pc));
    const az = el("span", "fl-voce-azioni");
    const ren = el("button", "fl-ico piccolo", "✎"); ren.type = "button"; ren.title = "Rinomina"; ren.setAttribute("aria-label", "Rinomina " + v.nome);
    ren.onclick = (e) => { e.stopPropagation(); chiediNome(li, "Nuovo nome", v.nome, (nome) => operazione("rinomina", pieno, nome)); };
    const del = el("button", "fl-ico piccolo", "🗑"); del.type = "button"; del.title = "Metti nel Cestino"; del.setAttribute("aria-label", "Cestino: " + v.nome);
    del.onclick = (e) => { e.stopPropagation(); if (confirm(`Spostare «${v.nome}» nel Cestino? Lo puoi recuperare da lì.`)) operazione("cestino", pieno, ""); };
    az.append(ren, del);
    li.append(b, az);
    return li;
  }

  function disegnaElenco() {
    $("fl-esplora-nome").textContent = nomeDi(cartella.percorso);
    $("fl-esplora-nome").title = cartella.percorso;
    $("fl-su").disabled = !cartella.su;
    flElenco.replaceChildren(...(cartella.voci.length ? cartella.voci.map(voceElenco) : [el("li", "fl-elenco-msg", "Cartella vuota")]));
    segnaNelElenco();
  }
  function segnaNelElenco() {
    for (const li of flElenco.children) li.classList.toggle("attiva", Boolean(corrente) && li.dataset.percorso === corrente.percorso);
  }

  // Una riga con la casella dove scrivere un nome (per nuovo file, nuova cartella, rinomina).
  function chiediNome(dopo, segnaposto, iniziale, fatto) {
    flElenco.querySelector(".fl-nuovo")?.remove();
    const li = el("li", "fl-nuovo");
    const inp = el("input");
    inp.type = "text"; inp.value = iniziale || ""; inp.placeholder = segnaposto; inp.setAttribute("aria-label", segnaposto); inp.spellcheck = false;
    let chiuso = false;
    const fine = (ok) => { if (chiuso) return; chiuso = true; li.remove(); if (ok && inp.value.trim()) fatto(inp.value.trim()); };
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") fine(true); else if (e.key === "Escape") fine(false); });
    inp.addEventListener("blur", () => fine(false));
    li.append(inp);
    if (dopo && dopo.parentNode === flElenco) dopo.after(li); else flElenco.prepend(li);
    inp.focus();
    const punto = (iniziale || "").lastIndexOf(".");
    inp.setSelectionRange(0, punto > 0 ? punto : inp.value.length);
  }

  async function operazione(op, percorso, nome) {
    try {
      const r = await postJson("/api/pannello/operazione", { operazione: op, percorso, nome, pc: cartella.pc });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || "Non sono riuscito.");
      if (op === "nuovo_file") await apriFile(d.percorso, cartella.pc);
      if (op === "cestino") { const f = aperti.find((x) => x.percorso === percorso); if (f) { f.testo = f.originale; chiudiFile(f); } }
      if (op === "rinomina") { const f = aperti.find((x) => x.percorso === percorso); if (f && !sporco(f)) { aperti.splice(aperti.indexOf(f), 1); if (corrente === f) corrente = null; apriFile(unisci(cartellaDi(percorso), nome), cartella.pc); } }
      await caricaCartella(cartella.percorso, cartella.pc);
      flNota.textContent = "";
    } catch (e) {
      flNota.textContent = e.message;
    }
  }
  $("fl-nuovo-file").addEventListener("click", () => chiediNome(null, "nome.py", "", (n) => operazione("nuovo_file", cartella.percorso, n)));
  $("fl-nuova-cartella").addEventListener("click", () => chiediNome(null, "nome della cartella", "", (n) => operazione("nuova_cartella", cartella.percorso, n)));
  $("fl-aggiorna").addEventListener("click", () => caricaCartella(cartella.percorso, cartella.pc));
  $("fl-su").addEventListener("click", () => cartella.su && caricaCartella(cartella.su, cartella.pc));
  const tastoEsplora = $("fl-esplora-tasto");
  let esploraCaricata = false;
  function caricaEsploraSeServe() {
    if (flEsplora.hidden || esploraCaricata || cartella.percorso) return;
    esploraCaricata = true;
    caricaCartella("", "");
  }
  function mostraEsplora(si) {
    flEsplora.hidden = !si;
    tastoEsplora.setAttribute("aria-pressed", String(si));
    memo("jack_ed_esplora", si ? "1" : "0");
    if (si && !pannello.hidden) caricaEsploraSeServe();
  }
  tastoEsplora.addEventListener("click", () => mostraEsplora(flEsplora.hidden));

  // ---- Scrivere: scorciatoie da editor ------------------------------------------------------
  // Si scrive con execCommand: cosi' Ctrl+Z annulla anche le scorciatoie.
  function applica(r) {
    if (!r) return false;
    flTesto.focus();
    flTesto.setSelectionRange(r.da, r.a);
    let fatto = false;
    try { fatto = document.execCommand("insertText", false, r.inserisci); } catch { /* si ripiega sotto */ }
    if (!fatto || flTesto.value.slice(r.da, r.da + r.inserisci.length) !== r.inserisci) flTesto.setRangeText(r.inserisci, r.da, r.a, "end");
    if (r.sel) flTesto.setSelectionRange(r.sel[0], r.sel[1]);
    flTesto.dispatchEvent(new Event("input"));
    return true;
  }

  function dopoModifica() {
    const f = corrente;
    if (!f || f.sola) return;
    f.testo = flTesto.value;
    aggiornaStato();
    coloraConCalma();
    anteprimaConCalma();
    disegnaSchede();
    if (flCerca.dataset.aperta === "1") cercaSubito(false);
    clearTimeout(timerAuto);
    if (autosalva.checked && sporco(f)) timerAuto = setTimeout(salva, 1400);
  }
  flTesto.addEventListener("input", dopoModifica);
  flTesto.addEventListener("scroll", sincronizza);
  for (const ev of ["keyup", "click", "focus"]) flTesto.addEventListener(ev, aggiornaCursore);
  document.addEventListener("selectionchange", () => { if (document.activeElement === flTesto) aggiornaCursore(); });

  flTesto.addEventListener("keydown", (e) => {
    const f = corrente;
    if (!f || e.isComposing) return;
    const mod = e.ctrlKey || e.metaKey, k = e.key;
    const a = flTesto.selectionStart, b = flTesto.selectionEnd, t = flTesto.value;
    if (mod && k.toLowerCase() === "s") { e.preventDefault(); salva(); return; }
    if (mod && k === "Enter" && LINGUAGGIO(f.nome)) { e.preventDefault(); avvia(); return; }
    if (mod && k.toLowerCase() === "f") { e.preventDefault(); apriCerca(false); return; }
    if (mod && k.toLowerCase() === "h") { e.preventDefault(); apriCerca(true); return; }
    if (mod && k.toLowerCase() === "g") { e.preventDefault(); vaiARiga(); return; }
    if (f.sola) return;
    let r = null;
    if (mod && k === "/") r = E.commento(t, a, b, f.nome);
    else if (mod && k.toLowerCase() === "d") r = E.duplica(t, a, b);
    else if (mod && e.shiftKey && k.toLowerCase() === "k") r = E.eliminaRiga(t, a, b);
    else if (e.altKey && (k === "ArrowUp" || k === "ArrowDown")) r = E.sposta(t, a, b, k === "ArrowUp");
    else if (k === "Tab" && !mod) r = E.tab(t, a, b, f.nome, e.shiftKey);
    else if (k === "Enter" && !mod && !e.shiftKey) r = E.invio(t, a, b, f.nome);
    else if (k === "Backspace" && !mod) r = E.backspace(t, a, b);
    else if (k.length === 1 && !mod && !e.altKey) r = E.carattere(t, a, b, k);
    if (r) { e.preventDefault(); applica(r); }
  });

  function vaiARiga() {
    const n = Number(prompt("Vai alla riga:", ""));
    if (!n || n < 1) return;
    const righe = flTesto.value.split("\n");
    const dest = Math.min(n, righe.length);
    const pos = righe.slice(0, dest - 1).reduce((s, r) => s + r.length + 1, 0);
    flTesto.focus();
    flTesto.setSelectionRange(pos, pos);
    flTesto.scrollTop = Math.max(0, (dest - 4) * Math.round(corpo * 1.6));
    aggiornaCursore();
  }

  flFormatta.addEventListener("click", () => {
    if (!corrente || corrente.sola) return;
    try {
      const bello = JSON.stringify(JSON.parse(flTesto.value), null, 2) + "\n";
      applica({ da: 0, a: flTesto.value.length, inserisci: bello, sel: [0, 0] });
    } catch (e) {
      flNota.textContent = "Il JSON non è valido: " + e.message;
    }
  });

  // ---- Cerca e sostituisci ---------------------------------------------------------------------
  let trovati = [], indiceTrovato = -1;
  const opzioniCerca = () => ({ maiuscole: $("fl-cerca-maiusc").getAttribute("aria-pressed") === "true", regex: $("fl-cerca-regex").getAttribute("aria-pressed") === "true" });
  function apriCerca(conSostituisci) {
    if (!corrente) return;
    flCerca.dataset.aperta = "1";
    flCerca.hidden = false;
    $("fl-sostituisci-riga").hidden = corrente.sola || (!conSostituisci && !flSostTesto.value && flCerca.dataset.sost !== "1");
    if (conSostituisci) { $("fl-sostituisci-riga").hidden = corrente.sola; flCerca.dataset.sost = "1"; }
    const sel = flTesto.value.slice(flTesto.selectionStart, flTesto.selectionEnd);
    if (sel && !sel.includes("\n")) flCercaTesto.value = sel;
    flCercaTesto.focus();
    flCercaTesto.select();
    cercaSubito(true);
  }
  function chiudiCerca() {
    flCerca.dataset.aperta = "0";
    flCerca.hidden = true;
    trovati = [];
    segnaTrovati();
    flTesto.focus();
  }
  function cercaSubito(vai) {
    const r = E.trova(flTesto.value, flCercaTesto.value, opzioniCerca());
    trovati = r.trovati;
    if (indiceTrovato >= trovati.length || indiceTrovato < 0) indiceTrovato = trovati.length ? 0 : -1;
    if (vai && trovati.length) {
      // il primo risultato da dove sei con il cursore
      const dopo = trovati.findIndex(([x]) => x >= flTesto.selectionStart);
      indiceTrovato = dopo < 0 ? 0 : dopo;
    }
    flConta.textContent = r.errore || (flCercaTesto.value ? (trovati.length ? `${indiceTrovato + 1} di ${trovati.length}` : "Nessun risultato") : "");
    flConta.classList.toggle("nulla", Boolean(flCercaTesto.value) && !trovati.length);
    segnaTrovati();
    if (vai && trovati.length) mostraTrovato();
  }
  function segnaTrovati() {
    const t = flTesto.value;
    if (!trovati.length || flCerca.dataset.aperta !== "1") { flTrovati.innerHTML = ""; return; }
    let out = "", fine = 0;
    const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    trovati.forEach(([x, y], i) => {
      out += esc(t.slice(fine, x)) + `<mark class="${i === indiceTrovato ? "ora" : ""}">` + esc(t.slice(x, y)) + "</mark>";
      fine = y;
    });
    flTrovati.innerHTML = out + esc(t.slice(fine)) + "\n";
  }
  function mostraTrovato() {
    if (indiceTrovato < 0) return;
    const [x, y] = trovati[indiceTrovato];
    const [r, c] = E.riga_colonna(flTesto.value, x);
    const lh = Math.round(corpo * 1.6);
    const alto = (r - 1) * lh;
    if (alto < flTesto.scrollTop + lh || alto > flTesto.scrollTop + flTesto.clientHeight - lh * 2) flTesto.scrollTop = Math.max(0, alto - flTesto.clientHeight / 3);
    const largo = (corpo * 0.6) * c;
    if (largo < flTesto.scrollLeft || largo > flTesto.scrollLeft + flTesto.clientWidth - 40) flTesto.scrollLeft = Math.max(0, largo - flTesto.clientWidth / 3);
    flTesto.setSelectionRange(x, y);
    flConta.textContent = `${indiceTrovato + 1} di ${trovati.length}`;
    segnaTrovati();
    sincronizza();
  }
  function vaiTrovato(passo) {
    if (!trovati.length) return cercaSubito(true);
    indiceTrovato = (indiceTrovato + passo + trovati.length) % trovati.length;
    mostraTrovato();
  }
  flCercaTesto.addEventListener("input", () => cercaSubito(true));
  flCercaTesto.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); vaiTrovato(e.shiftKey ? -1 : 1); }
    else if (e.key === "Escape") chiudiCerca();
  });
  flSostTesto.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); sostituisciUno(); }
    else if (e.key === "Escape") chiudiCerca();
  });
  for (const id of ["fl-cerca-maiusc", "fl-cerca-regex"]) {
    $(id).addEventListener("click", (e) => { e.currentTarget.setAttribute("aria-pressed", String(e.currentTarget.getAttribute("aria-pressed") !== "true")); cercaSubito(true); });
  }
  $("fl-cerca-prec").addEventListener("click", () => vaiTrovato(-1));
  $("fl-cerca-succ").addEventListener("click", () => vaiTrovato(1));
  $("fl-cerca-chiudi").addEventListener("click", chiudiCerca);
  flCercaTasto.addEventListener("click", () => (flCerca.dataset.aperta === "1" ? chiudiCerca() : apriCerca(false)));
  function rimpiazzo(m) {
    const o = opzioniCerca();
    return o.regex ? m.replace(new RegExp(flCercaTesto.value, o.maiuscole ? "m" : "im"), flSostTesto.value) : flSostTesto.value;
  }
  function sostituisciUno() {
    if (!corrente || corrente.sola || !trovati.length) return;
    const [x, y] = trovati[indiceTrovato];
    applica({ da: x, a: y, inserisci: rimpiazzo(flTesto.value.slice(x, y)), sel: null });
    cercaSubito(false);
    if (trovati.length) { indiceTrovato = Math.min(indiceTrovato, trovati.length - 1); mostraTrovato(); }
  }
  $("fl-sostituisci-uno").addEventListener("click", sostituisciUno);
  $("fl-sostituisci-tutti").addEventListener("click", () => {
    if (!corrente || corrente.sola || !trovati.length) return;
    const n = trovati.length, t = flTesto.value;
    let out = "", fine = 0;
    for (const [x, y] of trovati) { out += t.slice(fine, x) + rimpiazzo(t.slice(x, y)); fine = y; }
    applica({ da: 0, a: t.length, inserisci: out + t.slice(fine), sel: null });
    cercaSubito(false);
    aggiornaStato(`${n} sostituzioni ✓`);
  });

  // ---- Modi della pagina -------------------------------------------------------------------------
  const impostaModo = (m) => { if (corrente) { corrente.modo = m; flVista.dataset.testo = ""; disegnaFile(); } };
  flPagina.addEventListener("click", () => impostaModo("pagina"));
  flDividi.addEventListener("click", () => impostaModo("insieme"));
  flCodice.addEventListener("click", () => impostaModo("codice"));

  // ---- Avvia: Python sul PC, JavaScript in una pagina isolata, SQL in un database in memoria ----------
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
    const c = el("div");
    for (const x of d.risultati) {
      c.append(el("div", "fl-sql", x.sql));
      if (x.messaggio) c.append(testoUscita(x.messaggio));
      else {
        c.append(tabella(x));
        c.append(el("div", "fl-nota-righe", `${x.righe.length} righe${x.troncato ? " (ce ne sono altre: mostro le prime 200)" : ""}`));
      }
    }
    if (d.errore) c.append(testoUscita(d.errore, "errore"));
    if (!d.risultati.length && !d.errore) c.append(testoUscita("Niente da eseguire."));
    uscita("SQL", c, Boolean(d.errore));
  }

  async function avviaPython(f) {
    const corpoForm = new FormData();
    corpoForm.set("codice", f.testo);
    corpoForm.set("linguaggio", "python");
    const r = await fetch("/api/pc/esegui-codice", { method: "POST", body: corpoForm });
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
    $("fl-js-iframe")?.remove();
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
  $("fl-uscita-chiudi").addEventListener("click", () => { flUscita.hidden = true; });

  // ---- Il resto del pannello ------------------------------------------------------------------------
  flSalva.addEventListener("click", salva);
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

  $("btn-pannello-code").addEventListener("click", () => apri(pannello.hidden));
  $("pc-chiudi").addEventListener("click", () => apri(false));

  // Alla riapertura tornano i file di prima (senza aprire il pannello e senza disturbare).
  async function ripristina() {
    let s;
    try { s = JSON.parse(memo("jack_ed_aperti") || "null"); } catch { s = null; }
    if (!s || !Array.isArray(s.file)) return;
    for (const x of s.file.slice(0, 8)) await apriFile(x.p, x.pc, { silenzioso: true });
    const f = aperti.find((x) => x.percorso === s.corrente);
    if (f) corrente = f;
    disegnaFile();
  }

  applicaCorpo();
  mostraEsplora(window.innerWidth > 900 && memo("jack_ed_esplora") !== "0");
  disegnaFile();
  if (localStorage.getItem("jack_code_pannello") === "1" && window.innerWidth > 900) apri(true);
  controllaCollegamento();
  ripristina();
})();
