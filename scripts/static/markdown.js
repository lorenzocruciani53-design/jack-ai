// Mostra le risposte di Jack con una formattazione leggibile (titoli, elenchi, grassetto,
// codice con tasto "Copia", tabelle, link). Costruisce solo elementi DOM con textContent,
// mai HTML preso dal testo: niente rischio di codice iniettato.

(function () {
  const RE_INLINE = new RegExp(
    [
      "(`[^`\\n]+`)", // 1: codice
      "(\\*\\*[^*\\n]+?\\*\\*)", // 2: grassetto
      "(\\*(?!\\s)[^*\\n]+?(?<!\\s)\\*)", // 3: corsivo
      "(\\[[^\\]\\n]+\\]\\((?:https?:\\/\\/|\\/(?!\\/))[^)\\s]+\\))", // 4: link [testo](url o /pagina di Jack)
      "(https?:\\/\\/[^\\s<>()]+[^\\s<>().,;:!?'\"])", // 5: indirizzo nudo
    ].join("|"),
    "g"
  );

  // L'invito a Jack Code e' un riquadro, non un link qualunque.
  function invitoCode() {
    const a = document.createElement("a");
    a.href = "/code";
    a.className = "invito-code";
    a.innerHTML = `
      <span class="invito-testa">
        <span class="invito-icona" aria-hidden="true">&lt;/&gt;</span>
        <span class="invito-testo"><strong>Si fa in Jack Code</strong><small>Il messaggio viene con te e parte da solo</small></span>
      </span>
      <span class="invito-apri">Apri Jack Code →</span>`;
    return a;
  }

  function creaLink(testo, url) {
    if (url === "/code") return invitoCode();
    const a = document.createElement("a");
    a.href = url;
    if (url.startsWith("/")) {
      a.className = "link-interno"; // pagina di Jack (es. /code): si apre qui, come un pulsante
    } else {
      a.target = "_blank";
      a.rel = "noopener noreferrer";
    }
    a.textContent = testo;
    if (url.startsWith("/media/")) a.download = testo.replace(/[^\p{L}\p{N} ]/gu, "").trim() || "file"; // un file si salva
    return a;
  }

  function inline(testo, genitore) {
    let ultimo = 0;
    // Una copia a ogni chiamata: grassetto e corsivo richiamano inline() e un'unica
    // espressione condivisa perderebbe il punto in cui era arrivata (ciclo infinito).
    const re = new RegExp(RE_INLINE.source, "g");
    let m;
    while ((m = re.exec(testo)) !== null) {
      if (m.index > ultimo) genitore.appendChild(document.createTextNode(testo.slice(ultimo, m.index)));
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
      } else if (m[4]) {
        const parti = /^\[([^\]]+)\]\((.+)\)$/.exec(tutto);
        genitore.appendChild(creaLink(parti[1], parti[2]));
      } else {
        genitore.appendChild(creaLink(tutto, tutto));
      }
      ultimo = m.index + tutto.length;
    }
    if (ultimo < testo.length) genitore.appendChild(document.createTextNode(testo.slice(ultimo)));
  }

  function copiaTesto(testo) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(testo).catch(() => copiaDiRiserva(testo));
    }
    return Promise.resolve(copiaDiRiserva(testo));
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

  // Esegue un blocco di codice Python sul server (solo sviluppatori, solo con il
  // controllo del PC acceso: vedi /api/pc/esegui-codice). Due clic di seguito, per
  // evitare di far partire codice per sbaglio con un clic solo.
  async function eseguiCodice(linguaggio, codice, btn, box) {
    if (!btn.dataset.confermato) {
      btn.dataset.confermato = "1";
      btn.textContent = "Sicuro? Esegui";
      setTimeout(() => delete btn.dataset.confermato, 3000);
      return;
    }
    delete btn.dataset.confermato;
    btn.disabled = true;
    btn.textContent = "Eseguo…";
    box.querySelector(".blocco-codice-esito")?.remove();
    const esito = document.createElement("pre");
    esito.className = "blocco-codice-esito";
    box.appendChild(esito);
    try {
      const corpo = new FormData();
      corpo.append("codice", codice);
      corpo.append("linguaggio", linguaggio || "python");
      const r = await fetch("/api/pc/esegui-codice", { method: "POST", body: corpo });
      const d = await r.json();
      if (!r.ok) {
        esito.textContent = "Non eseguito: " + (d.error || "errore sconosciuto");
      } else {
        let t = "";
        if (d.stdout) t += d.stdout;
        if (d.stderr) t += (t ? "\n" : "") + d.stderr;
        t += `\n(uscita: ${d.codice_uscita === null ? "interrotto" : d.codice_uscita})`;
        esito.textContent = t.trim();
      }
    } catch (e) {
      esito.textContent = "Errore di rete: " + e.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "Esegui";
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
    copia.textContent = "Copia link";
    copia.addEventListener("click", async () => {
      await copiaTesto(url);
      copia.textContent = "Copiato ✓";
      setTimeout(() => (copia.textContent = "Copia link"), 1800);
    });
    azioni.appendChild(copia);
    if (navigator.share) {
      const condividi = document.createElement("button");
      condividi.type = "button";
      condividi.className = "md-link-box-btn";
      condividi.textContent = "Condividi";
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

  function bloccoCodice(linguaggio, codice) {
    const box = document.createElement("div");
    box.className = "blocco-codice";
    const testa = document.createElement("div");
    testa.className = "blocco-codice-testa";
    const lingua = document.createElement("span");
    lingua.textContent = linguaggio || "codice";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn-copia-codice";
    btn.textContent = "Copia";
    btn.addEventListener("click", async () => {
      await copiaTesto(codice);
      btn.textContent = "Copiato!";
      setTimeout(() => (btn.textContent = "Copia"), 1800);
    });
    testa.append(lingua, btn);
    if (window.JACK_PC_ATTIVO && ["python", "py"].includes((linguaggio || "").toLowerCase())) {
      const btnEsegui = document.createElement("button");
      btnEsegui.type = "button";
      btnEsegui.className = "btn-copia-codice";
      btnEsegui.textContent = "Esegui";
      testa.appendChild(btnEsegui);
      btnEsegui.addEventListener("click", () => eseguiCodice(linguaggio, codice, btnEsegui, box));
    }
    const pre = document.createElement("pre");
    const c = document.createElement("code");
    colora(c, linguaggio, codice);
    pre.appendChild(c);
    box.append(testa, pre);
    return box;
  }

  const RE_ELENCO = /^\s*([-*+]|\d+[.)])\s+(.*)$/;
  const RE_TITOLO = /^(#{1,4})\s+(.*)$/;
  const RE_TABELLA_SEP = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;

  function celle(riga) {
    return riga.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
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
        frammento.appendChild(bloccoCodice(fence[1], codice.join("\n")));
        continue;
      }
      // titolo
      const titolo = RE_TITOLO.exec(riga);
      if (titolo) {
        const h = document.createElement("div");
        h.className = "md-titolo md-titolo-" + titolo[1].length;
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
      // elenco
      const el = RE_ELENCO.exec(riga);
      if (el) {
        const numerato = /\d/.test(el[1]);
        const lista = document.createElement(numerato ? "ol" : "ul");
        if (numerato) {
          const partenza = parseInt(el[1], 10);
          if (partenza > 1) lista.start = partenza;
        }
        while (i < righe.length) {
          const m = RE_ELENCO.exec(righe[i]);
          if (!m || /\d/.test(m[1]) !== numerato) break;
          const li = document.createElement("li");
          inline(m[2], li);
          lista.appendChild(li);
          i++;
        }
        frammento.appendChild(lista);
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

  // Versione "da leggere ad alta voce": toglie i simboli della formattazione.
  window.markdownInTesto = function (testo) {
    return testo
      .replace(/```[\s\S]*?```/g, " (blocco di codice) ")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/[*_`#>|]/g, "")
      .replace(/\s+\n/g, "\n");
  };
})();
