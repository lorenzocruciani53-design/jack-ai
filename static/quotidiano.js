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
  // Che dispositivo e': la chiamata ha l'aspetto di quella del telefono (iPhone o Android); sul computer, che non
  // si tiene in mano, niente squillo a tutto schermo: un avviso col messaggio.
  const SU_IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  const SU_TELEFONO = SU_IOS || /Android/.test(navigator.userAgent) || !!window.matchMedia?.("(pointer: coarse)").matches;

  // Il messaggio della chiamata, quando non si risponde (rifiutata, persa, o sul computer): Jack lo lascia scritto.
  async function lasciaMessaggio(testo, verifica) {
    if (verifica && !(await verifica)) testo = "";
    else if (verifica) { const esito = await verifica; if (typeof esito === "string") testo = accorcia(esito); }
    if (typeof window.avviso !== "function") return;
    window.avviso(testo ? `📞 Jack: ${testo}` : "📞 Jack ti ha cercato.", 9000);
  }

  // fonte: da dove viene la chiamata ({ codice } o { testo }): il server ci prepara la chat temporanea della chiamata.
  function chiamaJack(testo, verifica, subito, fonte) {
    chiamata?.chiudi();
    if (!SU_TELEFONO && !subito) return lasciaMessaggio(testo, verifica);
    // Gia' risposto dalla chiamata del telefono: niente secondo squillo.
    const ferma = subito ? () => {} : squillo();
    const rispondi = h("button", { type: "button", class: "chi-btn chi-rispondi", "aria-label": "Rispondi", html: svg('<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>') });
    const rifiuta = h("button", { type: "button", class: "chi-btn chi-rifiuta", "aria-label": "Rifiuta", html: svg('<path transform="rotate(135 12 12)" d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>') });  // cornetta giu', come al telefono
    const sotto = h("span", { class: "chi-sotto" }, subito ? "Collegamento…" : "ti sta chiamando…");
    const el = h("div", { class: "chiamata" + (SU_IOS ? " ios" : "") + (subito ? " in-linea" : ""), role: "dialog", "aria-label": "Jack ti chiama" },
      h("div", { class: "chi-alto" },
        h("div", { class: "chi-avatar" }, h("img", { src: "/static/icons/jack-192.png", alt: "" })),
        h("strong", {}, "Jack"), sotto),
      h("div", { class: "chi-comandi" }, h("div", {}, rifiuta, h("span", {}, "Rifiuta")), h("div", {}, rispondi, h("span", {}, SU_IOS ? "Accetta" : "Rispondi"))));
    document.body.append(el);
    const chiudi = () => { ferma(); el.classList.add("via"); setTimeout(() => el.remove(), 220); chiamata = null; };
    chiamata = { chiudi };
    rifiuta.addEventListener("click", () => { chiudi(); lasciaMessaggio(testo, verifica); });
    rispondi.addEventListener("click", async () => {
      ferma();
      el.classList.add("in-linea");
      sotto.textContent = "Collegamento…";
      // Un testo non confermato non si dice: resta solo il saluto.
      if (verifica && !(await verifica)) testo = "";
      else if (verifica) { const esito = await verifica; if (typeof esito === "string") testo = accorcia(esito); } // dal codice
      if (chiamata?.chiudi !== chiudi) return; // chiusa mentre si controllava
      // Come una telefonata: si passa subito alla conversazione a voce, dove Jack dice il messaggio con la voce che
      // hai scelto e poi ti ascolta. Un solo schermo, niente frasi di rito.
      const frase = saluto(testo);
      chiudi();
      if (window.JackVoce?.apri) window.JackVoce.apri({ dice: frase, verifica: fonte || (testo ? { testo } : {}) });
      else if ("speechSynthesis" in window) speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(frase), { lang: window.LOCALE_APP || "it-IT" }));
    });
    setTimeout(() => {
      if (chiamata?.chiudi !== chiudi || el.classList.contains("in-linea")) return;
      chiudi();
      lasciaMessaggio(testo, verifica);  // chiamata persa: resta il messaggio
    }, 60000);
    if (subito) rispondi.click();
  }

  // Cosa dice Jack appena rispondi: il messaggio, con un «ciao» solo se il messaggio non saluta gia'. Senza messaggio
  // (non confermato) un saluto breve. Nella lingua dell'app; il messaggio resta com'e'.
  function saluto(testo) {
    const tr = (s) => (window.traduciTesto ? window.traduciTesto(s) : s);
    if (!testo) return tr("Ciao, sono Jack. Dimmi pure.");
    if (/^(ciao|ehi|hey|buongiorno|buonasera|buon pomeriggio|sveglia)\b/i.test(testo)) return testo;
    return `${tr("Ciao, sono Jack.")} ${testo}`;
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
      if (CODICE_CHIAMATA.test(corto)) chiamaJack("", testoDaCodice(corto), risposto, { codice: corto });
      else chiamaJack(corto, annunciate().some((c) => c.t === corto) ? undefined : chiamataVera(corto), false, { testo: corto });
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
