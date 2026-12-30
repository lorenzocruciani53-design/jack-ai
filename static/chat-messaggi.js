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
  if (!conv || conv.protetta || conv.temporanea || modoProtetto) return; // le temporanee stanno per conto loro (temporanee.js)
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
  // Via tutto quello che e' di chi esce: chat, lavagne, saluti, sveglie del telefono, pagine tenute pronte. Restano le
  // preferenze del dispositivo (static/pulizia.js). La pagina di accesso, che si apre subito dopo, lo rifa'.
  window.pulisciDispositivo?.();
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

// insieme: un cambiamento arrivato in diretta. Con piu' chat aperte arriva a tutti i riquadri, e la domanda al server e' una sola.
async function caricaElencoConversazioni(insieme = false) {
  let dati;
  try {
    if (insieme && riquadri()) dati = await riquadri().unaVolta("/api/conversations");
    else {
      const r = await fetch("/api/conversations");
      dati = r.ok ? await r.json() : null;
    }
  } catch {
    // Senza rete resta l'elenco che c'e' gia' (quello salvato sul dispositivo).
    return;
  }
  if (!dati) return;
  await window.JackTemporanee?.pronte;
  const prima = conversazioni;
  applicaElenco(dati);
  if (RIQUADRO) return;
  salvaElencoInCache(dati);
  sparite(prima);
}

// Cancellate altrove (dal telefono, a parole, in un'altra finestra): si chiudono anche le loro pagine aperte nel Browser di Jack Code. Un elenco chiesto un
// attimo prima puo' non avere ancora la sessione appena nata: prima di chiudere si domanda al server se c'e'.
async function sparite(prima) {
  const ci = new Set(conversazioni.map((c) => c.id)), via = prima.filter((c) => !ci.has(c.id));
  if (!via.length) return;
  const aperte = (await alProgramma({ fai: "aperte" }))?.chat || [];
  for (const { id } of via) if (aperte.includes(id) && (await fetch(`/api/conversations/${id}/messages`).catch(() => null))?.status === 404) chatVia([id]);
}

function applicaElenco(dati) {
  conversazioni = [...(window.JackTemporanee?.elenco() || []), ...(dati.conversations || [])];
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
    if (!RIQUADRO) fetch("/api/pin/blocca", { method: "POST" }).catch(() => {}); // da un riquadro no: l'area protetta puo' essere aperta nella pagina
  }
  aggiornaPiede();
}

// Ricarica l'elenco; se la chat aperta nel frattempo è tornata protetta, la chiude.
async function ricaricaElenco(insieme = false) {
  await caricaElencoConversazioni(insieme);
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
  const buona = (c) => !c.nascosta && !c.archived && !chatDiCodice(c) && !chatAltrove(c.id);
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
  // Piu' chat aperte: si apre in quella che stai usando (o ti ci porta, se e' gia' aperta).
  if (riquadri()?.guida({ ...conv, app: chatDiCodice(conv) ? "code" : "chat" })) return;
  await apriConversazione(conv.id);
}
// «Nuova chat» e i «+» del menu: anche loro nel riquadro che stai usando.
function nuovaDaMenu(projectId) {
  if (!window.JackFinestre?.nuovaQui(projectId)) return nuovaConversazione(projectId);
}

// Quando si lascia una chat rimasta vuota (nessun messaggio) la si scarta, così l'elenco
// non si riempie di "Nuova chat" inutili.
let chatDaContare = null; // la chat aperta di cui non si sa ancora quanti messaggi ha: stanno arrivando
async function scartaVuotaAttiva(dopoId) {
  const id = conversazioneAttivaId;
  // (toccando in fretta una chat dopo l'altra, quella che stava ancora arrivando sembrava vuota e spariva dal menu)
  if (!id || id === dopoId || numMessaggi !== 0 || inviandoOra || id === chatDaContare) return;
  const conv = conversazioni.find((c) => c.id === id);
  if (!conv || chatUsata(conv)) return;
  conversazioni = conversazioni.filter((c) => c.id !== id);
  conversazioneAttivaId = null;
  window.JACK_CHAT_SCARTATA = id; // le pagine aperte li' tornano alla schermata iniziale di Jack Code (pannello-browser.js)
  try {
    // Il server elimina solo se e' davvero vuota e Jack non ci sta lavorando.
    await fetch(`/api/conversations/${id}?solo_vuota=1`, { method: "DELETE" });
  } catch {
    /* se non riesce resta una chat vuota: nessun danno */
  }
}

// Una sessione di Jack Code dove hai salvato un file o acceso un programma non e' vuota, anche se a Jack non hai scritto niente: resta nel
// menu, col nome che le da' il server («usata»). manda: la richiesta. Il segno si mette prima della risposta: intanto puoi aprirne un'altra.
async function usaSessione(chat, manda) {
  const c = conversazioni.find((x) => x.id === chat && !x.usata);
  if (!c || (chat === conversazioneAttivaId && numMessaggi)) return manda();
  c.usata = true;
  const r = await manda(), nome = r.ok && (await r.clone().json().catch(() => ({}))).usata;
  if (!nome && !(r.ok && c.temporanea)) { c.usata = false; return r; }
  if (c.temporanea) window.JackTemporanee.usata(chat);
  Object.assign(conversazioni.find((x) => x.id === chat) || c, { usata: true, ...(nome ? { title: nome } : {}) }); // l'elenco puo' essere stato riletto
  renderizzaConversazioni();
  return r;
}

// La chat non si e' potuta caricare (rete assente): un messaggio chiaro e il tasto «Riprova».
function mostraRiprovaCaricamento(el, riprova) {
  el.classList.remove("sagoma");
  el.classList.add("non-riuscito");
  el.removeAttribute("aria-label");
  el.replaceChildren(window.JackLimite.scheda(segno("rete"), "", "Non riesco a caricare questa chat: controlla la connessione.",
    window.JackLimite.tasto("Riprova", (b) => { inCorso(b); riprova(); })));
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
    if (!inviandoOra) aggiornaPulsantiRigenera(); // con una risposta in arrivo finirebbe sopra al testo: lo mette lei, finita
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
  window.JackFinestre?.segna();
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
  if (!stessaChat) fermaLettura(); // la lettura ad alta voce resta con la sua chat
  // Si cambia chat mentre Jack risponde in un'altra: quella risposta continua sul server
  // e si rivede tornando li', ma non deve finire in questa.
  if (inviandoOra && convId !== conversazioneAttivaId) lasciaInvioInCorso?.();
  window.StatoChat?.vista(convId); // aperta: il segno «ha finito» se ne va
  const scelta = conversazioni.find((c) => c.id === convId);
  // Una sessione di Jack Code si apre nella sua app, una chat normale nella chat.
  if (scelta && chatDiCodice(scelta) !== APP_CODE) {
    const altra = APP_CODE ? "/chat" : "/code", quale = `c=${encodeURIComponent(convId)}`;
    if (document.documentElement.classList.contains("finestra")) location.replace(`${altra}?finestra=1&${quale}`); // in un riquadro cambia solo lui
    else location.href = `${altra}?${quale}`;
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
    window.JackFianco?.passata(convId); // avanti e indietro fra le stesse chat: propone di affiancarle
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
  window.JackTemporanee?.ridisegnata(convId); // una parentesi privata: sopra, la chat in cui sta
  aggiornaPulsantiRigenera();
  if (Fondo.segue()) Fondo.salta(); // sotto una risposta fermata prima di scrivere, «Rigenera» e' una riga in piu': non deve restare nascosta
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
  riprendiNonPartiti(convId); // un messaggio scritto qui e mai arrivato (chat-invio.js)
  risvegliaJack(convId);
}

// projectId: se presente la chat nasce dentro quel progetto.
async function nuovaConversazione(projectId) {
  mosseChat++;
  fermaLettura();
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
  // Una chat nuova che si sta gia' creando nello stesso posto: basta quella, se e' ancora quella che hai davanti (con la rete lenta, passato
  // intanto a una chat temporanea, «Nuova chat» non faceva niente: 27/12/2026).
  if (chatNascente && !conversazioneAttivaId && chatNascente.dove === `${progetto}|${protetta}`) {
    if (isMobile()) chiudiSidebar();
    inputEl.focus();
    return chatNascente.arrivo;
  }
  // Se la chat aperta è ancora vuota (e nel posto giusto) si riusa, senza riempire l'elenco di chat vuote.
  if (attiva && !attiva.temporanea && !chatUsata(attiva) && numMessaggi === 0 && chatDaContare !== attiva.id && (attiva.project_id || null) === progetto && !!attiva.protetta === protetta) {
    if (isMobile()) chiudiSidebar();
    inputEl.focus();
    return;
  }
  // In un riquadro la chat nasce col primo messaggio: aprirne una e chiuderla senza scrivere non lascia niente nell'elenco.
  const senzaCrearla = RIQUADRO && !progetto && !protetta;
  if (senzaCrearla && !conversazioneAttivaId && numMessaggi === 0 && !inviandoOra) {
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
  if (senzaCrearla) {
    renderizzaConversazioni();
    await cambiaMessaggi(() => {});
    if (seq === aperturaSeq) inputEl.focus();
    return;
  }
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
// Una chat appena creata sul server entra nell'elenco. qui: e' quella che hai davanti. JACK_CHAT_NATA: il pannello di Jack Code le
// passa le schede aperte prima che nascesse (pannello-browser.js).
function accogliChat(conv, progetto, protetta, qui) {
  conversazioni.unshift({ ...conv, project_id: progetto, pinned: false, locked: !!conv.locked, protetta, nascosta: false });
  if (progetto) {
    progettiAperti.add(progetto);
    salvaProgettiAperti();
    impostaGruppoProgetti(true, true);
  }
  if (qui) conversazioneAttivaId = window.JACK_CHAT_NATA = conv.id;
  renderizzaConversazioni();
  return conv.id;
}
// Una chat che nasce insieme al suo primo messaggio (la sessione di Jack Code, jackcode.js): il messaggio parte subito e
// l'invio la aspetta. prepara: crea quello che le serve e da' l'id del suo progetto (o lancia un errore col motivo);
// seNo: cosa rimettere a posto se non nasce.
// temporanea: la chat nasce qui, sul dispositivo (temporanee.js), e non sul server.
function nasceChat(prepara, seNo, temporanea = false) {
  const seq = ++aperturaSeq;
  conversazioneAttivaId = null;
  numMessaggi = 0;
  const mia = { dove: "", obbligata: true, attesa: true, temporanea };
  chatNascente = mia;
  mia.arrivo = (async () => {
    let nata = null;
    try {
      const progetto = await prepara();
      if (temporanea) {
        nata = window.JackTemporanee.nasce({ progetto }).id;
        if (seq === aperturaSeq && conversazioneAttivaId === null) conversazioneAttivaId = window.JACK_CHAT_NATA = nata;
        renderizzaConversazioni();
      } else {
        const r = await api("/api/conversations", { json: { project_id: progetto } });
        if (!r.ok) throw new Error(await erroreDa(r));
        nata = accogliChat(await r.json(), progetto, false, seq === aperturaSeq && conversazioneAttivaId === null);
      }
    } catch (e) {
      mia.perche = e.message;
    }
    if (chatNascente === mia) chatNascente = null;
    if (!nata && seq === aperturaSeq) seNo?.();
    return nata;
  })();
}
btnNuovaChat.addEventListener("click", () => nuovaDaMenu());
btnNuovaChatHeader.addEventListener("click", () => nuovaConversazione());

// --- Messaggi ---

// Marker dei media generati da Jack o caricati dall'utente: ![nome](/media/<id>.<ext>).
// Accetta anche un blob: locale (object URL), usato SOLO per l'anteprima immediata di un
// allegato appena scelto, prima ancora che il server risponda e lo salvi per davvero.
// Il testo tra [] (nome) e' usato come etichetta per gli allegati che non sono immagini
// (audio, documenti) e come alt per le immagini; per i media generati da Jack e' vuoto.
const RE_MEDIA = /!\[([^\]]*)\]\((\/media\/[A-Za-z0-9._-]+|blob:[^\s)]+)\)/g;
const ESTENSIONI_VIDEO = ["mp4", "webm", "mov"];
// Tutti gli audio che il server accetta: opus, oga, aac, flac e amr prima si vedevano come documenti.
const ESTENSIONI_AUDIO = ["mp3", "wav", "ogg", "oga", "opus", "m4a", "aac", "flac", "weba", "amr"];
const ESTENSIONI_IMMAGINE = ["jpg", "jpeg", "png", "webp", "gif"];

// Un file gia' salvato (/media/) si riconosce dall'estensione dell'indirizzo: la sceglie il server dal tipo vero del
// file, mentre il nome puo' non averla o dirne un'altra (un audio chiamato «.webm» si vedeva come un video).
// Un blob: locale non ha un'estensione leggibile nell'URL: si usa quella del nome del file
// originale (messo tra [] nel marker), se c'e'.
function estensioneDi(nome, url) {
  const daUrl = (url || "").startsWith("/media/") ? (/\.([a-z0-9]{1,5})(?:\?|$)/i.exec(url)?.[1] || "").toLowerCase() : "";
  if (daUrl && daUrl !== "bin") return daUrl;
  const daNome = (nome || "").split(".").pop().toLowerCase();
  if (daNome && daNome.length <= 4 && daNome !== (nome || "").toLowerCase()) return daNome;
  return (url || "").split(".").pop().toLowerCase().split("?")[0];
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

// --- Audio nei messaggi ---
// Un vocale (registrato tenendo premuto il microfono: «Vocale 7s.weba», «Vocale 1m05s.m4a») ha la sua bolla: tasto,
// 28 barrette con la forma della voce e la durata. Gli altri audio tengono il lettore del browser. Nessuno dei due
// scarica niente finche' non lo fai partire (preload="none"): una chat piena di audio si apre leggera.
const RE_VOCALE = /^Vocale \d/;
const BARRE_VOCALE = 28;
const IC_VOCALE_SUONA = '<svg viewBox="0 0 24 24" class="icona suona" aria-hidden="true"><path d="M8 5.7v12.6a.9.9 0 0 0 1.4.8l9.8-6.3a.9.9 0 0 0 0-1.6L9.4 4.9a.9.9 0 0 0-1.4.8z" fill="currentColor" stroke="none"/></svg>';
const IC_VOCALE_PAUSA = '<svg viewBox="0 0 24 24" class="icona pausa" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1.2" fill="currentColor" stroke="none"/><rect x="13.5" y="5" width="4" height="14" rx="1.2" fill="currentColor" stroke="none"/></svg>';
function secondiVocale(nome) {
  const m = /^Vocale (?:(\d+)m)?(\d+)s/.exec(nome || "");
  return m ? (Number(m[1]) || 0) * 60 + (Number(m[2]) || 0) : 0;
}
function minutiESecondi(s) {
  s = Math.max(0, Math.floor(s || 0));
  return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
}
// La forma dei vocali gia' ascoltati su questo dispositivo (28 cifre da 0 a 9 per indirizzo): riaprendo la chat le
// barrette sono subito quelle vere. Quella dei vocali appena registrati la passa chat-invio.js (JackLivelliVocali).
const formeVocali = (() => {
  try { return new Map(JSON.parse(localStorage.getItem("jack-forme-vocali") || "[]")); } catch { return new Map(); }
})();
const formeAppena = new Map(); // indirizzo blob: di un vocale appena mandato → la sua forma (solo in questa sessione)
function ricordaForma(url, livelli) {
  if (!url.startsWith("/media/") || formeVocali.has(url)) return;
  formeVocali.set(url, livelli.map((v) => Math.round(Math.max(0, Math.min(1, v)) * 9)).join(""));
  conCalma(() => { try { localStorage.setItem("jack-forme-vocali", JSON.stringify([...formeVocali].slice(-200))); } catch { /* memoria piena */ } });
}
// Le colonne di puntini: 1, 3 o 5 uno sull'altro; senza la forma tutte da uno. Due strati uguali: sopra quello «sentito», che si
// scopre da sinistra mentre il vocale suona.
function disegnaBarre(box, livelli) {
  for (const strato of box.querySelectorAll(".vocale-barre")) {
    const barre = [];
    for (let i = 0; i < BARRE_VOCALE; i++) {
      const b = document.createElement("i");
      const v = livelli ? Math.max(0, Math.min(1, Number(livelli[i]) || 0)) : -1;
      b.style.height = (v < 0 ? 4 : 4 * (1 + 2 * Math.round(v * 2))) + "px"; // 1, 3 o 5 puntini
      barre.push(b);
    }
    strato.replaceChildren(...barre);
  }
}
// Dopo il primo ascolto, quando la pagina e' libera: la forma vera dal file, ricordata per la prossima volta. Se non si
// riesce (file troppo grande, formato che il browser non decodifica) le barrette restano piatte.
function misuraForma(box, url) {
  if (box._misurata || !url.startsWith("/media/") || formeVocali.has(url) || !window.OfflineAudioContext) return;
  box._misurata = true;
  conCalma(async () => {
    try {
      const r = await fetch(url);
      if (!r.ok || Number(r.headers.get("Content-Length")) > 4 * 1024 * 1024) return;
      const dati = await r.arrayBuffer();
      if (dati.byteLength > 4 * 1024 * 1024) return;
      const suono = await new OfflineAudioContext(1, 1, 22050).decodeAudioData(dati);
      const c = suono.getChannelData(0), passo = Math.max(1, Math.floor(c.length / BARRE_VOCALE));
      const picchi = [];
      for (let i = 0; i < BARRE_VOCALE; i++) {
        let max = 0;
        for (let j = i * passo, fine = Math.min(c.length, j + passo); j < fine; j += 8) { const v = Math.abs(c[j]); if (v > max) max = v; }
        picchi.push(max);
      }
      const alto = Math.max(...picchi) || 1;
      const livelli = picchi.map((v) => Math.sqrt(v / alto));
      ricordaForma(url, livelli);
      if (box.isConnected) disegnaBarre(box, livelli);
    } catch { /* restano piatte */ }
  });
}
// Il file non si riesce ad ascoltare (indirizzo scaduto, formato che questo browser non conosce): per un /media/ si
// richiede una volta da capo (l'indirizzo firmato si rinnova), poi resta da scaricarlo.
function riprovaAudio(audio, url) {
  if (!url.startsWith("/media/") || audio._riprovato) return false;
  audio._riprovato = true;
  const voleva = !!audio._vuole;
  audio.src = url + (url.includes("?") ? "&" : "?") + "r=" + Date.now();
  if (voleva) audio.play()?.catch?.(() => {});
  return true;
}
function creaVocale(nome, url) {
  const box = document.createElement("div");
  box.className = "vocale";
  box.dataset.nome = nome;
  const tasto = document.createElement("button");
  tasto.type = "button";
  tasto.className = "vocale-tasto";
  tasto.setAttribute("aria-label", traduciFrase("Ascolta"));
  tasto.innerHTML = IC_VOCALE_SUONA + IC_VOCALE_PAUSA;
  const onda = document.createElement("span");
  onda.className = "vocale-onda";
  onda.setAttribute("aria-hidden", "true");
  const sentite = document.createElement("span");
  sentite.className = "vocale-barre sentite";
  const base = document.createElement("span");
  base.className = "vocale-barre";
  onda.append(base, sentite);
  const secondi = secondiVocale(nome);
  const durata = document.createElement("span");
  durata.className = "vocale-durata";
  durata.textContent = minutiESecondi(secondi);
  const audio = document.createElement("audio");
  audio.preload = "none";
  audio.src = url;
  box.append(tasto, onda, durata, audio);
  // La forma: quella appena registrata (la si prende una volta sola: se la bolla si ridisegna resta legata al suo
  // indirizzo blob:), o quella gia' misurata su questo dispositivo.
  let livelli = window.JackLivelliVocali?.get?.(nome);
  if (livelli) { window.JackLivelliVocali.delete(nome); if (url.startsWith("blob:")) formeAppena.set(url, livelli); }
  else livelli = formeAppena.get(url) || (formeVocali.has(url) ? [...formeVocali.get(url)].map((c) => Number(c) / 9) : null);
  disegnaBarre(box, livelli);

  // Quanto e' stato ascoltato: lo strato sopra si scopre da sinistra. Lo muove il motore delle animazioni solo mentre
  // suona (al livello leggero 4 volte al secondo); senza motore basta timeupdate.
  let togli = null, ultimo = 0, scritto = "";
  const lunghezza = () => (Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : secondi);
  const segna = () => {
    const d = lunghezza(), p = d ? Math.min(1, audio.currentTime / d) : 0;
    const v = `inset(0 ${Math.round((1 - p) * 200) / 2}% 0 0)`; // a passi di mezzo punto: si scrive solo quando cambia
    if (v !== scritto) { scritto = v; sentite.style.clipPath = v; }
  };
  const giro = (dt, ora, q) => {
    if (q === 0 && ora - ultimo < 250) return true;
    ultimo = ora;
    segna();
    return true;
  };
  const spegni = () => { togli?.(); togli = null; audio.ontimeupdate = null; };
  tasto.addEventListener("click", () => {
    if (!audio.paused) { audio.pause(); return; }
    audio._vuole = true;
    audio.play()?.catch?.((e) => { if (e?.name === "NotAllowedError") avviso("Tocca di nuovo per ascoltare."); });
  });
  audio.addEventListener("playing", () => {
    box.classList.add("suona");
    tasto.setAttribute("aria-label", traduciFrase("Pausa"));
    spegni();
    if (window.JackAnima?.aggiungi) togli = window.JackAnima.aggiungi(giro);
    else audio.ontimeupdate = segna;
    if (!livelli) misuraForma(box, url);
  });
  audio.addEventListener("pause", () => {
    box.classList.remove("suona");
    tasto.setAttribute("aria-label", traduciFrase("Ascolta"));
    spegni();
    segna();
  });
  audio.addEventListener("ended", () => { audio._vuole = false; audio.currentTime = 0; segna(); });
  audio.addEventListener("error", () => {
    spegni();
    box.classList.remove("suona");
    if (riprovaAudio(audio, url)) return;
    // Al posto del tasto: «Scarica», per sentirlo con un'altra app.
    const scarica = document.createElement("a");
    scarica.className = "vocale-scarica";
    scarica.href = url;
    scarica.download = nome || "";
    const cerchio = document.createElement("span");
    cerchio.className = "vocale-tasto";
    cerchio.innerHTML = IC.scarica;
    const etichetta = document.createElement("span");
    etichetta.textContent = traduciFrase("Scarica");
    scarica.append(cerchio, etichetta);
    tasto.replaceWith(scarica);
    onda.remove();
    box.classList.add("rotto");
  });
  return box;
}
// Gli altri audio: il lettore del browser, che non scarica niente finche' non parte. Se non si riesce ad ascoltarlo
// lo si dice, con «Scarica».
function creaAudioAllegato(nome, url) {
  const a = document.createElement("audio");
  a.preload = "none";
  a.src = url;
  a.controls = true;
  a.className = "media-generato media-audio";
  if (nome) a.dataset.nome = nome;
  a.addEventListener("play", () => { a._vuole = true; });
  a.addEventListener("error", () => {
    if (riprovaAudio(a, url)) return;
    const nota = document.createElement("div");
    nota.className = "media-sparito audio-sparito";
    if (nome) nota.dataset.nome = nome;
    const link = document.createElement("a");
    link.href = url;
    link.download = nome || "";
    link.textContent = traduciFrase("Scarica");
    nota.append(traduciFrase("Questo audio non si riesce ad ascoltare qui.") + " ", link);
    a.replaceWith(nota);
  });
  return a;
}

// La trascrizione di un vocale o di un audio appena mandato (il server la manda mentre Jack ascolta, chat-invio.js la
// passa con l'evento "jack-trascrizione"): sotto l'audio compare «Trascrizione», che apre e chiude il testo. Vale per
// questa sessione: riaprendo la chat non c'e'.
window.addEventListener("jack-trascrizione", (e) => {
  const nome = String(e.detail?.nome || ""), testo = String(e.detail?.testo || "").trim();
  if (!nome || !testo) return;
  const righe = messaggiEl.querySelectorAll(".riga.utente");
  for (let i = righe.length - 1; i >= 0; i--) {
    const audio = [...righe[i].querySelectorAll(".msg .vocale, .msg audio, .msg .audio-sparito")].find((x) => x.dataset.nome === nome && !x._trascritto);
    if (!audio) continue;
    audio._trascritto = true;
    const box = document.createElement("div");
    box.className = "trascrizione";
    const tasto = document.createElement("button");
    tasto.type = "button";
    tasto.className = "trascrizione-tasto";
    tasto.textContent = traduciFrase("Trascrizione");
    tasto.setAttribute("aria-expanded", "false");
    const corpo = document.createElement("div");
    corpo.className = "trascrizione-testo";
    corpo.hidden = true;
    corpo.textContent = testo;
    tasto.addEventListener("click", () => {
      corpo.hidden = !corpo.hidden;
      tasto.setAttribute("aria-expanded", String(!corpo.hidden));
    });
    box.append(tasto, corpo);
    audio.after(box);
    return;
  }
});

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
    const estensione = estensioneDi(nome, m[2]);
    const url = window.JackTemporanee?.indirizzo(m[2]) || m[2]; // il file di una chat temporanea sta su questo dispositivo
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
      div.appendChild(RE_VOCALE.test(nome || "") ? creaVocale(nome, url) : creaAudioAllegato(nome, url));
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

// Avvisi di servizio (chat lunga, rinnovo non pagato): una scheda sotto la risposta, non salvata nella chat.
function mostraAvvisoCrediti(a) {
  const { scheda, tasto } = window.JackLimite;
  const nuova = a.tipo === "chat_lunga";
  const riga = document.createElement("div");
  riga.className = "riga riga-nota";
  riga.append(scheda(segno(a.tipo === "pagamenti" ? "attento" : "jack"), "", a.testo, tasto(nuova ? "Nuova chat" : a.tipo === "pagamenti" ? "Vedi il piano" : "Vedi il tuo uso",
    () => (nuova ? nuovaConversazione(null) : window.apriImpostazioni?.("abbonamento")))));
  messaggiEl.appendChild(riga);
  Fondo.accompagna();
}

// tempi e secondi: quanto e' durato ogni passaggio e tutto il ragionamento (solo nelle risposte dal 22/12/2026).
// viva: la risposta che Jack ha appena finito di scrivere a schermo: diventa lei il messaggio, senza rifare niente.
// posto: una riga gia' a schermo da sostituire (la risposta fermata, quando il server ne ha salvata qualche parola in piu').
function aggiungiMessaggio(ruolo, testo, indice, passi, fonti, quando, ai, ricevute, { tempi, secondi, viva, posto } = {}) {
  const tipo = ruolo === "user" ? "utente" : "jack";
  const riga = viva?.riga || document.createElement("div");
  // I messaggi di una chat che si apre sono «fermi»: solo quelli nuovi entrano con la loro animazione.
  if (!viva) riga.className = "riga " + tipo + (bloccoMessaggi || posto ? " ferma" : "");
  if (indice !== undefined) riga.dataset.indice = String(indice);
  const div = viva?.div || document.createElement("div");
  div.className = "msg";
  if (viva) div.style.minHeight = "";
  // Jack non e' riuscito a rispondere: una scheda col motivo, e «Riprova» finche' e' l'ultima (aggiornaPulsantiRigenera).
  const nonRiuscita = ruolo === "assistant" && window.JackLimite.nonRiuscita(testo);
  if (nonRiuscita) {
    div.replaceChildren(nonRiuscita);
    if (posto) posto.replaceWith(riga);
    if (!viva) { riga.append(div); if (!posto) (bloccoMessaggi || messaggiEl).append(riga); }
    if (!bloccoMessaggi) Fondo.accompagna();
    return div;
  }
  if (ruolo === "assistant" && passiDaMostrare(passi).length && !div.querySelector(":scope > .ragiona")) div.prepend(creaTracciaRagionamento(passi, tempi, secondi));
  let testoMostrato = testo || "";
  const interrotta = ruolo === "assistant" && testoMostrato.endsWith(MARCATORE_INTERROTTA);
  if (interrotta) testoMostrato = testoMostrato.slice(0, -MARCATORE_INTERROTTA.length);
  // I messaggi dei lavori in sottofondo (lavori.py) e dei compiti programmati (main.py) cominciano con un simbolo: al suo posto il
  // segno degli avvisi.
  const simbolo = (ruolo === "assistant" ? /^(✅|⚠️|⏸|⏹|🔄) (?=\*\*Lavoro |Ho fermato il lavoro |Jack si era riavviato )/ : /^(⏰|🔔|☀️) (?=\S)/).exec(testoMostrato);
  if (simbolo) testoMostrato = testoMostrato.slice(simbolo[0].length);
  if (!viva || !testoDefinitivo(viva, testoMostrato)) {
    viva?.corpo?.remove();
    aggiungiContenutoTesto(div, testoMostrato, ruolo === "assistant");
  }
  if (simbolo) {
    const scritto = div.querySelector(".testo-msg");
    (ruolo === "user" ? scritto : scritto?.firstElementChild)?.prepend(segno(ruolo === "user" ? "sveglia" : { "✅": "fatto", "⚠️": "attento" }[simbolo[1]] || "jack"));
  }
  if (ruolo === "user") {
    // Le mie foto stanno senza bolla attorno, affiancate se sono piu' d'una (stile-chat.css).
    const foto = [...div.children].filter((x) => x.matches("img.media-generato")).length;
    if (foto || [...div.children].some((x) => x.matches(".video-wrap"))) div.classList.add("con-foto");
    if (foto >= 2) div.classList.add("due-foto");
    if (foto >= 4) div.classList.add("quattro-foto");
    // Solo audio: il vocale tiene la bolla, piu' bassa; il lettore del browser sta senza bolla attorno (prima era una
    // pillola grigia dentro la bolla colorata).
    const figli = [...div.children];
    if (figli.length && figli.every((x) => x.matches(".vocale"))) div.classList.add("solo-vocale");
    else if (figli.length && figli.every((x) => x.matches("audio"))) div.classList.add("solo-audio");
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
    // Il modulo e' in impostazioni.js, che arriva dopo la chat: si cerca al tocco.
    azioni.appendChild(creaPulsanteAzione(IC.sbagliata, "Risposta sbagliata", () => window.segnalaRisposta?.(domandaPrimaDi(riga), daCopiare)));
    const tieni = window.JackTemporanee?.pulsanteTieni(riga, testoMostrato);
    if (tieni) azioni.appendChild(tieni);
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
    const ultimo = messaggi[messaggi.length - 1]; // finito il limite: aspetta la risposta (limite.js)
    if (ultimo?.role === "user" && ultimo.extra?.attesa) bloccoMessaggi.appendChild(window.JackLimite.rigaInAttesa(conversazioneAttivaId, ultimo.extra.attesa));
  } finally {
    const blocco = bloccoMessaggi;
    bloccoMessaggi = null;
    messaggiEl.appendChild(blocco);
    Fondo.salta();
  }
}

// Il mio messaggio a cui questa risposta risponde.
function domandaPrimaDi(riga) {
  let r = riga.previousElementSibling;
  while (r && r.dataset.testo === undefined) r = r.previousElementSibling;
  return r ? r.dataset.testo : "";
}

// Il pulsante "rigenera" compare solo sull'ultima risposta di Jack.
function aggiornaPulsantiRigenera() {
  messaggiEl.querySelectorAll(".btn-rigenera").forEach((b) => b.remove());
  const righe = Array.from(messaggiEl.querySelectorAll(":scope > .riga:not(.riga-nota)"));
  const ultima = righe[righe.length - 1];
  if (!ultima || !ultima.classList.contains("jack")) return;
  const precedente = righe[righe.length - 2];
  if (!precedente || precedente.dataset.testo === undefined) return;
  const nonRiuscita = ultima.querySelector(".scheda-jack");
  if (nonRiuscita) {
    nonRiuscita.append(window.JackLimite.tasto("Riprova", () => rigeneraRisposta(precedente), "btn-rigenera"));
    if (Fondo.segue()) Fondo.salta(); // col tasto il testo va a capo e la scheda cresce: chi era in fondo ci resta
    return;
  }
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

const mostraAvvisoBreve = (testo) => avviso(testo, 3000);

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
  if (mime.startsWith("audio/") || ESTENSIONI_AUDIO.includes(est)) return "audio";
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
      chip.className = "chip-allegato" + (tipo === "documento" || tipo === "audio" ? " documento" : "");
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
        icona.innerHTML = tipo === "audio" ? IC.voce : IC_FILE;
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
    inCorso(invia);
    const testo = area.value;
    const lista = allegati.slice();
    await rimandaMessaggio(riga, testo, lista);
    // La riga e' ancora (o di nuovo) a schermo: il messaggio non e' partito, per esempio senza rete. La casella di
    // modifica resta com'era, col tasto di nuovo attivo; le anteprime si liberano solo quando non servono piu'.
    if (riga.isConnected) { inCorso(invia, false); aggiornaStatoInvia(); }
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
window.apriConversazioneJack = (id) => apriDaElenco(conversazioni.find((c) => c.id === id) || { id }); // «Jack guarda dal vivo» riapre la sua chat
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
  if (inviandoOra) {
    // In fila: partito() quando esce dalla fila e parte davvero, non adesso. Prima la conversazione a voce prendeva per
    // sua la risposta ancora in corso (quella vecchia) e la leggeva come se fosse la risposta nuova.
    const inFila = { testo, files: [], chat: conversazioneAttivaId, vocale: opzioni.vocale ? (opzioni.guida ? "guida" : "1") : false };
    codaMessaggi.push(inFila);
    aggiornaCodaMessaggio();
    if (opzioni.partito) aspettaPartenza(inFila, opzioni.partito);
    return;
  }
  opzioni.partito?.();
  prossimoVocale = opzioni.vocale ? (opzioni.guida ? "guida" : "1") : false;
  inviaMessaggio(testo, []);
};
// Alla fine di ogni invio parte il primo della fila (svuotaCodaMessaggi, subito dopo "jack-invio-finito"): partito()
// solo se e' uscito proprio lui e l'invio e' cominciato. Tolto dalla fila, o rimesso nella casella perche' hai cambiato
// chat: niente.
function aspettaPartenza(inFila, partito) {
  let giro = 0;
  const chiudi = () => { window.removeEventListener("jack-invio-finito", guarda); clearInterval(giro); };
  function guarda() {
    const primo = codaMessaggi[0] === inFila;
    setTimeout(() => {
      if (!codaMessaggi.includes(inFila)) { chiudi(); if (primo && inviandoOra) partito(); return; }
      // Ancora primo e nessun invio partito: la risposta di prima si sta riagganciando (rete caduta) e la fila
      // riparte alla fine di quella, senza "jack-invio-finito". Si guarda ogni tanto finche' non esce.
      if (primo && !inviandoOra && !giro) {
        giro = setInterval(() => { if (!codaMessaggi.includes(inFila)) { chiudi(); if (inviandoOra) partito(); } }, 300);
      }
    }, 0);
  }
  window.addEventListener("jack-invio-finito", guarda);
}

// «Leggi ad alta voce» su un messaggio: con la voce scelta (Impostazioni › Voce) e nella lingua del testo. Un secondo
// tocco ferma (se un altro audio l'aveva messa in pausa, la riprende); il tasto di un altro messaggio ferma questa
// lettura e comincia quella.
// Il testo va al server a pezzi: il primo corto (al massimo 200 caratteri, chiuso a fine frase), cosi' la voce parte
// subito; gli altri fino a 800. Il pezzo dopo si chiede quando parte quello prima: e' pronto quando serve e, se fermi
// presto, il resto non si e' speso. Prima si aspettava la voce di tutto il testo, e oltre i 4000 caratteri il server
// smetteva di leggere senza dirlo. Suona tutto dall'altoparlante unico di Jack (audio.js): una voce alla volta e, sul
// telefono, anche quando il pezzo arriva dopo il tocco.
// Il tasto toccato resta acceso finche' Jack legge e pulsa mentre l'audio si prepara: prima non cambiava aspetto,
// sembrava non aver sentito il tocco e si toccava di nuovo (cosa che ferma la lettura). Quando la voce parte, al posto
// dell'icona c'e' la Luce. Se il tasto esce dallo schermo, sopra la casella compare la pillola: Luce, tempo, pausa, stop.
const PRIMO_PEZZO = 200, ALTRI_PEZZI = 800, MEMORIA_VOCE = 8 * 1024 * 1024;
let letturaInCorso = null;
// I pezzi gia' arrivati delle ultime 3 letture (al massimo 8 MB in tutto): rileggere un messaggio appena letto non
// chiede di nuovo la stessa voce al server e non consuma di nuovo i caratteri del giorno. La voce di riserva non si
// tiene: alla prossima lettura si riprova quella scelta.
const memoriaVoce = new Map(); // testo → [blob del pezzo 0, del pezzo 1, …]
function ricordaVoce(chiave, i, blob) {
  const pezzi = memoriaVoce.get(chiave) || [];
  memoriaVoce.delete(chiave);
  memoriaVoce.set(chiave, pezzi); // la piu' recente in fondo
  pezzi[i] = blob;
  let totale = 0;
  for (const p of memoriaVoce.values()) for (const b of p) totale += b ? b.size : 0;
  for (const [k, p] of memoriaVoce) {
    if (memoriaVoce.size <= 3 && totale <= MEMORIA_VOCE) break;
    if (k === chiave) continue;
    for (const b of p) totale -= b ? b.size : 0;
    memoriaVoce.delete(k);
  }
  if (totale > MEMORIA_VOCE) pezzi[i] = undefined; // un testo da solo e' troppo: se ne tiene l'inizio
}
// La voce scelta, mandata con ogni pezzo: cosi' il server non rilegge le preferenze a ogni richiesta. Si aggiorna
// quando la cambi; finche' non la si sa, il pezzo parte senza (la sceglie il server) e intanto la si chiede, una volta.
let voceLettura = "", voceChiesta = false;
window.addEventListener("jack-voce-scelta", (e) => {
  if (!e.detail?.id) return;
  voceLettura = String(e.detail.id);
  memoriaVoce.clear(); // quella gia' scaricata parla con la voce di prima
});
function chiediVoceLettura() {
  if (voceLettura || voceChiesta) return;
  voceChiesta = true;
  fetch("/api/preferenze").then((r) => (r.ok ? r.json() : null)).then((d) => {
    const v = d?.preferenze?.voce;
    if (v && !voceLettura) voceLettura = String(v);
  }).catch(() => {});
}

// Dove chiudere un pezzo lungo al massimo max: dopo l'ultima fine di frase (anche un a capo), se no dopo l'ultima
// virgola, se no all'ultimo spazio. Il punto di un elenco («1. ») non chiude una frase. I blocchi di codice qui non ci
// sono piu': markdownInTesto li ha gia' cambiati in «(blocco di codice)».
function taglioPezzo(testo, max) {
  const finestra = testo.slice(0, max + 1); // un carattere in piu': la frase puo' finire proprio a max
  let frase = 0, pausa = 0, m;
  const fini = /[.!?…;]+["'»”’)\]]*(?=\s)|\n/g;
  while ((m = fini.exec(finestra)) && m.index + m[0].length <= max) {
    if (m[0][0] === "." && /(^|\s)\d{1,2}$/.test(finestra.slice(Math.max(0, m.index - 3), m.index))) continue;
    frase = m.index + m[0].length;
  }
  if (frase) return frase;
  const virgole = /[,:]["'»”’)\]]*(?=\s)/g;
  while ((m = virgole.exec(finestra)) && m.index + m[0].length <= max) pausa = m.index + m[0].length;
  if (pausa) return pausa;
  const spazio = finestra.lastIndexOf(" ", max);
  return spazio > 0 ? spazio : max;
}
// Il testo a pezzi, nell'ordine. Un pezzo senza lettere ne' cifre (una riga di trattini) non si manda.
function pezziDaLeggere(testo) {
  const pezzi = [];
  let resto = testo;
  while (resto) {
    const max = pezzi.length ? ALTRI_PEZZI : PRIMO_PEZZO;
    const taglio = resto.length <= max ? resto.length : taglioPezzo(resto, max);
    const pezzo = resto.slice(0, taglio).trim();
    if (/[\p{L}\p{N}]/u.test(pezzo)) pezzi.push(pezzo);
    resto = resto.slice(taglio).trim();
  }
  return pezzi;
}

// La voce di un pezzo. Un errore del server (tetto del giorno, troppe richieste) arriva con il suo messaggio, da
// mostrare cosi' com'e'.
async function voceDelPezzo(l, i) {
  const voce = l.voce || voceLettura;
  const r = await fetch("/api/voce/parla", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(voce ? { testo: l.pezzi[i], voce } : { testo: l.pezzi[i] }),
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
  if (r.headers.get("X-Jack-Voce") !== "riserva") ricordaVoce(l.chiave, i, blob); // la riserva non si tiene
  return blob;
}
// Il pezzo i: dalla memoria, o chiesto adesso (una volta sola).
function chiediPezzo(l, i) {
  if (i >= l.pezzi.length || l.arrivi[i]) return;
  const gia = memoriaVoce.get(l.chiave)?.[i];
  l.arrivi[i] = gia ? Promise.resolve(gia) : voceDelPezzo(l, i);
  l.arrivi[i].catch(() => {}); // l'errore lo vede chi aspetta quel pezzo, se la lettura arriva fin li'
}
// Un pezzo nell'altoparlante di Jack: la promessa dice come e' finito («fine», «fermato», «errore», «pausa»).
function suonaPezzo(l, blob) {
  if (window.JackAudio?.suona) return window.JackAudio.suona(blob);
  // Senza audio.js (non dovrebbe succedere): un lettore per pezzo, come prima.
  return new Promise((fatto, guasto) => {
    const url = URL.createObjectURL(blob), a = new Audio(url);
    a._chiudi = (esito) => { URL.revokeObjectURL(url); if (l.lettore === a) l.lettore = null; fatto(esito); };
    l.lettore = a;
    a.onended = () => a._chiudi("fine");
    a.onerror = () => a._chiudi("errore");
    a.play().then(() => partePezzo(l), (e) => { URL.revokeObjectURL(url); l.lettore = null; guasto(e); });
  });
}
const aspettaRipresa = (l, fuori) => new Promise((ok) => { l.ripresa = ok; l.fuori = fuori; });
// I pezzi uno dopo l'altro. Prima di ognuno: se nel frattempo sono partiti la conversazione a voce, la dettatura o un
// vocale, la lettura lascia il posto (il microfono sentirebbe la voce di Jack).
async function leggiPezzi(l) {
  for (; l.indice < l.pezzi.length; l.indice++) {
    chiediPezzo(l, l.indice);
    const blob = await l.arrivi[l.indice];
    if (letturaInCorso !== l) return;
    if (l.inPausa) { await aspettaRipresa(l, false); if (letturaInCorso !== l) return; } // pausa mentre arrivava
    if (window.JACK_VOCE_ATTIVA || formEl?.matches(".in-dettatura, .in-vocale")) return fermaLettura();
    let suono = suonaPezzo(l, blob);
    for (;;) {
      l.mio = true;
      let esito;
      try { esito = await suono; } finally { l.mio = false; }
      if (letturaInCorso !== l) return;
      if (esito === "fine") break;
      if (esito === "errore") throw new Error("");
      if (esito !== "pausa") return fermaLettura(); // fermata (da qui o da un'altra voce di Jack)
      // Messa in pausa da fuori (un vocale, un video, le cuffie, una telefonata): resta in pausa finche' non la
      // riprendi, dalla pillola o dal tasto.
      l.inPausa = true;
      aggiornaLettura(l);
      suono = (await aspettaRipresa(l, true)).suono;
      if (letturaInCorso !== l) return;
    }
    l.tempoFatto += l.durataPezzo || l.tempoPezzo;
    l.tempoPezzo = l.durataPezzo = 0;
  }
  fermaLettura(); // letta tutta
}
// La voce di un pezzo e' partita davvero: si chiede il pezzo dopo (cosi' e' pronto quando questo finisce) e si accende
// la Luce.
function partePezzo(l) {
  l.inPausa = false;
  l.partenzaOk();
  chiediPezzo(l, l.indice + 1);
  accendiLuce(l);
  aggiornaLettura(l);
}
function pausaLettura(l) {
  if (l.inPausa) return riprendiLettura(l);
  l.inPausa = true;
  if (l.mio) { if (window.JackAudio?.pausa) window.JackAudio.pausa(); else l.lettore?.pause(); }
  aggiornaLettura(l);
}
function riprendiLettura(l) {
  l.inPausa = false;
  const A = window.JackAudio, attesa = l.ripresa;
  l.ripresa = null;
  // Nel tocco: sul telefono la voce riparte solo da qui.
  if (attesa) attesa({ suono: l.fuori && A?.riprendi ? A.riprendi() : null });
  else if (l.mio) { if (A?.riprendi) A.riprendi(); else l.lettore?.play()?.catch?.(() => {}); }
  aggiornaLettura(l);
}
// Un'altra voce di Jack (la conversazione a voce, una chiamata) prende l'altoparlante: la lettura lascia il posto.
window.addEventListener("jack-audio", (e) => {
  const l = letturaInCorso, stato = e.detail?.stato;
  if (!l) return;
  if (stato === "suona") { if (l.mio) partePezzo(l); else fermaLettura(); }
  else if (stato === "pausa" && l.mio && !e.detail?.sistema && !l.inPausa) { l.inPausa = true; aggiornaLettura(l); }
});

// La Luce: tre barrette che seguono la voce di Jack (JackAudio.livello, 60 ms di ritardo dall'una all'altra), al posto
// dell'icona del tasto e nella pillola. 30 fotogrammi al secondo, 15 sui telefoni leggeri; con «riduci movimento»
// stanno ferme. Si muovono solo con transform, e solo quando il valore cambia.
const LUCE_FERMA = [0.5, 0.8, 0.6];
const SCALE_LUCE = Array.from({ length: 101 }, (_, i) => `scaleY(${i / 100})`);
function creaLuce() {
  const luce = document.createElement("span");
  luce.className = "luce";
  luce.setAttribute("aria-hidden", "true");
  for (let k = 0; k < 3; k++) luce.appendChild(document.createElement("i"));
  return luce;
}
function muoviLuce(luce, valori) {
  for (let k = 0; k < 3; k++) {
    const b = luce.children[k], s = SCALE_LUCE[Math.round(Math.max(0.25, Math.min(1, valori[k])) * 100)];
    if (b._scala !== s) { b._scala = s; b.style.transform = s; }
  }
}
function accendiLuce(l) {
  if (l.luce) return;
  l.luce = creaLuce();
  l.luceFerma = !window.JackAnima || window.JackAnima.ridotto;
  muoviLuce(l.luce, l.luceFerma ? LUCE_FERMA : [0.25, 0.25, 0.25]);
  if (l.tasto) { l.tasto.classList.add("con-luce"); l.tasto.appendChild(l.luce); }
  if (pillolaLettura?.lettura === l) muoviLuce(pillolaLettura.luce, l.luceFerma ? LUCE_FERMA : [0.25, 0.25, 0.25]);
  // Con la Luce ferma non serve un giro a ogni fotogramma: basta il tempo della pillola, quattro volte al secondo.
  if (window.JackAnima?.aggiungi && !l.luceFerma) { l.giro = giroLettura(l); l.togliGiro = window.JackAnima.aggiungi(l.giro); }
  else l.orologio = setInterval(() => contaTempo(l), 250);
}
// Un fotogramma della lettura: le barrette e, quattro volte al secondo, il tempo della pillola. Mentre
// la voce e' ferma (pausa, pezzo che arriva) il giro si addormenta: lo risveglia la voce che riparte.
function giroLettura(l) {
  const valori = [0.25, 0.25, 0.25];
  let quadro = 0, conto = 0;
  return (dt, ora, q) => {
    if (letturaInCorso !== l) return false;
    const A = window.JackAudio, suona = !l.inPausa && !!A?.inCorso?.();
    if (!suona || ora - conto >= 250) { conto = ora; contaTempo(l); }
    if (!suona || ora - quadro >= (q === 0 ? 62 : 30)) {
      quadro = ora;
      for (let k = 0; k < 3; k++) valori[k] = 0.25 + 0.75 * (suona ? A.livello?.(k * 0.06) || 0 : 0);
      muoviLuce(l.luce, valori);
      if (pillolaLettura?.visibile && pillolaLettura.lettura === l) muoviLuce(pillolaLettura.luce, valori);
    }
    return suona;
  };
}
// Il tempo della lettura: i pezzi gia' finiti piu' quanto e' andato quello che suona.
function contaTempo(l) {
  const a = l.mio ? window.JackAudio?.avanzamento?.() : null;
  if (a) { l.tempoPezzo = a.tempo || 0; if (a.durata) l.durataPezzo = a.durata; }
  if (!pillolaLettura?.visibile || pillolaLettura.lettura !== l) return;
  const t = minutiESecondi(l.tempoFatto + l.tempoPezzo);
  if (pillolaLettura.tempo.textContent !== t) pillolaLettura.tempo.textContent = t;
}
function aggiornaLettura(l) {
  l.tasto?.classList.toggle("in-pausa", !!l.inPausa);
  if (pillolaLettura?.lettura === l) {
    pillolaLettura.el.classList.toggle("in-pausa", !!l.inPausa);
    pillolaLettura.pausa.setAttribute("aria-label", traduciFrase(l.inPausa ? "Riprendi" : "Pausa"));
  }
  if (!l.inPausa && l.giro) window.JackAnima?.sveglia?.(l.giro);
}

// La pillola: sopra la casella quando il tasto della lettura e' fuori schermo. Toccandola il messaggio torna in vista.
let pillolaLettura = null;
function laPillola() {
  if (pillolaLettura) return pillolaLettura;
  const el = document.createElement("div");
  el.className = "pillola-lettura";
  el.setAttribute("role", "group");
  el.setAttribute("aria-label", traduciFrase("Leggi ad alta voce"));
  const vai = document.createElement("button");
  vai.type = "button";
  vai.className = "pillola-vai";
  vai.setAttribute("aria-label", traduciFrase("Leggi ad alta voce"));
  const luce = creaLuce();
  const tempo = document.createElement("span");
  tempo.className = "pillola-tempo";
  tempo.textContent = "0:00";
  vai.append(luce, tempo);
  const pausa = document.createElement("button");
  pausa.type = "button";
  pausa.className = "pillola-tasto pillola-pausa";
  pausa.innerHTML = IC_VOCALE_PAUSA + IC_VOCALE_SUONA;
  const chiudi = document.createElement("button");
  chiudi.type = "button";
  chiudi.className = "pillola-tasto";
  chiudi.setAttribute("aria-label", traduciFrase("Ferma"));
  chiudi.innerHTML = '<svg viewBox="0 0 24 24" class="icona" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
  el.append(vai, pausa, chiudi);
  vai.addEventListener("click", () => {
    const t = pillolaLettura.lettura?.tasto;
    if (t?.isConnected) t.scrollIntoView({ block: "nearest", behavior: senzaMoto() ? "auto" : "smooth" });
  });
  pausa.addEventListener("click", () => { if (pillolaLettura.lettura && pillolaLettura.lettura === letturaInCorso) pausaLettura(pillolaLettura.lettura); });
  chiudi.addEventListener("click", () => { if (pillolaLettura.lettura && pillolaLettura.lettura === letturaInCorso) fermaLettura(); });
  document.querySelector(".barra-inferiore")?.appendChild(el);
  pillolaLettura = { el, luce, tempo, pausa, visibile: false, lettura: null };
  return pillolaLettura;
}
function mostraPillola(l, si) {
  if (!si && !pillolaLettura) return;
  const p = laPillola();
  if (si && p.lettura !== l) {
    p.lettura = l;
    p.tempo.textContent = "0:00";
    muoviLuce(p.luce, l.luceFerma ? LUCE_FERMA : [0.25, 0.25, 0.25]);
  }
  p.visibile = !!si;
  p.el.classList.toggle("visibile", p.visibile);
  if (si) { contaTempo(l); aggiornaLettura(l); }
}
// La pillola compare quando il tasto esce dalla parte della chat che si vede (anche se la chat si ridisegna).
function osservaTasto(l) {
  if (!l.tasto || !window.IntersectionObserver) return;
  l.osserva = new IntersectionObserver((voci) => {
    if (letturaInCorso === l) mostraPillola(l, !voci[voci.length - 1].isIntersecting);
  }, { root: messaggiEl });
  l.osserva.observe(l.tasto);
  // La freccia «torna in fondo» (moto.js) sta nello stesso posto della pillola: finche' si legge, la pillola sa se c'e'
  // e le sale sopra (stile-chat.css). La si segue gia' prima che la pillola compaia, cosi' compare al posto giusto.
  const barra = document.querySelector(".barra-inferiore");
  if (!barra || !window.MutationObserver) return;
  // Si guardano solo i figli della barra (la freccia nasce la prima volta che serve) e la classe della freccia.
  let vista = null;
  const segui = () => {
    const freccia = barra.querySelector(":scope > .torna-in-fondo");
    if (freccia && freccia !== vista) { vista = freccia; l.freccia.observe(freccia, { attributes: true, attributeFilter: ["class"] }); }
    laPillola().el.classList.toggle("sopra-freccia", !!freccia?.classList.contains("visibile"));
  };
  l.freccia = new MutationObserver(segui);
  l.freccia.observe(barra, { childList: true });
  segui();
}

function fermaLettura() {
  const l = letturaInCorso;
  letturaInCorso = null;
  if (!l) return false;
  l.tasto?.classList.remove("in-lettura", "in-carico");
  l.tasto?.classList.remove("con-luce", "in-pausa");
  l.luce?.remove();
  l.controllo.abort();
  // La sua voce si ferma con lei, anche se e' in pausa (sua o messa da fuori). Quella di un altro resta.
  if (l.mio || (l.ripresa && l.fuori)) window.JackAudio?.ferma?.();
  if (l.lettore) { l.lettore.onended = l.lettore.onerror = null; l.lettore.pause(); l.lettore._chiudi("fermato"); }
  l.ripresa?.({ suono: Promise.resolve("fermato") });
  l.ripresa = null;
  l.partenzaOk();
  l.togliGiro?.();
  clearInterval(l.orologio);
  l.osserva?.disconnect();
  l.freccia?.disconnect();
  if (pillolaLettura?.lettura === l) mostraPillola(l, false);
  return true;
}
window.fermaLetturaJack = () => fermaLettura();
// «Leggi ad alta voce» con la voce di riserva (il server lo dice con X-Jack-Voce): lo si dice una volta sola.
let riservaAvvisata = false;
async function parlaTesto(testo, tasto) {
  window.JackAudio?.sblocca?.(); // nel tocco, prima di qualunque attesa: sul telefono la voce che arriva dopo suona
  const prima = letturaInCorso;
  if (prima && tasto && prima.tasto === tasto && prima.inPausa) return riprendiLettura(prima);
  // Lo stesso tasto ferma; quello di un altro messaggio ferma questa lettura e comincia la sua (prima fermava e basta).
  const stesso = !!prima && prima.tasto === tasto;
  fermaLettura();
  if (stesso) return;
  // Non leggere ad alta voce i marker dei media generati.
  const pulito = window.markdownInTesto((testo || "").replace(RE_MEDIA, "")).trim();
  if (!pulito) return;
  // Oltre i 6000 caratteri si legge solo la prima parte: lo si dice, invece di fermarsi a meta' senza spiegare.
  if (pulito.length > 6000) avviso("Il testo è molto lungo: leggo solo la prima parte.");
  const daLeggere = pulito.length > 6000 ? pulito.slice(0, taglioPezzo(pulito, 6000)).trim() : pulito;
  const pezzi = pezziDaLeggere(daLeggere);
  if (!pezzi.length) return;
  const l = {
    controllo: new AbortController(), tasto, pezzi, arrivi: [], indice: 0, chiave: daLeggere, voce: voceLettura,
    mio: false, inPausa: false, ripresa: null, fuori: false, tempoFatto: 0, tempoPezzo: 0, durataPezzo: 0,
  };
  l.partenza = new Promise((ok) => { l.partenzaOk = ok; });
  letturaInCorso = l;
  tasto?.classList.add("in-lettura", "in-carico");
  chiediVoceLettura();
  osservaTasto(l);
  try {
    const finita = leggiPezzi(l);
    await Promise.race([l.partenza, finita]); // la voce e' partita davvero (o la lettura e' gia' finita)
    if (letturaInCorso === l) tasto?.classList.remove("in-carico");
    await finita;
  } catch (e) {
    if (letturaInCorso !== l) return; // fermata a mano
    fermaLettura();
    if (e?.name === "NotAllowedError") avviso("Tocca di nuovo per ascoltare.");
    else avviso((e?.dalServer && e.message) || "Non riesco a leggerlo ad alta voce adesso: riprova tra poco.");
  }
}
