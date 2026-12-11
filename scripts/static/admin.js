// Pagina "Account" (solo sviluppatore): crea account con link di invito, limiti, blocchi.
// Tutti i testi che arrivano dal server vanno nella pagina come testo, mai come HTML.

const $ = (id) => document.getElementById(id);
const LIMITI = [[20, "20"], [40, "40"], [100, "100"], [0, "Senza limite"]];

function h(tag, attributi = {}, ...figli) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attributi)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const f of figli.flat()) if (f !== null && f !== undefined && f !== false) el.append(f);
  return el;
}

async function chiama(url, opzioni = {}) {
  try {
    const r = await fetch(url, {
      ...opzioni,
      headers: opzioni.body ? { "Content-Type": "application/json" } : undefined,
      body: opzioni.body ? JSON.stringify(opzioni.body) : undefined,
    });
    const dati = await r.json().catch(() => ({}));
    return { ok: r.ok, dati, errore: dati.error || (r.ok ? "" : "Qualcosa non ha funzionato, riprova.") };
  } catch {
    return { ok: false, dati: {}, errore: "Nessuna connessione: riprova tra poco." };
  }
}

let timerAvviso;
function avviso(testo) {
  const el = $("acc-avviso");
  el.textContent = testo;
  el.hidden = false;
  clearTimeout(timerAvviso);
  timerAvviso = setTimeout(() => (el.hidden = true), 2200);
}

async function copia(testo) {
  try {
    await navigator.clipboard.writeText(testo);
  } catch {
    const t = h("textarea", { style: "position:fixed;opacity:0" });
    t.value = testo;
    document.body.append(t);
    t.select();
    document.execCommand("copy");
    t.remove();
  }
}

function quando(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d)) return "";
  return d.toLocaleString("it-IT", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

// --- Riquadro del link: si vede tutto, si copia con un tocco, si condivide -------------------
function riquadroLink(link, giorni) {
  const pulsCopia = h("button", { type: "button", class: "acc-btn primario" }, "Copia link");
  pulsCopia.addEventListener("click", async () => {
    await copia(link);
    pulsCopia.textContent = "Copiato ✓";
    setTimeout(() => (pulsCopia.textContent = "Copia link"), 1800);
  });
  const pulsCondividi = navigator.share
    ? h("button", { type: "button", class: "acc-btn", onclick: () => navigator.share({ title: "Il tuo accesso a Jack", url: link }).catch(() => {}) }, "Condividi")
    : null;
  return h("div", { class: "acc-link" },
    h("div", { class: "acc-link-testo" }, link),
    h("div", { class: "acc-link-azioni" }, pulsCopia, pulsCondividi),
    h("p", { class: "acc-link-nota" }, `Vale ${giorni || 7} giorni e si può usare una volta sola. Se scade, ne generi un altro dalla scheda dell'account.`));
}

// --- Scelta del limite (pulsanti + "Altro") ------------------------------------------------
function sceltaLimite(contenitore, iniziale, alCambio) {
  let valore = iniziale ?? 40;
  const altro = h("input", { type: "number", min: "1", max: "100000", inputmode: "numeric", class: "acc-altro-numero", placeholder: "n.", "aria-label": "Altro numero" });
  const pulsanti = LIMITI.map(([n, etichetta]) =>
    h("button", { type: "button", class: "acc-scelta", "data-n": n, onclick: () => scegli(n) }, etichetta));
  const pulsAltro = h("button", { type: "button", class: "acc-scelta", onclick: () => { scegli("altro"); altro.focus(); } }, "Altro");
  function scegli(n) {
    const eAltro = n === "altro" || !LIMITI.some(([x]) => x === n);
    pulsanti.forEach((b) => b.classList.toggle("attiva", !eAltro && Number(b.dataset.n) === n));
    pulsAltro.classList.toggle("attiva", eAltro);
    altro.hidden = !eAltro;
    if (eAltro && n !== "altro") altro.value = n;
    valore = eAltro ? (parseInt(altro.value, 10) || null) : n;
    alCambio?.(valore);
  }
  altro.addEventListener("input", () => { valore = parseInt(altro.value, 10) || null; alCambio?.(valore); });
  contenitore.replaceChildren(...pulsanti, pulsAltro, altro);
  scegli(valore);
  return () => valore;
}

// --- Nuovo account -------------------------------------------------------------------------
const leggiLimiteNuovo = sceltaLimite($("acc-limite-scelte"), 40);

function mostraErrore(testo) {
  const e = $("acc-errore");
  e.textContent = testo;
  e.hidden = !testo;
}

$("acc-nome").addEventListener("input", (e) => {
  const v = e.target.value;
  if (/\s/.test(v)) e.target.value = v.replace(/\s+/g, "");
  mostraErrore("");
});

$("acc-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const nome = $("acc-nome").value.trim();
  if (!/^[A-Za-z0-9._-]{3,30}$/.test(nome)) {
    mostraErrore("Il nome deve avere da 3 a 30 caratteri: solo lettere, numeri, punto o trattino.");
    return;
  }
  const limite = leggiLimiteNuovo();
  if (limite === null) { mostraErrore("Scrivi quanti messaggi al giorno, oppure scegli Senza limite."); return; }
  const btn = $("acc-crea");
  btn.disabled = true;
  btn.textContent = "Creo l'account…";
  const r = await chiama("/api/admin/utenti", { method: "POST", body: { username: nome, limite_messaggi_giorno: limite } });
  btn.disabled = false;
  btn.textContent = "Crea account";
  if (!r.ok) { mostraErrore(r.errore); return; }
  $("acc-nome").value = "";
  $("acc-fatto-nome").textContent = r.dati.username;
  $("acc-fatto-link").replaceChildren(riquadroLink(r.dati.link, r.dati.giorni));
  $("acc-nuovo").hidden = true;
  $("acc-fatto").hidden = false;
  $("acc-fatto").scrollIntoView({ behavior: "smooth", block: "start" });
  caricaUtenti();
});

$("acc-altro").addEventListener("click", () => {
  $("acc-fatto").hidden = true;
  $("acc-nuovo").hidden = false;
  $("acc-nome").focus();
});

// --- Elenco ---------------------------------------------------------------------------------
const aperti = new Set();

async function caricaUtenti() {
  const r = await chiama("/api/admin/utenti");
  if (!r.ok) {
    $("acc-elenco").replaceChildren(h("p", { class: "acc-vuoto" }, "Non riesco a caricare gli account. " + r.errore));
    return;
  }
  const utenti = r.dati.utenti || [];
  $("acc-conteggio").textContent = utenti.length ? String(utenti.length) : "";
  if (!utenti.length) {
    $("acc-elenco").replaceChildren(h("p", { class: "acc-vuoto" }, "Ancora nessun account. Creane uno qui sopra."));
    return;
  }
  $("acc-elenco").replaceChildren(...utenti.map(schedaAccount));
}

function statoDi(u) {
  if (u.stato === "bloccato") return { classe: "bloccato", testo: u.bloccato_fino ? `Bloccato fino al ${quando(u.bloccato_fino)}` : "Bloccato" };
  if (!u.attivato) return { classe: "attesa", testo: u.invito_valido ? "Da attivare" : "Link scaduto" };
  return { classe: "attivo", testo: "Attivo" };
}

function schedaAccount(u) {
  const stato = statoDi(u);
  const limite = u.limite_messaggi_giorno;
  const uso = u.messaggi_oggi == null ? "" : limite ? `${u.messaggi_oggi} di ${limite} messaggi oggi` : `${u.messaggi_oggi} messaggi oggi · senza limite`;
  const percento = limite && u.messaggi_oggi != null ? Math.min(100, Math.round((u.messaggi_oggi / limite) * 100)) : 0;

  const scheda = h("details", { class: "acc-voce", open: aperti.has(u.username) });
  scheda.addEventListener("toggle", () => (scheda.open ? aperti.add(u.username) : aperti.delete(u.username)));
  scheda.append(
    h("summary", {},
      h("span", { class: "acc-avatar", "aria-hidden": "true" }, u.username.slice(0, 1).toUpperCase()),
      h("span", { class: "acc-voce-info" },
        h("span", { class: "acc-voce-nome" }, u.username),
        h("span", { class: "acc-voce-uso" }, uso || "Nessun messaggio oggi"),
        limite ? h("span", { class: "acc-barra" }, h("span", { style: `width:${percento}%` })) : null),
      h("span", { class: `acc-stato ${stato.classe}` }, stato.testo),
      freccia(),
    ),
    dettagli(u),
  );
  return scheda;
}

function freccia() {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "acc-freccia");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const linea = document.createElementNS(NS, "polyline");
  linea.setAttribute("points", "6 9 12 15 18 9");
  svg.append(linea);
  return svg;
}

function sezione(titolo, descrizione, ...contenuto) {
  return h("div", { class: "acc-sezione" },
    h("div", { class: "acc-sezione-titolo" }, titolo),
    descrizione ? h("p", { class: "acc-sezione-descr" }, descrizione) : null,
    ...contenuto);
}

function dettagli(u) {
  const nome = u.username;
  const percorso = `/api/admin/utenti/${encodeURIComponent(nome)}`;

  // Limite
  const scelte = h("div", { class: "acc-scelte" });
  const salvaLimite = h("button", { type: "button", class: "acc-btn primario", hidden: true }, "Salva");
  const leggiLimite = sceltaLimite(scelte, u.limite_messaggi_giorno || 0, (v) => {
    salvaLimite.hidden = (v || 0) === (u.limite_messaggi_giorno || 0);
  });
  salvaLimite.addEventListener("click", async () => {
    const v = leggiLimite();
    if (v === null) { avviso("Scrivi un numero"); return; }
    const r = await chiama(percorso, { method: "PATCH", body: { limite_messaggi_giorno: v } });
    avviso(r.ok ? "Limite salvato" : r.errore);
    if (r.ok) caricaUtenti();
  });

  // Link di accesso
  const spazioLink = h("div");
  const pulsLink = h("button", { type: "button", class: "acc-btn" }, u.attivato ? "Genera link per nuova password" : "Genera un nuovo link");
  pulsLink.addEventListener("click", async () => {
    pulsLink.disabled = true;
    const r = await chiama(`${percorso}/invito`, { method: "POST" });
    pulsLink.disabled = false;
    if (!r.ok) { avviso(r.errore); return; }
    spazioLink.replaceChildren(riquadroLink(r.dati.link, r.dati.giorni));
    pulsLink.hidden = true;
  });
  const descrLink = u.attivato
    ? "Se ha dimenticato la password, mandagli un nuovo link: la sceglie di nuovo."
    : u.invito_valido
      ? "Non è ancora entrato. Se hai perso il link, generane uno nuovo (quello vecchio smette di funzionare)."
      : "Il link è scaduto senza essere usato: generane uno nuovo.";

  // Blocco
  let blocco;
  if (u.stato === "bloccato") {
    blocco = sezione("Accesso bloccato", u.bloccato_fino ? `Si sblocca da solo il ${quando(u.bloccato_fino)}.` : "Bloccato finché non lo sblocchi.",
      h("button", { type: "button", class: "acc-btn", onclick: async () => {
        const r = await chiama(`${percorso}/sblocca`, { method: "POST" });
        avviso(r.ok ? `${nome} sbloccato` : r.errore);
        if (r.ok) caricaUtenti();
      } }, "Sblocca"));
  } else {
    const durata = h("select", { class: "acc-select", "aria-label": "Per quanto tempo" },
      h("option", { value: "1" }, "per 1 ora"), h("option", { value: "24" }, "per 24 ore"),
      h("option", { value: "168" }, "per 7 giorni"), h("option", { value: "0" }, "finché non lo sblocco"));
    blocco = sezione("Blocca l'accesso", "Non potrà usare Jack per il tempo scelto. Le sue chat restano.",
      h("div", { class: "acc-riga" }, durata,
        h("button", { type: "button", class: "acc-btn", onclick: async () => {
          const r = await chiama(`${percorso}/blocca`, { method: "POST", body: { durata_ore: Number(durata.value) } });
          avviso(r.ok ? `${nome} bloccato` : r.errore);
          if (r.ok) caricaUtenti();
        } }, "Blocca")));
  }

  // Elimina (due tocchi)
  const pulsElimina = h("button", { type: "button", class: "acc-btn pericolo" }, "Elimina account");
  let armato;
  pulsElimina.addEventListener("click", async () => {
    if (!armato) {
      pulsElimina.textContent = "Tocca di nuovo per eliminarlo";
      pulsElimina.classList.add("armato");
      armato = setTimeout(() => { armato = null; pulsElimina.textContent = "Elimina account"; pulsElimina.classList.remove("armato"); }, 4000);
      return;
    }
    clearTimeout(armato);
    const r = await chiama(percorso, { method: "DELETE" });
    avviso(r.ok ? `${nome} eliminato` : r.errore);
    if (r.ok) { aperti.delete(nome); caricaUtenti(); }
  });

  return h("div", { class: "acc-dettagli" },
    sezione("Messaggi al giorno", "Quanti messaggi può mandare a Jack ogni giorno.", scelte, salvaLimite),
    sezione("Link di accesso", descrLink, pulsLink, spazioLink),
    blocco,
    sezione("Elimina", "Cancella l'account e tutte le sue chat. Non si può annullare.", pulsElimina),
    h("p", { class: "acc-creato" }, `Creato ${u.created_at ? "il " + quando(u.created_at) : ""}${u.creato_da ? " da " + u.creato_da : ""}`));
}

caricaUtenti();
