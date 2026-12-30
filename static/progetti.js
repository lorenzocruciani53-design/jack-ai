/* La pagina di un progetto (dentro #pagina-progetti, chat-menu.js): di cosa si tratta, quello che Jack ha trovato, quello che manca, i file
   e la memoria. Quando la apri, se c'e' qualcosa di nuovo Jack lo controlla intanto che leggi (app/progetti_controllo.py) e la pagina si
   aggiorna da sola. La pagina di un progetto e' sempre la stessa finche' non se ne apre un'altra: si ridisegna solo il pezzo che cambia,
   cosi' quello che stai scrivendo resta dov'e'. */
(() => {
  const FOTO = svg('<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.6"/><path d="M4 18l5.5-5 3.5 3 3-2.5L20 17"/>');
  const FOGLIO = svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/>');
  const AUDIO = svg('<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 10v4"/>');
  const CHIUDI = svg('<line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/>');
  const SPUNTA = svg('<polyline points="5 12.5 10 17.5 19 7"/>');
  const MOSTRATI = 3, FILE_MOSTRATI = 6;
  let aperta = null; // { p, d, radice, pezzi, su: file che si stanno caricando, perche: avvisi aperti, tutti, tuttiFile }
  const lette = new Map(); // l'ultima cosa saputa di ogni progetto: riaperto, si vede subito
  const SCRIVE = "scrive"; // sta correggendo una bozza: gli avvisi non si ridisegnano sotto le dita
  let timer = 0;

  const scritto = (tag, classe, testo) => { const e = elemento(tag, classe, testo); e.dataset.noTraduci = ""; return e; }; // parole sue o di Jack: gia' nella sua lingua
  function tasto(testo, azione, classe = "") {
    const b = elemento("button", "pj-tasto " + classe, testo);
    b.type = "button";
    b.addEventListener("click", azione);
    return b;
  }
  function icona(disegno, nome, azione, classe = "") {
    const b = elemento("button", "pj-icona " + classe);
    b.type = "button"; b.innerHTML = disegno; b.title = nome; b.setAttribute("aria-label", nome);
    b.addEventListener("click", azione);
    return b;
  }
  const parte = (nome, ...accanto) => {
    const s = elemento("section", "pj-parte"), t = elemento("div", "pj-testa");
    t.append(elemento("h2", "", nome), ...accanto);
    s.append(t);
    return s;
  };

  // ------------------------------------------------------------ parlare col server
  async function chiama(coda, opzioni) {
    const io = aperta;
    const r = await api(`/api/projects/${io.p.id}/${coda}`, opzioni);
    if (!r.ok) { avviso(await erroreDa(r)); return null; }
    const d = await r.json();
    if (io === aperta) mostra(d);
    return d;
  }
  async function aggiorna(guarda) {
    clearTimeout(timer);
    const io = aperta;
    if (!io) return;
    const r = await api(`/api/projects/${io.p.id}/vivo${guarda ? "?guarda=1" : ""}`);
    if (io !== aperta) return;
    if (r.ok) mostra(await r.json());
    else if (io.d?.al_lavoro) timer = setTimeout(() => { if (!paginaProgettiEl.hidden && io === aperta && io.radice.isConnected) aggiorna(false); }, 8000); // la rete e' caduta: si richiede, se no resta «sta controllando» per sempre
    else if (!io.d) { io.d = null; io.pezzi.scheda.replaceChildren(elemento("p", "pj-muto", await erroreDa(r)), tasto("Riprova", () => aggiorna(true))); }
  }
  function mostra(d) {
    const prima = aperta.d;
    aperta.d = d;
    lette.set(aperta.p.id, d);
    if (d.nome && d.nome !== aperta.p.name) { aperta.p.name = d.nome; aperta.titolo.textContent = d.nome; ricaricaElenco(); } // il nome l'ha scelto Jack
    disegna();
    clearTimeout(timer);
    if (d.al_lavoro) timer = setTimeout(() => { if (!paginaProgettiEl.hidden && aperta?.radice.isConnected) aggiorna(false); }, document.hidden ? 8000 : 2500);
    else if (prima?.al_lavoro && aperta.aMano) {
      aperta.aMano = false;
      const frase = { limite: "Per oggi ho controllato abbastanza: domani ricomincio.", poco: "C'è ancora poco da controllare: aggiungi un file o raccontami il progetto in una chat.", ai: "Adesso non riesco a controllare: riprova tra poco." }[d.esito];
      if (frase) avviso(frase, 4500, "jack");
    }
  }

  // ------------------------------------------------------------ chiedere a Jack, in una chat del progetto
  async function chiedi(testo) {
    const p = aperta.p;
    await nuovaConversazione(p.id);
    inputEl.value = testo;
    inputEl.dispatchEvent(new Event("input", { bubbles: true }));
    formEl.requestSubmit();
  }

  // ------------------------------------------------------------ i pezzi
  function scheda(box, { d }) {
    const s = d.scheda;
    if (!s?.cosa && !s?.prossimo) {
      box.append(elemento("p", "pj-cosa pj-muto", d.al_lavoro ? (d.file.length ? "Leggo tutto e ti dico a che punto sei." : "Preparo le tappe e il primo passo.") : "Aggiungi i file o racconta il progetto in una chat: Jack capisce di cosa si tratta, controlla che tutto torni e ti dice cosa manca."));
      return;
    }
    if (s.cosa) {
      const riga = elemento("div", "pj-cosa-riga");
      riga.append(scritto("p", "pj-cosa", s.cosa), icona(IC.matita, "Correggi", () => correggi(box, s)));
      box.append(riga);
    }
    if (s.tappe?.length) {
      const ora = s.tappe.findIndex((t) => !t.fatta);
      const l = elemento("ol", "pj-tappe");
      s.tappe.forEach((t, i) => {
        const v = scritto("li", t.fatta ? "fatta" : i === ora ? "ora" : "", t.nome);
        if (i === ora) v.setAttribute("aria-current", "step");
        l.append(v);
      });
      box.append(l);
    }
    if (s.prossimo) {
      const r = elemento("div", "pj-prossimo"), t = elemento("div");
      t.append(elemento("span", "pj-etichetta", "Prossimo passo"), scritto("p", "", s.prossimo));
      r.append(t, tasto("Fallo con Jack", () => chiedi(`${traduciFrase("Aiutami con il prossimo passo:")} ${s.prossimo}`), "pieno"));
      box.append(r);
    }
  }
  function correggi(box, s) {
    const f = elemento("form", "pj-correggi"), t = elemento("textarea");
    t.value = s.cosa; t.maxLength = 600; t.rows = 4; t.setAttribute("aria-label", "Di cosa si tratta");
    const salva = elemento("button", "pj-tasto pieno", "Salva"); salva.type = "submit";
    const righe = elemento("div", "pj-azioni");
    const chiudi = () => { delete box.dataset.scrivo; box.dataset.era = ""; disegna(); };
    righe.append(salva, tasto("Annulla", chiudi));
    if (s.tua) righe.append(tasto("Fallo scrivere a Jack", async () => { chiudi(); await chiama("vivo", { method: "PATCH", json: { cosa: "" } }); aggiorna(true); }));
    f.append(t, righe);
    f.addEventListener("submit", (e) => { e.preventDefault(); const cosa = t.value.trim(); if (salva.disabled) return; if (cosa === s.cosa) return chiudi(); salva.disabled = true; chiama("vivo", { method: "PATCH", json: { cosa } }).then((d) => { salva.disabled = false; if (d) chiudi(); }); }); // non salvato: quello che ha scritto resta li'
    t.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); chiudi(); } else if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } });
    box.dataset.scrivo = "1";
    box.replaceChildren(f);
    t.focus();
  }

  // Solo quello che e' cambiato mentre non c'era. Letto, si chiude.
  function rientro(box, { d }) {
    if (!d.rientro?.length) return;
    const s = elemento("section", "pj-ritorno"), t = elemento("div", "pj-ritorno-testa"), l = elemento("ul");
    t.append(elemento("h2", "", "Da quando manchi"), icona(CHIUDI, "Chiudi", async () => { s.classList.add("va"); if (!(await chiama("rientro", { method: "DELETE" }))) s.classList.remove("va"); }));
    const giorno = (x) => new Date(x + "T12:00:00").toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long" });
    for (const x of d.rientro) {
      const v = elemento("li");
      v.append(elemento("span", "pj-etichetta", x.che === "nuovo" ? "Ho trovato" : x.che === "via" ? "Non risulta più" : x.che === "scaduta" ? `Scaduta il ${giorno(x.data)}` : `Scade il ${giorno(x.data)}`), scritto("p", "", x.testo));
      l.append(v);
    }
    s.append(t, l);
    box.append(s);
  }

  const chiavi = (x) => aperta.perche.has(x.id);
  function avvisoDi(x) {
    const v = elemento("li", "pj-avviso" + (x.dubbio ? " dubbio" : ""));
    if (x.dubbio) v.append(elemento("span", "pj-etichetta", "Da verificare"));
    v.append(scritto("b", "", x.titolo));
    if (x.spiega) v.append(scritto("p", "", x.spiega));
    const azioni = elemento("div", "pj-azioni"), prova = elemento("div", "pj-prova");
    prova.hidden = !chiavi(x); prova.id = "pj-prova-" + x.id;
    if (x.conto) {
      const c = scritto("p", "pj-conto", x.conto.scritto);
      c.append(scritto("span", "", x.conto.piu ? "  >  " : "  <  "), document.createTextNode(x.conto.contro));
      prova.append(c);
    }
    for (const q of x.prove || []) {
      const r = elemento("p", "pj-fonte"), f = q.che === "file" && aperta.d.file.find((y) => y.nome === q.da);
      r.append(scritto("q", "", q.testo));
      const da = elemento(f ? "a" : "span", "pj-da");
      if (f) { da.href = f.url; da.target = "_blank"; da.rel = "noopener"; }
      da.append(scritto("span", "", q.che === "chat" || q.che === "file" ? q.da : traduciFrase(q.che === "memoria" ? "Cosa ricorda Jack qui" : q.che === "nascita" ? "Quello che hai raccontato" : "Istruzioni")));
      if (q.pagina) da.append(elemento("span", "", `pagina ${q.pagina}`));
      r.append(da);
      prova.append(r);
    }
    const perche = tasto("Perché?", () => {
      prova.hidden = !prova.hidden;
      perche.setAttribute("aria-expanded", String(!prova.hidden));
      aperta.perche[prova.hidden ? "delete" : "add"](x.id);
    });
    perche.setAttribute("aria-expanded", String(!prova.hidden)); perche.setAttribute("aria-controls", prova.id);
    azioni.append(tasto(x.tipo === "manca" ? "Pensiamoci insieme" : "Sistemiamolo", () => chiedi(`${traduciFrase(x.tipo === "manca" ? "Nel progetto manca questo, aiutami:" : "Nel progetto c'è questo da sistemare, aiutami:")} ${x.titolo}`), "forte"),
      perche, tasto("Va bene così", async () => {
        v.classList.add("va"); // sparisce subito; se il server non risponde torna
        if (!(await chiama(`trovati/${x.id}/va-bene`, { method: "POST" }))) v.classList.remove("va");
      }));
    if (x.pronto) v.append(pronto(x));
    v.append(azioni, prova);
    return v;
  }
  // Il messaggio o il documento che risolve: chiuso e' una riga, aperto si legge, si corregge e si copia. Mandarlo tocca a lei.
  function pronto(x) {
    const b = x.pronto, box = elemento("div", "pj-pronto"), testa = elemento("button", "pj-pronto-testa"), foglio = elemento("div", "pj-foglio");
    testa.type = "button";
    const segno = elemento("span", "pj-segno"); segno.innerHTML = FOGLIO;
    const detto = b.genere === "documento" ? "Ho già preparato il testo corretto" : b.a ? `Ho già scritto il messaggio per ${b.a}` : "Ho già scritto il messaggio";
    const apri = elemento("span", "pj-pronto-apri");
    testa.append(segno, elemento("span", "pj-pronto-detto", detto), apri);
    const t = elemento("textarea"); t.value = b.testo; t.dataset.noTraduci = ""; t.maxLength = 4000; t.setAttribute("aria-label", "Testo pronto");
    const alta = () => { t.style.height = "auto"; t.style.height = t.scrollHeight + 2 + "px"; };
    t.addEventListener("input", () => { b.testo = t.value; alta(); });
    t.addEventListener("change", () => { if (t.value.trim()) api(`/api/projects/${aperta.p.id}/trovati/${x.id}/pronto`, { method: "PATCH", json: { testo: t.value } }).catch(() => {}); });
    const azioni = elemento("div", "pj-azioni");
    const copia = tasto("Copia", async () => { await window.copiaNegliAppunti(t.value); copia.textContent = "Copiato"; setTimeout(() => { copia.textContent = "Copia"; }, 1600); }, "pieno");
    azioni.append(copia);
    if (b.genere === "messaggio") azioni.append(tasto("Apri nella posta", () => { location.href = `mailto:?subject=${encodeURIComponent(b.oggetto || "")}&body=${encodeURIComponent(t.value)}`; }, "forte"));
    azioni.append(tasto("Cambialo con Jack", () => chiedi(`${traduciFrase("Miglioriamo insieme questo testo:")}\n\n${t.value}`)));
    foglio.append(t, elemento("p", "pj-muto pj-piccolo", "Rileggilo prima di usarlo: Jack non manda niente da solo."), azioni);
    const metti = (si) => {
      foglio.hidden = !si; apri.textContent = si ? "Chiudi" : "Leggi"; testa.setAttribute("aria-expanded", String(si));
      aperta.pronti[si ? "add" : "delete"](x.id);
      if (si) requestAnimationFrame(alta);
    };
    testa.addEventListener("click", () => metti(foglio.hidden));
    metti(aperta.pronti.has(x.id));
    box.append(testa, foglio);
    return box;
  }
  // Appena nato: i documenti che aiuterebbero. Se ne vanno al primo controllo, che dice lui cosa manca.
  function servono(box, { d }) {
    if (!d.servono?.length) return;
    const s = parte("Per cominciare mi servono"), l = elemento("ul", "pj-servono");
    for (const t of d.servono) {
      const v = elemento("li");
      v.append(scritto("span", "", t), tasto("Aggiungi", () => aperta.pezzi.file.querySelector("input[type=file]")?.click(), "forte"));
      l.append(v);
    }
    s.append(l);
    box.append(s);
  }
  function trovati(box, { d }) {
    const errori = d.trovati.filter((x) => x.tipo !== "manca"), manca = d.trovati.filter((x) => x.tipo === "manca");
    if (errori.length) {
      const s = parte("Jack ha trovato"), l = elemento("ul", "pj-avvisi");
      l.append(...errori.slice(0, aperta.tutti ? undefined : MOSTRATI).map(avvisoDi));
      s.append(l);
      if (errori.length > MOSTRATI && !aperta.tutti) s.append(tasto(errori.length - MOSTRATI === 1 ? "Mostrane un altro" : `Mostrane altri ${errori.length - MOSTRATI}`, () => { aperta.tutti = true; box.dataset.era = ""; disegna(); }));
      box.append(s);
    }
    if (manca.length) {
      const s = parte("Manca ancora"), l = elemento("ul", "pj-avvisi");
      l.append(...manca.map(avvisoDi));
      s.append(l);
      box.append(s);
    }
  }
  function stato(box, { d }) {
    if (d.al_lavoro) {
      const r = elemento("p", "pj-stato lavora");
      r.setAttribute("role", "status");
      r.append(elemento("i"), elemento("span", "", d.file.length || d.controllato ? "Jack sta controllando il progetto" : "Jack sta preparando il progetto"));
      box.append(r);
    } else if (d.controllato) {
      const r = elemento("p", "pj-stato"), quando = new Date(d.controllato * 1000);
      const ora = quando.toLocaleTimeString(window.LOCALE_APP || "it-IT", { hour: "2-digit", minute: "2-digit" });
      if (!d.trovati.length) r.append(elemento("span", "", "Non ho trovato problemi"));
      r.append(elemento("span", "", `Controllato ${gruppoData(quando.toISOString()) === "Oggi" ? traduciFrase("oggi") : quandoAggiornato(quando.toISOString())}, ${ora}`),
        tasto("Ricontrolla", () => { aperta.aMano = true; chiama("controlla", { method: "POST" }); }));
      box.append(r);
      if (d.in_parte.length) box.append(elemento("p", "pj-muto pj-piccolo", d.in_parte.length === 1 ? "Un file molto lungo l'ho guardato solo in parte: finisco al prossimo controllo." : `${d.in_parte.length} file molto lunghi li ho guardati solo in parte: finisco al prossimo controllo.`));
    }
  }

  function file(box, { d, su }) {
    const sceglie = elemento("input");
    sceglie.type = "file"; sceglie.multiple = true; sceglie.hidden = true;
    sceglie.accept = (document.getElementById("input-file")?.accept || "").replace("video/*,", "");
    sceglie.addEventListener("change", () => carica([...sceglie.files]));
    const s = parte("File", icona(IC.piu, "Aggiungi file", () => sceglie.click()));
    s.append(sceglie);
    const l = elemento("ul", "pj-file");
    for (const f of su) {
      const v = elemento("li", "arriva");
      v.append(elemento("i", "pj-gira"), scritto("span", "pj-nome", f.name));
      l.append(v);
    }
    const quanti = aperta.tuttiFile ? undefined : FILE_MOSTRATI;
    for (const f of d.file.slice(0, quanti)) {
      const v = elemento("li"), a = elemento("a", "pj-apri"), disegno = elemento("span", "pj-segno");
      a.href = f.url; a.target = "_blank"; a.rel = "noopener";
      disegno.innerHTML = f.tipo === "foto" ? FOTO : f.tipo === "audio" ? AUDIO : FOGLIO;
      const nome = elemento("span", "pj-nome"); nome.append(scritto("span", "", f.nome));
      if (!f.letto) nome.append(elemento("small", "", "Non riesco a leggerlo"));
      a.append(disegno, nome);
      v.append(a, icona(CHIUDI, "Togli dal progetto", async () => {
        if (await confermaDecidi("Il file si cancella e Jack non lo legge più in questo progetto.", { titolo: "Togliere il file?", testoOk: "Togli" })) { v.classList.add("va"); if (!(await chiama(`file/${f.id}`, { method: "DELETE" }))) v.classList.remove("va"); }
      }, "pj-togli"));
      l.append(v);
    }
    if (l.children.length) s.append(l);
    else {
      const b = elemento("button", "pj-vuoto", "Preventivi, appunti, contratti, foto: Jack li legge in tutte le chat del progetto.");
      b.type = "button"; b.addEventListener("click", () => sceglie.click());
      s.append(b);
    }
    if (quanti && d.file.length > quanti) s.append(tasto(`Mostra tutti (${d.file.length})`, () => { aperta.tuttiFile = true; box.dataset.era = ""; disegna(); }));
    box.append(s);
  }
  async function carica(scelti) {
    if (!scelti.length) return;
    const io = aperta;
    io.su.push(...scelti);
    disegna();
    let arrivati = 0;
    const archivio = !!(await caricaLimitiAllegati())?.archivio;
    const uno = async (f) => {
      try {
        const corpo = new FormData();
        if (archivio) corpo.append("allegati", JSON.stringify(await caricaNellArchivio([f], null)));
        else corpo.append("file", f);
        const r = await api(`/api/projects/${io.p.id}/file`, { method: "POST", body: corpo });
        if (!r.ok) throw new Error(await erroreDa(r));
        const d = await r.json();
        arrivati++;
        if (!io.d || d.file.length >= io.d.file.length) io.d = d;
      } catch (e) { avviso(e.message || "Non è andata: riprova.", true); }
      io.su.splice(io.su.indexOf(f), 1);
      if (io === aperta) disegna();
    };
    const fila = [...scelti];
    await Promise.all([0, 1].map(async () => { while (fila.length) await uno(fila.shift()); })); // due alla volta
    if (arrivati && io === aperta) aggiorna(true);
  }

  function scadenze(box, { d, p }) {
    if (!d.scadenze?.length) return;
    const s = parte("Scadenze"), l = elemento("ul", "pj-scadenze");
    for (const x of d.scadenze) {
      const v = elemento("li"), t = elemento("div"), quando = new Date(x.data + "T12:00:00");
      t.append(scritto("b", "", quando.toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long", ...(quando.getFullYear() !== new Date().getFullYear() ? { year: "numeric" } : {}) })), scritto("span", "", x.testo));
      v.append(t, icona(SPUNTA, "Fatta: non avvisarmi", async () => { v.classList.add("va"); if (!(await chiama(`scadenze/${x.id}/fatta`, { method: "POST" }))) v.classList.remove("va"); }));
      l.append(v);
    }
    s.append(l);
    if (!p.locked) s.append(elemento("p", "pj-muto pj-piccolo", "Con le notifiche accese ti avviso tre giorni prima e il giorno prima."));
    box.append(s);
  }
  function memoria(box, { d }) {
    const s = parte("Cosa ricorda Jack qui");
    if (d.memoria.length) {
      const l = elemento("ul", "pj-ricordi");
      for (const m of d.memoria) {
        const v = elemento("li");
        v.append(scritto("span", "", m.testo), icona(CHIUDI, "Dimentica", async () => { v.classList.add("va"); if (!(await chiama(`memoria/${m.id}`, { method: "DELETE" }))) v.classList.remove("va"); }, "pj-togli"));
        l.append(v);
      }
      s.append(l);
    }
    const f = elemento("form", "pj-scrivi"), t = elemento("input");
    t.type = "text"; t.maxLength = 240; t.placeholder = "Aggiungi una cosa da ricordare"; t.setAttribute("aria-label", t.placeholder); t.enterKeyHint = "done";
    f.append(t);
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const testo = t.value.trim();
      if (!testo) return;
      t.value = "";
      if (!(await chiama("memoria", { json: { testo } }))) t.value = testo;
      else box.querySelector(".pj-scrivi input")?.focus({ preventScroll: true });
    });
    const sep = elemento("label", "pj-separato"), detto = elemento("span"), i = elemento("input", "interruttore-base");
    i.type = "checkbox"; i.checked = d.separato; i.setAttribute("role", "switch");
    i.addEventListener("change", async () => { if (!(await chiama("vivo", { method: "PATCH", json: { separato: i.checked } }))) i.checked = !i.checked; });
    detto.append(elemento("b", "", "Tieni separato dal resto"), elemento("small", "", "Qui Jack non usa le altre chat e la memoria generale, e fuori non parla di questo progetto."));
    sep.append(detto, i);
    s.append(f, sep);
    box.append(s);
  }

  function istruzioni(box, { p }) {
    const istr = (p.instructions || "").trim();
    const s = parte("Istruzioni", icona(istr ? IC.matita : IC.piu, istr ? "Modifica le istruzioni" : "Aggiungi istruzioni", () => modificaProgetto(p)));
    s.append(istr ? scritto("p", "pj-istruzioni", istr) : elemento("p", "pj-muto pj-piccolo", "Come vuoi che Jack lavori in questo progetto."));
    box.append(s);
  }

  function chat(box, { p }) {
    const s = parte("Chat"), elenco = elemento("div", "pp-chat"), tutte = chatDelProgetto(p.id);
    if (!tutte.length) elenco.append(elemento("p", "pp-nessuno", "Ancora nessuna chat in questo progetto."));
    for (const c of tutte) {
      const voce = nodoConv(c);
      voce.insertBefore(elemento("span", "pp-chat-quando", quandoAggiornato(c.updated_at)), voce.lastElementChild);
      elenco.append(voce);
    }
    s.append(elenco);
    box.append(s);
  }

  // Cosa guarda ogni pezzo: se non e' cambiato non si ridisegna.
  const PEZZI = {
    rientro: [rientro, (a) => [a.d.rientro]],
    scheda: [scheda, (a) => [a.d.scheda, a.d.scheda ? 0 : a.d.al_lavoro]],
    trovati: [trovati, (a) => a.radice.contains(document.activeElement) && document.activeElement.closest(".pj-foglio") ? SCRIVE : [a.d.trovati, a.d.file.map((f) => f.url)]],
    servono: [servono, (a) => [a.d.servono]],
    stato: [stato, (a) => [a.d.al_lavoro, a.d.controllato, a.d.in_parte, a.d.trovati.length]],
    chat: [chat, null],
    file: [file, (a) => [a.d.file, a.su.map((f) => f.name + f.size)]],
    scadenze: [scadenze, (a) => [a.d.scadenze]],
    memoria: [memoria, (a) => [a.d.memoria, a.d.separato]],
    istruzioni: [istruzioni, (a) => [a.p.instructions, a.p.name]],
  };
  function disegna() {
    for (const [nome, [fai, guarda]] of Object.entries(PEZZI)) {
      const box = aperta.pezzi[nome];
      if ((!aperta.d && nome !== "chat" && nome !== "istruzioni") || box.dataset.scrivo) continue;
      const ora = guarda ? JSON.stringify(guarda(aperta)) : null;
      if (ora !== null && (box.dataset.era === ora || ora === JSON.stringify(SCRIVE))) continue;
      box.dataset.era = ora ?? "";
      box.replaceChildren();
      fai(box, aperta);
    }
  }

  function crea(p) {
    const radice = elemento("div", "pj"), pezzi = {};
    const indietro = elemento("button", "pp-indietro");
    indietro.type = "button";
    indietro.innerHTML = svg('<polyline points="15 18 9 12 15 6"/>') + "<span>Tutti i progetti</span>";
    indietro.addEventListener("click", indietroProgetti);
    const testa = elemento("div", "pp-testa"), titolo = scritto("h1", "pp-titolo", p.name);
    const azioni = elemento("div", "pj-su");
    const nuova = tasto("Nuova chat", () => nuovaConversazione(aperta.p.id), "pieno");
    nuova.insertAdjacentHTML("afterbegin", IC.piu);
    azioni.append(nuova, bottoneVoce(IC.altro, "Altro", (e) => { const r = e.currentTarget.getBoundingClientRect(); menuProgetto(aperta.p, r.left, r.bottom + 4); }, "btn-altro pp-altro"));
    testa.append(titolo, azioni);
    const corpo = elemento("div", "pj-corpo"), centro = elemento("div", "pj-centro"), lato = elemento("aside", "pj-lato");
    for (const nome of Object.keys(PEZZI)) {
      pezzi[nome] = elemento("div", "pj-pezzo pj-" + nome);
      (["file", "scadenze", "memoria", "istruzioni"].includes(nome) ? lato : centro).append(pezzi[nome]);
    }
    corpo.append(centro, lato);
    radice.append(indietro, testa, corpo);
    // I file si possono anche trascinare sulla pagina.
    let dentro = 0;
    const coiFile = (e) => [...(e.dataTransfer?.types || [])].includes("Files");
    radice.addEventListener("dragenter", (e) => { if (coiFile(e)) { e.preventDefault(); e.stopPropagation(); dentro++; radice.classList.add("arrivano"); } });
    radice.addEventListener("dragover", (e) => { if (coiFile(e)) { e.preventDefault(); e.stopPropagation(); } });
    radice.addEventListener("dragleave", (e) => { if (coiFile(e)) { e.stopPropagation(); if (--dentro <= 0) { dentro = 0; radice.classList.remove("arrivano"); } } });
    radice.addEventListener("drop", (e) => { if (coiFile(e)) { e.preventDefault(); e.stopPropagation(); dentro = 0; radice.classList.remove("arrivano"); carica([...e.dataTransfer.files]); } });
    return { p, d: lette.get(p.id) || null, radice, pezzi, titolo, su: [], perche: new Set(), pronti: new Set(), tutti: false, tuttiFile: false, aMano: false };
  }

  window.JackProgetti = {
    // La pagina del progetto p dentro box. La stessa di prima se e' gia' aperta.
    mostra(p, box) {
      if (aperta?.p.id !== p.id || !aperta.radice.isConnected) {
        aperta = crea(p);
        box.replaceChildren(aperta.radice);
        disegna();
        aggiorna(true);
        return;
      }
      aperta.p = p;
      if (aperta.uscita) { aperta.uscita = false; aggiorna(true); } // si torna da una chat: magari si e' detto qualcosa di nuovo
      if (aperta.titolo.textContent !== p.name) aperta.titolo.textContent = p.name;
      disegna();
    },
    esce() { if (aperta) aperta.uscita = true; clearTimeout(timer); },
  };
  document.addEventListener("visibilitychange", () => { if (!document.hidden && aperta?.d?.al_lavoro && !paginaProgettiEl.hidden && aperta.radice.isConnected) aggiorna(false); });
})();
