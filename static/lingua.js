// Lingua dell'app: 50 lingue. Si carica per primo in ogni pagina.
// Il codice resta scritto in italiano; se l'utente usa un'altra lingua, qui si carica il suo dizionario
// (static/lingue/<codice>.js, fatto da scripts/traduci_lingue.py) e ogni testo che compare sullo schermo viene
// sostituito con la traduzione, prima che il browser lo disegni (MutationObserver: niente sfarfallio).
// In italiano non si fa niente di niente: zero lavoro in piu'.
// Le frasi con parti che cambiano («300 crediti a settimana») si riconoscono dal modello «{} crediti a settimana».
// Il testo dei messaggi (le risposte di Jack, quello che scrive l'utente) non si tocca mai.
(() => {
  const VERSIONE_LINGUE = "d8aaaa133e";
  const LINGUE = {
    it: "Italiano", en: "English", es: "Español", fr: "Français", de: "Deutsch", pt: "Português", ro: "Română",
    uk: "Українська", ar: "العربية", zh: "中文", ja: "日本語", ko: "한국어", hi: "हिन्दी", bn: "বাংলা", ru: "Русский",
    tr: "Türkçe", pl: "Polski", nl: "Nederlands", sv: "Svenska", no: "Norsk", da: "Dansk", fi: "Suomi", el: "Ελληνικά",
    cs: "Čeština", sk: "Slovenčina", hu: "Magyar", bg: "Български", hr: "Hrvatski", sr: "Srpski", sl: "Slovenščina",
    he: "עברית", fa: "فارسی", ur: "اردو", id: "Bahasa Indonesia", ms: "Bahasa Melayu", th: "ไทย", vi: "Tiếng Việt",
    fil: "Filipino", sw: "Kiswahili", ta: "தமிழ்", te: "తెలుగు", mr: "मराठी", gu: "ગુજરાતી", kn: "ಕನ್ನಡ", ml: "മലയാളം",
    pa: "ਪੰਜਾਬੀ", ca: "Català", lt: "Lietuvių", lv: "Latviešu", et: "Eesti",
  };
  const DESTRA_SINISTRA = new Set(["ar", "he", "fa", "ur"]);

  function daNavigatore() {
    for (const l of navigator.languages || [navigator.language || "it"]) {
      const c = String(l).toLowerCase();
      const base = c.split("-")[0];
      if (base === "tl" || base === "fil") return "fil";
      if (base === "nb" || base === "nn") return "no";
      if (LINGUE[base]) return base;
    }
    return "it";
  }
  let lingua;
  try { lingua = localStorage.getItem("jack-lingua-app"); } catch { lingua = null; }
  if (!LINGUE[lingua]) lingua = daNavigatore();

  window.LINGUE_APP = LINGUE;
  window.LINGUA_APP = lingua;
  // Per date e numeri (Intl): la variante del browser se e' la stessa lingua (en-GB, pt-PT...), se no la lingua.
  window.LOCALE_APP = lingua === "it" ? "it-IT" : lingua === "sr" ? "sr-Latn" // Jack in serbo usa le lettere latine: «subota», non «субота»
    : (navigator.languages || []).find((l) => String(l).toLowerCase().split("-")[0] === lingua) || lingua;
  document.documentElement.lang = lingua;
  if (DESTRA_SINISTRA.has(lingua)) document.documentElement.dir = "rtl";
  document.cookie = `jack_lingua=${lingua}; path=/; max-age=31536000; samesite=lax`;

  window.cambiaLinguaApp = (codice) => {
    if (!LINGUE[codice]) return;
    try { localStorage.setItem("jack-lingua-app", codice); } catch { /* niente */ }
    document.cookie = `jack_lingua=${codice}; path=/; max-age=31536000; samesite=lax`;
    location.reload();
  };
  window.traduciTesto = (s) => s;  // in italiano non c'e' niente da tradurre
  if (lingua === "it") return;

  // Il dizionario si carica PRIMA degli altri script (document.write blocca la pagina un attimo, dalla cache).
  document.write(`<script src="/static/lingue/${lingua}.js?v=${VERSIONE_LINGUE}"><\/script>`);
  document.write("<script>window.__avviaLingua && window.__avviaLingua()<\/script>");

  window.__avviaLingua = () => {
    const D = window.JACK_LINGUA;
    if (!D) return;
    const esatte = new Map();
    const modelli = [];
    const SOLO_NUMERI = /^[\d\s.,€$£%+-]*\d[\d\s.,€$£%+-]*( s)?$/;
    // «Scrivo {}» vuole un nome («Scrivo Relazione.docx»). Il resto di una frase di Jack («Scrivo il messaggio») no: ne uscirebbe mezza tradotta.
    const NON_UN_NOME = /^((il|lo|la|i|gli|le|un|uno|una|di|a|da|in|con|su|per|che|se|col|coi|quest[oaie]|(al|dal|del|nel|sul)(l[oae])?|(a|da|de|ne|su)(i|gli)) |(l|un|all|dall|dell|nell|sull|quest)['’])/;
    const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    for (const [k, v] of Object.entries(D)) {
      if (!k.includes("{}")) { esatte.set(k, v); continue; }
      const parti = k.split("{}");
      const indizio = parti.reduce((a, b) => (b.length > a.length ? b : a), "");
      if (indizio.replace(/[\s.,:;!?·…()«»-]/g, "").length < 2) continue;  // «{} {}»: troppo vago
      // «{} di {}» e «{} min» si trovano dentro qualunque frase («una versione nuova, con le correzioni di sicurezza»): valgono solo coi numeri.
      const vago = !parti[0] && /^[a-z ]{2,9}$/.test(parti.join(""));
      const nome = /^[A-Z][a-zàèéìòù]+ $/.test(parti[0]) && !k.endsWith("?");
      modelli.push({ re: new RegExp("^" + parti.map(esc).join("([\\s\\S]+?)") + "$"), v, indizio, lunga: k.length, vago, nome });
    }
    modelli.sort((a, b) => b.indizio.length - a.indizio.length || b.lunga - a.lunga);  // prima i piu' precisi
    const mancate = new Set();
    const tradotte = new Set(Object.values(D)); // una scritta gia' tradotta non si ripassa: «New chat» diventava «New chats» (c'e' «{} chat»)

    function traduci(s) {
      const pulita = s.trim();
      if (pulita.length < 2 || pulita.length > 1600 || mancate.has(pulita)) return null;
      let v = esatte.get(pulita);
      if (v === undefined && tradotte.has(pulita)) return null;
      if (v === undefined && pulita.includes(" «")) {
        // Un nome in fondo tra virgolette («Preparo il percorso «stazione»»): si traduce la frase, il nome resta com'e'.
        const pezzi = /^([^«»]{4,}?) («[\s\S]*»…?)$/.exec(pulita);
        const frase = pezzi && esatte.get(pezzi[1]);
        if (frase) v = `${frase} ${pezzi[2]}`;
      }
      if (v === undefined) {
        if (/[a-zàèéìòù]/i.test(pulita)) {
          for (const m of modelli) {
            if (!pulita.includes(m.indizio)) continue;
            const r = m.re.exec(pulita);
            if (!r || (m.vago && r.slice(1).some((x) => !SOLO_NUMERI.test(x)))) continue;
            if (m.nome && NON_UN_NOME.test(r[1]) && !esatte.has(r[1].trim())) continue;
            // Anche le parti che cambiano si traducono, se sono frasi note («Plus», «messaggi»...).
            v = m.v.replace(/\{(\d+)\}/g, (_, i) => { const x = r[+i + 1] ?? ""; return esatte.get(x.trim()) ?? x; });
            break;
          }
        }
        if (v === undefined) {
          if (mancate.size > 5000) mancate.clear();
          mancate.add(pulita);
          return null;
        }
      }
      if (v === pulita) return null;
      const inizio = s.slice(0, s.length - s.trimStart().length);
      const fine = s.slice(s.trimEnd().length);
      return inizio + v + fine;
    }
    window.traduciTesto = (s) => (typeof s === "string" ? traduci(s) ?? s : s);
    // Una frase dal suo modello coi valori da metterci («Mando questo a {}?», «Verdolini»). null: qui non e' tradotta.
    window.traduciModello = (modello, ...valori) => D[modello]?.replace(/\{(\d+)\}/g, (_, i) => valori[i] ?? "") ?? null;

    const SALTA = ".testo-msg, .markdown, pre, code, textarea, script, style, [contenteditable=''], [contenteditable='true'], [data-no-traduci], .cm-editor, .xterm";
    const ATTRIBUTI = ["placeholder", "aria-label", "title", "data-tip", "alt"];

    const testo = (n) => {
      const p = n.parentElement;
      if (!p || p.closest(SALTA)) return;
      const v = traduci(n.nodeValue);
      if (v !== null && v !== n.nodeValue) n.nodeValue = v;
    };
    const attributo = (el, a) => {
      const val = el.getAttribute(a);
      if (!val) return;
      const v = traduci(val);
      if (v !== null && v !== val) el.setAttribute(a, v);
    };
    const filtro = {
      acceptNode: (n) => (n.nodeType === 1
        ? (n.matches(SALTA) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP)
        : NodeFilter.FILTER_ACCEPT),
    };
    // Gli attributi (placeholder, aria-label...) di una casella di testo si traducono; il testo scritto dentro no.
    const fuori = (el) => !el.parentElement?.closest(SALTA);
    const elemento = (el) => {
      if (!fuori(el)) return;
      for (const a of ATTRIBUTI) if (el.hasAttribute(a)) attributo(el, a);
      if (el.matches(SALTA)) return;
      for (const d of el.querySelectorAll("[placeholder],[aria-label],[title],[data-tip],[alt]")) {
        if (fuori(d)) for (const a of ATTRIBUTI) if (d.hasAttribute(a)) attributo(d, a);
      }
      const w = document.createTreeWalker(el, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, filtro);
      for (let n = w.nextNode(); n; n = w.nextNode()) if (n.nodeType === 3) testo(n);
    };

    new MutationObserver((cambi) => {
      for (const c of cambi) {
        if (c.type === "characterData") testo(c.target);
        else if (c.type === "attributes") { if (fuori(c.target)) attributo(c.target, c.attributeName); }
        else for (const n of c.addedNodes) { if (n.nodeType === 3) testo(n); else if (n.nodeType === 1) elemento(n); }
      }
    }).observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRIBUTI });
    elemento(document.documentElement);
    if (document.title) { const v = traduci(document.title); if (v) document.title = v; }
  };
})();
