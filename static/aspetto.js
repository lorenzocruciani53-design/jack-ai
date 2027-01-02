// Aspetto di Jack: poche scelte semplici, salvate nel browser (ogni dispositivo ha le sue).
//  - tema: chiaro, scuro o automatico (segue il telefono/computer)
//  - colore dell'app: pulsanti, link, interruttori
//  - colore dei miei messaggi: la bolla dei messaggi che mandi
//  - dimensione del testo
// I colori di base (sfondi, testi, bordi) stanno in style.css: qui si impostano solo
// le variabili che dipendono dalle scelte. Caricato da chat.html e condiviso.html.

const CHIAVE_ASPETTO = "jack_aspetto_v2";

// Computer (fisso o portatile, con mouse o touchpad) oppure telefono/tablet: lo si capisce dal
// dispositivo, non dalla larghezza. L'editor e il pannello Codice/Anteprima di Jack Code ci sono
// solo sui computer (classe «computer» su <html>, letta da style.css, code.js e jackcode.js).
const JACK_COMPUTER = (() => {
  const ua = navigator.userAgent || "";
  if (window.Capacitor?.isNativePlatform?.()) return false;
  if (/Android|iPhone|iPad|iPod|Mobile|Silk|Kindle|BlackBerry|Opera Mini|IEMobile/i.test(ua)) return false;
  if (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) return false; // iPad che si presenta come Mac
  return matchMedia("(pointer: fine)").matches || matchMedia("(any-pointer: fine)").matches;
})();
document.documentElement.classList.toggle("computer", JACK_COMPUTER);
// Su Android le emoji sono quelle di Jack (static/emoji.css): le prime pesano 400 KB, una volta sola, le altre si scaricano solo se compaiono.
if (/Android/i.test(navigator.userAgent)) {
  const emoji = document.createElement("link");
  emoji.rel = "stylesheet";
  emoji.href = "/static/emoji.css";
  document.head.append(emoji);
  document.documentElement.classList.add("emoji-jack");
}

// Una chat in un riquadro accanto alle altre (finestre.js) e' una pagina stretta, ma resta sul computer: i fogli che
// salgono dal basso, i tasti grandi e tutto quello che e' «da telefono» li' non c'entra. Le regole sulla larghezza si
// misurano quindi sulla pagina che contiene i riquadri, non sul riquadro: qui (l'ultimo script dopo gli stili) prima che
// si disegni qualcosa, e di nuovo se quella pagina cambia misura.
if (document.documentElement.classList.contains("finestra") && window.parent !== window) {
  try {
    const madre = window.parent;
    const regole = [];
    const cerca = (elenco) => {
      for (const r of elenco) {
        if (r instanceof CSSMediaRule && /width/.test(r.media.mediaText)) regole.push([r.media, r.media.mediaText]);
        else if (r instanceof CSSSupportsRule) cerca(r.cssRules);
      }
    };
    for (const foglio of document.styleSheets) cerca(foglio.cssRules);
    // Lo stesso per chi lo chiede da qui (matchMedia). Chi aspetta un cambiamento sta nel riquadro, non nella pagina intorno:
    // chiuso il riquadro non resta appeso niente.
    const proprio = window.matchMedia.bind(window), domande = new Set();
    window.matchMedia = (domanda) => {
      if (!/width/.test(domanda)) return proprio(domanda);
      const chi = new Set();
      const d = {
        media: domanda, get matches() { return madre.matchMedia(domanda).matches; },
        addEventListener: (_, f) => { chi.add(f); domande.add(d); }, removeEventListener: (_, f) => { chi.delete(f); },
        addListener: (f) => d.addEventListener("", f), removeListener: (f) => chi.delete(f),
        controlla() { if (d.prima !== d.matches) { d.prima = d.matches; for (const f of chi) f(d); } },
      };
      d.prima = d.matches;
      return d;
    };
    window.misuraSullaMadre = () => {
      for (const [regola, com] of regole) {
        const vale = madre.matchMedia(com).matches ? "all" : "(max-width: 0px)"; // la seconda non vale mai
        if (regola.mediaText !== vale) regola.mediaText = vale;
      }
      for (const d of domande) d.controlla();
    };
    window.misuraSullaMadre();
  } catch { /* la pagina intorno non e' Jack: resta com'e' */ }
}

// Colori dell'app: [id, nome, colore sul chiaro, colore sullo scuro]
const COLORI_APP = [
  ["blu", "Blu", "#2563eb", "#5b8def"],
  ["viola", "Viola", "#7c3aed", "#a78bfa"],
  ["verde", "Verde", "#15803d", "#4ade80"],
  ["arancione", "Arancione", "#ea580c", "#fb923c"],
  ["rosa", "Rosa", "#db2777", "#f472b6"],
  ["rosso", "Rosso", "#dc2626", "#f87171"],
  ["azzurro", "Azzurro", "#0e7490", "#22d3ee"],
  ["neutro", "Grafite", "#1f1f1f", "#ececec"],
];

// Colori dei miei messaggi: "grigio" = il colore dell'app, appena accennato (stile-base.css).
const COLORI_MESSAGGI = [
  ["grigio", "Tenue", null, null],
  ["blu", "Blu", "#2563eb", "#2f5fd0"],
  ["viola", "Viola", "#7c3aed", "#6d3fd1"],
  ["verde", "Verde", "#16a34a", "#15803d"],
  ["arancione", "Arancione", "#ea580c", "#c2410c"],
  ["rosa", "Rosa", "#db2777", "#be185d"],
  ["azzurro", "Azzurro", "#0891b2", "#0e7490"],
  ["rosso", "Rosso", "#dc2626", "#b91c1c"],
];

const DIMENSIONI_TESTO = [["piccolo", "Piccolo", 14.5], ["normale", "Normale", 16], ["grande", "Grande", 18]];

const PREDEFINITI = { tema: "auto", app: "blu", messaggi: "grigio", testo: "normale", animazioni: "on" };

// --- Utilità colore ---
function hexToRgb(hex) {
  let h = hex.replace("#", "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function luminanza(hex) {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// Bianco o quasi-nero, quello che si legge meglio sopra il colore.
function testoLeggibileSu(hex) {
  return luminanza(hex) > 0.4 ? "#111111" : "#ffffff";
}

// Dispositivo vecchio o lento: pochi core, poca memoria, o "riduci movimento" attivo.
const DISPOSITIVO_LEGGERO = (() => {
  try {
    const core = navigator.hardwareConcurrency || 8;
    const memoria = navigator.deviceMemory || 8;
    const ridotto = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    return ridotto || core <= 4 || memoria <= 3;
  } catch {
    return false;
  }
})();
window.JACK_DISPOSITIVO_LEGGERO = DISPOSITIVO_LEGGERO;
if (DISPOSITIVO_LEGGERO) document.documentElement.classList.add("leggero");

// --- Caricamento / salvataggio ---
function caricaAspetto() {
  let salvato = {};
  try {
    salvato = JSON.parse(localStorage.getItem(CHIAVE_ASPETTO) || "{}") || {};
  } catch {
    salvato = {};
  }
  const a = { ...PREDEFINITI, ...salvato };
  if (!["auto", "chiaro", "scuro"].includes(a.tema)) a.tema = PREDEFINITI.tema;
  if (!COLORI_APP.some(([id]) => id === a.app)) a.app = PREDEFINITI.app;
  if (!COLORI_MESSAGGI.some(([id]) => id === a.messaggi)) a.messaggi = PREDEFINITI.messaggi;
  if (!DIMENSIONI_TESTO.some(([id]) => id === a.testo)) a.testo = PREDEFINITI.testo;
  return a;
}

function salvaAspetto(a) {
  try {
    localStorage.setItem(CHIAVE_ASPETTO, JSON.stringify(a));
  } catch {
    /* navigazione privata o spazio pieno: vale comunque per questa sessione */
  }
}

const sistemaScuro = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
const eScuro = (a) => a.tema === "scuro" || (a.tema === "auto" && !!sistemaScuro?.matches);
// Jack aperto come app: sul telefono, col programma per computer (pywebview) o dalla schermata Home. Li' «Scarica l'app» non si dice.
window.dentroApp = () => !!(window.Capacitor || window.pywebview || navigator.standalone || window.matchMedia?.("(display-mode: standalone)").matches);
// L'app presa dal Play Store (app/play_store.py): li' non si compra niente, e prezzi e pulsanti per pagare non si vedono.
window.dalNegozio = () => navigator.userAgent.includes("JackNegozio");
// Una cosa da dire alle schede del Browser di Jack Code (desktop/jack_windows.py, Ponte.browser), da qualunque pagina di Jack: il ponte ce l'ha solo la
// pagina intera, non i riquadri, e arriva un attimo dopo di lei. Nel browser, e con un programma che non la capisce, non succede niente.
window.alProgramma = (comando) => new Promise((ok) => {
  const w = document.documentElement.classList.contains("finestra") ? window.parent : window;
  const di = () => Promise.resolve(w.pywebview.api.browser?.(comando)).then(ok, () => ok(null));
  if (w.pywebview?.api?.browser) di(); else w.addEventListener("pywebviewready", di, { once: true });
});
let coloraFinestra = () => {}; // la finestra del programma per PC: si puo' colorare solo da quando il ponte e' pronto
addEventListener("pywebviewready", () => coloraFinestra());

function applicaAspetto(a) {
  const radice = document.documentElement;
  const scuro = eScuro(a);
  radice.dataset.tema = scuro ? "scuro" : "chiaro";
  radice.style.colorScheme = scuro ? "dark" : "light";
  radice.dataset.animazioni = DISPOSITIVO_LEGGERO ? "off" : "on";

  const app = COLORI_APP.find(([id]) => id === a.app) || COLORI_APP[0];
  const accento = scuro ? app[3] : app[2];
  radice.style.setProperty("--accento", accento);
  radice.style.setProperty("--accento-testo", testoLeggibileSu(accento));

  // La bolla dei miei messaggi: tenue (dal CSS) oppure colorata, col testo che si legge.
  const msg = COLORI_MESSAGGI.find(([id]) => id === a.messaggi) || COLORI_MESSAGGI[0];
  if (msg[0] === "grigio") {
    radice.style.removeProperty("--bolla-utente");
    radice.style.removeProperty("--bolla-utente-testo");
  } else {
    const colore = scuro ? msg[3] : msg[2];
    radice.style.setProperty("--bolla-utente", colore);
    radice.style.setProperty("--bolla-utente-testo", testoLeggibileSu(colore));
  }

  // L'orbita dell'uso (uso.css) ha il colore che hai scelto: quello dell'app o, se hai cambiato solo quello, dei tuoi messaggi.
  const tuo = a.app === PREDEFINITI.app && COLORI_APP.find(([id]) => id === msg[0]) || app;
  radice.style.setProperty("--orbita", scuro ? tuo[3] : tuo[2]);

  const dim = DIMENSIONI_TESTO.find(([id]) => id === a.testo) || DIMENSIONI_TESTO[1];
  radice.style.setProperty("--dim-testo", `${dim[2]}px`);

  // Le barre del telefono (in alto con l'ora, in basso quella per chiudere l'app) prendono il colore dello sfondo. Nel
  // browser basta theme-color; nell'app Android le colora il guscio (IconaAppPlugin.barre): prima, col tema scuro, in
  // basso restava una striscia bianca (22/12). Un'app vecchia senza «barre» resta com'era.
  // Sul telefono sopra la barra c'e' il foglio (--bg, stile-base.css); al computer il cielo (--bg-lato).
  const cielo = /^\/(chat|code|team)\b/.test(location.pathname) && window.matchMedia("(min-width: 761px)").matches;
  const sfondo = cielo ? (scuro ? "#090b11" : "#edf0f7") : scuro ? "#11141c" : "#ffffff";
  const barra = () => {
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", sfondo);
    try {
      if (window.parent === window) window.Capacitor?.Plugins?.IconaApp?.barre?.({ scuro, colore: sfondo })?.catch?.(() => {});
    } catch { /* non e' l'app */ }
  };
  barra();
  // Sul PC lo stesso per la barra della finestra, che la prossima volta si apre gia' in questo tema (desktop/sigla.py).
  coloraFinestra = () => window.pywebview?.api?.barre?.({ scuro, auto: a.tema === "auto", accento })?.catch?.(() => {});
  coloraFinestra();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", barra, { once: true });
}

// Applica subito, appena il file è letto (prima ancora del resto della pagina).
applicaAspetto(caricaAspetto());

// Arrivando da un'altra pagina di Jack (Chat <-> Code) il primo disegno e' gia' quello finito: il browser tiene a schermo la
// pagina di prima finche' questa non e' pronta fino a #prima-vista (chat.html). Prima si vedevano comparire uno alla
// volta il menu vuoto, l'elenco, i messaggi. Aprendo l'app invece no: c'e' la sigla, che deve vedersi subito.
try {
  if (!document.body && /^\/(chat|code)$/.test(location.pathname) && sessionStorage.getItem("jack_apertura") === "1") {
    const aspetta = document.createElement("link");
    aspetta.rel = "expect";
    aspetta.href = "#prima-vista";
    aspetta.setAttribute("blocking", "render");
    document.head.append(aspetta);
  }
  // Il passaggio da Chat a Code al computer (passaggio.js): menu fermo, casella che scivola, contenuto che entra di lato.
  const verso = sessionStorage.getItem("jack-passa");
  if (verso) {
    sessionStorage.removeItem("jack-passa");
    document.documentElement.classList.add("passa");
    document.documentElement.dataset.verso = verso;
  }
  // Venendo dall'altra pagina di Jack quello che c'e' da vedere c'era gia': niente entrate da capo (moto.css).
  const da = document.referrer && new URL(document.referrer);
  if (da && da.origin === location.origin && /^\/(chat|code)$/.test(da.pathname) && /^\/(chat|code)$/.test(location.pathname)) {
    document.documentElement.classList.add("arrivo"); // (resta: toglierla farebbe ripartire le entrate)
  }
  const finito = () => { document.documentElement.classList.remove("passa"); delete document.documentElement.dataset.verso; };
  addEventListener("pagereveal", (e) => {
    if (!e.viewTransition) return finito();
    e.viewTransition.ready.catch(() => { /* saltata: la pagina c'e' lo stesso */ });
    if (DISPOSITIVO_LEGGERO) e.viewTransition.skipTransition();
    e.viewTransition.finished.then(finito, finito);
  });
  setTimeout(() => { if (!("onpagereveal" in window)) finito(); }, 0);
} catch { /* modalita' privata o browser vecchio: la pagina si apre come sempre */ }

// Tema automatico: segue il sistema anche mentre Jack è aperto.
sistemaScuro?.addEventListener?.("change", () => {
  const a = caricaAspetto();
  if (a.tema === "auto") applicaAspetto(a);
});

// Cambi l'aspetto in una scheda: le altre schede di Jack aperte lo seguono subito.
window.addEventListener("storage", (e) => {
  if (e.key === CHIAVE_ASPETTO) {
    applicaAspetto(caricaAspetto());
    window.dispatchEvent(new Event("jack-aspetto-esterno"));
  }
});

// --- Icona dell'app (scheda del browser e schermata Home) ---------------------------------
// La scelta vive nelle preferenze dell'account; qui se ne tiene una copia per mostrarla
// subito, prima che arrivi la risposta del server.
const CHIAVE_ICONA = "jack_icona_app";
const ICONE_VALIDE = /^[a-z]{3,30}$/;

function applicaIconaApp(id) {
  const scelta = ICONE_VALIDE.test(id || "") ? id : "atomo";
  try { localStorage.setItem(CHIAVE_ICONA, scelta); } catch { /* modalita' privata */ }
  const predefinita = scelta === "atomo";
  const favicon = predefinita ? "/static/icons/jack-favicon.png" : `/static/icons/app/${scelta}-64.png`;
  const home = predefinita ? "/static/icons/jack-apple-180.png" : `/static/icons/app/${scelta}-180.png`;
  document.querySelectorAll('link[rel="icon"]').forEach((l) => { if (!l.href.includes(favicon)) l.href = favicon; });
  document.querySelectorAll('link[rel="apple-touch-icon"]').forEach((l) => { if (!l.href.includes(home)) l.href = home; });
  // App Android: l'icona sulla schermata Home cambia quando esci dall'app.
  try { window.Capacitor?.Plugins?.IconaApp?.imposta({ id: scelta }); } catch { /* app vecchia senza plugin */ }
}
window.applicaIconaApp = applicaIconaApp;

try {
  const salvata = localStorage.getItem(CHIAVE_ICONA);
  if (salvata && salvata !== "atomo") applicaIconaApp(salvata);
} catch { /* niente */ }
