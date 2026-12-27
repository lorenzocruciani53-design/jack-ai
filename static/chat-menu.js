// Chat (2/5): finestre PIN e progetto, barra laterale, elenco, area protetta, pagina progetti, menu. Le parti si caricano in ordine.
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
    btnPinOk.disabled = false;
    overlayPin.hidden = false;
    pinInput[0].focus();
    // Escape chiude anche se il focus e' fuori dai campi (p.es. hai cliccato altrove
    // dopo aver sbagliato): prima c'era un bug per cui Esc non chiudeva nulla.
    const suEscDocumento = (e) => {
      if (e.key === "Escape" && !overlayPin.hidden) { e.preventDefault(); btnPinAnnulla.click(); }
    };
    document.addEventListener("keydown", suEscDocumento);
    let chiusa = false;
    const chiudi = (esito) => {
      chiusa = true;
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
      let err;
      try {
        err = await azione(valori);
      } catch {
        err = "Connessione assente: riprova."; // la richiesta non e' partita
      } finally {
        // sempre: prima, senza rete, il tasto restava spento
        if (!chiusa) btnPinOk.disabled = false;
      }
      // Finestra chiusa con «Annulla» mentre il server rispondeva (rete lenta): la risposta arrivata tardi non
      // deve scrivere ne' chiudere una finestra del PIN riaperta nel frattempo (il tasto lo riaccende l'apertura).
      if (chiusa) return;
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
const progettoFrase = document.getElementById("progetto-frase");
const progettoSpiega = document.getElementById("progetto-spiega");
const progettoIstruzioni = document.getElementById("progetto-istruzioni");
const progettoErrore = document.getElementById("progetto-errore");
const btnProgettoOk = document.getElementById("btn-progetto-ok");
const btnProgettoAnnulla = document.getElementById("btn-progetto-annulla");

function modaleProgetto({ titolo, nome = "", istruzioni = "", nuovo = false }) {
  return new Promise((risolvi) => {
    progettoTitolo.textContent = titolo;
    progettoNome.value = nome;
    progettoIstruzioni.value = istruzioni;
    progettoErrore.hidden = true;
    progettoFrase.value = "";
    progettoFrase.hidden = !nuovo;
    progettoSpiega.textContent = nuovo ? "Racconta cosa vuoi fare: Jack prepara le tappe e ti dice da dove cominciare." : "Un progetto raccoglie chat sullo stesso tema. Le istruzioni valgono per tutte le sue chat.";
    progettoNome.placeholder = nuovo ? "Nome (se vuoi: altrimenti lo sceglie Jack)" : "Nome del progetto";
    progettoIstruzioni.rows = nuovo ? 2 : 5;
    btnProgettoOk.textContent = nuovo ? "Crea" : "Salva";
    overlayProgetto.hidden = false;
    (nuovo ? progettoFrase : progettoNome).focus();
    // Esc chiude; Invio nel nome salva (nelle istruzioni Invio va a capo, Ctrl/Cmd+Invio salva).
    const suTasto = (e) => {
      if (overlayProgetto.hidden) return;
      if (e.key === "Escape") { e.preventDefault(); chiudi(null); }
      else if (e.key === "Enter" && !e.isComposing && (e.target === progettoNome || (e.target === progettoFrase && !e.shiftKey) || e.ctrlKey || e.metaKey)) {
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
      const n = progettoNome.value.trim(), frase = nuovo ? progettoFrase.value.trim() : "";
      if (!n && frase.length < 4) {
        progettoErrore.textContent = nuovo ? "Racconta in una frase cosa vuoi fare." : "Dai un nome al progetto.";
        progettoErrore.hidden = false;
        return;
      }
      chiudi({ nome: n, frase, istruzioni: progettoIstruzioni.value.trim() });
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

// Un dito (o il mouse) appoggiato sull'elenco: ridisegnarlo adesso sposterebbe le chat sotto il dito e il tocco
// aprirebbe quella sbagliata (21/12). Si ridisegna appena lo lasci.
const toccoElenco = { giu: false, inSospeso: null };
elencoConversazioniEl.addEventListener("pointerdown", () => { toccoElenco.giu = true; }, true);
for (const tipo of ["pointerup", "pointercancel"]) {
  addEventListener(tipo, () => {
    if (!toccoElenco.giu) return;
    toccoElenco.giu = false;
    // Dopo il clic (che arriva subito dopo pointerup), non prima.
    setTimeout(() => {
      const f = toccoElenco.inSospeso;
      toccoElenco.inSospeso = null;
      if (f !== null) renderizzaConversazioni(f);
    }, 60);
  }, true);
}

function renderizzaConversazioni(forza = false) {
  const el = elencoConversazioniEl;
  if (toccoElenco.giu) {
    toccoElenco.inSospeso = toccoElenco.inSospeso || forza;
    return;
  }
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
    window.JackCode?.cambiata?.();
    aggiornaBriciola();
    window.JackFinestre?.segna();
    return;
  }
  const idProgetti = new Set(progetti.filter((p) => p.tipo !== "codice").map((p) => p.id));
  const perProgetto = new Map();
  const libere = [];
  const chatBloccateSciolte = [];
  const temporanee = [];
  for (const c of conversazioni) {
    // La chat appena aperta e ancora vuota non va in elenco (comparira' col primo messaggio).
    if ((c.id === conversazioneAttivaId && numMessaggi === 0 && !inviandoOra && !chatUsata(c)) || window.JackFinestre?.vuota(c.id)) continue;
    if (c.temporanea) { if (chatDiCodice(c) === APP_CODE) temporanee.push(c); continue; }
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
  const sezione = (nome, contenuto, classe = "") => {
    if (!contenuto.length) return;
    const s = document.createElement("div");
    s.className = "sezione-lista" + classe;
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
  // Il pulsante resta in alto, attaccato a Nuova chat, Progetti e Cerca.
  btnBloccati.hidden = !(statoPin.impostato || chatBloccateSciolte.length || progettiBloccati.length);

  // Progetti: la sezione c'e' solo se esistono progetti (la pagina con tutti sta su «Progetti» in alto);
  // si apre e si chiude con la freccia, ogni progetto si apre li' sotto con le sue chat.
  const nonFissati = progettiVisibili.filter((p) => !p.pinned);
  if (nonFissati.length) {
    el.appendChild(sezioneApribile("Progetti", "jack_gruppo_progetti", "Nuovo progetto", creaProgetto,
      nonFissati.map((p) => nodoProgetto(p, perProgetto.get(p.id) || []))));
  }

  const fissati = [
    ...progettiVisibili.filter((p) => p.pinned).map((p) => nodoProgetto(p, perProgetto.get(p.id) || [])),
    ...libere.filter((c) => c.pinned).map((c) => nodoConv(c)),
  ];
  sezione("Fissati", fissati, " fissati"); // la puntina sulle righe non serve: lo dice gia' il titolo

  sezione("Temporanee", temporanee.map((c) => nodoConv(c)), " temporanee"); // solo su questo dispositivo

  // Chat: divise per giorno (Oggi, Ieri, Ultimi 7 giorni, ...).
  const daMostrare = libere.filter((c) => !c.pinned);
  const testaChat = "Chat";
  const nodiChat = [];
  let gruppoAttuale = "";
  for (const c of daMostrare) {
    const g = gruppoData(c.updated_at);
    if (g !== gruppoAttuale) {
      gruppoAttuale = g;
      if (nodiChat.length || g !== "Oggi") { // le chat di oggi stanno subito sotto «Chat», senza un altro titolo
        const t = document.createElement("div");
        t.className = "sotto-titolo-giorno";
        t.textContent = g;
        nodiChat.push(t);
      }
    }
    nodiChat.push(nodoConv(c));
  }
  el.appendChild(sezioneApribile(testaChat, "jack_gruppo_chat", "Nuova chat", () => nuovaDaMenu(null), nodiChat));

  if (modoProtetto) renderizzaProtetta();
  rimettiRinomina();
  segnalaProgettoAttivo();
  aggiornaBriciola();
  if (!paginaProgettiEl.hidden) disegnaPaginaProgetti();
  window.StatoChat?.aggiorna();
  window.JackFinestre?.segna(); // con piu' chat aperte: quella che stai usando e quelle accanto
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
        tutti: "Ancora niente qui. Premi “Nuova chat” per iniziarne una protetta.",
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
    window.JackFinestre?.mostraQui();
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
  // «oggi» e «ieri» finiscono in mezzo a un'altra scritta («3 chat · oggi»), dove la traduzione automatica dello
  // schermo non li riconosce: si traducono qui.
  return g === "Oggi" || g === "Ieri" ? traduciFrase(g).toLowerCase() : new Date(iso).toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "short" });
}

function apriPaginaProgetti(id = null) {
  window.JackFinestre?.mostraQui();
  progettoInPagina = id;
  filtroProgetti = "";
  areaProtettaEl.hidden = true;
  paginaProgettiEl.hidden = false;
  btnProgetti?.classList.add("attiva");
  disegnaPaginaProgetti();
  paginaProgettiEl.scrollTop = 0;
  if (isMobile()) chiudiSidebar();
}

function chiudiPaginaProgetti() {
  window.JackProgetti?.esce();
  paginaProgettiEl.hidden = true;
  btnProgetti?.classList.remove("attiva");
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
  if (p) { window.JackProgetti.mostra(p, box); return; } // progetti.js
  box.replaceChildren(vistaTuttiIProgetti());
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
    vuoto.appendChild(elemento("p", "", "Un progetto tiene insieme chat e file sullo stesso argomento. Jack li legge, controlla che tutto torni e ti dice cosa manca."));
    f.appendChild(vuoto);
    return f;
  }
  if (tutti.length > 4) {
    const cerca = elemento("input", "pp-cerca");
    cerca.type = "search";
    cerca.placeholder = "Cerca un progetto…";
    cerca.value = filtroProgetti;
    // Filtra le schede gia' disegnate: prima si ridisegnava tutta la pagina a ogni tasto.
    cerca.addEventListener("input", () => { filtroProgetti = cerca.value; filtraSchedeProgetti(cerca.parentNode?.querySelector(".pp-griglia")); });
    f.appendChild(cerca);
  }
  const griglia = elemento("div", "pp-griglia");
  for (const { p, chat } of tutti) {
    const scheda = elemento("div", "pp-scheda");
    scheda.dataset.cerca = (p.name + " " + (p.instructions || "")).toLowerCase();
    scheda.tabIndex = 0;
    scheda.setAttribute("role", "button");
    const riga = elemento("div", "pp-scheda-riga");
    const cartella = elemento("span", "pp-scheda-icona");
    cartella.innerHTML = IC.progetto;
    riga.append(cartella, elemento("span", "pp-scheda-nome", p.name));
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
  const nessuno = elemento("p", "pp-nessuno", "Nessun progetto con questo nome.");
  griglia.appendChild(nessuno);
  filtraSchedeProgetti(griglia);
  f.appendChild(griglia);
  return f;
}

function filtraSchedeProgetti(griglia) {
  if (!griglia) return;
  const q = filtroProgetti.trim().toLowerCase();
  let quante = 0;
  for (const s of griglia.querySelectorAll(".pp-scheda")) {
    const si = !q || s.dataset.cerca.includes(q);
    s.hidden = !si;
    if (si) quante++;
  }
  const nessuno = griglia.querySelector(".pp-nessuno");
  if (nessuno) nessuno.hidden = quante > 0;
}

// In cima: il titolo della chat aperta al posto di «Jack». Toccandolo si apre il suo menu (rinomina, fissa, condividi...)
// senza passare dall'elenco. Finche' la chat e' vuota resta «Jack» (stile-base.css).
const titoloChatEl = document.getElementById("titolo-chat");
function aggiornaTitoloChat(conv) {
  if (!titoloChatEl) return;
  // (in Code il titolo della sessione serve solo quando ce ne sono piu' d'una aperte: finestre.js)
  const conTitolo = !APP_CODE || document.documentElement.classList.contains("rq");
  const titolo = conTitolo && !modoProtetto && conv && !conv.nascosta ? conv.title || "" : "";
  titoloChatEl.hidden = !titolo;
  document.body.classList.toggle("con-titolo", !!titolo);
  const scritta = titoloChatEl.firstElementChild;
  if (titolo && scritta.textContent !== titolo) scritta.textContent = titolo;
}
titoloChatEl?.addEventListener("click", () => {
  const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
  if (!conv) return;
  const r = titoloChatEl.getBoundingClientRect();
  menuConv(conv, null, r.left, r.bottom + 6);
});

// In cima alla chat di un progetto: il nome del progetto, che riporta alla sua pagina.
function aggiornaBriciola() {
  const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
  aggiornaTitoloChat(conv);
  window.JackTemporanee?.vesti();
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
btnProgetti?.addEventListener("click", () => apriPaginaProgetti());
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
  const nome = d.toLocaleDateString(window.LOCALE_APP || "it-IT", { month: "long", year: d.getFullYear() === oggi.getFullYear() ? undefined : "numeric" });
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
  if (conv.temporanea) {
    const resta = document.createElement("span");
    resta.className = "tmp-resta";
    resta.dataset.tmpResta = conv.id;
    resta.textContent = window.JackTemporanee.resta(conv.id);
    voce.appendChild(resta);
  }

  const azioni = document.createElement("div");
  azioni.className = "azioni-conversazione";
  azioni.appendChild(
    bottoneVoce(IC.altro, "Altro", (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      menuConv(attuale(), titolo, r.left, r.bottom + 4);
    }, "btn-altro")
  );
  voce.appendChild(azioni);
  window.StatoChat?.riga(voce, conv.id); // al lavoro, finita, tocca a te

  voce.addEventListener("click", (e) => {
    const c = attuale();
    // Ctrl (o Comando) + clic: accanto a quella che stai guardando, come i link in una scheda nuova.
    if ((e.ctrlKey || e.metaKey) && window.JackFinestre && !c.nascosta && !c.protetta && !c.temporanea) window.JackFinestre.accanto(c);
    else apriDaElenco(c);
  });
  // Trascinata sulla pagina si apre li' dove la lasci (finestre.js); solo col mouse, col dito l'elenco scorre.
  voce.draggable = !!window.JackFinestre && !conv.nascosta && !conv.protetta && !conv.temporanea && window.matchMedia("(pointer: fine)").matches;
  // Tenuta premuta (dito o mouse): la scheda con a che punto e' (riassunto.js). Il tasto destro apre il menu, come sempre.
  window.JackRiassunto?.tieni(voce, (x, y) => window.JackRiassunto.apri(attuale(), x, y, titolo));
  voce.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    if (window.JackRiassunto?.colDito()) return; // sul telefono la pressione lunga la gestisce gia' la scheda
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
    azioni.appendChild(bottoneVoce(IC.piu, "Nuova chat qui dentro", () => nuovaDaMenu(p.id), "btn-piu"));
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

// Accanto al nome, in basso: il piano (dal 23/12 anche Gratis), e dopo c'e' l'orbita dell'uso. Il puntino davanti (stile-base.css) ce l'ha solo chi paga un
// abbonamento suo, come nella «tessera» per il sito (chat-messaggi.js): non in prova gratuita, con un piano regalato,
// nel Team, da amministratore o con un rinnovo non pagato.
window.addEventListener("jack-account", (e) => {
  const a = e.detail || {};
  const nome = a.piano_dal_team ? "Team" : { gratis: "Gratis", plus: "Plus", pro: "Pro", max: "Max" }[a.piano];
  const ab = a.pagamenti?.abbonamento;
  const el = document.getElementById("piano-utente");
  if (!el) return;
  el.textContent = nome || "";
  el.hidden = !nome;
  el.classList.toggle("paga", !!ab?.dal && !ab.insoluto && !ab.in_prova && !a.amministratore && !a.team);
});

// --- Menu di chat e progetti ---

function menuConv(conv, spanTitolo, x, y) {
  if (conv.temporanea) return window.JackTemporanee.menu(conv, x, y);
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
    { testo: "Rinomina", icona: IC.matita, azione: () => (spanTitolo && !isMobile() ? avviaRinomina(conv, spanTitolo) : rinominaConFinestra(conv)) },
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
  // Accanto a quella che stai guardando (finestre.js). Le chat col PIN restano solo nell'area protetta.
  if (window.JackFinestre && !conv.protetta && !conv.locked && conv.id !== conversazioneAttivaId && !chatAltrove(conv.id)) {
    voci.unshift({ testo: "Apri accanto", icona: IC.accanto, azione: () => window.JackFinestre.accanto(conv) });
  }
  if (window.JackRiassunto) voci.unshift({ testo: "Riassunto", icona: IC.testo, azione: () => window.JackRiassunto.apri(conv, x, y, spanTitolo) });
  mostraMenu(x, y, voci, { titolo: titoloConv(conv), conv: conv.id });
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
  // Le scritte del file vanno nella lingua dell'app: non passano dallo schermo, quindi si traducono qui.
  const titolo = conv.title || traduciFrase("Chat con Jack");
  const righe = [`# ${titolo}`, "", traduciFrase(`_Esportata da Jack il ${new Date().toLocaleDateString(window.LOCALE_APP || "it-IT")}_`), ""];
  const io = traduciFrase("## Tu");
  for (const m of dati.messages) {
    // Quiz e scelte come testo da leggere, non coi simboli dei pulsanti (interattivi.js).
    const testo = m.role !== "user" && window.testoSenzaBlocchiJack ? window.testoSenzaBlocchiJack(m.content || "") : m.content || "";
    righe.push(m.role === "user" ? io : "## Jack", "", testo.trim(), "");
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
  mostraMenu(x, y, voci, { titolo: "Sposta in un progetto" });
}

function menuProgetto(p, x, y) {
  if (p.nascosto) {
    mostraMenu(x, y, [{ testo: "Sblocca con il PIN", icona: IC.sblocca, azione: () => chiediPin() }]);
    return;
  }
  mostraMenu(x, y, [
    { testo: "Nuova chat nel progetto", icona: IC.piu, azione: () => nuovaDaMenu(p.id) },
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
  ], { titolo: nomeProgetto(p) });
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
  const dati = await modaleProgetto({ titolo: "Nuovo progetto", nuovo: true });
  if (!dati) return;
  const nasce = dati.frase.length >= 4;
  const r = await api(nasce ? "/api/projects/nasce" : "/api/projects", { json: { name: dati.nome, instructions: dati.istruzioni, ...(nasce ? { frase: dati.frase } : {}) } });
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
    ? `Eliminare il progetto "${p.name}" con i suoi file e tutte le sue chat? Non si può annullare.`
    : `Eliminare il progetto "${p.name}" e i suoi file? Le sue chat resteranno tra quelle normali.`;
  if (!(await confermaDecidi(msg, { titolo: "Eliminare il progetto?" }))) return;
  // Rimosso subito dalla vista (sembra istantaneo); se il server fallisce, torna tutto com'era.
  const prima = { progetti, conversazioni: conversazioni.map((c) => ({ ...c })) };
  progetti = progetti.filter((pr) => pr.id !== p.id);
  if (conChat) conversazioni = conversazioni.filter((c) => c.project_id !== p.id);
  else conversazioni.forEach((c) => { if (c.project_id === p.id) c.project_id = null; });
  progettiAperti.delete(p.id);
  salvaProgettiAperti();
  renderizzaConversazioni();
  const r = await api(`/api/projects/${p.id}?chat=${conChat ? "elimina" : "sposta"}`, { method: "DELETE" });
  if (!r.ok) {
    // Anche senza rete (quando l'elenco non si puo' ricaricare) il progetto ricompare subito.
    progetti = prima.progetti;
    conversazioni = prima.conversazioni;
    renderizzaConversazioni();
    avviso(await erroreDa(r));
    await ricaricaElenco();
  } else if (conChat) chatVia(prima.conversazioni.filter((c) => c.project_id === p.id).map((c) => c.id));
}
// Cancellate davvero: le loro pagine aperte nel Browser di Jack Code non le riaprirebbe piu' nessuno, e il programma le chiude. O passano alla chat «a».
const chatVia = (chat, a = "") => alProgramma({ fai: "dimentica", chat, a });

// Il nome nuovo si vede subito; se il server non lo salva torna quello di prima, con il motivo.
async function salvaNuovoTitolo(id, conv, nuovoTitolo) {
  const attuale = conversazioni.find((c) => c.id === id) || conv;
  if (!nuovoTitolo || nuovoTitolo === attuale.title) return true;
  const titoloPrima = attuale.title;
  titoliInSospeso.set(id, nuovoTitolo);
  titoliScelti.add(id);
  attuale.title = nuovoTitolo;
  renderizzaConversazioni(true);
  const r = await api(`/api/conversations/${id}`, { method: "PATCH", json: { title: nuovoTitolo } });
  if (!r.ok) {
    titoliInSospeso.delete(id);
    titoliScelti.delete(id);
    // Senza rete l'elenco non si ricarica: il nome a schermo torna quello di prima (se no sembrava cambiato).
    const rimasta = conversazioni.find((c) => c.id === id) || attuale;
    if (rimasta.title === nuovoTitolo) rimasta.title = titoloPrima;
    avviso(await erroreDa(r));
    await ricaricaElenco();
    return false;
  }
  const ora = conversazioni.find((c) => c.id === id);
  if (ora) ora.title = nuovoTitolo;
  return true;
}

// Sul telefono (dove la tastiera coprirebbe l'elenco) e dal titolo in alto il nome si cambia in una finestrella.
async function rinominaConFinestra(conv) {
  const nome = await window.chiediTesto({ titolo: "Rinomina", valore: conv.title || "", ok: "Salva" });
  if (nome && (await salvaNuovoTitolo(conv.id, conv, nome))) renderizzaConversazioni(true);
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
    if (await salvaNuovoTitolo(id, conv, input.value.trim())) renderizzaConversazioni(true);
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
  const eraFissata = conv.pinned;
  conv.archived = archivia;
  if (archivia) conv.pinned = false;
  renderizzaConversazioni();
  const r = await api(`/api/conversations/${conv.id}`, { method: "PATCH", json: { archived: archivia } });
  if (!r.ok) {
    conv.archived = !archivia;
    conv.pinned = eraFissata; // torna com'era, anche in cima se era fissata
    renderizzaConversazioni();
    avviso(await erroreDa(r));
    return false;
  }
  salvaElencoInCache({ conversations: conversazioni, projects: progetti, pin_impostato: statoPin.impostato, sbloccato: statoPin.sbloccato, memoria_persistente: memoriaPersistente });
  const tolta = archivia && window.JackFinestre?.tolta(conv.id); // stava in un riquadro: si chiude
  if (eraAttiva && !tolta) {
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
  chatVia([convId]);
  if (!window.JackFinestre?.tolta(convId) && eraAttiva) await apriLaPrimaDisponibile();
}
