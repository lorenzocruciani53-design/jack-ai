// Jack Code: i file del progetto accanto alla chat, un editor e «Avvia».
// I file stanno sul server (/api/codice/...); tutto quello che si avvia gira QUI, nel browser,
// dentro una cornice isolata (iframe sandbox senza allow-same-origin: niente cookie, niente
// accesso a Jack). Python (Pyodide) anche in un Worker, sempre dentro la cornice. Il server non esegue mai niente.
(function () {
  "use strict";

  const E = window.JackEditor;
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";
  const IC_CODICE = '<svg viewBox="0 0 24 24" class="icona"><polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="13.5" y1="5" x2="10.5" y2="19"/></svg>';
  const IC_PLAY = '<svg viewBox="0 0 24 24" class="icona"><polygon points="7 4 20 12 7 20 7 4" fill="currentColor" stroke="none"/></svg>';
  const IC_STOP = '<svg viewBox="0 0 24 24" class="icona"><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" stroke="none"/></svg>';
  const IC_X = '<svg viewBox="0 0 24 24" class="icona"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
  const IC_ALTRO = '<svg viewBox="0 0 24 24" class="icona"><circle cx="5" cy="12" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="19" cy="12" r="1.2"/></svg>';
  const IC_PIU = '<svg viewBox="0 0 24 24" class="icona"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>';
  const IC_FILE = '<svg viewBox="0 0 24 24" class="icona"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/></svg>';

  let account = null;
  let progetto = null;          // {id, nome}
  let file = new Map();         // percorso -> {testo, salvato, impronta} (impronta: la versione che hai aperto)
  let aperto = "";              // percorso nell'editor
  let vista = "codice";         // codice | esegui
  let timerSalva = 0, timerColori = 0;
  let worker = null;
  // Python gia' caricato da un «Avvia» finito: il prossimo parte subito invece di ricaricarlo (qualche secondo).
  // Con «Ferma» o un errore di caricamento si butta via e si riparte da capo.
  let pythonPronto = null;
  let ultimoAvvio = "";         // cosa e' stato avviato: si riavvia da solo quando Jack cambia i file

  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const estensione = (p) => (/\.([A-Za-z0-9]+)$/.exec(p || "") || [, ""])[1].toLowerCase();
  const mobile = () => window.matchMedia("(max-width: 760px)").matches;
  const COMPUTER = typeof JACK_COMPUTER === "undefined" || JACK_COMPUTER; // il pannello c'e' solo sui computer

  // ------------------------------------------------------------------ pannello
  const pannello = el("aside", "pannello-code");
  pannello.id = "pannello-code";
  pannello.hidden = true;
  pannello.setAttribute("aria-label", "Jack Code");
  pannello.innerHTML = `
    <div class="pc-testa">
      <span class="pc-titolo">${IC_CODICE}<span id="pc-nome"></span></span>
      <div class="segmenti pc-schede">
        <button type="button" data-vista="codice" class="selezionato">Codice</button>
        <button type="button" data-vista="esegui">Anteprima</button>
      </div>
      <button type="button" id="pc-avvia" class="pc-avvia" title="Avvia (Ctrl+Invio)">${IC_PLAY}<span>Avvia</span></button>
      <button type="button" id="pc-altro" class="icona-azione" title="Altro">${IC_ALTRO}</button>
      <button type="button" id="pc-chiudi" class="icona-azione" title="Chiudi il pannello">${IC_X}</button>
    </div>
    <div class="pc-corpo">
      <nav class="pc-file" id="pc-file" aria-label="File del progetto"></nav>
      <div class="pc-lavoro">
        <div class="pc-codice" id="pc-codice">
          <div class="pc-vuoto" id="pc-vuoto">
            <div class="pc-vuoto-titolo">Il progetto è vuoto</div>
            <div class="pc-vuoto-testo">Chiedi a Jack cosa costruire, per esempio «fammi un gioco del tris» o «uno script Python che conta le parole». I file compaiono qui.</div>
          </div>
          <div class="ed fl-colori" id="pc-ed" hidden>
            <div class="ed-righe"><pre id="pc-righe"></pre></div>
            <div class="ed-area"><pre class="ed-colori" id="pc-colori" aria-hidden="true"></pre><textarea id="pc-testo" spellcheck="false" autocapitalize="off" autocomplete="off" wrap="off" aria-label="Codice"></textarea></div>
          </div>
          <div class="pc-stato"><span id="pc-posizione"></span><span id="pc-salvato"></span></div>
        </div>
        <div class="pc-esegui" id="pc-esegui" hidden>
          <iframe id="pc-cornice" title="Anteprima" sandbox="allow-scripts allow-modals allow-forms allow-popups allow-pointer-lock"></iframe>
          <div class="pc-ingresso" id="pc-ingresso" hidden>
            <label for="pc-input">Risposte per <code>input()</code>, una per riga</label>
            <textarea id="pc-input" rows="2" spellcheck="false"></textarea>
          </div>
          <div class="pc-console" id="pc-console" aria-live="polite"></div>
        </div>
      </div>
    </div>`;
  document.body.appendChild(pannello);
  // Sul computer, a pannello chiuso: una linguetta in alto a destra per riaprirlo.
  const riapri = el("button", "pc-riapri", IC_CODICE + "<span>Codice</span>");
  riapri.type = "button";
  riapri.hidden = true;
  riapri.addEventListener("click", () => mostraPannello(true));
  document.querySelector(".area-principale")?.appendChild(riapri);

  const testo = $("pc-testo"), colori = $("pc-colori"), righe = $("pc-righe"), elencoFile = $("pc-file");
  const cornice = $("pc-cornice"), consoleEl = $("pc-console"), btnAvvia = $("pc-avvia");
  const btnSidebar = $("btn-jack-code"), badge = $("badge-jack-code"), btnHeader = $("btn-pannello-code");

  // ------------------------------------------------------------------ piano e pulsante nel menu
  function consentito() { return !!account?.jack_code; }
  // Jack Code compare nel menu solo a chi lo ha nel piano (o nella prova): agli altri lo si
  // racconta nella pagina dei piani, senza un pulsante che non si apre.
  function aggiornaPiano() {
    badge.hidden = true;
    btnSidebar.hidden = !account || !consentito();
  }
  // Il pulsante «Jack Code» del menu apre la sua schermata (static/jackcode.js).
  window.addEventListener("jack-account", (e) => {
    account = e.detail;
    aggiornaPiano();
    ultimoProgettoSegnalato = null; // ora si sa il piano: si ricontrolla la chat aperta
    segnalaProgettoAttivo();
  });

  // ------------------------------------------------------------------ apertura e chiusura
  let tornera = false; // l'ha chiuso un riquadro diventato stretto, non tu
  function mostraPannello(si) {
    tornera = false;
    if (si && (!progetto || !COMPUTER)) si = false; // niente pannello senza progetto, ne' su telefono e tablet
    pannello.hidden = !si;
    if (si) btnHeader.classList.remove("novita-file");
    riapri.hidden = si || !progetto || !COMPUTER;
    document.body.classList.toggle("con-codice", si);
  }
  btnHeader.addEventListener("click", () => mostraPannello(pannello.hidden));
  $("pc-chiudi").addEventListener("click", () => mostraPannello(false));
  // Aperta un'altra chat accanto (finestre.js) il codice coprirebbe questa: si fa da parte, e torna quando c'e' di nuovo posto.
  window.addEventListener("jack-riquadro", () => {
    if (riquadroStretto() && !pannello.hidden) { mostraPannello(false); tornera = true; }
    else if (!riquadroStretto() && tornera) mostraPannello(true);
  });

  async function entra(p) {
    salvaSubito();
    fermaEsecuzione();
    progetto = p;
    $("pc-nome").textContent = p.nome || "Progetto";
    btnHeader.hidden = !COMPUTER;
    file = new Map();
    aperto = "";
    disegnaFile();
    mostraFile("");
    mostraVista("codice");
    mostraPannello(!mobile() && !riquadroStretto());
    await caricaTutti();
    const scelto = [...file.keys()].find((k) => /(^|\/)index\.html$/i.test(k)) || [...file.keys()][0];
    if (scelto) mostraFile(scelto);
  }
  function esci() {
    salvaSubito();
    fermaEsecuzione();
    progetto = null;
    btnHeader.hidden = true;
    mostraPannello(false);
  }
  window.addEventListener("jack-progetto", (e) => {
    const p = e.detail;
    // Le sessioni su un PC lavorano sui file di quel computer: niente pannello dei file su Jack.
    if (p && p.tipo === "codice" && !p.luogo && consentito()) {
      if (p.id === progetto?.id) { $("pc-nome").textContent = p.nome; return; }
      entra(p);
    } else if (progetto) esci();
  });

  // ------------------------------------------------------------------ file
  async function caricaTutti() {
    if (!progetto) return;
    const id = progetto.id;
    const aperte = new Map([...file].map(([p, f]) => [p, f.impronta]));
    const r = await api(`/api/codice/${id}/tutti`, {}, false);
    if (!progetto || progetto.id !== id) return;
    if (!r.ok) { $("pc-vuoto").querySelector(".pc-vuoto-testo").textContent = await erroreDa(r); return; }
    const { file: dati = {}, impronte = {} } = await r.json();
    const nuova = new Map();
    for (const [p, t] of Object.entries(dati)) {
      const vecchio = file.get(p);
      // Una modifica tua non ancora salvata resta: al salvataggio si unisce a quella arrivata dal server. Anche una
      // salvata mentre arrivava l'elenco, che e' piu' nuova.
      const tua = vecchio && (vecchio.testo !== vecchio.salvato || vecchio.impronta !== aperte.get(p));
      nuova.set(p, tua ? vecchio : { testo: t, salvato: t, impronta: impronte[p] });
    }
    for (const [p, f] of file) if (!nuova.has(p) && f.testo !== f.salvato) nuova.set(p, f); // eliminato mentre ci scrivevi
    file = nuova;
    disegnaFile();
  }

  function ordinati() { return [...file.keys()].sort((a, b) => a.localeCompare(b, "it", { sensitivity: "base" })); }

  function disegnaFile() {
    elencoFile.innerHTML = "";
    for (const p of ordinati()) {
      const f = file.get(p);
      const b = el("button", "pc-voce" + (p === aperto ? " attivo" : "") + (f.testo !== f.salvato ? " sporco" : ""));
      b.type = "button";
      b.title = p;
      const parti = p.split("/");
      b.innerHTML = IC_FILE + (parti.length > 1 ? `<span class="pc-cartella">${esc(parti.slice(0, -1).join("/"))}/</span>` : "") + `<span class="pc-nome-file">${esc(parti.at(-1))}</span>`;
      b.addEventListener("click", () => { mostraFile(p); mostraVista("codice"); });
      b.addEventListener("contextmenu", (e) => { e.preventDefault(); menuFile(p, e.clientX, e.clientY); });
      const altro = el("span", "pc-voce-altro", IC_ALTRO);
      altro.title = "Rinomina o elimina";
      altro.addEventListener("click", (e) => { e.stopPropagation(); const r = altro.getBoundingClientRect(); menuFile(p, r.left, r.bottom + 4); });
      b.appendChild(altro);
      elencoFile.appendChild(b);
    }
    const nuovo = el("button", "pc-voce pc-nuovo", IC_PIU + "<span>Nuovo file</span>");
    nuovo.type = "button";
    nuovo.addEventListener("click", chiediNuovoFile);
    elencoFile.appendChild(nuovo);
    $("pc-vuoto").hidden = file.size > 0 || !!aperto;
  }

  function chiediNuovoFile() {
    const riga = el("div", "pc-voce pc-campo");
    const input = el("input");
    input.placeholder = "nome.ext";
    input.spellcheck = false;
    riga.innerHTML = IC_FILE;
    riga.appendChild(input);
    elencoFile.lastElementChild.replaceWith(riga);
    input.focus();
    let fatto = false;
    const conferma = async () => {
      if (fatto) return;
      fatto = true;
      const nome = input.value.trim();
      if (!nome) { disegnaFile(); return; }
      const chat = conversazioneAttivaId;
      const r = await usaSessione(chat, () => api(`/api/codice/${progetto.id}/file`, { method: "PUT", json: { percorso: nome, contenuto: "", vista: "", chat } }));
      if (r.status === 409 && file.has(nome)) { mostraFile(nome); avviso("Questo file c'era già: l'ho aperto."); return; }
      if (!r.ok) { avviso(await erroreDa(r)); disegnaFile(); return; }
      const { percorso, impronta } = await r.json();
      file.set(percorso, { testo: "", salvato: "", impronta });
      mostraFile(percorso);
      testo.focus();
    };
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); conferma(); }
      if (e.key === "Escape") { fatto = true; disegnaFile(); }
    });
    input.addEventListener("blur", conferma);
  }

  function menuFile(p, x, y) {
    mostraMenu(x, y, [
      { testo: "Rinomina", icona: IC.matita, azione: () => rinomina(p) },
      { testo: "Elimina", icona: IC.cestino, pericolo: true, azione: () => eliminaFile(p) },
    ]);
  }
  async function rinomina(p) {
    const nome = await window.chiediTesto({ titolo: "Rinomina il file", valore: p, ok: "Rinomina" });
    if (!nome || nome.trim() === p) return;
    await salva(p, true);
    const r = await api(`/api/codice/${progetto.id}/file`, { method: "PUT", json: { rinomina_da: p, percorso: nome.trim() } });
    if (!r.ok) { avviso(await erroreDa(r)); return; }
    const { percorso } = await r.json();
    file.set(percorso, file.get(p));
    file.delete(p);
    if (aperto === p) aperto = percorso;
    disegnaFile();
    mostraFile(aperto);
  }
  async function eliminaFile(p) {
    if (!(await confermaDecidi(`Eliminare ${p}? Non si può annullare.`, { titolo: "Eliminare il file?" }))) return;
    await salvataggi.get(file.get(p)); // un salvataggio ancora in viaggio lo rimetterebbe
    const r = await api(`/api/codice/${progetto.id}/file?percorso=${encodeURIComponent(p)}`, { method: "DELETE" });
    if (!r.ok && r.status !== 409) { avviso(await erroreDa(r)); return; } // 409: non c'era gia' piu'
    file.delete(p);
    if (aperto === p) aperto = "";
    disegnaFile();
    mostraFile(aperto || ordinati()[0] || "");
  }

  // ------------------------------------------------------------------ editor
  function mostraFile(p) {
    salvaSubito();
    aperto = p && file.has(p) ? p : "";
    $("pc-ed").hidden = !aperto;
    $("pc-vuoto").hidden = !!aperto || file.size > 0;
    if (!aperto) { $("pc-posizione").textContent = ""; $("pc-salvato").textContent = ""; disegnaFile(); return; }
    testo.value = file.get(aperto).testo;
    testo.readOnly = false;
    testo.scrollTop = testo.scrollLeft = 0;
    colora();
    aggiornaStato();
    disegnaFile();
    elencoFile.querySelector(".attivo")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  function colora() {
    if (!aperto) return;
    if (E) E.dipingi(colori, testo.value, E.lingua(aperto.split("/").at(-1)));
    else colori.textContent = testo.value + "\n";
    const n = testo.value.split("\n").length;
    if (righe.dataset.n !== String(n)) {
      righe.dataset.n = String(n);
      righe.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
      $("pc-ed").style.setProperty("--cifre", String(String(n).length));
    }
    sincronizza();
  }
  function coloraConCalma() {
    cancelAnimationFrame(timerColori);
    timerColori = requestAnimationFrame(colora);
  }
  function sincronizza() {
    colori.style.transform = `translate(${-testo.scrollLeft}px, ${-testo.scrollTop}px)`;
    righe.style.transform = `translateY(${-testo.scrollTop}px)`;
  }
  function aggiornaStato() {
    if (!aperto) return;
    const f = file.get(aperto);
    if (E) {
      const [r, c] = E.riga_colonna(testo.value, testo.selectionStart);
      $("pc-posizione").textContent = `Riga ${r}, col ${c}`;
    }
    $("pc-salvato").textContent = f.testo === f.salvato ? "Salvato" : f.sospeso ? "Non salvato · Ctrl+S" : "";
  }

  // Un salvataggio alla volta per file: se ne arriva un altro intanto, riparte alla fine con il testo nuovo.
  const salvataggi = new Map();
  function salva(p = aperto, chiesto = false) {
    const f = file.get(p), id = progetto?.id;
    if (!id || !f || f.testo === f.salvato || (f.sospeso && !chiesto)) return Promise.resolve();
    const ora = (salvataggi.get(f) || Promise.resolve()).catch(() => {}).then(() => salvaOra(id, p, f));
    salvataggi.set(f, ora);
    ora.finally(() => { if (salvataggi.get(f) === ora) salvataggi.delete(f); });
    return ora;
  }
  async function salvaOra(id, p, f) {
    if (f.testo === f.salvato) return;
    f.mandato = f.testo;
    const chat = conversazioneAttivaId;
    const e = await E.salva(f, p, (dati) => usaSessione(chat, () => api(`/api/codice/${id}/file`, { method: "PUT", json: { percorso: p, chat, ...dati } }, false)));
    f.sospeso = !!e.sospeso; // non hai scelto quale versione tenere: non si richiede a ogni lettera, solo con Ctrl+S
    if (file.get(p) !== f) return; // intanto hai cambiato progetto
    if (e.ok) radio?.postMessage(id);
    if (e.testo !== undefined) testoNuovo(p, e.testo);
    if (p === aperto) {
      aggiornaStato();
      if (e.errore) $("pc-salvato").textContent = "Non salvato: " + e.errore;
    }
    disegnaFile();
  }
  function salvaSubito(chiesto = false) {
    clearTimeout(timerSalva);
    for (const p of file.keys()) salva(p, chiesto === true);
  }
  // Il file aperto e' cambiato: il testo nuovo al posto del vecchio, con il cursore dov'era.
  function testoNuovo(p, nuovo) {
    if (p !== aperto || testo.value === nuovo) return;
    const prima = testo.value, su = testo.scrollTop;
    const a = E.segui(prima, nuovo, testo.selectionStart), b = E.segui(prima, nuovo, testo.selectionEnd);
    testo.value = nuovo;
    testo.setSelectionRange(a, Math.max(a, b));
    testo.scrollTop = su;
    colora();
  }

  function applica(r) {
    if (!r) return;
    testo.setSelectionRange(r.da, r.a);
    let fatto = false;
    try { fatto = document.execCommand("insertText", false, r.inserisci); } catch { /* si ripiega sotto */ }
    if (!fatto || testo.value.slice(r.da, r.da + r.inserisci.length) !== r.inserisci) testo.setRangeText(r.inserisci, r.da, r.a, "end");
    if (r.sel) testo.setSelectionRange(r.sel[0], r.sel[1]);
    testo.dispatchEvent(new Event("input"));
  }

  testo.addEventListener("input", () => {
    if (!aperto) return;
    const f = file.get(aperto);
    const eraPulito = f.testo === f.salvato;
    f.testo = testo.value;
    coloraConCalma();
    aggiornaStato();
    if (eraPulito) disegnaFile();
    clearTimeout(timerSalva);
    timerSalva = setTimeout(() => salva(), 900);
  });
  testo.addEventListener("scroll", sincronizza, { passive: true });
  for (const ev of ["keyup", "click"]) testo.addEventListener(ev, aggiornaStato);
  testo.addEventListener("keydown", (e) => {
    if (!aperto || e.isComposing) return;
    const mod = e.ctrlKey || e.metaKey, k = e.key;
    if (mod && k.toLowerCase() === "s") { e.preventDefault(); salvaSubito(true); return; }
    if (mod && k === "Enter") { e.preventDefault(); avvia(); return; }
    if (!E) return;
    const a = testo.selectionStart, b = testo.selectionEnd, t = testo.value, nome = aperto.split("/").at(-1);
    let r = null;
    if (mod && k === "/") r = E.commento(t, a, b, nome);
    else if (mod && k.toLowerCase() === "d") r = E.duplica(t, a, b);
    else if (e.altKey && (k === "ArrowUp" || k === "ArrowDown")) r = E.sposta(t, a, b, k === "ArrowUp");
    else if (k === "Tab" && !mod) r = E.tab(t, a, b, nome, e.shiftKey);
    else if (k === "Enter" && !mod && !e.shiftKey) r = E.invio(t, a, b, nome);
    else if (k === "Backspace" && !mod) r = E.backspace(t, a, b);
    else if (k.length === 1 && !mod && !e.altKey) r = E.carattere(t, a, b, k);
    if (r) { e.preventDefault(); applica(r); }
  });
  window.addEventListener("beforeunload", (e) => {
    // Una versione ancora da scegliere, o lettere scritte mentre un salvataggio era in viaggio: chiudendo si perdono.
    const resta = [...file.values()].some((f) => f.testo !== f.salvato && (f.sospeso || (salvataggi.has(f) && f.mandato !== f.testo)));
    salvaSubito();
    if (resta) { e.preventDefault(); e.returnValue = ""; }
  });

  // Le altre finestre sullo stesso progetto (chat affiancate, altre schede): chi cambia un file lo dice alle altre.
  const radio = window.BroadcastChannel ? new BroadcastChannel("jack-file") : null;
  radio?.addEventListener("message", async ({ data: id }) => {
    if (!progetto || progetto.id !== id) return;
    await caricaTutti();
    if (aperto && !file.has(aperto)) mostraFile(ordinati()[0] || "");
    else if (aperto) testoNuovo(aperto, file.get(aperto).testo);
  });

  // Jack ha scritto o cambiato un file: si ricarica e si apre quello nuovo.
  let timerJack = 0;
  window.addEventListener("jack-file", (e) => {
    if (!progetto) return;
    radio?.postMessage(progetto.id);
    const p = e.detail;
    if (pannello.hidden) btnHeader.classList.add("novita-file"); // sul telefono: un pallino sul pulsante del codice
    clearTimeout(timerJack);
    timerJack = setTimeout(async () => {
      await caricaTutti();
      if (p && file.has(p) && vista === "codice") mostraFile(p);
      else if (aperto && file.has(aperto)) mostraFile(aperto);
      else mostraFile(ordinati()[0] || "");
      if (vista === "esegui" && ultimoAvvio) avvia(ultimoAvvio);
    }, 150);
  });

  // ------------------------------------------------------------------ viste
  function mostraVista(v) {
    vista = v;
    $("pc-codice").hidden = v !== "codice";
    $("pc-esegui").hidden = v !== "esegui";
    pannello.querySelectorAll(".pc-schede button").forEach((b) => b.classList.toggle("selezionato", b.dataset.vista === v));
  }
  pannello.querySelectorAll(".pc-schede button").forEach((b) => b.addEventListener("click", () => {
    if (b.dataset.vista === "esegui") avvia();
    else mostraVista("codice");
  }));

  $("pc-altro").addEventListener("click", (e) => {
    const r = e.currentTarget.getBoundingClientRect();
    mostraMenu(r.left - 140, r.bottom + 4, [
      { testo: "Nuovo file", icona: IC.piu, azione: () => { mostraVista("codice"); chiediNuovoFile(); } },
      { testo: "Scarica il progetto (.zip)", icona: IC.scarica, azione: () => { salvaSubito(); location.href = `/api/codice/${progetto.id}/zip`; } },
    ]);
  });

  // ------------------------------------------------------------------ esecuzione
  function scriviConsole(tipo, testo) {
    const riga = el("div", "pc-riga " + tipo);
    riga.textContent = testo;
    consoleEl.appendChild(riga);
    if (consoleEl.childElementCount > 2000) consoleEl.firstElementChild.remove();
    consoleEl.scrollTop = consoleEl.scrollHeight;
  }
  function fermaEsecuzione(tieniPython = false) {
    if (worker && tieniPython && worker.python) pythonPronto = worker;
    else if (worker) worker.terminate();
    worker = null;
    btnAvvia.innerHTML = IC_PLAY + "<span>Avvia</span>";
    btnAvvia.classList.remove("in-corso");
  }

  // Quale file avviare: quello aperto se si puo', altrimenti la pagina principale.
  function daAvviare() {
    const tipi = ["html", "htm", "py", "js"];
    if (aperto && tipi.includes(estensione(aperto))) return aperto;
    const chiavi = ordinati();
    return chiavi.find((k) => /(^|\/)index\.html?$/i.test(k)) || chiavi.find((k) => /\.html?$/i.test(k))
      || chiavi.find((k) => /(^|\/)main\.py$/i.test(k)) || chiavi.find((k) => /\.py$/i.test(k)) || chiavi.find((k) => /\.js$/i.test(k)) || "";
  }

  // Un file relativo a un altro: "css/a.css" visto da "pagine/x.html" -> "pagine/css/a.css".
  function risolvi(base, rel) {
    if (/^([a-z]+:|\/\/|#|data:)/i.test(rel)) return null;
    const parti = rel.startsWith("/") ? [] : base.split("/").slice(0, -1);
    for (const p of rel.split(/[?#]/)[0].split("/")) {
      if (!p || p === ".") continue;
      if (p === "..") parti.pop(); else parti.push(p);
    }
    return parti.join("/");
  }

  // Ascolta console ed errori della pagina e li passa al pannello; i link ad altre pagine
  // del progetto si aprono nel pannello invece di finire nel vuoto.
  const SPIA = `<script>(function(){var m=function(t,a){try{parent.postMessage({jackCode:1,t:t,d:Array.prototype.map.call(a,function(x){try{return typeof x==="object"?JSON.stringify(x):String(x)}catch(e){return String(x)}}).join(" ")},"*")}catch(e){}};
["log","info","warn","error","debug"].forEach(function(k){var o=console[k];console[k]=function(){m(k,arguments);o&&o.apply(console,arguments)}});
addEventListener("error",function(e){m("error",[e.message+(e.lineno?" (riga "+e.lineno+")":"")])});
addEventListener("unhandledrejection",function(e){m("error",[String(e.reason)])});
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[href]");if(!a)return;var h=a.getAttribute("href");if(/^([a-z]+:|\\/\\/|#)/i.test(h))return;e.preventDefault();parent.postMessage({jackCode:1,t:"vai",d:h},"*")},true);})();<\/script>`;

  const chiudiScript = (s) => s.replace(/<\/script/gi, "<\\/script");

  function paginaWeb(percorso) {
    let html = file.get(percorso)?.testo || "";
    html = html.replace(/<link\b[^>]*?href\s*=\s*["']([^"']+)["'][^>]*>/gi, (tag, href) => {
      if (!/stylesheet/i.test(tag)) return tag;
      const p = risolvi(percorso, href);
      return p && file.has(p) ? `<style data-file="${esc(p)}">\n${file.get(p).testo.replace(/<\/style/gi, "<\\/style")}\n</style>` : tag;
    });
    html = html.replace(/<script\b([^>]*?)\bsrc\s*=\s*["']([^"']+)["']([^>]*)>\s*<\/script>/gi, (tag, prima, src, dopo) => {
      const p = risolvi(percorso, src);
      if (!p || !file.has(p)) return tag;
      return `<script${prima}${dopo} data-file="${esc(p)}">\n${chiudiScript(file.get(p).testo)}\n<\/script>`;
    });
    html = html.replace(/(<img\b[^>]*?src\s*=\s*["'])([^"']+)(["'])/gi, (tag, a, src, b) => {
      const p = risolvi(percorso, src);
      return p && file.has(p) && /\.svg$/i.test(p) ? a + "data:image/svg+xml;charset=utf-8," + encodeURIComponent(file.get(p).testo) + b : tag;
    });
    if (/<head[^>]*>/i.test(html)) return html.replace(/<head[^>]*>/i, (m) => m + SPIA);
    return SPIA + html;
  }

  window.addEventListener("message", (e) => {
    if (e.source !== cornice.contentWindow || !e.data || e.data.jackCode !== 1) return;
    if (e.data.t === "vai") {
      const p = risolvi(ultimoAvvio, String(e.data.d));
      if (p && file.has(p)) avvia(p);
      return;
    }
    scriviConsole(e.data.t === "error" ? "errore" : e.data.t === "warn" ? "attenzione" : "", e.data.d);
  });

  // Quello che si avvia gira in una pagina vuota del server (/code/riquadro, app/rotte_code.py), isolata e con regole sue: in una cornice
  // scritta qui (srcdoc) avrebbe quelle delle pagine di Jack, dove gira solo il codice di Jack. E' la pagina a chiedere cosa mostrare,
  // anche quando il programma la ricarica. nonArriva: senza rete, al suo posto c'e' la pagina d'errore del browser, che non chiede niente.
  // di: il progetto. Se quello che si avvia usa localStorage aspetta i suoi dati, un attimo, e li ritrova al prossimo «Avvia» (tieniRicordi, jackcode.js).
  const RIQUADRO = "/code/riquadro?v=2";
  function faiGirare(cornice, html, nonArriva, di) {
    window.removeEventListener("message", cornice.chiede);
    const ricorda = !!di && /storage|localforage|persist/i.test(html);
    cornice.chiede = (e) => {
      if (e.source !== cornice.contentWindow || e.data !== "riquadro") return;
      cornice.onload = null;
      if (di) (cornice.ricordi = cornice.ricordi || window.tieniRicordi(cornice))(di, "/code/riquadro");
      e.source.postMessage({ riquadro: "<!DOCTYPE html>" + html, ricorda }, "*");
    };
    window.addEventListener("message", cornice.chiede);
    const mio = cornice.onload = () => setTimeout(() => cornice.onload === mio && nonArriva(), 1500);
    cornice.src = RIQUADRO;
  }
  const anteprimaAssente = () => scriviConsole("errore", "Connessione assente: riprova tra poco.");

  function avvia(scelto) {
    if (!progetto) return;
    if (worker) { fermaEsecuzione(); scriviConsole("info", "Fermato."); return; }
    salvaSubito();
    const p = typeof scelto === "string" && file.has(scelto) ? scelto : daAvviare();
    mostraVista("esegui");
    consoleEl.innerHTML = "";
    $("pc-ingresso").hidden = true;
    if (!p) {
      cornice.hidden = true;
      scriviConsole("info", file.size ? "Niente da avviare: qui si avviano pagine web (.html), Python (.py) e JavaScript (.js)." : "Il progetto è vuoto: chiedi a Jack di creare qualcosa.");
      return;
    }
    ultimoAvvio = p;
    const ext = estensione(p);
    if (ext === "html" || ext === "htm") {
      cornice.hidden = false;
      pannello.classList.remove("solo-console");
      faiGirare(cornice, paginaWeb(p), anteprimaAssente, progetto.id);
    } else if (ext === "js") {
      cornice.hidden = true;
      pannello.classList.add("solo-console");
      scriviConsole("info", `▶ ${p}`);
      faiGirare(cornice, `<meta charset="utf-8">${SPIA}<script>\n${chiudiScript(file.get(p).testo)}\n<\/script>`, anteprimaAssente, progetto.id);
    } else if (ext === "py") {
      cornice.hidden = true;
      pannello.classList.add("solo-console");
      avviaPython(p);
    } else {
      cornice.hidden = true;
      scriviConsole("info", `I file .${ext} non si avviano qui: Jack Code avvia pagine web, Python e JavaScript.`);
    }
  }
  btnAvvia.addEventListener("click", () => avvia());

  // Un Worker dentro una cornice isolata: un programma puo' venire da chiunque (un progetto copiato, una pagina letta), e qui le sue
  // richieste partono senza i cookie di Jack, quindi non puo' usare l'account. Da fuori si usa come un Worker qualunque.
  // Da li' dentro il browser riscaricherebbe Python (5 MB) a ogni apertura di Jack: i suoi pezzi, e solo quelli, li prende la pagina.
  function workerIsolato(sorgente, pezzi = "") {
    const isolata = document.createElement("iframe");
    const w = {
      coda: [], // finche' la cornice non e' pronta
      postMessage: (d, passa = []) => { if (w.coda) w.coda.push(d); else isolata.contentWindow?.postMessage(d, "*", passa); },
      terminate: () => { for (const f of [ascolta, isolata.chiede]) window.removeEventListener("message", f); isolata.remove(); },
    };
    const porta = async (numero, indirizzo) => {
      let dati = null, tipo = "";
      try {
        const dove = new URL(String(indirizzo)).href;
        const r = pezzi && dove.startsWith(pezzi) ? await fetch(dove, { credentials: "omit" }) : null;
        if (r?.ok) { tipo = r.headers.get("Content-Type") || ""; dati = await r.arrayBuffer(); }
      } catch { /* niente rete */ }
      w.postMessage({ pezzo: numero, dati, tipo }, dati ? [dati] : []);
    };
    const ascolta = (e) => {
      if (e.source !== isolata.contentWindow || !e.data || e.data === "riquadro") return;
      if (e.data.t === "cornice") { const prima = w.coda || []; w.coda = null; prima.forEach((d) => w.postMessage(d)); }
      else if (e.data.t === "porta") porta(e.data.n, e.data.d);
      else if (e.data.t === "rotto") w.onerror?.();
      else w.onmessage?.({ data: e.data });
    };
    window.addEventListener("message", ascolta);
    isolata.setAttribute("sandbox", "allow-scripts");
    isolata.style.display = "none";
    faiGirare(isolata, `<script>
      try {
        const w = new Worker(URL.createObjectURL(new Blob([${JSON.stringify(sorgente).replace(/</g, "\\u003c")}], { type: "text/javascript" })));
        w.onmessage = (e) => parent.postMessage(e.data, "*");
        w.onerror = () => parent.postMessage({ t: "rotto" }, "*");
        onmessage = (e) => { if (e.source === parent) w.postMessage(e.data, e.data.dati ? [e.data.dati] : []); };
        parent.postMessage({ t: "cornice" }, "*");
      } catch { parent.postMessage({ t: "rotto" }, "*"); } // un browser che qui dentro non lo permette: lo si dice, invece di aspettare per sempre
    <\/script>`, () => w.onerror?.());
    document.body.appendChild(isolata);
    return w;
  }

  // Python con Pyodide, in un Worker: non blocca la pagina e si puo' fermare in ogni momento.
  function avviaPython(p) {
    const codice = file.get(p).testo;
    const chiedeInput = /\binput\s*\(/.test(codice);
    const campo = $("pc-input");
    if (chiedeInput && !campo.value.trim() && campo.dataset.chiesto !== p) {
      // Prima volta: si chiedono le risposte per input() invece di partire e fermarsi subito.
      campo.dataset.chiesto = p;
      $("pc-ingresso").hidden = false;
      scriviConsole("info", "Questo programma usa input(): scrivi le risposte qui sopra, una per riga, e premi Avvia.");
      campo.focus();
      return;
    }
    $("pc-ingresso").hidden = !chiedeInput;
    const risposte = chiedeInput ? $("pc-input").value.split("\n") : [];
    const moduli = {};
    for (const [k, f] of file) if (k.endsWith(".py")) moduli[k] = f.testo;
    const sorgente = `
      const PYODIDE = ${JSON.stringify(PYODIDE)}, rete = self.fetch.bind(self), attesi = [];
      self.fetch = (x, come) => String(x?.url || x).startsWith(PYODIDE)
        ? new Promise((si, no) => postMessage({ t: "porta", d: String(x?.url || x), n: attesi.push({ si, no }) - 1 })) : rete(x, come);
      const script = async (nome) => importScripts(URL.createObjectURL(await (await fetch(PYODIDE + nome)).blob()));
      let scritti = [];
      onmessage = async (e) => {
        if ("pezzo" in e.data) {
          const { pezzo, dati, tipo } = e.data;
          return dati ? attesi[pezzo].si(new Response(dati, { headers: { "Content-Type": tipo } })) : attesi[pezzo].no(new TypeError("Failed to fetch"));
        }
        const { codice, moduli, risposte, nome } = e.data;
        try {
          if (!self.py) { await Promise.all([script("pyodide.js"), script("pyodide.asm.js")]).catch(() => { throw new Error("rete"); }); }
          self.py = self.py || await loadPyodide({ indexURL: PYODIDE });
          const py = self.py;
          postMessage({ t: "pronto" });
          // Ogni avvio da capo: via i file e i moduli dell'avvio prima (Python resta caricato).
          for (const f of scritti) { try { py.FS.unlink(f); } catch {} }
          scritti = [];
          py.globals.set("_jack_moduli", py.toPy(Object.keys(moduli).map((k) => k.replace(/\\.py$/, "").split("/").join("."))));
          py.runPython("import sys\\nfor _n in list(sys.modules):\\n    if _n in _jack_moduli: del sys.modules[_n]\\ndel _jack_moduli");
          // Il testo senza «a capo» (es. la domanda di input()) resta qui finche' non serve.
          let resto = "";
          const dec = new TextDecoder();
          py.setStdout({ write: (buf) => {
            resto += dec.decode(buf, { stream: true });
            const a = resto.lastIndexOf("\\n");
            if (a >= 0) { postMessage({ t: "out", d: resto.slice(0, a) }); resto = resto.slice(a + 1); }
            return buf.length;
          } });
          py.setStderr({ batched: (s) => postMessage({ t: "err", d: s }) });
          let i = 0;
          py.setStdin({ stdin: () => {
            if (i >= risposte.length) return null;
            const r = risposte[i++];
            postMessage({ t: "in", prima: resto, d: r });
            resto = "";
            return r;
          } });
          self.svuota = () => { if (resto) postMessage({ t: "out", d: resto }); resto = ""; };
          for (const [percorso, testo] of Object.entries(moduli)) {
            const parti = percorso.split("/");
            let cartella = "/home/pyodide";
            for (const c of parti.slice(0, -1)) { cartella += "/" + c; try { py.FS.mkdir(cartella); } catch {} }
            py.FS.writeFile("/home/pyodide/" + percorso, testo);
            scritti.push("/home/pyodide/" + percorso);
          }
          await py.loadPackagesFromImports(codice).catch(() => {});
          const spazio = py.globals.get("dict")();
          spazio.set("__name__", "__main__");
          try { await py.runPythonAsync(codice, { filename: nome, globals: spazio }); } finally { spazio.destroy(); }
          self.svuota();
          postMessage({ t: "fine" });
        } catch (err) {
          if (!self.py) return postMessage({ t: "rotto" }); // Python non e' arrivato: niente rete
          self.svuota?.();
          postMessage({ t: "errore", d: String(err && err.message || err) });
        }
      };`;
    if (pythonPronto) { worker = pythonPronto; pythonPronto = null; }
    else worker = workerIsolato(sorgente, PYODIDE);
    btnAvvia.innerHTML = IC_STOP + "<span>Ferma</span>";
    btnAvvia.classList.add("in-corso");
    scriviConsole("info", `▶ ${p}`);
    if (!worker.python) consoleEl.lastElementChild.classList.add("gira"); // la prima volta Python ci mette qualche secondo
    const questo = worker;
    worker.onmessage = (e) => {
      const { t, d } = e.data;
      if (t === "pronto") { questo.python = true; consoleEl.querySelector(".gira")?.classList.remove("gira"); }
      else if (t === "out") scriviConsole("", d);
      else if (t === "in") {
        scriviConsole("", e.data.prima || "");
        const risposta = el("span", "pc-risposta");
        risposta.textContent = d;
        consoleEl.lastElementChild.appendChild(risposta);
      }
      else if (t === "err") scriviConsole("errore", d);
      else if (t === "errore") {
        const pulito = d.split("\n").filter((r) => !/^\s+File "\/lib\/|_pyodide|pyodide\.asm/.test(r)).join("\n").trim();
        scriviConsole("errore", /EOFError/.test(pulito) ? "Il programma chiede un input(): scrivi le risposte qui sopra e premi Avvia." : pulito);
        fermaEsecuzione(true);  // un errore del programma: Python resta pronto per il prossimo avvio
      } else if (t === "fine") {
        scriviConsole("info", "Fine.");
        fermaEsecuzione(true);
      }
    };
    worker.onerror = () => { scriviConsole("errore", "Non riesco a caricare Python: controlla la connessione."); fermaEsecuzione(); };
    worker.postMessage({ codice, moduli, risposte, nome: p });
  }

  // ------------------------------------------------------------------ avvio
  if (typeof statoAccount !== "undefined" && statoAccount) { account = statoAccount; aggiornaPiano(); }
  if (typeof ultimoProgettoSegnalato !== "undefined" && typeof segnalaProgettoAttivo === "function") {
    ultimoProgettoSegnalato = null; // chat.js ha gia' aperto una chat prima che questo file fosse pronto
    segnalaProgettoAttivo();
  }
})();
