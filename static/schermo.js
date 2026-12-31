// Lo schermo del PC dal vivo, sul telefono. Mentre Jack usa un computer, al posto dell'elenco dei passaggi si vede che cosa sta facendo; sotto,
// nella riga di sempre, il passaggio in corso e il tempo. Un tocco e si vede grande. Si guarda e basta: da qui il PC non si comanda.
// Il PC manda solo i pezzi cambiati e la strada del puntatore (app/pc_vivo.py, app/rotte_schermo.py). Finche' non c'e' la prima immagine
// restano i passaggi, e se il collegamento non va ci si torna: mai un riquadro vuoto, mai un errore.
(() => {
  if (JACK_COMPUTER || APP_CODE) return; // al computer lo schermo ce l'hai davanti, e Code ha la sua tendina

  const CHI = Math.random().toString(36).slice(2, 12); // questa pagina: il PC ricorda che cosa le ha gia' mandato
  const MUTO = 6500;                                   // ms senza notizie: quello che si vede non e' piu' «dal vivo»
  const RIPROVA = [800, 2000, 4000, 8000, 8000, 8000]; // ms, quando il collegamento cade
  const FRASE = 1500;                                  // ms: vedi trattiene
  const SCRITTE = 3000;                                // ms: in grande le scritte non restano sopra lo schermo
  let v = null;      // lo schermo di adesso
  let grande = null; // la vista grande, se e' aperta

  const viva = (io) => (io.riga.isConnected && io.riga.querySelector(PENSIERO_VIVO)) || null;
  const dopo = (ms) => new Promise((ok) => setTimeout(ok, ms));

  function nuova(riga, dati) {
    const scena = document.createElement("div");
    scena.className = "sv-scena";
    scena.innerHTML = '<canvas width="960" height="540"></canvas><div class="sv-punta"><i></i>' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3l15 6.6-6.4 2.2L10 18.4z"/></svg></div><div class="sv-alto"><span class="sv-nome"><i></i><span></span></span></div>';
    const scatola = document.createElement("div");
    scatola.className = "schermo-vivo";
    scatola.innerHTML = '<button type="button" class="sv-apri" aria-label="Apri lo schermo in grande">' +
      `${svg('<path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"/>')}</button>`;
    scatola.prepend(scena);
    const [tela, punta, alto] = scena.children;
    const io = {
      riga, dati, nome: dati.nome || "PC", scena, scatola, tela, punta, alto, scritta: alto.firstElementChild, penna: tela.getContext("2d", { alpha: false }),
      rapporto: 16 / 9, n: 0, fila: Promise.resolve(), inFila: 0, prova: 0, davanti: Fondo.segue(),
    };
    scatola.lastElementChild.addEventListener("click", () => apriGrande(io));
    // Si guarda solo quello che hai davanti: fuori dallo schermo, o in un'altra chat, non si scarica niente.
    io.occhio = new IntersectionObserver((visti) => {
      io.davanti = visti.at(-1).isIntersecting;
      if (io.davanti) guarda();
      else if (io === v && !riga.isConnected) smetti();
      else if (!grande) ferma(io);
    });
    io.occhio.observe(riga);
    scriviNome(io);
    return io;
  }

  function scriviNome(io) {
    io.scritta.classList.toggle("fermo", !!io.muto);
    io.scritta.lastChild.textContent = io.muto ? io.nome : `${io.nome}, dal vivo`;
  }

  // --- Il collegamento ------------------------------------------------------------------------------------------------
  function ferma(io) {
    const filo = io.filo;
    io.filo = null;
    clearTimeout(io.appeso);
    filo?.abort();
  }
  function smetti() {
    if (!v) return;
    const io = v;
    v = null;
    ferma(io);
    clearTimeout(io.silenzio);
    clearTimeout(io.riposo);
    io.occhio.disconnect();
    chiudiGrande(io);
  }
  const larghezza = (io) => {
    const punti = ((grande ? io.scena : io.scatola).offsetWidth || Math.min(innerWidth - 40, 560)) * (window.devicePixelRatio || 1);
    return Math.max(480, Math.min(grande ? 1440 : 960, Math.ceil(punti / 160) * 160));
  };

  async function guarda() {
    const io = v;
    if (!io || io.filo || io.basta || io.sosta || !(io.davanti || grande) || document.hidden || window.JACK_VOCE_ATTIVA || navigator.connection?.saveData || !viva(io)) return;
    const filo = io.filo = new AbortController();
    let perche = "";
    ascolta(io, filo);
    try {
      const r = await fetch("/api/chat/schermo", {
        method: "POST", headers: { "Content-Type": "application/json" }, signal: filo.signal,
        body: JSON.stringify({ c: io.dati.c || "", chi: CHI, n: io.n, largo: larghezza(io) }),
      });
      if (r.ok) perche = (await leggiFlussoSse(r, (e) => arriva(io, filo, e))).perche;
      else if (r.status === 404) perche = "finito";
      else if (r.status < 500 && r.status !== 429) perche = "basta"; // 429: l'altro collegamento si sta ancora chiudendo
    } catch { /* la rete e' caduta, o si e' smesso apposta */ }
    if (io.filo !== filo) return; // si e' smesso apposta
    io.filo = null;
    if (perche === "riprendi") guarda();
    else if (perche === "basta") { io.basta = true; chiudiCarta(io); }
    else if (perche !== "finito") riprova(io); // «finito»: resta l'ultima cosa vista, e adesso arriva la risposta
  }
  // Il collegamento non va: ancora qualche prova, sempre piu' di rado. Intanto, dalla terza, tornano i passaggi scritti.
  function riprova(io) {
    if (io.prova >= 2) chiudiCarta(io);
    io.basta = io.prova >= RIPROVA.length;
    if (!io.basta) setTimeout(() => { if (v === io) guarda(); }, RIPROVA[io.prova++]);
  }
  function daCapo() {
    if (v) v.prova = 0;
    guarda();
  }

  // Ogni pochi secondi il PC si fa sentire anche se non cambia niente. Se tace si toglie «dal vivo», e lo rimette solo lui: ricollegarsi al
  // server non basta. Se tace ancora, ci si ricollega.
  function ascolta(io, filo, sente) {
    clearTimeout(io.appeso);
    io.appeso = setTimeout(() => { if (io.filo === filo) { ferma(io); riprova(io); } }, MUTO * 2);
    if (!sente && (io.silenzio || io.muto)) return;
    clearTimeout(io.silenzio);
    io.silenzio = setTimeout(() => { io.silenzio = 0; io.muto = true; scriviNome(io); }, MUTO);
    if (io.muto) { io.muto = false; scriviNome(io); }
  }

  function arriva(io, filo, e) {
    if (io.filo !== filo) return;
    if (window.JACK_VOCE_ATTIVA) return ferma(io); // sotto la voce la chat non si vede: si riprende quando si chiude
    if (e.t === "pc") { io.nome = e.d.nome || io.nome; scriviNome(io); }
    ascolta(io, filo, e.t === "vivo" || e.t === "ok");
    if (e.t !== "vivo") return;
    io.prova = 0;
    io.n = e.d.n;
    io.inFila++;
    const figure = Promise.all(e.d.pezzi.map((p) => figura(p[4]))); // si aprono intanto che il puntatore si muove
    figure.catch(() => {});
    io.fila = io.fila.then(() => mostra(io, e.d, figure)).catch(() => {
      io.n = 0; // un pezzo non si apre: si riparte dallo schermo intero
      if (!io.filo) return;
      ferma(io);
      riprova(io);
    }).then(() => { io.inFila--; });
  }

  async function figura(dati) {
    const grezzo = atob(dati), byte = new Uint8Array(grezzo.length);
    for (let i = 0; i < grezzo.length; i++) byte[i] = grezzo.charCodeAt(i);
    const file = new Blob([byte], { type: grezzo.startsWith("RIFF") ? "image/webp" : "image/jpeg" });
    if (window.createImageBitmap) try { return await createImageBitmap(file); } catch { /* un browser che non lo fa: sotto */ }
    const img = new Image();
    img.src = URL.createObjectURL(file);
    try { await img.decode(); } finally { URL.revokeObjectURL(img.src); }
    return img;
  }

  // --- Quello che si vede ---------------------------------------------------------------------------------------------
  async function mostra(io, d, figure) {
    await muovi(io, d);
    const pronte = await figure;
    if (d.clic !== undefined) clic(io);
    if (d.intero && (io.tela.width !== d.w || io.tela.height !== d.h)) {
      io.tela.width = d.w;
      io.tela.height = d.h;
      io.rapporto = d.w / d.h;
      misura(io);
    }
    pronte.forEach((f, i) => { io.penna.drawImage(f, ...d.pezzi[i].slice(0, 4)); f.close?.(); });
    if (d.intero) io.nera = !!d.nero; // schermo spento o bloccato: non c'e' niente da guardare
    if (io.nera) chiudiCarta(io);
    else if (d.pezzi.length) apriCarta(io);
  }
  // Quanto e' largo rispetto all'altezza: lo stile ci calcola la scheda e la vista grande.
  function misura(io) {
    for (const x of [io.scena, viva(io)]) x?.style.setProperty("--rapporto", io.rapporto.toFixed(4));
    grande?.el.classList.toggle("larga", io.rapporto > 1);
  }

  const inPunto = ([, x, y]) => `translate(${(x * 100).toFixed(2)}%, ${(y * 100).toFixed(2)}%)`;
  // Il puntatore rifa' la strada che ha fatto sul PC, nello stesso tempo. Se si resta indietro corre un po' di piu'.
  function muovi(io, d) {
    if (d.fuori) io.punta.classList.remove("c-e"); // e' su un altro schermo
    if (!d.strada.length) return null;
    const da = io.dove, a = d.strada.at(-1), cera = io.punta.classList.contains("c-e");
    io.dove = a;
    io.punta.style.transform = inPunto(a);
    io.punta.classList.toggle("c-e", !d.fuori);
    if (!da || !cera || !io.tela.isConnected || senzaMoto() || document.hidden) return null;
    const parte = d.strada[0][0], quanto = Math.max(1, a[0] - parte) + 60;
    const passi = [{ transform: inPunto(da), offset: 0 }, ...d.strada.map((p) => ({ transform: inPunto(p), offset: (p[0] - parte + 60) / quanto }))];
    const dura = Math.min(480, Math.max(170, quanto)) / (io.inFila > 1 ? 2 : 1);
    io.corsa?.cancel(); // due insieme sullo stesso puntatore non le prende la scheda video: le farebbe la pagina, a ogni fotogramma
    io.corsa = io.punta.animate(passi, { duration: dura, easing: d.strada.length > 2 ? "linear" : "cubic-bezier(0.3, 0.7, 0.3, 1)" });
    return dopo(dura);
  }
  function clic(io) {
    if (!senzaMoto()) io.punta.firstElementChild.animate([{ opacity: 0.9, transform: "scale(0.25)" }, { opacity: 0, transform: "none" }], { duration: 480, easing: "ease-out" });
  }

  // La scheda prende il posto dei passaggi, che sfumano dov'erano; la riga col passaggio in corso scivola sotto lo schermo.
  function apriCarta(io, subito) {
    const vivo = viva(io);
    if (io.aperta || io.sosta || io !== v || !vivo) return;
    io.aperta = true;
    const metti = () => {
      vivo.prepend(io.scatola);
      vivo.classList.add("con-schermo");
      misura(io);
      if (Fondo.segue()) Fondo.salta();
    };
    if (subito || senzaMoto()) return metti();
    sfumaPensiero(vivo, { testa: false });
    conScivolo(metti, [vivo.querySelector(".ragiona-testa")]);
    io.scatola.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, easing: "ease-out" });
  }
  function chiudiCarta(io) {
    if (!io.aperta) return;
    io.aperta = false;
    io.n = 0; // la prossima volta si comincia dallo schermo intero
    chiudiGrande(io);
    const vivo = viva(io);
    if (!vivo) return;
    sfumaPensiero(vivo, { testa: false, dura: 200 });
    conScivolo(() => {
      io.scatola.remove();
      vivo.classList.remove("con-schermo");
      vivo.parentNode.style.minHeight = "";
      if (Fondo.segue()) Fondo.salta();
    }, [vivo.querySelector(".ragiona-testa")]);
  }

  // --- Dentro la risposta ---------------------------------------------------------------------------------------------
  // Jack ha cominciato a usare lo schermo di un PC. dati: {pc, nome, c: la chat, vivo: il programma su quel PC lo sa mandare}.
  function apri(riga, dati) {
    if (typeof dati === "string") try { dati = JSON.parse(dati); } catch { return; }
    if (!riga?._pensiero || !dati) return;
    riga._pensiero.schermo = dati;
    if (v?.riga !== riga) {
      smetti();
      if (!dati.vivo) return;
      v = nuova(riga, dati);
      return guarda(); // chi segue la chat ha la riga davanti: aspettare che lo dica io.occhio, su un telefono affaticato, sono anche due secondi
    }
    v.dati = dati;
    v.basta = !dati.vivo;
    daCapo();
  }
  // Jack comincia a rispondere (moto.js, raccogliPensiero): lo schermo non serve piu'. Se era solo una frase tra un gesto e l'altro, lo
  // rimette torna(), dov'era.
  function lascia(riga) {
    const io = v;
    if (io?.riga !== riga || io.sosta) return;
    io.sosta = true;
    io.cera = io.aperta;
    io.aperta = false;
    ferma(io);
    chiudiGrande(io);
    io.riposo = setTimeout(() => { if (v === io) smetti(); }, 60000);
  }
  function torna(riga) {
    if (v?.riga !== riga) return apri(riga, riga._pensiero?.schermo);
    clearTimeout(v.riposo);
    v.sosta = false;
    v.pazienza = FRASE * 2; // in questa risposta Jack dice qualcosa tra un gesto e l'altro: la prossima volta si aspetta di piu'
    if (v.cera) apriCarta(v, true);
    daCapo();
  }
  // Il primo testo che arriva mentre si vede lo schermo: spesso e' solo una frase tra un gesto e l'altro («Adesso scrivo il messaggio»), che il
  // server ritira subito dopo, e lo schermo andrebbe e verrebbe. Si aspetta un momento; una risposta vera passa appena e' un po' lunga.
  function trattiene(vista, riga) {
    if (v?.riga !== riga || !v.aperta || window.JACK_VOCE_ATTIVA) return false;
    const adesso = performance.now(), piano = grande ? 3 : 1; // aperto in grande si chiuderebbe da solo: si aspetta di essere sicuri
    vista.daQuando = vista.daQuando || adesso;
    const manca = FRASE * piano + (v.pazienza || 0) - (adesso - vista.daQuando);
    if (vista.testo.length > 160 * piano || manca <= 0) return false;
    clearTimeout(vista.trattenuta);
    vista.trattenuta = setTimeout(() => {
      if (vista.riga || !vista.testo || !riga.isConnected || riga._definitiva) return;
      iniziaRisposta(vista, riga);
      continuaADisegnare(vista);
    }, manca);
    return true;
  }

  // --- A tutto schermo ------------------------------------------------------------------------------------------------
  // Tenendo il telefono in piedi lo schermo del PC si mette per il lungo: girando il telefono si vede tre volte piu' grande.
  const posa = (dx, dy, giro, scala) => `translate(-50%, -50%) translate(${dx}px, ${dy}px) rotate(${giro}) scale(${scala})`;
  function voli(g) {
    const { scena, scatola } = g.io;
    const c = scatola.getBoundingClientRect(), chat = messaggiEl.getBoundingClientRect(), f = g.el.getBoundingClientRect();
    const giro = getComputedStyle(g.el).getPropertyValue("--verso").trim() || "0deg";
    const arrivo = posa(0, 0, giro, 1);
    if (senzaMoto() || !c.height || c.bottom < chat.top || c.top > chat.bottom || !scena.offsetHeight) return [null, arrivo];
    return [posa(c.left + c.width / 2 - f.left - f.width / 2, c.top + c.height / 2 - f.top - f.height / 2, "0deg", c.height / scena.offsetHeight), arrivo];
  }
  // Il fuoco va dove serve a chi usa i tasti o ascolta lo schermo. Il contorno pero' e' per chi usa i tasti: Safari lo metteva anche dopo un dito.
  let coiTasti = false;
  addEventListener("keydown", () => { coiTasti = true; }, true);
  addEventListener("pointerdown", () => { coiTasti = false; }, true);
  function portaFuoco(el) {
    el.classList.toggle("col-dito", !coiTasti);
    el.addEventListener("blur", () => el.classList.remove("col-dito"), { once: true });
    el.focus({ preventScroll: true });
  }
  function apriGrande(io) {
    if (grande || !io.aperta) return;
    document.activeElement?.blur?.(); // la tastiera, se e' aperta
    const el = document.createElement("div");
    el.className = "schermo-grande";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "true");
    el.setAttribute("aria-label", io.nome);
    el.innerHTML = '<div class="sg-fondo"></div><div class="sg-dentro">' +
      `<button type="button" class="sg-tasto sg-chiudi" aria-label="Chiudi">${svg('<path d="M6 6l12 12M18 6L6 18"/>')}</button>` +
      '<button type="button" class="sg-tasto sg-ferma" aria-label="Ferma Jack"><i></i></button></div>';
    const dentro = el.lastElementChild, [chiudi, stop] = dentro.children, cosa = document.createElement("span");
    const g = grande = { io, el, dentro, cosa };
    cosa.className = "sg-cosa";
    cosa.textContent = io.riga.querySelector(`${PENSIERO_VIVO} .ragiona-frase`)?.textContent || "";
    io.alto.append(cosa); // accanto al nome del PC
    io.scatola.style.height = `${io.scatola.offsetHeight}px`; // il suo posto nella chat resta
    dentro.prepend(io.scena);
    misura(io);
    document.body.append(el);
    el.addEventListener("click", (e) => {
      if (e.target.closest(".sv-scena")) scritte(g);
      else if (!e.target.closest(".sg-tasto")) chiudiGrande();
    });
    chiudi.addEventListener("click", tornaPiccolo);
    stop.addEventListener("click", () => { chiudiGrande(); window.fermaRispostaJack?.(); });
    portaFuoco(chiudi);
    scritte(g);
    const [da, a] = voli(g);
    if (da) {
      dentro.animate([{ transform: da }, { transform: a }], { duration: 340, easing: "cubic-bezier(0.2, 0.85, 0.25, 1)" });
      el.firstElementChild.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 240, easing: "ease-out" });
      for (const x of [cosa, chiudi, stop]) x.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, delay: 240, fill: "backwards" });
    }
    navigator.wakeLock?.request("screen").then((w) => { if (grande === g) g.sveglio = w; else w.release(); }).catch(() => {});
    ferma(io); // piu' grande: si richiede con piu' punti
    guarda();
  }
  function tornaPiccolo() {
    const { io } = grande;
    chiudiGrande();
    portaFuoco(io.scatola.lastElementChild);
  }
  // Il nome del PC e il passaggio si leggono, poi lasciano libero lo schermo: tornano quando il passaggio cambia, o con un tocco.
  function scritte(g) {
    clearTimeout(g.leggi);
    g.el.classList.remove("libero");
    g.leggi = setTimeout(() => g.el.classList.add("libero"), SCRITTE);
  }
  function chiudiGrande(quale) {
    const g = grande;
    if (!g || (quale && quale !== g.io)) return;
    grande = null;
    clearTimeout(g.leggi);
    g.el.classList.remove("libero");
    const { io, el, dentro } = g;
    g.sveglio?.release().catch(() => {});
    el.style.pointerEvents = "none";
    const via = () => {
      g.cosa.remove();
      if (io.scena.parentNode === dentro) { // se no e' gia' stata riaperta
        io.scatola.prepend(io.scena);
        io.scatola.style.height = "";
      }
      el.remove();
    };
    if (senzaMoto() || !el.animate) via();
    else {
      const [a, da] = io.aperta && viva(io) ? voli(g) : [null];
      for (const x of [g.cosa, ...dentro.querySelectorAll(".sg-tasto")]) x.style.opacity = "0";
      const dura = { duration: a ? 280 : 200, easing: "cubic-bezier(0.3, 0.7, 0.2, 1)", fill: "forwards" };
      el.firstElementChild.animate([{ opacity: 1 }, { opacity: 0 }], dura);
      dentro.animate(a ? [{ transform: da }, { transform: a }] : [{ opacity: 1 }, { opacity: 0 }], dura);
      dopo(dura.duration).then(via);
    }
    if (io !== v || io.sosta || !io.aperta) return;
    ferma(io); // di nuovo la misura della chat
    guarda();
  }

  window.addEventListener("jack-passo", (e) => {
    if (!grande) return;
    grande.cosa.textContent = scrittaPasso(e.detail);
    scritte(grande);
  });
  // Jack chiede qualcosa: la domanda e' nella chat, e si deve vedere.
  for (const cosa of ["jack-consenso", "jack-scelta", "jack-accesso-pc", "jack-tocca"]) window.addEventListener(cosa, () => chiudiGrande());
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && grande) { e.stopPropagation(); tornaPiccolo(); } }, true);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) daCapo(); else if (v) ferma(v); });
  window.addEventListener("jack-voce-chiusa", daCapo);
  window.addEventListener("online", daCapo);

  window.SchermoVivo = { apri, lascia, torna, trattiene, grande: () => !!grande, chiudiGrande: () => grande && tornaPiccolo() };
})();
