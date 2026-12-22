// I quiz di Jack (22/12/2026, Lorenzo: «voglio migliorare la parte dei quiz ma di tanto»).
// Nella chat c'e' una scheda (argomento, a che punto sei, «Inizia»); toccandola il quiz si apre a schermo pieno sul
// telefono e al centro sul computer: una domanda grande per volta, l'esito che sale dal basso con la spiegazione, il
// punteggio alla fine con gli errori da ripassare.
// Quattro tipi di domanda, scritti dal modello nel blocco ```quiz (regole in app/formato.py, INTERATTIVI):
//   scelta   opzioni con «- », «*» dopo quella giusta;       piu      lo stesso, con piu' di un «*»;
//   ordina   voci «1. » «2. »… gia' nell'ordine giusto;      abbina   righe «- termine = significato».
// A che punto sei resta su questo dispositivo. Solo elementi DOM con textContent. Si carica dopo interattivi.js, da cui
// prende i pezzi in comune (window.JackPezzi); serve anche nella pagina delle chat condivise.
(() => {
  const { el, inLinea, piano, senzaGrassetto, conSegno, fermo, nelleChat, tr, RE_OPZIONE } = window.JackPezzi;
  const CURVA = "cubic-bezier(0.2, 0.9, 0.25, 1)";
  const ELASTICA = "cubic-bezier(0.3, 1.45, 0.5, 1)";
  const anima = (x, passi, opzioni) => (!fermo() && x?.animate ? x.animate(passi, { easing: CURVA, ...opzioni }) : null);
  const vibra = (come) => { if (!fermo()) try { navigator.vibrate?.(come); } catch { /* non c'e' */ } };
  const scritta = (tag, classe, testo) => { const e = el(tag, classe); e.textContent = testo; return e; };
  const formattata = (tag, classe, testo) => { const e = el(tag, classe); inLinea(testo, e); return e; };

  // ---------------------------------------------------------------- leggere il blocco
  const RE_SPIEGA = /^\s*(?:>\s?|(?:spiegazione|perch[eé']+|explanation|why)\s*:\s*)(.*)$/i;
  const RE_RISPOSTA = /^\s*(?:risposta(?:\s+(?:giusta|corretta|esatta))?|soluzione|answer)\s*:\s*(.+)$/i;
  const RE_DOMANDA = /^\s*(?:\?\s*|(?:\*\*)?(?:domanda|question|q)\s*\d*\s*[:.)]\s*(?:\*\*)?\s*)(.+)$/i;
  const RE_COPPIA = /^(.+?)\s*(?:=|→|⇒|↔|->|=>)\s*(.+)$/;

  // «B», «Canberra», «A e C», 1, [0, 2]: gli indici delle opzioni giuste.
  function indiciGiusti(risposta, opzioni) {
    if (Array.isArray(risposta)) return risposta.flatMap((r) => indiciGiusti(r, opzioni));
    if (Number.isInteger(risposta)) return [risposta];
    const r = String(risposta ?? "").replace(/[*_`]/g, "").replace(/\.$/, "").trim();
    if (!r) return [];
    const i = opzioni.findIndex((o) => piano(o).toLowerCase() === r.toLowerCase());
    if (i >= 0) return [i];
    if (/^\d$/.test(r)) return [Number(r) - 1];
    if (/^[A-H](?:\s*(?:,|e|ed|and|\+)\s*[A-H])+$/.test(r)) return r.match(/[A-H]/g).map((l) => l.charCodeAt(0) - 65);
    const lettera = /^([A-Ha-h])(?:[).:]|\s|$)/.exec(r);
    return lettera ? [lettera[1].toLowerCase().charCodeAt(0) - 97] : [];
  }

  function daJson(dati) {
    const elenco = Array.isArray(dati) ? dati : dati?.domande || dati?.questions || [];
    return elenco.map((d) => {
      const opzioni = (d.opzioni || d.options || d.risposte || d.choices || []).map(String);
      return { domanda: String(d.domanda || d.question || d.q || d.testo || ""), opzioni,
        giuste: indiciGiusti(d.giuste ?? d.giusta ?? d.corretta ?? d.risposta ?? d.answer ?? d.correct, opzioni),
        spiegazione: String(d.spiegazione || d.explanation || d.perche || "") };
    });
  }

  // {titolo, domande: [{tipo, domanda, opzioni, giuste, spiegazione, destra?}]}: solo le domande complete.
  function leggi(testo) {
    const t = String(testo).trim();
    let domande = [];
    let titolo = "";
    if (/^[[{]/.test(t)) {
      try { domande = daJson(JSON.parse(t)); } catch { domande = []; }
    }
    if (!domande.length) {
      let d = null;
      const nuova = (q) => { d = { domanda: senzaGrassetto(q), opzioni: [], grassetti: [], numerate: 0, giuste: [], spiegazione: "", risposta: "" }; domande.push(d); };
      for (const grezza of t.split("\n")) {
        const r = grezza.trim();
        if (!r) continue;
        let m;
        if (!d && (m = /^(?:#{1,4}\s+|(?:titolo|argomento|title)\s*:\s*)(.+)$/i.exec(r)) && !/\?\s*$/.test(r)) { titolo = senzaGrassetto(m[1]); continue; }
        if ((m = RE_SPIEGA.exec(r)) && d) { d.spiegazione = d.spiegazione ? `${d.spiegazione} ${m[1]}` : m[1]; continue; }
        if ((m = RE_RISPOSTA.exec(r)) && d) { d.risposta = m[1].trim(); continue; }
        if ((m = RE_DOMANDA.exec(r))) { nuova(m[1]); continue; }
        const numerata = /^\d{1,2}[.)]\s+.+\?\s*(\*\*)?$/.test(r);
        if ((m = RE_OPZIONE.exec(r)) && d && !(numerata && d.opzioni.length) && !d.spiegazione) {
          let [o, giusta] = conSegno(m[1]);
          if (/^\[[xX]\]\s*/.test(o)) { giusta = true; o = o.replace(/^\[[xX]\]\s*/, ""); }
          o = o.replace(/^\[\s?\]\s*/, "");
          const grassetto = /^\*\*[^*]+\*\*$/.test(o);
          if (giusta) d.giuste.push(d.opzioni.length);
          if (/^\d/.test(r)) d.numerate++;
          d.grassetti.push(grassetto);
          d.opzioni.push(grassetto ? o.slice(2, -2) : o);
          continue;
        }
        if (!d || d.opzioni.length || d.spiegazione) nuova(numerata ? r.replace(/^\d{1,2}[.)]\s+/, "") : r);
        else d.domanda += ` ${r}`;
      }
      for (const x of domande) {
        // «Risposta: B» o «Risposta: Canberra»; oppure l'unica opzione in grassetto.
        if (!x.giuste.length && x.risposta) x.giuste = indiciGiusti(x.risposta, x.opzioni);
        if (!x.giuste.length && x.grassetti.filter(Boolean).length === 1) x.giuste = [x.grassetti.indexOf(true)];
      }
    }
    const buone = [];
    for (const d of domande) {
      const opzioni = d.opzioni.slice(0, 6).map((o) => String(o).slice(0, 200));
      const base = { domanda: String(d.domanda).slice(0, 400), spiegazione: String(d.spiegazione || "").slice(0, 600) };
      if (!base.domanda) continue;
      const giuste = [...new Set(d.giuste)].filter((k) => k >= 0 && k < opzioni.length).sort();
      const coppie = opzioni.map((o) => RE_COPPIA.exec(o));
      if (giuste.length && opzioni.length >= 2) buone.push({ ...base, tipo: giuste.length > 1 ? "piu" : "scelta", opzioni, giuste });
      else if (!d.giuste.length && opzioni.length >= 3 && coppie.every(Boolean)) {
        buone.push({ ...base, tipo: "abbina", opzioni: coppie.map((c) => c[1].trim()), destra: coppie.map((c) => c[2].trim()), giuste: opzioni.map((_, k) => k) });
      } else if (!d.giuste.length && opzioni.length >= 3 && d.numerate === d.opzioni.length) {
        buone.push({ ...base, tipo: "ordina", opzioni, giuste: opzioni.map((_, k) => k) });
      }
      if (buone.length === 20) break;
    }
    return { titolo: titolo.slice(0, 80), domande: buone };
  }

  // La risposta giusta, a parole.
  function giustaAParole(d) {
    if (d.tipo === "abbina") return d.opzioni.map((o, k) => `${o} = ${d.destra[k]}`).join(", ");
    if (d.tipo === "ordina") return d.opzioni.join(" → ");
    return d.giuste.map((k) => d.opzioni[k]).join(", ");
  }

  // Quello che hai risposto tu, a parole: senza, «Spiegameli» faceva tirare a indovinare Jack («se hai scritto Zeus…»).
  function tuaAParole(d, r) {
    if (d.tipo === "abbina") return d.opzioni.map((o, k) => (r[k] === k ? "" : `${o} = ${d.destra[r[k]]}`)).filter(Boolean).join(", ");
    if (d.tipo === "ordina") return r.map((k) => d.opzioni[k]).join(" → ");
    return r.map((k) => d.opzioni[k]).join(", ");
  }

  // Il quiz da copiare o scaricare (con le soluzioni) o da leggere ad alta voce (solo che c'e').
  function comeTesto(contenuto, aVoce) {
    const { titolo, domande } = leggi(contenuto);
    if (!domande.length) return "";
    if (aVoce) return `(quiz di ${domande.length} ${domande.length === 1 ? "domanda" : "domande"})`;
    return (titolo ? `**${titolo}**\n\n` : "") + domande.map((d, i) => {
      const voci = d.tipo === "abbina" ? d.opzioni.map((o, k) => `   ${o} = ${d.destra[k]}`)
        : d.tipo === "ordina" ? d.opzioni.map((o, k) => `   ${k + 1}) ${o}`)
          : d.opzioni.map((o, k) => `   ${String.fromCharCode(65 + k)}) ${o}${d.giuste.includes(k) ? " ✓" : ""}`);
      return [`${i + 1}. ${d.domanda}`, ...voci, ...(d.spiegazione ? [`   ${d.spiegazione}`] : [])].join("\n");
    }).join("\n\n");
  }

  // ---------------------------------------------------------------- a che punto sei
  // Si salvano solo i numeri delle risposte sotto un'impronta del quiz, mai il testo. Gli ultimi 40.
  const CHIAVE = "jack-quiz";
  function impronta(s) {
    let h = 5381;
    for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
    return h.toString(36) + s.length.toString(36);
  }
  const tutti = () => { try { return JSON.parse(localStorage.getItem(CHIAVE) || "{}") || {}; } catch { return {}; } };
  function salva(q) {
    try {
      const m = tutti();
      delete m[q.id]; // torna in fondo: i primi sono i piu' vecchi
      m[q.id] = { giro: q.giro, date: q.date, volta: q.volta, tempo: q.tempo };
      for (const vecchio of Object.keys(m).slice(0, -40)) delete m[vecchio];
      localStorage.setItem(CHIAVE, JSON.stringify(m));
    } catch { /* memoria piena o spenta: il quiz funziona lo stesso */ }
  }

  function prepara(contenuto) {
    const { titolo, domande } = leggi(contenuto);
    if (!domande.length) return null;
    const q = { titolo, domande, id: impronta(JSON.stringify(domande)), giro: domande.map((_, k) => k), date: {}, volta: 0, tempo: 0 };
    const p = tutti()[q.id];
    if (Array.isArray(p?.giro) && p.giro.length && p.giro.every((k) => domande[k]) && p.date) {
      Object.assign(q, { giro: p.giro, date: p.date, volta: p.volta || 0, tempo: p.tempo || 0 });
    }
    return q;
  }
  const fatta = (q, i) => Array.isArray(q.date[i]);
  function indovinata(q, i) {
    const d = q.domande[i], r = q.date[i];
    if (!Array.isArray(r) || r.length !== d.giuste.length) return false;
    // In ordine e abbinate contano una per una; nelle altre basta che siano le stesse.
    return d.tipo === "ordina" || d.tipo === "abbina" ? r.every((x, k) => x === k) : r.every((x) => d.giuste.includes(x));
  }
  const punti = (q) => q.giro.filter((i) => indovinata(q, i)).length;
  const finito = (q) => q.giro.every((i) => fatta(q, i));

  // Le voci in un ordine diverso da quello del modello, che mette spesso la giusta nello stesso posto; sempre lo stesso
  // per lo stesso giro. Non quando l'ordine conta: vero/falso, «tutte le precedenti», spiegazioni con le lettere.
  const RE_ORDINE_CONTA = /precedent|qui sopra|\btutt[ei]\b|\bnessun|entramb|\ball of|\bnone of|\bboth\b|^(?:vero|falso|s[iì]|no|true|false|yes)\W*$/i;
  function mischiate(quante, seme, mai) {
    const ordine = Array.from({ length: quante }, (_, k) => k);
    if (mai) return ordine;
    let s = parseInt(impronta(seme), 36) >>> 0;
    for (let k = quante - 1; k > 0; k--) {
      s = (Math.imul(s ^ (s >>> 15), 2246822519) + 3266489917) >>> 0;
      const a = s % (k + 1);
      [ordine[k], ordine[a]] = [ordine[a], ordine[k]];
    }
    // «Metti in ordine» non deve mai arrivare gia' in ordine.
    if (quante > 1 && ordine.every((x, k) => x === k)) ordine.push(ordine.shift());
    return ordine;
  }

  function pezzetti(barra, q, ora) {
    barra.replaceChildren(...q.giro.map((i) => el("i", indovinata(q, i) ? "giusta" : fatta(q, i) ? "sbagliata" : i === ora ? "ora" : "")));
  }
  function tasto(testo, classe, fai) {
    const b = scritta("button", `qz-tasto ${classe || ""}`.trim(), tr(testo));
    b.addEventListener("click", () => fai(b));
    return b;
  }
  function anello(q, grande) {
    const p = punti(q), tot = q.giro.length;
    const a = el("div", `qz-anello${p / tot >= 0.7 ? " bene" : ""}${grande ? " grande" : ""}`);
    a.setAttribute("role", "img");
    a.setAttribute("aria-label", `${p}/${tot}`);
    a.style.setProperty("--p", p / tot);
    const n = el("span");
    const forte = scritta("strong", "", String(p));
    n.append(forte, `/${tot}`);
    a.append(n);
    a._numero = forte;
    return a;
  }

  // ---------------------------------------------------------------- la scheda nella chat
  function crea(contenuto) {
    const q = prepara(contenuto);
    if (!q) return null;
    const carta = el("div", "qz-carta");
    const disegna = () => {
      const fatte = q.giro.filter((i) => fatta(q, i)).length, tot = q.giro.length;
      const alto = el("div", "qz-carta-alto");
      const testi = el("div", "qz-carta-testi");
      testi.append(scritta("div", "qz-carta-tipo", "Quiz"), scritta("div", "qz-carta-titolo", q.titolo || `${tot} ${tr(tot === 1 ? "domanda" : "domande")}`));
      const sotto = finito(q) ? tr(giudizio(punti(q) / tot)) : fatte ? `${tr("Sei alla domanda")} ${fatte + 1}/${tot}` : q.titolo ? `${tot} ${tr(tot === 1 ? "domanda" : "domande")}` : "";
      if (sotto) testi.append(scritta("div", "qz-carta-sotto", sotto));
      alto.append(testi);
      if (finito(q)) alto.append(anello(q));
      const barra = el("div", "qz-pezzetti");
      barra.setAttribute("aria-hidden", "true");
      pezzetti(barra, q);
      const tasti = el("div", "qz-tasti");
      const errori = q.giro.filter((i) => !indovinata(q, i));
      if (!finito(q)) tasti.append(tasto(fatte ? "Continua" : "Inizia", "principale", () => apri(q, carta, disegna)));
      else {
        if (errori.length) tasti.append(tasto("Ripassa gli errori", "principale", () => { ricomincia(q, errori); apri(q, carta, disegna); }));
        tasti.append(tasto("Rivedi", errori.length ? "" : "principale", () => apri(q, carta, disegna)));
      }
      carta.replaceChildren(alto, barra, tasti);
    };
    disegna();
    return carta;
  }

  function ricomincia(q, quali) {
    q.giro = quali;
    q.date = {};
    q.volta++;
    q.tempo = 0;
    salva(q);
  }
  function giudizio(p) {
    if (p >= 1) return "Perfetto!";
    if (p >= 0.7) return "Molto bene!";
    if (p >= 0.4) return "Ci sei quasi.";
    return "Da ripassare.";
  }
  const durata = (ms) => { const s = Math.max(1, Math.round(ms / 1000)); return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ""}`; };

  // ---------------------------------------------------------------- il quiz aperto
  function apri(q, carta, aggiornaCarta) {
    const COL_MOUSE = !window.matchMedia?.("(pointer: coarse)").matches;
    const foglio = window.matchMedia?.("(max-width: 640px)").matches;
    const dlg = el("dialog", "qz");
    dlg.setAttribute("aria-label", q.titolo || "Quiz");
    const testa = el("div", "qz-testa");
    const x = el("button", "qz-x");
    x.insertAdjacentHTML("beforeend", CROCE);
    x.setAttribute("aria-label", tr("Chiudi"));
    const barra = el("div", "qz-pezzetti");
    const serieEl = el("span", "qz-serie");
    testa.append(x, barra, serieEl);
    const scena = el("div", "qz-scena");
    const piede = el("div", "qz-piede");
    dlg.append(testa, scena, piede);
    document.body.append(dlg);

    let dal = Date.now(); // da quando ci sta lavorando
    let serie = 0;
    let chiuso = false;
    let suTasto = null; // la tastiera della domanda di adesso
    const segnaTempo = () => { if (!finito(q)) q.tempo += Math.min(Date.now() - dal, 120000); dal = Date.now(); };

    function chiudi(poi) {
      if (chiuso) return;
      chiuso = true;
      segnaTempo();
      salva(q);
      aggiornaCarta();
      const via = () => { dlg.close(); dlg.remove(); if (typeof poi === "function") poi(); };
      dlg.classList.add("esce");
      const a = anima(dlg, [{ transform: "none", opacity: 1 }, { transform: foglio ? "translateY(100%)" : "scale(0.95)", opacity: foglio ? 1 : 0 }], { duration: 200, easing: "ease-in", fill: "forwards" });
      if (a) a.finished.then(via, via); else via();
    }
    dlg.chiudi = chiudi; // tasto Indietro (chat-avvio.js)
    x.addEventListener("click", () => chiudi());
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); chiudi(); });
    dlg.addEventListener("pointerdown", (e) => { if (e.target === dlg && !foglio) { const r = dlg.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) chiudi(); } });
    dlg.addEventListener("keydown", (e) => { if (!e.ctrlKey && !e.metaKey && !e.altKey && suTasto?.(e)) { e.preventDefault(); e.stopPropagation(); } });

    // La pagina nuova entra da destra, quella vecchia esce a sinistra.
    function cambia(pagina, coda) {
      const vecchia = scena.firstElementChild;
      piede.replaceChildren(...coda);
      piede.className = "qz-piede";
      if (vecchia && !fermo()) {
        const copia = vecchia.cloneNode(true);
        copia.classList.add("qz-via");
        copia.style.top = `${vecchia.offsetTop - scena.scrollTop}px`;
        scena.replaceChildren(pagina, copia);
        const via = () => copia.remove();
        copia.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateX(-60px)" }], { duration: 190, easing: "ease-in", fill: "forwards" }).finished.then(via, via);
      } else scena.replaceChildren(pagina);
      scena.scrollTop = 0;
      [...pagina.children].flatMap((c) => (c.dataset.scala ? [...c.children] : [c])).forEach((c, i) => {
        anima(c, [{ opacity: 0, transform: `translateX(${vecchia ? 44 : 0}px) translateY(${vecchia ? 0 : 16}px)` }, { opacity: 1, transform: "none" }],
          { duration: 420, delay: (vecchia ? 90 : 160) + 45 * i, fill: "backwards" });
      });
      if (COL_MOUSE) dlg.focus({ preventScroll: true });
    }

    const prosegui = () => {
      const i = q.giro.find((k) => !fatta(q, k));
      if (i === undefined) fine(); else domanda(i);
    };

    const CONSEGNA = { piu: "Più risposte giuste: sceglile tutte", ordina: "Tocca le voci nell'ordine giusto", abbina: "Abbina ogni voce alla sua" };
    function domanda(i) {
      const d = q.domande[i];
      dal = Date.now();
      pezzetti(barra, q, i);
      const pagina = el("div", "qz-pagina");
      pagina.append(scritta("div", "qz-consegna", CONSEGNA[d.tipo] ? tr(CONSEGNA[d.tipo]) : `${tr("Domanda")} ${q.giro.indexOf(i) + 1}/${q.giro.length}`));
      pagina.append(formattata("div", "qz-domanda", d.domanda));
      const seme = `${q.id}/${q.volta}/${i}`;
      const controlla = tasto("Controlla", "principale largo", () => consegna());
      controlla.disabled = true;
      let risposto = false;
      const campo = CAMPI[d.tipo](d, seme, {
        pronto: (si) => { controlla.disabled = !si; },
        subito: () => consegna(),
      });
      campo.nodo.dataset.scala = "1";
      pagina.append(campo.nodo);

      function consegna() {
        if (risposto) return;
        const r = campo.risposta();
        if (!r) return;
        risposto = true;
        q.date[i] = r;
        const bene = indovinata(q, i);
        q.tempo += Math.min(Date.now() - dal, 120000);
        dal = Date.now();
        salva(q);
        pezzetti(barra, q, i);
        const fatto = barra.children[q.giro.indexOf(i)];
        anima(fatto, [{ transform: "scaleX(0)" }, { transform: "none" }], { duration: 420 });
        serie = bene ? serie + 1 : 0;
        serieEl.textContent = serie >= 2 ? `${serie} ${tr("di fila")}` : "";
        if (serie >= 2) anima(serieEl, [{ transform: "scale(0.6)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 380, easing: ELASTICA });
        vibra(bene ? 14 : [28, 50, 28]);
        campo.correggi(bene);
        // L'esito sale dal basso col suo colore; il tasto grande porta avanti.
        const ultima = q.giro.every((k) => fatta(q, k));
        const esito = el("div", "qz-esito");
        esito.setAttribute("role", "status");
        const riga = el("div", "qz-esito-titolo");
        riga.insertAdjacentHTML("beforeend", bene ? SPUNTA : CROCE);
        const NO = { scelta: "Non è questa", piu: "Non proprio", ordina: "Ecco l'ordine giusto", abbina: "Ecco le coppie giuste" };
        riga.append(tr(bene ? ["Giusto!", "Esatto!", "Proprio così!", "Ottimo!"][(i + serie) % 4] : NO[d.tipo]));
        esito.append(riga);
        if (d.spiegazione) esito.append(formattata("div", "qz-esito-testo", d.spiegazione));
        const avanti = tasto(ultima ? "Vedi il risultato" : "Continua", "principale largo", prosegui);
        piede.replaceChildren(esito, avanti);
        piede.classList.add(bene ? "bene" : "male");
        anima(piede, [{ transform: "translateY(36px)" }, { transform: "none" }], { duration: 380 });
        anima(riga.querySelector("svg"), [{ transform: "scale(0)" }, { transform: "none" }], { duration: 420, delay: 80, easing: ELASTICA, fill: "backwards" });
        if (COL_MOUSE) avanti.focus({ preventScroll: true });
        requestAnimationFrame(() => campo.inVista?.()?.scrollIntoView?.({ block: "nearest", behavior: fermo() ? "auto" : "smooth" }));
      }

      suTasto = (e) => {
        if (risposto) return false; // Invio preme «Continua», che ha il fuoco
        if (e.key === "Enter" && !controlla.disabled && controlla.isConnected && document.activeElement === dlg) { consegna(); return true; }
        if (e.key.length !== 1) return false;
        const n = /[1-9]/.test(e.key) ? Number(e.key) - 1 : e.key.toLowerCase().charCodeAt(0) - 97;
        const b = campo.perTasto()[n];
        if (!b) return false;
        b.click();
        return true;
      };
      cambia(pagina, d.tipo === "scelta" ? [] : [controlla]);
    }

    function fine() {
      suTasto = null;
      serieEl.textContent = "";
      const tot = q.giro.length, p = punti(q);
      const errori = q.giro.filter((i) => !indovinata(q, i));
      pezzetti(barra, q);
      const pagina = el("div", "qz-pagina qz-fine");
      const a = anello(q, true);
      pagina.append(a, scritta("div", "qz-giudizio", tr(giudizio(p / tot))));
      if (q.tempo) pagina.append(scritta("div", "qz-tempo", durata(q.tempo)));
      if (errori.length) {
        const lista = el("div", "qz-errori");
        for (const i of errori) {
          const d = q.domande[i];
          const v = el("div", "qz-errore");
          v.append(formattata("div", "qz-errore-domanda", d.domanda), formattata("div", "qz-errore-giusta", giustaAParole(d)));
          lista.append(v);
        }
        pagina.append(lista);
      }
      const tasti = [];
      const rifai = (quali) => { ricomincia(q, quali); prosegui(); };
      if (errori.length) tasti.push(tasto("Ripassa gli errori", "principale largo", () => rifai(errori)));
      if (nelleChat() && window.mandaRispostaRapida) {
        const manda = (testo) => chiudi(() => window.mandaRispostaRapida(testo));
        const elenco = errori.slice(0, 4).map((i) => `«${piano(q.domande[i].domanda).slice(0, 110)}»`).join(", ");
        const sbagliate = errori.slice(0, 6).map((i) => {
          const d = q.domande[i];
          return `- ${piano(d.domanda).slice(0, 160)} Ho risposto: ${piano(tuaAParole(d, q.date[i])).slice(0, 160)}. Giusta: ${piano(giustaAParole(d)).slice(0, 200)}.`;
        }).join("\n");
        tasti.push(tasto("Altre domande", errori.length ? "largo" : "principale largo", () => {
          const livello = p / tot >= 0.8 ? "un po' più difficili" : p / tot >= 0.5 ? "della stessa difficoltà" : "un po' più facili";
          manda(`Ho fatto ${p} su ${tot}. Fammi un altro quiz sullo stesso argomento, con domande ${livello}.` + (elenco ? ` Insisti su quello che ho sbagliato: ${elenco}.` : ""));
        }));
        if (errori.length) tasti.push(tasto("Spiegameli", "largo", () => manda(`Spiegami in modo semplice perché ho sbagliato queste domande del quiz:\n${sbagliate}`)));
      }
      tasti.push(tasto("Ricomincia", "largo", () => rifai(q.domande.map((_, k) => k))));
      const coda = el("div", "qz-coda");
      coda.append(...tasti.slice(0, 4));
      cambia(pagina, [coda]);
      piede.classList.add("fine");
      // Il numero sale contando mentre l'anello si riempie.
      if (!fermo() && p > 0) {
        const t0 = performance.now();
        const conta = () => {
          const k = Math.min(1, (performance.now() - t0) / 900);
          a._numero.textContent = String(Math.round(p * (1 - (1 - k) ** 3)));
          if (k < 1 && a.isConnected) requestAnimationFrame(conta);
        };
        requestAnimationFrame(conta);
      }
      if (p === tot && tot >= 3) festa(dlg, a);
    }

    if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
    dlg.tabIndex = -1;
    if (foglio) anima(dlg, [{ transform: "translateY(100%)" }, { transform: "none" }], { duration: 420 });
    else {
      const r = dlg.getBoundingClientRect(), c = carta.getBoundingClientRect();
      anima(dlg, [{ transform: `translate(${c.left + c.width / 2 - r.left - r.width / 2}px, ${c.top + c.height / 2 - r.top - r.height / 2}px) scale(${Math.max(0.4, c.width / r.width)}, ${Math.max(0.3, c.height / r.height)})`, opacity: 0 },
        { opacity: 1, offset: 0.5 }, { transform: "none", opacity: 1 }], { duration: 380 });
    }
    prosegui();
  }

  const SPUNTA = '<svg viewBox="0 0 24 24" class="qz-segno" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  const CROCE = '<svg viewBox="0 0 24 24" class="qz-segno" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';

  // Coriandoli per il punteggio pieno: pochi, leggeri, una volta sola.
  function festa(dlg, da) {
    if (fermo() || !dlg.animate) return;
    const r = da.getBoundingClientRect(), base = dlg.getBoundingClientRect();
    const colori = ["var(--accento)", "var(--ok)", "#f59e0b", "#ec4899", "var(--testo)"];
    for (let i = 0; i < 28; i++) {
      const c = el("i", "qz-coriandolo");
      const angolo = (i / 28) * Math.PI * 2 + Math.random() * 0.3, forza = 90 + Math.random() * 130;
      const x = Math.cos(angolo) * forza, y = Math.sin(angolo) * forza - 60;
      c.style.cssText = `left:${r.left - base.left + r.width / 2}px;top:${r.top - base.top + r.height / 2}px;background:${colori[i % 5]}`;
      dlg.append(c);
      const via = () => c.remove();
      c.animate([{ transform: "translate(-50%,-50%) scale(0)", opacity: 1 },
        { transform: `translate(${x}px, ${y}px) rotate(${200 + i * 40}deg) scale(1)`, opacity: 1, offset: 0.45, easing: "cubic-bezier(0.4, 0, 0.8, 0.6)" },
        { transform: `translate(${x * 1.15}px, ${y + 190}px) rotate(${420 + i * 60}deg) scale(0.8)`, opacity: 0 }],
      { duration: 1500 + Math.random() * 500, delay: 500, easing: "cubic-bezier(0.1, 0.8, 0.3, 1)", fill: "backwards" }).finished.then(via, via);
    }
  }

  // ---------------------------------------------------------------- come si risponde, per ogni tipo di domanda
  // Ogni campo: nodo, risposta() → indici o null, correggi(bene), perTasto() → i pulsanti di A, B, C…
  function voce(testo, segno) {
    const b = el("button", "qz-voce");
    const s = scritta("span", "qz-lettera", segno);
    b.append(s, formattata("span", "qz-voce-testo", testo));
    b._segno = s;
    return b;
  }
  function esitoVoce(b, classe, segno) {
    b.disabled = true;
    b.classList.remove("presa");
    if (classe) b.classList.add(classe);
    if (segno) {
      b._segno.textContent = "";
      b._segno.insertAdjacentHTML("beforeend", segno);
      anima(b._segno, [{ transform: "scale(0.3)" }, { transform: "none" }], { duration: 360, easing: ELASTICA });
    }
  }
  const scossa = (b) => anima(b, [{ transform: "none" }, { transform: "translateX(-7px)", offset: 0.2 }, { transform: "translateX(6px)", offset: 0.45 }, { transform: "translateX(-3px)", offset: 0.7 }, { transform: "none" }], { duration: 360, easing: "ease-out" });
  const balzo = (b) => anima(b, [{ transform: "scale(1)" }, { transform: "scale(0.98)", offset: 0.2 }, { transform: "scale(1.02)", offset: 0.6 }, { transform: "scale(1)" }], { duration: 360, easing: "ease-out" });
  // Le voci scivolano al posto nuovo invece di saltarci.
  function riordina(lista, nuovo) {
    const prima = new Map([...lista.children].map((c) => [c, c.getBoundingClientRect().top]));
    lista.append(...nuovo);
    for (const c of nuovo) {
      const dy = prima.get(c) - c.getBoundingClientRect().top;
      if (dy) anima(c, [{ transform: `translateY(${dy}px)` }, { transform: "none" }], { duration: 520, delay: 160, fill: "backwards" });
    }
  }

  function aScelta(d, seme, { pronto, subito }) {
    const piu = d.tipo === "piu";
    const lista = el("div", "qz-voci" + (d.opzioni.length === 2 && d.opzioni.every((o) => o.length <= 12) ? " affiancate" : ""));
    const mai = d.opzioni.some((o) => RE_ORDINE_CONTA.test(o)) || /(?:opzione|risposta|lettera|option|answer)\s+["«]?[A-H]\b/.test(d.spiegazione);
    const prese = new Set();
    const bottoni = mischiate(d.opzioni.length, seme, mai || d.opzioni.length < 3).map((k, posto) => {
      const b = voce(d.opzioni[k], String.fromCharCode(65 + posto));
      b._k = k;
      if (piu) b.setAttribute("aria-pressed", "false");
      b.addEventListener("click", () => {
        if (b.disabled) return;
        if (!piu) { prese.add(k); subito(); return; }
        if (!prese.delete(k)) prese.add(k);
        b.classList.toggle("presa", prese.has(k));
        b.setAttribute("aria-pressed", String(prese.has(k)));
        balzo(b);
        pronto(prese.size > 0);
      });
      return b;
    });
    lista.append(...bottoni);
    return {
      nodo: lista,
      risposta: () => (prese.size ? [...prese].sort() : null),
      perTasto: () => bottoni,
      inVista: () => bottoni.find((b) => d.giuste.includes(b._k)),
      correggi() {
        for (const b of bottoni) {
          const giusta = d.giuste.includes(b._k), presa = prese.has(b._k);
          esitoVoce(b, giusta ? "giusta" : presa ? "sbagliata" : "spenta", giusta ? SPUNTA : presa ? CROCE : "");
          if (giusta && piu && !presa) b.classList.add("mancata");
          if (presa) (giusta ? balzo : scossa)(b);
        }
      },
    };
  }

  function daOrdinare(d, seme, { pronto }) {
    const lista = el("div", "qz-voci");
    const scelte = []; // gli indici, nell'ordine in cui li tocchi
    const numeri = () => bottoni.forEach((b) => {
      const p = scelte.indexOf(b._k);
      b._segno.textContent = p < 0 ? "" : String(p + 1);
      b.classList.toggle("presa", p >= 0);
    });
    const bottoni = mischiate(d.opzioni.length, seme).map((k) => {
      const b = voce(d.opzioni[k], "");
      b._k = k;
      b.addEventListener("click", () => {
        if (b.disabled) return;
        const p = scelte.indexOf(k);
        if (p >= 0) scelte.splice(p, 1); else scelte.push(k);
        numeri();
        balzo(b);
        // Ne manca una sola: il suo posto e' quello rimasto.
        if (p < 0 && scelte.length === d.opzioni.length - 1) { scelte.push(d.opzioni.findIndex((_, x) => !scelte.includes(x))); numeri(); }
        pronto(scelte.length === d.opzioni.length);
      });
      return b;
    });
    lista.append(...bottoni);
    return {
      nodo: lista,
      risposta: () => (scelte.length === d.opzioni.length ? [...scelte] : null),
      perTasto: () => bottoni,
      correggi() {
        for (const b of bottoni) {
          const suo = scelte[b._k] === b._k;
          esitoVoce(b, suo ? "giusta" : "sbagliata", "");
          b._segno.textContent = String(b._k + 1);
        }
        riordina(lista, [...bottoni].sort((a, b) => a._k - b._k));
      },
    };
  }

  function daAbbinare(d, seme, { pronto }) {
    const campo = el("div", "qz-coppie");
    const sx = el("div", "qz-voci"), dx = el("div", "qz-voci");
    const coppie = new Array(d.opzioni.length).fill(-1); // voce a sinistra → voce a destra
    let ora = 0;
    const segna = () => {
      sinistra.forEach((b) => { b.classList.toggle("presa", coppie[b._k] >= 0); b.classList.toggle("ora", b._k === ora); b._segno.textContent = String(b._k + 1); });
      destra.forEach((b) => { const di = coppie.indexOf(b._k); b.classList.toggle("presa", di >= 0); b._segno.textContent = di >= 0 ? String(di + 1) : ""; });
      pronto(coppie.every((x) => x >= 0));
    };
    const libera = () => coppie.findIndex((x) => x < 0);
    const sinistra = d.opzioni.map((o, k) => {
      const b = voce(o, String(k + 1));
      b._k = k;
      b.addEventListener("click", () => { if (b.disabled) return; coppie[k] = -1; ora = k; segna(); });
      return b;
    });
    const destra = mischiate(d.destra.length, seme).map((k) => {
      const b = voce(d.destra[k], "");
      b._k = k;
      b.addEventListener("click", () => {
        if (b.disabled) return;
        const di = coppie.indexOf(k);
        if (di >= 0) { coppie[di] = -1; ora = di; segna(); return; } // toccata di nuovo: si stacca
        if (ora < 0) return;
        coppie[ora] = k;
        ora = libera();
        const manca = coppie.filter((x) => x < 0).length;
        if (manca === 1) { coppie[ora] = d.destra.findIndex((_, x) => !coppie.includes(x)); ora = -1; } // l'ultima e' obbligata
        balzo(b);
        segna();
      });
      return b;
    });
    sx.append(...sinistra);
    dx.append(...destra);
    campo.append(sx, dx);
    segna();
    return {
      nodo: campo,
      risposta: () => (coppie.every((x) => x >= 0) ? [...coppie] : null),
      perTasto: () => destra,
      correggi() {
        const bene = (k) => coppie[k] === k;
        sinistra.forEach((b) => { b.classList.remove("ora"); esitoVoce(b, bene(b._k) ? "giusta" : "sbagliata", ""); });
        destra.forEach((b) => { esitoVoce(b, bene(b._k) ? "giusta" : "sbagliata", ""); b._segno.textContent = String(b._k + 1); });
        riordina(dx, [...destra].sort((a, b) => a._k - b._k));
      },
    };
  }

  const CAMPI = { scelta: aScelta, piu: aScelta, ordina: daOrdinare, abbina: daAbbinare };
  window.QuizJack = { crea, testo: comeTesto, leggi };
})();
