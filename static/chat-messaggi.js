// Chat (3/5): copia sul dispositivo, apertura delle chat, messaggi, modifica, lettura ad alta voce. Le parti si caricano in ordine.
// --- Caricamento e apertura ---

// --- Copia sul dispositivo (apertura istantanea) ---
// Elenco delle chat e ultime chat aperte restano salvati qui: all'avvio si vedono subito,
// mentre il server (che su Render puo' metterci qualche secondo) li aggiorna in silenzio.
// Mai le chat protette dal PIN. Si cancella uscendo dall'account.
const CHIAVE_CACHE = "jack-cache-chat";
// 15 chat (erano 6): aprire una chat non ancora salvata mostrava «Caricamento…» finche' il server rispondeva.
const MAX_CHAT_IN_CACHE = 15;

// Letta una volta sola e tenuta in memoria; scritta una volta sola, quando la pagina e' libera. Con 15 chat la copia
// pesa anche qualche MB, e all'avvio veniva riletta e riscritta per intero una ventina di volte in pochi secondi:
// sul telefono la pagina si bloccava proprio mentre si mandava il primo messaggio.
let cacheInMemoria = null;
let scritturaInAttesa = 0;
let cacheChiusa = false; // uscendo dall'account: niente piu' scritture da questa pagina
const quandoLibera = window.requestIdleCallback
  ? (f) => requestIdleCallback(f, { timeout: 2000 })
  : (f) => setTimeout(f, 300);
const annullaQuandoLibera = (id) => (window.cancelIdleCallback ? cancelIdleCallback(id) : clearTimeout(id));

function leggiCache() {
  if (cacheInMemoria) return cacheInMemoria;
  try {
    cacheInMemoria = JSON.parse(localStorage.getItem(CHIAVE_CACHE) || "null") || {};
  } catch {
    cacheInMemoria = {};
  }
  return cacheInMemoria;
}

function scriviCache(c) {
  if (cacheChiusa) return;
  cacheInMemoria = c;
  if (!scritturaInAttesa) scritturaInAttesa = quandoLibera(scriviCacheOra);
}

function scriviCacheOra() {
  if (scritturaInAttesa) annullaQuandoLibera(scritturaInAttesa);
  scritturaInAttesa = 0;
  const c = cacheInMemoria;
  if (!c || cacheChiusa) return;
  try {
    localStorage.setItem(CHIAVE_CACHE, JSON.stringify(c));
  } catch {
    // Spazio finito: si tengono le chat piu' recenti (meta'), e solo se non basta si svuota tutto.
    if ((c.messaggi || []).length > 1) {
      c.messaggi = c.messaggi.slice(0, Math.floor(c.messaggi.length / 2));
      return scriviCacheOra();
    }
    cacheInMemoria = null;
    try { localStorage.removeItem(CHIAVE_CACHE); } catch { /* niente */ }
  }
}

// Prima di chiudere o lasciare la pagina in sottofondo (il telefono puo' chiuderla senza avvisare) si scrive subito.
addEventListener("pagehide", scriviCacheOra);
document.addEventListener("visibilitychange", () => { if (document.hidden) scriviCacheOra(); });
// Un'altra scheda di Jack ha cambiato la copia (o l'ha cancellata uscendo dall'account): vale la sua, la prossima
// lettura la riprende da li' e quello che questa pagina doveva ancora scrivere si lascia perdere.
addEventListener("storage", (e) => {
  if (e.key !== CHIAVE_CACHE && e.key !== null) return;
  if (scritturaInAttesa) annullaQuandoLibera(scritturaInAttesa);
  scritturaInAttesa = 0;
  cacheInMemoria = null;
});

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
  cacheChiusa = true;
  cacheInMemoria = null;
  if (scritturaInAttesa) annullaQuandoLibera(scritturaInAttesa);
  scritturaInAttesa = 0;
  try {
    localStorage.removeItem("jack-cache-chat");
    localStorage.removeItem("jack-cache-code");
    for (const k of ["jack-saluto", "jack-foto", "jack-facciata-code", "jack-misure-foto"]) localStorage.removeItem(k);
    localStorage.removeItem("jack-tessera"); // il sito non ti saluta piu' come uno di casa
    localStorage.removeItem("jack_primo_lavoro"); // la richiesta scritta sul sito (configurazione.js)
  } catch { /* niente */ }
  navigator.serviceWorker?.controller?.postMessage({ tipo: "dimentica" }); // e le pagine tenute pronte (sw.js)
  // Anche i testi della lavagna salvati su questo dispositivo (static/lavagna.js), se la pagina li ha.
  window.svuotaLavagne?.();
};

// La «tessera» per il sito (la legge scripts/sito/genera.py prima di disegnare la pagina): da che giorno usi Jack e, solo
// se paghi un abbonamento tuo, quale piano e da quando. Niente nome ne' email: serve a salutarti quando torni sul sito, e
// sparisce uscendo. Prova gratuita, piani regalati, chi gestisce Jack e chi e' in un Team restano senza piano.
const giornoDiRoma = (iso) => {
  const d = new Date(iso || NaN);
  return isNaN(d) ? "" : d.toLocaleDateString("sv-SE", { timeZone: "Europe/Rome" }); // AAAA-MM-GG
};
window.addEventListener("jack-account", (e) => {
  const a = e.detail || {};
  const g = giornoDiRoma(a.creato);
  if (!g || cacheChiusa) return;
  const ab = a.pagamenti?.abbonamento;
  const paga = ab?.dal && !ab.insoluto && !ab.in_prova && !a.amministratore && !a.team;
  const tessera = JSON.stringify({ g, ...(paga ? { p: ab.piano_ora, dal: ab.dal } : {}) });
  try {
    if (localStorage.getItem("jack-tessera") !== tessera) localStorage.setItem("jack-tessera", tessera);
  } catch { /* memoria del browser piena o spenta: il sito ti saluta come uno nuovo */ }
});

async function caricaElencoConversazioni() {
  let r;
  try {
    r = await fetch("/api/conversations");
  } catch {
    // Senza rete resta l'elenco che c'e' gia' (quello salvato sul dispositivo).
    return;
  }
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
    if (!document.body.classList.contains("code-home")) apriHomeCode(); // di solito c'e' gia', dal primo sguardo
    return;
  }
  const buona = (c) => !c.nascosta && !c.archived && !chatDiCodice(c) && !chatInFinestra(c.id);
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
  if (window.JackFinestre?.vaiA(conv.id)) return; // sta in una finestra: viene avanti quella
  await apriConversazione(conv.id);
}

// Quando si lascia una chat rimasta vuota (nessun messaggio) la si scarta, così l'elenco
// non si riempie di "Nuova chat" inutili.
let chatDaContare = null; // la chat aperta di cui non si sa ancora quanti messaggi ha: stanno arrivando
async function scartaVuotaAttiva(dopoId) {
  const id = conversazioneAttivaId;
  // (toccando in fretta una chat dopo l'altra, quella che stava ancora arrivando sembrava vuota e spariva dal menu)
  if (!id || id === dopoId || numMessaggi !== 0 || inviandoOra || id === chatDaContare) return;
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

// La chat non si e' potuta caricare (rete assente): un messaggio chiaro e il tasto «Riprova».
function mostraRiprovaCaricamento(el, riprova) {
  el.textContent = "";
  el.classList.remove("sagoma");
  el.classList.add("non-riuscito");
  const testo = document.createElement("span");
  testo.textContent = "Non riesco a caricare questa chat: controlla la connessione.";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "btn-messaggi-precedenti";
  btn.textContent = "Riprova";
  btn.addEventListener("click", () => {
    btn.disabled = true;
    riprova();
  });
  el.append(testo, btn);
}

// Svuota la chat e ci mette quello che disegna «metti», in dissolvenza (cambiaVista in moto.js). Se nel mezzo hai gia'
// scritto un messaggio, quello resta.
function cambiaMessaggi(metti) {
  const vecchi = [...messaggiEl.childNodes];
  const seq = aperturaSeq;
  return cambiaVista(() => {
    if (seq !== aperturaSeq) return; // nel mezzo ne hai aperta un'altra
    for (const n of vecchi) n.remove();
    messaggiEl.classList.remove("in-arrivo");
    if (!inviandoOra) messaggiEl.replaceChildren();
    const scritti = [...messaggiEl.childNodes];
    metti();
    if (scritti.length) messaggiEl.append(...scritti); // sotto a quelli della chat
    aggiornaPulsantiRigenera();
    aggiornaBriciola(); // il titolo in alto cambia insieme ai messaggi
  });
}

// Hai scritto in una chat che stava ancora arrivando: i messaggi di quella di prima, tenuti a schermo per un attimo,
// se ne vanno e resta la sagoma (a risposta finita la chat si carica per intero, vedi inviaMessaggio).
function lasciaChatDiPrima() {
  if (!messaggiEl.classList.contains("in-arrivo")) return;
  messaggiEl.classList.remove("in-arrivo");
  messaggiEl.replaceChildren(creaSagoma());
}

// Il menu segna subito la chat toccata, senza aspettare che sia aperta.
function segnaChatAperta(convId) {
  for (const v of elencoConversazioniEl.querySelectorAll(".voce-conversazione.attiva")) v.classList.toggle("attiva", v.dataset.id === convId);
  elencoConversazioniEl.querySelector(`.voce-conversazione[data-id="${CSS.escape(convId)}"]`)?.classList.add("attiva");
}

// I messaggi di una chat dal server. Se il dito o il mouse ci si e' gia' appoggiato sopra, sono in viaggio da prima.
const inViaggio = new Map();
function prendiMessaggi(convId) {
  const prima = inViaggio.get(convId);
  inViaggio.delete(convId);
  if (prima && Date.now() - prima.quando < 4000) return prima.arrivo.then((r) => (r?.ok ? r : api(`/api/conversations/${convId}/messages`)));
  return api(`/api/conversations/${convId}/messages`);
}
function preparaMessaggi(convId) {
  const c = conversazioni.find((x) => x.id === convId);
  if (!c || c.nascosta || c.protetta || convId === conversazioneAttivaId || chatDiCodice(c) !== APP_CODE) return;
  if (inViaggio.has(convId) && Date.now() - inViaggio.get(convId).quando < 4000) return;
  inViaggio.set(convId, { quando: Date.now(), arrivo: fetch(`/api/conversations/${convId}/messages`).catch(() => null) });
}
{
  // Col dito: appena lo appoggi. Col mouse: se ti fermi un attimo su una chat.
  let fermo = 0;
  const quale = (e) => e.target.closest?.(".voce-conversazione")?.dataset.id;
  elencoConversazioniEl.addEventListener("pointerdown", (e) => { const id = quale(e); if (id) preparaMessaggi(id); }, { passive: true });
  elencoConversazioniEl.addEventListener("pointerover", (e) => {
    clearTimeout(fermo);
    const id = e.pointerType === "mouse" && quale(e);
    if (id) fermo = setTimeout(() => preparaMessaggi(id), 90);
  }, { passive: true });
  elencoConversazioniEl.addEventListener("pointerleave", () => clearTimeout(fermo), { passive: true });
}

let aperturaSeq = 0;
// dallInvio: la ricarica la chiede l'invio stesso (Stop, errore, riscrittura non riuscita) e va fatta anche se
// l'invio risulta ancora in corso.
async function apriConversazione(convId, dallInvio = false) {
  mosseChat++;
  const stessaChat = convId === conversazioneAttivaId;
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
  // Se la chat e' gia' salvata sul dispositivo si mostra subito, e si aggiorna solo se il server ha qualcosa di
  // diverso (es. messaggi scritti da un altro dispositivo). Se no quella di prima resta a schermo, spenta, per il
  // battito d'occhio in cui i messaggi arrivano; se ci mettono di piu' compare la loro sagoma. Mai uno schermo vuoto,
  // e mai a lungo i messaggi della chat precedente (sembrava che Jack «si ricordasse» ancora di quella).
  const salvati = scelta?.protetta ? null : messaggiDallaCache(convId);
  const daDove = conversazioneAttivaId;
  let mostrati = null;
  let sagoma = 0;
  const seq = ++aperturaSeq;
  const arrivo = prendiMessaggi(convId); // parte subito, mentre a schermo si cambia chat
  if (convId !== conversazioneAttivaId) {
    if (isMobile()) chiudiSidebar(); // il menu si chiude subito, non quando risponde il server
    scartaVuotaAttiva(convId);
    // Da adesso si scrive in questa chat: prima un messaggio mandato mentre si caricava finiva nella vecchia.
    conversazioneAttivaId = convId;
    numMessaggi = salvati ? salvati.totale : 0;
    chatDaContare = salvati ? null : convId;
    segnaChatAperta(convId);
    if (salvati) {
      mostrati = JSON.stringify(salvati.messaggi);
      await cambiaMessaggi(() => disegnaMessaggiInBlocco(salvati.messaggi, false, salvati.primo));
    } else {
      messaggiEl.classList.add("in-arrivo");
      const mettiSagoma = () => {
        if (seq !== aperturaSeq || conversazioneAttivaId !== convId || !messaggiEl.classList.contains("in-arrivo")) return;
        messaggiEl.classList.remove("in-arrivo");
        cambiaMessaggi(() => messaggiEl.append(creaSagoma()));
      };
      // Senza niente a schermo (chat vuota, primo avvio) non c'e' niente da tenere: la sagoma subito.
      if (messaggiEl.querySelector(".riga")) sagoma = setTimeout(mettiSagoma, 160);
      else mettiSagoma();
    }
  }
  const r = await arrivo;
  clearTimeout(sagoma);
  if (seq !== aperturaSeq) return; // intanto hai aperto un'altra chat: vale quella
  messaggiEl.classList.remove("in-arrivo");
  if (!r.ok) {
    if (r.status === 0) {
      // Senza rete. Se la chat era salvata sul dispositivo resta a schermo com'e'; se no, al posto di
      // «Caricamento…» (che prima restava per sempre) si dice cosa succede, con «Riprova».
      let caricamento = messaggiEl.querySelector(".caricamento-conversazione");
      if (!caricamento && !salvati && conversazioneAttivaId === convId && !inviandoOra) {
        messaggiEl.replaceChildren(caricamento = creaSagoma()); // c'erano ancora i messaggi della chat di prima
      }
      if (caricamento) {
        if (conversazioneAttivaId === convId && !inviandoOra) { conversazioneAttivaId = null; numMessaggi = 0; }
        mostraRiprovaCaricamento(caricamento, () => apriConversazione(convId));
      }
      // Il menu segna la chat che c'e' davvero a schermo (quella salvata, o nessuna): prima restava segnata la vecchia.
      renderizzaConversazioni();
    } else if (r.status === 423) {
      // Il PIN non e' stato messo: si torna alla chat di prima (prima restava «Caricamento…» per sempre).
      if (conversazioneAttivaId !== convId || inviandoOra) return;
      conversazioneAttivaId = null;
      numMessaggi = 0;
      if (daDove && daDove !== convId && conversazioni.some((c) => c.id === daDove)) return apriConversazione(daDove);
      messaggiEl.replaceChildren();
      renderizzaConversazioni();
    } else {
      messaggiEl.innerHTML = "";
      if (conversazioneAttivaId === convId && !inviandoOra) { conversazioneAttivaId = null; numMessaggi = 0; }
      avviso(await erroreDa(r));
    }
    return;
  }
  const dati = await r.json();
  if (seq !== aperturaSeq) return;
  // Hai gia' scritto qui mentre la chat si apriva: non la si ridisegna sopra il messaggio appena mandato (ci pensa
  // l'invio, alla fine). Passano invece: le ricariche chieste dall'invio stesso (prima si fermavano qui anche loro,
  // e dopo uno Stop la parte di risposta gia' scritta spariva dallo schermo finche' non si riapriva la chat) e
  // l'apertura di una chat mentre si aspetta ancora la risposta di quella appena lasciata (restava «Caricamento…»).
  const attesaDiUnAltra = chatInAttesa !== null && chatInAttesa !== convId;
  if (inviandoOra && conversazioneAttivaId === convId && !dallInvio && !attesaDiUnAltra) return;
  conversazioneAttivaId = convId;
  numMessaggi = dati.messages.length;
  chatDaContare = null;
  salvaMessaggiInCache(convId, dati.messages); // prima di disegnare: anche se tocchi subito un'altra chat, questa e' presa
  const recenti = dati.messages.slice(-80);
  if (mostrati !== JSON.stringify(recenti)) {
    // La stessa chat ridisegnata (es. un lavoro in sottofondo appena finito): se stavi leggendo piu' su, resti li'
    // invece di essere portato in fondo.
    const stessa = (stessaChat || mostrati) && messaggiEl.childElementCount;
    const leggevi = stessa && messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight > 200
      ? messaggiEl.scrollTop : null;
    if (stessa) {
      // Gli stessi messaggi con qualcosa in piu': si ridisegnano di netto, senza dissolvenze (non e' un'altra chat).
      messaggiEl.innerHTML = "";
      disegnaMessaggiInBlocco(dati.messages);
      if (leggevi !== null) { messaggiEl.scrollTop = leggevi; Fondo.qui(); }
    } else {
      await cambiaMessaggi(() => disegnaMessaggiInBlocco(dati.messages));
      if (seq !== aperturaSeq) return;
    }
  } else if (dati.messages.length > recenti.length) {
    // Chat lunga gia' mostrata dal dispositivo: niente secondo disegno (era il lag all'apertura),
    // si aggiorna solo «Mostra i messaggi precedenti» perche' porti a tutta la chat.
    const nuovo = pulsantePrecedenti(dati.messages, dati.messages.length - MESSAGGI_VISIBILI);
    const vecchio = messaggiEl.querySelector(".btn-messaggi-precedenti");
    if (vecchio) vecchio.replaceWith(nuovo); else messaggiEl.prepend(nuovo);
  }
  aggiornaPulsantiRigenera();
  const conv = conversazioni.find((c) => c.id === convId);
  if (conv?.project_id) {
    progettiAperti.add(conv.project_id);
    salvaProgettiAperti();
    impostaGruppoProgetti(true, true);
  }
  renderizzaConversazioni();
  if (isMobile()) chiudiSidebar();
  // Non durante un invio (ricarica chiesta dall'invio stesso): a seguire la risposta ci pensa lui, quando finisce.
  if (!inviandoOra) seguiRispostaInCorso(convId);
}

// projectId: se presente la chat nasce dentro quel progetto.
async function nuovaConversazione(projectId) {
  mosseChat++;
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
  // Una chat nuova che si sta gia' creando nello stesso posto: basta quella.
  if (chatNascente && chatNascente.dove === `${progetto}|${protetta}`) {
    if (isMobile()) chiudiSidebar();
    inputEl.focus();
    return chatNascente.arrivo;
  }
  // Se la chat aperta è ancora vuota (e nel posto giusto) si riusa, senza riempire l'elenco di chat vuote.
  if (attiva && numMessaggi === 0 && chatDaContare !== attiva.id && (attiva.project_id || null) === progetto && !!attiva.protetta === protetta) {
    if (isMobile()) chiudiSidebar();
    inputEl.focus();
    return;
  }
  const corpo = progetto ? { project_id: progetto } : {};
  if (protetta) corpo.protetta = true;
  // La schermata nuova si vede subito: la chat sul server si crea intanto (prima si aspettava la sua risposta senza che
  // succedesse niente). Se mandi un messaggio prima che sia pronta, l'invio la aspetta (chatNascente).
  const seq = ++aperturaSeq;
  const prima = conversazioneAttivaId;
  scartaVuotaAttiva();
  conversazioneAttivaId = null;
  numMessaggi = 0;
  segnaChatAperta("");
  if (isMobile()) chiudiSidebar();
  const mia = { dove: `${progetto}|${protetta}`, obbligata: !!progetto || protetta };
  chatNascente = mia;
  mia.arrivo = (async () => {
    const r = await api("/api/conversations", { json: corpo });
    if (chatNascente === mia) chatNascente = null;
    const conv = r.ok ? await r.json() : null;
    const ancoraQui = seq === aperturaSeq && conversazioneAttivaId === null;
    if (!conv) {
      // Una chat normale si crea comunque col primo messaggio; una di un progetto o protetta no: si torna dov'eri.
      mia.perche = await erroreDa(r);
      if (ancoraQui) avviso(mia.perche);
      if (ancoraQui && mia.obbligata && prima && !inviandoOra) await apriConversazione(prima);
      return null;
    }
    if (!ancoraQui && !mia.attesa) { // intanto hai aperto altro: questa e' rimasta vuota
      fetch(`/api/conversations/${conv.id}?solo_vuota=1`, { method: "DELETE" }).catch(() => {});
      return null;
    }
    return accogliChat(conv, progetto, protetta, ancoraQui);
  })();
  await cambiaMessaggi(() => {});
  if (seq === aperturaSeq) inputEl.focus();
  await mia.arrivo;
}
// {dove, obbligata, arrivo: la promessa del suo id, attesa: c'e' un messaggio che la aspetta, perche: se non e' nata, il motivo}
let chatNascente = null;
// Una chat appena creata sul server entra nell'elenco. qui: e' quella che hai davanti.
function accogliChat(conv, progetto, protetta, qui) {
  conversazioni.unshift({ ...conv, project_id: progetto, pinned: false, locked: !!conv.locked, protetta, nascosta: false });
  if (progetto) {
    progettiAperti.add(progetto);
    salvaProgettiAperti();
    impostaGruppoProgetti(true, true);
  }
  if (qui) conversazioneAttivaId = conv.id;
  renderizzaConversazioni();
  return conv.id;
}
// Una chat che nasce insieme al suo primo messaggio (la sessione di Jack Code, jackcode.js): il messaggio parte subito e
// l'invio la aspetta. prepara: crea quello che le serve e da' l'id del suo progetto (o lancia un errore col motivo);
// seNo: cosa rimettere a posto se non nasce.
function nasceChat(prepara, seNo) {
  const seq = ++aperturaSeq;
  conversazioneAttivaId = null;
  numMessaggi = 0;
  const mia = { dove: "", obbligata: true, attesa: true };
  chatNascente = mia;
  mia.arrivo = (async () => {
    let nata = null;
    try {
      const progetto = await prepara();
      const r = await api("/api/conversations", { json: { project_id: progetto } });
      if (!r.ok) throw new Error(await erroreDa(r));
      nata = accogliChat(await r.json(), progetto, false, seq === aperturaSeq && conversazioneAttivaId === null);
    } catch (e) {
      mia.perche = e.message;
    }
    if (chatNascente === mia) chatNascente = null;
    if (!nata && seq === aperturaSeq) seNo?.();
    return nata;
  })();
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

// Quant'e' grande ogni foto gia' vista su questo dispositivo: riaprendo la chat ha subito il suo posto. Prima, mentre le
// foto arrivavano, i messaggi saltavano.
const misureFoto = (() => {
  try { return new Map(JSON.parse(localStorage.getItem("jack-misure-foto") || "[]")); } catch { return new Map(); }
})();
function daiPosto(img, misura) {
  if (!misura?.[0] || !misura[1]) return;
  img.style.setProperty("--l", misura[0]);
  img.style.setProperty("--a", misura[1]);
  img.classList.add("misurata");
}
function ricordaMisura(img) {
  const url = img.getAttribute("src") || "";
  if (!url.startsWith("/media/") || !img.naturalWidth || misureFoto.has(url)) return;
  misureFoto.set(url, [img.naturalWidth, img.naturalHeight]);
  conCalma(() => { try { localStorage.setItem("jack-misure-foto", JSON.stringify([...misureFoto].slice(-300))); } catch { /* memoria piena */ } });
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
      daiPosto(img, misureFoto.get(url));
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
// per scaricarlo o aprirlo in una scheda a parte, come nelle altre app di chat.
function apriOverlayMedia(nome, url, tipo) {
  overlayMediaNome.textContent = /^(media|immagine|foto|image|video)$/i.test(nome || "") ? "" : nome || ""; // un nome generico non dice niente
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
  // Stesso formato con ogni modello AI (normalizzaFormato in markdown.js), anche per le risposte gia' salvate.
  if (markdown && window.renderizzaMarkdown) p.appendChild(window.renderizzaMarkdown(window.normalizzaFormato ? window.normalizzaFormato(testo) : testo));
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

// Le date si scrivono con un formato preparato una volta sola: farlo da capo per ogni messaggio (toLocaleString) era un
// quarto di tutto il tempo che serviva per aprire una chat.
const formatiData = new Map();
function scriviData(d, nome, opzioni) {
  let f = formatiData.get(nome);
  if (!f) formatiData.set(nome, f = new Intl.DateTimeFormat(window.LOCALE_APP || "it-IT", opzioni));
  return f.format(d);
}

// L'ora di un messaggio, con la data completa nell'etichetta che compare passandoci sopra.
function creaOra(d, classe) {
  const t = document.createElement("time");
  t.className = classe;
  if (!d || Number.isNaN(d.getTime())) return t;
  t.textContent = oraMessaggio(d);
  t.dateTime = d.toISOString();
  t.dataset.tip = scriviData(d, "tutta", { weekday: "long", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
  return t;
}

// Nota che il server aggiunge al testo salvato quando l'utente ha premuto Stop a metà
// risposta (app/main.py, _salva_interrotta): va riconosciuta e tolta dal testo mostrato,
// per offrire al suo posto un vero pulsante "Riprendi" invece della nota scritta.
const MARCATORE_INTERROTTA = "\n\n_(risposta interrotta)_";

function creaBloccoFonti(fonti) {
  const cont = document.createElement("div");
  cont.className = "blocco-fonti";
  const etichetta = document.createElement("span");
  etichetta.className = "blocco-fonti-etichetta";
  etichetta.textContent = traduciFrase(fonti.length === 1 ? "Fonte:" : "Fonti:");
  const riga = document.createElement("div");
  riga.className = "blocco-fonti-riga";
  cont.append(etichetta, riga);
  fonti.forEach((f) => {
    const a = document.createElement("a");
    a.href = f.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.className = "blocco-fonti-link";
    let sito = "";
    try { sito = new URL(f.url).hostname.replace(/^www\./, ""); } catch { /* indirizzo strano: resta il titolo */ }
    const nome = document.createElement("b");
    nome.textContent = sito || f.titolo || f.url;
    a.appendChild(nome);
    if (sito && f.titolo && f.titolo !== f.url) {
      const titolo = document.createElement("span");
      titolo.textContent = f.titolo;
      a.title = f.titolo;
      a.appendChild(titolo);
    }
    riga.appendChild(a);
  });
  return cont;
}

// Ricevute: una riga per ogni azione vera (mail mandata, promemoria salvato, messaggio visto nella chat). Le scrive
// il server dopo aver controllato, mai il modello: ✓ controllata, ⚠ fatta ma non ricontrollata.
function creaBloccoRicevute(ricevute) {
  const cont = document.createElement("div");
  cont.className = "blocco-ricevute";
  ricevute.forEach((r) => {
    if (!r || !r.testo) return;
    const riga = document.createElement("div");
    riga.className = "ricevuta" + (r.visto ? "" : " da-controllare");
    const segno = document.createElement("span");
    segno.className = "ricevuta-segno";
    segno.setAttribute("aria-hidden", "true");
    segno.textContent = r.visto ? "✓" : "!";
    const testo = document.createElement("span");
    testo.className = "ricevuta-testo";
    testo.textContent = r.testo;
    riga.title = r.visto ? "Controllato da Jack" : "Fatto, ma non ricontrollato";
    riga.append(segno, testo);
    cont.appendChild(riga);
  });
  return cont;
}

// Avvisi di servizio (crediti quasi finiti, chat lunga): una riga sotto la risposta, non salvata nella chat.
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
    b.textContent = a.tipo === "pagamenti" ? "Vedi il piano" : "Vedi il tuo uso"; // ricarica automatica, rinnovo non pagato
    b.onclick = () => window.apriImpostazioni && window.apriImpostazioni("abbonamento");
  }
  div.append(" ", b);
}

// tempi e secondi: quanto e' durato ogni passaggio e tutto il ragionamento (solo nelle risposte dal 22/12/2026).
// viva: la risposta che Jack ha appena finito di scrivere a schermo: diventa lei il messaggio, senza rifare niente.
// posto: una riga gia' a schermo da sostituire (la risposta fermata, quando il server ne ha salvata qualche parola in piu').
function aggiungiMessaggio(ruolo, testo, indice, passi, fonti, quando, ai, ricevute, { tempi, secondi, viva, posto } = {}) {
  const tipo = ruolo === "user" ? "utente" : ruolo === "assistant" ? "jack" : "errore";
  const riga = viva?.riga || document.createElement("div");
  // I messaggi di una chat che si apre sono «fermi»: solo quelli nuovi entrano con la loro animazione.
  if (!viva) riga.className = "riga " + tipo + (bloccoMessaggi || posto ? " ferma" : "");
  if (indice !== undefined) riga.dataset.indice = String(indice);
  const div = viva?.div || document.createElement("div");
  div.className = "msg";
  if (viva) div.style.minHeight = "";
  if (ruolo === "assistant" && passi?.length && !div.querySelector(":scope > .ragiona")) div.prepend(creaTracciaRagionamento(passi, tempi, secondi));
  let testoMostrato = testo || "";
  // Avvisi ed errori di Jack (non i messaggi veri): qui dentro la traduzione automatica dello schermo non arriva.
  if (tipo === "errore") testoMostrato = traduciFrase(testoMostrato);
  const interrotta = ruolo === "assistant" && testoMostrato.endsWith(MARCATORE_INTERROTTA);
  if (interrotta) testoMostrato = testoMostrato.slice(0, -MARCATORE_INTERROTTA.length);
  if (!viva || !testoDefinitivo(viva, testoMostrato)) {
    viva?.corpo?.remove();
    aggiungiContenutoTesto(div, testoMostrato, ruolo === "assistant");
  }
  if (ruolo === "user") {
    // Le mie foto stanno senza bolla attorno, affiancate se sono piu' d'una (stile-chat.css).
    const foto = [...div.children].filter((x) => x.matches("img.media-generato")).length;
    if (foto || [...div.children].some((x) => x.matches(".video-wrap"))) div.classList.add("con-foto");
    if (foto >= 2) div.classList.add("due-foto");
    if (foto >= 4) div.classList.add("quattro-foto");
  }
  // Le cose da chiedere dopo proposte da Jack (interattivi.js le mostra sotto finche' e' l'ultima risposta), e il
  // testo da copiare senza i blocchi dei pulsanti.
  if (ruolo === "assistant" && !interrotta && window.proposteDi) riga._proposte = window.proposteDi(testoMostrato);
  const daCopiare = ruolo === "assistant" && window.testoSenzaBlocchiJack ? window.testoSenzaBlocchiJack(testoMostrato) : testoMostrato;
  if (ruolo === "assistant" && Array.isArray(ricevute) && ricevute.length) div.appendChild(creaBloccoRicevute(ricevute));
  // I pulsanti prendono il posto dell'atomo che girava sotto il testo: c'era gia' lo spazio, non si sposta niente.
  viva?.posto?.remove();
  if (ruolo === "assistant" && testoMostrato.trim()) {
    const azioni = document.createElement("div");
    azioni.className = "azioni-risposta" + (viva ? " appena-finita" : "");
    const copia = creaPulsanteAzione(IC.copia, "Copia", async () => {
      await window.copiaNegliAppunti(daCopiare);
      segnaCopiato(copia);
    });
    copia.classList.add("btn-copia-risposta");
    azioni.appendChild(copia);
    azioni.appendChild(creaPulsanteAzione(IC.seleziona, "Seleziona testo", () => apriSelezioneTesto(daCopiare)));
    // Risposta lunga (un documento, una lettera, un tema): si apre nella lavagna per lavorarci (static/lavagna.js).
    if (daCopiare.length >= 600 && !daCopiare.includes("](/media/")) {
      azioni.appendChild(creaPulsanteAzione(IC_LAVAGNA, "Apri nella lavagna",
        () => window.apriLavagna?.({ testo: daCopiare.replace(MARCATORE_INTERROTTA, "").trim() })));
    }
    const altaVoce = creaPulsanteAzione(IC.voce, "Leggi ad alta voce", (e) => parlaTesto(testoMostrato, e.currentTarget));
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
  if (!viva) riga.appendChild(div);
  if (ruolo === "user") riga.appendChild(creaBarraMessaggio(riga));
  if (posto) posto.replaceWith(riga);
  else if (bloccoMessaggi) bloccoMessaggi.appendChild(riga);
  else if (!viva) {
    messaggiEl.appendChild(riga);
    Fondo.accompagna(); // resta in fondo solo chi c'era: se stavi rileggendo piu' su non ti sposta
  }
  return div;
}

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
    Fondo.qui();
  });
  return altri;
}

function disegnaMessaggiInBlocco(messaggi, tutti = false, primo = 0) {
  bloccoMessaggi = document.createDocumentFragment();
  const da = tutti ? 0 : Math.max(0, messaggi.length - MESSAGGI_VISIBILI);
  if (da > 0) bloccoMessaggi.appendChild(pulsantePrecedenti(messaggi, da, primo));
  try {
    messaggi.forEach((m, i) => { if (i >= da) aggiungiMessaggio(m.role, m.content, primo + i, m.extra?.passi, m.extra?.fonti, m.created_at, m.extra?.ai, m.extra?.ricevute, { tempi: m.extra?.tempi, secondi: m.extra?.pensato }); });
  } finally {
    const blocco = bloccoMessaggi;
    bloccoMessaggi = null;
    messaggiEl.appendChild(blocco);
    Fondo.salta();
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

// Toglie dallo schermo questa riga e tutte quelle dopo. Le restituisce: se la riscrittura non parte, tornano.
function rimuoviRigheDa(riga) {
  const tolte = [];
  let r = riga;
  while (r) {
    const prossima = r.nextElementSibling;
    r.remove();
    tolte.push(r);
    r = prossima;
  }
  return tolte;
}

// Un tasto toccato mentre Jack risponde non fa niente: almeno lo si dice (prima sembrava rotto).
const aspettaJack = () => { mostraAvvisoBreve("Aspetta che Jack finisca di rispondere (o fermalo col quadratino)."); return true; };

async function rigeneraRisposta(rigaUtente) {
  if (inviandoOra) return aspettaJack();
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
  // Senza rete non si comincia nemmeno: il messaggio e le risposte sotto restano dove sono (prima sparivano
  // dallo schermo e la riscrittura non partiva).
  if (navigator.onLine === false) {
    avviso("Connessione assente: riprova tra poco.");
    return;
  }
  let files = [];
  try {
    files = await fileDegliAllegati(allegati);
  } catch {
    // Frase intera (e gia' tradotta): prima in coda finiva il testo dell'errore del browser, in inglese.
    mostraAvvisoBreve("Non riesco a caricare gli allegati: riprova.");
    return;
  }
  if (!testo.trim() && !files.length) return;
  // Mentre si riprendevano gli allegati e' partito un altro messaggio: questo non gli passa sopra.
  if (inviandoOra || !riga.isConnected) return;
  const indice = Number(riga.dataset.indice);
  const comEra = riga.dataset.testo || "";
  // La risposta vecchia sfuma, i messaggi scivolano al posto nuovo (l'invio lo fa partire quando ha messo i suoi).
  const scivola = segnaPosti();
  const vecchia = riga.nextElementSibling;
  const dove = vecchia?.getBoundingClientRect();
  const tolte = rimuoviRigheDa(riga);
  tolte.scivola = () => { scivola(vecchia ? 90 : 0); if (vecchia) sfumaVia(vecchia, dove); };
  // Si aspetta la fine dell'invio: chi ha chiamato (la casella di modifica) sa cosi' se la riga e' tornata.
  return inviaMessaggio(testo.trim(), files, indice, comEra.trim(), tolte);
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
  const ora = scriviData(d, "ora", { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === oggi.toDateString()) return ora;
  const anno = d.getFullYear() !== oggi.getFullYear();
  const giorno = scriviData(d, anno ? "giorno-anno" : "giorno", { day: "numeric", month: "short", ...(anno ? { year: "numeric" } : {}) });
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
  if (modificabile) tasto("Modifica", IC.matita, () => { if (inviandoOra) aspettaJack(); else avviaModificaMessaggio(riga); });
  // Copia lascia la barra aperta per far vedere la spunta.
  tasto("Copia", IC.copia, (b) => window.copiaNegliAppunti(riga.dataset.testo ?? riga._testoCompleto).then(() => segnaCopiato(b)), true);
  if (modificabile) tasto("Reinvia", IC.rigenera, () => { if (inviandoOra) aspettaJack(); else rimandaMessaggio(riga, riga.dataset.testo, riga._allegati || []); });
  return barra;
}

// Pulsante "Riprendi" su una risposta che era stata fermata a metà (Stop): invece di
// ricominciare da capo, chiede a Jack di proseguire esattamente da dove si era fermato.
function riprendiRisposta() {
  if (inviandoOra) return aspettaJack();
  // La frase compare nella chat come un tuo messaggio: va nella lingua in cui usi Jack, non sempre in italiano.
  inviaMessaggio(traduciFrase("Continua la tua risposta precedente esattamente da dove ti sei interrotto, senza ripetere quello che hai già scritto."), null);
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
      togli.setAttribute("aria-label", `Togli ${a.nome}`);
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
    await rimandaMessaggio(riga, testo, lista);
    // La riga e' ancora (o di nuovo) a schermo: il messaggio non e' partito, per esempio senza rete. La casella di
    // modifica resta com'era, col tasto di nuovo attivo; le anteprime si liberano solo quando non servono piu'.
    if (riga.isConnected) { invia.textContent = "Invia"; aggiornaStatoInvia(); }
    else anteprime.forEach((u) => URL.revokeObjectURL(u));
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
// Il tasto toccato resta acceso finche' Jack legge e pulsa mentre l'audio si prepara: prima non cambiava aspetto,
// sembrava non aver sentito il tocco e si toccava di nuovo (cosa che ferma la lettura).
let letturaInCorso = null; // { controllo, audio, url, tasto }
function fermaLettura() {
  const l = letturaInCorso;
  letturaInCorso = null;
  if (!l) return false;
  l.tasto?.classList.remove("in-lettura", "in-carico");
  l.controllo.abort();
  if (l.audio) { l.audio.onended = l.audio.onerror = null; l.audio.pause(); }
  if (l.url) URL.revokeObjectURL(l.url);
  return true;
}
// «Leggi ad alta voce» con la voce di riserva (il server lo dice con X-Jack-Voce): lo si dice una volta sola.
let riservaAvvisata = false;
async function parlaTesto(testo, tasto) {
  if (fermaLettura()) return;
  // Non leggere ad alta voce i marker dei media generati.
  const pulito = window.markdownInTesto((testo || "").replace(RE_MEDIA, "")).trim();
  if (!pulito) return;
  // Oltre i 6000 caratteri si legge solo la prima parte: lo si dice, invece di fermarsi a meta' senza spiegare.
  if (pulito.length > 6000) avviso("Il testo è molto lungo: leggo solo la prima parte.");
  const l = { controllo: new AbortController(), audio: null, url: "", tasto };
  letturaInCorso = l;
  tasto?.classList.add("in-lettura", "in-carico");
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
    if (r.headers.get("X-Jack-Voce") === "riserva" && !riservaAvvisata) {
      riservaAvvisata = true;
      avviso("In questo momento Jack parla con una voce di riserva: la tua voce torna appena possibile.", 7000);
    }
    const blob = await r.blob();
    if (letturaInCorso !== l) return;
    l.url = URL.createObjectURL(blob);
    l.audio = new Audio(l.url);
    l.audio.onended = l.audio.onerror = () => { if (letturaInCorso === l) fermaLettura(); };
    await l.audio.play();
    if (letturaInCorso === l) tasto?.classList.remove("in-carico");
  } catch (e) {
    if (letturaInCorso !== l) return; // fermata a mano
    fermaLettura();
    avviso((e?.dalServer && e.message) || "Non riesco a leggerlo ad alta voce adesso: riprova tra poco.");
  }
}
