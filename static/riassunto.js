/* La scheda di una chat (app/scheda_chat.py): tienila premuta nell'elenco e leggi a che punto e' senza aprirla.
   Nella chat non si scrive niente. Col dito sale dal basso, col mouse compare accanto; la chiudono gli stessi gesti dei menu
   (tocco fuori, trascinata giu', Esc, tasto indietro) perche' usa lo stesso posto: #menu-contestuale. */
window.JackRiassunto = (() => {
  const DITO = 450, MOUSE = 700; // col mouse piu' a lungo: chi trascina una chat spesso la tiene ferma un momento
  let conDito = false; // l'ultima pressione sull'elenco era col dito?
  let ingoia = false; // la scheda si e' aperta: quello che arriva quando lasci (mousedown, clic) non deve toccare altro
  let timerIngoia = 0;

  const ferma = (e) => { if (ingoia) { e.preventDefault(); e.stopImmediatePropagation(); } };
  for (const tipo of ["mousedown", "mouseup", "click", "dragstart"]) addEventListener(tipo, ferma, true);
  for (const tipo of ["pointerup", "pointercancel"]) {
    addEventListener(tipo, () => { if (ingoia) { clearTimeout(timerIngoia); timerIngoia = setTimeout(() => { ingoia = false; }, 350); } }, true);
  }

  // Pressione lunga e ferma: se il dito si muove o si alza non parte. Il dito si ascolta su tutta la pagina e non sulla voce,
  // perche' l'elenco puo' ridisegnarsi mentre premi: la voce sparirebbe senza sapere che hai lasciato.
  let timer = 0, da = null;
  const lascia = () => { clearTimeout(timer); timer = 0; da = null; };
  addEventListener("pointermove", (e) => { if (da && Math.hypot(e.clientX - da.x, e.clientY - da.y) > 9) lascia(); }, { capture: true, passive: true });
  for (const tipo of ["pointerup", "pointercancel", "dragstart", "blur"]) addEventListener(tipo, (e) => { if (tipo !== "blur" || e.target === window) lascia(); }, true);

  function tieni(voce, azione) {
    voce.addEventListener("pointerdown", (e) => {
      conDito = e.pointerType !== "mouse";
      lascia();
      if (e.button !== 0 || !e.isPrimary || e.ctrlKey || e.metaKey || e.target.closest("button, input")) return;
      const p = da = { x: e.clientX, y: e.clientY };
      timer = setTimeout(() => {
        lascia();
        clearTimeout(timerIngoia);
        ingoia = true;
        if (conDito) navigator.vibrate?.(12);
        azione(p.x, p.y);
      }, conDito ? DITO : MOUSE);
    });
  }

  const crea = (tag, classe, testo) => {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (testo) n.textContent = testo;
    return n;
  };
  // Le parole della persona e di Jack non si traducono: solo le etichette (e le azioni, scritte dall'app).
  const libero = (tag, classe, testo) => { const n = crea(tag, classe, testo); n.dir = "auto"; n.dataset.noTraduci = ""; return n; };

  const STATI = {
    lavora: "Jack ci sta lavorando", aspetta: "Tocca a te", risposto: "Jack ha risposto",
    ferma: "Senza risposta", vuota: "Ancora vuota",
  };

  function sezione(nome, ...dentro) {
    const s = crea("section", "rs-parte");
    s.append(crea("h4", "", nome), ...dentro);
    return s;
  }

  function disegna(corpo, d, attesa) {
    const r = d.racconto;
    const parti = [];
    // Per prima la cosa che serve di piu': su uno schermo piccolo in fondo restava tagliata.
    const aspetta = r?.aspetta || d.domanda;
    if (aspetta && d.stato !== "lavora") {
      const s = sezione("Aspetta da te", libero("p", "", aspetta));
      s.classList.add("rs-tocca-a-te");
      parti.push(s);
    }
    const chiesto = r?.scopo || d.chiesto;
    if (chiesto) parti.push(sezione(r ? "Cosa vuoi ottenere" : "Hai chiesto", libero("p", "", chiesto)));
    // Le azioni vere (✓ ricontrollata, ! non ricontrollata) vengono dal registro dell'app, mai dall'AI.
    const elenco = crea("ul", "rs-elenco");
    for (const f of r?.fatto || []) elenco.append(libero("li", "", f));
    for (const a of d.azioni) elenco.append(crea("li", a.visto ? "rs-visto" : "rs-dubbio", a.testo));
    if (elenco.children.length) parti.push(sezione("Cosa è stato fatto", elenco));
    const punto = r?.punto || (attesa ? "" : d.risposta);
    if (punto && d.stato !== "lavora") parti.push(sezione(r?.punto ? "A che punto è" : "Ultima risposta di Jack", libero("p", "", punto)));
    if (attesa) {
      const a = crea("div", "rs-attesa");
      a.setAttribute("role", "status");
      a.append(crea("span", "rs-attesa-testo", "Preparo il riassunto…"), crea("i"), crea("i"), crea("i"));
      parti.push(a);
    }
    if (!parti.length) parti.push(crea("p", "rs-nota", "In questa chat non c'è ancora niente da riassumere."));
    corpo.replaceChildren(...parti);
  }

  function apri(conv, x, y, spanTitolo) {
    if (conv.nascosta) return menuConv(conv, spanTitolo, x, y); // chiusa col PIN: prima si sblocca
    chiudiMenu();
    menuPiu.hidden = true;
    const foglio = isMobile();
    const m = crea("div", "menu-popup scheda-chat");
    if (foglio) m.classList.add("foglio", "scorre");
    m.id = "menu-contestuale";
    m.setAttribute("role", "dialog");
    m.setAttribute("aria-label", "Riassunto della chat");
    m.tabIndex = -1;

    const testa = crea("header", "rs-testa");
    const stato = crea("span", "rs-stato");
    const sotto = crea("p", "rs-sotto");
    const progetto = progetti.find((p) => p.id === conv.project_id);
    sotto.append(stato);
    if (progetto?.luogo?.pc_nome) sotto.append(libero("span", "rs-dove", progetto.luogo.pc_nome));
    testa.append(libero("h3", "", titoloConv(conv)), sotto);

    const corpo = crea("div", "rs-corpo");
    const azioni = crea("footer", "rs-azioni");
    const altro = crea("button", "rs-btn", "Altre azioni");
    const vai = crea("button", "rs-btn primario", "Apri la chat");
    altro.type = vai.type = "button";
    altro.addEventListener("click", () => menuConv(conv, spanTitolo, x, y));
    vai.addEventListener("click", () => { chiudiMenu(); apriDaElenco(conv); });
    azioni.append(altro, vai);
    m.append(testa, corpo, azioni);

    const attesaIniziale = { stato: "", azioni: [] };
    disegna(corpo, attesaIniziale, true);

    // Accanto al puntatore, sempre tutta dentro lo schermo anche quando il testo cresce.
    const posiziona = () => {
      if (foglio) return;
      const r = m.getBoundingClientRect();
      m.style.left = Math.max(8, Math.min(x + 12, innerWidth - r.width - 8)) + "px";
      m.style.top = Math.max(8, Math.min(y - 20, innerHeight - m.offsetHeight - 8)) + "px";
    };
    if (foglio) {
      m._velo = crea("div", "menu-velo");
      document.body.append(m._velo, m);
      trascinaPerChiudere(m, chiudiMenu);
    } else document.body.append(m);
    posiziona();
    m.focus({ preventScroll: true });

    carica(conv, m, corpo, stato, posiziona);
  }

  async function carica(conv, m, corpo, stato, posiziona) {
    const aperta = () => m.isConnected && m.id; // chiudiMenu toglie l'id
    const lingua = window.LINGUA_APP || "it";
    const indirizzo = `/api/conversations/${conv.id}/scheda`;
    const mostra = (d, attesa) => {
      disegna(corpo, d, attesa);
      const s = d.stato === "risposto" && d.racconto?.aspetta ? "aspetta" : d.stato;
      stato.textContent = STATI[s] || "";
      stato.dataset.stato = s;
      posiziona();
    };
    const guasto = (testo) => { corpo.replaceChildren(crea("p", "rs-nota", testo)); posiziona(); };
    try {
      const r = await api(`${indirizzo}?lingua=${lingua}`);
      if (!aperta()) return;
      if (!r.ok) return guasto(await erroreDa(r));
      const d = await r.json();
      if (!aperta()) return;
      mostra(d, d.manca);
      if (!d.manca) return;
      let racconto = null;
      try {
        const s = await api(indirizzo, { method: "POST", json: { lingua } });
        if (s.ok) racconto = (await s.json()).racconto;
      } catch { /* senza rete restano i fatti */ }
      if (aperta()) mostra({ ...d, racconto }, false);
    } catch {
      if (aperta()) guasto("Non riesco a leggere questa chat: riprova.");
    }
  }

  return { tieni, apri, colDito: () => conDito };
})();
