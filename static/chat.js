const messaggiEl = document.getElementById("messaggi");
const formEl = document.getElementById("form-invio");
const inputEl = document.getElementById("input-messaggio");
const ALTEZZA_MAX_INPUT = 160; // deve restare uguale a max-height di #input-messaggio in style.css

// La casella di testo cresce con il contenuto (fino al massimo) invece di restare alta
// una riga sola con lo scorrimento interno: altrimenti scrivendo più di 2 righe non si
// riesce più a tornare su con il click a modificare quello che si era scritto prima,
// perché la parte sopra resta nascosta fuori dall'area visibile alta una riga.
function ridimensionaInputMessaggio() {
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
// contemporaneamente (come su ChatGPT/Gemini). Ogni elemento tiene anche l'URL temporaneo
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
const btnProgetti = null; // i progetti stanno nella sezione «Progetti» dell'elenco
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
// Jack Code e' un'app a parte (/code, come Claude Code accanto a Claude): stessa base, ma il suo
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
  el.textContent = testo;
  el.classList.remove("esce");
  el.hidden = false;
  // ricomincia l'entrata anche se un avviso era gia' a schermo
  el.style.animation = "none"; void el.offsetWidth; el.style.animation = "";
  clearTimeout(timerAvviso);
  timerAvviso = setTimeout(() => {
    el.classList.add("esce");
    timerAvviso = setTimeout(() => { el.hidden = true; el.classList.remove("esce"); }, 180);
  }, ms);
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

// Chiama l'API; se risponde 423 (chat/progetto bloccato) chiede il PIN e riprova una volta.
async function api(url, opzioni = {}, riprova = true) {
  const o = { ...opzioni };
  if (o.json !== undefined) {
    o.method = o.method || "POST";
    o.headers = { "Content-Type": "application/json" };
    o.body = JSON.stringify(o.json);
    delete o.json;
  }
  const r = await fetch(url, o);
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

function chiudiMenu() {
  const m = document.getElementById("menu-contestuale");
  if (!m) return;
  m.removeAttribute("id"); // per il resto del codice e' gia' chiuso: resta solo la dissolvenza
  m.classList.add("esce");
  setTimeout(() => m.remove(), 160);
}

// Passando a un'altra chat i messaggi compaiono in dissolvenza invece che di scatto.
function sfumaMessaggi() {
  if (document.documentElement.dataset.animazioni === "off") return;
  document.getElementById("messaggi").animate?.([{ opacity: 0 }, { opacity: 1 }], { duration: 180, easing: "ease-out" });
}

function mostraMenu(x, y, voci) {
  chiudiMenu();
  const m = document.createElement("div");
  m.id = "menu-contestuale";
  menuPiu.hidden = true; // un menu alla volta
  m.className = "menu-popup";
  m.setAttribute("role", "menu");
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
  document.body.appendChild(m);
  const r = m.getBoundingClientRect();
  m.style.left = Math.max(8, Math.min(x, window.innerWidth - r.width - 8)) + "px";
  m.style.top = Math.max(8, Math.min(y, window.innerHeight - r.height - 8)) + "px";
}

document.addEventListener("mousedown", (e) => {
  if (!e.target.closest("#menu-contestuale")) chiudiMenu();
  if (!e.target.closest("#menu-piu") && !e.target.closest("#btn-allega")) menuPiu.hidden = true;
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    chiudiMenu();
    menuPiu.hidden = true;
  }
});

// --- Finestre: PIN e progetto ---

const overlayPin = document.getElementById("overlay-pin");
const pinTitolo = document.getElementById("pin-titolo");
const pinTesto = document.getElementById("pin-testo");
const pinInput = [document.getElementById("pin-input-1"), document.getElementById("pin-input-2")];
const pinErrore = document.getElementById("pin-errore");
const btnPinOk = document.getElementById("btn-pin-ok");
const btnPinAnnulla = document.getElementById("btn-pin-annulla");

// campi: etichette dei campi PIN da mostrare (1 o 2). azione(valori) → null se ok, altrimenti il testo dell'errore.
function modalePin({ titolo, testo, campi, azione }) {
  return new Promise((risolvi) => {
    pinTitolo.textContent = titolo;
    pinTesto.textContent = testo;
    pinInput.forEach((inp, i) => {
      inp.hidden = i >= campi.length;
      inp.placeholder = campi[i] || "";
      inp.value = "";
    });
    pinErrore.hidden = true;
    overlayPin.hidden = false;
    pinInput[0].focus();
    // Escape chiude anche se il focus e' fuori dai campi (p.es. hai cliccato altrove
    // dopo aver sbagliato): prima c'era un bug per cui Esc non chiudeva nulla.
    const suEscDocumento = (e) => {
      if (e.key === "Escape" && !overlayPin.hidden) { e.preventDefault(); btnPinAnnulla.click(); }
    };
    document.addEventListener("keydown", suEscDocumento);
    const chiudi = (esito) => {
      overlayPin.hidden = true;
      btnPinOk.onclick = btnPinAnnulla.onclick = null;
      pinInput.forEach((inp) => (inp.onkeydown = null));
      document.removeEventListener("keydown", suEscDocumento);
      risolvi(esito);
    };
    btnPinOk.onclick = async () => {
      const valori = campi.map((_, i) => pinInput[i].value.trim());
      if (valori.some((v) => !v)) {
        pinErrore.textContent = "Compila tutti i campi.";
        pinErrore.hidden = false;
        return;
      }
      // Validazione client-side: evita un roundtrip al server per un errore ovvio.
      if (valori.some((v) => !/^\d{4,8}$/.test(v))) {
        pinErrore.textContent = "Il PIN dev'essere di 4-8 cifre (solo numeri).";
        pinErrore.hidden = false;
        pinInput.forEach((inp) => (inp.value = ""));
        pinInput[0].focus();
        return;
      }
      btnPinOk.disabled = true;
      const err = await azione(valori);
      btnPinOk.disabled = false;
      if (err) {
        pinErrore.textContent = err;
        pinErrore.hidden = false;
        pinInput.forEach((inp) => (inp.value = ""));
        pinInput[0].focus();
      } else {
        chiudi(true);
      }
    };
    btnPinAnnulla.onclick = () => chiudi(false);
    pinInput.forEach((inp) => {
      inp.onkeydown = (e) => {
        if (e.key === "Enter") btnPinOk.click();
        // L'Esc qui dentro non serve piu' (lo gestisce suEscDocumento), ma lo teniamo
        // per compatibilita' con chi preferisce premere Esc nel campo.
        if (e.key === "Escape") btnPinAnnulla.click();
      };
    });
  });
}

const overlayDecidi = document.getElementById("overlay-decidi");
const decidiTitolo = document.getElementById("decidi-titolo");
const decidiTesto = document.getElementById("decidi-testo");
const btnDecidiOk = document.getElementById("btn-decidi-ok");
const btnDecidiAnnulla = document.getElementById("btn-decidi-annulla");

// Sostituisce confirm(): finestra coerente con lo stile di Jack. true = confermato.
function confermaDecidi(testo, { titolo = "Confermi?", testoOk = "Elimina" } = {}) {
  return new Promise((risolvi) => {
    decidiTitolo.textContent = titolo;
    decidiTesto.textContent = testo;
    btnDecidiOk.textContent = testoOk;
    overlayDecidi.hidden = false;
    const chiudi = (esito) => {
      overlayDecidi.hidden = true;
      btnDecidiOk.onclick = btnDecidiAnnulla.onclick = null;
      document.removeEventListener("keydown", suTasto);
      risolvi(esito);
    };
    const suTasto = (e) => { if (e.key === "Escape") chiudi(false); };
    btnDecidiOk.onclick = () => chiudi(true);
    btnDecidiAnnulla.onclick = () => chiudi(false);
    document.addEventListener("keydown", suTasto);
    btnDecidiOk.focus();
  });
}

let elencoSbloccato = null;

// Chiede il PIN per aprire ciò che è protetto. true = sbloccato.
async function chiediPin() {
  if (!statoPin.impostato) return false;
  const ok = await modalePin({
    titolo: "Inserisci il PIN",
    testo: "Questa chat o questo progetto è protetto.",
    campi: ["PIN"],
    azione: async ([pin]) => {
      const r = await fetch("/api/pin/sblocca", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin }),
      });
      if (!r.ok) return await erroreDa(r);
      elencoSbloccato = (await r.json()).elenco || null;
      return null;
    },
  });
  if (ok) {
    // Sbloccare = entrare nell'area protetta; si richiude appena se ne esce.
    attivaModoProtetto();
    if (elencoSbloccato) applicaElenco(elencoSbloccato);
    else await caricaElencoConversazioni();
    elencoSbloccato = null;
    renderizzaConversazioni();
  }
  return ok;
}

// Se non c'è ancora un PIN lo fa creare. true = il PIN esiste.
async function assicuraPin() {
  if (statoPin.impostato) return true;
  return impostaOCambiaPin();
}

async function impostaOCambiaPin() {
  const cambio = statoPin.impostato;
  const ok = await modalePin({
    titolo: cambio ? "Cambia PIN" : "Crea il tuo PIN",
    testo: cambio
      ? "Inserisci il PIN attuale e poi quello nuovo (4-8 cifre)."
      : "Serve per bloccare chat e progetti. Scegli 4-8 cifre e ricordale: non si possono recuperare.",
    campi: cambio ? ["PIN attuale", "Nuovo PIN (4-8 cifre)"] : ["Nuovo PIN (4-8 cifre)"],
    azione: async (valori) => {
      const corpo = cambio ? { attuale: valori[0], pin: valori[1] } : { pin: valori[0] };
      const r = await fetch("/api/pin/imposta", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(corpo),
      });
      return r.ok ? null : await erroreDa(r);
    },
  });
  if (ok) {
    statoPin.impostato = true;
    statoPin.sbloccato = true;
    aggiornaPiede();
  }
  return ok;
}

const overlayProgetto = document.getElementById("overlay-progetto");
const progettoTitolo = document.getElementById("progetto-titolo");
const progettoNome = document.getElementById("progetto-nome");
const progettoIstruzioni = document.getElementById("progetto-istruzioni");
const progettoErrore = document.getElementById("progetto-errore");
const btnProgettoOk = document.getElementById("btn-progetto-ok");
const btnProgettoAnnulla = document.getElementById("btn-progetto-annulla");

function modaleProgetto({ titolo, nome = "", istruzioni = "" }) {
  return new Promise((risolvi) => {
    progettoTitolo.textContent = titolo;
    progettoNome.value = nome;
    progettoIstruzioni.value = istruzioni;
    progettoErrore.hidden = true;
    overlayProgetto.hidden = false;
    progettoNome.focus();
    // Esc chiude; Invio nel nome salva (nelle istruzioni Invio va a capo, Ctrl/Cmd+Invio salva).
    const suTasto = (e) => {
      if (overlayProgetto.hidden) return;
      if (e.key === "Escape") { e.preventDefault(); chiudi(null); }
      else if (e.key === "Enter" && !e.isComposing && (e.target === progettoNome || e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        btnProgettoOk.click();
      }
    };
    document.addEventListener("keydown", suTasto);
    const chiudi = (esito) => {
      overlayProgetto.hidden = true;
      btnProgettoOk.onclick = btnProgettoAnnulla.onclick = null;
      document.removeEventListener("keydown", suTasto);
      risolvi(esito);
    };
    btnProgettoOk.onclick = () => {
      const n = progettoNome.value.trim();
      if (!n) {
        progettoErrore.textContent = "Dai un nome al progetto.";
        progettoErrore.hidden = false;
        return;
      }
      chiudi({ nome: n, istruzioni: progettoIstruzioni.value.trim() });
    };
    btnProgettoAnnulla.onclick = () => chiudi(null);
  });
}

// --- Barra laterale (a scomparsa; sul PC si riapre passando il mouse sul bordo sinistro) ---

function aggiornaZonaHover() {
  zonaHover.hidden = !(sidebar.classList.contains("chiusa") && !isMobile());
}
function apriSidebar() {
  sidebar.classList.remove("chiusa", "anteprima");
  if (isMobile()) overlaySidebar.hidden = false;
  else localStorage.setItem("jack_sidebar", "aperta");
  aggiornaZonaHover();
}
function chiudiSidebar() {
  sidebar.classList.add("chiusa");
  sidebar.classList.remove("anteprima");
  overlaySidebar.hidden = true;
  if (!isMobile()) localStorage.setItem("jack_sidebar", "chiusa");
  aggiornaZonaHover();
}
const alternaSidebar = () => (sidebar.classList.contains("chiusa") ? apriSidebar() : chiudiSidebar());
btnMenu.addEventListener("click", alternaSidebar);
document.getElementById("btn-fissa-sidebar").addEventListener("click", alternaSidebar);
overlaySidebar.addEventListener("click", chiudiSidebar);
zonaHover.addEventListener("mouseenter", () => {
  if (sidebar.classList.contains("chiusa")) sidebar.classList.add("anteprima");
});
sidebar.addEventListener("mouseleave", (e) => {
  if (sidebar.classList.contains("anteprima") && !document.getElementById("menu-contestuale")) {
    sidebar.classList.remove("anteprima");
  }
});
// Uscito il mouse dal menu comparso al bordo, se ne va (anche se non ci e' mai entrato sopra).
document.addEventListener("mousemove", (e) => {
  if (!sidebar.classList.contains("anteprima") || document.getElementById("menu-contestuale")) return;
  if (e.clientX > sidebar.getBoundingClientRect().right + 24) sidebar.classList.remove("anteprima");
});
if (isMobile() || localStorage.getItem("jack_sidebar") === "chiusa") {
  sidebar.classList.add("chiusa");
  aggiornaZonaHover();
}

// --- Elenco: chat fissate, progetti, chat recenti ---

// Titolo di una sezione dell'elenco, col «+» per aprire una chat proprio li'.
function intestazione(nome, titoloPiu, alClic) {
  const h = document.createElement("div");
  h.className = "sezione-titolo sezione-con-piu";
  const t = document.createElement("span");
  t.textContent = nome;
  h.append(t, bottoneVoce(IC.piu, titoloPiu, alClic, "btn-piu"));
  return h;
}

// Sezione dell'elenco che si chiude toccando il titolo (la freccia gira); resta come la lasci.
function sezioneApribile(nome, chiave, titoloPiu, alClic, nodi, vuoto) {
  const testa = intestazione(nome, titoloPiu, alClic);
  testa.classList.add("sezione-apribile");
  const titolo = testa.firstChild;
  titolo.setAttribute("role", "button");
  titolo.tabIndex = 0;
  const dentro = document.createElement("div");
  dentro.className = "sezione-dentro";
  const sez = sezioneLista(testa, [dentro]);
  nodi.forEach((n) => dentro.appendChild(n));
  if (!nodi.length && vuoto) {
    const v = document.createElement("div");
    v.className = "lista-vuota";
    v.textContent = vuoto;
    dentro.appendChild(v);
  }
  const applica = (aperta) => {
    dentro.hidden = !aperta;
    testa.classList.toggle("chiusa", !aperta);
    titolo.setAttribute("aria-expanded", String(aperta));
  };
  applica(localStorage.getItem(chiave) !== "0");
  const gira = () => {
    const aperta = dentro.hidden;
    localStorage.setItem(chiave, aperta ? "1" : "0");
    applica(aperta);
  };
  titolo.addEventListener("click", gira);
  titolo.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); gira(); } });
  return sez;
}

function sezioneLista(testa, nodi, vuoto) {
  const s = document.createElement("div");
  s.className = "sezione-lista";
  s.appendChild(testa);
  nodi.forEach((n) => s.appendChild(n));
  if (!nodi.length && vuoto) {
    const v = document.createElement("div");
    v.className = "lista-vuota";
    v.textContent = vuoto;
    s.appendChild(v);
  }
  return s;
}

const titoloConv = (c) => (c.nascosta ? "Chat bloccata" : c.title || "Nuova chat");
const nomeProgetto = (p) => (p.nascosto ? "Progetto bloccato" : p.name);

// Durante un messaggio l'elenco veniva ridisegnato da capo piu' volte con gli stessi dati: ora si
// ridisegna solo se qualcosa e' cambiato davvero (chat, progetti, chat aperta, sezioni aperte, giorno).
let firmaElenco = "";
// Rinomina in corso: la casella col nuovo nome sopravvive ai ridisegni (es. Jack finisce di rispondere).
let rinominaInCorso = null;
const titoliInSospeso = new Map(); // nomi appena scelti che il server non ha ancora confermato
const titoliScelti = new Set(); // chat rinominate a mano: il titolo automatico non le cambia piu'

function renderizzaConversazioni(forza = false) {
  const el = elencoConversazioniEl;
  if (!APP_CODE) {
    let firma;
    try {
      firma = JSON.stringify([conversazioni, progetti, conversazioneAttivaId, numMessaggi === 0, inviandoOra, modoProtetto,
        tabProtetta, statoPin.impostato, new Date().toDateString()]);
    } catch { firma = ""; }
    if (!forza && firma && firma === firmaElenco && el.childElementCount) return;
    firmaElenco = firma;
  }
  el.innerHTML = "";
  if (APP_CODE) {
    // Il menu di Jack Code (sessioni divise per cartella) lo disegna jackcode.js.
    window.disegnaMenuCode?.(el);
    segnalaProgettoAttivo();
    return;
  }
  const idProgetti = new Set(progetti.filter((p) => p.tipo !== "codice").map((p) => p.id));
  const perProgetto = new Map();
  const libere = [];
  const chatBloccateSciolte = [];
  for (const c of conversazioni) {
    // La chat appena aperta e ancora vuota non va in elenco (comparira' col primo messaggio).
    if (c.id === conversazioneAttivaId && numMessaggi === 0 && !inviandoOra) continue;
    if (c.archived) continue; // le archiviate stanno in Impostazioni > Chat
    if (chatDiCodice(c)) continue; // le sessioni di Jack Code stanno nella sua app (/code)
    if (c.project_id && idProgetti.has(c.project_id)) {
      if (!perProgetto.has(c.project_id)) perProgetto.set(c.project_id, []);
      perProgetto.get(c.project_id).push(c);
    } else if (c.protetta) {
      // Le chat bloccate col PIN (senza progetto) stanno solo nella sezione dedicata.
      chatBloccateSciolte.push(c);
    } else {
      libere.push(c);
    }
  }
  const sezione = (nome, contenuto) => {
    if (!contenuto.length) return;
    const s = document.createElement("div");
    s.className = "sezione-lista";
    const h = document.createElement("div");
    h.className = "sezione-titolo";
    h.textContent = nome;
    s.appendChild(h);
    contenuto.forEach((n) => s.appendChild(n));
    el.appendChild(s);
  };
  const progettiVisibili = progetti.filter((p) => !p.locked && p.tipo !== "codice");
  const progettiBloccati = progetti.filter((p) => p.locked && p.tipo !== "codice");

  // Ordine del menu (sotto Cerca): chat e progetti bloccati, Progetti, Fissati, Chat.

  // Chat e progetti bloccati col PIN: un'area a parte, mai mischiati con quelli normali.
  bloccatiAttuali = { chat: chatBloccateSciolte, progetti: progettiBloccati, perProgetto };
  btnBloccati.hidden = !(statoPin.impostato || chatBloccateSciolte.length || progettiBloccati.length);
  if (!btnBloccati.hidden) {
    const s = document.createElement("div");
    s.className = "sezione-lista sezione-bloccati";
    s.appendChild(btnBloccati);
    el.appendChild(s);
  }

  // Progetti: una sezione piccola che si apre e si chiude con la freccia; ogni progetto
  // si apre li' sotto con le sue chat. La pagina completa sta su «Progetti» in alto.
  const nonFissati = progettiVisibili.filter((p) => !p.pinned);
  const nodiProgetti = nonFissati.map((p) => nodoProgetto(p, perProgetto.get(p.id) || []));
  // In fondo: «Tutti i progetti» (la pagina con le schede) o, se non ce ne sono, «Nuovo progetto».
  const fondo = document.createElement("button");
  fondo.type = "button";
  fondo.className = "voce-fondo-progetti";
  if (progettiVisibili.length) {
    fondo.innerHTML = svg('<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>') + "<span>Tutti i progetti</span>";
    fondo.addEventListener("click", () => apriPaginaProgetti());
  } else {
    fondo.innerHTML = IC.piu + "<span>Nuovo progetto</span>";
    fondo.addEventListener("click", creaProgetto);
  }
  nodiProgetti.push(fondo);
  el.appendChild(sezioneApribile("Progetti", "jack_gruppo_progetti", "Nuovo progetto", creaProgetto, nodiProgetti));

  const fissati = [
    ...progettiVisibili.filter((p) => p.pinned).map((p) => nodoProgetto(p, perProgetto.get(p.id) || [])),
    ...libere.filter((c) => c.pinned).map((c) => nodoConv(c)),
  ];
  sezione("Fissati", fissati);

  // Chat: divise per giorno (Oggi, Ieri, Ultimi 7 giorni, ...).
  const daMostrare = libere.filter((c) => !c.pinned);
  const testaChat = "Chat";
  const nodiChat = [];
  let gruppoAttuale = "";
  for (const c of daMostrare) {
    const g = gruppoData(c.updated_at);
    if (g !== gruppoAttuale) {
      gruppoAttuale = g;
      const t = document.createElement("div");
      t.className = "sotto-titolo-giorno";
      t.textContent = g;
      nodiChat.push(t);
    }
    nodiChat.push(nodoConv(c));
  }
  el.appendChild(sezioneApribile(testaChat, "jack_gruppo_chat", "Nuova chat", () => nuovaConversazione(null), nodiChat));

  if (modoProtetto) renderizzaProtetta();
  rimettiRinomina();
  segnalaProgettoAttivo();
  aggiornaBriciola();
  if (!paginaProgettiEl.hidden) disegnaPaginaProgetti();
}

// Dopo un ridisegno la casella della rinomina torna al suo posto, col testo e il cursore di prima.
function rimettiRinomina() {
  const rin = rinominaInCorso;
  if (!rin || rin.input.isConnected) return;
  const voce = [...document.querySelectorAll(".voce-conversazione")].find((v) => v.dataset.id === rin.id);
  const span = voce?.querySelector(".titolo-conv");
  if (!span) return;
  const { selectionStart: da, selectionEnd: a } = rin;
  span.replaceWith(rin.input);
  rin.input.focus({ preventScroll: true });
  try { rin.input.setSelectionRange(da, a); } catch { /* niente */ }
}

// Jack Code (code.js) apre il suo pannello quando la chat aperta sta in un progetto di codice.
let ultimoProgettoSegnalato = null;
function segnalaProgettoAttivo() {
  const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
  const p = conv?.project_id ? progetti.find((x) => x.id === conv.project_id && !x.nascosto) : null;
  const chiave = p ? `${p.id}|${p.tipo}|${p.name}|${p.luogo ? p.luogo.pc + p.luogo.cartella + p.luogo.pc_nome : ""}` : "";
  if (chiave === ultimoProgettoSegnalato) return;
  ultimoProgettoSegnalato = chiave;
  // luogo: le sessioni di Jack Code su un PC (quale PC e quale cartella).
  window.dispatchEvent(new CustomEvent("jack-progetto", { detail: p ? { id: p.id, nome: p.name, tipo: p.tipo || "chat", luogo: p.luogo || null } : null }));
}

let bloccatiAttuali = { chat: [], progetti: [], perProgetto: new Map() };

// --- Area protetta: una sezione a parte con chat e progetti bloccati ---
// Ci si entra col PIN; uscendo (o aprendo una chat normale) si richiude da sola e per
// rientrare serve di nuovo il PIN. Le chat dei progetti stanno solo dentro i loro progetti.

let modoProtetto = false;
let tabProtetta = localStorage.getItem("jack_tab_protetta") || "tutti";

function vociProtette() {
  const { chat, progetti: pBloccati, perProgetto } = bloccatiAttuali;
  const nodiProgetti = () => pBloccati.map((p) => nodoProgetto(p, perProgetto.get(p.id) || []));
  const nodiChat = () => chat.map((c) => nodoConv(c));
  if (tabProtetta === "chat") return nodiChat();
  if (tabProtetta === "progetti") return nodiProgetti();
  return [...nodiProgetti(), ...nodiChat()];
}

function renderizzaProtetta() {
  for (const b of document.querySelectorAll(".tab-protetta button")) {
    b.classList.toggle("selezionato", b.dataset.val === tabProtetta);
  }
  for (const cont of document.querySelectorAll(".elenco-protetto")) {
    cont.replaceChildren();
    const voci = vociProtette();
    if (voci.length) {
      cont.append(...voci);
    } else {
      const v = document.createElement("div");
      v.className = "lista-vuota";
      v.textContent = {
        tutti: "Ancora niente qui. Premi \u201cNuova chat\u201d per iniziarne una protetta.",
        chat: "Nessuna chat bloccata.",
        progetti: "Nessun progetto bloccato.",
      }[tabProtetta];
      cont.appendChild(v);
    }
  }
}

for (const b of document.querySelectorAll(".tab-protetta button")) {
  b.addEventListener("click", () => {
    tabProtetta = b.dataset.val;
    localStorage.setItem("jack_tab_protetta", tabProtetta);
    renderizzaProtetta();
  });
}

function attivaModoProtetto() {
  modoProtetto = true;
  statoPin.sbloccato = true;
  document.body.classList.add("modo-protetto");
  sidebarProtettaEl.hidden = false;
}

function mostraAreaProtetta(si) {
  areaProtettaEl.hidden = !si;
  if (si) {
    chiudiPaginaProgetti();
    renderizzaProtetta();
    if (isMobile()) chiudiSidebar();
  }
}

async function entraAreaProtetta() {
  if (!modoProtetto && !(await chiediPin())) return;
  attivaModoProtetto();
  renderizzaConversazioni();
  mostraAreaProtetta(true);
}

// Esce e richiude subito (senza aspettare il server): le chat protette tornano nascoste.
async function esciAreaProtetta({ naviga = true } = {}) {
  if (!modoProtetto) return;
  modoProtetto = false;
  statoPin.sbloccato = false;
  document.body.classList.remove("modo-protetto");
  sidebarProtettaEl.hidden = true;
  areaProtettaEl.hidden = true;
  conversazioni = conversazioni.map((c) => (c.protetta ? { ...c, nascosta: true, title: "" } : c));
  progetti = progetti.map((p) => (p.locked ? { ...p, nascosto: true, name: "", instructions: "" } : p));
  fetch("/api/pin/blocca", { method: "POST" }).catch(() => {});
  const attiva = conversazioni.find((c) => c.id === conversazioneAttivaId);
  if (naviga && attiva?.nascosta) {
    conversazioneAttivaId = null;
    numMessaggi = 0;
    messaggiEl.innerHTML = "";
    await apriLaPrimaDisponibile();
  } else {
    renderizzaConversazioni();
  }
}

btnBloccati.addEventListener("click", entraAreaProtetta);
pillProtetta.addEventListener("click", () => mostraAreaProtetta(true));
for (const b of document.querySelectorAll(".btn-esci-protetta")) b.addEventListener("click", () => esciAreaProtetta());
for (const b of document.querySelectorAll(".btn-nuova-protetta")) b.addEventListener("click", () => nuovaConversazione());

// Una chat nuova (o aperta) in un progetto: la sezione Progetti si riapre per mostrarla.
function impostaGruppoProgetti(aperto) {
  if (aperto) localStorage.setItem("jack_gruppo_progetti", "1");
}

// --- Pagina dei progetti ---
// «Progetti» nel menu apre una pagina al posto della chat: tutti i progetti come schede,
// e toccandone uno le sue istruzioni e le sue chat. Una chat aperta da qui chiude la pagina.
let progettoInPagina = null; // id del progetto aperto nella pagina, null = elenco di tutti
let filtroProgetti = "";

const progettiNormali = () => progetti.filter((p) => !p.locked && !p.nascosto && p.tipo !== "codice");
const chatDelProgetto = (id) => conversazioni
  .filter((c) => c.project_id === id && !c.archived && !chatDiCodice(c))
  .sort((a, b) => new Date(b.updated_at || 0) - new Date(a.updated_at || 0));

function quandoAggiornato(iso) {
  if (!iso) return "";
  const g = gruppoData(iso);
  return g === "Oggi" || g === "Ieri" ? g.toLowerCase() : new Date(iso).toLocaleDateString("it-IT", { day: "numeric", month: "short" });
}

function apriPaginaProgetti(id = null) {
  progettoInPagina = id;
  filtroProgetti = "";
  areaProtettaEl.hidden = true;
  paginaProgettiEl.hidden = false;
  disegnaPaginaProgetti();
  paginaProgettiEl.scrollTop = 0;
  if (isMobile()) chiudiSidebar();
}

function chiudiPaginaProgetti() {
  paginaProgettiEl.hidden = true;
  progettoInPagina = null;
}

// Indietro: dal progetto si torna a tutti i progetti, da li' si chiude la pagina.
function indietroProgetti() {
  if (progettoInPagina) { progettoInPagina = null; disegnaPaginaProgetti(); }
  else chiudiPaginaProgetti();
}

function elemento(tag, classe, testo) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (testo != null) e.textContent = testo;
  return e;
}

function disegnaPaginaProgetti() {
  const box = paginaProgettiEl.querySelector(".pp-contenuto");
  const p = progettoInPagina ? progettiNormali().find((x) => x.id === progettoInPagina) : null;
  if (progettoInPagina && !p) progettoInPagina = null; // eliminato o bloccato nel frattempo
  const fuoco = document.activeElement?.classList.contains("pp-cerca") ? document.activeElement.selectionStart : null;
  box.replaceChildren(p ? vistaProgetto(p) : vistaTuttiIProgetti());
  if (fuoco != null) {
    const c = box.querySelector(".pp-cerca");
    c?.focus({ preventScroll: true });
    try { c?.setSelectionRange(fuoco, fuoco); } catch { /* niente */ }
  }
}

function vistaTuttiIProgetti() {
  const f = document.createDocumentFragment();
  // Sul telefono la pagina copre la riga col menu: un tasto per tornare alla chat.
  const torna = elemento("button", "pp-indietro pp-solo-telefono");
  torna.type = "button";
  torna.innerHTML = svg('<polyline points="15 18 9 12 15 6"/>') + "<span>Chat</span>";
  torna.addEventListener("click", chiudiPaginaProgetti);
  f.appendChild(torna);
  const testa = elemento("div", "pp-testa");
  testa.appendChild(elemento("h1", "pp-titolo", "Progetti"));
  const nuovo = elemento("button", "pp-nuovo");
  nuovo.type = "button";
  nuovo.innerHTML = IC.piu + "<span>Nuovo progetto</span>";
  nuovo.addEventListener("click", creaProgetto);
  testa.appendChild(nuovo);
  f.appendChild(testa);

  const tutti = progettiNormali().map((p) => ({ p, chat: chatDelProgetto(p.id) }));
  const ultimo = ({ p, chat }) => new Date(chat[0]?.updated_at || p.updated_at || p.created_at || 0);
  tutti.sort((a, b) => Number(!!b.p.pinned) - Number(!!a.p.pinned) || ultimo(b) - ultimo(a));

  if (!tutti.length) {
    const vuoto = elemento("div", "pp-vuoto");
    vuoto.innerHTML = IC.progetto;
    vuoto.appendChild(elemento("p", "", "Un progetto tiene insieme le chat sullo stesso argomento, con istruzioni che Jack segue in tutte."));
    f.appendChild(vuoto);
    return f;
  }
  if (tutti.length > 4) {
    const cerca = elemento("input", "pp-cerca");
    cerca.type = "search";
    cerca.placeholder = "Cerca un progetto…";
    cerca.value = filtroProgetti;
    cerca.addEventListener("input", () => { filtroProgetti = cerca.value; disegnaPaginaProgetti(); });
    f.appendChild(cerca);
  }
  const q = filtroProgetti.trim().toLowerCase();
  const visibili = q ? tutti.filter(({ p }) => (p.name + " " + (p.instructions || "")).toLowerCase().includes(q)) : tutti;
  const griglia = elemento("div", "pp-griglia");
  for (const { p, chat } of visibili) {
    const scheda = elemento("div", "pp-scheda");
    scheda.tabIndex = 0;
    scheda.setAttribute("role", "button");
    const riga = elemento("div", "pp-scheda-riga");
    const nome = elemento("span", "pp-scheda-nome", p.name);
    riga.appendChild(nome);
    if (p.pinned) { const ic = elemento("span", "icone-stato"); ic.innerHTML = IC.pin; riga.appendChild(ic); }
    const altro = bottoneVoce(IC.altro, "Altro", (e) => {
      e.stopPropagation();
      const r = e.currentTarget.getBoundingClientRect();
      menuProgetto(p, r.left, r.bottom + 4);
    }, "btn-altro");
    riga.appendChild(altro);
    scheda.appendChild(riga);
    const istr = (p.instructions || "").trim();
    scheda.appendChild(elemento("p", "pp-scheda-testo" + (istr ? "" : " muto"), istr || "Nessuna istruzione"));
    const quando = quandoAggiornato(chat[0]?.updated_at);
    scheda.appendChild(elemento("div", "pp-scheda-piede",
      (chat.length === 1 ? "1 chat" : `${chat.length} chat`) + (quando ? ` · ${quando}` : "")));
    const apri = () => { progettoInPagina = p.id; disegnaPaginaProgetti(); paginaProgettiEl.scrollTop = 0; };
    scheda.addEventListener("click", apri);
    scheda.addEventListener("keydown", (e) => { if (e.target === scheda && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); apri(); } });
    scheda.addEventListener("contextmenu", (e) => { e.preventDefault(); menuProgetto(p, e.clientX, e.clientY); });
    griglia.appendChild(scheda);
  }
  if (!visibili.length) griglia.appendChild(elemento("p", "pp-nessuno", "Nessun progetto con questo nome."));
  f.appendChild(griglia);
  return f;
}

function vistaProgetto(p) {
  const f = document.createDocumentFragment();
  const indietro = elemento("button", "pp-indietro");
  indietro.type = "button";
  indietro.innerHTML = svg('<polyline points="15 18 9 12 15 6"/>') + "<span>Tutti i progetti</span>";
  indietro.addEventListener("click", () => { progettoInPagina = null; disegnaPaginaProgetti(); });
  f.appendChild(indietro);

  const testa = elemento("div", "pp-testa");
  testa.appendChild(elemento("h1", "pp-titolo", p.name));
  const altro = bottoneVoce(IC.altro, "Altro", (e) => {
    const r = e.currentTarget.getBoundingClientRect();
    menuProgetto(p, r.left, r.bottom + 4);
  }, "btn-altro pp-altro");
  testa.appendChild(altro);
  f.appendChild(testa);

  const nuova = elemento("button", "pp-nuova-chat");
  nuova.type = "button";
  nuova.innerHTML = IC.piu + "<span>Nuova chat in questo progetto</span>";
  nuova.addEventListener("click", () => nuovaConversazione(p.id));
  f.appendChild(nuova);

  const istr = (p.instructions || "").trim();
  const riquadro = elemento("button", "pp-istruzioni" + (istr ? "" : " vuote"));
  riquadro.type = "button";
  riquadro.appendChild(elemento("span", "pp-istruzioni-titolo", "Istruzioni"));
  riquadro.appendChild(elemento("span", "pp-istruzioni-testo", istr || "Aggiungi istruzioni: Jack le segue in tutte le chat di questo progetto."));
  riquadro.addEventListener("click", () => modificaProgetto(p));
  f.appendChild(riquadro);

  const chat = chatDelProgetto(p.id);
  f.appendChild(elemento("div", "pp-sezione", "Chat"));
  const elenco = elemento("div", "pp-chat");
  if (!chat.length) elenco.appendChild(elemento("p", "pp-nessuno", "Ancora nessuna chat in questo progetto."));
  for (const c of chat) elenco.appendChild(nodoConv(c));
  f.appendChild(elenco);
  return f;
}

// In cima alla chat di un progetto: il nome del progetto, che riporta alla sua pagina.
function aggiornaBriciola() {
  const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
  const p = !APP_CODE && conv?.project_id ? progettiNormali().find((x) => x.id === conv.project_id) : null;
  briciolaProgettoEl.hidden = !p;
  document.body.classList.toggle("in-progetto", !!p);
  if (!p) return;
  if (briciolaProgettoEl.dataset.id === p.id && briciolaProgettoEl.textContent === p.name) return;
  briciolaProgettoEl.dataset.id = p.id;
  briciolaProgettoEl.textContent = p.name;
  briciolaProgettoEl.title = "Apri il progetto";
}
briciolaProgettoEl.addEventListener("click", () => apriPaginaProgetti(briciolaProgettoEl.dataset.id));
window.chiudiPaginaProgetti = chiudiPaginaProgetti;

// Nome del gruppo di giorni di una chat, in base all'ultima attivita'.
function gruppoData(iso) {
  const d = new Date(iso || Date.now());
  const oggi = new Date();
  oggi.setHours(0, 0, 0, 0);
  const giorno = new Date(d);
  giorno.setHours(0, 0, 0, 0);
  const diff = Math.round((oggi - giorno) / 86400000);
  if (diff <= 0) return "Oggi";
  if (diff === 1) return "Ieri";
  if (diff < 7) return "Ultimi 7 giorni";
  if (diff < 30) return "Ultimi 30 giorni";
  const nome = d.toLocaleDateString("it-IT", { month: "long", year: d.getFullYear() === oggi.getFullYear() ? undefined : "numeric" });
  return nome.charAt(0).toUpperCase() + nome.slice(1);
}

function bottoneVoce(html, titolo, onclick, extra = "") {
  const b = document.createElement("button");
  b.type = "button";
  b.title = titolo;
  b.setAttribute("aria-label", titolo);
  if (extra) b.className = extra;
  b.innerHTML = html;
  b.addEventListener("click", (e) => {
    e.stopPropagation();
    onclick(e);
  });
  return b;
}

function nodoConv(conv) {
  // L'elenco non si ridisegna se i dati non cambiano: i tocchi usano sempre la chat aggiornata.
  const attuale = () => conversazioni.find((c) => c.id === conv.id) || conv;
  const voce = document.createElement("div");
  voce.className =
    "voce-conversazione" +
    (conv.id === conversazioneAttivaId ? " attiva" : "") +
    (conv.nascosta ? " bloccata" : "");
  voce.dataset.id = conv.id;
  if (conv.pinned || conv.protetta) {
    const ic = document.createElement("span");
    ic.className = "icone-stato";
    ic.innerHTML = (conv.pinned ? IC.pin : "") + (conv.protetta ? IC.blocco : "");
    voce.appendChild(ic);
  }
  const titolo = document.createElement("span");
  titolo.className = "titolo-conv";
  titolo.textContent = titoloConv(conv);
  voce.appendChild(titolo);

  const azioni = document.createElement("div");
  azioni.className = "azioni-conversazione";
  azioni.appendChild(
    bottoneVoce(IC.altro, "Altro", (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      menuConv(attuale(), titolo, r.left, r.bottom + 4);
    }, "btn-altro")
  );
  voce.appendChild(azioni);

  voce.addEventListener("click", () => apriDaElenco(attuale()));
  voce.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    menuConv(attuale(), titolo, e.clientX, e.clientY);
  });
  return voce;
}

function nodoProgetto(p, chat) {
  const aperto = progettiAperti.has(p.id) && !p.nascosto;
  const box = document.createElement("div");
  box.className = "progetto" + (aperto ? " aperto" : "") + (p.nascosto ? " bloccato" : "");
  box.dataset.id = p.id;

  const riga = document.createElement("div");
  riga.className = "voce-progetto";
  const freccia = document.createElement("span");
  freccia.className = "freccia-progetto";
  freccia.innerHTML = IC.freccia;
  const cart = document.createElement("span");
  cart.className = "icona-cartella";
  cart.innerHTML = p.tipo === "codice" ? IC.codice : IC.progetto;
  const nome = document.createElement("span");
  nome.className = "titolo-conv";
  nome.textContent = nomeProgetto(p);
  riga.append(freccia, cart, nome);
  if (p.pinned || p.locked) {
    const ic = document.createElement("span");
    ic.className = "icone-stato";
    ic.innerHTML = (p.pinned ? IC.pin : "") + (p.locked ? IC.blocco : "");
    riga.appendChild(ic);
  }
  const azioni = document.createElement("div");
  azioni.className = "azioni-conversazione";
  azioni.appendChild(
    bottoneVoce(IC.altro, "Altro", (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      menuProgetto(progetti.find((x) => x.id === p.id) || p, r.left, r.bottom + 4);
    }, "btn-altro")
  );
  if (!p.nascosto) {
    azioni.appendChild(bottoneVoce(IC.piu, "Nuova chat qui dentro", () => nuovaConversazione(p.id), "btn-piu"));
  }
  riga.appendChild(azioni);
  riga.addEventListener("click", async () => {
    if (p.nascosto) {
      await chiediPin();
      return;
    }
    if (progettiAperti.has(p.id)) progettiAperti.delete(p.id);
    else progettiAperti.add(p.id);
    salvaProgettiAperti();
    renderizzaConversazioni();
  });
  riga.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    menuProgetto(progetti.find((x) => x.id === p.id) || p, e.clientX, e.clientY);
  });
  box.appendChild(riga);

  if (aperto) {
    const contenuto = document.createElement("div");
    contenuto.className = "chat-progetto";
    const ordinate = [...chat].sort((a, b) => Number(!!b.pinned) - Number(!!a.pinned));
    if (!ordinate.length) {
      const v = document.createElement("div");
      v.className = "lista-vuota";
      v.textContent = "Ancora nessuna chat";
      contenuto.appendChild(v);
    }
    ordinate.forEach((c) => contenuto.appendChild(nodoConv(c)));
    box.appendChild(contenuto);
  }
  return box;
}

function salvaProgettiAperti() {
  localStorage.setItem("jack_progetti_aperti", JSON.stringify([...progettiAperti]));
}

// --- Menu di chat e progetti ---

function menuConv(conv, spanTitolo, x, y) {
  if (conv.nascosta) {
    mostraMenu(x, y, [{ testo: "Sblocca con il PIN", icona: IC.sblocca, azione: () => chiediPin() }]);
    return;
  }
  const voci = [
    {
      testo: conv.pinned ? "Rimuovi dai fissati" : "Fissa in alto",
      icona: IC.pin,
      azione: () => aggiornaConv(conv, { pinned: !conv.pinned }),
    },
    { testo: "Rinomina", icona: IC.matita, azione: () => avviaRinomina(conv, spanTitolo) },
    {
      testo: "Sposta in un progetto",
      icona: IC.sposta,
      azione: () => menuSposta(conv, x, y),
    },
    {
      testo: conv.locked ? "Rimuovi il blocco PIN" : "Blocca con PIN",
      icona: conv.locked ? IC.sblocca : IC.blocco,
      azione: () => impostaBlocco("conversations", conv.id, !conv.locked),
    },
    { testo: "Scarica la chat", icona: IC.scarica, azione: () => esportaConversazione(conv) },
    { testo: "Condividi (link pubblico)", icona: IC.condividi, azione: () => condividiConversazione(conv) },
    { testo: "Archivia", icona: IC.archivia, azione: () => archiviaConversazione(conv) },
    { separatore: true },
    { testo: "Elimina", icona: IC.cestino, pericolo: true, azione: () => eliminaConversazione(conv.id) },
  ];
  // In Jack Code niente blocco col PIN e niente «Sposta»: una sessione resta dove sono i suoi file.
  if (APP_CODE) voci.splice(2, 2);
  mostraMenu(x, y, voci);
}

// Crea (o riusa) un link pubblico di sola lettura per questa conversazione e lo mostra.
async function condividiConversazione(conv) {
  if (conv.locked) { avviso("Togli prima il blocco PIN per poterla condividere."); return; }
  const r = await api(`/api/conversations/${conv.id}/condividi`, { method: "POST" });
  if (!r.ok) { avviso(await erroreDa(r)); return; }
  const { url } = await r.json();
  mostraLinkCondivisione(url, conv);
}

function mostraLinkCondivisione(url, conv) {
  const overlay = document.createElement("div");
  overlay.className = "overlay-conferma";
  overlay.innerHTML = `
    <div class="pannello-conferma">
      <h3>Link pubblico creato</h3>
      <p>Chiunque abbia questo link può leggere questa conversazione (senza account). Se la rinomini o scrivi altro, il link si aggiorna da solo; se la elimini o la blocchi col PIN, il link smette di funzionare.</p>
      <input type="text" readonly value="${url}" class="campo-pieno" id="campo-link-condiviso" />
      <div class="pannello-conferma-azioni">
        <button type="button" class="btn-annulla" id="btn-smetti-condivisione">Smetti di condividere</button>
        <button type="button" class="btn-confermo" id="btn-copia-link">Copia link</button>
      </div>
    </div>`;
  document.body.appendChild(overlay);
  const campo = overlay.querySelector("#campo-link-condiviso");
  campo.addEventListener("click", () => campo.select());
  overlay.querySelector("#btn-copia-link").addEventListener("click", async () => {
    await window.copiaNegliAppunti(url);
    avviso("Link copiato.");
    overlay.remove();
  });
  overlay.querySelector("#btn-smetti-condivisione").addEventListener("click", async () => {
    let ok = false;
    try { ok = (await api(`/api/conversations/${conv.id}/condividi`, { method: "DELETE" })).ok; } catch { /* niente rete */ }
    if (!ok) { avviso("Non sono riuscito a disattivare il link: riprova."); return; }
    avviso("Link disattivato.");
    overlay.remove();
  });
  overlay.addEventListener("click", (e) => { if (e.target === overlay) overlay.remove(); });
}

// Scarica la chat come file .md (titolo, data e i messaggi in ordine).
async function esportaConversazione(conv) {
  const r = await api(`/api/conversations/${conv.id}/messages`);
  if (!r.ok) { avviso(await erroreDa(r)); return; }
  const dati = await r.json();
  const titolo = conv.title || "Chat con Jack";
  const righe = [`# ${titolo}`, "", `_Esportata da Jack il ${new Date().toLocaleDateString("it-IT")}_`, ""];
  for (const m of dati.messages) {
    righe.push(m.role === "user" ? "## Tu" : "## Jack", "", (m.content || "").trim(), "");
  }
  const blob = new Blob([righe.join("\n")], { type: "text/markdown;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = titolo.replace(/[\\/:*?"<>|]+/g, " ").trim().slice(0, 60) + ".md";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

function menuSposta(conv, x, y) {
  const voci = progetti
    .filter((p) => !p.nascosto && p.id !== conv.project_id && (p.tipo === "codice") === APP_CODE)
    .map((p) => ({
      testo: p.name,
      icona: IC.progetto,
      azione: async () => {
        progettiAperti.add(p.id);
        salvaProgettiAperti();
        await aggiornaConv(conv, { project_id: p.id });
      },
    }));
  if (conv.project_id) {
    voci.push({ testo: "Fuori dai progetti", icona: IC.sposta, azione: () => aggiornaConv(conv, { project_id: null }) });
  }
  if (!voci.length) voci.push({ testo: "Nessun progetto: creane uno", icona: IC.piu, azione: creaProgetto });
  mostraMenu(x, y, voci);
}

function menuProgetto(p, x, y) {
  if (p.nascosto) {
    mostraMenu(x, y, [{ testo: "Sblocca con il PIN", icona: IC.sblocca, azione: () => chiediPin() }]);
    return;
  }
  mostraMenu(x, y, [
    { testo: "Nuova chat nel progetto", icona: IC.piu, azione: () => nuovaConversazione(p.id) },
    {
      testo: p.pinned ? "Rimuovi dai fissati" : "Fissa in alto",
      icona: IC.pin,
      azione: () => aggiornaProgetto(p, { pinned: !p.pinned }),
    },
    { testo: "Rinomina e istruzioni", icona: IC.matita, azione: () => modificaProgetto(p) },
    {
      testo: p.locked ? "Rimuovi il blocco PIN" : "Blocca con PIN",
      icona: p.locked ? IC.sblocca : IC.blocco,
      azione: () => impostaBlocco("projects", p.id, !p.locked),
    },
    { separatore: true },
    {
      testo: "Elimina progetto (le chat restano)",
      icona: IC.cestino,
      pericolo: true,
      azione: () => eliminaProgetto(p, false),
    },
    {
      testo: "Elimina progetto e le sue chat",
      icona: IC.cestino,
      pericolo: true,
      azione: () => eliminaProgetto(p, true),
    },
  ]);
}

async function aggiornaConv(conv, campi) {
  const r = await api(`/api/conversations/${conv.id}`, { method: "PATCH", json: campi });
  if (!r.ok) avviso(await erroreDa(r));
  await ricaricaElenco();
}

async function aggiornaProgetto(p, campi) {
  const r = await api(`/api/projects/${p.id}`, { method: "PATCH", json: campi });
  if (!r.ok) avviso(await erroreDa(r));
  await ricaricaElenco();
}

async function impostaBlocco(tipo, id, blocca) {
  if (blocca && !(await assicuraPin())) return;
  const r = await api(`/api/${tipo}/${id}`, { method: "PATCH", json: { locked: blocca } });
  if (!r.ok) avviso(await erroreDa(r));
  await ricaricaElenco();
}

async function creaProgetto() {
  const dati = await modaleProgetto({ titolo: "Nuovo progetto" });
  if (!dati) return;
  const r = await api("/api/projects", { json: { name: dati.nome, instructions: dati.istruzioni } });
  if (!r.ok) {
    avviso(await erroreDa(r));
    return;
  }
  const nuovo = await r.json();
  await ricaricaElenco();
  apriPaginaProgetti(nuovo.id);
}
async function modificaProgetto(p) {
  const dati = await modaleProgetto({ titolo: "Modifica progetto", nome: p.name, istruzioni: p.instructions || "" });
  if (!dati) return;
  await aggiornaProgetto(p, { name: dati.nome, instructions: dati.istruzioni });
}

async function eliminaProgetto(p, conChat) {
  const msg = conChat
    ? `Eliminare il progetto "${p.name}" E tutte le sue chat? Non si può annullare.`
    : `Eliminare il progetto "${p.name}"? Le sue chat resteranno tra quelle normali.`;
  if (!(await confermaDecidi(msg, { titolo: "Eliminare il progetto?" }))) return;
  // Rimosso subito dalla vista (sembra istantaneo); se il server fallisce, si ricarica da zero.
  progetti = progetti.filter((pr) => pr.id !== p.id);
  if (conChat) conversazioni = conversazioni.filter((c) => c.project_id !== p.id);
  else conversazioni.forEach((c) => { if (c.project_id === p.id) c.project_id = null; });
  progettiAperti.delete(p.id);
  salvaProgettiAperti();
  renderizzaConversazioni();
  const r = await api(`/api/projects/${p.id}?chat=${conChat ? "elimina" : "sposta"}`, { method: "DELETE" });
  if (!r.ok) {
    avviso(await erroreDa(r));
    await ricaricaElenco();
  }
}

function avviaRinomina(conv, spanTitolo) {
  const id = conv.id;
  const input = document.createElement("input");
  input.type = "text";
  input.value = conv.title || "";
  input.className = "input-rinomina";
  spanTitolo.replaceWith(input);
  input.focus();
  input.select();
  // Se intanto l'elenco si ridisegna (Jack finisce di rispondere, arriva il titolo automatico)
  // la casella viene rimessa al suo posto con quello che stavi scrivendo.
  const rin = { id, input, selectionStart: 0, selectionEnd: input.value.length };
  rinominaInCorso = rin;
  const ricorda = () => { rin.selectionStart = input.selectionStart; rin.selectionEnd = input.selectionEnd; };
  for (const ev of ["input", "keyup", "mouseup", "select"]) input.addEventListener(ev, ricorda);
  let finito = false;
  const salva = async () => {
    if (finito) return;
    // Il «blur» puo' arrivare perche' l'elenco e' stato ridisegnato: la casella e' gia' tornata, si continua.
    await new Promise((ok) => setTimeout(ok, 0));
    if (finito || (input.isConnected && document.activeElement === input)) return;
    finito = true;
    if (rinominaInCorso === rin) rinominaInCorso = null;
    const nuovoTitolo = input.value.trim();
    const attuale = conversazioni.find((c) => c.id === id) || conv;
    if (nuovoTitolo && nuovoTitolo !== attuale.title) {
      titoliInSospeso.set(id, nuovoTitolo);
      titoliScelti.add(id);
      attuale.title = nuovoTitolo;
      renderizzaConversazioni(true);
      const r = await api(`/api/conversations/${id}`, { method: "PATCH", json: { title: nuovoTitolo } });
      if (!r.ok) {
        titoliInSospeso.delete(id);
        titoliScelti.delete(id);
        avviso(await erroreDa(r));
        await ricaricaElenco();
        return;
      }
      const ora = conversazioni.find((c) => c.id === id);
      if (ora) ora.title = nuovoTitolo;
    }
    renderizzaConversazioni(true);
  };
  input.addEventListener("blur", salva);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { rinominaInCorso = null; input.blur(); }
    if (e.key === "Escape") {
      input.value = (conversazioni.find((c) => c.id === id) || conv).title || "";
      rinominaInCorso = null;
      input.blur();
    }
  });
  input.addEventListener("click", (e) => e.stopPropagation());
}

// Archivia: sparisce dall'elenco ma resta intera; si ritrova in Impostazioni > Chat.
async function archiviaConversazione(conv, archivia = true) {
  const eraAttiva = archivia && conversazioneAttivaId === conv.id;
  conv.archived = archivia;
  if (archivia) conv.pinned = false;
  renderizzaConversazioni();
  const r = await api(`/api/conversations/${conv.id}`, { method: "PATCH", json: { archived: archivia } });
  if (!r.ok) {
    conv.archived = !archivia;
    renderizzaConversazioni();
    avviso(await erroreDa(r));
    return false;
  }
  salvaElencoInCache({ conversations: conversazioni, projects: progetti, pin_impostato: statoPin.impostato, sbloccato: statoPin.sbloccato, memoria_persistente: memoriaPersistente });
  if (eraAttiva) {
    conversazioneAttivaId = null;
    await apriLaPrimaDisponibile();
  }
  if (archivia) avviso("Chat archiviata: la ritrovi in Impostazioni › Chat.");
  return true;
}

async function eliminaConversazione(convId) {
  if (!(await confermaDecidi("Eliminare questa conversazione? Non si può annullare.", { titolo: "Eliminare la chat?" }))) return;
  // Rimossa subito dalla vista (sembra istantaneo); se il server fallisce, si ripristina.
  const precedenti = conversazioni;
  const eraAttiva = conversazioneAttivaId === convId;
  conversazioni = conversazioni.filter((c) => c.id !== convId);
  if (eraAttiva) conversazioneAttivaId = null;
  renderizzaConversazioni();
  const r = await api(`/api/conversations/${convId}`, { method: "DELETE" });
  if (!r.ok) {
    conversazioni = precedenti;
    if (eraAttiva) conversazioneAttivaId = convId;
    renderizzaConversazioni();
    avviso(await erroreDa(r));
    return;
  }
  if (eraAttiva) await apriLaPrimaDisponibile();
}

// --- Caricamento e apertura ---

// --- Copia sul dispositivo (apertura istantanea) ---
// Elenco delle chat e ultime chat aperte restano salvati qui: all'avvio si vedono subito,
// mentre il server (che su Render puo' metterci qualche secondo) li aggiorna in silenzio.
// Mai le chat protette dal PIN. Si cancella uscendo dall'account.
const CHIAVE_CACHE = "jack-cache-chat";
const MAX_CHAT_IN_CACHE = 6;

function leggiCache() {
  try {
    return JSON.parse(localStorage.getItem(CHIAVE_CACHE) || "null") || {};
  } catch {
    return {};
  }
}

function scriviCache(c) {
  try {
    localStorage.setItem(CHIAVE_CACHE, JSON.stringify(c));
  } catch {
    /* spazio finito: pazienza, si carica dalla rete come prima */
    try { localStorage.removeItem(CHIAVE_CACHE); } catch { /* niente */ }
  }
}

function salvaElencoInCache(dati) {
  const c = leggiCache();
  c.elenco = {
    ...dati,
    sbloccato: false,
    conversations: (dati.conversations || []).filter((x) => !x.protetta),
    projects: (dati.projects || []).filter((p) => !p.locked),
  };
  scriviCache(c);
}

function salvaMessaggiInCache(convId, messaggi) {
  const conv = conversazioni.find((x) => x.id === convId);
  if (!conv || conv.protetta || modoProtetto) return;
  const c = leggiCache();
  c.messaggi = (c.messaggi || []).filter((m) => m.id !== convId);
  // «primo»: la posizione nella chat del primo messaggio salvato. Senza, nelle chat lunghe i messaggi
  // aperti dal dispositivo avevano posizioni sbagliate e «Rigenera» riscriveva la chat dal punto sbagliato.
  c.messaggi.unshift({ id: convId, messaggi: messaggi.slice(-80), primo: Math.max(0, messaggi.length - 80), totale: messaggi.length });
  c.messaggi = c.messaggi.slice(0, MAX_CHAT_IN_CACHE);
  scriviCache(c);
}

function messaggiDallaCache(convId) {
  const voce = (leggiCache().messaggi || []).find((m) => m.id === convId);
  if (!voce?.messaggi) return null;
  // Le copie salvate prima di «primo» non dicono da dove partono: valgono solo se la chat era corta.
  if (voce.primo === undefined && voce.messaggi.length >= 80) return null;
  return { messaggi: voce.messaggi, primo: voce.primo || 0, totale: voce.totale ?? voce.messaggi.length };
}

window.svuotaCacheJack = () => {
  try {
    localStorage.removeItem("jack-cache-chat");
    localStorage.removeItem("jack-cache-code");
  } catch { /* niente */ }
};

async function caricaElencoConversazioni() {
  const r = await fetch("/api/conversations");
  if (!r.ok) return;
  const dati = await r.json();
  applicaElenco(dati);
  salvaElencoInCache(dati);
}

function applicaElenco(dati) {
  conversazioni = dati.conversations || [];
  // Un elenco chiesto prima della rinomina non deve riportare il vecchio nome.
  for (const c of conversazioni) {
    const t = titoliInSospeso.get(c.id);
    if (t === undefined) continue;
    if (c.title === t) titoliInSospeso.delete(c.id);
    else c.title = t;
  }
  progetti = dati.projects || [];
  statoPin = { impostato: !!dati.pin_impostato, sbloccato: !!dati.sbloccato };
  memoriaPersistente = !!dati.memoria_persistente;
  // Sbloccato ma fuori dall'area protetta (es. dopo aver riaperto l'app): si richiude.
  if (statoPin.sbloccato && !modoProtetto) {
    statoPin.sbloccato = false;
    conversazioni = conversazioni.map((c) => (c.protetta ? { ...c, nascosta: true, title: "" } : c));
    progetti = progetti.map((p) => (p.locked ? { ...p, nascosto: true, name: "", instructions: "" } : p));
    fetch("/api/pin/blocca", { method: "POST" }).catch(() => {});
  }
  aggiornaPiede();
}

// Ricarica l'elenco; se la chat aperta nel frattempo è tornata protetta, la chiude.
async function ricaricaElenco() {
  await caricaElencoConversazioni();
  const attiva = conversazioni.find((c) => c.id === conversazioneAttivaId);
  if (attiva && attiva.nascosta) {
    conversazioneAttivaId = null;
    await apriLaPrimaDisponibile();
    return;
  }
  if (attiva?.project_id) {
    progettiAperti.add(attiva.project_id);
    impostaGruppoProgetti(true, true);
  }
  renderizzaConversazioni();
}

async function apriLaPrimaDisponibile() {
  if (APP_CODE) {
    apriHomeCode();
    return;
  }
  const buona = (c) => !c.nascosta && !c.archived && !chatDiCodice(c);
  const prima = conversazioni.find((c) => buona(c) && !c.project_id) || conversazioni.find(buona);
  if (prima) await apriConversazione(prima.id);
  else await nuovaConversazione();
}

function aggiornaPiede() {
  btnBloccaOra.hidden = true; // si richiude uscendo dall'area protetta
}

async function apriDaElenco(conv) {
  if (conv.nascosta) {
    await chiediPin();
    return;
  }
  await apriConversazione(conv.id);
}

// Quando si lascia una chat rimasta vuota (nessun messaggio) la si scarta, così l'elenco
// non si riempie di "Nuova chat" inutili.
async function scartaVuotaAttiva(dopoId) {
  const id = conversazioneAttivaId;
  if (!id || id === dopoId || numMessaggi !== 0 || inviandoOra) return;
  const conv = conversazioni.find((c) => c.id === id);
  if (!conv) return;
  conversazioni = conversazioni.filter((c) => c.id !== id);
  conversazioneAttivaId = null;
  try {
    // Il server elimina solo se e' davvero vuota e Jack non ci sta lavorando.
    await fetch(`/api/conversations/${id}?solo_vuota=1`, { method: "DELETE" });
  } catch {
    /* se non riesce resta una chat vuota: nessun danno */
  }
}

let aperturaSeq = 0;
async function apriConversazione(convId) {
  // Si cambia chat mentre Jack risponde in un'altra: quella risposta continua sul server
  // e si rivede tornando li', ma non deve finire in questa.
  if (inviandoOra && convId !== conversazioneAttivaId) lasciaInvioInCorso?.();
  const scelta = conversazioni.find((c) => c.id === convId);
  // Una sessione di Jack Code si apre nella sua app, una chat normale nella chat.
  if (scelta && chatDiCodice(scelta) !== APP_CODE) {
    location.href = `${APP_CODE ? "/chat" : "/code"}?c=${encodeURIComponent(convId)}`;
    return;
  }
  if (modoProtetto && scelta && !scelta.protetta) await esciAreaProtetta({ naviga: false });
  if (scelta?.protetta) areaProtettaEl.hidden = true;
  chiudiPaginaProgetti();
  // Svuota subito la vista (con un piccolo caricamento) invece di aspettare la risposta
  // del server: altrimenti, con una rete lenta, restano visibili per un momento i
  // messaggi della chat precedente, come se Jack "si ricordasse" ancora di quella.
  // Se la chat e' gia' salvata sul dispositivo si mostra subito, e si aggiorna solo se
  // il server ha qualcosa di diverso (es. messaggi scritti da un altro dispositivo).
  const salvati = scelta?.protetta ? null : messaggiDallaCache(convId);
  let mostrati = null;
  const seq = ++aperturaSeq;
  if (convId !== conversazioneAttivaId) {
    sfumaMessaggi();
    messaggiEl.innerHTML = "";
    if (isMobile()) chiudiSidebar(); // il menu si chiude subito, non quando risponde il server
    scartaVuotaAttiva(convId);
    // Da adesso si scrive in questa chat: prima un messaggio mandato mentre si caricava finiva nella vecchia.
    conversazioneAttivaId = convId;
    numMessaggi = salvati ? salvati.totale : 0;
    if (salvati) {
      disegnaMessaggiInBlocco(salvati.messaggi, false, salvati.primo);
      mostrati = JSON.stringify(salvati.messaggi);
    } else {
      const caricamento = document.createElement("div");
      caricamento.className = "caricamento-conversazione";
      caricamento.textContent = "Caricamento…";
      messaggiEl.appendChild(caricamento);
    }
  }
  const r = await api(`/api/conversations/${convId}/messages`);
  if (seq !== aperturaSeq) return; // intanto hai aperto un'altra chat: vale quella
  if (!r.ok) {
    if (r.status !== 423) {
      messaggiEl.innerHTML = "";
      if (conversazioneAttivaId === convId && !inviandoOra) { conversazioneAttivaId = null; numMessaggi = 0; }
      avviso(await erroreDa(r));
    }
    return;
  }
  const dati = await r.json();
  if (seq !== aperturaSeq) return;
  if (inviandoOra && conversazioneAttivaId === convId) return; // hai gia' scritto qui: la chat la ridisegna l'invio
  conversazioneAttivaId = convId;
  numMessaggi = 0;
  const recenti = dati.messages.slice(-80);
  if (mostrati !== JSON.stringify(recenti)) {
    messaggiEl.innerHTML = "";
    disegnaMessaggiInBlocco(dati.messages);
  } else if (dati.messages.length > recenti.length) {
    // Chat lunga gia' mostrata dal dispositivo: niente secondo disegno (era il lag all'apertura),
    // si aggiorna solo «Mostra i messaggi precedenti» perche' porti a tutta la chat.
    const nuovo = pulsantePrecedenti(dati.messages, dati.messages.length - MESSAGGI_VISIBILI);
    const vecchio = messaggiEl.querySelector(".btn-messaggi-precedenti");
    if (vecchio) vecchio.replaceWith(nuovo); else messaggiEl.prepend(nuovo);
  }
  salvaMessaggiInCache(convId, dati.messages);
  numMessaggi = dati.messages.length;
  aggiornaPulsantiRigenera();
  const conv = conversazioni.find((c) => c.id === convId);
  if (conv?.project_id) {
    progettiAperti.add(conv.project_id);
    salvaProgettiAperti();
    impostaGruppoProgetti(true, true);
  }
  renderizzaConversazioni();
  if (isMobile()) chiudiSidebar();
  seguiRispostaInCorso(convId);
}

// projectId: se presente la chat nasce dentro quel progetto.
async function nuovaConversazione(projectId) {
  if (inviandoOra) lasciaInvioInCorso?.(); // la risposta in corso resta nella sua chat
  const progetto = typeof projectId === "string" ? projectId : null;
  if (APP_CODE && !progetto) {
    // In Jack Code «nuova» vuol dire la schermata iniziale (si sceglie PC e cartella).
    if (isMobile()) chiudiSidebar();
    apriHomeCode();
    return;
  }
  const attiva = conversazioni.find((c) => c.id === conversazioneAttivaId);
  const protetta = modoProtetto && (!progetto || !!progetti.find((p) => p.id === progetto)?.locked);
  areaProtettaEl.hidden = true;
  chiudiPaginaProgetti();
  // Se la chat aperta è ancora vuota (e nel posto giusto) si riusa, senza riempire l'elenco di chat vuote.
  if (attiva && numMessaggi === 0 && (attiva.project_id || null) === progetto && !!attiva.protetta === protetta) {
    if (isMobile()) chiudiSidebar();
    inputEl.focus();
    return;
  }
  const corpo = progetto ? { project_id: progetto } : {};
  if (protetta) corpo.protetta = true;
  const r = await api("/api/conversations", { json: corpo });
  if (!r.ok) {
    avviso(await erroreDa(r));
    return;
  }
  const conv = await r.json();
  await scartaVuotaAttiva(conv.id);
  conversazioni.unshift({ ...conv, project_id: progetto, pinned: false, locked: !!conv.locked, protetta, nascosta: false });
  if (progetto) {
    progettiAperti.add(progetto);
    salvaProgettiAperti();
    impostaGruppoProgetti(true, true);
  }
  conversazioneAttivaId = conv.id;
  numMessaggi = 0;
  messaggiEl.innerHTML = "";
  sfumaMessaggi();
  renderizzaConversazioni();
  if (isMobile()) chiudiSidebar();
  inputEl.focus();
}
btnNuovaChat.addEventListener("click", () => nuovaConversazione());
btnNuovaChatHeader.addEventListener("click", () => nuovaConversazione());

// --- Messaggi ---

// Marker dei media generati da Jack o caricati dall'utente: ![nome](/media/<id>.<ext>).
// Accetta anche un blob: locale (object URL), usato SOLO per l'anteprima immediata di un
// allegato appena scelto, prima ancora che il server risponda e lo salvi per davvero.
// Il testo tra [] (nome) e' usato come etichetta per gli allegati che non sono immagini
// (audio, documenti) e come alt per le immagini; per i media generati da Jack e' vuoto.
const RE_MEDIA = /!\[([^\]]*)\]\((\/media\/[A-Za-z0-9._-]+|blob:[^\s)]+)\)/g;
const ESTENSIONI_VIDEO = ["mp4", "webm", "mov"];
const ESTENSIONI_AUDIO = ["mp3", "wav", "ogg", "m4a", "weba"];
const ESTENSIONI_IMMAGINE = ["jpg", "jpeg", "png", "webp", "gif"];

// Un blob: locale non ha un'estensione leggibile nell'URL: si usa quella del nome del file
// originale (messo tra [] nel marker), se c'e'.
function estensioneDi(nome, url) {
  const daNome = (nome || "").split(".").pop().toLowerCase();
  if (daNome && daNome.length <= 4 && daNome !== (nome || "").toLowerCase()) return daNome;
  return url.split(".").pop().toLowerCase().split("?")[0];
}

function aggiungiContenutoTesto(div, testo, markdown) {
  // Inserisce il testo mostrando come <img>/<video>/<audio>/link i marker /media/...,
  // e tutto il resto come testo semplice (niente HTML, per sicurezza).
  let ultimo = 0;
  let m;
  RE_MEDIA.lastIndex = 0;
  let haMedia = false;
  while ((m = RE_MEDIA.exec(testo)) !== null) {
    haMedia = true;
    const prima = testo.slice(ultimo, m.index).trim();
    if (prima) div.appendChild(creaBloccoTesto(prima, markdown));
    const nome = m[1];
    const url = m[2];
    const estensione = estensioneDi(nome, url);
    if (ESTENSIONI_VIDEO.includes(estensione)) {
      const contenitore = document.createElement("div");
      contenitore.className = "video-wrap";
      const v = document.createElement("video");
      v.src = url;
      v.controls = true;
      v.className = "media-generato";
      v.addEventListener("error", () => {
        if (!url.startsWith("/media/")) return;
        const nota = document.createElement("div");
        nota.className = "media-sparito";
        nota.textContent = url.startsWith("/media/rb")
          ? "Questo video non c'è più: con il piano Gratis i video allegati restano un giorno."
          : "Questo video non si riesce a caricare.";
        contenitore.replaceWith(nota);
      }, { once: true });
      contenitore.appendChild(v);
      contenitore.appendChild(
        creaPulsanteEspandi(() => apriOverlayMedia(nome, url, "video"))
      );
      div.appendChild(contenitore);
    } else if (ESTENSIONI_AUDIO.includes(estensione)) {
      const a = document.createElement("audio");
      a.src = url;
      a.controls = true;
      a.className = "media-generato media-audio";
      div.appendChild(a);
    } else if (ESTENSIONI_IMMAGINE.includes(estensione)) {
      const img = document.createElement("img");
      img.src = url;
      img.alt = nome || "";
      img.className = "media-generato";
      if (!url.startsWith("blob:")) img.loading = "lazy"; // quelle appena scelte ci sono gia'
      img.dataset.ingrandibile = "1";
      img.addEventListener("click", () => apriOverlayMedia(nome, url, "immagine"));
      div.appendChild(img);
    } else {
      // Documento (PDF, Word, Excel, PowerPoint, testo, o tipo sconosciuto): link
      // cliccabile per aprirlo/scaricarlo, invece di mostrare solo il nome come testo morto.
      const link = document.createElement("a");
      link.href = url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.className = "allegato-file";
      link.textContent = "📄 " + (nome || "file allegato");
      // Il PDF il browser lo sa mostrare da solo (a differenza di Word/Excel/PowerPoint):
      // si apre ingrandito qui invece di scaricarlo o saltare in una scheda nuova.
      if (estensione === "pdf") {
        link.addEventListener("click", (e) => {
          e.preventDefault();
          apriOverlayMedia(nome, url, "pdf");
        });
      }
      div.appendChild(link);
    }
    ultimo = m.index + m[0].length;
  }
  const resto = testo.slice(ultimo).trim();
  if (resto || !haMedia) {
    const contenuto = haMedia ? resto : testo;
    if (contenuto) div.appendChild(creaBloccoTesto(contenuto, markdown));
  }
}

// Piccolo pulsante "↗" sopra un video per aprirlo ingrandito (il video ha già i suoi
// controlli nativi, quindi non si può usare il click sul video stesso per questo).
function creaPulsanteEspandi(onClick) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn-espandi-video";
  b.title = "Ingrandisci";
  b.setAttribute("aria-label", "Ingrandisci");
  b.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><path d="M15 3h6v6"/><path d="M9 21H3v-6"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>';
  b.addEventListener("click", (e) => {
    e.stopPropagation();
    onClick();
  });
  return b;
}

const overlayMedia = document.getElementById("overlay-media");
const overlayMediaNome = document.getElementById("overlay-media-nome");
const overlayMediaContenuto = document.getElementById("overlay-media-contenuto");
const overlayMediaScarica = document.getElementById("overlay-media-scarica");
const overlayMediaApri = document.getElementById("overlay-media-apri");

// Apre un allegato (foto, video o PDF) ingrandito sopra tutta la chat, con i pulsanti
// per scaricarlo o aprirlo in una scheda a parte — come quando si clicca un allegato qui su Claude.
function apriOverlayMedia(nome, url, tipo) {
  overlayMediaNome.textContent = nome || "";
  overlayMediaScarica.href = url;
  overlayMediaScarica.download = nome || "";
  overlayMediaApri.onclick = () => window.open(url, "_blank", "noopener,noreferrer");
  overlayMediaContenuto.innerHTML = "";
  if (tipo === "immagine") {
    const img = document.createElement("img");
    img.src = url;
    img.alt = nome || "";
    overlayMediaContenuto.appendChild(img);
  } else if (tipo === "video") {
    const v = document.createElement("video");
    v.src = url;
    v.controls = true;
    v.autoplay = true;
    overlayMediaContenuto.appendChild(v);
  } else if (tipo === "pdf") {
    const iframe = document.createElement("iframe");
    iframe.src = url;
    overlayMediaContenuto.appendChild(iframe);
  }
  overlayMedia.hidden = false;
}

function chiudiOverlayMedia() {
  overlayMedia.hidden = true;
  overlayMediaContenuto.innerHTML = ""; // ferma video/audio in riproduzione e scarica il PDF dalla memoria
}
document.getElementById("overlay-media-chiudi").addEventListener("click", chiudiOverlayMedia);
overlayMedia.addEventListener("click", (e) => {
  if (e.target === overlayMedia) chiudiOverlayMedia();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !overlayMedia.hidden) chiudiOverlayMedia();
});

// Testo di un messaggio: le risposte di Jack sono formattate (markdown), quelle dell'utente no.
function creaBloccoTesto(testo, markdown) {
  const p = document.createElement("div");
  p.className = "testo-msg" + (markdown ? " markdown" : "");
  if (markdown && window.renderizzaMarkdown) p.appendChild(window.renderizzaMarkdown(testo));
  else p.textContent = testo;
  return p;
}

// Messaggi salvati nel vecchio formato ("[Audio allegato]", "📎 file"): il file non c'e'
// piu', quindi si possono solo copiare. Quelli con ![nome](/media/...) invece si possono
// modificare e reinviare: il file viene ripreso dal server e rimandato.
const RE_VECCHIO_ALLEGATO = /^(\[[^\]]*(allegat|vocale)[^\]]*\]|📎)/;

// Divide un messaggio dell'utente in testo + allegati (foto, video, documenti).
function separaAllegati(testo) {
  const allegati = [];
  const pulito = String(testo || "").replace(RE_MEDIA, (_, nome, url) => {
    allegati.push({ nome: nome || "file", url });
    return "";
  }).trim();
  return { testo: pulito, allegati };
}

// etichetta: testo (per i pochi pulsanti ancora testuali, es. "✎") oppure, se inizia
// con "<svg", un'icona (da IC.xxx) mostrata al posto del testo; il titolo resta sempre
// come "title" (tooltip al passaggio del mouse) e come etichetta per chi legge lo schermo.
function creaPulsanteAzione(etichetta, titolo, onClick) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn-azione-msg";
  if (etichetta.startsWith("<svg")) {
    b.innerHTML = etichetta;
    b.classList.add("solo-icona");
  } else {
    b.textContent = etichetta;
  }
  b.dataset.tip = titolo;
  b.setAttribute("aria-label", titolo);
  b.addEventListener("click", onClick);
  return b;
}

// «Copiato»: l'icona diventa una spunta e l'etichetta lo dice, poi torna com'era.
function segnaCopiato(b, iconaPrima = IC.copia, etichettaPrima = "Copia") {
  clearTimeout(b._copiato);
  const etichetta = b.querySelector(":scope > span");
  b.querySelector("svg")?.remove();
  b.insertAdjacentHTML("afterbegin", IC.controlla);
  b.classList.add("fatto");
  b.dataset.tip = "Copiato";
  if (etichetta) etichetta.textContent = "Copiato";
  b._copiato = setTimeout(() => {
    b.querySelector("svg")?.remove();
    b.insertAdjacentHTML("afterbegin", iconaPrima);
    b.classList.remove("fatto");
    b.dataset.tip = etichettaPrima;
    if (etichetta) etichetta.textContent = etichettaPrima;
  }, 1600);
}

// L'ora di un messaggio, con la data completa nell'etichetta che compare passandoci sopra.
function creaOra(d, classe) {
  const t = document.createElement("time");
  t.className = classe;
  if (!d || Number.isNaN(d.getTime())) return t;
  t.textContent = oraMessaggio(d);
  t.dateTime = d.toISOString();
  t.dataset.tip = d.toLocaleString("it-IT", { weekday: "long", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
  return t;
}

// Nota che il server aggiunge al testo salvato quando l'utente ha premuto Stop a metà
// risposta (app/main.py, _salva_interrotta): va riconosciuta e tolta dal testo mostrato,
// per offrire al suo posto un vero pulsante "Riprendi" invece della nota scritta.
const MARCATORE_INTERROTTA = "\n\n_(risposta interrotta)_";

// Riepilogo apribile dei passaggi di una risposta (es. 3 ricerche sul web): salvato
// col messaggio (vedi storage.py, campo extra), quindi resta anche riapendo una chat
// vecchia, non solo nella conversazione dal vivo.
function creaTracciaRagionamento(passi) {
  const cont = document.createElement("div");
  cont.className = "traccia-ragionamento";
  const intestazione = document.createElement("button");
  intestazione.type = "button";
  intestazione.className = "traccia-intestazione";
  intestazione.setAttribute("aria-expanded", "false");
  const etichetta = document.createElement("span");
  etichetta.className = "traccia-etichetta";
  etichetta.textContent = "Ragionamento";
  const conta = document.createElement("span");
  conta.className = "traccia-conta";
  conta.textContent = passi.length === 1 ? senzaPuntini(passi[0]) : `${passi.length} passaggi`;
  const freccia = document.createElement("span");
  freccia.className = "traccia-freccia";
  freccia.innerHTML = IC.freccia;
  intestazione.append(etichetta, conta, freccia);
  const elenco = document.createElement("ol");
  elenco.className = "traccia-elenco";
  elenco.hidden = true;
  passi.forEach((p) => {
    const li = document.createElement("li");
    li.textContent = senzaPuntini(p);
    elenco.appendChild(li);
  });
  intestazione.addEventListener("click", () => {
    elenco.hidden = !elenco.hidden;
    cont.classList.toggle("aperta", !elenco.hidden);
    intestazione.setAttribute("aria-expanded", String(!elenco.hidden));
  });
  cont.appendChild(intestazione);
  cont.appendChild(elenco);
  return cont;
}

function creaBloccoFonti(fonti) {
  const cont = document.createElement("div");
  cont.className = "blocco-fonti";
  const etichetta = document.createElement("span");
  etichetta.className = "blocco-fonti-etichetta";
  etichetta.textContent = fonti.length === 1 ? "Fonte:" : "Fonti:";
  cont.appendChild(etichetta);
  fonti.forEach((f) => {
    const a = document.createElement("a");
    a.href = f.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.className = "blocco-fonti-link";
    a.textContent = f.titolo || f.url;
    cont.appendChild(a);
  });
  return cont;
}

// Avvisi come quelli di Claude (crediti quasi finiti, chat lunga): una riga sotto la risposta, non salvata nella chat.
function mostraAvvisoCrediti(a) {
  const div = aggiungiMessaggio("errore", a.testo);
  div.parentElement.classList.add("crediti");
  const b = document.createElement("button");
  b.type = "button";
  b.className = "vedi-crediti";
  if (a.tipo === "chat_lunga") {
    b.textContent = "Nuova chat";
    b.onclick = () => nuovaConversazione(null);
  } else {
    b.textContent = a.tipo === "pagamenti" ? "Vedi il piano" : "Vedi i crediti"; // ricarica automatica, rinnovo non pagato
    b.onclick = () => window.apriImpostazioni && window.apriImpostazioni("abbonamento");
  }
  div.append(" ", b);
}

function aggiungiMessaggio(ruolo, testo, indice, passi, fonti, quando) {
  const tipo = ruolo === "user" ? "utente" : ruolo === "assistant" ? "jack" : "errore";
  const riga = document.createElement("div");
  riga.className = "riga " + tipo;
  if (indice !== undefined) riga.dataset.indice = String(indice);
  const div = document.createElement("div");
  div.className = "msg";
  if (ruolo === "assistant" && passi && passi.length) div.appendChild(creaTracciaRagionamento(passi));
  let testoMostrato = testo || "";
  const interrotta = ruolo === "assistant" && testoMostrato.endsWith(MARCATORE_INTERROTTA);
  if (interrotta) testoMostrato = testoMostrato.slice(0, -MARCATORE_INTERROTTA.length);
  aggiungiContenutoTesto(div, testoMostrato, ruolo === "assistant");
  if (ruolo === "assistant" && testoMostrato.trim()) {
    const azioni = document.createElement("div");
    azioni.className = "azioni-risposta";
    const copia = creaPulsanteAzione(IC.copia, "Copia", async () => {
      await window.copiaNegliAppunti(testoMostrato);
      segnaCopiato(copia);
    });
    copia.classList.add("btn-copia-risposta");
    azioni.appendChild(copia);
    azioni.appendChild(creaPulsanteAzione(IC.seleziona, "Seleziona testo", () => apriSelezioneTesto(testoMostrato)));
    // Risposta lunga (un documento, una lettera, un tema): si apre nella lavagna per lavorarci (static/lavagna.js).
    if (testoMostrato.length >= 600 && !testoMostrato.includes("](/media/")) {
      azioni.appendChild(creaPulsanteAzione(IC_LAVAGNA, "Apri nella lavagna",
        () => window.apriLavagna?.({ testo: testoMostrato.replace(MARCATORE_INTERROTTA, "").trim() })));
    }
    const altaVoce = creaPulsanteAzione(IC.voce, "Leggi ad alta voce", () => parlaTesto(testoMostrato));
    azioni.appendChild(altaVoce);
    if (interrotta) {
      const riprendi = document.createElement("button");
      riprendi.type = "button";
      riprendi.className = "btn-riprendi";
      riprendi.textContent = "↻ Risposta interrotta — riprendi";
      riprendi.addEventListener("click", () => riprendiRisposta());
      azioni.appendChild(riprendi);
    }
    azioni.appendChild(creaOra(quando ? new Date(quando) : new Date(), "ora-risposta"));
    div.appendChild(azioni);
  }
  if (ruolo === "assistant" && fonti && fonti.length) div.appendChild(creaBloccoFonti(fonti));
  if (ruolo === "user") {
    const vecchio = RE_VECCHIO_ALLEGATO.test(testo || "");
    if (!vecchio) {
      const parti = separaAllegati(testo);
      riga.dataset.testo = parti.testo;
      riga._allegati = parti.allegati;
    }
    riga._testoCompleto = testo || "";
    riga._quando = quando ? new Date(quando) : new Date();
    // Col mouse la barra compare passandoci sopra; col dito, con un tocco sul messaggio.
    div.addEventListener("click", (e) => {
      if (!col_dito.matches || e.target.closest("a, img, video, audio, button")) return;
      const sel = window.getSelection && window.getSelection();
      if (sel && !sel.isCollapsed && div.contains(sel.anchorNode)) return;
      const aperta = riga.classList.contains("mostra-azioni");
      messaggiEl.querySelectorAll(".mostra-azioni").forEach((x) => x.classList.remove("mostra-azioni"));
      riga.classList.toggle("mostra-azioni", !aperta);
    });
  }
  riga.appendChild(div);
  if (ruolo === "user") riga.appendChild(creaBarraMessaggio(riga));
  if (bloccoMessaggi) {
    bloccoMessaggi.appendChild(riga);
  } else {
    messaggiEl.appendChild(riga);
    // A fine risposta non si salta in fondo se stavi rileggendo piu' su.
    if (ruolo === "user" || !restaDoveSei) messaggiEl.scrollTop = messaggiEl.scrollHeight;
    restaDoveSei = false;
  }
  return div;
}
let restaDoveSei = false;

// Mentre si apre una chat intera i messaggi finiscono qui e vengono inseriti tutti
// insieme: prima ogni messaggio forzava il ricalcolo dell'intera chat per scorrere in
// fondo (100 messaggi = 100 ricalcoli sempre piu' pesanti) ed era lo scatto all'apertura.
let bloccoMessaggi = null;
// Nelle chat lunghe si disegnano subito solo gli ultimi messaggi (formattarli tutti
// bloccava la pagina per un attimo); i precedenti compaiono con un tocco.
const MESSAGGI_VISIBILI = 40;

function pulsantePrecedenti(messaggi, da, primo = 0) {
  const altri = document.createElement("button");
  altri.type = "button";
  altri.className = "btn-messaggi-precedenti";
  altri.textContent = `Mostra i ${da} messaggi precedenti`;
  altri.addEventListener("click", () => {
    const scroll = messaggiEl.scrollHeight - messaggiEl.scrollTop;
    messaggiEl.innerHTML = "";
    disegnaMessaggiInBlocco(messaggi, true, primo);
    aggiornaPulsantiRigenera();
    messaggiEl.scrollTop = messaggiEl.scrollHeight - scroll;
  });
  return altri;
}

function disegnaMessaggiInBlocco(messaggi, tutti = false, primo = 0) {
  bloccoMessaggi = document.createDocumentFragment();
  const da = tutti ? 0 : Math.max(0, messaggi.length - MESSAGGI_VISIBILI);
  if (da > 0) bloccoMessaggi.appendChild(pulsantePrecedenti(messaggi, da, primo));
  try {
    messaggi.forEach((m, i) => { if (i >= da) aggiungiMessaggio(m.role, m.content, primo + i, m.extra?.passi, m.extra?.fonti, m.created_at); });
  } finally {
    const blocco = bloccoMessaggi;
    bloccoMessaggi = null;
    messaggiEl.classList.add("senza-animazione");
    messaggiEl.appendChild(blocco);
    messaggiEl.scrollTop = messaggiEl.scrollHeight;
    requestAnimationFrame(() => messaggiEl.classList.remove("senza-animazione"));
  }
}

// Il pulsante "rigenera" compare solo sull'ultima risposta di Jack.
function aggiornaPulsantiRigenera() {
  messaggiEl.querySelectorAll(".btn-rigenera").forEach((b) => b.remove());
  const righe = Array.from(messaggiEl.querySelectorAll(".riga"));
  const ultima = righe[righe.length - 1];
  if (!ultima || !ultima.classList.contains("jack")) return;
  const precedente = righe[righe.length - 2];
  if (!precedente || precedente.dataset.testo === undefined) return;
  let azioni = ultima.querySelector(".azioni-risposta");
  if (!azioni) {
    azioni = document.createElement("div");
    azioni.className = "azioni-risposta";
    ultima.querySelector(".msg").appendChild(azioni);
  }
  const b = creaPulsanteAzione(IC.rigenera, "Rigenera la risposta", () => rigeneraRisposta(precedente));
  b.classList.add("btn-rigenera");
  azioni.appendChild(b);
}

function rimuoviRigheDa(riga) {
  let r = riga;
  while (r) {
    const prossima = r.nextElementSibling;
    r.remove();
    r = prossima;
  }
}

async function rigeneraRisposta(rigaUtente) {
  if (inviandoOra) return;
  await rimandaMessaggio(rigaUtente, rigaUtente.dataset.testo || "", rigaUtente._allegati || []);
}

// Riprende i file degli allegati (dal server, o quelli appena scelti) per rimandarli.
async function fileDegliAllegati(allegati) {
  return Promise.all(allegati.map(async (a) => {
    if (a.file) return a.file;
    // Gia' sul server: si rimanda il suo indirizzo, senza riscaricarlo e ricaricarlo (anche un video da 2 GB).
    if (/^\/media\/[A-Za-z0-9]+\.\w+$/.test(a.url || "")) return { nome: a.nome, url: a.url };
    const r = await fetch(a.url);
    if (!r.ok) throw new Error(`non riesco a riprendere ${a.nome}`);
    const blob = await r.blob();
    // "text/plain; charset=utf-8" -> "text/plain": il server riconosce il tipo senza extra.
    const tipo = (blob.type || "application/octet-stream").split(";")[0].trim();
    return new File([blob], a.nome, { type: tipo });
  }));
}

// Riscrive la conversazione da questo messaggio in poi, con il testo e gli allegati dati.
async function rimandaMessaggio(riga, testo, allegati) {
  if (inviandoOra || riga.dataset.indice === undefined) return;
  let files = [];
  try {
    files = await fileDegliAllegati(allegati);
  } catch (e) {
    mostraAvvisoBreve("Non riesco a riprendere un allegato: " + e.message);
    return;
  }
  if (!testo.trim() && !files.length) return;
  const indice = Number(riga.dataset.indice);
  const comEra = riga.dataset.testo || "";
  rimuoviRigheDa(riga);
  inviaMessaggio(testo.trim(), files, indice, comEra.trim());
}

function mostraAvvisoBreve(testo) {
  const a = document.createElement("div");
  a.className = "avviso-breve";
  a.textContent = testo;
  document.body.appendChild(a);
  setTimeout(() => a.remove(), 2600);
}

// Sotto ogni mio messaggio: quando l'ho scritto, e Modifica, Copia, Reinvia.
const col_dito = window.matchMedia("(hover: none)");
function oraMessaggio(d) {
  const oggi = new Date();
  const ora = d.toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === oggi.toDateString()) return ora;
  const giorno = d.toLocaleDateString("it-IT", { day: "numeric", month: "short", ...(d.getFullYear() !== oggi.getFullYear() ? { year: "numeric" } : {}) });
  return `${giorno}, ${ora}`;
}
const IC_LAVAGNA = '<svg viewBox="0 0 24 24" class="icona"><rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4M7 9h6M7 12h9"/></svg>';

function creaBarraMessaggio(riga) {
  const barra = document.createElement("div");
  barra.className = "msg-barra";
  barra.appendChild(creaOra(riga._quando, "ora-messaggio"));
  const tasto = (testo, icona, azione, resta = false) => {
    const b = document.createElement("button");
    b.type = "button";
    b.innerHTML = icona;
    b.dataset.tip = testo;
    b.setAttribute("aria-label", testo);
    b.addEventListener("click", (e) => { e.stopPropagation(); if (!resta) riga.classList.remove("mostra-azioni"); azione(b); });
    barra.appendChild(b);
  };
  const modificabile = riga.dataset.testo !== undefined && riga.dataset.indice !== undefined;
  if (modificabile) tasto("Modifica", IC.matita, () => { if (!inviandoOra) avviaModificaMessaggio(riga); });
  // Copia lascia la barra aperta per far vedere la spunta.
  tasto("Copia", IC.copia, (b) => window.copiaNegliAppunti(riga.dataset.testo ?? riga._testoCompleto).then(() => segnaCopiato(b)), true);
  if (modificabile) tasto("Reinvia", IC.rigenera, () => { if (!inviandoOra) rimandaMessaggio(riga, riga.dataset.testo, riga._allegati || []); });
  return barra;
}

// Pulsante "Riprendi" su una risposta che era stata fermata a metà (Stop): invece di
// ricominciare da capo, chiede a Jack di proseguire esattamente da dove si era fermato.
function riprendiRisposta() {
  if (inviandoOra) return;
  inviaMessaggio("Continua la tua risposta precedente esattamente da dove ti sei interrotto, senza ripetere quello che hai già scritto.", null);
}

function tipoAllegato(a) {
  const mime = a.file?.type || "";
  const est = estensioneDi(a.nome, a.url || "");
  if (mime.startsWith("image/") || ESTENSIONI_IMMAGINE.includes(est)) return "immagine";
  if (mime.startsWith("video/") || ESTENSIONI_VIDEO.includes(est)) return "video";
  return "documento";
}

// Modifica: la bolla diventa una casella con il testo, gli allegati (che si possono
// togliere) e "+" per aggiungerne altri (foto, video, documenti). Invia riscrive la
// conversazione da qui e Jack risponde di nuovo.
function avviaModificaMessaggio(riga) {
  if (inviandoOra || riga.classList.contains("in-modifica")) return;
  riga.classList.add("in-modifica");
  const msg = riga.querySelector(".msg");
  const originale = riga.dataset.testo || "";
  const allegati = (riga._allegati || []).slice();
  const anteprime = [];
  msg.style.display = "none";

  const box = document.createElement("div");
  box.className = "box-modifica";
  const testa = document.createElement("div");
  testa.className = "testa-modifica";
  testa.innerHTML = "<strong>Modifica messaggio</strong><span>Jack risponde di nuovo da qui</span>";
  // Quello che verra' riscritto si vede in trasparenza.
  const dopo = [];
  for (let r = riga.nextElementSibling; r; r = r.nextElementSibling) dopo.push(r);
  dopo.forEach((r) => r.classList.add("verra-rifatta"));
  const griglia = document.createElement("div");
  griglia.className = "box-modifica-allegati";
  const area = document.createElement("textarea");
  area.value = originale;
  area.placeholder = "Scrivi il messaggio…";
  area.rows = Math.min(8, Math.max(2, originale.split("\n").length + 1));
  const scegli = document.createElement("input");
  scegli.type = "file";
  scegli.multiple = true;
  scegli.hidden = true;
  scegli.accept = document.getElementById("input-file")?.accept || "";
  const azioni = document.createElement("div");
  azioni.className = "azioni-modifica";
  const aggiungi = document.createElement("button");
  aggiungi.type = "button";
  aggiungi.className = "btn-aggiungi-modifica";
  aggiungi.title = "Aggiungi foto, video o file";
  aggiungi.setAttribute("aria-label", "Aggiungi foto, video o file");
  aggiungi.innerHTML = IC.piu;
  const scattaBtn = document.createElement("button");
  scattaBtn.type = "button";
  scattaBtn.className = "btn-aggiungi-modifica";
  scattaBtn.title = "Scatta una foto";
  scattaBtn.setAttribute("aria-label", "Scatta una foto");
  scattaBtn.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>';
  const spazio = document.createElement("span");
  spazio.className = "spazio";
  const annulla = document.createElement("button");
  annulla.type = "button";
  annulla.textContent = "Annulla";
  const invia = document.createElement("button");
  invia.type = "button";
  invia.className = "primario";
  invia.textContent = "Invia";
  azioni.append(aggiungi, scattaBtn, spazio, annulla, invia);
  box.append(testa, griglia, area, azioni, scegli);
  riga.appendChild(box);
  // La casella cresce col testo.
  const cresci = () => { area.style.height = "auto"; area.style.height = area.scrollHeight + "px"; };
  area.addEventListener("input", cresci);
  cresci();
  area.focus();
  area.setSelectionRange(area.value.length, area.value.length);
  box.scrollIntoView({ block: "nearest", behavior: "smooth" });

  const aggiornaStatoInvia = () => { invia.disabled = !area.value.trim() && !allegati.length; };
  function disegna() {
    griglia.textContent = "";
    griglia.hidden = !allegati.length;
    allegati.forEach((a, i) => {
      const chip = document.createElement("div");
      const tipo = tipoAllegato(a);
      chip.className = "chip-allegato" + (tipo === "documento" ? " documento" : "");
      chip.title = a.nome;
      let src = a.url;
      if (a.file) {
        if (!a.anteprima) { a.anteprima = URL.createObjectURL(a.file); anteprime.push(a.anteprima); }
        src = a.anteprima;
      }
      if (tipo === "immagine") {
        const img = document.createElement("img");
        img.src = src; img.alt = a.nome;
        chip.appendChild(img);
      } else if (tipo === "video") {
        const v = document.createElement("video");
        v.src = src; v.muted = true; v.playsInline = true; v.preload = "metadata";
        chip.appendChild(v);
      } else {
        const icona = document.createElement("span");
        icona.className = "icona-doc";
        icona.innerHTML = IC_FILE;
        const nome = document.createElement("span");
        nome.className = "nome-doc";
        nome.textContent = a.nome;
        chip.append(icona, nome);
      }
      const togli = document.createElement("button");
      togli.type = "button";
      togli.className = "btn-chiudi-chip";
      togli.title = "Togli";
      togli.setAttribute("aria-label", "Togli " + a.nome);
      togli.innerHTML = IC_CHIUDI;
      togli.addEventListener("click", () => { allegati.splice(i, 1); disegna(); });
      chip.appendChild(togli);
      griglia.appendChild(chip);
    });
    aggiornaStatoInvia();
  }
  disegna();

  function chiudi() {
    box.remove();
    dopo.forEach((r) => r.classList.remove("verra-rifatta"));
    anteprime.forEach((u) => URL.revokeObjectURL(u));
    msg.style.display = "";
    riga.classList.remove("in-modifica");
  }
  aggiungi.addEventListener("click", () => scegli.click());
  scattaBtn.addEventListener("click", () => window.JackFotocamera.apri({
    modo: "foto",
    usa: (f) => { allegati.push({ nome: f.name, file: f }); disegna(); },
  }));
  scegli.addEventListener("change", () => {
    for (const f of scegli.files) allegati.push({ nome: f.name, file: f });
    scegli.value = "";
    disegna();
  });
  annulla.addEventListener("click", chiudi);
  area.addEventListener("input", aggiornaStatoInvia);
  const conferma = async () => {
    if (invia.disabled) return;
    invia.disabled = true;
    invia.textContent = "Invio…";
    const testo = area.value;
    const lista = allegati.slice();
    anteprime.forEach((u) => URL.revokeObjectURL(u));
    await rimandaMessaggio(riga, testo, lista);
    if (riga.isConnected) { invia.textContent = "Invia"; aggiornaStatoInvia(); }
  };
  invia.addEventListener("click", conferma);
  area.addEventListener("keydown", (e) => {
    const touch = window.matchMedia("(pointer: coarse)").matches;
    if (e.key === "Enter" && !e.shiftKey && !touch) { e.preventDefault(); conferma(); }
    if (e.key === "Escape") chiudi();
  });
}

// Usato dalla conversazione vocale (voce.js) e dagli esempi: manda il testo come un messaggio
// scritto, ma senza passare dalla casella (quello che avevi scritto li' resta dov'e').
// Con { vocale: true } Jack sa che la risposta sara' letta ad alta voce (risponde breve,
// senza elenchi) e manda il testo a pezzi a voce.js mentre lo scrive.
// Con { interrompi: true } una risposta ancora in corso si ferma prima (gli hai parlato sopra);
// partito() viene chiamata quando la domanda parte davvero.
let prossimoVocale = false;
window.apriConversazioneJack = (id) => apriConversazione(id); // «Jack guarda dal vivo» riapre la sua chat
window.fermaRispostaJack = () => { if (fermaRisposta) fermaRisposta(); };
window.inviaMessaggioJack = (testo, opzioni = {}) => {
  testo = String(testo || "").trim();
  if (!testo) return;
  const tentativi = opzioni.tentativi || 0;
  if (opzioni.interrompi && inviandoOra && tentativi < 3) {
    if (fermaRisposta) fermaRisposta();
    let fatto = false;
    const riprova = () => {
      if (fatto) return;
      fatto = true;
      window.removeEventListener("jack-invio-finito", riprova);
      setTimeout(() => window.inviaMessaggioJack(testo, { ...opzioni, tentativi: tentativi + 1 }), 0);
    };
    window.addEventListener("jack-invio-finito", riprova);
    setTimeout(riprova, 4000); // se lo Stop tarda, non si resta fermi
    return;
  }
  opzioni.partito?.();
  if (inviandoOra) {
    codaMessaggi.push({ testo, files: [], chat: conversazioneAttivaId, vocale: opzioni.vocale ? (opzioni.guida ? "guida" : "1") : false });
    aggiornaCodaMessaggio();
    return;
  }
  prossimoVocale = opzioni.vocale ? (opzioni.guida ? "guida" : "1") : false;
  inviaMessaggio(testo, []);
};

// «Leggi ad alta voce» su un messaggio: con la stessa voce della conversazione a voce
// (Impostazioni › Voce, la sceglie il server), e nella lingua del testo. Un secondo tocco ferma.
let letturaInCorso = null; // { controllo, audio, url }
function fermaLettura() {
  const l = letturaInCorso;
  letturaInCorso = null;
  if (!l) return false;
  l.controllo.abort();
  if (l.audio) { l.audio.onended = l.audio.onerror = null; l.audio.pause(); }
  if (l.url) URL.revokeObjectURL(l.url);
  return true;
}
async function parlaTesto(testo) {
  if (fermaLettura()) return;
  // Non leggere ad alta voce i marker dei media generati.
  const pulito = window.markdownInTesto((testo || "").replace(RE_MEDIA, "")).trim();
  if (!pulito) return;
  const l = { controllo: new AbortController(), audio: null, url: "" };
  letturaInCorso = l;
  try {
    const r = await fetch("/api/voce/parla", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ testo: pulito.slice(0, 6000) }),
      signal: l.controllo.signal,
    });
    if (!r.ok) {
      const e = new Error((await r.json().catch(() => ({}))).error || "");
      e.dalServer = true;
      throw e;
    }
    const blob = await r.blob();
    if (letturaInCorso !== l) return;
    l.url = URL.createObjectURL(blob);
    l.audio = new Audio(l.url);
    l.audio.onended = l.audio.onerror = () => { if (letturaInCorso === l) fermaLettura(); };
    await l.audio.play();
  } catch (e) {
    if (letturaInCorso !== l) return; // fermata a mano
    fermaLettura();
    avviso((e?.dalServer && e.message) || "Non riesco a leggerlo ad alta voce adesso: riprova tra poco.");
  }
}

// Svuota tutti gli allegati scelti e libera gli URL temporanei delle miniature
// (altrimenti ogni file scelto rimane in memoria finche' non si ricarica la pagina).
function rimuoviAllegato() {
  for (const f of fileInAttesa) if (f.anteprimaUrl) URL.revokeObjectURL(f.anteprimaUrl);
  fileInAttesa = [];
  inputFile.value = "";
  disegnaAllegati();
}

// Rimuove un singolo allegato dalla lista (X sul chip).
function rimuoviAllegatoSingolo(idx) {
  const f = fileInAttesa[idx];
  if (f && f.anteprimaUrl) URL.revokeObjectURL(f.anteprimaUrl);
  fileInAttesa.splice(idx, 1);
  disegnaAllegati();
}

const IC_CHIUDI = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
const IC_FILE = '<svg viewBox="0 0 24 24" class="icona" fill="none" stroke="currentColor"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>';

// Ridisegna da zero la riga dei chip degli allegati in attesa. Chiamata dopo ogni cambio
// (nuovo file aggiunto, chip rimosso, invio concluso). Niente grosse ristrutturazioni:
// basta un innerHTML azzerato e un paio di nodi per chip — resta fluido anche con molti.
function disegnaAllegati() {
  allegatoAnteprima.innerHTML = "";
  allegatoAnteprima.hidden = fileInAttesa.length === 0;
  fileInAttesa.forEach((f, idx) => {
    const chip = document.createElement("div");
    chip.className = "chip-allegato" + (f.tipo === "documento" ? " documento" : "");
    chip.title = f.file.name;
    if (f.tipo === "immagine") {
      const img = document.createElement("img");
      if (f.anteprimaUrl) img.src = f.anteprimaUrl;
      else chip.classList.add("in-preparazione");
      img.decoding = "async";
      img.alt = f.file.name;
      chip.appendChild(img);
    } else if (f.tipo === "video") {
      const v = document.createElement("video");
      v.src = f.anteprimaUrl;
      v.muted = true;
      v.playsInline = true;
      chip.appendChild(v);
    } else {
      const icona = document.createElement("span");
      icona.className = "icona-doc";
      icona.innerHTML = IC_FILE;
      chip.appendChild(icona);
      const nome = document.createElement("span");
      nome.className = "nome-doc";
      nome.textContent = f.file.name;
      chip.appendChild(nome);
    }
    const chiudi = document.createElement("button");
    chiudi.type = "button";
    chiudi.className = "btn-chiudi-chip";
    chiudi.title = "Rimuovi";
    chiudi.setAttribute("aria-label", "Rimuovi allegato");
    chiudi.innerHTML = IC_CHIUDI;
    chiudi.addEventListener("click", () => rimuoviAllegatoSingolo(idx));
    chip.appendChild(chiudi);
    allegatoAnteprima.appendChild(chip);
  });
}

// Aggiunge uno o piu' file scelti alla lista degli allegati in attesa (li classifica
// come immagine/video/documento per disegnarli nel modo giusto).
// Le foto grandi si rimpiccioliscono qui, una alla volta: decine di foto intere facevano
// scattare l'app e rendevano l'invio enorme.
const fotoRidotte = new WeakMap();
let fotoInFila = Promise.resolve();
function alleggerisci(file) {
  if (!/^image\/(jpe?g|png|webp|bmp)$/i.test(file.type) || file.size < 500000) return Promise.resolve(file);
  if (!fotoRidotte.has(file)) {
    const lavoro = fotoInFila.then(async () => {
      try {
        const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
        const scala = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
        const tela = document.createElement("canvas");
        tela.width = Math.round(bitmap.width * scala);
        tela.height = Math.round(bitmap.height * scala);
        const penna = tela.getContext("2d");
        penna.fillStyle = "#fff";
        penna.fillRect(0, 0, tela.width, tela.height);
        penna.drawImage(bitmap, 0, 0, tela.width, tela.height);
        bitmap.close();
        const blob = await new Promise((ok) => tela.toBlob(ok, "image/jpeg", 0.82));
        if (!blob || blob.size >= file.size) return file;
        const ridotto = new File([blob], file.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" });
        fotoRidotte.set(ridotto, Promise.resolve(ridotto));
        return ridotto;
      } catch {
        return file; // formato che il browser non apre: ci pensa il server
      }
    });
    fotoRidotte.set(file, lavoro);
    fotoInFila = lavoro;
  }
  return fotoRidotte.get(file);
}

// Quanto si puo' allegare col proprio piano (Impostazioni › Piano): si chiede al server una volta e si
// richiede dopo gli invii con allegati. Finche' non c'e', i controlli li fa solo il server.
let limitiAllegati = null;
let limitiInArrivo = null;
function caricaLimitiAllegati(forza = false) {
  if (limitiInArrivo && !forza) return limitiInArrivo;
  limitiInArrivo = fetch("/api/allegati/limiti")
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => { if (d) limitiAllegati = d; return limitiAllegati; })
    .catch(() => limitiAllegati);
  return limitiInArrivo;
}
window.limitiAllegatiJack = () => limitiAllegati;
(window.requestIdleCallback || ((f) => setTimeout(f, 2500)))(() => caricaLimitiAllegati());
const NOMI_PIANI = { gratis: "Gratis", plus: "Plus", pro: "Pro", max: "Max" };
const DURATE_VIDEO = new WeakMap(); // secondi di ogni video scelto: il server li controlla prima di caricarli
function genereFile(f) {
  const t = (f.type || "").toLowerCase();
  if (t.startsWith("image/")) return "foto";
  if (t.startsWith("video/")) return "video";
  if (t.startsWith("audio/")) return "audio";
  return "file";
}
function pesoLeggibile(b) {
  if (b >= 1073741824) return `${(b / 1073741824).toFixed(1).replace(".0", "").replace(".", ",")} GB`;
  return b >= 1048576 ? `${Math.max(1, Math.round(b / 1048576))} MB` : `${Math.max(1, Math.round(b / 1024))} KB`;
}
// Il motivo per cui un file non si puo' allegare col proprio piano, o null.
function problemaAllegato(file) {
  const l = limitiAllegati?.mio;
  if (!l) return null;
  const genere = genereFile(file);
  // Le foto si rimpiccioliscono prima di partire: conta il peso solo di quelle che non si possono ridurre.
  if (genere === "foto" && /^image\/(jpe?g|png|webp|bmp)$/i.test(file.type)) return null;
  const massimo = (genere === "video" ? l.video_mb : genere === "foto" ? l.foto_mb : l.file_mb) * 1048576;
  const piano = NOMI_PIANI[limitiAllegati.piano] || limitiAllegati.piano;
  const cosa = { foto: "le foto", video: "i video", audio: "gli audio", file: "i file" }[genere];
  if (file.size > massimo) return `«${file.name}» pesa ${pesoLeggibile(file.size)}: con il piano ${piano} ${cosa} arrivano a ${pesoLeggibile(massimo)}.`;
  const durata = DURATE_VIDEO.get(file);
  if (genere === "video" && durata > l.video_minuti * 60 + 2) {
    return `«${file.name}» dura ${Math.round(durata / 60)} minuti: con il piano ${piano} i video arrivano a ${l.video_minuti === 60 ? "1 ora" : l.video_minuti + " minuti"}.`;
  }
  return null;
}
// Toglie dalla casella i file che il piano non permette, e lo dice.
function scartaNonPermessi() {
  const problemi = [];
  fileInAttesa = fileInAttesa.filter((v) => {
    const p = problemaAllegato(v.file);
    if (p) { problemi.push(p); if (v.anteprimaUrl) URL.revokeObjectURL(v.anteprimaUrl); }
    return !p;
  });
  const quanti = limitiAllegati?.mio?.per_messaggio;
  if (quanti && fileInAttesa.length > quanti) {
    fileInAttesa.splice(quanti).forEach((v) => v.anteprimaUrl && URL.revokeObjectURL(v.anteprimaUrl));
    problemi.push(`In un messaggio puoi allegare fino a ${quanti} file con il piano ${NOMI_PIANI[limitiAllegati.piano] || ""}: gli altri mandali nel prossimo.`);
  }
  if (problemi.length) {
    avviso(problemi.join(" "), 7000);
    disegnaAllegati();
  }
}

function aggiungiFiles(elenco) {
  for (const file of elenco) {
    let tipo = "documento";
    let anteprimaUrl = null;
    if (file.type.startsWith("image/")) {
      tipo = "immagine";
    } else if (file.type.startsWith("video/")) {
      tipo = "video";
      anteprimaUrl = URL.createObjectURL(file);
      // La durata si legge dall'inizio del file (subito, anche per un video da 2 GB).
      const sonda = document.createElement("video");
      sonda.preload = "metadata";
      sonda.onloadedmetadata = () => {
        if (Number.isFinite(sonda.duration)) DURATE_VIDEO.set(file, sonda.duration);
        sonda.removeAttribute("src");
        scartaNonPermessi();
      };
      sonda.src = anteprimaUrl;
    }
    const voce = { file, tipo, anteprimaUrl };
    fileInAttesa.push(voce);
    if (tipo === "immagine") {
      // L'anteprima compare appena la foto e' pronta, gia' leggera.
      alleggerisci(file).then((leggera) => {
        if (!fileInAttesa.includes(voce)) return;
        voce.anteprimaUrl = URL.createObjectURL(leggera);
        disegnaAllegati();
      });
    }
  }
  disegnaAllegati();
  if (limitiAllegati) scartaNonPermessi();
  else caricaLimitiAllegati().then(scartaNonPermessi);
}

// --- Caricamento diretto nell'archivio (con l'archivio acceso): il file va da qui all'archivio, non
// passa dal server. Si vede l'avanzamento sotto il messaggio; «Stop» lo ferma.
function caricaUno(file, indirizzo, suAvanzamento, segnale) {
  return new Promise((ok, no) => {
    const x = new XMLHttpRequest();
    x.open("PUT", indirizzo);
    if (file.type) x.setRequestHeader("Content-Type", file.type);
    x.upload.onprogress = (ev) => { if (ev.lengthComputable) suAvanzamento(ev.loaded); };
    x.onload = () => (x.status >= 200 && x.status < 300 ? ok() : no(new Error(`l'archivio ha risposto ${x.status}`)));
    x.onerror = () => no(new Error("connessione interrotta"));
    x.onabort = () => no(new DOMException("Annullato", "AbortError"));
    if (segnale?.aborted) return x.onabort();
    segnale?.addEventListener("abort", () => x.abort(), { once: true });
    x.send(file);
  });
}
function barraCaricamento(riga, totale) {
  if (!riga || totale < 1500000) return () => {};
  const box = document.createElement("div");
  box.className = "carica-avanzamento";
  box.innerHTML = '<div class="carica-barra"><span></span></div><small></small>';
  riga.appendChild(box);
  const barra = box.querySelector("span");
  const scritta = box.querySelector("small");
  let ultimo = -1;
  return (quota) => {
    if (quota === null) return box.remove();
    const p = Math.min(100, Math.floor(quota * 100));
    if (p === ultimo) return;
    ultimo = p;
    barra.style.width = p + "%";
    scritta.textContent = p < 100 ? `Carico ${pesoLeggibile(totale)}: ${p}%` : "Caricato";
  };
}
async function caricaNellArchivio(files, riga, segnale) {
  const r = await fetch("/api/allegati/prepara", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file: files.map((f) => ({ nome: f.name, tipo: f.type, peso: f.size, durata: DURATE_VIDEO.get(f) || 0 })) }),
    signal: segnale,
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    const errore = new Error(d.error || "Non riesco a caricare gli allegati: riprova.");
    errore.limiteAllegati = true;
    throw errore;
  }
  const totale = files.reduce((s, f) => s + f.size, 0);
  const fatti = files.map(() => 0);
  const avanza = barraCaricamento(riga, totale);
  let prossimo = 0;
  const lavoratore = async () => {
    while (prossimo < files.length) {
      const i = prossimo++;
      await caricaUno(files[i], d.file[i].carica, (n) => { fatti[i] = n; avanza(fatti.reduce((a, b) => a + b, 0) / (totale || 1)); }, segnale);
      fatti[i] = files[i].size;
    }
  };
  try {
    await Promise.all(Array.from({ length: Math.min(3, files.length) }, lavoratore)); // 3 alla volta
  } catch (e) {
    fetch("/api/allegati/annulla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ file: d.file.map((x) => x.url) }) }).catch(() => {});
    if (e.name === "AbortError") throw e;
    const errore = new Error(`Caricamento non riuscito (${e.message}): riprova.`);
    errore.limiteAllegati = true;
    throw errore;
  } finally {
    avanza(null);
  }
  return d.file.map((x) => ({ url: x.url, nome: x.nome }));
}

// "Sto pensando": una riga sola, allineata, con il testo che luccica; sotto compaiono
// dal vivo i passaggi che Jack sta facendo (ricerche, pagine lette, azioni sul PC).
function mostraCaricamento() {
  const riga = document.createElement("div");
  riga.className = "riga jack";
  riga.innerHTML =
    '<div class="msg pensiero"><div class="pensiero-testa"><span class="pensiero-punto"></span>' +
    '<span class="pensiero-testo">Sto pensando</span></div><ol class="pensiero-passi"></ol></div>';
  messaggiEl.appendChild(riga);
  messaggiEl.scrollTop = messaggiEl.scrollHeight;
  return riga;
}

function senzaPuntini(t) {
  return String(t || "").replace(/\s*(…|\.\.\.)\s*$/, "");
}

// Un nuovo passaggio: quello in corso sta in alto (al posto di "Sto pensando"), quelli
// gia' fatti scendono nell'elenco sotto, con la spunta.
function aggiungiPassoPensiero(rigaCaricamento, testo) {
  const passi = rigaCaricamento.querySelector(".pensiero-passi");
  const testa = rigaCaricamento.querySelector(".pensiero-testo");
  window.dispatchEvent(new CustomEvent("jack-passo", { detail: testo })); // la diretta in Jack Code lo mostra
  if (!passi || !testa) return;
  const nuovo = senzaPuntini(testo);
  const attuale = testa.dataset.passo;
  if (attuale === nuovo) return;
  if (attuale) {
    const li = document.createElement("li");
    li.className = "fatto";
    li.textContent = attuale;
    passi.appendChild(li);
  }
  testa.dataset.passo = nuovo;
  testa.textContent = nuovo;
  const seguiFondo = messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight < 160;
  if (seguiFondo) messaggiEl.scrollTop = messaggiEl.scrollHeight;
}

// Jack riparte col testo (ha cambiato servizio AI): il passaggio in corso diventa fatto.
function riprendiPensiero(rigaCaricamento) {
  const passi = rigaCaricamento.querySelector(".pensiero-passi");
  const t = rigaCaricamento.querySelector(".pensiero-testo");
  if (!passi || !t) return;
  if (t.dataset.passo) {
    const li = document.createElement("li");
    li.className = "fatto";
    li.textContent = t.dataset.passo;
    passi.appendChild(li);
    delete t.dataset.passo;
  }
  t.textContent = "Sto pensando";
}

function impostaInvioOccupato(occupato, fermabile) {
  btnInvia.classList.toggle("stop", !!(occupato && fermabile));
  btnInvia.title = occupato && fermabile ? "Ferma la risposta (o scrivi e invia: si accoda)" : "Invia";
  btnAllega.disabled = occupato;
  // Accende le animazioni "accelerate" del logo (vedi style.css: body.scrivendo).
  document.body.classList.toggle("scrivendo", !!occupato);
}

// Messaggi scritti mentre Jack sta ancora rispondendo: aspettano in fila, si vedono uno per uno
// sopra la casella e partono da soli appena finisce. Ognuno si puo' mandare subito, riprendere o togliere.
let codaMessaggi = [];

function aggiornaCodaMessaggio() {
  const box = document.getElementById("coda-messaggio");
  box.hidden = !codaMessaggi.length;
  box.replaceChildren(...codaMessaggi.map((m) => {
    const riga = document.createElement("div");
    riga.className = "coda-voce";
    const testo = document.createElement("button");
    testo.type = "button";
    testo.className = "coda-testo";
    testo.title = "Tocca per modificarlo";
    testo.textContent = (m.files.length ? `📎 ${m.files.length} · ` : "") + (m.testo || m.files[0].name);
    testo.addEventListener("click", () => riprendiDallaCoda(m));
    const ora = document.createElement("button");
    ora.type = "button";
    ora.className = "coda-ora";
    ora.textContent = "Invia ora";
    ora.hidden = !fermaRisposta;
    ora.addEventListener("click", () => {
      codaMessaggi = [m, ...codaMessaggi.filter((x) => x !== m)];
      if (fermaRisposta) fermaRisposta(); // ferma la risposta: a chiusura parte questo
    });
    const via = document.createElement("button");
    via.type = "button";
    via.className = "coda-via";
    via.setAttribute("aria-label", "Togli dalla fila");
    via.textContent = "✕";
    via.addEventListener("click", () => {
      codaMessaggi = codaMessaggi.filter((x) => x !== m);
      aggiornaCodaMessaggio();
    });
    riga.append(testo, ora, via);
    return riga;
  }));
}

// Torna nella casella (con i suoi allegati) per correggerlo.
function riprendiDallaCoda(m) {
  codaMessaggi = codaMessaggi.filter((x) => x !== m);
  inputEl.value = [m.testo, inputEl.value].filter(Boolean).join("\n");
  if (m.files.length && !inviandoOra) aggiungiFiles(m.files);
  else if (m.files.length) { codaMessaggi.push({ ...m, testo: "" }); }
  ridimensionaInputMessaggio();
  aggiornaCodaMessaggio();
  inputEl.focus();
}

// Chiamata ogni volta che Jack finisce (risposta normale o dopo un "Consenti").
function svuotaCodaMessaggi() {
  if (inviandoOra || !codaMessaggi.length) return;
  const prossimo = codaMessaggi.shift();
  aggiornaCodaMessaggio();
  if (prossimo.chat && conversazioneAttivaId !== prossimo.chat) {
    // nel frattempo hai cambiato chat: non lo mando in quella sbagliata, e non cancello quello che stai scrivendo
    inputEl.value = [prossimo.testo, inputEl.value].filter((x) => x && x.trim()).join("\n");
    ridimensionaInputMessaggio();
    if (prossimo.files?.length) aggiungiFiles(prossimo.files);
    return;
  }
  prossimoVocale = prossimo.vocale || false;
  inviaMessaggio(prossimo.testo, prossimo.files);
}

let inviandoOra = false;
let urlTemporanei = [];

// troncaDa: se presente, è la posizione del messaggio dell'utente che si sta
// modificando (o di cui si rigenera la risposta): da lì in poi la conversazione
// viene riscritta.
// "Seleziona testo": la risposta in un foglio dove si sceglie solo il pezzo che serve
// (sul telefono, tenere premuto dentro una risposta lunga e formattata e' scomodo).
function testoSenzaSimboli(testo) {
  return testo
    .replace(/^```[\w+#.-]*\s*$/gm, "")
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/^\s*\|?\s*:?-{2,}[-|:\s]*$/gm, "")
    .replace(/\*\*([^*\n]+)\*\*/g, "$1")
    .replace(/(^|[^*])\*([^*\s][^*\n]*?)\*/g, "$1$2")
    .replace(/`([^`\n]+)`/g, "$1")
    .replace(/\[([^\]\n]+)\]\((https?:[^)\s]+)\)/g, "$1 ($2)")
    .replace(/^\s*[-*+]\s+/gm, "• ")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function apriSelezioneTesto(testo) {
  const vecchio = document.getElementById("foglio-selezione");
  if (vecchio) vecchio.remove();
  const sfondo = document.createElement("div");
  sfondo.id = "foglio-selezione";
  sfondo.className = "foglio-selezione";
  const foglio = document.createElement("div");
  foglio.className = "foglio-selezione-box";
  foglio.setAttribute("role", "dialog");
  foglio.setAttribute("aria-label", "Seleziona testo");
  const testa = document.createElement("div");
  testa.className = "foglio-selezione-testa";
  const titolo = document.createElement("strong");
  titolo.textContent = "Seleziona testo";
  const tuttoBtn = document.createElement("button");
  tuttoBtn.type = "button";
  tuttoBtn.className = "foglio-selezione-btn";
  tuttoBtn.textContent = "Copia tutto";
  const chiudi = document.createElement("button");
  chiudi.type = "button";
  chiudi.className = "foglio-selezione-btn primario";
  chiudi.textContent = "Fatto";
  testa.append(titolo, tuttoBtn, chiudi);
  const corpo = document.createElement("div");
  corpo.className = "foglio-selezione-testo";
  corpo.textContent = testoSenzaSimboli(testo);
  const nota = document.createElement("p");
  nota.className = "foglio-selezione-nota";
  nota.textContent = "Tieni premuto su una parola e trascina le maniglie per scegliere il pezzo, poi Copia.";
  foglio.append(testa, nota, corpo);
  sfondo.appendChild(foglio);
  document.body.appendChild(sfondo);
  const via = () => sfondo.remove();
  chiudi.addEventListener("click", via);
  sfondo.addEventListener("click", (e) => { if (e.target === sfondo) via(); });
  tuttoBtn.addEventListener("click", async () => {
    await window.copiaNegliAppunti(corpo.textContent);
    tuttoBtn.textContent = "Copiato ✓";
    setTimeout(() => { tuttoBtn.textContent = "Copia tutto"; }, 1500);
  });
  document.addEventListener("keydown", function esc(e) {
    if (e.key === "Escape" || !sfondo.isConnected) { via(); document.removeEventListener("keydown", esc); }
  });
}

// Fin dove il testo in arrivo e' "finito": l'ultima riga vuota fuori da un blocco di codice.
function confineStabile(testo, da) {
  let pos = testo.lastIndexOf("\n\n");
  while (pos > da) {
    if (((testo.slice(0, pos).match(/```/g) || []).length % 2) === 0) return pos + 2;
    pos = testo.lastIndexOf("\n\n", pos - 1);
  }
  return da;
}

// L'ultimo pezzo senza i simboli lasciati a meta': una riga fatta solo di "##" o "- ",
// una tabella di cui non e' ancora arrivata la riga "|---|", un grassetto non ancora chiuso.
function codaPulita(pezzo) {
  const righe = pezzo.split("\n");
  const ultima = righe[righe.length - 1];
  if (/^\s*(#{1,6}|[-*+]|\d+[.)]|>|`{1,3}[\w+#.-]*|\|)?\s*$/.test(ultima) && righe.length > 1) righe.pop();
  else if (/^\s*(#{1,6}|[-*+]|\d+[.)]|>)\s*$/.test(ultima)) righe.pop();
  // Tabella appena iniziata: si mostra quando arriva la riga di separazione.
  const inizioTab = righe.findIndex((r, i) => r.trim().startsWith("|") && !righe.slice(i + 1).some((x) => /^\s*\|?\s*:?-{2,}/.test(x)));
  if (inizioTab >= 0 && righe.slice(inizioTab).every((r) => r.trim().startsWith("|") || !r.trim())) righe.length = inizioTab;
  let t = righe.join("\n");
  const coda = righe[righe.length - 1] || "";
  if (((coda.match(/\*\*/g) || []).length % 2) === 1) t += "**";
  else if (((coda.replace(/\*\*/g, "").match(/\*/g) || []).length % 2) === 1 && !/^\s*\*\s/.test(coda)) t += "*";
  if (((coda.replace(/```/g, "").match(/`/g) || []).length % 2) === 1) t += "`";
  return t;
}

// Nel testo in arrivo c'e' un blocco di codice aperto e non ancora chiuso? Dove inizia (la riga ```),
// la lingua e il codice arrivato finora. Stesse regole di markdown.js.
// «chiusoFino»: dove finisce l'ultimo blocco di codice gia' chiuso (0 se nessuno).
function codiceAperto(testo) {
  let pos = 0;
  let aperto = null;
  let chiusoFino = 0;
  while (pos < testo.length) {
    const a = testo.indexOf("\n", pos);
    if (a < 0) break; // l'ultima riga non e' finita: non apre ne' chiude niente
    const riga = testo.slice(pos, a).trim();
    if (aperto) {
      if (/^```\s*$/.test(riga)) { aperto = null; chiusoFino = a + 1; }
    } else {
      const m = /^```\s*([\w+#.-]*)\s*$/.exec(riga);
      if (m) aperto = { inizio: pos, lingua: m[1], da: a + 1 };
    }
    pos = a + 1;
  }
  codiceAperto.chiusoFino = chiusoFino;
  if (!aperto) return null;
  // L'ultima riga potrebbe essere la chiusura che sta arrivando («`» o «``»): non la si mostra.
  let codice = testo.slice(aperto.da);
  const ultima = codice.slice(codice.lastIndexOf("\n") + 1);
  if (/^\s*`{1,3}\s*$/.test(ultima)) codice = codice.slice(0, codice.length - ultima.length);
  return { inizio: aperto.inizio, lingua: aperto.lingua, codice: codice.replace(/\n$/, "") };
}

async function inviaMessaggio(testo, files, troncaDa, testoOriginale) {
  // Accetta sia la vecchia firma (un singolo File) sia la nuova (lista di File), cosi'
  // da non rompere i vecchi chiamanti ("Continua", riscrivi, coda).
  const lista = Array.isArray(files) ? files : (files ? [files] : []);
  const riscrittura = troncaDa !== undefined && troncaDa !== null;
  if (APP_CODE && !conversazioneAttivaId && !riscrittura) {
    // In Jack Code un messaggio senza sessione non diventa mai una chat normale: si torna a
    // scegliere PC e cartella, col testo ancora nella casella (accanto a quello gia' scritto).
    inputEl.value = [inputEl.value.trim(), testo].filter(Boolean).join("\n");
    ridimensionaInputMessaggio();
    window.JackCode?.inviaDaCapo?.();
    return;
  }
  inviandoOra = true;
  if (lista.length) {
    impostaInvioOccupato(true);
    lista.splice(0, lista.length, ...(await Promise.all(lista.map(alleggerisci))));
  }
  const posizioneUtente = riscrittura ? troncaDa : numMessaggi;
  // Anteprima locale immediata (prima ancora che il server risponda e lo salvi per davvero):
  // usa l'URL temporaneo dei file scelti, cosi' si vedono subito le foto/video veri invece
  // di un testo "📎 nomefile". I blob URL vengono revocati nel finally: se non lo facciamo
  // ogni invio con allegati lascia byte dentro al browser (memory leak).
  // Gli indirizzi delle foto di messaggi non piu' a schermo si liberano adesso; quelli visibili
  // restano validi (altrimenti la foto appena inviata si rompeva e non si ingrandiva).
  urlTemporanei = urlTemporanei.filter((u) => messaggiEl.querySelector(`[src="${u}"]`) || (URL.revokeObjectURL(u), false));
  // Nella lista ci sono File scelti adesso e allegati gia' sul server ({nome, url}, rimandando un messaggio).
  const blobTemporanei = lista.map((f) => (f instanceof Blob ? URL.createObjectURL(f) : null));
  // Nel nome niente parentesi quadre ne' a capo: romperebbero ![nome](indirizzo) e si vedrebbe il codice.
  const nomeMarcatore = (x) => String(x || "file").replace(/\[/g, "(").replace(/\]/g, ")").replace(/\s+/g, " ").trim() || "file";
  const marker = lista.map((f, i) => `![${nomeMarcatore(f.name || f.nome)}](${blobTemporanei[i] || f.url})`).join(" ");
  const bollaUtente = aggiungiMessaggio(
    "user",
    lista.length ? `${marker}${testo ? " " + testo : ""}` : testo,
    posizioneUtente
  );
  const rigaUtente = bollaUtente.parentElement;
  // Il messaggio "parte" dalla casella; con allegati resta segnato finche' il caricamento non e' finito.
  rigaUtente?.classList.add("appena-inviata");
  if (lista.length) rigaUtente?.classList.add("in-invio");
  if (lista.length && rigaUtente) {
    rigaUtente._allegati = lista.map((f, i) => (f instanceof Blob ? { nome: f.name, file: f, url: blobTemporanei[i] } : { nome: f.nome, url: f.url }));
  }
  aggiornaPulsantiRigenera();
  const rigaCaricamento = mostraCaricamento();
  impostaInvioOccupato(true);
  renderizzaConversazioni();
  const corpo = new FormData();
  corpo.append("message", testo);
  corpo.append("conversation_id", conversazioneAttivaId || "");
  corpo.append("stream", "1");
  if (APP_CODE) {
    corpo.append("app", "code");
    // Al telefono e sul tablet editor e anteprima non ci sono: Jack lo sa e racconta invece di mostrare.
    if (typeof JACK_COMPUTER !== "undefined" && !JACK_COMPUTER) corpo.append("dispositivo", "telefono");
    // La modalita' di autorizzazione scelta (Auto, Manuale, ...): decide cosa Jack fa da solo.
    const modoCode = window.JackCode?.modo?.();
    if (modoCode) corpo.append("modo", modoCode);
  }
  if (prossimoVocale) corpo.append("vocale", prossimoVocale === "guida" ? "guida" : "1");
  prossimoVocale = false;
  if (riscrittura) {
    corpo.append("tronca_da", String(troncaDa));
    corpo.append("tronca_testo", testoOriginale ?? testo);
  }
  const idInvio = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  corpo.append("id_invio", idInvio);
  let riaggancia = false;
  const riferimenti = lista.filter((f) => !(f instanceof Blob)).map((f) => ({ url: f.url, nome: f.nome }));
  const daCaricare = lista.filter((f) => f instanceof Blob);
  const usaArchivio = daCaricare.length > 0 && !!(await caricaLimitiAllegati())?.archivio;
  if (!usaArchivio) {
    for (const f of daCaricare) corpo.append("file", f);
    if (riferimenti.length) corpo.append("allegati", JSON.stringify(riferimenti));
  }
  const controllo = new AbortController();
  // Cambiata chat mentre Jack risponde: questa pagina smette di seguirla (la risposta resta sul
  // server e si rivede tornando nella chat), cosi' niente finisce nella chat aperta adesso.
  let lasciata = false, ricevuto = false;
  lasciaInvioInCorso = () => {
    lasciata = true;
    lasciaInvioInCorso = null;
    if (ricevuto) controllo.abort(); // il server ha gia' tutto: va avanti da solo
    fermaRisposta = null;
    inviandoOra = false;
    impostaInvioOccupato(false);
  };
  fermaRisposta = () => {
    // Stop vero: lo si dice al server (chiudere l'app invece lascia che Jack finisca)
    fetch("/api/chat/ferma", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: idInvio }) })
      .catch(() => {})
      .finally(() => controllo.abort());
  };
  impostaInvioOccupato(true, true);
  const vista = { riga: null, div: null, testo: "", pronto: false };
  // Ogni "stato" ricevuto durante questa risposta (es. "Cerco sul web…"): usato per
  // mostrare, una volta finita la risposta, un riepilogo apribile di cosa ha fatto Jack.
  let passiRagionamento = [];
  // Fonti raccolte dalle ricerche web fatte durante questa risposta (titolo+indirizzo),
  // da mostrare in fondo al messaggio invece di sperare che siano citate nel testo.
  let fontiRaccolte = [];
  const disegna = () => {
    vista.pronto = false;
    if (!vista.div) return;
    // Segue il fondo mentre Jack scrive solo se l'utente era già vicino al fondo:
    // altrimenti, se ha scorso su per rileggere, non lo strappa giù ad ogni pezzo di testo.
    const seguiFondo = messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight < 120;
    // Si vede gia' formattata mentre arriva (titoli, elenchi, grassetti, tabelle), non coi
    // simboli. Per restare fluidi: i blocchi finiti (fino all'ultima riga vuota) si
    // formattano una volta sola e restano; a ogni aggiornamento si riformatta solo l'ultimo
    // pezzo, che e' corto. Alla fine il messaggio viene sostituito dalla versione definitiva.
    if (!vista.stabileEl) {
      vista.div.textContent = "";
      const corpo = document.createElement("div");
      corpo.className = "testo-msg markdown";
      vista.stabileEl = document.createElement("div");
      vista.codaEl = document.createElement("div");
      vista.stabileEl.className = vista.codaEl.className = "md-pezzo";
      corpo.append(vista.stabileEl, vista.codaEl);
      vista.div.appendChild(corpo);
      vista.fine = 0;
    }
    const confine = confineStabile(vista.testo, vista.fine);
    if (confine > vista.fine) {
      vista.stabileEl.appendChild(window.renderizzaMarkdown(vista.testo.slice(vista.fine, confine)));
      vista.fine = confine;
    }
    let coda = vista.testo.slice(vista.fine);
    let aperto = codiceAperto(coda);
    if (codiceAperto.chiusoFino) {
      // Un blocco di codice appena chiuso diventa subito "finito" (colori una volta sola), senza
      // aspettare la riga vuota dopo: altrimenti veniva riformattato tutto a ogni pezzo.
      vista.stabileEl.appendChild(window.renderizzaMarkdown(coda.slice(0, codiceAperto.chiusoFino)));
      vista.fine += codiceAperto.chiusoFino;
      coda = vista.testo.slice(vista.fine);
      aperto = codiceAperto(coda);
    }
    if (aperto) {
      // Un blocco di codice ancora aperto: invece di riformattarlo tutto a ogni pezzo (con codice
      // lungo la chat scattava e saltava) si aggiunge solo il testo nuovo, senza colori; i colori
      // arrivano una volta sola quando il blocco si chiude.
      const chiave = `${vista.fine}:${aperto.inizio}`;
      if (!vista.codice || vista.codice.chiave !== chiave) {
        const box = document.createElement("div");
        box.className = "blocco-codice in-arrivo";
        const testa = document.createElement("div");
        testa.className = "blocco-codice-testa";
        const lingua = document.createElement("span");
        lingua.textContent = aperto.lingua || "codice";
        testa.appendChild(lingua);
        const pre = document.createElement("pre");
        const codeEl = document.createElement("code");
        const nodo = document.createTextNode("");
        codeEl.appendChild(nodo);
        pre.appendChild(codeEl);
        box.append(testa, pre);
        const prima = window.renderizzaMarkdown(codaPulita(coda.slice(0, aperto.inizio)));
        vista.codaEl.replaceChildren(prima, box);
        vista.codice = { chiave, nodo, lunghezza: 0 };
      }
      const c = vista.codice;
      if (aperto.codice.length > c.lunghezza) c.nodo.appendData(aperto.codice.slice(c.lunghezza));
      else if (aperto.codice.length < c.lunghezza) c.nodo.data = aperto.codice;
      c.lunghezza = aperto.codice.length;
    } else {
      vista.codice = null;
      vista.codaEl.replaceChildren(window.renderizzaMarkdown(codaPulita(coda)));
    }
    if (seguiFondo) messaggiEl.scrollTop = messaggiEl.scrollHeight;
  };
  const suEvento = (e) => {
    if (lasciata) return;
    if (e.t === "conv") {
      if (!conversazioneAttivaId) conversazioneAttivaId = e.d;
    } else if (e.t === "stato") {
      if (!passiRagionamento.includes(e.d)) passiRagionamento.push(e.d);
      aggiungiPassoPensiero(rigaCaricamento, e.d);
      window.dispatchEvent(new CustomEvent("jack-stato", { detail: e.d })); // la voce dice «un attimo» solo se Jack cerca davvero
    } else if (e.t === "file") {
      window.dispatchEvent(new CustomEvent("jack-file", { detail: e.d })); // Jack Code: un file cambiato
    } else if (e.t === "file-pc") {
      window.dispatchEvent(new CustomEvent("jack-file-pc", { detail: e.d })); // Jack Code su un PC
    } else if (e.t === "anteprima") {
      window.dispatchEvent(new CustomEvent("jack-anteprima", { detail: e.d })); // apri una pagina nell'anteprima
    } else if (e.t === "editor") {
      window.dispatchEvent(new CustomEvent("jack-editor", { detail: e.d })); // apri un file nell'editor di Jack Code
    } else if (e.t === "consenso") {
      window.dispatchEvent(new CustomEvent("jack-consenso", { detail: e.d })); // «Posso eseguire questo comando?»
    } else if (e.t === "schermo-pc" || e.t === "avvertenza") {
      window.dispatchEvent(new CustomEvent("jack-" + e.t, { detail: e.d })); // Jack Code: schermo del PC, avvisi
    } else if (e.t === "fonte") {
      try {
        const f = JSON.parse(e.d);
        if (f.url && !fontiRaccolte.some((x) => x.url === f.url)) fontiRaccolte.push(f);
      } catch {}
    } else if (e.t === "testo") {
      if (!vista.riga) {
        rigaCaricamento.hidden = true;
        vista.riga = document.createElement("div");
        vista.riga.className = "riga jack";
        vista.div = document.createElement("div");
        vista.div.className = "msg in-streaming";
        vista.stabileEl = null;
        vista.codice = null;
        vista.riga.appendChild(vista.div);
        messaggiEl.appendChild(vista.riga);
      }
      vista.testo += e.d;
      if (window.JACK_VOCE_ATTIVA) window.dispatchEvent(new CustomEvent("jack-pezzo", { detail: e.d }));
      if (!vista.pronto) { vista.pronto = true; requestAnimationFrame(disegna); }
    } else if (e.t === "reset") {
      if (window.JACK_VOCE_ATTIVA) window.dispatchEvent(new Event("jack-pezzo-reset"));
      if (vista.riga) vista.riga.remove();
      vista.riga = vista.div = null; vista.testo = "";
      // I passaggi gia' fatti (ricerche, pagine lette) restano validi: si riparte solo col testo.
      riprendiPensiero(rigaCaricamento);
      rigaCaricamento.hidden = false;
    }
  };
  try {
    if (usaArchivio) {
      const caricati = await caricaNellArchivio(daCaricare, rigaUtente, controllo.signal);
      corpo.append("allegati", JSON.stringify([...riferimenti, ...caricati]));
    }
    const r = await fetch("/api/chat", { method: "POST", body: corpo, signal: controllo.signal });
    ricevuto = true;
    if (lasciata) { controllo.abort(); return; }
    rigaUtente?.classList.remove("in-invio"); // il server ha ricevuto tutto
    let dati, esito = r.status;
    if ((r.headers.get("content-type") || "").startsWith("text/event-stream")) {
      dati = await leggiFlussoSse(r, suEvento);
      esito = dati.status;
      dati = dati.corpo;
    } else {
      // Una pagina d'errore del server (non JSON) non deve diventare «errore di rete»
      dati = await r.json().catch(() => ({ error: r.status >= 500 ? "Jack ha avuto un problema: riprova tra poco." : "Risposta non valida: riprova." }));
      if (esito < 400 && dati.reply === undefined) esito = 502;
    }
    if (lasciata) return;
    restaDoveSei = messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight > 120;
    const sopra = messaggiEl.scrollTop;
    if (vista.riga) vista.riga.remove();
    if (restaDoveSei) requestAnimationFrame(() => { messaggiEl.scrollTop = sopra; });
    rigaCaricamento.remove();
    if (esito >= 400) {
      if (riscrittura) {
        // Il server non ha toccato nulla: ripristina la conversazione com'era.
        await apriConversazione(conversazioneAttivaId);
      }
      if (dati.salvato) {
        conversazioneAttivaId = dati.conversation_id;
        await apriConversazione(conversazioneAttivaId);
      } else if (dati.crediti_finiti) {
        // Crediti finiti: non e' un errore. Il messaggio torna nella casella, da mandare quando si ricaricano.
        if (!riscrittura) {
          const righe = messaggiEl.querySelectorAll(".riga.utente");
          if (righe.length) righe[righe.length - 1].remove();
          if (!inputEl.value.trim()) { inputEl.value = testo; ridimensionaInputMessaggio(); }
        }
        mostraAvvisoCrediti({ tipo: "crediti", testo: dati.error });
      } else if (dati.limite_allegati) {
        rimettiNellaCasella(riscrittura, testo, lista);
        avviso(dati.error, 8000);
      } else {
        aggiungiMessaggio("errore", dati.error || "Errore sconosciuto");
      }
      if (r.status === 423) chiediPin();
      return;
    }
    numMessaggi = posizioneUtente + 2;
    renderizzaConversazioni();
    if (dati.conversation_id && dati.conversation_id !== conversazioneAttivaId) {
      conversazioneAttivaId = dati.conversation_id;
    }
    const nomeScelto = (id) => titoliScelti.has(id) || rinominaInCorso?.id === id;
    if (dati.title && !nomeScelto(conversazioneAttivaId)) {
      const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
      if (conv) conv.title = dati.title;
      else conversazioni.unshift({ id: conversazioneAttivaId, title: dati.title });
      renderizzaConversazioni();
    }
    aggiungiMessaggio("assistant", dati.reply, posizioneUtente + 1, passiRagionamento, fontiRaccolte);
    for (const a of dati.avvisi || []) mostraAvvisoCrediti(a);
    aggiornaPulsantiRigenera();
    if (window.notificaRisposta) window.notificaRisposta(dati.reply);
    window.dispatchEvent(new CustomEvent("jack-risposta", { detail: dati.reply }));
  } catch (e) {
    if (lasciata) return;
    const scritto = vista.testo;
    if (vista.riga) vista.riga.remove();
    rigaCaricamento.remove();
    if (e.limiteAllegati) {
      // Gli allegati non sono partiti (limite del piano, archivio non raggiungibile): tutto torna nella casella.
      if (riscrittura) await apriConversazione(conversazioneAttivaId);
      else rimettiNellaCasella(false, testo, lista);
      avviso(e.message, 8000);
    } else if (e.name === "AbortError") {
      // Stop: il server salva la parte di risposta gia' scritta.
      if (scritto.trim()) {
        await new Promise((ok) => setTimeout(ok, 900));
        await caricaElencoConversazioni();
        await apriConversazione(conversazioneAttivaId);
      } else if (riscrittura) {
        await apriConversazione(conversazioneAttivaId);
      } else if (lista.length && conversazioneAttivaId) {
        // Con allegati il messaggio e' gia' salvato nella chat: si ricarica.
        await apriConversazione(conversazioneAttivaId);
        if (numMessaggi <= posizioneUtente && !inputEl.value.trim()) { inputEl.value = testo; ridimensionaInputMessaggio(); }
      } else {
        // Niente di scritto: il messaggio non e' stato salvato, torna nella casella.
        const righe = messaggiEl.querySelectorAll(".riga.utente");
        if (righe.length) righe[righe.length - 1].remove();
        // Non sopra quello che stai scrivendo (es. una domanda a voce interrotta).
        if (!inputEl.value.trim()) { inputEl.value = testo; ridimensionaInputMessaggio(); }
      }
    } else if (conversazioneAttivaId && ricevuto) {
      riaggancia = true; // connessione caduta (app in secondo piano): Jack sta andando avanti lo stesso
    } else if (conversazioneAttivaId && !riscrittura) {
      riaggancia = true; // non si sa se e' arrivato: si controlla, e se no torna nella casella
    } else {
      // Mai partito (niente rete): il messaggio torna nella casella, da rimandare.
      if (riscrittura) await apriConversazione(conversazioneAttivaId);
      else rimettiNellaCasella(false, testo, lista);
      avviso("Niente rete: il messaggio non è partito ed è di nuovo nella casella.", 8000);
    }
  } finally {
    if (lasciata) {
      urlTemporanei.push(...blobTemporanei);
      return; // la pagina e' gia' su un'altra chat: niente da sistemare qui
    }
    lasciaInvioInCorso = null;
    window.dispatchEvent(new Event("jack-invio-finito"));
    fermaRisposta = null;
    inviandoOra = false;
    impostaInvioOccupato(false);
    // Rilascio i blob URL dell'anteprima locale: a questo punto il messaggio e'
    // stato o salvato dal server (quindi mostrato con /media/<id>) o rimosso.
    urlTemporanei.push(...blobTemporanei); // si liberano quando la loro bolla non c'e' piu'
    // Rimette il cursore sulla casella di testo solo se chi scrive stava già seguendo
    // il fondo della chat: altrimenti, se ha scorso su per rileggere un messaggio
    // precedente, non lo deve strappare giù né (su telefono) riaprirgli la tastiera.
    const vicinoAlFondo = messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight < 120;
    if (vicinoAlFondo && !window.matchMedia("(pointer: coarse)").matches) inputEl.focus();
    if (riaggancia) seguiRispostaInCorso(conversazioneAttivaId, testo);
    else svuotaCodaMessaggi();
    if (lista.length) caricaLimitiAllegati(true); // i file di oggi e lo spazio sono cambiati
  }
}

// Il messaggio non e' partito: testo e allegati tornano nella casella, da correggere e rimandare.
function rimettiNellaCasella(riscrittura, testo, lista) {
  if (riscrittura) return;
  const righe = messaggiEl.querySelectorAll(".riga.utente");
  if (righe.length) righe[righe.length - 1].remove();
  if (!inputEl.value.trim()) { inputEl.value = testo; ridimensionaInputMessaggio(); }
  const files = lista.filter((f) => f instanceof Blob);
  if (files.length && !fileInAttesa.length) aggiungiFiles(files);
}

// Jack sta rispondendo senza che questa pagina riceva il testo (app chiusa e riaperta, rete
// caduta): si aspetta che finisca e si ricarica la chat.
let chatSeguita = null;
async function seguiRispostaInCorso(convId, testoInviato) {
  if (!convId || chatSeguita === convId) return;
  const chiedi = () => fetch(`/api/chat/in-corso?conv=${encodeURIComponent(convId)}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const pausa = () => new Promise((ok) => setTimeout(ok, 2500));
  chatSeguita = convId;
  let riga = null;
  try {
    let stato = await chiedi();
    // senza rete si riprova finche' torna
    for (let n = 0; !stato && testoInviato !== undefined && n < 120; n++) { await pausa(); stato = await chiedi(); }
    if (!stato) {
      if (testoInviato !== undefined) rimettiSeNonArrivato(testoInviato);
      return;
    }
    if (stato.in_corso && conversazioneAttivaId === convId && !inviandoOra) {
      inviandoOra = true;
      if (stato.testo && !messaggiEl.querySelector(".riga.utente:last-of-type .msg")?.textContent.includes(stato.testo.slice(0, 40))) {
        aggiungiMessaggio("user", stato.testo, numMessaggi);
      }
      riga = mostraCaricamento();
      impostaInvioOccupato(true, true);
      fermaRisposta = () => fetch("/api/chat/ferma", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ conv_id: convId }) }).catch(() => {});
      while (stato?.in_corso && conversazioneAttivaId === convId) {
        await pausa();
        stato = (await chiedi()) || stato;
      }
      riga.remove();
      fermaRisposta = null;
      inviandoOra = false;
      impostaInvioOccupato(false);
    } else if (testoInviato === undefined) {
      return; // nessun lavoro in corso: la chat mostrata e' gia' giusta
    }
    if (conversazioneAttivaId === convId) {
      await apriConversazione(convId);
      if (testoInviato !== undefined) rimettiSeNonArrivato(testoInviato);
    }
  } finally {
    chatSeguita = null;
    svuotaCodaMessaggi();
  }
}

// La rete era caduta mentre partiva il messaggio: se la chat ricaricata non lo ha, torna nella casella.
function rimettiSeNonArrivato(testo) {
  if (!testo) return;
  const pezzo = testo.slice(0, 40);
  const arrivato = Array.from(messaggiEl.querySelectorAll(".riga.utente")).some((r) => (r.dataset.testo || r.textContent || "").includes(pezzo));
  if (arrivato) return;
  if (!inputEl.value.trim()) { inputEl.value = testo; ridimensionaInputMessaggio(); }
  avviso("Il messaggio non è arrivato a Jack: è di nuovo nella casella, rimandalo.", 8000);
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !inviandoOra) seguiRispostaInCorso(conversazioneAttivaId);
});

let fermaRisposta = null;
let lasciaInvioInCorso = null;

// Legge un flusso SSE di Jack; ritorna il contenuto dell'evento "fine".
async function leggiFlussoSse(r, suEvento) {
  const lettore = r.body.getReader();
  const decodifica = new TextDecoder();
  let resto = "";
  for (;;) {
    const { done, value } = await lettore.read();
    if (done) break;
    resto += decodifica.decode(value, { stream: true });
    let i;
    while ((i = resto.indexOf("\n\n")) >= 0) {
      const blocco = resto.slice(0, i);
      resto = resto.slice(i + 2);
      if (!blocco.startsWith("data:")) continue;
      let e;
      try { e = JSON.parse(blocco.slice(5)); } catch { continue; }
      if (e.t === "fine") return e.d;
      suEvento(e);
    }
  }
  throw new Error("la connessione si è interrotta prima della fine della risposta");
}

// Menu "+": «Aggiungi» (foto e video, file, fotocamera) e «Con Jack dal vivo».
btnAllega.addEventListener("click", () => {
  menuPiu.hidden = !menuPiu.hidden;
});
const ACCEPT_ALLEGATI = {
  file: document.getElementById("input-file").accept,
  foto: "image/*",
  galleria: "image/*,video/*",
  video: "video/*",
  audio: "audio/*",
};
for (const voce of menuPiu.querySelectorAll("[data-tipo]")) {
  voce.addEventListener("click", () => {
    menuPiu.hidden = true;
    inputFile.accept = ACCEPT_ALLEGATI[voce.dataset.tipo] || ACCEPT_ALLEGATI.file;
    inputFile.click();
  });
}

for (const voce of menuPiu.querySelectorAll("[data-cam]")) {
  voce.addEventListener("click", () => {
    menuPiu.hidden = true;
    window.JackFotocamera.apri({ modo: voce.dataset.cam, usa: (f) => allegaDa([f]) });
  });
}

// Foto e video compaiono in dissolvenza quando sono pronti (prima c'e' il segnaposto).
for (const tipo of ["load", "loadeddata"]) messaggiEl.addEventListener(tipo, (e) => e.target.classList?.add("caricata"), true);

inputFile.addEventListener("change", () => {
  if (!inputFile.files || !inputFile.files.length) return;
  aggiungiFiles(inputFile.files);
  inputFile.value = ""; // cosi' si puo' scegliere piu' volte lo stesso file (reselezionabile)
});

// Niente piu' pulsante globale "X" per togliere l'allegato: ogni chip ha la sua X in alto
// a destra (vedi disegnaAllegati), come su ChatGPT/Gemini.

// Incolla un'immagine (o un file) o trascinalo sulla chat per allegarlo. Anche mentre Jack risponde:
// resta nella casella e parte col prossimo messaggio (prima veniva ignorato in silenzio).
function allegaDa(files) {
  if (!files || !files.length) return false;
  aggiungiFiles(files);
  return true;
}
inputEl.addEventListener("paste", (e) => {
  const files = e.clipboardData && e.clipboardData.files;
  if (files && files.length && allegaDa(files)) e.preventDefault();
});
let contaTrascinamento = 0;
const haFile = (e) => e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files");
document.addEventListener("dragenter", (e) => { if (haFile(e)) { contaTrascinamento++; document.body.classList.add("trascinando"); } });
document.addEventListener("dragleave", (e) => { if (haFile(e) && --contaTrascinamento <= 0) { contaTrascinamento = 0; document.body.classList.remove("trascinando"); } });
document.addEventListener("dragover", (e) => { if (haFile(e)) e.preventDefault(); });
document.addEventListener("drop", (e) => {
  if (!haFile(e)) return;
  e.preventDefault();
  contaTrascinamento = 0;
  document.body.classList.remove("trascinando");
  allegaDa(e.dataTransfer.files);
});

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const testo = inputEl.value.trim();
  const files = fileInAttesa.map((f) => f.file);
  if (inviandoOra) {
    if (!testo && !files.length) { if (fermaRisposta) fermaRisposta(); return; }
    codaMessaggi.push({ testo, files, chat: conversazioneAttivaId });
    inputEl.value = "";
    ridimensionaInputMessaggio();
    rimuoviAllegato();
    aggiornaCodaMessaggio();
    return;
  }
  if (!testo && !files.length) return;
  inputEl.value = "";
  ridimensionaInputMessaggio();
  inviaMessaggio(testo, files);
  rimuoviAllegato();
});

// Sul telefono Invio va a capo (si invia col pulsante); al computer Invio invia e Maiusc+Invio va a capo.
// In Impostazioni > Chat si puo' scegliere che Invio vada sempre a capo: allora si manda con Ctrl/Cmd+Invio.
const TASTIERA_TOUCH = window.matchMedia("(pointer: coarse)").matches;
// Invio manda, Maiusc+Invio va a capo (sul telefono si manda col pulsante).
localStorage.removeItem("jack_invio_manda");
const invioManda = () => true;
inputEl.setAttribute("enterkeyhint", TASTIERA_TOUCH || !invioManda() ? "enter" : "send");
inputEl.addEventListener("keydown", (e) => {
  if (e.key !== "Enter" || e.isComposing) return;
  const scorciatoia = e.ctrlKey || e.metaKey;
  if (scorciatoia || (!e.shiftKey && !TASTIERA_TOUCH && invioManda())) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

// Microfono: detta nella casella. Suono d'avvio, onde che si muovono e parole mentre parli.
let dettatura = null;
const barraDettatura = document.createElement("div");
barraDettatura.className = "barra-dettatura";
barraDettatura.hidden = true;
const ondeDettatura = window.JackAscolto.onde(120);
const testoDettatura = document.createElement("div");
testoDettatura.className = "dettatura-testo";
testoDettatura.setAttribute("aria-live", "polite");
const rigaDettatura = document.createElement("div");
rigaDettatura.className = "dettatura-riga";
const bottoneDettatura = (testo, classe, etichetta) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = classe;
  b.textContent = testo;
  b.setAttribute("aria-label", etichetta);
  b.title = etichetta;
  return b;
};
const annullaDettatura = bottoneDettatura("✕", "dettatura-no", "Annulla (Esc)");
const fineDettatura = bottoneDettatura("✓", "dettatura-ok", "Ho finito: lascia il testo nella casella");
const inviaDettatura = bottoneDettatura("", "dettatura-invia", "Ho finito: invia");
inviaDettatura.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>';
const tempoDettatura = document.createElement("span");
tempoDettatura.className = "dettatura-tempo";
const puntoDettatura = document.createElement("i");
puntoDettatura.className = "dettatura-punto";
rigaDettatura.append(annullaDettatura, puntoDettatura, tempoDettatura, ondeDettatura.el, fineDettatura, inviaDettatura);
barraDettatura.append(testoDettatura, rigaDettatura);
formEl.before(barraDettatura);

// Impostazioni del microfono: restano su questo dispositivo. La lingua non si sceglie: Jack
// capisce da solo in che lingua parli.
const sceltaVoce = (() => {
  const base = { dispositivo: "", premuto: false, invia: false };
  try { return { ...base, ...JSON.parse(localStorage.getItem("jack_mic") || "{}"), lingua: "auto" }; } catch { return { ...base, lingua: "auto" }; }
})();
const salvaSceltaVoce = () => { try { localStorage.setItem("jack_mic", JSON.stringify(sceltaVoce)); } catch { /* memoria piena o bloccata */ } };

let inviaAllaFine = false;
function avviaDettatura() {
  const prima = inputEl.value.trim();
  const unisci = (testo) => {
    inputEl.value = [prima, testo].filter(Boolean).join(" ");
    ridimensionaInputMessaggio();
    testoDettatura.textContent = inputEl.value;
    testoDettatura.scrollTop = testoDettatura.scrollHeight;
  };
  testoDettatura.textContent = prima;
  inviaAllaFine = false;
  const partenza = Date.now();
  const scriviTempo = () => {
    const s = Math.floor((Date.now() - partenza) / 1000);
    tempoDettatura.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  };
  scriviTempo();
  const orologio = setInterval(scriviTempo, 500);
  const chiudi = () => {
    clearInterval(orologio);
    dettatura = null;
    barraDettatura.hidden = true;
    barraDettatura.classList.remove("trascrive");
    formEl.classList.remove("in-dettatura");
    btnMic.classList.remove("attivo");
    ridimensionaInputMessaggio(); // con la casella di nuovo visibile
  };
  formEl.classList.add("in-dettatura");
  barraDettatura.hidden = false;
  btnMic.classList.add("attivo");
  window.JackAscolto.suono(true);
  const premuto = sceltaVoce.premuto;
  dettatura = window.JackAscolto.avvia({
    // Tenendo premuto decide il dito; altrimenti si ferma dopo una pausa lunga.
    silenzio: premuto ? 300000 : 4000,
    attesa: premuto ? 300000 : 9000,
    dispositivo: sceltaVoce.dispositivo,
    lingua: sceltaVoce.lingua,
    livello: (v) => ondeDettatura.livello(v),
    parole: unisci,
    chiuso: () => { clearInterval(orologio); barraDettatura.classList.add("trascrive"); },
    fine(testo) {
      if (testo) unisci(testo);
      else avviso(premuto ? "Tieni premuto il microfono mentre parli." : "Non ti ho sentito: controlla il microfono e riprova.");
      window.JackAscolto.suono(false);
      const invia = Boolean(testo) && (inviaAllaFine || sceltaVoce.invia);
      chiudi();
      if (invia) formEl.requestSubmit();
    },
    errore(messaggio) {
      avviso(messaggio, 6000);
      chiudi();
    },
  });
  const corrente = dettatura;
  corrente.annullaTutto = () => {
    corrente.annulla();
    unisci("");
    chiudi();
  };
  corrente.chiudiSubito = () => { corrente.annulla(); chiudi(); };
}

btnMic.addEventListener("click", (e) => {
  if (sceltaVoce.premuto && e.detail) return; // col dito o col mouse: pensa la pressione
  if (dettatura) dettatura.stop(); else avviaDettatura();
});
btnMic.addEventListener("pointerdown", (e) => {
  if (!sceltaVoce.premuto || e.button !== 0 || dettatura) return;
  e.preventDefault();
  avviaDettatura();
  const lascia = () => {
    window.removeEventListener("pointerup", lascia);
    window.removeEventListener("pointercancel", lascia);
    dettatura?.stop();
  };
  window.addEventListener("pointerup", lascia);
  window.addEventListener("pointercancel", lascia);
});
btnMic.addEventListener("contextmenu", (e) => e.preventDefault());
fineDettatura.addEventListener("click", () => dettatura?.stop());
inviaDettatura.addEventListener("click", () => { inviaAllaFine = true; dettatura?.stop(); });
annullaDettatura.addEventListener("click", () => dettatura?.annullaTutto());
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && dettatura) { e.preventDefault(); dettatura.annullaTutto(); } });
// Inviare mentre detti chiude l'ascolto: quello che vedi e' quello che parte.
formEl.addEventListener("submit", () => dettatura?.chiudiSubito(), true);

// La freccetta accanto al microfono: quale microfono, tieni premuto, invia da solo.
const btnMicOpzioni = document.createElement("button");
btnMicOpzioni.type = "button";
btnMicOpzioni.id = "btn-mic-opzioni";
btnMicOpzioni.title = "Impostazioni del microfono";
btnMicOpzioni.setAttribute("aria-label", "Impostazioni del microfono");
btnMicOpzioni.setAttribute("aria-haspopup", "true");
btnMicOpzioni.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><polyline points="6 15 12 9 18 15"/></svg>';
btnMic.after(btnMicOpzioni);

let menuMic = null;
function chiudiMenuMic() {
  if (!menuMic) return;
  menuMic.remove();
  menuMic = null;
  btnMicOpzioni.setAttribute("aria-expanded", "false");
}
async function apriMenuMic() {
  if (menuMic) return chiudiMenuMic();
  const menu = document.createElement("div");
  menu.className = "menu-mic";
  menu.setAttribute("role", "dialog");
  menu.setAttribute("aria-label", "Impostazioni del microfono");
  menuMic = menu;
  btnMicOpzioni.setAttribute("aria-expanded", "true");
  let ingressi = [];
  try {
    ingressi = (await navigator.mediaDevices.enumerateDevices())
      .filter((d) => d.kind === "audioinput" && d.deviceId && d.deviceId !== "default" && d.deviceId !== "communications");
  } catch { /* senza elenco resta quello del computer */ }
  if (menuMic !== menu) return;
  const titolo = (testo) => { const t = document.createElement("div"); t.className = "menu-mic-titolo"; t.textContent = testo; menu.appendChild(t); };
  const scelta = (testo, attiva, alClic, dove = menu) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "menu-mic-voce";
    b.setAttribute("aria-pressed", String(attiva));
    b.textContent = testo;
    b.addEventListener("click", () => {
      alClic();
      salvaSceltaVoce();
      for (const altro of dove.querySelectorAll(":scope > .menu-mic-voce")) altro.setAttribute("aria-pressed", String(altro === b));
    });
    dove.appendChild(b);
  };
  titolo("Microfono");
  const elenco = document.createElement("div");
  menu.appendChild(elenco);
  scelta("Quello del computer", !sceltaVoce.dispositivo, () => { sceltaVoce.dispositivo = ""; }, elenco);
  ingressi.forEach((d, i) => scelta(d.label || `Microfono ${i + 1}`, sceltaVoce.dispositivo === d.deviceId, () => { sceltaVoce.dispositivo = d.deviceId; }, elenco));
  const interruttore = (chiave, testo, spiega) => {
    const riga = document.createElement("label");
    riga.className = "menu-mic-interruttore";
    const parole = document.createElement("span");
    const forte = document.createElement("b");
    forte.textContent = testo;
    const piccolo = document.createElement("small");
    piccolo.textContent = spiega;
    parole.append(forte, piccolo);
    const c = document.createElement("input");
    c.type = "checkbox";
    c.checked = sceltaVoce[chiave];
    c.addEventListener("change", () => { sceltaVoce[chiave] = c.checked; salvaSceltaVoce(); });
    riga.append(parole, c);
    menu.appendChild(riga);
  };
  interruttore("premuto", "Tieni premuto per registrare", "Parli finché tieni premuto, poi rilasci.");
  interruttore("invia", "Invia appena finisco", "Il messaggio parte da solo, senza toccare la freccia.");
  document.body.appendChild(menu);
  const r = btnMicOpzioni.getBoundingClientRect();
  menu.style.bottom = Math.max(8, window.innerHeight - r.top + 10) + "px";
  menu.style.left = Math.max(8, Math.min(window.innerWidth - menu.offsetWidth - 8, r.right - menu.offsetWidth)) + "px";
}
btnMicOpzioni.addEventListener("click", (e) => { e.stopPropagation(); apriMenuMic(); });
document.addEventListener("pointerdown", (e) => { if (menuMic && !menuMic.contains(e.target) && !btnMicOpzioni.contains(e.target)) chiudiMenuMic(); }, true);
document.addEventListener("keydown", (e) => { if (e.key === "Escape") chiudiMenuMic(); });
window.addEventListener("resize", chiudiMenuMic);

// Passando da finestra larga a stretta (mezzo schermo) il menu si chiude; tornando larga rispetta la tua scelta.
window.matchMedia("(max-width: 760px)").addEventListener("change", (e) => {
  overlaySidebar.hidden = true;
  sidebar.classList.remove("anteprima");
  sidebar.classList.toggle("chiusa", e.matches || localStorage.getItem("jack_sidebar") === "chiusa");
  aggiornaZonaHover();
});

// --- Cambio password obbligatorio (solo la prima volta, password provvisoria) ---

const overlayNuovaPassword = document.getElementById("overlay-nuova-password");
const inputNuovaPassword = document.getElementById("nuova-password");
const nuovaPasswordErrore = document.getElementById("nuova-password-errore");
const btnNuovaPasswordOk = document.getElementById("btn-nuova-password-ok");

// Chi ha gia' la sua password ma nessuna email: si chiede solo quella.
let soloEmail = false;
function chiediEmail() {
  soloEmail = true;
  inputNuovaPassword.hidden = true;
  overlayNuovaPassword.querySelector("h3").textContent = "La tua email";
  overlayNuovaPassword.querySelector("p").textContent = "Serve per rientrare in Jack se dimentichi la password.";
  nuovaPasswordErrore.hidden = true;
  overlayNuovaPassword.hidden = false;
}

// Nome completo e soprannome si compilano da soli, una volta.
async function compilaProfilo() {
  try {
    const r = await fetch("/api/profilo/compila", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    if (!r.ok) return;
    const { preferenze: p } = await r.json();
    impostaSaluto(statoAccount.username, p.nome_preferito);
  } catch {
    /* si riprova alla prossima apertura */
  }
}

btnNuovaPasswordOk.addEventListener("click", async () => {
  const password = inputNuovaPassword.value;
  const campoEmail = document.getElementById("input-email-recupero");
  const email = campoEmail.value.trim();
  const sbaglio = (testo) => {
    nuovaPasswordErrore.textContent = testo;
    nuovaPasswordErrore.hidden = false;
  };
  if (!soloEmail && password.length < 8) return sbaglio("La password deve avere almeno 8 caratteri.");
  if (!email || !campoEmail.checkValidity()) return sbaglio("Scrivi un indirizzo email valido.");
  const invia = (url, corpo) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
  const re = await invia("/api/mia-email", { email });
  if (!re.ok) return sbaglio((await re.json()).error || "Email non valida.");
  statoAccount.email = email;
  if (!soloEmail) {
    const r = await invia("/api/imposta-password", { password });
    if (!r.ok) return sbaglio((await r.json()).error || "Errore");
  }
  overlayNuovaPassword.hidden = true;
  compilaProfilo();
});

// --- Menu utente (in basso a sinistra) ---

btnUtente.addEventListener("click", (e) => {
  e.stopPropagation();
  if (document.getElementById("menu-contestuale")) {
    chiudiMenu();
    return;
  }
  const r = btnUtente.getBoundingClientRect();
  const voci = [{ testo: "Impostazioni", icona: IC.impostazioni, azione: () => document.getElementById("btn-impostazioni").click() }];
  if (!btnBloccaOra.hidden) voci.push({ testo: "Richiudi le chat protette", icona: IC.blocco, azione: () => btnBloccaOra.click() });
  // Nell'app installata (o nella finestra del PC) non serve: ci sei gia'.
  const giaApp = matchMedia("(display-mode: standalone)").matches || navigator.standalone || window.Capacitor || ["127.0.0.1", "localhost"].includes(location.hostname);
  if (!giaApp) voci.push({ testo: "Scarica l'app", icona: IC.scarica, azione: () => { location.href = "/scarica"; } });
  voci.push({ separatore: true });
  voci.push({ testo: "Esci", icona: IC.esci, azione: () => { window.svuotaCacheJack(); location.href = "/logout"; } });
  mostraMenu(r.left, r.top, voci);
  const m = document.getElementById("menu-contestuale");
  m.classList.add("menu-utente");
  m.style.minWidth = Math.max(200, r.width) + "px";
  m.style.top = Math.max(8, r.top - m.getBoundingClientRect().height - 6) + "px";
});
// mousedown fuori dal menu lo chiude (vedi sopra): sul pulsante stesso lo gestisce il suo click.
btnUtente.addEventListener("mousedown", (e) => e.stopPropagation());

// --- Cerca nelle chat ---

const overlayCerca = document.getElementById("overlay-cerca");
const cercaInput = document.getElementById("cerca-input");
const cercaRisultati = document.getElementById("cerca-risultati");
let cercaTimer = null;
let cercaSeq = 0;

function apriCerca() {
  chiudiMenu();
  overlayCerca.hidden = false;
  cercaInput.value = "";
  mostraRisultatiCerca("", []);
  cercaInput.focus();
}
function chiudiCerca() {
  overlayCerca.hidden = true;
  clearTimeout(cercaTimer);
  cercaSeq++;
}
btnCerca.addEventListener("click", apriCerca);
overlayCerca.addEventListener("mousedown", (e) => {
  if (e.target === overlayCerca) chiudiCerca();
});
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    overlayCerca.hidden ? apriCerca() : chiudiCerca();
  } else if (e.key === "Escape" && !overlayCerca.hidden) {
    chiudiCerca();
  }
});

function vocePerRisultato(titolo, estratto, azione) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "cerca-voce";
  const t = document.createElement("span");
  t.className = "cerca-titolo";
  t.textContent = titolo;
  b.appendChild(t);
  if (estratto) {
    const x = document.createElement("span");
    x.className = "cerca-estratto";
    x.textContent = estratto;
    b.appendChild(x);
  }
  b.addEventListener("click", () => {
    chiudiCerca();
    azione();
  });
  return b;
}

// q: testo cercato; dalServer: risultati trovati nel testo dei messaggi.
function mostraRisultatiCerca(q, dalServer) {
  cercaRisultati.innerHTML = "";
  const qMin = q.trim().toLowerCase();
  const nelTitolo = conversazioni.filter(
    (c) => !c.nascosta && (!qMin || (c.title || "Nuova chat").toLowerCase().includes(qMin))
  );
  const gruppo = (nome, voci) => {
    if (!voci.length) return;
    const h = document.createElement("div");
    h.className = "cerca-gruppo";
    h.textContent = nome;
    cercaRisultati.appendChild(h);
    voci.forEach((v) => cercaRisultati.appendChild(v));
  };
  gruppo(
    qMin ? "Chat" : "Recenti",
    nelTitolo.slice(0, qMin ? 12 : 8).map((c) => vocePerRisultato(c.title || "Nuova chat", "", () => apriDaElenco(c)))
  );
  const giaMostrate = new Set(nelTitolo.slice(0, 12).map((c) => c.id));
  gruppo(
    "Nei messaggi",
    dalServer
      .filter((r) => !giaMostrate.has(r.id))
      .map((r) => vocePerRisultato(r.titolo, r.estratto, () => apriConversazione(r.id)))
  );
  if (!cercaRisultati.children.length) {
    const v = document.createElement("div");
    v.className = "lista-vuota cerca-vuoto";
    v.textContent = qMin ? "Nessun risultato." : "Non ci sono ancora chat.";
    cercaRisultati.appendChild(v);
  }
  const prima = cercaRisultati.querySelector(".cerca-voce");
  if (prima) prima.classList.add("selezionato");
}

cercaInput.addEventListener("input", () => {
  const q = cercaInput.value;
  mostraRisultatiCerca(q, []);
  clearTimeout(cercaTimer);
  const mio = ++cercaSeq;
  if (q.trim().length < 2) return;
  cercaTimer = setTimeout(async () => {
    try {
      const r = await fetch("/api/cerca?q=" + encodeURIComponent(q.trim()));
      if (!r.ok || mio !== cercaSeq) return;
      const dati = await r.json();
      if (mio === cercaSeq) mostraRisultatiCerca(q, dati.risultati || []);
    } catch {
      /* ricerca nei messaggi non disponibile: restano i titoli */
    }
  }, 250);
});
cercaInput.addEventListener("keydown", (e) => {
  const voci = [...cercaRisultati.querySelectorAll(".cerca-voce")];
  if (!voci.length) return;
  let i = voci.findIndex((v) => v.classList.contains("selezionato"));
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    voci[i]?.classList.remove("selezionato");
    i = (i + (e.key === "ArrowDown" ? 1 : -1) + voci.length) % voci.length;
    voci[i].classList.add("selezionato");
    voci[i].scrollIntoView({ block: "nearest" });
  } else if (e.key === "Enter") {
    e.preventDefault();
    (voci[i] || voci[0]).click();
  }
});

// --- Chat vuota: saluto al centro, niente pulsanti inutili in alto ---

function aggiornaStatoVuota() {
  document.body.classList.toggle("chat-vuota", !messaggiEl.querySelector(".riga"));
}
new MutationObserver(aggiornaStatoVuota).observe(messaggiEl, { childList: true });
aggiornaStatoVuota();

function impostaSaluto(username, nomePreferito) {
  const nome = (nomePreferito || "").trim() || (username || "").split(/[._\s-]/)[0];
  const bello = nomePreferito ? nomePreferito.trim() : (nome ? nome[0].toUpperCase() + nome.slice(1) : "");
  document.getElementById("benvenuto-titolo").textContent = bello ? `Ciao, ${bello}` : "Ciao";
  document.getElementById("avatar-iniziale").textContent = (bello[0] || "J").toUpperCase();
  document.getElementById("nome-utente").textContent = bello || username || "";
}

// Usata sia qui all'avvio sia dalle Impostazioni quando cambi/togli la foto del profilo.
function impostaAvatarGlobale(fotoDataUrl) {
  const img = document.getElementById("avatar-img");
  img.src = fotoDataUrl || "";
  img.hidden = !fotoDataUrl;
  document.getElementById("avatar-iniziale").hidden = !!fotoDataUrl;
}
window.impostaAvatarGlobale = impostaAvatarGlobale;

// --- Avvio ---
let statoAccount = {};

// Fine della configurazione del primo accesso: si aggiornano saluto e foto
// e si apre la chat dove Jack ha scritto il suo primo messaggio (con l'esempio scelto, se c'e').
window.configurazioneFinita = async (idChat, esempio) => {
  try {
    const r = await api("/api/preferenze");
    if (r.ok) {
      const p = (await r.json()).preferenze;
      impostaSaluto(statoAccount.username, p.nome_preferito);
      impostaAvatarGlobale(p.foto_profilo);
    }
  } catch { /* restano quelli di prima */ }
  if (idChat) {
    await caricaElencoConversazioni();
    await apriConversazione(idChat);
  }
  if (esempio) window.inviaMessaggioJack(esempio);
  else inputEl.focus();
};

// Ritorno da Google dopo «Collega» nelle Impostazioni: si dice com'e' andata e si riapre l'Account.
function esitoAccount() {
  const q = new URLSearchParams(location.search);
  const esito = q.get("account");
  if (!esito) return;
  history.replaceState(history.state, "", location.pathname);
  const testi = {
    "google-collegato": "Google collegato: ora puoi entrare anche con «Continua con Google».",
    "gia-collegato": "Questo account Google è già collegato a un altro account di Jack.",
    "non-attivo": "L'accesso con Google non è ancora attivo.",
  };
  avviso(testi[esito] || "Non è stato possibile collegare Google: riprova.");
  setTimeout(() => window.apriImpostazioni?.("account"), 300);
}

(async function avvio() {
  // Le 4 richieste di avvio sono indipendenti fra loro: partono tutte insieme invece
  // che una dopo l'altra, altrimenti con il server lento a svegliarsi (Render) la lista
  // delle chat non comincia nemmeno a caricare finché le altre 3 non sono finite - ed è
  // per questo che sembra apparire "di scatto" dopo qualche secondo.
  const pWhoami = fetch("/api/whoami").catch(() => null);
  const pPrefs = fetch("/api/preferenze").catch(() => null);
  // Prima di tutto quello che e' gia' sul dispositivo: elenco e ultima chat compaiono subito.
  const salvato = leggiCache().elenco;
  let apertaDallaCache = null;
  // ?c=<id>: una chat da aprire subito (es. passando da Jack Code alla chat o viceversa).
  const daAprire = new URLSearchParams(location.search).get("c");
  if (daAprire) history.replaceState(history.state, "", location.pathname);
  if (salvato) {
    applicaElenco(salvato);
    renderizzaConversazioni();
    const buona = (c) => !c.nascosta && !c.archived && !chatDiCodice(c);
    const prima = APP_CODE || daAprire ? null : conversazioni.find((c) => buona(c) && !c.project_id) || conversazioni.find(buona);
    const msg = prima && messaggiDallaCache(prima.id);
    if (msg) {
      disegnaMessaggiInBlocco(msg.messaggi, false, msg.primo);
      conversazioneAttivaId = prima.id; // se scrivi subito, il messaggio va in questa chat
      numMessaggi = msg.totale;
      apertaDallaCache = { id: prima.id, json: JSON.stringify(msg.messaggi) };
    }
  }
  const pConv = caricaElencoConversazioni();

  try {
    const r = await pWhoami;
    if (r && r.ok) {
      statoAccount = await r.json();
      impostaSaluto(statoAccount.username);
      try {
        const rp = await pPrefs;
        if (rp && rp.ok) {
          const prefs = (await rp.json()).preferenze;
          impostaSaluto(statoAccount.username, prefs.nome_preferito);
          impostaAvatarGlobale(prefs.foto_profilo);
          window.applicaIconaApp?.(prefs.icona_app);
        }
      } catch {
        /* preferenze non disponibili: va bene usare solo il nome utente */
      }
      if (statoAccount.da_configurare) {
        window.saltaNovita?.(); // un account nuovo non ha "novita'" da vedere: e' tutto nuovo
        window.avviaConfigurazione?.(statoAccount);
      } else if (statoAccount.deve_cambiare_password) {
        window.saltaNovita?.(); // chi entra la prima volta non ha "novita'" da vedere
        inputNuovaPassword.value = "";
        nuovaPasswordErrore.hidden = true;
        overlayNuovaPassword.hidden = false;
      } else if (!statoAccount.email) {
        chiediEmail();
      } else {
        compilaProfilo();
      }
      esitoAccount();
      window.dispatchEvent(new CustomEvent("jack-account", { detail: statoAccount }));
    }
  } catch {
    /* whoami non disponibile: si continua comunque, senza le funzioni legate all'account */
  }

  await pConv;
  if (apertaDallaCache) {
    // Gia' sullo schermo: si chiede al server solo se e' cambiato qualcosa.
    const ancora = conversazioni.find((c) => c.id === apertaDallaCache.id && !c.nascosta);
    if (ancora) {
      conversazioneAttivaId = ancora.id;
      const r = await api(`/api/conversations/${ancora.id}/messages`);
      if (r.ok) {
        const dati = await r.json();
        if (inviandoOra || conversazioneAttivaId !== ancora.id) return; // nel frattempo hai gia' scritto o cambiato chat
        if (JSON.stringify(dati.messages.slice(-80)) !== apertaDallaCache.json || dati.messages.length > 80) {
          messaggiEl.innerHTML = "";
          disegnaMessaggiInBlocco(dati.messages);
        }
        numMessaggi = dati.messages.length;
        aggiornaPulsantiRigenera();
        salvaMessaggiInCache(ancora.id, dati.messages);
        renderizzaConversazioni();
        seguiRispostaInCorso(ancora.id);
        return;
      }
    }
    conversazioneAttivaId = null;
    numMessaggi = 0;
    messaggiEl.innerHTML = "";
  }
  renderizzaConversazioni();
  if (daAprire && conversazioni.some((c) => c.id === daAprire && !c.nascosta)) await apriConversazione(daAprire);
  else await apriLaPrimaDisponibile();
})();

// Immagini e video arrivano dopo il testo e allungano la chat: se eri in fondo, ci resti.
let inFondo = true;
messaggiEl.addEventListener("scroll", () => {
  inFondo = messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight < 80;
}, { passive: true });
for (const evento of ["load", "loadedmetadata"]) {
  messaggiEl.addEventListener(evento, () => { if (inFondo) messaggiEl.scrollTop = messaggiEl.scrollHeight; }, true);
}

// Promemoria scaduti senza notifica: compaiono qui, finche' non si tocca OK.
async function controllaPromemoria() {
  if (document.visibilityState !== "visible" || document.getElementById("avviso-promemoria")) return;
  try {
    // Sul telefono, nello stesso giro: c'e' un computer che aspetta «Avviare la connessione?» (jackcode.js)
    const r = await fetch("/api/promemoria/dovuti" + (window.jackChiediPc?.() ? "?pc=1" : ""));
    if (!r.ok) return;
    const dati = await r.json();
    if (dati.pc?.[0]) window.dispatchEvent(new CustomEvent("jack-pc-proposto", { detail: dati.pc[0] }));
    const [p] = dati.promemoria;
    if (!p || document.getElementById("avviso-promemoria")) return;
    const box = document.createElement("div");
    box.id = "avviso-promemoria";
    box.className = "avviso-promemoria";
    box.setAttribute("role", "alert");
    const testo = document.createElement("span");
    testo.textContent = `⏰ ${p.testo}`;
    const ok = document.createElement("button");
    ok.type = "button";
    ok.textContent = "OK";
    ok.addEventListener("click", async () => {
      ok.disabled = true;
      await fetch(`/api/promemoria/${p.id}/visto`, { method: "POST" }).catch(() => {});
      box.remove();
      controllaPromemoria();
    });
    box.append(testo, ok);
    document.body.appendChild(box);
  } catch {
    /* senza rete si riprova al giro dopo */
  }
}
controllaPromemoria();
setInterval(controllaPromemoria, 30000);
document.addEventListener("visibilitychange", controllaPromemoria);

// Il service worker sta alla radice (/sw.js), cosi' copre /chat: serve per installare Jack come app vera su
// Android (con le sue notifiche) e perche' serviceWorker.ready arrivi. Prima era /static/sw.js, che copriva solo
// /static/: chi aveva i promemoria attivi li ritrova spostati sul nuovo, senza fare niente.
if ("serviceWorker" in navigator) {
  (async () => {
    try {
      const reg = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
      const vecchie = (await navigator.serviceWorker.getRegistrations()).filter((r) => new URL(r.scope).pathname === "/static/");
      for (const vecchia of vecchie) {
        let sub = null;
        try { sub = await vecchia.pushManager.getSubscription(); } catch { /* nessuna */ }
        if (sub) {
          // Con un'iscrizione ai promemoria il vecchio si toglie solo dopo averla spostata: se qualcosa non va
          // (permesso, rete) resta com'e' e i promemoria continuano ad arrivare; ci si riprova alla prossima apertura.
          try {
            if (!("Notification" in window) || Notification.permission !== "granted") continue;
            const stato = await (await fetch("/api/push/stato")).json();
            if (!stato.disponibile || !stato.chiave_pubblica) continue;
            await navigator.serviceWorker.ready;
            let nuova = await reg.pushManager.getSubscription();
            if (!nuova) {
              const b64 = stato.chiave_pubblica + "=".repeat((4 - (stato.chiave_pubblica.length % 4)) % 4);
              const chiave = Uint8Array.from(atob(b64.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
              nuova = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: chiave });
            }
            const ok = await fetch("/api/push/sottoscrivi", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(nuova.toJSON()) });
            if (!ok.ok) continue;
            await fetch("/api/push/annulla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ endpoint: sub.endpoint }) });
            await sub.unsubscribe();
          } catch { continue; }
        }
        await vecchia.unregister();
      }
    } catch { /* browser senza service worker: Jack funziona lo stesso */ }
  })();
}

// --- Tasto Indietro: chiude il riquadro aperto invece di uscire dalla pagina ---
// Le Impostazioni se la gestiscono da sole (impostazioni.js).
(() => {
  const perId = (id) => document.getElementById(id);
  const visibile = (id) => !!perId(id) && !perId(id).hidden;
  // Le finestre di conferma e di testo (chiediConferma/chiediTesto) si chiudono come con «Annulla».
  const finestra = () => [...document.querySelectorAll(".finestra-app:not(.esce)")].pop();
  const riquadri = [ // prima quello che sta sopra
    { aperto: () => !!finestra(), chiudi: () => finestra()?.querySelector(".btn-annulla")?.click() },
    { aperto: () => visibile("overlay-decidi"), chiudi: () => btnDecidiAnnulla.click() },
    { aperto: () => visibile("overlay-pin"), chiudi: () => btnPinAnnulla.click() },
    { aperto: () => visibile("overlay-progetto"), chiudi: () => btnProgettoAnnulla.click() },
    { aperto: () => !!document.querySelector(".lavori-scheda:not([hidden])"), chiudi: () => document.querySelector(".lavori-scheda .lavori-chiudi")?.click() },
    { aperto: () => !!perId("novita"), chiudi: () => perId("novita").chiudi() },
    { aperto: () => visibile("overlay-media"), chiudi: () => chiudiOverlayMedia() },
    { aperto: () => !!perId("menu-contestuale"), chiudi: () => chiudiMenu() },
    { aperto: () => visibile("menu-piu"), chiudi: () => { perId("menu-piu").hidden = true; } },
    { aperto: () => visibile("menu-permessi"), chiudi: () => { perId("menu-permessi").hidden = true; perId("btn-permessi").setAttribute("aria-expanded", "false"); } },
    { aperto: () => visibile("overlay-cerca"), chiudi: () => chiudiCerca() },
    { aperto: () => visibile("pagina-progetti") && !(isMobile() && !perId("sidebar").classList.contains("chiusa")), chiudi: () => indietroProgetti() },
    { aperto: () => isMobile() && !perId("sidebar").classList.contains("chiusa"), chiudi: () => chiudiSidebar() },
  ];
  let guardia = false; // abbiamo aggiunto un passo alla cronologia da "consumare" con Indietro
  let tornando = false;
  let timer = null;
  const allinea = () => {
    if (tornando) return;
    const aperto = riquadri.some((r) => r.aperto());
    if (aperto && !guardia) {
      history.pushState({ jackRiquadro: true }, "");
      guardia = true;
    } else if (!aperto && guardia && history.state?.jackRiquadro) {
      guardia = false;
      tornando = true;
      history.back();
    }
  };
  const programma = () => { clearTimeout(timer); timer = setTimeout(allinea, 0); };
  // Le finestre (conferme, PIN, progetto) stanno sopra a tutto, anche sopra le Impostazioni:
  // Indietro chiude la finestra e basta, senza chiudere anche le Impostazioni sotto.
  const finestraAperta = () => riquadri.slice(0, 5).some((r) => r.aperto());
  window.addEventListener("popstate", (e) => {
    // Il passo tolto da noi (riquadro chiuso a mano): non riguarda le Impostazioni, che restano aperte.
    if (tornando) { tornando = false; e.stopImmediatePropagation(); programma(); return; }
    if (guardia && history.state?.jackImpostazioni && finestraAperta()) {
      e.stopImmediatePropagation();
      guardia = false;
      riquadri.find((r) => r.aperto())?.chiudi();
      programma();
      return;
    }
    if (history.state?.jackImpostazioni) return;
    if (history.state?.jackRiquadro) { guardia = true; programma(); return; } // usciti dalle Impostazioni
    if (!guardia) return;
    guardia = false;
    riquadri.find((r) => r.aperto())?.chiudi();
    programma();
  });
  const osserva = new MutationObserver(programma);
  for (const id of ["overlay-media", "menu-piu", "menu-permessi", "overlay-cerca", "sidebar", "overlay-decidi", "overlay-pin", "overlay-progetto", "pagina-progetti"]) {
    if (perId(id)) osserva.observe(perId(id), { attributes: true, attributeFilter: ["hidden", "class"] });
  }
  // La scheda dei lavori (lavori.js) nasce dopo: la si osserva appena c'e'.
  const scheda = document.querySelector(".lavori-scheda");
  if (scheda) osserva.observe(scheda, { attributes: true, attributeFilter: ["hidden"] });
  else addEventListener("load", () => {
    const s = document.querySelector(".lavori-scheda");
    if (s) osserva.observe(s, { attributes: true, attributeFilter: ["hidden"] });
  }, { once: true });
  osserva.observe(document.body, { childList: true, attributes: false }); // il menu account si aggiunge e si toglie da qui

})();

// Sul Mac la scorciatoia e' con Comando; su iPhone e iPad la tastiera non c'e'.
if (/Macintosh|iPhone|iPad/.test(navigator.userAgent)) {
  const tasto = document.querySelector("#btn-cerca kbd");
  if (tasto) tasto.textContent = "⌘ K";
}
