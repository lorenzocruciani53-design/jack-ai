// La lavagna: un documento o un codice scritto da Jack si apre accanto alla chat (sul telefono a schermo intero).
// Si modifica a mano, si chiede a Jack di cambiarne un pezzo (selezionato) o tutto, si annulla, si copia, si scarica.
// Le modifiche restano su questo dispositivo (localStorage), legate a quel testo: solo quelle delle ultime
// lavagne cambiate (prima restavano tutte, per sempre), e si buttano se sul dispositivo entra un altro account.
(() => {
  const ESTENSIONI = { python: "py", py: "py", javascript: "js", js: "js", typescript: "ts", ts: "ts", html: "html", css: "css",
    json: "json", java: "java", c: "c", cpp: "cpp", "c++": "cpp", csharp: "cs", cs: "cs", go: "go", rust: "rs", php: "php",
    ruby: "rb", sql: "sql", bash: "sh", sh: "sh", shell: "sh", powershell: "ps1", yaml: "yml", yml: "yml", kotlin: "kt",
    swift: "swift", xml: "xml", markdown: "md", md: "md" };
  const MAX_STORIA = 30;
  let el = null, area = null, titoloEl = null, campoRichiesta = null, btnAnnulla = null, statoEl = null;
  let attuale = null; // { chiave, codice, linguaggio, titolo }
  let storia = [];

  const h = (tag, attr = {}, ...figli) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attr)) {
      if (v == null || v === false) continue;
      if (k === "class") n.className = v;
      else if (k === "html") n.innerHTML = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? "" : v);
    }
    for (const f of figli.flat()) if (f != null && f !== false) n.append(f);
    return n;
  };
  const svg = (d) => `<svg viewBox="0 0 24 24" class="icona" aria-hidden="true">${d}</svg>`;
  const IC = {
    chiudi: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>'),
    copia: svg('<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>'),
    scarica: svg('<path d="M12 3v12"/><polyline points="7 10 12 15 17 10"/><path d="M5 21h14"/>'),
    annulla: svg('<path d="M9 14 4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-3"/>'),
    invia: svg('<line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/>'),
  };

  const PREFISSO = "jack-lavagna:"; // + impronta del testo: le modifiche fatte a quella lavagna
  const CHIAVE_ORDINE = "jack-lavagna-ordine"; // le lavagne salvate, in ordine: prima la meno recente
  const CHIAVE_DI = "jack-lavagna-di"; // di quale account sono (un'impronta, non il nome)
  const MAX_SALVATE = 12;

  function chiaveDi(testo) {  // la stessa risposta riaperta ritrova le modifiche
    let x = 0;
    for (let i = 0; i < testo.length; i++) x = (x * 31 + testo.charCodeAt(i)) | 0;
    return PREFISSO + (x >>> 0).toString(36) + ":" + testo.length;
  }

  // Le chiavi delle lavagne salvate, dalla piu' vecchia alla piu' recente.
  function salvate() {
    const trovate = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith(PREFISSO)) trovate.push(k);
    }
    let ordine = [];
    try { ordine = JSON.parse(localStorage.getItem(CHIAVE_ORDINE) || "[]"); } catch { /* illeggibile: si riparte */ }
    if (!Array.isArray(ordine)) ordine = [];
    // Quelle salvate prima che esistesse l'ordine non hanno eta': contano come le piu' vecchie.
    return [...trovate.filter((k) => !ordine.includes(k)), ...ordine.filter((k) => trovate.includes(k))];
  }

  // Si tengono solo le ultime MAX_SALVATE; «recente» (se c'e') diventa l'ultima usata.
  function tieniLeUltime(recente) {
    try {
      const chiavi = salvate().filter((k) => k !== recente);
      if (recente) chiavi.push(recente);
      for (const k of chiavi.splice(0, Math.max(0, chiavi.length - MAX_SALVATE))) localStorage.removeItem(k);
      localStorage.setItem(CHIAVE_ORDINE, JSON.stringify(chiavi));
    } catch { /* memoria spenta o piena: niente da tenere in ordine */ }
  }

  function svuota() {
    try {
      for (const k of salvate()) localStorage.removeItem(k);
      localStorage.removeItem(CHIAVE_ORDINE);
    } catch { /* niente */ }
  }

  // Le lavagne salvate sono di chi le ha scritte: se su questo dispositivo entra un altro account si buttano.
  window.addEventListener("jack-account", (e) => {
    const nome = e.detail?.username;
    if (!nome) return;
    try {
      const chi = chiaveDi(String(nome)).slice(PREFISSO.length);
      const prima = localStorage.getItem(CHIAVE_DI);
      if (prima && prima !== chi) svuota();
      localStorage.setItem(CHIAVE_DI, chi);
    } catch { /* memoria spenta */ }
    tieniLeUltime();
  });

  function costruisci() {
    titoloEl = h("span", { class: "lav-titolo" });
    statoEl = h("span", { class: "lav-stato", "aria-live": "polite" });
    btnAnnulla = h("button", { type: "button", class: "lav-btn", title: "Annulla l'ultima modifica", "aria-label": "Annulla", html: IC.annulla, onclick: annulla, disabled: true });
    area = h("textarea", { class: "lav-area", spellcheck: "false", "aria-label": "Testo della lavagna" });
    area.addEventListener("input", () => { salva(); });
    area.addEventListener("keydown", (e) => {
      if (e.key === "Tab" && attuale?.codice) {  // nel codice il tasto Tab rientra, non esce dal campo
        e.preventDefault();
        area.setRangeText("  ", area.selectionStart, area.selectionEnd, "end");
        salva();
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && storia.length && !e.shiftKey) {
        e.preventDefault();
        annulla();
      }
    });
    for (const ev of ["select", "keyup", "mouseup", "touchend"]) area.addEventListener(ev, aggiornaSegnaposto);
    campoRichiesta = h("textarea", { class: "lav-richiesta", rows: 1, placeholder: "Chiedi a Jack di cambiarlo…", "aria-label": "Cosa deve cambiare Jack" });
    campoRichiesta.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); chiedi(); } });
    campoRichiesta.addEventListener("input", () => { campoRichiesta.style.height = "auto"; campoRichiesta.style.height = Math.min(campoRichiesta.scrollHeight, 140) + "px"; });
    el = h("aside", { class: "lavagna", id: "lavagna", "aria-label": "Lavagna", hidden: true },
      h("div", { class: "lav-testa" }, titoloEl, statoEl,
        btnAnnulla,
        h("button", { type: "button", class: "lav-btn", title: "Copia tutto", "aria-label": "Copia tutto", html: IC.copia, onclick: copia }),
        h("button", { type: "button", class: "lav-btn", title: "Scarica", "aria-label": "Scarica", html: IC.scarica, onclick: scarica }),
        h("button", { type: "button", class: "lav-btn", title: "Chiudi", "aria-label": "Chiudi la lavagna", html: IC.chiudi, onclick: chiudi })),
      area,
      h("form", { class: "lav-piede", onsubmit: (e) => { e.preventDefault(); chiedi(); } }, campoRichiesta,
        h("button", { type: "submit", class: "lav-invia", "aria-label": "Chiedi a Jack", html: IC.invia })));
    document.body.append(el);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !el.hidden && document.activeElement !== campoRichiesta) chiudi(); });
  }

  function selezione() {
    const inizio = area.selectionStart, fine = area.selectionEnd;
    return fine > inizio ? { inizio, fine } : null;
  }

  function aggiornaSegnaposto() {
    campoRichiesta.placeholder = selezione() ? "Cosa cambio nel pezzo scelto?" : "Chiedi a Jack di cambiarlo…";
  }

  function salva() {
    if (!attuale) return;
    try {
      // Tornata com'era all'inizio: non serve tenerne una copia.
      if (area.value === attuale.originale) { localStorage.removeItem(attuale.chiave); attuale.inOrdine = false; return; }
      localStorage.setItem(attuale.chiave, area.value);
    } catch { return; /* pieno: resta solo aperto */ }
    // L'ordine si aggiorna una volta sola per lavagna aperta, non a ogni tasto.
    if (!attuale.inOrdine) { attuale.inOrdine = true; tieniLeUltime(attuale.chiave); }
  }

  function ricorda() {
    storia.push({ testo: area.value, inizio: area.selectionStart, fine: area.selectionEnd });
    if (storia.length > MAX_STORIA) storia.shift();
    btnAnnulla.disabled = false;
  }

  function annulla() {
    const prima = storia.pop();
    if (!prima) return;
    area.value = prima.testo;
    area.setSelectionRange(prima.inizio, prima.fine);
    btnAnnulla.disabled = !storia.length;
    salva();
    stato("Modifica annullata.");
  }

  let timerStato = 0;
  function stato(testo, resta) {
    statoEl.textContent = testo;
    clearTimeout(timerStato);
    if (!resta) timerStato = setTimeout(() => (statoEl.textContent = ""), 2500);
  }

  async function chiedi() {
    const richiesta = campoRichiesta.value.trim();
    if (!richiesta || el.classList.contains("in-corso")) return;
    const sel = selezione();
    const testo = area.value;
    el.classList.add("in-corso");
    stato(sel ? "Jack cambia il pezzo…" : "Jack riscrive…", true);
    try {
      // Senza rete il browser da' un errore in inglese («Failed to fetch»): si dice la frase di Jack.
      const r = await fetch("/api/lavagna/modifica", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ testo, richiesta, inizio: sel?.inizio || 0, fine: sel?.fine || 0, codice: !!attuale?.codice, linguaggio: attuale?.linguaggio || "" }),
      }).catch(() => { throw new Error("Connessione assente: riprova."); });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || "Non sono riuscito a cambiarlo: riprova.");
      if (area.value !== testo) throw new Error("Hai scritto mentre Jack lavorava: richiedilo.");
      ricorda();
      if (sel) {
        area.value = testo.slice(0, sel.inizio) + d.testo + testo.slice(sel.fine);
        area.focus({ preventScroll: true });
        area.setSelectionRange(sel.inizio, sel.inizio + d.testo.length);
      } else {
        area.value = d.testo;
      }
      campoRichiesta.value = "";
      campoRichiesta.style.height = "";
      salva();
      stato("Fatto. Puoi annullare.");
    } catch (err) {
      stato("");
      (window.avviso || alert)(err.message || "Connessione assente: riprova.", 6000);
    } finally {
      el.classList.remove("in-corso");
    }
  }

  async function copia() {
    try { await (window.copiaNegliAppunti ? window.copiaNegliAppunti(area.value) : navigator.clipboard.writeText(area.value)); stato("Copiato."); }
    catch { area.select(); stato("Selezionato: copialo con Ctrl+C."); }
  }

  function nomeFile() {
    const base = (attuale?.titolo || "documento").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40) || "documento";
    const est = attuale?.codice ? (ESTENSIONI[(attuale.linguaggio || "").toLowerCase()] || "txt") : "md";
    return `${base}.${est}`;
  }

  function scarica() {
    const url = URL.createObjectURL(new Blob([area.value], { type: "text/plain;charset=utf-8" }));
    const a = h("a", { href: url, download: nomeFile() });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function titoloDa(testo, codice, linguaggio) {
    if (codice) return `Codice ${linguaggio || ""}`.trim();
    const t = (testo.match(/^#{1,4}\s+(.+)$/m) || [])[1] || testo.trim().split("\n")[0] || "Documento";
    return t.replace(/[*_`#]/g, "").trim().slice(0, 60) || "Documento";
  }

  function apri({ testo, codice = false, linguaggio = "" }) {
    if (!el) costruisci();
    const chiave = chiaveDi(testo);
    let salvato = null;
    try { salvato = localStorage.getItem(chiave); } catch {}
    attuale = { chiave, codice, linguaggio, titolo: titoloDa(testo, codice, linguaggio), originale: testo, inOrdine: false };
    if (salvato != null) { attuale.inOrdine = true; tieniLeUltime(chiave); } // riaperta: torna tra le piu' recenti
    storia = [];
    btnAnnulla.disabled = true;
    titoloEl.textContent = attuale.titolo;
    stato("");
    area.value = salvato ?? testo;
    el.classList.toggle("lav-codice", !!codice);
    el.hidden = false;
    document.body.classList.add("lavagna-aperta");
    area.scrollTop = 0;
    aggiornaSegnaposto();
    if (window.matchMedia("(max-width: 760px)").matches) history.pushState({ jackLavagna: true }, "");
    if (salvato != null && salvato !== testo) stato("Ci sono le tue modifiche di prima.");
  }

  function chiudi() {
    if (!el || el.hidden) return;
    el.hidden = true;
    document.body.classList.remove("lavagna-aperta");
    if (history.state?.jackLavagna) history.back();
  }
  window.addEventListener("popstate", () => { if (el && !el.hidden) { el.hidden = true; document.body.classList.remove("lavagna-aperta"); } });

  window.apriLavagna = apri;
  window.chiudiLavagna = chiudi;
  window.svuotaLavagne = svuota; // per chi esce dall'account: via le modifiche salvate su questo dispositivo
})();
