const messaggiEl = document.getElementById("messaggi");
const formEl = document.getElementById("form-invio");
const inputEl = document.getElementById("input-messaggio");
const btnVoce = document.getElementById("btn-voce");
const btnMic = document.getElementById("btn-mic");
const btnAllega = document.getElementById("btn-allega");
const inputFile = document.getElementById("input-file");
const allegatoAnteprima = document.getElementById("allegato-anteprima");
const allegatoNome = document.getElementById("allegato-nome");
const btnRimuoviAllegato = document.getElementById("btn-rimuovi-allegato");
const btnInvia = document.getElementById("btn-invia");
const sidebar = document.getElementById("sidebar");
const overlaySidebar = document.getElementById("overlay-sidebar");
const btnMenu = document.getElementById("btn-menu");
const btnNuovaChat = document.getElementById("btn-nuova-chat");
const elencoConversazioniEl = document.getElementById("elenco-conversazioni");

let conversazioneAttivaId = null;
// Quanti messaggi ha la conversazione aperta (serve per sapere "la posizione" di un
// messaggio quando lo si modifica o si rigenera la risposta).
let numMessaggi = 0;
let conversazioni = [];
const isMobile = () => window.matchMedia("(max-width: 760px)").matches;

// --- Barra laterale ---

function apriSidebar() {
  sidebar.classList.remove("chiusa");
  if (isMobile()) overlaySidebar.hidden = false;
}
function chiudiSidebar() {
  sidebar.classList.add("chiusa");
  overlaySidebar.hidden = true;
}
btnMenu.addEventListener("click", () => {
  sidebar.classList.contains("chiusa") ? apriSidebar() : chiudiSidebar();
});
overlaySidebar.addEventListener("click", chiudiSidebar);
if (isMobile()) chiudiSidebar();

function renderizzaConversazioni() {
  elencoConversazioniEl.innerHTML = "";
  for (const conv of conversazioni) {
    const voce = document.createElement("div");
    voce.className = "voce-conversazione" + (conv.id === conversazioneAttivaId ? " attiva" : "");
    voce.dataset.id = conv.id;

    const titolo = document.createElement("span");
    titolo.className = "titolo-conv";
    titolo.textContent = conv.title;
    voce.appendChild(titolo);

    const azioni = document.createElement("div");
    azioni.className = "azioni-conversazione";

    const btnRinomina = document.createElement("button");
    btnRinomina.type = "button";
    btnRinomina.title = "Rinomina";
    btnRinomina.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/></svg>';
    btnRinomina.addEventListener("click", (e) => {
      e.stopPropagation();
      avviaRinomina(conv, titolo);
    });

    const btnElimina = document.createElement("button");
    btnElimina.type = "button";
    btnElimina.title = "Elimina";
    btnElimina.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>';
    btnElimina.addEventListener("click", (e) => {
      e.stopPropagation();
      eliminaConversazione(conv.id);
    });

    azioni.append(btnRinomina, btnElimina);
    voce.appendChild(azioni);

    voce.addEventListener("click", () => apriConversazione(conv.id));
    elencoConversazioniEl.appendChild(voce);
  }
}

function avviaRinomina(conv, spanTitolo) {
  const input = document.createElement("input");
  input.type = "text";
  input.value = conv.title;
  spanTitolo.replaceWith(input);
  input.focus();
  input.select();

  const salva = async () => {
    const nuovoTitolo = input.value.trim();
    if (nuovoTitolo && nuovoTitolo !== conv.title) {
      await fetch(`/api/conversations/${conv.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: nuovoTitolo }),
      });
      conv.title = nuovoTitolo;
    }
    renderizzaConversazioni();
  };
  input.addEventListener("blur", salva);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") input.blur();
    if (e.key === "Escape") { input.value = conv.title; input.blur(); }
  });
}

async function eliminaConversazione(convId) {
  if (!confirm("Eliminare questa conversazione? Non si può annullare.")) return;
  await fetch(`/api/conversations/${convId}`, { method: "DELETE" });
  conversazioni = conversazioni.filter((c) => c.id !== convId);
  if (conversazioneAttivaId === convId) {
    if (conversazioni.length > 0) {
      await apriConversazione(conversazioni[0].id);
    } else {
      await nuovaConversazione();
    }
  } else {
    renderizzaConversazioni();
  }
}

async function caricaElencoConversazioni() {
  const r = await fetch("/api/conversations");
  if (!r.ok) return;
  const dati = await r.json();
  conversazioni = dati.conversations || [];
}

async function apriConversazione(convId) {
  conversazioneAttivaId = convId;
  numMessaggi = 0;
  renderizzaConversazioni();
  messaggiEl.innerHTML = "";
  const r = await fetch(`/api/conversations/${convId}/messages`);
  if (r.ok) {
    const dati = await r.json();
    dati.messages.forEach((m, i) => aggiungiMessaggio(m.role, m.content, i));
    numMessaggi = dati.messages.length;
    aggiornaPulsantiRigenera();
  }
  if (isMobile()) chiudiSidebar();
}

async function nuovaConversazione() {
  const r = await fetch("/api/conversations", { method: "POST" });
  const conv = await r.json();
  conversazioni.unshift(conv);
  conversazioneAttivaId = conv.id;
  numMessaggi = 0;
  messaggiEl.innerHTML = "";
  renderizzaConversazioni();
  if (isMobile()) chiudiSidebar();
  inputEl.focus();
}
btnNuovaChat.addEventListener("click", nuovaConversazione);

// --- Messaggi ---

// Marker dei media generati da Jack: ![media](/media/<id>.<ext>)
const RE_MEDIA = /!\[[^\]]*\]\((\/media\/[A-Za-z0-9._-]+)\)/g;

function aggiungiContenutoTesto(div, testo) {
  // Inserisce il testo mostrando come <img>/<video> i marker /media/...,
  // e tutto il resto come testo semplice (niente HTML, per sicurezza).
  let ultimo = 0;
  let m;
  RE_MEDIA.lastIndex = 0;
  let haMedia = false;
  while ((m = RE_MEDIA.exec(testo)) !== null) {
    haMedia = true;
    const prima = testo.slice(ultimo, m.index).trim();
    if (prima) {
      const p = document.createElement("div");
      p.className = "testo-msg";
      p.textContent = prima;
      div.appendChild(p);
    }
    const url = m[1];
    const estensione = url.split(".").pop().toLowerCase();
    if (["mp4", "webm"].includes(estensione)) {
      const v = document.createElement("video");
      v.src = url;
      v.controls = true;
      v.className = "media-generato";
      div.appendChild(v);
    } else {
      const img = document.createElement("img");
      img.src = url;
      img.className = "media-generato";
      img.loading = "lazy";
      div.appendChild(img);
    }
    ultimo = m.index + m[0].length;
  }
  const resto = testo.slice(ultimo).trim();
  if (resto || !haMedia) {
    const p = document.createElement("div");
    p.className = "testo-msg";
    p.textContent = haMedia ? resto : testo;
    if (p.textContent) div.appendChild(p);
  }
}

// Un messaggio con un allegato (foto, PDF, vocale...) non si può modificare né
// rigenerare: il file non viene conservato, quindi non si potrebbe rimandare.
const RE_CON_ALLEGATO = /^(\[[^\]]*(allegat|vocale)[^\]]*\]|📎)/;

function creaPulsanteAzione(etichetta, titolo, onClick) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn-azione-msg";
  b.textContent = etichetta;
  b.title = titolo;
  b.setAttribute("aria-label", titolo);
  b.addEventListener("click", onClick);
  return b;
}

function aggiungiMessaggio(ruolo, testo, indice) {
  const tipo = ruolo === "user" ? "utente" : ruolo === "assistant" ? "jack" : "errore";
  const riga = document.createElement("div");
  riga.className = "riga " + tipo;
  if (indice !== undefined) riga.dataset.indice = String(indice);
  const div = document.createElement("div");
  div.className = "msg";
  aggiungiContenutoTesto(div, testo || "");
  if (ruolo === "user" && indice !== undefined && !RE_CON_ALLEGATO.test(testo || "")) {
    riga.dataset.testo = testo;
    riga.appendChild(creaPulsanteAzione("✎", "Modifica il messaggio", () => avviaModificaMessaggio(riga)));
  }
  riga.appendChild(div);
  messaggiEl.appendChild(riga);
  messaggiEl.scrollTop = messaggiEl.scrollHeight;
  return div;
}

// Il pulsante "rigenera" compare solo sull'ultima risposta di Jack.
function aggiornaPulsantiRigenera() {
  messaggiEl.querySelectorAll(".btn-rigenera").forEach((b) => b.remove());
  const righe = Array.from(messaggiEl.querySelectorAll(".riga"));
  const ultima = righe[righe.length - 1];
  if (!ultima || !ultima.classList.contains("jack")) return;
  const precedente = righe[righe.length - 2];
  if (!precedente || precedente.dataset.testo === undefined) return;
  const b = creaPulsanteAzione("↻ Rigenera", "Genera di nuovo la risposta", () => rigeneraRisposta(precedente));
  b.classList.add("btn-rigenera");
  ultima.querySelector(".msg").appendChild(b);
}

function rimuoviRigheDa(riga) {
  let r = riga;
  while (r) {
    const prossima = r.nextElementSibling;
    r.remove();
    r = prossima;
  }
}

function rigeneraRisposta(rigaUtente) {
  if (inviandoOra) return;
  const testo = rigaUtente.dataset.testo;
  const indice = Number(rigaUtente.dataset.indice);
  rimuoviRigheDa(rigaUtente);
  inviaMessaggio(testo, null, indice);
}

function avviaModificaMessaggio(riga) {
  if (inviandoOra || riga.classList.contains("in-modifica")) return;
  riga.classList.add("in-modifica");
  const msg = riga.querySelector(".msg");
  const originale = riga.dataset.testo;
  msg.style.display = "none";
  riga.querySelector(".btn-azione-msg").style.display = "none";

  const box = document.createElement("div");
  box.className = "box-modifica";
  const area = document.createElement("textarea");
  area.value = originale;
  area.rows = Math.min(8, Math.max(2, originale.split("\n").length + 1));
  const azioni = document.createElement("div");
  azioni.className = "azioni-modifica";
  const annulla = document.createElement("button");
  annulla.type = "button";
  annulla.textContent = "Annulla";
  const invia = document.createElement("button");
  invia.type = "button";
  invia.className = "primario";
  invia.textContent = "Salva e invia";
  azioni.append(annulla, invia);
  box.append(area, azioni);
  riga.appendChild(box);
  area.focus();
  area.setSelectionRange(area.value.length, area.value.length);

  function chiudi() {
    box.remove();
    msg.style.display = "";
    riga.querySelector(".btn-azione-msg").style.display = "";
    riga.classList.remove("in-modifica");
  }
  annulla.addEventListener("click", chiudi);
  const conferma = () => {
    const nuovo = area.value.trim();
    if (!nuovo) return;
    const indice = Number(riga.dataset.indice);
    rimuoviRigheDa(riga);
    inviaMessaggio(nuovo, null, indice);
  };
  invia.addEventListener("click", conferma);
  area.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); conferma(); }
    if (e.key === "Escape") chiudi();
  });
}

let leggiVoceAttivo = false;
btnVoce.addEventListener("click", () => {
  leggiVoceAttivo = !leggiVoceAttivo;
  btnVoce.classList.toggle("attivo", leggiVoceAttivo);
});

function leggiAVoce(testo) {
  if (!leggiVoceAttivo || !("speechSynthesis" in window)) return;
  // Non leggere ad alta voce i marker dei media generati.
  const pulito = (testo || "").replace(RE_MEDIA, "").trim();
  if (!pulito) return;
  const u = new SpeechSynthesisUtterance(pulito);
  u.lang = "it-IT";
  window.speechSynthesis.speak(u);
}

function rimuoviAllegato() {
  inputFile.value = "";
  allegatoAnteprima.hidden = true;
}

function mostraCaricamento() {
  const riga = document.createElement("div");
  riga.className = "riga jack";
  riga.innerHTML = '<div class="msg caricamento"><span></span><span></span><span></span></div>';
  messaggiEl.appendChild(riga);
  messaggiEl.scrollTop = messaggiEl.scrollHeight;
  return riga;
}

function impostaInvioOccupato(occupato) {
  btnInvia.disabled = occupato;
  btnAllega.disabled = occupato;
  inputEl.disabled = occupato;
}

let inviandoOra = false;

// troncaDa: se presente, è la posizione del messaggio dell'utente che si sta
// modificando (o di cui si rigenera la risposta): da lì in poi la conversazione
// viene riscritta.
async function inviaMessaggio(testo, file, troncaDa) {
  const riscrittura = troncaDa !== undefined && troncaDa !== null;
  inviandoOra = true;
  const posizioneUtente = riscrittura ? troncaDa : numMessaggi;
  aggiungiMessaggio(
    "user",
    file ? `📎 ${file.name}${testo ? " — " + testo : ""}` : testo,
    file ? undefined : posizioneUtente
  );
  aggiornaPulsantiRigenera();
  const rigaCaricamento = mostraCaricamento();
  impostaInvioOccupato(true);
  const corpo = new FormData();
  corpo.append("message", testo);
  corpo.append("conversation_id", conversazioneAttivaId || "");
  if (riscrittura) corpo.append("tronca_da", String(troncaDa));
  if (file) corpo.append("file", file);
  try {
    const r = await fetch("/api/chat", { method: "POST", body: corpo });
    const dati = await r.json();
    rigaCaricamento.remove();
    if (!r.ok) {
      if (riscrittura) {
        // Il server non ha toccato nulla: ripristina la conversazione com'era.
        await apriConversazione(conversazioneAttivaId);
      }
      aggiungiMessaggio("errore", dati.error || "Errore sconosciuto");
      return;
    }
    numMessaggi = posizioneUtente + 2;
    if (dati.conversation_id && dati.conversation_id !== conversazioneAttivaId) {
      conversazioneAttivaId = dati.conversation_id;
    }
    if (dati.title) {
      const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
      if (conv) conv.title = dati.title;
      else conversazioni.unshift({ id: conversazioneAttivaId, title: dati.title });
      renderizzaConversazioni();
    }
    aggiungiMessaggio("assistant", dati.reply, posizioneUtente + 1);
    aggiornaPulsantiRigenera();
    leggiAVoce(dati.reply);
    if (dati.azione_in_sospeso) apriConfermaAzione(dati.azione_in_sospeso);
  } catch (e) {
    rigaCaricamento.remove();
    if (riscrittura) await apriConversazione(conversazioneAttivaId);
    aggiungiMessaggio("errore", "Errore di rete: " + e.message);
  } finally {
    inviandoOra = false;
    impostaInvioOccupato(false);
    inputEl.focus();
  }
}

btnAllega.addEventListener("click", () => inputFile.click());

inputFile.addEventListener("change", () => {
  const file = inputFile.files[0];
  if (!file) return;
  allegatoNome.textContent = file.name;
  allegatoAnteprima.hidden = false;
});

btnRimuoviAllegato.addEventListener("click", rimuoviAllegato);

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const testo = inputEl.value.trim();
  const file = inputFile.files[0] || null;
  if (!testo && !file) return;
  inputEl.value = "";
  inviaMessaggio(testo, file);
  rimuoviAllegato();
});

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

// Riconoscimento vocale (microfono) - Web Speech API, gratis, lato browser.
const SpeechRecognitionImpl = window.SpeechRecognition || window.webkitSpeechRecognition;
let riconoscimento = null;
let ascoltoAttivo = false;

if (SpeechRecognitionImpl) {
  riconoscimento = new SpeechRecognitionImpl();
  riconoscimento.lang = "it-IT";
  riconoscimento.interimResults = false;

  riconoscimento.onresult = (event) => {
    const testo = event.results[0][0].transcript;
    inputEl.value = testo;
  };
  riconoscimento.onend = () => {
    ascoltoAttivo = false;
    btnMic.classList.remove("attivo");
  };
  riconoscimento.onerror = () => {
    ascoltoAttivo = false;
    btnMic.classList.remove("attivo");
  };

  btnMic.addEventListener("click", () => {
    if (ascoltoAttivo) {
      riconoscimento.stop();
      return;
    }
    ascoltoAttivo = true;
    btnMic.classList.add("attivo");
    riconoscimento.start();
  });
} else {
  btnMic.disabled = true;
  btnMic.title = "Riconoscimento vocale non supportato da questo browser (prova Chrome/Edge)";
}

// --- Pannello Aspetto ---

const overlayImpostazioni = document.getElementById("overlay-impostazioni");
const btnImpostazioni = document.getElementById("btn-impostazioni");
const btnChiudiImpostazioni = document.getElementById("btn-chiudi-impostazioni");
const temiPresetEl = document.getElementById("temi-preset");
const inputColoreAccento = document.getElementById("colore-accento");
const inputColoreSfondo = document.getElementById("colore-sfondo");
const selectFont = document.getElementById("scelta-font");
const inputDimensioneTesto = document.getElementById("dimensione-testo");
const scelteDensita = document.getElementById("scelta-densita");
const scelteForma = document.getElementById("scelta-forma");
const btnRipristina = document.getElementById("btn-ripristina");

let impostazioniAspetto = caricaAspetto();

function renderizzaPannelloAspetto() {
  temiPresetEl.innerHTML = "";
  for (const [chiave, tema] of Object.entries(TEMI_PRESET)) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tema-swatch" + (impostazioniAspetto.preset === chiave ? " selezionato" : "");
    btn.innerHTML = `<span class="pallino" style="background:${tema.accento}"></span>${tema.nome}`;
    btn.addEventListener("click", () => {
      impostazioniAspetto.preset = chiave;
      impostazioniAspetto.accento = tema.accento;
      impostazioniAspetto.sfondo = tema.sfondo;
      aggiornaEApplica();
    });
    temiPresetEl.appendChild(btn);
  }
  inputColoreAccento.value = impostazioniAspetto.accento;
  inputColoreSfondo.value = impostazioniAspetto.sfondo;
  selectFont.value = impostazioniAspetto.font;
  inputDimensioneTesto.value = impostazioniAspetto.dimensione;

  for (const btn of scelteDensita.children) {
    btn.classList.toggle("selezionato", btn.dataset.val === impostazioniAspetto.densita);
  }
  for (const btn of scelteForma.children) {
    btn.classList.toggle("selezionato", btn.dataset.val === impostazioniAspetto.forma);
  }
}

function aggiornaEApplica() {
  applicaAspetto(impostazioniAspetto);
  salvaAspetto(impostazioniAspetto);
  renderizzaPannelloAspetto();
}

btnImpostazioni.addEventListener("click", () => {
  renderizzaPannelloAspetto();
  aggiornaRigaUtilizzo();
  overlayImpostazioni.hidden = false;
});
btnChiudiImpostazioni.addEventListener("click", () => (overlayImpostazioni.hidden = true));
overlayImpostazioni.addEventListener("click", (e) => {
  if (e.target === overlayImpostazioni) overlayImpostazioni.hidden = true;
});

inputColoreAccento.addEventListener("input", () => {
  impostazioniAspetto.accento = inputColoreAccento.value;
  impostazioniAspetto.preset = "";
  aggiornaEApplica();
});
inputColoreSfondo.addEventListener("input", () => {
  impostazioniAspetto.sfondo = inputColoreSfondo.value;
  impostazioniAspetto.preset = "";
  aggiornaEApplica();
});
selectFont.addEventListener("change", () => {
  impostazioniAspetto.font = selectFont.value;
  aggiornaEApplica();
});
inputDimensioneTesto.addEventListener("input", () => {
  impostazioniAspetto.dimensione = parseFloat(inputDimensioneTesto.value);
  aggiornaEApplica();
});
for (const btn of scelteDensita.children) {
  btn.addEventListener("click", () => {
    impostazioniAspetto.densita = btn.dataset.val;
    aggiornaEApplica();
  });
}
for (const btn of scelteForma.children) {
  btn.addEventListener("click", () => {
    impostazioniAspetto.forma = btn.dataset.val;
    aggiornaEApplica();
  });
}
btnRipristina.addEventListener("click", () => {
  impostazioniAspetto = { ...PREDEFINITI };
  aggiornaEApplica();
});

// --- Conferma di un'azione di gestione account (password dello sviluppatore) ---

const overlayConferma = document.getElementById("overlay-conferma");
const confermaTitolo = document.getElementById("conferma-titolo");
const confermaPasswordInput = document.getElementById("conferma-password");
const confermaErrore = document.getElementById("conferma-errore");
const btnConfermaAnnulla = document.getElementById("btn-conferma-annulla");
const btnConfermaOk = document.getElementById("btn-conferma-ok");

let azioneInSospeso = null;

function apriConfermaAzione(azione) {
  azioneInSospeso = azione;
  confermaTitolo.textContent = azione.descrizione || "Confermi?";
  confermaPasswordInput.value = "";
  confermaErrore.hidden = true;
  overlayConferma.hidden = false;
  confermaPasswordInput.focus();
}

function chiudiConfermaAzione() {
  overlayConferma.hidden = true;
  azioneInSospeso = null;
}

btnConfermaAnnulla.addEventListener("click", chiudiConfermaAzione);

async function confermaAzione() {
  if (!azioneInSospeso) return;
  const password = confermaPasswordInput.value;
  if (!password) return;
  btnConfermaOk.disabled = true;
  try {
    const r = await fetch("/api/conferma-azione", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: azioneInSospeso.id, password }),
    });
    const dati = await r.json();
    if (!r.ok) {
      confermaErrore.textContent = dati.error || "Errore";
      confermaErrore.hidden = false;
      return;
    }
    chiudiConfermaAzione();
    aggiungiMessaggio("assistant", dati.reply);
  } finally {
    btnConfermaOk.disabled = false;
  }
}
btnConfermaOk.addEventListener("click", confermaAzione);
confermaPasswordInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") confermaAzione();
});

// --- Cambio password obbligatorio (solo la prima volta, password provvisoria) ---

const overlayNuovaPassword = document.getElementById("overlay-nuova-password");
const inputNuovaPassword = document.getElementById("nuova-password");
const nuovaPasswordErrore = document.getElementById("nuova-password-errore");
const btnNuovaPasswordOk = document.getElementById("btn-nuova-password-ok");

btnNuovaPasswordOk.addEventListener("click", async () => {
  const password = inputNuovaPassword.value;
  if (password.length < 4) {
    nuovaPasswordErrore.textContent = "Minimo 4 caratteri.";
    nuovaPasswordErrore.hidden = false;
    return;
  }
  const r = await fetch("/api/imposta-password", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password }),
  });
  if (!r.ok) {
    const dati = await r.json();
    nuovaPasswordErrore.textContent = dati.error || "Errore";
    nuovaPasswordErrore.hidden = false;
    return;
  }
  overlayNuovaPassword.hidden = true;
  if (!statoAccount.email) apriPromptEmail();
});

// --- Email di recupero (chiesta una volta sola, subito dopo il cambio password) ---

const overlayEmail = document.getElementById("overlay-email");
const inputEmailRecupero = document.getElementById("input-email-recupero");
const emailRecuperoErrore = document.getElementById("email-recupero-errore");
const btnEmailDopo = document.getElementById("btn-email-dopo");
const btnEmailOk = document.getElementById("btn-email-ok");

function apriPromptEmail() {
  inputEmailRecupero.value = "";
  emailRecuperoErrore.hidden = true;
  overlayEmail.hidden = false;
}

btnEmailDopo.addEventListener("click", () => (overlayEmail.hidden = true));
btnEmailOk.addEventListener("click", async () => {
  const email = inputEmailRecupero.value.trim();
  const r = await fetch("/api/mia-email", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  const dati = await r.json();
  if (!r.ok) {
    emailRecuperoErrore.textContent = dati.error || "Errore";
    emailRecuperoErrore.hidden = false;
    return;
  }
  statoAccount.email = email;
  overlayEmail.hidden = true;
});

// --- Il tuo account (utilizzo + email) nel pannello Aspetto ---

const utilizzoOggiEl = document.getElementById("utilizzo-oggi");
const accountEmailInput = document.getElementById("account-email");
const accountEmailErrore = document.getElementById("account-email-errore");
const btnSalvaEmail = document.getElementById("btn-salva-email");

function formattaDurata(secondi) {
  const minuti = Math.round(secondi / 60);
  if (minuti < 1) return "meno di un minuto";
  if (minuti < 60) return `${minuti} min`;
  return `${Math.floor(minuti / 60)}h ${minuti % 60}min`;
}

async function aggiornaRigaUtilizzo() {
  const r = await fetch("/api/mio-utilizzo");
  if (!r.ok) return;
  const dati = await r.json();
  const limite = dati.limite_messaggi_giorno
    ? ` · ${dati.messaggi_oggi}/${dati.limite_messaggi_giorno} messaggi`
    : ` · ${dati.messaggi_oggi} messaggi`;
  utilizzoOggiEl.textContent = `Oggi hai usato Jack per ${formattaDurata(dati.secondi_oggi)}${limite}`;
  accountEmailInput.value = dati.email || "";
}

btnSalvaEmail.addEventListener("click", async () => {
  const email = accountEmailInput.value.trim();
  accountEmailErrore.hidden = true;
  const r = await fetch("/api/mia-email", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  const dati = await r.json();
  if (!r.ok) {
    accountEmailErrore.textContent = dati.error || "Errore";
    accountEmailErrore.hidden = false;
    return;
  }
  statoAccount.email = email;
});

// --- Avvio ---
let statoAccount = {};

(async function avvio() {
  try {
    const r = await fetch("/api/whoami");
    if (r.ok) {
      statoAccount = await r.json();
      if (statoAccount.ruolo === "sviluppatore") document.getElementById("link-admin").hidden = false;
      if (statoAccount.deve_cambiare_password) {
        inputNuovaPassword.value = "";
        nuovaPasswordErrore.hidden = true;
        overlayNuovaPassword.hidden = false;
      }
    }
  } catch {
    /* whoami non disponibile: si continua comunque, senza le funzioni legate all'account */
  }

  await caricaElencoConversazioni();
  if (conversazioni.length > 0) {
    await apriConversazione(conversazioni[0].id);
  } else {
    await nuovaConversazione();
  }
})();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/static/sw.js").catch(() => {});
}
