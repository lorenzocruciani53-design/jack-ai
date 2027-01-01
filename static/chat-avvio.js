// Chat (5/5): cerca, saluto della chat vuota, avvio della pagina, promemoria, tasto Indietro. Le parti si caricano in ordine.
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
document.getElementById("cerca-indietro")?.addEventListener("click", chiudiCerca); // sul telefono la ricerca e' a tutto schermo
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

// Il testo con le parole cercate in evidenza (nodi di testo, mai HTML).
function conParolaTrovata(el, testo, q) {
  const dove = q ? testo.toLowerCase().indexOf(q) : -1;
  if (dove < 0) { el.textContent = testo; return; }
  const m = document.createElement("mark");
  m.textContent = testo.slice(dove, dove + q.length);
  el.append(testo.slice(0, dove), m, testo.slice(dove + q.length));
}

function vocePerRisultato(titolo, estratto, azione, { q = "", quando = "" } = {}) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "cerca-voce";
  const riga = document.createElement("span");
  riga.className = "cerca-riga";
  const t = document.createElement("span");
  t.className = "cerca-titolo";
  conParolaTrovata(t, titolo, q);
  riga.appendChild(t);
  if (quando) {
    const d = document.createElement("span");
    d.className = "cerca-quando";
    d.textContent = quando;
    riga.appendChild(d);
  }
  b.appendChild(riga);
  if (estratto) {
    const x = document.createElement("span");
    x.className = "cerca-estratto";
    conParolaTrovata(x, estratto, q);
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
    nelTitolo.slice(0, qMin ? 12 : 8).map((c) => vocePerRisultato(c.title || "Nuova chat", "", () => apriDaElenco(c), { q: qMin, quando: quandoAggiornato(c.updated_at) }))
  );
  if (qMin && !APP_CODE) {
    gruppo("Progetti", progettiNormali().filter((p) => (p.name || "").toLowerCase().includes(qMin)).slice(0, 5)
      .map((p) => vocePerRisultato(p.name, "", () => apriPaginaProgetti(p.id), { q: qMin })));
  }
  const giaMostrate = new Set(nelTitolo.slice(0, 12).map((c) => c.id));
  gruppo(
    "Nei messaggi",
    dalServer
      .filter((r) => !giaMostrate.has(r.id))
      .map((r) => vocePerRisultato(r.titolo, r.estratto, () => apriDaElenco(conversazioni.find((c) => c.id === r.id) || { id: r.id }), { q: qMin, quando: quandoAggiornato(conversazioni.find((c) => c.id === r.id)?.updated_at) }))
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

// (una chat che sta arrivando non e' vuota: prima, mentre si caricava, sotto «Caricamento…» compariva «Ciao, Lorenzo»)
function aggiornaStatoVuota() {
  document.body.classList.toggle("chat-vuota", !messaggiEl.querySelector(".riga, .caricamento-conversazione"));
}
new MutationObserver(aggiornaStatoVuota).observe(messaggiEl, { childList: true });
aggiornaStatoVuota();

function impostaSaluto(username, nomePreferito) {
  const nome = (nomePreferito || "").trim() || (username || "").split(/[._\s-]/)[0];
  const bello = nomePreferito ? nomePreferito.trim() : (nome ? nome[0].toUpperCase() + nome.slice(1) : "");
  document.getElementById("benvenuto-titolo").textContent = bello ? `Ciao, ${bello}` : "Ciao";
  document.getElementById("avatar-iniziale").textContent = (bello[0] || "J").toUpperCase();
  document.getElementById("nome-utente").textContent = bello || username || "";
  try { localStorage.setItem("jack-saluto", JSON.stringify([username || "", nomePreferito || ""])); } catch { /* memoria piena */ }
}
// Il nome dell'ultima volta, subito: prima il saluto cambiava due volte sotto gli occhi («Ciao», «Ciao, Lorenzoc53»,
// «Ciao, Lorenzo») mentre il server rispondeva.
try {
  const [chi, nome] = JSON.parse(localStorage.getItem("jack-saluto") || "[]");
  if (chi || nome) impostaSaluto(chi, nome);
} catch { /* si aspetta il server */ }

// Usata sia qui all'avvio sia dalle Impostazioni quando cambi/togli la foto del profilo.
function impostaAvatarGlobale(fotoDataUrl) {
  const img = document.getElementById("avatar-img");
  img.src = fotoDataUrl || "";
  img.hidden = !fotoDataUrl;
  document.getElementById("avatar-iniziale").hidden = !!fotoDataUrl;
  // Qui dentro, non in un window.impostaAvatarGlobale a parte: e' lo stesso nome, e si richiamava da solo all'infinito
  // (22/12: Account vuoto e avvio a meta').
  try { if (fotoDataUrl && fotoDataUrl.length < 120000) localStorage.setItem("jack-foto", fotoDataUrl); else localStorage.removeItem("jack-foto"); } catch { /* memoria piena */ }
}
try { const foto = localStorage.getItem("jack-foto"); if (foto) impostaAvatarGlobale(foto); } catch { /* si aspetta il server */ }

// --- Avvio ---
let statoAccount = {};

// Fine della configurazione del primo accesso: si aggiornano saluto e foto
// e si apre la chat dove Jack ha scritto il suo primo messaggio (con l'esempio scelto, se c'e').
window.configurazioneFinita = async (idChat, esempio) => {
  statoAccount.da_configurare = false; // adesso Jack puo' chiedere il resto (le notifiche: impostazioni.js)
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
  else if (!scriviPrimoLavoro()) inputEl.focus();
};

// La prima richiesta, scritta nella casella del sito prima di entrare (la conserva e la legge configurazione.js): in
// Jack la trovi gia' scritta, pronta da mandare. Non parte mai da sola. Risponde se l'ha scritta davvero.
function scriviPrimoLavoro(conCursore = true) {
  const testo = APP_CODE ? "" : window.primoLavoroJack?.leggi();
  if (!testo || inviandoOra || inputEl.value.trim()) return false; // la casella e' gia' tua: aspetta la prossima volta
  window.primoLavoroJack.togli();
  inputEl.value = testo;
  inputEl.dispatchEvent(new Event("input", { bubbles: true }));
  if (conCursore && !TASTIERA_TOUCH) { // sul telefono il cursore farebbe salire la tastiera: si vede prima la frase
    inputEl.focus();
    inputEl.setSelectionRange(testo.length, testo.length);
  }
  return true;
}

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

// Tutti gli script della pagina, anche quelli che si caricano dopo il primo disegno (chat.html): impostazioni, novita', voce...
const scriptPronti = new Promise((ok) => {
  if (document.readyState === "complete") ok();
  else document.addEventListener("DOMContentLoaded", ok, { once: true });
});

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
  // Con piu' chat aperte, ricaricando la pagina ognuna torna al suo posto (finestre.js).
  const chiesta = new URLSearchParams(location.search).get("c");
  const daAprire = chiesta || window.JackFinestre?.daRiaprire() || (APP_CODE ? null : window.JackTemporanee?.daRiaprire()) || null;
  if (chiesta) { // di ritorno da un pagamento (?crediti=…) il resto dell'indirizzo lo legge impostazioni.js
    const altro = new URLSearchParams(location.search);
    altro.delete("c");
    history.replaceState(history.state, "", location.pathname + (altro.has("crediti") ? `?${altro}` : ""));
  }
  // Un riquadro appena aperto e' una chat nuova, non l'ultima.
  // ?privata: una chat temporanea, dalla voce «Jack, in privato» del Team.
  const daPrivata = !APP_CODE && !daAprire && new URLSearchParams(location.search).has("privata") && !!window.JackTemporanee;
  if (daPrivata) history.replaceState(history.state, "", location.pathname);
  const daNuova = daPrivata || !APP_CODE && !daAprire && new URLSearchParams(location.search).has("nuova");
  // ?testo=...: una frase gia' scritta nella casella (dagli esempi «Cosa puoi chiedere a Jack» del Team).
  const daScrivere = new URLSearchParams(location.search).get("testo");
  if (daScrivere) {
    history.replaceState(history.state, "", location.pathname);
    const casella = document.getElementById("input-messaggio");
    if (casella) { casella.value = daScrivere.slice(0, 500); casella.dispatchEvent(new Event("input", { bubbles: true })); }
  }
  // Arrivi dal sito con una richiesta gia' scritta: e' un lavoro nuovo, si parte da una chat nuova e non dall'ultima.
  const dalSito = !APP_CODE && !daAprire && !daScrivere && !!window.primoLavoroJack?.leggi();
  let primoScritto = false;
  if (salvato) {
    applicaElenco(salvato);
    const buona = (c) => !c.nascosta && !c.archived && !chatDiCodice(c) && (daAprire || !chatAltrove(c.id));
    const prima = APP_CODE || dalSito || daNuova ? null : daAprire ? conversazioni.find((c) => c.id === daAprire && buona(c))
      : conversazioni.find((c) => buona(c) && !c.project_id) || conversazioni.find(buona);
    const msg = prima && messaggiDallaCache(prima.id);
    if (msg) {
      conversazioneAttivaId = prima.id; // se scrivi subito, il messaggio va in questa chat
      numMessaggi = msg.totale;
    }
    renderizzaConversazioni(); // dopo aver deciso quale chat e' aperta: titolo in alto e riga del menu giusti da subito
    if (msg) {
      disegnaMessaggiInBlocco(msg.messaggi, false, msg.primo);
      aggiornaPulsantiRigenera();
      apertaDallaCache = { id: prima.id, json: JSON.stringify(msg.messaggi) };
      window.jackPronto?.(); // la sigla d'apertura puo' andarsene (apertura.js)
    }
  }
  // Jack Code si apre sulla sua schermata iniziale, che non ha bisogno del server: subito (la disegna jackcode.js).
  if (APP_CODE && !daAprire) window.JACK_HOME_SUBITO = true;
  // Niente sul dispositivo da mostrare intanto: la sagoma dei messaggi, non il saluto di una chat nuova.
  if (!apertaDallaCache && !APP_CODE && !dalSito && !daNuova && (daAprire || salvato?.conversations?.length)) messaggiEl.append(creaSagoma());
  const pConv = caricaElencoConversazioni();
  if (daPrivata) window.JackTemporanee.pronte.then(() => window.JackTemporanee.nuova());
  else if (daNuova) nuovaConversazione(null);
  // Quello che stavi scrivendo in un riquadro diventato questa pagina.
  try {
    const bozza = sessionStorage.getItem("jack-bozza");
    if (bozza && !document.documentElement.classList.contains("finestra")) {
      sessionStorage.removeItem("jack-bozza");
      inputEl.value = bozza;
      inputEl.dispatchEvent(new Event("input", { bubbles: true }));
    }
  } catch { /* senza memoria non c'e' niente da riprendere */ }
  const mossePrima = daNuova ? -1 : mosseChat; // la chat nuova c'e' gia': l'elenco non ne apre un'altra
  const haiGiaFatto = () => mosseChat !== mossePrima || inviandoOra;

  try {
    const r = await pWhoami;
    if (r && r.ok) {
      statoAccount = await r.json();
      if (document.getElementById("nome-utente").textContent === "") impostaSaluto(statoAccount.username);
      try {
        const rp = await pPrefs;
        if (rp && rp.ok) {
          const prefs = (await rp.json()).preferenze;
          impostaSaluto(statoAccount.username, prefs.nome_preferito);
          window.impostaAvatarGlobale(prefs.foto_profilo);
          window.applicaIconaApp?.(prefs.icona_app);
        }
      } catch {
        /* preferenze non disponibili: va bene usare solo il nome utente */
      }
      await scriptPronti;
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
      // Se Jack chiede prima la password nuova o l'email, il cursore resta li'.
      if (!statoAccount.da_configurare) primoScritto = scriviPrimoLavoro(overlayNuovaPassword.hidden);
      esitoAccount();
      window.dispatchEvent(new CustomEvent("jack-account", { detail: statoAccount }));
    }
  } catch {
    /* whoami non disponibile: si continua comunque, senza le funzioni legate all'account */
  }

  await pConv;
  if (haiGiaFatto()) {
    // Mentre l'elenco arrivava hai aperto un'altra chat o scritto: si resta li', si aggiorna solo l'elenco.
    renderizzaConversazioni();
    return;
  }
  if (apertaDallaCache) {
    // Gia' sullo schermo: si chiede al server solo se e' cambiato qualcosa.
    const ancora = conversazioni.find((c) => c.id === apertaDallaCache.id && !c.nascosta);
    if (ancora) {
      conversazioneAttivaId = ancora.id;
      const r = await api(`/api/conversations/${ancora.id}/messages`);
      if (haiGiaFatto()) return;
      if (r.ok) {
        const dati = await r.json();
        if (inviandoOra || conversazioneAttivaId !== ancora.id) return; // nel frattempo hai gia' scritto o cambiato chat
        if (JSON.stringify(dati.messages.slice(-80)) !== apertaDallaCache.json) {
          messaggiEl.innerHTML = "";
          disegnaMessaggiInBlocco(dati.messages);
        } else if (dati.messages.length > 80) {
          // Chat lunga ma uguale a quella sullo schermo: niente ridisegno (prima ogni apertura faceva sparire e
          // ricomparire tutto, e si perdeva il punto); solo «Mostra i precedenti» ora apre tutta la chat.
          const vecchio = messaggiEl.querySelector(".btn-messaggi-precedenti");
          const nuovo = pulsantePrecedenti(dati.messages, dati.messages.length - MESSAGGI_VISIBILI, 0);
          if (vecchio) vecchio.replaceWith(nuovo); else messaggiEl.prepend(nuovo);
        }
        numMessaggi = dati.messages.length;
        aggiornaPulsantiRigenera();
        salvaMessaggiInCache(ancora.id, dati.messages);
        renderizzaConversazioni();
        seguiRispostaInCorso(ancora.id);
        return;
      }
      if (r.status === 0) {
        // Senza rete: resta a schermo la chat salvata sul dispositivo (non si svuota).
        renderizzaConversazioni();
        return;
      }
    }
    conversazioneAttivaId = null;
    numMessaggi = 0;
    messaggiEl.innerHTML = "";
  }
  renderizzaConversazioni();
  if (daAprire && conversazioni.some((c) => c.id === daAprire && !c.nascosta)) await apriConversazione(daAprire);
  else if (!(dalSito && primoScritto)) await apriLaPrimaDisponibile(); // la chat nuova nasce quando mandi la richiesta
  if (!conversazioneAttivaId) messaggiEl.querySelector(".sagoma")?.remove(); // la schermata iniziale di Jack Code
})().finally(() => window.jackPronto?.());

// Con calma, dopo l'avvio: le chat piu' recenti non ancora sul dispositivo si scaricano in sottofondo, una alla
// volta, cosi' aprirle e' istantaneo invece di «Caricamento…» (soprattutto col server lontano).
(window.requestIdleCallback || ((f) => setTimeout(f, 4000)))(async () => {
  await new Promise((ok) => setTimeout(ok, 3000));
  const buona = (c) => !c.nascosta && !c.archived && !c.protetta && !chatDiCodice(c);
  if (document.documentElement.classList.contains("finestra")) return; // ci pensa la pagina principale
  const daPrendere = conversazioni.filter(buona).slice(0, 6).filter((c) => !messaggiDallaCache(c.id)).reverse();
  for (const c of daPrendere) {
    if (inviandoOra || document.hidden || modoProtetto) return;
    try {
      const r = await fetch(`/api/conversations/${c.id}/messages`);
      if (!r.ok) return;
      const dati = await r.json();
      if (!messaggiDallaCache(c.id)) salvaMessaggiInCache(c.id, dati.messages || []);
    } catch { return; }
  }
});

// Immagini e video arrivano dopo il testo e allungano la chat: se eri in fondo, ci resti (Fondo, in moto.js).
for (const evento of ["load", "loadedmetadata"]) messaggiEl.addEventListener(evento, () => Fondo.accompagna(), true);

// Promemoria scaduti senza notifica: compaiono qui, finche' non si tocca OK.
async function controllaPromemoria() {
  if (document.documentElement.classList.contains("finestra")) return; // dentro un riquadro: li mostra la pagina principale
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
    testo.textContent = p.testo;
    const ok = document.createElement("button");
    ok.type = "button";
    ok.textContent = "OK";
    ok.addEventListener("click", async () => {
      ok.disabled = true;
      await fetch(`/api/promemoria/${p.id}/visto`, { method: "POST" }).catch(() => {});
      box.remove();
      controllaPromemoria();
    });
    box.append(segno("sveglia"), testo, ok);
    document.body.appendChild(box);
  } catch {
    /* senza rete si riprova al giro dopo */
  }
}
controllaPromemoria();
// Solo con l'app davanti: in sottofondo i promemoria arrivano con le notifiche, e tornando si controlla subito.
setInterval(() => { if (!document.hidden) controllaPromemoria(); }, 30000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) controllaPromemoria(); });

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
            const nuova = await window.JackAvvisi.iscrivi(reg, stato.chiave_pubblica);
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

// --- Fuso orario (e la prima volta il paese) del dispositivo: Jack usa la tua ora e le regole del tuo paese ---
(() => {
  try {
    // Anche la lingua dell'app (lingua.js): serve al server per email, notifiche e prime frasi di Jack.
    const fuso = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
    const lingua = window.LINGUA_APP || "it";
    const segno = `${fuso}|${lingua}`;
    if (localStorage.getItem("jack-fuso") === segno) return;
    fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...(fuso ? { fuso } : {}), lingua_app: lingua }) })
      .then((r) => { if (r.ok) localStorage.setItem("jack-fuso", segno); })
      .catch(() => {});
  } catch { /* browser senza Intl: si resta sull'ora italiana */ }
})();

// --- Tasto Indietro: chiude il riquadro aperto invece di uscire dalla pagina ---
// Le Impostazioni se la gestiscono da sole (impostazioni.js).
(() => {
  if (document.documentElement.classList.contains("finestra")) return; // Indietro e' della pagina principale
  const perId = (id) => document.getElementById(id);
  const visibile = (id) => !!perId(id) && !perId(id).hidden;
  // Le finestre di conferma e di testo (chiediConferma/chiediTesto) si chiudono come con «Annulla»; quelle dove non c'e'
  // (scegli tra due cose) hanno il loro chiudi().
  const finestra = () => [...document.querySelectorAll(".finestra-app:not(.esce)")].pop();
  const riquadri = [ // prima quello che sta sopra
    { aperto: () => !!document.querySelector("dialog.qz[open]"), chiudi: () => document.querySelector("dialog.qz[open]").chiudi() }, // quiz.js
    { aperto: () => !!finestra(), chiudi: () => { const f = finestra(); if (f?.chiudi) f.chiudi(); else f?.querySelector(".btn-annulla")?.click(); } },
    { aperto: () => visibile("overlay-decidi"), chiudi: () => btnDecidiAnnulla.click() },
    { aperto: () => visibile("overlay-pin"), chiudi: () => btnPinAnnulla.click() },
    { aperto: () => visibile("overlay-progetto"), chiudi: () => btnProgettoAnnulla.click() },
    { aperto: () => !!document.querySelector(".lavori-scheda:not([hidden])"), chiudi: () => document.querySelector(".lavori-scheda .lavori-chiudi")?.click() },
    // Parlando con Jack, Indietro chiude la voce (prima portava fuori dalla chat): le carte delle voci, la conversazione, l'interprete, dal vivo.
    { aperto: () => !!document.querySelector(".voce-galleria:not([hidden], .esce)"), chiudi: () => document.querySelector(".voce-galleria .vg-chiudi").click() },
    { aperto: () => !!perId("menu-contestuale")?.classList.contains("lingue"), chiudi: () => chiudiMenu() },
    { aperto: () => !!document.querySelector(".voce-schermo:not([hidden], .esce)"), chiudi: () => document.querySelector('.voce-schermo [data-azione="chiudi"]').click() },
    { aperto: () => !!document.querySelector("dialog.interprete:not(.esce)"), chiudi: () => window.JackInterprete.chiudi() },
    { aperto: () => !!document.querySelector("dialog.vista"), chiudi: () => window.JackVista.chiudi() },
    { aperto: () => !!document.querySelector(".cam"), chiudi: () => document.querySelector(".cam .cam-chiudi").click() }, // fotocamera.js
    { aperto: () => !!perId("novita"), chiudi: () => perId("novita").chiudi() },
    { aperto: () => visibile("overlay-media"), chiudi: () => chiudiOverlayMedia() },
    { aperto: () => !!window.SchermoVivo?.grande(), chiudi: () => window.SchermoVivo.chiudiGrande() }, // lo schermo del PC in grande
    { aperto: () => !!perId("menu-contestuale"), chiudi: () => chiudiMenu() },
    { aperto: () => visibile("menu-piu"), chiudi: () => { perId("menu-piu").hidden = true; } },
    { aperto: () => visibile("menu-permessi"), chiudi: () => { perId("menu-permessi").hidden = true; perId("btn-permessi").setAttribute("aria-expanded", "false"); } },
    { aperto: () => visibile("overlay-cerca"), chiudi: () => chiudiCerca() },
    { aperto: () => visibile("pagina-progetti") && !(isMobile() && !perId("sidebar").classList.contains("chiusa")), chiudi: () => indietroProgetti() },
    { aperto: () => isMobile() && !perId("sidebar").classList.contains("chiusa"), chiudi: () => chiudiSidebar() },
  ];
  // Pagina ricaricata con le Impostazioni o un riquadro aperti: nella cronologia resta il loro segno ma loro non ci sono
  // piu', e Indietro smetteva di chiudere i menu.
  if (history.state?.jackImpostazioni || history.state?.jackRiquadro) history.replaceState(null, "");
  let guardia = false; // abbiamo aggiunto un passo alla cronologia da "consumare" con Indietro
  let tornando = false;
  let timer = null;
  const allinea = () => {
    if (tornando || window.JACK_IN_PARTENZA) return; // si sta gia' andando in un'altra pagina (passaggio.js)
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
  addEventListener("load", () => { // la voce arriva dopo questo file
    for (const n of document.querySelectorAll(".voce-schermo, .voce-galleria")) osserva.observe(n, { attributes: true, attributeFilter: ["hidden", "class"] });
  }, { once: true });
  osserva.observe(document.body, { childList: true, attributes: false }); // il menu account si aggiunge e si toglie da qui

})();

// Sul Mac la scorciatoia e' con Comando; su iPhone e iPad la tastiera non c'e'.
if (/Macintosh|iPhone|iPad/.test(navigator.userAgent)) {
  const tasto = document.querySelector("#btn-cerca kbd");
  if (tasto) tasto.textContent = "⌘ K";
}
