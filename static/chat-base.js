// Chat (1/5): stato della pagina e piccole utilita' (avvisi, api, menu a comparsa). Le parti si caricano in ordine.
const messaggiEl = document.getElementById("messaggi");
const formEl = document.getElementById("form-invio");
const inputEl = document.getElementById("input-messaggio");
const ALTEZZA_MAX_INPUT = 160; // deve restare uguale a max-height di #input-messaggio in style.css

// La casella di testo cresce con il contenuto (fino al massimo) invece di restare alta
// una riga sola con lo scorrimento interno: altrimenti scrivendo più di 2 righe non si
// riesce più a tornare su con il click a modificare quello che si era scritto prima,
// perché la parte sopra resta nascosta fuori dall'area visibile alta una riga.
// Quante volte si e' aperta, creata o scritta una chat: l'avvio (lento col server che si sveglia) non deve
// portarti in un'altra chat se nel frattempo ne hai aperta una o hai scritto (21/12: «passa da sola a un'altra chat»).
let mosseChat = 0;
function ridimensionaInputMessaggio() {
  if (!inputEl.value) { inputEl.style.height = ""; return; } // vuota: una riga, senza misurare (succede a ogni invio)
  inputEl.style.height = "auto";
  inputEl.style.height = Math.min(inputEl.scrollHeight, ALTEZZA_MAX_INPUT) + "px";
}
inputEl.addEventListener("input", ridimensionaInputMessaggio);
const btnMic = document.getElementById("btn-mic");
const btnAllega = document.getElementById("btn-allega");
const menuPiu = document.getElementById("menu-piu");
const inputFile = document.getElementById("input-file");
const allegatoAnteprima = document.getElementById("allegato-anteprima");
// Elenco dei file che l'utente sta per mandare: puo' essere anche piu' di una foto
// contemporaneamente (come nelle altre app di chat). Ogni elemento tiene anche l'URL temporaneo
// della miniatura, cosi' si puo' liberare dalla memoria quando il file viene rimosso.
let fileInAttesa = [];
const btnInvia = document.getElementById("btn-invia");
const sidebar = document.getElementById("sidebar");
const overlaySidebar = document.getElementById("overlay-sidebar");
const zonaHover = document.getElementById("zona-hover");
const btnMenu = document.getElementById("btn-menu");
const btnNuovaChat = document.getElementById("btn-nuova-chat");
const btnNuovaChatHeader = document.getElementById("btn-nuova-chat-header");
const btnBloccaOra = document.getElementById("btn-blocca-ora");
const elencoConversazioniEl = document.getElementById("elenco-conversazioni");
const btnProgetti = document.getElementById("btn-progetti"); // in alto: apre la pagina dei progetti
const paginaProgettiEl = document.getElementById("pagina-progetti");
const briciolaProgettoEl = document.getElementById("briciola-progetto");
const btnBloccati = document.getElementById("btn-bloccati");
const areaProtettaEl = document.getElementById("area-protetta");
const sidebarProtettaEl = document.getElementById("sidebar-protetta");
const pillProtetta = document.getElementById("pill-protetta");
const btnCerca = document.getElementById("btn-cerca");
const btnUtente = document.getElementById("btn-utente");

let conversazioneAttivaId = null;
// Quanti messaggi ha la conversazione aperta (serve per sapere "la posizione" di un
// messaggio quando lo si modifica o si rigenera la risposta).
let numMessaggi = 0;
let conversazioni = [];
let progetti = [];
// Jack Code e' un'app a parte (/code, accanto alla chat): stessa base, ma il suo
// menu (static/jackcode.js) e le sue sessioni; qui nelle chat le sessioni di codice non compaiono.
const APP_CODE = document.body.classList.contains("app-code");
const progettoDiCodice = (id) => !!id && progetti.some((p) => p.id === id && p.tipo === "codice");
const chatDiCodice = (c) => !!c && progettoDiCodice(c.project_id);
function apriHomeCode() {
  if (window.JackCode) window.JackCode.apriHome();
  else setTimeout(apriHomeCode, 30);
}
// La schermata iniziale di Jack Code: nessuna chat aperta finche' non si scrive.
window.svuotaChatAttiva = async () => {
  await scartaVuotaAttiva();
  conversazioneAttivaId = null;
  numMessaggi = 0;
  messaggiEl.innerHTML = "";
  areaProtettaEl.hidden = true;
  renderizzaConversazioni();
};
let statoPin = { impostato: false, sbloccato: false };
let memoriaPersistente = false;
const progettiAperti = new Set(JSON.parse(localStorage.getItem("jack_progetti_aperti") || "[]"));
const isMobile = () => window.matchMedia("(max-width: 760px)").matches;
// Questa chat e' gia' aperta in un riquadro accanto (finestre.js, solo sul computer)? Qui se ne mostra un'altra.
const chatAltrove = (id) => !!window.JackFinestre?.altrove(id);
const RIQUADRO = document.documentElement.classList.contains("finestra"); // questa pagina e' un riquadro accanto agli altri (finestre.js)
// Chi tiene insieme i riquadri, visto da qualunque di loro.
const riquadri = () => { try { return window.JackFinestre || (RIQUADRO && window.parent.JackFinestre) || null; } catch { return null; } };
// Questa chat e' in un riquadro stretto: codice, anteprima e lavagna non ci stanno di fianco, la coprono finche' non li chiudi.
// Quindi si aprono solo se li chiedi tu.
const riquadroStretto = () => (RIQUADRO ? window.innerWidth < 758 : document.documentElement.classList.contains("rq-media"));

function svg(contenuto) {
  return `<svg viewBox="0 0 24 24" class="icona">${contenuto}</svg>`;
}
const IC = {
  nuovoProgetto: svg('<rect x="3" y="3" width="7.5" height="7.5" rx="2.2"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="2.2"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="2.2"/><path d="M17.25 13.5v7.5M13.5 17.25H21"/>'),
  nuovaSessione: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>'),
  pin: svg('<line x1="12" y1="17" x2="12" y2="22"/><path d="M5 17h14v-1.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V6h1a2 2 0 0 0 0-4H8a2 2 0 0 0 0 4h1v4.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24z"/>'),
  blocco: svg('<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>'),
  progetto: svg('<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h3.6l2 2.2h7.4A2.5 2.5 0 0 1 21 9.7v7.8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>'),
  freccia: svg('<polyline points="9 18 15 12 9 6"/>'),
  accanto: svg('<rect x="3" y="4" width="18" height="16" rx="3"/><line x1="12" y1="4" x2="12" y2="20"/>'),
  codice: svg('<polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="13.5" y1="5" x2="10.5" y2="19"/>'),
  piu: svg('<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>'),
  altro: svg('<circle cx="5" cy="12" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="19" cy="12" r="1.2"/>'),
  matita: svg('<path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/>'),
  archivia: svg('<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v11a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8"/><path d="M10 12h4"/>'),
  cestino: svg('<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'),
  sposta: svg('<path d="M5 12h14"/><polyline points="12 5 19 12 12 19"/>'),
  scarica: svg('<path d="M12 3v12M7 10l5 5 5-5"/><path d="M5 21h14"/>'),
  sblocca: svg('<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>'),
  testo: svg('<line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="14" y2="18"/>'),
  impostazioni: svg('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h0a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h0a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v0a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'),
  voce: svg('<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>'),
  utente: svg('<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>'),
  esci: svg('<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>'),
  cerca: svg('<circle cx="11" cy="11" r="7.5"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>'),
  seleziona: svg('<path d="M4 7V4h16v3"/><path d="M9 20h6"/><path d="M12 4v16"/>'),
  copia: svg('<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'),
  rigenera: svg('<polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"/><path d="M20.49 15a9 9 0 0 1-14.85 3.36L1 14"/>'),
  controlla: svg('<polyline points="20 6 9 17 4 12"/>'),
  condividi: svg('<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>'),
};

// --- Piccole utilità: avvisi, API con gestione del PIN, menu a comparsa ---

let timerAvviso = null;
function avviso(testo, ms = 4500) {
  const el = document.getElementById("avviso");
  // Sempre appena sopra la casella, mai addosso: e' piu' alta con gli allegati, in fila e in Jack Code sul telefono.
  const casella = document.querySelector(".barra-inferiore")?.getBoundingClientRect();
  el.style.setProperty("--sopra", casella?.height && innerHeight - casella.bottom < 120 ? `${Math.round(innerHeight - casella.top + 8)}px` : "");
  // Con piu' chat aperte sta nel suo riquadro, non a cavallo di due.
  const nelRiquadro = casella?.width && document.documentElement.matches(".rq:not(.finestra, .rq-qui-nascosta)");
  el.style.left = nelRiquadro ? `${casella.left + casella.width / 2}px` : "";
  el.style.maxWidth = nelRiquadro ? `${Math.min(460, casella.width - 24)}px` : "";
  el.textContent = testo;
  el.classList.remove("esce");
  el.hidden = false;
  // ricomincia l'entrata anche se un avviso era gia' a schermo
  el.style.animation = "none"; void el.offsetWidth; el.style.animation = "";
  clearTimeout(timerAvviso);
  timerAvviso = setTimeout(togliAvviso, ms);
}
function togliAvviso() {
  const el = document.getElementById("avviso");
  if (el.hidden) return;
  clearTimeout(timerAvviso);
  el.classList.add("esce");
  timerAvviso = setTimeout(() => { el.hidden = true; el.classList.remove("esce"); }, 180);
}

// Finestre dell'app al posto di prompt() e confirm() di sistema: animate e coerenti con Jack.
// chiediTesto -> il testo scritto (o null se annullato); chiediConferma -> true/false.
function finestraApp(html) {
  const ov = document.createElement("div");
  ov.className = "overlay-conferma finestra-app";
  ov.innerHTML = `<div class="pannello-conferma" role="dialog" aria-modal="true">${html}</div>`;
  document.body.appendChild(ov);
  return ov;
}
function chiudiFinestraApp(ov) {
  ov.classList.add("esce");
  setTimeout(() => ov.remove(), 160);
}
window.chiediTesto = function ({ titolo = "", testo = "", valore = "", segnaposto = "", ok = "OK", controlla = null } = {}) {
  return new Promise((risolvi) => {
    const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const ov = finestraApp(`<h3>${esc(titolo)}</h3>${testo ? `<p>${esc(testo)}</p>` : ""}
      <form class="finestra-app-form"><input type="text" autocomplete="off" spellcheck="false" placeholder="${esc(segnaposto)}">
      <p class="errore-conferma" hidden></p>
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="submit" class="btn-confermo">${esc(ok)}</button></div></form>`);
    const campo = ov.querySelector("input");
    const errore = ov.querySelector(".errore-conferma");
    campo.value = valore;
    const fine = (v) => { document.removeEventListener("keydown", suEsc); chiudiFinestraApp(ov); risolvi(v); };
    const suEsc = (e) => { if (e.key === "Escape") fine(null); };
    document.addEventListener("keydown", suEsc);
    ov.addEventListener("mousedown", (e) => { if (e.target === ov) fine(null); });
    ov.querySelector(".btn-annulla").addEventListener("click", () => fine(null));
    ov.querySelector("form").addEventListener("submit", (e) => {
      e.preventDefault();
      const v = campo.value.trim();
      const problema = !v ? "Scrivi qualcosa." : controlla?.(v);
      if (problema) {
        errore.textContent = problema;
        errore.hidden = false;
        campo.classList.remove("scuoti"); void campo.offsetWidth; campo.classList.add("scuoti");
        return;
      }
      fine(v);
    });
    setTimeout(() => { campo.focus(); campo.select(); }, 30);
  });
};
window.chiediConferma = function ({ titolo = "Confermi?", testo = "", ok = "Conferma", pericolo = false } = {}) {
  return new Promise((risolvi) => {
    const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const ov = finestraApp(`${pericolo ? '<div class="finestra-app-icona pericolo"><svg viewBox="0 0 24 24" class="icona"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>' : ""}
      <h3>${esc(titolo)}</h3>${testo ? `<p>${esc(testo).replace(/\n/g, "<br>")}</p>` : ""}
      <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="button" class="btn-confermo${pericolo ? " btn-pericolo" : ""}">${esc(ok)}</button></div>`);
    const fine = (v) => { document.removeEventListener("keydown", suEsc); chiudiFinestraApp(ov); risolvi(v); };
    const suEsc = (e) => { if (e.key === "Escape") fine(false); };
    document.addEventListener("keydown", suEsc);
    ov.addEventListener("mousedown", (e) => { if (e.target === ov) fine(false); });
    ov.querySelector(".btn-annulla").addEventListener("click", () => fine(false));
    const btnOk = ov.querySelector(".btn-confermo");
    btnOk.addEventListener("click", () => fine(true));
    setTimeout(() => btnOk.focus(), 30);
  });
};

// Senza rete la richiesta non parte: al posto dell'errore si da' una risposta «non riuscita» (ok=false,
// status 0) con un testo leggibile, cosi' chi controlla r.ok mostra l'avviso e rimette le cose com'erano.
function rispostaSenzaRete() {
  const errore = "Connessione assente: riprova tra poco.";
  return {
    ok: false, status: 0, senzaRete: true, headers: new Headers(),
    json: async () => ({ error: errore }),
    text: async () => "",
    blob: async () => new Blob(),
    clone() { return this; },
  };
}

// Chiama l'API; se risponde 423 (chat/progetto bloccato) chiede il PIN e riprova una volta.
// Non va mai in errore per la rete: in quel caso torna rispostaSenzaRete().
async function api(url, opzioni = {}, riprova = true) {
  const o = { ...opzioni };
  if (o.json !== undefined) {
    o.method = o.method || "POST";
    o.headers = { "Content-Type": "application/json" };
    o.body = JSON.stringify(o.json);
    delete o.json;
  }
  let r;
  try {
    r = await fetch(url, o);
  } catch (e) {
    if (e?.name === "AbortError") throw e; // fermata apposta da chi l'ha chiesta
    return rispostaSenzaRete();
  }
  if (r.status === 423 && riprova) {
    if (await chiediPin()) return api(url, opzioni, false);
  }
  return r;
}

async function erroreDa(r) {
  const generico = r.status >= 500 ? "Jack ha avuto un problema: riprova tra poco." : "Non è andata: riprova.";
  try {
    return (await r.json()).error || generico;
  } catch {
    return generico;
  }
}

// Mette una frase nella lingua dell'app (static/lingua.js). Lo schermo si traduce da solo: questa serve dove la
// traduzione automatica non arriva (dentro i messaggi della chat, nei file scaricati, nel testo mandato a Jack).
// In italiano la frase resta com'e'.
function traduciFrase(frase) {
  return typeof window.traduciTesto === "function" ? window.traduciTesto(frase) : frase;
}

function chiudiMenu() {
  const m = document.getElementById("menu-contestuale");
  if (!m) return;
  m.removeAttribute("id"); // per il resto del codice e' gia' chiuso: resta solo la dissolvenza
  m.classList.add("esce");
  m._velo?.classList.add("esce");
  setTimeout(() => { m.remove(); m._velo?.remove(); }, m._velo ? 220 : 160);
}

// Un foglio che sale dal basso (telefono) si chiude anche trascinandolo giu' col dito.
function trascinaPerChiudere(foglio, chiudi) {
  let da = null;
  foglio.addEventListener("pointerdown", (e) => {
    da = e.pointerType !== "mouse" && foglio.scrollTop <= 0 ? { y: e.clientY, quando: e.timeStamp, giu: 0, preso: false } : null;
  });
  foglio.addEventListener("pointermove", (e) => {
    if (!da) return;
    da.giu = Math.max(0, e.clientY - da.y);
    if (!da.preso) {
      if (da.giu < 8) return;
      da.preso = true; // da qui e' un trascinamento: la voce sotto il dito non si preme piu'
      try { foglio.setPointerCapture(e.pointerId); } catch { /* il dito e' gia' via */ }
      foglio.style.transition = "none";
    }
    foglio.style.transform = `translateY(${da.giu}px)`;
  });
  const lascia = (e) => {
    if (!da?.preso) { da = null; return; }
    const veloce = da.giu / Math.max(1, e.timeStamp - da.quando) > 0.5;
    const via = e.type === "pointerup" && (da.giu > foglio.offsetHeight * 0.3 || (veloce && da.giu > 24));
    da = null;
    foglio.style.transition = "";
    foglio.style.transform = "";
    if (via) chiudi();
  };
  foglio.addEventListener("pointerup", lascia);
  foglio.addEventListener("pointercancel", lascia);
}

// Menu a comparsa. Col mouse si apre dove hai premuto; sul telefono sale dal basso come un foglio, con le voci comode
// da toccare e in cima (opz.titolo) il nome della cosa di cui si parla.
function mostraMenu(x, y, voci, { titolo = "" } = {}) {
  chiudiMenu();
  const m = document.createElement("div");
  m.id = "menu-contestuale";
  menuPiu.hidden = true; // un menu alla volta
  const foglio = isMobile();
  m.className = "menu-popup" + (foglio ? " foglio" : "");
  m.setAttribute("role", "menu");
  if (foglio && titolo) {
    const t = document.createElement("div");
    t.className = "foglio-titolo";
    t.textContent = titolo;
    m.appendChild(t);
  }
  for (const v of voci) {
    if (v.separatore) {
      const hr = document.createElement("div");
      hr.className = "menu-separatore";
      m.appendChild(hr);
      continue;
    }
    const b = document.createElement("button");
    b.type = "button";
    b.className = "voce-menu" + (v.pericolo ? " pericolo" : "");
    b.setAttribute("role", "menuitem");
    b.innerHTML = v.icona || "";
    const s = document.createElement("span");
    s.textContent = v.testo;
    b.appendChild(s);
    b.addEventListener("click", () => {
      chiudiMenu();
      v.azione();
    });
    m.appendChild(b);
  }
  if (foglio) {
    m._velo = document.createElement("div");
    m._velo.className = "menu-velo";
    document.body.append(m._velo, m);
    m.classList.toggle("scorre", m.scrollHeight > m.clientHeight + 1); // elenco lungo: il dito lo fa scorrere
    trascinaPerChiudere(m, chiudiMenu);
    return;
  }
  document.body.appendChild(m);
  const r = m.getBoundingClientRect();
  m.style.left = Math.max(8, Math.min(x, window.innerWidth - r.width - 8)) + "px";
  m.style.top = Math.max(8, Math.min(y, window.innerHeight - r.height - 8)) + "px";
}

document.addEventListener("mousedown", (e) => {
  if (!e.target.closest("#menu-contestuale")) chiudiMenu();
  if (!e.target.closest("#menu-piu") && !e.target.closest("#btn-allega")) menuPiu.hidden = true;
});
if (isMobile()) trascinaPerChiudere(menuPiu, () => { menuPiu.hidden = true; });
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    chiudiMenu();
    menuPiu.hidden = true;
  }
  // Le frecce della tastiera scorrono le voci del menu aperto.
  const menu = document.getElementById("menu-contestuale");
  if (menu && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
    e.preventDefault();
    const voci = [...menu.querySelectorAll(".voce-menu")];
    const i = voci.indexOf(document.activeElement);
    voci[e.key === "ArrowDown" ? (i + 1) % voci.length : (i <= 0 ? voci.length : i) - 1]?.focus();
  }
});
