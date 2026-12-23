/* La scheda di una chat (app/scheda_chat.py): tienila premuta nell'elenco e leggi a che punto e' senza aprirla.
   Nella chat non si scrive niente. Se Jack sta lavorando li' dentro, la scheda lo mostra dal vivo.
   Col dito sale dal basso, col mouse compare accanto all'elenco; la chiudono gli stessi gesti dei menu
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
  let timer = 0, segno = 0, da = null, premuta = null;
  const lascia = () => { clearTimeout(timer); clearTimeout(segno); premuta?.classList.remove("rs-premuta"); timer = segno = 0; da = premuta = null; };
  addEventListener("pointermove", (e) => { if (da && Math.hypot(e.clientX - da.x, e.clientY - da.y) > 9) lascia(); }, { capture: true, passive: true });
  for (const tipo of ["pointerup", "pointercancel", "dragstart", "blur"]) addEventListener(tipo, (e) => { if (tipo !== "blur" || e.target === window) lascia(); }, true);

  function tieni(voce, azione) {
    voce.addEventListener("pointerdown", (e) => {
      conDito = e.pointerType !== "mouse";
      lascia();
      if (e.button !== 0 || !e.isPrimary || e.ctrlKey || e.metaKey || e.target.closest("button, input")) return;
      const p = da = { x: e.clientX, y: e.clientY };
      segno = setTimeout(() => { premuta = voce; voce.classList.add("rs-premuta"); }, 140); // un tocco normale non si vede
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
  // Le parole della persona e di Jack non si traducono: solo le etichette, i passaggi e le azioni, scritti dall'app.
  const libero = (tag, classe, testo) => { const n = crea(tag, classe, testo); n.dir = "auto"; n.dataset.noTraduci = ""; return n; };
  const icona = (quale) => { const n = crea("span", "rs-segno"); n.insertAdjacentHTML("afterbegin", quale); return n; }; // solo icone dell'app

  const STATI = { lavora: "Jack ci sta lavorando", aspetta: "Tocca a te", risposto: "Jack ha risposto", ferma: "Senza risposta", vuota: "Ancora vuota" };
  const OGNI = 2000, FERMO = 4000, BASTA = 10 * 60 * 1000; // ms: quanto spesso si guarda se Jack lavora, e quando si smette
  const tempo = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

  function parte(classe, nome, ...dentro) {
    const s = crea("section", "rs-parte " + classe);
    s.append(crea("h4", "", nome), ...dentro);
    return s;
  }

  // Il percorso: una riga per ogni cosa fatta, unite da un filo.
  function percorso(cose, azioni) {
    const ol = crea("ol", "rs-percorso");
    for (const f of cose) {
      const li = crea("li"), testo = crea("div");
      testo.append(libero("b", "", f.cosa));
      if (f.dettaglio) testo.append(libero("span", "", f.dettaglio));
      li.append(icona(IC.controlla), testo);
      ol.append(li);
    }
    // Le azioni vere vengono dal registro dell'app, mai dall'AI: quelle che non ha potuto ricontrollare lo dicono.
    for (const a of azioni) {
      const li = crea("li", a.visto ? "" : "rs-dubbio"), testo = crea("div");
      testo.append(crea("b", "", a.testo));
      if (!a.visto) testo.append(crea("span", "", "Non ho potuto controllare che sia riuscita."));
      li.append(a.visto ? icona(IC.controlla) : crea("span", "rs-segno", "!"), testo);
      ol.append(li);
    }
    return ol;
  }

  // Quello che Jack sta facendo adesso. Si aggiorna sul posto: si muove solo il passaggio nuovo.
  function quadroVivo() {
    const box = crea("section", "rs-vivo");
    const testa = crea("div", "rs-vivo-testa"), frase = crea("span", "rs-vivo-frase"), quanto = crea("span", "rs-vivo-tempo");
    testa.insertAdjacentHTML("afterbegin", ATOMO_HTML);
    accendiAtomo(testa.firstChild);
    testa.append(frase, quanto);
    const passati = crea("ul", "rs-passati"), scrive = libero("p", "rs-scrive", ""), lavori = crea("div", "rs-lavori");
    box.append(testa, passati, scrive, lavori);
    let inizio = Date.now(), firma = "";
    const orologio = setInterval(() => { if (!box.isConnected) return clearInterval(orologio); batti(); }, 1000);
    const batti = () => { quanto.textContent = tempo((Date.now() - inizio) / 1000); };
    return {
      box,
      metti(v) {
        if (Math.abs(Date.now() - v.secondi * 1000 - inizio) > 1500) inizio = Date.now() - v.secondi * 1000;
        batti();
        const adesso = v.scrive ? "Scrivo la risposta" : v.passi.at(-1) || v.lavori[0]?.passo || "Sto pensando";
        if (frase.textContent !== adesso && frase.dataset.ora !== adesso) { frase.dataset.ora = adesso; frase.textContent = adesso; frase.classList.remove("rs-nuovo"); void frase.offsetWidth; frase.classList.add("rs-nuovo"); }
        const prima = v.scrive ? v.passi : v.passi.slice(0, -1);
        const visti = new Set([...passati.children].map((n) => n.dataset.passo));
        const nuova = JSON.stringify(prima);
        if (nuova !== firma) {
          firma = nuova;
          passati.replaceChildren(...prima.slice(-4).map((p) => {
            const li = crea("li", visti.has(p) ? "" : "rs-nuovo");
            li.dataset.passo = p;
            li.append(icona(IC.controlla), crea("span", "", p));
            return li;
          }));
        }
        scrive.textContent = v.scrive;
        lavori.replaceChildren(...v.lavori.filter((l) => l.parti.length).map((l) => {
          const fatte = l.parti.filter((p) => p.stato === "fatto").length;
          const d = crea("div", "rs-lavoro"), riga = crea("div", "rs-lavoro-riga"), barra = crea("div", "rs-barra"), pieno = crea("i");
          riga.append(libero("b", "", l.titolo), crea("span", "", `${fatte}/${l.parti.length}`));
          pieno.style.transform = `scaleX(${fatte / l.parti.length})`;
          barra.append(pieno);
          const ora = l.parti.find((p) => p.stato === "in_corso");
          d.append(riga, barra);
          if (ora) d.append(libero("span", "rs-lavoro-ora", ora.titolo));
          return d;
        }));
      },
    };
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
    const sotto = crea("div", "rs-sotto");
    const progetto = progetti.find((p) => p.id === conv.project_id);
    sotto.append(stato);
    if (progetto?.luogo?.pc_nome) sotto.append(libero("span", "rs-dove", progetto.luogo.pc_nome));
    testa.append(sotto, libero("h3", "", titoloConv(conv)));

    const corpo = crea("div", "rs-corpo");
    const azioni = crea("footer", "rs-azioni");
    const altro = crea("button", "rs-btn", "Altre azioni");
    const vai = crea("button", "rs-btn primario", "Apri la chat");
    altro.type = vai.type = "button";
    altro.addEventListener("click", () => menuConv(conv, spanTitolo, x, y));
    vai.addEventListener("click", async () => {
      const rispondi = vai.dataset.rispondi;
      chiudiMenu();
      await apriDaElenco(conv);
      if (rispondi && !isMobile()) inputEl.focus();
    });
    azioni.append(altro, vai);
    m.append(testa, corpo, azioni);

    // Sul computer sta accanto all'elenco, all'altezza della chat; sempre tutta dentro lo schermo, anche quando cresce.
    const lato = document.getElementById("sidebar")?.getBoundingClientRect();
    const posiziona = () => {
      if (foglio) return;
      const largo = m.offsetWidth, rtl = document.documentElement.dir === "rtl";
      let sx = rtl ? x - 12 - largo : x + 12;
      if (lato && x >= lato.left && x <= lato.right) sx = rtl ? lato.left - 10 - largo : lato.right + 10;
      m.style.left = Math.max(8, Math.min(sx, innerWidth - largo - 8)) + "px";
      m.style.top = Math.max(8, Math.min(y - 70, innerHeight - m.offsetHeight - 8)) + "px";
    };
    if (foglio) {
      m._velo = crea("div", "menu-velo");
      document.body.append(m._velo, m);
      trascinaPerChiudere(m, chiudiMenu);
    } else document.body.append(m);

    const scheda = { conv, m, corpo, stato, vai, posiziona, vivo: null };
    disegna(scheda, { stato: "", azioni: [], fatto_prima: [], chiesto: "" }, true);
    m.focus({ preventScroll: true });
    segui(scheda);
  }

  function disegna(s, d, attesa) {
    const r = d.racconto, lavora = d.stato === "lavora";
    const serve = lavora ? [] : r ? r.serve : d.domanda ? [d.domanda] : [];
    const quale = serve.length && d.stato === "risposto" ? "aspetta" : d.stato === "aspetta" && !serve.length ? "risposto" : d.stato;
    s.stato.textContent = STATI[quale] || "";
    s.stato.dataset.stato = quale;
    s.vai.textContent = serve.length ? "Rispondi" : "Apri la chat";
    s.vai.dataset.rispondi = serve.length ? "1" : "";

    const parti = [];
    s.vivo = null;
    if (lavora) {
      if (d.chiesto) parti.push(parte("rs-chiesto", "Hai chiesto", libero("p", "", d.chiesto)));
      s.vivo = quadroVivo();
      s.vivo.metti(d.vivo);
      parti.push(s.vivo.box);
    } else if (r) parti.push(libero("p", "rs-breve", r.in_breve));
    else if (attesa) {
      const a = crea("div", "rs-attesa");
      a.setAttribute("role", "status");
      a.setAttribute("aria-label", "Preparo il riassunto…");
      a.append(crea("i"), crea("i"));
      parti.push(a);
    }
    if (!r && !lavora && d.chiesto) parti.push(parte("rs-chiesto", "Hai chiesto", libero("p", "", d.chiesto)));
    if (!r && !lavora && !attesa && d.risposta) parti.push(parte("rs-chiesto", "Ultima risposta di Jack", libero("p", "", d.risposta)));

    const cose = r ? r.fatto : d.fatto_prima;
    const fatto = cose.length || d.azioni.length ? parte("rs-fatto", "Cosa ho fatto", percorso(cose, d.azioni)) : null;
    let tocca = null;
    if (serve.length) {
      const ul = crea("ul", "rs-serve-elenco");
      for (const t of serve) ul.append(libero("li", "", t));
      tocca = parte("rs-serve", "Cosa mi serve da te", ul);
    } else if (r) tocca = parte("rs-serve rs-niente", "Cosa mi serve da te", crea("p", "", "Niente: per ora non devi fare nulla."));
    const dopo = r?.dopo ? parte("rs-dopo", "Cosa farei dopo", libero("p", "", r.dopo)) : null;
    if (fatto || tocca || dopo) {
      const griglia = crea("div", "rs-griglia"), destra = crea("div", "rs-destra");
      destra.append(...[tocca, dopo].filter(Boolean));
      if (destra.children.length) griglia.append(destra);
      if (fatto) griglia.append(fatto);
      griglia.classList.toggle("due", !!fatto && !!destra.children.length);
      parti.push(griglia);
    }
    if (!parti.length) parti.push(crea("p", "rs-nota", "In questa chat non c'è ancora niente da riassumere."));
    // Entrano una dopo l'altra, dall'alto.
    const mosse = parti.flatMap((p) => (p.classList.contains("rs-griglia") ? [...p.querySelectorAll(".rs-parte, .rs-percorso > li")] : [p]));
    mosse.forEach((n, i) => { n.classList.add("rs-entra"); n.style.setProperty("--i", Math.min(i, 9)); });
    s.corpo.replaceChildren(...parti);
    s.posiziona();
  }

  // Finche' la scheda resta aperta segue la chat: se Jack lavora mostra i passaggi, quando finisce si rifa' da sola.
  async function segui(s) {
    const aperta = () => s.m.isConnected && s.m.id; // chiudiMenu toglie l'id
    const aspetta = (ms) => new Promise((f) => setTimeout(f, ms));
    const smette = Date.now() + BASTA;
    if (!(await carica(s, aperta))) return;
    while (aperta() && Date.now() < smette) {
      await aspetta(s.vivo ? OGNI : FERMO);
      if (!aperta()) return;
      if (document.hidden) continue;
      let v;
      try {
        const r = await api(`/api/conversations/${s.conv.id}/scheda?vivo=1`);
        if (!r.ok) continue;
        v = (await r.json()).vivo;
      } catch { continue; } // senza rete: si riprova
      if (!aperta()) return;
      if (v && s.vivo) { s.vivo.metti(v); s.posiziona(); }
      else if (v || s.vivo) await carica(s, aperta); // ha cominciato o ha finito mentre guardavi
    }
  }

  async function carica(s, aperta) {
    const lingua = window.LINGUA_APP || "it";
    const indirizzo = `/api/conversations/${s.conv.id}/scheda`;
    const guasto = (testo) => { s.vivo = null; s.stato.textContent = ""; s.corpo.replaceChildren(crea("p", "rs-nota", testo)); s.posiziona(); return false; };
    try {
      const r = await api(`${indirizzo}?lingua=${lingua}`);
      if (!aperta()) return false;
      if (!r.ok) return guasto(await erroreDa(r));
      const d = await r.json();
      if (!aperta()) return false;
      disegna(s, d, d.manca);
      if (!d.manca) return true;
      let racconto = null;
      try {
        const p = await api(indirizzo, { method: "POST", json: { lingua } });
        if (p.ok) racconto = (await p.json()).racconto;
      } catch { /* senza rete restano i fatti */ }
      if (aperta()) disegna(s, { ...d, racconto }, false);
      return true;
    } catch {
      return aperta() ? guasto("Non riesco a leggere questa chat: riprova.") : false;
    }
  }

  return { tieni, apri, colDito: () => conDito };
})();
