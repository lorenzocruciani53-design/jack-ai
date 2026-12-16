// Jack Code: la sua schermata (come una chat nuova) e i computer collegati.
// - «Jack Code» nel menu apre subito la schermata: sotto la casella si sceglie su quale PC e in
//   quale cartella lavorare (o «Nel browser», coi file su Jack e «Avvia»). Il primo messaggio
//   crea la sessione e la apre come una chat.
// - Un account puo' avere piu' PC (anche insieme): dal telefono si sceglie su quale lavorare.
// - Quando Jack vuole eseguire un comando, in chat compare la richiesta con «Esegui» / «No».
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const svg = (d) => `<svg viewBox="0 0 24 24" class="icona">${d}</svg>`;
  const IC = {
    codice: svg('<polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="13.5" y1="5" x2="10.5" y2="19"/>'),
    pc: svg('<rect x="3" y="4" width="18" height="12" rx="2"/><line x1="8" y1="20" x2="16" y2="20"/><line x1="12" y1="16" x2="12" y2="20"/>'),
    cartella: svg('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'),
    giu: svg('<polyline points="6 9 12 15 18 9"/>'),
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
  };

  let account = null;
  let pcs = [];            // [{id, nome, acceso, questo, sistema}]
  let locale = false;      // il server e' questo PC (app di Jack sul computer)
  let online = null;       // app sul PC: collegamento a Jack online
  let home = false;
  let creando = false;
  let sessione = null;     // {id, nome, luogo} della chat aperta, se e' una sessione su un PC
  let timerStato = 0;
  const leggi = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  let pcScelto = localStorage.getItem("jack_code_pc") || "";
  let cartelle = leggi("jack_code_cartelle", {});    // pc -> cartella scelta
  let recenti = leggi("jack_code_recenti", []);      // [{pc, cartella}]

  const btnSidebar = $("btn-jack-code");
  const benvenuto = $("benvenuto");
  const barra = document.querySelector(".barra-inferiore");
  const form = $("form-invio");
  const input = $("input-messaggio");
  const messaggi = $("messaggi");
  if (!btnSidebar || !benvenuto || !barra || !form || !input) return;

  // ------------------------------------------------------------------ pezzi della schermata
  const testa = el("div", "code-testa", `<div class="code-logo">${IC.codice}</div>
    <div class="code-nome">Jack Code</div>
    <div class="code-sotto">Jack lavora sui file del tuo computer: legge, modifica e prova. Tu guardi e decidi.</div>`);
  benvenuto.appendChild(testa);
  const luogoEl = el("div", "code-luogo");
  luogoEl.id = "code-luogo";
  luogoEl.hidden = true;
  barra.appendChild(luogoEl);
  const recentiEl = el("div", "code-recenti");
  recentiEl.hidden = true;
  barra.appendChild(recentiEl);
  const pill = el("button", "code-pill");
  pill.type = "button";
  pill.hidden = true;
  ($("pill-protetta") || document.querySelector("header .marchio"))?.after(pill);

  const ponte = () => (window.pywebview && window.pywebview.api && window.pywebview.api.collega_pc ? window.pywebview.api : null);
  const nomeCartella = (p) => String(p || "").replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;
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
    disegnaRecenti();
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

  function disegnaRecenti() {
    const sessioni = (typeof progetti !== "undefined" ? progetti : [])
      .filter((p) => p.tipo === "codice" && !p.nascosto && !p.locked)
      .map((p) => ({ p, ultima: ultimaChat(p.id) }))
      .filter((x) => x.ultima)
      .sort((a, b) => String(b.ultima.updated_at || "").localeCompare(String(a.ultima.updated_at || "")))
      .slice(0, 4);
    recentiEl.innerHTML = "";
    recentiEl.hidden = !home || !sessioni.length;
    if (recentiEl.hidden) return;
    recentiEl.appendChild(el("div", "code-recenti-titolo", "Recenti"));
    for (const { p, ultima } of sessioni) {
      const b = el("button", "code-recente");
      b.type = "button";
      const dove = p.luogo ? `${esc(p.luogo.pc_nome)} · ${esc(nomeCartella(p.luogo.cartella))}` : "Nel browser";
      b.innerHTML = `${IC.codice}<span class="code-recente-nome">${esc(p.name)}</span><span class="code-recente-dove">${dove}</span>`;
      b.addEventListener("click", () => { esciHome(); apriConversazione(ultima.id); });
      recentiEl.appendChild(b);
    }
  }
  function ultimaChat(pid) {
    const lista = (typeof conversazioni !== "undefined" ? conversazioni : []).filter((c) => c.project_id === pid);
    return lista.sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")))[0] || null;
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
      const altri = pcs.filter((p) => !p.questo);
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
      if (!pcs.length) elencoPc.appendChild(el("div", "code-elenco-vuoto", "Nessun PC collegato per ora."));
      elencoPc.hidden = !pcs.length && !altri.length;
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

  // ------------------------------------------------------------------ la schermata
  let segnaposto = "";
  async function apriHome() {
    if (!account?.jack_code) {
      avviso("Jack Code è compreso dal piano Plus in su.");
      $("btn-impostazioni")?.click();
      setTimeout(() => document.querySelector('[data-sezione="abbonamento"]')?.click(), 60);
      return;
    }
    await nuovaConversazione();
    entraHome();
  }
  function entraHome() {
    home = true;
    document.body.classList.add("code-home");
    btnSidebar.classList.add("attiva");
    if (!segnaposto) segnaposto = input.placeholder;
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
    btnSidebar.classList.remove("attiva");
    input.placeholder = segnaposto || input.placeholder;
    luogoEl.hidden = true;
    recentiEl.hidden = true;
    sorveglia();
  }
  btnSidebar.addEventListener("click", () => { if (isMobile()) chiudiSidebar(); apriHome(); });

  // Si esce dalla schermata aprendo una chat, una chat nuova o un progetto (non col menu dei PC).
  document.addEventListener("click", (e) => {
    if (!home || e.target.closest("#btn-jack-code")) return;
    if (e.target.closest(".voce-conversazione, .voce-progetto, #btn-nuova-chat, #btn-nuova-chat-header, .cerca-risultati, .btn-nuova-protetta, .voce-bloccata")) esciHome();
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
      { icona: IC.pc, testo: "I tuoi PC", azione: apriCollega },
    ]);
  });
  window.addEventListener("jack-progetto", (e) => {
    const p = e.detail;
    if (p) esciHome();
    sessione = p && p.luogo ? { id: p.id, nome: p.nome, luogo: p.luogo } : null;
    document.body.classList.toggle("code-sessione", !!sessione);
    disegnaPill();
    if (sessione) caricaPc();
    sorveglia();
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

  // ------------------------------------------------------------------ account
  window.addEventListener("jack-account", (e) => {
    account = e.detail;
    if (account?.jack_code) caricaPc();
  });
  if (typeof statoAccount !== "undefined" && statoAccount?.username) { account = statoAccount; if (account.jack_code) caricaPc(); }
  window.JackCode = { apriHome, apriCollega, caricaPc, stato: () => ({ home, pcs, sessione, luogo: luogoAttuale() }) };
})();
