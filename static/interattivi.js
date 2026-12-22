// Pulsanti nelle risposte di Jack (22/12/2026, Lorenzo: «dopo una risposta, se serve, un suggerimento che clicco la
// freccetta e si scrive in automatico, oppure sotto la risposta un messaggio per scegliere... anche i quiz»).
// Il modello scrive tre blocchi speciali (regole in app/formato.py, INTERATTIVI) e qui diventano:
// - ```suggerimenti  fino a tre cose che potresti chiedere dopo, sotto l'ultima risposta: ne tocchi una e parte, la
//                    freccetta accanto la scrive nella barra per cambiarla prima. (All'inizio era una sola, in grigio
//                    dentro la barra: Lorenzo ha dovuto chiedere come si usava, quindi non si capiva);
// - ```scelta        una domanda con le opzioni come pulsanti sotto la risposta: un tocco manda l'opzione a Jack;
// - ```quiz          domande a scelta multipla, una alla volta: giusto o sbagliato subito; alla fine il punteggio, gli
//                    errori da ripassare e altre domande adatte a come e' andata. Si riprende da dove eri rimasto.
// Solo elementi DOM con textContent (niente HTML preso dal testo). Niente parte mai da solo: serve sempre un tocco.
// Si carica subito dopo markdown.js (anche nella pagina delle chat condivise, dove le scelte restano da guardare).
(() => {
  const TIPI = {
    suggerimento: "suggerimento", suggerimenti: "suggerimento", seguito: "suggerimento",
    scelta: "scelta", scelte: "scelta", opzioni: "scelta", quiz: "quiz", questionario: "quiz",
  };
  const tipoBlocco = (lingua) => TIPI[String(lingua || "").toLowerCase()] || "";
  const tr = (f) => (window.traduciTesto ? window.traduciTesto(f) : f);
  const FRECCIA = '<svg viewBox="0 0 24 24" class="jk-freccia" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
  const FRECCIA_BARRA = '<svg viewBox="0 0 24 24" class="jk-freccia" aria-hidden="true"><path d="M17 7L7 17M7 8v9h9"/></svg>';
  const fermo = () => document.documentElement.dataset.animazioni === "off" || !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const nelleChat = () => !!document.getElementById("form-invio");

  function el(tag, classe) {
    const e = document.createElement(tag);
    if (classe) e.className = classe;
    if (tag === "button") e.type = "button";
    return e;
  }
  // Grassetti, corsivi e codice dentro domande e opzioni (stesse regole delle risposte).
  function inLinea(testo, genitore) {
    if (window.markdownInLinea) window.markdownInLinea(testo, genitore);
    else genitore.textContent = testo;
  }
  // Il testo da mandare a Jack: senza i simboli di formattazione.
  const piano = (t) => String(t).replace(/\*\*|__|`/g, "").replace(/^\*(.+)\*$/, "$1").trim();
  const senzaGrassetto = (t) => String(t).trim().replace(/^\*\*(.+)\*\*:?$/, "$1").replace(/^#+\s*/, "").trim();

  // --- Lettura dei blocchi ----------------------------------------------------------------------------------------
  const RE_OPZIONE = /^\s*(?:[-*•+]|[A-Ha-h][.)]|\d{1,2}[.)])\s+(.+)$/;
  const RE_GIUSTA = /\s*(?:✓|✔|✅|\((?:giusta|corretta|esatta|correct|right)\))\s*$/i;
  // L'opzione senza il segno di quella giusta, e se il segno c'era. Un «*» che chiude un grassetto o un corsivo
  // («con i **pesi**») non e' un segno.
  function conSegno(o) {
    if (RE_GIUSTA.test(o)) return [o.replace(RE_GIUSTA, "").trim(), true];
    const m = /^(.*?\S)(\s+\*{1,3}|\*)\s*$/.exec(o);
    if (m && (/\s/.test(m[2]) || (o.match(/\*/g) || []).length % 2 === 1)) return [m[1].trim(), true];
    return [o.trim(), false];
  }
  const RE_SPIEGA = /^\s*(?:>\s?|(?:spiegazione|perch[eé']+|explanation|why)\s*:\s*)(.*)$/i;
  const RE_RISPOSTA = /^\s*(?:risposta(?:\s+(?:giusta|corretta|esatta))?|soluzione|answer)\s*:\s*(.+)$/i;
  const RE_DOMANDA = /^\s*(?:\?\s*|(?:\*\*)?(?:domanda|question|q)\s*\d*\s*[:.)]\s*(?:\*\*)?\s*)(.+)$/i;

  function leggiScelta(testo) {
    const righe = String(testo).split("\n").map((r) => r.trim()).filter(Boolean);
    let domanda = "";
    let opzioni = [];
    for (const r of righe) {
      const m = RE_OPZIONE.exec(r);
      if (m) opzioni.push(m[1].trim());
      else if (!opzioni.length) domanda = domanda ? `${domanda} ${r}` : r;
    }
    // Senza trattini: la prima riga e' la domanda, le altre le opzioni.
    if (!opzioni.length && righe.length >= 3) {
      domanda = righe[0];
      opzioni = righe.slice(1);
    }
    opzioni = opzioni.map((o) => o.slice(0, 160)).filter(Boolean).slice(0, 6);
    if (opzioni.length < 2) return null;
    return { domanda: senzaGrassetto(domanda.replace(/^\?\s*/, "")).slice(0, 300), opzioni };
  }

  // «B», «Canberra», «A e C», 1, [0, 2]: gli indici delle opzioni giuste.
  function indiciGiusti(risposta, opzioni) {
    if (Array.isArray(risposta)) return risposta.flatMap((r) => indiciGiusti(r, opzioni));
    if (Number.isInteger(risposta)) return [risposta];
    const r = String(risposta ?? "").replace(/[*_`]/g, "").replace(/\.$/, "").trim();
    if (!r) return [];
    const i = opzioni.findIndex((o) => piano(o).toLowerCase() === r.toLowerCase());
    if (i >= 0) return [i];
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

  // Torna l'elenco delle domande complete; elenco.titolo e' l'argomento, se il modello l'ha scritto («# Storia di Roma»).
  function leggiQuiz(testo) {
    const t = String(testo).trim();
    let domande = [];
    let titolo = "";
    if (/^[[{]/.test(t)) {
      try { domande = daJson(JSON.parse(t)); } catch { domande = []; }
    }
    if (!domande.length) {
      let d = null;
      const nuova = (q) => { d = { domanda: senzaGrassetto(q), opzioni: [], grassetti: [], giuste: [], spiegazione: "", risposta: "" }; domande.push(d); };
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
    // Solo le domande complete: almeno due opzioni e almeno una giusta segnata.
    const buone = domande
      .map((d) => {
        const opzioni = d.opzioni.slice(0, 6).map((o) => String(o).slice(0, 200));
        return { domanda: String(d.domanda).slice(0, 400), opzioni, giuste: [...new Set(d.giuste)].filter((k) => k >= 0 && k < opzioni.length).sort(),
          spiegazione: String(d.spiegazione || "").slice(0, 600) };
      })
      .filter((d) => d.domanda && d.opzioni.length >= 2 && d.giuste.length)
      .slice(0, 20);
    buone.titolo = titolo.slice(0, 80);
    return buone;
  }

  // --- Scelta -----------------------------------------------------------------------------------------------------
  function creaScelta(dati) {
    const box = el("div", "jk-scelta");
    box.setAttribute("role", "group");
    if (dati.domanda) {
      const q = el("div", "jk-scelta-domanda");
      inLinea(dati.domanda, q);
      box.setAttribute("aria-label", piano(dati.domanda));
      box.append(q);
    }
    const lista = el("div", "jk-scelta-opzioni");
    for (const o of dati.opzioni) {
      const b = el("button", "jk-opzione");
      const s = el("span", "jk-opzione-testo");
      inLinea(o, s);
      b.append(s);
      b.insertAdjacentHTML("beforeend", FRECCIA);
      b.dataset.valore = piano(o);
      b.addEventListener("click", () => {
        if (box.classList.contains("chiusa")) return;
        if (window.mandaRispostaRapida?.(b.dataset.valore, b) === false) return;
        box.classList.add("chiusa");
        b.classList.add("scelto");
      });
      lista.append(b);
    }
    box.append(lista);
    if (!nelleChat()) box.classList.add("chiusa"); // chat condivisa: da guardare
    return box;
  }

  // --- Quiz -------------------------------------------------------------------------------------------------------
  function giudizio(p) {
    if (p >= 1) return "Perfetto!";
    if (p >= 0.7) return "Molto bene!";
    if (p >= 0.4) return "Ci sei quasi.";
    return "Da ripassare.";
  }

  // A che punto sei di ogni quiz, su questo dispositivo: chiudi la chat a meta' e lo ritrovi li'. Si salvano solo i
  // numeri delle risposte sotto un'impronta del quiz, mai il testo. Gli ultimi 40.
  const CHIAVE_QUIZ = "jack-quiz";
  function impronta(s) {
    let h = 5381;
    for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
    return h.toString(36) + s.length.toString(36);
  }
  function leggiPunto(id) {
    try { return JSON.parse(localStorage.getItem(CHIAVE_QUIZ) || "{}")[id] || null; } catch { return null; }
  }
  function salvaPunto(id, punto) {
    try {
      const tutti = JSON.parse(localStorage.getItem(CHIAVE_QUIZ) || "{}");
      delete tutti[id]; // torna in fondo: i primi sono i piu' vecchi
      tutti[id] = punto;
      for (const vecchio of Object.keys(tutti).slice(0, -40)) delete tutti[vecchio];
      localStorage.setItem(CHIAVE_QUIZ, JSON.stringify(tutti));
    } catch { /* memoria piena o spenta: il quiz funziona lo stesso */ }
  }

  // Le opzioni in un ordine diverso da quello del modello, che mette spesso la giusta nello stesso posto; sempre lo
  // stesso per lo stesso giro. Non quando l'ordine conta: vero/falso, «tutte le precedenti», spiegazioni con le lettere.
  const RE_ORDINE_CONTA = /precedent|qui sopra|\btutt[ei]\b|\bnessun|entramb|\ball of|\bnone of|\bboth\b|^(?:vero|falso|s[iì]|no|true|false|yes)\W*$/i;
  function mischia(d, seme) {
    const ordine = d.opzioni.map((_, k) => k);
    if (d.opzioni.some((o) => RE_ORDINE_CONTA.test(o)) || /(?:opzione|risposta|lettera|option|answer)\s+["«]?[A-H]\b/.test(d.spiegazione)) return ordine;
    let s = parseInt(impronta(seme), 36) >>> 0;
    for (let k = ordine.length - 1; k > 0; k--) {
      s = (Math.imul(s ^ (s >>> 15), 2246822519) + 3266489917) >>> 0;
      const a = s % (k + 1);
      [ordine[k], ordine[a]] = [ordine[a], ordine[k]];
    }
    return ordine;
  }

  const stesse = (a, b) => a.length === b.length && a.every((x) => b.includes(x));

  function creaQuiz(domande) {
    const box = el("div", "jk-quiz");
    box.tabIndex = -1; // al computer: A, B, C… (o 1, 2, 3…) per rispondere, Invio per andare avanti
    const testa = el("div", "jk-quiz-testa");
    const titolo = el("span", "jk-quiz-titolo");
    titolo.textContent = domande.titolo || "Quiz";
    const conta = el("span", "jk-quiz-conta");
    testa.append(titolo, conta);
    const barra = el("div", "jk-quiz-barra"); // un pezzetto per domanda: verde giusta, rosso sbagliata
    barra.setAttribute("aria-hidden", "true");
    const corpo = el("div", "jk-quiz-corpo");
    corpo.setAttribute("aria-live", "polite");
    box.append(testa, barra, corpo);
    const COL_MOUSE = !window.matchMedia?.("(pointer: coarse)").matches;

    // giro: le domande di adesso (tutte, o solo quelle sbagliate da ripassare). date: domanda → opzioni scelte.
    const id = impronta(JSON.stringify(domande));
    const tutte = domande.map((_, k) => k);
    let { giro, date, volta } = { giro: tutte, date: {}, volta: 0 };
    const punto = leggiPunto(id);
    if (Array.isArray(punto?.giro) && punto.giro.length && punto.giro.every((k) => domande[k]) && punto.date) {
      ({ giro, date } = punto);
      volta = punto.volta || 0;
    }
    const salva = () => salvaPunto(id, { giro, date, volta });
    const fatta = (i) => Array.isArray(date[i]);
    const indovinata = (i) => fatta(i) && stesse(date[i], domande[i].giuste);

    function segna(ora) {
      barra.replaceChildren(...giro.map((i) => el("i", indovinata(i) ? "giusta" : fatta(i) ? "sbagliata" : i === ora ? "ora" : "")));
    }

    // La pagina nuova prende il posto della vecchia con una dissolvenza e la scheda cambia altezza piano.
    function cambia(pagina) {
      const vecchia = corpo.firstElementChild;
      const h0 = corpo.offsetHeight;
      corpo.replaceChildren(pagina);
      if (!vecchia || !box.isConnected) return;
      if (COL_MOUSE) box.focus({ preventScroll: true });
      if (fermo() || !corpo.animate) return;
      const h1 = corpo.offsetHeight;
      if (Math.abs(h1 - h0) > 2) corpo.animate([{ height: `${h0}px` }, { height: `${h1}px` }], { duration: 240, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
      pagina.animate([{ opacity: 0, transform: "translateX(14px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
    }

    const prosegui = () => {
      const i = giro.find((k) => !fatta(k));
      if (i === undefined) fine(); else mostra(i);
    };
    function ricomincia(quali) {
      giro = quali;
      date = {};
      volta++;
      salva();
      prosegui();
    }

    function mostra(i) {
      const d = domande[i];
      const piu = d.giuste.length > 1;
      conta.textContent = `${giro.indexOf(i) + 1}/${giro.length}`;
      segna(i);
      const pagina = el("div", "jk-quiz-pagina");
      const q = el("div", "jk-quiz-domanda");
      inLinea(d.domanda, q);
      pagina.append(q);
      if (piu) {
        const nota = el("div", "jk-quiz-nota");
        nota.textContent = tr("Più risposte giuste: sceglile tutte.");
        pagina.append(nota);
      }
      const opzioni = el("div", "jk-quiz-opzioni");
      if (d.opzioni.length === 2 && d.opzioni.every((o) => o.length <= 12)) opzioni.classList.add("affiancate"); // vero/falso
      const spiega = el("div", "jk-quiz-spiega");
      spiega.hidden = true;
      const avanti = el("button", "jk-quiz-avanti");
      const ultima = giro.filter((k) => !fatta(k)).length === 1;
      avanti.append(tr(piu ? "Conferma" : "Avanti"));
      if (piu) avanti.disabled = true; else avanti.hidden = true;
      const prese = new Set();
      let risposto = false;

      function rispondi() {
        risposto = true;
        date[i] = [...prese].sort();
        salva();
        segna(i);
        const bene = indovinata(i);
        for (const b of bottoni) {
          const k = Number(b.dataset.k);
          const giusta = d.giuste.includes(k);
          b.disabled = true;
          b.classList.remove("presa");
          b.classList.add(giusta ? "giusta" : prese.has(k) ? "sbagliata" : "spenta");
          if (giusta && piu && !prese.has(k)) b.classList.add("mancata");
          if (giusta || prese.has(k)) b.querySelector(".jk-quiz-lettera").textContent = giusta ? "✓" : "✕";
        }
        if (d.spiegazione) {
          inLinea(d.spiegazione, spiega);
          spiega.hidden = false;
        }
        avanti.hidden = avanti.disabled = false;
        avanti.replaceChildren(tr(ultima ? "Vedi il risultato" : "Avanti"));
        avanti.insertAdjacentHTML("beforeend", FRECCIA);
        if (COL_MOUSE) avanti.focus({ preventScroll: true });
        if (!fermo()) {
          for (const b of bottoni) {
            if (!prese.has(Number(b.dataset.k))) continue;
            b.animate(bene
              ? [{ transform: "scale(1)" }, { transform: "scale(1.02)", offset: 0.4 }, { transform: "scale(1)" }]
              : [{ transform: "none" }, { transform: "translateX(-4px)", offset: 0.25 }, { transform: "translateX(4px)", offset: 0.6 }, { transform: "none" }],
            { duration: 320, easing: "ease-out" });
          }
          for (const x of [spiega, avanti]) if (!x.hidden) x.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 220, easing: "ease-out" });
        }
        // Il tasto «Avanti» resta a vista anche se la scheda e' cresciuta sotto il bordo della chat.
        requestAnimationFrame(() => avanti.scrollIntoView?.({ block: "nearest", behavior: fermo() ? "auto" : "smooth" }));
      }

      const bottoni = mischia(d, `${id}/${volta}/${i}`).map((k, posto) => {
        const b = el("button", "jk-quiz-opzione");
        b.dataset.k = k;
        const lettera = el("span", "jk-quiz-lettera");
        lettera.textContent = String.fromCharCode(65 + posto);
        const s = el("span", "jk-quiz-testo");
        inLinea(d.opzioni[k], s);
        b.append(lettera, s);
        if (piu) b.setAttribute("aria-pressed", "false");
        b.addEventListener("click", () => {
          if (risposto) return;
          if (!piu) { prese.add(k); rispondi(); return; }
          if (!prese.delete(k)) prese.add(k);
          b.classList.toggle("presa", prese.has(k));
          b.setAttribute("aria-pressed", String(prese.has(k)));
          avanti.disabled = !prese.size;
        });
        return b;
      });
      opzioni.append(...bottoni);
      avanti.addEventListener("click", () => (risposto ? prosegui() : prese.size && rispondi()));
      pagina.append(opzioni, spiega, avanti);
      cambia(pagina);
    }

    function fine() {
      const tot = giro.length;
      const errori = giro.filter((i) => !indovinata(i));
      const punti = tot - errori.length;
      const p = punti / tot;
      conta.textContent = "";
      segna();
      const pagina = el("div", "jk-quiz-pagina jk-quiz-fine");
      const voto = el("div", "jk-quiz-voto" + (p >= 0.7 ? " bene" : ""));
      voto.setAttribute("role", "img");
      voto.setAttribute("aria-label", `${punti}/${tot}`);
      voto.style.setProperty("--p", p);
      const numero = el("span", "jk-quiz-numero");
      const fatti = el("strong");
      fatti.textContent = String(punti);
      numero.append(fatti, `/${tot}`);
      voto.append(numero);
      const frase = el("div", "jk-quiz-frase");
      frase.textContent = tr(giudizio(p));
      pagina.append(voto, frase);
      // Quello da ripassare: la domanda e la risposta giusta.
      if (errori.length) {
        const lista = el("ul", "jk-quiz-errori");
        for (const i of errori) {
          const li = el("li");
          const q = el("div", "jk-quiz-errore-domanda");
          inLinea(domande[i].domanda, q);
          const g = el("div", "jk-quiz-errore-giusta");
          inLinea(domande[i].giuste.map((k) => domande[i].opzioni[k]).join(", "), g);
          li.append(q, g);
          lista.append(li);
        }
        pagina.append(lista);
      }
      const azioni = el("div", "jk-quiz-azioni");
      const tasto = (testo, principale, fai) => {
        const b = el("button", "jk-quiz-tasto" + (principale ? " principale" : ""));
        b.textContent = tr(testo);
        b.addEventListener("click", () => fai(b));
        azioni.append(b);
      };
      if (errori.length) tasto("Ripassa gli errori", true, () => ricomincia(errori));
      if (nelleChat()) {
        tasto("Altre domande", !errori.length, (b) => {
          const livello = p >= 0.8 ? "un po' più difficili" : p >= 0.5 ? "della stessa difficoltà" : "un po' più facili";
          const sbagliate = errori.slice(0, 3).map((i) => `«${piano(domande[i].domanda).slice(0, 90)}»`).join(", ");
          window.mandaRispostaRapida?.(`Ho fatto ${punti} su ${tot}. Fammi altre domande sullo stesso argomento, ${livello}.`
            + (sbagliate ? ` Insisti su quello che ho sbagliato: ${sbagliate}.` : ""), b);
        });
      }
      tasto("Ricomincia", false, () => ricomincia(tutte));
      pagina.append(azioni);
      cambia(pagina);
      if (COL_MOUSE && box.contains(document.activeElement)) azioni.firstElementChild.focus({ preventScroll: true });
      if (corpo.childElementCount && box.isConnected) requestAnimationFrame(() => azioni.scrollIntoView?.({ block: "nearest", behavior: fermo() ? "auto" : "smooth" }));
    }

    box.addEventListener("keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.key.length !== 1) return;
      const n = /[1-6]/.test(e.key) ? Number(e.key) - 1 : e.key.toLowerCase().charCodeAt(0) - 97;
      const b = corpo.querySelectorAll(".jk-quiz-opzione")[n];
      if (!b || b.disabled) return;
      e.preventDefault();
      e.stopPropagation();
      b.click();
      if (!b.disabled) b.focus({ preventScroll: true });
    });

    prosegui();
    return box;
  }

  // --- Per markdown.js e per chi mostra le risposte -----------------------------------------------------------------
  window.tipoBloccoJack = tipoBlocco;

  // Il blocco disegnato dentro la risposta; null se non va disegnato niente (le proposte stanno in fondo, vedi piu' sotto).
  // Se il modello l'ha scritto male, il contenuto si mostra come testo normale invece di sparire.
  window.bloccoJack = function (lingua, contenuto) {
    const tipo = tipoBlocco(lingua);
    if (tipo === "suggerimento") return null;
    const dati = tipo === "scelta" ? leggiScelta(contenuto) : leggiQuiz(contenuto);
    if (tipo === "scelta" && dati) return creaScelta(dati);
    if (tipo === "quiz" && dati.length) return creaQuiz(dati);
    return window.renderizzaMarkdown ? window.renderizzaMarkdown(String(contenuto)) : document.createTextNode(String(contenuto));
  };

  // Mentre la risposta arriva e il blocco non e' ancora chiuso: niente codice a meta', al massimo una riga che respira.
  window.segnapostoBloccoJack = function (lingua) {
    const tipo = tipoBlocco(lingua);
    if (tipo === "suggerimento") return null;
    const s = el("div", "jk-preparo");
    s.textContent = tipo === "quiz" ? tr("Preparo il quiz") : tr("Preparo le opzioni");
    return s;
  };

  // Trova i blocchi speciali (anche l'ultimo non chiuso). Torna [{tipo, contenuto, da, a}].
  function blocchi(testo) {
    const out = [];
    const re = /^[ \t]*```[ \t]*([\w-]+)[ \t]*\n([\s\S]*?)(?:^[ \t]*```[ \t]*$|(?![\s\S]))/gm;
    let m;
    while ((m = re.exec(testo))) {
      const tipo = tipoBlocco(m[1]);
      if (tipo) out.push({ tipo, contenuto: m[2], da: m.index, a: m.index + m[0].length });
      if (m[0].length === 0) re.lastIndex++;
    }
    return out;
  }

  // Le cose che potresti chiedere dopo (dal blocco ```suggerimenti): al massimo tre, senza doppioni.
  window.proposteDi = function (testo) {
    const b = blocchi(String(testo || "")).filter((x) => x.tipo === "suggerimento").pop();
    if (!b) return [];
    const righe = b.contenuto.split("\n").map((r) => r.trim().replace(/^(?:[-*•+]|\d+[.)])\s+/, "").replace(/^["«“](.*)["»”]$/, "$1").replace(/\*\*|`/g, "").trim());
    return [...new Set(righe.filter(Boolean))].filter((r) => r.length <= 160).slice(0, 3);
  };
  window.haSceltaJack = (testo) => blocchi(String(testo || "")).some((x) => x.tipo === "scelta");

  // Il testo di una risposta da copiare, leggere ad alta voce o aprire nella lavagna: niente suggerimento, la scelta
  // come domanda ed elenco, il quiz con le soluzioni (a voce solo «quiz»).
  window.testoSenzaBlocchiJack = function (testo, aVoce) {
    const t = String(testo || "");
    const trovati = blocchi(t);
    if (!trovati.length) return t;
    let out = "";
    let ultimo = 0;
    for (const b of trovati) {
      out += t.slice(ultimo, b.da);
      ultimo = b.a;
      if (b.tipo === "scelta") {
        const s = leggiScelta(b.contenuto);
        if (s) out += [s.domanda, ...s.opzioni.map((o) => `- ${o}`)].filter(Boolean).join("\n");
      } else if (b.tipo === "quiz") {
        const q = leggiQuiz(b.contenuto);
        if (aVoce) out += q.length ? `(quiz di ${q.length} domande)` : "";
        else out += (q.titolo ? `**${q.titolo}**\n\n` : "") + q.map((d, i) => [`${i + 1}. ${d.domanda}`, ...d.opzioni.map((o, k) => `   ${String.fromCharCode(65 + k)}) ${o}${d.giuste.includes(k) ? " ✓" : ""}`),
          ...(d.spiegazione ? [`   ${d.spiegazione}`] : [])].join("\n")).join("\n\n");
      }
    }
    return (out + t.slice(ultimo)).replace(/\n{3,}/g, "\n\n").trim();
  };

  // --- Nella chat: rispondere con un tocco, proposte sotto l'ultima risposta ------------------------------------------
  if (!nelleChat()) return;

  // Manda a Jack il testo di un pulsante, come se l'avessi scritto tu; il messaggio vola dal pulsante al suo posto.
  // false se adesso non si puo' (nessuna chat aperta, Jack Code senza sessione).
  window.mandaRispostaRapida = function (testo, da) {
    if (!testo || typeof inviaMessaggio !== "function") return false;
    if (typeof inviandoOra !== "undefined" && inviandoOra) {
      // Jack sta ancora rispondendo: il messaggio si mette in fila, come quelli scritti.
      codaMessaggi.push({ testo, files: [], chat: conversazioneAttivaId });
      aggiornaCodaMessaggio();
      togliProposte();
      return true;
    }
    if (typeof inviatoAlle !== "undefined") inviatoAlle = Date.now();
    if (typeof segnaPartenzaInvio === "function") {
      segnaPartenzaInvio();
      const r = da?.getBoundingClientRect?.();
      if (r?.width && typeof partenzaInvio !== "undefined" && partenzaInvio) partenzaInvio.casella = r;
    }
    togliProposte(); // dopo aver preso il punto di partenza, prima di misurare quello d'arrivo
    inviaMessaggio(testo, []);
    return true;
  };

  const casella = document.getElementById("input-messaggio");
  const form = document.getElementById("form-invio");
  const chat = document.getElementById("messaggi");
  if (!casella || !form || !chat) return;

  // Le proposte sotto l'ultima risposta. Toccandone una parte subito; la freccetta accanto la scrive nella barra.
  const togliProposte = () => chat.querySelectorAll(".jk-proposte").forEach((x) => x.remove());

  function creaProposte(elenco) {
    const box = el("div", "jk-proposte");
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", tr("Puoi chiedere anche"));
    elenco.forEach((s, i) => {
      const riga = el("div", "jk-proposta");
      const manda = el("button", "jk-proposta-manda");
      manda.textContent = s;
      manda.addEventListener("click", () => window.mandaRispostaRapida(s, riga));
      const scrivi = el("button", "jk-proposta-scrivi");
      scrivi.insertAdjacentHTML("beforeend", FRECCIA_BARRA);
      scrivi.dataset.tip = tr("Scrivi nella barra");
      scrivi.setAttribute("aria-label", `${tr("Scrivi nella barra")}: ${s}`);
      scrivi.addEventListener("click", () => scriviNellaBarra(s));
      riga.append(manda, scrivi);
      box.append(riga);
      if (!fermo() && riga.animate) riga.animate([{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }],
        { duration: 240, delay: 60 * i, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)", fill: "backwards" });
    });
    return box;
  }

  // L'ultima riga della conversazione (avvisi ed errori a parte).
  function ultimaRiga() {
    for (let r = chat.lastElementChild; r; r = r.previousElementSibling) {
      if (r.classList.contains("riga") && !r.classList.contains("errore")) return r;
    }
    return null;
  }

  function aggiorna() {
    const ultima = ultimaRiga();
    // Le schede «scegli» delle risposte gia' superate si chiudono, con l'opzione che avevi scelto segnata.
    for (const box of chat.querySelectorAll(".jk-scelta:not(.chiusa)")) {
      const riga = box.closest(".riga");
      if (riga === ultima) continue;
      box.classList.add("chiusa");
      let dopo = riga?.nextElementSibling;
      while (dopo && !dopo.classList.contains("utente")) dopo = dopo.nextElementSibling;
      const detto = (dopo?.dataset.testo ?? "").trim().toLowerCase();
      for (const b of box.querySelectorAll(".jk-opzione")) if (detto && b.dataset.valore.toLowerCase() === detto) b.classList.add("scelto");
    }
    const conScelta = ultima?.querySelector(".jk-scelta:not(.chiusa)");
    const elenco = ultima?.classList.contains("jack") && !conScelta ? ultima._proposte || [] : [];
    const gia = ultima?.querySelector(".jk-proposte");
    if (gia && elenco.length) return;
    // Se eri in fondo alla chat ci resti, con le proposte a vista; se stavi rileggendo piu' su non ti sposta.
    const inFondo = chat.scrollHeight - chat.scrollTop - chat.clientHeight < 60;
    togliProposte();
    if (!elenco.length) return;
    ultima.querySelector(".msg")?.append(creaProposte(elenco));
    if (inFondo) chat.scrollTop = chat.scrollHeight;
  }

  let inAttesa = false;
  new MutationObserver(() => {
    if (inAttesa) return;
    inAttesa = true;
    queueMicrotask(() => { inAttesa = false; aggiorna(); });
  }).observe(chat, { childList: true });

  // Un messaggio scritto a mano: le proposte spariscono prima che la bolla parta, cosi' atterra al posto giusto.
  form.addEventListener("submit", () => { if (casella.value.trim()) togliProposte(); }, true);

  // Scrive la proposta nella barra, veloce come se la scrivesse qualcuno (con «riduci movimento»: subito), per
  // cambiarla prima di mandarla. Quello che avevi gia' scritto resta davanti.
  function scriviNellaBarra(s) {
    const bozza = casella.value.trimEnd();
    if (bozza.endsWith(s)) { casella.focus(); return; }
    const base = bozza ? `${bozza} ` : "";
    const tutto = base + s;
    casella.focus(); // subito, dentro il tocco: se no l'iPhone non apre la tastiera
    let ultimo = casella.value;
    const metti = (v) => {
      casella.value = ultimo = v;
      if (typeof ridimensionaInputMessaggio === "function") ridimensionaInputMessaggio();
    };
    const fatto = () => {
      metti(tutto);
      casella.dispatchEvent(new Event("input", { bubbles: true }));
      casella.setSelectionRange(tutto.length, tutto.length);
    };
    if (fermo()) return fatto();
    const inizio = performance.now();
    const durata = Math.min(420, 140 + s.length * 5);
    const passo = () => {
      if (casella.value !== ultimo) return; // intanto hai scritto tu: si lascia stare
      const p = Math.min(1, (performance.now() - inizio) / durata);
      if (p >= 1) return fatto();
      metti(base + s.slice(0, Math.max(1, Math.round(s.length * p))));
      let via = false;
      const avanti = () => { if (!via) { via = true; passo(); } };
      requestAnimationFrame(avanti);
      setTimeout(avanti, 40);
    };
    passo();
  }
})();
