// «Dove cambio la voce?»: il riquadro con la freccia sui pulsanti di Jack, un passo alla volta (27/12/2026).
// Che cosa indicare lo dice il server (app/guida_pulsanti.py). Il disegno e' quello che Jack usa nei siti (app/pc_guida.py), e si scarica solo la prima volta che serve.
// Si parte dal passo piu' avanti che si vede gia': con le Impostazioni aperte non riporta indietro nessuno. «Portami lì» fa i clic che restano, ma quelli con
// una conseguenza (Elimina, Esci) li fa sempre chi guarda.
window.GuidaJack = (() => {
  const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
  let turno = 0, segno = null, J = null, G = null;
  let passo = null, qui = null; // il passo di adesso, e il suo pulsante
  let laChat = null; // «come elimino questa chat?»: quale. Il menu di un'altra non vale

  // Piu' su o piu' giu' di quello che si vede: ci si arriva scorrendo.
  const lontano = (el) => {
    const r = el.getBoundingClientRect(), y = r.top + r.height / 2;
    if (y <= 0 || y >= innerHeight) return true;
    for (let p = el.parentElement; p; p = p.parentElement) {
      if (p.scrollHeight <= p.clientHeight + 1 || !/auto|scroll/.test(getComputedStyle(p).overflowY)) continue;
      const q = p.getBoundingClientRect();
      return y < q.top || y > q.bottom;
    }
    return false;
  };
  // Si vede davvero e si puo' premere: il menu chiuso sta fuori dallo schermo, e sotto una finestrella aperta non ci si arriva.
  const premibile = (el) => {
    const b = J.bersaglio(el);
    if (!b) return false;
    const r = b.getBoundingClientRect(), x = r.left + r.width / 2;
    return x > 0 && x < innerWidth && (lontano(b) || J.arriva(el, x, r.top + r.height / 2));
  };
  const tutti = (dove) => [...document.querySelectorAll(dove)];
  const nelMenu = (p) => !!p && p.dove.includes("#menu-contestuale");
  // «a | b»: il primo dei due che c'e'. Col menu di un'altra chat aperto «Elimina» eliminerebbe quella.
  const cerca = (p) => {
    for (const dove of p.dove.split(" | ")) {
      const el = tutti(dove).find((x) => premibile(x) && !(laChat && nelMenu(p) && x.closest("#menu-contestuale")?.dataset.conv !== laChat));
      if (el) return el;
    }
    return null;
  };

  const carica = (url) => segno ||= new Promise((ok, no) => {
    if (window.JackSegno) return ok();
    const s = document.createElement("script");
    s.src = url;
    s.onload = ok;
    s.onerror = () => { s.remove(); segno = null; no(new Error("guida-segno.js")); };
    document.head.append(s);
  }).then(() => { J = window.JackSegno.cose(); });
  const crea = () => window.JackSegno.disegno({
    ...J, sorveglia: () => {}, calmo: senzaMoto(),
    vivo: () => (qui && qui.isConnected ? qui : null),
    diQui: (el) => (el === qui ? { t: "" } : J.diQui(el)),
    elementi: () => { const el = passo && cerca(passo); if (el) qui = el; return { elementi: el ? [{ i: "x", t: "x", n: "x", x: 0, y: 0 }] : [] }; },
  });

  // La prima cosa che si legge sul pulsante: «Cerca», non «Cerca Ctrl K».
  const scritta = (el) => {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const s = n.data.replace(/\s+/g, " ").trim(), sua = n.parentElement;
      if (s.length > 1 && sua.getBoundingClientRect().width > 2 && getComputedStyle(sua).visibility !== "hidden") return s.slice(0, 50);
    }
    return el.getAttribute("aria-label") || el.title || el.dataset.tip || "";
  };

  function finita() {
    G?.togli();
    passo = qui = null;
    segnala(false);
  }
  function segnala(si) {
    if (guida.attiva === si) return;
    guida.attiva = si;
    document.documentElement.classList.toggle("guida-attiva", si); // i tre puntini della chat si vedono anche senza passarci sopra (stile-base.css)
    window.dispatchEvent(new Event("jack-guida-stato"));
  }

  async function mostra(d, chat = conversazioneAttivaId) {
    try { d = typeof d === "string" ? JSON.parse(d) : d; } catch { return; }
    if (!d?.passi?.length || d.nel_browser && window.dentroApp()) return;
    const io = ++turno, passi = d.passi, quale = passi.some((x) => x.dove.includes("#titolo-chat")) ? chat : null;
    const mia = () => {
      if (io !== turno) return false;
      if (!quale || quale === conversazioneAttivaId) return true;
      turno++; finita(); // ha aperto un'altra chat: quei pulsanti adesso sono dell'altra
      return false;
    };
    if (G) finita();
    laChat = quale;
    try { await carica(d.segno); } catch { return; } // la strada a parole e' gia' in chat
    if (!mia()) return;
    G = crea();
    const avanti = (da) => {
      for (let i = passi.length - 1; i >= da; i--) { const el = cerca(passi[i]); if (el) return { i, el }; }
      return null;
    };
    const aspetta = async (ms, da) => {
      for (const fine = performance.now() + ms; mia(); await pausa(60)) { const q = avanti(da); if (q || performance.now() > fine) return q; }
      return null;
    };
    // Dopo il clic il passo nuovo si apre subito, o quando la sezione ha i suoi dati. Se il menu si e' richiuso si torna a quello che lo apre.
    const dopo = async (i) => {
      for (const nato = performance.now(); mia(); await pausa(60)) {
        const q = avanti(i + 1), t = performance.now() - nato;
        if (q) return q;
        if (t > 1200 && (!cerca(passi[i]) || nelMenu(passi[i + 1]) && !tutti("#menu-contestuale .voce-menu").some(premibile))) { const prima = avanti(0); if (prima) return prima; }
        if (t > 5000) return null;
      }
      return null;
    };

    segnala(true);
    let q = await aspetta(3500, 0);
    if (!mia()) return;
    if (!q) { // una chat accanto alle altre: i pulsanti stanno nella pagina che la contiene (finestre.js)
      segnala(false);
      try { if (window.parent !== window) window.parent.GuidaJack?.mostra(d, chat); } catch { /* un'altra pagina */ }
      return;
    }
    let primo = q.i;
    while (q && mia()) q = await unPasso(q);
    if (mia()) finita();

    async function unPasso({ i, el }) {
      const p = passi[i], ultimo = i === passi.length - 1, parole = d.parole;
      passo = p; qui = el;
      primo = Math.min(primo, i);
      const nome = scritta(J.bersaglio(el) || el), dito = !JACK_COMPUTER, premi = dito ? "tocca" : "clicca";
      const r = G.mostra({
        i: "x", n: "x", t: "x", fai: "clicca", parole, perche: p.perche,
        testo: p.testo || (el.matches(".btn-altro") ? parole[premi + " puntini"] : nome ? parole[premi].replace("{}", nome) : parole[premi + " qui"]),
        passo: passi.length - primo > 1 ? `${i - primo + 1}/${passi.length - primo}` : "",
        fallo: p.porta ? parole.fallo : "", tinta: getComputedStyle(document.documentElement).getPropertyValue("--accento").trim(),
      });
      if (!r.ok) return aspetta(1500, 0);
      const nato = performance.now();
      for (let k = r.k; mia();) {
        const notizie = await G.aspetta(1200, k);
        if (!mia()) return null;
        for (const x of notizie) {
          if (x.k) k = x.k;
          if (["chiudi", "tolta", "nuova"].includes(x.che)) return null;
          if (x.che === "fatto") { if (ultimo) { await pausa(700); return null; } return dopo(i); }
          if (x.che === "fallo") return portami({ i, el });
          if (x.che === "sparito" && p.dove.startsWith("#imp-") && (ultimo || document.getElementById("imp")?.hidden)) return null; // ha chiuso le Impostazioni: ha gia' visto dov'e'
          if (x.che === "sparito" || x.che === "coperto") { // si e' chiuso il menu, o ci si e' aperto sopra qualcosa: si riparte da quello che si vede
            finita(); segnala(true);
            return aspetta(20000, 0);
          }
          if (x.che === "altrove") { const altro = await aspetta(500, i + 1); if (altro) return altro; } // e' andato per la sua strada, e ci e' arrivato
        }
        const piu_in_la = avanti(i + 1);
        if (piu_in_la) return piu_in_la;
        if (performance.now() - nato > (ultimo ? 45000 : 120000)) return null;
      }
      return null;
    }
    async function portami(da) {
      finita(); segnala(true); // il riquadro se ne va: adesso clicca Jack
      let ora = cerca(passi[da.i]) ? da : avanti(0);
      for (let volte = 0; ora && mia() && passi[ora.i].porta && volte < 8; volte++) {
        (cerca(passi[ora.i]) || ora.el).click();
        if (ora.i === passi.length - 1) return null;
        ora = await dopo(ora.i);
      }
      return ora; // da qui tocca a chi guarda
    }
  }

  // Mentre il riquadro e' in un sito (app/guida.py) quello che scrivi o dici qui puo' essere per lui: «fatto», «non lo trovo», «devo pagare?». La risposta compare subito, sotto a
  // quello che Jack sta facendo; alla fine le domande restano nella sua risposta. Quello che non lo riguarda aspetta il suo turno in fila, come sempre.
  let chatDelSito = null;
  const VOCALE = /^Vocale [\dms]+\.\w+$/; // il nome che da' finisciVocale (chat-invio.js)
  const nelSito = (chat, acceso) => { if (acceso) chatDelSito = chat; else if (chatDelSito === chat) chatDelSito = null; };
  function ascolta(testo, files = []) {
    const chat = conversazioneAttivaId, voce = !testo && files.length === 1 && VOCALE.test(files[0].name || "") && files[0];
    if (!chat || chat !== chatDelSito || !voce && (files.length || !testo || testo.length > 300)) return false;
    rispondi(chat, testo, voce);
    return true;
  }
  async function rispondi(chat, testo, voce) {
    const posto = botta(testo);
    const inFila = () => {
      posto?.remove();
      codaMessaggi.push(testo || !voce ? { testo, files: [], chat } : { testo: "", files: [voce], chat });
      aggiornaCodaMessaggio();
      svuotaCodaMessaggi(); // se intanto Jack ha finito parte subito
    };
    if (voce) {
      testo = await trascrivi(voce);
      if (!testo || testo.length > 300) return inFila();
      posto?.querySelector(".guida-tu").replaceChildren(testo);
    }
    const r = await fetch("/api/chat/guida", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ conv_id: chat, testo }) })
      .then((x) => (x.ok ? x.json() : null)).catch(() => null);
    if (!r?.preso) return inFila();
    if (!r.detto) { posto?.remove(); return; } // si vede nella pagina: il riquadro e' gia' al passo dopo
    if (!posto?.isConnected) return; // intanto la guida e' finita: domanda e risposta stanno in quella
    if (r.segreto) posto.querySelector(".guida-tu").replaceChildren("••••••••"); // la password andava scritta nella pagina: qui non resta in vista
    posto.querySelector(".guida-lui").replaceChildren(r.detto);
    if (!sottoLaVoce()) Fondo.accompagna();
  }
  const trascrivi = (file) => {
    const dati = new FormData();
    dati.append("audio", file, file.name);
    return fetch("/api/voce/trascrivi", { method: "POST", body: dati }).then((r) => (r.ok ? r.json() : {})).then((d) => String(d.testo || "").trim()).catch(() => "");
  };
  // Una battuta sola alla volta, dentro la riga di Jack che sta lavorando: se ne va con lei quando arriva la risposta.
  function botta(testo) {
    const vivo = [...messaggiEl.querySelectorAll(".riga.jack .ragiona.vivo:not(.sfuma)")].at(-1);
    if (!vivo) return null;
    vivo.querySelector(".guida-detti")?.remove();
    const d = document.createElement("div");
    d.className = "guida-detti";
    d.innerHTML = '<p class="guida-tu"></p><p class="guida-lui"><i></i><i></i><i></i></p>';
    if (testo) d.firstChild.textContent = testo; else d.firstChild.innerHTML = "<i></i><i></i><i></i>";
    conScivolo(() => { vivo.append(d); if (Fondo.segue()) Fondo.salta(); }, []);
    return d;
  }

  const basta = () => { if (guida.attiva) { turno++; finita(); } };
  // Un messaggio nuovo (chat-invio.js): si parla d'altro. In un riquadro accanto agli altri la guida puo' stare nella pagina che lo contiene.
  const siParlaDAltro = () => { basta(); try { if (window.parent !== window) window.parent.GuidaJack?.basta(); } catch { /* un'altra pagina */ } };
  const guida = { attiva: false, get qui() { return qui; }, mostra, basta, siParlaDAltro, nelSito, ascolta };
  window.addEventListener("jack-guida", (e) => { mostra(e.detail); });
  // Esc la manda via come la x. Dove Esc chiude gia' qualcosa (un menu, le Impostazioni, «Cerca», una domanda) chiude quello.
  addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !guida.attiva || document.querySelector("#menu-contestuale, dialog[open], .overlay-conferma:not([hidden]), #overlay-cerca:not([hidden]), #imp:not([hidden])")) return;
    basta();
  }, true);
  return guida;
})();
