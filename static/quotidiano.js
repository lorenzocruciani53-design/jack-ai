// Jack nella vita di tutti i giorni (lato pagina; il server e' app/quotidiano.py):
// - «Jack ti chiama»: la chiamata a tutto schermo, con squillo; «Rispondi» e Jack dice il messaggio a voce.
// - Dalle notifiche: ?voce=diario apre la voce per il diario, ?scrivi=interrogami manda «Interrogami».
// Un link lo puo' costruire chiunque: ?scrivi= manda da solo SOLO le frasi dell'elenco fisso qui sotto (ogni
// altro testo finisce al massimo nella casella, senza invio) e il testo di ?chiamata= viene mostrato e detto
// a voce solo se e' di una chiamata chiesta davvero da te: annunciata da una notifica vera in questa scheda,
// o confermata dal server. Se no la chiamata squilla lo stesso, ma Jack dice solo il saluto.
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

  // Al massimo 200 simboli, contati come li conta il server (simboli interi: un'emoji non resta a meta').
  const accorcia = (testo) => [...String(testo || "")].slice(0, 200).join("");

  // Le chiamate annunciate dal service worker (cioe' da una notifica vera di Jack) si ricordano in questa
  // scheda: se poi tocchi la notifica e la pagina si riapre con ?chiamata=..., quel testo e' gia' fidato.
  const CHIAVE_ANNUNCIATE = "jack-chiamate-annunciate";
  function annunciate() {
    try {
      const lista = JSON.parse(sessionStorage.getItem(CHIAVE_ANNUNCIATE) || "[]");
      return Array.isArray(lista) ? lista.filter((c) => c && typeof c.t === "string" && Date.now() - c.q < 24 * 3600000) : [];
    } catch {
      return [];
    }
  }
  function ricordaAnnunciata(testo) {
    if (!testo) return;
    try {
      const altre = annunciate().filter((c) => c.t !== testo);
      sessionStorage.setItem(CHIAVE_ANNUNCIATE, JSON.stringify([...altre, { t: testo, q: Date.now() }].slice(-5)));
    } catch { /* memoria spenta o piena: lo dira' il server */ }
  }

  // Il testo arrivato da un indirizzo (?chiamata=...) e' davvero di una tua chiamata? Lo dice il server;
  // se non lo sa dire, vale solo se e' tra le tue chiamate che si ripetono. Nel dubbio: no.
  async function chiamataVera(testo) {
    try {
      const r = await fetch("/api/chiamata/verifica", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo }) });
      if (r.ok) return !!(await r.json()).vera;
    } catch { /* si prova con l'elenco dei promemoria */ }
    try {
      const r = await fetch("/api/promemoria");
      if (!r.ok) return false;
      const pulito = (t) => String(t || "").replace(/\s+/g, " ").trim();
      return ((await r.json()).promemoria || []).some((p) => pulito(p.testo) === "📞 " + pulito(testo));
    } catch {
      return false;
    }
  }

  // verifica: una promessa (true/false, oppure il testo da dire) per i testi di cui non ci si puo' fidare; senza,
  // il testo e' sicuro (arriva dal service worker, cioe' da una notifica vera di Jack).
  // subito: risposta gia' data dalla chiamata del telefono (app Android): niente secondo squillo, Jack parla.
  function chiamaJack(testo, verifica, subito) {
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
      // Un testo non confermato non si mostra e Jack non lo dice: resta solo il saluto.
      if (verifica && !(await verifica)) testo = "";
      else if (verifica) { const esito = await verifica; if (typeof esito === "string") testo = accorcia(esito); } // dal codice
      if (chiamata?.chiudi !== chiudi) return; // chiusa mentre si controllava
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
      // Il saluto si dice nella lingua dell'app (la parte che cambia, cioe' il tuo messaggio, resta com'e').
      // Senza messaggio si traduce la stessa frase con un segno invisibile al posto del messaggio e poi lo si
      // toglie: cosi' anche il saluto da solo e' tradotto bene in ogni lingua, senza una frase in piu'.
      const SEGNO = "\u2063";
      const senzaSegno = (s) => s.replace(SEGNO, "").replace(/ {2,}/g, " ");
      const conSegno = `Ciao, sono Jack. ${testo || SEGNO} Se vuoi, parlami pure.`;
      const inItaliano = senzaSegno(conSegno);
      const saluto = senzaSegno(window.traduciTesto ? window.traduciTesto(conSegno) : conSegno);
      try {
        const r = await fetch("/api/voce/parla", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ testo: saluto }) });
        if (!r.ok) throw new Error();
        lettore.src = URL.createObjectURL(await r.blob());
        lettore.onended = parliamo;
        await lettore.play();
      } catch {
        if ("speechSynthesis" in window) {
          const u = Object.assign(new SpeechSynthesisUtterance(saluto), { lang: saluto === inItaliano ? "it-IT" : window.LOCALE_APP || "it-IT" });
          u.onend = parliamo;
          speechSynthesis.speak(u);
        } else parliamo();
      }
    });
    setTimeout(() => { if (chiamata?.chiudi === chiudi && !el.classList.contains("in-linea")) chiudi(); }, 60000);
    if (subito) rispondi.click();
  }
  window.JackChiama = chiamaJack;
  navigator.serviceWorker?.addEventListener("message", (e) => {
    if (e.data?.tipo !== "chiamata") return;
    ricordaAnnunciata(accorcia(e.data.testo));
    if (document.visibilityState === "visible") chiamaJack(e.data.testo || "");
  });

  // /chat?chiamata=<codice>: il testo non e' nell'indirizzo, lo dice il server (solo se la chiamata e' tua).
  // Il codice e' quello del promemoria della chiamata. Torna il testo, o false.
  const CODICE_CHIAMATA = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  async function testoDaCodice(codice) {
    try {
      const r = await fetch("/api/chiamata/verifica", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ codice }) });
      if (!r.ok) return false;
      const d = await r.json();
      return d.vera && typeof d.testo === "string" ? d.testo : false;
    } catch {
      return false;
    }
  }

  // --- aperture dalle notifiche --------------------------------------------------------------------------
  const p = new URLSearchParams(location.search);
  const prendi = (k) => { const v = p.get(k); if (v != null) p.delete(k); return v; };
  const testoChiamata = prendi("chiamata"), voce = prendi("voce"), scrivi = prendi("scrivi");
  const risposto = prendi("risposto") === "1";
  if (testoChiamata != null || voce != null || scrivi != null || risposto) {
    const resto = p.toString(); // non «p.size»: i browser di qualche anno fa non lo conoscono e gli altri parametri sparivano
    history.replaceState(history.state, "", location.pathname + (resto ? "?" + resto : ""));
  }
  // Le sole frasi che un indirizzo puo' far mandare da solo (codice -> frase): oggi serve solo il ripasso.
  const FRASI_DA_LINK = new Map([["interrogami", "Interrogami"]]);
  window.addEventListener("load", () => setTimeout(() => {
    if (testoChiamata) {
      // Fidato solo se l'ha appena annunciato una notifica vera in questa scheda; se no lo conferma il server.
      const corto = accorcia(testoChiamata);
      if (CODICE_CHIAMATA.test(corto)) chiamaJack("", testoDaCodice(corto), risposto);
      else chiamaJack(corto, annunciate().some((c) => c.t === corto) ? undefined : chiamataVera(corto));
    } else if (voce === "diario") {
      const b = h("button", { type: "button", class: "riu-btn primario" }, "Racconta a voce");
      const el = h("div", { class: "diario-invito", role: "dialog" }, h("strong", {}, "Com'è andata oggi?"),
        h("p", {}, "Raccontamelo in 30 secondi: come ti senti, come hai dormito, cosa è successo."), b,
        h("button", { type: "button", class: "riu-annulla", onclick: () => el.remove() }, "Più tardi"));
      b.addEventListener("click", () => { el.remove(); window.JackVoce?.apri ? window.JackVoce.apri() : document.getElementById("btn-voce")?.click(); });
      document.body.append(el);
    } else if (scrivi) {
      const frase = FRASI_DA_LINK.get(scrivi.trim().toLowerCase());
      if (frase) window.inviaMessaggioJack?.(frase);
      else {
        // Testo libero: mai inviato da solo. Finisce nella casella (se e' vuota) e decidi tu se mandarlo.
        const casella = document.getElementById("input-messaggio");
        if (casella && !casella.value) {
          casella.value = scrivi.slice(0, 200);
          casella.dispatchEvent(new Event("input", { bubbles: true }));
        }
      }
    }
  }, 700));

})();
