/* Come Jack parla di se', uguale in Chat, Code e Team (sistema.css): l'avviso che compare un momento, la domanda «sei sicuro?», la
   casella per scrivere una cosa, la pillola quando manca la rete. Mai le finestre del sistema (alert, confirm, prompt), mai scritte
   come «Errore» o «Caricamento»: se c'e' da aspettare si muove qualcosa (inCorso, sagome), non si legge. */

// ---- L'avviso: una scheda piccola con un segno (fatto, attento, o l'orbita di Jack). Il segno si capisce dalla frase, che qui
// arriva sempre in italiano; quelle del server, gia' nella lingua di chi usa Jack, le segna erroreDa (chat-base.js).
const SEGNI = {
  fatto: '<polyline points="5.5 12.5 10 17 18.5 7.5"/>',
  attento: '<line x1="12" y1="6.5" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
  jack: '<g transform="rotate(-24 12 12)"><path d="M21 12A9 4.4 0 1 1 18.6 9"/></g><circle cx="12" cy="12" r="1.5" fill="currentColor"/>',
  sveglia: '<circle cx="12" cy="13" r="7.2"/><path d="M12 9.4V13l2.5 1.7M4.6 4.4 2.6 6.2M19.4 4.4l2 1.8"/>',
  rete: '<path d="M2.5 9a14 14 0 0 1 4-2.6M9.8 5.3A14 14 0 0 1 21.5 9M5.8 12.6a9 9 0 0 1 3-1.8M14.4 10.6a9 9 0 0 1 3.8 2M9 16.1a4.4 4.4 0 0 1 6 0"/><line x1="12" y1="19.5" x2="12.01" y2="19.5"/><line x1="4" y1="3" x2="20" y2="21"/>',
};
function segno(quale) {
  const s = document.createElement("span");
  s.className = `segno segno-${quale}`;
  s.setAttribute("aria-hidden", "true");
  s.innerHTML = `<svg viewBox="0 0 24 24" class="icona">${SEGNI[quale]}</svg>`;
  return s;
}
const NON_RIUSCITO = /^(non |niente|connessione|serve |scrivi |permesso n|ancora |togli |per (emetterla|continuare)|jack ha avuto|il (messaggio|telefono|testo) |la (notifica|connessione)|una scheda|file riservato)|\bnon (salvat|sono riuscit|riesc|è |si )|\s(è spento|va ricollegato):|\briprova\b/i;
const NEUTRO = /^(nessun|copialo|stai |«)/i;
const RIUSCITO = /(^|[\s:])(fatto|ok|grazie|benvenuto|pronto|segnato|uscito|aggiunt[oaie]|attiv[oaie]|spent[oaie]|acces[oaie]|importate|(ri|s|dis)?[a-z]+(at|it|ut)[oaie]|rimess[oaie]|chius[oaie])\b/i;
const frasiDiErrore = new Set();
const segnoDi = (testo) => (frasiDiErrore.has(testo) || NON_RIUSCITO.test(testo) ? "attento" : RIUSCITO.test(testo) && !NEUTRO.test(testo) ? "fatto" : "jack");

// Nella lingua di chi usa Jack, con la maiuscola in testa (certe risposte del server cominciano in minuscolo).
function perBene(testo) {
  const t = String(window.traduciTesto?.(testo) ?? testo ?? "").trim();
  return /^[a-zà-öø-ž]/.test(t) ? t[0].toLocaleUpperCase(document.documentElement.lang || "it") + t.slice(1) : t;
}
let timerAvviso = null;
// ms: quanto resta; true: e' andata storta (Team). quale: il segno, se non si capisce dalla frase.
function avviso(testo, ms = 4500, quale = "") {
  testo = String(testo || "").trim();
  if (!testo) return;
  let el = document.getElementById("avviso");
  if (!el) {
    el = document.createElement("div");
    el.id = "avviso";
    el.setAttribute("role", "status");
    document.body.append(el);
  }
  el.className = "avviso";
  // Sempre appena sopra la casella, mai addosso: e' piu' alta con gli allegati, in fila e in Jack Code sul telefono.
  const casella = document.querySelector(".barra-inferiore")?.getBoundingClientRect();
  el.style.setProperty("--sopra", casella?.height && innerHeight - casella.bottom < 120 ? `${Math.round(innerHeight - casella.top + 8)}px` : "");
  // Nel mezzo della chat, o della pagina del Team, non della finestra: accanto c'e' il menu, o un'altra chat. Con una finestra o le
  // Impostazioni aperte invece sta nel mezzo di tutto, come loro.
  const pagina = casella?.width ? casella : document.querySelector(".tm-principale")?.getBoundingClientRect();
  const qui = pagina?.width && !document.querySelector(".rq-qui-nascosta, #imp:not([hidden]), dialog[open]");
  el.style.left = qui ? `${pagina.left + pagina.width / 2}px` : "";
  const largo = document.getElementById("form-invio")?.offsetWidth || pagina?.width - 32; // in riga con la casella: mai da bordo a bordo
  el.style.maxWidth = qui ? `${Math.min(440, largo)}px` : "";
  const scritta = document.createElement("span");
  scritta.textContent = perBene(testo);
  el.replaceChildren(segno(quale || (ms === true ? "attento" : segnoDi(testo))), scritta);
  el.onclick = togliAvviso;
  el.hidden = false;
  if (el.showPopover) { // davanti anche a una finestra aperta (dialog), che se no lo copre
    el.popover = "manual";
    if (el.matches(":popover-open")) el.hidePopover();
    el.showPopover();
  }
  // ricomincia l'entrata anche se un avviso era gia' a schermo
  el.style.animation = "none"; void el.offsetWidth; el.style.animation = "";
  clearTimeout(timerAvviso);
  timerAvviso = setTimeout(togliAvviso, ms === true ? 6000 : ms);
}
function togliAvviso() {
  const el = document.getElementById("avviso");
  if (!el || el.hidden) return;
  clearTimeout(timerAvviso);
  el.classList.add("esce");
  timerAvviso = setTimeout(() => { el.hidden = true; }, 180);
}

// ---- Un pulsante che sta lavorando: resta la sua scritta, davanti gira un anello e non si preme due volte.
function inCorso(bottone, si = true) {
  if (!bottone) return;
  bottone.classList.toggle("gira", si);
  bottone.disabled = si;
  bottone.setAttribute("aria-busy", String(si));
}

// ---- Le finestre dell'app: chiediTesto -> il testo scritto (null se annullato); chiediConferma -> true/false.
// frase: domanda e spiegazione scritte di seguito. Si dividono dopo averle tradotte: la domanda e' il titolo.
function domandaDi({ frase = "", titolo = "", testo = "" }) {
  if (!frase) return [titolo, testo];
  const t = perBene(frase), pezzi = /^([\s\S]{4,}?[?？؟])\s*([\s\S]*)$/.exec(t);
  return pezzi ? [pezzi[1], pezzi[2]] : t.length > 70 ? ["", t] : [t, ""];
}
const testaDomanda = ([titolo, testo]) => (titolo ? `<h3>${pulitoHtml(titolo)}</h3>` : "") + (testo ? `<p>${pulitoHtml(testo).replace(/\n/g, "<br>")}</p>` : "");
const pulitoHtml = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// E' un <dialog>: sta davanti a tutto, anche a un'altra finestra gia' aperta (Team), e intanto il resto non si tocca.
function finestraApp(html) {
  const ov = document.createElement("dialog");
  ov.className = "overlay-conferma finestra-app";
  ov.innerHTML = `<div class="pannello-conferma">${html}</div>`;
  document.body.appendChild(ov);
  ov.addEventListener("cancel", (e) => { e.preventDefault(); ov.chiudi?.(); }); // Esc, o Indietro su Android
  if (ov.showModal) ov.showModal();
  else ov.setAttribute("open", "");
  return ov;
}
function chiudiFinestraApp(ov) {
  ov.classList.add("esce");
  ov.close?.(); // la pagina sotto torna viva subito: chi ha chiesto puo' gia' rimettere il cursore
  if (matchMedia("(pointer: coarse)").matches && document.activeElement?.matches("input, textarea")) document.activeElement.blur(); // niente tastiera che si riapre da sola
  setTimeout(() => ov.remove(), 160);
}
function apriDomanda(html, risolvi, annullato) {
  const ov = finestraApp(html);
  const fine = (v) => { document.removeEventListener("keydown", suEsc, true); chiudiFinestraApp(ov); risolvi(v); };
  const suEsc = (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); fine(annullato); } }; // chiude lei, non anche quello che c'e' sotto
  document.addEventListener("keydown", suEsc, true);
  ov.chiudi = () => fine(annullato);
  ov.addEventListener("mousedown", (e) => { if (e.target === ov) fine(annullato); });
  ov.querySelector(".btn-annulla").addEventListener("click", () => fine(annullato));
  return { ov, fine };
}
// facoltativo: si puo' lasciare vuoto. lungo: piu' righe.
window.chiediTesto = ({ frase, titolo = "", testo = "", valore = "", segnaposto = "", ok = "OK", controlla = null, facoltativo = false, lungo = false } = {}) => new Promise((risolvi) => {
  const detto = domandaDi({ frase, titolo, testo });
  const { ov, fine } = apriDomanda(`${testaDomanda(detto)}
    <form class="finestra-app-form">${lungo ? '<textarea rows="4"></textarea>' : '<input type="text" spellcheck="false" autocomplete="off">'}
    <p class="errore-conferma" hidden></p>
    <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="submit" class="btn-confermo">${pulitoHtml(ok)}</button></div></form>`, risolvi, null);
  const campo = ov.querySelector("input, textarea");
  const errore = ov.querySelector(".errore-conferma");
  campo.value = valore;
  campo.placeholder = segnaposto;
  campo.setAttribute("aria-label", detto[0]);
  ov.querySelector("form").addEventListener("submit", (e) => {
    e.preventDefault();
    const v = campo.value.trim();
    const problema = !v ? (facoltativo ? "" : "Scrivi qualcosa.") : controlla?.(v);
    if (problema) {
      errore.textContent = problema;
      errore.hidden = false;
      campo.classList.remove("scuoti"); void campo.offsetWidth; campo.classList.add("scuoti");
      return;
    }
    fine(v);
  });
  campo.focus();
  if (!lungo) campo.select();
});
window.chiediConferma = ({ frase, titolo = "Confermi?", testo = "", ok = "Conferma", pericolo = false } = {}) => new Promise((risolvi) => {
  const { ov, fine } = apriDomanda(`${pericolo ? '<div class="finestra-app-icona pericolo"><svg viewBox="0 0 24 24" class="icona"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>' : ""}
    ${testaDomanda(domandaDi({ frase, titolo, testo }))}
    <div class="pannello-conferma-azioni"><button type="button" class="btn-annulla">Annulla</button><button type="button" class="btn-confermo${pericolo ? " btn-pericolo" : ""}">${pulitoHtml(ok)}</button></div>`, risolvi, false);
  const btnOk = ov.querySelector(".btn-confermo");
  btnOk.addEventListener("click", () => fine(true));
  btnOk.focus();
});

// ---- Senza rete: una pillola in alto, e basta. Se invece e' il server a metterci di piu' non si dice niente: gira l'atomo.
(() => {
  const pillola = document.createElement("div");
  pillola.className = "senza-rete";
  pillola.setAttribute("role", "status");
  pillola.hidden = true;
  document.body.append(pillola);
  const aggiorna = () => {
    const manca = navigator.onLine === false;
    if (manca && pillola.hidden) {
      const scritta = document.createElement("span");
      scritta.textContent = "Sei senza rete: Jack risponde quando torna.";
      pillola.replaceChildren(segno("rete"), scritta);
    }
    pillola.hidden = !manca;
  };
  addEventListener("online", aggiorna);
  addEventListener("offline", aggiorna);
  aggiorna();
})();
