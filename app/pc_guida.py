"""La guida: Jack fa vedere DOVE cliccare, dentro la pagina vera (26/12/2026).

Lorenzo: «se chiedeva una guida su quello che devo fare te lo mostrava, ma deve essere veramente fatto bene». Un riquadro attorno alla cosa
giusta, una nuvoletta con che cosa fare e la freccia di Jack che ci vola sopra. L'utente fa il gesto, e la guida se ne accorge e va avanti.

Qui c'e' quello che succede sul PC: si fa vedere un passo, si aspetta che l'utente lo faccia, si dice com'e' andata e com'e' la pagina adesso.
Che cosa mostrare lo decide il server (guida.py), un passo alla volta.
- Il disegno sta in cima a tutto (popover: anche sopra le finestrelle del sito) e in un pezzo chiuso (closed shadow root), nel mondo a parte
  di Jack: il sito non lo vede, non lo cambia e non puo' premerne i pulsanti.
- Il riquadro e' attaccato all'elemento vero, non a un punto dello schermo: se la pagina scorre, si allarga o si ridisegna lo segue.
- Quello che l'utente scrive non esce dalla pagina: a Jack si dice solo «riempito», «premuto», «ha cliccato altrove».
- Valgono solo i gesti veri (isTrusted): un sito non puo' far finta che l'utente abbia cliccato, ne' premere «Fallo tu».
Solo libreria standard: finisce dentro Jack.exe.
"""
from __future__ import annotations

import contextvars
import json
import platform
import re
import sys
import threading
import time
import unicodedata
import zlib
from pathlib import Path
from urllib.parse import urlsplit

from . import avvisi, cornice, pc_pagina, rischi

VIVA = 15          # secondi: se nessuno chiede piu' niente la guida si toglie da sola (Jack chiuso, rete caduta). Mai un riquadro dimenticato in una pagina
GIRO = 1.5         # secondi: ogni quanto si torna dalla pagina senza novita'
PASSO = 45         # secondi per una richiesta: poi il server richiede lo stesso passo («ancora»)
MASSIMO_VOCI = 80  # quante cose della pagina si dicono a chi sceglie il passo
_LONTANE = ("link", "pulsante", "scheda", "voce di menu", "voce di elenco", "voce")
LONTANE = 240      # e quante di quelle molto piu' in giu' (o piu' in su): le cerca per nome il codice, all'AI non si dicono
TESTO = 1500       # e quanto del suo testo
A_VUOTO = 2.5      # secondi dal clic: solo dopo si dice che non e' cambiato niente
ANCORA_IN_VOLO, CHIESTA_E_BASTA = 15.0, 5.0  # secondi dal clic: finche' il sito non ha risposto a quello che gli ha mandato lui si aspetta; meno, se la pagina ha solo chiesto qualcosa
SE_NE_VA = 2.5     # secondi: quanto si aspetta che se ne vada da solo quello che copre, se non ha niente da premere
PARTE_ENTRO = 6.0  # secondi: quanto si aspetta un file che la pagina dice di mandare da sola

_GUIDA_JS = r"""((J) => {
  const VIVA = @VIVA@ * 1000, MARGINE = 7, LONTANO = 15, FRECCIA = 54, BORDO = 12;
  const STILE = `
    * { box-sizing: border-box; margin: 0; padding: 0; }
    .g { position: absolute; left: 0; top: 0; text-align: start; color: #fff; -webkit-font-smoothing: antialiased; cursor: default; user-select: none; -webkit-user-select: none;
         font: 400 14px/1.42 system-ui, -apple-system, "Segoe UI Variable Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
    .velo, .segno, .dardo, .nuvola { position: absolute; left: 0; top: 0; }
    /* quello che non si vede aspetta nell'angolo in alto: rimasto dov'era allargherebbe la pagina, o la terrebbe lunga (la barra di scorrimento compare, sul telefono si rimpicciolisce tutto) */
    .velo:not(.su), .segno:not(.su), .dardo:not(.su), .nuvola:not(.su, .libera) { translate: 12px 12px !important; }
    .velo:not(.su), .segno:not(.su) { width: 0 !important; height: 0 !important; }
    .vuoto :is(.velo, .segno, .dardo, .nuvola) { display: none; }
    .velo { opacity: 0; box-shadow: 0 0 0 150vmax #070b16; transition: opacity .9s ease, translate 0s .9s, width 0s .9s, height 0s .9s; }
    .velo.su { opacity: .2; transition: opacity .5s ease .35s; }
    .chiara .velo.su { opacity: .4; }
    .segno { opacity: 0; transition: opacity .18s ease, translate 0s .18s, width 0s .18s, height 0s .18s; }
    .segno.su { opacity: 1; transition: opacity .18s ease; }
    .anello { position: absolute; inset: 0; border: 3px solid var(--jack-r); border-radius: inherit;
              box-shadow: 0 0 0 1.5px #ffffffeb, 0 0 0 2.5px #0b10203d, 0 0 0 7px color-mix(in srgb, var(--jack-r) 24%, transparent), 0 10px 30px color-mix(in srgb, var(--jack-r) 30%, transparent); }
    .onda { position: absolute; inset: -3px; border: 2.5px solid var(--jack-r); border-radius: inherit; opacity: 0; }
    .bollo { position: absolute; right: -11px; top: -11px; width: 24px; height: 24px; border-radius: 50%; background: var(--jack-a); transform: scale(0);
             display: grid; place-items: center; box-shadow: 0 0 0 2px #fff, 0 3px 10px #0004; transition: transform .28s cubic-bezier(.3, 1.6, .5, 1); }
    .segno.fatto .bollo { transform: none; }
    .dardo { width: 1px; height: 1px; overflow: visible; opacity: 0; transition: opacity .15s ease, translate 0s .15s; }
    .dardo.su { opacity: 1; transition: opacity .15s ease; }
    .dardo path { fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .dardo .sotto { stroke: #fff; stroke-width: 8; }
    .dardo .sopra { stroke: var(--jack-d); stroke-width: 3.5; }
    .nuvola, .pillola { --jack-b: #151926; --jack-t: #fff; --jack-t2: #c5ccdc; --jack-t3: #9aa4ba; --jack-c: #ffffff1c; --jack-c2: #ffffff30; --jack-o: #ffffff24; color: var(--jack-t); background: var(--jack-b); }
    .chiara .nuvola, .chiara .pillola { --jack-b: #fff; --jack-t: #12151d; --jack-t2: #4a5164; --jack-t3: #667085; --jack-c: #0b10200f; --jack-c2: #0b10201f; --jack-o: #0b102024; }
    .nuvola { width: max-content; max-width: min(330px, calc(100vw - 24px)); padding: 13px 15px; border-radius: 16px; opacity: 0; visibility: hidden;
              box-shadow: 0 0 0 1px var(--jack-o), 0 12px 38px #0007; pointer-events: none; transition: opacity .14s ease, visibility 0s .14s, translate 0s .14s; }
    .nuvola.su { opacity: 1; visibility: visible; pointer-events: auto; transition: opacity .2s ease; }
    .nuvola.libera { position: fixed; left: 50%; top: auto; bottom: 24px; translate: -50% 0; }
    .becco { position: absolute; width: 13px; height: 13px; background: var(--jack-b); transform: rotate(45deg); }
    .capo { display: flex; align-items: flex-start; gap: 10px; }
    .testo { flex: 1; min-width: 0; font-size: 17px; line-height: 1.35; font-weight: 600; overflow-wrap: anywhere; }
    /* il numero del passo e' un pianeta con la sua orbita, come nelle risposte di Jack; «Copia» e «Incolla qui» si leggono da lontano */
    .capo.conta { gap: 15px; padding: 3px 0 2px 5px; }
    .pianeta { position: relative; flex: none; width: 25px; height: 25px; margin-top: -1px; border-radius: 50%; display: grid; place-items: center; font-size: 14px; line-height: 1; font-weight: 700; color: var(--jack-s);
               background: radial-gradient(circle at 34% 28%, color-mix(in srgb, var(--jack-a) 78%, #fff), var(--jack-a) 62%); }
    .pianeta::before { content: ""; position: absolute; inset: -5px; border: 1.5px solid color-mix(in srgb, var(--jack-t) 26%, transparent); border-radius: 50%; }
    .pianeta::after { content: ""; position: absolute; left: calc(50% + 9px); top: calc(50% - 16px); width: 5px; height: 5px; border-radius: 50%; background: var(--jack-t); }
    .grande { max-width: min(400px, calc(100vw - 24px)); padding: 16px 18px; }
    .grande .testo { font-size: 25px; line-height: 1.18; font-weight: 700; letter-spacing: -.012em; }
    .grande .capo.conta { gap: 18px; }
    .grande .pianeta { width: 33px; height: 33px; margin-top: -2px; font-size: 18px; }
    .grande .pianeta::before { inset: -6px; }
    .grande .pianeta::after { left: calc(50% + 12px); top: calc(50% - 20px); width: 6px; height: 6px; }
    .grande .conta ~ .perche { margin-inline-start: 56px; }
    .conta ~ .perche { margin-inline-start: 45px; }
    .perche { margin-top: 4px; font-size: 14.5px; line-height: 1.42; color: var(--jack-t2); overflow-wrap: anywhere; }
    .valore { display: flex; align-items: center; gap: 8px; margin-top: 9px; padding: 6px 6px 6px 10px; border-radius: 9px; background: var(--jack-c); font-size: 14.5px; font-weight: 500; }
    .valore span { flex: 1; min-width: 0; max-height: 84px; overflow: auto; overflow-wrap: anywhere; user-select: all; -webkit-user-select: all; cursor: text; }
    .giu { display: flex; align-items: center; gap: 7px; margin-top: 11px; }
    .perche.storta { color: var(--jack-t); font-weight: 600; }
    .conto { flex: 1; margin-inline-end: 14px; font-size: 13.5px; color: var(--jack-t3); white-space: nowrap; }
    button { all: unset; box-sizing: border-box; cursor: pointer; border-radius: 9px; padding: 0 14px; height: 34px; font: inherit; font-size: 14px; font-weight: 600;
             line-height: 34px; white-space: nowrap; color: var(--jack-t); background: var(--jack-c); transition: background .15s ease; }
    button:hover { background: var(--jack-c2); }
    button:focus-visible { outline: 2px solid var(--jack-t); outline-offset: 1px; }
    button.pieno { background: var(--jack-a); color: var(--jack-s); }
    button.pieno:hover { background: color-mix(in srgb, var(--jack-a) 86%, #fff); }
    button.x { flex: none; width: 30px; height: 30px; margin: -4px -7px 0 0; padding: 0; display: grid; place-items: center; background: none; color: var(--jack-t3); }
    button.x:hover { background: var(--jack-c); color: var(--jack-t); }
    .pillola { position: fixed; left: 50%; bottom: 22px; display: flex; align-items: center; gap: 10px; max-width: calc(100vw - 24px); height: 40px; padding: 0 16px 0 12px; border-radius: 20px;
               font-size: 14px; font-weight: 500; white-space: nowrap; box-shadow: 0 0 0 1px var(--jack-o), 0 10px 34px #0006; opacity: 0; visibility: hidden; transform: translate(-50%, 10px);
               transition: opacity .2s ease, transform .3s cubic-bezier(.2, .9, .3, 1), visibility 0s .2s; }
    .pillola.alta { bottom: auto; top: 22px; }
    .pillola.su { opacity: 1; visibility: visible; transform: translate(-50%, 0); transition: opacity .2s ease, transform .3s cubic-bezier(.2, .9, .3, 1); }
    .pillola.preme { pointer-events: auto; cursor: pointer; }
    .pillola.preme:hover { background: color-mix(in srgb, var(--jack-b) 88%, var(--jack-t)); }
    .pillola > span { overflow: hidden; text-overflow: ellipsis; }
    .pillola.guai { height: auto; min-height: 40px; width: max-content; padding: 9px 18px 9px 12px; white-space: normal; box-shadow: 0 0 0 1.5px var(--jack-a), 0 10px 34px #0006; }
    .orbita { position: relative; width: 18px; height: 18px; flex: none; border: 1.5px solid color-mix(in srgb, var(--jack-t) 28%, transparent); border-radius: 50%; animation: gira 1.3s linear infinite; }
    .orbita::after { content: ""; position: absolute; left: 50%; top: -3.5px; width: 6px; height: 6px; margin-left: -3px; border-radius: 50%; background: var(--jack-a); box-shadow: 0 0 0 1px #fff8; }
    .ok { width: 20px; height: 20px; flex: none; border-radius: 50%; background: var(--jack-a); display: grid; place-items: center; }
    @keyframes gira { to { transform: rotate(360deg); } }
    .g.scorre .segno, .g.scorre .dardo, .g.scorre .nuvola, .g.scorre .velo { opacity: 0; transition: opacity .1s ease; }
    .calmo .orbita { animation: none; } .calmo :is(.velo, .segno, .dardo, .nuvola, .pillola, .bollo) { transition: none !important; }
    @media (forced-colors: active) { .anello { border-color: Highlight; outline: 2px solid CanvasText; } .nuvola, .pillola { border: 1px solid CanvasText; } }
    @media print { .g { display: none; } }`;
  const SVG = "http://www.w3.org/2000/svg", SPUNTA = "M2.6 6.4L5 8.8L9.6 3.6", ATTENTO = "M6 2.6V6.9M6 9.3V9.4", ICS = "M2.5 2.5L9.5 9.5M9.5 2.5L2.5 9.5";
  const VERSO = { su: "M6 10V2M2.5 5.5L6 2L9.5 5.5", giu: "M6 2V10M2.5 6.5L6 10L9.5 6.5", destra: "M2 6H10M6.5 2.5L10 6L6.5 9.5", sinistra: "M10 6H2M5.5 2.5L2 6L5.5 9.5" };
  const PREME = "a[href],button,input,select,textarea,summary,[role=button],[role=link],[role=menuitem],[role=option],[role=tab]";
  const calmo = !!J.calmo || matchMedia("(prefers-reduced-motion: reduce)").matches;   // J.calmo: «Animazioni» spente nelle impostazioni di Jack (static/guida.js)
  let ospite = null, p = null;                          // il pezzo chiuso nella pagina, e le sue parti
  let g = null, giro = 0, pausa = 0, svelto = 0, sente = false;   // il passo che si vede adesso; il disegno: a ogni fotogramma finche' qualcosa si muove, poi piano
  let coda = [], dette = 0, sveglia = null, viva = 0;   // quello che e' successo, per chi lo aspetta: ogni notizia ha il suo numero
  let controllata = 0, davanti = 0, mossa = 0;          // l'ultimo controllo; quante cose del sito stanno sopra a tutto; l'ultimo scorrimento
  let non_sente = false, zoom = 1;
  let sepolta = null;                                   // quello che un'altra cosa ha coperto: dice se adesso ci si arriva di nuovo

  // Niente innerHTML e niente <style>: certi siti li vietano (Content-Security-Policy, Trusted Types).
  const su_di = (e) => e.assignedSlot || e.parentElement || (e.getRootNode && e.getRootNode().host) || null;
  const h = (tag, classe, ...figli) => { const e = document.createElement(tag); if (classe) e.className = classe; e.append(...figli.filter((x) => x != null)); return e; };
  const tratto = (lato, riquadro, d, altro) => {
    const s = document.createElementNS(SVG, "svg"), t = document.createElementNS(SVG, "path");
    for (const [k, v] of [["width", lato[0]], ["height", lato[1]], ["viewBox", riquadro], ["aria-hidden", "true"]]) s.setAttribute(k, v);
    for (const [k, v] of Object.entries({ d, "stroke-linejoin": "round", ...altro })) t.setAttribute(k, v);
    s.append(t); return s;
  };
  const segno = (d, lato, largo, colore) => tratto([lato, lato], "0 0 12 12", d, { fill: "none", stroke: colore || "currentColor", "stroke-width": largo, "stroke-linecap": "round" });
  const frecciona = () => {   // un tratto solo, come fatto a mano, con un filo bianco attorno: si vede su qualunque sfondo
    const s = document.createElementNS(SVG, "svg"); s.setAttribute("class", "dardo"); s.setAttribute("aria-hidden", "true");
    for (const c of ["sotto", "sopra"]) for (const q of ["asta", "cima"]) { const t = document.createElementNS(SVG, "path"); t.setAttribute("class", c + " " + q); s.append(t); }
    return s;
  };
  const SENTE = ["pointerdown", "click", "dblclick", "contextmenu", "input", "copy", "change", "keydown", "focusout", "pointerover", "scroll", "toggle", "fullscreenchange", "resize", "cancel", "focus", "auxclick", "beforeprint"];
  const ascolti = (si) => {
    if (si === sente) return;
    sente = si;
    for (const t of SENTE) (si ? addEventListener : removeEventListener)(t, ascolta, t === "scroll" ? { capture: true, passive: true } : true);
  };
  const crea = () => {
    if (ospite) return;
    zoom = 1;
    ospite = globalThis.__jackOspite = document.createElement("div");
    for (const [k, v] of Object.entries({ all: "initial", display: "block", position: "absolute", inset: "0 auto auto 0", width: "0", height: "0", "max-width": "none", "max-height": "none", margin: "0", padding: "0",
      border: "0", background: "none", overflow: "visible", "pointer-events": "none", "z-index": "2147483647", "color-scheme": "normal" })) ospite.style.setProperty(k, v, "important");
    ospite.setAttribute("popover", "manual");
    const radice = ospite.attachShadow({ mode: "closed" }), foglio = new CSSStyleSheet();
    foglio.replaceSync(STILE);
    radice.adoptedStyleSheets = [foglio];
    p = { velo: h("div", "velo"), onda: h("div", "onda"), dardo: frecciona(), nuvola: h("div", "nuvola"), pillola: h("div", "pillola") };
    p.segno = h("div", "segno", h("div", "anello"), p.onda, h("div", "bollo", segno(SPUNTA, 13, 2, "var(--jack-s)")));
    p.pillola.setAttribute("role", "status");
    for (const x of [p.nuvola, p.pillola]) x.dir = "auto";
    p.tutto = h("div", calmo ? "g calmo" : "g", p.velo, p.segno, p.dardo, p.nuvola, p.pillola);
    // Un clic sui nostri pulsanti non toglie il cursore dal campo dove sta scrivendo, e il sito non lo sente («clic fuori»: chiudeva il menu aperto).
    for (const t of ["pointerdown", "mousedown", "pointerup", "mouseup", "click", "dblclick", "touchstart", "touchend", "keydown", "keyup", "focusin", "wheel"])
      p.tutto.addEventListener(t, (e) => { if (t === "mousedown" && !e.target.closest(".valore span")) e.preventDefault(); e.stopPropagation(); }, t === "wheel" || t.startsWith("touch") ? { passive: true } : false);
    radice.append(p.tutto);
    ascolti(true);
    addEventListener("pagehide", andata);
  };

  // ---- sopra a tutto: anche ai menu e alle finestrelle che il sito apre dopo
  const e_aperto = (e) => { try { return e.matches(":popover-open") || e.tagName === "DIALOG" && e.matches(":modal"); } catch { return false; } };
  const sopra_a_tutto = () => { try { return document.querySelectorAll(":popover-open, dialog:modal").length; } catch { return 0; } };
  const casa = () => {   // con una finestrella aperta (dialog) il resto della pagina non si puo' premere; un clic fuori da un menu a comparsa lo chiude: ci si sta dentro anche noi
    for (let e = g && (g.fisso ? g.quadro : g.els[0]); e; e = su_di(e)) if (e !== ospite && e_aperto(e)) return e;
    const finestrella = [...document.querySelectorAll("dialog[open]")].filter(e_aperto).pop(), pieno = document.fullscreenElement;
    return finestrella || (pieno && !["VIDEO", "IFRAME", "OBJECT", "EMBED"].includes(pieno.tagName) ? pieno : document.documentElement);
  };
  const inCima = (per_forza) => {
    const dove = casa();
    if (ospite.parentNode !== dove) dove.append(ospite);
    const z = dove.currentCSSZoom || 1; if (z !== zoom) { zoom = z; ospite.style.setProperty("zoom", String(1 / z), "important"); }   // un sito ingrandito con «zoom»: il disegno resta a misura dello schermo
    try {
      const su = ospite.matches(":popover-open");
      if (su && (per_forza || sopra_a_tutto() > davanti)) ospite.hidePopover();
      if (!ospite.matches(":popover-open")) ospite.showPopover();
      davanti = sopra_a_tutto();
    } catch { }
  };
  const togli = () => {
    cancelAnimationFrame(giro); clearTimeout(pausa); giro = pausa = 0;
    ascolti(false);
    if (ospite) ospite.remove();
    ospite = p = g = globalThis.__jackOspite = null;
    dice({ che: "tolta" });
    return true;
  };
  const andata = (e) => { if (e.isTrusted) togli(); };   // la pagina se ne va davvero: un sito che lo grida da solo, di continuo, non la fa sparire

  // ---- dove sta la cosa da indicare
  // Un link con dentro solo un'immagine e' alto come una riga di testo: il disegno finiva su una striscia vuota in mezzo alla figura (passaportonline.poliziadistato.it, 27/12/2026).
  const figura = (b, r) => {
    if (getComputedStyle(b).display !== "inline") return null;
    const q = [...b.querySelectorAll("img,svg,picture,video,canvas,div,p,h1,h2,h3,h4,section,article,figure")].slice(0, 12).filter((x) => J.bersaglio(x) && !/absolute|fixed/.test(getComputedStyle(x).position)).map((x) => x.getBoundingClientRect())
      .filter((x) => x.width > 20 && x.height > 20).sort((a, c) => c.width * c.height - a.width * a.height)[0];
    return q && q.width * q.height > 1.6 * r.width * r.height ? q : null;
  };
  const unRettangolo = (b) => {
    let r = b.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) { const f = [...b.querySelectorAll("*")].slice(0, 40).map((x) => x.getBoundingClientRect()).find((x) => x.width > 3 && x.height > 3); if (!f) return null; r = f; }
    // Un link che va a capo: il suo rettangolo prenderebbe anche mezza frase d'altri.
    const pezzi = b.getClientRects();
    if (pezzi.length > 1 && r.width * r.height > 1.9 * [...pezzi].reduce((s, x) => s + x.width * x.height, 0)) r = [...pezzi].sort((a, c) => c.width - a.width)[0];
    const q = figura(b, r); if (q) r = q;
    return { x: r.left, y: r.top, w: r.width, h: r.height };
  };
  const visto = (el) => (el && el.isConnected && J.bersaglio(el)) || null;   // per una casella disegnata a mano e' la sua etichetta
  const dove = () => {   // nello schermo, adesso
    if (g.fisso) {   // sta in un riquadro della pagina (un altro sito): si segue il riquadro, il resto lo dice chi ci guarda dentro
      if (!g.quadro || !g.quadro.isConnected) return null;
      const q = g.quadro.getBoundingClientRect();
      return { x: q.left + g.quadro.clientLeft + g.fisso.x, y: q.top + g.quadro.clientTop + g.fisso.y, w: g.fisso.w, h: g.fisso.h };
    }
    const r = g.els.map(visto).filter(Boolean).map(unRettangolo).filter(Boolean);
    if (r.length < 2) return r[0] || null;
    let x = Math.min(...r.map((a) => a.x)), y = Math.min(...r.map((a) => a.y)), x2 = Math.max(...r.map((a) => a.x + a.w)), y2 = Math.max(...r.map((a) => a.y + a.h));
    if (g.scorre === undefined) {   // un elenco lungo scorre dentro il suo riquadro: il disegno sta attorno a quello che se ne vede
      g.scorre = null;
      for (let e = su_di(g.els[0]); e && e !== document.body && e !== document.documentElement; e = su_di(e))
        if (e.nodeType === 1 && /auto|scroll|hidden|clip/.test(getComputedStyle(e).overflowY) && g.els.every((el) => e.contains(el))) { g.scorre = e; break; }
    }
    const q = g.scorre && g.scorre.isConnected && g.scorre.getBoundingClientRect();
    if (q && q.height > 40) { x = Math.max(x, q.left); y = Math.max(y, q.top); x2 = Math.min(x2, q.right); y2 = Math.min(y2, q.bottom); }
    return { x, y, w: Math.max(8, x2 - x), h: Math.max(8, y2 - y) };
  };
  const LARGO = () => document.documentElement.clientWidth || innerWidth;
  const curva = (b) => { try { const s = getComputedStyle(b).borderTopLeftRadius; return /%/.test(s) ? 999 : parseFloat(s) || 0; } catch { return 6; } };
  const attorno = (r) => {   // il riquadro disegnato: un po' piu' largo, mai piu' piccolo di un dito, mai fuori dallo schermo se la cosa e' enorme
    const W = LARGO(), H = innerHeight, mx = Math.max(MARGINE, (34 - r.w) / 2), my = Math.max(MARGINE, (34 - r.h) / 2);
    let x = r.x - mx, y = r.y - my, x2 = r.x + r.w + mx, y2 = r.y + r.h + my;
    if (r.w > W * .92) { x = Math.max(x, 4); x2 = Math.min(x2, W - 4); }
    if (r.h > H * .8) { y = Math.max(y, 4); y2 = Math.min(y2, H - 4); }
    if (r.x > -2) x = Math.max(x, 3);   // mai oltre il bordo della pagina: farebbe nascere le barre di scorrimento, e i pulsanti ballerebbero. Con lo schermo ingrandito le misure hanno la virgola
    if (r.x + r.w < W + 2) x2 = Math.min(x2, W - 3);
    if (r.y + r.h < H + 2) y2 = Math.min(y2, H - 3);
    return { x, y, w: Math.max(8, x2 - x), h: Math.max(8, y2 - y), r: Math.min(g.curva + MARGINE, (y2 - y) / 2, 40) };
  };
  // «Non sono un robot»: quando ci clicca si aprono le figure da scegliere, spesso proprio li' sopra. Finche' lavora in un riquadro del sito il disegno non c'e'.
  const ci_lavora = () => { const a = g.fisso && g.o.fai === "tu" && document.activeElement; return !!a && (a.tagName === "IFRAME" || a === g.quadro.getRootNode().host); };
  const inVista = (r) => r.x + r.w / 2 > 0 && r.x + r.w / 2 < innerWidth && r.y + r.h > 12 && r.y < innerHeight - 12;
  // Una barra incollata in alto non scorre con la pagina: li' ci si incolla allo schermo, altrove alla pagina. Cosi' scorrendo il riquadro non balla.
  const incollato = (el) => { for (let e = el; e && e !== document.documentElement; e = su_di(e)) if (getComputedStyle(e).position === "fixed") return true; return false; };
  // Una striscia incollata sopra o sotto (le donazioni di python.org, 27/12/2026) copre quel punto: scorrendo, la cosa esce da li' sotto. Un riquadro grande no: quello si chiude.
  const striscia = (r) => {
    if (g.fisso || g.els.length !== 1) return false;
    const el = g.els[0], b = visto(el), x = r.x + r.w / 2, y = r.y + r.h / 2;
    if (J.arriva(el, x, y) || b && J.arriva(b, x, y) || J.davantiA(x, y, el) || incollato(el)) return false;
    const c = J.coperchio(x, y); return !!c && !c.contains(el);
  };
  const rotola = (el) => { for (let e = su_di(el); e && e !== document.body && e !== document.documentElement; e = su_di(e)) if (e.scrollHeight > e.clientHeight + 60 && /auto|scroll/.test(getComputedStyle(e).overflowY)) return e; return document.scrollingElement || document.documentElement; };
  const portalo = (subito) => {
    const r = dove(); if (!r) return false;
    if (r.y >= 24 && r.y + r.h <= innerHeight - 24 && r.x >= 0 && r.x + r.w <= innerWidth + 2 && !g.tagliato && !striscia(r)) return false;
    const el = g.fisso ? g.quadro : visto(g.els[0]) || g.els[0], via = r.y + r.h / 2 - innerHeight / 2;
    if (!subito && !calmo && Math.abs(via) > innerHeight * 2) rotola(el).scrollBy({ top: via - Math.sign(via) * innerHeight * .8, behavior: "instant" });   // a dieci schermi da qui: un salto, e si scivola solo l'ultimo pezzo
    el.scrollIntoView({ block: r.h > innerHeight * .7 ? "start" : "center", inline: "nearest", behavior: subito || calmo ? "instant" : "smooth" });
    return true;
  };

  // ---- i colori veri della pagina: la nuvoletta si stacca dal sito, il riquadro da quello che ha attorno
  let tela;
  const rgb = (colore) => {   // il browser capisce ogni modo di scrivere un colore; null = trasparente
    if (tela === undefined) { try { const c = document.createElement("canvas"); c.width = c.height = 1; tela = c.getContext("2d", { willReadFrequently: true }); } catch { tela = null; } }
    if (!tela) return null;
    tela.clearRect(0, 0, 1, 1); tela.fillStyle = "#000"; tela.fillStyle = colore; tela.fillRect(0, 0, 1, 1);
    const [r, v, b, a] = tela.getImageData(0, 0, 1, 1).data; return a < 128 ? null : [r, v, b];
  };
  const luce = (c) => { const [r, v, b] = c.map((x) => ((x /= 255) <= .04045 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4))); return .2126 * r + .7152 * v + .0722 * b; };
  const sfondo = (x, y) => {   // il colore dietro a quel punto; null = una foto, o fuori dalla pagina
    let e = J.colpito(x, y); if (!e) return null;
    for (; e; e = su_di(e)) { const s = getComputedStyle(e), c = rgb(s.backgroundColor); if (c) return c; if (s.backgroundImage !== "none") return null; }
    const corpo = document.body && getComputedStyle(document.body), c = corpo && rgb(corpo.backgroundColor);   // una pagina piu' corta della finestra: anche sotto si vede lo sfondo del suo corpo
    if (c) return c;
    if (corpo && corpo.backgroundImage !== "none") return null;
    return matchMedia("(prefers-color-scheme: dark)").matches && /dark/.test(getComputedStyle(document.documentElement).colorScheme) ? [18, 18, 18] : [255, 255, 255];
  };
  const sito_scuro = () => {   // in dodici punti: su un sito scuro la nuvoletta e' chiara, su uno chiaro e' scura
    let somma = 0, quanti = 0;
    for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) { const c = sfondo(innerWidth * (i + .5) / 4, innerHeight * (j + .5) / 3); if (c) { somma += (.2126 * c[0] + .7152 * c[1] + .0722 * c[2]) / 255; quanti++; } }
    return quanti > 0 && somma / quanti < .36;
  };
  const contro = (c, dietro) => {   // lo stesso colore, piu' scuro o piu' chiaro quanto basta perche' li' si veda
    const verso = dietro > .24 ? 0 : 255;
    for (let i = 0; i < 12; i++) { const l = luce(c); if ((Math.max(l, dietro) + .05) / (Math.min(l, dietro) + .05) >= 3) break; c = c.map((x) => Math.round(x + (verso - x) * .14)); }
    return `rgb(${c.join(" ")})`;
  };
  const staccato = (a) => {   // quello che c'e' attorno alla cosa: un riquadro blu su una barra blu sparirebbe
    const luci = [];
    for (const x of [a.x - 2, a.x + a.w / 2, a.x + a.w + 2]) for (const y of [a.y - 2, a.y + a.h + 2]) { const c = sfondo(stringi(x, 1, LARGO() - 1), stringi(y, 1, innerHeight - 1)); if (c) luci.push(luce(c)); }
    return contro(rgb(g.o.tinta || BLU) || [37, 99, 235], luci.length ? luci.reduce((s, x) => s + x, 0) / luci.length : 1);
  };

  // ---- la nuvoletta: dove copre meno scritte. A parita' sopra, poi sotto, poi di lato. Mai sopra la cosa da fare.
  const coperto = (x, y, w, alto) => {   // quanto testo (e quanti pulsanti) finirebbe sotto la nuvoletta
    const visti = new Set(); let quanto = 0;
    for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) { const e = J.colpito(x + w * (i + .5) / 6, y + alto * (j + .5) / 4); if (e) visti.add(e); }
    for (const e of visti) {
      if (e.closest && e.closest(PREME)) { quanto += 1500; continue; }
      const vale = g.scheda && g.scheda.contains(e) ? 6 : 1;   // «Elimina», accanto a «Lago 44»: il nome della riga serve per riconoscerla
      for (const n of e.childNodes) {
        if (n.nodeType !== 3 || !n.data.trim()) continue;
        const riga = document.createRange(); riga.selectNodeContents(n);
        for (const r of riga.getClientRects()) quanto += vale * Math.max(0, Math.min(r.right, x + w) - Math.max(r.left, x)) * Math.max(0, Math.min(r.bottom, y + alto) - Math.max(r.top, y));
      }
    }
    return quanto;
  };
  const stringi = (v, a, b) => Math.max(a, Math.min(b, v));
  // Da ogni lato due posti: un po' piu' in la', con la freccia che fa la curva, o («-») attaccata col beccuccio dove per la freccia non c'e' spazio.
  // Una cosa larga (un campo) si indica verso la fine: cosi' sotto la nuvoletta non finiscono l'etichetta e l'inizio del campo dopo.
  const larga = (r, nw) => r.w > nw * 1.25, mira = (r, nw) => r.x + r.w * (larga(r, nw) ? .78 : .5);
  const posti = (r, nw, nh) => {
    const W = LARGO(), H = innerHeight, cx = mira(r, nw), cy = r.y + r.h / 2, tutti = {};
    const ix = (x) => stringi(x, BORDO, Math.max(BORDO, W - nw - BORDO)), iy = (y) => stringi(y, BORDO, Math.max(BORDO, H - nh - BORDO));
    for (const [coda, via] of [["", FRECCIA], ["-", LONTANO]]) {
      const x = ix(larga(r, nw) ? r.x + r.w - nw - 8 : coda ? cx - Math.min(nw / 2, 70) : cx < W / 2 ? cx - 26 : cx + 26 - nw), y = iy(coda ? cy - nh / 2 : cy < H / 2 ? cy - 24 : cy + 24 - nh);
      tutti["su" + coda] = { x, y: r.y - via - nh, ok: r.y - via - nh >= BORDO };
      tutti["giu" + coda] = { x, y: r.y + r.h + via, ok: r.y + r.h + via + nh <= H - BORDO };
      tutti["destra" + coda] = { x: r.x + r.w + via, y, ok: r.x + r.w + via + nw <= W - BORDO };
      tutti["sinistra" + coda] = { x: r.x - via - nw, y, ok: r.x - via - nw >= BORDO };
    }
    tutti.dentro = { x: ix(cx - nw / 2), y: cy > H / 2 ? 20 : H - nh - 20, ok: true };
    return tutti;
  };
  // La freccia va dalla nuvoletta (S) al riquadro (T) con una curva sola: esce dritta e arriva un po' di sbieco.
  const tira = (r, q, nw, nh, lato) => {
    const alto = lato === "su" || lato === "giu", s = lato === "su" || lato === "sinistra" ? 1 : -1, c = [alto ? mira(r, nw) : r.x + r.w / 2, r.y + r.h / 2];
    const [lungo, corto] = alto ? [1, 0] : [0, 1], casa = [q.x, q.y], misura = [nw, nh], cosa = [r.w, r.h], S = [], T = [];
    const d = casa[corto] + misura[corto] / 2 >= c[corto] ? 1 : -1;
    S[lungo] = s > 0 ? casa[lungo] + misura[lungo] + 3 : casa[lungo] - 3; T[lungo] = s > 0 ? c[lungo] - cosa[lungo] / 2 - 6 : c[lungo] + cosa[lungo] / 2 + 6;
    S[corto] = stringi(c[corto] + d * (alto ? 62 : 34), casa[corto] + 22, casa[corto] + misura[corto] - 22); T[corto] = c[corto] + d * Math.min(5, cosa[corto] * .15);
    const via = T[lungo] - S[lungo], A = [...S], B = [...T], v = (P) => `${(P[0] - S[0]).toFixed(1)} ${(P[1] - S[1]).toFixed(1)}`;
    A[lungo] += via * .7; B[lungo] -= via * .55; B[corto] += (S[corto] - T[corto]) * .3;
    const L = Math.hypot(T[0] - B[0], T[1] - B[1]) || 1, u = [(T[0] - B[0]) / L, (T[1] - B[1]) / L], ala = (g_) => { const k = Math.cos(g_) * 12, h_ = Math.sin(g_) * 12; return [T[0] - u[0] * k + u[1] * h_, T[1] - u[1] * k - u[0] * h_]; };
    for (const x of p.dardo.children) x.setAttribute("d", x.classList.contains("asta") ? `M0 0C${v(A)} ${v(B)} ${v(T)}` : `M${v(ala(.58))}L${v(T)}L${v(ala(-.58))}`);
    p.dardo.style.translate = `${(S[0] + g.sx).toFixed(1)}px ${(S[1] + g.sy).toFixed(1)}px`;
    g.verso = u;
  };
  const mostraNuvola = (si) => {
    const dardo = si && !!g && !g.libero && ["su", "giu", "destra", "sinistra"].includes(g.lato), prima = p.dardo.classList.contains("su");
    p.nuvola.classList.toggle("su", si); p.dardo.classList.toggle("su", dardo);
    if (!dardo || prima || calmo) return;
    for (const x of p.dardo.children) {   // si disegna, dalla nuvoletta alla cosa
      if (x.classList.contains("cima")) { x.animate([{ opacity: 0 }, { opacity: 0, offset: .7 }, { opacity: 1 }], { duration: 340 }); continue; }
      const L = x.getTotalLength(); x.animate([{ strokeDasharray: `${L} ${L}`, strokeDashoffset: L }, { strokeDasharray: `${L} ${L}`, strokeDashoffset: 0 }], { duration: 280, easing: "cubic-bezier(.4, 0, .3, 1)" });
    }
  };
  const posaNuvola = (r) => {
    const nw = p.nuvola.offsetWidth, nh = p.nuvola.offsetHeight, tutti = posti(r, nw, nh);
    if (!g.lato || !tutti[g.lato].ok || g.lato === "dentro") {
      const ordine = (g.o.apre ? ["su", "destra", "sinistra", "su-", "destra-", "sinistra-", "giu", "giu-"] : ["su", "giu", "destra", "sinistra", "su-", "giu-", "destra-", "sinistra-"]).filter((k) => tutti[k].ok);
      // Piu' lontano nell'ordine, piu' deve convenire: la nuvoletta non salta da una parte all'altra per tre parole.
      g.lato = ordine.map((k, i) => [k, coperto(tutti[k].x, tutti[k].y, nw, nh) + i * 800]).sort((a, b) => a[1] - b[1]).map((a) => a[0])[0] || "dentro";
    }
    if (g.lato === "dentro" && !g.alzata && !g.fisso && !g.incollato && r.h + nh + LONTANO + 2 * BORDO <= innerHeight) {   // in una finestra bassa finirebbe sopra alla cosa: la si porta in cima, e la nuvoletta va sotto
      g.alzata = true; const b = visto(g.els[0]) || g.els[0], era = b.getBoundingClientRect().y;
      rotola(b).scrollBy({ top: era - BORDO - MARGINE, behavior: "instant" });
      if (Math.abs(b.getBoundingClientRect().y - era) > 2) { g.lato = ""; g.nuvola = performance.now() + 160; return false; }
    }
    const q = tutti[g.lato], cx = mira(r, nw) - q.x, cy = r.y + r.h / 2 - q.y;
    p.nuvola.style.translate = `${Math.round(q.x + g.sx)}px ${Math.round(q.y + g.sy)}px`;
    if (g.lato !== "dentro" && !g.lato.endsWith("-")) tira(r, q, nw, nh, g.lato);
    g.becco.style.display = g.lato.endsWith("-") ? "" : "none";
    const [bx, by] = { "su-": [stringi(cx, 20, nw - 20) - 6.5, nh - 7], "giu-": [stringi(cx, 20, nw - 20) - 6.5, -6], "destra-": [-6, stringi(cy, 18, nh - 18) - 6.5], "sinistra-": [nw - 7, stringi(cy, 18, nh - 18) - 6.5] }[g.lato] || [0, 0];
    g.becco.style.left = bx + "px"; g.becco.style.top = by + "px";
  };

  // ---- il disegno: a ogni fotogramma si riguarda dov'e' la cosa vera. I movimenti li fa il motore (animate), che non si inceppa se il sito e' pesante.
  // Un respiro: due volte quando arriva, poi uno ogni tanto se nessuno fa niente. In mezzo e' tutto fermo. (Niente puntatore del mouse: sembrerebbe che stia per cliccare Jack.)
  const batti = (volte, dopo = 0) => {
    if (calmo || !g || g.fatto) return;
    g.battuto = performance.now() + dopo;
    p.onda.animate([{ opacity: .75, transform: "none" }, { opacity: 0, transform: "scale(var(--jack-ox, 1.1), var(--jack-oy, 1.3))" }], { duration: 1150, delay: dopo, iterations: volte, easing: "cubic-bezier(.2, .7, .3, 1)" });
    if (g.verso) { const via = `translate(${(g.verso[0] * -7).toFixed(1)}px, ${(g.verso[1] * -7).toFixed(1)}px)`; p.dardo.animate([{ transform: "none" }, { transform: via }, { transform: "none" }], { duration: 620, delay: dopo, iterations: 2, easing: "ease-in-out" }); }
  };
  // Fino al bordo della pagina, e non oltre: quello destro, o il sinistro se si scrive da destra a sinistra (li' la pagina si allarga verso sinistra).
  const quanto_c_e = (a, quanto) => [getComputedStyle(document.body || document.documentElement).direction === "rtl" ? a.x : LARGO() - a.x - a.w, innerHeight - a.y - a.h].map((x) => Math.max(0, Math.min(quanto, x - 4)));
  const posa = (a) => {
    for (const x of [p.velo, p.segno]) Object.assign(x.style, { translate: `${a.x + g.sx}px ${a.y + g.sy}px`, width: a.w + "px", height: a.h + "px", borderRadius: a.r + "px" });
    const [ex, ey] = quanto_c_e(a, 14); p.segno.lastChild.style.right = -Math.min(11, ex + 3) + "px";
    p.segno.style.setProperty("--jack-ox", (a.w + 6 + 2 * ex) / (a.w + 6)); p.segno.style.setProperty("--jack-oy", (a.h + 6 + 2 * ey) / (a.h + 6));
  };
  // Dopo il clic certi siti cambiano tutto senza ricaricare: il segno rimasto dov'era il pulsante, in fondo, terrebbe lunga una pagina diventata corta, e si vedrebbe solo bianco.
  const sporge = () => {
    const q = p.segno.getBoundingClientRect(), [d, b] = [document.documentElement, document.body || document.documentElement].map((x) => x.getBoundingClientRect());
    return q.bottom > Math.max(d.bottom, b.bottom, innerHeight - scrollY) + 16 || q.right > Math.max(d.right, b.right, LARGO() - scrollX) + 16;
  };
  const viaVelo = () => { if (g && g.velo) { g.velo = 0; p.velo.classList.remove("su"); } };
  const atterra = (r, ora) => {   // la pagina e' ferma: il riquadro si stringe attorno alla cosa, la nuvoletta dice che cosa fare, e la freccia va da lei a li'
    const a = attorno(r);
    g.atterrato = true; g.visto = true;
    g.incollato = incollato(g.fisso ? g.quadro : visto(g.els[0]) || g.els[0]);
    ospite.style.setProperty("position", g.incollato ? "fixed" : "absolute", "important");
    g.sx = g.incollato ? 0 : scrollX; g.sy = g.incollato ? 0 : scrollY;
    posa(a);
    p.tutto.style.setProperty("--jack-r", staccato(a));
    p.segno.classList.add("su"); p.velo.classList.add("su");
    const [ax, ay] = quanto_c_e(a, 28);
    if (!calmo) p.segno.animate([{ opacity: 0, scale: `${(a.w + 6 + 2 * ax) / (a.w + 6)} ${(a.h + 6 + 2 * ay) / (a.h + 6)}` }, { opacity: 1, offset: .45 }, { opacity: 1, scale: "1 1" }], { duration: 340, easing: "cubic-bezier(.2, .8, .25, 1)" });
    g.nuvola = ora + (calmo ? 0 : 140); g.velo = g.nuvola + 2600;
    nascondiPillola();
  };
  const disegna = (ora) => {
    giro = 0;
    if (!ospite) return;
    if (ora > viva && !sveglia) return void togli();
    if (ora < svelto) giro = requestAnimationFrame(disegna); else pausa = setTimeout(() => { pausa = 0; giro = requestAnimationFrame(disegna); }, 90);
    if (ora - controllata > 240) { controllata = ora; inCima(); if (g) controlla(ora); }
    if (g && (g.fatto || g.preso) && g.visto && !g.incollato && !dove() && sporge()) { g.visto = false; p.tutto.classList.add("vuoto"); }
    if (!g || g.preso || g.via) return;
    if (g.libero) { if (!g.fatto) mostraNuvola(true); return; }
    const r = dove();
    if (!r) return;
    const la = inVista(r) && !g.tagliato, si = la && !g.nascosta && !ci_lavora();
    if (!g.atterrato) {   // si aspetta che la pagina abbia finito di scorrere fin li'
      g.fermi = g.era && Math.abs(r.x - g.era.x) < .6 && Math.abs(r.y - g.era.y) < .6 ? g.fermi + 1 : 0; g.era = r;
      if (si && (g.fermi >= 2 || ora - g.nato > 1500)) atterra(r, ora);
      else if (!la && ora - g.nato > 1700) fuoriVista(r);
      return;
    }
    if (g.velo && ora > g.velo) viaVelo();   // ha fatto vedere dove guardare: adesso la pagina torna chiara
    const nx = g.incollato ? 0 : scrollX, ny = g.incollato ? 0 : scrollY, spostata = nx !== g.sx || ny !== g.sy;
    g.sx = nx; g.sy = ny;
    if (si !== g.visto) {
      g.visto = si; p.tutto.classList.remove("vuoto");
      p.segno.classList.toggle("su", si); p.velo.classList.toggle("su", si && !!g.velo);
      if (si) nascondiPillola(); else mostraNuvola(false);
    }
    if (!si) { if (!g.fatto && !la) fuoriVista(r); return; }
    g.qui = { x: r.x + r.w / 2, y: r.y + r.h / 2 };
    const a = attorno(r), chiave = [a.x + nx, a.y + ny, a.w, a.h].map((n) => n.toFixed(1)).join(" ");
    if (chiave !== g.chiave) { if (g.chiave) g.cambiata = ora; g.chiave = chiave; svelto = ora + 700; posa(a); }
    if (spostata) { mossa = ora; svelto = ora + 700; viaVelo(); }
    if (g.fatto || ora < g.nuvola) return;
    const su = p.nuvola.classList.contains("su"), ferma = ora - Math.max(mossa, g.cambiata || 0) > 150, misura = LARGO() + "x" + innerHeight;
    if (!su) { if (ferma || !g.lato) { if (posaNuvola(a) === false) return; g.misura = misura; g.posata = chiave; mostraNuvola(true); if (!g.battuto) batti(2, 420); } }
    else if (g.posata !== chiave && g.lato !== "dentro") { posaNuvola(a); g.posata = chiave; }        // la cosa si e' mossa nella pagina: la nuvoletta le sta attaccata
    else if (ferma && (g.misura !== misura || g.vista_da !== nx + " " + ny)) {                         // finito di scorrere: se dov'era non ci sta piu', si rimette
      g.misura = misura; g.vista_da = nx + " " + ny;
      if (g.lato === "dentro" || !posti(a, p.nuvola.offsetWidth, p.nuvola.offsetHeight)[g.lato].ok) { mostraNuvola(false); g.nuvola = ora + 160; g.lato = ""; }
    }
  };
  // Il sito ha rifatto quel pezzo di pagina (succede a ogni lettera, in certi siti): la stessa cosa e' quella con lo stesso nome e, se ce ne sono
  // tante uguali, accanto alle stesse parole. Il posto non basta: tolta una riga da un elenco, al suo posto c'e' quella dopo.
  const lo_stesso = (o, qui) => {
    if (!o.n) return null;
    const quali = J.elementi({ cerca: o.n }).elementi.filter((e) => e.t === o.t && e.n === o.n && (!o.g || stessa_riga(e.g, o)));
    const uno = quali.length === 1 ? quali[0] : quali.find((e) => qui && Math.hypot(e.x - qui.x, e.y - qui.y) < 12);
    return uno ? J.vivo(uno.i) : null;
  };
  const senza_numeri = (s) => String(s || "").replace(/-?\d+/g, "").trim();
  // gn: la riga si riconosce anche senza i numeri, che cambiano da soli («Vaso verde · Scade tra 00:59:41»). Le righe lunghe sono tagliate, e coi numeri si sposta il taglio.
  const stessa_riga = (a, o) => { if (a === o.g) return true; if (!o.gn) return false; const x = senza_numeri(a), y = senza_numeri(o.g), q = Math.max(String(a || "").length, o.g.length) >= 68 ? Math.min(x.length, y.length) - 4 : 0; return q > 12 ? x.slice(0, q) === y.slice(0, q) : x === y; };
  // La riga (la scheda) che dice di che cosa e' quel pulsante, quando ce ne sono tanti uguali.
  const la_scheda = (o, el) => { if (o.g) for (let x = su_di(el), i = 0; x && i < 12; x = su_di(x), i++) if (x.nodeType === 1 && stessa_riga(J.diChi(x, o.n), o)) return x; return null; };
  // Accanto a un campo le scritte cambiano mentre lui scrive («12/100», «Campo obbligatorio»): li' conta come comincia la riga. Per un pulsante dev'essere proprio quella: «Elimina» della riga sotto elimina un'altra cosa.
  const UN_CLIC = ["clicca", "doppio", "destro"];
  const sua_riga = (ora, o) => stessa_riga(ora, o) || !UN_CLIC.includes(o.fai) && String(o.g).split(" ").slice(0, 4).every((w) => String(ora).split(" ").includes(w));
  // Il pezzo c'e' ancora, ma e' ancora lui? Gli elenchi lunghi riusano gli stessi pezzi per altre righe.
  const e_lui = () => {
    const el = g.els[0], o = g.o;
    if (!o.n || g.els.length > 1) return true;
    if (g.scheda && (!g.scheda.contains(el) || !sua_riga(J.diChi(g.scheda, o.n), o))) return false;
    if (!UN_CLIC.includes(o.fai)) return true;
    const q = J.diQui(el); return !q.t || q.t !== o.t || senza_numeri(q.n) === senza_numeri(o.n) || !!o.l && senza_numeri(q.n) === senza_numeri(o.l);
  };
  const rinnova = () => { const nuovo = lo_stesso(g.o, g.qui); if (nuovo) { g.els = [nuovo]; g.campo = scrivibile(nuovo); g.scheda = la_scheda(g.o, nuovo); g.via = 0; } return nuovo; };
  const ci_arrivo = (el, b, x, y) => J.arriva(el, x, y) || !!b && J.arriva(b, x, y);
  const riappare = () => { g.coperta = 0; g.nascosta = false; if (g.detta) { g.detta = false; dice({ che: "scoperto" }); } };
  // Ogni quarto di secondo: la cosa da indicare c'e' ancora? La copre qualcosa? L'indirizzo e' cambiato? Un campo l'ha riempito il gestore delle password?
  const controlla = (ora) => {
    if (location.href !== g.url) {   // certe pagine lunghe, scorrendo, riscrivono la parte dopo «#»: e' la stessa pagina. «#/…» invece e' un'altra
      const scorrendo = location.href.split("#")[0] === g.url.split("#")[0] && !/#!?\//.test(location.href + g.url) && !g.premuto;
      g.url = location.href; if (!scorrendo) dice({ che: "indirizzo" });
    }
    if (g.libero && !g.fatto && sepolta) {   // «Copre quello che ci serve»: quando non copre piu' si va avanti da soli
      g.scoperta = sepolta() ? g.scoperta || ora : 0;
      if (g.scoperta && ora - g.scoperta > 450) { sepolta = null; fatto({ detto: true }); }
    }
    if (g.fatto || g.libero) return;
    if (g.visto && ora - g.battuto > 9000) batti(1);
    if (g.fisso) {
      const r = dove(), x = r && r.x + r.w / 2, y = r && r.y + r.h / 2;
      if (!r || !inVista(r) || g.o.fai === "tu" || J.arriva(g.quadro, x, y)) return void riappare();
      g.coperta = g.coperta || ora;
      const c = ora - g.coperta > 200 && J.coperchio(x, y), q = g.quadro, s = q.getBoundingClientRect();
      if (c) g.nascosta = true;
      if (c && ora - g.coperta > 700 && !g.detta) { g.detta = true; sepolta = () => { const t = q.getBoundingClientRect(); return J.arriva(q, t.left + x - s.left, t.top + y - s.top); }; dice({ che: "coperto", quali: J.dentroDi(c), da: String(c.getAttribute("aria-label") || c.innerText || "").replace(/\s+/g, " ").trim().slice(0, 80) }); }
      return;
    }
    if (!g.els.some(visto) || !e_lui()) {
      if (g.els.length === 1 && rinnova()) return;
      if (!g.via) { p.segno.classList.remove("su"); mostraNuvola(false); p.velo.classList.remove("su"); g.visto = false; }   // mai attorno alla cosa sbagliata, nemmeno per un attimo
      g.via = g.via || ora;
      if (ora - g.via > 900 && !g.sparito) { g.sparito = true; dice({ che: "sparito" }); }
      return;
    }
    g.via = 0;
    if (g.campo && ["scrivi", "tu"].includes(g.o.fai)) campoPieno();
    const r = dove();
    if (!r || !inVista(r) || g.els.length > 1) return;
    const x = r.x + r.w / 2, y = r.y + r.h / 2, el = g.els[0], b = visto(el);
    if (x < 0 || y < 0 || x > innerWidth || y > innerHeight || ci_arrivo(el, b, x, y)) { g.tagliato = false; return void riappare(); }
    g.coperta = g.coperta || ora;
    if (ora - g.coperta > 200) g.nascosta = true;   // mai un cerchio sopra la pubblicita' scesa proprio li' (giallozafferano.it, 27/12/2026)
    if (ora - g.coperta < 700 || g.detta) return;
    // Fuori dal pezzo di pagina che scorre (un elenco, un menu lungo): lo si porta sotto gli occhi. Se no c'e' qualcosa davanti: lo dice a Jack.
    for (let e = b && b.parentElement; e && e !== document.body; e = e.parentElement) {
      const q = e.getBoundingClientRect();
      if ((x < q.left || x > q.right || y < q.top || y > q.bottom) && /auto|scroll|hidden|clip/.test(getComputedStyle(e).overflow + getComputedStyle(e).overflowY)) {
        g.tagliato = true;
        if (!g.portato) { g.portato = true; portalo(); g.coperta = ora; }
        return;
      }
    }
    if (!g.scansata && striscia(r)) { g.scansata = true; portalo(); g.coperta = ora; return; }   // arrivata dopo
    const c = J.coperchio(x, y);
    sepolta = () => { const v = visto(el), t = v && unRettangolo(v); return !!t && inVista(t) && ci_arrivo(el, v, t.x + t.w / 2, t.y + t.h / 2); };
    g.detta = true; dice({ che: "coperto", quali: c ? J.dentroDi(c) : [], da: String(c && (c.getAttribute("aria-label") || c.innerText) || "").replace(/\s+/g, " ").trim().slice(0, 80) });
  };
  const mostraPillola = (figli, alta, preme) => {
    p.pillola.replaceChildren(...figli); p.pillola.classList.remove("guai");
    p.pillola.classList.toggle("alta", !!alta); p.pillola.classList.toggle("preme", !!preme); p.pillola.onclick = preme || null;
    p.pillola.classList.add("su");
  };
  const nascondiPillola = () => { p.pillola.classList.remove("su", "preme"); p.pillola.onclick = null; if (g) g.bordo = ""; };
  const fuoriVista = (r) => {   // l'utente ha scorso altrove: un pulsantino dice da che parte e', e ci riporta
    const cx = r.x + r.w / 2, da = r.y + r.h <= 12 ? "su" : r.y >= innerHeight - 12 ? "giu" : cx <= 0 ? "sinistra" : cx >= innerWidth ? "destra" : "giu";
    if (g.bordo === da) return;
    g.bordo = da;
    mostraPillola([segno(VERSO[da], 14, 1.8), h("span", "", g.o.parole[da === "su" ? "sopra" : da === "giu" ? "sotto" : "lato"])], da === "su", (e) => { if (e.isTrusted) portalo(); });
  };

  // ---- che cosa fa l'utente
  const dice = (x) => { coda.push({ ...x, k: ++dette }); if (sveglia) sveglia(); };
  const suo = (e) => {
    const via = e.composedPath();
    if (g.els.some((el) => via.includes(el) || via.includes(visto(el)) || [...(el.labels || [])].some((l) => via.includes(l)))) return true;
    if (e.clientX === undefined || !(e.clientX || e.clientY) || g.els.length !== 1) return false;   // un segno sopra il pulsante, che non e' un altro pulsante: vale lo stesso
    const r = dove(), t = via[0];
    return !!r && e.clientX >= r.x && e.clientX <= r.x + r.w && e.clientY >= r.y && e.clientY <= r.y + r.h && !(t.closest && t.closest(PREME));
  };
  const scrivibile = (el) => el && (("value" in el && !["BUTTON", "SELECT"].includes(el.tagName) && !["checkbox", "radio", "button", "submit", "file", "image", "reset", "range", "color"].includes(el.type)) || el.isContentEditable) ? el : null;
  const valore = () => String("value" in g.campo ? g.campo.value : g.campo.innerText || "");
  const liscio = (s) => String(s).normalize("NFKD").replace(/[\u0300-\u036f\u200b]/g, "").replace(/[\s\u00a0]+/g, " ").trim().toLowerCase();
  const campoPieno = () => {   // riempito: si puo' andare avanti. Il valore non esce da qui.
    if (!g.campo) return false;
    const v = valore(), pieno = !!v.trim() || g.campo.matches(":autofill");   // riempito dal browser: finche' nessuno tocca la pagina il valore non lo dice
    if (pieno !== g.pieno) { g.pieno = pieno; if (g.avanti) g.avanti.classList.toggle("pieno", pieno); }
    if (pieno && g.o.fai === "scrivi" && g.o.valore && !g.o.invio && liscio(v) === liscio(g.o.valore)) fatto({ giusto: true });
    return pieno;
  };
  // Negli appunti c'era altro (una frase, un nome): si dice subito, prima che finisca salvato al posto della chiave. Il valore non esce da qui.
  const una_chiave = (dato) => { const v = String(dato || valore()).trim(); return /^\S{12,}$/.test(v) || /^(?:\{|-----BEGIN )/.test(v); };
  const pronto = () => campoPieno() && (!g.o.incolla || una_chiave());
  const non_e_lei = () => {
    const detto = g.o.parole["non è lei"], x = p && detto && p.nuvola.querySelector(".perche");
    g.storta = true;
    if (g.campo.select) g.campo.select();   // il prossimo Ctrl+V prende il suo posto
    if (!x) return void (detto || fatto());
    x.textContent = detto; x.classList.add("storta"); richiamo(); parti();
  };
  // Invio in un modulo lo manderebbe prima di averlo finito: li' vuol dire «Avanti». In una casella di ricerca, o nell'ultimo campo con tutto in ordine, e' il gesto giusto.
  const invio_manda = (campo) => {
    const f = campo.form;
    if (!f || campo.type === "search") return true;
    const testi = [...f.elements].filter((e) => scrivibile(e) && e.type !== "hidden" && !e.disabled && e.getClientRects().length);
    return testi[testi.length - 1] === campo && f.matches(":valid");
  };
  const fatto = (altro) => {
    if (!g || g.fatto) return;
    g.fatto = true; g.guardava = document.hasFocus();
    if (p) { p.segno.classList.add("fatto"); mostraNuvola(false); viaVelo(); parti(3000); }
    dice({ che: "fatto", ...altro });
  };
  const premuto = () => {   // appena preme: si segna com'e' la pagina adesso, cosi' si sa che cosa e' cambiato per il SUO clic
    J.sorveglia(); dice({ che: "premuto" }); g.premuto = true;
    if (!p) return;
    p.segno.classList.add("fatto"); const io = g;
    setTimeout(() => { if (g === io && !g.fatto && p) p.segno.classList.remove("fatto"); }, 900);
  };
  // Il suo clic ha aperto la finestra del computer per scegliere un file: il passo finisce quando l'ha scelto, o ci rinuncia. Il campo file quasi sempre e' nascosto dietro a un pulsante,
  // e certi siti non lo mettono nemmeno nella pagina: allora si vede solo che la pagina ha perso il fuoco, e poi l'ha ripreso (deepl.com, 27/12/2026).
  let scegliendo = null;
  const delFile = (e) => {
    const t = e.type;
    if (t === "click" && g && g.fatto && g.o.fai === "clicca" && e.target.tagName === "INPUT" && e.target.type === "file") { scegliendo = e.target; return true; }
    if (!scegliendo || !(e.target === scegliendo && (t === "change" || t === "cancel") || scegliendo === window && t === "focus" && (e.target === window || e.target === document))) return false;
    dice({ che: "scelto", si: t === "focus" ? null : t === "change" }); scegliendo = null; nascondiPillola();
    return true;
  };
  const conFile = (testo) => {
    if (!g || !g.fatto) return false;
    const porta = g.els[0] && g.els[0].closest && g.els[0].closest("a[href]");   // un link porta altrove («mailto:» apre la posta): non e' la finestra dei file
    if (!scegliendo && g.guardava && !document.hasFocus() && document.visibilityState === "visible" && !(porta && !/^(?:#|javascript:)/i.test(porta.getAttribute("href").trim()))) scegliendo = window;
    if (!scegliendo) return false;
    viva = performance.now() + 45000;
    if (p) { mostraPillola([h("div", "orbita"), h("span", "", testo)]); parti(); }
    return true;
  };
  // Con Ctrl, con Maiuscole, con la rotella o dal menu del tasto destro il link si apre in un'altra scheda, e la pagina di prima resta com'e'.
  const suoLink = (e) => (e.composedPath().find((x) => x.tagName === "A" && /^https?:/.test(x.href)) || {}).href || "";
  const aParte = (e) => e.button === 1 || e.ctrlKey || e.metaKey || e.shiftKey ? suoLink(e) : "";
  const doveVa = ({ o, els }) => { const a = o.fai === "clicca" && els.length === 1 && els[0].closest && els[0].closest("a[href]"); return a && /^https?:/.test(a.href) ? a.href : ""; };
  let riposo = 0, stampa = false;
  const ascolta = (e) => {
    const t = e.type;
    if (t === "beforeprint") return void (stampa = true);
    if (delFile(e) || t === "cancel" || t === "focus") return;
    if (p) parti();
    if (t === "resize") return;
    if (t === "toggle" || t === "fullscreenchange") { if (e.target !== ospite && ospite) queueMicrotask(() => { if (ospite) inCima(true); }); return; }
    if (t === "scroll") {   // un pezzo di pagina che scorre da solo (un elenco, l'interno di un riquadro): il disegno torna quando si ferma
      if (!g || g.fatto || e.target === document && p) return;
      if (p && g.els[0] && !(e.target.contains && e.target.contains(g.els[0])) && !(g.fisso && e.target.contains && e.target.contains(g.quadro))) return;
      if (p) p.tutto.classList.add("scorre"); else if (!riposo) dice({ che: "scorre" });
      clearTimeout(riposo);
      riposo = setTimeout(() => { riposo = 0; if (p) p.tutto.classList.remove("scorre"); else dice({ che: "ferma" }); }, 140);
      return;
    }
    if (!g || g.fatto || g.preso || non_sente || !e.isTrusted || ospite && e.composedPath().includes(ospite)) return;
    // Esc chiude la guida, ma solo se non serve al sito: niente finestrelle sue aperte, e non si sta scrivendo.
    if (t === "keydown" && e.key === "Escape" && p && davanti < 2 && casa() === document.documentElement && [document.body, document.documentElement, null].includes(document.activeElement)) { dice({ che: "chiudi" }); return void togli(); }
    if (g.els.length === 1 && !g.els[0].isConnected) rinnova();   // rifatto proprio adesso: il clic cade su quello nuovo
    if (t === "copy") return void (g.o.copia && fatto());   // l'ha selezionata lui
    const mio = !g.fisso && !g.libero && suo(e), fai = g.o.fai;
    if (p && (t === "input" || t === "pointerdown")) viaVelo();
    if (mio && t === "pointerdown" && (e.button === (fai === "destro" ? 2 : 0) || e.button === 1 && fai === "clicca" && aParte(e)) && !["scrivi", "guarda", "passa"].includes(fai)) premuto();
    if (mio && fai === "clicca" && t === "contextmenu" && suoLink(e)) return void dice({ che: "menu", va: suoLink(e) });
    if (mio && fai === "clicca" && (t === "click" || t === "auxclick" && e.button === 1 && aParte(e))) {   // di un gruppo: quale ha scelto
      const via = e.composedPath(), sua = g.els.length > 1 && (g.els.find((el) => via.includes(el) || via.includes(visto(el))) || via[0]);
      return void fatto({ quale: sua ? String((J.diQui(sua) || {}).n || "").slice(0, 80) : undefined, fuori: aParte(e) || undefined });
    }
    if (mio && fai === "doppio" && t === "dblclick" || mio && fai === "destro" && t === "contextmenu") return void fatto();
    if (mio && fai === "passa" && t === "pointerover") return void setTimeout(() => fatto(), 350);
    if (mio && fai === "file" && t === "change") return void fatto();
    if (mio && fai === "spunta" && (t === "change" || t === "click" && !g.els.some((x) => "checked" in x))) {   // nel verso giusto: se la spunta l'ha tolta, il riquadro resta
      const io = g; return void setTimeout(() => { if (g !== io) return; const el = g.els[0], ora = "checked" in el ? el.checked : { true: true, false: false }[el.getAttribute("aria-checked")]; if (ora === undefined || ora === !g.o.togli) fatto(); }, t === "change" ? 0 : 80);
    }
    if (mio && fai === "scegli" && t === "change") {
      const el = g.els[0], scelto = [...(el.selectedOptions || [])].map((o) => o.label || o.text).join(", ") || el.value || "";
      return void fatto({ giusto: !g.o.valore || liscio(scelto).includes(liscio(g.o.valore)) });
    }
    if (mio && fai === "scrivi" && g.campo) {
      const era = g.pieno;
      if (t === "input" || t === "change") campoPieno();
      if (g.fatto) return;
      if (t === "input" && g.o.incolla && /^insertFrom(?:Paste|Drop)/.test(e.inputType || "")) return void (campoPieno() && (una_chiave(e.data) || era && !g.storta && !e.data ? fatto() : non_e_lei()));   // incollata: non c'e' altro da premere. In un campo che aveva gia' qualcosa, quale sia il pezzo nuovo puo' non sapersi
      if (t === "focusout") {   // uscito dal campo; ma non se e' solo passato a un altro programma a guardare una cosa
        const io = g; setTimeout(() => { let a = document.activeElement; while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement; if (g === io && !g.fatto && a !== g.campo && !g.o.invio && pronto()) fatto(); }, 30); return;
      }
      if (t === "keydown" && e.key === "Enter" && !e.isComposing && !e.shiftKey && !e.ctrlKey && !e.altKey) {
        const suggerisce = /combobox/.test(g.campo.getAttribute("role") || "") || g.campo.getAttribute("aria-expanded") === "true";
        if (g.o.incolla && campoPieno() && !una_chiave()) { e.preventDefault(); return non_e_lei(); }   // il sito l'avrebbe salvata
        if (g.o.invio) { if (campoPieno()) { J.sorveglia(); fatto({ tasto: "Enter" }); } return; }
        if (g.campo.tagName !== "INPUT" || suggerisce) return;
        if (!invio_manda(g.campo)) { e.preventDefault(); if (campoPieno() && !g.fatto) fatto(); }
        else if (campoPieno()) { J.sorveglia(); if (!g.fatto) fatto({ tasto: "Enter" }); }
      }
      return;
    }
    if (t === "click" && !mio && fai !== "tu" && !g.fisso) {
      const q = J.diQui(e.composedPath()[0]);
      if (fai === "scrivi" && (pronto() || q && q.t === "voce di elenco")) {   // ha finito di scrivere e va avanti da solo, o ha scelto uno dei suggerimenti
        const io = g; return void setTimeout(() => { if (g === io && pronto()) fatto(); }, 60);   // quale, resta qui: puo' essere il suo indirizzo di casa
      }
      if (q && q.t) { J.sorveglia(); dice({ che: "altrove", n: q.p ? "" : String(q.n || "").slice(0, 80), t: q.t }); }
    }
  };

  // ---- quello che chiede Jack
  const bottone = (scritta, classe, fai) => { const b = h("button", classe, scritta); b.type = "button"; b.addEventListener("click", (e) => { if (e.isTrusted) fai(); }); return b; };
  const BLU = "#2563eb";
  const colori = (o) => { const c = rgb(o.tinta || BLU) || [37, 99, 235], s = p.tutto.style; s.setProperty("--jack-a", `rgb(${c.join(" ")})`); s.setProperty("--jack-r", `rgb(${c.join(" ")})`); s.setProperty("--jack-d", contro(c, 1)); s.setProperty("--jack-s", luce(c) > .4 ? "#14161c" : "#fff"); };
  const parti = (quanto = 700) => { svelto = performance.now() + quanto; if (pausa) { clearTimeout(pausa); pausa = 0; } if (!giro) giro = requestAnimationFrame(disegna); };
  const via_tutto = () => {   // si toglie il passo di prima
    for (const x of [p.nuvola, p.segno, p.dardo, p.velo]) x.classList.remove("su");
    for (const x of [p.onda, p.dardo]) for (const a of x.getAnimations()) a.cancel();
    p.segno.classList.remove("fatto"); p.nuvola.classList.remove("libera"); p.tutto.classList.remove("scorre", "vuoto");
  };
  // o: {i (uno o piu'), n, t, fisso, fai, testo, perche, valore, invio, passo, apre, fallo, avanti, cursore, tinta, parole}
  const passo = (o) => {
    const chiesti = o.i == null ? [] : [].concat(o.i), els = chiesti.map((i) => J.vivo(i)).filter(Boolean);
    if (chiesti.length === 1 && !o.fisso && (!els.length || o.g && !la_scheda(o, els[0]))) {   // intanto l'elenco e' scalato di un posto: il suo pezzo adesso e' di un'altra riga
      const nuovo = lo_stesso(o); let sua = false;
      for (let x = els[0] && su_di(els[0]), i = 0; !nuovo && !sua && x && i < 12; x = su_di(x), i++) sua = x.nodeType === 1 && sua_riga(J.diChi(x, o.n), o);
      if (nuovo) els[0] = nuovo; else if (!sua) els.length = 0;
    }
    if (chiesti.length && !o.fisso && !els.length) return null;
    return { o, els: o.fisso ? [] : els, fisso: o.fisso || null, quadro: o.fisso ? globalThis.__jackQuadro : null, libero: !chiesti.length && !o.fisso, url: location.href, nato: performance.now(), lato: "", sx: 0, sy: 0, fermi: 0,
             campo: els.length === 1 && !o.fisso ? scrivibile(els[0]) : null, scheda: els.length === 1 && !o.fisso ? la_scheda(o, els[0]) : null, curva: els.length === 1 && !o.fisso ? curva(visto(els[0]) || els[0]) : 6 };
  };
  const mostra = (o) => {
    const nuovo = passo(o);
    if (!nuovo) return { ok: false };
    stampa = false; crea(); colori(o); via_tutto(); nascondiPillola(); p.tutto.classList.toggle("chiara", sito_scuro());
    viva = performance.now() + VIVA; coda = [];
    g = nuovo; g.becco = h("i", "becco"); scegliendo = null; if (!g.libero || o.fai !== "guarda") sepolta = null;
    if (g.els.length === 1) g.o = { ...o, l: leggibile(g.els[0]) };   // e' il nome che gli si dice: vale anche se quello dichiarato cambia quando il pezzo si disegna
    inCima(true);
    const chiudi = bottone("", "x", () => { dice({ che: "chiudi" }); togli(); });
    chiudi.append(segno(ICS, 12, 1.7)); chiudi.setAttribute("aria-label", o.parole.chiudi); chiudi.title = o.parole.chiudi;
    g.avanti = o.avanti ? bottone(o.avanti, o.fai === "scrivi" ? "" : "pieno", () => fatto({ detto: true })) : null;
    const copia = o.valore && o.parole.copia && navigator.clipboard ? bottone(o.parole.copia, "", () => navigator.clipboard.writeText(o.valore).then(() => { copia.textContent = o.parole.copiato; }, () => {})) : null;
    const fallo = o.fallo ? bottone(o.fallo, "", () => { if (g && !g.fatto) { g.preso = true; mostraNuvola(false); viaVelo(); dice({ che: "fallo" }); } }) : null;
    const detto = h("div", "testo", o.testo), perche = o.perche ? h("div", "perche", o.perche) : null;
    for (const x of [detto, perche]) if (x) x.setAttribute("role", "status");
    p.nuvola.style.transition = "none";   // la scritta nuova puo' essere piu' larga: quella di prima se ne va subito, non sfumando
    p.nuvola.classList.toggle("grande", !!o.grande);
    p.nuvola.replaceChildren(...[g.becco, h("div", o.tappa ? "capo conta" : "capo", o.tappa ? h("b", "pianeta", String(o.tappa)) : null, detto, chiudi), perche, o.valore ? h("div", "valore", h("span", "", o.valore), copia) : null,
      o.passo && !o.tappa || fallo || g.avanti ? h("div", "giu", h("span", "conto", o.tappa ? "" : o.passo || ""), fallo, g.avanti) : null].filter(Boolean));
    p.nuvola.getBoundingClientRect(); p.nuvola.style.transition = "";
    if (g.libero) { g.becco.style.display = "none"; p.nuvola.style.translate = ""; p.nuvola.classList.add("libera"); }
    else { portalo(); setTimeout(() => { if (g === nuovo && p && !g.atterrato) portalo(true); }, 1100); }
    if (o.cursore && g.campo) g.campo.focus({ preventScroll: true });
    parti();
    return { ok: true, k: dette, va: doveVa(g) };
  };
  // Dentro un riquadro di un altro sito si ascolta e basta: il disegno lo fa la pagina che lo contiene.
  const sento = (o) => {
    const nuovo = passo(o);
    if (!nuovo) return { ok: false };
    g = nuovo; coda = []; ascolti(true);
    if (o.cursore && g.campo) g.campo.focus({ preventScroll: true });
    const b = visto(g.els[0]);
    if (b) { const r = b.getBoundingClientRect(); if (r.top < 0 || r.bottom > innerHeight || r.left < 0 || r.right > innerWidth) b.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }); }
    return { ok: true, r: dove(), k: dette };
  };
  const posto = () => { if (g && g.els.length === 1 && (!visto(g.els[0]) || !e_lui()) && !rinnova()) return null; return g ? dove() : null; };
  const segui = (fisso, scorre) => { if (g && g.fisso) { if (fisso) g.fisso = fisso; if (p) p.tutto.classList.toggle("scorre", !!scorre); } return !!g; };
  // Ha cliccato un'altra cosa, e non e' successo niente: il riquadro si rifa' vedere, senza rimproveri.
  const richiamo = () => {
    if (!p || !g || g.fatto || calmo) return false;
    p.segno.animate([{ scale: "1 1" }, { scale: "1.06 1.12" }, { scale: "1 1" }, { scale: "1.04 1.08" }, { scale: "1 1" }], { duration: 620, easing: "ease-in-out" });
    batti(1);
    return true;
  };
  // «Non lo trovo»: si riporta sotto gli occhi, e il riquadro si stringe di nuovo attorno alla cosa.
  const trova = () => {
    if (!p || !g || g.fatto || g.libero) return false;
    via_tutto(); nascondiPillola();
    Object.assign(g, { atterrato: false, visto: false, era: null, fermi: 0, nato: performance.now(), lato: "", chiave: "", posata: "" });
    portalo(); parti();
    return true;
  };
  // «Guardo la pagina…», mentre Jack decide il passo dopo; con «ok» e' la fine, e dopo un po' se ne va da sola.
  const attesa = (o) => {
    crea(); colori(o); via_tutto(); p.tutto.classList.toggle("chiara", sito_scuro());
    viva = performance.now() + (o.guai ? 30000 : o.ok ? 3600 : o.dura || 45000);
    g = null; coda = [];
    ospite.style.setProperty("position", "absolute", "important");
    inCima();
    mostraPillola([o.ok || o.guai ? h("div", "ok", segno(o.guai ? ATTENTO : SPUNTA, 12, 2, "var(--jack-s)")) : h("div", "orbita"), h("span", "", o.testo)]);
    p.pillola.classList.toggle("guai", !!o.guai);
    parti();
    return true;
  };
  // Quello che e' successo dopo la notizia «da»; se non e' successo niente si aspetta. In una pagina appena aperta la guida non c'e': «nuova».
  // Una notizia si butta solo quando chi chiede dice di averla letta: se intanto il sito apre una finestrella OK / Annulla la risposta va persa.
  const aspetta = (ms, da = 0) => new Promise((ok) => {
    coda = coda.filter((x) => x.k > da);
    if (!g && !coda.length) return ok([{ che: "nuova" }]);
    viva = performance.now() + ms + VIVA;
    if (coda.length || !ms) return ok(coda);
    if (sveglia) sveglia();
    const t = setTimeout(() => { sveglia = null; ok([]); }, ms);
    sveglia = () => { clearTimeout(t); sveglia = null; ok(coda); };
  });
  // Per dire le cose come si vedono: quello che si legge davvero sul pulsante (il nome dichiarato a volte e' in un'altra lingua, o non si vede), e che cosa va in un campo.
  const corta = (s) => String(s || "").replace(/[\s\u00a0\u200b\ue000-\uf8ff]+/g, " ").trim().slice(0, 60);
  const DISEGNI = /icons\b|\bicon|[-_ ]icon|symbol|awesome|glyph|mdl2|fontello|icomoon/i, UN_PUNTO = /^rect\((?:[01]px,? ?){4}\)$/;   // i caratteri fatti di disegni; un ritaglio di un punto
  // Le scritte di un pulsante nell'ordine in cui si vedono, anche quando e' un componente e le prende da fuori con uno <slot> (l'avviso dei cookie di ikea.com, 27/12/2026).
  const scritte = (el, fuori = []) => {
    const dentro = el.tagName === "SLOT" ? el.assignedNodes({ flatten: true }) : [];
    for (const n of dentro.length ? dentro : (el.shadowRoot || el).childNodes) {
      if (fuori.length > 79) break;
      if (n.nodeType === 3) fuori.push(n); else if (n.nodeType === 1 && !["STYLE", "SCRIPT", "NOSCRIPT", "TEMPLATE"].includes(n.tagName)) scritte(n, fuori);
    }
    return fuori;
  };
  const leggibile = (el) => {
    const casa = el.getBoundingClientRect(), gia = new Map(), righe = [];
    // Le scritte per chi ascolta la pagina stanno in un pezzo largo un punto, tagliato via o trasparente: loro hanno le loro misure lo stesso, quindi si guarda fino al pulsante (ikea.com, 27/12/2026).
    const nascosto = (x) => {
      if (!gia.has(x)) {
        const s = getComputedStyle(x), r = x.getBoundingClientRect();
        gia.set(x, s.opacity === "0" || s.overflowX !== "visible" && (r.width <= 2 || r.height <= 2) || s.position === "absolute" && UN_PUNTO.test(s.clip) || /^inset\((?:50|100)%/.test(s.clipPath) || x !== el && !!su_di(x) && nascosto(su_di(x)));
      }
      return gia.get(x);
    };
    let blocco = null;
    for (const n of scritte(el)) {
      if (righe.length > 11) break;
      const sua = n.data.trim() && (n.assignedSlot || n.parentElement); if (!sua) continue;
      const s = getComputedStyle(sua), suo = document.createRange(); suo.selectNodeContents(n);
      const r = suo.getBoundingClientRect();
      if (r.width <= 2 || r.height <= 2 || s.visibility === "hidden" || Math.abs(r.left - casa.left) > 2500 || Math.abs(r.top - casa.top) > 4000 || DISEGNI.test(s.fontFamily.split(",")[0]) || nascosto(sua)) continue;
      let b = sua; while (b !== el && su_di(b) && /^(?:inline|contents)/.test(getComputedStyle(b).display)) b = su_di(b);
      if (b !== blocco) { blocco = b; righe.push({ t: "", grande: 0 }); }
      const q = righe[righe.length - 1]; q.t += (r.top >= q.sotto - 3 || r.left > q.destra + 2 ? " " : "") + n.data; q.sotto = r.bottom; q.destra = r.right; q.grande = Math.max(q.grande, parseFloat(s.fontSize) * (+s.fontWeight >= 600 ? 1.12 : 1));
    }
    const tutte = righe.map((x) => ({ ...x, t: corta(x.t) })).filter((x) => x.t), intera = corta(tutte.map((x) => x.t).join(" "));
    // Una scheda intera (titolo, due righe di spiegazione, la data) si chiama come la sua riga piu' grande.
    // Anche «Ciao, accedi» e sotto, piu' grande, «Account e liste»: si dice quella che salta all'occhio.
    const grandi = tutte.map((x) => x.grande), nomi = tutte.length > 1 && (intera.length > 42 || intera.length > 20 && Math.max(...grandi) >= 1.15 * Math.min(...grandi)) ? tutte.filter((x) => /\p{L}{3}/u.test(x.t)).sort((a, c) => c.grande - a.grande) : [];
    return nomi.length ? nomi[0].t : intera;
  };
  // Il titolo grande della pagina: dice dove si e' meglio di quello della scheda («IKEA»).
  const capo = () => {
    for (const quali of ["h1,[role=heading][aria-level='1']", "h2"]) for (const x of [...document.querySelectorAll(quali)].slice(0, 8)) {
      const r = x.getBoundingClientRect(), t = r.width > 2 && r.height > 2 && r.bottom > 0 && r.top < innerHeight && J.bersaglio(x) ? leggibile(x) : "";
      if (t.length > 2) return t;
    }
    return "";
  };
  // Le scritte grandi che si vedono adesso: «Traduci file con un account gratuito» dice che cosa serve meglio dei nomi dei pulsanti (deepl.com, 27/12/2026).
  const titoli = () => {
    const out = [];
    for (const x of [...document.querySelectorAll("h1,h2,h3,h4,[role=heading]")].slice(0, 60)) {
      const r = x.getBoundingClientRect(); if (r.width < 3 || r.height < 3 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth || x.closest("nav,header,footer") || !J.bersaglio(x)) continue;
      const t = corta(x.innerText || ""); if (t.length > 3 && !out.includes(t)) out.push(t.slice(0, 90)); if (out.length > 4) break;
    }
    return out;
  };
  // Un cassetto scivolato fuori dallo schermo, di lato: ha le sue misure, e non ci si arriva nemmeno scorrendo (lidl.it, 27/12/2026). Lo stesso per il pulsante in fondo a una
  // barra ferma piu' larga della finestra: se ne vede un pezzetto, e basta (ryanair.com).
  const lontana = (el) => {
    const r = el.getBoundingClientRect(), mezzo = r.left + r.width / 2;
    if (mezzo > 1 && mezzo < LARGO() - 1) return false;
    for (let e = el; e && e !== document.body && e !== document.documentElement; e = su_di(e)) {
      if (e.nodeType !== 1) continue;
      const s = getComputedStyle(e);
      if (e !== el && /auto|scroll/.test(s.overflowX) && e.scrollWidth > e.clientWidth + 4) return false;
      if (s.position === "fixed") return true;
    }
    const [da, a] = J.diLato() || [0, LARGO()];   // scritta da destra a sinistra, una pagina larga va avanti verso sinistra
    return r.right + scrollX <= da + 1 || r.left + scrollX >= Math.max(a, LARGO()) - 1;
  };
  // Si accende e si spegne, e non ha una spunta: lo dice lui, o si chiama cosi' nel codice del sito.
  const interruttore = (el) => el.getAttribute("role") === "switch" || el.type === "checkbox" && (el.hasAttribute("switch") || /(?:^|[-_ ])(?:switch|toggle|slider)(?:$|[-_ ])/i.test([el, el.parentElement, el.nextElementSibling].map((e) => e && e.getAttribute("class") || "").join(" ")));
  // Un pulsante che compare solo usando la tastiera: col mouse ci si passa attraverso, e non c'e' disegnato niente (apple.com, 27/12/2026).
  const invisibile = (el) => {
    if (leggibile(el) || getComputedStyle(el).pointerEvents !== "none") return false;
    const s = getComputedStyle(el), b = J.bersaglio(el);
    if (b !== el || s.backgroundImage !== "none" || !/^rgba\(.*, 0\)$|^transparent$/.test(s.backgroundColor) || parseFloat(s.borderTopWidth) > 0) return false;
    return ![...el.querySelectorAll("*")].some((x) => x.matches("svg,img,canvas,i,span,div") && x.checkVisibility && x.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && x.getBoundingClientRect().width > 1);
  };
  const dettagli = (quali) => {
    const fuori = {};
    for (const i of quali) {
      const el = J.vivo(i); if (!el) continue;
      const bottone = el.tagName === "INPUT" && ["button", "submit", "reset"].includes(el.type), campo = !bottone && (["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName) || el.isContentEditable);
      const a = campo && String(el.getAttribute("autocomplete") || "").trim().split(/\s+/).pop();
      fuori[i] = { ...(J.schiacciata(el) || lontana(el) || invisibile(el) ? { chiusa: 1 } : {}), l: bottone ? corta(el.value) : campo ? corta([...(el.labels || [])].map(leggibile).join(" ")) || corta(el.placeholder) : leggibile(el), ...(campo ? { ty: el.type || "" } : {}),
        ...(campo && el.placeholder && !(el.labels || []).length && !el.getAttribute("aria-label") && !el.getAttribute("aria-labelledby") ? { es: 1, sopra: corta(J.accanto(el, 7)).slice(0, 80) } : {}),   // si chiama solo come l'esempio che ha dentro
        ...(a && !["on", "off"].includes(a) ? { a: a.slice(0, 40) } : {}), ...(interruttore(el) ? { leva: 1 } : {}) };
      const b = !campo && !fuori[i].l && J.bersaglio(el), r = b && unRettangolo(b); if (r && r.w > 70 && r.h > 70) fuori[i].im = 1;   // senza scritte, e grande: non e' un'icona
    }
    return fuori;
  };
  // Mentre Jack fotografa la pagina per se', la guida non c'e'.
  const zitta = (si) => { if (ospite) ospite.style.setProperty("visibility", si ? "hidden" : "visible", "important"); return !!ospite; };
  const scoperta = () => { if (g) { g.detta = false; g.coperta = 0; } return !!g; };   // quello che la copriva se n'e' andato
  const sorda = (si) => { non_sente = !!si; return true; };   // mentre chiude un riquadro Jack: quel clic non e' dell'utente
  return { mostra, sento, posto, segui, richiamo, trova, attesa, aspetta, togli, zitta, scoperta, dettagli, capo, titoli, sorda, conFile, stampava: () => stampa };
})""".replace("@VIVA@", str(VIVA))
_NOME = f"globalThis.__jackGuida{zlib.crc32(_GUIDA_JS.encode()):x}"   # cambia col codice: una pagina aperta da prima non tiene quello vecchio


def chiama(che: str, *argomenti) -> str:
    """Una funzione della guida da eseguire nella pagina, accanto a quelle di pc_pagina."""
    return (f"/*jack:guida_{che}*/(() => {{ const J = {pc_pagina.IN_PAGINA}; const G = {_NOME} || ({_NOME} = {_GUIDA_JS}(J)); "
            f"return G.{che}({', '.join(json.dumps(a, ensure_ascii=False) for a in argomenti)}); }})()")


# ------------------------------------------------------------------ che cosa si puo' fare con ogni cosa

_CHE_SI_FA = {"campo di testo": "scrivi", "area di testo": "scrivi", "menu a tendina": "scegli", "cursore": "scegli", "casella": "spunta", "scelta": "spunta", "campo file": "file"}
_FAI = ("clicca", "doppio", "destro", "scrivi", "scegli", "spunta", "file", "passa", "guarda", "tu")


def che_si_fa(e: dict, chiesto: str) -> str:
    """Il gesto giusto per quella cosa: «clicca» su un campo vuol dire scriverci, «scrivi» su un pulsante vuol dire premerlo."""
    suo = _CHE_SI_FA.get(str(e.get("t")), "clicca")
    if chiesto in ("guarda", "tu", "passa", "doppio", "destro"):
        return chiesto
    if suo == "scegli" and not e.get("o") and e.get("t") == "menu a tendina":   # una tendina disegnata dal sito: si apre con un clic, e le voci compaiono dopo
        return "scrivi" if chiesto == "scrivi" else "clicca"
    if suo == "scrivi" and chiesto == "clicca" and e.get("t") == "area di testo":
        return "clicca"
    return suo


# ------------------------------------------------------------------ la pagina, per chi sceglie il passo

def _senza_valori(e: dict) -> dict:
    """Quello che l'utente ha scritto in un campo non serve a dirgli dove cliccare: resta sul suo PC."""
    if not (e.get("v") or e.get("pieno")) or e.get("t") not in ("campo di testo", "area di testo"):
        return e
    return {**e, "v": "", "s": ", ".join(x for x in (e.get("s"), "gia' riempito") if x)}


_COOKIE = re.compile(rf"(?i){avvisi.PARLA_DI_COOKIE}")
# Una pagina «Crea la tua chiave» la chiave la mostra: per scegliere il passo dopo non serve, e non deve uscire dal PC. (Quelle note le toglie gia' pc_browser.)
_LUNGA = re.compile(r"(?<![\w@.-])[\w-]{20,}(?![\w@-])")
_CIFRE_DI_CARTA = re.compile(r"(?<![\w.-])\d{4}([ -]?)(?:\d{4}\1\d{4}\1\d{1,7}|\d{6}\1\d{5})(?![\w-])")
_CODICE_CORTO = re.compile(r"(?i)\b((?:codice(?: (?:di (?:verifica|sicurezza|accesso|conferma)|otp|monouso|temporaneo|sms))?|otp|(?:verification|security|one-time) code|passcode|pin)\b(?: e'| è| is)?\W{1,4})\d{4,8}(?!\w)")
_UN_LINK = re.compile(r"https?://[^\s«»\"<>]+")
CODICE = "(un codice lungo)"
COPERTO = re.compile(r"\((?:un codice lungo|una carta|nascosto)\)")   # il server quel nome non l'ha visto intero


def _e_un_codice(parola: str) -> bool:
    """«come-cambiare-la-password-2024» e' fatta di parole, «a8f5f167-44f4964e6c99» no."""
    if not re.search(r"\d", parola):
        return sum(a.islower() and b.isupper() for a, b in zip(parola, parola[1:])) > 4   # «kQwZpLrXvBnTmYsDaGh»
    return parola.isdigit() or any(len(p) > 7 and re.search(r"\d", p) and re.search(r"[A-Za-z]", p) for p in re.split(r"[-_]+", parola))


def _e_una_carta(cifre: str) -> bool:
    cifre = re.sub(r"\D", "", cifre)
    return sum(sum(divmod(int(c) * (1 + i % 2), 10)) for i, c in enumerate(reversed(cifre))) % 10 == 0


def _senza_codici(testo: str) -> str:
    testo = _LUNGA.sub(lambda x: CODICE if _e_un_codice(x[0]) else x[0], testo)
    return _CODICE_CORTO.sub(r"\1(nascosto)", _CIFRE_DI_CARTA.sub(lambda x: "(una carta)" if _e_una_carta(x[0]) else x[0], testo))


def _indirizzo(url) -> str:
    """L'indirizzo senza quello che viene dopo «?»: li' un sito ci mette anche codici di accesso. Resta la parte dopo «#» quando e' una pagina («#/impostazioni»)."""
    pezzi = urlsplit(str(url or "")[:2000])
    dopo = "#" + pezzi.fragment.split("?")[0] if pezzi.fragment.startswith(("/", "!/")) else ""
    return _senza_codici(f"{pezzi.scheme}://{pezzi.hostname or ''}{pezzi.path}{dopo}" if pezzi.hostname else str(url or "").split("?")[0].split("#")[0])[:200]


def _senza_chiavi(testo: str) -> str:
    """Una scritta della pagina come puo' uscire dal PC: senza chiavi, carte e codici, e degli indirizzi solo dove portano."""
    return _senza_codici(_UN_LINK.sub(lambda x: _indirizzo(x[0]), testo))


def _senza_segreti(x):
    """Tutto quello che il PC risponde al server passa di qui, qualunque cosa sia: i nomi, i titoli, gli avvisi, che cosa e' cambiato."""
    return _senza_chiavi(x) if isinstance(x, str) else {k: _senza_segreti(v) for k, v in x.items()} if isinstance(x, dict) else [_senza_segreti(v) for v in x] if isinstance(x, (list, tuple)) else x


_TARGHETTA = re.compile(r"(?i)scaric|download|disponibile|available|get it|app ?store|google play|microsoft store")


def _targhetta(e: dict) -> bool:
    """«Scaricalo da Microsoft Store» e' un'immagine larga con la scritta dentro: «Clicca l'icona per scaricare» non le somiglia."""
    return float(e.get("w") or 0) >= max(90, 2.2 * float(e.get("h") or 0)) and bool(_TARGHETTA.search(str(e.get("n") or "")))


def _come_si_vede(b, m: dict, scelti: list[dict]) -> dict[int, dict | None]:
    """Di ogni cosa: la scritta che si legge davvero, se e' diversa dal nome («Open user menu» sta scritto nel codice, sullo schermo c'e' una faccina), e che cosa va in un campo."""
    gruppi: dict = {}
    for e in scelti:
        d = e.get("dove") or {}
        gruppi.setdefault((d.get("sessione"), d.get("id")) if d else None, []).append(e)
    fuori = {}
    for dove, sue in list(gruppi.items())[:4]:
        try:
            q = next((r for r in b._riquadri(m) if (r["sessione"], r["id"]) == dove), None) if dove else None
            visti = b._js(m, chiama("dettagli", [e["i"] for e in sue]), 6, q) if q or not dove else {}
        except b.Domanda:
            raise
        except b.ErroreBrowser:
            continue
        for e in sue:
            d = (visti or {}).get(str(e["i"]))
            if not isinstance(d, dict):
                continue
            if d.get("chiusa"):   # sta in una tendina schiacciata a zero: ha le sue misure, ma non la vede nessuno
                fuori[id(e)] = None
                continue
            e.update({k: str(d[k]) for k in ("l", "a", "ty") if d.get(k)})   # restano anche qui: un attimo prima di «Fallo tu» si riguarda che cosa fa quel pulsante
            letta, detto = _liscio(d.get("l")), _liscio(e.get("n"))
            fuori[id(e)] = {**({} if letta == detto or len(letta) > 55 and detto.startswith(letta) else {"l": d["l"]} if letta else {} if e.get("t") in _CHE_SI_FA or _targhetta(e) else {"icona": True, **({"im": True} if d.get("im") else {})}),
                            **{k: str(d[k]) for k in ("a", "ty", "sopra") if d.get(k)}, **({"es": True} if d.get("es") else {}), **({"leva": True} if d.get("leva") else {})}
    return fuori


def _pagina_di(va) -> str:
    return str(va or "").split("#")[0].rstrip("/")


def _da_dove_si_passa(m: dict, dati: dict, scelti: list[dict]) -> tuple[set[int], dict[str, int]]:
    """(i link che riportano a una pagina da cui la guida e' gia' passata, dove porta ogni link che si vede: indirizzo -> elemento). Chi torna indietro da solo accorcia la strada: da li'
    lo stesso link va bene di nuovo. Dopo un accesso, o venendo da un altro sito (lo SPID, Google), si ricomincia: il pulsante di prima adesso puo' essere quello giusto."""
    qui, strada = _pagina_di(dati.get("url")), m.setdefault("passate", [])
    if strada and rischi.casa(strada[-1]) != rischi.casa(qui) or any(e.get("p") for e in dati.get("elementi") or []):
        strada.clear()
    if qui in strada:
        del strada[strada.index(qui) + 1:]
    elif qui:
        strada.append(qui)
        del strada[:-40]
    prima, tutte = set(strada) - {qui}, dati.get("elementi") or []
    porta = {}
    for e in sorted(scelti, key=lambda e: not e.get("vista")):
        if re.match(r"https?://", str(e.get("va") or "")) and not e.get("qui") and not e.get("dove") and not e.get("sotto"):
            porta.setdefault(str(e["va"]), e.get("i"))
    return {e.get("i") for e in tutte if e.get("va") and not e.get("dove") and _pagina_di(e["va"]) in prima}, porta


def _vicine_e_lontane(dati: dict, nuovi: set | None, premuta=None) -> tuple[list[dict], int, list[dict]]:
    """Quelle attorno a dove sta guardando, e in cima alla pagina; quante ne restano fuori; e i pulsanti e i link lontani, che si cercano solo per nome. premuta: l'ultima che ha premuto c'e'
    sempre, perche' un menu da trecento voci si richiude da li'."""
    tutte, alto, scorso = dati.get("elementi") or [], float(dati.get("H") or 0) or 1, float(dati.get("y") or 0)

    def y(e: dict) -> float:   # di un foglio lungo cento schermi conta il pezzo piu' vicino, non il centro
        centro, mezza = float(e.get("y") or 0), float(e.get("h") or 0) / 2
        return centro if mezza * 2 <= alto else min(max(alto / 2, centro - mezza), centro + mezza)
    vicine = [e for e in tutte if e.get("d") or e.get("vista") or e.get("dove") or -alto < y(e) < 3 * alto or y(e) + scorso < alto]
    si_legge = {(e.get("t"), _liscio(e.get("n")), e.get("va")): y(e) for e in vicine if e.get("letta")}   # la figura e sotto «Cittadini», con lo stesso indirizzo: si indica quella che si puo' nominare
    vicine = [e for e in vicine if e.get("letta") is not False or abs(si_legge.get((e.get("t"), _liscio(e.get("n")), e.get("va")), 9e9) - y(e)) > .8 * alto]
    scelti, altri = pc_pagina.ordina(vicine, nuovi, MASSIMO_VOCI)
    if (sua := next((e for e in vicine if premuta is not None and e.get("i") == premuta and not e.get("dove") and not e.get("sotto")), None)) and sua not in scelti:
        scelti[-1] = sua
    presi, gia, lontane = {id(e) for e in scelti}, {(e.get("t"), _liscio(e.get("n")), e.get("va") or "", e.get("g") or "") for e in scelti}, []
    for e in sorted(tutte, key=lambda e: abs(y(e))):
        chi = (e.get("t"), _liscio(e.get("n")), e.get("va") or "", e.get("g") or "")   # «Elimina» di cento righe sono cento cose diverse
        if id(e) in presi or e.get("sotto") or e.get("t") not in _LONTANE or not 2 <= len(chi[1]) <= 60 or chi in gia:
            continue
        gia.add(chi)
        lontane.append(e)
        if len(lontane) >= LONTANE:
            break
    return scelti, altri, lontane


def pagina(b, m: dict, parole=(), nuovi: set | None = None, dati: dict | None = None, col_testo: bool = True, voci_utili=()) -> dict:
    """Che cosa c'e' nella pagina adesso: le cose da toccare, numerate, e le righe di testo che servono (solo se chi sceglie il passo le chiede)."""
    dati = _non_vuota(b, m, dati or b._leggi_pagina(m))
    m["vista"] = dati
    scelti, altri, lontane = _vicine_e_lontane(dati, nuovi, m.get("premuta"))
    visti = _come_si_vede(b, m, [*scelti, *lontane])
    scelti, lontane = ([e for e in x if visti.get(id(e), {}) is not None] for x in (scelti, lontane))
    stata, porta = _da_dove_si_passa(m, dati, scelti)
    m["elementi"] = [*scelti, *lontane]
    numeri, quanto = b._numera(m, dati, [*scelti, *lontane]), pc_pagina.quanto_dire(scelti)
    righe, voci, alto, largo = [], {}, float(dati.get("H") or 0) or 1, float(dati.get("W") or 0) or 1
    stato = lambda e: {"stata": True} if e.get("i") in stata and not e.get("dove") else {}  # noqa: E731
    numero = {e.get("i"): n for n, e in zip(numeri, scelti) if not e.get("dove")}
    pari = lambda e: {"pari": n} if e.get("va") and not e.get("dove") and (n := numero.get(porta.get(str(e["va"])))) else {}  # noqa: E731
    sotto = lambda e: {"g": e["g"]} if e.get("g") else {"sez": str(e["sez"])} if e.get("sez") else {}  # noqa: E731
    di_chi = lambda e: {**({"casa": c} if e.get("dove") and (c := rischi.di_un_altro(e["dove"].get("url"), dati.get("url"))) else {}), **({"verso": c} if (c := rischi.di_un_altro(e.get("va"), dati.get("url"))) else {})}  # noqa: E731 - il sito del riquadro in cui sta un campo, e quello dove porta un link, se non sono quello della pagina
    laggiu = {str(n): {"t": e.get("t"), "n": str(e.get("n") or "")[:90], "s": _senza_valori(e).get("s") or "", **sotto(e), **di_chi(e), **({"qui": True} if e.get("qui") else {}), **({"d": True} if e.get("d") else {}), **stato(e), **pari(e), **_programma(e, str(dati.get("url") or "")), **visti.get(id(e), {}), "dove": _da_che_parte(e, alto, largo)}
              for n, e in zip(numeri[len(scelti):], lontane)}
    for n, e in zip(numeri, scelti):
        righe.append(pc_pagina.riga(n, _senza_valori(e), bool(nuovi) and pc_pagina.firma(e) in nuovi, quanto))
        voci[str(n)] = {"t": e.get("t"), "n": str(e.get("n") or "")[:90], "s": _senza_valori(e).get("s") or "", **sotto(e), **di_chi(e), **({"p": True} if e.get("p") else {}), **({"sotto": True} if e.get("sotto") else {}), **({"d": True} if e.get("d") else {}), **({"qui": True} if e.get("qui") else {}),
                        **({"robot": True} if e.get("dove") and b._ROBOT.search(str(e["dove"].get("url") or "")) else {}),
                        **stato(e), **_programma(e, str(dati.get("url") or "")), **({"o": e["o"][:40]} if e.get("o") else {}), **({"v": str(e["v"])[:60]} if e.get("v") and e.get("t") == "menu a tendina" else {}), **visti.get(id(e), {}), "dove": _da_che_parte(e, alto, largo)}
    if len(tutti_qui := [v for v in voci.values() if "sei qui" in v["s"]]) > 3:   # detto di tutti non dice niente (le lingue di duolingo.com, 27/12/2026)
        for v in tutti_qui:
            v["s"] = ", ".join(x for x in v["s"].split(", ") if x != "sei qui")
    try:
        testo = pc_pagina.estratto(b._testo_pagina(m), dati.get("elementi") or [], parole or (), TESTO) if col_testo else ""
        if not testo and len(voci) <= 6:   # quasi vuota: e' un avviso («La pagina è stata bloccata»), e quello che c'e' scritto dice perche'
            testo = str(b._testo_pagina(m) or "").strip()[:600]
        capo, titoli = str(b._js(m, chiama("capo"), 6) or ""), b._js(m, chiama("titoli"), 6) or []
        lingua = str(b._js(m, "/*jack:lingua*/(document.documentElement.lang || '')", 6) or "")[:12]
        chiuse = b._js(m, pc_pagina.chiama("chiusi", {"parole": [str(p)[:30] for p in voci_utili or ()][:60]}), 8) or []
        robot = str(b._js(m, pc_pagina.chiama("testo"), 6, dati["robot"]) or "") if dati.get("robot") else ""
    except b.Domanda:
        raise
    except b.ErroreBrowser:
        testo, capo, titoli, chiuse, robot, lingua = "", "", [], [], "", ""
    dati["capo"] = capo
    quale = {e.get("i"): n for n, e in zip(numeri, m["elementi"]) if not e.get("dove")}
    davanti = " ".join([str(dati.get("davanti") or ""), *(str(e.get("n") or "") for e in dati.get("elementi") or [] if e.get("d"))]) if dati.get("davanti") else ""
    return {"titolo": str(dati.get("titolo") or "")[:120], "capo": capo, "lingua": lingua, "titoli": [str(t)[:90] for t in titoli[:5]], "url": _indirizzo(dati.get("url")), "davanti": dati.get("davanti") or "", "davanti_dice": dati.get("davanti_dice") or "", "avvisi": dati.get("avvisi") or [], "verifica": int(dati.get("verifica") or 0),
            "carta": rischi.alla_carta(dati), "trappola": bool(dati.get("trappola")), "coperte": sum(1 for e in dati.get("elementi") or [] if e.get("sotto")), "chiuse": [[str(nome)[:60], quale[i], *([_indirizzo(porta)] if porta and "?" not in porta else [])] for nome, i, porta in chiuse if i in quale],   # le voci dei menu chiusi, il numero del pulsante che li apre, e la pagina dove portano
            "robot": bool(dati.get("robot")), "robot_dice": " ".join(re.sub(r"(?<=[^\W_])[ \t]*\n\s*", ". ", robot.strip()[:900]).split())[:200], "cookie": bool(davanti and _COOKIE.search(davanti)), "pc": _computer(),
            "elenco": "\n".join(righe), "altri": altri, "voci": voci, "lontane": laggiu, "testo": testo, "tela": bool(dati.get("tela")), "pdf": bool(dati.get("pdf"))}


def _che_copre(m: dict, vista: dict, che: dict) -> None:
    """Segna quali cose stanno nel riquadro che copre: e' li' dentro il pulsante per toglierlo. Su python.org «Close» in cima alla pagina e' un'altra cosa (27/12/2026)."""
    for n, e in zip([*vista["voci"], *vista["lontane"]], m["elementi"]):
        if e.get("i") in che["quali"] and not e.get("dove"):
            (vista["voci"].get(n) or vista["lontane"][n])["d"] = True
            vista["davanti"] = vista["davanti"] or che["da"]


_PROGRAMMA = re.compile(r"\.(exe|msi|msix|msixbundle|appx|appxbundle|appinstaller|dmg|pkg|deb|rpm|appimage|apk)$", re.I)


def _programma(e: dict, qui: str = "") -> dict:
    """Quel link scarica subito un programma: di che tipo e'. Dell'indirizzo esce solo questo. qui: la pagina stessa si chiama «vlc.exe» (videolan.org), e un link che ci resta non scarica niente."""
    va = str(e.get("va") or "").split("#")[0]
    m = _PROGRAMMA.search(va.split("?")[0]) if va and not e.get("qui") and va != qui.split("#")[0] else None
    return {"file": m[1].lower()} if m else {}


# «Il download dovrebbe iniziare automaticamente», «Downloading VLC…», «Thank you for downloading»: il file arriva da solo, qualche secondo dopo che la pagina si e' aperta (firefox.com, 27/12/2026).
# Non basta che ci siano le due parole: «Download the app and start chatting», «Il download partira' quando premi «Scarica»» non lo dicono (27/12/2026).
_IL_DOWNLOAD = r"(?:(?:il|lo|la|your|the|this|votre|le|ihr|der|tu|su|seu|o) )?(?:tuo )?(?:download|scaricamento|telechargement|descarga|file)"
_DA_SOLO = r"(?:automatic\w*|automatisch|automatiquement|da sol[oa]|da se|a breve|fra|tra|entro|subito|adesso|in (?:pochi|qualche|\d+|a few|few|a moment|just|kurze|breve|unos|quelques)|shortly|soon|momentarily|immediately|now|en breve|sous peu|dans|em breve|any (?:second|moment)|within)"
_LO_DICE = re.compile(rf"\b{_IL_DOWNLOAD} (?:(?:dovrebbe|should|sta per|is about to|va|devrait|wird|debe|deberia|deve) (?:\w+ )?(?:inizi\w+|part\w+|comincia\w*|avvia\w*|start|begin|commence\w*|demarr\w*|gestartet|beginnen|starten|comenzar|empezar|iniciar|comecar)"
                      rf"|(?:is|sta) (?:now )?(?:starting|beginning|on its way|in progress|partendo|iniziando)|si sta (?:ora )?scaricando|(?:has|ha) (?:now )?(?:started|begun|comenzado|empezado)|e (?:gia )?(?:iniziato|partito|cominciato|in corso)|a commence|hat begonnen|comecou"
                      rf"|(?:will|shall)(?: now)? (?:start|begin|be ready|commence|launch)\b(?=[^.!?\n]{{0,24}}\b{_DA_SOLO}\b|\W*$)|(?:partira|iniziera|comincera|si avviera|parte|inizia|commencera|debutera|demarrera|beginnt|startet|comenzara|empezara|iniciara|comecara)\b(?=[^.!?\n]{{0,24}}\b{_DA_SOLO}\b))", re.I)
_SE_NON_PARTE = re.compile(r"\bse (?:il|lo) (?:tuo )?(?:download|scaricamento) non (?:parte|inizia|comincia|si avvia|dovesse|e (?:partito|iniziato))|\bif (?:your|the) download (?:does|did|has|is)(?: not|n.?t) (?:start|begin|begun|automatically|working)|\b(?:grazie per (?:aver scaricato|il download)|thank(?:s| you) for downloading)\b|"
                           r"^(?:download|scaricamento) in corso\b|^downloading (?!and\b|the\b)(?:\S+ ){0,4}\S*(?:\.{3}|…)$", re.I)
_PRIMA_TOCCA_A_LUI = re.compile(r"\b(?:clic\w*|click\w*|prem\w*|press\w*|tocc\w*|tap|hit|accett\w*|accept\w*|agree\w*|scegli\w*|selezion\w*|choos\w*|select\w*|once|after|when|before|until|prima|dopo|quando|appena|finche|una volta)\b", re.I)


def _senza_accenti(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def parte_da_se(testo: str) -> bool:
    """La pagina scrive che il file arriva senza premere niente?"""
    for frase in re.split(r"(?<=[^.])[.!?](?=\s|$)|\n+", _senza_accenti(testo).replace("…", "...").replace("\u2019", "'")):
        frase = " ".join(frase.split())
        if _SE_NON_PARTE.search(frase + "..." if re.match(r"(?i)downloading \S.*\.\.$", frase) else frase):
            return True
        if (m := _LO_DICE.search(frase)) and not _PRIMA_TOCCA_A_LUI.search(frase[:m.start()]) and not re.search(r"(?i)\b(?:quando|dopo|una volta|appena|once|after|when|as soon as|if you)\b", frase[m.end():]):
            return True
    return False


def _parte_da_se(b, m: dict, dati: dict) -> bool:
    try:
        return parte_da_se(f"{dati.get('titolo') or ''}\n{b._testo_pagina(m)[:5000]}")
    except b.ErroreBrowser:
        return False


def _computer() -> list[str]:
    """Per scegliere il programma giusto da scaricare: «windows», «mac» o «linux», e se e' un ARM."""
    return ["windows" if sys.platform == "win32" else "mac" if sys.platform == "darwin" else "linux", "arm" if re.match(r"arm|aarch", platform.machine(), re.I) else ""]


def _non_vuota(b, m: dict, dati: dict, secondi: float = 6.0) -> dict:
    """Una pagina appena aperta a volte e' ancora bianca: si aspetta che ci sia qualcosa da toccare (l'accesso di ikea.com, 27/12/2026). Lo stesso se un velo copre tutto e non dice niente:
    il sito sta ancora caricando (gruppohera.it, 27/12/2026). Se resta li', non si finge che la pagina sia vuota: si guarda sotto."""
    fine, velata = time.time() + secondi, lambda x: (visti := [e for e in x.get("elementi") or [] if e.get("vista")]) and all(e.get("sotto") for e in visti) and not any(e.get("d") for e in x["elementi"]) and not x.get("verifica")
    while (velata(dati) and m.get("velo") != dati.get("url") if dati.get("elementi") else not (dati.get("tela") or dati.get("pdf") or dati.get("verifica"))) and time.time() < fine and b._viva(m):
        if cornice.fermato():
            raise b.Fermato()
        time.sleep(0.3)
        try:
            dati = b._leggi_pagina(m)
        except b.Domanda:
            raise
        except b.ErroreBrowser:   # sta cambiando pagina proprio adesso
            continue
    if velata(dati):
        m["velo"] = dati.get("url")   # aspettato una volta: non sei secondi a ogni occhiata
        if not dati.get("davanti"):
            for e in dati["elementi"]:
                e.pop("sotto", None)
    return dati


def _sgombra(b, m: dict, a: dict, dati: dict | None = None) -> str:
    """I riquadri che un sito mette davanti senza che c'entrino (newsletter, sconti, «scarica l'app»): li chiude Jack, come l'avviso dei cookie. Solo se il server ha detto che cosa vuole
    l'utente («parole_utili»), e mai se intanto ha scritto qualcosa: se quel pulsante portasse altrove, tornando indietro lo perderebbe. Ritorna che cosa ha chiuso."""
    if a.get("parole_utili") is None:
        return ""
    dati = dati or b._leggi_pagina(m)
    if any(e.get("t") in ("campo di testo", "area di testo") and e.get("v") and not e.get("d") for e in dati.get("elementi") or []) or dati.get("davanti") and dati["davanti"] == m.get("sua_finestra"):
        return ""
    return b._via_il_riquadro(m, dati, a["parole_utili"])[1]


def _da_che_parte(e: dict, alto: float, largo: float) -> str:
    """«in alto a destra»: com'e' che una persona lo cercherebbe con gli occhi. "" = in mezzo, o piu' giu' nella pagina."""
    if not e.get("vista"):
        return "più giù" if float(e.get("y") or 0) > alto else "più su" if float(e.get("y") or 0) < 0 else ""
    x, y = float(e.get("x") or 0) / largo, float(e.get("y") or 0) / alto
    su, lato = "in alto" if y < .2 else "in basso" if y > .82 else "", "a sinistra" if x < .25 else "a destra" if x > .75 else ""
    return f"{su} {lato}".strip() if su or lato else ""


# ------------------------------------------------------------------ un passo

class _Scaduta(Exception):
    pass


def _rispondendo(b, m: dict, fine: float) -> None:
    """La pagina ha aperto una finestrella OK / Annulla: in una guida e' dell'utente. Finche' non risponde non si puo' chiedere niente alla pagina."""
    pag = b._STATO["cdp"].pagina(m["sessione"])
    while pag["domanda"]:
        if cornice.fermato():
            raise b.Fermato()
        if time.time() > fine:
            raise _Scaduta()
        if not b._viva(m):
            return
        time.sleep(0.15)


def _con_pazienza(b, m: dict, cosa, fine: float):
    """Fa una cosa nella pagina; se intanto si apre una finestrella aspetta che l'utente risponda, e la rifa'."""
    while True:
        try:
            return cosa()
        except b.Domanda:
            _rispondendo(b, m, fine)


def _il_riquadro(b, m: dict, dove: dict) -> dict | None:
    """Il riquadro (iframe) di quell'elemento, col suo posto di adesso; e nella pagina principale si segna qual e', cosi' il disegno lo segue."""
    qui = next((r for r in b._riquadri(m) if (r["sessione"], r["id"]) == (dove["sessione"], dove["id"])), None)
    if not qui:
        return None
    fuori = qui
    while fuori.get("padre") and fuori["padre"].get("padre"):
        fuori = fuori["padre"]
    try:
        nodo = b._cdp("DOM.getFrameOwner", {"frameId": fuori["id"]}, m["sessione"], 5).get("backendNodeId")
        mondo = b._mondo(m, m["sessione"], m["quadro"])
        chi = b._cdp("DOM.resolveNode", {"backendNodeId": nodo, **({"executionContextId": mondo} if mondo else {})}, m["sessione"], 5)["object"]["objectId"]
        b._cdp("Runtime.callFunctionOn", {"objectId": chi, "functionDeclaration": "function() { globalThis.__jackQuadro = this; }"}, m["sessione"], 5)
    except b.Domanda:
        raise
    except (b.ErroreBrowser, KeyError):
        return None
    return {**qui, "dx": qui["x"] - fuori["x"], "dy": qui["y"] - fuori["y"]}


def _spostato(r: dict | None, q: dict) -> dict | None:
    return {"x": r["x"] + q["dx"], "y": r["y"] + q["dy"], "w": r["w"], "h": r["h"]} if r else None


_DA_DIRE = ("i", "n", "t", "g", "fai", "togli", "testo", "perche", "valore", "invio", "passo", "tappa", "grande", "incolla", "copia", "apre", "fallo", "avanti", "cursore", "tinta", "parole")


def _trovati(b, m: dict, a: dict) -> list[dict]:
    """Le cose da indicare, dai numeri dell'elenco: quasi sempre una."""
    if a.get("_e"):
        return [a["_e"]]
    numeri = a.get("numeri") or ([a["numero"]] if a.get("numero") else [])
    if len(numeri) > 1:
        return [e for n in numeri[:300] if (e := b._mostrati(m).get(int(n)))]
    if not numeri and not a.get("nome"):
        return []
    return [b._quale(m, {"numero": numeri[0] if numeri else None, "nome": None if numeri and COPERTO.search(str(a.get("nome"))) else a.get("nome")})]


def _anche_senza_numeri(m: dict, e: dict) -> bool:
    """«Vaso verde · Scade tra 00:59:41» cambia ogni secondo, e tolti i numeri e' ancora l'unica riga cosi'. Di «Ordine 4037» e «Ordine 4038» resta solo «Ordine»: li' i numeri contano."""
    senza = lambda x: re.sub(r"-?\d+", "", str(x or "")).strip()  # noqa: E731
    mia = senza(e.get("g"))
    return bool(re.search(r"\d", str(e.get("g"))) and re.search(r"[^\W\d_]{3}", mia)) and sum(x.get("t") == e.get("t") and x.get("n") == e.get("n") and senza(x.get("g")) == mia for x in (m.get("vista") or {}).get("elementi") or []) == 1


def _prepara(b, m: dict, a: dict) -> tuple[dict, dict | None]:
    """Che cosa disegnare, e in quale riquadro sta (None = nella pagina)."""
    els, o = _trovati(b, m, a), {"tinta": _tinta(), **{k: a[k] for k in _DA_DIRE if a.get(k)}}
    o["parole"] = {"chiudi": "Chiudi", "sopra": "↑", "sotto": "↓", "lato": "→", **(a.get("parole") or {})}
    o["fai"] = a.get("fai") if a.get("fai") in _FAI else "clicca"
    if not els:
        return {**o, "fai": "guarda" if o["fai"] != "tu" else "tu"}, None
    e = els[0]
    if len(els) == 1:
        o["fai"] = che_si_fa(e, o["fai"])
        if "spento" in str(e.get("s") or "").split(", ") and o["fai"] != "guarda":
            mancano = [f"«{x['n']}» ({x['s']})" for x in (m.get("vista") or {}).get("elementi") or [] if "obbligatorio" in str(x.get("s") or "") or "da correggere" in str(x.get("s") or "")][:5]
            raise b.ErroreBrowser(f"«{e.get('n')}» è spento (grigio): prima " + (f"mancano {', '.join(mancano)}." if mancano else "manca qualcos'altro nella pagina."))
    if o["fai"] == "spunta" and pc_pagina.si_o_no(o.get("valore")) is False:
        o["togli"] = True
    if e.get("p"):   # una password non si suggerisce e non la scrive Jack
        o.pop("valore", None), o.pop("fallo", None)
    if o["fai"] != "scrivi":
        o.pop("invio", None), o.pop("cursore", None)
        if o["fai"] != "scegli":
            o.pop("valore", None)
    dove = {(x.get("dove") or {}).get("id") for x in els}
    if len(dove) > 1:   # meta' in un riquadro e meta' fuori: si indica la prima
        els = els[:1]
    return {**o, "i": [x["i"] for x in els] if len(els) > 1 else e["i"], "n": e.get("n") or "", "t": e.get("t") or "", **({"g": e["g"], "gn": _anche_senza_numeri(m, e)} if e.get("g") else {})}, e.get("dove")


def _tinta() -> str:
    """Il colore che l'utente ha scelto in Jack: lo scrive la finestra (desktop/sigla.py). "" = non si sa, vale il blu."""
    from .pc_strumenti import cartella_dati
    for dati in (cartella_dati(), Path.home() / "Library" / "Application Support" / "Jack"):   # la seconda: Jack per Mac
        try:
            a = json.loads((dati / "profilo" / "aspetto.json").read_text(encoding="utf-8")).get("accento")
            if re.fullmatch(r"#[0-9a-fA-F]{6}", str(a)):
                return a
        except (OSError, ValueError, AttributeError):
            pass
    return ""


def _suo(vista: dict | None, e: dict | None) -> bool:
    """Il gesto dev'essere dell'utente: pagare, comprare, mandare, eliminare, accettare. Lo decide anche il server: qui si guarda la pagina vera, com'e' adesso."""
    e = e or {}
    che = rischi.nella_pagina(vista or {}, (e.get("n"), e.get("l")), str(e.get("t") or ""), bool(e.get("d")))
    return bool(che) and not (che == "impegna" and "spuntata" in str(e.get("s") or "").split(", "))   # togliere un consenso gia' dato no


def _davanti(b, m: dict) -> None:
    """In questa finestra adesso lavora l'utente: la pagina a grandezza vera, e davanti. (Rimpicciolita, un clic dentro un riquadro di un altro sito andava perso.)"""
    if m.get("dove"):
        b.pannello.mostra(m["target"], guida=True)
        return
    try:
        b._all_utente(m)
        b._a_misura(m)
        b._cdp("Page.bringToFront", {}, m["sessione"], 8)
    except b.Domanda:
        raise
    except b.ErroreBrowser:   # si guida lo stesso, con la finestra dov'e'
        pass


def _fai_vedere(b, m: dict, a: dict, fine: float) -> dict:
    """Disegna il passo nella pagina e ritorna quello che serve per seguirlo."""
    b._fuoco(m, False)
    o, dove = _con_pazienza(b, m, lambda: _prepara(b, m, a), fine)
    if _suo(m.get("vista"), next((x for x in m["elementi"] if x.get("i") == o.get("i")), None)):
        o.pop("fallo", None)   # «Fallo tu» li' non c'e'
    segni, dentro = _con_pazienza(b, m, lambda: b._segna(m), fine), 0
    if a.get("robot") and (suo := (m.get("vista") or {}).get("robot")) and (qui := _con_pazienza(b, m, lambda: _il_riquadro(b, m, suo), fine)):
        o["fisso"] = _spostato({"x": 0, "y": 0, "w": qui["w"], "h": qui["h"]}, qui)
    quadro = _con_pazienza(b, m, lambda: _il_riquadro(b, m, dove), fine) if dove else None
    if dove and not quadro:
        raise b.ErroreBrowser("La pagina è cambiata: quel riquadro non c'è più.")
    if quadro:
        suo = b._js(m, chiama("sento", o), 10, quadro) or {}
        if not suo.get("ok"):
            raise b.ErroreBrowser("La pagina è cambiata e quella cosa non c'è più.")
        dentro = int(suo.get("k") or 0)
        if quadro["sessione"] != m["sessione"]:   # il modulo della banca lo manda quel riquadro: per sapere se ha gia' risposto bisogna sentire anche la sua rete
            try:
                b._cdp("Network.enable", {"maxTotalBufferSize": 500_000, "maxResourceBufferSize": 100_000}, quadro["sessione"], 5)
            except b.ErroreBrowser:
                pass
        o = {**o, "fisso": _spostato(suo.get("r"), quadro) or {"x": 0, "y": 0, "w": quadro["w"], "h": quadro["h"]}}
    disegnato = _con_pazienza(b, m, lambda: b._js(m, chiama("mostra", o), 10), fine) or {}
    if not disegnato.get("ok"):
        raise b.ErroreBrowser("La pagina è cambiata e quella cosa non c'è più.")
    qui = {"a": a, "segni": segni, "quadro": quadro, "fai": o["fai"], "i": o.get("i"), "n": o.get("n"), "t": o.get("t"), "fisso": o.get("fisso"), "va": str(disegnato.get("va") or ""), "url": segni["prima"].get("url"), "nate": segni["nate"], "stampe": len(b._STATO["cdp"].stampe),
            "lette": int(disegnato.get("k") or 0), "lette_dentro": dentro, "premuto": 0.0, "guardata": time.time(), "chiesto": time.time(), "che": None, "successo": threading.Event()}
    m["guida"] = qui
    _ascolta(b, m, qui)
    return qui


def _ascolta(b, m: dict, qui: dict) -> None:
    """Da quando il passo si vede c'e' sempre qualcuno che ascolta, anche mentre il server decide: un clic veloce, che cambia subito pagina, non si perde."""
    def giro() -> None:
        try:
            che = _aspetta(b, m, qui)
        except b.Fermato:
            che = {"che": "fermato"}
            _pulisci(b, m, qui)
        except Exception:  # noqa: BLE001 - browser chiuso, collegamento perso: chi aspetta lo rifa' vedere, o dice che non c'e' piu'
            che = {"che": "persa"}
        if not qui["successo"].is_set():   # l'aveva gia' detto lui in chat («detto»)
            qui["che"] = che
            qui["successo"].set()
    threading.Thread(target=contextvars.copy_context().run, args=(giro,), daemon=True, name="jack-guida").start()


def _la_domanda(b, m: dict) -> dict | None:
    """La finestrella OK / Annulla che il sito ha aperto: di che tipo e', e che cosa dice."""
    d = b._STATO["cdp"].pagina(m["sessione"])["domanda"]
    return {"testo": str(d.get("testo") or "")[:200], "tipo": str(d.get("tipo") or "")} if d else None


def _sta_chiedendo(b, m: dict, qui: dict) -> dict | None:
    """Il sito ha aperto una finestrella mentre il passo aspetta: si dice una volta sola, e solo se e' li' da un secondo (chi risponde subito non ha bisogno di niente)."""
    d = b._STATO["cdp"].pagina(m["sessione"])["domanda"]
    if not d or qui.get("detta") is d:
        return None
    if qui.get("aperta") is not d:
        qui["aperta"], qui["aperta_da"] = d, time.time()
        return None
    if time.time() - qui["aperta_da"] < 1:
        return None
    qui["detta"] = d
    return _la_domanda(b, m)


def mostra(b, m: dict, a: dict) -> dict:
    """Fa vedere un passo e aspetta che l'utente lo faccia (al massimo PASSO secondi: poi il server richiede lo stesso passo, con «ancora»)."""
    fine = time.time() + max(3.0, min(120.0, float(a.get("secondi") or PASSO)))
    qui, paziente = m.get("guida") if a.get("ancora") else None, fine if a.get("ancora") else time.time() + 1.5   # con una finestrella del sito aperta, la prima volta si torna subito a dirlo in chat
    if qui and a.get("poi") is not None:
        qui["a"] = {**qui["a"], "poi": a["poi"]}
    try:
        if not qui and (gia := _con_pazienza(b, m, lambda: _era_gia_fatto(b, m, a, paziente), paziente)):
            return gia
        for volta in range(2):
            qui = qui or _fai_vedere(b, m, a, paziente)
            qui["chiesto"] = time.time() + PASSO
            while not qui["successo"].wait(max(0.0, min(0.3, fine - time.time()))) and time.time() < fine:
                if cornice.fermato():
                    raise b.Fermato()
                if chiede := _sta_chiedendo(b, m, qui):
                    return {"ok": True, "esito": "aspetto", "domanda": chiede}
                if qui["fai"] == "clicca" and _stampa_aperta(b, qui):   # la pagina si e' fermata prima di poter dire del clic
                    m["guida"] = None
                    return dict(_PER_STAMPARE)
            che = qui["che"]
            if not che:
                return {"ok": True, "esito": "aspetto"}
            if che["che"] == "fermato" or cornice.fermato():   # «Ferma» toglie la guida dalla pagina, e chi ascoltava puo' accorgersi prima di quello
                raise b.Fermato()
            if che["che"] == "altra" or che["che"] in ("tolta", "persa") and m.get("guida") is not qui:   # «basta»: rimesso, il riquadro restava nella pagina piu' di un minuto
                return {"ok": True, "esito": "aspetto"}
            if che["che"] not in ("tolta", "persa") or volta or not b._viva(m):
                break
            a, qui = qui["a"], None   # la rete e' caduta per un po', e il disegno se n'era andato da solo: si rimette
    except _Scaduta:
        return {"ok": True, "esito": "aspetto", "domanda": _la_domanda(b, m)}
    except b.Fermato:
        _pulisci(b, m, m.get("guida"))
        m["guida"] = None
        raise
    if che["che"] == "fatto" and not che.get("nuova") and not che.get("fuori") and _apre_un_file(b, m, qui):
        return {"ok": True, "esito": "aspetto", "file": True}
    m["guida"] = None
    if che["che"] in ("chiudi", "fallo", "chiusa", "tolta", "persa"):
        if che["che"] != "fallo":
            _pulisci(b, m, qui)
        return {"ok": True, "esito": "chiusa" if che["che"] in ("tolta", "persa") else che["che"]}
    r = _com_e_adesso(b, m, qui["a"], qui, che, max(fine, time.time() + 8) if che.get("chiede") else time.time() + 1.2)
    if r.get("domanda"):   # «Sei sicuro?»: il passo finisce quando ha risposto. Subito si dice in chat che tocca a lui, e poi si aspetta
        che["chiede"], m["guida"] = True, qui
        return {"ok": True, "esito": "aspetto", "domanda": r["domanda"]}
    if r.get("vuoto") and not che.get("fuori") and _apre_un_file(b, m, qui):   # il sito ci ha messo un attimo ad aprirla
        return {"ok": True, "esito": "aspetto", "file": True}
    return r


def _apre_un_file(b, m: dict, qui: dict) -> bool:
    """Il suo clic ha aperto la finestra del computer per scegliere un file. Il passo non e' finito: si ricomincia ad ascoltare, finche' l'ha scelto o l'ha chiusa."""
    if qui["fai"] != "clicca" or qui["quadro"] or qui.get("file") or not b._viva(m):
        return False
    try:
        if not b._js(m, chiama("conFile", str((qui["a"].get("parole") or {}).get("file") or "")[:120]), 4):
            return False
    except b.ErroreBrowser:   # sta gia' cambiando pagina
        return False
    qui["file"], qui["che"], qui["successo"], qui["chiesto"], m["guida"] = True, None, threading.Event(), time.time() + PASSO, qui
    _ascolta(b, m, qui)
    return True


def _pulisci(b, m: dict, qui: dict | None) -> None:
    """Nella pagina non resta niente della guida: ne' il disegno ne' chi ascoltava nel riquadro di un altro sito."""
    for q in ([qui["quadro"]] if qui and qui.get("quadro") else []) + [None]:
        try:
            b._js(m, chiama("togli"), 4, q)
        except b.ErroreBrowser:   # quella pagina non c'e' piu', o aspetta una risposta: il disegno se ne va da solo
            pass


def _aspetta(b, m: dict, qui: dict) -> dict:
    """Finche' non succede qualcosa che conta. «che»: fatto, altrove, fallo, chiudi, sparito, coperto, chiusa, tolta, altra (la guida e' finita, o fa vedere un'altra cosa)."""
    altrove, da_quando, fine, coperto, coperto_da = None, 0.0, time.time() + 86400, None, 0.0
    while True:
        if m.get("guida") is not qui:
            return {"che": "altra"}
        if time.time() - qui["chiesto"] > VIVA + 10:   # il server non chiede piu'
            return {"che": "tolta"}
        if cornice.fermato():
            raise b.Fermato()
        if not b._viva(m):
            return {"che": "chiusa"}
        m["ultimo"] = time.time()
        if (qui["premuto"] or altrove) and _e_nata_una_scheda(b, m, qui):   # il suo clic ha aperto una scheda nuova: si va avanti li'
            return {"che": "altrove", "n": altrove} if altrove else {"che": "fatto"}
        if qui.get("a_parte") and _aperta_a_parte(b, m, qui, *qui["a_parte"]):   # «Apri link in un'altra scheda», dal menu del tasto destro
            return {"che": "fatto", "fuori": qui["a_parte"][0]}
        try:
            notizie = _con_pazienza(b, m, lambda: _senti(b, m, qui), fine)
        except b.ErroreBrowser:   # una scheda lasciata dietro si addormenta, una pagina pesante non risponde subito: finche' c'e' si aspetta
            time.sleep(0.5)
            continue
        if m.get("dove") and time.time() - qui.get("sveglia", 0) > 40:   # nel pannello la tiene sveglia la finestra di Jack
            qui["sveglia"] = time.time()
            b.pannello.posto(m["target"])
        for x in notizie:
            che = x.get("che")
            if che == "premuto":
                qui["premuto"] = time.monotonic()
            elif che == "menu":
                qui["a_parte"] = (str(x.get("va") or ""), time.monotonic())
            elif che in ("fatto", "fallo", "chiudi", "tolta"):
                return x
            elif che == "scelto":
                return {"che": "fatto", "file": x.get("si")}
            elif che in ("nuova", "indirizzo"):   # la pagina e' cambiata: se aveva premuto la cosa giusta e' stato quel clic; se stava entrando nel sito e' andato avanti
                pagina_nuova, arrivato = {"nuova": True} if che == "nuova" else {}, not qui["premuto"] and _ci_e_arrivato(b, m, qui)
                return {"che": "fatto" if qui["premuto"] or qui["fai"] == "tu" or arrivato else "altrove", **pagina_nuova, **({"n": altrove} if altrove and not arrivato else {})}
            elif che == "altrove":
                altrove, da_quando, qui["premuto"] = str(x.get("n") or x.get("t") or ""), time.time(), 0.0
            elif che == "sparito":
                return {"che": "sparito", **({"n": altrove} if altrove else {})}
            elif che == "coperto":
                if b._niente_cookie(m) or _toglie_lui(b, m, qui["a"]):   # l'avviso dei cookie arrivato in ritardo, o una newsletter: li toglie Jack, e la guida resta dov'era
                    b._js(m, chiama("scoperta"), 5)
                else:
                    coperto, coperto_da = {"che": "coperto", "da": str(x.get("da") or ""), "quali": x.get("quali") or []}, time.time()
            elif che == "scoperto":
                coperto = None
        if coperto and time.time() - coperto_da > (0.4 if coperto["quali"] else SE_NE_VA):   # una pubblicita' che scende, e dopo un momento se ne va: il cerchio torna da solo
            return coperto
        if altrove and time.time() - da_quando > 1.0:   # ha cliccato un'altra cosa: se la pagina e' cambiata si ricomincia da li', se no la guida resta e si fa rivedere
            if _con_pazienza(b, m, lambda: _cambiata(b, m, qui), fine):
                return {"che": "altrove", "n": altrove}
            altrove = None
            b._js(m, chiama("richiamo"), 5)
        elif qui["fai"] == "tu" and time.time() - qui["guardata"] > (1.2 if qui["a"].get("robot") or qui["a"].get("aspetta") else 2.5):   # il telefono, «non sono un robot», un accesso: il sito va avanti da solo, a volte senza cambiare indirizzo
            qui["guardata"] = time.time()
            if _con_pazienza(b, m, lambda: _ha_risposto(b, m, qui) if qui["a"].get("aspetta") else _cambiata(b, m, qui, 6), fine):
                return {"che": "fatto"}


def _ci_e_arrivato(b, m: dict, qui: dict) -> bool:
    """La pagina nuova e' proprio quella dove porta il link indicato: certi clic cambiano pagina cosi' in fretta che la notizia del clic si perde, e puo' esserci andato da un altro link uguale."""
    va, qui_era = (str(x or "").split("#")[0].rstrip("/") for x in (qui.get("va"), qui.get("url")))
    return bool(va) and va != qui_era and _dove_porta(b, m["target"]).split("#")[0].rstrip("/") == va


def _toglie_lui(b, m: dict, a: dict) -> str:
    """Chiude un riquadro mentre un passo aspetta: quel clic e' di Jack, e la guida non lo deve prendere per uno dell'utente."""
    try:
        b._js(m, chiama("sorda", True), 5)
        return _sgombra(b, m, a)
    finally:
        try:
            b._js(m, chiama("sorda", False), 5)
        except b.ErroreBrowser:
            pass


def _e_nata_una_scheda(b, m: dict, qui: dict) -> bool:
    cdp, mie = b._STATO["cdp"], {m["target"], *(d[0] for d in m["dietro"])}
    if any(n["di"] in mie and n["target"] not in cdp.chiuse for n in cdp.nate[qui["nate"]:]):
        return True
    if m.get("dove") and (nata := b.pannello.figlia(m["target"], qui["segni"]["quando"])):   # nel pannello lo sa la finestra di Jack, e lo dice una volta sola: _segue_scheda la ritrova qui
        cdp.nate.append({"target": nata, "di": m["target"]})
        return True
    return False


def _aperta_a_parte(b, m: dict, qui: dict, link: str, dal: float, attesa: float = 0) -> bool:
    """Un link aperto con Ctrl, con la rotella o dal menu del tasto destro: la scheda non dice da chi e' nata. E' quella comparsa subito dopo, con l'indirizzo del link. attesa: ha premuto adesso, arriva."""
    cdp, fine, piano = b._STATO["cdp"], time.time() + attesa, lambda x: str(x).split("#")[0].rstrip("/")  # noqa: E731
    while True:
        if _e_nata_una_scheda(b, m, qui):
            return True
        nuove = [t for quando, t in cdp.sole if quando > dal - 1 and t not in cdp.chiuse and t != m["target"]]
        porta = {t: _dove_porta(b, t) for t in nuove}
        sua = next((t for t in nuove if piano(porta[t]) == piano(link)), "") or next((t for t in nuove if porta[t].startswith("http") and not rischi.di_un_altro(porta[t], link)), "")
        if not sua and attesa and time.time() >= fine and len(nuove) == 1:   # il link portava a un altro sito, e quello a un altro ancora
            sua = nuove[0]
        if sua:
            cdp.nate.append({"target": sua, "di": m["target"]})
            return True
        if time.time() >= fine or not b._viva(m):
            return False
        time.sleep(0.1)


def _dove_porta(b, target: str) -> str:
    try:
        return str((b._cdp("Target.getTargetInfo", {"targetId": target}, "", 5).get("targetInfo") or {}).get("url") or "")
    except b.ErroreBrowser:
        return ""


def _senti(b, m: dict, qui: dict) -> list[dict]:
    """Le notizie dalla pagina, e dal riquadro di un altro sito se il passo e' li' dentro."""
    q = qui["quadro"]

    def lette(quali: str, notizie: list | None) -> list[dict]:
        notizie = [x for x in notizie or [] if isinstance(x, dict)]
        qui[quali] = max([qui[quali], *(int(x.get("k") or 0) for x in notizie)])
        return notizie
    if not q:
        return lette("lette", b._js(m, chiama("aspetta", int(GIRO * 1000), qui["lette"]), GIRO + 10))
    su = lette("lette", b._js(m, chiama("aspetta", 0, qui["lette"]), 8))
    try:
        dentro = lette("lette_dentro", b._js(m, chiama("aspetta", 300, qui["lette_dentro"]), 8, q))
        posto = _spostato(b._js(m, chiama("posto"), 8, q), q)
        qui["muto"] = 0
    except b.Domanda:
        raise
    except b.ErroreBrowser:   # il riquadro non c'e' piu'; oppure e' solo lento a rispondere (se ha cambiato pagina lo dice «aspetta» da se')
        qui["muto"] = qui.get("muto", 0) + 1
        c_e = any((r["sessione"], r["id"]) == (q["sessione"], q["id"]) for r in b._riquadri(m))
        return su if c_e and qui["muto"] < 4 else [*su, {"che": "nuova"}]
    if posto:
        qui["perso"] = 0.0
    elif not dentro:   # in quel riquadro la cosa da indicare non c'e' piu'
        qui["perso"] = qui.get("perso") or time.time()
        if time.time() - qui["perso"] > 1.5:
            return [*su, {"che": "sparito"}]
    scorre = next((x["che"] == "scorre" for x in reversed(dentro) if x.get("che") in ("scorre", "ferma")), None)   # scorre dentro il riquadro: il disegno torna quando si ferma
    if posto and (posto != qui.get("fisso") or scorre is not None):
        qui["fisso"] = posto
        b._js(m, chiama("segui", posto, bool(scorre)), 8)
    return [*su, *(x for x in dentro if x.get("che") != "indirizzo")]


def _cambiata(b, m: dict, qui: dict, quante: int = 3) -> bool:
    """La pagina e' diversa da quando si e' fatto vedere il passo? (un altro indirizzo, un riquadro davanti, tante cose nuove)"""
    try:
        dati = b._leggi_pagina(m)
    except b.Domanda:
        raise
    except b.ErroreBrowser:
        return True
    prima = qui["segni"]["prima"]
    if dati.get("url") != prima.get("url") or b._riquadro(dati) != b._riquadro(prima) or qui["a"].get("robot") and not dati.get("verifica") or dati.get("trappola") and not prima.get("trappola"):   # il finto controllo dice che cosa fare solo dopo il clic
        return True
    di_prima = {pc_pagina.firma(e) for e in prima.get("elementi") or []}
    nuovi = [e for e in dati.get("elementi") or [] if pc_pagina.firma(e) not in di_prima]
    # Un sito che ridisegna di continuo da' ogni volta un numero nuovo alla stessa cosa: vale il nome.
    c_e = qui["i"] is None or isinstance(qui["i"], list) or any(e.get("i") == qui["i"] or qui["n"] and (e.get("n"), e.get("t")) == (qui["n"], qui["t"]) for e in dati.get("elementi") or [])
    return len(nuovi) >= quante or not c_e


# ------------------------------------------------------------------ il passo dopo, gia' scritto
# Il server manda anche i passi che vengono dopo («poi»). Appena la loro cosa compare si fanno vedere da qui: niente viaggi, niente attese dell'AI.

_COMUNI = ("parole", "parole_utili", "voci_utili", "col_testo")


def _in_volo(b, qui: dict, da: float, entro: float) -> bool:
    """Il sito non ha ancora risposto a quello che gli ha mandato lui? Una pagina nuova, o un modulo spedito, si aspettano fino a «entro» secondi; una cosa chiesta e basta (un contatore, un consiglio) molto meno."""
    adesso, quadro = time.monotonic(), qui.get("quadro")
    pagine = [qui["segni"]["pag"], *([b._STATO["cdp"].pagina(quadro["sessione"])] if quadro else [])]   # nel riquadro di un altro sito (la banca) il modulo lo manda lui
    return any(x[0] >= da - 0.05 and x[2] != "Script" and adesso - x[0] < (entro if x[2] == "Document" or x[4] != "GET" else CHIESTA_E_BASTA) for p in pagine for x in list(p["in_volo"].values()))


def _ha_risposto(b, m: dict, qui: dict) -> bool:
    """«Il sito sta ancora lavorando»: adesso dice qualcosa di nuovo, o e' cambiato qualcosa? Se ha smesso di lavorare senza dire niente non si aspetta per sempre."""
    if _cambiata(b, m, qui, 1) or b._novita(m, qui["segni"]["riquadri"])["righe"]:
        return True
    if _in_volo(b, qui, 0.0, 300):
        qui["zitto"] = 0.0
        return False
    qui["zitto"] = qui.get("zitto") or time.time()
    return time.time() - qui["zitto"] > 4


def _liscio(testo) -> str:
    return " ".join(str(testo or "").split()).casefold()


def _la_sua(dati: dict, p: dict) -> dict | None:
    """La cosa di un passo gia' scritto, nella pagina di adesso: solo se si chiama proprio cosi', ce n'e' una sola e si puo' usare."""
    chiesto = str(p.get("fai") or "clicca")
    trovati = [e for e in pc_pagina.con_nome(dati.get("elementi") or [], str(p["nome"]), anche_dentro=False)
               if che_si_fa(e, chiesto) == chiesto and not e.get("sotto") and "spento" not in str(e.get("s") or "").split(", ")]
    trovati = pc_pagina.del_gruppo(pc_pagina.stessa_meta(trovati), p["nome"])
    if len(trovati) > 1:
        trovati = [e for e in trovati if e.get("vista")]
    # Pagare, mandare, eliminare non si indicano in fila: prima si guarda com'e' la pagina davvero.
    return trovati[0] if len(trovati) == 1 and not _suo(dati, trovati[0]) else None


def _gia_fatto(e: dict, p: dict) -> bool:
    """Quello che il passo chiede c'e' gia': la casella spuntata, la tendina giusta, il campo con dentro proprio quel testo."""
    fai, valore = p.get("fai"), _liscio(p.get("valore"))
    if fai == "spunta":
        return pc_pagina.acceso(e) is not None and pc_pagina.acceso(e) == (pc_pagina.si_o_no(valore) is not False)
    return bool(fai in ("scrivi", "scegli") and not p.get("invio") and valore and _liscio(e.get("v")) == valore[:60].strip())


def _era_gia_fatto(b, m: dict, a: dict, fine: float) -> dict | None:
    """La casella e' gia' spuntata, la lingua e' gia' quella: non si chiede di rifarlo. Si passa al passo dopo, o si dice a Jack che c'era gia'."""
    if not (a.get("numero") or a.get("nome")) or a.get("numeri") and len(a["numeri"]) > 1:
        return None
    e = _trovati(b, m, a)[0]
    if not _gia_fatto(e, {**a, "fai": che_si_fa(e, str(a.get("fai") or "clicca"))}):
        return None
    poi = [p for p in a.get("poi") or [] if isinstance(p, dict) and p.get("nome")]
    dati = b._leggi_pagina(m) if poi else None
    avanti = _avanti(b, m, a, poi, dati, fine) if poi else 0
    return {"ok": True, "esito": "fatto", "gia": True, "altra": False, "scheda": False, "cambi": [], "pagina": pagina(b, m, a.get("parole_utili") or (), dati=dati, col_testo=bool(a.get("col_testo")), voci_utili=a.get("voci_utili")), **({"avanti": avanti} if avanti else {})}


def _avanti(b, m: dict, a: dict, poi: list[dict], dati: dict, fine: float, solo: dict | None = None) -> int:
    """Fa vedere il primo dei passi gia' scritti ancora da fare, se e' in questa pagina. Ritorna quale (da 1); 0 = nessuno."""
    for n, p in enumerate(poi, 1):
        e = _la_sua(dati, p)
        if not e or solo is not None and e is not solo:
            return 0
        if _gia_fatto(e, p):
            continue
        m["vista"], m["elementi"] = dati, dati["elementi"]
        try:
            _fai_vedere(b, m, {**{k: a[k] for k in _COMUNI if a.get(k)}, **p, "poi": poi[n:], "_e": e}, fine)
        except b.Domanda:
            raise
        except b.ErroreBrowser:   # e' cambiata proprio adesso: si fa la strada lunga
            return 0
        return n
    return 0


def _da_fare(dati: dict, poi: list[dict]) -> dict | None:
    for p in poi:
        e = _la_sua(dati, p)
        if not e or not _gia_fatto(e, p):
            return e
    return None


def _subito(b, m: dict, a: dict, qui: dict, poi: list[dict], che: dict) -> int:
    """Il passo dopo, senza aspettare che il sito abbia finito: nella stessa pagina subito; dopo un clic, appena compare la sua cosa e sta ferma."""
    qui_accanto = qui["fai"] in ("scrivi", "guarda", "spunta", "scegli", "passa") and not che.get("nuova") and che.get("tasto") != "Enter"
    c_erano = set() if qui_accanto or che.get("nuova") else {e.get("i") for e in qui["segni"]["prima"].get("elementi") or []}
    fine, prima = time.time() + (0.5 if qui_accanto else 2.5), None
    while time.time() < fine and b._viva(m):
        if cornice.fermato():
            raise b.Fermato()
        if _e_nata_una_scheda(b, m, qui):
            return 0
        try:
            dati = b._leggi_pagina(m)
        except b.Domanda:
            raise
        except b.ErroreBrowser:   # sta cambiando pagina
            time.sleep(0.1)
            continue
        e = _da_fare(dati, poi)
        posto = e and e.get("i") not in c_erano and (e["i"], round(float(e.get("x") or 0)), round(float(e.get("y") or 0)))
        if posto and (qui_accanto or posto == prima):
            return _avanti(b, m, a, poi, dati, time.time() + 8, e)
        prima = posto
        time.sleep(0.12)
    return 0


_STAMPA = re.compile(r"\b(?:stamp|print|druck|imprim)\w*", re.I)


_PER_STAMPARE = {"ok": True, "esito": "fatto", "altra": False, "cambi": ["si e' aperta la finestra per stampare"], "stampa": True, "pagina": None}


def _stampa_aperta(b, qui: dict) -> bool:
    """La finestra per stampare e' una pagina del browser (edge://print): se e' nata adesso, l'ha aperta lui con questo passo."""
    return len(b._STATO["cdp"].stampe) > qui.get("stampe", 0)


def _stampa_ancora(b) -> bool:
    """Una finestra per stampare e' aperta adesso: la pagina che l'ha chiesta e' ferma finche' non la si chiude."""
    cdp = b._STATO["cdp"]
    return any(t not in cdp.chiuse for t in cdp.stampe)


def _sta_stampando(b, m: dict, qui: dict) -> bool:
    """Il suo clic ha aperto la finestra del computer per stampare. Finche' e' aperta la pagina e' ferma e non risponde: lo stesso se l'ha aperta una scheda nuova, fatta apposta per la stampa."""
    mute, risponde, fine = 0, False, time.time() + 6
    while time.time() < fine and b._viva(m) and not cornice.fermato():
        if _stampa_aperta(b, qui):
            return True
        nata = _e_nata_una_scheda(b, m, qui) and b._STATO["cdp"].nate[-1]["target"]
        try:
            if nata:
                sessione = b._cdp("Target.attachToTarget", {"targetId": nata, "flatten": True}, attesa=4)["sessionId"]
                try:
                    b._cdp("Runtime.evaluate", {"expression": "1"}, sessione, 1.5)
                finally:
                    b._cdp("Target.detachFromTarget", {"sessionId": sessione}, attesa=4)
                return False
            if b._js(m, chiama("stampava"), 1.5):
                return True
            if risponde:
                return False
            risponde = True   # se la finestra si apre, si apre adesso
            time.sleep(0.35)
        except b.Domanda:
            return False
        except b.ErroreBrowser:
            mute, risponde = mute + 1, False
            if mute > 2:   # quattro secondi e mezzo di silenzio dopo «Stampa»
                return True
    return False


def _com_e_adesso(b, m: dict, a: dict, qui: dict, che: dict, entro: float = 0) -> dict:
    """Dopo il gesto: si aspetta che la pagina abbia finito, e si dice che cosa e' cambiato e che cosa c'e' adesso. entro: fin quando si aspetta che risponda a una finestrella del sito."""
    stampa = dict(_PER_STAMPARE)
    if che["che"] == "fatto" and qui["fai"] == "clicca" and not qui["quadro"] and "stampa" not in che and _STAMPA.search(f"{qui.get('n')} {qui['a'].get('nome')}"):
        che["stampa"] = _sta_stampando(b, m, qui)
        if che["stampa"]:
            return stampa
    dal, m["premuta"] = che.setdefault("dal", time.monotonic()), qui.get("i")
    detto: dict = {}
    segni, fine, note, poi = qui["segni"], entro or time.time() + 60, [], [p for p in a.get("poi") or [] if isinstance(p, dict) and p.get("nome")] if che["che"] == "fatto" else []
    leggero = che["che"] == "fatto" and qui["fai"] in ("scrivi", "guarda") and not che.get("nuova") and che.get("tasto") != "Enter"

    if che.get("fuori"):
        _aperta_a_parte(b, m, qui, str(che["fuori"]), qui["premuto"] or time.monotonic() - 1, 2.5)
    if qui["quadro"] or b._STATO["cdp"].nate[segni["nate"]:]:   # si va avanti in un'altra scheda: in quella di prima non resta niente
        _pulisci(b, m, qui)
    try:
        avanti = _con_pazienza(b, m, lambda: _subito(b, m, a, qui, poi, che), fine) if poi else 0
    except _Scaduta:
        avanti = 0

    def dopo() -> dict:
        if avanti:   # il passo dopo si vede gia': qui si racconta soltanto com'e' la pagina
            dati = b._leggi_pagina(m)
            return {"dati": dati, "cambi": pc_pagina.differenze(segni["prima"], dati, {}), "scheda": False}
        quando = segni["inizio"] = max([qui["premuto"] or time.monotonic() - 0.2, *(x[0] for x in segni["pag"].get("risposte") or [])])   # se ha letto «Sei sicuro?» con calma, il sito comincia da quando ha risposto
        if che["che"] != "coperto":
            b._assesta(m, 1.5 if leggero else b.ATTESA_GESTO, quando)
        scheda, novita = b._segue_scheda(m, segni["nate"], str(segni["prima"].get("url") or "")), {}
        if scheda and che.get("fuori"):   # aperta con Ctrl o con la rotella resta dietro: il passo dopo si disegnerebbe dove lui non guarda
            _davanti(b, m)
        if not scheda and not leggero:
            novita, dice = b._finche_lavora(m, segni["riquadri"], b._novita(m, segni["riquadri"]), {})
            if dice:
                note.append(f"il sito sta ancora lavorando («{dice}»)")
        if scaricato := b._scaricati_da(m, segni["scaricati"]):   # partito: non si aspetta che finisca
            detto["scaricato"] = str(b._STATO["cdp"].scaricati[scaricato[-1]]["nome"])[:80]
            note.append(f"si sta scaricando «{detto['scaricato']}»")
        b._niente_cookie(m)
        dati = _senza_avviso(b, m, b._leggi_pagina(m))
        if che["che"] == "fatto" and not scheda and segni["prima"].get("url") == dati.get("url") and dati.get("davanti") and dati["davanti"] != segni["prima"].get("davanti"):
            m["sua_finestra"] = dati["davanti"]   # l'ha aperta il suo clic («Registrati», «Scarica l'app»): e' il passo dopo, non una pubblicita' da chiudere
        if not leggero and _sgombra(b, m, a, dati):
            dati = b._leggi_pagina(m)
        if a.get("vuole_file") and not scaricato and (scheda or segni["prima"].get("url") != dati.get("url")) and _parte_da_se(b, m, dati):
            entro = time.time() + PARTE_ENTRO
            while not (scaricato := b._scaricati_da(m, segni["scaricati"])) and time.time() < entro and b._viva(m):
                if cornice.fermato():
                    raise b.Fermato()
                time.sleep(0.25)
            detto.update({"scaricato": str(b._STATO["cdp"].scaricati[scaricato[-1]]["nome"])[:80]} if scaricato else {"parte": True})
            dati = b._leggi_pagina(m)
        return {"dati": dati, "cambi": pc_pagina.differenze(None if scheda else segni["prima"], dati, novita), "scheda": bool(scheda)}
    try:
        d = _con_pazienza(b, m, dopo, fine)
        prima, dati = segni["prima"], d["dati"]
        nuovi = {pc_pagina.firma(e) for e in dati.get("elementi") or []} - {pc_pagina.firma(e) for e in prima.get("elementi") or []}
        altra = d["scheda"] or prima.get("url") != dati.get("url")
        if poi and not avanti:
            avanti = _con_pazienza(b, m, lambda: _avanti(b, m, a, poi, dati, fine), fine)
        vista = _con_pazienza(b, m, lambda: pagina(b, m, a.get("parole_utili") or (), None if altra or len(nuovi) > 30 else nuovi, dati, bool(a.get("col_testo")), a.get("voci_utili")), fine)
        if che["che"] == "coperto":
            _che_copre(m, vista, che)
    except _Scaduta:
        return {"ok": True, "esito": che["che"], "cambi": ["la pagina aspetta una risposta nella sua finestrella"], "altra": False, "pagina": None, "domanda": _la_domanda(b, m) or {"testo": "", "tipo": ""}}
    cambi = [c for c in [*note, *d["cambi"]] if " ora contiene «" not in c and not (leggero and c.startswith("comparsi "))][:6]   # quello che ha scritto resta sul suo PC, coi suggerimenti usciti mentre scriveva
    dal_clic = qui["premuto"] or dal
    finestrelle = [x for x in segni["pag"].get("risposte") or [] if x[0] >= dal_clic - 0.05]   # quello che il sito ha detto con una finestrella, e che cosa ha risposto lui
    dal = max([dal, *(x[0] for x in finestrelle)])
    if detti := [f"la pagina avvisa: «{testo[:160]}»" for _q, tipo, testo, _si in finestrelle if tipo == "alert" and testo]:
        cambi = [*detti, *cambi][:6]
    annullato = next((testo for _q, tipo, testo, si in finestrelle if tipo in ("confirm", "prompt") and not si), None)   # «Sei sicuro?», e lui: «Annulla»
    niente = not (altra or cambi or avanti or nuovi)
    vuoto = che["che"] == "fatto" and qui["fai"] in ("clicca", "doppio", "destro") and niente and "file" not in che   # ha cliccato giusto, e non si e' mosso niente
    if vuoto and not qui["quadro"]:   # «Scarica il PDF», e il sito apre la finestra per stampare
        try:
            if b._js(m, chiama("stampava"), 4):
                return stampa
        except b.ErroreBrowser:
            pass
    non_si_sa = "file" in che and che["file"] is None   # la finestra dei file si e' chiusa: se l'ha scelto lo dice la pagina
    m["sospeso"] = None
    lavora = vuoto and annullato is None and _in_volo(b, qui, dal_clic, 60)   # il suo clic ha mandato qualcosa, e il sito non ha ancora risposto: «Riprova» farebbe pagare due volte
    if lavora and time.monotonic() - dal < ANCORA_IN_VOLO and not cornice.fermato():
        time.sleep(0.3)
        return _com_e_adesso(b, m, a, qui, che, entro)
    if annullato is None and (vuoto or non_si_sa and niente) and time.monotonic() - dal < A_VUOTO and not cornice.fermato():   # un menu che si apre piano, o solo col mouse sopra (duolingo.com, 27/12/2026): prima di dire «non e' cambiato niente» si guarda ancora
        time.sleep(0.3)
        return _com_e_adesso(b, m, a, qui, che, entro)
    if non_si_sa:
        che["file"] = not niente
    if altra:
        b._da_ricordare(m, prima, dati.get("url"))
    return {"ok": True, "esito": che["che"], "altra": altra, "scheda": d["scheda"], "cambi": cambi, "pagina": vista, **detto, **({"avanti": avanti} if avanti else {}), **({"vuoto": True} if vuoto else {}), **({"lavora": True} if lavora else {}), **({"annullato": annullato[:160]} if annullato is not None else {}),
            **{k: che[k] for k in ("n", "da", "giusto", "tasto", "quale", "detto", "file") if che.get(k) is not None}}


def via_tutte(b, mani: list[dict]) -> None:
    """«Ferma», o la fine del lavoro: dalle pagine sparisce tutto, anche fra un passo e l'altro."""
    def via(m: dict, qui: dict | None) -> None:
        b._DOVE.set(m.get("dove", ""))
        _pulisci(b, m, qui)
        if m.get("dove"):
            b.pannello.fine_guida(m["chat"])
    for m in mani:
        if m.get("guidata"):
            qui, m["guida"], m["guidata"], m["dell_utente"] = m.get("guida"), None, False, True
            threading.Thread(target=contextvars.copy_context().run, args=(via, m, qui), daemon=True, name="jack-guida-via").start()


def _senza_avviso(b, m: dict, dati: dict) -> dict:
    """La pagina appena letta. Se l'avviso dei cookie e' arrivato proprio adesso, dopo che si era guardato (unieuro.it, spotify.com, 27/12/2026), Jack dice di no anche a quello: se no la guida chiederebbe «Scegli tu»."""
    return b._leggi_pagina(m) if _COOKIE.search(str(dati.get("davanti") or "")) and b._niente_cookie(m) else dati


def esegui(b, m: dict, a: dict) -> dict:
    return _senza_segreti(_esegui(b, m, a))


def _esegui(b, m: dict, a: dict) -> dict:
    """L'azione «browser_guida»: vedi (com'e' la pagina; con «siti», solo se e' di uno di quelli), passo (fa vedere e aspetta), attesa («Guardo la pagina…»), fine (si toglie; con «testo» lo dice)."""
    che = str(a.get("che") or "vedi")
    if cornice.fermato() and che != "fine":
        raise b.Fermato()
    if che == "vedi" and a.get("siti") and not (a.get("torna") and "giro" in m) and rischi.casa(b._pagina(m["target"])[1]) not in a["siti"]:   # la guida e' per un altro sito: qui puo' avere un modulo a meta', e non si tocca niente
        return {"ok": True, "esito": "altrove", "mano": m["numero"]}
    mio = m.pop("gesto_mio", False)
    if che != "fine" and (not mio and not m.get("guidata") or a.get("giro", m.get("giro")) != m.get("giro")):   # una guida nuova, o la seconda cosa di quelle che ha chiesto: da capo
        m["passate"], m["giro"] = [], a.get("giro")
    if che != "fine" and (mio or not m.get("guidata")):   # si comincia (o si ricomincia, dopo un gesto di Jack): anche la prima lettura e' della pagina come la vede l'utente (piu' stretta, un sito mette i pulsanti altrove)
        if not m.get("guidata"):
            b.in_mano_a_lui(m)
        m["guidata"] = True
        if not m.get("dove"):   # adesso lavora l'utente: la cornice di quando Jack ha aperto il sito prenderebbe il suo Esc, e fermerebbe tutto
            cornice.fine()
        _davanti(b, m)
    if che == "passo":
        return mostra(b, m, a)
    if che == "vedi":
        passo = m.get("guida")
        fine = time.time() + (3 if passo else 40)
        prima = (m.get("vista"), m.get("elementi"), m.get("mostrati"))
        if not passo:
            _con_pazienza(b, m, lambda: b._niente_cookie(m), fine)
            _con_pazienza(b, m, lambda: _sgombra(b, m, a), fine)
        try:
            letta = _con_pazienza(b, m, lambda: pagina(b, m, a.get("parole_utili") or (), dati=None if passo else _senza_avviso(b, m, b._leggi_pagina(m)), col_testo=bool(a.get("col_testo")), voci_utili=a.get("voci_utili")), fine)
        except _Scaduta:   # «che cosa devo rispondere?», con la finestrella «Sei sicuro?» ancora aperta: finche' non risponde la pagina e' ferma, ma che cosa chiede si sa
            chiede = (b._STATO["cdp"].pagina(m["sessione"])["domanda"] or {}).get("testo") or ""
            if not passo or not chiede:
                raise
            letta = {"url": _indirizzo((m.get("vista") or {}).get("url")), "davanti": chiede[:200], "testo": f"Il sito ha aperto una finestrella con «OK» e «Annulla». Dice: «{chiede}»"}
        if passo:   # una domanda scritta mentre un passo aspetta: si legge e basta, i numeri restano quelli del passo
            m["vista"], m["elementi"], m["mostrati"] = prima
        return {"ok": True, "esito": "vista", "pagina": letta, "dell_utente": bool(m.get("dell_utente")), "mano": m["numero"]}
    if che == "detto":   # scritto in chat mentre il passo aspetta: «fatto», «fallo tu», «basta», «torna indietro»
        qui, parola = m.get("guida"), str(a.get("parola") or "")
        if not qui or qui["successo"].is_set() or parola not in ("fatto", "fallo", "chiudi", "altrove") or parola == "fallo" and not (qui.get("a") or {}).get("fallo"):
            return {"ok": True, "esito": "niente"}
        qui["che"] = {"che": parola}
        qui["successo"].set()
        return {"ok": True, "esito": "detto"}
    if che == "trova":   # «non lo trovo»: si riporta sotto gli occhi, e il passo continua
        return {"ok": True, "esito": "trova" if m.get("guida") and b._js(m, chiama("trova"), 8) else "niente"}
    qui, m["guida"] = m.get("guida"), None
    if qui and qui.get("quadro"):   # nel riquadro di un altro sito c'e' ancora chi ascolta: il primo Invio sarebbe il suo
        _pulisci(b, m, qui)
    if che == "fine":   # da qui quella pagina e' dell'utente: Jack non la chiude, e per aprire un altro sito ne usa una nuova
        di_jack = bool(a.get("di_jack") or a.get("tocca_a_lui"))
        m["guidata"], m["dell_utente"] = False, bool(m.get("dell_utente")) if di_jack else True   # dentro a un lavoro di Jack la pagina torna com'era: sua, se l'aveva aperta lui
        if di_jack:
            b.torna_a_jack(m, aspetta=bool(a.get("tocca_a_lui")))
        if m.get("dove"):
            b.pannello.fine_guida(m["chat"])
    ferma = che == "fine" and _stampa_ancora(b)   # la pagina lo fara' quando chiude la finestra per stampare: qui non si aspetta
    try:
        if a.get("testo"):
            b._js(m, chiama("attesa", {"testo": str(a["testo"])[:120], "ok": che == "fine", "guai": bool(a.get("guai")), "tinta": str(a.get("tinta") or "") or _tinta()}), .6 if ferma else 8)
        else:
            b._js(m, chiama("togli"), .6 if ferma else 8)
    except b.Domanda:   # la pagina aspetta una risposta: il disegno se ne va da solo
        pass
    except b.ErroreBrowser:
        if not ferma:
            raise
    return {"ok": True, "esito": che}
