// Chat (4/5): allegati, pensiero, coda, invio con risposta in diretta, dettatura, menu utente. Le parti si caricano in ordine.
// Svuota tutti gli allegati scelti e libera gli URL temporanei delle miniature
// (altrimenti ogni file scelto rimane in memoria finche' non si ricarica la pagina).
function rimuoviAllegato() {
  for (const f of fileInAttesa) if (f.anteprimaUrl) URL.revokeObjectURL(f.anteprimaUrl);
  fileInAttesa = [];
  inputFile.value = "";
  disegnaAllegati();
}

// Rimuove un singolo allegato dalla lista (X sul chip).
function rimuoviAllegatoSingolo(voce) {
  if (voce.anteprimaUrl) URL.revokeObjectURL(voce.anteprimaUrl);
  fileInAttesa = fileInAttesa.filter((f) => f !== voce);
  disegnaAllegati();
}

const IC_CHIUDI = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
const IC_FILE = '<svg viewBox="0 0 24 24" class="icona" fill="none" stroke="currentColor"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>';

// Mette in riga i chip degli allegati in attesa. Ognuno si crea una volta sola e resta quello: rifacendoli tutti a ogni
// foto pronta, dieci foto erano cento miniature e ogni video si riapriva da capo (su iPhone la pagina andava a scatti).
function disegnaAllegati() {
  const chip = fileInAttesa.map((f) => (f.chip ||= creaChip(f)));
  for (const c of [...allegatoAnteprima.children]) if (!chip.includes(c)) c.remove();
  chip.forEach((c, i) => { if (allegatoAnteprima.children[i] !== c) allegatoAnteprima.insertBefore(c, allegatoAnteprima.children[i] || null); });
  allegatoAnteprima.hidden = !chip.length;
}
function creaChip(f) {
  const chip = document.createElement("div");
  chip.className = "chip-allegato" + (f.tipo === "documento" ? " documento" : "");
  chip.title = f.file.name;
  if (f.tipo === "immagine") {
    const img = document.createElement("img");
    img.decoding = "async";
    if (f.anteprimaUrl) img.src = f.anteprimaUrl;
    else chip.classList.add("in-preparazione");
    img.alt = f.file.name;
    chip.appendChild(img);
  } else if (f.tipo === "video") {
    const v = document.createElement("video");
    v.muted = true;
    v.playsInline = true;
    v.preload = "metadata"; // solo l'inizio, anche per un video da 2 GB: la durata e il primo fotogramma
    if (f.file instanceof Blob) {
      // (un video registrato nel browser dice quanto dura solo dopo un momento: per questo si ascolta anche il cambio)
      const durata = () => {
        if (!Number.isFinite(v.duration) || DURATE_VIDEO.get(f.file) === v.duration) return;
        DURATE_VIDEO.set(f.file, v.duration);
        if (fileInAttesa.includes(f)) scartaNonPermessi();
      };
      v.addEventListener("loadedmetadata", durata);
      v.addEventListener("durationchange", durata);
    }
    v.src = f.anteprimaUrl + "#t=0.001"; // senza, su iPhone la miniatura resta nera
    chip.appendChild(v);
  } else {
    const icona = document.createElement("span");
    icona.className = "icona-doc";
    icona.innerHTML = IC_FILE;
    const nome = document.createElement("span");
    nome.className = "nome-doc";
    nome.textContent = f.file.name;
    chip.append(icona, nome);
  }
  // Un tocco la apre grande: da li' si scorrono le altre da mandare, e si tolgono.
  if (f.tipo === "immagine" || f.tipo === "video") {
    chip.classList.add("si-apre");
    chip.tabIndex = 0;
    chip.setAttribute("role", "button");
    chip.setAttribute("aria-label", f.tipo === "video" ? "Video" : "Foto");
    chip.addEventListener("keydown", (e) => { if (e.target === chip && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); chip.click(); } });
    chip.addEventListener("click", (e) => {
      if (e.target.closest(".btn-chiudi-chip") || !f.anteprimaUrl) return;
      apriOverlayMedia("", f.anteprimaUrl, f.tipo, fileInAttesa.filter((x) => x.anteprimaUrl && (x.tipo === "immagine" || x.tipo === "video"))
        .map((x) => ({ nome: x.file.name, url: x.anteprimaUrl, tipo: x.tipo, qui: x === f, togli: () => rimuoviAllegatoSingolo(x) })));
    });
  }
  const chiudi = document.createElement("button");
  chiudi.type = "button";
  chiudi.className = "btn-chiudi-chip";
  chiudi.title = "Rimuovi";
  chiudi.setAttribute("aria-label", "Rimuovi allegato");
  chiudi.innerHTML = IC_CHIUDI;
  chiudi.addEventListener("click", () => rimuoviAllegatoSingolo(f));
  chip.appendChild(chiudi);
  return chip;
}

// Aggiunge uno o piu' file scelti alla lista degli allegati in attesa (li classifica
// come immagine/video/documento per disegnarli nel modo giusto).
// Le foto grandi si rimpiccioliscono qui, una alla volta: decine di foto intere facevano
// scattare l'app e rendevano l'invio enorme.
const LATO_FOTO = 1600;
const QUALITA_FOTO = 0.82;
// Il lavoro lo fa static/foto-lavoro.js, fuori dalla pagina, che cosi' resta sciolta. Ritorna null se qui non si puo'
// (telefoni vecchi) o non ci riesce: allora si fa nella pagina, come prima.
let lavoroFoto = null;
let numeroFoto = 0;
let riposoFoto = 0;
function riduciFuori(file) {
  if (!window.Worker || !window.OffscreenCanvas) return Promise.resolve(null);
  return new Promise((ok) => {
    const n = ++numeroFoto;
    clearTimeout(riposoFoto);
    const fine = (blob, rotto) => {
      clearTimeout(tempo);
      const mio = lavoroFoto;
      mio?.removeEventListener("message", arriva);
      mio?.removeEventListener("error", guasto);
      const spegni = () => { mio?.terminate(); if (lavoroFoto === mio) lavoroFoto = null; };
      if (rotto) spegni();
      else riposoFoto = setTimeout(spegni, 15000); // finite le foto, la memoria si libera
      ok(blob || null);
    };
    const arriva = (e) => { if (e.data.n === n) fine(e.data.blob); };
    const guasto = () => fine(null, true);
    const tempo = setTimeout(guasto, 20000);
    try {
      lavoroFoto ||= new Worker("/static/foto-lavoro.js");
      lavoroFoto.addEventListener("message", arriva);
      lavoroFoto.addEventListener("error", guasto);
      lavoroFoto.postMessage({ n, file, lato: LATO_FOTO, qualita: QUALITA_FOTO });
    } catch { guasto(); }
  });
}
async function riduciQui(file) {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scala = Math.min(1, LATO_FOTO / Math.max(bitmap.width, bitmap.height));
  const tela = document.createElement("canvas");
  tela.width = Math.round(bitmap.width * scala);
  tela.height = Math.round(bitmap.height * scala);
  const penna = tela.getContext("2d");
  penna.fillStyle = "#fff";
  penna.fillRect(0, 0, tela.width, tela.height);
  penna.drawImage(bitmap, 0, 0, tela.width, tela.height);
  bitmap.close();
  return new Promise((ok) => tela.toBlob(ok, "image/jpeg", QUALITA_FOTO));
}
const fotoRidotte = new WeakMap();
let fotoInFila = Promise.resolve();
function alleggerisci(file) {
  if (!/^image\/(jpe?g|png|webp|bmp)$/i.test(file.type) || file.size < 500000) return Promise.resolve(file);
  if (!fotoRidotte.has(file)) {
    const lavoro = fotoInFila.then(async () => {
      try {
        const blob = (await riduciFuori(file)) || (await riduciQui(file));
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
    .catch(() => limitiAllegati)
    .then((d) => { if (!d) limitiInArrivo = null; return d; }); // non sono arrivati: la prossima volta si richiedono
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
    }
    const voce = { file, tipo, anteprimaUrl };
    fileInAttesa.push(voce);
    if (tipo === "immagine") {
      // L'anteprima compare appena la foto e' pronta, gia' leggera.
      alleggerisci(file).then((leggera) => {
        if (!fileInAttesa.includes(voce)) return;
        voce.anteprimaUrl = URL.createObjectURL(leggera);
        if (!voce.chip) return disegnaAllegati();
        voce.chip.querySelector("img").src = voce.anteprimaUrl;
        voce.chip.classList.remove("in-preparazione");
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
    const errore = new Error("Non riesco a caricare gli allegati: riprova.");
    errore.limiteAllegati = true;
    throw errore;
  } finally {
    avanza(null);
  }
  return d.file.map((x) => ({ url: x.url, nome: x.nome }));
}

// Jack si mette al lavoro: la sua riga compare in fondo alla chat, con l'atomo che gira, il tempo e i passaggi (moto.js).
// E' la stessa riga in cui poi scrive la risposta.
function mostraCaricamento(giaPassati = 0) {
  window.JackLimite.togliRigaInAttesa();
  const riga = creaPensiero(giaPassati);
  messaggiEl.appendChild(riga);
  accendiAtomo(riga.querySelector(".atomo"));
  return riga;
}

// La squadra di Jack: piu' mani che lavorano insieme, una riga colorata per mano (fino a 8) o un pallino (oltre).
// Arriva tutto lo stato a ogni aggiornamento (al massimo 4 al secondo); si toccano solo le righe cambiate.
function mostraSquadra(rigaCaricamento, dati) {
  let d;
  try { d = JSON.parse(dati); } catch { return; }
  const pensiero = rigaCaricamento.querySelector(".ragiona.vivo");
  if (!pensiero || !Array.isArray(d.mani) || !d.mani.length) return;
  let box = pensiero.querySelector(".squadra");
  if (!box) {
    box = document.createElement("div");
    box.className = "squadra";
    box.innerHTML = '<div class="squadra-testa"></div><div class="squadra-mani"></div>';
    pensiero.appendChild(box);
  }
  const tutte = d.mani.length;
  const finite = d.mani.filter((m) => m.stato === "fatto" || m.stato === "fallito").length;
  box.querySelector(".squadra-testa").textContent = finite === tutte
    ? `Squadra: ${tutte} mani hanno finito, metto insieme i risultati`
    : `Squadra: ${tutte} mani al lavoro insieme, ${finite} hanno finito`;
  const elenco = box.querySelector(".squadra-mani");
  elenco.classList.toggle("pallini", tutte > 8);
  d.mani.forEach((m, i) => {
    let el = elenco.children[i];
    if (!el) {
      el = document.createElement("div");
      el.className = "squadra-mano";
      el.innerHTML = '<span class="squadra-punto"></span><span class="squadra-titolo"></span><span class="squadra-passo"></span>';
      elenco.appendChild(el);
    }
    const chiave = `${m.stato}|${m.titolo}|${m.passo}`;
    if (el.dataset.k === chiave) return;
    el.dataset.k = chiave;
    el.dataset.stato = m.stato;
    el.style.setProperty("--colore", /^#[0-9a-f]{6}$/i.test(m.colore) ? m.colore : "var(--accento)");
    const passo = m.stato === "fatto" ? "Fatto" : m.stato === "attesa" ? "In attesa" : (m.passo || "Al lavoro");
    el.querySelector(".squadra-titolo").textContent = m.titolo;
    el.querySelector(".squadra-passo").textContent = passo;
    el.title = `${m.titolo}: ${passo}`;
  });
  if (!sottoLaVoce()) Fondo.accompagna();
}

function impostaInvioOccupato(occupato, fermabile) {
  btnInvia.classList.toggle("stop", !!(occupato && fermabile));
  // Mentre si preparano gli allegati il pulsante resta al suo posto (prima spariva e al suo posto c'era
  // «Parla con Jack»: il secondo tocco apriva la voce).
  btnInvia.classList.toggle("occupato", !!occupato);
  formEl.classList.toggle("occupata", !!occupato);
  btnInvia.title = occupato && fermabile ? "Ferma la risposta (o scrivi e invia: si accoda)" : "Invia";
  btnAllega.disabled = occupato;
  // Accende le animazioni "accelerate" del logo (vedi style.css: body.scrivendo).
  document.body.classList.toggle("scrivendo", !!occupato);
}

// Messaggi scritti mentre Jack sta ancora rispondendo: aspettano in fila, si vedono uno per uno
// sopra la casella e partono da soli appena finisce. Ognuno si puo' mandare subito, riprendere o togliere.
let codaMessaggi = [];
// «fai veloce», «più veloce», «sbrigati», «accelera»...: messaggi brevi, solo quelli (non una richiesta nuova)
const RE_VELOCE = /^\s*(dai[,!\s]*)?(fai|vai|fallo|più|piu|un po'|un po)?\s*(veloce|in fretta|presto|più in fretta|piu in fretta)\s*[!.]*\s*$|^\s*(sbrigati|accelera|velocizza|fai presto)\s*[!.]*\s*$/i;

function aggiornaCodaMessaggio() {
  const box = document.getElementById("coda-messaggio");
  box.hidden = !codaMessaggi.length;
  // Si dice chiaro che il messaggio e' arrivato e quando parte (21/12: sembrava che non si potesse mandare niente).
  const titolo = document.createElement("div");
  titolo.className = "coda-titolo";
  titolo.textContent = codaMessaggi.length > 1 ? "In fila: partono quando Jack finisce" : "In fila: parte quando Jack finisce";
  box.replaceChildren(titolo, ...codaMessaggi.map((m) => {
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
    ora.textContent = "Ferma e invia";
    ora.title = "Ferma quello che Jack sta facendo e manda subito questo";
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
  const altrove = codaMessaggi[0].chat && conversazioneAttivaId !== codaMessaggi[0].chat;
  if (altrove) {
    // nel frattempo hai cambiato chat: non li mando in quella sbagliata, e non cancello quello che stai scrivendo
    const fuori = codaMessaggi.filter((m) => m.chat && m.chat !== conversazioneAttivaId);
    codaMessaggi = codaMessaggi.filter((m) => !fuori.includes(m));
    aggiornaCodaMessaggio();
    nellaCasella(fuori.map((m) => m.testo).filter((x) => x && x.trim()).join("\n"), fuori.flatMap((m) => m.files || []));
    return svuotaCodaMessaggi(); // quelli scritti per questa chat partono
  }
  // Parte da dov'e' scritto, sopra la casella, e vola al suo posto come gli altri (animaPartenza).
  segnaPartenzaInvio(document.querySelector("#coda-messaggio .coda-testo"));
  const prossimo = codaMessaggi.shift();
  aggiornaCodaMessaggio();
  prossimoVocale = prossimo.vocale || false;
  inviaMessaggio(prossimo.testo, prossimo.files, null, "", null, true);
}

// Un programma in sottofondo di questa chat e' finito (veglia.py): Jack riparte da solo. Il server lo da' a una pagina sola, una
// volta; quello che stai scrivendo nella casella resta li'.
async function risvegliaJack(convId) {
  if (!APP_CODE || !convId || convId !== conversazioneAttivaId) return;
  if (inviandoOra) { window.addEventListener("jack-invio-finito", () => setTimeout(() => risvegliaJack(convId), 300), { once: true }); return; }
  const r = await fetch("/api/code/risveglio", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat: convId }) }).catch(() => null);
  const testo = r?.ok ? (await r.json()).testo : "";
  if (testo && convId === conversazioneAttivaId) window.inviaMessaggioJack(testo);
}

let inviandoOra = false;
let urlTemporanei = [];

// troncaDa: se presente, è la posizione del messaggio dell'utente che si sta
// modificando (o di cui si rigenera la risposta): da lì in poi la conversazione
// viene riscritta.
// "Seleziona testo": la risposta in un foglio dove si sceglie solo il pezzo che serve
// (sul telefono, tenere premuto dentro una risposta lunga e formattata e' scomodo).
// Nelle espressioni regolari di questo file l'apice rovescio si scrive \x60 (e' lo stesso carattere): scritto
// cosi' com'e' confondeva la raccolta delle frasi da tradurre, che perdeva tutte quelle scritte piu' sotto.
function testoSenzaSimboli(testo) {
  return testo
    .replace(/^\x60{3}[\w+#.-]*\s*$/gm, "")
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/^\s*\|?\s*:?-{2,}[-|:\s]*$/gm, "")
    .replace(/\*\*([^*\n]+)\*\*/g, "$1")
    .replace(/(^|[^*])\*([^*\s][^*\n]*?)\*/g, "$1$2")
    .replace(/\x60([^\x60\n]+)\x60/g, "$1")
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
    if (((testo.slice(0, pos).match(/\x60{3}/g) || []).length % 2) === 0) return pos + 2;
    pos = testo.lastIndexOf("\n\n", pos - 1);
  }
  return da;
}

// L'ultimo pezzo senza i simboli lasciati a meta': una riga fatta solo di "##" o "- ",
// una tabella di cui non e' ancora arrivata la riga "|---|", un grassetto non ancora chiuso.
function codaPulita(pezzo) {
  const righe = pezzo.split("\n");
  const ultima = righe[righe.length - 1];
  if (/^\s*(#{1,6}|[-*+]|\d+[.)]|>|\x60{1,3}[\w+#.-]*|\|)?\s*$/.test(ultima) && righe.length > 1) righe.pop();
  // (anche la riga ``` da sola: finche' non si sa se e' codice o un quiz, non compare niente)
  else if (/^\s*(#{1,6}|[-*+]|\d+[.)]|>|\x60{1,3}[\w+#.-]*)\s*$/.test(ultima)) righe.pop();
  // Una tabella che sta arrivando: l'intestazione si vede quando c'e' tutta la riga |---|, poi una riga alla volta, intera.
  // (Prima, dal momento in cui arrivava |---| alla fine della tabella, si vedeva «| Nome | Prezzo |» con le barrette.)
  let tab = righe.length;
  while (tab > 0 && righe[tab - 1].trim().startsWith("|")) tab--;
  if (tab < righe.length) {
    const intere = righe.length - tab - (pezzo.endsWith("\n") ? 0 : 1);
    righe.length = intere >= 2 ? tab + intere : tab;
  }
  let t = righe.join("\n");
  const coda = righe[righe.length - 1] || "";
  if (((coda.match(/\*\*/g) || []).length % 2) === 1) t += "**";
  else if (((coda.replace(/\*\*/g, "").match(/\*/g) || []).length % 2) === 1 && !/^\s*\*\s/.test(coda)) t += "*";
  if (((coda.replace(/\x60{3}/g, "").match(/\x60/g) || []).length % 2) === 1) t += "`";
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
    // l'ultima riga non e' finita: non apre ne' chiude niente
    if (a < 0) break;
    const riga = testo.slice(pos, a).trim();
    if (aperto) {
      if (/^\x60{3}\s*$/.test(riga)) { aperto = null; chiusoFino = a + 1; }
    } else {
      const m = /^\x60{3}\s*([\w+#.-]*)\s*$/.exec(riga);
      if (m) aperto = { inizio: pos, lingua: m[1], da: a + 1 };
    }
    pos = a + 1;
  }
  codiceAperto.chiusoFino = chiusoFino;
  if (!aperto) return null;
  // L'ultima riga potrebbe essere la chiusura che sta arrivando («`» o «``»): non la si mostra.
  let codice = testo.slice(aperto.da);
  const ultima = codice.slice(codice.lastIndexOf("\n") + 1);
  if (/^\s*\x60{1,3}\s*$/.test(ultima)) codice = codice.slice(0, codice.length - ultima.length);
  return { inizio: aperto.inizio, lingua: aperto.lingua, codice: codice.replace(/\n$/, "") };
}

// --- Jack scrive -----------------------------------------------------------------------------------------------------
// Il testo arriva dalla rete a strappi. A schermo esce a flusso, sempre a parole intere (una parola a meta' in fondo alla
// riga salterebbe a capo appena finisce), e ogni parola affiora in dissolvenza. E' gia' formattato mentre arriva: titoli,
// elenchi, grassetti, tabelle una riga alla volta, codice gia' colorato. La riga e' la stessa dall'inizio alla fine: prima
// il pensiero, poi il testo, poi i pulsanti, che hanno il loro posto da subito (intanto li' gira l'atomo).
// La usano l'invio e chi segue la risposta da un altro dispositivo (diretta.js).
const RECUPERO_TESTO = 190; // ms: in quanto tempo quello a schermo raggiunge quello arrivato
const AFFIORA = 420;        // ms: la dissolvenza di una parola (come in moto.css)
const RE_FINE_PAROLA = /[\s\u3000-\u30ff\u3400-\u9fff\uac00-\ud7af\u0e00-\u0e7f]/; // cinese, giapponese, coreano, thai: niente spazi
// Fino a k ci sono solo parole intere? Un numero aspetta quello che viene dopo: «2,45 €» sta tutto sulla stessa riga (markdown.js).
const paroleIntere = (t, k) => RE_FINE_PAROLA.test(t[k - 1]) && !(t[k - 1] === " " && /\d/.test(t[k - 2] || ""));
// Parole che si possono aggiungere in fondo senza riformattare niente (nessun simbolo di formattazione, nessun a capo).
const RE_TESTO_SEMPLICE = /^[\p{L}\p{N}\p{M} .,;:!?'"’‘“”()«»…%€$£°–—\/+=&-]+$/u;

// Comincia la risposta: la riga del pensiero diventa quella del testo.
function iniziaRisposta(vista, riga) {
  raccogliPensiero(riga);
  vista.riga = riga;
  vista.div = riga.querySelector(".msg");
  vista.div.classList.add("in-streaming");
  vista.corpo = document.createElement("div");
  vista.corpo.className = "testo-msg markdown";
  vista.stabileEl = document.createElement("div");
  vista.codaEl = document.createElement("div");
  vista.stabileEl.className = vista.codaEl.className = "md-pezzo";
  vista.corpo.append(vista.stabileEl, vista.codaEl);
  vista.posto = document.createElement("div");
  vista.posto.className = "azioni-risposta in-attesa";
  vista.posto.innerHTML = ATOMO_HTML;
  vista.div.append(vista.corpo, vista.posto);
  Object.assign(vista, { fine: 0, mostrato: 0, ultimo: 0, lettere: 0, viste: 0, nascite: [], codice: null, codaScritta: null, punta: null, completa: false });
}

// Un pezzo di testo che arriva: al posto di «Sto pensando», nella stessa riga. Se si sta guardando lo schermo del PC si aspetta un attimo
// (schermo.js): spesso e' solo una frase tra un gesto e l'altro, che «reset» toglie subito.
function arrivaTesto(vista, riga, pezzo) {
  vista.testo += pezzo;
  if (!vista.riga) {
    if (window.SchermoVivo?.trattiene(vista, riga)) return;
    iniziaRisposta(vista, riga);
  }
  continuaADisegnare(vista);
}
function ricominciaRisposta(vista, riga) {
  if (vista.riga) return annullaRisposta(vista);
  clearTimeout(vista.trattenuta);
  Object.assign(vista, { testo: "", daQuando: 0 });
  riprendiPensiero(riga);
}

// «reset»: quel testo non andava bene (o ha cambiato servizio), Jack ricomincia. Torna il pensiero, coi passaggi fatti.
function annullaRisposta(vista) {
  clearTimeout(vista.attesa);
  const riga = vista.riga;
  if (riga) {
    vista.corpo?.remove();
    vista.posto?.remove();
    vista.div.classList.remove("in-streaming");
    riprendiPensiero(riga);
  }
  clearTimeout(vista.pausa);
  Object.assign(vista, { riga: null, div: null, corpo: null, posto: null, stabileEl: null, codaEl: null, testo: "", mostrato: 0, forza: false, memoFormato: null, daQuando: 0 });
}

// Finche' le parole escono si vede da se' che Jack sta scrivendo. Se si ferma un attimo (cerca ancora, la rete e' lenta)
// sotto il testo compare l'atomo che gira, nel posto che poi prendono i pulsanti.
function segnaPausa(vista, ferma) {
  const posto = vista.posto;
  if (!posto || posto.classList.contains("ferma") === ferma) return;
  posto.classList.toggle("ferma", ferma);
  if (ferma) accendiAtomo(posto.firstElementChild);
  else spegniAtomo(posto.firstElementChild);
}

// Sotto lo schermo della voce la chat non si vede: niente scorrimento (a ogni pezzo si leggeva e scriveva la pagina,
// insieme alla sfera). Si va in fondo una volta sola, quando la voce si chiude (B10). true: la voce e' aperta.
let fondoDopoLaVoce = false;
function sottoLaVoce() {
  if (!window.JACK_VOCE_ATTIVA) return false;
  fondoDopoLaVoce = true;
  return true;
}
function fondoDopoVoce() {
  if (!fondoDopoLaVoce || window.JACK_VOCE_ATTIVA) return;
  fondoDopoLaVoce = false;
  Fondo.salta();
}
window.addEventListener("jack-voce-chiusa", fondoDopoVoce);
// Anche se l'evento non arriva: la voce chiusa toglie body.voce-attiva (cambia di rado, non costa niente guardarlo).
new MutationObserver(fondoDopoVoce).observe(document.body, { attributes: true, attributeFilter: ["class"] });

// Fin dove mostrare adesso: [quante lettere, true se resta solo una parola non ancora finita].
function finoADove(vista, adesso) {
  const t = vista.testo, arrivato = t.length, mostrato = vista.mostrato;
  // Sotto lo schermo della voce la chat non si vede: il testo esce tutto subito, come con «riduci movimento» (B10).
  if (mostrato >= arrivato || vista.forza || senzaMoto() || document.hidden || window.JACK_VOCE_ATTIVA) return [arrivato, false];
  const dt = Math.min(120, Math.max(8, adesso - vista.ultimo));
  let k = Math.min(arrivato, mostrato + Math.max(1, Math.ceil((arrivato - mostrato) * (1 - Math.exp(-dt / (vista.finita ? 70 : RECUPERO_TESTO))))));
  while (k < arrivato && !paroleIntere(t, k)) k++;
  if (k < arrivato || vista.finita || paroleIntere(t, k)) return [k, false];
  while (k > mostrato && !paroleIntere(t, k)) k--;
  if (k > mostrato) return [k, false];
  // Una «parola» lunghissima (un indirizzo, un codice) si mostra lo stesso.
  return arrivato - mostrato > 32 ? [arrivato, false] : [mostrato, true];
}

function disegnaTestoInArrivo(vista) {
  vista.pronto = false;
  if (!vista.corpo) return;
  const adesso = performance.now();
  // Sotto la voce (B10): al massimo 4 volte al secondo, e lo scorrimento non si legge ne' si scrive (ci si va in fondo
  // una volta sola, quando la voce si chiude). Prima la chat nascosta lavorava a ogni fotogramma insieme alla sfera.
  const sottoVoce = sottoLaVoce();
  if (sottoVoce && !vista.finita && adesso - vista.ultimo < 250) {
    if (!vista.dopo) vista.dopo = setTimeout(() => { vista.dopo = 0; continuaADisegnare(vista); }, 250 - (adesso - vista.ultimo));
    return;
  }
  const [fino, sospesa] = finoADove(vista, adesso);
  if (fino > vista.mostrato && (vista.finita || adesso - vista.ultimo >= 38)) { // 25 volte al secondo: al resto pensa la dissolvenza
    vista.mostrato = fino;
    vista.ultimo = adesso;
    vista.forza = false;
    scriviTesto(vista, adesso);
    segnaPausa(vista, false);
    clearTimeout(vista.pausa);
    vista.pausa = setTimeout(() => { if (!vista.finita) segnaPausa(vista, true); }, 700);
  }
  const scorre = !sottoVoce && Fondo.passo(adesso);
  clearTimeout(vista.attesa);
  if (sospesa) vista.attesa = setTimeout(() => { vista.forza = true; continuaADisegnare(vista); }, 180); // la rete si e' fermata a meta' parola
  if (scorre || (vista.mostrato < vista.testo.length && !sospesa)) continuaADisegnare(vista);
}
function continuaADisegnare(vista) {
  if (vista.pronto) return;
  vista.pronto = true;
  alProssimo(() => disegnaTestoInArrivo(vista));
}

// Mette a schermo il testo fino a vista.mostrato. I blocchi finiti (fino all'ultima riga vuota) si formattano una volta
// sola e restano; quasi sempre basta aggiungere le parole nuove in fondo, se no si riformatta l'ultimo pezzo, che e' corto.
function scriviTesto(vista, adesso) {
  const grezzo = vista.testo.slice(0, vista.mostrato);
  const testo = window.normalizzaFormato ? window.normalizzaFormato(grezzo, vista.memoFormato || (vista.memoFormato = {})) : grezzo;
  const confine = confineStabile(testo, vista.fine);
  if (confine === vista.fine && !vista.finita && aggiungiParole(vista, testo.slice(vista.fine), adesso)) return;
  const ferma = (pezzo) => {
    const fatto = window.renderizzaMarkdown(pezzo);
    vista.lettere += fatto.textContent.length;
    vista.stabileEl.appendChild(fatto);
    vista.fine += pezzo.length;
  };
  if (confine > vista.fine) ferma(testo.slice(vista.fine, confine));
  let coda = testo.slice(vista.fine);
  // Finita: l'ultimo pezzo si formatta com'e', anche se si chiude con un blocco (codice, quiz, scelta) senza niente dopo.
  const tutto = vista.completa = vista.finita && vista.mostrato >= vista.testo.length;
  let aperto = tutto ? null : codiceAperto(coda);
  if (!tutto && codiceAperto.chiusoFino) {
    // Un blocco di codice appena chiuso diventa subito "finito" (colori una volta sola), senza
    // aspettare la riga vuota dopo: altrimenti veniva riformattato tutto a ogni pezzo.
    ferma(coda.slice(0, codiceAperto.chiusoFino));
    coda = testo.slice(vista.fine);
    aperto = codiceAperto(coda);
  }
  vista.codaScritta = vista.punta = null;
  if (aperto && window.tipoBloccoJack?.(aperto.lingua)) {
    // Un quiz, una scelta o un suggerimento che sta arrivando (interattivi.js): niente codice a meta', compare intero
    // quando il blocco si chiude.
    const chiave = `${vista.fine}:${aperto.inizio}:pulsanti`;
    if (vista.codice?.chiave !== chiave) {
      const attesa = window.segnapostoBloccoJack(aperto.lingua);
      vista.codaEl.replaceChildren(window.renderizzaMarkdown(codaPulita(coda.slice(0, aperto.inizio))), ...(attesa ? [attesa] : []));
      vista.codice = { chiave };
    }
  } else if (aperto) {
    scriviCodice(vista, aperto, coda);
  } else {
    vista.codice = null;
    const pulita = tutto ? coda : codaPulita(coda);
    vista.codaEl.replaceChildren(window.renderizzaMarkdown(pulita));
    if (pulita === coda && !tutto) {
      vista.codaScritta = coda;
      vista.punta = trovaPunta(vista.codaEl);
    }
  }
  // Quante lettere nuove si vedono: sono quelle che devono affiorare.
  const lunghe = vista.lettere + vista.codaEl.textContent.length;
  if (lunghe > vista.viste) vista.nascite.push({ n: lunghe - vista.viste, t: adesso });
  vista.viste = lunghe;
  sfumaParole(vista, adesso);
}

// La strada veloce: il testo di prima e' uguale e ci sono solo parole nuove in fondo a un paragrafo, a un punto di un
// elenco o a un titolo. false: serve riformattare.
function aggiungiParole(vista, coda, adesso) {
  const prima = vista.codaScritta;
  if (prima === null || !vista.punta?.isConnected || !coda.startsWith(prima)) return false;
  const nuovo = coda.slice(prima.length);
  if (!nuovo) return true;
  if (!RE_TESTO_SEMPLICE.test(nuovo) || /https?:/.test(prima.slice(prima.lastIndexOf(" ") + 1) + nuovo)) return false;
  const parola = document.createElement("span");
  parola.className = "par";
  parola.textContent = window.numeriUniti ? window.numeriUniti(nuovo, prima) : nuovo;
  vista.punta.append(parola);
  vista.codaScritta = coda;
  vista.viste += nuovo.length;
  vista.nascite.push({ n: nuovo.length, t: adesso });
  return true;
}

// Dove andrebbero le prossime parole, se sono testo semplice (dentro un grassetto, un link o una tabella: null).
function trovaPunta(coda) {
  let n = coda;
  while (n.lastChild) n = n.lastChild;
  const p = n.nodeType === 3 ? n.parentElement : null;
  return p && (/^(P|LI|BLOCKQUOTE)$/.test(p.tagName) || p.classList.contains("md-titolo")) ? p : null;
}

// Riformattando si rifanno anche le parole che stavano ancora affiorando: riprendono da dov'erano, senza ripartire.
function sfumaParole(vista, adesso) {
  if (senzaMoto() || window.JACK_VOCE_ATTIVA) return; // sotto la voce nessuno le vede affiorare (B10)
  const giovani = vista.nascite = vista.nascite.filter((x) => adesso - x.t < AFFIORA);
  let i = giovani.length - 1;
  if (i < 0) return;
  let restano = giovani[i].n;
  const giro = document.createTreeWalker(vista.corpo, NodeFilter.SHOW_TEXT);
  while (giro.lastChild()) { /* fino all'ultimo testo */ }
  let nodo = giro.currentNode;
  while (nodo && nodo !== vista.corpo && i >= 0) {
    const padre = nodo.parentElement;
    if (padre.closest("pre")) return; // il codice compare netto
    const carta = padre.closest(".jk-scelta, .qz-carta"); // un quiz o una scelta affiorano interi, non a parole
    const gia = padre.classList.contains("par");
    let lungo = nodo.data.length;
    const pezzi = [];
    while (lungo > 0 && i >= 0) {
      const prendi = Math.min(restano, lungo);
      pezzi.push([lungo - prendi, adesso - giovani[i].t]);
      lungo -= prendi;
      restano -= prendi;
      if (restano <= 0) { i--; restano = giovani[i]?.n || 0; }
    }
    const prima = giro.previousNode();
    if (carta) {
      if (!carta.classList.contains("par-blocco")) {
        carta.classList.add("par-blocco");
        carta.style.animationDelay = `-${Math.round(pezzi[0]?.[1] || 0)}ms`;
      }
    } else if (!gia) {
      for (const [da, eta] of pezzi) {
        const pezzo = da > 0 ? nodo.splitText(da) : nodo;
        const parola = document.createElement("span");
        parola.className = "par";
        parola.style.animationDelay = `-${Math.round(eta)}ms`;
        pezzo.replaceWith(parola);
        parola.append(pezzo);
      }
      // Tutto il blocco e' appena nato (un punto dell'elenco, una riga di tabella, una citazione): affiora anche il suo
      // segno, il numero o il bordo, non solo le parole.
      const blocco = pezzi.at(-1)?.[0] === 0 && padre.closest("li, tr, blockquote");
      if (blocco && vista.codaEl.contains(blocco) && !(prima && blocco.contains(prima))) {
        blocco.classList.add("par-blocco");
        blocco.style.animationDelay = `-${Math.round(pezzi.at(-1)[1])}ms`;
      }
    }
    nodo = prima;
  }
}

// Un blocco di codice ancora aperto: si aggiunge solo quello che arriva. Le righe finite prendono subito i colori; una
// stringa o un commento su piu' righe aspetta di chiudersi, cosi' non cambia colore a meta'.
function scriviCodice(vista, aperto, coda) {
  const chiave = `${vista.fine}:${aperto.inizio}`;
  if (vista.codice?.chiave !== chiave) {
    const box = document.createElement("div");
    // (l'aspetto e il nome li decide markdown.js, gli stessi del blocco finito: cosi' alla fine non cambia forma)
    box.className = "blocco-codice in-arrivo" + (window.classeBlocco?.(aperto.lingua) ?? (window.codiceSiScorre?.(aperto.lingua) ? " scorre" : ""));
    const testa = document.createElement("div");
    testa.className = "blocco-codice-testa";
    const lingua = document.createElement("span");
    lingua.textContent = window.nomeBlocco?.(aperto.lingua) || aperto.lingua || "codice";
    testa.appendChild(lingua);
    const pre = document.createElement("pre");
    const codeEl = document.createElement("code");
    const nodo = document.createTextNode("");
    codeEl.appendChild(nodo);
    pre.appendChild(codeEl);
    box.append(testa, pre);
    vista.codaEl.replaceChildren(window.renderizzaMarkdown(codaPulita(coda.slice(0, aperto.inizio))), box);
    vista.codice = { chiave, nodo, fatte: 0 };
  }
  const c = vista.codice;
  const intere = aperto.codice.lastIndexOf("\n") + 1;
  if (window.coloraCodice && intere > c.fatte && intere < 20000) {
    const righe = aperto.codice.slice(c.fatte, intere);
    const aMeta = ((righe.match(/"""|'''|\x60/g) || []).length % 2) === 1 || righe.lastIndexOf("/\x2a") > righe.lastIndexOf("\x2a/");
    if (!aMeta) {
      const colorate = document.createDocumentFragment();
      window.coloraCodice(colorate, aperto.lingua, righe);
      c.nodo.before(colorate);
      c.fatte = intere;
    }
  }
  const resto = aperto.codice.slice(c.fatte);
  if (resto.length > c.nodo.length && resto.startsWith(c.nodo.data)) c.nodo.appendData(resto.slice(c.nodo.length));
  else if (resto !== c.nodo.data) c.nodo.data = resto;
}

// La risposta e' finita ma le ultime parole stanno ancora uscendo: si aspetta che arrivino in fondo (svelte), poi il
// messaggio diventa definitivo. Al massimo mezzo secondo, anche a scheda nascosta.
function finisciDiScrivere(vista) {
  if (!vista?.corpo) return Promise.resolve();
  vista.finita = true;
  clearTimeout(vista.attesa);
  if (vista.mostrato >= vista.testo.length) return Promise.resolve();
  continuaADisegnare(vista);
  return new Promise((ok) => {
    const basta = setTimeout(ok, 600);
    const guarda = () => {
      if (vista.mostrato >= vista.testo.length || !vista.corpo) { clearTimeout(basta); ok(); } else alProssimo(guarda);
    };
    guarda();
  });
}

// Il testo definitivo dentro la riga in cui Jack l'ha scritto. Se e' lo stesso arrivato a pezzi (quasi sempre) resta
// quello a schermo, senza rifarlo: niente lavoro alla fine, e se stavi selezionando una frase resta selezionata.
function testoDefinitivo(vista, testo) {
  const inOrdine = (t, memo) => (window.normalizzaFormato ? window.normalizzaFormato(t, memo) : t);
  if (!vista.corpo || inOrdine(vista.testo.trim()) !== inOrdine(testo.trim())) return null;
  vista.finita = true;
  vista.mostrato = vista.testo.length;
  if (!vista.completa) scriviTesto(vista, performance.now());
  // Messo in ordine tutto insieme puo' venire un po' diverso da com'e' arrivato (per esempio senza una frase di chiusura):
  // allora vale quello intero. Una riga vuota in piu' o in meno tra le voci di un elenco non si vede.
  const piatto = (t) => t.trim().replace(/\n+(?=[ \t]*(?:-|\d+\.)[ \t])/g, "\n");
  if (piatto(inOrdine(vista.testo, vista.memoFormato || {})) !== piatto(inOrdine(testo))) return null;
  // (niente si sposta da un contenitore all'altro: le parole ricomincerebbero ad affiorare da capo)
  if (!vista.codaEl.childNodes.length) vista.codaEl.remove();
  // Le parole che affioravano tornano testo normale, a dissolvenza finita.
  const corpo = vista.corpo;
  setTimeout(() => conCalma(() => {
    for (const p of corpo.querySelectorAll(".par")) p.replaceWith(...p.childNodes);
    for (const p of corpo.querySelectorAll(".par-blocco")) { p.classList.remove("par-blocco"); p.style.animationDelay = ""; }
    corpo.normalize();
  }), AFFIORA + 80);
  return corpo;
}

// --- Il messaggio che parte ---------------------------------------------------------------------------------------
// Toccando Invia, il testo si stacca dal punto esatto in cui l'hai scritto (o dalla proposta che hai toccato), si
// ingrandisce un poco, la bolla gli cresce intorno e arriva al suo posto rimpicciolendosi, con una curva e una molla
// leggera. Intanto i messaggi di prima scorrono in su per fargli posto e la freccia del pulsante parte con lui.
// Su ogni dispositivo, anche su quelli con le animazioni ridotte (DISPOSITIVO_LEGGERO): si muovono solo posizione,
// grandezza e trasparenza, che fa la scheda video da sola, quindi resta fluido anche se intanto la pagina lavora.
// Prima (fino al 22/12) sul computer il testo saltava di colpo dalla sinistra della casella alla destra, e la chat
// sopra scattava tutta in una volta. Niente con «riduci movimento» del sistema.
const MOLLA = (() => {
  try {
    // Una molla vera (smorzata): supera di poco l'arrivo e si assesta. linear() dove c'e', se no una curva simile.
    if (!CSS.supports("animation-timing-function", "linear(0, 1)")) throw new Error("linear()");
    const z = 0.68, w = 7.8, wd = w * Math.sqrt(1 - z * z);
    const punti = [];
    for (let i = 0; i <= 40; i++) {
      const t = i / 40;
      const x = 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z * w / wd) * Math.sin(wd * t));
      punti.push(i === 40 ? "1" : x.toFixed(4));
    }
    return `linear(${punti.join(", ")})`;
  } catch {
    return "cubic-bezier(0.3, 1.3, 0.55, 1)";
  }
})();
let partenzaInvio = null;

// Dove comincia il testo dentro un elemento (il primo carattere): {x, y, h, corpo} oppure null.
function inizioTesto(el) {
  if (!el) return null;
  const nodi = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = nodi.nextNode())) {
    const da = n.data.search(/\S/);
    if (da < 0) continue;
    const r = document.createRange();
    r.setStart(n, da);
    r.setEnd(n, da + 1);
    const q = r.getClientRects()[0];
    if (q?.height) return { x: q.left, y: q.top, h: q.height, corpo: parseFloat(getComputedStyle(n.parentElement).fontSize) || 16 };
  }
  return null;
}

// Prima di mandare si misura tutto quello che serve, finche' la pagina e' ferma: da dove parte il testo, dov'e' la chat,
// la casella e il saluto. «da»: il pulsante toccato (una proposta, una scelta); senza, il testo parte dalla casella. Poi
// le proposte sotto l'ultima risposta escono di scena.
function segnaPartenzaInvio(da) {
  let testo = inizioTesto(da);
  if (!testo) {
    const r = inputEl.getBoundingClientRect();
    const s = getComputedStyle(inputEl);
    const corpo = parseFloat(s.fontSize) || 16;
    const riga = parseFloat(s.lineHeight) || corpo * 1.45;
    const h = corpo * 1.21; // l'altezza vera delle lettere, come la da' inizioTesto
    testo = { x: r.left + parseFloat(s.paddingLeft), y: Math.max(r.top, r.top + parseFloat(s.paddingTop) - inputEl.scrollTop) + (riga - h) / 2, h, corpo };
  }
  const guida = messaggiEl.querySelector(":scope > .riga:last-of-type") || [...messaggiEl.querySelectorAll(":scope > .riga")].pop() || null;
  const saluto = document.body.classList.contains("chat-vuota") ? document.querySelector(".benvenuto") : null;
  // Le foto partono dalle loro miniature sopra la casella: dove sono, quanto e' grande quella vera, e l'immagine stessa
  // (gia' letta: la copia in volo la usa cosi' com'e').
  const miniature = da ? [] : [...allegatoAnteprima.querySelectorAll(".chip-allegato")].map((x) => {
    const img = x.querySelector("img, video");
    return { dove: x.getBoundingClientRect(), img, largo: img?.naturalWidth || img?.videoWidth || 0, alto: img?.naturalHeight || img?.videoHeight || 0 };
  });
  partenzaInvio = {
    testo, colore: getComputedStyle(da || inputEl).color, miniature, guida, alto: guida?.getBoundingClientRect().top,
    barra: document.querySelector(".barra-inferiore"), saluto, dove: saluto?.getBoundingClientRect(), quando: performance.now(),
  };
  partenzaInvio.barraY = saluto ? partenzaInvio.barra?.getBoundingClientRect().top : null;
  window.togliProposteJack?.(da);
}

// Le foto appena mandate hanno subito il loro posto, con la misura delle miniature: prima la chat saltava quando la foto
// finiva di leggersi.
function tieniPostoFoto(riga) {
  const pezzi = riga.querySelector(".msg")?.children || [];
  (partenzaInvio?.miniature || []).forEach((m, i) => {
    if (pezzi[i]?.tagName === "IMG") daiPosto(pezzi[i], [m.largo, m.alto]);
  });
}

// La freccia del pulsante vola via in su e al suo posto spunta il quadratino che ferma.
function animaTastoInvio() {
  const freccia = btnInvia.querySelector(".icona-invia");
  const stop = btnInvia.querySelector(".icona-stop");
  if (!freccia || !btnInvia.animate) return;
  const copia = freccia.cloneNode(true);
  copia.style.cssText = "display:block;position:absolute;inset:0;margin:auto;pointer-events:none";
  btnInvia.style.position = "relative";
  btnInvia.style.overflow = "hidden";
  btnInvia.appendChild(copia);
  const fine = () => { copia.remove(); btnInvia.style.overflow = btnInvia.style.position = ""; };
  copia.animate([{ transform: "none" }, { transform: "translateY(3px)", offset: 0.25 }, { transform: "translateY(-28px)" }],
    { duration: 280, easing: "cubic-bezier(0.5, 0, 0.6, 1)", fill: "forwards" }).finished.then(fine, fine);
  stop?.animate([{ transform: "scale(0)", opacity: 0 }, { transform: "scale(1.15)", opacity: 1, offset: 0.7 }, { transform: "none", opacity: 1 }],
    { duration: 280, delay: 160, easing: "ease-out", fill: "backwards" });
}

// true se l'animazione e' partita. riga: il messaggio appena aggiunto (gia' al suo posto, con la riga di Jack sotto).
// Tre tempi separati, cosi' la pagina si ricalcola una volta sola e il messaggio parte subito al tocco (prima, tra
// misure e modifiche mescolate, su un telefono medio passavano 300-400 millesimi prima di vedere qualcosa).
function animaPartenza(riga) {
  const da = partenzaInvio;
  partenzaInvio = null;
  const fermo = MOVIMENTO_RIDOTTO?.matches;
  if (!da || !riga?.isConnected || !riga.animate || fermo || performance.now() - da.quando > 800) return false;

  // 1. La pagina com'e' alla fine: chat senza saluto, in fondo.
  let saluto = null;
  if (da.saluto && da.dove?.height) {
    saluto = da.saluto.cloneNode(true);
    saluto.removeAttribute("id");
    saluto.querySelectorAll("*").forEach((x) => { x.removeAttribute("id"); x.style.animation = "none"; });
    saluto.style.cssText = `position:fixed;left:${da.dove.left}px;top:${da.dove.top}px;width:${da.dove.width}px;margin:0;transform:none;` +
      "display:block;z-index:5;pointer-events:none";
  }
  document.body.classList.remove("chat-vuota");
  Fondo.salta();

  // 2. Le misure, tutte insieme.
  const bolla = riga.querySelector(".msg");
  const r = riga.getBoundingClientRect();
  const intera = bolla?.getBoundingClientRect();
  if (!intera?.width || intera.bottom < 0 || intera.top > innerHeight) return false;
  // Con le foto la bolla e' solo quella del testo (se c'e'); ogni foto cresce per conto suo dalla sua miniatura.
  const conFoto = bolla.classList.contains("con-foto") && da.miniature.length > 0;
  const sua = conFoto ? bolla.querySelector(":scope > .testo-msg") : bolla;
  const b = sua ? sua.getBoundingClientRect() : intera;
  const stile = getComputedStyle(sua || bolla);
  const fondoBolla = stile.background, raggio = stile.borderRadius, colore = stile.color;
  const a = inizioTesto(sua) || { x: b.left + 17, y: b.top + 12, corpo: 16 }; // solo allegati: niente testo da seguire
  const foto = conFoto ? da.miniature.map((m, i) => ({ m, i, f: bolla.children[i]?.getBoundingClientRect(), raggio: bolla.children[i] && getComputedStyle(bolla.children[i]).borderRadius }))
    .filter((x) => x.m.dove.width && x.f?.width) : [];
  const barraY = da.barraY !== null ? da.barraY - (da.barra?.getBoundingClientRect().top ?? da.barraY) : 0;
  const tasto = btnInvia.offsetWidth > 0;
  const vicine = []; // i messaggi gia' a schermo, che devono far posto
  const salto = da.guida?.isConnected ? da.alto - da.guida.getBoundingClientRect().top : 0;
  if (Math.abs(salto) >= 2 && Math.abs(salto) <= messaggiEl.clientHeight) {
    const cima = messaggiEl.getBoundingClientRect().top - Math.max(0, salto);
    for (let x = da.guida; x && vicine.length < 12; x = x.previousElementSibling) {
      if (x.getBoundingClientRect().bottom < cima) break;
      vicine.push(x);
    }
  }
  const sopra = messaggiEl.scrollTop;

  // 3. Si parte: da qui solo modifiche.
  const cx = b.left + b.width / 2, cy = b.top + b.height / 2;
  const grandezza = da.testo.corpo / a.corpo;
  // Alla partenza la prima lettera sta esattamente dov'era nella casella.
  const dx = da.testo.x - (cx + (a.x - cx) * grandezza);
  const dy = da.testo.y - (cy + (a.y - cy) * grandezza);
  const durata = Math.min(580, 400 + Math.hypot(dx, dy) * 0.2);
  // Quanto si ingrandisce a meta' volo: un messaggio corto si nota, uno lungo appena.
  const slancio = Math.max(0.02, Math.min(0.13, 40 / Math.max(b.width, b.height * 1.6)));

  // Una copia vola sopra tutto (la chat taglierebbe la bolla sotto il suo bordo); la bolla vera aspetta nascosta.
  const volo = riga.cloneNode(true);
  volo.querySelector(".msg-barra")?.remove();
  volo.classList.remove("appena-inviata", "mostra-azioni", "in-invio");
  volo.classList.add("in-volo");
  volo.removeAttribute("data-indice");
  volo.style.cssText = `position:fixed;left:${r.left}px;top:${r.top}px;width:${r.width}px;margin:0;z-index:70;pointer-events:none;animation:none`;
  const blocco = volo.querySelector(".msg");
  const corpo = conFoto ? blocco.querySelector(":scope > .testo-msg") || document.createElement("div") : blocco;
  corpo.style.background = "none";
  corpo.style.position = "relative";
  corpo.style.willChange = "transform";
  const pezzo = (classe) => {
    const d = document.createElement("div");
    d.className = classe;
    d.style.cssText = `position:absolute;inset:0;z-index:-1;border-radius:${raggio}`;
    corpo.prepend(d);
    return d;
  };
  const fondo = pezzo("volo-fondo");
  fondo.style.background = fondoBolla;
  const ombra = pezzo("volo-ombra");
  bolla.style.visibility = "hidden";
  document.body.appendChild(volo);
  // Se intanto la chat scorre (arriva gia' il testo di Jack) la copia la segue, cosi' atterra sulla bolla vera.
  let alto = r.top, daScorrere = sopra;
  const segui = () => { volo.style.top = `${alto - (messaggiEl.scrollTop - daScorrere)}px`; };
  messaggiEl.addEventListener("scroll", segui, { passive: true });
  // E se la chat si stringe a meta' volo (si apre il pannello dei file di Jack Code) va verso il posto nuovo.
  const stringi = (e) => {
    const n = riga.getBoundingClientRect();
    alto = n.top;
    daScorrere = messaggiEl.scrollTop;
    Object.assign(volo.style, { left: `${n.left}px`, top: `${n.top}px`, width: `${n.width}px` });
    volo.animate([{ transform: `translateX(${e.detail}px)` }, { transform: "none" }], { duration: 280, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
  };
  window.addEventListener("jack-chat-larga", stringi);

  // La strada: in su parte svelto con una molla, di lato piu' morbido, quindi ne esce una curva. Calcolata prima, in
  // fotogrammi, cosi' va avanti da sola senza la pagina.
  const molla = (x) => 1 - Math.exp(-6.2 * x) * (Math.cos(4.6 * x) + (6.2 / 4.6) * Math.sin(4.6 * x));
  const morbido = (x) => { const k = Math.min(1, x / 0.8); return k * k * k * (k * (k * 6 - 15) + 10); };
  const strada = [];
  for (let k = 0; k <= 30; k++) {
    const x = k / 30;
    const su = k === 30 ? 1 : molla(x), lato = morbido(x);
    const g = (grandezza + (1 - grandezza) * lato) * (1 + slancio * Math.sin(Math.PI * Math.min(1, x / 0.74)) ** 1.3);
    strada.push({ transform: `translate(${(dx * (1 - lato)).toFixed(2)}px, ${(dy * (1 - su)).toFixed(2)}px) scale(${g.toFixed(4)})` });
  }
  corpo.style.transformOrigin = "50% 50%";
  const movimento = corpo.animate(strada, { duration: durata, easing: "linear" });
  const pezziVolo = [...blocco.children];
  const crescite = foto.map(({ m, i, f, raggio: tondo }) => {
    let el = pezziVolo[i];
    if (m.img && el.matches("img, .video-wrap")) {
      el.replaceWith(m.img); // quella della miniatura, gia' letta: si vede dal primo fotogramma
      el = m.img;
      el.className = "media-generato";
      el.style.cssText = `width:${f.width}px;height:${f.height}px;max-width:none;object-fit:cover;border-radius:${tondo}`;
    }
    el.style.willChange = "transform";
    const g = Math.max(m.dove.width / f.width, m.dove.height / f.height);
    const x = m.dove.left + m.dove.width / 2 - (f.left + f.width / 2), y = m.dove.top + m.dove.height / 2 - (f.top + f.height / 2);
    return el.animate([{ transform: `translate(${x}px, ${y}px) scale(${g})` }, { transform: "none" }], { duration: 440, delay: Math.min(120, 28 * i), easing: MOLLA, fill: "backwards" });
  });
  fondo.animate([{ opacity: 0, transform: "scale(0.9, 0.72)" }, { opacity: 1, transform: "none", offset: 0.42, easing: "linear" }, { opacity: 1, transform: "none" }],
    { duration: durata, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
  ombra.animate([{ opacity: 0 }, { opacity: 1, offset: 0.4 }, { opacity: 0 }], { duration: durata, easing: "ease-in-out", fill: "both" });
  if (da.colore !== colore) corpo.animate([{ color: da.colore }, { color: colore, offset: 0.35 }, { color: colore }], { duration: durata });
  // «Scrivi a Jack…» torna nella casella quando il testo se n'e' andato, non sotto le lettere che partono.
  formEl.classList.add("parte");
  setTimeout(() => formEl.classList.remove("parte"), 170);
  // I messaggi di prima scorrono fino al posto nuovo (in giu' se sotto c'erano le proposte, che occupavano di piu').
  for (const x of vicine) x.animate([{ transform: `translateY(${salto}px)` }, { transform: "none" }], { duration: durata, easing: "cubic-bezier(0.22, 0.9, 0.24, 1)" });
  // Dalla schermata col saluto: il saluto sfuma, la casella (al computer era al centro) scende al suo posto.
  if (saluto) {
    document.body.appendChild(saluto);
    const via = () => saluto.remove();
    saluto.animate([{ opacity: 1 }, { opacity: 0, transform: "translateY(-10px)" }], { duration: 200, easing: "ease-out", fill: "forwards" }).finished.then(via, via);
  }
  if (Math.abs(barraY) > 1) da.barra.animate([{ transform: `translateY(${barraY}px)` }, { transform: "none" }], { duration: 480, easing: MOLLA });
  if (tasto) animaTastoInvio();
  const fine = () => {
    messaggiEl.removeEventListener("scroll", segui);
    window.removeEventListener("jack-chat-larga", stringi);
    bolla.style.visibility = "";
    volo.remove();
  };
  Promise.all([movimento, ...crescite].map((x) => x.finished)).then(fine, fine);
  setTimeout(fine, durata + 500); // scheda nascosta a meta' volo: la bolla vera torna comunque
  return true;
}

// righeTolte: in una riscrittura, le righe che rimandaMessaggio ha appena tolto dallo schermo (il messaggio e
// quello che lo seguiva): se la riscrittura non parte nemmeno, tornano al loro posto.
// dallaFila: era scritto da prima. Il riquadro che mostra dove cliccare, appena comparso, resta li'.
async function inviaMessaggio(testo, files, troncaDa, testoOriginale, righeTolte, dallaFila = false) {
  // Accetta sia la vecchia firma (un singolo File) sia la nuova (lista di File), cosi'
  // da non rompere i vecchi chiamanti ("Continua", riscrivi, coda).
  const lista = Array.isArray(files) ? files : (files ? [files] : []);
  const riscrittura = troncaDa !== undefined && troncaDa !== null;
  if (APP_CODE && !conversazioneAttivaId && !riscrittura && !chatNascente) {
    // In Jack Code un messaggio senza sessione non diventa mai una chat normale: si torna a
    // scegliere PC e cartella, col testo ancora nella casella (accanto a quello gia' scritto).
    inputEl.value = [inputEl.value.trim(), testo].filter(Boolean).join("\n");
    ridimensionaInputMessaggio();
    window.JackCode?.inviaDaCapo?.();
    return;
  }
  if (!riscrittura && window.JackTemporanee?.sente(testo) && !lista.length) return; // «questo non ricordarlo»
  if (!dallaFila) window.GuidaJack?.siParlaDAltro();
  inviandoOra = true;
  mosseChat++;
  lasciaChatDiPrima();
  if (lista.length) {
    impostaInvioOccupato(true);
    // Le foto si alleggeriscono in un attimo, ma basta per aprire un'altra chat: il messaggio non deve finire in quella.
    const chatSua = conversazioneAttivaId;
    let cambiata = false;
    lasciaInvioInCorso = () => {
      cambiata = true;
      lasciaInvioInCorso = null;
      inviandoOra = false;
      impostaInvioOccupato(false);
    };
    lista.splice(0, lista.length, ...(await Promise.all(lista.map(alleggerisci))));
    if (cambiata) {
      if (!riscrittura) mettiDaParte(chatSua, { testo, lista });
      return;
    }
    lasciaInvioInCorso = null;
  }
  const posizioneUtente = riscrittura ? troncaDa : numMessaggi;
  // Da dove cercarlo se non si sa se e' arrivato. Con la chat ancora in arrivo i messaggi non sono contati: gli ultimi.
  const cercaDa = conversazioneAttivaId && chatDaContare === conversazioneAttivaId ? null : posizioneUtente;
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
  // Una chat nuova non si porta dietro l'avviso «Non riesco a caricare questa chat» di quella che non si era aperta.
  if (!conversazioneAttivaId) messaggiEl.querySelector(".caricamento-conversazione")?.remove();
  // Rigenera e Reinvia: la domanda e' la stessa e resta la sua riga, che non sparisce e ricompare.
  const stessa = righeTolte?.[0]?.dataset.testo === testo && Number(righeTolte[0].dataset.indice) === posizioneUtente
    && !lista.length && !righeTolte[0]._allegati?.length && !righeTolte[0].classList.contains("in-modifica");
  let rigaUtente;
  if (stessa) messaggiEl.appendChild(rigaUtente = righeTolte[0]);
  else rigaUtente = aggiungiMessaggio("user", lista.length ? `${marker}${testo ? " " + testo : ""}` : testo, posizioneUtente).parentElement;
  // Con allegati resta segnato finche' il caricamento non e' finito. «Carico…» si scrive solo se ci mette un po'.
  if (lista.length && rigaUtente) {
    tieniPostoFoto(rigaUtente);
    rigaUtente.classList.add("in-invio");
    setTimeout(() => rigaUtente.classList.toggle("lenta", rigaUtente.classList.contains("in-invio")), 900);
  }
  if (lista.length && rigaUtente) {
    rigaUtente._allegati = lista.map((f, i) => (f instanceof Blob ? { nome: f.name, file: f, url: blobTemporanei[i] } : { nome: f.nome, url: f.url }));
  }
  aggiornaPulsantiRigenera();
  const rigaCaricamento = mostraCaricamento();
  impostaInvioOccupato(true);
  // Il messaggio parte da dove l'hai scritto e vola al suo posto (animaPartenza). La riga di Jack compare quando e'
  // quasi arrivato. Se non parte dalla casella (coda, riscrittura, voce) sale solo un poco.
  if (animaPartenza(rigaUtente)) rigaCaricamento.classList.add("dopo-volo");
  else {
    rigaUtente?.classList.toggle("ferma", stessa);
    rigaUtente?.classList.toggle("appena-inviata", !stessa);
    if (!sottoLaVoce()) Fondo.salta();
    righeTolte?.scivola?.();
  }
  // L'elenco delle chat si ridisegna quando la pagina e' libera: con tante chat rallentava il volo del messaggio.
  conCalma(() => renderizzaConversazioni());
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
    const guardata = window.JackCode?.guardata?.(); // «riassumi questa pagina»: quella aperta nel Browser accanto alla chat
    if (guardata) corpo.append("guardata", JSON.stringify(guardata));
  }
  if (prossimoVocale) corpo.append("vocale", prossimoVocale === "guida" ? "guida" : "1");
  else if (testoDettato && testo.includes(testoDettato)) corpo.append("dettato", "1");
  prossimoVocale = false;
  testoDettato = "";
  if (riscrittura) {
    corpo.append("tronca_da", String(troncaDa));
    corpo.append("tronca_testo", testoOriginale ?? testo);
  }
  const idInvio = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  corpo.append("id_invio", idInvio);
  const temporanea = window.JackTemporanee?.e(conversazioneAttivaId) || (!conversazioneAttivaId && !!chatNascente?.temporanea);
  if (!riscrittura && !temporanea) corpo.append("aspetta", window.JackLimite.aspetta()); // finito il limite, o AI tutte piene: il messaggio aspetta (limite.js)
  if (window.JACK_PAGINA) corpo.append("pagina", window.JACK_PAGINA); // gli altri dispositivi la vedono in diretta
  let riaggancia = false;
  let riuscito = false; // Jack ha risposto davvero (serve alla fine, per sapere se la chat va ricaricata)
  let rispostaDetta = false; // a voce «jack-risposta» e' gia' partito appena arrivata la fine (conv-l6)
  const riferimenti = lista.filter((f) => !(f instanceof Blob)).map((f) => ({ url: f.url, nome: f.nome }));
  const daCaricare = lista.filter((f) => f instanceof Blob);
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
    // Stop vero: lo si dice al server (chiudere l'app invece lascia che Jack finisca). La fine la manda lui, nella risposta che era in corso, e dice
    // se il messaggio e' gia' nella chat: da qui si chiude solo se non arriva. Prima si chiudeva appena lui diceva «fermato», e se la fine arrivava
    // un attimo dopo il messaggio, gia' salvato, spariva dalla chat e tornava nella casella (24/12/2026, visto con Safari). Se invece il messaggio
    // non e' ancora partito (gli allegati stanno salendo) si chiude subito: se no partirebbe dopo lo Stop.
    fetch("/api/chat/ferma", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: idInvio, conv_id: conversazioneAttivaId }) })
      .then((r) => ricevuto && r.ok && new Promise((ok) => setTimeout(ok, 1500)), () => {})
      .then(() => controllo.abort());
  };
  impostaInvioOccupato(true, true);
  // La chat nuova si sta ancora creando sul server (nuovaConversazione): il messaggio, gia' a schermo, la aspetta.
  const nascente = !conversazioneAttivaId && !riscrittura ? chatNascente : null;
  if (nascente) nascente.attesa = true;
  const usaArchivio = daCaricare.length > 0 && !temporanea && !!(await caricaLimitiAllegati())?.archivio;
  if (!usaArchivio) {
    for (const f of daCaricare) corpo.append("file", f);
    if (riferimenti.length) corpo.append("allegati", JSON.stringify(riferimenti));
  }
  const vista = { riga: null, div: null, testo: "", mostrato: 0, pronto: false };
  // Ogni "stato" ricevuto durante questa risposta (es. "Cerco sul web…"): usato per
  // mostrare, una volta finita la risposta, un riepilogo apribile di cosa ha fatto Jack.
  let passiRagionamento = [];
  // Fonti raccolte dalle ricerche web fatte durante questa risposta (titolo+indirizzo),
  // da mostrare in fondo al messaggio invece di sperare che siano citate nel testo.
  let fontiRaccolte = [];
  const suEvento = (e) => {
    if (lasciata) return;
    if (e.t === "conv") {
      if (!conversazioneAttivaId) conversazioneAttivaId = e.d;
    } else if (e.t === "stato") {
      if (!passiRagionamento.includes(e.d)) passiRagionamento.push(e.d);
      aggiungiPassoPensiero(rigaCaricamento, e.d);
      window.dispatchEvent(new CustomEvent("jack-stato", { detail: e.d })); // la voce dice «un attimo» solo se Jack cerca davvero
    } else if (e.t === "squadra") {
      mostraSquadra(rigaCaricamento, e.d);
    } else if (e.t === "file") {
      window.dispatchEvent(new CustomEvent("jack-file", { detail: e.d })); // Jack Code: un file cambiato
    } else if (e.t === "file-pc") {
      window.dispatchEvent(new CustomEvent("jack-file-pc", { detail: e.d })); // Jack Code su un PC
    } else if (e.t === "comando-pc") {
      window.dispatchEvent(new CustomEvent("jack-comando-pc", { detail: e.d })); // e' finito un comando: i file che ha cambiato
    } else if (e.t === "anteprima") {
      window.dispatchEvent(new CustomEvent("jack-anteprima", { detail: e.d })); // apri una pagina nell'anteprima
    } else if (e.t === "editor") {
      window.dispatchEvent(new CustomEvent("jack-editor", { detail: e.d })); // apri un file nell'editor di Jack Code
    } else if (e.t === "sezione") {
      window.dispatchEvent(new CustomEvent("jack-sezione", { detail: e.d })); // Jack Code: apri una sezione del pannello
    } else if (e.t === "guida-jack") {
      window.dispatchEvent(new CustomEvent("jack-guida", { detail: e.d })); // «dove cambio la voce?»: il riquadro sui pulsanti (guida.js)
    } else if (e.t === "guida") {
      window.GuidaJack?.nelSito(conversazioneAttivaId, e.d === "1"); // in un sito c'e' il riquadro «clicca qui»: quello che scrivi adesso puo' essere per lei
    } else if (e.t === "attivita") {
      window.dispatchEvent(new CustomEvent("jack-attivita", { detail: e.d })); // Jack Code: un programma acceso in background
    } else if (e.t === "programma") {
      window.dispatchEvent(new CustomEvent("jack-programma", { detail: e.d })); // un programma che Jack si e' scritto, da far girare qui (abilita.js)
    } else if (e.t === "consenso") {
      window.dispatchEvent(new CustomEvent("jack-consenso", { detail: e.d })); // «Posso eseguire questo comando?»
    } else if (e.t === "scelta") {
      window.dispatchEvent(new CustomEvent("jack-scelta", { detail: e.d })); // una scelta mentre Jack lavora (attese.js)
    } else if (e.t === "coperto") { // una password scritta in chat invece che nella pagina: qui non resta
      const coperta = aggiungiMessaggio("user", "••••••••", posizioneUtente).parentElement;
      coperta.classList.add("ferma");
      rigaUtente?.replaceWith(coperta);
      rigaUtente = coperta;
    } else if (e.t === "tocca") {
      window.dispatchEvent(new CustomEvent("jack-tocca", { detail: e.d })); // una pagina aspetta una cosa che puoi fare solo tu (attese.js)
    } else if (e.t === "passi") {
      window.dispatchEvent(new CustomEvent("jack-passi", { detail: e.d })); // «1 Copia → 2 Incolla → 3 Salva», nel Browser di Jack Code (pannello-browser.js)
    } else if (e.t === "chat-eliminate") {
      ricaricaElenco(); // Jack ha eliminato delle chat (elimina_chat): spariscono subito dall'elenco
    } else if (e.t === "accesso-pc") {
      window.dispatchEvent(new CustomEvent("jack-accesso-pc", { detail: e.d })); // la casella per il PIN di Windows
    } else if (e.t === "schermo-pc" || e.t === "avvertenza") {
      window.dispatchEvent(new CustomEvent("jack-" + e.t, { detail: e.d })); // Jack Code: schermo del PC, avvisi
      if (e.t === "schermo-pc") window.SchermoVivo?.apri(rigaCaricamento, e.d); // sul telefono si vede dal vivo
    } else if (e.t === "fonte") {
      try {
        const f = JSON.parse(e.d);
        if (f.url && !fontiRaccolte.some((x) => x.url === f.url)) fontiRaccolte.push(f);
      } catch {}
    } else if (e.t === "trascrizione") {
      // Quello che il server ha capito di un vocale (o di un audio allegato): la bolla lo mostra col tasto «Trascrizione».
      const d = e.d && typeof e.d === "object" ? e.d : {};
      if (d.nome) window.dispatchEvent(new CustomEvent("jack-trascrizione", { detail: { nome: String(d.nome), testo: String(d.testo || "") } }));
    } else if (e.t === "testo") {
      if (window.JACK_VOCE_ATTIVA) window.dispatchEvent(new CustomEvent("jack-pezzo", { detail: e.d }));
      arrivaTesto(vista, rigaCaricamento, e.d);
    } else if (e.t === "reset") {
      if (window.JACK_VOCE_ATTIVA) window.dispatchEvent(new Event("jack-pezzo-reset"));
      // I passaggi gia' fatti (ricerche, pagine lette) restano validi: si riparte solo col testo.
      ricominciaRisposta(vista, rigaCaricamento);
    }
  };
  // Una riscrittura (Modifica, Reinvia, Rigenera) che non e' nemmeno partita: la chat torna com'era. Dal server, se
  // risponde; se la rete manca ancora tornano a schermo le righe che la riscrittura aveva tolto (prima la chat
  // restava troncata, con il messaggio nuovo mai arrivato).
  const tornaComEra = async () => {
    await apriConversazione(conversazioneAttivaId, true);
    if (!rigaUtente?.isConnected || !righeTolte?.length) return;
    rigaUtente.remove();
    messaggiEl.append(...righeTolte);
    aggiornaPulsantiRigenera();
  };
  try {
    if (nascente) {
      const nata = await nascente.arrivo;
      if (!nata && nascente.obbligata) throw Object.assign(new Error(nascente.perche || "Non sono riuscito a creare la chat: riprova."), { limiteAllegati: true });
      corpo.set("conversation_id", nata || "");
    }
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
      if (esito < 400 && dati.reply === undefined && !dati.in_attesa) esito = 502;
    }
    if (dati?.temporanea) await window.JackTemporanee.ricevi(dati.conversation_id, dati.temporanea); // da adesso c'e' solo qui
    if (lasciata) return;
    if (dati?.in_attesa) {
      // Il messaggio resta nella chat e Jack risponde da solo appena puo': si rilegge la chat, che lo mostra cosi'.
      rigaCaricamento.remove();
      conversazioneAttivaId = dati.conversation_id;
      await apriConversazione(conversazioneAttivaId, true);
      conCalma(() => ricaricaElenco());
      window.JackUso?.presto();
      return;
    }
    if (esito < 400) {
      // A voce l'ultima frase parte adesso: non aspetta che le ultime parole finiscano di comparire ne' la bolla
      // definitiva (conv-l6). Piu' sotto l'evento non si ripete.
      if (window.JACK_VOCE_ATTIVA && typeof dati?.reply === "string") {
        rispostaDetta = true;
        window.dispatchEvent(new CustomEvent("jack-risposta", { detail: String(dati.reply) }));
      }
      await finisciDiScrivere(vista);
      if (lasciata) return;
    }
    if (esito >= 400 && dati.fermato && dati.salvato && vista.testo.trim()) {
      // Stop con qualcosa di gia' scritto: il testo resta dov'e', con «riprendi» subito sotto (prima spariva e
      // ricompariva dopo aver riletto la chat). Se il server ne ha salvata qualche parola in piu', si allinea da solo.
      await finisciDiScrivere(vista);
      if (lasciata) return;
      const scritto = vista.testo;
      if (dati.conversation_id) conversazioneAttivaId = dati.conversation_id;
      risolviRisposta(vista, rigaCaricamento, scritto + MARCATORE_INTERROTTA, posizioneUtente + 1, passiRagionamento, fontiRaccolte);
      numMessaggi = posizioneUtente + 2;
      conCalma(() => ricaricaElenco());
      allineaInterrotta(conversazioneAttivaId, posizioneUtente + 1, scritto);
      return;
    }
    if (esito >= 400) {
      rigaCaricamento.remove();
      if (riscrittura) {
        // Il server non ha toccato nulla: ripristina la conversazione com'era.
        await tornaComEra();
        // Intanto hai aperto un'altra chat: l'errore non deve comparire li'.
        if (lasciata) return;
      }
      if (dati.salvato) {
        // Il server ha salvato il messaggio e il motivo per cui Jack non ha risposto: si ricarica per mostrarli.
        conversazioneAttivaId = dati.conversation_id;
        await apriConversazione(conversazioneAttivaId, true);
      } else if (dati.fermato) {
        // Stop premuto da un altro dispositivo prima che il messaggio fosse salvato: torna nella casella, non si perde.
        rimettiNellaCasella(riscrittura, testo, lista);
        if (riscrittura) await tornaComEra();
      } else {
        // Il messaggio torna nella casella, con i suoi allegati. Finito il limite lo dice la scheda sopra la casella, con
        // «Rispondimi appena riparte»; se no un avviso col motivo.
        rimettiNellaCasella(riscrittura, testo, lista);
        if (dati.crediti_finiti && dati.riparte_ts) window.JackLimite.mostra(dati);
        else {
          frasiDiErrore.add(dati.error);
          avviso(dati.error || "Non è andata: riprova.", 8000);
        }
      }
      if (r.status === 423) chiediPin();
      if (r.status === 401) tornaAEntrare();
      return;
    }
    numMessaggi = posizioneUtente + 2;
    if (dati.conversation_id && dati.conversation_id !== conversazioneAttivaId) {
      conversazioneAttivaId = dati.conversation_id;
    }
    const nomeScelto = (id) => titoliScelti.has(id) || rinominaInCorso?.id === id;
    if (dati.titolo_chiesto) titoliScelti.delete(conversazioneAttivaId); // «rinomina questa chat…» scritto in chat: vale l'ultimo
    if (dati.title && !nomeScelto(conversazioneAttivaId)) {
      const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
      if (conv) conv.title = dati.title;
      else conversazioni.unshift({ id: conversazioneAttivaId, title: dati.title });
    }
    if (dati.titolo_dopo) {
      // Il titolo della chat nuova si scrive ancora: arriva da solo nell'elenco, senza far aspettare la risposta.
      setTimeout(ricaricaElenco, 3000);
      setTimeout(ricaricaElenco, 9000);
    }
    risolviRisposta(vista, rigaCaricamento, dati.reply, posizioneUtente + 1, passiRagionamento, fontiRaccolte, undefined, dati.ai, dati.ricevute);
    for (const a of dati.avvisi || []) mostraAvvisoCrediti(a);
    conCalma(() => renderizzaConversazioni());
    if (window.notificaRisposta) window.notificaRisposta(dati.reply);
    if (!rispostaDetta) window.dispatchEvent(new CustomEvent("jack-risposta", { detail: dati.reply }));
    riuscito = true;
  } catch (e) {
    if (lasciata) return;
    const scritto = vista.testo;
    // Fermata con qualcosa di scritto, o connessione caduta mentre Jack va avanti lo stesso: la riga resta a schermo
    // (prima il testo spariva e ricompariva).
    const fermata = e.name === "AbortError" && scritto.trim();
    const continua = e.name !== "AbortError" && !e.limiteAllegati && conversazioneAttivaId && (ricevuto || !riscrittura);
    if (!fermata && !continua) rigaCaricamento.remove();
    if (e.limiteAllegati) {
      // Gli allegati non sono partiti (limite del piano, archivio non raggiungibile): tutto torna nella casella.
      if (riscrittura) await tornaComEra();
      else rimettiNellaCasella(false, testo, lista);
      avviso(e.message, 8000);
    } else if (e.name === "AbortError") {
      // Stop: il server salva la parte di risposta gia' scritta.
      if (scritto.trim()) {
        // Quello che c'e' a schermo resta li', con «riprendi» subito sotto (prima spariva per piu' di un secondo). Intanto
        // il server salva la sua parte: se ha qualche parola in piu', il messaggio si allinea da solo.
        await finisciDiScrivere(vista);
        risolviRisposta(vista, rigaCaricamento, scritto + MARCATORE_INTERROTTA, posizioneUtente + 1, passiRagionamento, fontiRaccolte);
        numMessaggi = posizioneUtente + 2;
        // La domanda dopo (a voce, o quella in fila) parte subito: elenco e allineamento si fanno intanto. Prima si
        // aspettavano 900 ms e due ricariche (conv-l4). Il server ha gia' salvato: lo fa prima di rispondere allo Stop.
        conCalma(() => ricaricaElenco());
        allineaInterrotta(conversazioneAttivaId, posizioneUtente + 1, scritto).catch(() => {});
      } else if (riscrittura) {
        await apriConversazione(conversazioneAttivaId, true);
      } else if (lista.length && conversazioneAttivaId) {
        // Con allegati il messaggio e' gia' salvato nella chat: si ricarica.
        await apriConversazione(conversazioneAttivaId, true);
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
    } else if (riscrittura) {
      // Riscrittura mai partita (niente rete): la chat torna com'era. Prima restava troncata, e l'avviso diceva
      // che il messaggio era di nuovo nella casella anche se non c'era.
      await tornaComEra();
      avviso("Connessione assente: riprova tra poco.", 8000);
    } else {
      // Mai partito (niente rete): il messaggio torna nella casella, da rimandare.
      rimettiNellaCasella(false, testo, lista);
      avviso("Niente rete: il messaggio non è partito ed è di nuovo nella casella.", 8000);
    }
  } finally {
    if (lasciata) {
      urlTemporanei.push(...blobTemporanei);
      // La pagina e' gia' su un'altra chat. Se pero' il messaggio non e' mai arrivato a Jack, non deve sparire.
      if (!riscrittura && !(temporanea && ricevuto)) cercaMessaggio(corpo.get("conversation_id"), { testo, lista, da: cercaDa, ricevuto, temporanea });
      return;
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
    // (Sotto la voce no: lo scorrimento non si legge, e la casella e' coperta.)
    const vicinoAlFondo = !sottoLaVoce() && messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight < 120;
    // Nemmeno se scrive nel pannello di Jack Code: il resto del codice, o del comando, finirebbe nel messaggio.
    if (vicinoAlFondo && !window.matchMedia("(pointer: coarse)").matches && !document.activeElement?.matches(".pannello-code input, .pannello-code textarea")) inputEl.focus();
    // Avevi scritto mentre la chat si stava ancora aprendo (server lento): l'apertura non l'ha disegnata per non
    // coprire il tuo messaggio, e la sagoma restava in cima per sempre, senza i messaggi di prima. Ora che
    // Jack ha risposto la chat si carica per intero.
    if (riuscito && conversazioneAttivaId && messaggiEl.querySelector(".caricamento-conversazione")) {
      const idChat = conversazioneAttivaId;
      // Gli avvisi sotto la risposta (crediti quasi finiti, chat lunga) non sono salvati nella chat: dopo la
      // ricarica tornano al loro posto.
      const avvisi = [];
      for (let x = rigaUtente?.nextElementSibling; x; x = x.nextElementSibling) {
        if (x.classList.contains("riga-nota")) avvisi.push(x);
      }
      apriConversazione(idChat).then(() => {
        const persi = avvisi.filter((a) => !a.isConnected);
        if (conversazioneAttivaId !== idChat || !persi.length) return;
        messaggiEl.append(...persi);
        messaggiEl.scrollTop = messaggiEl.scrollHeight;
      });
    }
    if (riaggancia) seguiRispostaInCorso(conversazioneAttivaId, { testo, lista, da: cercaDa }, undefined, { riga: rigaCaricamento, vista });
    else svuotaCodaMessaggi();
    if (lista.length) caricaLimitiAllegati(true); // i file di oggi e lo spazio sono cambiati
  }
}

// La riga in cui Jack ha scritto diventa il messaggio definitivo, li' dov'e': il testo resta, l'atomo lascia il posto ai
// pulsanti, sotto compaiono fonti e proposte. riga: quella del pensiero, se la risposta e' arrivata tutta insieme.
function risolviRisposta(vista, riga, testo, indice, passi, fonti, quando, ai, ricevute) {
  clearTimeout(vista.attesa);
  if (!vista.riga) iniziaRisposta(vista, riga);
  const conto = contoPensiero(riga);
  riga._definitiva = true;
  clearTimeout(vista.pausa);
  const metti = () => {
    aggiungiMessaggio("assistant", testo, indice, passi?.length ? passi : conto.passi, fonti, quando, ai, ricevute, { viva: vista, tempi: conto.tempi, secondi: conto.secondi });
    aggiornaPulsantiRigenera();
    if (!codaMessaggi.length) window.mostraProposteJack?.(); // con un messaggio in fila sparirebbero subito
  };
  // Sotto la voce niente misure delle righe ne' scorrimento: la chat non si vede (B10).
  if (sottoLaVoce()) return metti();
  conScivolo(metti);
  Fondo.accompagna();
}

// Dopo uno Stop: il server ha salvato la risposta fin dove era arrivata, che puo' essere qualche parola piu' in la' di
// quella vista qui. Se serve si aggiorna solo quel messaggio; se la chat e' cambiata per altro, si ricarica.
async function allineaInterrotta(convId, indice, scritto) {
  if (!convId) return;
  const r = await api(`/api/conversations/${convId}/messages`);
  if (!r.ok || convId !== conversazioneAttivaId) return;
  const msgs = (await r.json()).messages || [];
  const ultimo = msgs[indice];
  // Intanto e' partita un'altra domanda: niente ridisegni sopra (cancellerebbero lei e la risposta in arrivo).
  if (conversazioneAttivaId !== convId || inviandoOra) return;
  if (msgs.length !== indice + 1 || ultimo?.role !== "assistant") return apriConversazione(convId, true);
  salvaMessaggiInCache(convId, msgs);
  const riga = messaggiEl.querySelector(`.riga.jack[data-indice="${indice}"]`);
  const suo = ultimo.content.replace(MARCATORE_INTERROTTA, "").trim();
  if (!riga || suo === scritto.trim()) return;
  const x = ultimo.extra || {};
  aggiungiMessaggio("assistant", ultimo.content, indice, x.passi, x.fonti, ultimo.created_at, x.ai, x.ricevute, { tempi: x.tempi, secondi: x.pensato, posto: riga });
  aggiornaPulsantiRigenera();
}

// Il messaggio non e' partito: testo e allegati tornano nella casella, da correggere e rimandare.
function rimettiNellaCasella(riscrittura, testo, lista) {
  if (riscrittura) return;
  const righe = messaggiEl.querySelectorAll(".riga.utente");
  if (righe.length) righe[righe.length - 1].remove();
  nellaCasella(testo, lista);
}

// Testo e allegati nella casella, sopra a quello che intanto ci hai scritto: non si perde ne' l'uno ne' l'altro.
function nellaCasella(testo, lista) {
  const scritto = inputEl.value.trim();
  if (testo && scritto !== testo.trim()) { inputEl.value = scritto ? `${testo}\n${inputEl.value}` : testo; ridimensionaInputMessaggio(); }
  const nuovi = (lista || []).filter((f) => !fileInAttesa.some((x) => x.file === f));
  if (nuovi.length) rimettiAllegati(nuovi);
}

// I messaggi mai arrivati a Jack di una chat che non hai davanti: aspettano li', e tornano nella casella quando la riapri.
const nonPartiti = new Map();
function mettiDaParte(convId, { testo, lista }) {
  if (!convId || conversazioneAttivaId === convId) {
    nellaCasella(testo, lista);
    avviso("Il messaggio non è arrivato a Jack: è di nuovo nella casella, rimandalo.", 8000);
    return;
  }
  nonPartiti.set(convId, [...(nonPartiti.get(convId) || []), { testo, lista: lista || [] }]);
  avviso("Un messaggio non è arrivato a Jack: riapri quella chat e lo ritrovi nella casella.", 8000);
}
function riprendiNonPartiti(convId) {
  const suoi = nonPartiti.get(convId);
  if (!suoi) return;
  nonPartiti.delete(convId);
  nellaCasella(suoi.map((m) => m.testo).filter(Boolean).join("\n"), suoi.flatMap((m) => m.lista));
}

// Il messaggio e' nella chat, sul server? da: la posizione a cui era stato scritto; prima di quella ci sono i messaggi
// vecchi, che non contano anche se uguali («si'», «continua»). null: non si riesce a saperlo.
async function messaggioArrivato(convId, { testo, da }) {
  const r = await api(`/api/conversations/${convId}/messages`);
  if (!r.ok) return r.status === 404 ? true : null; // 404: la chat non c'e' piu', niente da rimettere
  const msgs = (await r.json().catch(() => ({}))).messages || [];
  const pulito = (x) => String(x || "").replace(/\s+/g, " ").trim();
  const mio = pulito(testo);
  return msgs.slice(da !== null && da <= msgs.length ? da : Math.max(0, msgs.length - 2)).some((m) => {
    if (m.role !== "user") return false;
    const suo = pulito(separaAllegati(m.content).testo);
    return !mio || suo === mio || (mio.length >= 40 && suo.includes(mio));
  });
}

// Hai cambiato chat mentre il messaggio partiva: appena la rete c'e' si guarda se Jack l'ha ricevuto.
async function cercaMessaggio(convId, invio) {
  if (!convId) { if (!invio.ricevuto) mettiDaParte(null, invio); return; }
  if (invio.temporanea) return mettiDaParte(convId, invio);
  for (let n = 0; n < 60; n++) {
    await new Promise((ok) => setTimeout(ok, Math.min(20000, 2500 + n * 1000)));
    const stato = await fetch(`/api/chat/in-corso?conv=${encodeURIComponent(convId)}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (stato?.in_corso) return; // ci sta gia' lavorando
    const arrivato = stato && await messaggioArrivato(convId, invio);
    if (arrivato) return;
    if (arrivato === false) break;
  }
  mettiDaParte(convId, invio);
}

// Nella casella tornano i file scelti e, col loro indirizzo e senza riscaricarli, quelli gia' sul server ({nome, url}).
function rimettiAllegati(lista) {
  for (const a of lista) if (!(a instanceof Blob)) fileInAttesa.push({ file: { ...a, name: a.nome }, tipo: tipoAllegato(a), anteprimaUrl: a.url });
  aggiungiFiles(lista.filter((f) => f instanceof Blob));
}

// Jack sta rispondendo senza che questa pagina riceva il testo (app chiusa e riaperta, rete caduta, messaggio scritto
// da un altro dispositivo): con la diretta (diretta.js) si vedono i passaggi e il testo mentre arrivano, senza si
// aspetta che finisca. Alla fine la risposta salvata prende il posto di quella in arrivo.
// invio: {testo, lista, da} del messaggio appena mandato, quando non si sa se e' arrivato.
// statoNoto: lo stato gia' noto (l'evento «inizio» della diretta), senza chiederlo al server.
// ripresa: {riga, vista} di una risposta che questa pagina stava gia' mostrando quando la connessione e' caduta.
let chatSeguita = null;
// La chat di cui si sta aspettando la risposta qui sotto («Sto pensando» acceso senza un invio di questa pagina).
// Serve ad apriConversazione: se intanto apri un'altra chat, quella si deve disegnare lo stesso.
let chatInAttesa = null;
async function seguiRispostaInCorso(convId, invio, statoNoto, ripresa) {
  if (!convId || chatSeguita === convId) {
    ripresa?.riga.remove();
    if (convId && invio) cercaMessaggio(convId, invio);
    return;
  }
  const chiedi = () => fetch(`/api/chat/in-corso?conv=${encodeURIComponent(convId)}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const pausa = () => new Promise((ok) => setTimeout(ok, 2500));
  chatSeguita = convId;
  let riga = ripresa?.riga || null;
  let dalVivo = null, lasciata = false;
  try {
    let stato = statoNoto || await chiedi();
    // senza rete si riprova finche' torna
    for (let n = 0; !stato && invio && n < 120; n++) { await pausa(); stato = await chiedi(); }
    if (!stato) {
      if (invio) rimettiSeNonArrivato(convId, invio, null);
      return;
    }
    if (stato.in_corso && conversazioneAttivaId === convId && !inviandoOra) {
      inviandoOra = true;
      chatInAttesa = convId;
      window.JackLimite.togliRigaInAttesa(); // aspettava il limite: adesso Jack risponde
      if (stato.testo && !messaggiEl.querySelector(".riga.utente:last-of-type .msg")?.textContent.includes(stato.testo.slice(0, 40))) {
        aggiungiMessaggio("user", stato.testo, numMessaggi);
      }
      if (!riga?.isConnected) {
        riga = mostraCaricamento(stato.secondi || 0);
        if (!sottoLaVoce()) Fondo.salta();
      }
      impostaInvioOccupato(true, true);
      fermaRisposta = () => fetch("/api/chat/ferma", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ conv_id: convId }) }).catch(() => {});
      // Vai in un'altra chat: la pagina e' subito libera. Se ne accorgeva dopo 20 secondi, e chi tornava prima trovava il pannello di Jack Code di quella
      // lasciata, e non vedeva piu' la risposta arrivare.
      lasciaInvioInCorso = () => {
        lasciata = true;
        lasciaInvioInCorso = fermaRisposta = chatSeguita = chatInAttesa = null;
        inviandoOra = false;
        impostaInvioOccupato(false);
        dalVivo?.chiudi();
      };
      for (const a of stato.attese || []) window.Attese?.mostra(a.k, a.d); // permessi e scelte che ti aspettano
      // In diretta la fine arriva da sola (il server si controlla solo ogni tanto, per sicurezza); senza, ogni 2,5 s.
      dalVivo = window.Diretta?.segui(convId, stato, riga, ripresa?.vista) || null;
      while (!lasciata && stato?.in_corso && conversazioneAttivaId === convId) {
        window.GuidaJack?.nelSito(convId, !!stato.guida);
        if (dalVivo ? await dalVivo.aspetta(dalVivo.inDiretta() ? 20000 : 2500) : (await pausa(), false)) break;
        stato = (await chiedi()) || stato;
      }
      if (lasciata) return;
      lasciaInvioInCorso = fermaRisposta = null;
      inviandoOra = false;
      chatInAttesa = null;
      impostaInvioOccupato(false);
      // Non «jack-invio-finito»: la voce, i messaggi in fila e il risveglio ripartirebbero anche qui.
      if (conversazioneAttivaId === convId) window.dispatchEvent(new Event("jack-seguita"));
      // La risposta salvata al posto di quella in arrivo, senza ridisegnare la chat (se lo schermo combacia).
      if (dalVivo && conversazioneAttivaId === convId && await dalVivo.concludi()) return;
    } else if (!invio) {
      return; // nessun lavoro in corso: la chat mostrata e' gia' giusta
    }
    if (conversazioneAttivaId === convId) {
      await apriConversazione(convId);
    }
    if (invio) rimettiSeNonArrivato(convId, invio, await messaggioArrivato(convId, invio));
  } finally {
    // Dopo la ricarica (prima si toglievano subito e per un attimo la risposta spariva dallo schermo)
    dalVivo?.chiudi();
    if (!riga?._definitiva) riga?.remove();
    if (!lasciata && chatSeguita === convId) chatSeguita = null;
    window.Diretta?.riprendi(convId); // intanto ne era cominciata, o finita, un'altra
    svuotaCodaMessaggi();
  }
}

// La rete era caduta mentre partiva il messaggio (spesso: Jack online si stava aggiornando e il server ripartiva):
// se la chat ricaricata non lo ha, si rimanda da solo, una volta. Se non arriva neanche cosi', torna nella casella.
// Prima tornava sempre nella casella con «rimandalo» (21/12: due volte di fila mentre il server si aggiornava).
const rimandatiDaSoli = new Set();
function rimettiSeNonArrivato(convId, invio, arrivato) {
  const { testo, lista } = invio;
  if (arrivato) return;
  if (conversazioneAttivaId !== convId) return mettiDaParte(convId, invio); // intanto sei in un'altra chat
  if (arrivato === false && !lista.length && !rimandatiDaSoli.has(testo) && !inputEl.value.trim() && !inviandoOra) {
    rimandatiDaSoli.add(testo);
    setTimeout(() => rimandatiDaSoli.delete(testo), 120000);
    avviso("La connessione con Jack era caduta: rimando il messaggio.", 4000);
    inviaMessaggio(testo, []);
    return;
  }
  for (const r of messaggiEl.querySelectorAll(".riga.utente[data-indice]")) if (Number(r.dataset.indice) >= (invio.da ?? numMessaggi)) r.remove();
  mettiDaParte(convId, invio);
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
// «Tutti i tipi» (la barra seguita dall'asterisco) qui si scrive con \x2a al posto dell'asterisco: e' lo stesso
// carattere. Scritta per esteso, la raccolta delle frasi da tradurre la prendeva per l'inizio di un commento e
// saltava tutte le frasi delle righe dopo (quelle della dettatura restavano in italiano).
const ACCEPT_ALLEGATI = {
  file: document.getElementById("input-file").accept,
  foto: "image/\x2a",
  galleria: "image/\x2a,video/\x2a",
  video: "video/\x2a",
  audio: "audio/\x2a",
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
for (const tipo of ["load", "loadeddata"]) {
  messaggiEl.addEventListener(tipo, (e) => {
    e.target.classList?.add("caricata");
    if (e.target.matches?.("img.media-generato")) ricordaMisura(e.target);
  }, true);
}

inputFile.addEventListener("change", () => {
  if (!inputFile.files || !inputFile.files.length) return;
  aggiungiFiles(inputFile.files);
  // cosi' si puo' scegliere piu' volte lo stesso file (reselezionabile)
  inputFile.value = "";
});

// Niente piu' pulsante globale "X" per togliere l'allegato: ogni chip ha la sua X in alto
// a destra (vedi disegnaAllegati), come nelle altre app di chat.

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

// Quando e' partito l'ultimo messaggio: un secondo tocco subito dopo (doppio tocco, o «non e' partito?») non
// deve fermare la risposta appena chiesta (21/12: il messaggio spariva e tornava nella casella).
let inviatoAlle = 0;
// Sul telefono il tocco su Invia toglieva il fuoco alla casella: la tastiera si chiudeva, il pulsante si spostava
// prima del clic e il tocco andava a vuoto. Cosi' la casella resta attiva e il pulsante fermo.
btnInvia.addEventListener("mousedown", (e) => e.preventDefault());
const PAUSA_DOPO_INVIO = 1500;
formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const testo = inputEl.value.trim();
  const files = fileInAttesa.map((f) => f.file);
  if (inviandoOra) {
    if (!testo && !files.length) {
      // Fermare si puo' solo col tocco sul quadratino, non con Invio a casella vuota, e non subito dopo l'invio.
      const dalPulsante = e.submitter === btnInvia;
      if (fermaRisposta && dalPulsante && btnInvia.classList.contains("stop") && Date.now() - inviatoAlle > PAUSA_DOPO_INVIO) {
        fermaRisposta();
      }
      return;
    }
    if (window.GuidaJack?.ascolta(testo, files)) {   // «fatto», «non lo trovo», «devo pagare?» mentre segui il riquadro in un sito: risponde subito
      inputEl.value = "";
      ridimensionaInputMessaggio();
      return;
    }
    if (!files.length && RE_VELOCE.test(testo)) {
      // «Fai veloce» mentre Jack lavora sul PC: accelera subito, senza aspettare la fine della risposta.
      inputEl.value = "";
      ridimensionaInputMessaggio();
      fetch("/api/chat/veloce", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ conv_id: conversazioneAttivaId }) })
        .then((r) => (r.ok ? r.json() : {}))
        .catch(() => ({}))
        .then((d) => {
          if (d.accelera) return avviso("Ok, Jack fa più veloce.");
          codaMessaggi.push({ testo, files, chat: conversazioneAttivaId });  // non sta usando il PC: come sempre
          aggiornaCodaMessaggio();
          svuotaCodaMessaggi(); // se intanto Jack ha finito parte subito
        });
      return;
    }
    codaMessaggi.push({ testo, files, chat: conversazioneAttivaId });
    inputEl.value = "";
    ridimensionaInputMessaggio();
    rimuoviAllegato();
    aggiornaCodaMessaggio();
    return;
  }
  if (!testo && !files.length) return;
  mandaDallaCasella(testo, files);
});
// prima: quello che deve cambiare sulla pagina dopo aver segnato da dove parte il messaggio (jackcode.js).
function mandaDallaCasella(testo, files, prima) {
  inviatoAlle = Date.now();
  segnaPartenzaInvio(); // prima di svuotare la casella: il messaggio parte da li'
  togliAvviso(); // «non e' partito», «il PC e' spento»: riguardava il tentativo di prima
  prima?.();
  inputEl.value = "";
  ridimensionaInputMessaggio();
  inviaMessaggio(testo, files);
  rimuoviAllegato();
}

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

// Microfono: detta nella casella. La barra ha tre stati (data-stato): «prepara» finche' il microfono non registra
// davvero (punto grigio fermo), «ascolto» da li' (bip, punto rosso che batte, «Ti ascolto», il Filo
// che segue la voce), «trascrive» mentre il server scrive quello che hai detto («Scrivo»).
let dettatura = null;
const barraDettatura = document.createElement("div");
barraDettatura.className = "barra-dettatura";
barraDettatura.hidden = true;
// Il Filo (ascolto.js): un canvas disegnato dal motore unico delle animazioni. Prima 120 barre riscritte 14 volte al
// secondo, ognuna con la sua transizione (B9).
const ondeDettatura = window.JackAscolto.onde();
const testoDettatura = document.createElement("div");
testoDettatura.className = "dettatura-testo";
// Il lettore di schermo dice lo stato («Ti ascolto», «Scrivo»), non ogni parola provvisoria: prima il testo dal vivo
// era aria-live e ripeteva tutto a ogni parola (dettatura-e11). Il testo finale si legge nella casella.
const annuncioDettatura = document.createElement("span");
annuncioDettatura.className = "dettatura-annuncio";
annuncioDettatura.setAttribute("role", "status");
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
const fineDettatura = bottoneDettatura("", "dettatura-ok", "Ho finito: lascia il testo nella casella");
fineDettatura.innerHTML = '<i aria-hidden="true"></i>';
const inviaDettatura = bottoneDettatura("", "dettatura-invia", "Ho finito: invia");
const FRECCIA_SU = '<svg viewBox="0 0 24 24" class="icona"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>';
inviaDettatura.innerHTML = FRECCIA_SU;
const tempoDettatura = document.createElement("span");
tempoDettatura.className = "dettatura-tempo";
const puntoDettatura = document.createElement("i");
puntoDettatura.className = "dettatura-punto";
rigaDettatura.append(annullaDettatura, puntoDettatura, tempoDettatura, ondeDettatura.el, fineDettatura, inviaDettatura);
barraDettatura.append(testoDettatura, rigaDettatura, annuncioDettatura);
formEl.before(barraDettatura);
// Lo stato della barra e il segnaposto, scritto qui nella lingua di Jack: nel CSS restava sempre in italiano (B22).
function statoDettatura(stato, segnaposto) {
  barraDettatura.dataset.stato = stato;
  testoDettatura.dataset.vuoto = traduciFrase(segnaposto);
  annuncioDettatura.textContent = stato === "prepara" ? "" : testoDettatura.dataset.vuoto;
}
const tempoScritto = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

// Impostazioni del microfono: restano su questo dispositivo. La lingua non si sceglie: Jack
// capisce da solo in che lingua parli.
const sceltaVoce = (() => {
  const base = { dispositivo: "", premuto: false, invia: false };
  try { return { ...base, ...JSON.parse(localStorage.getItem("jack_mic") || "{}"), lingua: "auto" }; } catch { return { ...base, lingua: "auto" }; }
})();
const salvaSceltaVoce = () => { try { localStorage.setItem("jack_mic", JSON.stringify(sceltaVoce)); } catch { /* memoria piena o bloccata */ } };

// Finito di parlare la casella torna al posto della barra: stessa cornice, e quello che c'e' dentro rientra (stile-chat.css, .torna).
let casellaTorna = 0;
function tornaCasella() {
  clearTimeout(casellaTorna);
  formEl.classList.add("torna");
  casellaTorna = setTimeout(() => formEl.classList.remove("torna"), 320);
}
let inviaAllaFine = false;
let testoDettato = ""; // l'ultima dettatura: se e' (quasi tutta) dentro il messaggio, Jack sa che una parola puo' essere trascritta male
// Le parole mentre parli: quelle gia' scritte restano ferme, le nuove affiorano. Prima si riscriveva tutto a ogni parola.
function scriviDettato(testo) {
  const c = testoDettatura, gia = c.textContent;
  if (testo === gia) return;
  let uguali = 0;
  while (uguali < gia.length && gia[uguali] === testo[uguali]) uguali += 1;
  uguali = testo.lastIndexOf(" ", uguali) + 1; // una parola non si spezza a meta'
  const nuove = document.createElement("span");
  nuove.className = "dettatura-nuove";
  nuove.textContent = testo.slice(uguali);
  c.replaceChildren(testo.slice(0, uguali), nuove);
  c.scrollTop = c.scrollHeight;
}
function avviaDettatura() {
  if (vocale) return;
  // Se Jack sta leggendo ad alta voce smette: la sua voce finiva nel testo dettato (dettatura-b9).
  if (typeof fermaLettura === "function") fermaLettura();
  const daTastiera = !TASTIERA_TOUCH && document.activeElement === btnMic; // prima che il microfono sparisca
  const prima = inputEl.value.trim();
  const unisci = (testo) => {
    inputEl.value = [prima, testo].filter(Boolean).join(" ");
    ridimensionaInputMessaggio();
    scriviDettato(inputEl.value);
  };
  testoDettatura.textContent = prima;
  inviaAllaFine = false;
  let partenza = 0;
  let orologio = 0;
  let suonato = false;
  let chiusa = false;
  const scriviTempo = () => { tempoDettatura.textContent = tempoScritto(partenza ? Math.floor((Date.now() - partenza) / 1000) : 0); };
  // Il bip di fine, una volta sola, e solo se c'e' stato quello d'inizio.
  const suonaFine = () => {
    if (suonato || !partenza) return;
    suonato = true;
    window.JackAscolto.suono(false);
  };
  scriviTempo();
  const chiudi = () => {
    chiusa = true;
    clearInterval(orologio);
    dettatura = null;
    barraDettatura.hidden = true;
    formEl.classList.remove("in-dettatura");
    tornaCasella();
    btnMic.classList.remove("attivo");
    ridimensionaInputMessaggio(); // con la casella di nuovo visibile
    if (!TASTIERA_TOUCH) inputEl.focus(); // sul computer si continua a scrivere, o Invio lo manda (dettatura-e4)
  };
  statoDettatura("prepara", "");
  formEl.classList.add("in-dettatura");
  barraDettatura.hidden = false;
  btnMic.classList.add("attivo");
  // Il microfono sparisce con la casella: chi usa la tastiera ritrova il fuoco su ■ (dettatura-e11).
  if (daTastiera) fineDettatura.focus({ preventScroll: true });
  const premuto = sceltaVoce.premuto;
  const corrente = window.JackAscolto.avvia({
    // Tenendo premuto decide il dito; se no si ferma dopo una pausa di 2,5 s (prima 4: si aspettava troppo,
    // dettatura-l1). Con «Invia appena finisco» restano 4 s: il messaggio parte da solo, meglio non tagliarlo.
    silenzio: premuto ? 300000 : sceltaVoce.invia ? 4000 : 2500,
    attesa: premuto ? 300000 : 9000,
    continua: !premuto,
    dispositivo: sceltaVoce.dispositivo,
    lingua: sceltaVoce.lingua,
    // Il bip e «Ti ascolto» quando il microfono registra davvero: prima suonavano subito, e col microfono lento le
    // prime parole dette dopo il bip si perdevano (B1).
    pronto() {
      if (chiusa) return;
      window.JackAscolto.suono(true);
      statoDettatura("ascolto", "Ti ascolto");
      partenza = Date.now();
      scriviTempo();
      orologio = setInterval(scriviTempo, 500);
    },
    livello: (v) => ondeDettatura.livello(v),
    parole: unisci,
    // Microfono chiuso, il server scrive: il bip di fine adesso, non dopo la trascrizione (dettatura-b8).
    chiuso: () => {
      clearInterval(orologio);
      statoDettatura("trascrive", "Scrivo");
      suonaFine();
    },
    fine(testo) {
      if (testo) { unisci(testo); testoDettato = testo; }
      else avviso(premuto ? "Tieni premuto il microfono mentre parli." : "Non ti ho sentito: controlla il microfono e riprova.");
      suonaFine();
      const invia = Boolean(testo) && (inviaAllaFine || sceltaVoce.invia);
      chiudi();
      if (invia) formEl.requestSubmit();
    },
    errore(messaggio) {
      avviso(messaggio, 6000);
      chiudi();
    },
  });
  if (chiusa) return; // il microfono non si e' nemmeno aperto: l'errore e' gia' detto (prima la dettatura restava bloccata)
  dettatura = corrente;
  corrente.annullaTutto = () => {
    corrente.annulla();
    unisci("");
    chiudi();
  };
  corrente.chiudiSubito = () => { corrente.annulla(); chiudi(); };
}

btnMic.addEventListener("click", (e) => {
  if (vocale || performance.now() < clicDopoVocale) return; // il clic che arriva lasciando il dito dopo un vocale
  if (sceltaVoce.premuto && e.detail) return; // col dito o col mouse: pensa la pressione
  if (dettatura) dettatura.stop(); else avviaDettatura();
});
btnMic.addEventListener("pointerdown", (e) => {
  if (!sceltaVoce.premuto || e.button !== 0 || dettatura || vocale) return;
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

// --- Il vocale --------------------------------------------------------------------------------------------------------
// Tenendo premuto il microfono almeno 300 ms (se «Tieni premuto per registrare» e' spento: il tocco resta la
// dettatura), o da «Registra un vocale» nel menu +. Lasci e parte; scorri a sinistra e si annulla; scorri in su e si
// blocca: registra anche senza dito, ✕ lo butta e ↑ lo manda. Va come un audio allegato: il server lo trascrive una
// volta sola, come ogni audio, dentro i minuti del piano. Niente bip: una vibrazione leggera (ascolto.js).
const VOCALE_TIENI = 300;   // ms di pressione prima che parta
const VOCALE_ANNULLA = 96;  // px a sinistra: annulla
const VOCALE_BLOCCA = 72;   // px in su: blocca
const VOCALE_MINIMO = 0.8;  // s: piu' corto e' un tocco sfuggito, non si manda
const VOCALE_MASSIMO = 300; // s: il tetto di ascolto.js per i vocali
let vocale = null;
let clicDopoVocale = 0;
let sfumaVocale = 0;
const barraVocale = document.createElement("div");
barraVocale.className = "barra-vocale";
barraVocale.hidden = true;
barraVocale.setAttribute("role", "group");
barraVocale.setAttribute("aria-label", "Registra un vocale");
const annullaVocale = bottoneDettatura("✕", "dettatura-no", "Annulla (Esc)");
const puntoVocale = document.createElement("i");
puntoVocale.className = "dettatura-punto";
const tempoVocale = document.createElement("span");
tempoVocale.className = "dettatura-tempo";
const filoVocale = window.JackAscolto.onde();
const scorriVocale = document.createElement("span");
scorriVocale.className = "vocale-scorri";
scorriVocale.textContent = "‹ Scorri per annullare";
const cortoVocale = document.createElement("span");
cortoVocale.className = "vocale-corto";
cortoVocale.textContent = "Tieni premuto per registrare";
const inviaVocale = bottoneDettatura("", "dettatura-invia", "Ho finito: invia");
inviaVocale.innerHTML = FRECCIA_SU;
barraVocale.append(annullaVocale, puntoVocale, tempoVocale, filoVocale.el, scorriVocale, cortoVocale, inviaVocale);
formEl.before(barraVocale);
// Sopra il dito, la pillola col lucchetto: scorrendo in su il vocale si blocca.
const lucchettoVocale = document.createElement("div");
lucchettoVocale.className = "vocale-lucchetto";
lucchettoVocale.hidden = true;
lucchettoVocale.setAttribute("aria-hidden", "true");
lucchettoVocale.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><rect x="6" y="11" width="12" height="9" rx="2"/><path d="M9 11V8a3 3 0 0 1 6 0v3"/></svg>' +
  '<svg viewBox="0 0 24 24" class="icona"><polyline points="7 14 12 9 17 14"/></svg>';
document.body.append(lucchettoVocale);

// I 28 livelli della bolla (il piu' alto di ogni gruppo), da 0 a 1: il silenzio della stanza resta in basso, la voce
// piu' forte del vocale arriva in cima.
function livelliBolla(livelli) {
  const tutti = Array.isArray(livelli) ? livelli : [];
  const n = tutti.length;
  const fuori = new Array(28).fill(0);
  if (!n) return fuori;
  for (let k = 0; k < 28; k++) {
    const da = Math.floor((k * n) / 28);
    const a = Math.max(da + 1, Math.floor(((k + 1) * n) / 28));
    let alto = 0;
    for (let i = da; i < a && i < n; i++) alto = Math.max(alto, Number(tutti[i]) || 0);
    fuori[k] = Math.max(0, Math.min(1, (alto - 0.2) / 0.6));
  }
  const cima = Math.max(...fuori);
  return fuori.map((x) => Math.round((cima > 0.05 ? x / cima : x) * 100) / 100);
}

function avviaVocale({ dito = null, x = 0, y = 0, bloccato = false } = {}) {
  if (vocale || dettatura) return;
  if (typeof fermaLettura === "function") fermaLettura(); // la voce di Jack non finisce nel vocale
  const v = { dito, x, y, dx: 0, dy: 0, bloccato, pronto: 0, lasciato: 0, secondi: -1, orologio: 0, corto: 0, passo: null, togli: null, reg: null };
  vocale = v;
  clearTimeout(sfumaVocale);
  barraVocale.classList.remove("via");
  barraVocale.classList.toggle("bloccato", bloccato);
  barraVocale.dataset.stato = "prepara";
  scorriVocale.style.transform = scorriVocale.style.opacity = "";
  tempoVocale.textContent = tempoScritto(0);
  tempoVocale.classList.remove("vocale-ultimi");
  if (!bloccato) {
    // La pillola va sopra il microfono: una misura sola, prima che la casella lasci il posto alla barra.
    const r = btnMic.getBoundingClientRect();
    lucchettoVocale.style.left = `${Math.round(r.left + r.width / 2 - 18)}px`;
    lucchettoVocale.style.top = `${Math.round(r.top - 78)}px`;
    lucchettoVocale.style.transform = "";
    lucchettoVocale.hidden = false;
  }
  formEl.classList.add("in-vocale");
  barraVocale.hidden = false;
  btnMic.classList.add("attivo");
  if (dito !== null) {
    try { btnMic.setPointerCapture(dito); } catch { /* il dito e' gia' andato via */ }
    seguiDitoVocale(v);
  }
  const corrente = window.JackAscolto.avvia({
    registra: true,
    dispositivo: sceltaVoce.dispositivo,
    pronto() {
      if (vocale !== v) return;
      v.pronto = performance.now();
      barraVocale.dataset.stato = "registra";
      const scrivi = () => {
        const s = Math.min(VOCALE_MASSIMO, Math.floor((performance.now() - v.pronto) / 1000));
        if (s === v.secondi) return;
        v.secondi = s;
        tempoVocale.textContent = tempoScritto(s);
        if (s >= VOCALE_MASSIMO - 30) tempoVocale.classList.add("vocale-ultimi"); // gli ultimi 30 secondi
      };
      scrivi();
      v.orologio = setInterval(scrivi, 250);
    },
    livello: (l) => filoVocale.livello(l),
    fine: (esito) => finisciVocale(v, esito),
    errore(messaggio) {
      if (vocale !== v) return;
      chiudiVocale(v);
      avviso(messaggio, 6000);
    },
  });
  if (vocale !== v) return; // il microfono non si e' nemmeno aperto: l'errore e' gia' detto
  v.reg = corrente;
}

// Il dito sul microfono: a sinistra annulla, in su blocca, lasciando manda. Si scrive solo transform e opacita', una
// volta per fotogramma; la pagina non si misura.
function seguiDitoVocale(v) {
  const muovi = (e) => {
    if (e.pointerId !== v.dito || vocale !== v || v.bloccato) return;
    if (e.pointerType === "mouse" && !(e.buttons & 1)) return lascia(e); // lasciato fuori dalla finestra
    v.dx = Math.min(0, e.clientX - v.x);
    v.dy = Math.min(0, e.clientY - v.y);
    if (v.dx < -VOCALE_ANNULLA) return annullaIlVocale(v);
    if (v.dy < -VOCALE_BLOCCA) return bloccaVocale(v);
    if (v.passo) return;
    v.passo = alProssimo(() => {
      v.passo = null;
      if (vocale !== v || v.bloccato) return;
      scorriVocale.style.transform = v.dx ? `translateX(${Math.round(v.dx)}px)` : "";
      scorriVocale.style.opacity = v.dx > -60 ? "" : Math.max(0, 1 - (-v.dx - 60) / 36).toFixed(2);
      lucchettoVocale.style.transform = v.dy ? `translateY(${Math.round(v.dy * 0.4)}px)` : "";
    });
  };
  // Il dito si alza (anche dopo che il vocale e' finito, bloccato o annullato): il clic che segue non e' una dettatura.
  const lascia = (e) => {
    if (e.pointerId !== v.dito) return;
    window.removeEventListener("pointermove", muovi);
    window.removeEventListener("pointerup", lascia);
    window.removeEventListener("pointercancel", lascia);
    clicDopoVocale = performance.now() + 500;
    if (vocale !== v || v.bloccato || v.lasciato) return;
    // Il sistema si e' preso il dito (una notifica, un gesto): il vocale non si perde, resta bloccato.
    if (e.type === "pointercancel") bloccaVocale(v);
    else fermaVocale(v);
  };
  window.addEventListener("pointermove", muovi);
  window.addEventListener("pointerup", lascia);
  window.addEventListener("pointercancel", lascia);
  clicDopoVocale = Infinity; // finche' il dito e' giu'
  v.togli = () => window.removeEventListener("pointermove", muovi);
}
// Se il dito si era alzato dove la pagina non lo sente, il prossimo tocco rimette tutto a posto.
window.addEventListener("pointerdown", (e) => { if (e.isPrimary && clicDopoVocale === Infinity) clicDopoVocale = 0; }, true);

function bloccaVocale(v) {
  if (vocale !== v || v.bloccato) return;
  v.bloccato = true;
  v.passo?.();
  v.passo = null;
  try { btnMic.releasePointerCapture(v.dito); } catch { /* gia' libero */ }
  lucchettoVocale.hidden = true;
  scorriVocale.style.transform = scorriVocale.style.opacity = "";
  barraVocale.classList.add("bloccato");
}

// Lasciato il dito, o ↑: si registra ancora un attimo (l'ultima sillaba), poi finisciVocale.
function fermaVocale(v) {
  if (vocale !== v || v.lasciato) return;
  v.lasciato = performance.now();
  barraVocale.dataset.stato = "manda";
  lucchettoVocale.hidden = true;
  v.reg?.stop();
}

function annullaIlVocale(v) {
  if (vocale !== v) return;
  v.reg?.annulla();
  chiudiVocale(v, true);
}

function chiudiVocale(v, sfuma = false) {
  if (vocale !== v) return;
  vocale = null;
  clearInterval(v.orologio);
  clearTimeout(v.corto);
  v.togli?.();
  v.passo?.();
  if (v.dito !== null) { try { btnMic.releasePointerCapture(v.dito); } catch { /* gia' libero */ } }
  lucchettoVocale.hidden = true;
  btnMic.classList.remove("attivo");
  const via = () => {
    if (vocale) return; // intanto ne e' partito un altro
    barraVocale.hidden = true;
    barraVocale.classList.remove("via", "bloccato");
    formEl.classList.remove("in-vocale");
    tornaCasella();
    ridimensionaInputMessaggio();
  };
  clearTimeout(sfumaVocale);
  if (sfuma && !senzaMoto()) {
    barraVocale.classList.add("via"); // annullato: la barra svanisce
    sfumaVocale = setTimeout(via, 160);
  } else via();
}

// Registrazione finita (dito lasciato, ↑, o i 5 minuti): parte, oppure si scarta se troppo corta.
function finisciVocale(v, esito) {
  if (vocale !== v) return;
  const tenuto = v.pronto ? ((v.lasciato || performance.now()) - v.pronto) / 1000 : 0;
  // Uno stop prima che il registratore partisse da' "" (una stringa): come un vocale troppo corto.
  if (!esito || typeof esito !== "object" || !esito.blob?.size || tenuto < VOCALE_MINIMO) {
    if (v.dito === null || v.bloccato) return chiudiVocale(v, true); // dal menu, ↑ toccato subito: niente da dire
    clearInterval(v.orologio);
    v.togli?.();
    lucchettoVocale.hidden = true;
    barraVocale.classList.remove("bloccato");
    barraVocale.dataset.stato = "corto"; // «Tieni premuto per registrare», per un secondo e mezzo
    v.corto = setTimeout(() => chiudiVocale(v), 1500);
    return;
  }
  const tipo = String(esito.tipo || esito.blob.type || "audio/webm").split(";")[0].trim() || "audio/webm";
  const est = /mp4|m4a|aac/.test(tipo) ? "m4a" : /ogg/.test(tipo) ? "ogg" : "weba";
  const s = Math.max(1, Math.round(Math.min(VOCALE_MASSIMO, esito.durata > 0 ? esito.durata : tenuto)));
  // «Vocale 7s.weba», «Vocale 1m05s.m4a»: niente «:» nel nome, Windows non lo accetta nei file scaricati.
  const nome = `Vocale ${s < 60 ? s + "s" : Math.floor(s / 60) + "m" + String(s % 60).padStart(2, "0") + "s"}.${est}`;
  const file = new File([esito.blob], nome, { type: tipo });
  if (!(window.JackLivelliVocali instanceof Map)) window.JackLivelliVocali = new Map();
  window.JackLivelliVocali.set(nome, livelliBolla(esito.livelli)); // la bolla li legge (e li toglie) quando si disegna
  chiudiVocale(v);
  mandaVocale(file);
}

// Parte come un messaggio col solo allegato; se Jack sta rispondendo va in fila, come un messaggio scritto.
function mandaVocale(file) {
  const problema = problemaAllegato(file); // il piano non lo permette (il peso): lo si dice subito, non dopo l'invio
  if (problema) return avviso(problema, 7000);
  if (inviandoOra) {
    if (window.GuidaJack?.ascolta("", [file])) return;
    codaMessaggi.push({ testo: "", files: [file], chat: conversazioneAttivaId });
    aggiornaCodaMessaggio();
    return;
  }
  if (APP_CODE && !conversazioneAttivaId && !chatNascente) {
    // In Jack Code senza sessione resta nella casella come allegato: prima si sceglie dove lavorare.
    aggiungiFiles([file]);
    window.JackCode?.inviaDaCapo?.();
    return;
  }
  inviatoAlle = Date.now();
  togliAvviso();
  inviaMessaggio("", [file]);
}

// Tenendo premuto il microfono: dopo 300 ms parte il vocale. Lasciato prima e' un tocco: la dettatura (il clic).
btnMic.addEventListener("pointerdown", (e) => {
  if (sceltaVoce.premuto || e.button !== 0 || !e.isPrimary || dettatura || vocale) return;
  const dito = e.pointerId, x = e.clientX, y = e.clientY;
  // Il rilascio arriva qui anche fuori dalla finestra (col mouse): mai un vocale partito da solo.
  try { btnMic.setPointerCapture(dito); } catch { /* niente */ }
  let attesa = 0;
  const smetti = () => {
    clearTimeout(attesa);
    window.removeEventListener("pointerup", lascia);
    window.removeEventListener("pointercancel", lascia);
  };
  const lascia = (ev) => { if (ev.pointerId === dito) smetti(); };
  attesa = setTimeout(() => { smetti(); avviaVocale({ dito, x, y }); }, VOCALE_TIENI);
  window.addEventListener("pointerup", lascia);
  window.addEventListener("pointercancel", lascia);
});
annullaVocale.addEventListener("click", () => vocale && annullaIlVocale(vocale));
inviaVocale.addEventListener("click", () => vocale && fermaVocale(vocale));
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && vocale) { e.preventDefault(); annullaIlVocale(vocale); } });
// «Registra un vocale» nel menu +, accanto a «Registra un video»: parte gia' bloccato.
const voceVocale = document.createElement("button");
voceVocale.type = "button";
voceVocale.className = "voce-menu";
voceVocale.dataset.vocale = "";
voceVocale.innerHTML = '<svg viewBox="0 0 24 24" class="icona"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v1a7 7 0 0 0 14 0v-1"/><line x1="12" y1="18" x2="12" y2="22"/></svg>';
const scrittaVocale = document.createElement("span");
scrittaVocale.textContent = "Registra un vocale";
voceVocale.append(scrittaVocale);
const voceVideo = menuPiu.querySelector('[data-cam="video"]');
if (voceVideo) voceVideo.after(voceVocale); else menuPiu.append(voceVocale);
voceVocale.addEventListener("click", () => {
  menuPiu.hidden = true;
  avviaVocale({ bloccato: true });
});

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
  // Sul telefono non c'e' un computer: li' e' «Quello predefinito» (dettatura-e6).
  scelta(TASTIERA_TOUCH ? "Quello predefinito" : "Quello del computer", !sceltaVoce.dispositivo, () => { sceltaVoce.dispositivo = ""; }, elenco);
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
  // Sopra il microfono, oppure sopra il + quando si apre da li'.
  const r = (apriMenuMic.da || btnMic).getBoundingClientRect();
  apriMenuMic.da = null;
  menu.style.bottom = Math.max(8, window.innerHeight - r.top + 10) + "px";
  menu.style.left = Math.max(8, Math.min(window.innerWidth - menu.offsetWidth - 8, r.right - menu.offsetWidth)) + "px";
}
btnMicOpzioni.addEventListener("click", (e) => { e.stopPropagation(); apriMenuMic(); });
// Niente freccetta nella casella: sul computer tasto destro sul microfono, ovunque dal menu +.
btnMic.addEventListener("contextmenu", (e) => { if (matchMedia("(hover: hover)").matches) { e.stopPropagation(); apriMenuMic(); } });
document.getElementById("piu-microfono")?.addEventListener("click", (e) => {
  e.stopPropagation();
  menuPiu.hidden = true;
  apriMenuMic.da = btnAllega;
  apriMenuMic();
});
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
  // Una volta per account su questo dispositivo: se il nome non si trova, prima lo si richiedeva all'AI a ogni
  // apertura (secondi di attesa). Dopo, il nome si mette in Impostazioni.
  const chiave = `jack_profilo_provato_${statoAccount?.username || ""}`;
  try { if (localStorage.getItem(chiave)) return; } catch { /* senza memoria locale: si prova */ }
  try {
    const r = await fetch("/api/profilo/compila", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    if (!r.ok) return;
    const { preferenze: p } = await r.json();
    try { localStorage.setItem(chiave, "1"); } catch { /* niente */ }
    impostaSaluto(statoAccount.username, p.nome_preferito);
  } catch {
    /* si riprova alla prossima apertura */
  }
}

let emailGiaSalvata = ""; // l'email accettata dal server in questa finestra: riprovando non si rimanda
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
  // Non va mai in errore: senza rete, o se il server risponde con una pagina invece che con dati,
  // torna comunque un testo da mostrare (prima la finestra restava li' senza dire niente).
  const invia = async (url, corpo, generico) => {
    try {
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
      if (r.ok) return null;
      let dati = null;
      try { dati = await r.json(); } catch { /* risposta senza dati */ }
      return (dati && dati.error) || generico;
    } catch {
      return "Connessione assente: riprova.";
    }
  };
  btnNuovaPasswordOk.disabled = true;
  try {
    if (emailGiaSalvata !== email) {
      const errore = await invia("/api/mia-email", { email }, "Email non valida.");
      if (errore) return sbaglio(errore);
      emailGiaSalvata = email;
    }
    statoAccount.email = email;
    if (!soloEmail) {
      const errore = await invia("/api/imposta-password", { password }, "Non è andata: riprova.");
      if (errore) return sbaglio(errore);
    }
  } finally {
    btnNuovaPasswordOk.disabled = false;
  }
  nuovaPasswordErrore.hidden = true;
  overlayNuovaPassword.hidden = true;
  compilaProfilo();
});

// --- Menu utente (in basso a sinistra) ---

btnUtente.addEventListener("click", (e) => {
  e.stopPropagation();
  if (document.querySelector("#menu-contestuale.menu-utente")) { // un altro riquadro aperto lascia il posto a questo menu
    chiudiMenu();
    return;
  }
  const r = btnUtente.getBoundingClientRect();
  const voci = [{ testo: "Impostazioni", icona: IC.impostazioni, azione: () => document.getElementById("btn-impostazioni").click() }];
  if (!btnBloccaOra.hidden) voci.push({ testo: "Richiudi le chat protette", icona: IC.blocco, azione: () => btnBloccaOra.click() });
  // Nell'app installata (o nella finestra del PC) non serve: ci sei gia'.
  const giaApp = window.dentroApp() || ["127.0.0.1", "localhost"].includes(location.hostname);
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
