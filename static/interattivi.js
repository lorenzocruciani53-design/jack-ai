// Pulsanti nelle risposte di Jack (22/12/2026, Lorenzo: «dopo una risposta, se serve, un suggerimento che clicco la
// freccetta e si scrive in automatico, oppure sotto la risposta un messaggio per scegliere... anche i quiz»).
// Il modello scrive tre blocchi speciali (regole in app/formato.py, INTERATTIVI) e qui diventano:
// - ```suggerimento  la domanda che probabilmente farai dopo, in grigio nella casella vuota: la freccetta accanto
//                    (al computer anche → o Tab) la scrive nella casella; poi la mandi tu, o la cambi;
// - ```scelta        una domanda con le opzioni come pulsanti sotto la risposta: un tocco manda l'opzione a Jack;
// - ```quiz          domande a scelta multipla, una alla volta: giusto o sbagliato subito, il punteggio alla fine.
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

  function daJson(dati) {
    const elenco = Array.isArray(dati) ? dati : dati?.domande || dati?.questions || [];
    return elenco.map((d) => {
      const opzioni = (d.opzioni || d.options || d.risposte || d.choices || []).map(String);
      let giusta = d.giusta ?? d.corretta ?? d.risposta ?? d.answer ?? d.correct;
      if (typeof giusta === "string") {
        const i = opzioni.findIndex((o) => o.toLowerCase() === giusta.toLowerCase());
        giusta = i >= 0 ? i : /^[a-h]$/i.test(giusta) ? giusta.toLowerCase().charCodeAt(0) - 97 : -1;
      }
      return { domanda: String(d.domanda || d.question || d.q || d.testo || ""), opzioni, giusta: Number.isInteger(giusta) ? giusta : -1,
        spiegazione: String(d.spiegazione || d.explanation || d.perche || "") };
    });
  }

  function leggiQuiz(testo) {
    const t = String(testo).trim();
    let domande = [];
    if (/^[[{]/.test(t)) {
      try { domande = daJson(JSON.parse(t)); } catch { domande = []; }
    }
    if (!domande.length) {
      let d = null;
      const nuova = (q) => { d = { domanda: senzaGrassetto(q), opzioni: [], grassetti: [], giusta: -1, spiegazione: "", risposta: "" }; domande.push(d); };
      for (const grezza of t.split("\n")) {
        const r = grezza.trim();
        if (!r) continue;
        let m;
        if ((m = RE_SPIEGA.exec(r)) && d) { d.spiegazione = d.spiegazione ? `${d.spiegazione} ${m[1]}` : m[1]; continue; }
        if ((m = RE_RISPOSTA.exec(r)) && d) { d.risposta = m[1].trim(); continue; }
        if ((m = RE_DOMANDA.exec(r))) { nuova(m[1]); continue; }
        const numerata = /^\d{1,2}[.)]\s+.+\?\s*(\*\*)?$/.test(r);
        if ((m = RE_OPZIONE.exec(r)) && d && !(numerata && d.opzioni.length) && !d.spiegazione) {
          let [o, giusta] = conSegno(m[1]);
          if (/^\[[xX]\]\s*/.test(o)) { giusta = true; o = o.replace(/^\[[xX]\]\s*/, ""); }
          o = o.replace(/^\[\s?\]\s*/, "");
          const grassetto = /^\*\*[^*]+\*\*$/.test(o);
          if (giusta && d.giusta < 0) d.giusta = d.opzioni.length;
          d.grassetti.push(grassetto);
          d.opzioni.push(grassetto ? o.slice(2, -2) : o);
          continue;
        }
        if (!d || d.opzioni.length || d.spiegazione) nuova(numerata ? r.replace(/^\d{1,2}[.)]\s+/, "") : r);
        else d.domanda += ` ${r}`;
      }
      for (const x of domande) {
        // «Risposta: B» o «Risposta: Canberra»; oppure l'unica opzione in grassetto.
        if (x.giusta < 0 && x.risposta) {
          const r = x.risposta.replace(/[*_`.]/g, "").trim();
          const lettera = /^([A-Ha-h])(?:\)|\b)/.exec(r);
          const i = x.opzioni.findIndex((o) => piano(o).toLowerCase() === r.toLowerCase());
          x.giusta = i >= 0 ? i : lettera ? lettera[1].toLowerCase().charCodeAt(0) - 97 : -1;
        }
        if (x.giusta < 0 && x.grassetti.filter(Boolean).length === 1) x.giusta = x.grassetti.indexOf(true);
      }
    }
    // Solo le domande complete: almeno due opzioni e quella giusta segnata.
    return domande
      .map((d) => ({ domanda: String(d.domanda).slice(0, 400), opzioni: d.opzioni.slice(0, 6).map((o) => String(o).slice(0, 200)),
        giusta: d.giusta, spiegazione: String(d.spiegazione || "").slice(0, 600) }))
      .filter((d) => d.domanda && d.opzioni.length >= 2 && d.giusta >= 0 && d.giusta < d.opzioni.length)
      .slice(0, 20);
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

  function creaQuiz(domande) {
    const box = el("div", "jk-quiz");
    const testa = el("div", "jk-quiz-testa");
    const titolo = el("span", "jk-quiz-titolo");
    titolo.textContent = "Quiz";
    const conta = el("span", "jk-quiz-conta");
    testa.append(titolo, conta);
    const barra = el("div", "jk-quiz-barra");
    const pieno = el("i");
    barra.append(pieno);
    const corpo = el("div", "jk-quiz-corpo");
    corpo.setAttribute("aria-live", "polite");
    box.append(testa, barra, corpo);
    const tot = domande.length;
    let punti = 0;

    // La pagina nuova prende il posto della vecchia con una dissolvenza e la scheda cambia altezza piano.
    function cambia(pagina, prima) {
      const vecchia = corpo.firstElementChild;
      const h0 = corpo.offsetHeight;
      corpo.replaceChildren(pagina);
      if (prima || !vecchia || fermo() || !corpo.animate || !box.isConnected) return;
      const h1 = corpo.offsetHeight;
      if (Math.abs(h1 - h0) > 2) corpo.animate([{ height: `${h0}px` }, { height: `${h1}px` }], { duration: 240, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
      pagina.animate([{ opacity: 0, transform: "translateX(14px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
    }

    function mostra(i, prima) {
      const d = domande[i];
      conta.textContent = `${i + 1}/${tot}`;
      pieno.style.width = `${(i / tot) * 100}%`;
      const pagina = el("div", "jk-quiz-pagina");
      const q = el("div", "jk-quiz-domanda");
      inLinea(d.domanda, q);
      const opzioni = el("div", "jk-quiz-opzioni");
      const spiega = el("div", "jk-quiz-spiega");
      spiega.hidden = true;
      const avanti = el("button", "jk-quiz-avanti");
      avanti.append(tr("Avanti"));
      avanti.insertAdjacentHTML("beforeend", FRECCIA);
      avanti.hidden = true;
      avanti.addEventListener("click", () => (i + 1 < tot ? mostra(i + 1) : fine()));
      const bottoni = d.opzioni.map((o, k) => {
        const b = el("button", "jk-quiz-opzione");
        const lettera = el("span", "jk-quiz-lettera");
        lettera.textContent = String.fromCharCode(65 + k);
        const s = el("span", "jk-quiz-testo");
        inLinea(o, s);
        b.append(lettera, s);
        b.addEventListener("click", () => {
          if (pagina.dataset.fatto) return;
          pagina.dataset.fatto = "1";
          if (k === d.giusta) punti++;
          bottoni.forEach((x, j) => {
            x.disabled = true;
            const segno = x.querySelector(".jk-quiz-lettera");
            if (j === d.giusta) { x.classList.add("giusta"); segno.textContent = "✓"; }
            else if (j === k) { x.classList.add("sbagliata"); segno.textContent = "✕"; }
            else x.classList.add("spenta");
          });
          if (d.spiegazione) {
            inLinea(d.spiegazione, spiega);
            spiega.hidden = false;
          }
          avanti.hidden = false;
          pieno.style.width = `${((i + 1) / tot) * 100}%`;
          if (!fermo()) {
            b.animate(k === d.giusta
              ? [{ transform: "scale(1)" }, { transform: "scale(1.025)", offset: 0.4 }, { transform: "scale(1)" }]
              : [{ transform: "none" }, { transform: "translateX(-4px)", offset: 0.25 }, { transform: "translateX(4px)", offset: 0.6 }, { transform: "none" }],
            { duration: 320, easing: "ease-out" });
            for (const x of [spiega, avanti]) if (!x.hidden) x.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 220, easing: "ease-out" });
          }
          // Il tasto «Avanti» resta a vista anche se la scheda e' cresciuta sotto il bordo della chat.
          requestAnimationFrame(() => avanti.scrollIntoView?.({ block: "nearest", behavior: fermo() ? "auto" : "smooth" }));
        });
        opzioni.append(b);
        return b;
      });
      pagina.append(q, opzioni, spiega, avanti);
      cambia(pagina, prima);
    }

    function fine() {
      conta.textContent = `${tot}/${tot}`;
      pieno.style.width = "100%";
      const pagina = el("div", "jk-quiz-pagina jk-quiz-fine");
      const voto = el("div", "jk-quiz-voto");
      const fatti = el("strong");
      fatti.textContent = String(punti);
      voto.append(fatti, `/${tot}`);
      const frase = el("div", "jk-quiz-frase");
      frase.textContent = tr(giudizio(punti / tot));
      const azioni = el("div", "jk-quiz-azioni");
      const rifai = el("button", "jk-quiz-tasto");
      rifai.textContent = tr("Ricomincia");
      rifai.addEventListener("click", () => { punti = 0; mostra(0); });
      azioni.append(rifai);
      if (nelleChat()) {
        const altre = el("button", "jk-quiz-tasto principale");
        altre.textContent = tr("Altre domande");
        altre.addEventListener("click", () => {
          window.mandaRispostaRapida?.(`Ho fatto ${punti} su ${tot}. Fammi altre domande sullo stesso argomento, un po' più difficili.`, altre);
        });
        azioni.append(altre);
      }
      pagina.append(voto, frase, azioni);
      cambia(pagina);
      box.classList.toggle("perfetto", punti === tot);
    }

    mostra(0, true);
    return box;
  }

  // --- Per markdown.js e per chi mostra le risposte -----------------------------------------------------------------
  window.tipoBloccoJack = tipoBlocco;

  // Il blocco disegnato dentro la risposta; null se non va disegnato niente (il suggerimento sta nella casella).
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

  // La domanda che probabilmente farai dopo (dal blocco ```suggerimento), o "".
  window.suggerimentoDi = function (testo) {
    const b = blocchi(String(testo || "")).filter((x) => x.tipo === "suggerimento").pop();
    if (!b) return "";
    const riga = b.contenuto.split("\n").map((r) => r.trim()).find(Boolean) || "";
    return riga.replace(/^(?:[-*•+]|\d+[.)])\s+/, "").replace(/^["«“](.*)["»”]$/, "$1").replace(/\*\*|`/g, "").trim().slice(0, 160);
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
        else out += q.map((d, i) => [`${i + 1}. ${d.domanda}`, ...d.opzioni.map((o, k) => `   ${String.fromCharCode(65 + k)}) ${o}${k === d.giusta ? " ✓" : ""}`),
          ...(d.spiegazione ? [`   ${d.spiegazione}`] : [])].join("\n")).join("\n\n");
      }
    }
    return (out + t.slice(ultimo)).replace(/\n{3,}/g, "\n\n").trim();
  };

  // --- Nella chat: rispondere con un tocco, suggerimento nella casella ----------------------------------------------
  if (!nelleChat()) return;

  // Manda a Jack il testo di un pulsante, come se l'avessi scritto tu; il messaggio vola dal pulsante al suo posto.
  // false se adesso non si puo' (nessuna chat aperta, Jack Code senza sessione).
  window.mandaRispostaRapida = function (testo, da) {
    if (!testo || typeof inviaMessaggio !== "function") return false;
    if (typeof inviandoOra !== "undefined" && inviandoOra) {
      // Jack sta ancora rispondendo: il messaggio si mette in fila, come quelli scritti.
      codaMessaggi.push({ testo, files: [], chat: conversazioneAttivaId });
      aggiornaCodaMessaggio();
      return true;
    }
    if (typeof inviatoAlle !== "undefined") inviatoAlle = Date.now();
    if (typeof segnaPartenzaInvio === "function") {
      segnaPartenzaInvio();
      const r = da?.getBoundingClientRect?.();
      if (r?.width && typeof partenzaInvio !== "undefined" && partenzaInvio) partenzaInvio.casella = r;
    }
    inviaMessaggio(testo, []);
    return true;
  };

  const casella = document.getElementById("input-messaggio");
  const form = document.getElementById("form-invio");
  const chat = document.getElementById("messaggi");
  if (!casella || !form || !chat) return;
  const TOCCO = window.matchMedia?.("(pointer: coarse)").matches;
  const usa = el("button", "icona-azione");
  usa.id = "btn-suggerimento";
  usa.innerHTML = FRECCIA;
  usa.title = TOCCO ? "Scrivilo nella casella" : "Scrivilo nella casella (→)";
  usa.setAttribute("aria-label", "Scrivi il suggerimento nella casella");
  usa.addEventListener("mousedown", (e) => e.preventDefault()); // la tastiera del telefono non si chiude e riapre
  casella.after(usa);
  let suggerimento = "";
  let segnaposto = null;

  function imposta(s) {
    if (s === suggerimento) return;
    if (segnaposto === null || !suggerimento) segnaposto = casella.getAttribute("placeholder") || "";
    // Se intanto qualcun altro ha cambiato la scritta della casella (Jack Code nella sua schermata iniziale), resta la sua.
    const ancoraMia = !suggerimento || casella.placeholder === suggerimento;
    suggerimento = s;
    if (s || ancoraMia) casella.placeholder = s || segnaposto;
    form.classList.toggle("con-suggerimento", !!s);
    if (s && !fermo() && usa.animate) usa.animate([{ opacity: 0, transform: "scale(0.8)" }, { opacity: 1, transform: "none" }], { duration: 220, easing: "ease-out" });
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
    imposta(ultima?.classList.contains("jack") && !conScelta ? ultima.dataset.suggerimento || "" : "");
    // Sul telefono la casella passa su una riga sua, cosi' il suggerimento si legge intero. Resta cosi' anche dopo la
    // freccetta (niente scatti mentre si scrive), fino al prossimo messaggio; la chat che era in fondo resta in fondo.
    if (form.classList.contains("casella-larga") !== !!suggerimento) {
      const inFondo = chat.scrollHeight - chat.scrollTop - chat.clientHeight < 60;
      form.classList.toggle("casella-larga", !!suggerimento);
      if (inFondo) chat.scrollTop = chat.scrollHeight;
    }
  }

  let inAttesa = false;
  new MutationObserver(() => {
    if (inAttesa) return;
    inAttesa = true;
    queueMicrotask(() => { inAttesa = false; aggiorna(); });
  }).observe(chat, { childList: true });

  // Scrive il suggerimento nella casella, veloce come se lo scrivesse qualcuno (con «riduci movimento»: subito).
  function scrivi() {
    const s = suggerimento;
    if (!s || casella.value) return;
    imposta("");
    const fatto = () => {
      casella.value = s;
      casella.dispatchEvent(new Event("input", { bubbles: true }));
      if (!TOCCO) {
        casella.focus();
        casella.setSelectionRange(s.length, s.length);
      }
    };
    if (fermo()) return fatto();
    const inizio = performance.now();
    const durata = Math.min(420, 140 + s.length * 5);
    const passo = () => {
      if (casella.value && !s.startsWith(casella.value)) return; // intanto hai scritto tu: si lascia stare
      const p = Math.min(1, (performance.now() - inizio) / durata);
      if (p >= 1) return fatto();
      casella.value = s.slice(0, Math.max(1, Math.round(s.length * p)));
      if (typeof ridimensionaInputMessaggio === "function") ridimensionaInputMessaggio();
      let via = false;
      const avanti = () => { if (!via) { via = true; passo(); } };
      requestAnimationFrame(avanti);
      setTimeout(avanti, 40);
    };
    passo();
  }
  usa.addEventListener("click", scrivi);
  casella.addEventListener("keydown", (e) => {
    if (!suggerimento || casella.value || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
    if (e.key === "ArrowRight" || (e.key === "Tab" && !e.shiftKey)) {
      e.preventDefault();
      scrivi();
    }
  });
})();
