// Pulsanti nelle risposte di Jack (22/12/2026, Lorenzo: «dopo una risposta, se serve, un suggerimento che clicco la
// freccetta e si scrive in automatico, oppure sotto la risposta un messaggio per scegliere... anche i quiz»).
// Il modello scrive tre blocchi speciali (regole in app/formato.py, INTERATTIVI) e qui diventano:
// - ```suggerimenti  fino a tre cose che potresti chiedere dopo, sotto l'ultima risposta: ne tocchi una e parte, la
//                    matita accanto la scrive nella barra per cambiarla prima. (All'inizio era una sola, in grigio
//                    dentro la barra: Lorenzo ha dovuto chiedere come si usava, quindi non si capiva);
// - ```scelta        una domanda con le opzioni come pulsanti sotto la risposta: un tocco manda l'opzione a Jack;
// - ```quiz          una scheda che si apre a schermo pieno (static/quiz.js).
// E uno lo scrive l'app, non il modello: ```opera, la scheda di un sito, una pagina o un'app (static/opera.js).
// Solo elementi DOM con textContent (niente HTML preso dal testo). Niente parte mai da solo: serve sempre un tocco.
// Si carica subito dopo markdown.js (anche nella pagina delle chat condivise, dove le scelte restano da guardare).
(() => {
  const TIPI = {
    suggerimento: "suggerimento", suggerimenti: "suggerimento", seguito: "suggerimento",
    scelta: "scelta", scelte: "scelta", opzioni: "scelta", quiz: "quiz", questionario: "quiz", opera: "opera",
  };
  const tipoBlocco = (lingua) => TIPI[String(lingua || "").toLowerCase()] || "";
  const tr = (f) => (window.traduciTesto ? window.traduciTesto(f) : f);
  const FRECCIA = '<svg viewBox="0 0 24 24" class="jk-freccia" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
  const SEGUI = '<svg viewBox="0 0 24 24" class="jk-freccia" aria-hidden="true"><path d="M5 5v6a4 4 0 0 0 4 4h10M15 11l4 4-4 4"/></svg>';
  const MATITA = '<svg viewBox="0 0 24 24" class="jk-freccia" aria-hidden="true"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16zM13.5 6.5l4 4"/></svg>';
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

  // La scheda di un lavoro: la riempie opera.js, che arriva dopo la prima vista. Dove non c'e' (chat condivisa) resta il nome.
  function creaOpera(testo) {
    let dati = {};
    try { dati = JSON.parse(testo) || {}; } catch { return null; }
    if (!dati.id || (dati.tipo && !nelleChat())) return null; // «Vuoi che ci ragioni a fondo?»: solo a chi sta chattando
    const box = el("div", "opera"), nome = el("p", "opera-nome");
    if (dati.tipo) box.dataset.tipo = String(dati.tipo);
    nome.textContent = box.dataset.nome = String(dati.nome || "");
    box.dataset.opera = String(dati.id);
    if (!dati.tipo) box.append(nome);
    window.JackOpera?.monta(box);
    return box;
  }

  window.JackPezzi = { el, inLinea, piano, senzaGrassetto, conSegno, fermo, nelleChat, tr, RE_OPZIONE }; // per quiz.js

  // --- Per markdown.js e per chi mostra le risposte -----------------------------------------------------------------
  window.tipoBloccoJack = tipoBlocco;

  // Il blocco disegnato dentro la risposta; null se non va disegnato niente (le proposte stanno in fondo, vedi piu' sotto).
  // Se il modello l'ha scritto male, il contenuto si mostra come testo normale invece di sparire.
  window.bloccoJack = function (lingua, contenuto) {
    const tipo = tipoBlocco(lingua);
    if (tipo === "suggerimento") return null;
    if (tipo === "opera") return creaOpera(contenuto);
    if (tipo === "scelta") {
      const dati = leggiScelta(contenuto);
      if (dati) return creaScelta(dati);
    } else {
      const quiz = window.QuizJack?.crea(contenuto);
      if (quiz) return quiz;
    }
    return window.renderizzaMarkdown ? window.renderizzaMarkdown(String(contenuto)) : document.createTextNode(String(contenuto));
  };

  // Mentre la risposta arriva e il blocco non e' ancora chiuso: niente codice a meta', al massimo una riga che respira.
  window.segnapostoBloccoJack = function (lingua) {
    const tipo = tipoBlocco(lingua);
    if (tipo === "suggerimento" || tipo === "opera") return null;
    const s = el("div", "jk-preparo");
    s.textContent = tipo === "quiz" ? tr("Preparo il quiz") : tr("Preparo le opzioni");
    return s;
  };

  // Trova i blocchi speciali (anche l'ultimo non chiuso). Torna [{tipo, contenuto, da, a}].
  function blocchi(testo) {
    const out = [];
    // La domanda della scelta puo' stare sulla prima riga: «```scelta: Vuoi i dettagli?».
    const re = /^[ \t]*```[ \t]*(?:([\w-]+)[ \t]*|(scelta|scelte|opzioni)(?:[ \t]*:|[ \t])[ \t]*([^\n`]*))\n([\s\S]*?)(?:^[ \t]*```[ \t]*$|(?![\s\S]))/gim;
    let m;
    while ((m = re.exec(testo))) {
      const tipo = tipoBlocco(m[1] || m[2]);
      if (tipo) out.push({ tipo, contenuto: (m[3] ? m[3] + "\n" : "") + m[4], da: m.index, a: m.index + m[0].length });
      if (m[0].length === 0) re.lastIndex++;
    }
    return out;
  }

  // «Vuoi che stampi l'avviso?» e' una domanda di Jack: premuta partiva come se la facesse l'utente. Diventa «Stampa l'avviso» (1/1/2027).
  // Solo i verbi sicuri; quello che non si sa girare resta com'e'. [comando, comando prima di «mi»]
  const COMANDI = {
    faccia: ["fai", "fam"], dica: ["di'", "dim"], dia: ["dai", "dam"], scriva: ["scrivi"], legga: ["leggi"], aggiunga: ["aggiungi"], metta: ["metti"], apra: ["apri"],
    traduca: ["traduci"], tolga: ["togli"], riassuma: ["riassumi"], divida: ["dividi"], corregga: ["correggi"], chieda: ["chiedi"], chiuda: ["chiudi"], converta: ["converti"],
    unisca: ["unisci"], costruisca: ["costruisci"], inserisca: ["inserisci"], suggerisca: ["suggerisci"], proponga: ["proponi"], descriva: ["descrivi"], risolva: ["risolvi"],
    copi: ["copia"], cambi: ["cambia"], archivi: ["archivia"], evidenzi: ["evidenzia"], studi: ["studia"], sviluppi: ["sviluppa"],
  };
  const comando = (v) => COMANDI[v] || (/[^aeiou]i$|ii$/.test(v) && v.length > 4
    ? [v.replace(/([cg])hi$/, "$1a").replace(/(sc|c|g|gl)i$/, "$1ia").replace(/ii$/, "ia").replace(/([^aeiou])i$/, "$1a")] : null);
  function giraDomanda(t) {
    const m = /^(?:Vuoi|Vorresti|Preferisci) (che (?:io )?)?(.+?)\s*\?$/i.exec(t);
    if (!m || /[?.!]/.test(m[2])) return t;
    const mio = (s) => s.replace(/\b(tu)(o|a|oi|e)\b/gi, (_, x, f) => (x[0] === "T" ? "M" : "m") + ({ o: "io", a: "ia", oi: "iei", e: "ie" })[f.toLowerCase()]);
    let fuori = "";
    if (!m[1]) {
      if (/\b(?:ti|te|\w{2,}(?:arti|erti|irti))\b/i.test(m[2])) return t;
      fuori = "Vorrei " + mio(m[2]);
    } else {
      const p = /^(?:(ti|te|lo|la|li|le) )?(?:(lo|la|li|le|ne) )?([a-zàèéìòù]+)(?= |$)(.*)$/i.exec(m[2]);
      const c = p && !/^(?:[A-ZÀ-Ý]|(?:altri|questi|quelli|tutti|molti|domani|entrambi)$)/.test(p[3]) && !/ e (?:poi |anche )?[a-zà-ù]+[ia](?= |$)/.test(p[4]) && comando(p[3]);
      if (!c || (p[2] && !/^te$/i.test(p[1] || "")) || /\b(?:ti|te)\b/i.test(p[4])) return t;
      const chi = (p[1] || "").toLowerCase();
      const coda = chi === "ti" ? "mi" : chi === "te" ? (p[2] ? `me${p[2].toLowerCase()}` : "") : chi;
      if (chi === "te" && !coda) return t;
      if (coda && c[1] && !/^m/.test(coda)) c[1] === "fam" ? (fuori = `fal${coda}`) : (fuori = "");
      else fuori = (coda ? (c[1] || c[0]) : c[0]) + coda;
      if (!fuori) return t;
      fuori += mio(p[4]);
    }
    return fuori[0].toUpperCase() + fuori.slice(1);
  }

  // Le cose che potresti chiedere dopo (dal blocco ```suggerimenti): al massimo tre, senza doppioni.
  window.proposteDi = function (testo) {
    const b = blocchi(String(testo || "")).filter((x) => x.tipo === "suggerimento").pop();
    if (!b) return [];
    const righe = b.contenuto.split("\n").map((r) => r.trim().replace(/^(?:[-*•+]|\d+[.)])\s+/, "").replace(/^["«“](.*)["»”]$/, "$1").replace(/\*\*|`/g, "").trim()).map(giraDomanda);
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
        out += window.QuizJack?.testo(b.contenuto, aVoce) ?? "";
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
    if (typeof segnaPartenzaInvio === "function") segnaPartenzaInvio(da); // il testo vola via dal pulsante toccato
    togliProposte();
    inviaMessaggio(testo, []);
    return true;
  };

  const casella = document.getElementById("input-messaggio");
  const form = document.getElementById("form-invio");
  const chat = document.getElementById("messaggi");
  if (!casella || !form || !chat) return;

  // Le proposte sotto l'ultima risposta: righe da toccare. Il testo parte subito; la matita lo scrive nella barra.
  // Quando mandi un messaggio escono sfumando (una copia, sopra la pagina): quella toccata lascia il testo al volo.
  function togliProposte(toccata) {
    for (const box of chat.querySelectorAll(".jk-proposte")) {
      const r = box.getBoundingClientRect();
      if (!fermo() && box.animate && r.height && r.top < innerHeight && r.bottom > 0) {
        const copia = box.cloneNode(true);
        copia.style.cssText = `position:fixed;left:${r.left}px;top:${r.top}px;width:${r.width}px;margin:0;z-index:4;pointer-events:none`;
        const righe = [...box.children];
        document.body.append(copia);
        let ultima = null;
        [...copia.children].forEach((x, i) => {
          if (righe[i].contains(toccata)) x.querySelector(".jk-proposta-testo").style.visibility = "hidden";
          ultima = x.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(10px)" }],
            { duration: 200, delay: 30 * (righe.length - 1 - i), easing: "ease-in", fill: "both" });
        });
        const via = () => copia.remove();
        if (ultima) setTimeout(via, 200 + 30 * righe.length); else via();
      }
      box.remove();
    }
  }
  window.togliProposteJack = togliProposte; // chat-invio.js, appena prima di far partire un messaggio

  function creaProposte(elenco) {
    const box = el("div", "jk-proposte");
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", tr("Puoi chiedere anche"));
    elenco.forEach((s, i) => {
      const riga = el("div", "jk-proposta");
      const manda = el("button", "jk-proposta-manda");
      manda.insertAdjacentHTML("beforeend", SEGUI);
      const testo = el("span", "jk-proposta-testo");
      testo.textContent = s;
      manda.append(testo);
      manda.addEventListener("click", () => window.mandaRispostaRapida(s, manda));
      const scrivi = el("button", "jk-proposta-scrivi");
      scrivi.insertAdjacentHTML("beforeend", MATITA);
      scrivi.dataset.tip = tr("Cambiala prima di mandarla");
      scrivi.setAttribute("aria-label", `${tr("Cambiala prima di mandarla")}: ${s}`);
      scrivi.addEventListener("click", () => scriviNellaBarra(s));
      riga.append(manda, scrivi);
      box.append(riga);
      if (!fermo() && riga.animate) riga.animate([{ opacity: 0, transform: "translateY(14px)" }, { opacity: 1, transform: "none" }],
        { duration: 420, delay: 120 + 70 * i, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)", fill: "backwards" });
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
    // Le schede «scegli» delle risposte gia' superate si chiudono, con l'opzione che avevi scelto segnata. Non quelle che
    // Jack chiede mentre lavora (attese.js): sotto c'e' «Sto pensando», e si chiudono quando rispondi.
    for (const box of chat.querySelectorAll(".jk-scelta:not(.chiusa):not(.jk-attesa)")) {
      const riga = box.closest(".riga");
      if (riga === ultima) continue;
      box.classList.add("chiusa");
      let dopo = riga?.nextElementSibling;
      while (dopo && !dopo.classList.contains("utente")) dopo = dopo.nextElementSibling;
      const detto = (dopo?.dataset.testo ?? "").trim().toLowerCase();
      for (const b of box.querySelectorAll(".jk-opzione")) if (detto && b.dataset.valore.toLowerCase() === detto) b.classList.add("scelto");
    }
    for (const box of chat.querySelectorAll(".opera.invito")) if (box.closest(".riga") !== ultima) box.remove(); // la chat e' andata avanti
    const conScelta = ultima?.querySelector(".jk-scelta:not(.chiusa)");
    const elenco = ultima?.classList.contains("jack") && !conScelta ? ultima._proposte || [] : [];
    const gia = ultima?.querySelector(".jk-proposte");
    if (gia && elenco.length) return;
    togliProposte();
    if (!elenco.length) return;
    ultima.querySelector(".msg")?.append(creaProposte(elenco));
    // Se eri in fondo alla chat ci resti, con le proposte a vista; se stavi rileggendo piu' su non ti sposta.
    if (typeof Fondo !== "undefined") Fondo.accompagna();
  }
  window.mostraProposteJack = aggiorna; // la risposta appena finita, che non aggiunge righe alla chat (chat-invio.js)

  let inAttesa = false;
  new MutationObserver(() => {
    if (inAttesa) return;
    inAttesa = true;
    queueMicrotask(() => { inAttesa = false; aggiorna(); });
  }).observe(chat, { childList: true });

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
