// Jack Code: un'app a parte (/code), come Claude Code accanto a Claude.
// - In alto nel menu si passa da Chat a Code. Le sessioni di codice stanno solo qui, divise per
//   cartella; nelle chat normali non compaiono.
// - «Nuova sessione» apre la schermata iniziale: sotto la casella si sceglie su quale PC e in quale
//   cartella lavorare (o «Nel browser», coi file su Jack e «Avvia»). Il primo messaggio crea la
//   sessione; le sessioni nella stessa cartella stanno insieme.
// - Un account puo' avere piu' PC (anche insieme): dal telefono si sceglie su quale lavorare.
// - Accanto alla chat, il pannello «Anteprima» mostra i siti che Jack costruisce (si aggiorna da
//   solo) e «Modifiche» i file cambiati in questa sessione, riga per riga, con «Annulla».
// - Quando Jack vuole eseguire un comando, in chat compare la richiesta con «Esegui» / «No».
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const svg = (d) => `<svg viewBox="0 0 24 24" class="icona">${d}</svg>`;
  const IC = {
    codice: svg('<polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="13.5" y1="5" x2="10.5" y2="19"/>'),
    chat: svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'),
    pc: svg('<rect x="3" y="4" width="18" height="12" rx="2"/><line x1="8" y1="20" x2="16" y2="20"/><line x1="12" y1="16" x2="12" y2="20"/>'),
    cartella: svg('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'),
    giu: svg('<polyline points="6 9 12 15 18 9"/>'),
    destra: svg('<polyline points="9 18 15 12 9 6"/>'),
    indietro: svg('<polyline points="15 18 9 12 15 6"/>'),
    browser: svg('<circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18z"/>'),
    piu: svg('<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>'),
    terminale: svg('<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>'),
    spunta: svg('<polyline points="20 6 9 17 4 12"/>'),
    x: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>'),
    copia: svg('<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'),
    scarica: svg('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>'),
    matita: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/>'),
    stella: svg('<path d="M12 3l2.6 5.6 6 .6-4.5 4 1.3 6-5.4-3.2-5.4 3.2 1.3-6-4.5-4 6-.6z"/>'),
    lato: svg('<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="15" y1="3" x2="15" y2="21"/>'),
    ricarica: svg('<polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>'),
    fuori: svg('<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>'),
    annulla: svg('<polyline points="9 14 4 9 9 4"/><path d="M20 20v-7a4 4 0 0 0-4-4H4"/>'),
    file: svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/>'),
  };

  const APP_CODE = document.body.classList.contains("app-code");
  const leggi = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const mobile = () => window.matchMedia("(max-width: 760px)").matches;
  const nomeCartella = (p) => String(p || "").replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;

  let account = null;
  const btnSidebar = $("btn-jack-code");

  // ------------------------------------------------------------------ Chat | Code, in alto nel menu
  const cambia = el("div", "cambia-app");
  cambia.id = "cambia-app";
  cambia.setAttribute("role", "tablist");
  cambia.innerHTML = `<a href="/chat" role="tab" class="${APP_CODE ? "" : "attiva"}" aria-selected="${!APP_CODE}">${IC.chat}<span>Chat</span></a>
    <a href="/code" role="tab" class="${APP_CODE ? "attiva" : ""}" aria-selected="${APP_CODE}">${IC.codice}<span>Code</span></a>`;
  // Si mostra subito se l'ultima volta l'account aveva Jack Code (niente salti quando arriva il piano).
  cambia.hidden = !APP_CODE && localStorage.getItem("jack_code_ok") !== "1";
  document.querySelector(".sidebar-riga-alta")?.after(cambia);
  cambia.addEventListener("click", (e) => {
    const a = e.target.closest("a");
    if (!a) return;
    e.preventDefault();
    if (a.classList.contains("attiva")) { if (APP_CODE) apriHome(); return; }
    document.body.classList.add("cambio-app");
    location.href = a.getAttribute("href");
  });
  function aggiornaAccount(a) {
    account = a;
    const ok = !!a?.jack_code;
    localStorage.setItem("jack_code_ok", ok ? "1" : "0");
    cambia.hidden = !ok && !APP_CODE;
  }
  window.addEventListener("jack-account", (e) => {
    aggiornaAccount(e.detail);
    if (APP_CODE && account?.jack_code) caricaPc();
  });
  btnSidebar?.addEventListener("click", () => { location.href = "/code"; });

  if (!APP_CODE) {
    if (typeof statoAccount !== "undefined" && statoAccount?.username) aggiornaAccount(statoAccount);
    window.JackCode = { apriHome: () => { location.href = "/code"; } };
    return;
  }

  // =================================================================== da qui: l'app Jack Code
  let pcs = [];            // [{id, nome, acceso, questo, sistema}]
  let locale = false;      // il server e' questo PC (app di Jack sul computer)
  let online = null;       // app sul PC: collegamento a Jack online
  let home = false;
  let creando = false;
  let sessione = null;     // {id, nome, luogo} della sessione aperta, se e' su un PC
  let timerStato = 0;
  let pcScelto = localStorage.getItem("jack_code_pc") || "";
  let cartelle = leggi("jack_code_cartelle", {});    // pc -> cartella scelta
  let recenti = leggi("jack_code_recenti", []);      // [{pc, cartella}]
  const chiusi = new Set(leggi("jack_code_chiusi", []));  // gruppi del menu chiusi

  const benvenuto = $("benvenuto");
  const barra = document.querySelector(".barra-inferiore");
  const form = $("form-invio");
  const input = $("input-messaggio");
  const messaggi = $("messaggi");
  if (!benvenuto || !barra || !form || !input) return;
  const segnaposto = input.placeholder;

  // Le scritte di Jack Code al posto di quelle della chat.
  const etichetta = $("btn-nuova-chat")?.querySelector("span");
  if (etichetta) etichetta.textContent = "Nuova sessione";
  $("btn-nuova-chat-header")?.setAttribute("title", "Nuova sessione");
  const marchioTesta = document.querySelector("header .marchio");
  if (marchioTesta) marchioTesta.textContent = "Jack Code";
  $("cerca-input")?.setAttribute("placeholder", "Cerca nelle sessioni e nelle chat…");

  // ------------------------------------------------------------------ pezzi della schermata
  const testa = el("div", "code-testa", `<div class="code-logo">${IC.codice}</div>
    <div class="code-nome">Jack Code</div>
    <div class="code-sotto">Jack lavora sui file del tuo computer: legge, modifica e prova. Tu guardi e decidi.</div>`);
  benvenuto.appendChild(testa);
  const luogoEl = el("div", "code-luogo");
  luogoEl.id = "code-luogo";
  luogoEl.hidden = true;
  barra.appendChild(luogoEl);
  const pill = el("button", "code-pill");
  pill.type = "button";
  pill.hidden = true;
  ($("pill-protetta") || marchioTesta)?.after(pill);

  const ponte = () => (window.pywebview && window.pywebview.api && window.pywebview.api.collega_pc ? window.pywebview.api : null);
  const salvaScelte = () => {
    localStorage.setItem("jack_code_pc", pcScelto);
    localStorage.setItem("jack_code_cartelle", JSON.stringify(cartelle));
    localStorage.setItem("jack_code_recenti", JSON.stringify(recenti.slice(0, 12)));
  };

  // Su quale PC si lavora: quello scelto, se c'e' ancora; se no il primo acceso; se no nel browser.
  function luogoAttuale() {
    if (pcScelto === "browser") return { id: "browser" };
    const scelto = pcs.find((p) => p.id === pcScelto);
    if (scelto) return scelto;
    return pcs.find((p) => p.acceso) || pcs[0] || { id: "browser" };
  }

  // ------------------------------------------------------------------ PC: elenco e stato
  async function caricaPc() {
    try {
      const r = await fetch("/api/code/pc");
      if (!r.ok) return;
      const d = await r.json();
      pcs = d.pc || [];
      locale = !!d.locale;
      online = d.online || null;
    } catch { return; }
    if (home) disegnaLuogo();
    if (sessione) disegnaPill();
    window.dispatchEvent(new CustomEvent("jack-code-pc", { detail: pcs }));
  }
  function sorveglia() {
    clearInterval(timerStato);
    if (home || sessione) timerStato = setInterval(() => { if (!document.hidden) caricaPc(); }, 15000);
  }

  // ------------------------------------------------------------------ il menu: sessioni per cartella
  function quando(iso) {
    const t = Date.parse(iso || "");
    if (!t) return "";
    const s = (Date.now() - t) / 1000;
    if (s < 60) return "ora";
    if (s < 3600) return `${Math.floor(s / 60)} min`;
    if (s < 86400) return `${Math.floor(s / 3600)} h`;
    if (s < 172800) return "ieri";
    if (s < 604800) return `${Math.floor(s / 86400)} g`;
    return new Date(t).toLocaleDateString("it-IT", { day: "numeric", month: "short" });
  }

  window.disegnaMenuCode = function (nav) {
    const tutte = typeof conversazioni !== "undefined" ? conversazioni : [];
    const gruppi = [];
    for (const p of (typeof progetti !== "undefined" ? progetti : [])) {
      if (p.tipo !== "codice" || p.locked || p.nascosto) continue;
      const chat = tutte.filter((c) => c.project_id === p.id && !c.archived && !c.nascosta
        && !(c.id === conversazioneAttivaId && numMessaggi === 0 && !inviandoOra));
      if (!chat.length) continue;
      chat.sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
      gruppi.push({ p, chat });
    }
    gruppi.sort((a, b) => String(b.chat[0].updated_at || "").localeCompare(String(a.chat[0].updated_at || "")));

    const sez = el("div", "sezione-lista code-sessioni");
    sez.appendChild(el("div", "sezione-titolo", "<span>Sessioni</span>"));
    if (!gruppi.length) {
      sez.appendChild(el("div", "lista-vuota", "Nessuna sessione per ora: scrivi a Jack qui accanto per iniziarne una."));
    }
    for (const { p, chat } of gruppi) {
      const attivo = chat.some((c) => c.id === conversazioneAttivaId);
      const chiuso = chiusi.has(p.id) && !attivo;
      const g = el("div", "code-gruppo" + (chiuso ? " chiuso" : ""));
      const dove = p.luogo ? (p.luogo.pc_nome || "PC") : "Nel browser";
      const t = el("div", "code-gruppo-testa", `${IC.giu}${p.luogo ? IC.cartella : IC.browser}
        <span class="code-gruppo-nome">${esc(p.luogo ? nomeCartella(p.luogo.cartella) : p.name)}</span>
        <span class="code-gruppo-pc">${esc(dove)}</span>`);
      t.setAttribute("role", "button");
      t.tabIndex = 0;
      if (p.luogo) t.title = p.luogo.cartella;
      const nuova = el("button", "icona-azione code-gruppo-nuova", IC.piu);
      nuova.type = "button";
      nuova.dataset.tip = "Nuova sessione in questa cartella";
      nuova.addEventListener("click", (e) => { e.stopPropagation(); nuovaInCartella(p); });
      t.appendChild(nuova);
      const gira = () => {
        if (chiusi.has(p.id)) chiusi.delete(p.id); else chiusi.add(p.id);
        localStorage.setItem("jack_code_chiusi", JSON.stringify([...chiusi]));
        g.classList.toggle("chiuso", chiusi.has(p.id));
      };
      t.addEventListener("click", gira);
      t.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); gira(); } });
      const corpo = el("div", "code-gruppo-sessioni");
      for (const c of chat) {
        const n = nodoConv(c);
        const ora = el("span", "code-quando", esc(quando(c.updated_at)));
        n.querySelector(".azioni-conversazione")?.before(ora);
        corpo.appendChild(n);
      }
      g.append(t, corpo);
      sez.appendChild(g);
    }
    nav.appendChild(sez);
    sessioneCambiata();
  };

  function nuovaInCartella(p) {
    if (p.luogo) {
      pcScelto = p.luogo.pc;
      cartelle[p.luogo.pc] = p.luogo.cartella;
      salvaScelte();
      if (isMobile()) chiudiSidebar();
      apriHome();
    } else {
      nuovaConversazione(p.id); // nel browser: una chat nuova nello stesso progetto (stessi file)
    }
  }

  // ------------------------------------------------------------------ barra sotto la casella
  function disegnaLuogo() {
    const l = luogoAttuale();
    luogoEl.innerHTML = "";
    const chipPc = el("button", "code-chip");
    chipPc.type = "button";
    if (l.id === "browser") {
      chipPc.innerHTML = `${IC.browser}<span>Nel browser</span>${IC.giu}`;
      chipPc.dataset.tip = "I file stanno su Jack e li provi con «Avvia»";
    } else {
      chipPc.innerHTML = `<span class="code-punto${l.acceso ? " acceso" : ""}"></span>${IC.pc}<span>${esc(l.nome)}</span>${IC.giu}`;
      chipPc.dataset.tip = l.acceso ? `${l.nome} è collegato` : `${l.nome} è spento: accendilo con Jack aperto`;
    }
    chipPc.addEventListener("click", () => menuPc(chipPc));
    luogoEl.appendChild(chipPc);
    if (l.id !== "browser") {
      const c = cartelle[l.id];
      const chipC = el("button", "code-chip" + (c ? "" : " da-scegliere"));
      chipC.type = "button";
      chipC.innerHTML = `${IC.cartella}<span>${c ? esc(nomeCartella(c)) : "Scegli la cartella"}</span>${IC.giu}`;
      if (c) chipC.dataset.tip = c;
      chipC.addEventListener("click", () => sceltaCartella(l));
      luogoEl.appendChild(chipC);
    }
    if (!pcs.some((p) => !p.questo)) {
      const collega = el("button", "code-chip code-chip-tenue", `${IC.piu}<span>${locale ? "Usalo dal telefono" : "Collega un PC"}</span>`);
      collega.type = "button";
      collega.addEventListener("click", apriCollega);
      luogoEl.appendChild(collega);
    }
  }

  function menuPc(ancora) {
    const voci = pcs.map((p) => ({
      icona: `<span class="code-punto${p.acceso ? " acceso" : ""}"></span>`,
      testo: p.acceso ? p.nome : `${p.nome} · spento`,
      azione: () => { pcScelto = p.id; salvaScelte(); disegnaLuogo(); if (!cartelle[p.id] && p.acceso) sceltaCartella(p); },
      id: p.id,
    }));
    voci.push({ icona: IC.browser, testo: "Nel browser (senza PC)", azione: () => { pcScelto = "browser"; salvaScelte(); disegnaLuogo(); }, id: "browser" });
    voci.push({ separatore: true });
    voci.push({ icona: IC.piu, testo: pcs.some((p) => !p.questo) ? "Collega o gestisci i PC" : (locale ? "Usa questo PC dal telefono" : "Collega un PC"), azione: apriCollega });
    const r = ancora.getBoundingClientRect();
    mostraMenu(r.left, r.bottom + 6, voci);
    const menu = $("menu-contestuale");
    const attuale = luogoAttuale().id;
    menu?.querySelectorAll(".voce-menu").forEach((b, i) => { if (voci[i]?.id === attuale) b.classList.add("code-scelta"); });
    // Sotto la casella al centro c'e' spazio; se il menu esce dallo schermo va sopra.
    if (menu) {
      const m = menu.getBoundingClientRect();
      if (r.bottom + 6 + m.height > window.innerHeight - 8) menu.style.top = Math.max(8, r.top - m.height - 6) + "px";
    }
  }

  // ------------------------------------------------------------------ scelta della cartella
  function finestra(classe, html) {
    const ov = el("div", "overlay-conferma code-finestra-sfondo");
    const pan = el("div", "pannello-conferma pannello-largo " + classe, html);
    ov.appendChild(pan);
    document.body.appendChild(ov);
    const chiudi = () => { ov.remove(); document.removeEventListener("keydown", esc_); };
    const esc_ = (e) => { if (e.key === "Escape") chiudi(); };
    document.addEventListener("keydown", esc_);
    ov.addEventListener("mousedown", (e) => { if (e.target === ov) chiudi(); });
    return { ov, pan, chiudi };
  }

  function sceltaCartella(pc) {
    if (!pc.acceso) { avviso(`${pc.nome} è spento: accendilo e apri Jack, poi scegli la cartella.`); return; }
    const f = finestra("code-cartelle", `
      <h3>Scegli la cartella</h3>
      <p class="code-f-sotto">Jack lavorerà solo dentro questa cartella di <b>${esc(pc.nome)}</b>.</p>
      <div class="code-percorso"><button type="button" class="icona-azione code-su" title="Cartella sopra">${IC.indietro}</button><span class="code-percorso-testo"></span></div>
      <div class="code-elenco" role="listbox"></div>
      <p class="errore-conferma code-motivo" hidden></p>
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="button" class="btn-confermo">Usa questa cartella</button></div>`);
    const elenco = f.pan.querySelector(".code-elenco");
    const testoPercorso = f.pan.querySelector(".code-percorso-testo");
    const btnSu = f.pan.querySelector(".code-su");
    const btnOk = f.pan.querySelector(".btn-confermo");
    const motivo = f.pan.querySelector(".code-motivo");
    let dove = { percorso: "", su: null, valida: false };
    f.pan.querySelector(".btn-annulla").addEventListener("click", f.chiudi);

    async function vai(percorso) {
      elenco.classList.add("in-caricamento");
      const r = await api("/api/code/cartelle", { json: { pc: pc.id, percorso } });
      elenco.classList.remove("in-caricamento");
      if (!r.ok) { motivo.textContent = await erroreDa(r); motivo.hidden = false; return; }
      dove = await r.json();
      testoPercorso.textContent = dove.percorso || "Inizio";
      testoPercorso.title = dove.percorso || "";
      btnSu.disabled = !dove.percorso;
      btnOk.disabled = !dove.valida;
      motivo.hidden = !dove.percorso || dove.valida;
      motivo.textContent = dove.motivo || "";
      elenco.innerHTML = "";
      if (!dove.percorso) {
        const miei = recenti.filter((x) => x.pc === pc.id).slice(0, 5);
        if (miei.length) {
          elenco.appendChild(el("div", "code-elenco-titolo", "Usate di recente"));
          for (const x of miei) elenco.appendChild(voce(nomeCartella(x.cartella), x.cartella, IC.stella, true));
          elenco.appendChild(el("div", "code-elenco-titolo", "Posti"));
        }
      }
      for (const c of dove.cartelle || []) elenco.appendChild(voce(c.nome, c.percorso, IC.cartella, false));
      if (!(dove.cartelle || []).length) elenco.appendChild(el("div", "code-elenco-vuoto", "Nessuna sottocartella."));
      elenco.scrollTop = 0;
    }
    function voce(nome, percorso, icona, mostraPercorso) {
      const b = el("button", "code-voce-cartella", `${icona}<span class="code-vc-nome">${esc(nome)}</span>${mostraPercorso ? `<span class="code-vc-percorso">${esc(percorso)}</span>` : ""}`);
      b.type = "button";
      b.addEventListener("click", () => vai(percorso));
      return b;
    }
    btnSu.addEventListener("click", () => vai(dove.su || ""));
    btnOk.addEventListener("click", () => {
      if (!dove.valida) return;
      cartelle[pc.id] = dove.percorso;
      pcScelto = pc.id;
      salvaScelte();
      f.chiudi();
      disegnaLuogo();
      input.focus();
    });
    const partenza = cartelle[pc.id];
    vai(partenza ? partenza : "");
  }

  function ricordaRecente(pc, cartella) {
    recenti = [{ pc, cartella }, ...recenti.filter((x) => !(x.pc === pc && x.cartella === cartella))].slice(0, 12);
    salvaScelte();
  }

  // ------------------------------------------------------------------ collegare un PC
  async function apriCollega() {
    await caricaPc();
    const f = finestra("code-collega", `
      <h3>I tuoi PC</h3>
      <p class="code-f-sotto">Jack lavora sui PC collegati al tuo account, anche dal telefono: tocca solo la cartella che scegli e prima di ogni comando chiede il permesso.</p>
      <div class="code-elenco-pc"></div>
      <div class="code-collega-qui"></div>
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Chiudi</button></div>`);
    f.pan.querySelector(".btn-annulla").addEventListener("click", () => { f.chiudi(); if (home) disegnaLuogo(); });
    const elencoPc = f.pan.querySelector(".code-elenco-pc");
    const qui = f.pan.querySelector(".code-collega-qui");

    function disegnaElenco() {
      elencoPc.innerHTML = "";
      for (const p of pcs) {
        const riga = el("div", "code-riga-pc");
        riga.innerHTML = `<span class="code-punto${p.acceso ? " acceso" : ""}"></span><span class="code-rp-nome">${esc(p.nome)}</span>
          <span class="code-rp-stato">${p.questo ? "sempre pronto" : p.acceso ? "collegato" : "spento"}${p.sistema ? " · " + esc(p.sistema) : ""}</span>`;
        if (!p.questo) {
          const rin = el("button", "icona-azione", IC.matita);
          rin.type = "button";
          rin.dataset.tip = "Rinomina";
          rin.addEventListener("click", () => rinomina(riga, p));
          const via = el("button", "icona-azione", IC.x);
          via.type = "button";
          via.dataset.tip = "Scollega";
          via.addEventListener("click", async () => {
            if (!confirm(`Scollegare ${p.nome}? Jack non potrà più lavorarci finché non lo ricolleghi.`)) return;
            await api(`/api/code/pc/${encodeURIComponent(p.id)}`, { method: "DELETE" });
            if (pcScelto === p.id) { pcScelto = ""; salvaScelte(); }
            await caricaPc();
            disegnaElenco();
          });
          riga.append(rin, via);
        }
        elencoPc.appendChild(riga);
      }
      elencoPc.hidden = !pcs.length;
    }
    function rinomina(riga, p) {
      const campo = el("input", "code-rp-campo");
      campo.value = p.nome;
      campo.maxLength = 30;
      riga.querySelector(".code-rp-nome").replaceWith(campo);
      campo.focus();
      campo.select();
      let fatto = false;
      const salva = async () => {
        if (fatto) return; fatto = true;
        const nome = campo.value.trim();
        if (nome && nome !== p.nome) {
          const r = await api(`/api/code/pc/${encodeURIComponent(p.id)}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nome }) });
          if (!r.ok) avviso(await erroreDa(r));
        }
        await caricaPc();
        disegnaElenco();
      };
      campo.addEventListener("keydown", (e) => { if (e.key === "Enter") salva(); if (e.key === "Escape") { fatto = true; disegnaElenco(); } });
      campo.addEventListener("blur", salva);
    }

    async function disegnaQui() {
      qui.innerHTML = "";
      const p = ponte();
      if (p) {
        // Dentro Jack.exe: questo PC si collega con un tocco.
        let st = {};
        try { st = (await p.stato_pc()) || {}; } catch {}
        const collegato = st.configurato;
        const box = el("div", "code-box", `<div class="code-box-titolo">${IC.pc}<span>Questo computer</span></div>
          <p>${collegato ? (st.stato === "collegato" ? `Collegato come <b>${esc(st.nome || "PC")}</b>.` : esc(st.messaggio || "Mi collego…")) : "Collegalo per lavorarci con Jack, anche dal telefono."}</p>`);
        const b = el("button", collegato ? "btn-annulla" : "btn-confermo", collegato ? "Scollega questo PC" : "Collega questo PC");
        b.type = "button";
        b.addEventListener("click", async () => {
          b.disabled = true;
          if (collegato) {
            try { await p.scollega_pc(); } catch {}
            const mio = pcs.find((x) => x.id === st.pc_id);
            if (mio) await api(`/api/code/pc/${encodeURIComponent(mio.id)}`, { method: "DELETE" });
          } else {
            const r = await api("/api/code/pc/codice", { method: "POST" });
            if (!r.ok) { avviso(await erroreDa(r)); b.disabled = false; return; }
            const { codice } = await r.json();
            try { await p.collega_pc(location.origin, codice); } catch { avviso("Non riesco a collegare questo PC."); }
            for (let i = 0; i < 20; i++) {
              await new Promise((ok) => setTimeout(ok, 700));
              await caricaPc();
              const mio = pcs.find((x) => x.id === st.pc_id || (x.acceso && !x.questo));
              if (mio && mio.acceso) { pcScelto = mio.id; salvaScelte(); break; }
            }
          }
          await caricaPc();
          disegnaElenco();
          disegnaQui();
        });
        box.appendChild(b);
        qui.appendChild(box);
        return;
      }
      if (locale) {
        // App di Jack sul PC: «Questo PC» c'e' sempre; per usarlo dal telefono va collegato a Jack online.
        const o = online || {};
        const box = el("div", "code-box", `<div class="code-box-titolo">${IC.pc}<span>Usa questo PC dal telefono</span></div>`);
        if (o.configurato) {
          box.appendChild(el("p", "", o.stato === "collegato" ? `Collegato a Jack online come <b>${esc(o.nome || "PC")}</b>: dal telefono lo trovi in Jack Code.` : esc(o.messaggio || "Mi collego a Jack online…")));
          const b = el("button", "btn-annulla", "Scollega da Jack online");
          b.type = "button";
          b.addEventListener("click", async () => { b.disabled = true; await api("/api/code/online", { method: "DELETE" }); await caricaPc(); disegnaQui(); });
          box.appendChild(b);
        } else {
          box.appendChild(el("p", "", "Su Jack online (dal telefono o dal sito) apri Jack Code › «Collega un PC» › «Copia il codice» e incollalo qui."));
          const riga = el("div", "code-riga-codice");
          const campo = el("input", "campo-pieno");
          campo.placeholder = "Codice di collegamento";
          campo.autocomplete = "off";
          campo.spellcheck = false;
          const b = el("button", "btn-confermo", "Collega");
          b.type = "button";
          b.addEventListener("click", async () => {
            if (!campo.value.trim()) { campo.focus(); return; }
            b.disabled = true;
            b.textContent = "Mi collego…";
            const r = await api("/api/code/online", { json: { codice: campo.value } });
            if (!r.ok) avviso(await erroreDa(r));
            else online = await r.json();
            if (online && online.stato === "errore") avviso(online.messaggio || "Collegamento rifiutato.");
            disegnaQui();
          });
          riga.append(campo, b);
          box.appendChild(riga);
        }
        qui.appendChild(box);
        return;
      }
      // Sito o telefono: si collega un PC con l'app per Windows.
      const box = el("div", "code-box", `<div class="code-box-titolo">${IC.piu}<span>Collega un PC</span></div>
        <ol class="code-passi"><li>Sul computer scarica <b>Jack per Windows</b>.</li><li>Aprilo, entra col tuo account e in Jack Code tocca <b>«Collega questo PC»</b>.</li><li>Fatto: lo ritrovi qui, anche dal telefono.</li></ol>`);
      const azioni = el("div", "code-box-azioni");
      const scarica = el("a", "btn-confermo code-link", `${IC.scarica}<span>Scarica per Windows</span>`);
      scarica.href = "/scarica/windows";
      const copia = el("button", "btn-annulla code-link", `${IC.copia}<span>Copia il codice</span>`);
      copia.type = "button";
      copia.dataset.tip = "Per l'app di Jack sul PC (versione per sviluppatori)";
      copia.addEventListener("click", async () => {
        const r = await api("/api/code/pc/codice", { method: "POST" });
        if (!r.ok) { avviso(await erroreDa(r)); return; }
        const { codice } = await r.json();
        try { await navigator.clipboard.writeText(codice); avviso("Codice copiato: incollalo nell'app di Jack sul PC, in Jack Code."); }
        catch { prompt("Copia il codice:", codice); }
      });
      azioni.append(scarica, copia);
      box.appendChild(azioni);
      qui.appendChild(box);
    }
    disegnaElenco();
    disegnaQui();
  }

  // ------------------------------------------------------------------ la schermata iniziale
  async function apriHome() {
    await window.svuotaChatAttiva?.();
    entraHome();
  }
  function entraHome() {
    home = true;
    document.body.classList.add("code-home");
    input.placeholder = window.matchMedia("(max-width: 560px)").matches ? "Cosa programmiamo?" : "Cosa programmiamo oggi?";
    luogoEl.hidden = false;
    disegnaLuogo();
    caricaPc();
    sorveglia();
    if (!window.matchMedia("(pointer: coarse)").matches) input.focus();
  }
  function esciHome() {
    if (!home) return;
    home = false;
    document.body.classList.remove("code-home");
    input.placeholder = segnaposto;
    luogoEl.hidden = true;
    sorveglia();
  }

  // Si esce dalla schermata aprendo una sessione (non col menu dei PC).
  document.addEventListener("click", (e) => {
    if (home && e.target.closest(".voce-conversazione, .cerca-risultati, .voce-bloccata")) esciHome();
  }, true);
  new MutationObserver(() => { if (home && messaggi.querySelector(".riga")) esciHome(); }).observe(messaggi, { childList: true });

  // Il primo messaggio crea la sessione (sul PC scelto o nel browser) e la apre come una chat.
  form.addEventListener("submit", async (e) => {
    if (!home) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    const testo = input.value.trim();
    if ((!testo && !fileInAttesa.length) || creando) return;
    const l = luogoAttuale();
    creando = true;
    try {
      let p;
      if (l.id === "browser") {
        const nome = (testo || "Nuovo progetto").replace(/\s+/g, " ").slice(0, 60);
        const r = await api("/api/projects", { json: { name: nome, tipo: "codice" } });
        if (!r.ok) { avviso(await erroreDa(r)); return; }
        p = await r.json();
      } else {
        const cartella = cartelle[l.id];
        if (!l.acceso) { avviso(`${l.nome} è spento: accendilo con Jack aperto, oppure scegli un altro PC.`); return; }
        if (!cartella) { sceltaCartella(l); return; }
        const r = await api("/api/code/sessioni", { json: { pc: l.id, cartella, testo: testo.slice(0, 80) } });
        if (!r.ok) { avviso(await erroreDa(r)); return; }
        p = await r.json();
        ricordaRecente(l.id, cartella);
      }
      chiusi.delete(p.id);
      await ricaricaElenco();
      await nuovaConversazione(p.id);
      esciHome();
      form.requestSubmit();
    } finally {
      creando = false;
    }
  }, true);

  // ------------------------------------------------------------------ dentro una sessione su un PC
  function disegnaPill() {
    if (!sessione) { pill.hidden = true; return; }
    const l = sessione.luogo;
    const pc = pcs.find((x) => x.id === l.pc);
    const acceso = pc ? pc.acceso : true;
    pill.hidden = false;
    pill.innerHTML = `<span class="code-punto${acceso ? " acceso" : ""}"></span><span>${esc(pc?.nome || l.pc_nome || "PC")}</span><span class="code-pill-sep">·</span>${IC.cartella}<span>${esc(nomeCartella(l.cartella))}</span>`;
    pill.dataset.tip = (acceso ? "" : "Spento · ") + l.cartella;
  }
  pill.addEventListener("click", () => {
    if (!sessione) return;
    const l = sessione.luogo;
    const r = pill.getBoundingClientRect();
    mostraMenu(r.left, r.bottom + 6, [
      { icona: IC.copia, testo: "Copia il percorso", azione: () => navigator.clipboard?.writeText(l.cartella).then(() => avviso("Percorso copiato.")) },
      { icona: IC.piu, testo: "Nuova sessione qui", azione: () => nuovaInCartella({ luogo: l }) },
      { icona: IC.pc, testo: "I tuoi PC", azione: apriCollega },
    ]);
  });
  window.addEventListener("jack-progetto", (e) => {
    const p = e.detail;
    if (p) esciHome();
    const prima = sessione?.id;
    sessione = p && p.luogo ? { id: p.id, nome: p.nome, luogo: p.luogo } : null;
    document.body.classList.toggle("code-sessione", !!sessione);
    disegnaPill();
    if (sessione) caricaPc();
    sorveglia();
    if (sessione?.id !== prima) entraPannello();
  });

  // ------------------------------------------------------------------ pannello: Anteprima | Modifiche
  const pannello = el("aside", "pannello-code pannello-pc");
  pannello.id = "pannello-pc";
  pannello.hidden = true;
  pannello.setAttribute("aria-label", "Anteprima e modifiche");
  pannello.innerHTML = `
    <div class="pc-testa">
      <div class="segmenti pp-schede" role="tablist">
        <button type="button" data-vista="anteprima" class="selezionato">Anteprima</button>
        <button type="button" data-vista="modifiche">Modifiche<span class="pp-conta" hidden></span></button>
      </div>
      <span class="pp-spazio"></span>
      <button type="button" class="icona-azione pp-ricarica" data-tip="Ricarica">${IC.ricarica}</button>
      <button type="button" class="icona-azione pp-fuori" data-tip="Apri in una scheda">${IC.fuori}</button>
      <button type="button" class="icona-azione pp-chiudi" data-tip="Chiudi">${IC.x}</button>
    </div>
    <div class="pp-vista pp-anteprima">
      <div class="pp-barra"><button type="button" class="pp-pagina">${IC.browser}<span>index.html</span>${IC.giu}</button></div>
      <div class="pp-foglio">
        <iframe title="Anteprima del sito" sandbox="allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads" hidden></iframe>
        <div class="pp-vuoto"></div>
      </div>
    </div>
    <div class="pp-vista pp-modifiche" hidden>
      <div class="pp-elenco"></div>
      <div class="pp-diff" hidden></div>
    </div>`;
  document.body.appendChild(pannello);
  const btnPannello = el("button", "icona-azione", IC.lato);
  btnPannello.id = "btn-pannello-pc";
  btnPannello.type = "button";
  btnPannello.title = "Anteprima e modifiche";
  btnPannello.hidden = true;
  document.querySelector("header .header-azioni")?.prepend(btnPannello);

  const cornice = pannello.querySelector("iframe");
  const vuoto = pannello.querySelector(".pp-vuoto");
  const btnPagina = pannello.querySelector(".pp-pagina");
  const elencoMod = pannello.querySelector(".pp-elenco");
  const diffEl = pannello.querySelector(".pp-diff");
  const conta = pannello.querySelector(".pp-conta");
  let vista = "anteprima";
  let base = "", baseQuando = 0, pagine = [], pagina = "";
  let modificheViste = [];
  let ultimaConv = null;
  let timerRicarica = 0;
  const WEB = /\.(html?|css|m?js|json|svg|png|jpe?g|gif|webp|avif|ico|woff2?|ttf)$/i;

  const aperto = () => !pannello.hidden;
  function mostraPannello(si, ricorda = true) {
    if (si && !sessione) si = false;
    pannello.hidden = !si;
    document.body.classList.toggle("con-anteprima", si);
    btnPannello.classList.toggle("attiva", si);
    btnPannello.classList.remove("novita-file");
    if (ricorda && !mobile()) localStorage.setItem("jack_code_pannello", si ? "1" : "0");
    if (si) carica();
  }
  const carica = () => (vista === "anteprima" ? caricaAnteprima() : caricaModifiche());
  btnPannello.addEventListener("click", () => mostraPannello(!aperto()));
  pannello.querySelector(".pp-chiudi").addEventListener("click", () => mostraPannello(false));
  pannello.querySelector(".pp-schede").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-vista]");
    if (b) mostraVista(b.dataset.vista);
  });
  function mostraVista(v) {
    vista = v;
    pannello.querySelectorAll(".pp-schede button").forEach((b) => b.classList.toggle("selezionato", b.dataset.vista === v));
    pannello.querySelector(".pp-anteprima").hidden = v !== "anteprima";
    pannello.querySelector(".pp-modifiche").hidden = v !== "modifiche";
    pannello.querySelector(".pp-fuori").hidden = v !== "anteprima";
    if (aperto()) carica();
  }
  pannello.querySelector(".pp-ricarica").addEventListener("click", () => {
    if (vista === "anteprima") { baseQuando = 0; caricaAnteprima(true); } else caricaModifiche();
  });
  pannello.querySelector(".pp-fuori").addEventListener("click", () => {
    if (base && pagina) window.open(base + encodeURI(pagina), "_blank", "noopener");
  });

  function entraPannello() {
    base = ""; baseQuando = 0; pagine = []; pagina = ""; modificheViste = [];
    cornice.hidden = true;
    cornice.removeAttribute("src");
    conta.hidden = true;
    diffEl.hidden = true;
    btnPannello.hidden = !sessione;
    btnPannello.classList.remove("novita-file");
    if (!sessione) { mostraPannello(false, false); return; }
    pagina = localStorage.getItem("jack_code_pagina_" + sessione.id) || "";
    if (!mobile() && localStorage.getItem("jack_code_pannello") === "1") mostraPannello(true, false);
    else mostraPannello(false, false);
  }

  // L'inizio della sessione aperta: «Modifiche» mostra solo cosa e' cambiato da li'.
  function inizioSessione() {
    const c = (typeof conversazioni !== "undefined" ? conversazioni : []).find((x) => x.id === conversazioneAttivaId);
    const t = Date.parse(c?.created_at || "");
    return t ? t / 1000 - 5 : 0;
  }
  function sessioneCambiata() {
    if (conversazioneAttivaId === ultimaConv) return;
    ultimaConv = conversazioneAttivaId;
    if (sessione && aperto() && vista === "modifiche") caricaModifiche();
  }

  function mostraVuoto(titolo, testo) {
    cornice.hidden = true;
    vuoto.hidden = false;
    vuoto.innerHTML = `<div class="pp-vuoto-icona">${IC.browser}</div><div class="pp-vuoto-titolo">${esc(titolo)}</div><div class="pp-vuoto-testo">${esc(testo)}</div>`;
  }

  async function caricaAnteprima(ricarica) {
    if (!sessione) return;
    const id = sessione.id;
    if (!base || Date.now() - baseQuando > 3 * 3600 * 1000 || ricarica) {
      pannello.classList.add("in-caricamento");
      const r = await api("/api/code/anteprima", { json: { progetto: id } });
      pannello.classList.remove("in-caricamento");
      if (sessione?.id !== id) return;
      if (!r.ok) { mostraVuoto("Anteprima non disponibile", await erroreDa(r)); return; }
      const d = await r.json();
      base = d.base; baseQuando = Date.now(); pagine = d.pagine || [];
      if (!d.acceso) {
        const nome = sessione.luogo.pc_nome || "Il PC";
        mostraVuoto(`${nome} non risponde`, "Accendilo con Jack aperto per vedere l'anteprima dei siti.");
        return;
      }
    }
    if (!pagine.includes(pagina)) pagina = pagine[0] || "";
    if (!pagina) {
      btnPagina.hidden = true;
      mostraVuoto("Ancora nessuna pagina", "Chiedi a Jack di creare un sito o una pagina web: la vedi qui mentre la costruisce.");
      return;
    }
    mostraPagina(pagina);
  }
  function mostraPagina(p) {
    pagina = p;
    if (sessione) localStorage.setItem("jack_code_pagina_" + sessione.id, p);
    btnPagina.hidden = false;
    btnPagina.querySelector("span").textContent = p;
    vuoto.hidden = true;
    cornice.hidden = false;
    // Lo stesso indirizzo non ricarica: un segno diverso alla fine (il server non lo guarda).
    cornice.src = `${base}${encodeURI(p)}?v=${Date.now()}`;
  }
  btnPagina.addEventListener("click", () => {
    const r = btnPagina.getBoundingClientRect();
    const voci = pagine.map((p) => ({ icona: IC.file, testo: p, azione: () => mostraPagina(p) }));
    if (!voci.length) return;
    mostraMenu(r.left, r.bottom + 6, voci);
  });

  async function caricaModifiche() {
    if (!sessione) return;
    const id = sessione.id;
    diffEl.hidden = true;
    elencoMod.hidden = false;
    pannello.classList.add("in-caricamento");
    const r = await api("/api/code/modifiche", { json: { progetto: id, da: inizioSessione() } });
    pannello.classList.remove("in-caricamento");
    if (sessione?.id !== id) return;
    if (!r.ok) { elencoMod.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-testo">${esc(await erroreDa(r))}</div></div>`; return; }
    modificheViste = (await r.json()).file || [];
    aggiornaConta();
    elencoMod.innerHTML = "";
    if (!modificheViste.length) {
      elencoMod.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-icona">${IC.file}</div><div class="pp-vuoto-titolo">Nessuna modifica</div>
        <div class="pp-vuoto-testo">Quando Jack cambia un file in questa sessione lo trovi qui, con le righe aggiunte e tolte.</div></div>`;
      return;
    }
    const tot = modificheViste.reduce((s, f) => [s[0] + (f.piu || 0), s[1] + (f.meno || 0)], [0, 0]);
    elencoMod.appendChild(el("div", "pp-riassunto", `${modificheViste.length} ${modificheViste.length === 1 ? "file cambiato" : "file cambiati"}
      <span class="pp-piu">+${tot[0]}</span><span class="pp-meno">−${tot[1]}</span>`));
    for (const f of modificheViste) {
      const cartellaFile = f.percorso.includes("/") ? f.percorso.slice(0, f.percorso.lastIndexOf("/")) : "";
      const nome = f.percorso.split("/").pop();
      const b = el("button", `pp-file ${f.stato}`, `${IC.file}<span class="pp-file-nome">${esc(nome)}</span>
        <span class="pp-file-dove">${esc(cartellaFile)}</span>
        ${f.stato !== "modificato" ? `<span class="pp-stato">${f.stato}</span>` : ""}
        <span class="pp-numeri">${f.piu != null ? `<span class="pp-piu">+${f.piu}</span><span class="pp-meno">−${f.meno}</span>` : ""}</span>${IC.destra}`);
      b.type = "button";
      b.title = f.percorso;
      b.addEventListener("click", () => apriDiff(f));
      elencoMod.appendChild(b);
    }
  }
  function aggiornaConta() {
    conta.hidden = !modificheViste.length;
    conta.textContent = modificheViste.length;
  }

  async function apriDiff(f) {
    if (!sessione) return;
    const id = sessione.id;
    const r = await api("/api/code/modifiche", { json: { progetto: id, azione: "differenze", percorso: f.percorso, da: inizioSessione() } });
    if (sessione?.id !== id) return;
    if (!r.ok) { avviso(await erroreDa(r)); return; }
    const d = await r.json();
    elencoMod.hidden = true;
    diffEl.hidden = false;
    diffEl.innerHTML = `<div class="pd-testa">
        <button type="button" class="icona-azione pd-indietro" data-tip="Tutte le modifiche">${IC.indietro}</button>
        <span class="pd-nome" title="${esc(d.percorso)}">${esc(d.percorso)}</span>
        ${d.binario ? "" : `<span class="pp-piu">+${d.piu}</span><span class="pp-meno">−${d.meno}</span>`}
        <button type="button" class="pd-annulla">${IC.annulla}<span>Annulla</span></button>
      </div><div class="pd-corpo"></div>`;
    diffEl.querySelector(".pd-indietro").addEventListener("click", () => { diffEl.hidden = true; elencoMod.hidden = false; });
    diffEl.querySelector(".pd-annulla").addEventListener("click", () => riporta(f));
    const corpo = diffEl.querySelector(".pd-corpo");
    if (d.binario) { corpo.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-testo">File troppo grande o non di testo: niente confronto riga per riga.</div></div>`; return; }
    // Numeri di riga dalle intestazioni @@ -a,b +c,d @@
    let vecchia = 0, nuova = 0;
    const righe = [];
    for (const r of d.righe || []) {
      const m = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(r);
      if (m) { vecchia = +m[1]; nuova = +m[2]; righe.push(`<div class="pd-riga pd-salto"><span class="pd-n"></span><span class="pd-n"></span><code>⋯</code></div>`); continue; }
      const segno = r[0], testo = esc(r.slice(1)) || " ";
      if (segno === "+") righe.push(`<div class="pd-riga pd-piu"><span class="pd-n"></span><span class="pd-n">${nuova++}</span><code>${testo}</code></div>`);
      else if (segno === "-") righe.push(`<div class="pd-riga pd-meno"><span class="pd-n">${vecchia++}</span><span class="pd-n"></span><code>${testo}</code></div>`);
      else righe.push(`<div class="pd-riga"><span class="pd-n">${vecchia++}</span><span class="pd-n">${nuova++}</span><code>${testo}</code></div>`);
    }
    corpo.innerHTML = righe.join("");
  }

  async function riporta(f) {
    const testo = f.stato === "nuovo" ? `Togliere ${f.percorso}? L'ha creato Jack in questa sessione.` : `Riportare ${f.percorso} com'era all'inizio della sessione?`;
    if (!confirm(`${testo}\n\nLa versione di adesso resta tra le copie di Jack.`)) return;
    const r = await api("/api/code/modifiche", { json: { progetto: sessione.id, azione: "riporta", percorso: f.percorso, da: inizioSessione() } });
    if (!r.ok) { avviso(await erroreDa(r)); return; }
    avviso(`${f.percorso}: ${(await r.json()).esito || "fatto"}.`);
    await caricaModifiche();
    if (WEB.test(f.percorso)) ricaricaPresto();
  }

  function ricaricaPresto(nuovaPagina) {
    clearTimeout(timerRicarica);
    timerRicarica = setTimeout(async () => {
      if (!sessione) return;
      if (nuovaPagina && !pagine.includes(nuovaPagina)) { pagine = [...pagine, nuovaPagina]; }
      if (nuovaPagina) pagina = nuovaPagina;
      if (aperto() && vista === "anteprima") {
        if (base && pagina) mostraPagina(pagina); else caricaAnteprima(true);
      }
    }, 350);
  }

  // Jack ha cambiato un file: l'anteprima si aggiorna da sola; una pagina nuova si apre da sola.
  window.addEventListener("jack-file-pc", (e) => {
    if (!sessione) return;
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const p = String(d.percorso || "");
    const html = /\.html?$/i.test(p) && d.azione !== "elimina_file";
    if (aperto() && vista === "modifiche") caricaModifiche();
    else { modificheViste = modificheViste.some((f) => f.percorso === p) ? modificheViste : [...modificheViste, { percorso: p }]; aggiornaConta(); }
    if (!WEB.test(p)) return;
    if (html && !pagine.includes(p)) pagine = [...pagine, p];
    if (html && !aperto() && !mobile()) { pagina = p; mostraVista("anteprima"); mostraPannello(true); return; }
    if (!aperto()) btnPannello.classList.add("novita-file");
    ricaricaPresto(html && (!pagina || !pagine.includes(pagina)) ? p : null);
  });
  // Jack chiede di mostrare una pagina (strumento mostra_anteprima).
  window.addEventListener("jack-anteprima", (e) => {
    if (!sessione) return;
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    pagina = String(d.percorso || "index.html");
    if (!pagine.includes(pagina)) pagine = [...pagine, pagina];
    if (vista !== "anteprima") mostraVista("anteprima");
    if (!aperto()) {
      if (mobile()) { btnPannello.classList.add("novita-file"); return; }
      mostraPannello(true);
      return;
    }
    if (base) mostraPagina(pagina); else caricaAnteprima();
  });

  // ------------------------------------------------------------------ permesso per i comandi
  window.addEventListener("jack-consenso", (e) => {
    let d;
    try { d = JSON.parse(e.detail); } catch { return; }
    const riga = el("div", "riga jack riga-consenso");
    const card = el("div", "code-consenso", `
      <div class="cs-testa">${IC.terminale}<span>Jack vuole eseguire un comando su <b>${esc(d.pc)}</b></span></div>
      ${d.perche ? `<div class="cs-perche">${esc(d.perche)}</div>` : ""}
      <pre class="cs-comando"><code>${esc(d.comando)}</code></pre>
      <div class="cs-dove">${IC.cartella}<span>${esc(d.cartella)}</span></div>
      <div class="cs-azioni">
        <button type="button" class="btn-confermo" data-scelta="si">Esegui</button>
        <button type="button" class="btn-annulla" data-scelta="sempre">Sempre in questa chat</button>
        <button type="button" class="btn-annulla" data-scelta="no">No</button>
      </div>`);
    riga.appendChild(card);
    messaggi.appendChild(riga);
    riga.scrollIntoView({ block: "nearest", behavior: "smooth" });
    card.querySelector(".cs-azioni").addEventListener("click", async (ev) => {
      const b = ev.target.closest("button[data-scelta]");
      if (!b) return;
      const scelta = b.dataset.scelta;
      card.querySelectorAll(".cs-azioni button").forEach((x) => { x.disabled = true; });
      const r = await api("/api/code/consenso", { json: { id: d.id, scelta } });
      const valido = r.ok && (await r.json()).ok;
      card.classList.add("deciso", scelta === "no" ? "negato" : "concesso");
      card.querySelector(".cs-azioni").innerHTML = !valido
        ? `<span class="cs-esito">Richiesta scaduta: il comando non è stato eseguito.</span>`
        : scelta === "no" ? `<span class="cs-esito">${IC.x}Non eseguito</span>`
        : `<span class="cs-esito">${IC.spunta}${scelta === "sempre" ? "Permesso dato per tutta la chat" : "Permesso dato"}</span>`;
    });
  });

  // ------------------------------------------------------------------ avvio
  if (typeof statoAccount !== "undefined" && statoAccount?.username) { aggiornaAccount(statoAccount); caricaPc(); }
  window.JackCode = { apriHome, apriCollega, caricaPc, stato: () => ({ home, pcs, sessione, luogo: luogoAttuale(), pannello: aperto(), vista, pagina }) };
  // Il menu puo' essere stato disegnato prima che questo file fosse pronto: si ridisegna.
  if (typeof renderizzaConversazioni === "function") renderizzaConversazioni();
})();
