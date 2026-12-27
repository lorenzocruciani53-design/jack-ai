// Editor di Jack Code: colori del codice e scorciatoie "da editor". Niente librerie: poche regole per linguaggio.
// Funzioni pure (testo dentro, testo fuori), cosi' si provano da sole; l'interfaccia le usa da code.js.
(function () {
  "use strict";

  const parole = (s) => new RegExp("\\b(?:" + s.trim().split(/\s+/).join("|") + ")\\b");

  const PY_KW = "and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield match case";
  const PY_LIT = "True False None self cls";
  const PY_FN = "print len range int str float list dict set tuple bool open input type isinstance enumerate zip map filter sorted sum min max abs round super any all repr format iter next reversed hasattr getattr setattr";
  const JS_KW = "async await break case catch class const continue debugger default delete do else export extends finally for from function if import in instanceof let new of return static super switch this throw try typeof var void while with yield get set interface type enum implements public private protected readonly as";
  const JS_LIT = "true false null undefined NaN Infinity";
  const SQL_KW = "select from where group by order having limit offset insert into values update set delete create table drop alter add column index view trigger primary key foreign references unique not null default check constraint join inner left right outer full cross on as and or in is like between exists union all distinct case when then else end asc desc with recursive begin commit rollback pragma if autoincrement integer text real blob numeric varchar char int boolean date datetime count sum avg min max coalesce cast replace";
  const SH_KW = "if then else elif fi for while do done case esac function in return exit echo cd set export source local readonly unset shift test";
  const CSS_AT = "@[a-z-]+";

  // Ogni linguaggio: regole in ordine di precedenza. [classe, regex]. Le regex non hanno bandiere: si aggiungono qui.
  const LINGUE = {
    python: [
      ["c", /#[^\n]*/],
      ["s", /[rRbBfFuU]{0,2}(?:"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)/],
      ["d", /@[A-Za-z_][\w.]*/],
      ["k", parole(PY_KW)],
      ["l", parole(PY_LIT)],
      ["b", parole(PY_FN)],
      ["n", /\b(?:0[xX][\da-fA-F_]+|\d[\d_]*\.?\d*(?:[eE][+-]?\d+)?j?)\b/],
      ["f", /\b[A-Za-z_]\w*(?=\()/],
    ],
    javascript: [
      ["c", /\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$)/],
      ["s", /`(?:\\[\s\S]|[^`\\])*`?|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?/],
      ["k", parole(JS_KW)],
      ["l", parole(JS_LIT)],
      ["n", /\b(?:0[xX][\da-fA-F_]+|\d[\d_]*\.?\d*(?:[eE][+-]?\d+)?n?)\b/],
      ["f", /\b[A-Za-z_$][\w$]*(?=\s*\()/],
      ["t", /\b[A-Z][A-Za-z0-9_$]*\b/],
    ],
    json: [
      ["p", /"(?:\\.|[^"\\\n])*"(?=\s*:)/],
      ["s", /"(?:\\.|[^"\\\n])*"?/],
      ["l", /\b(?:true|false|null)\b/],
      ["n", /-?\b\d+\.?\d*(?:[eE][+-]?\d+)?\b/],
    ],
    sql: [
      ["c", /--[^\n]*|\/\*[\s\S]*?(?:\*\/|$)/],
      ["s", /'(?:''|[^'])*'?|"(?:""|[^"])*"?/],
      ["k", new RegExp("\\b(?:" + SQL_KW.split(" ").join("|") + ")\\b", "i")],
      ["n", /\b\d+\.?\d*\b/],
      ["f", /\b[A-Za-z_]\w*(?=\()/],
    ],
    html: [
      ["c", /<!--[\s\S]*?(?:-->|$)/],
      ["k", /<!doctype[^>]*>/i],
      ["t", /<\/?[A-Za-z][\w:-]*/],
      ["t", /\/?>/],
      ["s", /"[^"\n]*"?|'[^'\n]*'?/],
      ["p", /[A-Za-z_:@][\w:.-]*(?=\s*=)/],
      ["e", /&#?\w+;/],
    ],
    css: [
      ["c", /\/\*[\s\S]*?(?:\*\/|$)/],
      ["s", /"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?/],
      ["k", new RegExp(CSS_AT)],
      ["n", /#[\da-fA-F]{3,8}\b|-?\b\d*\.?\d+(?:px|em|rem|%|vh|vw|s|ms|deg|fr)?\b/],
      ["p", /[A-Za-z-]+(?=\s*:)/],
      ["t", /[.#][A-Za-z_][\w-]*/],
    ],
    shell: [
      ["c", /#[^\n]*|(?:^|\s)(?:rem|REM|::)[^\n]*/],
      ["s", /"(?:\\.|[^"\\])*"?|'[^']*'?/],
      ["l", /\$\{?[A-Za-z_]\w*\}?|%[A-Za-z_]\w*%|\$\(/],
      ["k", parole(SH_KW)],
      ["n", /\b\d+\b/],
    ],
    env: [
      ["c", /^[ \t]*[#;][^\n]*/m],
      ["p", /^[ \t]*[A-Za-z_][\w.-]*(?=[ \t]*[=:])/m],
      ["s", /"(?:\\.|[^"\\\n])*"?|'[^'\n]*'?/],
      ["l", /\b(?:true|false|yes|no|on|off|null)\b/i],
      ["n", /\b\d+\.?\d*\b/],
    ],
    markdown: [
      ["k", /^#{1,6}[ \t][^\n]*/m],
      ["s", /```[\s\S]*?(?:```|$)|`[^`\n]+`/],
      ["b", /\*\*[^*\n]+\*\*|__[^_\n]+__/],
      ["f", /\[[^\]\n]*\]\([^)\n]*\)/],
      ["l", /^[ \t]*(?:[-*+]|\d+\.)[ \t]/m],
      ["c", /^>[^\n]*/m],
    ],
  };

  const ESTENSIONI = {
    py: "python", pyw: "python", js: "javascript", mjs: "javascript", cjs: "javascript", jsx: "javascript", ts: "javascript", tsx: "javascript",
    json: "json", jsonc: "json", sql: "sql", html: "html", htm: "html", svg: "html", xml: "html", vue: "html",
    css: "css", scss: "css", sh: "shell", bash: "shell", zsh: "shell", ps1: "shell", bat: "shell", cmd: "shell",
    env: "env", ini: "env", toml: "env", cfg: "env", conf: "env", yml: "env", yaml: "env", properties: "env", md: "markdown", txt: "",
  };
  const NOMI = { Dockerfile: "shell", Makefile: "shell" };
  const ETICHETTE = { python: "Python", javascript: "JavaScript", json: "JSON", sql: "SQL", html: "HTML", css: "CSS", shell: "Script", env: "Impostazioni", markdown: "Markdown", "": "Testo" };

  function lingua(nome) {
    if (NOMI[nome]) return NOMI[nome];
    if (/^\.env(\.|$)/i.test(nome)) return "env";
    const m = /\.([A-Za-z0-9]+)$/.exec(nome || "");
    return m ? ESTENSIONI[m[1].toLowerCase()] ?? "" : "";
  }

  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  // Una sola regex a gruppi per linguaggio, costruita una volta.
  const COMPILATE = {};
  function compilata(l) {
    if (COMPILATE[l]) return COMPILATE[l];
    const regole = LINGUE[l];
    const fonti = regole.map(([, r]) => "(" + r.source + ")");
    const bandiere = "g" + (regole.some(([, r]) => r.flags.includes("i")) ? "i" : "") + (regole.some(([, r]) => r.flags.includes("m")) ? "m" : "");
    return (COMPILATE[l] = { re: new RegExp(fonti.join("|"), bandiere), classi: regole.map(([c]) => c) });
  }

  // Il testo con i colori, come HTML sicuro (tutto il testo e' sempre escapato).
  function evidenzia(testo, l) {
    if (!l || !LINGUE[l] || testo.length > 400000) return esc(testo) + "\n";
    const { re, classi } = compilata(l);
    let out = "", fine = 0, m;
    re.lastIndex = 0;
    while ((m = re.exec(testo))) {
      if (m[0] === "") { re.lastIndex++; continue; }
      let g = 1;
      while (g < m.length && m[g] === undefined) g++;
      const apre = `<span class="tk-${classi[g - 1]}">`;
      if (m.index > fine) out += esc(testo.slice(fine, m.index));
      out += apre + esc(m[0]).replaceAll("\n", `</span>\n${apre}`) + "</span>"; // ogni riga sta in piedi da sola (vedi dipingi)
      fine = m.index + m[0].length;
    }
    return out + esc(testo.slice(fine)) + "\n";
  }

  // I colori sotto la casella stanno in blocchi di una ventina di righe, e si rifanno solo quelli cambiati: tutti insieme, in un
  // file lungo, ogni lettera fermava la pagina (mezzo secondo a 1.700 righe).
  const dipinti = new WeakMap(); // strato -> che cosa c'e' dentro, e quanto e' lungo ogni blocco
  function dipingi(strato, testo, l) {
    const html = evidenzia(testo, l), prima = dipinti.get(strato) || { html: "", lunghi: [] }, { lunghi } = prima, piu = html.length - prima.html.length;
    let i = 0, j = lunghi.length, da = 0, a = html.length; // al posto dei blocchi da i a j va il testo fra «da» e «a»
    while (i < j && html.slice(da, da + lunghi[i]) === prima.html.slice(da, da + lunghi[i])) da += lunghi[i++];
    while (j > i) {
      const x = a - lunghi[j - 1];
      if (x < da || html.slice(x, a) !== prima.html.slice(x - piu, a - piu) || (x && html[x - 1] !== "\n")) break;
      a = x;
      j--;
    }
    const nuovo = html.slice(da, a);
    if (i === j && !nuovo) return;
    let pezzi = [nuovo];
    if (j === i + 1 && nuovo && nuovo.split("\n").length < 60) strato.children[i].innerHTML = nuovo;
    else { // mettere e togliere blocchi costa piu' che riscriverne uno (il browser riguarda lo stile di tutti gli altri): solo quando serve
      pezzi = nuovo.match(/(?:[^\n]*\n){1,20}/g) || [];
      const tratto = document.createRange();
      tratto.setStart(strato, i);
      tratto.setEnd(strato, j);
      tratto.deleteContents();
      tratto.insertNode(tratto.createContextualFragment(pezzi.map((p) => `<div>${p}</div>`).join("")));
    }
    dipinti.set(strato, { html, lunghi: [...lunghi.slice(0, i), ...pezzi.map((p) => p.length), ...lunghi.slice(j)] });
  }

  // --- Scorciatoie: ognuna prende {testo, a, b} (selezione) e ritorna {da, a, inserisci, sel:[x,y]} oppure null ---------------
  const COPPIE = { "(": ")", "[": "]", "{": "}", '"': '"', "'": "'", "`": "`" };
  const CHIUSURE = new Set([")", "]", "}", '"', "'", "`"]);
  const inizioRiga = (t, i) => (i <= 0 ? 0 : t.lastIndexOf("\n", i - 1) + 1);
  const fineRiga = (t, i) => { const f = t.indexOf("\n", i); return f < 0 ? t.length : f; };

  function rientro(nome) { return lingua(nome) === "python" ? "    " : "  "; }

  function invio(t, a, b, nome) {
    const ri = inizioRiga(t, a);
    const riga = t.slice(ri, a);
    const spazi = /^[ \t]*/.exec(riga)[0];
    const prima = t[a - 1], dopo = t[b];
    const unita = rientro(nome);
    const apre = /[{[(]$/.test(riga.trimEnd()) || (lingua(nome) === "python" && /:\s*$/.test(riga) && !/^\s*#/.test(riga));
    if (prima && "{[(".includes(prima) && dopo && "}])".includes(dopo) && COPPIE[prima] === dopo) {
      const mezzo = "\n" + spazi + unita;
      return { da: a, a: b, inserisci: mezzo + "\n" + spazi, sel: [a + mezzo.length, a + mezzo.length] };
    }
    const ins = "\n" + spazi + (apre ? unita : "");
    return { da: a, a: b, inserisci: ins, sel: [a + ins.length, a + ins.length] };
  }

  function carattere(t, a, b, c) {
    // chiude da solo ( [ { " ' ` ; scrivere la chiusura sopra quella gia' presente la "salta"
    const dopo = t[b];
    if (a === b && CHIUSURE.has(c) && dopo === c) return { da: a, a: a, inserisci: "", sel: [a + 1, a + 1] };
    if (!(c in COPPIE)) return null;
    if (a !== b) { const sel = t.slice(a, b); return { da: a, a: b, inserisci: c + sel + COPPIE[c], sel: [a + 1, a + 1 + sel.length] }; }
    const prima = t[a - 1];
    if ((c === '"' || c === "'" || c === "`") && prima && /[\w]/.test(prima)) return null; // apostrofo in una parola
    if (dopo && /[\w]/.test(dopo)) return null;
    return { da: a, a: a, inserisci: c + COPPIE[c], sel: [a + 1, a + 1] };
  }

  function backspace(t, a, b) {
    if (a !== b || a === 0) return null;
    const x = t[a - 1], y = t[a];
    if (x in COPPIE && COPPIE[x] === y) return { da: a - 1, a: a + 1, inserisci: "", sel: [a - 1, a - 1] };
    return null;
  }

  function tab(t, a, b, nome, indietro) {
    const u = rientro(nome);
    if (a === b && !indietro) return { da: a, a: b, inserisci: u, sel: [a + u.length, a + u.length] };
    const ri = inizioRiga(t, a), fi = fineRiga(t, b > a && t[b - 1] === "\n" ? b - 1 : b);
    const righe = t.slice(ri, fi).split("\n");
    let tolti0 = 0, tolti = 0;
    const nuove = righe.map((r, i) => {
      if (!indietro) return u + r;
      const m = new RegExp("^(?: {1," + u.length + "}|\\t)").exec(r);
      const n = m ? m[0].length : 0;
      if (i === 0) tolti0 = n;
      tolti += n;
      return r.slice(n);
    });
    const ins = nuove.join("\n");
    const sa = indietro ? Math.max(ri, a - tolti0) : a + u.length;
    const sb = indietro ? b - tolti : b + u.length * righe.length;
    return { da: ri, a: fi, inserisci: ins, sel: [sa, sb] };
  }

  function commento(t, a, b, nome) {
    const l = lingua(nome);
    const ri = inizioRiga(t, a), fi = fineRiga(t, b > a && t[b - 1] === "\n" ? b - 1 : b);
    const righe = t.slice(ri, fi).split("\n");
    const html = l === "html" || l === "markdown", css = l === "css";
    const sigla = { python: "#", shell: "#", env: "#", sql: "--", javascript: "//", json: "//" }[l];
    if (!sigla && !html && !css) return null;
    const piene = righe.filter((r) => r.trim());
    const gia = piene.length && piene.every((r) => (html ? /^\s*<!--.*-->\s*$/ : css ? /^\s*\/\*.*\*\/\s*$/ : new RegExp("^\\s*" + sigla.replace(/[/#-]/g, "\\$&"))).test(r));
    const nuove = righe.map((r) => {
      if (!r.trim()) return r;
      const sp = /^[ \t]*/.exec(r)[0], resto = r.slice(sp.length);
      if (html) return gia ? sp + resto.replace(/^<!--\s?/, "").replace(/\s?-->\s*$/, "") : sp + "<!-- " + resto + " -->";
      if (css) return gia ? sp + resto.replace(/^\/\*\s?/, "").replace(/\s?\*\/\s*$/, "") : sp + "/* " + resto + " */";
      return gia ? sp + resto.replace(new RegExp("^" + sigla.replace(/[/#-]/g, "\\$&") + " ?"), "") : sp + sigla + " " + resto;
    });
    const ins = nuove.join("\n");
    return { da: ri, a: fi, inserisci: ins, sel: [ri, ri + ins.length] };
  }

  function duplica(t, a, b) {
    const ri = inizioRiga(t, a), fi = fineRiga(t, b > a && t[b - 1] === "\n" ? b - 1 : b);
    const blocco = t.slice(ri, fi);
    return { da: fi, a: fi, inserisci: "\n" + blocco, sel: [a + blocco.length + 1, b + blocco.length + 1] };
  }

  function eliminaRiga(t, a, b) {
    const ri = inizioRiga(t, a), fi = fineRiga(t, b > a && t[b - 1] === "\n" ? b - 1 : b);
    const fine = fi < t.length ? fi + 1 : fi;
    const inizio = fi >= t.length && ri > 0 ? ri - 1 : ri;
    return { da: inizio, a: fine, inserisci: "", sel: [inizio, inizio] };
  }

  function sposta(t, a, b, su) {
    const ri = inizioRiga(t, a), fi = fineRiga(t, b > a && t[b - 1] === "\n" ? b - 1 : b);
    if (su) {
      if (ri === 0) return null;
      const pi = inizioRiga(t, ri - 1);
      const sopra = t.slice(pi, ri - 1), blocco = t.slice(ri, fi);
      return { da: pi, a: fi, inserisci: blocco + "\n" + sopra, sel: [a - (sopra.length + 1), b - (sopra.length + 1)] };
    }
    if (fi >= t.length) return null;
    const pf = fineRiga(t, fi + 1);
    const sotto = t.slice(fi + 1, pf), blocco = t.slice(ri, fi);
    return { da: ri, a: pf, inserisci: sotto + "\n" + blocco, sel: [a + sotto.length + 1, b + sotto.length + 1] };
  }

  // --- Cerca -------------------------------------------------------------------------------
  function trova(testo, cosa, { maiuscole = false, regex = false } = {}) {
    if (!cosa) return { trovati: [], errore: "" };
    let re;
    try {
      re = new RegExp(regex ? cosa : cosa.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), maiuscole ? "gm" : "gim");
    } catch (e) {
      return { trovati: [], errore: "Espressione non valida" };
    }
    const trovati = [];
    let m;
    while ((m = re.exec(testo)) && trovati.length < 5000) {
      if (m[0] === "") { re.lastIndex++; continue; }
      trovati.push([m.index, m.index + m[0].length]);
    }
    return { trovati, errore: "", re };
  }

  function riga_colonna(testo, pos) {
    const prima = testo.slice(0, pos);
    const riga = prima.split("\n").length;
    return [riga, pos - (prima.lastIndexOf("\n") + 1) + 1];
  }

  // --- Salvare mentre ci lavora anche Jack --------------------------------------------------
  // Dove va il cursore quando il testo e' cambiato sopra o sotto di lui.
  function segui(prima, dopo, pos) {
    if (dopo.startsWith(prima.slice(0, pos))) return pos;
    const resto = prima.slice(pos);
    return dopo.endsWith(resto) ? dopo.length - resto.length : Math.min(pos, dopo.length);
  }

  // Le stesse righe cambiate da due parti: si vedono le due versioni e se ne tocca una. Ritorna "mie", "altre" o null (non
  // hai scelto). Senza «scontri» (file enorme) la scelta vale per il file intero.
  function scegliRighe(nome, d) {
    return new Promise((risolvi) => {
      const chat = String(d.chat || "");
      const chi = chat.startsWith("editor:") ? "Le stesse righe sono state cambiate anche da un'altra finestra."
        : chat && chat === (typeof conversazioneAttivaId === "undefined" ? "" : conversazioneAttivaId) ? "Intanto Jack ha cambiato le stesse righe."
          : chat ? "Intanto un'altra chat ha cambiato le stesse righe." : "Intanto le stesse righe sono cambiate.";
      const scontri = d.scontri || [];
      const righe = (quali) => (scontri.length ? `<pre>${scontri.map((s) => esc(s[quali]) || "<i>(tolte)</i>").join("\n<i>⋯</i>\n")}</pre>` : "");
      const ov = finestraApp(`<h3>${scontri.length ? "Quali righe tieni?" : "Quale versione tieni?"}</h3><p><span class="sr-file">${esc(nome.split("/").pop())}</span> · <span>${esc(chi)}</span></p>
        <button type="button" class="sr-scelta" data-quali="mie"><b>${scontri.length ? "Le tue" : "La tua"}</b>${righe("mie")}</button>
        <button type="button" class="sr-scelta" data-quali="altre"><b>${scontri.length ? "Le altre" : "L'altra"}</b>${righe("altre")}</button>`);
      ov.firstElementChild.classList.add("pannello-largo");
      const fine = (v) => { document.removeEventListener("keydown", suEsc); chiudiFinestraApp(ov); risolvi(v); };
      const suEsc = (e) => { if (e.key === "Escape") fine(null); };
      document.addEventListener("keydown", suEsc);
      ov.chiudi = () => fine(null); // il tasto Indietro (chat-avvio.js)
      ov.addEventListener("mousedown", (e) => { if (e.target === ov) fine(null); });
      ov.querySelectorAll(".sr-scelta").forEach((b) => b.addEventListener("click", () => fine(b.dataset.quali)));
      setTimeout(() => ov.querySelector(".sr-scelta").focus(), 30);
    });
  }

  // f = {testo, salvato, impronta} di un file aperto; manda(dati) = la richiesta che lo salva. Se intanto Jack (o un'altra
  // chat) l'ha cambiato, le due modifiche si uniscono da sole; si chiede solo per le righe cambiate da tutti e due.
  // Ritorna {ok}, {ok, testo} (il testo nuovo da mostrare), {errore, conflitto} o {sospeso} (resta da salvare).
  async function salva(f, nome, manda) {
    const contenuto = f.testo;
    let r, d;
    const prova = async (extra) => {
      r = await manda({ contenuto, vista: f.impronta, ...extra });
      d = await r.clone().json().catch(() => ({}));
    };
    await prova();
    if (d.conflitto === "cambiato" && f.salvato !== null) {
      const prima = [r, d];
      await prova({ base: f.salvato });
      if (r.status === 413) [r, d] = prima; // troppo grande per mandare tutte e due le versioni
    }
    if (d.conflitto === "cambiato") {
      const quali = await scegliRighe(nome, d);
      if (!quali) return { sospeso: true };
      if (d.scontri?.length) await prova({ base: f.salvato, tieni: quali });
      else if (quali === "mie") await prova({ forza: true });
      else {
        Object.assign(f, { testo: d.testo, salvato: d.testo, impronta: d.impronta });
        return { ok: true, testo: d.testo };
      }
    } else if (d.conflitto === "eliminato") {
      if (!(await window.chiediConferma({ titolo: `${nome.split("/").pop()} non c'è più`, testo: "Intanto è stato eliminato o spostato.", ok: "Salvalo di nuovo" }))) return { sospeso: true };
      await prova({ forza: true });
    }
    if (!r.ok) return { errore: await erroreDa(r), conflitto: d.conflitto };
    if (d.unito && f.testo !== contenuto) { // intanto hai scritto ancora: il resto si unisce al prossimo salvataggio
      Object.assign(f, { salvato: contenuto, impronta: "da-unire" });
      return { ok: true };
    }
    Object.assign(f, { salvato: d.unito ? d.testo : contenuto, impronta: d.impronta });
    if (!d.unito) return { ok: true };
    f.testo = d.testo;
    return { ok: true, testo: d.testo };
  }

  window.JackEditor = { segui, salva, lingua, ETICHETTE, evidenzia, dipingi, invio, carattere, backspace, tab, commento, duplica, eliminaRiga, sposta, trova, riga_colonna, rientro, inizioRiga, fineRiga };
})();
