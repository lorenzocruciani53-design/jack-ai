/* Siti, pagine, app e giochi che si guardano prima di pagarli (23/12/2026: la prova da toccare e' piaciuta a Lorenzo, «mi piace un sacco»).
   Nella risposta Jack mette un blocco ```opera con l'id del lavoro (app/opere.py); qui diventa la scheda: tre bozze vere nei telefonini,
   il pianeta che gira intorno a quella scelta mentre Jack la finisce, «Lo tengo» o «Non mi convince», poi il sito vivo con le prenotazioni.
   La scheda si disegna da quello che dice il server (/api/opere/<id>): qui non si decide niente che valga soldi.
   Il blocco lo crea interattivi.js, che chiama monta(); questo file arriva dopo la prima vista e monta quelle che c'erano gia'. */
window.JackOpera = (() => {
  const { tr, fermo } = window.JackPezzi;
  const crea = (tag, classe, ...dentro) => {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (tag === "button") n.type = "button";
    n.append(...dentro.flat(Infinity).filter((x) => x || x === 0));
    return n;
  };
  const premi = (testo, classe, fai) => { const b = crea("button", classe, testo); b.addEventListener("click", () => fai(b)); return b; };
  const piccolo = (testo) => testo && crea("small", "", testo);
  const icona = (disegno, classe = "") => { const n = crea("span", `opera-icona ${classe}`); n.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${disegno}</svg>`; return n; };
  const lingua = () => window.LOCALE_APP || "it-IT";
  const E = (c) => new Intl.NumberFormat(lingua(), { style: "currency", currency: "EUR", minimumFractionDigits: c % 100 ? 2 : 0, maximumFractionDigits: 2 }).format(c / 100);
  const giorno = (ts) => new Date(ts * 1000).toLocaleDateString(lingua(), { day: "numeric", month: "long" });
  const attesa = (ms) => new Promise((r) => setTimeout(r, ms));
  const DESTRA = /^(ar|he|fa|ur|ps|ckb|sd|ug|dv|yi)\b/;

  // ---- le orbite: quella del simbolo di Jack (uso.js), --uso da 0 a 100
  let quanti = 0;
  const linea = (o, classe, spessa, altro = "") => `<path class="${classe}" d="M${o.rx} 0A${o.rx} ${o.ry} 0 1 1 ${-o.rx} 0A${o.rx} ${o.ry} 0 1 1 ${o.rx} 0Z" pathLength="100" stroke-width="${spessa}"${altro}/>`;
  // taglio: [da, alto] di mezza orbita, perche' una meta' stia dietro al telefonino e l'altra davanti.
  function giro(classe, largo, alto, gira, o, taglio) {
    const id = `opera-${++quanti}`, l = o.rx + 14, a = o.ry + 14, el = crea("div");
    const corpo = `<g mask="url(#${id}m)">${linea(o, "uso-via", o.via, ` style="stroke:url(#${id}f)"`)}${linea(o, "uso-fatta", o.fatta)}</g>${linea(o, "uso-pianeta", 2 * o.pianeta)}`;
    el.innerHTML = `<svg class="${classe}" viewBox="${-largo / 2} ${-alto / 2} ${largo} ${alto}" aria-hidden="true"><linearGradient id="${id}f" x1="0" y1="0" x2="0" y2="1"><stop class="uso-dietro" offset="0"/><stop class="uso-davanti" offset="1"/></linearGradient>`
      + `<g class="uso-orbita" transform="rotate(${-gira})"><mask id="${id}m" maskUnits="userSpaceOnUse" x="${-l}" y="${-a}" width="${2 * l}" height="${2 * a}"><rect x="${-l}" y="${-a}" width="100%" height="100%" fill="#fff"/>${linea(o, "uso-aria", 2 * (o.pianeta + o.aria))}</mask>`
      + (taglio ? `<clipPath id="${id}c"><rect x="${-l}" y="${taglio[0]}" width="${2 * l}" height="${taglio[1]}"/></clipPath><g clip-path="url(#${id}c)">${corpo}</g>` : corpo) + "</g></svg>";
    return el.firstChild;
  }
  const ANELLO = { rx: 151, ry: 47, via: 1.8, fatta: 3.6, pianeta: 8, aria: 3 };
  // Un'orbita con un numero in mezzo: il saldo nella pagina Credito.
  function orbita() {
    const grande = crea("b"), sotto = crea("small"), el = crea("div", "opera-orbita uso-limite", giro("", 268, 156, 15, { rx: 118, ry: 55, via: 1.6, fatta: 3.2, pianeta: 7, aria: 3 }), crea("div", "opera-mezzo", grande, sotto));
    el.dice = (a, b) => { grande.textContent = a; grande.className = a.length > 8 ? "lungo" : ""; sotto.textContent = b; };
    el.va = (n) => el.style.setProperty("--uso", n);
    return el;
  }

  // ---- le bozze vere, in piccolo: ognuna nel suo shadow DOM, con lo stesso foglio di stile delle pagine finite
  let foglio = null;
  async function vesti(radice) {
    foglio ||= fetch("/static/siti.css").then((r) => { if (!r.ok) throw 0; return r.text(); }).then((t) => { try { const f = new CSSStyleSheet(); f.replaceSync(t); return f; } catch { return t; } });
    try {
      const f = await foglio;
      if (typeof f === "string") { const s = crea("style"); s.textContent = f; radice.prepend(s); } else radice.adoptedStyleSheets = [f];
    } catch { foglio = null; }
  }
  function carattere(url) {
    if (!url || document.querySelector(`link[href="${CSS.escape(url)}"]`)) return;
    const l = crea("link"); l.rel = "stylesheet"; l.href = url;
    document.head.append(l);
  }
  // I pezzi li scrive app/siti.py coi testi gia' resi innocui; qui si toglie comunque quello che potrebbe girare.
  function pulito(html) {
    const t = crea("template");
    t.innerHTML = html;
    for (const n of t.content.querySelectorAll("*")) {
      if (/^(script|iframe|object|embed|link|style|base|meta)$/i.test(n.localName)) { n.remove(); continue; }
      for (const a of [...n.attributes]) if (/^on/i.test(a.name) || /^\s*javascript:/i.test(a.value)) n.removeAttribute(a.name);
    }
    return t.content;
  }
  function telefonino(fai) {
    const dentro = crea("div", "opera-dentro"), b = premi(dentro, "opera-bozza", () => fai(b)), radice = dentro.attachShadow({ mode: "open" });
    vesti(radice);
    b.riempi = (d, l) => {
      carattere(d.caratteri);
      const sito = crea("div", d.classi);
      sito.style.cssText = `--alto:459px;${d.tinta}`;
      sito.lang = l;
      sito.dir = DESTRA.test(l) ? "rtl" : "ltr";
      sito.inert = true;
      for (const p of d.pezzi) sito.append(pulito(p));
      radice.querySelector(".sito")?.remove();
      radice.append(sito);
      Object.assign(b, { stile: d.id, nome: d.nome, sito });
    };
    b.su = (p) => dentro.style.setProperty("--su", p ? Math.max(0, Math.min(p.offsetTop - (459 - p.offsetHeight) / 2, b.sito.scrollHeight - 459)) : 0);
    return b;
  }

  // Il palco: tre bozze da scegliere, poi l'anello intorno a quella scelta.
  function scena(s) {
    const el = crea("div", "opera-scena"), [dietro, davanti] = [["dietro", [-70, 70.4]], ["davanti", [0, 70]]].map(([c, t]) => giro(`opera-anello ${c}`, 344, 200, 13, ANELLO, t));
    const telefoni = [];
    let scelto = 0, da = null;
    el.append(dietro, davanti);
    el.va = (n) => el.style.setProperty("--uso", s.quanto = n);
    el.scelto = () => telefoni[scelto];
    el.scegli = (i) => {
      scelto = (i + telefoni.length) % telefoni.length;
      telefoni.forEach((b, j) => {
        b.dataset.p = (j - scelto + telefoni.length) % telefoni.length; // 0 davanti, 1 a destra, 2 a sinistra
        b.setAttribute("aria-label", tr(`Apri ${b.nome || s.v.nome}`));
      });
      s.nome.textContent = tr(telefoni[scelto].nome);
    };
    el.metti = (v) => {
      if (v.stili.length > 1) for (const b of telefoni.filter((x) => !v.stili.some((d) => d.id === x.stile))) { telefoni.splice(telefoni.indexOf(b), 1); b.remove(); }
      for (const d of v.stili) {
        let b = telefoni.find((x) => x.stile === d.id);
        if (!b) {
          b = telefonino((x) => (x === telefoni[scelto] ? apri(s) : el.scegli(telefoni.indexOf(x))));
          telefoni.push(b);
          davanti.before(b);
        }
        b.vera?.remove();
        b.vera = null;
        b.riempi(d, v.lingua);
        b.su(null);
      }
      el.scegli(Math.max(0, telefoni.findIndex((x) => x.stile === v.stile)));
    };
    el.gira = (si) => { el.classList.toggle("in-orbita", si); if (!si) el.classList.remove("chiusa", "cammina"); };
    el.daCapo = () => { el.classList.add("subito"); el.va(0); void el.offsetWidth; el.classList.remove("subito", "chiusa"); };
    // Un giro intero e veloce: pagato, una modifica fatta, una prenotazione arrivata.
    el.lampo = async () => { if (fermo()) return el.va(100); el.daCapo(); el.classList.add("cammina"); el.va(100); await attesa(1500); el.classList.remove("cammina"); el.classList.add("chiusa"); };
    el.addEventListener("touchstart", (e) => { da = e.touches[0].clientX; }, { passive: true });
    el.addEventListener("touchend", (e) => {
      const d = e.changedTouches[0].clientX - da;
      if (telefoni.length > 1 && Math.abs(d) > 34 && !el.classList.contains("in-orbita")) el.scegli(scelto + (d < 0 ? 1 : -1));
    }, { passive: true });
    return el;
  }

  // ---- la scheda. s: { id, el, v (quello che dice il server), scena, sotto, dopo }
  const schede = new Map();
  const viste = new Map(); // l'ultima vista di ogni lavoro: riaprendo la chat la scheda c'e' subito
  const passo = (testo) => crea("p", "opera-passo", testo);
  const nota = (testo, classe = "") => testo && crea("p", `opera-nota ${classe}`, testo);
  const fila = (...bottoni) => { const b = bottoni.filter(Boolean); return crea("div", `opera-fila${b.length === 2 ? " due" : ""}`, b); };
  const tocca = (testo, sotto, fai, classe = "") => premi([crea("span", "", testo), piccolo(sotto)].filter(Boolean), `opera-b ${classe}`, fai);
  function sotto(s, ...pezzi) {
    s.sotto.replaceChildren(...pezzi.flat().filter(Boolean));
    if (!s.ferma && typeof Fondo !== "undefined") Fondo.accompagna();
  }
  // Da quando tocchi la scheda la chat non insegue piu' il fondo: si guarda il pianeta. La si riporta tutta a vista solo se ne esce.
  function aVista(s) {
    s.ferma = true;
    if (typeof Fondo !== "undefined") Fondo.lascia();
    const carta = s.el.firstElementChild, lista = document.getElementById("messaggi");
    if (!carta || !lista) return;
    const c = carta.getBoundingClientRect(), l = lista.getBoundingClientRect(), su = l.top + 12, giu = l.bottom - 12;
    const di = c.top < su || c.height > giu - su ? c.top - su : c.bottom > giu ? c.bottom - giu : 0;
    if (Math.abs(di) > 4) lista.scrollBy({ top: di, behavior: fermo() ? "auto" : "smooth" });
  }

  const SOTTO = new Set(["accendi", "spegni", "volantino"]); // cambiano la scheda di sotto: lo schermo resta dov'e'
  async function chiama(s, azione, corpo = {}) {
    if (s.occupata) return null;
    s.occupata = true;
    s.el.classList.add("aspetta");
    const tipo = s.el.dataset.tipo;
    let r;
    try { r = await api(`/api/opere/${s.id}/${azione}`, { json: tipo ? { ...corpo, tipo, conv: conversazioneAttivaId } : corpo }); } finally { s.occupata = false; s.el.classList.remove("aspetta"); }
    if (r.ok) { const v = await r.json(); s.ferma = true; applica(s, v); if (!SOTTO.has(azione)) aVista(s); window.JackCredito?.rileggi(); return v; }
    const e = r.status === 409 ? await r.json().catch(() => ({})) : { error: await erroreDa(r) };
    return { errore: e.error || "Non è andata: riprova.", manca: e.manca || 0, serve: e.serve || "" };
  }
  // Il bottone di un'azione: se non riesce lo dice, e se manca credito apre la ricarica.
  async function fai(s, azione, corpo, poi) {
    const v = await chiama(s, azione, corpo);
    if (!v?.errore) return v;
    if (v.manca && window.JackCredito) window.JackCredito.aggiungi({ manca: v.manca, lavoro: s.id, stile: corpo?.stile || "", poi: poi || (() => fai(s, azione, corpo)) });
    else if (v.serve) datiVeri(s, v.errore, () => fai(s, azione, corpo));
    else avviso(v.errore, 6000);
    return null;
  }

  async function rileggi(s) {
    const tipo = s.el.dataset.tipo, r = await api(`/api/opere/${s.id}${tipo ? `?tipo=${tipo}` : ""}`);
    if (r.ok) return applica(s, await r.json());
    if (tipo) return s.v || s.el.remove();
    if (r.status === 404) { viste.delete(s.id); s.el.classList.remove("vuota"); s.el.replaceChildren(crea("h3", "", s.el.dataset.nome || ""), nota(tr("Questo lavoro non c'è più."))); }
  }
  const parte = (v, vivo) => JSON.stringify(vivo ? [v.stato, v.vivo, v.volantino, v.figli] : { ...v, passati: 0, vivo: v.vivo?.acceso, volantino: 0, figli: 0, detto: 0 });
  function applica(s, v) {
    const prima = s.v;
    s.v = v;
    viste.set(v.id, v);
    if (TESTI[v.tipo]) { if (!prima || parte(prima) !== parte(v)) aFondo(s, prima); return; }
    if (!s.scena) prepara(s);
    if (!prima || parte(prima) !== parte(v)) mostra(s, prima);
    if (!prima || parte(prima, true) !== parte(v, true)) seguito(s, prima);
  }
  function prepara(s) {
    s.titolo = crea("h3");
    s.parti = crea("p", "opera-parti");
    s.nome = crea("p", "opera-stile");
    s.scena = scena(s);
    s.sotto = crea("div", "opera-sotto");
    s.dopo = crea("div", "opera-dopo");
    s.el.classList.remove("vuota");
    s.el.replaceChildren(crea("article", "opera-carta", s.titolo, s.parti, s.scena, s.sotto), s.dopo);
  }

  function mostra(s, prima) {
    const { v } = s;
    clearInterval(s.tic);
    s.turno = (s.turno || 0) + 1;
    s.titolo.textContent = v.titolo;
    s.parti.textContent = v.sezioni.filter(Boolean).join(", ");
    s.scena.classList.remove("cammina");
    ({ bozze: offri, semplice, lavora, pronto, tenuto, fermo: fermato, errore: nonRiuscito, lasciato })[v.stato]?.(s, prima);
  }
  // Fuori dal lavoro restano le bozze: ferme, senza anello.
  function bozze(s) { s.scena.gira(false); s.scena.va(0); s.scena.metti(s.v); }

  function minuti(v) {
    const n = Math.round(v.dura / 60);
    return n > 1 ? tr(`Circa ${n} minuti, una modifica compresa.`) : tr("Circa un minuto, una modifica compresa.");
  }
  const comincia = (s, semplice) => fai(s, "inizia", { stile: s.scena.scelto().stile, semplice: !!semplice });
  function offri(s) {
    const { v } = s, o = v.offerta, manca = o.prezzo - o.saldo;
    bozze(s);
    let info = minuti(v), si;
    if (o.come === "paga" && manca > 0) {
      const p = window.JackCredito?.pacco(manca);
      info = tr(`Hai ${E(o.saldo)}: parto solo se basta per finire.`);
      si = window.dalNegozio?.() ? null : tocca(p ? tr(`Aggiungi ${E(p.paga)} e finiscilo`) : tr("Aggiungi credito"), p && tr(`Dopo te ne restano ${E(o.saldo + p.da - o.prezzo)}`),
        () => window.JackCredito?.aggiungi({ manca, lavoro: v.id, stile: s.scena.scelto().stile, poi: () => comincia(s) }), "si");
    } else if (o.come === "paga") si = tocca(tr(`Finiscilo così per ${E(o.prezzo)}`), o.no > 0 ? tr("Paghi solo se ti piace") : tr("Questo mese hai già detto di no tre volte"), () => comincia(s), "si");
    else si = tocca(tr("Finiscilo così"), o.come === "gratis" ? tr("Per ora è gratis") : o.percento ? tr(`Compreso: circa il ${o.percento}% della settimana`) : tr("Compreso nel tuo piano"), () => comincia(s), "si");
    sotto(s, s.nome, nota(info, "centro"), si, o.come === "paga" && premi(tr("Versione semplice, gratis"), "opera-b leggero", () => comincia(s, true)));
  }

  // ---- il lavoro: il pianeta gira, il sito si costruisce
  const PASSI = { sito: ["Scrivo i testi", "Sistemo le sezioni", "Ricontrollo tutto"], app: ["Scrivo le regole", "Disegno le schermate", "Ricontrollo tutto"] };
  const UNO = { cambia: "Cambio quello che hai chiesto", stile: "Cambio lo stile", correggi: "Correggo quello che non va" };
  // Il pianeta avanza col tempo che ci vuole di solito, e rallenta senza mai arrivare: in cima ci arriva quando il lavoro c'e'.
  function cammina(s, passi, dura, gia, costruisce) {
    const dal = Date.now() - gia * 1000;
    let giri = 0;
    s.scena.gira(true);
    if (!gia) s.scena.daCapo();
    s.passo = passo("");
    const pezzi = costruisce ? [...s.scena.scelto().sito.children] : [];
    for (const p of pezzi.slice(1)) p.style.display = "none";
    const batti = () => {
      if (!s.el.isConnected) return clearInterval(s.tic);
      const t = (Date.now() - dal) / 1000, n = 92 * (1 - Math.exp((-1.7 * t) / dura));
      s.scena.va(n);
      s.passo.textContent = tr(passi[Math.min(passi.length - 1, Math.floor((t / dura) * passi.length))]);
      const p = pezzi.slice(1).find((x, i) => x.style.display && t > (dura * (i + 1)) / (pezzi.length + 1));
      if (p) appare(s, p);
      if (++giri % 4 === 0 && t > 8 && !document.hidden && s.v.stato === "lavora") rileggi(s); // se la diretta non arriva
    };
    s.scena.classList.add("cammina");
    batti();
    s.tic = setInterval(batti, 1500);
  }
  function appare(s, p) {
    p.style.display = "";
    if (fermo()) return;
    p.animate([{ opacity: 0, transform: "translateY(46px)" }, { opacity: 1, transform: "none" }], { duration: 600, easing: "cubic-bezier(.2,.7,.2,1)" });
    s.scena.scelto().su(p);
  }
  function lavora(s, prima) {
    const { v } = s, tutto = v.cosa === "tutto", paga = v.come === "paga";
    if (!prima || tutto || v.cosa === "stile") s.scena.metti(v);
    cammina(s, UNO[v.cosa] ? [UNO[v.cosa]] : PASSI[v.tipo] || PASSI.sito, tutto || v.tipo === "app" ? v.dura : 30, v.passati, tutto);
    const soldi = !tutto ? tr("Non paghi altro.") : v.offerta.no > 0 ? tr(`${E(v.offerta.prezzo)} messi da parte. Li paghi solo se ti piace.`) : tr(`${E(v.offerta.prezzo)} messi da parte. Li paghi quando ho finito.`);
    sotto(s, s.passo, nota(paga ? soldi : tr("Puoi chiudere: ti avviso io."), "centro"), ferma(s, paga && tutto));
  }
  function ferma(s, paga) {
    const f = crea("div", "opera-fila");
    const normale = () => { f.className = "opera-fila"; f.replaceChildren(premi(tr("Ferma"), "opera-b", chiedi)); };
    const chiedi = () => { f.className = "opera-fila due"; f.replaceChildren(premi(tr("Continua"), "opera-b", normale), tocca(tr("Fermati"), paga && tr("Non paghi niente"), () => fai(s, "ferma"))); };
    normale();
    return f;
  }
  // Il lavoro e' arrivato: le sezioni vere compaiono una alla volta, e il pianeta chiude il giro.
  async function costruisci(s) {
    const mio = s.turno, da = Math.min(s.quanto || 0, 92);
    s.scena.metti(s.v);
    s.scena.gira(true);
    if (!fermo() && !document.hidden) {
      const pezzi = [...s.scena.scelto().sito.children];
      for (const p of pezzi.slice(1)) p.style.display = "none";
      for (let i = 1; i < pezzi.length; i++) {
        appare(s, pezzi[i]);
        s.scena.va(da + ((100 - da) * i) / pezzi.length);
        await attesa(560);
        if (mio !== s.turno || !s.el.isConnected) return false;
      }
    }
    s.scena.scelto().su(null);
    return true;
  }
  // Un'app finita gira davvero dentro il telefonino. Prima si prova di nascosto (si apre, si toccano i suoi bottoni): se qualcosa non va
  // Jack la corregge, se no si riapre pulita.
  function vera(s, prova) {
    const b = s.scena.scelto(), f = crea("iframe", "opera-vera");
    if (!prova && b.vera?.dataset.v === `${s.v.v}`) return "";
    b.vera?.remove();
    f.style.opacity = 0;
    f.setAttribute("sandbox", "allow-scripts allow-forms" + (prova ? "" : " allow-modals")); // «Stampa» si apre quando la usa lui, non mentre Jack la prova
    f.setAttribute("scrolling", "no"); // nel telefonino niente barra di lato
    f.tabIndex = -1;
    f.title = s.v.nome;
    f.src = `/opere/${s.id}/pagina?v=${s.v.v}${prova ? "&prova=1" : ""}`;
    b.vera = f;
    if (!prova) {
      f.dataset.v = s.v.v;
      f.addEventListener("load", () => { f.style.opacity = ""; }, { once: true });
      b.append(f);
      return "";
    }
    return new Promise((fatto) => {
      const basta = (errore) => { removeEventListener("message", ascolta); clearTimeout(tardi); fatto(errore); };
      const ascolta = (e) => { if (e.source === f.contentWindow && e.data) { if (e.data.jack === "errore") basta(String(e.data.testo || "?")); else if (e.data.jack === "pronta") basta(""); } };
      const tardi = setTimeout(basta, 8000, "");
      addEventListener("message", ascolta);
      b.append(f);
    });
  }
  async function pronto(s, prima) {
    const { v } = s, mio = s.turno;
    s.rotta = false;
    if (prima?.stato === "lavora") { if (!(await costruisci(s))) return; } else { s.scena.metti(v); s.scena.gira(true); }
    if (v.tipo === "app") {
      s.scena.va(95);
      sotto(s, passo(tr("La provo")));
      const errore = await vera(s, true);
      if (mio !== s.turno) return;
      if (errore) { const dopo = await chiama(s, "errore", { testo: errore }); if (mio !== s.turno) return; s.rotta = !!dopo; }
      vera(s);
    }
    finito(s);
  }
  function finito(s) {
    const { v } = s, paga = v.come === "paga", n = Math.round(v.tempo / 60);
    const fatto = v.rifatto ? tr("Rifatto. Ti piace adesso?") : n > 1 ? tr(`Finito in ${n} minuti. Ti piace?`) : v.tempo < 50 && v.tempo > 1 ? tr(`Finito in ${v.tempo} secondi. Ti piace?`) : tr("Finito in un minuto. Ti piace?");
    s.scena.va(100);
    s.scena.classList.add("chiusa");
    sotto(s, passo(fatto), nota(s.rotta || v.male ? tr("Qualcosa può non funzionare ancora: provalo bene prima di tenerlo.") : tr("Toccalo per aprirlo."), "centro"),
      fila(v.rifatto && puoDireNo(v) ? premi(paga ? tr("Lascia stare, non pago") : tr("Lascia stare"), "opera-b", () => fai(s, "lascia")) : premi(tr("Non mi convince"), "opera-b", () => cosaCambio(s)),
        tocca(tr("Lo tengo"), paga ? E(v.offerta.prezzo) : v.come === "piano" ? tr("Compreso nel tuo piano") : "", () => fai(s, "tieni"), "si")));
  }
  const puoDireNo = (v) => v.come !== "paga" || v.offerta.no > 0;

  // ---- cambiare qualcosa
  const FRECCIA = '<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>';
  function campo(invia) {
    const t = crea("textarea"), b = crea("button", "opera-invia", icona(FRECCIA)), f = crea("form", "opera-campo", t, b);
    t.rows = 1;
    t.maxLength = 2000;
    t.placeholder = tr("Titolo più grande…");
    t.setAttribute("aria-label", tr("Cosa cambio?"));
    b.type = "submit";
    b.setAttribute("aria-label", tr("Invia"));
    t.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } });
    f.addEventListener("submit", (e) => { e.preventDefault(); const testo = t.value.trim(); if (testo) invia(testo, f); else t.focus(); });
    setTimeout(() => t.focus({ preventScroll: true }), 30);
    return f;
  }
  function cosaCambio(s) {
    const { v } = s;
    sotto(s, passo(tr("Cosa cambio?")), campo((testo) => fai(s, "rifai", { testo })),
      fila(puoDireNo(v) && premi(v.come === "paga" ? tr("Lascia stare, non pago") : tr("Lascia stare"), "opera-b", () => fai(s, "lascia")), premi(tr("Prova un altro stile"), "opera-b", () => fai(s, "rifai"))));
  }
  // Una modifica a un lavoro gia' tenuto: la prima e' compresa, le altre hanno il loro prezzo. Il server risponde quando e' fatta.
  function modifica(s) {
    s.ferma = true;
    const { v } = s, prezzo = v.modifica?.come === "paga" && v.cambi ? E(v.modifica.prezzo) : "";
    sotto(s, passo(tr("Cosa cambio?")), campo(async (testo) => {
      cammina(s, [UNO.cambia], v.tipo === "app" ? v.dura : 30, 0);
      sotto(s, s.passo);
      const dopo = await fai(s, "modifica", { testo });
      clearInterval(s.tic);
      if (dopo) { s.detto = dopo.detto; s.scena.lampo(); }
      mostra(s, s.v);
      s.detto = "";
    }), nota(prezzo ? tr(`Questa modifica costa ${prezzo}.`) : v.modifica?.come === "paga" ? tr("La prima è compresa") : "", "centro"), premi(tr("Annulla"), "opera-b leggero", () => mostra(s, s.v)));
  }

  // ---- com'e' andata
  function tenuto(s, prima) {
    const { v } = s, m = v.modifica, cambia = tocca(tr("Modifica"), m?.come !== "paga" ? "" : v.cambi ? E(m.prezzo) : tr("La prima è compresa"), () => modifica(s));
    if (prima?.stato !== "tenuto" || prima.v !== v.v || prima.stile !== v.stile || !s.scena.scelto()) s.scena.metti(v);
    s.scena.gira(true);
    if (v.tipo === "app") vera(s);
    if (prima?.stato === "pronto") s.scena.lampo(); else if (!s.scena.classList.contains("cammina")) { s.scena.va(100); s.scena.classList.add("chiusa"); }
    sotto(s, passo(s.detto ? tr(s.detto) : v.pagato ? tr(`Pagato ${E(v.pagato)}. È tuo.`) : tr("È tuo.")), v.avviso && nota(tr(v.avviso), "centro"),
      v.mancano.length > 0 && crea("div", "opera-manca", crea("p", "", tr("Mancano i tuoi dati veri.")), premi(tr("Aggiungili"), "opera-b", () => datiVeri(s))),
      ...(v.percorso && !v.vivo?.acceso ? [fila(premi(tr("Apri"), "opera-b", () => apri(s)), premi(tr("Condividi"), "opera-b", () => condividi(v))), cambia] : [fila(premi(tr("Apri"), "opera-b", () => apri(s)), cambia)]));
  }
  function semplice(s, prima) {
    const { v } = s;
    s.scena.metti(v);
    s.scena.gira(true);
    if (prima) s.scena.lampo(); else s.scena.va(100);
    sotto(s, passo(tr("Fatto, gratis.")), v.avviso && nota(tr(v.avviso), "centro"), fila(premi(tr("Apri"), "opera-b", () => apri(s)), v.percorso && premi(tr("Condividi"), "opera-b", () => condividi(v))),
      tocca(tr("Lo voglio fatto bene"), v.offerta.come === "paga" ? E(v.offerta.prezzo) : "", () => fai(s, "bozze"), "si"));
  }
  const gli = (testo) => testo.replace(/\bI (?=0,\d\d\s€ sono)/i, (x) => (x === "I " ? "G" : "g") + "li "); // «gli 0,20 €»: zero vuole «gli»
  const tornaAlleBozze = (s) => premi(tr("Torna alle bozze"), "opera-b", () => fai(s, "bozze"));
  function lasciato(s) {
    bozze(s);
    sotto(s, crea("p", "centro", s.v.come === "paga" ? gli(tr(`Va bene, non paghi niente. I ${E(s.v.offerta.prezzo)} sono di nuovo nel tuo credito.`)) : s.v.come === "piano" ? tr("Va bene, non conta nella tua settimana.") : tr("Va bene.")), tornaAlleBozze(s));
  }
  function fermato(s) {
    bozze(s);
    sotto(s, passo(tr("Mi sono fermato.")), nota(s.v.come === "paga" ? gli(tr(`Non paghi niente: i ${E(s.v.offerta.prezzo)} sono di nuovo nel tuo credito.`)) : tr("Quando vuoi ricomincio."), "centro"), tornaAlleBozze(s));
  }
  function nonRiuscito(s) {
    const paga = s.v.come === "paga";
    bozze(s);
    sotto(s, passo(paga ? tr("Non paghi niente") : tr("Non ci sono riuscito")), nota(paga ? gli(tr(`Questa volta non ci sono riuscito. I ${E(s.v.offerta.prezzo)} sono di nuovo nel tuo credito, e le bozze restano tue.`)) : tr("Le bozze restano qui: riprova tra poco."), "centro"),
      fila(tornaAlleBozze(s), tocca(tr("Riprova"), paga ? tr("Stesso prezzo") : "", () => fai(s, "inizia", { stile: s.v.stile }), "si")));
  }

  // Indirizzo, telefono, orari: li mette il programma, subito e senza pagare.
  const DATI = { nome: "Nome", indirizzo: "Indirizzo", telefono: "Telefono", email: "Email", orari: "Orari" };
  function datiVeri(s, perche, poi) {
    const { v } = s, f = crea("form", "opera-dati"), quali = [...new Set(["nome", ...v.mancano, ...(poi ? ["telefono", "email"] : []), ...Object.keys(v.dati)])].filter((k) => DATI[k]);
    f.append(...quali.map((k) => {
      const i = crea("input"), etichetta = crea("label", "", tr(DATI[k]), i);
      Object.assign(i, { name: k, maxLength: 160, value: k === "nome" ? v.nome : v.dati[k] || "", type: k === "telefono" ? "tel" : k === "email" ? "email" : "text", autocomplete: "off" });
      return etichetta;
    }));
    const si = crea("button", "opera-b si", tr("Salva"));
    si.type = "submit";
    f.append(fila(premi(tr("Annulla"), "opera-b", () => mostra(s, s.v)), si));
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fatto = await fai(s, "dati", Object.fromEntries(new FormData(f)));
      if (fatto) { s.scena.lampo(); poi?.(); }
    });
    sotto(s, passo(tr("I tuoi dati veri")), perche && nota(tr(perche), "centro"), f);
    aVista(s);
    (f.querySelector("input:placeholder-shown") || [...f.querySelectorAll("input")].find((i) => !i.value) || f.querySelector("input"))?.focus({ preventScroll: true });
  }

  // ---- dopo: il sito vivo e il volantino uguale
  const ARRIVI = { prenota: ["Prenotazioni", "le prenotazioni"], iscriviti: ["Iscrizioni", "le iscrizioni"], partecipa: ["Risposte", "le risposte"], scrivi: ["Messaggi", "i messaggi"] };
  const indirizzo = (v, percorso) => new URL(percorso, v.base || location.origin).href;
  function seguito(s) {
    const { v } = s, w = v.vivo;
    if (v.stato !== "tenuto" || !w) return s.dopo.replaceChildren();
    const testa = crea("div", "opera-vivo"), arrivi = ARRIVI[v.che];
    if (w.acceso) {
      const vai = crea("a", "", w.percorso.split("/").pop()), leva = premi("", "opera-leva", () => fai(s, "spegni"));
      Object.assign(vai, { href: indirizzo(v, w.percorso), target: "_blank", rel: "noopener" });
      leva.setAttribute("role", "switch");
      leva.setAttribute("aria-checked", "true");
      leva.setAttribute("aria-label", tr("Online"));
      const conta = (n, nome, nuove, apre) => { const c = crea(apre ? "button" : "div", nuove ? "nuove" : "", crea("b", "", new Intl.NumberFormat(lingua()).format(n)), crea("span", "", tr(nome))); if (apre) c.addEventListener("click", () => arrivati(s)); return c; };
      testa.append(crea("div", "opera-online", crea("i"), crea("b", "", tr("Online")), vai, leva),
        crea("div", "opera-cifre", arrivi && conta(w.quante, arrivi[0], w.nuove, true), conta(w.visite, "Visite")),
        nota(w.come === "gratis" ? tr("Per ora è gratis. Lo spegni quando vuoi.") : w.come === "piano" ? tr("Un sito vivo è compreso nel tuo piano. Lo spegni quando vuoi.") : tr(`Compreso fino al ${giorno(w.fino)}, poi ${E(w.prezzo)} al mese dal tuo credito. Lo spegni quando vuoi.`)),
        fila(arrivi && premi(tr("Fai finta di essere un cliente"), "opera-b", () => apri(s, w.percorso)), premi(tr("Condividi"), "opera-b", () => condividi(v, w.percorso))));
    } else {
      const gia = w.fino && !w.finito;
      testa.append(crea("h3", "", tr("Tienilo vivo")),
        nota(v.che === "prenota" ? tr("Ha un indirizzo suo, le prenotazioni ti arrivano sul telefono e lo aggiorni scrivendo a me.") : tr("Ha un indirizzo suo, i messaggi ti arrivano sul telefono e lo aggiorni scrivendo a me.")),
        tocca(tr("Accendilo"), w.come === "gratis" ? tr("Per ora è gratis") : w.come === "piano" ? tr("Compreso nel tuo piano") : gia ? tr(`Già pagato fino al ${giorno(w.fino)}`) : w.fino ? tr(`${E(w.prezzo)} per un altro mese`) : tr(`Il primo mese è compreso, poi ${E(w.prezzo)} al mese`), () => fai(s, "accendi"), "si"),
        nota(tr("Se no, hai comunque il link gratis da mandare a chi vuoi."), "centro"));
    }
    const figli = (v.figli || []).map((id) => { const f = crea("div", "opera"); f.dataset.opera = id; return f; });
    const altra = !figli.length && v.volantino && crea("div", "opera-altra", crea("div", "", tr("Volantino uguale al sito"), piccolo(tr("Pronto da stampare o mandare"))),
      premi(v.volantino.come === "paga" ? E(v.volantino.prezzo) : tr("Fallo"), "opera-b", () => fai(s, "volantino", { titolo: tr(`Volantino: ${v.nome}`) })));
    s.dopo.replaceChildren(...[!w.acceso && !w.fino && crea("p", "", tr("Se vuoi, adesso posso fare anche questo:")), crea("article", "opera-carta", testa, altra), ...figli].filter(Boolean));
    figli.forEach(monta);
    if (!s.ferma && typeof Fondo !== "undefined") Fondo.accompagna();
  }

  // ---- aprire, condividere, leggere chi ha scritto
  const CROCE = '<path d="M6 6l12 12M18 6 6 18"/>', FUORI = '<circle cx="18" cy="5" r="2.6"/><circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="19" r="2.6"/><path d="m8.3 10.7 7.4-4.4M8.3 13.3l7.4 4.4"/>';
  const STAMPA = '<path d="M7 9V4h10v5M7 17H4v-6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v6h-3M7 14h10v6H7z"/>', TEL = '<rect x="7" y="3" width="10" height="18" rx="2.4"/><path d="M11 18h2"/>', PC = '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M9 20h6M12 16v4"/>';
  function finestra(classe, titolo, ...azioni) {
    const d = crea("dialog", `qz opera-finestra ${classe}`), x = premi(icona(CROCE), "opera-tondo", () => d.chiudi());
    x.setAttribute("aria-label", tr("Chiudi"));
    d.append(crea("div", "opera-barra", x, crea("b", "", titolo), ...azioni));
    d.chiudi = () => { // anche col tasto Indietro (chat-avvio.js)
      if (d.classList.contains("esce")) return;
      d.classList.add("esce");
      setTimeout(() => { d.close(); d.remove(); }, fermo() ? 0 : 200);
    };
    d.addEventListener("cancel", (e) => { e.preventDefault(); d.chiudi(); });
    d.addEventListener("click", (e) => { if (e.target === d) d.chiudi(); });
    document.body.append(d);
    d.showModal();
    return d;
  }
  const azione = (disegno, nome, fai) => { const b = premi(icona(disegno), "opera-tondo", () => fai(b)); b.setAttribute("aria-label", tr(nome)); b.title = tr(nome); return b; };
  function apri(s, vivo) {
    const { v } = s, bozza = ["bozze", "fermo", "errore", "lasciato"].includes(v.stato);
    const pagina = `/opere/${v.id}/pagina?v=${v.v}${bozza ? `&stile=${s.scena.scelto().stile}` : ""}`;
    if (vivo && v.base) return void open(indirizzo(v, vivo), "_blank", "noopener"); // le app hanno un dominio loro: qui dentro non si aprono
    const quadro = crea("iframe", "opera-quadro"), largo = azione(TEL, "Come si vede sul telefono", (b) => {
      const stretto = quadro.classList.toggle("stretto");
      b.replaceChildren(icona(stretto ? PC : TEL));
      b.setAttribute("aria-label", b.title = tr(stretto ? "Come si vede sul computer" : "Come si vede sul telefono"));
    });
    largo.classList.add("solo-largo");
    const d = finestra("opera-aperta", v.nome, v.tipo !== "app" && largo, v.tipo === "pagina" && azione(STAMPA, "Stampa", () => open(`${pagina}&stampa=1`, "_blank", "noopener")), v.percorso && azione(FUORI, "Condividi", () => condividi(v, vivo)));
    quadro.title = v.nome;
    if (!vivo) quadro.setAttribute("sandbox", "allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads");
    quadro.src = vivo ? `${vivo}#modulo` : pagina;
    d.append(crea("div", "opera-fondo", quadro));
  }
  async function condividi(v, percorso) {
    const url = indirizzo(v, percorso || v.percorso);
    if (navigator.share && isMobile()) {
      try { return await navigator.share({ title: v.nome, url }); } catch (e) { if (e?.name === "AbortError") return; }
    }
    await window.copiaNegliAppunti?.(url);
    avviso("Link copiato.");
  }
  const CESTINO = '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>';
  async function arrivati(s) {
    const { v } = s, d = finestra("opera-foglio", tr(ARRIVI[v.che][0])), lista = crea("div", "opera-arrivi");
    d.append(lista);
    const r = await api(`/api/opere/${v.id}/richieste`, { json: {} });
    const tutte = r.ok ? (await r.json()).richieste : [];
    const vuota = () => nota(tr("Ancora niente. Quando qualcuno scrive, ti avviso subito."), "centro");
    lista.replaceChildren(...(tutte.length ? tutte.map((a) => {
      const contatto = crea("a", "", a.contatto), quando = new Date(a.t * 1000).toLocaleString(lingua(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      contatto.href = a.contatto.includes("@") ? `mailto:${a.contatto}` : `tel:${a.contatto.replace(/[^\d+]/g, "")}`;
      const per = [a.giorno && new Date(`${a.giorno}T12:00`).toLocaleDateString(lingua(), { weekday: "long", day: "numeric", month: "long" }), a.ora, a.persone && (a.persone === 1 ? tr("1 persona") : tr(`${a.persone} persone`))].filter(Boolean).join(", ");
      const via = azione(CESTINO, "Elimina", async () => { riga.remove(); if (!lista.children.length) lista.append(vuota()); await api(`/api/opere/${v.id}/cancella`, { json: { quale: a.id } }); rileggi(s); });
      const riga = crea("article", a.letta ? "" : "nuova", crea("div", "", crea("b", "", a.nome), contatto), per && crea("p", "", per), a.testo && crea("p", "", a.testo), piccolo(quando), via);
      return riga;
    }) : [vuota()]));
    if (tutte.some((a) => !a.letta)) rileggi(s);
  }

  // Una prenotazione arrivata mentre guardi Jack: una striscia in alto, e il pianeta fa un giro.
  function striscia(titolo, testo, fai) {
    document.querySelector(".opera-notifica")?.remove();
    const n = premi([giro("opera-segno", 58, 38, 24, { rx: 25, ry: 12.4, via: 2.4, fatta: 2.7, pianeta: 4.4, aria: 2 }), crea("span", "", crea("b", "", titolo), testo)], "opera-notifica", () => { n.remove(); fai?.(); });
    n.setAttribute("role", "status");
    (document.querySelector("dialog[open]") || document.body).append(n);
    setTimeout(() => n.remove(), 6000);
  }
  async function arriva(e) {
    const s = schede.get(e.id), vai = e.fatta && (await risposta(e, s));
    if (e.arrivo && !document.hidden) striscia(e.arrivo.titolo, e.arrivo.testo, s?.el.isConnected ? () => arrivati(s) : null);
    if (!s?.el.isConnected) return viste.delete(e.id);
    if (e.arrivo) s.scena?.lampo();
    if (!s.occupata) await rileggi(s);
    if (vai) vai();
    window.JackCredito?.rileggi();
  }
  // Prezzi cambiati (credito.js): le schede a schermo si rileggono.
  const aggiorna = () => { for (const s of schede.values()) if (s.el.isConnected) rileggi(s); };
  // Il lavoro che aspettava la ricarica: comincia da solo, anche se la sua scheda non e' ancora a schermo.
  async function parti(id, stile) {
    const r = await api(`/api/opere/${id}/inizia`, { json: { stile } });
    if (!r.ok) return avviso(await erroreDa(r), 6000);
    const v = await r.json(), s = schede.get(id);
    viste.set(id, v);
    if (s?.el.isConnected) { s.ferma = true; applica(s, v); aVista(s); }
    window.JackCredito?.rileggi();
  }

  // ---- la stessa risposta, fatta a fondo (app/a_fondo.py): una riga sotto quella veloce. Toccandola, l'orbita col prezzo in mezzo;
  // alla fine la risposta arriva in fondo alla chat e la scheda torna una riga.
  const TESTI = {
    domanda: ["Vuoi che ci ragioni a fondo?", ["Ci ragiono a fondo", "Ricontrollo i conti", "Scrivo la risposta"]],
    ricerca: ["Vuoi una ricerca completa, con le fonti?", ["Leggo le fonti", "Scrivo la risposta", "Ricontrollo tutto"]],
  };
  const segno = () => giro("opera-segno", 58, 38, 24, { rx: 25, ry: 12.4, via: 2.4, fatta: 2.7, pianeta: 4.4, aria: 2 });
  function inUltima(el) {
    for (let r = el.closest(".riga")?.nextElementSibling; r; r = r.nextElementSibling) if (r.classList.contains("riga") && !r.classList.contains("riga-nota")) return false;
    return true;
  }
  function riga(s, testo, altro, bottone, piena) {
    const r = crea("div", "opera-invito", segno(), crea("p", "", testo, piccolo(altro)), bottone);
    r.style.setProperty("--uso", piena ? 100 : 0);
    s.scena = null;
    s.el.replaceChildren(r);
  }
  function aFondo(s, prima) {
    const { v } = s, o = v.offerta, paga = v.come === "paga", serve = v.rende && premi(tr("Non mi è servita"), "opera-b", () => fai(s, "serve"));
    clearInterval(s.tic);
    s.el.classList.remove("vuota");
    s.el.classList.toggle("invito", v.stato === "offerta");
    if (v.stato === "offerta" && (o.come !== "paga" || !inUltima(s.el))) return s.el.remove();
    if (v.stato === "lavora") {
      s.scena = Object.assign(orbita(), { gira() {}, daCapo() { this.va(0); } });
      s.sotto = crea("div", "opera-sotto");
      s.scena.dice(paga ? E(o.prezzo) : "", paga ? tr("messi da parte") : tr("Compreso nel tuo piano"));
      s.el.replaceChildren(crea("article", "opera-carta", s.scena, s.sotto));
      cammina(s, TESTI[v.tipo][1], v.dura, v.passati);
      return sotto(s, s.passo, nota(tr("Puoi chiudere: ti avviso io."), "centro"), ferma(s, paga));
    }
    if (v.stato === "tenuto" && prima?.stato === "lavora" && s.scena) {
      s.scena.va(100);
      s.scena.classList.add("chiusa");
      if (paga) s.scena.dice(E(v.pagato), tr("pagati ora"));
      return sotto(s, passo(tr("La risposta è qui sotto.")), serve && nota(tr("Ti è servita?"), "centro"), serve);
    }
    if (v.stato === "tenuto") return riga(s, tr("La risposta è qui sotto."), v.pagato ? E(v.pagato) : "", serve, true);
    if (v.stato === "reso") return riga(s, gli(tr(`Va bene, non paghi niente. I ${E(o.prezzo)} sono di nuovo nel tuo credito.`)));
    const male = v.stato === "errore";
    riga(s, male ? tr("Questa volta non ci sono riuscito: non paghi niente.") : tr(TESTI[v.tipo][0]), !male && (o.no > 0 ? tr("Se non ti serve, non paghi") : tr("Questo mese hai già detto di no tre volte")),
      tocca(male ? tr("Riprova") : tr("Fallo"), o.come === "paga" && E(o.prezzo), () => fai(s, "inizia"), "si"));
  }
  // La risposta e' nella chat: si aggiunge in fondo senza ridisegnare il resto. Chi guardava la scheda la vede cominciare; chi e' altrove
  // riceve la striscia in alto.
  async function risposta(e, s) {
    while (inviandoOra && e.c === conversazioneAttivaId) await attesa(700);
    const r = e.c === conversazioneAttivaId && (await api(`/api/conversations/${e.c}/messages`));
    if (!r?.ok || e.c !== conversazioneAttivaId || inviandoOra) return;
    const { messages } = await r.json(), lista = document.getElementById("messaggi"), posto = s?.el.isConnected && s.el.getBoundingClientRect();
    if (messages.length === numMessaggi) return;
    const guarda = posto && posto.bottom > 0 && posto.top < innerHeight;
    if (messages.length !== numMessaggi + 1) return apriConversazione(e.c);
    const m = messages[numMessaggi];
    Fondo.lascia();
    const nuova = aggiungiMessaggio(m.role, m.content, numMessaggi, m.extra?.passi, m.extra?.fonti, m.created_at, m.extra?.ai, m.extra?.ricevute) || lista.querySelector(".riga:last-of-type");
    numMessaggi = messages.length;
    aggiornaPulsantiRigenera();
    const vai = () => (s?.el.isConnected ? s.el : nuova).scrollIntoView({ block: "start", behavior: fermo() ? "auto" : "smooth" });
    if (guarda) return vai;
    striscia(e.nome, tr("Ho finito"), vai);
  }

  // ---- mettere le schede nella chat
  // Dello stesso lavoro resta viva solo l'ultima scheda; le altre diventano una riga che ci porta.
  function attiva(el) {
    const id = el.dataset.opera, tutte = [...document.querySelectorAll(`.opera[data-opera="${CSS.escape(id)}"]`)], ultima = tutte.at(-1);
    for (const x of tutte) if (x !== ultima && !x.classList.contains("vecchia")) {
      x.classList.remove("vuota");
      x.classList.add("vecchia");
      x.replaceChildren(premi([crea("span", "", x.dataset.nome), piccolo(tr("È più sotto"))], "opera-riga", () => [...document.querySelectorAll(`.opera[data-opera="${CSS.escape(id)}"]`)].at(-1).scrollIntoView({ block: "center", behavior: fermo() ? "auto" : "smooth" })));
    }
    if (schede.get(id)?.el === ultima) return;
    for (const [k, x] of schede) if (!x.el.isConnected) { clearInterval(x.tic); schede.delete(k); }
    const s = { id, el: ultima };
    schede.set(id, s);
    if (viste.has(id)) applica(s, viste.get(id));
    rileggi(s);
  }
  // Si preparano poco prima di vederle. Il margine vale solo se la radice e' chi scorre: nella chat scorre #messaggi, non la pagina.
  const occhi = new Map();
  function occhio(el) {
    const root = el.closest("#messaggi");
    if (!occhi.has(root)) occhi.set(root, new IntersectionObserver((voci, o) => { for (const v of voci) if (v.isIntersecting) { o.unobserve(v.target); attiva(v.target); } }, { root, rootMargin: "900px" }));
    return occhi.get(root);
  }
  function monta(el) {
    if (el.dataset.montata) return;
    el.dataset.montata = "1";
    el.classList.add("vuota"); // tiene il posto finche' arriva
    requestAnimationFrame(() => occhio(el).observe(el)); // adesso non e' ancora nella chat: nasce prima il messaggio
  }
  for (const el of document.querySelectorAll(".opera")) monta(el);

  return { monta, arriva, aggiorna, parti, crea, premi, piccolo, icona, orbita, finestra, striscia, E, giorno, lingua };
})();
