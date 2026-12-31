// Mostra le risposte di Jack con una formattazione leggibile (titoli, elenchi, grassetto,
// codice con tasto "Copia", tabelle, link). Costruisce solo elementi DOM con textContent,
// mai HTML preso dal testo: niente rischio di codice iniettato.

(function () {
  const LETTERE = "A-Za-z0-9\\u00C0-\\u024F"; // lettere e cifre (anche accentate) che fanno parte di una parola
  const RE_INLINE = new RegExp(
    [
      "(`[^`\\n]+`)", // 1: codice
      "(\\*\\*[^*\\n]+?\\*\\*)", // 2: grassetto
      // 3: corsivo. Senza «(?<!...)»: Safari prima di iOS 16.4 non lo conosce e non caricava tutto il file.
      "(\\*(?!\\s)[^*\\n]*?[^*\\s\\n]\\*)",
      "(\\[[^\\]\\n]+\\]\\((?:https?:\\/\\/|\\/(?![\\/\\\\]))[^)\\s]+\\))", // 4: link [testo](url o /pagina di Jack)
      "(https?:\\/\\/[^\\s<>()]+[^\\s<>().,;:!?'\"])", // 5: indirizzo nudo
      // 6: corsivo con i trattini bassi (_così_). Solo a inizio e fine parola: nomi_come_questo restano
      // come sono. Il «prima» non si guarda con «(?<!...)» (vecchi iPhone) ma nel ciclo qui sotto.
      `(_(?![\\s_])[^_\\n]*?[^_\\s]_(?![${LETTERE}_]))`,
      "(~~(?![\\s~])[^~\\n]*?[^~\\s]~~)", // 7: barrato (~~così~~)
    ].join("|"),
    "g"
  );

  // Le scritte dei pulsanti dentro un messaggio: il traduttore della pagina (static/lingua.js) salta tutto cio'
  // che sta nei messaggi, quindi qui si traducono a mano (in italiano restano come sono).
  const tr = (frase) => (window.traduciTesto ? window.traduciTesto(frase) : frase);

  // Un link a una pagina di Jack non deve poter «fare» qualcosa al posto tuo: niente uscita dall'account e
  // niente indirizzi che scrivono a Jack o fanno partire una chiamata (una pagina web letta da Jack potrebbe
  // fargli scrivere un link cosi'). Vale anche se l'indirizzo di Jack e' scritto per intero (https://...).
  // - VIETATI: il primo pezzo degli indirizzi che non sono pagine da leggere (uscita, API, accessi, conferme).
  // - PAGINE_APP: le pagine dell'app guardano i parametri quando si aprono (?scrivi, ?chiamata, ?testo, i ritorni
  //   dai pagamenti...): da una risposta si aprono solo «pulite», o su una chat precisa (?c=...).
  const VIETATI = new Set(["logout", "api", "auth", "alexa", "connettori", "conferma", "reset-password"]);
  const PAGINE_APP = new Set(["/chat", "/code", "/team"]);
  function linkSicuro(url) {
    try {
      const u = new URL(url, location.href);
      if (u.hostname !== location.hostname) return !url.startsWith("/"); // un altro sito: scheda nuova, come sempre
      const percorso = decodeURIComponent(u.pathname).toLowerCase().replace(/\/+$/, "");
      if (VIETATI.has(percorso.split("/")[1] || "")) return false;
      const parametri = [...u.searchParams.keys()].map((k) => k.toLowerCase());
      if (PAGINE_APP.has(percorso)) return parametri.every((k) => k === "c");
      return !parametri.some((k) => k === "scrivi" || k === "chiamata");
    } catch {
      return false;
    }
  }

  function creaLink(testo, url) {
    if (!linkSicuro(url)) return document.createTextNode(testo); // resta testo semplice, non si puo' premere
    const a = document.createElement("a");
    a.href = url;
    if (url.startsWith("/")) {
      a.className = "link-interno"; // pagina di Jack: si apre qui, come un pulsante
    } else {
      a.target = "_blank";
      a.rel = "noopener noreferrer";
    }
    a.textContent = testo;
    if (/^[\w-]+(?:\.[\w-]+)+$/.test(testo) && url.includes(`://${testo}`) | url.includes(`://www.${testo}`)) a.classList.add("link-fonte");
    if (url.startsWith("/media/")) { // un file si salva, col suo nome e la sua estensione: senza, il telefono non sa con che cosa aprirlo
      const est = /\.([a-z0-9]{1,5})(?:\?|$)/.exec(url)?.[1] || "";
      const nome = testo.replace(/[^\p{L}\p{N} .,'’&+_-]/gu, "").trim() || "file";
      a.download = !est || nome.toLowerCase().endsWith("." + est) ? nome : `${nome}.${est}`;
      if (!url.includes("?")) a.href = `${url}?come=${encodeURIComponent(a.download)}`;
    }
    return a;
  }

  // «2,45 €», «65 km/h», «€ 20»: il numero e la sua unita' non si separano andando a capo. (Chi seleziona e copia ritrova lo spazio
  // normale: lo rimette il browser.)
  const RE_UNITA = /(\d) (?=(?:[€$£¥%‰]|°[CF]?|(?:k?m\/h|[kcm]?m[²³]?|[kmh]?g|[cmd]?l|[kM]?Wh?|[KMGT]B|[kMG]?Hz|kcal|min|h|s|euro|EUR)(?![\p{L}\p{N}'’])))/gu;
  const unito = (testo) => testo.replace(RE_UNITA, "$1\u00a0").replace(/([€$£]) (?=\d)/g, "$1\u00a0");
  // «prima»: la lettera che c'e' gia' davanti (il numero puo' essere in grassetto, o gia' a schermo).
  window.numeriUniti = (testo, prima = "") => (prima ? unito(prima.slice(-1) + testo).slice(1) : unito(testo));

  function inline(testo, genitore) {
    let ultimo = 0;
    const scritta = (pezzo) => genitore.appendChild(document.createTextNode(window.numeriUniti(pezzo, genitore.lastChild?.textContent)));
    // Una copia a ogni chiamata: grassetto e corsivo richiamano inline() e un'unica
    // espressione condivisa perderebbe il punto in cui era arrivata (ciclo infinito).
    const re = new RegExp(RE_INLINE.source, "g");
    let m;
    const parola = new RegExp(`[${LETTERE}_]`);
    while ((m = re.exec(testo)) !== null) {
      // _corsivo_ attaccato a una parola (nome_di_variabile): non e' corsivo, si va avanti di un carattere.
      if (m[6] && m.index > 0 && parola.test(testo[m.index - 1])) {
        re.lastIndex = m.index + 1;
        continue;
      }
      if (m.index > ultimo) scritta(testo.slice(ultimo, m.index));
      const [tutto] = m;
      if (m[1]) {
        const c = document.createElement("code");
        c.textContent = tutto.slice(1, -1);
        genitore.appendChild(c);
      } else if (m[2]) {
        const b = document.createElement("strong");
        inline(tutto.slice(2, -2), b);
        genitore.appendChild(b);
      } else if (m[3]) {
        const e = document.createElement("em");
        inline(tutto.slice(1, -1), e);
        genitore.appendChild(e);
      } else if (m[6]) {
        const e = document.createElement("em");
        inline(tutto.slice(1, -1), e);
        genitore.appendChild(e);
      } else if (m[7]) {
        const d = document.createElement("del");
        inline(tutto.slice(2, -2), d);
        genitore.appendChild(d);
      } else if (m[4]) {
        const parti = /^\[([^\]]+)\]\((.+)\)$/.exec(tutto);
        genitore.appendChild(creaLink(parti[1], parti[2]));
      } else {
        genitore.appendChild(creaLink(tutto, tutto));
      }
      ultimo = m.index + tutto.length;
    }
    if (ultimo < testo.length) scritta(testo.slice(ultimo));
  }

  window.markdownInLinea = inline; // grassetti e corsivi dentro quiz e scelte (interattivi.js)

  function copiaTesto(testo) {
    // Un colpetto sotto il dito, come nelle app del telefono: «preso». (Chi non vibra non fa niente.)
    if (window.matchMedia?.("(pointer: coarse)").matches) try { navigator.vibrate?.(9); } catch { /* vietato qui */ }
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(testo).catch(() => copiaDiRiserva(testo));
    }
    return Promise.resolve(copiaDiRiserva(testo));
  }
  // Un tasto con la scritta: si accende per un attimo mentre dice «Copiato».
  function segnaTasto(btn, scritta, ms = 1800) {
    btn.textContent = scritta;
    btn.classList.add("copiato");
    clearTimeout(btn._copiato);
    btn._copiato = setTimeout(() => btn.classList.remove("copiato"), ms);
  }
  function copiaDiRiserva(testo) {
    const t = document.createElement("textarea");
    t.value = testo;
    t.style.position = "fixed";
    t.style.opacity = "0";
    document.body.appendChild(t);
    t.select();
    try {
      document.execCommand("copy");
    } finally {
      t.remove();
    }
  }

  // Un link da solo sulla sua riga (es. invito di un account): riquadro con Copia e Condividi.
  function bloccoLink(url) {
    const box = document.createElement("div");
    box.className = "md-link-box";
    const testo = document.createElement("div");
    testo.className = "md-link-box-url";
    testo.appendChild(creaLink(url, url));
    const azioni = document.createElement("div");
    azioni.className = "md-link-box-azioni";
    const copia = document.createElement("button");
    copia.type = "button";
    copia.className = "md-link-box-btn primario";
    copia.textContent = tr("Copia link");
    copia.addEventListener("click", async () => {
      await copiaTesto(url);
      copia.textContent = tr("Copiato ✓");
      segnaTasto(copia, copia.textContent);
      setTimeout(() => (copia.textContent = tr("Copia link")), 1800);
    });
    azioni.appendChild(copia);
    if (navigator.share) {
      const condividi = document.createElement("button");
      condividi.type = "button";
      condividi.className = "md-link-box-btn";
      condividi.textContent = tr("Condividi");
      condividi.addEventListener("click", () => navigator.share({ url }).catch(() => {}));
      azioni.appendChild(condividi);
    }
    box.append(testo, azioni);
    return box;
  }

  // Colori del codice: commenti, testi, numeri e parole chiave. Solo nodi di testo, niente HTML.
  const PAROLE = "and|as|assert|async|await|break|case|catch|class|const|continue|def|del|do|elif|else|except|export|extends|false|False|finally|fn|for|from|func|function|if|import|in|is|lambda|let|new|None|not|null|or|pass|public|private|raise|return|static|struct|switch|then|this|throw|true|True|try|type|undefined|var|void|while|with|yield";
  const COMMENTI = [
    [/^(py|python|sh|bash|shell|powershell|ps1|yaml|yml|toml|ruby|rb)$/, "#.*"],
    [/^(js|javascript|jsx|ts|tsx|typescript|java|c|cpp|c\+\+|cs|csharp|go|rust|rs|php|json|css|kotlin|swift)$/, "\\/\\/.*|\\/\\*[\\s\\S]*?\\*\\/"],
    [/^sql$/, "--.*"],
  ];

  function colora(c, linguaggio, codice) {
    const lingua = (linguaggio || "").toLowerCase();
    const commento = COMMENTI.find(([re]) => re.test(lingua))?.[1];
    // Blocchi enormi restano senza colori: la chat deve restare fluida.
    if (!commento || codice.length > 20000) {
      c.textContent = codice;
      return;
    }
    const testi = "\"\"\"[\\s\\S]*?\"\"\"|'''[\\s\\S]*?'''|\"(?:\\\\.|[^\"\\\\\\n])*\"|'(?:\\\\.|[^'\\\\\\n])*'|`(?:\\\\.|[^`\\\\])*`";
    const re = new RegExp(`(${commento})|(${testi})|(\\b\\d+(?:\\.\\d+)?\\b)|(\\b(?:${PAROLE})\\b)`, lingua === "sql" ? "gi" : "g");
    let ultimo = 0;
    let m;
    while ((m = re.exec(codice))) {
      c.append(codice.slice(ultimo, m.index));
      const pezzo = document.createElement("span");
      pezzo.className = m[1] ? "tk-c" : m[2] ? "tk-s" : m[3] ? "tk-n" : "tk-k";
      pezzo.textContent = m[0];
      c.append(pezzo);
      ultimo = re.lastIndex;
    }
    c.append(codice.slice(ultimo));
  }
  window.coloraCodice = colora; // le righe di codice gia' finite mentre il blocco arriva (chat-invio.js)

  // Il codice vero tiene le righe intere e si scorre di lato: spezzate a meta' non si leggono (rientri persi, nomi
  // tagliati). Un testo da copiare (messaggi, email, blocchi senza linguaggio) invece va a capo come sempre.
  // Lo usa anche chat-invio.js mentre il blocco arriva, cosi' alla fine non cambia forma.
  // Un testo pronto (mail, messaggi, traduzioni: ```testo) si legge come una lettera, non come codice.
  const daCopiare = (linguaggio) => /^testo$/i.test(linguaggio || "");
  window.classeBlocco = (linguaggio) => (window.codiceSiScorre(linguaggio) ? " scorre" : daCopiare(linguaggio) ? " da-copiare" : "");
  window.nomeBlocco = (linguaggio) => (daCopiare(linguaggio) ? tr("Testo") : linguaggio || tr("Codice").toLowerCase()); // in italiano «codice», come prima
  window.codiceSiScorre = (linguaggio) => !!linguaggio && !/^(text|txt|testo|plain|plaintext|markdown|md|email|mail)$/i.test(linguaggio);

  const RE_MAIL = /^(?:A: *([^\n]*)\n)?(?:Cc: *([^\n]*)\n)?Oggetto: *([^\n]+)\n+([\s\S]+)$/i;

  function bloccoCodice(linguaggio, codice) {
    // Una mail pronta («A: …», «Oggetto: …»): si apre gia' compilata nella posta di chi legge, e la manda lui. Le AI la segnano in piu' modi.
    const mail = /^(?:|testo|text|txt|e?-?mail)$/i.test(linguaggio || "") && RE_MAIL.exec(codice.trim());
    if (mail) linguaggio = "testo";
    const box = document.createElement("div");
    box.className = "blocco-codice" + window.classeBlocco(linguaggio);
    const testa = document.createElement("div");
    testa.className = "blocco-codice-testa";
    const lingua = document.createElement("span");
    lingua.textContent = window.nomeBlocco(linguaggio);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn-copia-codice";
    btn.textContent = tr("Copia");
    btn.addEventListener("click", async () => {
      await copiaTesto(codice);
      // «Copiato!» non e' nel dizionario delle lingue: fuori dall'italiano si usa «Copiato ✓», che c'e'.
      btn.textContent = (window.LINGUA_APP || "it") === "it" ? "Copiato!" : tr("Copiato ✓");
      segnaTasto(btn, btn.textContent);
      setTimeout(() => (btn.textContent = tr("Copia")), 1800);
    });
    testa.append(lingua);
    // Codice lungo: si apre nella lavagna accanto alla chat (static/lavagna.js), per cambiarlo e scaricarlo.
    if (codice.split("\n").length >= 6) {
      const lav = document.createElement("button");
      lav.type = "button";
      lav.className = "btn-copia-codice btn-lavagna";
      lav.textContent = tr("Lavagna");
      // In italiano la spiegazione lunga; nelle altre lingue quella corta, che il dizionario conosce gia'.
      lav.title = (window.LINGUA_APP || "it") === "it" ? "Apri nella lavagna: modificalo, chiedi a Jack di cambiarne un pezzo, scaricalo" : tr("Apri nella lavagna");
      lav.addEventListener("click", () => window.apriLavagna?.({ testo: codice, codice: !daCopiare(linguaggio), linguaggio }));
      testa.append(lav);
    }
    if (mail) {
      const apri = document.createElement("button");
      apri.type = "button";
      apri.className = "btn-copia-codice btn-apri-posta";
      apri.textContent = tr("Apri nella posta");
      const indirizzi = (t) => (String(t || "").match(/[^\s<>,;:"«»()[\]]+@[^\s<>,;:"«»()[\]]+\.[^\s<>,;:"«»()[\]]+/g) || []).map((x) => encodeURIComponent(x).replace("%40", "@")).join(",");
      apri.addEventListener("click", () => {
        const cc = indirizzi(mail[2]);
        const base = `mailto:${indirizzi(mail[1])}?subject=${encodeURIComponent(mail[3].trim())}${cc ? `&cc=${cc}` : ""}`;
        const testo = encodeURIComponent(mail[4].trim().replace(/\r?\n/g, "\r\n"));
        const lunga = base.length + testo.length > 1900; // Windows taglia gli indirizzi lunghi: allora il testo si incolla
        if (lunga) {
          copiaTesto(mail[4].trim());
          segnaTasto(apri, tr("Copiato ✓"));
          setTimeout(() => (apri.textContent = tr("Apri nella posta")), 2500);
        }
        location.href = lunga ? base : `${base}&body=${testo}`;
      });
      testa.append(apri);
    }
    testa.append(btn);
    const pre = document.createElement("pre");
    const c = document.createElement("code");
    colora(c, linguaggio, codice);
    pre.appendChild(c);
    box.append(testa, pre);
    return box;
  }

  const RE_ELENCO = /^\s*([-*+]|\d+[.)])\s+(.*)$/;
  const RE_TITOLO = /^(#{1,6})\s+(.*)$/;
  const RE_TABELLA_SEP = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;

  function celle(riga) {
    return riga.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
  }

  // Le colonne di soli numeri (prezzi, percentuali, misure) si allineano a destra e non vanno mai a capo: sul telefono
  // «2.600 €» finiva spezzato su due righe. Con quattro colonne o piu' la tabella si scorre di lato e la prima resta ferma.
  const RE_CIFRA = /^(?:circa\s+)?[~≈<>≤≥+\-−–]?\s*(?:€|\$|£|¥|eur|usd|chf)?\s*\d[\d.,'\u2019\s]*(?:\s*[-–/x×]\s*(?:€|\$|£)?\s*\d[\d.,]*)?\s*(?:€|\$|£|¥|%|‰|°[cf]?|eur|usd|chf|[a-zµ]{1,4}[²³]?(?:\/[a-z]{1,6}[²³]?)?)?$/i;
  function curaTabella(tab, scroll) {
    const righe = [...tab.rows];
    const colonne = Math.max(0, ...righe.map((r) => r.cells.length));
    if (colonne >= 4) scroll.classList.add("larga");
    for (let c = 1; c < colonne; c++) { // la prima colonna dice di cosa si parla: resta a sinistra
      const testi = righe.slice(1).map((r) => r.cells[c]?.textContent.trim() || "").filter((t) => t && !/^[-–—]$/.test(t));
      if (testi.length && testi.every((t) => t.length <= 18 && RE_CIFRA.test(t))) for (const r of righe) r.cells[c]?.classList.add("num");
    }
  }

  function inizioBlocco(riga, prossima) {
    return (
      /^```/.test(riga) ||
      RE_TITOLO.test(riga) ||
      RE_ELENCO.test(riga) ||
      /^>\s?/.test(riga) ||
      /^\s*(-{3,}|\*{3,})\s*$/.test(riga) ||
      (riga.includes("|") && prossima !== undefined && RE_TABELLA_SEP.test(prossima) && prossima.includes("-"))
    );
  }

  // Quanto e' rientrata una riga (una tabulazione vale 4 spazi).
  const rientro = (riga) => /^[ \t]*/.exec(riga)[0].replace(/\t/g, "    ").length;
  const MAX_LIVELLI = 5; // elenchi uno dentro l'altro: oltre, i sotto-punti restano allo stesso livello

  // Un elenco a partire dalla riga «da». Le voci rientrate di almeno due spazi rispetto alle sue diventano un
  // elenco dentro l'ultima voce (i sotto-punti): prima il rientro si ignorava e finivano tutte allo stesso
  // livello. Torna [elemento, numero della prima riga dopo l'elenco].
  function leggiElenco(righe, da, livello) {
    const primo = RE_ELENCO.exec(righe[da]);
    const numerato = /\d/.test(primo[1]);
    const base = rientro(righe[da]);
    const lista = document.createElement(numerato ? "ol" : "ul");
    if (numerato) {
      const partenza = parseInt(primo[1], 10);
      if (partenza > 1) lista.start = partenza;
    }
    let i = da;
    let ultima = null;
    while (i < righe.length) {
      const m = RE_ELENCO.exec(righe[i]);
      if (!m) break;
      const r = rientro(righe[i]);
      if (ultima && r >= base + 2 && livello < MAX_LIVELLI) {
        const [sotto, dopo] = leggiElenco(righe, i, livello + 1);
        sotto.style.margin = "0.25em 0 0"; // dentro una voce: senza lo spazio che un elenco lascia sotto di se'
        ultima.appendChild(sotto);
        i = dopo;
        continue;
      }
      if (livello > 0 && r < base) break; // meno rientrata: e' una voce di un elenco piu' esterno
      if (/\d/.test(m[1]) !== numerato) break;
      ultima = document.createElement("li");
      inline(m[2], ultima);
      lista.appendChild(ultima);
      i++;
    }
    return [lista, i];
  }

  // Trasforma il testo in un frammento DOM.
  window.copiaNegliAppunti = copiaTesto;
  window.renderizzaMarkdown = function (testo) {
    const frammento = document.createDocumentFragment();
    const righe = testo.replace(/\r\n?/g, "\n").split("\n");
    let i = 0;
    while (i < righe.length) {
      const riga = righe[i];
      if (!riga.trim()) {
        i++;
        continue;
      }
      // blocco di codice
      const fence = /^```\s*([\w+#.-]*)\s*$/.exec(riga.trim());
      if (fence) {
        const codice = [];
        i++;
        while (i < righe.length && !/^```\s*$/.test(righe[i].trim())) codice.push(righe[i++]);
        i++; // salta la chiusura (se manca, il blocco finisce col testo)
        // Suggerimento, scelta e quiz: pulsanti da toccare invece di codice (interattivi.js).
        if (window.tipoBloccoJack?.(fence[1])) {
          const blocco = window.bloccoJack(fence[1], codice.join("\n"));
          if (blocco) frammento.appendChild(blocco);
          continue;
        }
        frammento.appendChild(bloccoCodice(fence[1], codice.join("\n")));
        continue;
      }
      // titolo
      const titolo = RE_TITOLO.exec(riga);
      if (titolo) {
        const h = document.createElement("div");
        h.className = "md-titolo md-titolo-" + Math.min(titolo[1].length, 4); // quinto e sesto livello: come il quarto
        inline(titolo[2], h);
        frammento.appendChild(h);
        i++;
        continue;
      }
      if (/^\s*(-{3,}|\*{3,})\s*$/.test(riga)) {
        frammento.appendChild(document.createElement("hr"));
        i++;
        continue;
      }
      // tabella
      if (riga.includes("|") && i + 1 < righe.length && RE_TABELLA_SEP.test(righe[i + 1]) && righe[i + 1].includes("-")) {
        const tab = document.createElement("table");
        const thead = document.createElement("thead");
        const trh = document.createElement("tr");
        celle(riga).forEach((c) => {
          const th = document.createElement("th");
          inline(c, th);
          trh.appendChild(th);
        });
        thead.appendChild(trh);
        tab.appendChild(thead);
        const tbody = document.createElement("tbody");
        i += 2;
        while (i < righe.length && righe[i].includes("|") && righe[i].trim()) {
          const tr = document.createElement("tr");
          celle(righe[i]).forEach((c) => {
            const td = document.createElement("td");
            inline(c, td);
            tr.appendChild(td);
          });
          tbody.appendChild(tr);
          i++;
        }
        tab.appendChild(tbody);
        const scroll = document.createElement("div");
        scroll.className = "md-tabella";
        scroll.appendChild(tab);
        curaTabella(tab, scroll);
        frammento.appendChild(scroll);
        continue;
      }
      // citazione
      if (/^>\s?/.test(riga)) {
        const q = document.createElement("blockquote");
        const parti = [];
        while (i < righe.length && /^>\s?/.test(righe[i])) parti.push(righe[i++].replace(/^>\s?/, ""));
        inline(parti.join("\n"), q);
        frammento.appendChild(q);
        continue;
      }
      // elenco (con i sotto-punti rientrati)
      if (RE_ELENCO.test(riga)) {
        const [lista, dopo] = leggiElenco(righe, i, 0);
        frammento.appendChild(lista);
        i = dopo;
        continue;
      }
      // paragrafo (righe consecutive, a capo mantenuti)
      const para = [];
      while (i < righe.length && righe[i].trim() && !inizioBlocco(righe[i], righe[i + 1])) para.push(righe[i++]);
      if (!para.length) para.push(righe[i++]);
      const soloLink = para.length === 1 && /^\s*<?(https?:\/\/[^\s<>]+?)>?[.,;]?\s*$/.exec(para[0]);
      if (soloLink) {
        frammento.appendChild(bloccoLink(soloLink[1]));
        continue;
      }
      const p = document.createElement("p");
      para.forEach((r, k) => {
        if (k > 0) p.appendChild(document.createElement("br"));
        inline(r, p);
      });
      frammento.appendChild(p);
    }
    return frammento;
  };

  // Lo stesso aspetto con ogni modello AI. Ognuno ha le sue abitudini: titoli con # o con ###, titoli finti in
  // grassetto su una riga da soli, elenchi con • o *, righe --- tra una parte e l'altra, emoji davanti ai titoli,
  // «Certo!» all'inizio, «Fammi sapere!» alla fine, formule LaTeX, dieci grassetti di fila. Qui diventano tutte uguali
  // prima di disegnare. Le stesse regole le applica il server alla risposta finita (formato.uniforma): chi cambia una
  // riga qui la cambia anche li' (tests/test_forma_uguale.py le confronta).
  // Il codice resta com'e'. Ogni riga dipende solo da quelle prima: mentre la risposta arriva, quello che e' gia' a
  // schermo non cambia. Le poche cose che si capiscono dopo (un «Certo!», una frase di chiusura) aspettano a comparire.
  let RE_EMOJI_INIZIO = null;
  try {
    RE_EMOJI_INIZIO = new RegExp("^(?:(?:\\p{Extended_Pictographic}|\\p{Regional_Indicator})(?:\\uFE0F|\\u200D|\\p{Extended_Pictographic}|\\p{Emoji_Modifier}|\\p{Regional_Indicator})*)+\\s*", "u");
  } catch { /* browser molto vecchio: le emoji restano */ }
  const senzaEmoji = (t) => (RE_EMOJI_INIZIO ? t.replace(RE_EMOJI_INIZIO, "") : t);
  const SEGNI = /^[✅❌✔✖☑⚠⭐]/; // questi dicono qualcosa (fatto, no, attenzione): restano
  const RE_SEPARATORE = /^\s*(?:([-*])(\s*\1){2,}|_(?:\s*_){2,8})\s*$/; // dieci «_» o piu' sono una riga su cui scrivere
  const RE_GRASSETTO_BASSO = /(^|[^_])__([^\s_](?:[^\n]*?[^\s_])?)__(?!_)/g;
  const RE_TITOLO_FINTO = /^(?:\*\*([^*\n]{2,70}?)\*\*|__([^_\n]{2,70}?)__):?\s*$/;
  const RE_VOCE = /^(\s*(?:-|\d+\.)\s+)(.*)$/;
  const RE_BLOCCO = /^\s*```\s*([\w+#.-]*)\s*$/;
  const RE_PROSA = /^(?:[A-ZÀ-Þ«"“'].*?(?:\s+\S+){3}|[^\s#/]\S*(?:\s+\S+){7})/; // una frase: comincia maiuscola, o e' lunga
  const LINGUE_TESTO = /^(?:testo|text|txt|plain|plaintext|markdown|md|email|e-mail|mail|messaggio|lettera)$/i;
  // I blocchi che l'app disegna da se' (interattivi.js). Qualche AI ne scrive il nome nella riga sotto, o lo storpia: al loro
  // posto in fondo alla risposta restava un riquadro di codice con scritto «suggerimenti».
  const NOMI_BLOCCHI = new Map([["suggerimenti", "suggerimenti"], ["suggerimento", "suggerimenti"], ["suggestioni", "suggerimenti"], ["suggestione", "suggerimenti"],
    ["suggestions", "suggerimenti"], ["seguito", "suggerimenti"], ["scelta", "scelta"], ["scelte", "scelta"], ["opzioni", "scelta"], ["quiz", "quiz"], ["questionario", "quiz"],
    ["testo", "testo"]]);
  // «Ti servono i biglietti? ```scelta: Vuoi prenotarne uno?», «- No, va bene così```»: aperto o chiuso a meta' riga. Lo stesso in app/formato.py (pulsanti_a_capo).
  const RE_PULSANTI_A_META = /^([ \t]{0,8}(?=[^\n`]{0,400}\p{L}{2})[^\s`][^\n`]*?)[ \t]{0,8}```[ \t]{0,3}(?=(?:scelta|scelte|opzioni|suggeriment[io]|quiz)(?![\p{L}\p{N}_])[^\n`]*\n(?:[^\n`]{1,300}\n)?[ \t]{0,8}(?:[-*•?]|\d{1,2}[.)])[ \t])/gimu;
  const RE_PULSANTI_CHIUSI = /^([ \t]{0,8}```[ \t]{0,3}(?:scelta|scelte|opzioni|suggeriment[io]|quiz)(?![\p{L}\p{N}_])[^\n`]*\n(?:(?![ \t]{0,8}```)[^\n`]*\n){0,40}?(?![ \t]{0,8}```)[^\n`]*[^\s`])[ \t]{0,8}```[ \t]*$/gimu;
  const RE_SCELTA_ATTACCATA = /^[ \t]{0,8}```[ \t]{0,8}(scelta|scelte|opzioni)(?:[ \t]{0,8}:|[ \t])[ \t]{0,8}([^\n`]*)$/gim; // «```scelta: Vuoi i dettagli?»: la domanda va a capo
  const RE_NOME_SOTTO = /^\s*[*_#]*\s*([A-Za-z]+)\s*:?\s*[*_]*\s*:?\s*$/;
  const RE_DENTRO = /^\s*(?:[-*•+?]|\d+[.)]|[A-ZÀ-Þ«"“])/;
  const RE_APERTURA = /^(?:certo(?: che s[iì])?|certamente|assolutamente|volentieri|ottima domanda|bella domanda|(?:ottim|buon)[ei] (?:fonti|risultati|informazioni|dati)|sure|certainly|of course|great question)(?:\s*[!.]+\s*|,\s*(?=ecco\b|here\b))/i;
  const RE_ECCO = /^(?:ecco|here(?:'s| is| are))\b[^.!?\n]{0,90}:$/i;
  const RE_CHIUSURA = /^(?:fammi sapere|se hai (?:altre |altri |qualche )?(?:domand|dubb|bisogn)|spero (?:che )?(?:ti |questo |sia )|resto a (?:tua )?disposizione|non esitare|let me know|hope this helps|feel free)/i;
  // «Ecco gli orari di domani, 31 dicembre:» e «Ecco gli ingredienti per 4 persone:» dicono il giorno e le dosi, che nell'elenco sotto non ci sono piu': restano. «Ecco 5 idee:» no. Lo stesso in app/formato.py.
  const RE_QUANTI = /^(?:ecco|here(?:'s| is| are)) (?:(?:i|le|gli|the|your) )?\d{1,2} /i;
  const RE_DICE_QUALCOSA = /(?:^|[^a-zà-ÿ])(?:oggi|domani|dopodomani|ieri|stasera|stanotte|stamattina|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|(?:questa|prossima) settimana|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|natale|capodanno|pasqua|ferragosto|(?:per|for) (?:due|tre|quattro|cinque|sei|otto|dieci|dodici|two|three|four|five|six|eight|ten|twelve)|today|tonight|tomorrow|yesterday|monday|tuesday|wednesday|thursday|friday|saturday|sunday|(?:this|next) week|january|february|march|april|june|july|august|september|october|november|december)(?![a-zà-ÿ])|\d|\([^()]{3,}\)/i;
  // In fondo si toglie solo un convenevole: «Non esitare a chiamare il 118 se compaiono vomito o vertigini» spariva uguale. Basta una parola che non e' di queste, o un numero, e la riga resta.
  const DI_CIRCOSTANZA = new Set("fammi farmi sapere se hai avessi altre altri altra altro qualche qualcosa domanda domande dubbio dubbi bisogno di aiuto chiarimento chiarimenti informazione informazioni dettaglio dettagli ulteriore ulteriori assistenza supporto spero che ti questo questa queste questi sia siano stato stata state utile utili d aiuti possa possano aiutare aiutarti chiaro chiara tutto tua tuo tue tuoi resto a disposizione per qualsiasi qualunque ogni non esitare chiedere chiedermi chiedimi chiedi pure contattarmi contattami scrivermi scrivimi dirmelo dimmelo dimmi sono qui sempre felice lieto lieta volentieri vuoi vorresti desideri serve servono serva approfondire approfondisca su un uno punto punti passaggio passaggi passo passi aspetto argomento modifiche modificare modifica cambiare aggiungere cosa ne pensi posso potrei essere in modo modi con la il lo le i gli e o oppure anche più ancora risponda abbia risposto alla al all buona buon giornata serata lavoro studio fortuna viaggio divertimento appetito lettura visione grazie let me know if you have any other question questions need anything else further more help assistance details information clarification clarifications would like want to can could this that it helps helped hope was is are useful helpful feel free ask reach out at time anytime happy here for with about there s m ll re what think good luck of on an the these and or some something".split(" "));
  // «Fammi sapere se hai altre domande!»: non dice niente. arriva: l'ultima parola puo' essere a meta', e finche' puo' ancora diventare una di quelle si aspetta.
  function aVuoto(riga, arriva) {
    if (riga.length > 200 || !RE_CHIUSURA.test(riga) || /\d|chied(?:ere|i) aiuto/i.test(riga)) return false;
    const parole = riga.toLowerCase().match(/[a-zà-ÿ]+/g) || [];
    const mezza = arriva && /[a-zà-ÿ]$/i.test(riga) ? parole.pop() : "";
    return parole.every((p) => DI_CIRCOSTANZA.has(p)) && (!mezza || [...DI_CIRCOSTANZA].some((p) => p.startsWith(mezza)));
  }
  const APERTURE = ["certo", "certamente", "assolutamente", "volentieri", "ottima domanda", "bella domanda", "ottime fonti", "ottimi risultati", "ottime informazioni", "buone fonti", "sure", "certainly", "of course", "great question"];
  const CHIUSURE = ["fammi sapere", "se hai altre domande", "se hai domande", "se hai dubbi", "se hai altri dubbi", "se hai bisogno", "se hai qualche dubbio",
    "spero che ti", "spero ti", "spero che sia", "spero che questo", "resto a disposizione", "resto a tua disposizione", "non esitare", "let me know", "hope this helps", "feel free"];
  const FORMULE = { "\\times": "×", "\\cdot": "·", "\\div": "÷", "\\approx": "≈", "\\leq": "≤", "\\geq": "≥", "\\le": "≤", "\\ge": "≥", "\\neq": "≠",
    "\\pm": "±", "\\pi": "π", "\\infty": "∞", "\\Rightarrow": "⇒", "\\rightarrow": "→", "\\to": "→", "\\degree": "°", "\\circ": "°",
    "\\sum": "Σ", "\\Delta": "Δ", "\\alpha": "α", "\\beta": "β", "\\ldots": "…", "\\dots": "…", "\\quad": " ", "\\left": "", "\\right": "" };
  const RE_FORMULE = new RegExp(Object.keys(FORMULE).sort((a, b) => b.length - a.length).map((k) => "\\" + k + "(?![a-zA-Z])").join("|"), "g");
  const ALTI = { 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹", "+": "⁺", "-": "⁻", n: "ⁿ" };

  // Le formule LaTeX scritte come le legge una persona: \(120 \times 0{,}7\) -> 120 × 0,7.
  function senzaFormule(riga) {
    if ((!riga.includes("\\") && !riga.includes("$$")) || /\b[A-Za-z]:\\/.test(riga)) return riga; // C:\Users non e' una formula
    let r = riga.replace(/\\[()[\]]|\$\$/g, "");
    if (r === riga && !/\\(?:frac|dfrac|sqrt|text|times|cdot|boxed|mathrm|mathbf|approx|left|div)\b/.test(r)) return riga; // una barra rovesciata qualsiasi
    const intero = /^[\wÀ-ÿ.,]+$/;
    const semplice = /^[\wÀ-ÿ.,%€ ]+$/;
    for (let i = 0; i < 3; i++) { // una dentro l'altra
      r = r.replace(/\\(?:text|mathrm|mathbf|mathit|boxed|operatorname)\s*\{([^{}]*)\}/g, "$1")
        .replace(/\\sqrt\s*\{([^{}]*)\}/g, (_, a) => "√" + (intero.test(a) ? a : `(${a})`))
        .replace(/\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (_, a, b) => [a, b].map((x) => (semplice.test(x.trim()) ? x.trim() : `(${x.trim()})`)).join(" / "));
    }
    return r.replace(RE_FORMULE, (m) => FORMULE[m])
      .replace(/\^\{([0-9+\-n]{1,4})\}|\^([0-9n])/g, (_, a, b) => [...(a || b)].map((c) => ALTI[c] || c).join(""))
      .replace(/\{([,.])\}/g, "$1")
      .replace(/\\([%$€#&_ ,;:!])/g, (_, c) => ("%$€#&_".includes(c) ? c : " "))
      .replace(/(\S) {2,}/g, "$1 ").replace(/\s+$/, "");
  }

  // Al massimo un grassetto per riga (il primo), nessuno nelle tabelle.
  function unGrassetto(riga) {
    if (!riga.includes("**")) return riga;
    const massimo = riga.trimStart().startsWith("|") ? 0 : 2;
    let quanti = 0;
    return riga.replace(/`[^`]*`|\*\*/g, (m) => (m !== "**" ? m : ++quanti <= massimo ? "**" : ""));
  }

  // memo (facoltativo): un oggetto vuoto da ripassare ogni volta, per chi la chiama di continuo con un testo che cresce
  // (la risposta mentre arriva): si riparte dall'ultima riga vuota gia' vista invece di rifare tutto a ogni fotogramma.
  window.normalizzaFormato = function (testo, memo) {
    const tutto = String(testo || "").replace(/\r\n?/g, "\n").replace(RE_PULSANTI_A_META, "$1\n\n```").replace(RE_PULSANTI_CHIUSI, "$1\n```").replace(RE_SCELTA_ATTACCATA, (_, nome, domanda) => "```" + nome + (domanda ? "\n" + domanda : ""));
    let inizio = 0;
    let prima = ""; // il testo gia' messo in ordine fino all'ultima riga vuota (dal memo)
    let blocco = ""; // "codice" o "testo", dentro un blocco ```
    let primoLivello = 0; // il livello del primo titolo vero: lui e quelli piu' grandi diventano «##», gli altri «###»
    let titoliVeri = false;
    let ecco = ""; // «Ecco la mail:» in attesa di sapere cosa c'e' dopo
    let tolta = ""; // «Certo!» levato in cima
    let sospesa = ""; // «Fammi sapere!»: compare solo se dopo arriva dell'altro
    if (memo?.grezzo && tutto.startsWith(memo.grezzo)) {
      ({ blocco, primoLivello, titoliVeri, ecco, sospesa } = memo);
      inizio = memo.grezzo.length;
      prima = memo.fatto;
    }
    const righe = tutto.slice(inizio).split("\n");
    const fuori = [];
    let testoPrima = false; // la riga di prima e' testo normale (puo' diventare un titolo sottolineato da --- o ===)
    let pos = inizio;
    const ultima = () => (fuori.length ? fuori[fuori.length - 1] : "");
    const vuoto = () => !prima && !fuori.some(Boolean);
    for (let k = 0; k < righe.length; k++) {
      const grezza = righe[k];
      const finita = k < righe.length - 1;
      pos += grezza.length + 1;
      const eraTesto = testoPrima;
      testoPrima = false;
      if (/^\s*```/.test(grezza)) {
        if (blocco) {
          blocco = "";
          fuori.push(grezza.replace(/\s+$/, ""));
          continue;
        }
        if (sospesa) { fuori.push(sospesa, ""); sospesa = ""; }
        const m = RE_BLOCCO.exec(grezza);
        let lingua = m ? m[1] : "";
        const dopo = righe[k + 1] || "";
        if (memo && m && !lingua && k + 2 >= righe.length && [...NOMI_BLOCCHI.keys()].some((n) => n.startsWith(dopo.trim().toLowerCase()))) {
          blocco = "codice"; // la riga sotto sta arrivando e puo' essere un nome: per ora non compare niente
          fuori.push("```suggerimenti");
          continue;
        }
        const sotto = m && !lingua ? RE_NOME_SOTTO.exec(dopo) : null;
        const nome = NOMI_BLOCCHI.get((sotto ? sotto[1] : lingua).toLowerCase());
        const terza = righe[k + 2];
        if (nome && (!sotto || terza === undefined || (memo && terza === "" && k + 3 >= righe.length) || RE_DENTRO.test(terza))) {
          lingua = nome;
          if (sotto) pos += righe[++k].length + 1;
          ecco = "";
          blocco = nome === "testo" ? "testo" : "codice";
          fuori.push("```" + nome);
          continue;
        }
        // Un blocco senza linguaggio con dentro una frase e' un testo da copiare, non codice.
        const prosa = m && !lingua && RE_PROSA.test(dopo) && !/[{}<>;=$\\]|\(\)|\s--?\w/.test(dopo);
        blocco = m && (LINGUE_TESTO.test(lingua) || prosa) ? "testo" : "codice";
        ecco = "";
        fuori.push(blocco === "testo" ? "```testo" : grezza.replace(/\s+$/, ""));
        continue;
      }
      if (blocco) {
        fuori.push(blocco === "testo" ? grezza.replace(/\*\*/g, "").replace(RE_GRASSETTO_BASSO, "$1$2") : grezza);
        continue;
      }
      let riga = grezza.replace(/[ \t]+$/, "");
      // Una riga --- o === subito sotto una riga di testo e' il suo titolo sottolineato; altrimenti e' un separatore,
      // che si toglie (le parti sono gia' divise dai titoli e dagli spazi).
      const sottolineato = /^\s*(={2,}|-{2,})\s*$/.exec(riga);
      const sopra = ultima();
      if (sottolineato && eraTesto && sopra.trim().length <= 80 && !/[.!?:;,]$/.test(sopra.trim())) {
        fuori.pop();
        riga = (sottolineato[1][0] === "=" ? "# " : "## ") + sopra.trim();
      } else if (RE_SEPARATORE.test(riga) || /^\s*={2,}\s*$/.test(riga)) {
        riga = "";
      }
      if (riga && memo && !finita) riga = riga.replace(/\\[([](?:(?!\\[)\]]).)*$/, ""); // una formula a meta' aspetta
      if (riga) riga = senzaFormule(riga);
      if (!riga.trim()) {
        if ((fuori.length || prima) && ultima() !== "") fuori.push(""); // al massimo una riga vuota, mai in cima
        // Punto fermo: quello che c'e' prima di una riga vuota finita non cambia piu', qualunque cosa arrivi dopo.
        if (memo && finita && fuori.length) {
          prima += fuori.join("\n") + "\n";
          fuori.length = 0;
          Object.assign(memo, { grezzo: tutto.slice(0, pos), fatto: prima, blocco, primoLivello, titoliVeri, ecco, sospesa });
        }
        continue;
      }
      if (vuoto() && !ecco) { // la prima riga: via «Certo!» ed «Ecco la mail:»
        if (memo && !finita) {
          const l = riga.toLowerCase();
          if (APERTURE.some((a) => a.startsWith(l) || (l.startsWith(a) && l.length <= a.length + 8))) continue;
          const nuda = l.replace(RE_APERTURA, ""); // «Certo! Ecco i risultati» si vedeva per un attimo, e spariva coi due punti
          if ((["ecco", "here's", "here is", "here are"].some((e) => e.startsWith(nuda)) || /^(?:ecco|here(?:'s| is| are))\b[^.!?]*$/.test(nuda)) && nuda.length <= 95) continue;
        }
        const m = RE_APERTURA.exec(riga);
        if (m) {
          tolta = tolta || riga;
          riga = riga.slice(m[0].length);
          if (!riga) continue;
          riga = riga[0].toUpperCase() + riga.slice(1);
        }
        if (RE_ECCO.test(riga) && !RE_DICE_QUALCOSA.test(riga.replace(RE_QUANTI, ""))) {
          ecco = riga;
          continue;
        }
      }
      if (ecco) {
        if (/^(?:!\[|\[📎)/u.test(riga)) fuori.push(ecco, ""); // «Ecco qui:» davanti a una foto o a un file resta
        ecco = "";
      }
      if (sospesa) { // dopo c'e' dell'altro: non era la fine
        fuori.push(sospesa, "");
        sospesa = "";
      }
      if (memo && !vuoto() && ultima() === "") {
        const l = riga.toLowerCase();
        if (!finita ? CHIUSURE.some((c) => c.startsWith(l)) || aVuoto(riga, true) : aVuoto(riga)) {
          if (finita) sospesa = riga;
          continue;
        }
      }
      const titolo = /^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$/.exec(riga);
      if (titolo) {
        const livello = titolo[1].length;
        if (!primoLivello) primoLivello = livello;
        titoliVeri = true;
        const t = senzaEmoji(titolo[2].trim()).replace(/^\*\*(.+)\*\*$/, "$1").replace(/:$/, "");
        fuori.push((livello <= primoLivello ? "## " : "### ") + (t || titolo[2]).replace(/\*\*/g, ""));
        continue;
      }
      const finto = RE_TITOLO_FINTO.exec(riga.trim());
      // (solo a riga finita: mentre arriva, «**Nota** che...» non diventa un titolo per un attimo)
      if (finto && ultima() === "" && finita && !/[.!?;,]$/.test((finto[1] || finto[2]).trim())) {
        const t = senzaEmoji((finto[1] || finto[2]).trim()).replace(/:$/, "");
        fuori.push((titoliVeri ? "### " : "## ") + t);
        continue;
      }
      riga = riga
        .replace(/^(\s*)[•●▪◦‣∙·]\s*/, "$1- ") // elenchi con i pallini scritti come caratteri
        .replace(/^(\s*)[*+](\s+)/, "$1-$2")
        .replace(/^(\s*)(\d+)\)(\s+)/, "$1$2.$3");
      const voce = RE_VOCE.exec(riga);
      if (voce) {
        riga = voce[1] + (SEGNI.test(voce[2]) ? voce[2] : senzaEmoji(voce[2]) || voce[2]);
        // Niente righe vuote tra una voce e l'altra (mentre arriva ci pensa lo stile: il testo gia' disegnato non si tocca).
        if (!memo && fuori.length >= 2 && ultima() === "" && RE_VOCE.test(fuori[fuori.length - 2])) fuori.pop();
      }
      riga = unGrassetto(riga);
      testoPrima = !/^(\s*([-*+]|\d+\.)\s|>|\s*\|)/.test(riga);
      fuori.push(riga);
    }
    if (memo) return fuori.length ? prima + fuori.join("\n") : prima.slice(0, -1);
    // Il testo intero: qui si sa che e' finito.
    if (ecco) fuori.push(ecco);
    while (fuori.length && !fuori[fuori.length - 1]) fuori.pop();
    if (!fuori.length && tolta) return tolta; // «Posso?» «Certo.»: era tutta li'
    const n = fuori.length;
    if (n >= 3 && fuori[n - 2] === "" && aVuoto(fuori[n - 1])
      && (fuori.filter((r) => !r).length >= 2 || fuori.slice(0, -2).some((r) => /^(?:#{2,3} |\s*(?:-|\d+\.) |```|\|)/.test(r)))) {
      fuori.length = n - 2;
      while (fuori.length && !fuori[fuori.length - 1]) fuori.pop();
    }
    return fuori.join("\n");
  };

  // Versione "da leggere ad alta voce": toglie i simboli della formattazione.
  window.markdownInTesto = function (testo) {
    return (window.testoSenzaBlocchiJack ? window.testoSenzaBlocchiJack(testo, true) : testo)
      .replace(/^[ \t]*```testo[ \t]*\n([\s\S]*?)(?:^[ \t]*```[ \t]*$|(?![\s\S]))/gm, "$1") // una mail pronta si legge, il codice no
      .replace(/```[\s\S]*?```/g, " (blocco di codice) ")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/[*_`#>|]/g, "")
      .replace(/\s+\n/g, "\n");
  };
})();
