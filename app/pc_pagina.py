"""Quello che Jack vede DENTRO una pagina del suo browser (23/12/2026).

Prima leggeva solo i pulsanti fatti «come si deve», e solo quelli della pagina principale: niente riquadri di altri siti (moduli,
avvisi dei cookie), niente componenti chiusi (shadow DOM), niente caselle disegnate a mano, e non sapeva se una casella era
spuntata, se un pulsante era spento o coperto da un avviso. Dopo un clic non si accorgeva del messaggio «Inserisci la data».

Qui ci sono due cose:
- il codice che gira nella pagina (_BASE_JS), in un mondo separato: il sito non lo vede e non lo puo' cambiare;
- le funzioni che ne fanno un elenco per Jack, e dicono che cosa e' cambiato dopo un gesto.
Il collegamento col browser, le mani e i gesti stanno in pc_browser.py. Solo libreria standard: finisce dentro Jack.exe.
"""
from __future__ import annotations

import difflib
import functools
import json
import re
import unicodedata
from collections import Counter

from . import avvisi, date_campo
from .parole_pc import CARICA, CHIUDE, FORSE_LAVORA, LAVORA, MANDA, PAGA, PAGA_PULSANTE, SEGRETO  # noqa: F401

MASSIMO_ELEMENTI = 60
MASSIMO_DOPO = 35         # dopo un'azione l'elenco e' piu' corto
MASSIMO_NUOVI = 6         # quante cose comparse si dicono a parole
SENZA_EFFETTO = "SENZA EFFETTO"

# Il server giudica il nome che scrive Jack, il PC quello vero del pulsante: le parole sono le stesse, in tutte le lingue (parole_pc).
# PAGA vale nel browser di Jack; PAGA_PULSANTE nei programmi dell'utente: li' solo un pulsante che COMINCIA cosi'.

# ------------------------------------------------------------------ il codice che gira nella pagina

_BASE_JS = r"""(() => {
  const SEL = 'a[href],area[href],button,input:not([type=hidden]),textarea,select,summary,video,[role=button],[role=link],[role=tab],' +
    '[role=checkbox],[role=radio],[role=switch],[role=menuitem],[role=menuitemcheckbox],[role=menuitemradio],[role=option],' +
    '[role=treeitem],[role=combobox],[role=textbox],[role=searchbox],[role=slider],[role=spinbutton],[contenteditable=""],' +
    '[contenteditable=true],[contenteditable=plaintext-only],[onclick]';
  const piano = (s) => String(s == null ? "" : s).replace(/[\s\u200b\u200e\u200f\ufeff]+/g, " ").trim();
  const senza = (s) => piano(s).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const su = (el) => el.assignedSlot || el.parentElement || (el.getRootNode() instanceof ShadowRoot ? el.getRootNode().host : null);
  const dentro = (sopra, sotto) => { for (let x = sotto; x; x = su(x)) if (x === sopra) return true; return false; };
  const attr = (el, n) => (el.getAttribute && el.getAttribute(n)) || "";

  // Tutti gli elementi, anche quelli nei componenti che si tengono dentro il loro pezzo di pagina (shadow DOM aperto).
  const ogni = (radice, fai) => { for (const el of radice.querySelectorAll("*")) { fai(el); if (el.shadowRoot) ogni(el.shadowRoot, fai); } };

  const siVede = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return null;
    if (el.checkVisibility) {
      if (!el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true, opacityProperty: true, visibilityProperty: true })) return null;
    } else { const s = getComputedStyle(el); if (s.visibility === "hidden" || s.display === "none" || +s.opacity === 0) return null; }
    return r;
  };
  // Una pagina piu' larga della finestra (i siti vecchi, nel pannello stretto): da dove a dove si arriva scorrendo di lato. null = non si scorre: ci sta tutta, o il sito taglia quello che avanza.
  const diLato = () => {
    const d = document.scrollingElement || document.documentElement, avanza = d.scrollWidth - d.clientWidth;
    if (avanza < 3 || [document.documentElement, document.body].some((e) => e && /hidden|clip/.test(getComputedStyle(e).overflowX))) return null;
    return getComputedStyle(d).direction === "rtl" ? [-avanza, d.clientWidth] : [0, d.scrollWidth];
  };
  // Le foto dopo di una striscia, un cassetto chiuso messo di fianco: larga o no la pagina, li' scorrendo non si arriva.
  const diFianco = (el, r, lati) => {
    const x = r.left + r.width / 2 + scrollX;
    if (!lati || x < lati[0] || x > lati[1]) return false;
    for (let e = el; e && e !== document.body && e !== document.documentElement; e = su(e)) {
      const s = getComputedStyle(e), q = e.getBoundingClientRect(), fuori = q.left >= innerWidth || q.right <= 0;
      if (s.position === "fixed" || fuori && (s.position === "absolute" || s.transform !== "none" || (s.translate || "none") !== "none")) return false;
      if (e !== el && s.overflowX !== "visible" && (r.left >= q.right - 1 || r.right <= q.left + 1)) return false;
    }
    return true;
  };
  // Le caselle disegnate a mano nascondono quella vera: si guarda (e si clicca) la loro etichetta.
  const bersaglio = (el) => {
    if (siVede(el)) return el;
    if (el.tagName !== "INPUT" || !["checkbox", "radio", "file"].includes(el.type)) return null;
    for (const l of el.labels || []) if (siVede(l)) return l;
    for (let x = su(el), i = 0; x && i < 2; x = su(x), i++) if (siVede(x) && x.querySelectorAll("input").length === 1) return x;
    return null;
  };
  const colpito = (x, y) => {
    let el = document.elementFromPoint(x, y);
    const mia = globalThis.__jackOspite;   // la guida di Jack (pc_guida.py) sta sopra a tutto, e non e' una cosa del sito
    if (el && el === mia) el = document.elementsFromPoint(x, y).find((e) => e !== mia) || null;
    while (el && el.shadowRoot) { const d = el.shadowRoot.elementFromPoint(x, y); if (!d || d === el) break; el = d; }
    return el;
  };
  // Un clic li' arriva davvero a quell'elemento?
  const arriva = (el, x, y) => {
    const h = colpito(x, y);
    if (!h || dentro(el, h) || dentro(h, el)) return true;
    for (const l of el.labels || []) if (dentro(l, h)) return true;
    const p = su(el);
    if (!p || !dentro(p, h)) return false;
    // Il segnaposto sopra la casella lascia passare il clic; un riquadro davanti a tutto, messo nello stesso posto della pagina, no.
    if (davantiA(x, y, el) || incollatoSopra(h, el)) return false;
    return !(h.closest && h.closest(SEL) && !dentro(h.closest(SEL), el));
  };
  // Una striscia incollata allo schermo (le donazioni, un avviso in fondo) prende lei il clic, anche se e' piccola e li' non ha pulsanti (python.org, 27/12/2026).
  const incollatoSopra = (h, el) => { for (let e = h; e && e !== document.body && e !== document.documentElement && !dentro(e, el); e = su(e)) if (/^(?:fixed|sticky)$/.test(getComputedStyle(e).position)) return true; return false; };
  // Che cosa c'e' davanti a lui in quel punto: il blocco grande che galleggia e non lo contiene. Il piu' esterno di tutti non basta: un menu a cassetto sta dentro una barra
  // piccola (spotify.com, 27/12/2026), o nello stesso contenitore di tutta la pagina.
  const davantiA = (x, y, el) => {
    let t = null;
    for (let e = colpito(x, y); e && e !== document.body && e !== document.documentElement && !dentro(e, el); e = su(e))
      if ((/^(?:fixed|absolute|sticky)$/.test(getComputedStyle(e).position) || attr(e, "role").includes("dialog") || e.tagName === "DIALOG") && (grande(e) || finestra(e))) t = e;
    return t;
  };
  // Che cosa copre quel punto: il blocco piu' esterno che galleggia sopra la pagina.
  const coperchio = (x, y) => {
    let trovato = null;
    for (let e = colpito(x, y); e && e !== document.body && e !== document.documentElement; e = su(e)) {
      const s = getComputedStyle(e);
      if (s.position === "fixed" || s.position === "absolute" || s.position === "sticky" || attr(e, "role").includes("dialog") || e.tagName === "DIALOG") trovato = e;
    }
    return trovato;
  };
  const dentroDi = (c) => (globalThis.__jackVivi || []).flatMap((r, k) => { const el = r.deref(); return el && el.isConnected && dentro(c, el) ? [parte + k] : []; });   // i numeri delle cose che ha dentro
  const grande = (e) => { const r = e.getBoundingClientRect(); return r.width * r.height > innerWidth * innerHeight * 0.35; };
  const finestra = (e) => !!(e.closest && (e.closest("dialog,[role=dialog],[role=alertdialog],[aria-modal=true]") || (e.querySelector && e.querySelector("dialog,[role=dialog],[role=alertdialog],[aria-modal=true]"))));

  const ICONE = [[/clos|dismiss|chiud|\bx\b/, "chiudi"], [/search|cerca|magnif/, "cerca"], [/hamburger|menu|navbar-toggle/, "menu"],
    [/cart|basket|\bbag\b|carrello/, "carrello"], [/play/, "riproduci"], [/pause/, "pausa"], [/next|forward|right|avanti/, "avanti"],
    [/prev|back|left|indietro/, "indietro"], [/setting|gear|\bcog/, "impostazioni"], [/user|account|profil|avatar|login/, "profilo"],
    [/delet|trash|remov|\bbin\b/, "elimina"], [/edit|pencil|modif/, "modifica"], [/shar|condivid/, "condividi"], [/heart|wish|favou?rit|like/, "preferiti"],
    [/plus|\badd\b|increas|increment/, "aggiungi"], [/minus|decreas|decrement/, "togli"], [/download/, "scarica"], [/upload/, "carica"],
    [/print|stampa/, "stampa"], [/send|paper-?plane/, "invia"], [/attach|paper-?clip|\bclip\b/, "allega"], [/\bmic/, "microfono"], [/camera|photo/, "fotocamera"],
    [/filter/, "filtri"], [/sort/, "ordina"], [/calendar|date/, "calendario"], [/help|info|question/, "informazioni"], [/copy|clone|clipboard(?![\s-]*(?:list|check|text|user|data|note|type|pen|plus|minus|x)\b)/, "copia"],
    [/refresh|reload/, "ricarica"], [/fullscreen|expand|maxim/, "ingrandisci"], [/more|dots|ellipsis|kebab|overflow/, "altro"], [/eye|visib/, "mostra"],
    [/chevron-?down|caret|arrow-?down/, "apri"], [/location|marker|\bpin\b|\bmap/, "posizione"], [/home/, "inizio"], [/mail|envelope/, "posta"],
    [/phone|call/, "telefono"], [/twitter|\bx\.com\b/, "X"], [/facebook/, "Facebook"], [/instagram/, "Instagram"], [/whatsapp/, "WhatsApp"], [/youtube/, "YouTube"]];
  const disegnato = (x) => { try { return (x.closest("svg") || x).checkVisibility(); } catch { return true; } };
  // ☰ disegnato e basta, senza una parola che lo dica: tre righe una sull'altra, in cima alla pagina (eventbrite.it, 27/12/2026). Con i pallini davanti e' un elenco, una piu' corta dell'altra e' un filtro.
  const treRighe = (el) => {
    const r = el.getBoundingClientRect();
    if (r.top > 160 || r.width > 90 || r.height > 90 || r.width < 12) return false;
    const tre = (y) => y.length === 3 && Math.abs(y[1] - y[0] - (y[2] - y[1])) <= Math.max(1.5, (y[2] - y[0]) * .15);
    const barre = [...el.querySelectorAll("*")].slice(0, 30).filter((x) => !x.childElementCount && !piano(x.textContent)).map((x) => x.getBoundingClientRect()).filter((q) => q.width >= 10 && q.height >= 1 && q.height <= 5);
    if (barre.length === 3 && tre(barre.map((q) => q.top).sort((a, z) => a - z)) && barre.every((q) => Math.abs(q.left - barre[0].left) <= 3 && q.width >= barre[0].width * .5)) return true;
    const g = [...el.querySelectorAll("svg")].find(disegnato), forme = g ? [...g.querySelectorAll("path,rect,line,polyline,polygon")] : [];
    if (!forme.length || forme.length > 6 || forme.some((f) => attr(f, "transform"))) return false;
    try {
      const q = forme.map((f) => f.getBBox()), x0 = Math.min(...q.map((b) => b.x)), x1 = Math.max(...q.map((b) => b.x + b.width)), y0 = Math.min(...q.map((b) => b.y)) - 1, y1 = Math.max(...q.map((b) => b.y + b.height)) + 1;
      const pieno = (x, y) => { const p = new DOMPoint(x, y); return forme.some((f) => f.isPointInFill(p) || f.isPointInStroke(p)); };
      const fasce = (quanti, dove) => { const v = []; let da = -1; for (let i = 0; i <= quanti; i++) { const si = i < quanti && dove((i + .5) / quanti); if (si && da < 0) da = i; if (!si && da >= 0) { v.push([(da + i) / 2 / quanti, (i - da) / quanti]); da = -1; } } return v; };
      const colonne = [.15, .4, .62].map((k) => fasce(40, (t) => pieno(x0 + (x1 - x0) * k, y0 + (y1 - y0) * t)));
      if (!colonne.every((c) => c.length === 3 && c.every((f) => f[1] <= .24)) || !tre(colonne[0].map((f) => f[0] * 100)) || !colonne.every((c) => c.every((f, i) => Math.abs(f[0] - colonne[0][i][0]) < .04))) return false;
      return colonne[0].every((f) => fasce(24, (t) => pieno(x0 + (x1 - x0) * t, y0 + (y1 - y0) * f[0])).length === 1);
    } catch { return false; }
  };
  const altrove = (el) => { try { const u = new URL(el.href); return el.tagName === "A" && /^http/.test(u.protocol) && !siamoQui(u) ? u : null; } catch { return null; } };   // la pagina dove porta un link, se non e' questa
  const icona = (el) => {
    const pezzi = [el, ...[...el.querySelectorAll("svg,i,use,span,img")].slice(0, 4)], leggi = (x) => x.join(" ").replace(/([a-z])([A-Z])/g, "$1 $2").replace(/_/g, " ").toLowerCase();
    // Dove porta un link dice che cos'e' («/carrello»). Che chiude no: nell'indirizzo di una pubblicita' c'era «close», e passava per la × (treccani.it, 27/12/2026).
    const meta = (x) => { const u = altrove(x), h = (attr(x, "href") || attr(x, "xlink:href")).split("?")[0]; return u ? (u.host === location.host ? u.pathname : u.hostname) : h.includes("#") ? h.split("#").pop() : h.split("/").pop(); };
    const s = leggi(pezzi.map((x) => [attr(x, "data-icon"), attr(x, "data-testid"), attr(x, "class"), attr(x, "id"), attr(x, "src").split(/[?#]/)[0].split("/").pop()].join(" "))) + " " + leggi(pezzi.map(meta));
    const r = el.getBoundingClientRect(), chiude = !altrove(el) && !(r.width > 170 && r.height > 120);
    const c = ICONE.find(([q, n]) => q.test(s) && (n !== "chiudi" || chiude));
    return c ? c[1] + " (icona)" : treRighe(el) ? "menu (icona)" : "";
  };
  const perId = (el, ids) => ids.split(/\s+/).map((i) => { try { return el.getRootNode().getElementById(i) || document.getElementById(i); } catch { return null; } })
    .filter(Boolean).map((x) => x.innerText || x.textContent).join(" ");
  // La scritta accanto a un campo senza nome («Quantita'» prima di una casella vuota).
  const TITOLO = "h1,h2,h3,h4,h5,h6,legend,label,[role=heading]";
  const accanto = (el, quanti = 4) => {
    for (let x = el, i = 0; x && i < quanti; x = su(x), i++) {
      for (let p = x.previousElementSibling; p; p = p.previousElementSibling) {
        if (/^(?:STYLE|SCRIPT|NOSCRIPT|TEMPLATE)$/.test(p.tagName)) continue;   // «input[type=number]::-ms-clear {…» passava per il nome del campo (tim.it, 27/12/2026)
        const s = piano(p.innerText);
        if (s && i > 3) { const q = p.matches(TITOLO) ? p : p.querySelector(TITOLO); if (!q || piano(q.innerText) !== s) return ""; }   // cosi' lontano, solo un titolo (subito.it, 27/12/2026)
        if (s) { if (s.length <= 80 && !p.matches(SEL) && !p.querySelector("input,select,textarea")) return s; return ""; }
      }
      const t = x.parentNode && i < 4 ? [...x.parentNode.childNodes].filter((n) => n.nodeType === 3).map((n) => piano(n.data)).find(Boolean) : "";
      if (t && t.length <= 80) return t;
    }
    return "";
  };
  // La scritta di un pulsante fatto a componente sta fuori dal suo pezzo di pagina, e ci arriva con uno <slot>.
  const scritta = (el) => piano(el.innerText) || piano(!el.querySelectorAll ? "" : [...el.querySelectorAll("slot")].flatMap((s) => s.assignedNodes({ flatten: true }))
    .map((n) => (n.nodeType === 1 ? n.innerText || n.textContent : n.nodeType === 3 ? n.data : "")).join(" ")) || (nonDisegnato(el) ? piano(el.textContent) : "");
  // Un pezzo lontano che il browser non ha ancora disegnato (content-visibility: il fondo di subito.it, 27/12/2026): le sue scritte ci sono, e innerText non le dice.
  const nonDisegnato = (el) => { try { return !!piano(el.textContent) && el.checkVisibility() && !el.checkVisibility({ contentVisibilityAuto: true }); } catch { return false; } };
  // Il componente che lo contiene: a volte il nome lo dice solo lui.
  const ospite = (el) => {
    const h = el.getRootNode() instanceof ShadowRoot ? el.getRootNode().host : null, s = h ? piano(attr(h, "aria-label") || attr(h, "label") || h.title || h.innerText) : "";
    return s.length <= 60 ? s : "";
  };
  const CAMPI = ["campo di testo", "area di testo", "menu a tendina"];
  const tipo = (el) => {
    const t = el.tagName.toLowerCase(), r = attr(el, "role").toLowerCase(), ty = (el.type || "").toLowerCase();
    if (t === "a" || t === "area" || r === "link") return r === "button" ? "pulsante" : r === "tab" ? "scheda" : r === "menuitem" ? "voce di menu" : "link";
    if (t === "select" || (r === "combobox" && t !== "input" && t !== "textarea")) return "menu a tendina";   // la casella di Google e' una «textarea» che suggerisce: ci si scrive, e quello che c'e' scritto e' suo
    if (t === "textarea" || el.isContentEditable || r === "textbox" || (r === "searchbox" && t !== "input")) return "area di testo";
    if (t === "input") {
      if (ty === "checkbox") return r === "button" || attr(el, "aria-haspopup") ? "pulsante" : "casella";   // il menu di Wikipedia e' una casella nascosta che fa da pulsante
      if (ty === "radio") return "scelta";
      if (ty === "file") return "campo file";
      if (ty === "range") return "cursore";
      if (["submit", "button", "reset", "image", "color"].includes(ty)) return "pulsante";
      return "campo di testo";
    }
    if (t === "video") return "video";
    return { tab: "scheda", checkbox: "casella", switch: "casella", menuitemcheckbox: "casella", radio: "scelta", menuitemradio: "scelta",
             menuitem: "voce di menu", option: "voce di elenco", treeitem: "voce", slider: "cursore", spinbutton: "campo di testo" }[r] || "pulsante";
  };
  const nome = (el, t) => {
    const campo = CAMPI.includes(t) || ["casella", "scelta", "campo file", "cursore"].includes(t);
    const legato = attr(el, "aria-labelledby");
    let n = piano(legato && perId(el, legato)) || piano(attr(el, "aria-label"));
    if (!n && el.labels) n = piano([...el.labels].map((l) => l.innerText || l.textContent).join(" "));
    if (!n && !CAMPI.includes(t)) n = scritta(el);
    if (!n && el.tagName === "INPUT" && ["submit", "button", "reset"].includes(el.type)) n = piano(el.value) || { submit: "Invia", reset: "Azzera" }[el.type] || "";
    if (!n) n = piano(el.placeholder || attr(el, "aria-placeholder") || attr(el, "data-placeholder") || el.title || attr(el, "alt"));
    const detti = !n && el.querySelectorAll ? [...el.querySelectorAll("img[alt]:not([alt='']),[aria-label],svg title,[title]")].slice(0, 12) : [], dice = (i) => i ? piano(attr(i, "alt") || attr(i, "aria-label") || attr(i, "title") || i.textContent) : "";
    if (!n) n = dice(detti.find(disegnato));   // quello che si vede: dentro ☰ c'era l'elenco nascosto «sottomenu» (eventbrite.it, 27/12/2026)
    if (!n) n = ospite(el);
    if (!n && campo) n = piano(accanto(el)) || piano(el.name);
    if (!n) n = icona(el);
    if (!n) n = dice(detti[0]);
    if (!n && el.href) { try { const u = new URL(el.href); n = "va a " + (decodeURIComponent(u.pathname).split("/").filter(Boolean).pop() || u.hostname); } catch { } }
    if (!n && el.name) n = piano(el.name);
    if (n.includes("&")) n = n.replace(/&(?:quot|apos|amp|nbsp|#39|#x27|#34);/g, (x) => ({ "&quot;": '"', "&amp;": "&", "&nbsp;": " ", "&#34;": '"' })[x] || "'");   // certi siti scrivono i segni due volte
    return n.slice(0, 90);
  };
  // Tutto quello che un pulsante dice di se': il nome dichiarato e quello che si legge possono essere diversi.
  const nomi = (el) => {
    const dentro = el.querySelectorAll ? [...el.querySelectorAll("img[alt],[aria-label],svg title")].slice(0, 4) : [];
    const tutti = [perId(el, attr(el, "aria-labelledby") || "-"), attr(el, "aria-label"), scritta(el) || (el.tagName === "BUTTON" ? el.textContent : ""),
      el.tagName === "INPUT" && ["submit", "button", "reset", "image"].includes(el.type) ? el.value : "", el.title, attr(el, "alt"),
      ...dentro.map((x) => attr(x, "alt") || attr(x, "aria-label") || x.textContent)].map((n) => piano(n).slice(0, 200)).filter(Boolean);
    return tutti.length ? [...new Set(tutti)] : [ospite(el), ...(el.tagName.includes("-") ? [el.tagName.toLowerCase().replace(/-/g, " ")] : [])].filter(Boolean);
  };
  // Il pulsante che Invio premerebbe da qui: quello che manda il modulo in cui si sta scrivendo.
  const preme = (a) => a.tagName !== "INPUT" || !a.form ? null : [...a.form.elements, ...a.form.querySelectorAll("input[type=image]")].find((e) => !e.disabled &&
    ((e.tagName === "BUTTON" && e.type === "submit") || (e.tagName === "INPUT" && ["submit", "image"].includes(e.type)))) || null;
  // I campi che non sono testo qualunque: che cosa ci va, e tra quali limiti. Il browser lo dice nella sua lingua, e solo dopo aver premuto il pulsante.
  const CHE_CI_VA = { date: "una data", "datetime-local": "data e ora", time: "un orario", month: "un mese" };
  const gg = (x) => /^\d{4}-\d\d-\d\d/.test(x) ? x.slice(8, 10) + "/" + x.slice(5, 7) + "/" + x.slice(0, 4) : /^\d{4}-\d\d$/.test(x) ? x.slice(5) + "/" + x.slice(0, 4) : x.slice(0, 5);
  const sbaglio = (el) => {
    const v = el.validity || {}, data = CHE_CI_VA[el.type] && el.type !== "time";
    if (v.valueMissing && !v.badInput) return "manca";
    if (v.rangeUnderflow) return data ? "dev'essere dal " + gg(el.min) + " in poi" : "almeno " + el.min;
    if (v.rangeOverflow) return data ? "dev'essere al massimo il " + gg(el.max) : "al massimo " + el.max;
    return piano(el.validationMessage).slice(0, 80);
  };
  const stato = (el, t) => {
    const s = [], a = (n) => attr(el, n).toLowerCase();
    if (t === "casella") s.push(el.indeterminate || a("aria-checked") === "mixed" ? "a meta'" : el.checked === true || a("aria-checked") === "true" ? "spuntata" : "non spuntata");
    else if (t === "scelta") s.push(el.checked === true || a("aria-checked") === "true" ? "scelta" : "non scelta");
    else if (t === "scheda" && a("aria-selected") === "true") s.push("aperta");
    else if (t === "voce di elenco" && a("aria-selected") === "true") s.push("scelta");
    else if (t === "video") s.push(el.paused ? "fermo" : "in riproduzione");
    if (a("aria-pressed") === "true") s.push("attivo");
    if (a("aria-expanded") === "true") s.push("aperto"); else if (a("aria-expanded") === "false" && t !== "campo di testo") s.push("chiuso");
    else if (t === "pulsante" && el.type === "checkbox") s.push(el.checked ? "aperto" : "chiuso");
    if (el.tagName === "SUMMARY") s.push(el.parentElement && el.parentElement.open ? "aperto" : "chiuso");
    if (el.disabled || a("aria-disabled") === "true" || (el.matches && el.matches("fieldset[disabled] *"))) s.push("spento");
    if (el.readOnly && t === "campo di testo") s.push("non si scrive");
    if (t === "pulsante" && /^\d{4}-\d{2}-\d{2}$/.test(attr(el, "data-date") || attr(el, "data-day"))) s.push(attr(el, "data-date") || attr(el, "data-day"));   // «12» di quale mese, quando se ne vedono due
    const vuoto = "value" in el && !el.value && !["casella", "scelta", "pulsante"].includes(t);
    if (a("aria-invalid") === "true" || (el.matches && (() => { try { return el.matches(":user-invalid"); } catch { return false; } })()))
      s.push("da correggere" + (el.validationMessage ? ": " + sbaglio(el) : ""));
    else if ((el.required || a("aria-required") === "true") && (vuoto || s.includes("non spuntata"))) s.push("obbligatorio");
    if (el.tagName === "INPUT" && CHE_CI_VA[el.type]) s.push(CHE_CI_VA[el.type] + (el.min ? (el.type === "time" ? " dalle " : " dal ") + gg(el.min) : "") + (el.max ? (el.type === "time" ? " alle " : " al ") + gg(el.max) : ""));
    if (a("aria-current") && a("aria-current") !== "false") s.push("sei qui");
    return s.join(", ");
  };
  const daSolo = (el) => { try { return el.matches(":autofill"); } catch { return false; } };   // riempito dal browser: finche' l'utente non tocca la pagina il valore non lo dice
  const valore = (el, t) => {
    if (el.type === "password") return "";
    if (el.tagName === "SELECT") return piano([...el.selectedOptions].map((o) => o.label || o.text).join(", ")).slice(0, 60);
    if (t === "campo file") return [...(el.files || [])].map((f) => f.name).join(", ").slice(0, 80);
    if (t === "cursore") return piano(el.value || attr(el, "aria-valuetext") || attr(el, "aria-valuenow"));
    if (!CAMPI.includes(t)) return "";
    return piano("value" in el && el.tagName !== "BUTTON" ? el.value : el.innerText).slice(0, 60);
  };
  // La carta e il codice arrivato per SMS: quasi sempre lo dice il sito, perche' il browser li sappia riempire da solo. Se no il nome che il campo ha nella pagina («otp»), o le caselle da
  // una cifra messe in fila allo stesso modo. Un menu ancora su «Mese» non ha niente da nascondere: sembrava gia' scelto.
  const inFila = (el) => {
    for (let x = su(el), cosi = ":scope > input", i = 0; x && i < 4; x = su(x), cosi = cosi.replace("input", "* > input"), i++) {
      const n = [...x.querySelectorAll(cosi)].filter((y) => y.maxLength === 1).length;
      if (n > 3) return n < 9;
    }
    return false;
  };
  const segreto = (el) => {
    const v = String(el.value || "");
    if (el.tagName === "SELECT" && (!v || el.selectedOptions[0]?.disabled || !el.selectedIndex && !(parseInt(v) > 0))) return false;
    return /\bcc-|one-time-code/i.test(attr(el, "autocomplete")) || el.maxLength === 1 && /^\d$/.test(v) && inFila(el) ||
      /^(\d|(\d[ -]?){4,8})$/.test(v) && /2fa(?![\da-f]{2})|(^|[^a-z])(otp|sms|mfa)/i.test(`${attr(el, "name")} ${attr(el, "id")}`.replace(/([a-z])([A-Z])/g, "$1 $2"));
  };
  // Ogni elemento ha il suo numero per sempre: quelli dell'ultimo elenco valgono anche se nel frattempo si e' riletta la pagina.
  // Ogni pagina parte da un numero a caso: quello di una pagina di prima qui non trova niente, invece di trovare un'altra cosa.
  const parte = globalThis.__jackParte || (globalThis.__jackParte = 1e6 * (1 + Math.floor(Math.random() * 1e8)));
  const numero = (el) => {
    const l = globalThis.__jackVivi || (globalThis.__jackVivi = []), dove = globalThis.__jackDove || (globalThis.__jackDove = new WeakMap());
    let i = dove.get(el);
    if (i === undefined) { i = parte + l.push(new WeakRef(el)) - 1; dove.set(el, i); }
    return i;
  };
  const vivo = (i) => { const r = (globalThis.__jackVivi || [])[i - parte], el = r && r.deref(); return el && el.isConnected ? el : null; };

  // Il prezzo sta accanto al nome, in un'altra scritta: chi legge solo i nomi dei prodotti non sa quale costa meno. Si parte da ogni prezzo e si sale fino al
  // primo riquadro che ha un link: e' la scheda di quel prodotto. Se i link sono tanti non e' una scheda, e il prezzo resta dov'e'.
  const SOLDI = /[€$£]\s?\d[\d.,]*|\d[\d.,]*\s?(?:[€$£]|(?:EUR|CHF|euro)\b)|\b(?:EUR|CHF)\s?\d[\d.,]*/gi;
  const soldi = (s) => (piano(s).match(SOLDI) || []).map((x) => x.replace(/[.,]+$/, ""));
  const barrato = (el) => { for (let x = el, i = 0; x && i < 3; x = su(x), i++) if (x.matches("del,s,strike") || /line-through/.test(getComputedStyle(x).textDecorationLine)) return true; return false; };
  // «Torna all'elenco dei rifugi» non costa niente: nella pagina di un rifugio il link piu' vicino al prezzo era quello (25/12/2026).
  const CONTORNO = /^\W*(?:torna|indietro|home|tutt[ei]\b|vedi tutt|elenco|men[uù]\b|condividi|stampa|preferit|accedi|registrati|carrello|contatt|successiv|precedent|pagina|back\b|all\b|view all|share|print|next\b|previous|login|sign|cart|zurück|alle\b|teilen|retour|tous\b|partager|volver|atrás|todos\b|voltar|todas\b)/i;
  const quantoCosta = (scelti) => {
    const costa = new Map(), diContorno = new Set(scelti.filter((e) => CONTORNO.test(e.n || "")).map((e) => e.el));
    if (!document.body) return costa;
    const suoi = new Set(scelti.filter((e) => (e.t === "link" || e.t === "pulsante") && e.n && !soldi(e.n).length).map((e) => e.el));
    const giro = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = giro.nextNode(), quanti = 0; n && quanti < 160; n = giro.nextNode()) {
      if (!/[€$£]|\b(?:EUR|CHF|euro)\b/i.test(n.data) || !n.parentElement || ["SCRIPT", "STYLE", "OPTION", "NOSCRIPT", "TEMPLATE"].includes(n.parentElement.tagName)) continue;
      let p = n.parentElement, scritto = piano(n.data), quali = soldi(scritto);
      for (let i = 0; !quali.length && p && i < 3 && (p.innerText || "").length <= 24; i++) { quali = soldi(scritto = piano(p.innerText)); if (!quali.length) p = su(p); }
      // «Spedizione gratuita sopra i 50 euro» non e' il prezzo di niente: attorno a un prezzo ci sono al massimo due parole («a partire da»).
      if (!quali.length || !p || !siVede(p) || scritto.replace(SOLDI, "").replace(/[^\p{L}]/gu, "").length > 18) continue;
      quanti++;
      const a = p.closest("a,button");
      if (a && !suoi.has(a) && scelti.some((e) => e.el === a)) continue;   // e' gia' scritto nel nome del link
      for (let x = p, i = 0; x && i < 8; x = su(x), i++) {
        const tutti = suoi.has(x) ? [x] : [...x.querySelectorAll(SEL)].filter((y) => suoi.has(y)), link = tutti.filter((y) => !diContorno.has(y));
        if (!tutti.length) continue;
        if (!link.length) break;   // qui vicino c'e' solo «Torna all'elenco»: il prezzo e' della pagina, non di un link
        if (link.length > 8 || new Set(link.map((y) => y.href || y)).size > 3 || x === document.body || x.getBoundingClientRect().height > innerHeight * 0.8) break;
        const chi = link.filter((y) => y.href).sort((b, c) => piano(c.innerText).length - piano(b.innerText).length)[0] || link[0];
        let c = costa.get(chi);
        if (c && c.x !== x && c.x.contains(x)) c = null;   // questo gli e' piu' vicino: l'altro era della scheda intera (la spedizione)
        else if (c && c.x !== x) break;
        if (!c) costa.set(chi, c = { x, ora: [], prima: [] });
        c[barrato(n.parentElement) ? "prima" : "ora"].push(...quali);
        break;
      }
    }
    return costa;
  };

  // «Adulti − 2 +»: un numero che si cambia coi suoi due pulsanti. Nell'elenco e' un campo come gli altri, e a premere quante volte serve ci pensa pc_browser._coi_passi (27/12/2026).
  // I due pulsanti hanno solo il segno o un'icona: «Aggiungi al carrello» e «Rimuovi» no.
  const PIU = /^[+＋➕]$/, MENO = /^[-−–‒—➖]$/, NUMERO = /^(\d{1,3})(?:\s+\p{L}{2,14})?$/u;
  const PIU_N = /^(?:\+|aument|aggiungi|pi[uù]\b|incre|add\b|plus|more\b|mehr|erh[oö]h|hinzu|ajout|augment|a[nñ]adir|m[aá]s\b|mais\b|adicion|agregar)/i;
  const MENO_N = /^(?:[-−]|diminu|ridu|togli|rimuov|meno\b|decre|remove|less|minus|fewer|weniger|verring|reduz|entfern|moins|enlever|retire|menos|quitar|reduc|remover)/i;
  const segno = (el) => {
    const s = piano(el.innerText); if (s) return PIU.test(s) ? 1 : MENO.test(s) ? -1 : 0;
    const n = piano(attr(el, "aria-label") || attr(el, "title")) || icona(el); return PIU_N.test(n) ? 1 : MENO_N.test(n) ? -1 : 0;
  };
  const quantiSono = (x) => { const s = "value" in x && x.tagName !== "BUTTON" ? piano(x.value) : piano(x.innerText), m = NUMERO.exec(s); return m ? +m[1] : null; };
  const contatore = (piu, segni) => {
    let meno = null, val = null, x = su(piu);
    for (let i = 0; x && x !== document.body && i < 6; x = su(x), i++) {
      const qui = segni.filter((b) => b !== piu && dentro(x, b));
      if (qui.length > 1 || qui.some((b) => segno(b) > 0)) return null;
      if (!qui.length) continue;
      if (x.querySelectorAll("button,a[href],input,[role=button]").length > 6) return null;   // la tastiera di una calcolatrice
      meno = qui[0];
      const nn = [...x.querySelectorAll("input,output,span,div,p,strong,b,td")].filter((e) => !segni.some((b) => dentro(b, e) || dentro(e, b)) && (e.tagName === "INPUT" ? e.type !== "hidden" : !e.childElementCount) && siVede(e) && quantiSono(e) !== null);
      if (nn.length > 1) return null;
      if (nn.length) { val = nn[0]; break; }
    }
    if (!val || val.tagName === "INPUT" && !val.readOnly) return null;   // dove si scrive, si scrive
    let n = val.tagName === "INPUT" ? piano(nome(val, "campo di testo")) : "";
    for (let i = 0; !n && x && x !== document.body && i < 4; x = su(x), i++) {
      if (segni.some((b) => b !== piu && b !== meno && dentro(x, b)) || [...x.querySelectorAll("input:not([type=hidden]),select,textarea")].some((e) => e !== val)) break;
      const giro = document.createTreeWalker(x, NodeFilter.SHOW_TEXT), pezzi = [];
      for (let q = giro.nextNode(); q; q = giro.nextNode()) {
        const p = q.parentElement, s = piano(q.data);
        if (s && p && /\p{L}/u.test(s) && !dentro(val, p) && !dentro(piu, p) && !dentro(meno, p) && !["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(p.tagName) && siVede(p)) pezzi.push(s);
      }
      const s = pezzi.join(" "); if (s.length > 90) break;
      n = s;
    }
    n = n || piano(attr(piu, "aria-label")).replace(/^\S+\s*/, "");
    return n.length > 2 ? { val, piu, meno, n: n.slice(0, 80) } : null;
  };
  const quanti = (i) => { const el = vivo(i), v = el && quantiSono(el); return v === undefined ? null : v; };
  // Dieci pulsanti «Aggiungi al carrello»: accanto a ognuno si dice di che cosa e'. Le parole di pezzi diversi vanno staccate («CorsaTempo libero»).
  const scritto = (x) => {
    const giro = document.createTreeWalker(x, NodeFilter.SHOW_TEXT), pezzi = [];
    for (let q = giro.nextNode(), lungo = 0; q && lungo < 200; q = giro.nextNode()) {
      const s = piano(q.data), p = q.parentElement;
      if (s && p && !["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "OPTION"].includes(p.tagName) && siVede(p)) { pezzi.push(s); lungo += s.length + 1; }
    }
    return pezzi.join(" ");
  };
  // «Scopri di piu'», «Richiedi il servizio»: di che cosa, lo dice il titolo che ha sopra nel suo riquadro (eniplenitude.com, 27/12/2026).
  const GENERICO = new RegExp("^(?:(?:scopri(?:ne)?|leggi|vedi|mostra|saperne)(?: di)? piu|approfondisci|(?:vedi |mostra )?(?:i )?dettagli\\w*|(?:maggiori |piu |ulteriori )?informazioni|richiedi(?: (?:il servizio|ora|subito|online|informazioni))?|vai(?: (?:al servizio|alla pagina|al sito|alla scheda|qui))?|" +
    "accedi(?: al servizio)?|inizia(?: (?:ora|subito))?|continua|prosegui|avanti|apri|attiva(?: (?:ora|subito))?|(?:clicca )?qui|procedi|compila|prenota(?: ora)?|scarica|scopri(?: (?:ora|come|l'offerta))?|(?:learn|read|see|view|show|find out) more|more(?: info)?|details|get started|start(?: now)?|apply(?: now)?|next|open|click here|go)[ ›»→>]*$");
  const sezione = (el, r) => {
    for (let x = su(el), i = 0; x && x !== document.body && i < 8; x = su(x), i++) {
      const q = [...x.querySelectorAll("h1,h2,h3,h4,h5,h6,[role=heading]")].filter((t) => !el.contains(t) && t.compareDocumentPosition(el) & 4 && siVede(t)).pop();
      if (q) return r.top - q.getBoundingClientRect().bottom < innerHeight * 1.2 ? piano(q.innerText).slice(0, 70) : "";
    }
    return "";
  };
  const diChi = (scheda, n) => piano(scritto(scheda).replace(n, "")).slice(0, 70);

  const elementi = (o) => {
    // tutta: per la guida, anche quello che sta dieci schermi piu' giu' o gia' passato: una pagina stretta e' una colonna sola, e lunghissima (inps.it, 27/12/2026)
    const W = innerWidth, H = innerHeight, cerca = o.cerca ? senza(o.cerca) : "", intera = !!(cerca || o.tutta || o.sopra), fondo = intera ? Infinity : H * 3, cima = intera ? -Infinity : 0, lati = o.tutta ? diLato() : null;
    const scelti = [], visti = new Set(), scorrono = new Map();
    // Sopra la cima della pagina non si arriva nemmeno scorrendo: i «Salta al contenuto» che compaiono solo con la tastiera, le barre nascoste. Dentro un riquadro che scorre si'.
    const scorre = (x) => { if (!x || x === document.body || x === document.documentElement) return null; if (!scorrono.has(x)) scorrono.set(x, x.scrollTop > 0 ? true : getComputedStyle(x).position === "fixed" ? false : scorre(su(x))); return scorrono.get(x); };
    const lassu = (b, r) => { if (r.bottom > 1) return false; const s = scorre(b); return s === false || s === null && r.bottom + scrollY <= 1; };
    const metti = (el, t) => {
      if (visti.has(el) || scelti.length >= 1500) return;
      if (el.tabIndex < 0 && attr(el, "aria-hidden") === "true" && ["INPUT", "SELECT", "TEXTAREA"].includes(el.tagName)) return;   // messo li' per chi riempie i moduli da solo: una persona non lo vede (la password nascosta di Booking, 27/12/2026)
      const b = bersaglio(el); if (!b) return;
      const r = b.getBoundingClientRect();
      if (r.bottom <= cima || r.top > fondo || (!cerca && (r.right <= 0 || r.left >= W) && !(lati && diFianco(b, r, lati))) || intera && lassu(b, r)) return;
      visti.add(el);
      let quale = t || tipo(el);
      if (o.tutta && quale === "menu a tendina" && (el.tagName === "TEXTAREA" || el.isContentEditable)) quale = "area di testo";   // la casella di Google: ci si scrive, non si apre
      scelti.push({ el, b, r, t: quale, n: nome(el, quale) });
    };
    const forse = [], presi = [];
    ogni(document, (el) => {
      if (el.matches(SEL)) { if (el.tagName !== "VIDEO" || el.getBoundingClientRect().width > 120) presi.push(el); }
      else if (el.childElementCount < 12 && !(el instanceof SVGElement && el.tagName !== "svg") && !["SCRIPT", "STYLE", "BR", "OPTION", "HEAD", "META", "LINK", "IFRAME", "CANVAS"].includes(el.tagName)) forse.push(el);
    });
    // Piu' di mille cose, e se ne tengono 1500: prima quelle del riquadro davanti (sta quasi sempre in fondo alla pagina) e quelle che si vedono adesso, poi le altre.
    if (presi.length > 1500) {
      const q = coperchio(W / 2, H / 2), posto = new Map(presi.map((el, i) => [el, i]));
      const adesso = new Set(presi.filter((el) => { if (q && dentro(q, el)) return true; const r = el.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < H && r.right > 0 && r.left < W; }));
      for (const el of adesso) metti(el);
      for (const el of presi) if (!adesso.has(el)) metti(el);
      scelti.sort((a, z) => posto.get(a.el) - posto.get(z.el));
    } else for (const el of presi) metti(el);
    // Pulsanti fatti con un semplice riquadro (<div>): si riconoscono dalla manina del mouse.
    if (forse.length < 20000) for (const el of forse) {
      const r = el.getBoundingClientRect();
      if (r.width < 8 || r.height < 8 || r.bottom <= cima || r.top > fondo || r.width * r.height > W * H * 0.5) continue;
      if (getComputedStyle(el).cursor !== "pointer") continue;
      const p = su(el);
      if (p && getComputedStyle(p).cursor === "pointer") continue;
      if ([...el.querySelectorAll(SEL)].some((x) => x.getClientRects().length) || (el.closest && el.closest(SEL)) || (el.tagName === "LABEL" && el.control)) continue;   // quelli nascosti no: e' un menu da aprire
      metti(el, "pulsante");
    }
    // I giorni di un calendario fatto a tabella («<td tabindex="-1" data-date="2027-01-12">12</td>»): niente dice che si premono, e Jack girava attorno al calendario senza vederli (Trenitalia, 28/12/2026).
    // Vale solo per un mese intero di caselle numerate: una tabella di numeri non lo e'.
    if (forse.length < 20000) {
      const giorni = new Set(forse.filter((el) => el.childElementCount < 3 && (el.hasAttribute("tabindex") || el.hasAttribute("data-date") || el.hasAttribute("data-day") || attr(el, "role") === "gridcell" || /day|giorn|date|pika/i.test(attr(el, "class"))) &&
        /^\d{1,2}$/.test(piano(el.textContent)) && +el.textContent > 0 && +el.textContent < 32 && !el.querySelector(SEL) && !el.closest(SEL)));
      const mesi = new Map();
      for (const el of giorni) if (!giorni.has(su(el))) {
        const m = el.closest("table,[role=grid]") || su(su(el) || el);
        if (m) mesi.has(m) ? mesi.get(m).push(el) : mesi.set(m, [el]);
      }
      for (const m of mesi.values()) if (m.length <= 100 && new Set(m.map((el) => +el.textContent)).size >= 28) for (const el of m) metti(el, "pulsante");
    }
    const segni = scelti.filter((e) => e.t === "pulsante" && segno(e.el)).map((e) => e.el), passi = new Map();
    if (segni.length > 1 && segni.length < 120) for (const piu of segni.filter((b) => segno(b) > 0)) {
      const q = contatore(piu, segni), prima = q && scelti.findIndex((e) => e.el === q.piu || e.el === q.meno);
      if (!q || passi.has(q.val)) continue;
      let suo = scelti.find((e) => e.el === q.val);
      if (!suo) { metti(q.val, "campo di testo"); suo = scelti[scelti.length - 1]; if (!suo || suo.el !== q.val) continue; scelti.splice(Math.max(0, prima), 0, scelti.pop()); }
      suo.n = q.n; passi.set(q.val, [numero(q.piu), numero(q.meno)]);
    }
    // Un pulsante dentro il suo link («<a><button>Prenota</button></a>»), o il pulsante vero dentro un componente: e' una cosa sola. Chiedere «quale dei due?» faceva girare a vuoto (24/12/2026).
    const preme = new Map(scelti.filter((e) => e.n && (e.t === "link" || e.t === "pulsante")).map((e) => [e.el, e])), doppi = new Map();
    for (const e of preme.values()) for (let x = su(e.el), i = 0; x && i < 8; x = su(x), i++) {
      const sopra = preme.get(x);
      if (sopra && sopra.n === e.n) { e.el.disabled ? doppi.set(sopra, e) : doppi.set(e, sopra); break; }
    }
    const unici = doppi.size ? scelti.filter((e) => !doppi.has(e)) : scelti, dentroA = new Map([...doppi].map(([via, resta]) => [resta.el, via.el]));
    let lista = unici;
    if (cerca) lista = unici.filter((e) => senza(e.n).includes(cerca) || senza(valore(e.el, e.t)).includes(cerca));
    const gruppi = new Map();
    for (const e of unici) { const k = e.t + "|" + e.n; gruppi.has(k) ? gruppi.get(k).push(e) : gruppi.set(k, [e]); }
    const attivo = (() => { let a = document.activeElement; while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement; return a; })();
    // L'avviso o la finestrella che sta davanti a tutto: le sue cose vengono per prime.
    const DIALOGO = "dialog,[role=dialog],[role=alertdialog],[aria-modal=true]";
    const c = coperchio(W / 2, H / 2) || [...document.querySelectorAll("dialog[open],[role=dialog],[role=alertdialog],[aria-modal=true]")].find((d) => siVede(d));
    const avanti = c && (grande(c) || finestra(c)) ? c : null;
    const fuoco = avanti && (avanti.matches(DIALOGO) ? avanti : [...avanti.querySelectorAll(DIALOGO)].find((d) => siVede(d)));
    const out = [], costa = quantoCosta(scelti), coprono = new Map();
    for (const e of lista) {
      const { el, b, r, t, n } = e, cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const vista = r.top >= -2 && r.bottom <= H + 2 && r.left >= -2 && r.right <= W + 2;
      const v = { i: numero(el), t, n, v: valore(el, t), s: stato(el, t), p: el.type === "password", c: el === attivo || !!attivo && dentroA.get(el) === attivo,
                  x: cx, y: cy, w: r.width, h: r.height, vista };
      if (passi.has(el)) { v.pm = passi.get(el); v.v = String(quantiSono(el)); v.s = v.s.split(", ").filter((x) => x && x !== "non si scrive").join(", "); }
      if (v.v && segreto(el)) v.segreto = 1;
      const uguali = gruppi.get(t + "|" + n);
      if (uguali.length > 1 && !(el.href && uguali.every((u) => u.el.href === el.href))) {
        // Quante ce ne sono sotto a ogni pezzo: contate una volta sola, cosi' anche con mille righe si sa di chi e' ogni «Elimina».
        if (!uguali.quanti) { uguali.quanti = new Map(); for (const u of uguali) for (let x = su(u.el), i = 0; x && i < 12; x = su(x), i++) uguali.quanti.set(x, (uguali.quanti.get(x) || 0) + 1); }
        let scheda = null;
        for (let x = su(el), i = 0; x && i < 12; x = su(x), i++) { if (uguali.quanti.get(x) > 1) break; scheda = x; }
        const fila = scheda && el.closest("tr,[role=row]");   // in una tabella conta la sua riga: con tutta la tabella veniva «Link Type Windows Size» (7-zip.org, 27/12/2026)
        const s = scheda ? fila && fila !== scheda && scheda.contains(fila) && diChi(fila, n) || diChi(scheda, n) : "";
        if (s) v.g = s;
      }
      if (o.tutta && !v.v && CAMPI.includes(t) && (v.p && el.value || daSolo(el))) v.pieno = 1;   // la password c'e' gia', o l'ha messa il browser: si dice solo questo
      if (o.tutta && el.href && uguali.length > 1 && uguali.length < 9) v.letta = !!scritta(el);
      if (o.tutta && !v.g && (t === "link" || t === "pulsante") && GENERICO.test(senza(scritta(el) || n)) && (v.sez = sezione(el, r)) === "") delete v.sez;
      const c = costa.get(el);
      if (c) v.e = [[...new Set(c.ora)].slice(0, 3).join(" / "), c.prima.length ? "prima " + c.prima[0] : ""].filter(Boolean).join(", ");
      if (el.tagName === "SELECT") v.o = [...el.options].slice(0, 40).map((x) => piano(x.label || x.text)).filter(Boolean);
      if (el.href && /^https?:/.test(el.href)) { v.va = el.href.slice(0, 200); if (!/^(?:_self|_top|_parent)?$/i.test(el.target || (document.querySelector("base[target]") || {}).target || "")) v.fuori = 1; if (cerca) v.u = v.va; if (el.tagName === "A" && attr(el, "href") && !attr(el, "href").includes("#") && siamoQui(el)) v.qui = 1; }
      if (vista && !arriva(b, cx, cy)) { const c = davantiA(cx, cy, el); if (c) { v.sotto = 1; coprono.set(c, (coprono.get(c) || 0) + 1); } }
      out.push(v);
    }
    let davanti = "", dice = "";
    if (fuoco || coprono.size || avanti && out.some((x) => x.sotto)) {   // un cassetto grande dentro una barra piccola: al centro dello schermo sembra che non ci sia niente davanti (spotify.com, 27/12/2026)
      const q = fuoco || (coprono.size ? [...coprono].sort((a, z) => z[1] - a[1])[0][0] : avanti), tit = q.querySelector("h1,h2,h3,h4,[role=heading]");
      davanti = (piano(attr(q, "aria-label")) || piano(perId(q, attr(q, "aria-labelledby") || "-")) || piano(tit && tit.innerText) || piano(q.innerText)).slice(0, 90);
      dice = piano(q.innerText).slice(0, 500);
      for (const x of out) if (dentro(q, vivo(x.i))) x.d = 1;
    }
    const avvisi = [...document.querySelectorAll("[role=alert],[role=status],[aria-live=assertive]")].filter(siVede).map((x) => piano(x.innerText).slice(0, 160)).filter((x) => x.length > 2).slice(0, 4);
    return { titolo: document.title, url: location.href, parte, caricando: document.readyState !== "complete", verifica: verifica(), risolta: risolta(), trappola: trappola(avanti), elementi: out, davanti, davanti_dice: dice, avvisi,
             tela: tela(), pdf: pdf(), y: Math.round(scrollY), alto: Math.round((document.scrollingElement || document.documentElement).scrollHeight), H, W };
  };

  // Una voce in una tendina schiacciata a zero (max-height: 0) ha le sue misure, ma non la vede nessuno. Ritorna il blocco che la taglia. visti: quello che si e' gia' guardato, quando sono tante.
  const taglia = (x, visti) => {
    if (!x || x === document.body || x === document.documentElement) return null;
    if (visti.has(x)) return visti.get(x);
    const s = getComputedStyle(x), r = x.getBoundingClientRect();
    let v = null;
    if ((r.height < 2 || r.width < 2) && /hidden|clip|auto|scroll/.test(s.overflowX + s.overflowY)) v = x;
    else if (s.position !== "fixed") v = taglia(appeso(x, s), visti);
    visti.set(x, v);
    return v;
  };
  // Il blocco che lo taglierebbe: quello sopra; se e' staccato dal suo posto, quello a cui e' appeso.
  const appeso = (x, s) => {
    let p = su(x);
    if (s.position === "absolute") while (p && p !== document.body) { const q = getComputedStyle(p); if (q.position !== "static" || q.transform !== "none") break; p = su(p); }
    return p;
  };
  const schiacciata = (el, visti) => { const s = getComputedStyle(el); return s.position === "fixed" ? null : taglia(appeso(el, s), visti || new Map()); };
  // Quello che c'e' e adesso non si vede: le voci di un menu chiuso, ognuna col pulsante che lo apre (le «Ultime modifiche» di Wikipedia, 27/12/2026). Vale quando lo dichiara il sito, o quando
  // pulsante e menu stanno attaccati: a sentire «quello piu' vicino», su INPS il menu delle lingue apriva le pensioni. Meglio non dirla che mandare a premere un'altra cosa.
  const PREME = "a[href],button,summary,[role=button],[role=tab],[role=menuitem],[aria-expanded],[aria-haspopup]", UN_MENU = /menu|nav|drop|flyout|drawer|offcanvas|sidebar|collaps|accord|panel|popover|submenu/i;
  const IL_MENU = /^(?:apri |mostra |open |toggle |show )?(?:il |the |main )?(?:menu|navigazione|navigation|hamburger)(?: (?:principale|di navigazione|navigation|menu|\(icona\)))*$/i;
  const pulita = (x) => x.origin + x.pathname.replace(/\/$/, "") + x.search, paginaDopo = (x) => /^#!?\//.test(x.hash) ? x.hash : "";
  const siamoQui = (a) => pulita(a) === pulita(location) && paginaDopo(a) === paginaDopo(location);
  const chiusi = (o) => {
    const W = document.documentElement.clientWidth || innerWidth, out = [], gia = new Set(), sa = new Map(), tagliate = new Map(), viste = new Map(), quanti = (o && o.quanti) || 200,
      parole = ((o && o.parole) || []).map((p) => senza(p).slice(0, 5)).filter((p) => p.length > 3), prime = [];   // un sito grande ha mille voci nei menu (inps.it): quelle che parlano di quello che si cerca vengono prima di tutte
    const inVista = (el) => {
      if (!viste.has(el)) { const r = siVede(el); viste.set(el, !!r && r.right > 1 && r.left < W - 1 && !schiacciata(el, tagliate)); }   // un menu fuori dallo schermo, di lato, e' chiuso
      return viste.get(el);
    };
    const apre = new Map();   // id di un pezzo di pagina → i pulsanti che dicono di aprirlo
    for (const el of document.querySelectorAll("[aria-controls],[aria-owns],[popovertarget],[data-target],[data-bs-target],a[href^='#'],label[for]"))
      for (const a of ["aria-controls", "aria-owns", "popovertarget", "data-target", "data-bs-target", "href", "for"]) for (const id of attr(el, a).replace(/#/g, "").split(/\s+/)) if (id) apre.has(id) ? apre.get(id).push(el) : apre.set(id, [el]);
    const chiuso = (el) => attr(el, "aria-expanded") === "false" || el.tagName === "SUMMARY" || !!attr(el, "aria-haspopup") && attr(el, "aria-haspopup") !== "false" && attr(el, "aria-expanded") !== "true";
    // Lo dice solo la scritta o il disegnino («Servizi usati di frequente ⌄»): un pulsante, o un link che non porta da nessuna parte.
    const siApre = (el) => (el.tagName !== "A" || /^(?:$|#$|javascript:)/i.test(attr(el, "href"))) && !/^(?:INPUT|SELECT)$/.test(el.tagName) &&
      (/(?:^|\s)(?:apri|mostra|espandi|open|expand|show more)(?:\s|$)|[▾▼⌄+]$/i.test(piano([attr(el, "aria-label"), el.title, el.textContent].join(" "))) || !!el.querySelector("[class*=chevron-down],[class*=arrow-down],[class*=angle-down],[class*=caret-down],[class*=fa-plus],[class*=expand]") || /accordion|collaps|expand/i.test(attr(el, "class")));
    const vero = (el) => el.tagName === "LABEL" && el.control ? el.control : el;   // una casella nascosta che apre un menu si preme sulla sua etichetta
    const buono = (el, via) => { const v = el && vero(el), b = v && !dentro(via, v) && (inVista(v) ? v : bersaglio(v)); return !!b && inVista(b); };
    const uno = (x, via) => {
      const tutti = [...new Set([...(x.matches(PREME + ",label[for]") ? [x] : []), ...x.querySelectorAll(PREME + ",label[for]")].map(vero))].filter((y) => !/^(?:INPUT|SELECT|TEXTAREA)$/.test(y.tagName) || /checkbox|radio|button/.test(y.type)).filter((y) => buono(y, via));
      return tutti.length === 1 ? tutti[0] : tutti.filter(chiuso).length === 1 ? tutti.find(chiuso) : null;
    };
    let principale; const generico = new Set();   // il pulsante del menu di tutto il sito, se ce n'e' uno solo; e i pezzi che si pensa apra lui perche' non lo dice nessun altro
    const hamburger = () => {
      if (principale === undefined) { const t = [...document.querySelectorAll(PREME + ",label[for]")].filter((x) => IL_MENU.test(senza(nome(vero(x), tipo(vero(x))))) && buono(x, x.ownerDocument.createElement("i")) && x.getBoundingClientRect().top + scrollY < 200); principale = new Set(t.map(vero)).size === 1 ? t[0] : null; }
      return principale;
    };
    const cerca = (el) => {
      let via = el, casa = su(el);
      while (casa && casa !== document.body && !inVista(casa)) { via = casa; casa = su(casa); }   // il pezzo nascosto piu' in alto, e il primo che si vede sopra di lui
      const suo = () => sa.get(via) === principale && generico.has(via) && el.closest("form,search,[role=search]") ? null : sa.get(via);   // «Assegno unico» era fra i suggerimenti della ricerca, che sul telefono non c'e': aprire il menu non lo faceva comparire (inps.it, 27/12/2026)
      if (sa.has(via)) return suo();
      let q = null;
      for (let x = el; x && !q; x = x === via ? null : su(x)) {
        if (x.id) q = (apre.get(x.id) || []).find((y) => buono(y, via)) || null;
        for (const id of q ? [] : attr(x, "aria-labelledby").split(/\s+/)) { const y = id && document.getElementById(id), p = y && (y.matches(PREME) ? y : y.closest(PREME)); if (p && buono(p, via)) { q = p; break; } }
      }
      // Il menu sta dentro la cosa che si clicca («<li>☰<ul>…</ul></li>», eventbrite.it, 27/12/2026): si apre da li'.
      if (!q && casa && casa !== document.body && !casa.matches(SEL) && UN_MENU.test([attr(via, "class"), via.id, attr(via, "role")].join(" ")) && getComputedStyle(casa).cursor === "pointer" && getComputedStyle(su(casa) || casa).cursor !== "pointer" && buono(casa, via)) q = casa;
      if (!q && casa && casa.tagName === "DETAILS") q = [...casa.children].find((y) => y.tagName === "SUMMARY" && buono(y, via)) || null;
      const menu = (x) => UN_MENU.test([attr(x, "class"), x.id, attr(x, "role")].join(" ")) || /^(?:UL|NAV)$/.test(x.tagName);
      for (let x = via, giri = 0; !q && x && x !== document.body && giri < 2; x = su(x), giri++) {   // il pulsante sta subito prima del suo menu: nella stessa voce d'elenco, o dice lui di essere chiuso
        let p = x.previousElementSibling; while (p && !inVista(p)) p = p.previousElementSibling;
        const y = p && uno(p, via);
        if (y && ((chiuso(y) || siApre(y)) && menu(via) || siApre(y) && x === via || casa && casa.tagName === "LI" && su(p) === casa)) q = y;
        if (p || x === casa) break;
      }
      if (!q && hamburger() && !dentro(via, hamburger()) && (via.matches("nav,[role=navigation]") || via.querySelector("nav,[role=navigation]") || /menu|nav|drawer|offcanvas/i.test(attr(via, "class") + " " + via.id)) && via.querySelectorAll("a[href],button").length > 3) { q = hamburger(); generico.add(via); }
      sa.set(via, q = q && vero(q));
      return suo();
    };
    let guardati = 0;
    ogni(document, (el) => {
      if (guardati > 4000 || !el.matches(SEL) || el.matches("input,select,textarea,video,[role=option]") || out.length >= quanti && !parole.length || inVista(el)) return;
      const n = piano(attr(el, "aria-label") || el.textContent || el.title).slice(0, 80);
      if (n.length < 2 || n.length > 60 || el.closest("template,noscript")) return;
      const serve = parole.length && parole.some((p) => senza(n).includes(p));
      if (!serve && (out.length >= quanti || guardati > 2000)) return;
      guardati++;
      const a = el.closest("a[href]"), porta = a && /^https?:$/.test(a.protocol) && !/^#(?!!?\/)/.test(attr(a, "href")) ? a : null;
      if (porta && siamoQui(porta)) return;   // porta dove si e' gia': aprire il menu per tornarci non serve (deepl.com, 27/12/2026)
      const q = cerca(el), k = q && numero(q) + "|" + n;
      if (!q || q === el || gia.has(k)) return;
      gia.add(k); (serve && prime.length < 60 ? prime : out).push([n, numero(q), porta ? porta.href.slice(0, 500) : ""]);
    });
    return [...prime, ...out.slice(0, quanti)];
  };

  // «Non sono un robot»: 2 = la pagina intera e' un controllo, 1 = c'e' una casella da spuntare in un modulo. Il distintivo invisibile
  // che quasi ogni sito ha in un angolo non conta: prima bastava quello, e Jack si fermava per niente.
  // Quelli che si vedono in giro (Cloudflare, HUMAN, DataDome, AWS, Amazon, Akamai) hanno i loro pezzi, uguali in ogni lingua; gli altri si riconoscono da quello che c'e' scritto (31/12/2026).
  const CONTROLLA = '#challenge-form,#challenge-stage,#px-captcha,.px-captcha,script[src*="orchestrate/chl_page"],form[action*="validateCaptcha"],awswaf-captcha,#sec-if-cpt-container,#sec-cpt-if';
  const COPRE = '#px-captcha,.px-captcha,iframe[src*="captcha-delivery.com"]:not([src*="t=bv"])';   // stanno anche sopra a una pagina vera
  const SEI_UN_ROBOT = new RegExp(["verific\\w* (?:che (?:tu )?(?:sia|sei)|di essere) (?:un )?(?:essere )?uman", "(?:conferm|dimostr|assicur|verific|prov)\\w* .{0,20}non (?:essere|sia|sei|siamo) un (?:ro)?bot", "non sono un robot",
    "(?:conferm|dimostr)\\w* (?:di essere|che (?:tu )?(?:sei|sia)) (?:una? )?(?:essere uman|uman|persona (?:reale|vera))", "traffico (?:insolito|anomalo|sospetto)",
    "verify(?:ing)? (?:that )?you(?: are|['\u2019]re) (?:a )?human", "(?:confirm|prove|make sure|ensure|verify|check)\\w* .{0,25}you(?: are|['\u2019]re) (?:an? )?(?:human|real person|not an? (?:ro)?bot)", "are you (?:a )?(?:human|robot)\\b",
    "\\bi(?: a|['\u2019])m not a robot", "prove your humanity", "human verification", "press (?:&|and) hold", "unusual traffic", "checking (?:if the site connection is secure|your browser)", "complete the security check to access",
    "bots use duckduckgo", "vercel security checkpoint", "ddos-guard", "bestatigen sie, dass sie (?:ein mensch|kein roboter|menschlich)", "ich bin kein roboter", "verifi\\w+ que vous etes (?:un )?(?:etre )?humain", "je ne suis pas un robot",
    "verifi\\w+ que (?:eres|es|usted es) (?:un )?(?:ser )?humano", "no (?:soy|eres) un robot", "nao sou um robo\\b", "que voce e (?:um )?(?:ser )?humano"].join("|"));
  const verifica = () => {
    const corpo = document.body ? document.body.innerText : "", poco = corpo.length < 2500;   // chi parla dei robot (un articolo, Wikipedia) ha molto altro da dire
    if ([...document.querySelectorAll(COPRE)].some(siVede)) return 2;
    // La pagina di Cloudflare prima del sito cambia titolo in ogni lingua («Ci siamo quasi…»): si riconosce dal suo programma. Queste, spuntata la casella, vanno avanti da sole.
    if (poco && (document.querySelector(CONTROLLA) || /^\/sorry\//.test(location.pathname) || /^just a moment\W*$/i.test(document.title))) return 2;
    if (risolta()) return 0;   // l'ha fatto: se c'e' ancora un «Continua» lo preme Jack
    // Un modulo che chiede anche quello ha i suoi campi, e si compila: ferma tutto solo una pagina dove non c'e' altro da fare.
    const modulo = [...document.querySelectorAll("input,textarea,select")].some((x) => !/^(?:hidden|checkbox|radio|submit|button|search|image)$/.test(x.type) && !/captcha|caratter|character|robot|human|search|cerca|^q$/i.test([x.id, x.name, x.placeholder, attr(x, "aria-label")].join(" ").trim()) && siVede(x));
    if (poco && !modulo && (/captcha/i.test(location.pathname) || SEI_UN_ROBOT.test(senza(document.title + " " + corpo.slice(0, 400))))) return 2;
    for (const f of document.querySelectorAll('iframe[src*="recaptcha"],iframe[src*="hcaptcha"],iframe[src*="challenges.cloudflare"],iframe[src*="arkoselabs"],iframe[src*="funcaptcha"],iframe[src*="geetest"]'))
      if (!/size=invisible/.test(f.src)) { const r = siVede(f); if (r && r.width > 100 && r.height > 40 && r.top < innerHeight * 3) return corpo.length < 700 && !modulo ? 2 : 1; }
    return 0;
  };
  // Il finto «non sono un robot»: fa premere Windows + R e poi incollare. Quello che si incolla l'ha preparato la pagina, ed e' un virus. Nessun controllo vero tocca la tastiera del computer.
  const APRE_I_COMANDI = /(?:\bwin(?:dows)?\b|⊞|⌘|\bcommand\b)[^a-z0-9]{0,12}(?:(?:key|tasto|button|logo|e|and|then)\b[^a-z0-9]{0,12}){0,3}(?:r|x|space|spazio)\b/, INCOLLA = /(?:\b(?:ctrl|control|cmd|command)\b|⌘)[^a-z0-9]{0,12}v\b/;
  const I_COMANDI = /\b(?:powershell|terminale?|prompt dei comandi|command prompt|cmd\.exe|run dialog|finestra esegui|mshta)\b/, SI_FINGE_ROBOT = /\brobot\b|\bhuman\b|\buman[oi]\b|captcha|cloudflare|\bmensch\b|\bhumain\b|\bhumano\b/;
  const trappola = (avanti) => [document.body, avanti].some((x) => {
    const scritto = x ? x.innerText || "" : "";
    if (scritto.length < 20 || scritto.length > 6000) return false;   // una pagina vera ha molto altro da dire
    const t = senza(scritto), apre = APRE_I_COMANDI.exec(t), dopo = apre ? t.slice(apre.index, apre.index + 700) : "", incolla = INCOLLA.exec(dopo);
    // Apri i comandi, incolla, premi Invio, in quest'ordine e una cosa dopo l'altra: un elenco di scorciatoie non e' fatto cosi'.
    return t.length < 4000 && (incolla && /\b(?:enter|invio|return|entree|eingabe\w*|intro|ok)\b/.test(dopo.slice(incolla.index, incolla.index + 300)) || SI_FINGE_ROBOT.test(t) && I_COMANDI.test(t) && /\bincoll|\bpaste\b|\bpega\b|\bcolle[rz]?\b|\beinfug/.test(t));
  });
  // Fatto quel controllo, il sito mette la risposta in un campo nascosto del modulo.
  const risolta = () => [...document.querySelectorAll('[name="cf-turnstile-response"],[name="g-recaptcha-response"],[name="h-captcha-response"]')].some((e) => e.value);
  // Un disegno, una mappa, un gioco: dentro non ci sono pulsanti da leggere.
  const tela = () => [...document.querySelectorAll("canvas,embed,object")].some((x) => { const r = siVede(x); return r && r.width * r.height > innerWidth * innerHeight * 0.25; });
  const pdf = () => document.contentType === "application/pdf" || !!document.querySelector('body > embed[type="application/pdf"]');

  const testo = () => {
    if (!document.body) return "";
    const pezzi = [document.body.innerText || ""];
    ogni(document.body, (el) => { if (el.shadowRoot && siVede(el)) for (const f of el.shadowRoot.children) if (!["STYLE", "SCRIPT", "SLOT"].includes(f.tagName)) pezzi.push(f.innerText || ""); });
    // Fra una cella e l'altra il browser mette un «tab»: buttarlo via attaccava la colonna di una riga al nome di quella dopo. Non dove il tab e' il rientro di un programma.
    const codice = [...document.querySelectorAll("pre,textarea")].some((x) => (x.textContent || "").includes("\t"));
    return pezzi.join("\n").replace(/\t/g, codice ? " " : " | ").replace(/[ \t\u00a0]+/g, " ").replace(/(?: \|)+ ?(?=\n|$)/g, "").replace(/\n\s*\n+/g, "\n").trim();
  };
  const righe = () => testo().slice(0, 60000).split("\n").map(piano).filter((r) => r.length > 1);

  // Il sito sta lavorando: una rotellina, o un pezzo che si dichiara occupato.
  const gira = () => [...document.querySelectorAll('[aria-busy="true"],progress:not([value]),[role="progressbar"]:not([aria-valuenow])')].slice(0, 40).some((x) => siVede(x));
  // Un attimo prima del gesto: da qui in poi si tiene conto di ogni cambiamento, anche degli avvisi che spariscono da soli.
  const sorveglia = () => {
    if (globalThis.__jackOcchio) globalThis.__jackOcchio.disconnect();
    const s = globalThis.__jackS = { n: 0, figli: 0, ultimo: performance.now(), testi: [], righe: new Set(righe()), y: scrollY, gira: gira() };
    const o = globalThis.__jackOcchio = new MutationObserver((l) => {
      const mia = globalThis.__jackOspite;
      for (const m of l) {
        if (mia && (m.target === mia || m.type === "childList" && [...m.addedNodes, ...m.removedNodes].every((x) => x === mia))) continue;
        s.n++; if (m.type === "childList") s.figli++;
        if (m.type !== "attributes" || m.attributeName !== "style") s.ultimo = performance.now();
        if (s.testi.length < 40) for (const x of m.addedNodes) { const t = piano(x.nodeType === 3 ? x.data : x.nodeType === 1 && !["SCRIPT", "STYLE"].includes(x.tagName) ? x.innerText : ""); if (t.length > 2) s.testi.push(t.slice(0, 200)); }
      }
    });
    const cosa = { subtree: true, childList: true, characterData: true, attributes: true };
    o.observe(document, cosa);
    let ombre = 0; ogni(document, (el) => { if (el.shadowRoot && ombre++ < 200) o.observe(el.shadowRoot, cosa); });
    return true;
  };
  // Aspetta che la pagina abbia finito di cambiare: «quieto» millisecondi senza novita', al massimo «massimo».
  const quiete = (quieto, massimo, almeno) => new Promise((fatto) => {
    const s = globalThis.__jackS, inizio = performance.now(), figli = s ? s.figli : 0;
    const giro = () => {
      const ora = performance.now(), da = ora - (s ? Math.max(s.ultimo, inizio - quieto) : inizio);
      const pronta = document.readyState === "complete" || (document.readyState === "interactive" && da >= quieto * 4);
      if ((pronta && da >= quieto && (ora - inizio >= (almeno || 0) || (s && s.figli > figli))) || ora - inizio >= massimo) fatto({ cambi: s ? s.n : -1, pronta });
      else setTimeout(giro, 40);
    };
    giro();
  });
  // Una pagina che si apre: da quanto e' finita (l), da quanto c'e' il testo (d), quante cose ci sono dentro (n).
  const punto = () => {
    const e = performance.getEntriesByType("navigation")[0] || {}, ora = performance.now(), r = document.readyState;
    return { l: r === "complete" ? Math.round(ora - (e.loadEventEnd || e.loadEventStart || e.domComplete || ora)) : -1,
             d: r === "loading" ? -1 : Math.round(ora - (e.domContentLoadedEventEnd || e.domInteractive || ora)),
             n: document.querySelectorAll(SEL).length, t: document.body ? document.body.innerText.length : 0, vuota: location.href === "about:blank", pdf: pdf() };
  };
  const cambi = () => globalThis.__jackS ? globalThis.__jackS.n : -1;
  // Che cosa si legge adesso che prima non c'era (e cio' che e' comparso e sparito nel frattempo).
  const novita = () => {
    const s = globalThis.__jackS;
    if (!s) return { cambi: -1, righe: [], mosso: 0 };
    const ora = righe(), insieme = new Set(ora), nuove = [...new Set(ora.filter((r) => !s.righe.has(r)))];
    const lampo = [...new Set(s.testi.flatMap((t) => t.split("\n")).map(piano))].filter((t) => t.length > 2 && !s.righe.has(t) && !insieme.has(t) && !nuove.some((r) => r.includes(t) || t.includes(r)));
    const andate = [...s.righe].filter((r) => !insieme.has(r)).length;
    return { cambi: s.n, righe: nuove.slice(0, 14).map((r) => r.slice(0, 160)), lampo: lampo.slice(0, 3).map((r) => r.slice(0, 160)), andate, gira: !s.gira && gira(), mosso: Math.round(scrollY - s.y) };
  };

  const vai = (i) => {
    const el = vivo(i);
    if (!el) return null;
    const b = bersaglio(el) || el;
    b.scrollIntoView({ block: "center", inline: "center", behavior: "instant" });
    return new Promise((fatto) => setTimeout(() => {
      const r = (bersaglio(el) || el).getBoundingClientRect(), t = tipo(el);
      const out = { x: r.left + r.width / 2, y: r.top + r.height / 2, p: el.type === "password", t, n: nome(el, t), nomi: nomi(el), s: stato(el, t),
                    file: t === "campo file", scelta: el.tagName === "SELECT", tipo: (el.type || "").toLowerCase(), tela: el.tagName === "CANVAS" || el.tagName === "VIDEO" };
      if (r.width && r.height) {
        // Il centro, poi qualche altro punto: un pulsante coperto a meta' si clicca dove si vede.
        const punti = [[0.5, 0.5], [0.25, 0.5], [0.75, 0.5], [0.5, 0.25], [0.5, 0.75], [0.1, 0.5], [0.9, 0.5], [0.5, 0.1], [0.5, 0.9]]
          .map(([a, c]) => [r.left + r.width * a, r.top + r.height * c]).filter(([x, y]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight);
        const buono = punti.find(([x, y]) => arriva(el, x, y) || (b !== el && arriva(b, x, y)));
        if (buono) { out.x = buono[0]; out.y = buono[1]; }
        else if (!punti.length) out.fuori = true;
        else { const c = coperchio(out.x, out.y) || colpito(out.x, out.y); out.coperto = c ? (piano(attr(c, "aria-label")) || piano(c.innerText) || c.tagName.toLowerCase()).slice(0, 80) : "qualcosa"; }
        // Il clic lo prende qualcos'altro (un riquadro di un altro sito, anche trasparente)? Allora si guarda anche quello.
        const h = colpito(out.x, out.y);
        if (h && (h.tagName === "IFRAME" || !dentro(el, h) && !dentro(b, h))) out.sopra = true;
      } else out.fuori = true;
      fatto(out);
    }, 60));
  };
  const manina = (el) => !!el && el !== document.body && el !== document.documentElement && getComputedStyle(el).cursor === "pointer";
  const diQui = (el) => {
    let c = el, t = "";
    while (c && !c.matches(SEL)) c = su(c);
    if (c) t = tipo(c);
    else if (manina(el)) {  // un pulsante fatto con un riquadro e' tutto il pezzo con la manina; uno grande e' una scheda, e conta solo il punto
      for (c = el; manina(su(c)); c = su(c));
      if (scritta(c).length <= 60) t = "pulsante"; else c = null;
    }
    return { t, n: t ? nome(c, t) : scritta(el).slice(0, 60), nomi: t ? nomi(c) : [], p: (c || el).type === "password", tela: ["CANVAS", "VIDEO", "EMBED", "OBJECT"].includes(el.tagName),
             riquadro: el.tagName === "IFRAME" };
  };
  const sotto = (x, y) => { const el = colpito(x, y); return el ? { ...diQui(el), galleggia: !!coperchio(x, y), sx: scrollX, sy: scrollY } : null; };
  const attivo = () => { let a = document.activeElement; while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement; return a; };
  const scrivibile = (a) => !!a && (a.isContentEditable || ["INPUT", "TEXTAREA"].includes(a.tagName));
  const campo = () => campoDi(attivo());
  const campoDi = (a) => {
    if (!a || a === document.body) return { c: false };
    const t = tipo(a), b = preme(a);
    return { c: scrivibile(a), chiuso: a.tagName.includes("-") && !a.shadowRoot, p: a.type === "password", tipo: (a.type || "").toLowerCase(), t, n: nome(a, t), nomi: nomi(a), riquadro: a.tagName === "IFRAME",
             preme: b ? nomi(b) : [], lettera: !!b && [...a.form.elements].some((e) => e.tagName === "TEXTAREA" && siVede(e)),
             v: a.type === "password" ? "" : String("value" in a ? a.value : a.innerText || "").slice(0, 2000), coda: a.type === "password" ? "" : String("value" in a ? a.value : a.innerText || "").slice(-300), max: a.maxLength > 0 ? a.maxLength : 0,
             segreto: segreto(a), errore: a.validationMessage ? sbaglio(a) : "", dal: attr(a, "min"), al: attr(a, "max"),
             suggerisce: attr(a, "role") === "combobox" || !!attr(a, "aria-autocomplete") || !!attr(a, "aria-controls") || a.autocomplete === "off" || a.type === "search" };
  };
  const seleziona = () => {
    const a = attivo(); if (!a) return false;
    if (a.select) { try { a.select(); return true; } catch { } }
    document.execCommand("selectAll"); return true;
  };
  // Il cursore dopo l'ultima lettera: quello che si scrive si aggiunge in fondo, non dove e' caduto il clic. Oppure in cima: una mail che ha gia' sotto la firma.
  const infondo = (incima) => {
    const a = attivo(); if (!a) return false;
    try { if ("value" in a) { const n = incima ? 0 : a.value.length; a.setSelectionRange(n, n); return true; } } catch { return false; }
    const s = getSelection(); s.selectAllChildren(a); incima ? s.collapseToStart() : s.collapseToEnd(); return true;
  };
  // Date, orari, cursori e colori: non si battono a tastiera, si mettono come fa il calendario del browser.
  const imposta = (v) => {
    const a = attivo(); if (!a || !("value" in a)) return null;
    const proto = a.tagName === "TEXTAREA" ? HTMLTextAreaElement : a.tagName === "SELECT" ? HTMLSelectElement : HTMLInputElement;
    Object.getOwnPropertyDescriptor(proto.prototype, "value").set.call(a, v);
    a.dispatchEvent(new Event("input", { bubbles: true })); a.dispatchEvent(new Event("change", { bubbles: true }));
    return String(a.value);
  };
  const scegli = (i, quale) => {
    const el = vivo(i); if (!el || el.tagName !== "SELECT") return null;
    const voci = [...el.options], q = senza(quale), n = (o) => senza(o.label || o.text);
    const o = voci.find((x) => n(x) === q) || (voci.filter((x) => n(x).startsWith(q)).length === 1 && voci.find((x) => n(x).startsWith(q))) ||
      (voci.filter((x) => n(x).includes(q)).length === 1 && voci.find((x) => n(x).includes(q))) || voci.find((x) => senza(x.value) === q);
    if (!o || o.disabled) return { ok: false, voci: voci.map((x) => piano(x.label || x.text)).filter(Boolean).slice(0, 60) };
    el.focus(); if (el.multiple) o.selected = true; else { Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "selectedIndex").set.call(el, o.index); }
    el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true }));
    return { ok: true, scelto: piano(o.label || o.text) };
  };
  // Quanto si e' scorso, nel punto dove gira la rotella: la pagina o il riquadro che scorre li' dentro.
  const scorso = () => {
    let s = 0;
    for (let e = colpito(innerWidth / 2, innerHeight / 2); e; e = su(e)) if (e !== document.scrollingElement && e.scrollHeight > e.clientHeight + 2) s += e.scrollTop;
    const d = document.scrollingElement || document.documentElement;
    return { s: Math.round(s + d.scrollTop), fondo: d.scrollTop + innerHeight >= d.scrollHeight - 3, parte: d.scrollHeight > innerHeight ? Math.round(100 * (d.scrollTop + innerHeight) / d.scrollHeight) : 100 };
  };

  // L'avviso dei cookie: si dice di no da soli, con la scelta che lascia meno tracce. Mai «Accetta»: se un «no» non c'e' si lascia li'.
  const NO = /^(?:[x×✕✖]\s+)?(?:@COOKIE_NO@)[\s.!»>→✕×]*$/i;
  const sottoMano = (p) => { const r = siVede(p), q = r && colpito(r.left + r.width / 2, r.top + r.height / 2); return !!q && (dentro(p, q) || dentro(q, p)); };
  const cookie = (altro) => {   // altro: solo se c'e' un secondo avviso sopra quello a cui si e' appena risposto
    // Un avviso fatto di componenti uno dentro l'altro: da fuori il suo testo e' vuoto (iliad.it, 27/12/2026).
    const suo = (e) => {
      if ((e.innerText || "").trim().length > 40) return e.innerText.slice(0, 3000);
      let t = "";
      const giu = (x) => { for (const y of x.childNodes) { if (t.length > 3000) return; if (y.nodeType === 3) t += y.data + " "; else if (y.nodeType === 1 && !/^(?:STYLE|SCRIPT|TEMPLATE|NOSCRIPT)$/.test(y.tagName)) { if (y.shadowRoot) giu(y.shadowRoot); giu(y); } } };
      if (e.shadowRoot) giu(e.shadowRoot);
      giu(e);
      return t;
    };
    const parla = (e) => /@PARLA_DI_COOKIE@/i.test(suo(e));
    const pulsanti = [];
    ogni(document, (el) => { if (el.matches("button,a,[role=button],input[type=button],input[type=submit]") && NO.test(scritta(el) || piano(el.value || attr(el, "aria-label")))) pulsanti.push(el); });
    // Risposto di no, il sito ne apre un altro sopra («Accetta cookie strettamente necessari»): il primo e' ancora li' sotto, e si continuava a premere quello (mediasetinfinity.mediaset.it, 27/12/2026).
    const prima = globalThis.__jackNo && globalThis.__jackNo.deref(), libero = new Map(pulsanti.map((p) => [p, sottoMano(p)]));
    for (const p of pulsanti.sort((a, b) => libero.get(b) - libero.get(a))) {
      if (!siVede(p) || altro && (p === prima || !libero.get(p))) continue;
      for (let e = su(p), i = 0; e && e !== document.documentElement && i < 14; e = su(e), i++) {
        const segno = (attr(e, "id") + " " + attr(e, "class") + " " + attr(e, "aria-label") + " " + attr(e, "role")).toLowerCase(), s = getComputedStyle(e);
        const intero = e === document.body && self !== top;  // un riquadro intero che parla solo di cookie
        if ((/cookie|consent|gdpr|\bcmp|privacy|didomi|onetrust|iubenda|usercentrics|dialog/.test(segno) || s.position === "fixed" || s.position === "sticky" || intero) && parla(e)) {
          const n = scritta(p) || piano(p.value || attr(p, "aria-label")); globalThis.__jackNo = new WeakRef(p); p.click(); return n;
        }
      }
    }
    if (altro) return "";
    // «Chiudendo il banner restano solo i cookie tecnici»: la X vuol dire no, ed e' il sito a dirlo (Comune di Milano). Nei vecchi avvisi chiudere vuol dire si': quelli restano li'.
    // Certe X sono solo disegnate: che cosa fanno lo dice il codice della pagina (intesasanpaolo.com, 27/12/2026).
    const laX = (el) => { const n = piano(attr(el, "aria-label") || el.innerText || el.title); return n ? /^(?:x|×|✕|✖|(?:chiudi|close|cerrar|fermer|schließen|fechar)(?: .{0,30})?)$/i.test(n) : /(?:^|[-_ ])(?:close|chiudi|cerrar|fermer|dismiss)(?:$|[-_ ])/i.test(attr(el, "id") + " " + attr(el, "class")); };
    const NON_ACCETTI = /(?:\b(?:non|not|without|senza|no)|n['’]t) (?:\S+ )?(?:(?:acconsent|accett|accord|autorizz)\w*|(?:prest|d)\w* (?:il |alcun )?(?:tuo )?consenso|consent\w*|accept\w*|agree\w*)/gi;
    ogni(document, (el) => {
      if (globalThis.__jackX || !el.matches("button,a,[role=button]") || !laX(el) || !siVede(el)) return;
      for (let e = su(el), i = 0; e && e !== document.body && i < 8; e = su(e), i++) {
        const frasi = suo(e).split(/(?<=[.!?])\s+|\n/).filter((f) => /\b(?:chiu[ds]\w+|clos(?:e|ing)|(?:sulla|la|su) [\["«“]?[x×✕]\b)/i.test(f)), dice = frasi.map((f) => f.replace(NON_ACCETTI, " "));
        if (parla(e) && frasi.some((f, i) => dice[i] !== f || /tecnic|necessar|senza (?:accettare|cookie|altri|tracciament)|in assenza di|rifiut|without accepting|essential/i.test(f)) && !dice.some((f) => /acconsent|accett(?:i|a|erai|ate)\b|presti|agree|you accept|you consent/i.test(f))) { globalThis.__jackX = el; return; }
      }
    });
    const x = globalThis.__jackX; globalThis.__jackX = null;
    if (x) { globalThis.__jackNo = new WeakRef(x); x.click(); return piano(attr(x, "aria-label") || x.innerText || x.title) || "×"; }
    return "";
  };
  // L'avviso a cui si e' risposto c'e' ancora? (certi siti lo tolgono dopo un secondo, altri ricaricano la pagina)
  const cookieVia = () => { const p = globalThis.__jackNo && globalThis.__jackNo.deref(); if (!p || !p.isConnected || !siVede(p)) return true; if (!sottoMano(p)) cookie(true); return false; };
  return { chiusi, schiacciata, diChi, accanto, elementi, quanti, testo, sorveglia, quiete, punto, cambi, novita, vivo, vai, sotto, diQui, campo, campoDi, attivo, seleziona, infondo, imposta, scegli, scorso, cookie, cookieVia, pdf, bersaglio, colpito, arriva, coperchio, davantiA, dentroDi, diLato };
})()""".replace("@COOKIE_NO@", avvisi.COOKIE_NO).replace("@PARLA_DI_COOKIE@", avvisi.PARLA_DI_COOKIE)


# Una mail nuova ha gia' in fondo la firma, una risposta ha sotto il messaggio a cui si risponde: scrivendo «in fondo» il testo finiva sotto a tutti e due (25/12/2026).
_CITAZIONE = (r"(?:^|\n)[ \t>]*(?:--+[ \t\u00a0]*(?:\n|$)|_{6,}|-{2,}[ \t]*(?:messaggio originale|messaggio inoltrato|original message|forwarded message|urspr[üu]ngliche nachricht|message d'origine|mensaje original|"
              r"mensagem original)|(?:inviato da|sent from|envoy[ée] de|gesendet von|enviado d[eo]sde|enviado do) (?:i(?:phone|pad|l mio)|my|mon|meinem|mi|meu|outlook|samsung|android|gmail|mail)\b|"
              r"(?:da|from|de|von):[ \t]*\S[^\n]{0,200}\n(?:[^\n]{0,300}\n){0,5}(?:oggetto|subject|objet|betreff|asunto|assunto):|"
              r"(?:il|on|am|le|el|em)[ \t](?=[^\n]{0,60}\d)[^\n]{6,140}(?:ha scritto|wrote|schrieb|a [ée]crit|escribi[óo]|escreveu)[^\n]{0,80}:)")
_VUOTA_SOPRA, _C_E_UNA_CITAZIONE = re.compile(r"^[ \t\u200b\u00a0]*\n\s*\S"), re.compile("(?i)" + _CITAZIONE)
_POSTA = re.compile(r"(?i)e?-?mail|\bpost[ae]\b|outlook|\bolk\b|thunderbird|betterbird|evolution|geary|messag|nachricht|mensaje|mensagem|\bcorpo\b|\bbody\b|rispost|rispond|\brepl(?:y|ies)\b|antwort|r[ée]pon[ds]")


def e_una_mail(*dove) -> bool:
    """Il programma, la finestra, l'indirizzo della pagina o il nome del campo parlano di posta."""
    return any(_POSTA.search(str(d or "")) for d in dove)


_VOCE_NUOVA = re.compile(r"(?:[-*•·–—>◦‣▪☐☑✓✔]|\d{1,3}[.)]|[a-z]\)|\[.?\])[ \t]+\S")   # «- uova», «[ ] uova», «3. uova»: una riga sua
_APRE_LA_FIRMA = re.compile(r"(?i)[-_–—=*]{2,}|(?:cordial|distint|un cordiale|un caro|cari |tanti |i miei |i più |saluti|a presto|a dopo|un abbraccio|un saluto|grazie|in fede|con stima|(?:best|kind|warm|many)\b|regards|sincerely|yours|thank|cheers|"
                            r"(?:mit )?(?:freundlich|beste|viele|herzlich|liebe) |cordialement|bien |merci|saludos|un saludo|atentamente|gracias|atenciosamente|abraço|obrigad|inviat[oa] da|scarica |sent from|get outlook|von meinem|gesendet|envoyé|"
                            r"enviado|obtener|télécharge)")
_CHIAMA_QUALCUNO = re.compile(r"(?i)(?:ciao|gentil|egregi|spett|buon ?(?:giorno|di|sera|pomeriggio)|salve|car[oaie] |dear|hi\b|hello|hey|good (?:morning|afternoon|evening)|hallo|guten|sehr geehrt|lieber? \w+,|bonjour|bonsoir|salut\b|cher|hola|buen[oa]s|"
                              r"estimad|querid|ol[áa]\b|bom dia|boa |prezad)")


def _comincia_una_firma(riga: str) -> bool:
    """La prima riga scritta dopo quella vuota: «Piero Serra», «Cordiali saluti», «Inviato da iPhone» si'; «Ciao Marta», «Ti aspetto alle 8», «- pane» e' gia' il messaggio (25/12/2026)."""
    riga = riga.strip()
    if _APRE_LA_FIRMA.match(riga):
        return True
    parole = re.findall(r"[^\W\d_][\w.'’&-]*", riga[:120])
    return bool(parole) and len(parole) <= 7 and not _CHIAMA_QUALCUNO.match(riga) and not _VOCE_NUOVA.match(riga) and parole[0][0].isupper() and all(p[0].isupper() or len(p) < 4 for p in parole)


def sotto_c_e_la_firma(testo, posta: bool = True) -> bool:
    """Quello che c'e' gia' in un'area di testo e' solo una firma, o il messaggio a cui si risponde: quello che si scrive va sopra. Fuori dalla posta deve essere scritto chiaro («Inviato
    da…», «ha scritto:»): anche un elenco puo' cominciare con una riga vuota."""
    t = re.sub(r"\r\n?|[\x0b\u2028\u2029]", "\n", str(testo or ""))[:4000]
    if posta and _VUOTA_SOPRA.match(t):
        resto = t.strip()
        return _comincia_una_firma(resto.split("\n", 1)[0]) and len(resto) <= 500 and resto.count("\n") <= 14 or bool(_C_E_UNA_CITAZIONE.search(t))
    m = _C_E_UNA_CITAZIONE.search(t[:300])
    return bool(m) and not t[:m.start()].strip()


_VOCE_DI_ELENCO = re.compile(r"\s*(?:[-*•·–—>]|\d{1,3}[.)]|\[.?\])\s*\S")
_SI_STACCA = re.compile(r"[^\W_]|[«\"“('‘¿¡]")
_CONTINUA = re.compile(r"(?:e|ed|o|od|oppure|ma|con|per|che|perche'|perché|se|and|or|but|with|und|oder|mit|et|ou|mais|y|pero)\b")


_UN_VALORE = re.compile(r"[€$£]?\s?\d{1,4}(?:[.,:/-]\d{1,4}){0,3}\s?(?:€|\$|£|%|euro|eur)?")   # 2, 12,50 €, 08/01/2027, 14:30. Non un telefono: a quello se ne puo' aggiungere un altro


def tutto_intero(testo, dentro) -> bool:
    """Quello che si scrive e' gia' il valore nuovo tutto intero, e non un'aggiunta: contiene quello che nel campo c'e' adesso, o sono due numeri (2 → 3, una data, un prezzo). «preferisce
    il piano alto; culla» dove c'era «preferisce il piano alto» finiva scritto due volte (25/12/2026). «dentro» dev'essere tutto quello che c'e', non solo l'inizio."""
    t, d = piano(testo), piano(dentro)
    if not t or not d or len(d) > 20_000:
        return False
    lettere = len(re.sub(r"\W", "", d))
    return bool(_UN_VALORE.fullmatch(t) and _UN_VALORE.fullmatch(d)) or lettere >= 3 and t.startswith(d) or lettere >= 8 and d in t


def staccato(testo: str, c_e: str, righe: bool = False) -> str:
    """Quello che si aggiunge in fondo non si attacca all'ultima parola: «latte» e «uova» diventavano «latteuova» (25/12/2026). In un riquadro a piu' righe va a capo, in una riga sola ci
    vuole uno spazio. Niente se lo stacco c'e' gia', se il testo comincia da se' con un segno, o se e' il seguito di un numero, di un indirizzo, di un percorso."""
    if not testo or not c_e.strip() or c_e[-1:].isspace():
        return testo
    ultima, riga = c_e.split()[-1], c_e.rsplit("\n", 1)[-1]
    voce = _VOCE_NUOVA.match(testo) or testo[:1] == riga.strip()[:1] and testo[:1] in "-*•·–—>◦‣▪☐☑" and _VOCE_DI_ELENCO.match(testo)   # «-uova» sotto a «-latte»
    if voce and righe:   # «- latte» + «- uova» diventava «- latte- uova» (25/12/2026)
        return "\n" + testo
    if not voce and not _SI_STACCA.match(testo):
        return testo
    # «…comunico a tutti gli effetti di legge» + «la disdetta dal 31 gennaio.»: una frase lunga lasciata a meta' va avanti sulla stessa riga. «latte» + «uova» e' un elenco.
    a_meta = _CONTINUA.match(testo) or testo[:1].islower() and len(riga) >= 60 and not _VOCE_DI_ELENCO.match(riga)
    if righe and not (a_meta and ultima[-1:] not in ".!?:;"):
        return "\n" + testo
    if re.search(r"[/\\@=<>]", ultima) or testo[:1].isdigit() and not c_e.strip().count(" "):
        return testo
    if re.search(r"[^\W\d_][)\]»\"”'’]?$|[.!?;:,…]$", ultima):
        return " " + testo
    # «Cliente dal 2019» + «vuole la fattura», «120 €» + «consegna gratis»: dopo un numero una parola si stacca. «333» + «5550142», o un codice tutto attaccato, no.
    return " " + testo if not testo[:1].isdigit() and (" " in c_e.strip() or " " in testo.strip()) and re.search(r"[\d%€$£°)\]»\"”'’]$", ultima) else testo


# Le funzioni di Jack in questa pagina: si creano una volta sola. Il numero cambia quando cambiano, se no in una pagina gia' aperta restavano quelle di prima.
IN_PAGINA = f"globalThis.__jack29 || (globalThis.__jack29 = {_BASE_JS})"


def chiama(che: str, *argomenti) -> str:
    """Una funzione di _BASE_JS da eseguire nella pagina. Il segno /*jack:…*/ serve a riconoscerla (e alle prove)."""
    return (f"/*jack:{che}*/(() => {{ const J = {IN_PAGINA}; "
            f"return J.{che}({', '.join(json.dumps(a, ensure_ascii=False) for a in argomenti)}); }})()")


def su_questo(che: str, quale: str) -> str:
    """Come «chiama», ma su un pezzo di pagina dato dal browser («this»), per Runtime.callFunctionOn. quale: come si passa da quello all'elemento."""
    return f"function() {{ const J = {IN_PAGINA}, el = {quale}; return el ? J.{che}(el) : null; }}"


# ------------------------------------------------------------------ dall'elenco della pagina al testo per Jack

def visibile(testo) -> str:
    """Senza i segni che non si vedono (certi programmi li mettono attorno ai numeri di telefono): Jack ricopia un nome senza."""
    t = str(testo or "")
    return t if t.isascii() else "".join(c for c in t if unicodedata.category(c) != "Cf")


def _senza_accenti(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


_ricordati = functools.lru_cache(maxsize=4096)(_senza_accenti)
_DOVE_ACCENTI = re.compile(r"[^\x00-\x7f]{1,40}")


def senza_accenti(t: str) -> str:
    """Gli stessi nomi si rileggono migliaia di volte per scegliere un passo (27/12/2026: su una pagina grande il server restava fermo piu' di un secondo): quelli corti si tengono. Di uno lungo si guarda solo dove un accento puo' esserci (1/1/2027)."""
    return t if t.isascii() else _ricordati(t) if len(t) < 300 else _DOVE_ACCENTI.sub(lambda m: _ricordati(m[0]), t)


def piano(testo) -> str:
    return " ".join(senza_accenti(visibile(testo)).lower().split())


def nome_pulito(nome) -> str:
    """Il nome come sta nell'elenco, anche se Jack ha copiato lo stato o le note che gli stanno accanto."""
    n = re.sub(r"\s*\[(password|cursore qui|nuovo)\]", "", " ".join(str(nome or "").split()))
    n = re.sub(r"\s+\((?:di: |costa (?:prima )?(?:[\d€$£]|EUR|CHF)|si sceglie tra: |contiene «).*$", "", re.sub(r"\s*→\s*https?://\S*\s*$", "", n))   # da li' in poi sono note
    n = re.sub(r"\s*\((?:(?:non )?spuntata|a meta'|(?:non )?scelta|aperta?|chiuso|aperto|spento|attivo|obbligatorio|sei qui|fermo|in riproduzione|"
               r"non si scrive|da correggere|una data|data e ora|un orario|un mese|da -?[\d.]+ a -?[\d.]+)[^)]*\)\s*$", "", n)
    return n.replace("(senza nome)", "").strip()


def quanto_dire(elementi: list[dict]) -> int:
    """Quante lettere di ogni menu a tendina si dicono: con uno o due menu quasi tutte le voci, in un modulo pieno di menu solo le prime. Con dieci bici su ventidue l'AI ne ha scelta una a caso (25/12/2026)."""
    quanti = sum(1 for e in elementi if e.get("o"))
    return 800 if quanti <= 2 else 420 if quanti <= 5 else 220


def voci_dette(tra: str) -> list[str]:
    """Le voci scritte da si_sceglie(), una per una. «1 - City uomo, grigia, 2 - City uomo, blu»: le virgole dentro le voci non le dividono."""
    tra = re.sub(r" e altre \d+$", "", str(tra or "").strip())
    if tra.startswith("«"):
        return [v.strip() for v in re.findall(r"«([^«»]+)»", tra)]
    numerate = re.split(r", (?=\d{1,7} ?[-–:.)] ?[^\d\s])", tra) if re.match(r"\d{1,7} ?[-–:.)] ?[^\d\s]", tra) else []   # «9-10 anni, 11-12 anni, S, M, XL» non sono numerate: «XL» diventava «11-12 anni, S, M, XL»
    return [v.strip() for v in (numerate if len(numerate) > 1 and "," in "".join(numerate) else tra.split(", ")) if v.strip()]


def si_sceglie(voci, dentro="", quanto: int = 220) -> str:
    """« (si sceglie tra: Latina, Terracina)»: le altre voci di un menu a tendina. "" = non ce ne sono. Quelle con una virgola dentro vanno fra virgolette."""
    voci, dette, lungo = [v for v in voci or [] if v != dentro], [], 0
    virgole = any("," in v for v in voci)
    for v in voci:
        lungo += len(v) + (4 if virgole else 2)
        if lungo > quanto:
            break
        dette.append(f"«{v[:60].replace('«', '').replace('»', '')}»" if virgole else v[:60])
    return " (si sceglie tra: " + ", ".join(dette) + (f" e altre {len(voci) - len(dette)}" if len(voci) > len(dette) else "") + ")" if dette else ""


# Il numero della carta, il CVV e i codici per SMS li scrive l'utente nella pagina dove lavora Jack, e finivano nell'elenco che va all'AI (27/12/2026). Il valore vero resta sul PC, dove
# serve ai confronti: qui si decide solo che cosa se ne dice. Non sono password: un PIN dettato in chat Jack deve poterlo scrivere.
NASCOSTO = "già scritto, nascosto"
_CODICE_ARRIVATO = re.compile(r"(?i)\bcod\w*\b.{0,30}\bsms\b|\bsms\b.{0,30}\bcod|\bcodice (?:di |per la )?(?:verifica|autorizza\w+|temporaneo|usa e getta)\b|\b(?:verification|security|authentication|one[- ]time|login) (?:code|pass)|"
                              r"(?:best[äa]tigungs|verifizierungs|sicherheits)code|\bcode de (?:v[ée]rification|s[ée]curit[ée])|\bc[óo]digo de (?:verifica|seguri|segurança)")
# Questi nomi li hanno anche il codice di una prenotazione o di uno sconto: valgono solo con dentro da quattro a otto cifre, e nient'altro.
_FORSE_ARRIVATO = re.compile(r"(?i)\b(?:inseri(?:sci|re)|digitar?e?|immett(?:i|ere)|scriv(?:i|ere)) (?:qui )?(?:il )?(?:tuo )?codice\b(?=\W*$|\W+(?:che (?:hai|ti|abbiamo|è)|qui)\b)|\bcodice (?:a |di )?\d cifre\b|"
                             r"\bcodice (?:di conferma|(?:di |d['’])accesso|(?:appena )?(?:ricevuto|arrivato|inviato|mandato))\b|\benter (?:the |your )?code\b(?=\W*$|\W+(?:we|you|sent|from|here)\b)|"
                             r"\bconfirmation code\b|\b\d[- ]digit code\b|\bcode (?:de confirmation|re[çc]u|à \d chiffres)\b|\bc[óo]digo de (?:confirma|\d d[íi]gitos)|\b\d-stellige\w? code\b")
_UNA_CARTA = re.compile(r"4(?:\d{12}|\d{15}|\d{18})|(?:5[0-8]|2[2-7]|35|6\d)\d{14}|3[47]\d{13}|3(?:0[0-5]|[689]\d)\d{11}")   # come cominciano e quanto sono lunghe: un IMEI o un ordine non lo sono


# Una chiave appena creata e' scritta li', per intero e una volta sola. Quelle di forma conosciuta («sk-…») le toglieva gia' pc_browser; questa no, e l'AI l'ha letta, riscritta lei nel secondo sito e messa
# anche nella risposta (31/12/2026, con un'AI vera). Vale solo dove si parla di chiavi: un codice lungo da un'altra parte e' un ordine, un pacco, un file.
UNA_CHIAVE = "(una chiave: si copia con pc_browser_copia)"
_SI_PARLA_DI_CHIAVI = re.compile(
    r"(?i)\b(?:(?:api|secret|access|private|new|deploy|service|auth|license)[ -]?keys?|(?:api|access|auth|personal|secret|bearer|new|refresh|deploy|bot)[ -]tokens?|(?:client|new|webhook|app|signing)[ -]secrets?|"
    r"chiav[ei] (?:api|segret\w|private?|di accesso|di firma)|(?:nuova|tua|vostra|questa) chiave|token (?:api|di accesso|segreto|personale)|(?:nuovo|tuo) token|"
    r"cl[ée]s? (?:api|secr[èe]te|priv[ée]e|d['’]acc[èe]s)|nouvelle cl[ée]|claves? (?:api|secreta|privada|de acceso)|nueva clave|chaves? (?:api|secreta|privada|de acesso)|nova chave|(?:api|zugriffs|geheim|privat)[- ]?schl[üu]ssel|neuer? schl[üu]ssel)\b")
_LUNGA = re.compile(r"(?<![\w@./=%&+-])[\w-]{20,200}(?![\w@-]|\.\w)")
_UN_IBAN = re.compile(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}")


def e_un_codice(parola: str) -> bool:
    """«come-cambiare-la-password-2024» e' fatta di parole, «a8f5f167-44f4964e6c99» no."""
    if not re.search(r"\d", parola):
        return sum(a.islower() and b.isupper() for a, b in zip(parola, parola[1:])) > 4   # «kQwZpLrXvBnTmYsDaGh»
    return parola.isdigit() or any(len(p) > 7 and re.search(r"\d", p) and re.search(r"[A-Za-z]", p) for p in re.split(r"[-_]+", parola))


def chiavi_in(testo: str) -> list[str]:
    """Le chiavi scritte per intero in un testo che ne parla, li' vicino o nel titolo."""
    if not isinstance(testo, str) or not _SI_PARLA_DI_CHIAVI.search(testo):
        return []
    dal_titolo = bool(_SI_PARLA_DI_CHIAVI.search(testo, 0, 300))
    return list(dict.fromkeys(m[0] for m in _LUNGA.finditer(testo) if not m[0].isdigit() and not _UN_IBAN.fullmatch(m[0]) and e_un_codice(m[0])
                              and (dal_titolo or _SI_PARLA_DI_CHIAVI.search(testo, max(0, m.start() - 240), m.end() + 80))))


def senza_chiavi(testo: str) -> str:
    """Quello che si dice a Jack di una pagina, senza le chiavi. La stessa funzione la usa il server per un PC non ancora aggiornato."""
    for chiave in sorted(chiavi_in(testo), key=len, reverse=True):
        testo = testo.replace(chiave, UNA_CHIAVE)
    return testo


def _e_una_carta(valore: str) -> bool:
    cifre = re.sub(r"[\s.-]", "", valore)
    return bool(_UNA_CARTA.fullmatch(cifre)) and sum(sum(divmod(int(c) * (1 + i % 2), 10)) for i, c in enumerate(reversed(cifre))) % 10 == 0


def detto(e: dict) -> str:
    """Quello che c'e' in un campo come lo si puo' dire: carte e codici no, si dice solo che c'e' qualcosa."""
    v, n = str(e.get("v") or ""), str(e.get("n") or "")
    return NASCOSTO if v and (e.get("segreto") or SEGRETO.search(n) or _CODICE_ARRIVATO.search(n) or re.fullmatch(r"(?:\d[ -]?){4,8}", v) and _FORSE_ARRIVATO.search(n) or _e_una_carta(v)) else v


def riga(numero: int, e: dict, nuovo: bool = False, quanto: int = 220) -> str:
    r = f"{numero}. {e.get('t')}: {e.get('n') or '(senza nome)'}"
    if e.get("g"):
        r += f" (di: {e['g']})"
    elif e.get("e"):
        r += f" (costa {e['e']})"
    if e.get("s"):
        r += f" ({e['s']})"
    if dentro := detto(e):
        r += f" (contiene «{dentro}»)"
    r += si_sceglie(e.get("o"), dentro, quanto)
    if e.get("u"):
        r += f" → {e['u']}"
    return r + (" [password]" if e.get("p") else "") + (" [cursore qui]" if e.get("c") else "") + (" [nuovo]" if nuovo else "")


def _euro(testo: str) -> float | None:
    """«1.299,00 €», «$1,299.00», «39,90»: quanto fa. Il prezzo di adesso, non quello di prima."""
    m = re.search(r"\d[\d.,]*", testo.split("prima ")[0])
    if not m:
        return None
    n = m[0].strip(".,")
    if len(p := re.split(r"[.,]", n)) > 1 and len(p[-1]) != 3:
        return float("".join(p[:-1]) + "." + p[-1])
    return float("".join(p))


def dal_meno_caro(elementi: list[dict], quanti: int = 5) -> str:
    """I prodotti di una pagina in ordine di prezzo, a parole. "" = non e' un elenco di prodotti."""
    con = {e["n"]: (q, e["e"]) for e in elementi if e.get("e") and e.get("n") and (q := _euro(e["e"])) is not None}
    if len(con) < 3:
        return ""
    in_fila = sorted(con.items(), key=lambda x: x[1][0])
    return ", ".join(f"«{n[:50]}» {testo}" for n, (_q, testo) in in_fila[:quanti])


def dentro_ogni_prodotto(elementi: list[dict]) -> str:
    """Cercando una taglia in un elenco di prodotti non si trova niente: sta nella pagina di ognuno, e un'AI piccola non ci pensa (24/12/2026)."""
    fila = dal_meno_caro(elementi)
    return (f"\n(Questa pagina e' un elenco di prodotti: taglie, colori, misure e disponibilita' stanno nella pagina di ciascuno. Aprila con pc_browser_clicca e guarda li', "
            f"poi torna indietro e prova il successivo. Dal meno caro: {fila}.)") if fila else ""


def firma(e: dict) -> tuple:
    return e.get("t"), e.get("n"), e.get("g") or ""


# Come finisce l'indirizzo di un sito: una lista sola, per il server e per il PC. Prima erano tre diverse, e «scarpe-verdolini.shop» passava per un programma (24/12/2026).
FINALI = ("com|org|net|info|biz|app|dev|io|ai|me|tv|co|shop|store|online|site|cloud|blog|travel|hotel|restaurant|pizza|studio|agency|news|eu|gov|edu|test|"
          "it|sm|va|uk|ie|de|at|ch|fr|be|lu|nl|es|pt|gr|mt|pl|ro|bg|cz|sk|si|hr|ba|al|hu|dk|se|no|fi|ee|lv|lt|tr|ru|ua|us|ca|mx|br|ar|cl|au|nz|jp|cn|kr|il|ae|za")
SITO = re.compile(rf"(?i)^(https?://|www\.|localhost\b)|^[a-z0-9-]+(\.[a-z0-9-]+)*\.({FINALI})(:\d{{2,5}})?(/\S*)?$")

_SI = re.compile(r"(?i)^\W*(?:s[iì]|yes|ok|true|vero|on|1|x|spuntat[ao]|spunta|attiv[ao]|attivat[ao]|acces[ao]|scelt[ao]|selezionat[ao]|con (?:la )?spunta|checked|selected|ticked|angekreuzt|ausgew[äa]hlt|aktiviert|coch[ée]e|marcada|activada)\W*$")
_NO = re.compile(r"(?i)^\W*(?:no|false|falso|off|0|non (?:è |e' |e )?(?:spuntat|attiv|scelt|selezionat)\w*|spent[ao]|disattiv\w*|togli\w*|deselezionat[ao]|de-?spuntat[ao]|smarcat[ao]|senza (?:la )?spunta|un(?:checked|selected|ticked)|de-?selected|"
                 r"not (?:checked|selected|ticked)|nicht (?:angekreuzt|ausgew[äa]hlt|aktiviert)|abgew[äa]hlt|deaktiviert|(?:d[ée]|non )coch[ée]e|desmarcada|no marcada|n[ãa]o marcada|desactivada|desativada)\W*$")


def si_o_no(testo) -> bool | None:
    """«si'», «attiva», «no», «non spuntata»: quello che si vuole di una casella. None = e' un'altra cosa."""
    return True if _SI.match(str(testo or "")) else False if _NO.match(str(testo or "")) else None


_DI_CASELLA = re.compile(r"\b(?:(?:la |il |lo |una |the |a |die |das |el |le |a )?(?:casella|spunta|check ?box|opzione|option|stato|status|state|box|kastchen|casilla|caixa|case)|e'|is|ist|est|esta|ora|adesso|now|risulta|diventa|resta|rimane|sia|deve essere|must be|should be)(?!\w)|[^\w\s']")
_TOLTA = re.compile(r"(?:non (?:c'e'|c'e|si vede|presente)(?: piu)?|tolta|rimossa|sparita|assente|vuota|via|nessuna|removed|cleared|empty|disabled|gone)")
_MESSA = re.compile(r"(?:c'e'|c'e|presente|messa|marcata|segnata|enabled|on)")


def stato_atteso(atteso, nome="") -> bool | None:
    """«Mi aspetto: Deselezionata», «novita': non spuntata», «spunta tolta», detto di una casella: e' come deve restare lei. None = e' una scritta da cercare nella pagina, o il suo nome.
    «Deselezionata, che ti aspettavi, NON si vede», e la fila di gesti si fermava li', subito prima di «Prenota i posti» (26/12/2026, con un'AI vera)."""
    detto, suo = piano(str(atteso or "")[:200]).replace("è", "e'"), piano(str(nome or "")[:200])
    if not detto or corto(detto) == corto(suo):
        return None
    if (come := si_o_no(detto)) is not None:
        return come
    sue = {p for p in re.findall(r"\w{3,}", suo) if p not in ("non", "not", "nicht", "pas", "senza", "ohne", "sans", "without")}
    resto = " ".join(p for p in _DI_CASELLA.sub(" ", detto.replace(suo, " ") if suo else detto).split() if p not in sue)
    resto = re.sub(r"^(?:e|di|della|del|the|la|il|le|i|of|su|sulla|per) | (?:e|di|su)$", "", resto).strip()
    if (come := si_o_no(resto)) is not None:
        return come
    return False if _TOLTA.fullmatch(resto) else True if _MESSA.fullmatch(resto) else None


def com_e_adesso(atteso, e: dict | None) -> bool | None:
    """«Mi aspetto: spuntata», detto di una casella: non e' una scritta da cercare nella pagina, e' come sta lei. None = non parlava di questo. Prima si rispondeva «spuntata, che ti
    aspettavi, NON si vede» proprio dopo averla spuntata, e la si toglieva di nuovo (24/12/2026)."""
    voluto, ora = stato_atteso(atteso, (e or {}).get("n")), acceso(e or {})
    return None if voluto is None or ora is None else voluto is ora


def acceso(e: dict) -> bool | None:
    """Una casella o una scelta com'e' adesso: True = spuntata (o scelta), False = no, None = non lo dice."""
    stati = [s.strip() for s in str(e.get("s") or "").split(",")]
    return True if any(s in ("spuntata", "scelta") for s in stati) else False if any(s in ("non spuntata", "non scelta") for s in stati) else None


def stessa_meta(trovati: list[dict]) -> list[dict]:
    """Due link «Corsa», in cima e in mezzo alla pagina, che portano allo stesso indirizzo: e' lo stesso, si prende quello che si vede. Chiedere «quale?» faceva
    girare a vuoto un'AI piccola (24/12/2026)."""
    if len(trovati) > 1 and trovati[0].get("va") and len({(piano(e.get("n")), e.get("va")) for e in trovati}) == 1:
        return [next((e for e in trovati if e.get("vista") and not e.get("sotto")), trovati[0])]
    return trovati


def del_gruppo(trovati: list[dict], nome) -> list[dict]:
    """Jack ha copiato anche di che cosa e' («Aggiungi al carrello (di: Lago 43)»): fra tanti uguali e' quello."""
    m = re.search(r"\(di: (.{3,})", str(nome or ""))
    detto = piano(m[1]) if m else ""
    suoi = [e for e in trovati if e.get("g") and (detto.startswith(piano(e["g"])) or piano(e["g"]).startswith(detto.rstrip(" )")))] if detto else []
    return suoi if len(suoi) == 1 else trovati


_NON_UNA_PAGINA = re.compile(r"(?i)\b(?:carrello|cart|basket|accedi|login|log ?in|sign ?in|registrati|privacy|cookies?|termini|condizioni|facebook|instagram|twitter|youtube|tiktok|linkedin|whatsapp|"
                             r"italiano|english|deutsch|français|español|create account|crea un'utenza|donate|dona|talk|discussione|edit|modifica|view history|cronologia)\b|^\W*(?:home|indietro|avanti|chiudi|x)?\W*$")


_CERCA_QUI = re.compile(r"(?i)\b(?:cerca|ricerca|trova|search|find|suche|suchen|recherche|rechercher|chercher|buscar|busca|búsqueda|pesquis\w*|procurar|zoek\w*|sök|søg|søk|hae|szukaj|hledat|hľadať|keres\w*|"
                        r"c[aă]ut\w*|ara|αναζήτηση|поиск|найти|пошук)\b|検索|搜索|搜尋|검색|بحث|חיפוש|खोज|ค้นหา")
# L'indirizzo di una pagina di risultati: «?q=la+luna», «/search/scarpe». Le etichette della pubblicita' (utm_term) no.
RISULTATI = re.compile(r"(?i)[?&](?!utm_)[\w\[\].-]{0,30}?(?:q|k|s|kw|nkw|query|search\w{0,8}|cerca\w{0,3}|ricerca|keywords?|term|testo?|text|titolo|title|parol[ae]|such\w{0,8}|busc\w{0,5}|recherche)(?:%5B\w{0,20}%5D|\[\w{0,20}\])?=[^&#]{2,}|"
                       r"/(?:search|cerca|ricerca|suche|recherche|buscar|busca)/[^/?#]{2,}")


def casella_cerca(dati: dict) -> tuple[str, str]:
    """La casella di ricerca del sito e il suo pulsante: («Titolo, autore o argomento», «Cerca»). La dice il nome, o il pulsante che ha accanto. ("", "") = non c'e'."""
    voci = dati.get("elementi") or []
    for i, e in enumerate(voci):
        nome = " ".join(str(e.get("n") or "").split())
        if e.get("t") not in ("campo di testo", "area di testo") or e.get("p") or not nome or re.search(r"spento|non si scrive|una data|un orario|un mese", str(e.get("s") or "")):
            continue
        accanto = next((" ".join(str(x.get("n") or "").split()) for x in voci[i + 1:i + 3] if x.get("t") in ("pulsante", "link")), "")
        tasto = accanto if len(accanto) <= 30 and _CERCA_QUI.search(accanto) else ""
        if tasto or len(nome) <= 60 and _CERCA_QUI.search(nome):
            return nome, tasto
    return "", ""


def cerca_quello(dati: dict, testo: str, vuole) -> str:
    """Una pagina appena aperta: quello che vuole l'utente qui non c'e', e il sito ha la sua ricerca. Un'AI vera davanti alla casella «Titolo, autore o argomento» andava in «La tua tessera»
    a cercare «Accedi» (24/12/2026)."""
    vuole = " ".join(str(vuole or "").split())[:90]
    if len(vuole) < 2 or RISULTATI.search(str(dati.get("url") or "")) or _di_fila(vuole) in _di_fila(str(testo or "")[:300_000]) or any(piano(vuole) in piano(e.get("n")) for e in dati.get("elementi") or []):
        return ""
    casella = casella_cerca(dati)[0]
    return (f"\n(L'utente vuole «{vuole}», e in questa pagina non c'e'. Il sito ha la sua ricerca: pc_browser_scrivi con nome = «{casella}», testo = «{vuole}», invio = true. Quello che ci vuole fare, "
            "come prenotarlo o comprarlo, sta poi nella pagina di quella cosa.)") if casella else ""


def cercalo_li(dati: dict) -> str:
    """La cosa che vuole non e' in questa pagina, ma il sito ha la sua ricerca: prima quella. Un'AI vera cercava «prenota» nella pagina iniziale di una biblioteca, e il titolo del
    libro nella casella non l'ha piu' scritto (24/12/2026)."""
    if RISULTATI.search(str(dati.get("url") or "")):
        return ""
    casella, tasto = casella_cerca(dati)
    return (f"\n(Questo sito ha la sua ricerca: scrivi nella casella «{casella}» il nome della cosa che vuole l'utente (il titolo, il prodotto), con pc_browser_scrivi e invio = true"
            + (f", o poi «{tasto}»" if tasto else "") + ". Quello che ci vuoi fare, come prenotarla o comprarla, sta nella pagina di quella cosa.)") if casella else ""


def altre_pagine(dati: dict, parole=(), quante: int = 8, giuste: bool = False) -> str:
    """Una cosa cercata in una pagina e non trovata puo' stare in un'altra dello stesso sito: si dice quali ci sono, prima quelle che c'entrano. Un'AI piccola
    guardava solo la prima pagina, e rispondeva che il sito non ha le scarpe da corsa con «Corsa» li' davanti (24/12/2026). «giuste»: solo quelle che c'entrano."""
    qui = str(dati.get("url") or "").split("#")[0].rstrip("/")
    casa = re.sub(r"^https?://(?:www\.)?", "", qui).split("/")[0]
    radici = [piano(p)[:max(4, len(p) - 2)] for p in parole if len(str(p)) > 3]
    voci: dict[str, tuple] = {}
    for e in dati.get("elementi") or []:
        nome, dove = " ".join(str(e.get("n") or "").split()), str(e.get("va") or "").split("#")[0].rstrip("/")
        if e.get("t") != "link" or not 2 <= len(nome) <= 40 or not dove or dove == qui or re.sub(r"^https?://(?:www\.)?", "", dove).split("/")[0] != casa or _NON_UNA_PAGINA.search(nome):
            continue
        voci.setdefault(dove, (not any(r in piano(nome) or r in piano(dove[len("https://") + len(casa):]) for r in radici), len(voci), nome))
    if giuste or len(voci) > 40:   # un'enciclopedia, un giornale: di centinaia di pagine si nominano solo quelle che c'entrano
        voci = {d: v for d, v in voci.items() if not v[0]}
    if not voci:
        return ""
    in_fila = sorted(voci.values())[:quante]
    return (f"\n(Questa e' una pagina sola del sito. Le altre: {', '.join(f'«{n}»' for _s, _i, n in in_fila)}. Prima di dire che una cosa non c'e' apri "
            f"{'«' + in_fila[0][2] + '»' if not in_fila[0][0] else 'quella dove puo\' stare'} con pc_browser_clicca e guarda li'.)")


# Di che cosa parla un riquadro che non ha chiesto nessuno: donazioni, newsletter, sconti, l'app, le notifiche, un sondaggio.
_NON_RICHIESTO = re.compile(r"(?i)newsletter|iscri[vz]|abbonat|subscri|sign ?up|abonn|suscr[ií]|assine|inscrev|inscri[tr]|anmeld|подпис|підпис|"
                            r"\bdon(?:a|at\w*|azion\w*|e|er|ez|ner|ar|aci[oó]n\w*|eer|eren)\b|spende|пожертв|寄付|捐|"
                            r"scont[oi]|coupon|offert[ae] (?:special|esclusiv|lampo|per te|riservat|limitat|di benvenuto|del giorno)|promo|discount|\bsale\b|\bdeals?\b|rabatt|r[ée]duction|descuento|desconto|oferta (?:especial|exclusiva|limitada|del d[ií]a|do dia)|korting|zniżk|скидк|indirim|割引|折扣|[-−–] ?\d{1,2} ?%|\d ?% ?off|(?:get|save|ottieni|risparmia|sparen?|profitez|ahorra|economize)\b.{0,20}\d ?%|"
                            r"scaric\w* (?:la |l['’]|la nostra |l['’]a)?app|\b(?:our|the|nostra|unsere|notre|nuestra|nosso) app\b|\bapp\b.{0,30}(?:gratis|free|download|scaric|install)|(?:download|get|install)\b.{0,20}\bapp\b|"
                            r"notific|benachrichtig|уведомл|bildirim|powiadom|通知|sondaggi|survey|umfrage|enqu[êe]te|encuesta|pesquisa|feedback|anket|опрос|"
                            r"pubblicit|advert|sponsor|werbung|publicit|anuncio|реклам|reklam|free trial|prova gratuita|gratis testen|essai gratuit")
_TOGLIE_DI_MEZZO = re.compile(r"(?i)^(?:[x×✕✖⨯✗✘]|minimi[sz]e|minimizza|riduci|collapse|comprimi|nascondi|hide|dismiss(?: .{2,40})?|ignora(?: .{2,50})?|ignore(?: .{2,40})?|ausblenden|masquer|réduire|ocultar|minimizar|recolher)$")


def non_richiesto(testo) -> bool:
    """Donazioni, newsletter, sconti, «scarica l'app»: quello che un sito mette davanti senza che nessuno l'abbia chiesto."""
    return bool(_NON_RICHIESTO.search(str(testo or "")))


def da_chiudere(dati: dict, parole=(), gia=()) -> dict | None:
    """Il pulsante che toglie di mezzo il riquadro che un sito mette davanti appena si apre: donazioni, newsletter, «scarica l'app», sconti. Una persona lo chiude senza pensarci; un'AI
    vera davanti alle donazioni di Wikipedia ha cliccato sei volte una casella che nell'elenco non c'era piu', perche' il riquadro la copriva (24/12/2026). «Non ora» e «No, grazie»
    valgono sempre; «Chiudi» e la X solo se il riquadro parla di cose cosi': una scheda di Trello o una foto si aprono davanti alla pagina, con la X, e sono quello che si cercava. Mai «OK»
    o «Accetta». None = niente da togliere: non copre niente, chiede una password, o parla proprio di quello che vuole l'utente (parole)."""
    tutti = dati.get("elementi") or []
    suoi = [e for e in tutti if e.get("d")]
    if not dati.get("davanti") or not suoi or not any(e.get("sotto") for e in tutti) or any(e.get("p") for e in suoi):
        return None
    detto = piano(" ".join([str(dati["davanti"]), *(str(e.get("n") or "") for e in suoi)]))
    if any(len(p) > 3 and re.search(rf"(?<!\w){re.escape(piano(p)[:6])}", detto) for p in map(str, parole or ())):
        return None
    premono = [e for e in suoi if e.get("t") in ("pulsante", "link") and "spento" not in str(e.get("s") or "") and firma(e) not in gia]
    si_puo = [lambda n: avvisi.NO.match(n)]
    if _NON_RICHIESTO.search(detto):
        si_puo += [lambda n: len(n) <= 40 and CHIUDE.search(n), lambda n: _TOGLIE_DI_MEZZO.match(n)]
    for va in si_puo:
        if e := next((e for e in premono if va(str(e.get("n") or "").strip())), None):
            return e
    return None


_UN_GIORNO = re.compile(r"[12]?\d|3[01]")
# «Fine settimana» sta in tanti calendari, e non li chiude.
_FINE_DEL_CALENDARIO = re.compile(r"(?i)(?:fine|fatto|done|fertig|termin[ée]|listo|hecho|conclu[ií]do|gereed|gotowe|готово|完成|完了)(?=$|\s*[.:,!·–-]).{0,120}")
_VIA_IL_CALENDARIO = re.compile(r"(?i)(?:ok|[x×✕✖]|(?:chiudi|close|schlie(?:ß|ss)en|fermer|cerrar|fechar|sluiten|zamknij)(?: (?:il |the |le |el |o )?(?:calend\w+|finestra|dialog\w*))?)")


def del_calendario(dati: dict) -> dict | None:
    """Il calendario aperto davanti alla pagina: il pulsante «Fine», che lo chiude tenendo il giorno scelto, se no quello che lo chiude e basta; {} = si chiude solo con Esc.
    None = davanti non c'e' un calendario, o insieme ai giorni c'e' un modulo gia' cominciato, che chiudendo si perderebbe."""
    suoi = [e for e in dati.get("elementi") or [] if e.get("d")]
    nomi = [(e, str(e.get("n") or "").strip()) for e in suoi]
    if len({n for _e, n in nomi if _UN_GIORNO.fullmatch(n)}) < 15:
        return None
    premono = [(e, n) for e, n in nomi if e.get("t") in ("pulsante", "link") and n and "spento" not in str(e.get("s") or "")]
    if fine := next((e for e, n in premono if _FINE_DEL_CALENDARIO.fullmatch(n)), None):
        return fine
    if any(e.get("t") in ("campo di testo", "area di testo") and e.get("v") and not re.search(r"\d", str(e["v"])) for e in suoi):
        return None
    return next((e for e, n in premono if _VIA_IL_CALENDARIO.fullmatch(n)), {})


def _righe_della_pagina(elementi: list[dict]) -> dict[int, float]:
    """A che altezza sta la riga di ognuno. Due campi accanto non hanno mai proprio lo stesso centro: «NAME_OF_VARIABLE» stava un punto piu' giu' di «value», e finiva dopo di lui (31/12/2026). Uno sopra l'altro
    hanno i centri lontani almeno quanto il piu' basso dei due; sulla stessa riga molto meno."""
    riga, capo = {}, None
    for e in sorted(elementi, key=lambda e: e.get("y", 0)):
        y, alto = e.get("y", 0), max(1.0, float(e.get("h") or 0))
        if capo is None or y - capo[0] > min(alto, capo[1]) / 2:
            capo = (y, alto)
        riga[id(e)] = capo[0]
    return riga


def ordina(elementi: list[dict], nuovi: set | None = None, massimo: int = MASSIMO_ELEMENTI) -> tuple[list[dict], int]:
    """Quelli da mostrare, dall'alto in basso: prima la finestrella che sta davanti, poi cio' che si vede, poi piu' giu' nella pagina; sulla stessa riga, nell'ordine della pagina. Cio' che sta sotto una
    finestrella si lascia fuori; cio' che e' appena comparso c'e' sempre. Ritorna (elenco, quanti ne restano fuori)."""
    sopra = [e for e in elementi if not e.get("sotto")] or elementi
    riga = _righe_della_pagina(sopra)
    sopra = sorted(sopra, key=lambda e: (not e.get("d"), not e.get("vista"), riga[id(e)]))
    visti: set = set()   # lo stesso link due volte (in cima e nel testo) si mostra una volta
    sopra = [e for e in sopra if not e.get("va") or not e.get("n") or (chi := (e.get("t"), piano(e["n"]), e["va"])) not in visti and not visti.add(chi)]
    scelti = sopra[:massimo]
    if nuovi:
        presenti = {id(e) for e in scelti}
        mancano = [e for e in sopra[massimo:] if firma(e) in nuovi and id(e) not in presenti][:12]
        scelti = scelti[:massimo - len(mancano)] + mancano
    # Due mesi di calendario riempiono l'elenco da soli, e «Fine», che sta in fondo, non si vedeva mai (Google Voli, 28/12/2026)
    if len(sopra) > len(scelti) and sum(bool(e.get("d") and _UN_GIORNO.fullmatch(str(e.get("n") or ""))) for e in sopra) > 15:
        presenti = {id(e) for e in scelti}
        tasti = [e for e in sopra if e.get("d") and e.get("n") and id(e) not in presenti and not _UN_GIORNO.fullmatch(str(e["n"]))][:8]
        scelti = scelti[:len(scelti) - len(tasti)] + tasti
    return scelti, len(sopra) - len(scelti)


def _nomi(voci: list) -> str:
    unici = list(dict.fromkeys(str(v)[:60] for v in voci if str(v or "").strip()))
    return ", ".join(f"«{n}»" for n in unici[:MASSIMO_NUOVI]) + (f" e altri {len(unici) - MASSIMO_NUOVI}" if len(unici) > MASSIMO_NUOVI else "")


_PUNTINI = re.compile(r"(?:…|\.{3})\W{0,3}$")


def lavora(novita: dict, dati: dict, premuto: dict | None = None) -> tuple[str, float]:
    """Dopo il gesto il sito sta ancora lavorando? (che cosa dice, quanti secondi vale la pena aspettarlo); "" = ha finito. Il pulsante premuto che si e' spento e una scritta coi
    puntini bastano in ogni lingua."""
    spento = bool(premuto) and any(e.get("i") == premuto.get("i") and "spento" in str(e.get("s") or "").split(", ") for e in dati.get("elementi") or [])
    for r in novita.get("righe") or []:
        puntini = bool(_PUNTINI.search(r))
        if len(r) <= 80 and (LAVORA.search(r) or FORSE_LAVORA.search(r) and (spento or puntini) or spento and puntini):
            return r, 12.0 if spento or not CARICA.search(r) else 4.0
    if novita.get("gira"):
        return "una rotellina che gira", 12.0 if spento else 2.0
    return (SI_E_SPENTO, 3.0) if spento and not novita.get("righe") else ("", 0.0)


# «Create» si spegne e basta, e la chiave nuova compare mezzo secondo dopo: letta subito, la pagina diceva solo che il pulsante era spento, e «Save» risultava senza conferma (31/12/2026, con un'AI vera).
SI_E_SPENTO = "il pulsante premuto si e' spento"


def differenze(prima: dict | None, dopo: dict, novita: dict | None = None) -> list[str]:
    """Che cosa e' cambiato nella pagina dopo il gesto, a parole. [] = niente di visibile."""
    out = []
    novita = novita or {}
    if not prima:
        return out
    cambiata = str(prima.get("url") or "") != str(dopo.get("url") or "")
    if cambiata:
        out.append(f"adesso sei su «{str(dopo.get('titolo') or 'pagina')[:80]}» ({str(dopo.get('url') or '')[:100]})")
    elif str(prima.get("titolo") or "") != str(dopo.get("titolo") or ""):
        out.append(f"il titolo ora e' «{str(dopo.get('titolo') or '')[:80]}»")
    if dopo.get("davanti") and dopo.get("davanti") != prima.get("davanti"):
        out.append(f"si e' aperto un riquadro davanti: «{dopo['davanti']}»")
    elif prima.get("davanti") and not dopo.get("davanti") and not cambiata:
        out.append(f"il riquadro «{prima['davanti']}» si e' chiuso")
    nuovi_avvisi = [a for a in dopo.get("avvisi") or [] if a not in (prima.get("avvisi") or [])]
    if nuovi_avvisi:
        out.append("la pagina avvisa: " + _nomi(nuovi_avvisi))
    if cambiata:
        return out
    # Uno stesso pulsante che ha cambiato stato: la casella si e' spuntata, il menu si e' aperto.
    a, b = prima.get("elementi") or [], dopo.get("elementi") or []
    da, a_ = {}, {}
    for e in a:
        da.setdefault(firma(e), []).append((e.get("s") or "", e.get("v") or ""))
    for e in b:
        a_.setdefault(firma(e), []).append((e.get("s") or "", e.get("v") or "", detto(e)))
    for k in da.keys() & a_.keys():
        if len(da[k]) != len(a_[k]):
            continue
        for (s0, v0), (s1, v1, si_dice) in zip(da[k], a_[k]):
            chi = f"«{str(k[1])[:50] or 'senza nome'}»" + (f" (di: {k[2][:40]})" if k[2] else "")
            if v0 != v1:
                out.append(f"{chi} ora " + (f"contiene «{si_dice}»" if v1 else "e' vuoto"))
            if s0 != s1:
                out.append(f"{chi} ora e' {s1 or 'come normale'}")
    ca, cb = Counter(firma(e) for e in a), Counter(firma(e) for e in b)
    nuovi, spariti = [k[1] for k in (cb - ca)], [k[1] for k in (ca - cb)]
    if nuovi:
        out.append("comparsi " + _nomi(nuovi))
    detti = " ".join(piano(x) for x in [*nuovi, *nuovi_avvisi])
    righe = [r for r in novita.get("righe") or [] if piano(r) not in detti]
    if righe:
        out.append("si legge in piu': " + _nomi(righe))
    if novita.get("lampo"):
        out.append("e' comparso per un attimo " + _nomi(novita["lampo"]))
    if spariti and len(out) < 4:
        out.append("spariti " + _nomi(spariti))
    elif not out and novita.get("andate"):
        out.append("sono sparite delle scritte")
    return out


_UN_NUMERO = re.compile(r"\d(?:[\d.,'’\s]{0,24}\d)?")
_NUMERI = re.compile(r"\d[\d.,'’\u00a0\u202f\u2009 ]{0,24}")


_DEI_SOLDI = re.compile(r"(?:il |i |le )?(?:prezz[oi]|cost[oi]|tariff[ae]|prices?|pricing|costs?|preis|preise|precios?|prix)|quanto costa|how much")
_UNA_CIFRA = re.compile(r"(?i)(?:€|\$|£|\b(?:eur|euro|usd|chf|gbp)\b)\s?\d|\d\s?(?:€|\$|£|(?:eur|euro|usd|chf|gbp)\b)")
_DEGLI_ORARI = re.compile(r"(?:gli |l'|l')?(?:orario|orari|apertura|aperture)(?: di apertura)?|a che ora(?: apre| chiude)?|(?:opening )?hours|horarios?|horaires?|offnungszeiten")
_UN_ORARIO = re.compile(r"(?<![\d.,])\d{1,2}[:.]\d{2}(?![\d.,]|\s?(?:€|eur))")


def altre_parole(cerca) -> list[str]:
    """Che cos'altro provare quando una parola nella pagina non c'e': «orario» dove c'e' scritto «Orari», «data o biglietti o 12/01» una cosa per volta (28/12/2026)."""
    p = piano(cerca)
    pezzi = [x.strip(" '\"«»") for x in re.split(r"\s+(?:o|oppure|or|ou|oder|e)\s+|\s*[,;|]\s*|\s+/\s+", p)] if len(p) > 4 else []
    tronche = [" ".join(w[:-1] if len(w) >= 5 and w[-1] in "aeio" and w.isalpha() else w for w in x.split()) for x in (p, *pezzi)]
    return [x for x in dict.fromkeys((*pezzi, *tronche)) if len(x) >= 3 and x != p][:6]


def _righe_con(righe: list[str], cercato: str) -> list[int]:
    """Le righe che parlano di quello che si cerca. Un numero vale comunque sia scritto: «20613» trova «20,613» e «20.613», e prima no (24/12/2026)."""
    cifre = re.sub(r"\D", "", cercato) if _UN_NUMERO.fullmatch(cercato) else ""
    if len(cifre) >= 4 and (lui := [i for i, r in enumerate(righe) for n in _NUMERI.findall(r)
                                    if cifre in (re.sub(r"\D", "", n), re.sub(r"\D", "", re.sub(r"[.,]\d{1,2}\D*$", "", n)))]):   # anche coi centesimi: «1250» e' «1.250,00»
        return list(dict.fromkeys(lui))
    cercato = cercato.replace(" | ", " ")
    dette = [i for i, r in enumerate(righe) if cercato in _di_fila(r)]
    if in_cifre := _UNA_CIFRA if _DEI_SOLDI.fullmatch(cercato) else _UN_ORARIO if _DEGLI_ORARI.fullmatch(cercato) else None:   # chi cerca «prezzo» vuole vedere «12,99 €», anche se la parola non c'e'
        scritte = [i for i, r in enumerate(righe) if in_cifre.search(r)]
        if scritte and (not dette or len(scritte) <= 60):
            return sorted({*dette, *scritte[:120]})
    if dette := dette or [i for i, r in enumerate(righe) if all(p in piano(r) for p in cercato.split())]:
        return dette
    return sorted({i for x in altre_parole(cercato) for i, r in enumerate(righe) if x in _di_fila(r)})


def _di_fila(testo) -> str:
    """Come «piano», senza le stanghette fra le colonne: «Totale 79,00 €» vale anche se nella pagina sono due celle."""
    return piano(testo).replace(" | ", " ")


def _intestazioni(righe: list[str]) -> list[int]:
    """Per ogni riga, la prima della tabella dove sta: senza, «Ajax | 1.204 | 3.200» non dice quale colonna e' il prezzo. Fuori dalle tabelle, la riga stessa."""
    prime: list[int] = []
    for i, r in enumerate(righe):
        prime.append(prime[-1] if i and " | " in f" {r}" and " | " in f" {righe[i - 1]}" else i)
    return prime


_UN_TITOLO = re.compile(r"^[^|]{2,60}[^.;,!?|]$")   # «Ingredienti», «Orari di apertura»: quello che si cerca sta nelle righe sotto


def _quante_dopo(righe: list[str], i: int, volte: int, massimo: int) -> int:
    """Quante righe servono dopo quella trovata: sotto un titolo tutto il suo pezzo, se la parola c'e' poche volte un po' di piu'. «Ingredienti» nella ricetta della carbonara dava il titolo e la riga con le calorie (28/12/2026)."""
    if massimo < 4000 or volte > 12:
        return 4
    if not _UN_TITOLO.match(righe[i].strip()):
        return 12 if volte <= 3 else 6
    lungo = 0
    for n in range(i + 1, min(len(righe), i + 60)):
        lungo += len(righe[n]) + 1
        if lungo > massimo // (3 * volte):
            return max(4, n - i)
    return min(len(righe), i + 60) - i


def pezzo(testo: str, testa: str, cerca="", parte=1, massimo: int = 12000) -> str:
    """Il testo di una pagina (o di un PDF) come lo legge Jack: con «cerca» solo i punti che ne parlano, in tutto il testo; con
    «parte» il seguito di una pagina lunga."""
    cercato = piano(cerca)
    if cercato:
        righe = [r for r in testo.split("\n") if r.strip()]
        if not (colpite := _righe_con(righe, cercato)):
            return f"{testa}\nIn tutta la pagina non c'è scritto «{cerca}»."
        prime, volte = _intestazioni(righe), "una volta" if len(colpite) == 1 else f"{len(colpite)} volte"
        if massimo >= 4000 and len(righe) <= 120 and sum(map(len, righe)) <= massimo // 2:   # una pagina corta si legge intera: a pezzi manca sempre quello che serve
            return f"{testa}, dove si parla di «{cerca}» ({volte}). È tutta qui:\n" + "\n".join(righe)
        tenute, pezzi, lungo = sorted({j for i in colpite for j in (prime[i], *range(max(0, i - 2), min(len(righe), i + _quante_dopo(righe, i, len(colpite), massimo))))}), [], 0
        for n, j in enumerate(tenute):
            if n and j != tenute[n - 1] + 1:
                pezzi.append("…")
            pezzi.append(righe[j])
            lungo += len(righe[j]) + 1
            if lungo > massimo:
                pezzi.append("… (ce n'è ancora: cerca parole più precise)")
                break
        return f"{testa}, dove si parla di «{cerca}» ({volte}):\n" + "\n".join(pezzi)
    try:
        parte = max(1, int(parte or 1))
    except (TypeError, ValueError):
        parte = 1
    parti = max(1, -(-len(testo) // massimo))
    questa = testo[(parte - 1) * massimo:parte * massimo]
    if not questa and parte > 1:
        return f"{testa}\nLa pagina ha {'una parte sola' if parti == 1 else f'{parti} parti'}: la {parte} non c'è."
    nota = f"\n… (parte {parte} di {parti}: il seguito con «parte» {parte + 1}, oppure «cerca» una parola)" if parte < parti else ""
    return f"{testa}\n{questa or '(non c’è testo da leggere: prova pc_browser_guarda)'}{nota}"


ESTRATTO = 700            # caratteri: quanto si dice di una pagina appena aperta
_RIPETUTE = 5             # quante righe gia' dette si tengono sotto a una nuova: prezzo, disponibile, spedizione…


def estratto(testo: str, elementi: list[dict], parole=(), massimo: int = ESTRATTO) -> str:
    """Che cosa c'e' scritto nella pagina, oltre ai pulsanti dell'elenco: prezzi, orari, la risposta a quello che l'utente vuole sapere (24/12/2026: con un'AI vera
    Jack girava fra i pulsanti di un negozio senza sapere quanto costavano le scarpe). Prima le righe che parlano di «parole» (con le vicine), poi l'inizio.
    Una riga per riga, col puntino davanti: « | » separa le colonne, come nelle tabelle dei programmi. Prima separava le righe, e «Sabaudia in prestito | Latina disponibile» e'
    diventato «disponibile a Sabaudia»."""
    nomi = {piano(e.get(k)) for e in elementi for k in ("n", "v") if e.get(k)}
    costi = {piano(c) for e in elementi for c in re.split(r", prima |^prima | / ", e.get("e") or "") if c}
    lunghi = [*sorted((n for n in nomi if len(n) > 2), key=len, reverse=True)[:80], *sorted(costi, key=len, reverse=True)[:80]]
    righe, viste = [], set()

    def gia_detta(p: str) -> bool:
        """Una riga fatta solo di nomi di pulsanti e campi («Nome Cognome Avanti»): sono gia' nell'elenco."""
        if len(p) > 200 or p in nomi:
            return p in nomi
        for n in lunghi:
            p = p.replace(n, " ")
        return not re.search(r"\w\w", p)

    di_fila = _RIPETUTE   # le righe gia' viste da quando ce n'e' stata una nuova
    for r in (" ".join(r.split()) for r in str(testo or "")[:60_000].split("\n")):
        p = piano(r)
        if len(p) < 2 or gia_detta(p):
            continue
        di_fila = di_fila + 1 if p in viste else 0
        # «Fico Dottato · 18,50 € · Autofertile · Disponibile subito»: anche se «Autofertile» c'era gia' sotto a un altro albero, qui parla di questo. Prima si diceva solo la prima volta, e il fico sembrava non
        # esserlo (31/12/2026: due alberi giusti rimasti fuori). Il menu ripetuto in fondo alla pagina, invece, resta fuori.
        if di_fila <= _RIPETUTE and (not di_fila or p != piano(righe[-1])):
            viste.add(p)
            righe.append(r)
    if not righe:
        return ""
    radici = [re.compile(re.escape(p) if not p[0].isalnum() else rf"\b{re.escape(p)}\b" if p[0].isdigit() else rf"\b{re.escape(p[:max(4, len(p) - 2)])}")
              for p in map(piano, parole) if p]
    colpite = [i for i, r in enumerate(righe) if any(w.search(piano(r)) for w in radici)][:14]
    tenute, lungo, prime = [], 0, _intestazioni(righe)
    for i in dict.fromkeys([*(j for i in colpite for j in (prime[i], i, i + 1, i - 1)), *range(len(righe))]):
        if 0 <= i < len(righe) and lungo < massimo:
            tenute.append(i)
            lungo += min(len(righe[i]), 220) + 3
    tenute.sort()
    pezzi = [("… " if n and i != tenute[n - 1] + 1 else "") + righe[i][:220] for n, i in enumerate(tenute)]
    return "\n".join(f"· {p}" for p in pezzi) + (" …" if len(tenute) < len(righe) else "")


_CODA = re.compile(r"(?:[\s.…:*›»>▾▼]|\s(?:(?:ctrl|alt|maiusc|shift|cmd|win)\s?+[+-]\s?+|[⌘⌥⇧⌃]\s?+\+?+\s?+)++\S{1,8}+|\sf\d{1,2}|\((?:obbligatorio|required)\))+$")


def corto(nome) -> str:
    """Il nome senza quello che spesso c'e' in fondo e nessuno dice: «Salva con nome…   Ctrl+Maiusc+S» → «salva con nome»."""
    intero = piano(nome)
    return _CODA.sub("", intero) or intero


# «Elimina» non e' «Elimina tutto», «Salva» non e' «Non salvare», «Stampa» non e' «Anteprima di stampa»: un nome piu' lungo, su un pulsante, puo' essere un'altra azione (25/12/2026).
_SI_PREME = {"button", "splitbutton", "menuitem", "pulsante", "voce di menu", "voce", "link", "hyperlink"}
_DISTRUGGE = re.compile(r"\b(?:elimin|cancell|rimuov|svuot|azzer|disdi|disiscriv|resett?|formatt|disinstall|delet|remov|clear|empty|eras|wip|discard|unsubscrib|uninstall|losch|entfern|leeren|zurucksetz|verwerf|supprim|effac|vider|"
                        r"borr|vaci|desinstal|exclu|apag|limp|descart|esvazi)\w*")
_ALTRO = re.compile(r"\b(?:tutt[oaie]|ogni|chiunque|all|every\w*|alles?|allen|jeden|tous|toutes?|tout|todos?|todas?|tudo|non|senza|not|don.?t|dont|without|never|nicht|ohne|kein\w*|pas|sans|sin|sem|nao|anteprima|preview|vorschau|apercu|vista previa|"
                    r"annull\w*|disattiv\w*|sospend\w*|cancel\w*|undo|abort|disable|stop|abbrech\w*|ruckgangig|desactiv\w*|desativ\w*|anula\w*)\b")
_SALVA = re.compile(r"(?:salva|save|speichern|enregistrer|guardar|salvar)")
_CON_NOME = re.compile(r"\b(?:nome|copia|modello|as|copy|template|unter|kopie|sous|copie|como)\b")


def distrugge(nome) -> bool:
    """«Elimina», «Svuota il cestino», «Disdici»: un pulsante cosi' lo preme l'utente."""
    return bool(_DISTRUGGE.search(corto(nome)))


def comincia_col_togliere(nome) -> bool:
    """«Elimina metodo di pagamento», «Annulla ordine»: la prima parola dice che toglie, qualunque cosa venga dopo."""
    return bool(re.match(r"(?:annull|chiud|disattiv|revoc|cancel|close|kundig|stornier|annuler|anular)\w*\b", n := corto(nome)) or _DISTRUGGE.match(n))


def un_altra_azione(nome, voluto, tipo="") -> bool:
    """Il pulsante «nome» fa un'altra cosa (o molto di piu') di quello che si chiama «voluto». Si sceglie solo col suo nome intero."""
    n, v, t = corto(nome), corto(voluto), str(tipo or "").lower()
    if t not in _SI_PREME or n == v or not v:
        return False
    resto = " ".join(p for p in re.findall(r"[^\W_]+(?:['’][^\W_]+)?", n) if p not in set(re.findall(r"[^\W_]+(?:['’][^\W_]+)?", v)))
    if t in ("link", "hyperlink") and not _DISTRUGGE.search(n):   # un link di solito porta a una pagina
        return False
    return bool(resto) and bool(_ALTRO.search(resto) or n.startswith("no ") and not v.startswith("no ") or _DISTRUGGE.search(n) or _SALVA.fullmatch(v) and _CON_NOME.search(resto))


def con_nome(elementi: list[dict], voluto: str, anche_dentro: bool = True) -> list[dict]:
    """Quelli che si chiamano cosi': prima il nome uguale, poi uguale a meno di puntini, due punti e asterischi («Salva con nome…»,
    «Email *»), poi quelli che cominciano cosi', e solo alla fine quelli che lo contengono («anche_dentro»), se non sono un'altra azione."""
    voluto, breve, nomi = piano(voluto), corto(voluto), [(piano(e.get("n")), e) for e in elementi]
    prove = [lambda n: n == voluto, lambda n: corto(n) == breve]
    if len(breve) >= 3:
        prove += [lambda n: n.startswith(breve), lambda n: breve in n][:2 if anche_dentro else 0]
    for i, prova in enumerate(prove if voluto else ()):
        trovati = [e for n, e in nomi if prova(n) and (i < 2 or not un_altra_azione(e.get("n"), voluto, e.get("t")))]
        if trovati:
            return trovati
    return []


def _un_orario(t: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"(?:(?:alle|ore|h|at|um|a las|as|a) )?(\d{1,2})(?:[:.h](\d{2}))?(?: ?(?:h|uhr))?", str(t or "").strip())
    return (int(m[1]), int(m[2] or 0)) if m and int(m[1]) < 24 and int(m[2] or 0) < 60 else None


def voce_detta(voci: list[str], detto, campo="") -> str:
    """«6», «interno 6» o «Testa» nel menu «Interno» e' «6 - Testa Bruno»: una sola voce comincia cosi', o ha dentro proprio quelle parole. "" = non si sa, o c'e' gia' scritta uguale (25/12/2026:
    «nel menu non c'e' «6»», e la lettura non e' mai stata registrata)."""
    voluto, tutte = piano(detto), {v: piano(v) for v in voci if v}
    if not voluto or len(voluto) > 120 or voluto in tutte.values():
        return ""
    if (ora := _un_orario(voluto)) and len(ore := {v: o for v, p in tutte.items() if (o := _un_orario(p))}) >= 2 and len(ore) >= len(tutte) - 1:   # un menu di orari: «9:00», «9» e «alle 9» sono 09:00 (26/12/2026)
        giuste = [v for v, o in ore.items() if o == ora]
        return giuste[0] if len(giuste) == 1 else ""
    nome = piano(campo).split()
    senza = " ".join(p for i, p in enumerate(voluto.split()) if i >= len(nome) or p != nome[i]) if nome else voluto
    for quale in dict.fromkeys((voluto, senza)):
        parole = re.findall(r"\w+", quale)
        if not parole:
            continue
        for prova in (lambda v: v == quale, lambda v: re.match(rf"{re.escape(quale)}(?![\w.,:/]*\w)", v), lambda v: set(parole) <= set(re.findall(r"\w+", v))):
            if len(giuste := [v for v, p in tutte.items() if prova(p)]) == 1:
                return giuste[0]
            if giuste:
                break
    return ""


def somiglianti(elementi: list[dict], voluto: str, quanti: int = 5) -> str:
    """« Forse e' uno di questi: …»: i nomi piu' vicini a quello che Jack cercava e non c'e'."""
    nomi = {piano(e.get("n"))[:60]: str(e.get("n"))[:60] for e in elementi if e.get("n")}
    vicini = difflib.get_close_matches(piano(voluto)[:60], list(nomi), quanti, 0.5)
    return " Forse e' uno di questi: " + ", ".join(f"«{nomi[v]}»" for v in vicini) + "." if vicini else ""


def si_trova(atteso: str, dati: dict, testo: str) -> bool:
    cercato = _di_fila(atteso)
    return any(cercato in _di_fila(x) for x in (dati.get("titolo"), dati.get("url"), testo, dati.get("davanti"),
                                             *(f"{e.get('n')} {e.get('v')}" for e in dati.get("elementi") or [])))


# ------------------------------------------------------------------ date, orari, cursori: come li scrive una persona

def per_il_campo(tipo: str, testo: str, dal: str = "", al: str = "") -> tuple[str | None, str]:
    """(il valore nell'unico modo in cui il browser lo prende, una nota da dire): «9 gennaio» in un campo data diventa 2027-01-09. (None, il perche') = no."""
    if tipo in ("date", "datetime-local", "time", "month"):
        return date_campo.nel_campo(tipo, testo, dal, al)
    valore = _un_valore(tipo, piano(testo))
    return valore, "" if valore else f"In questo campo va un valore del suo tipo: «{testo[:40]}» non si capisce."


def _un_valore(tipo: str, t: str) -> str | None:
    if tipo == "range":
        return m[0].replace(",", ".") if (m := re.search(r"-?\d+(?:[.,]\d+)?", t)) else None
    if tipo == "color":
        return m[0] if (m := re.search(r"#[0-9a-f]{6}\b", t)) else None
    if tipo == "week":
        return m[0].upper() if (m := re.search(r"\b\d{4}-w\d{2}\b", t)) else None
    return None


# ------------------------------------------------------------------ i tasti

_TASTI = {"invio": ("Enter", 13, "\r"), "enter": ("Enter", 13, "\r"), "return": ("Enter", 13, "\r"), "esc": ("Escape", 27, ""),
          "escape": ("Escape", 27, ""), "tab": ("Tab", 9, ""), "giu": ("ArrowDown", 40, ""), "su": ("ArrowUp", 38, ""),
          "sinistra": ("ArrowLeft", 37, ""), "destra": ("ArrowRight", 39, ""), "backspace": ("Backspace", 8, ""),
          "spazio": (" ", 32, " "), "pagina giu": ("PageDown", 34, ""), "pagina su": ("PageUp", 33, ""), "canc": ("Delete", 46, ""),
          "delete": ("Delete", 46, ""), "home": ("Home", 36, ""), "inizio": ("Home", 36, ""), "fine": ("End", 35, ""), "end": ("End", 35, ""),
          "freccia giu": ("ArrowDown", 40, ""), "freccia su": ("ArrowUp", 38, ""), "freccia sinistra": ("ArrowLeft", 37, ""),
          "freccia destra": ("ArrowRight", 39, ""), "down": ("ArrowDown", 40, ""), "up": ("ArrowUp", 38, ""), "left": ("ArrowLeft", 37, ""),
          "right": ("ArrowRight", 39, ""), "space": (" ", 32, " "), "pagedown": ("PageDown", 34, ""), "pageup": ("PageUp", 33, ""),
          **{f"f{i}": (f"F{i}", 111 + i, "") for i in range(1, 13)}}
_MODIFICATORI = {"alt": 1, "option": 1, "ctrl": 2, "control": 2, "cmd": 4, "command": 4, "win": 4, "shift": 8, "maiusc": 8}
# Copia, incolla e simili: il browser li fa solo se glieli si dice anche per nome (sul Mac non bastano i tasti).
_COMANDI = {"a": "selectAll", "c": "copy", "v": "paste", "x": "cut", "z": "undo", "y": "redo"}
VAI = {"indietro": -1, "avanti": 1, "torna indietro": -1, "pagina precedente": -1, "alt+sinistra": -1, "alt+destra": 1, "ricarica": 0,
       "aggiorna": 0, "f5": 0, "ctrl+r": 0, "cmd+r": 0}


def tasto(nome: str, sul_mac: bool = False) -> dict | None:
    """Un tasto o una combinazione come la vuole il browser: {"key", "code", "vk", "text", "modifiers", "commands"}. None = non c'e'."""
    chiave = piano(str(nome or "").replace("↓", "giu").replace("↑", "su").replace("←", "sinistra").replace("→", "destra"))
    chiave = re.sub(r"\s*\+\s*", "+", chiave)
    *mod, ultimo = chiave.split("+") if chiave != "+" else ["+"]
    if any(m not in _MODIFICATORI for m in mod):
        return None
    bandiere = 0
    for m in mod:
        bandiere |= _MODIFICATORI[m]
    if sul_mac and bandiere & 2:  # ctrl+c scritto da chi pensa a Windows
        bandiere = bandiere & ~2 | 4
    if ultimo in _TASTI:
        key, vk, testo = _TASTI[ultimo]
        codice = "Space" if key == " " else key
    elif len(ultimo) == 1 and ultimo.isprintable():
        key = ultimo.upper() if bandiere & 8 else ultimo
        vk, testo = ord(ultimo.upper()) if ultimo.isalnum() else 0, "" if bandiere & 7 else key
        codice = f"Key{ultimo.upper()}" if ultimo.isalpha() else f"Digit{ultimo}" if ultimo.isdigit() else ""
    else:
        return None
    fuori = {"key": key, "code": codice, "vk": vk, "text": "" if bandiere & 7 else testo, "modifiers": bandiere, "commands": []}
    if bandiere & 6 and not bandiere & 9 and ultimo in _COMANDI:
        fuori["commands"] = [_COMANDI[ultimo]]
    return fuori
