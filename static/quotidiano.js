// Jack nella vita di tutti i giorni (lato pagina; il server e' app/quotidiano.py e app/famiglia.py):
// - «Jack ti chiama»: la chiamata a tutto schermo, con squillo; «Rispondi» e Jack dice il messaggio a voce.
// - «Registra una riunione» (nel «+»): Jack ascolta, poi l'audio va in chat e Jack fa riassunto, decisioni, cose da fare.
// - «Modalità guida» (nel «+»): la conversazione a voce grande e scura, «portami a…» apre il navigatore.
// - Dalle notifiche: ?voce=diario apre la voce per il diario, ?scrivi=... manda la frase (es. «Interrogami»).
(() => {
  const menu = document.getElementById("menu-piu");
  const svg = (d) => `<svg viewBox="0 0 24 24" class="icona">${d}</svg>`;
  const h = (tag, attr = {}, ...figli) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attr)) {
      if (v == null || v === false) continue;
      if (k === "class") n.className = v;
      else if (k === "html") n.innerHTML = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? "" : v);
    }
    for (const f of figli.flat()) if (f != null && f !== false) n.append(f);
    return n;
  };
  const dimmi = (t, ms) => (window.avviso ? window.avviso(t, ms) : alert(t));

  // --- voci nel «+» --------------------------------------------------------------------------------------
  function voceMenu(icona, testo, azione) {
    const b = h("button", { type: "button", class: "voce-menu", html: svg(icona) + `<span>${testo}</span>` });
    b.addEventListener("click", () => { menu.hidden = true; azione(); });
    return b;
  }
  if (menu) {
    const dopo = menu.querySelector("[data-interprete]") || menu.firstElementChild;
    const riunione = voceMenu('<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8"/>', "Registra una riunione", apriRiunione);
    const guida = voceMenu('<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/><path d="M12 14.5V21M9.6 11.2 3.4 9.5M14.4 11.2l6.2-1.7"/>', "Modalità guida",
      () => (window.JackVoce?.apri ? window.JackVoce.apri({ guida: true }) : dimmi("La voce non è disponibile qui.")));
    riunione.dataset.riunione = "";
    guida.dataset.guida = "";
    dopo?.after(riunione, guida);
    if (!dopo) menu.append(riunione, guida);
  }

  // --- registra una riunione -----------------------------------------------------------------------------
  let registrazione = null;
  async function apriRiunione() {
    if (registrazione) return;
    if (!window.MediaRecorder || !navigator.mediaDevices?.getUserMedia) return dimmi("Questo dispositivo non può registrare audio.");
    let flusso;
    try {
      flusso = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } });
    } catch {
      return dimmi("Serve il permesso del microfono per ascoltare la riunione.", 6000);
    }
    const tipo = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"].find((t) => MediaRecorder.isTypeSupported?.(t)) || "";
    const reg = new MediaRecorder(flusso, { ...(tipo ? { mimeType: tipo } : {}), audioBitsPerSecond: 24000 });
    const pezzi = [];
    reg.ondataavailable = (e) => { if (e.data.size) pezzi.push(e.data); };
    reg.start(10000);
    let secondi = 0, inPausa = false, schermoAcceso = null;
    try { schermoAcceso = await navigator.wakeLock?.request("screen"); } catch { /* lo schermo puo' spegnersi: si registra lo stesso finche' la pagina resta viva */ }
    const tempo = h("div", { class: "riu-tempo" }, "0:00");
    const stato = h("p", { class: "riu-stato" }, "Jack ascolta. Lascia il telefono sul tavolo, vicino a chi parla.");
    const pausa = h("button", { type: "button", class: "riu-btn" }, "Pausa");
    const fine = h("button", { type: "button", class: "riu-btn primario" }, "Fine e riassumi");
    const annulla = h("button", { type: "button", class: "riu-annulla" }, "Annulla");
    const el = h("div", { class: "riunione", role: "dialog", "aria-label": "Registrazione della riunione" },
      h("div", { class: "riu-centro" }, h("div", { class: "riu-punto" }), tempo, stato),
      h("div", { class: "riu-comandi" }, pausa, fine), annulla);
    document.body.append(el);
    const orologio = setInterval(() => {
      if (inPausa) return;
      secondi += 1;
      tempo.textContent = `${Math.floor(secondi / 3600) ? Math.floor(secondi / 3600) + ":" : ""}${String(Math.floor(secondi / 60) % 60).padStart(Math.floor(secondi / 3600) ? 2 : 1, "0")}:${String(secondi % 60).padStart(2, "0")}`;
      if (secondi === 3600) stato.textContent = "Un'ora: oltre, Jack potrebbe non riuscire a sentire tutto in una volta.";
    }, 1000);
    const riacquista = async () => { if (document.visibilityState === "visible" && registrazione && (!schermoAcceso || schermoAcceso.released)) { try { schermoAcceso = await navigator.wakeLock?.request("screen"); } catch {} } };
    document.addEventListener("visibilitychange", riacquista);
    const chiudi = () => {
      clearInterval(orologio);
      document.removeEventListener("visibilitychange", riacquista);
      flusso.getTracks().forEach((t) => t.stop());
      schermoAcceso?.release?.().catch(() => {});
      el.remove();
      registrazione = null;
    };
    registrazione = { chiudi };
    pausa.addEventListener("click", () => {
      inPausa = !inPausa;
      if (inPausa) reg.pause(); else reg.resume();
      pausa.textContent = inPausa ? "Riprendi" : "Pausa";
      el.classList.toggle("in-pausa", inPausa);
      stato.textContent = inPausa ? "In pausa: non sto ascoltando." : "Jack ascolta.";
    });
    annulla.addEventListener("click", () => {
      if (secondi > 30 && !confirm("Buttare via la registrazione?")) return;
      reg.onstop = null;
      reg.stop();
      chiudi();
    });
    fine.addEventListener("click", () => {
      fine.disabled = pausa.disabled = true;
      stato.textContent = "Preparo l'audio…";
      reg.onstop = () => {
        const minuti = Math.max(1, Math.round(secondi / 60));
        const adesso = new Date();
        const nome = `riunione-${adesso.toISOString().slice(0, 10)}-${String(adesso.getHours()).padStart(2, "0")}${String(adesso.getMinutes()).padStart(2, "0")}.${(reg.mimeType || "").includes("mp4") ? "m4a" : "webm"}`;
        const file = new File(pezzi, nome, { type: (reg.mimeType || "audio/webm").split(";")[0] });
        chiudi();
        if (typeof aggiungiFiles !== "function") return dimmi("Non riesco ad allegare l'audio.");
        aggiungiFiles([file]);
        window.inviaMessaggioJack(`📝 Ho registrato una riunione di ${minuti} ${minuti === 1 ? "minuto" : "minuti"}. Fammi un riassunto breve, `
          + "le decisioni prese e le cose da fare (chi, cosa, entro quando). Se ci sono scadenze o appuntamenti, mettili nei promemoria e dimmelo.");
      };
      reg.stop();
    });
  }

  // --- Jack ti chiama ------------------------------------------------------------------------------------
  let chiamata = null;
  function squillo() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      let fermo = false;
      const suona = () => {
        if (fermo) return;
        for (const [inizio, freq] of [[0, 880], [0.18, 740], [0.5, 880], [0.68, 740]]) {
          const o = ctx.createOscillator(), g = ctx.createGain();
          o.frequency.value = freq;
          g.gain.setValueAtTime(0.0001, ctx.currentTime + inizio);
          g.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + inizio + 0.02);
          g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + inizio + 0.16);
          o.connect(g).connect(ctx.destination);
          o.start(ctx.currentTime + inizio);
          o.stop(ctx.currentTime + inizio + 0.17);
        }
        navigator.vibrate?.([400, 200, 400]);
        setTimeout(suona, 2200);
      };
      suona();
      return () => { fermo = true; navigator.vibrate?.(0); ctx.close().catch(() => {}); };
    } catch {
      return () => {};
    }
  }

  function chiamaJack(testo) {
    chiamata?.chiudi();
    const ferma = squillo();
    const messaggio = h("p", { class: "chi-testo" }, "");
    const rispondi = h("button", { type: "button", class: "chi-btn chi-rispondi", "aria-label": "Rispondi", html: svg('<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>') });
    const rifiuta = h("button", { type: "button", class: "chi-btn chi-rifiuta", "aria-label": "Rifiuta", html: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>') });
    const el = h("div", { class: "chiamata", role: "dialog", "aria-label": "Jack ti chiama" },
      h("div", { class: "chi-alto" }, h("div", { class: "chi-avatar" }, "J"), h("strong", {}, "Jack"), h("span", { class: "chi-sotto" }, "ti sta chiamando…")),
      messaggio,
      h("div", { class: "chi-comandi" }, h("div", {}, rifiuta, h("span", {}, "Rifiuta")), h("div", {}, rispondi, h("span", {}, "Rispondi"))));
    document.body.append(el);
    const lettore = new Audio();
    const chiudi = () => { ferma(); lettore.pause(); el.remove(); chiamata = null; };
    chiamata = { chiudi };
    rifiuta.addEventListener("click", chiudi);
    rispondi.addEventListener("click", async () => {
      ferma();
      el.classList.add("in-linea");
      el.querySelector(".chi-sotto").textContent = "in linea";
      messaggio.textContent = testo;
      rispondi.parentElement.hidden = true;
      rifiuta.nextElementSibling.textContent = "Chiudi";
      try {
        const r = await fetch("/api/voce/parla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo: `Ciao, sono Jack. ${testo}` }) });
        if (!r.ok) throw new Error();
        lettore.src = URL.createObjectURL(await r.blob());
        await lettore.play();
      } catch {
        if ("speechSynthesis" in window) speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(testo), { lang: "it-IT" }));
      }
    });
    setTimeout(() => { if (chiamata?.chiudi === chiudi && !el.classList.contains("in-linea")) chiudi(); }, 60000);
  }
  window.JackChiama = chiamaJack;
  navigator.serviceWorker?.addEventListener("message", (e) => {
    if (e.data?.tipo === "chiamata" && document.visibilityState === "visible") chiamaJack(e.data.testo || "");
  });

  // --- aperture dalle notifiche --------------------------------------------------------------------------
  const p = new URLSearchParams(location.search);
  const prendi = (k) => { const v = p.get(k); if (v != null) p.delete(k); return v; };
  const testoChiamata = prendi("chiamata"), voce = prendi("voce"), scrivi = prendi("scrivi");
  if (testoChiamata != null || voce != null || scrivi != null) {
    history.replaceState(history.state, "", location.pathname + (p.size ? "?" + p : ""));
  }
  window.addEventListener("load", () => setTimeout(() => {
    if (testoChiamata) chiamaJack(testoChiamata);
    else if (voce === "diario") {
      const b = h("button", { type: "button", class: "riu-btn primario" }, "Racconta a voce");
      const el = h("div", { class: "diario-invito", role: "dialog" }, h("strong", {}, "Com'è andata oggi?"),
        h("p", {}, "Raccontamelo in 30 secondi: come ti senti, come hai dormito, cosa è successo."), b,
        h("button", { type: "button", class: "riu-annulla", onclick: () => el.remove() }, "Più tardi"));
      b.addEventListener("click", () => { el.remove(); window.JackVoce?.apri ? window.JackVoce.apri() : document.getElementById("btn-voce")?.click(); });
      document.body.append(el);
    } else if (scrivi) window.inviaMessaggioJack?.(scrivi.slice(0, 200));
  }, 700));
})();
