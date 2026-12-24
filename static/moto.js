// Chat: il movimento. Quello che si muove mentre usi la chat passa di qui: la chat che scorre dolce mentre Jack scrive,
// il pensiero con il tempo e i passaggi, le parole che affiorano, il passaggio da una chat all'altra.
// Tre regole, perche' resti fluido anche su un telefono modesto:
// - si muovono solo posizione e trasparenza (le fa la scheda video, anche mentre la pagina lavora);
// - la pagina si misura una volta sola per fotogramma, mai in mezzo alle modifiche;
// - niente posti vuoti: quello che deve arrivare ha gia' il suo spazio, quello che va via lo lascia con calma.
// Con «riduci movimento» del sistema, o su un dispositivo debole (aspetto.js), le cose cambiano subito e basta.
const MOVIMENTO_RIDOTTO = window.matchMedia?.("(prefers-reduced-motion: reduce)");
const senzaMoto = () => !!MOVIMENTO_RIDOTTO?.matches || document.documentElement.dataset.animazioni === "off";

// Al prossimo fotogramma. Se i fotogrammi sono fermi (scheda dietro, prove senza finestra) dopo un attimo lo stesso.
// Torna la funzione che lo annulla.
function alProssimo(f) {
  let fatto = false;
  const ferma = () => { fatto = true; cancelAnimationFrame(a); clearTimeout(b); };
  const fai = (t) => { if (fatto) return; ferma(); f(typeof t === "number" ? t : performance.now()); };
  const a = requestAnimationFrame(fai);
  const b = setTimeout(fai, 70);
  return ferma;
}

// Le cose che possono aspettare (ridisegnare il menu, pulizie): quando la pagina e' libera, mai durante un'animazione.
const conCalma = (f, entro = 1500) => (window.requestIdleCallback ? requestIdleCallback(f, { timeout: entro }) : setTimeout(f, 250));

// --- La chat resta in fondo ------------------------------------------------------------------------------------------
// Mentre Jack scrive la chat scorre in su con continuita', non a scatti di una riga. Appena la muovi tu si ferma, e
// riprende a seguire quando torni in fondo (o tocchi la freccia).
const Fondo = (() => {
  const RITARDO = 95;      // ms: in quanto tempo recupera quello che manca
  let segue = true;
  let pos = 0;             // dove siamo, con i decimali (scrollTop li perde)
  let scritta = -1;        // l'ultima posizione messa da qui: se e' diversa, l'hai mossa tu
  let prima = 0;           // quando e' stato l'ultimo fotogramma
  let annulla = null;
  let dito = false;
  const fine = () => Math.max(0, messaggiEl.scrollHeight - messaggiEl.clientHeight);
  const manca = () => fine() - messaggiEl.scrollTop;

  function metti(y) {
    messaggiEl.scrollTop = y;
    scritta = messaggiEl.scrollTop;
  }
  function ferma() {
    annulla?.();
    annulla = null;
    prima = 0;
  }
  // Subito in fondo (una chat che si apre, un messaggio mandato).
  function salta() {
    segue = true;
    ferma();
    pos = fine();
    metti(pos);
    freccia(false);
  }
  // In fondo scorrendo. Si puo' chiamare a ogni riga nuova: se sta gia' scorrendo cambia solo la meta.
  function accompagna() {
    if (!segue) guardaFreccia(); // la chat cresce mentre rileggi piu' su: la freccia dice che sotto c'e' dell'altro
    if (!segue || dito) return;
    if (senzaMoto() || document.hidden) { ferma(); pos = fine(); metti(pos); return; }
    if (annulla) return;
    if (!prima) pos = messaggiEl.scrollTop;
    annulla = alProssimo((t) => { annulla = null; if (passo(t)) accompagna(); });
  }
  // Un fotogramma di scorrimento. Lo chiama anche chi scrive il testo, subito dopo averlo scritto: cosi' la riga nuova e
  // lo scorrimento si vedono insieme, e la pagina si misura una volta sola. Torna true se c'e' ancora strada da fare.
  function passo(adesso) {
    if (!segue || dito) { prima = 0; return false; }
    if (senzaMoto()) { prima = 0; pos = fine(); metti(pos); return false; }
    if (!prima) pos = messaggiEl.scrollTop;
    const meta = fine();
    const dt = prima ? Math.min(80, Math.max(0, adesso - prima)) : 16;
    prima = adesso;
    const quota = 1 - Math.exp(-dt / RITARDO);
    pos += (meta - pos) * quota;
    const arrivata = Math.abs(meta - pos) < 0.7;
    if (arrivata) { pos = meta; prima = 0; }
    metti(pos);
    return !arrivata;
  }
  // Quello che fai tu vince sempre: appena scorri in su la chat smette di seguire.
  messaggiEl.addEventListener("wheel", (e) => {
    if (e.deltaY < 0 && messaggiEl.scrollTop > 0) { segue = false; ferma(); }
  }, { passive: true });
  let toccoY = 0;
  messaggiEl.addEventListener("touchstart", (e) => { dito = true; toccoY = e.touches[0]?.clientY || 0; ferma(); }, { passive: true });
  messaggiEl.addEventListener("touchmove", (e) => { if ((e.touches[0]?.clientY || 0) - toccoY > 8 && messaggiEl.scrollTop > 0) segue = false; }, { passive: true });
  for (const ev of ["touchend", "touchcancel"]) {
    messaggiEl.addEventListener(ev, () => { dito = false; if (segue) accompagna(); }, { passive: true });
  }
  // La freccia «torna in fondo» si decide con calma: scorrendo, qui si passa decine di volte al secondo.
  let guarda = 0;
  function guardaFreccia() {
    if (!guarda) guarda = setTimeout(() => { guarda = 0; freccia(!segue && manca() > 260); }, 120);
  }
  messaggiEl.addEventListener("scroll", () => {
    const y = messaggiEl.scrollTop;
    if (Math.abs(y - scritta) >= 1.5) {
      scritta = y;
      segue = manca() < 48;
      if (!segue) ferma();
    }
    guardaFreccia();
  }, { passive: true });
  // La tastiera del telefono, la casella che cresce, la finestra ridotta: chi era in fondo ci resta.
  if (window.ResizeObserver) {
    let alta = 0;
    new ResizeObserver(() => {
      const h = messaggiEl.clientHeight;
      if (h === alta) return;
      const eraAperta = alta > 0;
      alta = h;
      if (eraAperta && segue && !dito && !annulla) { pos = fine(); metti(pos); }
    }).observe(messaggiEl);
  }

  // La freccia rotonda sopra la casella: compare quando sei piu' su, e mentre Jack scrive dice che sotto c'e' dell'altro.
  let tasto = null;
  function freccia(si) {
    if (!si && !tasto) return;
    if (!tasto) {
      tasto = document.createElement("button");
      tasto.type = "button";
      tasto.className = "torna-in-fondo";
      tasto.setAttribute("aria-label", "Vai in fondo alla chat");
      tasto.innerHTML = '<svg viewBox="0 0 24 24" class="icona" aria-hidden="true"><line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/></svg>';
      tasto.addEventListener("click", () => {
        segue = true;
        freccia(false);
        // Da molto lontano si parte da vicino: scorrere centinaia di messaggi non serve a nessuno.
        const lontano = manca() - messaggiEl.clientHeight * 1.5;
        if (lontano > 0) metti(messaggiEl.scrollTop + lontano);
        accompagna();
      });
      document.querySelector(".barra-inferiore")?.append(tasto);
      void tasto.offsetWidth;
    }
    tasto.classList.toggle("visibile", !!si);
    tasto.tabIndex = si ? 0 : -1;
  }

  return {
    salta, accompagna, passo,
    segue: () => segue,
    // Da qui in poi la chat non insegue il fondo (hai aperto un dettaglio piu' su, stai rileggendo).
    lascia: () => { segue = false; ferma(); },
    // Dopo aver spostato la chat a mano: si segue solo se si e' in fondo.
    qui: () => { ferma(); scritta = messaggiEl.scrollTop; pos = scritta; segue = manca() < 48; },
  };
})();

// Al computer si apre un pannello di fianco alla chat (i file di Jack Code, una chat affiancata) e la chat si stringe in un
// colpo solo: messaggi e casella scivolano al posto nuovo, invece di saltarci. Lo sa anche il messaggio che sta volando.
if (window.ResizeObserver && document.documentElement.classList.contains("computer")) {
  let larga = 0;
  new ResizeObserver(() => {
    const prima = larga, adesso = larga = messaggiEl.clientWidth;
    if (!prima || !adesso || Math.abs(adesso - prima) < 120 || senzaMoto() || document.hidden || !messaggiEl.animate) return;
    const massima = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--larghezza-chat")) || 760;
    const colonna = (w) => Math.min(massima, w);
    const destra = (prima + colonna(prima) - adesso - colonna(adesso)) / 2, sinistra = (prima - colonna(prima) - adesso + colonna(adesso)) / 2;
    const scivola = (el, di) => { if (Math.abs(di) > 1) el?.animate([{ transform: `translateX(${di}px)` }, { transform: "none" }], { duration: 280, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" }); };
    window.dispatchEvent(new CustomEvent("jack-chat-larga", { detail: destra })); // prima di muovere le righe: si misura dove stanno davvero
    const cima = messaggiEl.getBoundingClientRect().top;
    let quante = 0;
    for (let riga = messaggiEl.lastElementChild; riga && quante < 14; riga = riga.previousElementSibling, quante++) {
      if (riga.getBoundingClientRect().bottom < cima) break;
      scivola(riga, riga.classList.contains("utente") ? destra : sinistra);
    }
    scivola(document.querySelector(".barra-inferiore"), (prima - adesso) / 2);
  }).observe(messaggiEl);
}

// Fa scivolare i messaggi dal posto dov'erano a quello nuovo, invece di farli scattare. In due tempi: prima si segna dove
// sono (torna una funzione), poi, cambiata la chat, la si chiama. «anche»: altri pezzi da accompagnare, dentro l'ultimo
// messaggio.
function segnaPosti(anche = []) {
  if (senzaMoto() || !messaggiEl.animate) return () => {};
  const cima = messaggiEl.getBoundingClientRect().top;
  const righe = () => [...messaggiEl.querySelectorAll(":scope > .riga")].reverse(); // dall'ultima in su
  const prima = new Map();
  for (const riga of righe()) {
    const r = riga.getBoundingClientRect();
    if (r.bottom < cima || prima.size >= 14) break;
    prima.set(riga, r.top);
  }
  const dentro = anche.filter((x) => x?.isConnected).map((x) => [x, x.getBoundingClientRect().top]);
  // ritardo: quanto aspettare prima di muoversi (per esempio che la risposta tolta sia sfumata).
  return (ritardo = 0) => {
    const mosse = new Map();
    let d = null; // di quanto si e' spostata la riga sotto: vale anche per quelle piu' su, che prima non si vedevano
    for (const riga of righe()) {
      const r = riga.getBoundingClientRect();
      if (prima.has(riga)) d = prima.get(riga) - r.top;
      if (d === null) continue; // una riga nuova: entra da se'
      if (Math.max(r.bottom, r.bottom + d) < cima || mosse.size >= 18) break;
      mosse.set(riga, d);
    }
    const altri = dentro.filter(([el]) => el.isConnected)
      .map(([el, y]) => [el, y - el.getBoundingClientRect().top - (mosse.get(el.closest(".riga")) || 0)]);
    const regola = { duration: 260, delay: ritardo, fill: "backwards", easing: "cubic-bezier(0.22, 0.8, 0.24, 1)" };
    for (const [el, di] of [...mosse, ...altri]) {
      if (Math.abs(di) > 0.8 && Math.abs(di) < messaggiEl.clientHeight) el.animate([{ transform: `translateY(${di}px)` }, { transform: "none" }], regola);
    }
  };
}
function conScivolo(cambia, anche) {
  const scivola = segnaPosti(anche);
  cambia();
  scivola();
}

// Una riga tolta dalla chat (la risposta che si rifa') sfuma sul posto invece di sparire di colpo. dove: il suo
// rettangolo, misurato prima di toglierla. Sta dentro una cornice grande come la chat, cosi' non esce dai bordi.
function sfumaVia(riga, dove) {
  if (senzaMoto() || !riga.animate || !dove?.height || riga.isConnected) return;
  const chat = messaggiEl.getBoundingClientRect();
  if (dove.bottom < chat.top || dove.top > chat.bottom) return;
  const cornice = document.createElement("div");
  cornice.style.cssText = `position:fixed;left:${chat.left}px;top:${chat.top}px;width:${chat.width}px;height:${chat.height}px;overflow:hidden;z-index:2;pointer-events:none`;
  const copia = riga.cloneNode(true);
  copia.classList.add("ferma");
  copia.style.cssText = `position:absolute;left:${dove.left - chat.left}px;top:${dove.top - chat.top}px;width:${dove.width}px;margin:0`;
  cornice.append(copia);
  document.body.append(cornice);
  const via = () => cornice.remove();
  cornice.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 120, easing: "ease-out", fill: "forwards" }).finished.then(via, via);
}

// --- Il pensiero -----------------------------------------------------------------------------------------------------
// Mentre Jack lavora si vede cosa sta facendo e da quanto: i passaggi finiti salgono in ordine, con la loro icona e il
// loro tempo, e in fondo c'e' quello in corso accanto all'atomo. Quando comincia a rispondere tutto si raccoglie in una
// riga («Ha ragionato per 7 s · 3 passaggi»), che resta in cima alla risposta e si riapre con un tocco.
const FRASI_ATTESA = ["Sto pensando", "Ci ragiono su", "Metto in ordine le idee", "Preparo la risposta"];
const PASSI_A_VISTA = 5; // dal vivo: gli altri si contano nella prima riga

// L'atomo di Jack: due orbite, il nucleo e due elettroni che girano davvero (posizioni calcolate una volta sola).
const ATOMO_HTML = '<span class="atomo" aria-hidden="true"><svg viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.5">' +
  '<ellipse cx="12" cy="12" rx="10.4" ry="4" transform="rotate(32 12 12)"/><ellipse cx="12" cy="12" rx="10.4" ry="4" transform="rotate(-32 12 12)"/></g>' +
  '</svg><b></b><i></i><i></i></span>';
const ORBITE = [32, -32].map((gradi, quale) => {
  const g = (gradi * Math.PI) / 180;
  const punti = [];
  for (let k = 0; k <= 32; k++) {
    const t = (k / 32) * 2 * Math.PI * (quale ? -1 : 1) + (quale ? Math.PI * 0.6 : 0);
    // in percentuale del lato dell'atomo: vale per ogni grandezza
    const x = 10.4 * Math.cos(t), y = 4 * Math.sin(t);
    const X = ((x * Math.cos(g) - y * Math.sin(g)) / 24) * 100, Y = ((x * Math.sin(g) + y * Math.cos(g)) / 24) * 100;
    punti.push([X, Y]);
  }
  return punti;
});
// Quello che non si vede non gira. Un'animazione senza fine in un menu chiuso, in una riga tolta dalla pagina o nascosta costa al telefono piu' di
// una che si vede: la scheda video non la prende, e la pagina rifa' i conti a ogni fotogramma. Chi gira passa da qui.
const riprendiGiro = (el) => { for (const a of el._gira || []) if (a?.playState === "paused") a._da === undefined ? a.play() : (a.startTime = a._da); };
const OCCHIO_MOTO = window.IntersectionObserver && new IntersectionObserver((visti) => {
  for (const v of visti) if (v.isIntersecting) riprendiGiro(v.target); else for (const a of v.target._gira || []) a?.pause();
});
function giraSeSiVede(el, animazioni) {
  el._gira = animazioni;
  OCCHIO_MOTO?.observe(el);
}
function smettiDiGirare(el) {
  if (!el?._gira) return;
  OCCHIO_MOTO?.unobserve(el);
  for (const a of el._gira) a?.cancel();
  el._gira = null;
}
function accendiAtomo(atomo) {
  if (!atomo || atomo._gira || senzaMoto()) return;
  const lato = 20; // come in moto.css: misurarlo qui costerebbe un ricalcolo della pagina
  giraSeSiVede(atomo, [...atomo.querySelectorAll("i")].map((e, k) => e.animate?.(
    ORBITE[k].map(([x, y]) => ({ transform: `translate(${((x * lato) / 100).toFixed(2)}px, ${((y * lato) / 100).toFixed(2)}px)` })),
    { duration: k ? 1900 : 1500, iterations: Infinity })));
}
const spegniAtomo = smettiDiGirare;

// Un'icona per ogni tipo di passaggio, riconosciuto da come comincia la frase (le scrive ai_router.py; sul PC anche Jack stesso: «Cerco
// Verdolini»). Vale la prima che va bene: il mappamondo e' solo per chi va davvero sul web.
const ICONE_PASSI = [
  [/^(cerco sul web|ricerca|leggo più fonti)/i, '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18z"/>'],
  [/^cerco/i, '<circle cx="11" cy="11" r="7"/><path d="M20.5 20.5L16 16"/>'],
  [/^controllo il meteo/i, '<path d="M7 19a4.2 4.2 0 0 1-.4-8.4 6 6 0 0 1 11.6 1.5A3.5 3.5 0 0 1 17.5 19z"/>'],
  [/^controllo il prezzo/i, '<path d="M4 20h16M5 15l4.5-5 3.5 3L19 6"/><path d="M15 6h4v4"/>'],
  [/(musica|spotify|youtube|ascoltando|playlist|in pausa|faccio partire)/i, '<path d="M9 18V5.5L20 3v12.5"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="15.5" r="2.5"/>'],
  [/^(elimino|tolgo|dimentico|disinstallo)/i, '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>'],
  [/(schermo|clicc|scorro|trascin|premo|finestra|mouse|computer|\bpc\b|paint|accendo|entro in|apro )|^(aggiorno(?! le schede)|installo|avvio|riavvio|spengo|chiudo|eseguo|volume|luminosità|batteria|audio|porto davanti|faccio più|controllo il disco)/i, '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>'],
  [/(penso|ripenso|ragion|ricontroll|confront|ostico|corretto|un'altra strada|idee)/i, '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2h5.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>'],
  [/(calcol|conto)/i, '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 7h6M9 12h.01M12 12h.01M15 12h.01M9 16h.01M12 16h.01M15 16h.01"/>'],
  [/(foto|immagine|disegn|dipin|video|opera)/i, '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="9" cy="10" r="1.6"/><path d="M4 18l5-4.5 3.5 3L16 12l4 4.5"/>'],
  [/(mail|posta|messagg|risposta di|whatsapp|destinatario)/i, '<path d="M21 11.5a8.5 8.5 0 0 1-12.2 7.7L3 21l1.8-5.8A8.5 8.5 0 1 1 21 11.5z"/>'],
  [/(promemoria|data|calendario|posto libero|memoria|ricord|chat passate|registro)/i, '<circle cx="12" cy="12" r="9"/><path d="M12 7.5V12l3 2"/>'],
  [/(scriv|modific|crea|creo|prepar|elimin|riport|aggiun|online|squadra|lavoro)/i, '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>'],
  [/(legg|guardo|rileggo|document|allegat|pagina|file)|^(copio|sposto|rinomino)/i, '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>'],
];
const iconaPasso = (testo) => svg((ICONE_PASSI.find(([re]) => re.test(testo.replace(/«[^»]*»?/g, ""))) || [0, '<polyline points="20 6 9 17 4 12"/>'])[1]);

// «7 s», «1 min 5 s»; sotto i 10 secondi col decimale se «fine» (il tempo di un passaggio).
function quantoTempo(secondi, fine = false) {
  const s = Math.max(0, Number(secondi) || 0);
  if (fine && s < 9.95) return `${s.toFixed(1).replace(".", (window.LOCALE_APP || "it").startsWith("en") ? "." : ",")} s`;
  const n = Math.round(s);
  return n < 60 ? `${n} s` : `${Math.floor(n / 60)} min${n % 60 ? ` ${n % 60} s` : ""}`;
}

function creaVocePasso(testo, secondi) {
  const li = document.createElement("li");
  li.innerHTML = `<span class="ragiona-icona" aria-hidden="true">${iconaPasso(testo)}</span><span class="ragiona-cosa"></span>`;
  li.lastChild.textContent = scrittaPasso(testo);
  if (secondi >= 0.1) {
    const t = document.createElement("span");
    t.className = "ragiona-quanto";
    t.textContent = quantoTempo(secondi, true);
    li.append(t);
  }
  return li;
}

// «Preparo tre bozze…» si legge mentre aspetti e basta: poi c'e' la scheda (opera.js), e «1 passaggio» sopra non dice niente.
const SOLO_ATTESA = /^Preparo (tre bozze|il lavoro)/;
const passiDaMostrare = (passi) => (passi?.every((p) => SOLO_ATTESA.test(p)) ? [] : passi || []);

// Il riassunto in cima a una risposta: si apre e si chiude con un tocco. tempi e secondi mancano nei messaggi vecchi.
function creaTracciaRagionamento(passi, tempi, secondi) {
  const cont = document.createElement("div");
  cont.className = "ragiona";
  const testa = document.createElement("button");
  testa.type = "button";
  testa.className = "ragiona-testa";
  testa.setAttribute("aria-expanded", "false");
  const ragionato = passi.some((p) => /pens|ragion|ricontroll|confront/i.test(p));
  const frase = document.createElement("span");
  frase.className = "ragiona-frase";
  const tempo = secondi >= 1 && quantoTempo(secondi);
  frase.textContent = !tempo ? "Ragionamento" : ragionato ? `Ha ragionato per ${tempo}` : `Ha lavorato per ${tempo}`;
  const conta = document.createElement("span");
  conta.className = "ragiona-conta";
  conta.textContent = passi.length === 1 ? "1 passaggio" : `${passi.length} passaggi`;
  testa.append(frase, conta);
  testa.insertAdjacentHTML("beforeend", `<span class="ragiona-freccia" aria-hidden="true">${IC.freccia}</span>`);
  const piega = document.createElement("div");
  piega.className = "ragiona-piega";
  const elenco = document.createElement("ol");
  elenco.className = "ragiona-elenco";
  passi.forEach((p, i) => elenco.appendChild(creaVocePasso(p, tempi?.[i])));
  piega.appendChild(elenco);
  piega.inert = true;
  testa.addEventListener("click", () => {
    const apre = !cont.classList.contains("aperto");
    Fondo.lascia(); // stai guardando i passaggi: la chat non deve scappare in fondo
    cont.classList.toggle("aperto", apre);
    piega.inert = !apre;
    testa.setAttribute("aria-expanded", String(apre));
    setTimeout(() => Fondo.qui(), 320); // aperto o chiuso: se sei ancora in fondo, si riprende a seguire
  });
  cont.append(testa, piega);
  return cont;
}

// Un passaggio come si legge: nella lingua dell'app (il server li manda in italiano, coi puntini) e senza puntini in fondo.
function scrittaPasso(t) {
  return (window.traduciTesto?.(String(t || "")) ?? String(t || "")).replace(/\s*(…|\.\.\.)\s*$/, "");
}

// La riga di Jack che sta lavorando. E' la stessa che poi diventa la risposta: niente si toglie e si rimette.
// giaPassati: secondi gia' trascorsi (la risposta era cominciata prima, su un altro dispositivo o ad app chiusa).
function creaPensiero(giaPassati = 0) {
  const riga = document.createElement("div");
  riga.className = "riga jack";
  riga.innerHTML = '<div class="msg"><div class="ragiona vivo" role="status"><ol class="ragiona-elenco"></ol>' +
    `<div class="ragiona-testa">${ATOMO_HTML}<span class="ragiona-frase"></span><span class="ragiona-tempo" aria-hidden="true"></span></div></div></div>`;
  const p = {
    inizio: performance.now() - giaPassati * 1000, fine: 0, passi: [], tempi: [], ora: null, daOra: 0, orologio: 0, frase: 0,
  };
  riga._pensiero = p;
  scriviFrase(riga, FRASI_ATTESA[0]);
  avviaOrologio(riga);
  return riga;
}

const PENSIERO_VIVO = ".ragiona.vivo:not(.sfuma)"; // la riga vera, non la sua copia che sfuma
const pezzoPensiero = (riga, classe) => riga?.querySelector(`${PENSIERO_VIVO} .${classe}`);

function avviaOrologio(riga) {
  const p = riga._pensiero;
  clearInterval(p.orologio);
  const batti = () => {
    const t = pezzoPensiero(riga, "ragiona-tempo");
    if (!t || (p.visto && !riga.isConnected)) { clearInterval(p.orologio); return; }
    p.visto = p.visto || riga.isConnected;
    const passati = (performance.now() - p.inizio) / 1000;
    const testo = passati >= 1 ? quantoTempo(Math.floor(passati)) : "";
    if (t.textContent !== testo) t.textContent = testo;
    // Senza un passaggio preciso da raccontare, ogni tanto cambia la frase: si vede che non e' fermo.
    if (!p.ora) {
      const quale = Math.min(FRASI_ATTESA.length - 1, Math.floor((performance.now() - (p.daFrasi || p.inizio)) / 6000));
      if (quale !== p.frase) { p.frase = quale; scriviFrase(riga, FRASI_ATTESA[quale]); }
    }
  };
  p.orologio = setInterval(batti, 250);
  batti();
}

function scriviFrase(riga, testo) {
  const el = pezzoPensiero(riga, "ragiona-frase");
  if (!el || el.textContent === testo) return;
  const cambia = el.textContent && riga.isConnected && !senzaMoto();
  el.textContent = testo;
  if (cambia) el.animate?.([{ opacity: 0.3, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 200, easing: "ease-out" });
}

// Il passaggio in corso e' finito: sale nell'elenco col suo tempo.
function chiudiPasso(riga) {
  const p = riga._pensiero;
  if (!p?.ora) return;
  const quanto = (performance.now() - p.daOra) / 1000;
  p.passi.push(p.ora);
  p.tempi.push(Math.round(quanto * 10) / 10);
  const elenco = pezzoPensiero(riga, "ragiona-elenco");
  const testo = p.ora;
  p.ora = null;
  if (!elenco) return;
  const li = creaVocePasso(testo, quanto);
  const vecchi = [...elenco.children];
  conScivolo(() => {
    elenco.append(li);
    const altri = p.passi.length - PASSI_A_VISTA;
    if (altri > 0) {
      let prima = elenco.querySelector(".ragiona-altri");
      if (!prima) { prima = document.createElement("li"); prima.className = "ragiona-altri"; elenco.prepend(prima); }
      prima.textContent = altri === 1 ? "1 passaggio prima" : `${altri} passaggi prima`;
      elenco.querySelector("li:not(.ragiona-altri)")?.remove();
    }
    if (Fondo.segue()) Fondo.salta();
  }, [...vecchi, elenco.nextElementSibling]);
  if (!senzaMoto()) li.animate?.([{ opacity: 0 }, { opacity: 1 }], { duration: 240, easing: "ease-out" });
}

function aggiungiPassoPensiero(riga, testo) {
  window.dispatchEvent(new CustomEvent("jack-passo", { detail: testo })); // la diretta in Jack Code lo mostra
  const p = riga?._pensiero;
  if (!p) return;
  if (p.ora === testo) return;
  chiudiPasso(riga);
  p.ora = testo;
  p.daOra = performance.now();
  scriviFrase(riga, scrittaPasso(testo));
}

// Quello che si vedeva sfuma sul posto mentre arriva altro. testa: anche la riga in fondo (se no resta quella vera, che si sposta).
function sfumaPensiero(vivo, { testa = true, dura = 120, r = vivo.getBoundingClientRect() } = {}) {
  if (senzaMoto() || !r.height) return;
  const ombra = vivo.cloneNode(true);
  ombra.classList.add("sfuma");
  ombra.removeAttribute("role");
  ombra.style.width = `${r.width}px`;
  if (!testa) ombra.querySelector(".ragiona-testa").style.visibility = "hidden";
  const tele = vivo.querySelectorAll("canvas"); // un disegno non si copia da se' (lo schermo del PC, schermo.js)
  ombra.querySelectorAll("canvas").forEach((c, i) => c.getContext("2d").drawImage(tele[i], 0, 0));
  vivo.parentNode.append(ombra);
  ombra.animate([{ opacity: 1 }, { opacity: 0 }], { duration: dura, easing: "ease-out", fill: "forwards" });
  setTimeout(() => ombra.remove(), dura + 40);
}

// Jack comincia a rispondere: il tempo si ferma e i passaggi si raccolgono in una riga in cima. Senza passaggi non resta
// niente: il testo prende il posto di «Sto pensando».
function raccogliPensiero(riga) {
  const p = riga?._pensiero;
  const vivo = riga?.querySelector(PENSIERO_VIVO);
  if (!p || !vivo) return;
  if (p.ora) { // l'ultimo passaggio, senza farlo salire: tanto l'elenco si chiude
    p.passi.push(p.ora);
    p.tempi.push(Math.round((performance.now() - p.daOra) / 100) / 10);
    p.ora = null;
  }
  p.fine = performance.now();
  clearInterval(p.orologio);
  const msg = riga.querySelector(".msg");
  const r = vivo.getBoundingClientRect();
  msg.style.minHeight = `${Math.ceil(r.height)}px`; // lo spazio dei passaggi resta: il testo lo riempie senza spostare niente
  sfumaPensiero(vivo, { r, dura: vivo.classList.contains("con-schermo") ? 200 : 120 });
  window.SchermoVivo?.lascia(riga); // lo schermo del PC: Jack ha finito di usarlo
  spegniAtomo(vivo.querySelector(".atomo"));
  if (!passiDaMostrare(p.passi).length) { vivo.remove(); return; }
  const traccia = creaTracciaRagionamento(p.passi, p.tempi, (p.fine - p.inizio) / 1000);
  vivo.replaceWith(traccia);
  if (!senzaMoto()) traccia.animate?.([{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
}

// Il testo non andava bene e Jack ricomincia (ha cambiato strada o servizio): tornano il pensiero e i passaggi gia' fatti.
function riprendiPensiero(riga) {
  const p = riga?._pensiero;
  const msg = riga?.querySelector(".msg");
  if (!p || !msg) return;
  if (riga.querySelector(PENSIERO_VIVO)) { chiudiPasso(riga); p.daFrasi = performance.now(); p.frase = -1; return; }
  msg.querySelector(".ragiona")?.remove();
  msg.insertAdjacentHTML("afterbegin", '<div class="ragiona vivo" role="status"><ol class="ragiona-elenco"></ol>' +
    `<div class="ragiona-testa">${ATOMO_HTML}<span class="ragiona-frase"></span><span class="ragiona-tempo" aria-hidden="true"></span></div></div>`);
  const elenco = msg.querySelector(".ragiona-elenco");
  p.passi.slice(-PASSI_A_VISTA).forEach((t, i, a) => elenco.append(creaVocePasso(t, p.tempi[p.passi.length - a.length + i])));
  p.fine = 0;
  p.daFrasi = performance.now();
  p.frase = 0;
  scriviFrase(riga, FRASI_ATTESA[0]);
  accendiAtomo(msg.querySelector(".atomo"));
  avviaOrologio(riga);
  window.SchermoVivo?.torna(riga);
}

// Quanto ha pensato e cosa ha fatto (per il messaggio definitivo).
function contoPensiero(riga) {
  const p = riga?._pensiero;
  if (!p) return { passi: [], tempi: [], secondi: 0 };
  const passi = p.ora ? [...p.passi, p.ora] : [...p.passi];
  const tempi = p.ora ? [...p.tempi, Math.round((performance.now() - p.daOra) / 100) / 10] : [...p.tempi];
  return { passi, tempi, secondi: ((p.fine || performance.now()) - p.inizio) / 1000 };
}

// --- Da una chat all'altra -------------------------------------------------------------------------------------------
// La chat nuova prende il posto della vecchia in dissolvenza incrociata: mai uno schermo vuoto in mezzo. «cambia» e' la
// funzione che ridisegna i messaggi; torna una promessa che si compie quando sono a schermo.
let cambiInCorso = 0;
function cambiaVista(cambia) {
  const html = document.documentElement;
  // Sul telefono si cambia di netto, sotto il menu che si sta chiudendo: due fotogrammi dopo, cosi' il menu e' gia' in
  // movimento (va avanti da solo) mentre la pagina disegna i messaggi. Una dissolvenza qui sembrava un battito di ciglia.
  if (isMobile() && !senzaMoto() && !document.hidden) {
    return new Promise((ok) => alProssimo(() => alProssimo(() => { cambia(); ok(); })));
  }
  if (!document.startViewTransition || senzaMoto() || document.hidden || !messaggiEl.childElementCount) {
    cambia();
    return Promise.resolve();
  }
  html.classList.add("cambia-chat");
  cambiInCorso++;
  let andata = false;
  const via = () => { // passando in fretta da una all'altra se ne accavallano: la classe resta fino all'ultima
    if (andata) return;
    andata = true;
    if (--cambiInCorso <= 0) { cambiInCorso = 0; html.classList.remove("cambia-chat"); }
  };
  let fatto = false;
  const unaVolta = () => { if (!fatto) { fatto = true; cambia(); } };
  try {
    const vt = document.startViewTransition(unaVolta);
    vt.finished.then(via, via);
    setTimeout(via, 1500); // se il browser smette di disegnare a meta'
    vt.ready.catch(() => { /* saltata (scheda dietro, un'altra gia' in corso): i messaggi ci sono lo stesso */ });
    // Se il browser non disegna (scheda dietro) la chat non deve aspettare.
    const riserva = setTimeout(() => { if (!fatto) { vt.skipTransition(); unaVolta(); } }, 250);
    return vt.updateCallbackDone.then(() => clearTimeout(riserva), () => { clearTimeout(riserva); unaVolta(); });
  } catch {
    via();
    unaVolta();
    return Promise.resolve();
  }
}

// Mentre una chat mai aperta arriva dal server: la sagoma dei messaggi, non una scritta in mezzo al vuoto.
function creaSagoma() {
  const s = document.createElement("div");
  s.className = "caricamento-conversazione sagoma";
  s.setAttribute("role", "status");
  s.setAttribute("aria-label", "Caricamento"); // solo per chi usa un lettore di schermo: a vederla e' una sagoma e basta
  s.innerHTML = '<i class="mia"></i><i></i><i style="width:92%"></i><i style="width:64%"></i><i class="mia corta"></i><i></i><i style="width:78%"></i>';
  return s;
}
