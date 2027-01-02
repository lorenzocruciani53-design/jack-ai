"""La Sfera e il motore unico (static/puntini-voce.js, 22/12): JackAnima esiste, chiama le funzioni a ogni fotogramma e
si ferma quando non c'e' niente da disegnare (niente controlli a tempo, niente fotogrammi chiesti a vuoto); una sfera
spenta, nascosta, fuori schermo o tolta dalla pagina non tiene sveglio niente; una sfera nascosta che compare e' gia'
disegnata (B4); il regolatore abbassa la qualita' coi fotogrammi lenti; con «riduci movimento» la sfera non gira (B8);
anello del silenzio, nuvola neutra mentre ascolta e tema chiaro/scuro; PuntiniVoce.adatta() da' almeno 3:1 davanti nel
tema chiaro per le 8 voci di app/voce.py. Chrome senza finestra pilotato da DevTools (il movimento ridotto e' quello
vero, emulato dal browser); senza browser la parte sulla pagina si salta. Niente rete e niente servizi veri."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import ast
import asyncio
import colorsys
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


SORGENTE = (RADICE / "static" / "puntini-voce.js").read_text(encoding="utf-8")

# --- Il file: niente nomi di servizi di AI, niente controllo a tempo, disegno senza oggetti nuovi ---
marche = re.compile(r"claude|anthropic|gemini|google|chatgpt|\bgpt|openai|groq|grok|mistral|whisper|cloudflare|llama|deepseek|copilot", re.I)
trovate = [f"{i + 1}: {r.strip()[:70]}" for i, r in enumerate(SORGENTE.split("\n")) if marche.search(r)]
chk("puntini-voce.js: nessun nome di servizi di AI, nemmeno nei commenti", not trovate, trovate[:3])
chk("niente piu' «setTimeout(avvia, 400)»: a riposo il motore non si sveglia da solo (B5)", "setTimeout" not in SORGENTE)
chk("niente getBoundingClientRect a ogni fotogramma: la visibilita' arriva da un IntersectionObserver",
    "getBoundingClientRect" not in SORGENTE and "IntersectionObserver" in SORGENTE)
chk("posizioni in Float32Array, niente fuori.push / fuori.sort", "Float32Array" in SORGENTE and "fuori.push" not in SORGENTE and "fuori.sort" not in SORGENTE)
chk("l'alone si prepara una volta fuori schermo (un solo createRadialGradient, in alone())",
    SORGENTE.count("createRadialGradient") == 1 and "function alone(" in SORGENTE and "drawImage" in SORGENTE)
chk("il contratto c'e': JackAnima (aggiungi, sveglia, qualita, fermo) e la sfera (anello, disegnaUnaVolta, voce, adatta)",
    all(p in SORGENTE for p in ("window.JackAnima = {", "aggiungi, sveglia", "get qualita()", "get fermo()", "anello(frazione)",
                                "disegnaUnaVolta()", "voce(fn)", "window.PuntiniVoce.adatta = adatta")))
chk("il sito usa ancora stato, livello, colori e attivo", all(m in SORGENTE for m in ("stato(s) {", "livello(v) {", "colori([a, b] = []) {", "attivo(si) {")))

# --- I colori delle 8 voci (app/voce.py), adattati come nel §12: lo stesso calcolo, fatto qui in Python ---
albero = ast.parse((RADICE / "app" / "voce.py").read_text(encoding="utf-8"))
VOCI = next(ast.literal_eval(n.value) for n in albero.body
            if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "VOCI" for t in n.targets))
chk("app/voce.py ha 8 voci con due colori", len(VOCI) == 8 and all(len(v["colori"]) == 2 for v in VOCI), len(VOCI))
FONDI = {"chiaro": "#ffffff", "scuro": "#11141c", "chiamata": "#101012"}
TABELLA = {"Sofia": "#9b83ea", "Giulia": "#f1627f", "Marta": "#f86800", "Elena": "#5a6cf0",  # §12, «Davanti» nel chiaro; Marta e Marco un filo piu' accesi da quando il fondo e' bianco (31/12/2026)
           "Luca": "#38a397", "Marco": "#2f9be5", "Pietro": "#3a2f8f", "Nico": "#e8458b"}


def rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def esa(c):
    return "#" + "".join(f"{int(max(0, min(255, v))):02x}" for v in c)


def lum(c):
    o = [v / 255 for v in c]
    o = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in o]
    return 0.2126 * o[0] + 0.7152 * o[1] + 0.0722 * o[2]


def contrasto(a, b):
    la, lb = lum(rgb(a) if isinstance(a, str) else a), lum(rgb(b) if isinstance(b, str) else b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def verso(c, fondo, minimo, passo):
    h, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c])
    while True:
        x = [int(v * 255 + 0.5) for v in colorsys.hls_to_rgb(h, l, s)]
        if contrasto(x, fondo) >= minimo or (l <= 0.05 if passo < 0 else l >= 0.95):
            return x
        l += passo


def atteso(a, b, tema):
    A, B, F = rgb(a), rgb(b), rgb(FONDI[tema])
    if tema == "chiaro":
        d, r = (A, B) if lum(A) <= lum(B) else (B, A)
        return [esa(verso(d, F, 3, -0.01)), esa(verso(r, F, 1.6, -0.01))]
    return [esa(verso(A, F, 3, 0.01)), esa(verso(B, F, 1.8, 0.01))]


for v in VOCI:
    d, _ = atteso(*v["colori"], "chiaro")
    chk(f"{v['nome']}: il calcolo in Python ritrova il colore davanti della tabella del §12 ({TABELLA.get(v['nome'])})", d == TABELLA.get(v["nome"]), d)

# --- La pagina di prova: puntini-voce.js dentro la pagina, piu' i contatori dei fotogrammi chiesti e dei timer ---
PAGINA = r"""<!DOCTYPE html>
<html lang="it" data-tema="chiaro"><head><meta charset="utf-8"><title>Sfera</title>
<style>
  body { margin: 0; background: #ffffff; }
  .riga { display: flex; flex-wrap: wrap; gap: 8px; }
  canvas { display: block; width: 240px; height: 240px; }
  #g { position: absolute; top: 3000px; left: 0; }
</style></head><body>
<div class="riga"><canvas id="a"></canvas><canvas id="d"></canvas><canvas id="e"></canvas><canvas id="f"></canvas></div>
<div id="nascosto" hidden><canvas id="b"></canvas></div>
<div id="via"><canvas id="h"></canvas></div>
<canvas id="g"></canvas>
<script>
(() => {
  const rafVero = window.requestAnimationFrame.bind(window), timerVero = window.setTimeout.bind(window);
  window.__raf = 0; window.__timer = 0;
  window.requestAnimationFrame = function (f) { window.__raf++; return rafVero(f); };
  window.setTimeout = function (...a) { window.__timer++; return timerVero(...a); };
  window.__aspetta = (ms) => new Promise((r) => timerVero(r, ms));
  window.__fotogrammi = (n) => new Promise((r) => { const g = () => (--n <= 0 ? r() : rafVero(g)); rafVero(g); });
})();
</script>
<script>
__SORGENTE__
//# sourceURL=puntini-voce.js
</script>
<script>
(() => {
  const $ = (id) => document.getElementById(id);
  const dati = (c) => c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
  const pieni = (c) => { const d = dati(c); let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 8) n++; return n; };
  const impronta = (c) => { const d = dati(c); let h = 7; for (let i = 0; i < d.length; i += 3) h = (h * 31 + d[i]) | 0; return c.width + "x" + c.height + ":" + h; };
  // Il colore medio dei puntini (pesato sull'opacita') e quanti pixel sono colorati (non grigi)
  const tinta = (c) => {
    const d = dati(c); let r = 0, g = 0, b = 0, a = 0, n = 0, colorati = 0;
    for (let i = 0; i < d.length; i += 4) {
      const al = d[i + 3]; if (al < 40) continue;
      n++; r += d[i] * al; g += d[i + 1] * al; b += d[i + 2] * al; a += al;
      if (Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]) > 40) colorati++;
    }
    return { lum: a ? (0.2126 * r + 0.7152 * g + 0.0722 * b) / a : -1, colorati: n ? colorati / n : 0, n };
  };
  // L'opacita' piu' alta attorno a un punto (x, y), in un quadrato di 7 pixel
  const alfa = (c, x, y) => {
    const d = c.getContext("2d").getImageData(Math.round(x) - 3, Math.round(y) - 3, 7, 7).data; let m = 0;
    for (let i = 3; i < d.length; i += 4) m = Math.max(m, d[i]); return m;
  };
  const sfere = {};
  window.PROVE = {
    async motore() {
      const r = [], A = window.JackAnima;
      r.push([!!A && typeof A.aggiungi === "function" && typeof A.sveglia === "function", "JackAnima esiste, con aggiungi e sveglia"]);
      r.push([[0, 1, 2].includes(A.qualita), "qualita vale 0, 1 o 2", A.qualita]);
      r.push([A.fermo === false && A.ridotto === false, "senza «riduci movimento» fermo e' false", A.fermo]);
      let n = 0, dtMin = 9, dtMax = -9, giusti = true, vuole = true;
      const fn = (dt, ora, q) => { n++; dtMin = Math.min(dtMin, dt); dtMax = Math.max(dtMax, dt); giusti = giusti && [0, 1, 2].includes(q) && ora > 0; return vuole; };
      const togli = A.aggiungi(fn);
      await __fotogrammi(12);
      r.push([n >= 6, "una funzione aggiunta gira a ogni fotogramma", n]);
      r.push([dtMin >= 0 && dtMax <= 0.05 && giusti, "dt tra 0 e 0,05 s, ora e q giusti", [dtMin, dtMax]]);
      vuole = false; await __fotogrammi(3);
      const fermo = n, raf = __raf, timer = __timer;
      await __aspetta(600);
      r.push([n === fermo, "se restituisce false esce dal ciclo", n - fermo]);
      r.push([__raf === raf && !A.acceso, "nessuno ha da fare: nessun fotogramma chiesto, il ciclo dorme", __raf - raf]);
      r.push([__timer === timer, "e nessun controllo a tempo mentre dorme (prima: ogni 400 ms, per sempre)", __timer - timer]);
      vuole = true; A.sveglia(); await __fotogrammi(4);
      r.push([n > fermo, "sveglia() lo fa rientrare", n - fermo]);
      togli(); await __fotogrammi(2);
      const tolto = n; await __fotogrammi(4);
      r.push([n === tolto, "togli() lo toglie", n - tolto]);
      let altra = 0;
      const t1 = A.aggiungi(() => { throw new Error("errore di prova voluto"); }), t2 = A.aggiungi(() => ++altra < 6);
      await __fotogrammi(10); t1(); t2();
      r.push([altra >= 6, "un errore in una funzione non ferma le altre", altra]);
      await __fotogrammi(2);
      const raf2 = __raf; await __aspetta(300);
      r.push([__raf === raf2, "dopo, il ciclo torna a dormire", __raf - raf2]);
      return r;
    },
    async sfera() {
      const r = [], a = $("a");
      const s = sfere.a = PuntiniVoce(a, { colori: ["#ffb37a", "#f2708a"], stato: "parla" });
      r.push([["stato", "livello", "colori", "attivo", "anello", "disegnaUnaVolta", "voce"].every((m) => typeof s[m] === "function"), "la sfera ha i comandi di prima e quelli nuovi"]);
      await __fotogrammi(4);
      r.push([pieni(a) > 300, "la sfera si disegna", pieni(a)]);
      const i1 = impronta(a); await __aspetta(250);
      r.push([impronta(a) !== i1, "senza «riduci movimento» la sfera gira e respira"]);
      s.livello(0.8); s.colori(["#2255ff", "#2255ff"]); await __aspetta(450);
      r.push([tinta(a).colorati > 0.5, "colori() e livello() come prima (il sito)", tinta(a)]);
      s.attivo(false); await __fotogrammi(3);
      const raf = __raf; await __aspetta(500);
      r.push([__raf === raf && !JackAnima.acceso, "attivo(false): il ciclo si ferma", __raf - raf]);
      s.attivo(true); await __fotogrammi(3);
      r.push([__raf > raf, "attivo(true): riparte"]);
      s.attivo(false);
      // nascosta (display: none): non tiene sveglio il ciclo; appena compare e' gia' disegnata
      const b = $("b"), s2 = PuntiniVoce(b, { colori: ["#9ad0ff", "#5a6cf0"], stato: "parla" });
      await __fotogrammi(4);
      const raf2 = __raf; await __aspetta(500);
      r.push([__raf === raf2, "una sfera nascosta non tiene sveglio il ciclo", __raf - raf2]);
      // Quello che c'e' nel canvas quando arriva la misura nuova e' quello che lo schermo mostra in quel fotogramma
      const visto = new Promise((ok) => {
        const o = new ResizeObserver((v) => { if (v[0].contentRect.width > 0) { o.disconnect(); ok(pieni(b)); } });
        o.observe(b);
      });
      $("nascosto").hidden = false;
      const subito = await visto;
      r.push([subito > 300, "una sfera nascosta che compare e' gia' disegnata nel primo fotogramma in cui si vede (B4: prima fino a 400 ms vuota)", subito]);
      // sparisce e ricompare con la stessa misura (lo schermo della voce chiuso e riaperto): niente fotogramma vecchio
      const zero = new Promise((ok) => { const o = new ResizeObserver((v) => { if (!v[0].contentRect.width) { o.disconnect(); ok(); } }); o.observe(b); });
      $("nascosto").hidden = true; await zero; await __fotogrammi(3);
      const vecchia = impronta(b);
      const rivista = new Promise((ok) => { const o = new ResizeObserver((v) => { if (v[0].contentRect.width > 0) { o.disconnect(); ok(impronta(b)); } }); o.observe(b); });
      $("nascosto").hidden = false;
      r.push([(await rivista) !== vecchia, "riaperta con la stessa misura si ridisegna subito, senza mostrare il fotogramma di quando si era chiusa"]);
      s2.attivo(false);
      // una sfera nuova sullo stesso canvas prende il posto della vecchia, e il vecchio riferimento non gliela riprende
      const x = document.createElement("canvas"); x.style.cssText = "width:120px;height:120px"; document.body.append(x);
      const v1 = PuntiniVoce(x, { colori: ["#ff2020", "#ff2020"], stato: "parla" });
      const contaPrima = PuntiniVoce.quante;
      const v2 = PuntiniVoce(x, { colori: ["#2040ff", "#2040ff"], stato: "parla" });
      v1.attivo(true); v1.stato("pensa"); v1.disegnaUnaVolta(); await __fotogrammi(6);
      const px = dati(x); let rossi = 0, blu = 0;
      for (let i = 0; i < px.length; i += 4) if (px[i + 3] > 40) { if (px[i] > px[i + 2] + 60) rossi++; else if (px[i + 2] > px[i] + 60) blu++; }
      r.push([PuntiniVoce.quante === contaPrima && blu > 50 && rossi === 0, "una sfera nuova sullo stesso canvas sostituisce la vecchia, che non lo riprende", [contaPrima, PuntiniVoce.quante, blu, rossi]]);
      v2.attivo(false); x.remove();
      // fuori dallo schermo: dorme
      const s3 = PuntiniVoce($("g"), { colori: ["#9ad0ff", "#5a6cf0"], stato: "parla" });
      await __fotogrammi(4);
      const raf3 = __raf; await __aspetta(500);
      r.push([__raf === raf3, "una sfera fuori dallo schermo non tiene sveglio il ciclo", __raf - raf3]);
      // tolta dalla pagina: si libera (la galleria delle voci rifà le carte a ogni apertura)
      const sh = PuntiniVoce($("h"), { colori: ["#9ad0ff", "#5a6cf0"], stato: "riposo", attivo: false });
      sh.disegnaUnaVolta();
      await __fotogrammi(3);
      r.push([pieni($("h")) > 300, "disegnaUnaVolta() disegna anche una sfera spenta", pieni($("h"))]);
      const prima = PuntiniVoce.quante;
      $("via").remove(); await __fotogrammi(3); await __aspetta(50);
      r.push([PuntiniVoce.quante === prima - 1, "un canvas tolto dalla pagina libera la sua sfera", [prima, PuntiniVoce.quante]]);
      return r;
    },
    async tema() {
      const r = [], d = $("d");
      const s = sfere.d = PuntiniVoce(d, { colori: ["#b8f0ff", "#4aa8e8"], stato: "ascolto", tema: "auto" });
      await __fotogrammi(4); await __aspetta(100);
      const w = d.width, lato = Math.min(d.width, d.height);
      let t = tinta(d);
      r.push([t.n > 200 && t.colorati < 0.05 && t.lum < 60, "tema chiaro, mentre ascolta: la nuvola e' neutra, del colore del testo", t]);
      // l'anello del silenzio: da ore 12 in senso orario; al 60% copre ore 3 ma non ore 9
      const ra = Math.min(lato * 0.5 - 1.5, lato * 0.36 * (1.4 / 1.9) * 1.45), cx = w / 2, cy = d.height / 2;
      const primaAnello = alfa(d, cx, cy - ra);
      s.anello(0.6); await __fotogrammi(14);
      r.push([primaAnello === 0 && alfa(d, cx, cy - ra) > 40 && alfa(d, cx + ra, cy) > 40 && alfa(d, cx - ra, cy) === 0,
        "anello(0,6): l'arco parte da ore 12 e gira in senso orario", [primaAnello, alfa(d, cx, cy - ra), alfa(d, cx + ra, cy), alfa(d, cx - ra, cy)]]);
      s.anello(null); await __aspetta(250);
      r.push([alfa(d, cx, cy - ra) === 0, "anello(null): l'anello sparisce", alfa(d, cx, cy - ra)]);
      s.stato("parla"); await __aspetta(500);
      t = tinta(d);
      r.push([t.colorati > 0.5, "in «parla» la nuvola prende i colori della voce", t]);
      document.documentElement.dataset.tema = "scuro"; s.stato("ascolto"); await __aspetta(500);
      t = tinta(d);
      r.push([t.colorati < 0.05 && t.lum > 150, "tema scuro (html[data-tema]): la nuvola neutra diventa chiara", t]);
      let livelli = 0;
      s.voce(() => { livelli++; return 0.5; }); s.stato("parla"); await __fotogrammi(6);
      r.push([livelli >= 4, "voce(fn): in «parla» il livello si legge a ogni fotogramma", livelli]);
      s.voce(null); document.documentElement.dataset.tema = "chiaro";
      s.attivo(false);
      // in chiamata la scena e' sempre scura: anche col tema chiaro la nuvola neutra e' chiara
      const k = document.createElement("div"), kc = document.createElement("canvas");
      k.className = "chiamata"; kc.style.cssText = "width:160px;height:160px"; k.append(kc); document.body.append(k);
      const sk = PuntiniVoce(kc, { colori: ["#8a7cf0", "#3a2f8f"], stato: "ascolto", tema: "auto" });
      await __fotogrammi(4); await __aspetta(100);
      t = tinta(kc);
      r.push([t.n > 50 && t.colorati < 0.05 && t.lum > 150, "in chiamata (scena sempre scura) la nuvola neutra e' chiara anche col tema chiaro", t]);
      sk.attivo(false); k.remove();
      return r;
    },
    async regolatore() {
      const A = JackAnima;
      A.qualita = null;
      const prima = A.qualita;
      const lento = A.aggiungi(() => { const t = performance.now(); while (performance.now() - t < 30); return true; });
      await __aspetta(5000);
      const dopo = A.qualita;
      lento();
      A.qualita = 2;
      return [[prima === 0 || dopo < prima, "fotogrammi lenti: il regolatore abbassa la qualita'", [prima, dopo]]];
    },
    async misura(q, giri) {
      const A = JackAnima;
      A.qualita = q;
      Object.values(sfere).forEach((s) => s.attivo(false));
      // un canvas nuovo da 300 px come la sfera dello schermo della voce; quello di prima si libera da solo
      const nuovo = document.createElement("canvas"); nuovo.id = "e"; nuovo.style.cssText = "width:300px;height:300px"; $("e").replaceWith(nuovo);
      const s = sfere.e = PuntiniVoce(nuovo, { colori: ["#ffb37a", "#f2708a"], stato: "parla", attivo: false });
      s.disegnaUnaVolta(); await __fotogrammi(3);
      for (let i = 0; i < 20; i++) s.disegnaUnaVolta();
      const t0 = performance.now();
      for (let i = 0; i < giri; i++) s.disegnaUnaVolta();
      return { ms: (performance.now() - t0) / giri, lato: nuovo.width, qualita: A.qualita, dpr: devicePixelRatio };
    },
    async ridotto() {
      const r = [], A = JackAnima, f = $("f");
      r.push([A.fermo === true && A.ridotto === true, "con «riduci movimento» JackAnima.fermo e' true"]);
      const s = PuntiniVoce(f, { colori: ["#ffb37a", "#f2708a"], stato: "parla" });
      await __fotogrammi(4); await __aspetta(150);
      const i1 = impronta(f); await __aspetta(400);
      r.push([pieni(f) > 300 && impronta(f) === i1, "con «riduci movimento» la sfera c'e' ma non gira (B8)", pieni(f)]);
      const raf = __raf; await __aspetta(400);
      r.push([__raf === raf, "e dopo il disegno il ciclo si ferma", __raf - raf]);
      s.stato("pausa"); await __aspetta(400);
      const i2 = impronta(f);
      r.push([i2 !== i1, "cambiando stato si ridisegna"]);
      await __aspetta(300);
      r.push([impronta(f) === i2, "poi resta ferma"]);
      s.stato("ascolto"); await __aspetta(400);
      const i3 = impronta(f); s.livello(1); await __fotogrammi(6); s.livello(0.2); await __fotogrammi(6);
      r.push([impronta(f) === i3, "niente scala col livello"]);
      // una sfera che girava gia' si ferma anche lei
      sfere.a.attivo(true); await __aspetta(400);
      const i4 = impronta($("a")); await __aspetta(300);
      r.push([impronta($("a")) === i4, "una sfera che girava prima si ferma"]);
      sfere.a.attivo(false);
      return r;
    },
    adatta(voci) {
      return voci.map(([a, b]) => ({ chiaro: PuntiniVoce.adatta([a, b], "chiaro"), scuro: PuntiniVoce.adatta([a, b], "scuro"), chiamata: PuntiniVoce.adatta([a, b], "chiamata") }));
    },
  };
})();
</script>
</body></html>"""


def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if _pl.Path(scelto).exists() else None
    candidati = []
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            candidati += [_pl.Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe",
                          _pl.Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"]
    candidati += [_pl.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                  _pl.Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for c in candidati:
        if c.exists():
            return str(c)
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"):
        trovato = shutil.which(nome)
        if trovato:
            return trovato
    return None


SENZA_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


async def sulla_pagina(ws_url, pagina_uri):
    import websockets
    try:
        conn = websockets.connect(ws_url, max_size=None, proxy=None)
    except TypeError:  # versioni vecchie, senza proxy
        conn = websockets.connect(ws_url, max_size=None)
    async with conn as ws:
        n, attese, errori = 0, {}, []

        async def leggi():
            async for messaggio in ws:
                m = json.loads(messaggio)
                if "id" in m:
                    f = attese.pop(m["id"], None)
                    if f and not f.done():
                        f.set_result(m)
                elif m.get("method") == "Runtime.exceptionThrown":
                    d = m["params"]["exceptionDetails"]
                    testo = (d.get("exception") or {}).get("description") or d.get("text", "")
                    if "errore di prova voluto" not in testo:
                        errori.append(f"{testo[:200]} ({d.get('url', '')[-40:]}:{d.get('lineNumber')})")
        lettore = asyncio.create_task(leggi())

        async def manda(metodo, **par):
            nonlocal n
            n += 1
            f = asyncio.get_running_loop().create_future()
            attese[n] = f
            await ws.send(json.dumps({"id": n, "method": metodo, "params": par}))
            return await asyncio.wait_for(f, 90)

        async def valuta(espressione):
            r = await manda("Runtime.evaluate", expression=espressione, awaitPromise=True, returnByValue=True)
            ris = r.get("result", {})
            if "exceptionDetails" in ris:
                d = ris["exceptionDetails"]
                return {"errore": ((d.get("exception") or {}).get("description") or d.get("text", ""))[:300]}
            return ris.get("result", {}).get("value")

        try:
            await manda("Runtime.enable")
            await manda("Page.enable")
            await manda("Page.navigate", url=pagina_uri)
            for _ in range(100):
                await asyncio.sleep(0.1)
                if await valuta("document.readyState === 'complete' && typeof PROVE === 'object'"):
                    break
            esiti = {}
            for fase in ("motore", "sfera", "tema", "regolatore"):
                esiti[fase] = await valuta(f"PROVE.{fase}()")
            # La misura come su un telefono (densita' 2): un disegno della sfera, livello 2 e livello 0. Col processore
            # rallentato da DevTools (6 volte) su questo PC carico i tempi saltano troppo: si moltiplica per 6 quello vero.
            esiti["misura"] = {}
            await manda("Emulation.setDeviceMetricsOverride", width=1100, height=800, deviceScaleFactor=2, mobile=False)
            for q in (2, 0):
                esiti["misura"][q] = await valuta(f"PROVE.misura({q}, 300)")
            await manda("Emulation.clearDeviceMetricsOverride")
            await manda("Emulation.setEmulatedMedia", media="", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
            esiti["ridotto"] = await valuta("PROVE.ridotto()")
            esiti["adatta"] = await valuta("PROVE.adatta(" + json.dumps([v["colori"] for v in VOCI]) + ")")
            await asyncio.sleep(0.2)
            esiti["errori"] = errori
            try:
                await manda("Browser.close")
            except Exception:
                pass
            return esiti
        finally:
            lettore.cancel()


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
try:
    import websockets  # noqa: F401  (c'e' con uvicorn[standard])
except ImportError:
    websockets = None
if not browser or not websockets:
    print("SALTATA  nessun browser (Chrome o Edge) o niente websockets: la prova sulla pagina non e' stata fatta")
else:
    cartella = _pl.Path(tempfile.mkdtemp(prefix="jack-prova-sfera-"))
    profilo = cartella / "profilo"
    (cartella / "pagina.html").write_text(PAGINA.replace("__SORGENTE__", SORGENTE.replace("</script", "<\\/script")), encoding="utf-8")
    processo = subprocess.Popen([browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync",
                                 "--disable-background-networking", "--disable-component-update", "--disable-default-apps", "--mute-audio",
                                 "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                                 "--disable-backgrounding-occluded-windows", "--host-resolver-rules=MAP * ~NOTFOUND",
                                 "--remote-debugging-port=0", f"--user-data-dir={profilo}", "--window-size=1100,800", "about:blank"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    esiti = None
    try:
        porta = None
        for _ in range(150):
            try:
                porta = int((profilo / "DevToolsActivePort").read_text().split()[0])
                break
            except (OSError, ValueError, IndexError):
                time.sleep(0.1)
        pagina = None
        for _ in range(50):
            try:
                elenco = json.load(SENZA_PROXY.open(f"http://127.0.0.1:{porta}/json/list", timeout=2))
                pagina = next(p for p in elenco if p.get("type") == "page")
                break
            except Exception:
                time.sleep(0.1)
        if not porta or not pagina:
            print("SALTATA  il browser non si e' lasciato pilotare (DevTools): la prova sulla pagina non e' stata fatta")
        else:
            esiti = asyncio.run(asyncio.wait_for(sulla_pagina(pagina["webSocketDebuggerUrl"], (cartella / "pagina.html").as_uri()), 150))
    finally:
        # Il browser di prova si chiude sempre (anche se la prova si e' interrotta); con il PC carico ci puo' mettere un po'
        for attesa in (10, 20):
            try:
                processo.wait(timeout=attesa)
                break
            except subprocess.TimeoutExpired:
                processo.kill()
        if processo.poll() is None:
            print("NOTA  il browser di prova non si e' ancora chiuso del tutto")
        shutil.rmtree(cartella, ignore_errors=True)

    if esiti is not None:
        for fase in ("motore", "sfera", "tema", "regolatore", "ridotto"):
            righe = esiti.get(fase)
            if not isinstance(righe, list):
                chk(f"{fase}: la fase sulla pagina e' arrivata in fondo", False, righe)
                continue
            for riuscita, nome, *extra in righe:
                chk(f"{fase}: {nome}", riuscita, extra[0] if extra else "")
        misure = esiti.get("misura") or {}
        for q, m in misure.items():
            if isinstance(m, dict) and m.get("ms") is not None:
                print(f"NOTA  un disegno della sfera, livello {q}: {m['ms']:.3f} ms, circa {m['ms'] * 6:.2f} ms col processore 6 volte piu' lento"
                      f" (obiettivo {2 if q == 2 else 1} ms; canvas {m['lato']} px)")
            else:
                chk(f"misura livello {q}: arrivata", False, m)
        l2, l0 = misure.get(2) or {}, misure.get(0) or {}
        chk("densita' per livello: 2 pixel per punto al livello 2, 1 al livello 0 (canvas da 300 px)",
            l2.get("lato") == 600 and l0.get("lato") == 300, (l2.get("lato"), l0.get("lato")))
        chk("un disegno al livello 2 costa poco (meno di 1 ms a processore normale; l'obiettivo e' 2 ms a 6 volte piu' lento)",
            isinstance(l2.get("ms"), (int, float)) and l2["ms"] < 1, l2)
        colori = esiti.get("adatta")
        chk("PuntiniVoce.adatta risponde per le 8 voci", isinstance(colori, list) and len(colori) == len(VOCI), colori)
        if isinstance(colori, list) and len(colori) == len(VOCI):
            for v, c in zip(VOCI, colori):
                nome = v["nome"]
                chk(f"{nome}, tema chiaro: davanti almeno 3:1 sul fondo #ffffff ({c['chiaro'][0]}, {contrasto(c['chiaro'][0], FONDI['chiaro']):.2f}:1)",
                    contrasto(c["chiaro"][0], FONDI["chiaro"]) >= 3)
                chk(f"{nome}, tema chiaro: dietro almeno 1,6:1", contrasto(c["chiaro"][1], FONDI["chiaro"]) >= 1.6, c["chiaro"])
                for tema in ("scuro", "chiamata"):
                    chk(f"{nome}, {tema}: davanti almeno 3:1 e dietro almeno 1,8:1",
                        contrasto(c[tema][0], FONDI[tema]) >= 3 and contrasto(c[tema][1], FONDI[tema]) >= 1.8, c[tema])
                for tema in ("chiaro", "scuro", "chiamata"):
                    chk(f"{nome}, {tema}: gli stessi colori del calcolo in Python", c[tema] == atteso(*v["colori"], tema), (c[tema], atteso(*v["colori"], tema)))
                chk(f"{nome}, tema chiaro: davanti il colore della tabella del §12", c["chiaro"][0] == TABELLA.get(nome), c["chiaro"][0])
        chk("nessun errore non gestito nella pagina", not esiti.get("errori"), esiti.get("errori", [])[:3])

if browser and websockets and cartella.exists():  # se il browser teneva ancora dei file, un secondo tentativo
    time.sleep(1)
    shutil.rmtree(cartella, ignore_errors=True)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
