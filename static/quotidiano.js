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
  // Lo squillo: quattro toni ogni 2,2 s, e la vibrazione dove c'e' (su iPhone no). Suona sul motore audio condiviso
  // (static/ascolto.js), non su uno nuovo creato senza un tocco e mai ripreso (B17). Il browser lo lascia partire solo
  // dopo un tocco sulla pagina: finche' e' fermo lo si riprende a ogni giro, e al primo tocco sullo schermo della
  // chiamata squilla subito (piattaforme-b9).
  const TONI = [[0, 880], [0.18, 740], [0.5, 880], [0.68, 740]];
  const TOCCHI = ["pointerup", "touchend", "keydown"]; // dove il browser conta il tocco (la pressione da sola no)
  const vibra = (schema) => {
    try { if (navigator.userActivation?.hasBeenActive !== false) navigator.vibrate?.(schema); } catch { /* niente vibrazione */ }
  };
  function squillo() {
    let ctx = null, mio = false;
    try {
      ctx = window.JackAscolto?.sblocca?.() || null;
      if (!ctx) { ctx = new (window.AudioContext || window.webkitAudioContext)(); mio = true; }
    } catch { ctx = null; }
    let fermo = false, giro = 0, riprende = false, toni = [];
    const suona = () => {
      if (fermo) return;
      clearTimeout(giro);
      giro = setTimeout(suona, 2200);
      vibra([400, 200, 400]);
      if (!ctx) return;
      if (ctx.state !== "running") {
        // Fermo (nessun tocco ancora, o a riposo): lo si riprende, una richiesta alla volta; appena parte, squilla.
        if (!riprende) {
          riprende = true;
          Promise.resolve(ctx.resume?.()).then(() => { riprende = false; if (ctx.state === "running") suona(); }, () => { riprende = false; });
        }
        return;
      }
      const t = ctx.currentTime + 0.02;
      toni = TONI.map(([inizio, freq]) => {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = freq;
        g.gain.setValueAtTime(0.0001, t + inizio);
        g.gain.exponentialRampToValueAtTime(0.25, t + inizio + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, t + inizio + 0.16);
        o.connect(g).connect(ctx.destination);
        o.onended = () => g.disconnect();
        o.start(t + inizio);
        o.stop(t + inizio + 0.17);
        return o;
      });
    };
    // Un tocco sullo schermo che squilla (non su «Rispondi», che lo ferma): li' il motore puo' partire.
    const tocco = () => {
      if (fermo || !ctx || ctx.state === "running") return;
      const condiviso = !mio && window.JackAscolto?.sblocca?.();
      if (condiviso) ctx = condiviso;
      else Promise.resolve(ctx.resume?.()).catch(() => {});
    };
    for (const tipo of TOCCHI) addEventListener(tipo, tocco, { capture: true, passive: true });
    suona();
    // Fermo: si tacciono solo i toni dello squillo; il motore condiviso resta a chi lo usa (ascolto.js lo mette a riposo).
    return () => {
      if (fermo) return;
      fermo = true;
      clearTimeout(giro);
      for (const tipo of TOCCHI) removeEventListener(tipo, tocco, true);
      for (const o of toni) { try { o.stop(); } catch { /* gia' finito */ } }
      vibra(0);
      if (mio) Promise.resolve(ctx?.close?.()).catch(() => {});
    };
  }

  // La Sfera al posto della foto: la voce di Jack che ti chiama, coi colori dell'ultima voce nella versione scura
  // (quelli che voce.js lascia sulla radice; la prima volta, Giulia). Un fotogramma fermo con «riduci movimento» e sui
  // telefoni leggeri; senza il file dei puntini resta la foto. Torna { sfera, tela, viva }, o null con la foto.
  const RE_COLORE = /^#[0-9a-f]{3}(?:[0-9a-f]{3})?$/i;
  function sferaChiamata(posto) {
    const foto = () => { posto.append(h("img", { src: "/static/icons/jack-192.png", alt: "" })); return null; };
    if (typeof window.PuntiniVoce !== "function") return foto();
    const radice = document.documentElement.style;
    const colori = ["--voce-scuro", "--voce-chiaro"].map((nome) => radice.getPropertyValue(nome).trim());
    const tela = h("canvas", { "aria-hidden": "true" });
    posto.append(tela);
    const A = window.JackAnima, viva = !!A && !A.fermo && A.qualita > 0;
    try {
      const sfera = window.PuntiniVoce(tela, {
        colori: colori.every((c) => RE_COLORE.test(c)) ? colori : ["#ffb37a", "#f2708a"],
        stato: "presenta", punti: SU_IOS ? 60 : 90, tema: "chiamata", attivo: viva,
      });
      if (!viva) sfera.disegnaUnaVolta();
      return { sfera, tela, viva };
    } catch {
      tela.remove();
      return foto();
    }
  }

  // Rispondendo, la Sfera della chiamata va al centro e diventa quella della conversazione (piattaforme-i5): una
  // misura per parte, poi solo transform, 280 ms. Con la sfera ferma niente volo: basta la dissolvenza dello squillo.
  function vola(da) {
    const verso = da && document.querySelector(".voce-schermo:not([hidden]) .voce-sfera");
    if (!verso?.animate) return;
    const a = verso.getBoundingClientRect();
    if (!a.width || !da.width) return;
    const dx = da.left + da.width / 2 - (a.left + a.width / 2), dy = da.top + da.height / 2 - (a.top + a.height / 2);
    verso.animate([{ transform: `translate(${dx}px, ${dy}px) scale(${da.width / a.width})` }, { transform: "none" }],
      { duration: 280, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
  }

  // La notifica della chiamata (resta finche' qualcuno la chiude) se ne va quando rispondi o rifiuti qui, come al
  // telefono (piattaforme-b10).
  function togliNotifica() {
    try {
      navigator.serviceWorker?.getRegistration?.()
        .then((r) => r?.getNotifications?.({ tag: "jack-chiamata" }))
        .then((lista) => lista?.forEach((n) => n.close()))
        .catch(() => {});
    } catch { /* senza service worker non c'e' nessuna notifica */ }
  }

  // Questa pagina puo' far parlare Jack senza un tocco? Jack installato su Android di solito si', una scheda appena
  // aperta da una notifica spesso no, l'iPhone mai. Si prova con un attimo di silenzio, a volume zero.
  const SILENZIO = "data:audio/wav;base64,UklGRnQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YVAAAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgA==";
  function puoParlare() {
    return new Promise((fatto) => {
      let detto = false;
      const fine = (si) => { if (!detto) { detto = true; fatto(si); } };
      setTimeout(() => fine(false), 800);
      try {
        const prova = new Audio(SILENZIO);
        prova.volume = 0;
        Promise.resolve(prova.play()).then(() => { prova.pause(); fine(true); }, () => fine(false));
      } catch { fine(false); }
    });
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
  // subito: risposta gia' data (dalla chiamata del telefono dell'app Android, o toccando la notifica): niente secondo
  // squillo, Jack parla.
  // Che dispositivo e': la chiamata ha l'aspetto di quella del telefono (iPhone o Android); sul computer, che non
  // si tiene in mano, niente squillo a tutto schermo: un avviso col messaggio.
  const SU_IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  const SU_TELEFONO = SU_IOS || /Android/.test(navigator.userAgent) || !!window.matchMedia?.("(pointer: coarse)").matches;
  // Su iPhone il motore audio parte solo dentro un tocco, la prima volta: dopo, lo squillo lo riprende da solo. Lo si
  // sblocca al primo tocco sulla pagina (ascolto.js lo rimette a riposo dopo 10 s). Il lettore della voce no: su
  // iPhone fermerebbe la musica delle altre app.
  if (SU_IOS) {
    const primo = () => {
      for (const tipo of TOCCHI) removeEventListener(tipo, primo, true);
      try { window.JackAscolto?.sblocca?.(); } catch { /* senza audio */ }
    };
    for (const tipo of TOCCHI) addEventListener(tipo, primo, { capture: true, passive: true });
  }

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
    // Sul computer anche la notifica toccata (risposto=1) lascia solo il messaggio, come prima.
    if (!SU_TELEFONO && subito) return lasciaMessaggio(testo, verifica);
    // Gia' risposto (dalla chiamata del telefono o toccando la notifica): niente secondo squillo.
    const ferma = subito ? () => {} : squillo();
    const rispondi = h("button", { type: "button", class: "chi-btn chi-rispondi", "aria-label": "Rispondi", html: svg('<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>') });
    const rifiuta = h("button", { type: "button", class: "chi-btn chi-rifiuta", "aria-label": "Rifiuta", html: svg('<path transform="rotate(135 12 12)" d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>') });  // cornetta giu', come al telefono
    const sotto = h("span", { class: "chi-sotto" }, subito ? "Collegamento…" : "ti sta chiamando…");
    const avatar = h("div", { class: "chi-avatar" });
    const colRifiuta = h("div", {}, rifiuta, h("span", {}, "Rifiuta"));
    const etichetta = h("span", {}, SU_IOS ? "Accetta" : "Rispondi");
    const el = h("div", { class: "chiamata" + (SU_IOS ? " ios" : "") + (subito ? " in-linea" : ""), role: "dialog", "aria-label": "Jack ti chiama" },
      h("div", { class: "chi-alto" }, avatar, h("strong", {}, "Jack"), sotto),
      h("div", { class: "chi-comandi" }, colRifiuta, h("div", {}, rispondi, etichetta)));
    document.body.append(el);
    const sfera = sferaChiamata(avatar);
    const chiudi = () => { ferma(); el.classList.add("via"); setTimeout(() => el.remove(), 220); if (chiamata?.chiudi === chiudi) chiamata = null; };
    chiamata = { chiudi };
    // Cosa dice Jack rispondendo, calcolato una volta sola (B18): mentre squilla, per tenerne pronta la voce, e al
    // tocco su «Rispondi». Un testo non confermato non si dice: resta solo il saluto.
    let frasePronta = null;
    const fraseDaDire = () => {
      if (!frasePronta) frasePronta = (async () => {
        if (verifica && !(await verifica)) testo = "";
        else if (verifica) { const esito = await verifica; if (typeof esito === "string") testo = accorcia(esito); } // dal codice
        const frase = saluto(testo);
        return frase;
      })();
      return frasePronta;
    };
    // La voce del saluto si chiede mentre squilla: rispondendo Jack parla subito. Una richiesta sola, la stessa che
    // partirebbe rispondendo (se rifiuti, va sprecata quella); se intanto hai gia' risposto, la chiede la conversazione.
    const anticipa = () => fraseDaDire().then((frase) => {
      if (chiamata?.chiudi === chiudi && !el.classList.contains("in-linea")) window.JackVoce?.prepara?.(frase);
    }).catch(() => {});
    rifiuta.addEventListener("click", togliNotifica);
    rifiuta.addEventListener("click", () => { chiudi(); lasciaMessaggio(testo, verifica); });
    rispondi.addEventListener("click", async () => {
      // Dentro il tocco, prima di ogni attesa: su iPhone la voce di Jack e il microfono si sbloccano solo qui (conv-b7).
      window.JackAudio?.sblocca?.();
      window.JackAscolto?.sblocca?.();
      ferma();
      el.classList.add("in-linea");
      sotto.textContent = "Collegamento…";
      sfera?.sfera.stato("pensa");
      const frase = await fraseDaDire();
      if (chiamata?.chiudi !== chiudi) return; // chiusa mentre si controllava
      togliNotifica();
      // Come una telefonata: si passa subito alla conversazione a voce, dove Jack dice il messaggio con la voce che
      // hai scelto e poi ti ascolta. Un solo schermo, niente frasi di rito.
      const da = sfera?.viva ? sfera.tela.getBoundingClientRect() : null;
      chiudi();
      if (window.JackVoce?.apri) window.JackVoce.apri({ dice: frase, verifica: fonte || (testo ? { testo } : {}) });
      else if ("speechSynthesis" in window) speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(frase), { lang: window.LOCALE_APP || "it-IT" }));
      vola(da);
    });
    setTimeout(() => {
      if (chiamata?.chiudi !== chiudi || el.classList.contains("in-linea")) return;
      chiudi();
      lasciaMessaggio(testo, verifica);  // chiamata persa: resta il messaggio
    }, 60000);
    // Notifica toccata in una pagina che non puo' ancora far parlare Jack (l'iPhone, una scheda appena aperta): un
    // tasto solo, «Parla con Jack», e il suo tocco sblocca l'audio (piattaforme-b10). Niente squillo: hai gia' risposto.
    const aspettaTocco = () => {
      el.classList.remove("in-linea");
      colRifiuta.hidden = true;
      sotto.textContent = "";
      etichetta.textContent = "Parla con Jack";
      rispondi.setAttribute("aria-label", "Parla con Jack");
      anticipa();
    };
    // Dall'app Android (la chiamata del telefono) Jack parla subito; dalla notifica, se questa pagina puo' gia' farlo.
    const nativa = !!window.Capacitor?.isNativePlatform?.();
    if (subito && !nativa) puoParlare().then((si) => { if (chiamata?.chiudi !== chiudi) return; if (si) rispondi.click(); else aspettaTocco(); });
    else if (subito) rispondi.click();
    else anticipa();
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
    // Toccando la notifica il service worker chiede se la chiamata e' gia' qui (squilla, o sei in linea): se si', porta
    // davanti questa pagina senza ricaricarla e senza un secondo squillo (piattaforme-b10).
    if (e.data?.tipo === "chiamata?") {
      e.ports?.[0]?.postMessage(!!chiamata || !!document.querySelector(".voce-schermo.in-chiamata:not([hidden])"));
      return;
    }
    if (e.data?.tipo !== "chiamata") return;
    ricordaAnnunciata(accorcia(e.data.testo));
    if (document.visibilityState === "visible") chiamaJack(e.data.testo || "");
  });

  // /chat?chiamata=<codice>: il testo non e' nell'indirizzo, lo dice il server (solo se la chiamata e' tua).
  // Il codice e' quello del promemoria della chiamata. Torna il testo, o false. Una richiesta sola per codice: parte
  // appena si legge l'indirizzo (piattaforme-l1) e la chiamata usa quella.
  const CODICE_CHIAMATA = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  const chiesti = new Map();
  function testoDaCodice(codice) {
    if (!chiesti.has(codice)) chiesti.set(codice, chiediTesto(codice));
    return chiesti.get(codice);
  }
  async function chiediTesto(codice) {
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
  // Il testo della chiamata si chiede al server subito, mentre la pagina finisce di caricarsi (piattaforme-l1).
  const codiceSubito = accorcia(testoChiamata);
  if (CODICE_CHIAMATA.test(codiceSubito)) testoDaCodice(codiceSubito);
  // Le sole frasi che un indirizzo puo' far mandare da solo (codice -> frase): oggi serve solo il ripasso.
  const FRASI_DA_LINK = new Map([["interrogami", "Interrogami"]]);
  function daIndirizzo() {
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
  }
  // Una chiamata gia' risposta (dal telefono o toccando la notifica) parte appena la pagina e' pronta, senza aspettare
  // immagini e caratteri (piattaforme-l1). Il resto quando la pagina e' ferma, come sempre.
  if (testoChiamata && risposto && document.readyState !== "complete") document.addEventListener("DOMContentLoaded", daIndirizzo, { once: true });
  else if (testoChiamata && risposto) daIndirizzo();
  else if (document.readyState === "complete") setTimeout(daIndirizzo, 700);
  else window.addEventListener("load", () => setTimeout(daIndirizzo, 700));

})();
