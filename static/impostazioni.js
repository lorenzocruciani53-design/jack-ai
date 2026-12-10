// Finestra Impostazioni: account, aspetto, funzioni, internet, notifiche, privacy,
// benessere, computer e app. Usa le funzioni di chat.js (api, avviso, modalePin...).

(function () {
  const $ = (id) => document.getElementById(id);
  const overlay = $("overlay-impostazioni");
  let aspetto = caricaAspetto();
  let prefs = null;
  let timerSalvato = null;

  function salvato() {
    const el = $("stato-salvataggio");
    el.hidden = false;
    clearTimeout(timerSalvato);
    timerSalvato = setTimeout(() => (el.hidden = true), 1600);
  }

  // --- Navigazione tra le sezioni ---
  const nav = $("impostazioni-nav");
  function mostraSezione(nome) {
    for (const b of nav.querySelectorAll("button")) b.classList.toggle("attiva", b.dataset.sezione === nome);
    for (const s of overlay.querySelectorAll(".pannello-sezione")) s.hidden = s.dataset.sezione !== nome;
    overlay.querySelector(".pannello-corpo").scrollTop = 0;
  }
  nav.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-sezione]");
    if (b) mostraSezione(b.dataset.sezione);
  });

  function apri(sezione) {
    overlay.hidden = false;
    mostraSezione(sezione || "account");
    renderAspetto();
    caricaAccount();
    caricaPrefs();
    caricaMemoria();
    renderNotifiche();
    renderApp();
    caricaTel();
    caricaPush();
    caricaSchermo();
    $("btn-gestisci-pin").textContent = statoPin.impostato ? "Cambia PIN" : "Imposta PIN";
  }
  function chiudi() {
    overlay.hidden = true;
  }
  $("btn-impostazioni").addEventListener("click", () => apri());
  $("btn-chiudi-impostazioni").addEventListener("click", chiudi);
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) chiudi();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !overlay.hidden && !document.querySelector(".overlay-conferma:not([hidden])")) chiudi();
  });
  window.apriImpostazioni = apri;

  // --- Aspetto (salvato nel browser) ---
  function segmenti(idContenitore, chiave) {
    const cont = $(idContenitore);
    for (const b of cont.children) {
      b.addEventListener("click", () => {
        aspetto[chiave] = b.dataset.val;
        aggiornaAspetto();
      });
    }
  }
  function mostraSegmenti(idContenitore, valore) {
    for (const b of $(idContenitore).children) b.classList.toggle("selezionato", b.dataset.val === valore);
  }
  // Al massimo un aggiornamento per fotogramma: trascinando il selettore colore o la
  // dimensione arrivano decine di eventi al secondo, e ridisegnare/salvare a ognuno scattava.
  let fotogrammaAspetto = 0;
  function aggiornaAspetto() {
    if (fotogrammaAspetto) return;
    fotogrammaAspetto = requestAnimationFrame(() => {
      fotogrammaAspetto = 0;
      applicaAspetto(aspetto);
      salvaAspetto(aspetto);
      renderAspetto();
      salvato();
    });
  }
  window.addEventListener("jack-aspetto-esterno", () => {
    aspetto = caricaAspetto();
    renderAspetto();
  });
  function renderAspetto() {
    const cont = $("temi-preset");
    cont.innerHTML = "";
    for (const [chiave, tema] of Object.entries(TEMI_PRESET)) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "tema-swatch" + (aspetto.preset === chiave ? " selezionato" : "");
      btn.innerHTML = `<span class="pallino" style="background:${tema.accento}"></span>${tema.nome}`;
      btn.addEventListener("click", () => {
        aspetto.preset = chiave;
        aspetto.accento = tema.accento;
        aspetto.sfondo = tema.sfondo;
        // Ogni preset porta con se' lo stile (gemini / classico): se cambi preset,
        // deve cambiare anche lo stile, altrimenti scegli "Caldo" e ti ritrovi
        // ancora senza bolle perche' il preset precedente era "Gemini".
        aspetto.stile = tema.stile || "classico";
        aggiornaAspetto();
      });
      cont.appendChild(btn);
    }
    $("colore-accento").value = aspetto.accento;
    $("colore-sfondo").value = aspetto.sfondo;
    $("scelta-font").value = aspetto.font;
    $("scelta-font-risposte").value = aspetto.fontRisposte;
    $("dimensione-testo").value = aspetto.dimensione;
    $("opt-animazioni").checked = aspetto.animazioni !== false;
    mostraSegmenti("scelta-densita", aspetto.densita);
    mostraSegmenti("scelta-forma", aspetto.forma);
    mostraSegmenti("scelta-larghezza", aspetto.larghezza);
    // Nel tema Gemini le bolle non ci sono: dillo chiaro per evitare che l'utente
    // tocchi "Forma delle bolle" e non veda nulla cambiare.
    const nota = $("nota-bolle-nascoste");
    if (nota) nota.hidden = (aspetto.stile || "classico") !== "gemini";
  }
  $("colore-accento").addEventListener("input", (e) => {
    aspetto.accento = e.target.value;
    aspetto.preset = "";
    aggiornaAspetto();
  });
  $("colore-sfondo").addEventListener("input", (e) => {
    aspetto.sfondo = e.target.value;
    aspetto.preset = "";
    aggiornaAspetto();
  });
  $("scelta-font").addEventListener("change", (e) => {
    aspetto.font = e.target.value;
    aggiornaAspetto();
  });
  $("scelta-font-risposte").addEventListener("change", (e) => {
    aspetto.fontRisposte = e.target.value;
    aggiornaAspetto();
  });
  $("dimensione-testo").addEventListener("input", (e) => {
    aspetto.dimensione = parseFloat(e.target.value);
    aggiornaAspetto();
  });
  $("opt-animazioni").addEventListener("change", (e) => {
    aspetto.animazioni = e.target.checked;
    aggiornaAspetto();
  });
  segmenti("scelta-densita", "densita");
  segmenti("scelta-forma", "forma");
  segmenti("scelta-larghezza", "larghezza");
  $("btn-ripristina").addEventListener("click", () => {
    aspetto = { ...PREDEFINITI };
    aggiornaAspetto();
  });

  // --- Funzioni e Internet (salvate nell'account) ---
  const PREF_BOOL = ["immagini_video", "memoria", "cerca_chat", "ricerca_web", "leggi_link"];

  async function caricaPrefs() {
    const r = await api("/api/preferenze");
    if (!r.ok) return;
    prefs = (await r.json()).preferenze;
    renderPrefs();
  }
  function renderPrefs() {
    if (!prefs) return;
    for (const k of PREF_BOOL) $("pref-" + k).checked = !!prefs[k];
    mostraSegmenti("pref-stile_risposte", prefs.stile_risposte);
    $("pref-istruzioni_personali").value = prefs.istruzioni_personali || "";
    $("account-nome-completo").value = prefs.nome_completo || "";
    $("account-nome-preferito").value = prefs.nome_preferito || "";
    renderFotoProfilo(prefs.foto_profilo);
    renderPc();
    const cont = $("elenco-siti");
    cont.innerHTML = "";
    if (!prefs.siti_consentiti.length) {
      const v = document.createElement("span");
      v.className = "nota";
      v.textContent = "Nessun limite: Jack può leggere qualsiasi sito.";
      cont.appendChild(v);
    }
    for (const sito of prefs.siti_consentiti) {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.dataset.sito = sito;
      const t = document.createElement("span");
      t.textContent = sito;
      const x = document.createElement("button");
      x.type = "button";
      x.title = "Togli " + sito;
      x.setAttribute("aria-label", "Togli " + sito);
      x.textContent = "×";
      x.addEventListener("click", () => salvaPref({ siti_consentiti: prefs.siti_consentiti.filter((s) => s !== sito) }));
      chip.append(t, x);
      cont.appendChild(chip);
    }
  }
  async function salvaPref(parziale) {
    const r = await api("/api/preferenze", { method: "PATCH", json: parziale });
    if (r.ok) {
      prefs = (await r.json()).preferenze;
      salvato();
      renderPrefs();
      return null;
    }
    const errore = await erroreDa(r);
    renderPrefs();
    return errore;
  }
  for (const k of PREF_BOOL) {
    $("pref-" + k).addEventListener("change", async (e) => {
      const errore = await salvaPref({ [k]: e.target.checked });
      if (errore) avviso(errore);
    });
  }
  $("pref-istruzioni_personali").addEventListener("change", async (e) => {
    const errore = await salvaPref({ istruzioni_personali: e.target.value });
    if (errore) avviso(errore);
  });
  $("account-nome-completo").addEventListener("change", async (e) => {
    const errore = await salvaPref({ nome_completo: e.target.value });
    if (errore) avviso(errore);
  });
  $("account-nome-preferito").addEventListener("change", async (e) => {
    const errore = await salvaPref({ nome_preferito: e.target.value });
    if (errore) avviso(errore);
    impostaSaluto(statoAccount.username, prefs.nome_preferito);
  });

  // --- Foto del profilo: ridotta e compressa nel browser, salvata come preferenza ---
  function renderFotoProfilo(fotoDataUrl) {
    $("foto-profilo-img").src = fotoDataUrl || "";
    $("foto-profilo-img").hidden = !fotoDataUrl;
    $("foto-profilo-iniziale").hidden = !!fotoDataUrl;
    $("btn-rimuovi-foto").hidden = !fotoDataUrl;
    impostaAvatarGlobale(fotoDataUrl);
  }
  $("btn-foto-profilo").addEventListener("click", () => $("input-foto-profilo").click());
  $("input-foto-profilo").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const dataUrl = await ridimensionaFoto(file);
      const errore = await salvaPref({ foto_profilo: dataUrl });
      if (errore) avviso(errore);
    } catch {
      avviso("Non sono riuscito a leggere questa immagine.");
    }
  });
  $("btn-rimuovi-foto").addEventListener("click", async () => {
    const errore = await salvaPref({ foto_profilo: "" });
    if (errore) avviso(errore);
  });
  function ridimensionaFoto(file) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        const lato = 160;
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = lato;
        const scala = Math.max(lato / img.width, lato / img.height);
        const w = img.width * scala, h = img.height * scala;
        canvas.getContext("2d").drawImage(img, (lato - w) / 2, (lato - h) / 2, w, h);
        resolve(canvas.toDataURL("image/jpeg", 0.85));
        URL.revokeObjectURL(img.src);
      };
      img.onerror = () => {
        URL.revokeObjectURL(img.src);
        reject();
      };
      img.src = URL.createObjectURL(file);
    });
  }
  for (const b of $("pref-stile_risposte").children) {
    b.addEventListener("click", async () => {
      const errore = await salvaPref({ stile_risposte: b.dataset.val });
      if (errore) avviso(errore);
    });
  }
  async function aggiungiSito() {
    const campo = $("sito-nuovo");
    const valore = campo.value.trim();
    const errEl = $("sito-errore");
    errEl.hidden = true;
    if (!valore) return;
    const errore = await salvaPref({ siti_consentiti: [...(prefs ? prefs.siti_consentiti : []), valore] });
    if (errore) {
      errEl.textContent = errore;
      errEl.hidden = false;
    } else {
      campo.value = "";
    }
  }
  $("btn-aggiungi-sito").addEventListener("click", aggiungiSito);
  $("sito-nuovo").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      aggiungiSito();
    }
  });

  // --- Account ---
  function formattaDurataImpostazioni(secondi) {
    const minuti = Math.round(secondi / 60);
    if (minuti < 1) return "meno di un minuto";
    if (minuti < 60) return `${minuti} min`;
    return `${Math.floor(minuti / 60)}h ${minuti % 60}min`;
  }
  async function caricaAccount() {
    $("account-utente").textContent = (statoAccount && statoAccount.username) || "—";
    const r = await fetch("/api/mio-utilizzo");
    if (!r.ok) return;
    const d = await r.json();
    const limite = d.limite_messaggi_giorno ? ` · ${d.messaggi_oggi}/${d.limite_messaggi_giorno} messaggi` : ` · ${d.messaggi_oggi} messaggi`;
    const testo = `Oggi hai usato Jack per ${formattaDurataImpostazioni(d.secondi_oggi)}${limite}`;
    $("utilizzo-oggi").textContent = testo;
    $("benessere-oggi").textContent = testo;
    $("account-email").value = d.email || "";
  }
  $("btn-salva-email").addEventListener("click", async () => {
    const errEl = $("account-email-errore");
    errEl.hidden = true;
    const email = $("account-email").value.trim();
    const r = await api("/api/mia-email", { json: { email } });
    if (!r.ok) {
      errEl.textContent = await erroreDa(r);
      errEl.hidden = false;
      return;
    }
    statoAccount.email = email;
    salvato();
  });
  $("btn-cambia-password").addEventListener("click", async () => {
    const errEl = $("pw-errore");
    errEl.hidden = true;
    const r = await api("/api/cambia-password", { json: { attuale: $("pw-attuale").value, nuova: $("pw-nuova").value } });
    if (!r.ok) {
      errEl.textContent = await erroreDa(r);
      errEl.hidden = false;
      return;
    }
    $("pw-attuale").value = "";
    $("pw-nuova").value = "";
    avviso("Password cambiata.");
  });
  $("btn-gestisci-pin").addEventListener("click", async () => {
    await impostaOCambiaPin();
    $("btn-gestisci-pin").textContent = statoPin.impostato ? "Cambia PIN" : "Imposta PIN";
  });

  // --- Richiesta della password per le azioni delicate ---
  const ovPw = $("overlay-password");
  function modalePassword({ titolo, testo, azione }) {
    return new Promise((risolvi) => {
      $("password-titolo").textContent = titolo;
      $("password-testo").textContent = testo;
      const campo = $("password-campo");
      const errEl = $("password-errore");
      campo.value = "";
      errEl.hidden = true;
      ovPw.hidden = false;
      campo.focus();
      const ok = $("btn-password-ok");
      const chiudiPw = (esito) => {
        ovPw.hidden = true;
        ok.onclick = $("btn-password-annulla").onclick = campo.onkeydown = null;
        risolvi(esito);
      };
      ok.onclick = async () => {
        if (!campo.value) return;
        ok.disabled = true;
        const err = await azione(campo.value);
        ok.disabled = false;
        if (err) {
          errEl.textContent = err;
          errEl.hidden = false;
          campo.value = "";
          campo.focus();
        } else {
          chiudiPw(true);
        }
      };
      $("btn-password-annulla").onclick = () => chiudiPw(false);
      campo.onkeydown = (e) => {
        if (e.key === "Enter") ok.click();
        if (e.key === "Escape") chiudiPw(false);
      };
    });
  }

  // --- Privacy e dati ---
  async function caricaMemoria() {
    const cont = $("elenco-memoria");
    const r = await api("/api/memoria");
    if (!r.ok) return;
    const fatti = (await r.json()).fatti;
    cont.innerHTML = "";
    $("btn-cancella-memoria").hidden = fatti.length === 0;
    if (!fatti.length) {
      const v = document.createElement("p");
      v.className = "nota";
      v.textContent = "Jack non ricorda ancora nulla di te.";
      cont.appendChild(v);
      return;
    }
    for (const f of fatti) {
      const riga = document.createElement("div");
      riga.className = "voce-memoria";
      riga.dataset.id = f.id;
      const t = document.createElement("span");
      t.textContent = f.testo;
      const x = document.createElement("button");
      x.type = "button";
      x.title = "Dimentica questa informazione";
      x.setAttribute("aria-label", "Dimentica questa informazione");
      x.textContent = "×";
      x.addEventListener("click", async () => {
        const rr = await api(`/api/memoria/${f.id}`, { method: "DELETE" });
        if (!rr.ok) avviso(await erroreDa(rr));
        caricaMemoria();
      });
      riga.append(t, x);
      cont.appendChild(riga);
    }
  }
  $("btn-cancella-memoria").addEventListener("click", async () => {
    const ok = await modalePassword({
      titolo: "Cancellare tutta la memoria?",
      testo: "Jack dimenticherà tutto quello che sa di te. Per sicurezza inserisci la password.",
      azione: async (password) => {
        const r = await api("/api/memoria/cancella-tutto", { json: { password } });
        return r.ok ? null : await erroreDa(r);
      },
    });
    if (ok) {
      avviso("Memoria cancellata.");
      caricaMemoria();
    }
  });
  $("btn-cancella-chat").addEventListener("click", async () => {
    let esito = null;
    const ok = await modalePassword({
      titolo: "Cancellare tutte le chat?",
      testo: "Verranno eliminate tutte le tue conversazioni (i progetti restano). Non si può annullare. Inserisci la password.",
      azione: async (password) => {
        const r = await api("/api/cancella-chat", { json: { password } });
        if (!r.ok) return await erroreDa(r);
        esito = await r.json();
        return null;
      },
    });
    if (ok && esito) {
      conversazioneAttivaId = null;
      await caricaElencoConversazioni();
      await apriLaPrimaDisponibile();
      avviso(
        `Chat eliminate: ${esito.eliminate}.` +
          (esito.saltate ? ` ${esito.saltate} protette dal PIN non sono state toccate.` : "")
      );
    }
  });

  // --- Notifiche ---
  const CH_NOTIFICHE = "jack_notifiche";
  function notificheDisponibili() {
    return "Notification" in window;
  }
  function renderNotifiche() {
    const attive = localStorage.getItem(CH_NOTIFICHE) === "1" && notificheDisponibili() && Notification.permission === "granted";
    $("opt-notifiche").checked = attive;
    $("notifiche-stato").textContent = !notificheDisponibili()
      ? "Questo browser non supporta le notifiche."
      : Notification.permission === "denied"
      ? "Le notifiche sono bloccate per questo sito: abilitale dalle impostazioni del browser."
      : Notification.permission === "default"
      ? "Attiva la casella per ricevere una notifica quando Jack risponde (il browser ti chiederà il permesso)."
      : "";
  }
  $("opt-notifiche").addEventListener("change", async (e) => {
    if (!e.target.checked) {
      localStorage.setItem(CH_NOTIFICHE, "0");
      return salvato();
    }
    if (!notificheDisponibili()) return renderNotifiche();
    const permesso = Notification.permission === "granted" ? "granted" : await Notification.requestPermission();
    localStorage.setItem(CH_NOTIFICHE, permesso === "granted" ? "1" : "0");
    renderNotifiche();
    if (permesso === "granted") salvato();
  });
  window.notificaRisposta = function (testo) {
    if (localStorage.getItem(CH_NOTIFICHE) !== "1" || !notificheDisponibili()) return;
    if (Notification.permission !== "granted" || !document.hidden) return;
    try {
      new Notification("Jack ha risposto", {
        body: window.markdownInTesto(testo || "").replace(/\s+/g, " ").trim().slice(0, 120),
        icon: "/static/icons/icon-192.png",
      });
    } catch {
      /* alcuni browser mobili vogliono un service worker: nessun danno */
    }
  };

  // --- Benessere: promemoria per le pause ---
  const CH_PAUSA = "jack_pausa";
  let secondiAttivi = 0;
  $("opt-pausa").value = localStorage.getItem(CH_PAUSA) || "0";
  $("opt-pausa").addEventListener("change", (e) => {
    localStorage.setItem(CH_PAUSA, e.target.value);
    secondiAttivi = 0;
    salvato();
  });
  // Chiamata ogni 30 secondi mentre la pagina e' in primo piano (esposta per i test).
  window.contaPausaSecondi = function (secondi) {
    const minuti = parseInt(localStorage.getItem(CH_PAUSA) || "0", 10);
    if (!minuti) return;
    secondiAttivi += secondi;
    if (secondiAttivi >= minuti * 60) {
      secondiAttivi = 0;
      avviso(`Stai usando Jack da un po': fai una pausa, stiracchiati e bevi un bicchiere d'acqua. 🙂`, 14000);
    }
  };
  setInterval(() => {
    if (!document.hidden) window.contaPausaSecondi(30);
  }, 30000);

  // --- Computer e app ---
  let promptInstalla = null;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    promptInstalla = e;
    renderApp();
  });
  window.addEventListener("appinstalled", () => {
    promptInstalla = null;
    renderApp();
  });
  $("btn-installa-app").addEventListener("click", async () => {
    if (!promptInstalla) return;
    promptInstalla.prompt();
    await promptInstalla.userChoice;
    promptInstalla = null;
    renderApp();
  });
  // Jack sul telefono (solo app installata sul PC, dalla finestra locale)
  let statoTel = null;
  async function caricaTel() {
    const r = await api("/api/telefono/stato");
    if (!r.ok) return;
    statoTel = await r.json();
    renderTel();
  }
  function renderTel() {
    if (!statoTel) return;
    $("tel-blocco").hidden = !statoTel.disponibile;
    $("tel-nota").textContent = statoTel.disponibile ? "Disponibile su questo computer." : "Non disponibile qui. " + (statoTel.motivo || "");
    if (!statoTel.disponibile) return;
    $("pref-telefono").checked = !!statoTel.richiesto;
    const det = $("tel-dettagli"), qr = $("tel-qr");
    det.hidden = false;
    qr.hidden = true;
    qr.innerHTML = "";
    if (statoTel.richiesto && !statoTel.attivo) {
      det.textContent = "Attivato. Chiudi e riapri Jack: poi qui compariranno l'indirizzo e il codice QR da aprire sul telefono. La prima volta Windows chiede se consentire Jack sulla rete: scegli «Reti private».";
    } else if (statoTel.richiesto && statoTel.attivo) {
      if (statoTel.url) {
        det.textContent = "Sul telefono (collegato alla stessa Wi-Fi) apri " + statoTel.url + " oppure inquadra il codice. Dal telefono Jack non può toccare questo computer. Usalo solo sulla Wi-Fi di casa.";
        if (statoTel.qr) { qr.innerHTML = statoTel.qr; qr.hidden = false; }
      } else {
        det.textContent = "Attivo, ma non trovo l'indirizzo del computer sulla rete: controlla di essere collegato al Wi-Fi.";
      }
    } else if (!statoTel.richiesto && statoTel.attivo) {
      det.textContent = "Spento: al prossimo riavvio Jack non sarà più visibile in rete.";
    } else {
      det.hidden = true;
    }
  }
  $("pref-telefono").addEventListener("change", async (e) => {
    const r = await api("/api/telefono/imposta", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ attivo: e.target.checked }) });
    if (!r.ok) {
      e.target.checked = !e.target.checked;
      // Prima dicevamo solo "no": ora diciamo anche perche', come per "schermo-remoto".
      avviso(await erroreDa(r));
    }
    await caricaTel();
  });

  // Controllo remoto del PC (video in diretta dal telefono, solo app installata sul PC)
  async function caricaSchermo() {
    const r = await api("/api/schermo/stato");
    if (!r.ok) return;
    const stato = await r.json();
    $("schermo-blocco").hidden = !stato.disponibile;
    $("schermo-nota").textContent = stato.disponibile ? "Disponibile su questo computer." : "Non disponibile qui. " + (stato.motivo || "");
    if (!stato.disponibile) return;
    $("pref-schermo-remoto").checked = !!stato.attivo;
    const linkNota = $("schermo-link-nota"), qr = $("schermo-qr");
    if (stato.attivo && !stato.telefono_attivo) {
      linkNota.hidden = false;
      linkNota.textContent = 'Accendi anche "Usa Jack dal telefono" qui sopra (e riapri Jack) per potertici collegare.';
      qr.hidden = true;
    } else if (stato.attivo && stato.qr) {
      linkNota.hidden = false;
      linkNota.textContent = "Sul telefono (stessa Wi-Fi), accedi a Jack e apri /schermo-remoto, oppure inquadra il codice:";
      qr.innerHTML = stato.qr;
      qr.hidden = false;
    } else {
      linkNota.hidden = true;
      qr.hidden = true;
    }
  }
  $("pref-schermo-remoto").addEventListener("change", async (e) => {
    const r = await api("/api/schermo/imposta", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ attivo: e.target.checked }) });
    if (!r.ok) { e.target.checked = !e.target.checked; avviso(await erroreDa(r)); }
    await caricaSchermo();
  });

  // Promemoria/notifiche push (disponibili su qualsiasi dispositivo col browser aperto almeno una volta)
  function base64UrlABuffer(base64Url) {
    const padding = "=".repeat((4 - (base64Url.length % 4)) % 4);
    const base64 = (base64Url + padding).replace(/-/g, "+").replace(/_/g, "/");
    const raw = atob(base64);
    const buffer = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) buffer[i] = raw.charCodeAt(i);
    return buffer;
  }
  async function caricaPush() {
    const disponibile = "serviceWorker" in navigator && "PushManager" in window;
    $("push-blocco").hidden = !disponibile;
    if (!disponibile) {
      $("push-nota").textContent = "Il tuo browser non supporta le notifiche push.";
      return;
    }
    const r = await api("/api/push/stato");
    const stato = r.ok ? await r.json() : { disponibile: false };
    if (!stato.disponibile) {
      $("push-blocco").hidden = true;
      $("push-nota").textContent = "Non ancora configurate su questo server.";
      return;
    }
    $("push-nota").textContent = "Puoi avere promemoria anche quando Jack è chiuso.";
    try {
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.getSubscription();
      $("pref-notifiche-push").checked = !!sub && Notification.permission === "granted";
    } catch {
      $("pref-notifiche-push").checked = false;
    }
  }
  $("pref-notifiche-push").addEventListener("change", async (e) => {
    const checkbox = e.target;
    if (checkbox.checked) {
      try {
        const permesso = await Notification.requestPermission();
        if (permesso !== "granted") {
          checkbox.checked = false;
          avviso("Permesso negato: puoi cambiarlo nelle impostazioni del browser.");
          return;
        }
        const r = await api("/api/push/stato");
        const stato = await r.json();
        const reg = await navigator.serviceWorker.ready;
        const sub = await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: base64UrlABuffer(stato.chiave_pubblica),
        });
        // Se il server non riesce a registrare la sub, rollback locale: altrimenti
        // il browser resta iscritto a push "fantasma" che nessuno gli manderà mai,
        // e il checkbox mostrerebbe "attivo" al prossimo giro senza esserlo davvero.
        const rSub = await api("/api/push/sottoscrivi", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(sub.toJSON()),
        });
        if (!rSub.ok) {
          try { await sub.unsubscribe(); } catch {}
          throw new Error(await erroreDa(rSub));
        }
      } catch (err) {
        checkbox.checked = false;
        avviso("Non sono riuscito ad attivare le notifiche: " + (err?.message || err));
      }
    } else {
      try {
        const reg = await navigator.serviceWorker.ready;
        const sub = await reg.pushManager.getSubscription();
        if (sub) {
          // Avviso prima il server: se non avvisassi il server e unsubscribe locale
          // riuscisse, mi troverei notifiche fantasma che il server continua a
          // provare a consegnare, finche' non falliscono e lui le toglie da solo.
          await api("/api/push/annulla", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ endpoint: sub.endpoint }),
          });
          await sub.unsubscribe();
        }
      } catch {
        /* se non riesce a disiscriversi dal lato browser, va bene: la prossima notifica fallirà e verrà rimossa da sola */
      }
    }
  });

  // Controllo del computer (solo app installata sul PC, account sviluppatore)
  let statoPc = null;
  const NOTE_CONFERMA = {
    rischiose: "Jack apre siti, cartelle, legge e cerca file senza chiedere. Ti chiede conferma prima di modificare o creare file e di avviare programmi.",
    sempre: "Jack ti chiede conferma prima di ogni azione che compie sul computer (tranne leggere e cercare file).",
    mai: "Jack agisce subito, senza chiedere. Le modifiche ai file hanno comunque una copia di sicurezza.",
  };
  async function caricaPc() {
    const r = await api("/api/pc/stato");
    if (!r.ok) return;
    statoPc = await r.json();
    renderPc();
  }
  function renderPc() {
    if (!statoPc) return;
    $("pc-blocco").hidden = !statoPc.disponibile;
    $("pc-nota").textContent = statoPc.disponibile
      ? "Disponibile su questo computer."
      : "Non disponibile qui. " + (statoPc.motivo || "");
    if (!statoPc.disponibile || !prefs) return;
    $("pref-controllo_pc").checked = !!prefs.controllo_pc;
    $("automodifica-blocco").hidden = !statoPc.proprietario;
    $("pref-jack_modifica_se_stesso").checked = !!prefs.jack_modifica_se_stesso;
    mostraSegmenti("pref-pc_conferma", prefs.pc_conferma);
    $("pc-conferma-nota").textContent = NOTE_CONFERMA[prefs.pc_conferma] || "";
    $("pc-cartelle-nota").textContent = statoPc.cartelle_predefinite
      ? "Per ora sono quelle di sempre (Desktop, Documenti, Download). Aggiungine una e diventa l'elenco che decidi tu."
      : "Jack può leggere e modificare file solo qui dentro.";
    const cont = $("elenco-cartelle-pc");
    cont.innerHTML = "";
    for (const c of statoPc.cartelle) {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.dataset.cartella = c;
      const t = document.createElement("span");
      t.textContent = c;
      chip.appendChild(t);
      const x = document.createElement("button");
      x.type = "button";
      x.title = "Togli " + c;
      x.setAttribute("aria-label", "Togli " + c);
      x.textContent = "×";
      x.addEventListener("click", () => salvaCartelle(statoPc.cartelle.filter((q) => q !== c)));
      chip.appendChild(x);
      cont.appendChild(chip);
    }
    const br = $("pc-browser");
    br.innerHTML = "";
    if (!statoPc.browser.length) br.textContent = "Nessun browser noto trovato: userò quello predefinito.";
    for (const b of statoPc.browser) {
      const riga = document.createElement("div");
      const profili = b.profili.map((p) => p.nome + (p.email ? ` (${p.email})` : "")).join(", ");
      riga.textContent = b.nome + (profili ? ": " + profili : "");
      br.appendChild(riga);
    }
  }
  async function salvaCartelle(elenco) {
    const err = $("cartella-errore");
    err.hidden = true;
    const errore = await salvaPref({ cartelle_pc: elenco });
    if (errore) {
      err.textContent = errore;
      err.hidden = false;
      return false;
    }
    await caricaPc();
    return true;
  }
  $("pref-controllo_pc").addEventListener("change", async (e) => {
    const errore = await salvaPref({ controllo_pc: e.target.checked });
    if (errore) avviso(errore);
    renderPc();
  });
  $("pref-jack_modifica_se_stesso").addEventListener("change", async (e) => {
    const errore = await salvaPref({ jack_modifica_se_stesso: e.target.checked });
    if (errore) avviso(errore);
    renderPc();
  });
  for (const b of $("pref-pc_conferma").children) {
    b.addEventListener("click", async () => {
      const errore = await salvaPref({ pc_conferma: b.dataset.val });
      if (errore) avviso(errore);
      renderPc();
    });
  }
  async function aggiungiCartella(valore) {
    valore = (valore || "").trim();
    if (!valore) return;
    if (await salvaCartelle([...statoPc.cartelle, valore])) $("cartella-nuova").value = "";
  }
  $("btn-aggiungi-cartella").addEventListener("click", () => aggiungiCartella($("cartella-nuova").value));
  $("cartella-nuova").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      aggiungiCartella($("cartella-nuova").value);
    }
  });
  $("btn-scegli-cartella").addEventListener("click", async () => {
    const r = await api("/api/pc/scegli-cartella", { method: "POST" });
    if (!r.ok) {
      const err = $("cartella-errore");
      err.textContent = await erroreDa(r);
      err.hidden = false;
      return;
    }
    const { percorso } = await r.json();
    if (percorso) aggiungiCartella(percorso);
  });
  caricaPc();

  function renderApp() {
    const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const suQuestoPc = ["127.0.0.1", "localhost"].includes(location.hostname);
    $("app-stato").textContent = suQuestoPc
      ? "Su questo computer Jack si apre dall'icona «Jack» sul desktop (creata da installa_jack.bat): una finestra tutta sua, senza barra del browser."
      : standalone
      ? "Stai già usando Jack come app."
      : promptInstalla
      ? "Puoi installarlo con un tocco: avrai l'icona e una finestra tutta sua."
      : "Dal menu del browser scegli «Installa app» (oppure «Aggiungi alla schermata Home»). Su Windows, con installa_jack.bat, trovi l'icona sul desktop.";
    $("btn-installa-app").hidden = !(promptInstalla && !standalone) || suQuestoPc;
    $("app-dati").textContent = memoriaPersistente
      ? "In modo permanente: chat, account e memoria restano anche dopo aver chiuso o riavviato Jack."
      : "Attenzione: Jack non ha un database né il salvataggio locale attivo, quindi chat e account si perdono quando il programma si riavvia.";
  }
})();
