// Jack nella vita di tutti i giorni (lato pagina; il server e' app/quotidiano.py e app/famiglia.py):
// - «Jack ti chiama»: la chiamata a tutto schermo, con squillo; «Rispondi» e Jack dice il messaggio a voce.
// - Dalle notifiche: ?voce=diario apre la voce per il diario, ?scrivi=... manda la frase (es. «Interrogami»).
(() => {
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
      // Come una telefonata vera: Jack dice il messaggio, poi la linea resta aperta e gli parli tu
      // (si apre la conversazione a voce; la chiamata si chiude da sola).
      const parliamo = () => {
        if (chiamata?.chiudi !== chiudi) return; // gia' chiusa a mano
        chiudi();
        if (window.JackVoce?.apri) window.JackVoce.apri();
        else document.getElementById("btn-voce")?.click();
      };
      const saluto = `Ciao, sono Jack. ${testo} Se vuoi, parlami pure.`;
      try {
        const r = await fetch("/api/voce/parla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo: saluto }) });
        if (!r.ok) throw new Error();
        lettore.src = URL.createObjectURL(await r.blob());
        lettore.onended = parliamo;
        await lettore.play();
      } catch {
        if ("speechSynthesis" in window) {
          const u = Object.assign(new SpeechSynthesisUtterance(saluto), { lang: "it-IT" });
          u.onend = parliamo;
          speechSynthesis.speak(u);
        } else parliamo();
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
