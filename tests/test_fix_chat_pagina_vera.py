"""La chat quando manca la rete, provata sulla PAGINA VERA: static/chat.html aperta in un browser senza finestra.

Niente server e niente rete: la pagina si apre da file, con un finto server di Jack scritto qui sotto dentro la pagina
(si puo' «staccare la rete», rallentare una risposta, far fallire Jack). Si controlla quello che succede davvero a
schermo: «Riprova» al posto di «Caricamento…» per sempre, il PIN che non resta bloccato, il cambio password che dice
cosa non va, Stop che lascia la parte gia' scritta, una riscrittura mai partita che rimette la chat com'era, l'avvio
senza rete, ?testo= che non manda niente da solo.

Serve Chrome o Edge sul computer (non servono node ne' altro). Se non c'e', la prova viene SALTATA e lo dice:
restano i controlli sul codice di tests/test_fix_chat_senza_rete.py. Per saltarla apposta: JACK_SENZA_BROWSER=1."""
import html, os, pathlib, re, shutil, subprocess, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# Il finto server: prende il posto di fetch() prima di ogni altro file della pagina.
FINTO_SERVER = r'''
// Un finto server di Jack dentro la pagina: nessuna rete, nessun server vero. La rete si puo' «staccare» (SERVER.online).
(() => {
  window.__errori = [];
  window.addEventListener("error", (e) => window.__errori.push(`errore: ${e.message} @${String(e.filename || "").split("/").pop()}:${e.lineno}`));
  window.addEventListener("unhandledrejection", (e) => window.__errori.push(`promessa: ${String((e.reason && (e.reason.stack || e.reason.message)) || e.reason).split("\n").slice(0, 3).join(" ")}`));
  const PROVA = window.PROVA = new URLSearchParams(location.search).get("prova") || "tutto";
  const adesso = () => new Date().toISOString();
  const msg = (role, content) => ({ role, content, created_at: adesso() });
  const S = window.SERVER = {
    online: !PROVA.startsWith("avvio-"),
    richieste: [],   // tutte quelle tentate
    servite: [],     // quelle a cui il server ha risposto
    progetti: [{ id: "P1", name: "Progetto P", instructions: "", updated_at: adesso() }],
    elenco: [
      { id: "A", title: "Chat A", updated_at: adesso() },
      { id: "B", title: "Chat B", updated_at: adesso() },
      { id: "C", title: "Chat C", updated_at: adesso() },
      { id: "D", title: "Chat D", updated_at: adesso() },
      { id: "E", title: "Chat E", project_id: "P1", updated_at: adesso() },
    ],
    chat: {
      A: [msg("user", "ciao A"), msg("assistant", "risposta A")],
      B: [msg("user", "domanda B"), msg("assistant", "risposta B"), msg("user", "seconda B"), msg("assistant", "seconda risposta B")],
      C: [msg("user", "domanda C"), msg("assistant", "risposta C")],
      D: [msg("user", "domanda D"), msg("assistant", "risposta D")],
      E: [msg("user", "domanda E"), msg("assistant", "risposta E")],
    },
    inCorso: {},
    attese: {},
    chatHandler: null,
    suFerma: null,
    nuove: 0,
    msg,
  };
  const elencoIntero = () => ({ conversations: S.elenco, projects: S.progetti, pin_impostato: false, sbloccato: false, memoria_persistente: false });
  try {
    localStorage.clear();
    localStorage.setItem("jack-lingua-app", "it");
    if (PROVA === "avvio-con-copia") {
      // quello che il dispositivo aveva salvato l'ultima volta: l'elenco e la chat A
      localStorage.setItem("jack-cache-chat", JSON.stringify({ elenco: elencoIntero(), messaggi: [{ id: "A", messaggi: S.chat.A, primo: 0, totale: S.chat.A.length }] }));
    }
  } catch { /* senza memoria del browser le prove di avvio falliranno da sole */ }
  const json = (dati, status = 200) => new Response(JSON.stringify(dati), { status, headers: { "Content-Type": "application/json" } });
  S.sse = (eventi, fine, signal, attesa) => {
    const enc = new TextEncoder();
    const body = new ReadableStream({
      async start(c) {
        let chiuso = false;
        const ferma = () => { if (chiuso) return; chiuso = true; try { c.error(new DOMException("The user aborted a request.", "AbortError")); } catch { /* gia' chiuso */ } };
        if (signal) signal.addEventListener("abort", ferma);
        for (const e of eventi) c.enqueue(enc.encode("data:" + JSON.stringify(e) + "\n\n"));
        if (attesa) await attesa;
        if (chiuso) return;
        if (fine) { chiuso = true; c.enqueue(enc.encode("data:" + JSON.stringify({ t: "fine", d: fine }) + "\n\n")); c.close(); }
      },
    });
    return new Response(body, { status: 200, headers: { "Content-Type": "text/event-stream" } });
  };
  // Risposta riuscita: salva domanda e risposta (rispettando la riscrittura) e le manda in diretta.
  S.rispondi = (testoRisposta, extra = {}, attesa = null) => (corpo, signal) => {
    const conv = corpo.get("conversation_id") || ("N" + (++S.nuove));
    const tronca = corpo.get("tronca_da");
    S.ultimoMessaggio = corpo.get("message");
    S.chat[conv] = S.chat[conv] || [];
    if (tronca !== null) S.chat[conv] = S.chat[conv].slice(0, Number(tronca));
    S.chat[conv].push(msg("user", corpo.get("message")), msg("assistant", testoRisposta));
    return S.sse([{ t: "conv", d: conv }, { t: "testo", d: testoRisposta }],
      { status: 200, corpo: { reply: testoRisposta, conversation_id: conv, ...extra } }, signal, attesa);
  };
  window.fetch = async (input, init = {}) => {
    const url = typeof input === "string" ? input : input.url;
    const metodo = (init.method || "GET").toUpperCase();
    const percorso = String(url).replace(/^file:\/\/\/[A-Za-z]:/, "");
    S.richieste.push(metodo + " " + percorso);
    if (!percorso.startsWith("/api/")) return new Response("", { status: 404 });
    const fermata = () => new DOMException("The user aborted a request.", "AbortError");
    if (init.signal && init.signal.aborted) throw fermata();
    if (!S.online) throw new TypeError("Failed to fetch");
    for (const [prefisso, promessa] of Object.entries(S.attese)) if (percorso.startsWith(prefisso)) await promessa;
    if (init.signal && init.signal.aborted) throw fermata();
    if (!S.online) throw new TypeError("Failed to fetch");
    S.servite.push(metodo + " " + percorso);
    const m = percorso.match(/^\/api\/conversations\/([^/?]+)\/messages/);
    if (m && S.chiuse?.[m[1]]) return json({ error: "Serve il PIN" }, 423);
    if (m && metodo === "GET") return S.chat[m[1]] ? json({ messages: S.chat[m[1]] }) : json({ error: "Chat non trovata" }, 404);
    if (percorso === "/api/conversations" && metodo === "GET") return json(elencoIntero());
    if (percorso === "/api/conversations" && metodo === "POST") {
      const c = { id: "N" + (++S.nuove), title: "Nuova chat", updated_at: adesso() };
      S.chat[c.id] = [];
      S.elenco.unshift(c);
      return json(c);
    }
    if (/^\/api\/(conversations|projects)\/[^/?]+(\?|$)/.test(percorso)) return json({});
    if (percorso === "/api/whoami") return json({ username: "prova", email: "prova@esempio.it" });
    if (percorso === "/api/uso" && S.uso) return json(S.uso);
    if (percorso === "/api/preferenze" && metodo === "GET") return json({ preferenze: { nome_preferito: "Prova" } });
    if (percorso === "/api/mia-email" || percorso === "/api/imposta-password") return json({});
    if (percorso.startsWith("/api/chat/in-corso")) {
      const x = S.inCorso[new URLSearchParams(percorso.split("?")[1] || "").get("conv")];
      return json(x ? { in_corso: true, testo: x.testo } : { in_corso: false });
    }
    if (percorso === "/api/chat/ferma") { if (S.suFerma) S.suFerma(); return json({}); }
    if (percorso === "/api/chat/annulla-attesa") { const u = S.chat[JSON.parse(init.body).conv_id].pop(); return json({ tolto: true, testo: u.content, allegati: [], chat_tolta: false }); }
    if (percorso === "/api/chat" && metodo === "POST") return S.chatHandler(init.body, init.signal);
    // «Leggi ad alta voce»: risponde solo se lo scenario prepara la voce (S.voce); se no 404, come prima
    if (percorso === "/api/voce/parla" && metodo === "POST" && S.voce) return S.voce(JSON.parse(init.body || "{}"));
    return json({ error: "non c'e'" }, 404);
  };
})();
'''

# Gli scenari: girano dopo i file della chat e scrivono gli esiti nella pagina.
SCENARI = r'''
// Scenari veri sulla pagina della chat, col finto server. Gli esiti finiscono in <pre id="esito-prove">.
(async () => {
  const esiti = [];
  const ver = (c, m, extra) => esiti.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : "  [" + extra + "]"));
  const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const finche = async (cond, ms = 15000) => {
    const fine = Date.now() + ms;
    while (!cond() && Date.now() < fine) await pausa(20);
    return !!cond();
  };
  const S = window.SERVER;
  const SENZA_RETE = "Connessione assente: riprova tra poco.";
  const tipoRiga = (r) => (r.classList.contains("utente") ? "U" : r.classList.contains("jack") ? "J" : "E");
  const testoRiga = (r) => (r.querySelector(".testo-msg")?.textContent || (r.querySelector(".msg") || r.querySelector(".scheda-testo"))?.textContent || "").trim().slice(0, 44);
  const righe = () => Array.from(messaggiEl.querySelectorAll(".riga")).map((r) => `${tipoRiga(r)}:${testoRiga(r)}`);
  const testoAvviso = () => { const a = document.getElementById("avviso"); return a.hidden ? "" : a.textContent; };
  const caricamento = () => messaggiEl.querySelector(".caricamento-conversazione");
  const menu = () => document.getElementById("sidebar").textContent;
  const libero = () => !inviandoOra && chatSeguita === null;
  const scenario = async (nome, f) => {
    // ogni scenario parte da una situazione pulita, anche se quello prima e' andato male
    S.online = true; S.attese = {}; S.inCorso = {}; S.suFerma = null;
    try { delete navigator.onLine; } catch { /* niente */ }
    await finche(libero, 12000);
    try { await f(); } catch (e) { esiti.push(`FAIL ${nome}: eccezione ${String(e && (e.stack || e.message || e)).split("\n").slice(0, 2).join(" ")}`); }
  };

  async function tutto() {
    const partito = await finche(() => typeof conversazioni !== "undefined" && conversazioni.length === 5 && conversazioneAttivaId === "A"
      && messaggiEl.querySelectorAll(".riga").length === 2);
    ver(partito, "avvio: elenco e prima chat a schermo", righe().join(" | "));
    window.saltaNovita?.();

    await scenario("api", async () => {
      S.online = false;
      const r = await api("/api/preferenze");
      const corpo = await r.json();
      ver(r.ok === false && r.status === 0 && corpo.error === SENZA_RETE, "api() senza rete: risposta finta, nessuna eccezione", JSON.stringify(corpo));
      ver((await erroreDa(r)) === SENZA_RETE, "erroreDa() legge la frase dalla risposta finta");
      S.online = true;
      const ctl = new AbortController();
      ctl.abort();
      let nome = "nessuna eccezione";
      try { await api("/api/preferenze", { signal: ctl.signal }); } catch (e) { nome = e.name; }
      ver(nome === "AbortError", "api() fermata apposta: rilancia AbortError", nome);
      const buona = await api("/api/preferenze");
      ver(buona.ok && (await buona.json()).preferenze.nome_preferito === "Prova", "api() con la rete: risposta vera");
      S.online = false;
      let lanciato = false;
      try { await caricaElencoConversazioni(); } catch { lanciato = true; }
      ver(!lanciato && conversazioni.length === 5, "elenco senza rete: nessuna eccezione, resta quello di prima");
    });

    await scenario("chat non salvata senza rete", async () => {
      S.online = false;
      await apriConversazione("B");
      const c = caricamento();
      ver(!!c && c.classList.contains("non-riuscito") && c.textContent.includes("Non riesco a caricare questa chat: controlla la connessione.")
        && c.querySelector("button")?.textContent === "Riprova", "chat non salvata, senza rete: messaggio e tasto «Riprova» (non «Caricamento…» per sempre)", c && c.textContent);
      ver(conversazioneAttivaId === null && !inviandoOra, "nessuna chat risulta aperta");
      S.online = true;
      c.querySelector("button").click();
      await finche(() => messaggiEl.querySelectorAll(".riga").length === 4);
      ver(conversazioneAttivaId === "B" && !caricamento() && righe().length === 4, "«Riprova» con la rete tornata: la chat si apre", righe().join(" | "));
    });

    await scenario("chat salvata senza rete", async () => {
      await apriConversazione("A");
      S.online = false;
      await apriConversazione("B");
      ver(conversazioneAttivaId === "B" && !caricamento() && righe().length === 4, "chat salvata sul dispositivo, senza rete: resta a schermo", righe().join(" | "));
    });

    await scenario("azioni senza rete", async () => {
      const conv = conversazioni.find((x) => x.id === "C");
      conv.pinned = true;
      S.online = false;
      const esito = await archiviaConversazione(conv);
      ver(esito === false && conv.archived === false && conv.pinned === true && testoAvviso() === SENZA_RETE,
        "archivia senza rete: torna com'era (anche fissata) e lo dice", testoAvviso());
      conv.pinned = false;
      const quante = conversazioni.length;
      let p = eliminaConversazione("C");
      await pausa(20);
      btnDecidiOk.click();
      await p;
      ver(conversazioni.length === quante && conversazioni.some((x) => x.id === "C"), "elimina chat senza rete: la chat ricompare");
      // progetto: senza le chat, e con le chat
      for (const conChat of [false, true]) {
        p = eliminaProgetto(progetti.find((x) => x.id === "P1"), conChat);
        await pausa(20);
        btnDecidiOk.click();
        await p;
        ver(progetti.length === 1 && progetti[0].id === "P1" && conversazioni.length === quante && conversazioni.find((x) => x.id === "E")?.project_id === "P1"
          && testoAvviso() === SENZA_RETE, `elimina progetto senza rete (${conChat ? "con" : "senza"} le chat): torna tutto com'era`, testoAvviso());
      }
      // rinomina
      renderizzaConversazioni();
      const span = Array.from(document.querySelectorAll("#sidebar span")).find((s) => s.textContent === "Chat C" && !s.children.length);
      ver(!!span, "(prova) trovo il titolo della chat nel menu");
      if (span) {
        avviaRinomina(conv, span);
        const input = document.querySelector(".input-rinomina");
        input.value = "Nome nuovo";
        input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
        input.blur();
        await finche(() => testoAvviso() === SENZA_RETE && !document.querySelector(".input-rinomina"), 3000);
        await pausa(50);
        const c2 = conversazioni.find((x) => x.id === "C");
        ver(c2.title === "Chat C" && !titoliInSospeso.has("C") && menu().includes("Chat C") && !menu().includes("Nome nuovo"),
          "rinomina senza rete: il nome torna quello di prima", c2.title);
      }
    });

    await scenario("pin", async () => {
      let p = modalePin({ titolo: "t", testo: "x", campi: ["PIN"], azione: async () => { throw new TypeError("Failed to fetch"); } });
      pinInput[0].value = "1234";
      btnPinOk.click();
      await pausa(40);
      ver(!btnPinOk.disabled && pinErrore.textContent === "Connessione assente: riprova." && !pinErrore.hidden && !overlayPin.hidden,
        "PIN senza rete: errore a schermo e «Conferma» di nuovo attivo", `disabled=${btnPinOk.disabled} err=${pinErrore.textContent}`);
      btnPinAnnulla.click();
      ver((await p) === false && overlayPin.hidden, "PIN: Annulla chiude");
      let sblocca;
      const lenta = new Promise((ok) => (sblocca = ok));
      p = modalePin({ titolo: "t", testo: "x", campi: ["PIN"], azione: () => lenta });
      pinInput[0].value = "1234";
      btnPinOk.click();
      await pausa(20);
      ver(btnPinOk.disabled, "PIN: mentre il server risponde il tasto e' spento");
      btnPinAnnulla.click();
      await p;
      const p2 = modalePin({ titolo: "t2", testo: "y", campi: ["PIN"], azione: async () => "PIN sbagliato" });
      ver(!btnPinOk.disabled && !overlayPin.hidden, "PIN riaperto: «Conferma» attivo (prima restava spento)");
      sblocca(null);
      await pausa(40);
      ver(!overlayPin.hidden && typeof btnPinOk.onclick === "function" && !btnPinOk.disabled, "PIN: la risposta arrivata tardi non chiude la finestra riaperta");
      pinInput[0].value = "1234";
      btnPinOk.click();
      await pausa(40);
      ver(pinErrore.textContent === "PIN sbagliato" && !btnPinOk.disabled, "PIN sbagliato: errore e tasto attivo");
      btnPinAnnulla.click();
      await p2;
    });

    await scenario("invio normale", async () => {
      await apriConversazione("A");
      S.chatHandler = S.rispondi("ecco la risposta");
      await inviaMessaggio("come va?", []);
      ver(righe().join(" | ") === "U:ciao A | J:risposta A | U:come va? | J:ecco la risposta" && !inviandoOra && numMessaggi === 4,
        "invio normale: domanda e risposta a schermo", righe().join(" | ") + ` n=${numMessaggi}`);
    });

    await scenario("jack non risponde", async () => {
      S.chatHandler = (corpo, signal) => {
        const conv = corpo.get("conversation_id");
        S.chat[conv].push(S.msg("user", corpo.get("message")), S.msg("assistant", "_Non sono riuscito a rispondere: riprova._"));
        return S.sse([{ t: "conv", d: conv }], { status: 500, corpo: { error: "Qualcosa non ha funzionato da parte nostra: riprova tra poco.", conversation_id: conv, salvato: true } }, signal);
      };
      await inviaMessaggio("domanda che fallisce", []);
      const r = righe();
      ver(r.length === 6 && r[4] === "U:domanda che fallisce" && r[5].startsWith("J:Non sono riuscito a rispondere") && !inviandoOra && numMessaggi === 6,
        "Jack non riesce a rispondere: si vede subito il perche' (prima non compariva niente)", r.join(" | ") + ` n=${numMessaggi}`);
    });

    await scenario("stop", async () => {
      let libera;
      const attesa = new Promise((ok) => (libera = ok));
      S.chatHandler = (corpo, signal) => S.sse([{ t: "conv", d: corpo.get("conversation_id") }, { t: "testo", d: "Parte scritta prima dello stop" }], null, signal, attesa);
      S.suFerma = () => { S.chat.A.push(S.msg("user", "domanda lunga"), S.msg("assistant", "Parte scritta prima dello stop\n\n_(risposta interrotta)_")); };
      const invio = inviaMessaggio("domanda lunga", []);
      const arrivato = await finche(() => messaggiEl.querySelector(".msg.in-streaming")?.textContent.includes("Parte scritta"));
      ver(arrivato && inviandoOra, "risposta in diretta: il testo arriva mentre Jack scrive");
      fermaRisposta();
      await invio;
      libera();
      const r = righe();
      ver(r.length === 8 && r[6] === "U:domanda lunga" && r[7].startsWith("J:Parte scritta prima dello stop") && !!messaggiEl.querySelector(".btn-riprendi") && !inviandoOra && numMessaggi === 8,
        "Stop: la parte gia' scritta resta a schermo, con «riprendi» (prima spariva)", r.join(" | ") + ` n=${numMessaggi}`);
    });

    await scenario("riscrittura senza rete", async () => {
      const ultimaUtente = () => Array.from(messaggiEl.querySelectorAll(".riga.utente")).pop();
      // 1) il dispositivo sa di essere senza rete
      Object.defineProperty(navigator, "onLine", { get: () => false, configurable: true });
      let prima = Array.from(messaggiEl.children);
      await rimandaMessaggio(ultimaUtente(), "domanda lunga", []);
      let dopo = Array.from(messaggiEl.children);
      ver(prima.length === dopo.length && prima.every((n, i) => n === dopo[i]) && testoAvviso() === SENZA_RETE && !inviandoOra,
        "Reinvia senza rete: niente sparisce e lo dice", testoAvviso());
      delete navigator.onLine;
      // 2) il dispositivo crede di avere la rete, ma la richiesta non parte
      S.online = false;
      prima = Array.from(messaggiEl.children);
      const partite = S.servite.filter((x) => x === "POST /api/chat").length;
      await rimandaMessaggio(ultimaUtente(), "domanda cambiata", []);
      dopo = Array.from(messaggiEl.children);
      ver(prima.length === dopo.length && prima.every((n, i) => n === dopo[i]) && !inviandoOra && numMessaggi === 8,
        "riscrittura mai partita: la chat torna com'era (prima restava troncata)", righe().join(" | "));
      ver(testoAvviso() === SENZA_RETE && S.servite.filter((x) => x === "POST /api/chat").length === partite && inputEl.value === "",
        "riscrittura mai partita: avviso giusto (prima diceva «e' di nuovo nella casella», e non c'era)", testoAvviso());
      ver(messaggiEl.querySelectorAll(".btn-rigenera").length === 1, "«Rigenera» resta una volta sola, sull'ultima risposta");
      // 3) dalla casella di modifica: resta aperta, col tasto di nuovo attivo
      avviaModificaMessaggio(ultimaUtente());
      const riga = ultimaUtente();
      const area = riga.querySelector("textarea");
      const tasto = riga.querySelector("button.primario");
      area.value = "testo corretto";
      area.dispatchEvent(new Event("input", { bubbles: true }));
      tasto.click();
      await finche(() => tasto.textContent === "Invia" && !tasto.disabled && !inviandoOra, 5000);
      ver(riga.isConnected && area.isConnected && area.value === "testo corretto" && tasto.textContent === "Invia" && !tasto.disabled,
        "Modifica senza rete: la casella resta com'era, col tasto «Invia» di nuovo attivo", `${tasto.textContent} disabled=${tasto.disabled} connessa=${riga.isConnected}`);
      // 4) con la rete tornata la riscrittura va
      S.online = true;
      S.chatHandler = S.rispondi("risposta alla domanda corretta");
      tasto.click();
      await finche(() => !inviandoOra && righe().length === 8 && righe()[7] === "J:risposta alla domanda corretta", 8000);
      const r = righe();
      ver(r.length === 8 && r[6] === "U:testo corretto" && r[7] === "J:risposta alla domanda corretta" && numMessaggi === 8 && !messaggiEl.querySelector("textarea"),
        "Modifica con la rete: il messaggio e' riscritto", r.join(" | ") + ` n=${numMessaggi}`);
    });

    await scenario("riscrittura rifiutata", async () => {
      S.chatHandler = (corpo, signal) => S.sse([], { status: 500, corpo: { error: "Jack ha avuto un problema: riprova tra poco." } }, signal);
      const riga = Array.from(messaggiEl.querySelectorAll(".riga.utente")).pop();
      await rimandaMessaggio(riga, "altra versione", []);
      const r = righe();
      ver(r.length === 8 && r[6] === "U:testo corretto" && r[7] === "J:risposta alla domanda corretta" && testoAvviso() === "Jack ha avuto un problema: riprova tra poco." && !inviandoOra,
        "riscrittura rifiutata dal server: la chat torna com'era, e un avviso dice perche'", `${testoAvviso()} ${r.join(" | ")}`);
    });

    await scenario("scrivi mentre la chat si apre", async () => {
      window.svuotaCacheJack();
      let apriC;
      S.attese["/api/conversations/C/messages"] = new Promise((ok) => (apriC = ok));
      // Nel primo battito d'occhio resta a schermo la chat di prima, spenta; se scrivi gia' li', sparisce.
      let apriE;
      S.attese["/api/conversations/E/messages"] = new Promise((ok) => (apriE = ok));
      const aperturaE = apriConversazione("E");
      await pausa(30);
      ver(!caricamento() && conversazioneAttivaId === "E" && messaggiEl.classList.contains("in-arrivo"), "chat mai aperta: niente schermo vuoto mentre arriva");
      apriE();
      delete S.attese["/api/conversations/E/messages"];
      await aperturaE;
      await pausa(120);
      ver(!messaggiEl.classList.contains("in-arrivo") && righe().join(" | ") === "U:domanda E | J:risposta E", "arrivata: i suoi messaggi al posto di quelli di prima", righe().join(" | "));
      window.svuotaCacheJack();
      const apertura = apriConversazione("C");
      await pausa(800);
      ver(!!caricamento() && conversazioneAttivaId === "C" && righe().length === 0, "chat lenta ad aprirsi: la sagoma dei messaggi, non quelli della chat di prima", righe().join(" | "));
      let finisci;
      const attesa = new Promise((ok) => (finisci = ok));
      S.chatHandler = S.rispondi("risposta mentre caricava", { avvisi: [{ tipo: "crediti", testo: "Stai finendo i crediti." }] }, attesa);
      const invio = inviaMessaggio("scrivo subito", []);
      await pausa(50);
      apriC();
      delete S.attese["/api/conversations/C/messages"];
      await apertura;
      ver(!!caricamento() && righe().join(" | ").startsWith("U:scrivo subito"), "la chat arriva mentre Jack scrive: non copre il messaggio appena mandato", righe().join(" | "));
      finisci();
      await invio;
      await finche(() => !caricamento() && righe().length >= 4, 8000);
      await pausa(100);
      const r = righe();
      ver(!caricamento() && r.slice(0, 4).join(" | ") === "U:domanda C | J:risposta C | U:scrivo subito | J:risposta mentre caricava" && numMessaggi === 4,
        "a risposta finita la chat si carica per intero (prima «Caricamento…» restava per sempre)", r.join(" | ") + ` n=${numMessaggi}`);
      ver(r.length === 5 && r[4].startsWith("E:Stai finendo i crediti") && messaggiEl.lastElementChild.classList.contains("riga-nota"),
        "l'avviso sui crediti resta sotto la risposta anche dopo la ricarica", r.join(" | "));
    });

    await scenario("risposta in corso e cambio chat", async () => {
      await apriConversazione("A");
      await finche(libero);
      S.inCorso.A = { testo: "domanda in corso" };
      window.svuotaCacheJack();
      await apriConversazione("A");
      const inAttesa = await finche(() => inviandoOra && chatInAttesa === "A", 8000);
      ver(inAttesa, "chat con una risposta in corso: si aspetta («Sto pensando»)");
      await apriConversazione("D");
      ver(conversazioneAttivaId === "D" && !caricamento() && righe().join(" | ") === "U:domanda D | J:risposta D",
        "aprire un'altra chat mentre si aspetta: si disegna (prima restava «Caricamento…»)", righe().join(" | "));
      delete S.inCorso.A;
      ver(await finche(() => libero() && chatInAttesa === null, 12000), "finita l'attesa la casella torna libera");
      ver(conversazioneAttivaId === "D" && righe().length === 2, "e resta la chat aperta per ultima", righe().join(" | "));
    });

    // 21/12: la rete cade di solito perche' Jack online si sta aggiornando (il server riparte): il messaggio si
    // rimanda da solo, una volta. Prima tornava sempre nella casella con «rimandalo».
    await scenario("messaggio senza rete in una chat aperta: si rimanda da solo", async () => {
      await apriConversazione("A");
      await finche(libero);
      S.chatHandler = S.rispondi("risposta al rinvio");
      S.online = false;
      inputEl.value = "";
      await inviaMessaggio("parte senza rete", []);
      await pausa(3000);
      S.online = true;
      await finche(() => libero() && righe().includes("J:risposta al rinvio"), 15000);
      const mandati = righe().filter((r) => r === "U:parte senza rete").length;
      ver(mandati === 1 && righe().includes("J:risposta al rinvio") && inputEl.value === ""
          && testoAvviso().startsWith("La connessione con Jack era caduta"),
        "messaggio non arrivato: si rimanda da solo, arriva una volta sola e lo dice",
        `mandati=${mandati} casella=${inputEl.value} avviso=${testoAvviso()} righe=${righe().join(" | ")}`);
      inputEl.value = "";
    });

    await scenario("messaggio senza rete, e cade anche il rinvio", async () => {
      await apriConversazione("A");
      await finche(libero);
      const quante = righe().length;
      S.chatHandler = () => { throw new TypeError("Failed to fetch"); };
      inputEl.value = "";
      await inviaMessaggio("non parte mai", []);
      await finche(() => libero() && inputEl.value === "non parte mai", 15000);
      const tentativi = S.richieste.filter((r) => r === "POST /api/chat").length;
      ver(inputEl.value === "non parte mai" && righe().length === quante && testoAvviso().startsWith("Il messaggio non è arrivato a Jack"),
        "anche il rinvio non arriva: torna nella casella e lo dice", `casella=${inputEl.value} avviso=${testoAvviso()} righe=${righe().length}/${quante}`);
      ver(tentativi >= 2, "(prova) il rinvio e' partito una volta prima di arrendersi", tentativi);
      inputEl.value = "";
    });

    // 30/12: cosa succede ai messaggi che non arrivano. Prima un vocale o una foto senza testo sparivano, un «si'» gia'
    // scritto altre volte passava per arrivato, e cambiando chat il messaggio era perso senza un avviso.
    const foto = () => new File(["x"], "nota.txt", { type: "text/plain" });
    await scenario("solo un file, senza rete", async () => {
      window.annullaAllegato?.();
      await apriConversazione("A");
      await finche(libero);
      S.chatHandler = () => { throw new TypeError("Failed to fetch"); };
      inputEl.value = "";
      await inviaMessaggio("", [foto()]);
      await finche(() => libero() && fileInAttesa.length === 1, 15000);
      ver(fileInAttesa.length === 1 && testoAvviso().startsWith("Il messaggio non è arrivato a Jack"), "un file senza testo mai arrivato torna nella casella, e lo dice",
        `file=${fileInAttesa.length} avviso=${testoAvviso()}`);
      rimuoviAllegato();
    });

    await scenario("un messaggio breve gia' scritto prima", async () => {
      S.chat.A = [S.msg("user", "sì"), S.msg("assistant", "bene")];
      window.svuotaCacheJack();
      await apriConversazione("A");
      await finche(libero);
      S.chatHandler = S.rispondi("secondo sì ricevuto");
      S.online = false;
      inputEl.value = "";
      await inviaMessaggio("sì", []);
      await pausa(300);
      S.online = true;
      await finche(() => libero() && righe().includes("J:secondo sì ricevuto"), 15000);
      ver(S.chat.A.filter((m) => m.content === "sì").length === 2, "«sì» ripetuto e mai arrivato: si rimanda, non si scambia per quello di prima", JSON.stringify(S.chat.A.map((m) => m.content)));
    });

    await scenario("messaggio arrivato con la rete caduta dopo", async () => {
      await apriConversazione("B");
      await finche(libero);
      const prima = S.chat.B.length;
      S.chatHandler = (corpo) => { S.chat.B.push(S.msg("user", corpo.get("message")), S.msg("assistant", "detto una volta")); throw new TypeError("Failed to fetch"); };
      inputEl.value = "";
      await inviaMessaggio("arrivato lo stesso", []);
      await finche(() => libero() && righe().includes("J:detto una volta"), 15000);
      await pausa(300);
      ver(S.chat.B.length === prima + 2 && inputEl.value === "", "se Jack l'ha ricevuto non si rimanda e la casella resta vuota", `${S.chat.B.length}/${prima + 2} casella=${inputEl.value}`);
    });

    await scenario("cambi chat e il messaggio non parte", async () => {
      await apriConversazione("A");
      await finche(libero);
      let cade;
      S.chatHandler = () => new Promise((_, no) => { cade = () => no(new TypeError("Failed to fetch")); });
      inputEl.value = "";
      const invio = inviaMessaggio("lasciato indietro", [foto()]);
      await finche(() => cade);
      await apriConversazione("C");
      inputEl.value = "scrivo qui";
      cade();
      await invio;
      await finche(() => testoAvviso().startsWith("Un messaggio non è arrivato"), 12000);
      ver(testoAvviso().startsWith("Un messaggio non è arrivato") && inputEl.value === "scrivo qui" && conversazioneAttivaId === "C", "cambiata chat: lo dice e non tocca quello che scrivi", `${testoAvviso()} / ${inputEl.value}`);
      inputEl.value = "";
      await apriConversazione("A");
      await finche(() => inputEl.value === "lasciato indietro", 4000);
      ver(inputEl.value === "lasciato indietro" && fileInAttesa.length === 1, "tornando in quella chat il messaggio e il file sono nella casella", `${inputEl.value} file=${fileInAttesa.length}`);
      inputEl.value = ""; rimuoviAllegato();
    });

    await scenario("cambi chat mentre la foto si prepara", async () => {
      await apriConversazione("A");
      await finche(libero);
      let mandati = 0;
      S.chatHandler = (...x) => { mandati++; return S.rispondi("non doveva")(...x); };
      inputEl.value = "";
      const invio = inviaMessaggio("per la chat A", [foto()]);
      const apri = apriConversazione("C");
      await Promise.all([invio, apri]);
      await pausa(200);
      const inC = S.chat.C.some((m) => m.content.includes("per la chat A"));
      ver(!inC && conversazioneAttivaId === "C" && righe().length === S.chat.C.length, "il messaggio non finisce nella chat aperta dopo, che si vede per intero", `inC=${inC} mandati=${mandati} righe=${righe().join(" | ")}`);
      await finche(libero);
      await apriConversazione("A");
      await pausa(200);
      ver(mandati === 1 || inputEl.value === "per la chat A", "ed e' partito nella sua, o la aspetta nella casella", `mandati=${mandati} casella=${inputEl.value}`);
      inputEl.value = ""; rimuoviAllegato();
    });

    await scenario("messaggio senza rete e senza chat aperta", async () => {
      window.svuotaCacheJack();
      S.online = false;
      await apriConversazione("B");
      ver(!!caricamento() && conversazioneAttivaId === null, "(prova) chat non aperta, con «Riprova»");
      inputEl.value = "";
      await inviaMessaggio("mai partito", []);
      ver(!caricamento() && righe().length === 0 && inputEl.value === "mai partito" && testoAvviso().startsWith("Niente rete: il messaggio non è partito") && !inviandoOra,
        "messaggio mai partito: torna nella casella, senza l'avviso della chat non aperta", `casella=${inputEl.value} avviso=${testoAvviso()} righe=${righe().join(" | ")}`);
      inputEl.value = "";
    });

    await scenario("password al primo accesso", async () => {
      overlayNuovaPassword.hidden = false;
      inputNuovaPassword.hidden = false;
      inputNuovaPassword.value = "password-lunga";
      document.getElementById("input-email-recupero").value = "a@b.it";
      S.online = false;
      btnNuovaPasswordOk.click();
      await finche(() => !btnNuovaPasswordOk.disabled && !nuovaPasswordErrore.hidden, 3000);
      ver(nuovaPasswordErrore.textContent === "Connessione assente: riprova." && !nuovaPasswordErrore.hidden && !overlayNuovaPassword.hidden && !btnNuovaPasswordOk.disabled,
        "cambio password senza rete: lo dice e il tasto resta attivo (prima restava muto)", nuovaPasswordErrore.textContent);
      S.online = true;
      const primaEmail = S.servite.filter((x) => x === "POST /api/mia-email").length;
      btnNuovaPasswordOk.click();
      await finche(() => overlayNuovaPassword.hidden, 3000);
      ver(overlayNuovaPassword.hidden && S.servite.filter((x) => x === "POST /api/mia-email").length === primaEmail + 1
        && S.servite.includes("POST /api/imposta-password"), "cambio password con la rete: va e la finestra si chiude");
    });

    await scenario("lingua", async () => {
      ver(traduciFrase("Chat con Jack") === "Chat con Jack" && traduciFrase("") === "" && quandoAggiornato(new Date().toISOString()) === "oggi",
        "in italiano le frasi restano com'erano", quandoAggiornato(new Date().toISOString()));
      // come se l'app fosse in un'altra lingua: le frasi che lo schermo non traduce da solo passano dalla funzione
      const vera = window.traduciTesto;
      window.traduciTesto = (s) => "[T]" + s;
      try {
        ver(quandoAggiornato(new Date().toISOString()) === "[t]oggi", "«oggi» nella pagina dei progetti passa dalla traduzione", quandoAggiornato(new Date().toISOString()));
        await apriConversazione("D");
        await finche(libero);
        avviso("Copiato.");
        ver(testoAvviso() === "[T]Copiato.", "gli avvisi passano dalla traduzione", testoAvviso());
        const mio = aggiungiMessaggio("user", "il mio testo", numMessaggi);
        ver(!mio.textContent.includes("[T]"), "i messaggi veri non si traducono mai", mio.textContent);
        mio.parentElement.remove();
        S.chatHandler = S.rispondi("continuo da qui");
        riprendiRisposta();
        await finche(() => libero() && righe().length === 4, 8000);
        ver(String(S.ultimoMessaggio).startsWith("[T]Continua la tua risposta precedente"), "«riprendi» manda la frase nella lingua dell'app", S.ultimoMessaggio);
      } finally {
        window.traduciTesto = vera;
      }
    });

    await scenario("leggi ad alta voce", async () => {
      await apriConversazione("A");
      const tasto = Array.from(messaggiEl.querySelectorAll(".riga.jack .btn-azione-msg")).find((b) => b.getAttribute("aria-label") === "Leggi ad alta voce");
      let sblocca;
      S.attese = { "/api/voce/parla": new Promise((ok) => { sblocca = ok; }) };
      tasto.click();
      await pausa(60);
      ver(tasto.classList.contains("in-lettura") && tasto.classList.contains("in-carico"), "leggi ad alta voce: il tasto si accende subito, mentre l'audio si prepara (prima non cambiava aspetto)");
      const stile = getComputedStyle(tasto);
      ver(stile.animationName === "lettura-in-arrivo" && stile.color !== getComputedStyle(tasto.parentElement).color, "leggi ad alta voce: il tasto acceso si vede (colore e pulsazione)", stile.animationName + " " + stile.color);
      tasto.click();
      await pausa(60);
      ver(!tasto.classList.contains("in-lettura") && !tasto.classList.contains("in-carico"), "leggi ad alta voce: un secondo tocco ferma e il tasto si spegne");
      sblocca();
      S.attese = {};
      await pausa(60);
      tasto.click();
      const spento = await finche(() => !tasto.classList.contains("in-lettura"), 5000);
      ver(spento && !tasto.classList.contains("in-carico") && testoAvviso().length > 0, "leggi ad alta voce: se l'audio non arriva il tasto si spegne e lo dice", testoAvviso());
      S.chat.A[1].content = "parola ".repeat(1200);
      await apriConversazione("A");
      const lungo = Array.from(messaggiEl.querySelectorAll(".riga.jack .btn-azione-msg")).find((b) => b.getAttribute("aria-label") === "Leggi ad alta voce");
      S.attese = { "/api/voce/parla": new Promise(() => {}) };
      lungo.click();
      await pausa(60);
      ver(testoAvviso() === "Il testo è molto lungo: leggo solo la prima parte.", "leggi ad alta voce: di un testo molto lungo dice che legge solo la prima parte", testoAvviso());
      lungo.click();
      // A pezzi, con un altoparlante finto (senza finestra l'audio vero non va avanti): il primo pezzo e' corto, il
      // secondo si chiede mentre suona il primo, e un testo di 6000 caratteri si legge tutto.
      S.attese = {};
      const veroAudio = window.JackAudio;
      const letti = [], suonati = [];
      let fermaFinto = null, statoTasto = "", tastoPezzi = null;
      S.voce = (corpo) => {
        const testo = String(corpo.testo || "");
        letti.push({ testo, mentreSuona: !!fermaFinto, suonati: suonati.length });
        return new Response(new Blob([testo], { type: "audio/wav" }), { status: 200, headers: { "Content-Type": "audio/wav" } });
      };
      window.JackAudio = {
        sblocca() {}, pausa: () => false, riprendi: () => Promise.resolve("fine"),
        inCorso: () => !!fermaFinto, livello: () => 0.5, avanzamento: () => ({ tempo: 0, durata: 0 }),
        ferma() { fermaFinto?.("fermato"); },
        suona(blob) {
          fermaFinto?.("fermato");
          suonati.push(blob.size);
          if (suonati.length === 2 && tastoPezzi) statoTasto = tastoPezzi.className;
          return new Promise((fatto) => {
            const parte = setTimeout(() => window.dispatchEvent(new CustomEvent("jack-audio", { detail: { stato: "suona" } })), 10);
            const fine = setTimeout(() => chiudi("fine"), 150);
            const chiudi = (esito) => {
              clearTimeout(parte); clearTimeout(fine); fermaFinto = null;
              window.dispatchEvent(new CustomEvent("jack-audio", { detail: { stato: "fine", motivo: esito } }));
              fatto(esito);
            };
            fermaFinto = chiudi;
          });
        },
      };
      try {
        let testoLungo = "";
        for (let i = 1; testoLungo.length < 6000; i++) testoLungo += `Questa è la frase numero ${i}, scritta per provare la lettura a pezzi. `;
        testoLungo = testoLungo.slice(0, 6000).trim();
        S.chat.A[1].content = testoLungo;
        await apriConversazione("A");
        tastoPezzi = Array.from(messaggiEl.querySelectorAll(".riga.jack .btn-azione-msg")).find((b) => b.getAttribute("aria-label") === "Leggi ad alta voce");
        tastoPezzi.click();
        const finita = await finche(() => suonati.length > 0 && !tastoPezzi.classList.contains("in-lettura"), 20000);
        ver(letti.length >= 2 && letti[0].testo.length > 0 && letti[0].testo.length <= 200, "leggi ad alta voce: il primo pezzo che va al server ha al massimo 200 caratteri", letti.map((x) => x.testo.length).join(","));
        ver(letti.length >= 2 && letti[1].mentreSuona && letti[1].suonati === 1, "leggi ad alta voce: il secondo pezzo si chiede mentre suona il primo", JSON.stringify(letti.slice(0, 3).map((x) => [x.mentreSuona, x.suonati])));
        ver(/con-luce/.test(statoTasto) && !/in-carico/.test(statoTasto), "leggi ad alta voce: quando la voce parte il tasto smette di pulsare e mostra la Luce", statoTasto);
        const letto = letti.map((x) => x.testo).join(" ").replace(/\s+/g, " ");
        ver(finita && letto === testoLungo.replace(/\s+/g, " ") && suonati.length === letti.length && letti.every((x) => x.testo.length <= 800),
          "leggi ad alta voce: un testo di 6000 caratteri si legge tutto, a pezzi di al massimo 800", `${letto.length} su ${testoLungo.length}, ${letti.length} pezzi, ${suonati.length} suonati`);
      } finally {
        window.JackAudio = veroAudio;
        S.voce = null;
      }
      S.chat.A[1].content = "risposta A";
      await apriConversazione("A");
    });

    await scenario("simboli e codice", async () => {
      const t3 = "\x60\x60\x60";
      const lungo = "prima\n\n" + t3 + "js\nlet a = 1;\n" + t3 + "\n\ndopo";
      const aperto = "testo\n\n" + t3 + "js\nlet a = 1;";
      const esiti2 = [
        testoSenzaSimboli("Uso \x60codice\x60 e **grassetto**") === "Uso codice e grassetto",
        testoSenzaSimboli(t3 + "python\nprint(1)\n" + t3) === "print(1)",
        JSON.stringify(codiceAperto(aperto)) === JSON.stringify({ inizio: 7, lingua: "js", codice: "let a = 1;" }),
        codiceAperto(lungo) === null && codiceAperto.chiusoFino === 28,
        confineStabile(lungo, 0) === 29 && confineStabile(aperto, 0) === 7,
        codaPulita("riga\n" + t3) === "riga" && codaPulita("riga\n\x60\x60") === "riga",
        codaPulita("un \x60apice aperto") === "un \x60apice aperto\x60" && codaPulita("**aperto") === "**aperto**",
      ];
      ver(esiti2.every(Boolean), "testo mentre Jack scrive (codice, apici, grassetti): come prima", esiti2.map((x, i) => `${i}:${x}`).join(" "));
      const stella = String.fromCharCode(42);
      ver(ACCEPT_ALLEGATI.foto === "image/" + stella && ACCEPT_ALLEGATI.galleria === "image/" + stella + ",video/" + stella
        && ACCEPT_ALLEGATI.video === "video/" + stella && ACCEPT_ALLEGATI.audio === "audio/" + stella, "tipi di file del menu «+»: gli stessi di prima", JSON.stringify(ACCEPT_ALLEGATI));
    });

    await scenario("l'orbita dell'uso", async () => {
      const b = document.getElementById("btn-uso");
      const pieno = () => Number(b.style.getPropertyValue("--uso"));
      const riquadro = () => document.querySelector("#menu-contestuale.uso-scheda");
      const righe = () => [...riquadro().querySelectorAll(".uso-voce")].map((v) => [...v.querySelectorAll("span, b, small")].map((x) => x.textContent).join(" | "));
      const letture = () => S.servite.filter((x) => x === "GET /api/uso").length;
      const alle = (ore, minuti, giorni = 0) => { const d = new Date(); d.setDate(d.getDate() + giorni); return d.setHours(ore, minuti, 0, 0); };
      const iso = (ts) => new Date(ts).toISOString();
      const media = (piano, usate, al_giorno) => ({ senza_limiti: false, foto_usate: usate, foto: { [piano]: { al_giorno } } });
      const gratis = (n, su = 50, riparte = alle(0, 0, 1)) => ({ piano: "gratis", media: media("gratis", 3, 20), crediti: { senza_limiti: false, conta_ore: false, conta_settimana: false,
        giorno_riparte: iso(riparte), regola: { batteria: 300, settimana: 350, giorno: su }, batteria_rimasti: 300 - n, settimana_rimasti: 350 - n, giorno_rimasti: su - n } });
      const tinta = (el) => getComputedStyle(el).stroke;
      const pianeta = () => tinta(b.querySelector(".uso-pianeta"));
      const vero = (colore) => { const x = document.createElement("i"); x.style.color = colore; document.body.append(x); const c = getComputedStyle(x).color; x.remove(); return c; };
      ver(b.offsetParent && !pieno() && b.getAttribute("aria-label") === "Il tuo uso", "orbita: c'e' subito, a zero, accanto al nome", pieno());
      S.uso = gratis(12);
      const lette = letture();
      for (let i = 0; i < 3; i++) dispatchEvent(new CustomEvent("jack-risposta", { detail: "ok" }));
      ver(await finche(() => pieno() === 24, 4000) && b.title === "24% usato" && letture() === lette + 1, "dopo una risposta si muove da sola; tre risposte di fila, una lettura", `${pieno()} ${letture() - lette}`);
      const quantoManca = () => {
        const minuti = Math.ceil((alle(0, 0, 1) - Date.now()) / 60000);
        return new Intl.RelativeTimeFormat("it-IT").format(minuti < 60 ? minuti : Math.round(minuti / 60), minuti < 60 ? "minute" : "hour");
      };
      const tra = [quantoManca()]; // prima e dopo averlo aperto: nell'ultima ora del giorno puo' scattare un minuto nel mezzo
      b.click();
      await pausa(80);
      tra.push(quantoManca());
      const t = riquadro()?.textContent || "";
      ver(tra.some((x) => JSON.stringify(righe()) === JSON.stringify([`Oggi | 24% | Riparte a mezzanotte | ${x}`, `Foto di oggi | 15% | Riparte a mezzanotte | ${x}`])) && t.includes("Piano Gratis"),
        "riquadro di Gratis: oggi e le foto, in percentuale, quando ripartono e tra quanto", righe().join(" // "));
      ver(!/messagg|settimana|ultime ore|\d di \d/i.test(t) && riquadro().querySelectorAll(".uso-orbita").length === 2, "mai quanti messaggi; un'orbita per ogni limite", t);
      ver(b.getAttribute("aria-expanded") === "true" && riquadro().contains(document.activeElement), "il riquadro prende la tastiera");
      const q = riquadro().getBoundingClientRect(), piede = b.parentElement.getBoundingClientRect();
      ver(q.bottom <= piede.top && q.left >= 0 && q.top >= 0 && q.right <= innerWidth, "sta sopra l'orbita, dentro lo schermo", `${q.top} ${q.bottom} ${piede.top}`);
      S.uso = gratis(46);
      JackUso.presto(0);
      ver(await finche(() => riquadro()?.textContent.includes("92%"), 4000) && b.dataset.uso === "rosso", "aperto si aggiorna; vicino al limite diventa rossa", riquadro()?.textContent);
      b.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
      b.click();
      await pausa(30);
      ver(!riquadro() && b.getAttribute("aria-expanded") === "false", "un altro tocco lo chiude");
      b.click();
      btnUtente.click();
      ver(!riquadro() && !!document.querySelector("#menu-contestuale.menu-utente"), "col riquadro aperto, il nome apre subito il suo menu");
      b.click();
      ver(!!riquadro() && !document.querySelector("#menu-contestuale.menu-utente"), "e viceversa: uno alla volta");
      riquadro().dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
      ver(!riquadro() && document.activeElement === b, "Esc lo chiude e torna sull'orbita", document.activeElement?.id);

      // Il colore: quello scelto in Aspetto (dell'app o, se e' cambiato solo quello, dei messaggi), arancione dal 75%, rosso dal 90%.
      const aspetto = caricaAspetto(), viola = COLORI_APP.find(([id]) => id === "viola"), chiaro = { ...PREDEFINITI, tema: "chiaro" };
      const metti = (a) => { applicaAspetto(a); document.documentElement.dataset.animazioni = "off"; }; // qui le animazioni non avanzano: si guarda il colore d'arrivo
      const passa = async (n) => { S.uso = gratis(n, 100); JackUso.presto(0); await finche(() => pieno() === n, 4000); return b.dataset.uso; };
      await passa(74);
      metti({ ...chiaro, app: "viola" });
      ver(await finche(() => pianeta() === vero(viola[2]), 2000), "il colore dell'app scelto da te", `${pianeta()} ${viola[2]}`);
      metti(chiaro);
      ver(await finche(() => pianeta() === vero(COLORI_APP.find(([id]) => id === PREDEFINITI.app)[2]), 2000), "senza scelte, quello di Jack", pianeta());
      metti({ ...chiaro, messaggi: "viola" });
      ver(await finche(() => pianeta() === vero(viola[2]), 2000), "cambiato solo il colore dei messaggi: segue quello", pianeta());
      const passi = [];
      for (const n of [74, 75, 89, 90, 100]) passi.push(await passa(n));
      ver(passi.join() === ",arancio,arancio,rosso,rosso", "arancione dal 75%, rosso dal 90%", passi.join());
      const rosso = vero(getComputedStyle(document.documentElement).getPropertyValue("--pericolo"));
      const scheda = JackUso.scheda({ nome: "Foto di oggi", quota: 0.94 });
      document.body.append(scheda);
      ver(await finche(() => pianeta() === rosso, 2000) && tinta(scheda.querySelector(".uso-pianeta")) === rosso && scheda.textContent.includes("94%"), "rossa davvero, anche in Impostazioni", `${pianeta()} ${tinta(scheda.querySelector(".uso-pianeta"))}`);
      scheda.remove();
      applicaAspetto(aspetto);

      // Quando riparte: il momento, tra quanto, e l'orbita che allora torna indietro da sola.
      const nome = (c, tipo) => { const v = JackUso.limiti({ piano: "plus", crediti: { conta_ore: true, conta_settimana: true, ore_batteria: 6, regola: { batteria: 300, settimana: 1500 }, batteria_rimasti: 300, settimana_rimasti: 1500, ...c } }).find((x) => x.tipo === tipo); return [v.quando, v.nota].filter(Boolean).join(" · "); };
      ver(nome({ batteria_piena_ts: 0 }, "ore") === "Dopo l'uso si ricarica da solo in 6 ore" && nome({ batteria_piena_ts: alle(1, 5, 1) / 1000 }, "ore") === "Torna a zero domani alle 01:05", "le ultime ore: mai toccate, o quando tornano a zero", nome({ batteria_piena_ts: alle(1, 5, 1) / 1000 }, "ore"));
      const fra3 = new Date(alle(12, 0, 3)).toLocaleDateString("it-IT", { weekday: "long" }), finisce = (ts) => nome({ settimana_finisce_ts: ts / 1000 }, "settimana");
      ver(finisce(0) === "Riparte lunedì" && finisce(alle(23, 59)).endsWith("A questo ritmo finisce oggi.") && finisce(alle(9, 0, 1)).endsWith("finisce domani.")
        && finisce(alle(12, 0, 3)).endsWith(`finisce ${fra3}.`) && nome({ settimana_basta: true }, "settimana") === "Riparte lunedì · A questo ritmo arrivi tranquillo a lunedì.",
        "a questo ritmo: oggi, domani, il giorno o fino a lunedi'", finisce(alle(12, 0, 3)));
      ver(JackUso.lunedi({ settimana_riparte: iso(alle(0, 0, 3)) }).tra === "tra 3 giorni" && JackUso.mezzanotte({ giorno_riparte: iso(alle(18, 0, 1)) }).quando === "Torna a zero domani alle 18:00",
        "tra quanto; e chi vive in un altro fuso legge la sua ora", JackUso.mezzanotte({ giorno_riparte: iso(alle(18, 0, 1)) }).quando);
      const aspetta = window.setTimeout, sveglie = [];
      window.setTimeout = (f, ms, ...x) => { if (ms > 3600000) sveglie.push([f, ms]); return aspetta(f, ms, ...x); };
      S.uso = gratis(98, 100, Date.now() + 7200000);
      JackUso.presto(0);
      await finche(() => pieno() === 98, 4000);
      window.setTimeout = aspetta;
      const [suona, quando] = sveglie.at(-1) || [];
      S.uso = gratis(0, 100);
      suona?.();
      ver(sveglie.length === 1 && quando > 7200000 - 5000 && quando < 7200000 + 25000 && await finche(() => pieno() === 0, 4000), "quando il limite riparte l'orbita torna a zero da sola", `${sveglie.length} ${quando} ${pieno()}`);

      const riparte = new Date(Date.now() + 70 * 60000), domani = riparte.getDate() === new Date().getDate() ? "" : "domani ";
      const ora = `${String(riparte.getHours()).padStart(2, "0")}:${String(riparte.getMinutes()).padStart(2, "0")}`;
      S.uso = { piano: "plus", media: media("plus", 100, 100), crediti: { senza_limiti: false, conta_ore: true, conta_settimana: true, ore_batteria: 6, batteria_piena_ts: riparte / 1000,
        giorno_riparte: iso(alle(0, 0, 1)), settimana_riparte: iso(alle(0, 0, 4)), regola: { batteria: 300, settimana: 1500 }, batteria_rimasti: 225, settimana_rimasti: 900, settimana_basta: true } };
      b.click();
      await finche(() => riquadro()?.textContent.includes("Piano Plus"), 4000);
      const p = righe();
      ver(p.length === 3 && p[0] === "Questa settimana | 40% | Riparte lunedì | tra 4 giorni" && p[1].startsWith(`Ultime ore | 25% | Torna a zero ${domani}alle ${ora} | tra 1 or`) && p[2].startsWith("Foto di oggi | 100% | Riparte a mezzanotte | ") && riquadro().querySelectorAll(".uso-orbita").length === 3,
        "da Plus in su: tre orbite, settimana, ultime ore e foto", p.join(" // "));
      ver(pieno() === 40 && b.dataset.uso === "", "l'orbita segna il limite piu' vicino; le foto finite non la muovono", pieno());
      const vera = window.apriImpostazioni;
      let sezione = "";
      window.apriImpostazioni = (s) => { sezione = s; };
      riquadro().querySelector(".uso-vai").click();
      window.apriImpostazioni = vera;
      ver(sezione === "abbonamento" && !riquadro(), "«Vedi il tuo piano» apre Impostazioni › Piano", sezione);
      S.uso = { piano: "max", media: { senza_limiti: true, foto: {} }, crediti: { senza_limiti: true } };
      b.click();
      await finche(() => riquadro()?.textContent.includes("Hai tutto compreso"), 4000);
      ver(riquadro()?.textContent.includes("Amministratore") && !riquadro().querySelector(".uso-orbita") && pieno() === 0, "chi non ha limiti: nessuna percentuale", riquadro()?.textContent);
      S.online = false;
      JackUso.presto(0);
      await pausa(120);
      ver(riquadro()?.textContent.includes("Hai tutto compreso"), "senza rete resta quello che si sapeva", riquadro()?.textContent);
      chiudiMenu();
      S.online = true;
      S.uso = null;
    });

    await scenario("il limite finito", async () => {
      const scheda = () => document.querySelector(".barra-inferiore .limite");
      const attesa = () => document.querySelector("#messaggi .riga-attesa");
      const visibile = (el, classe) => !!el?.querySelector(classe)?.checkVisibility();
      const scrivi = (t) => { inputEl.value = t; inputEl.dispatchEvent(new Event("input", { bubbles: true })); };
      const mezzanotte = new Date(); mezzanotte.setHours(24, 0, 0, 0);
      const uso = (usati) => ({ piano: "gratis", crediti: { senza_limiti: false, conta_ore: false, conta_settimana: false, giorno_riparte: mezzanotte.toISOString(),
        regola: { batteria: 300, settimana: 350, giorno: 50 }, batteria_rimasti: 250, settimana_rimasti: 300, giorno_rimasti: 50 - usati,
        fermo: usati < 50 ? null : { quale: "giorno", riparte_ts: mezzanotte / 1000 } } });
      await apriConversazione("D");
      await finche(libero);
      const prima = S.chat.D.length;
      S.uso = uso(50);
      JackUso.presto(0);
      ver(await finche(scheda, 4000) && scheda().textContent.startsWith("Hai finito l'uso di oggiRiparte a mezzanotte") && visibile(scheda(), ".limite-piani") && !visibile(scheda(), ".limite-aspetta"),
        "limite finito: una scheda sopra la casella dice quando riparte, e fa vedere i piani", scheda()?.textContent);
      scrivi("e domani?");
      ver(visibile(scheda(), ".limite-aspetta") && !visibile(scheda(), ".limite-piani"), "con qualcosa di scritto: «Rispondimi appena riparte»", scheda()?.textContent);
      let aspetta = "";
      S.chatHandler = (corpo, signal) => {
        aspetta = corpo.get("aspetta");
        const attende = { perche: aspetta, ts: mezzanotte / 1000 };
        S.chat.D.push({ ...S.msg("user", corpo.get("message")), extra: { attesa: attende } });
        return S.sse([{ t: "conv", d: "D" }], { status: 200, corpo: { in_attesa: attende, conversation_id: "D" } }, signal);
      };
      scheda().querySelector(".limite-aspetta").click();
      ver(await finche(attesa, 6000) && aspetta === "limite" && attesa().textContent === "Ti rispondo appena riparteRiparte a mezzanotteAnnulla" && inputEl.value === "" && !scheda().checkVisibility(),
        "il messaggio resta in chat e aspetta; con la casella vuota la scheda si fa da parte", `${aspetta} ${attesa()?.textContent} ${inputEl.value}`);
      attesa().querySelector("button").click();
      ver(await finche(() => !attesa() && inputEl.value === "e domani?", 6000) && S.chat.D.length === prima, "«Annulla»: il messaggio torna nella casella", `${inputEl.value} ${righe().join(" | ")}`);
      scrivi("");
      S.uso = uso(3);
      JackUso.presto(0);
      ver(await finche(() => !scheda(), 4000), "ripartito il limite la scheda se ne va");
      S.uso = null;
    });

    await scenario("come parla Jack", async () => {
      const segnoDiRiga = (div) => div.querySelector(".testo-msg .segno")?.className || "";
      await apriConversazione("D");
      await finche(libero);
      const lavoro = aggiungiMessaggio("assistant", "⏸ **Lavoro in pausa: Preventivo**\n\nRiprendo da solo lunedì."), compito = aggiungiMessaggio("user", "⏰ Leggimi le notizie");
      ver(segnoDiRiga(lavoro) === "segno segno-jack" && segnoDiRiga(compito) === "segno segno-sveglia" && !/[⏸⏰]/.test(lavoro.textContent + compito.textContent),
        "lavori e compiti: il segno dell'app al posto dell'emoji", `${segnoDiRiga(lavoro)} ${segnoDiRiga(compito)}`);
      const fallita = aggiungiMessaggio("assistant", "_Non sono riuscito a rispondere: il servizio non ha risposto in tempo._");
      ver(!!fallita.querySelector(".scheda-jack .segno-attento") && fallita.textContent.includes("Il servizio non ha risposto in tempo"), "risposta non riuscita: una scheda, col motivo", fallita.textContent);
      [lavoro, compito, fallita].forEach((x) => x.parentElement.remove());
      // Stretti come su un telefono: l'avviso lungo resta in riga con la casella, e col tasto «Riprova» la chat aperta arriva lo stesso in fondo.
      const stretti = [document.querySelector(".barra-inferiore"), messaggiEl];
      stretti.forEach((x) => { x.style.width = "390px"; });
      avviso("Il messaggio non è arrivato a Jack: è di nuovo nella casella, rimandalo.", 60000);
      // offsetWidth, non il rettangolo a schermo: mentre entra, l'avviso e' un po' rimpicciolito e sembrerebbe piu' stretto.
      const largo = document.getElementById("avviso").offsetWidth, casella = document.getElementById("form-invio").offsetWidth;
      ver(largo > 300 && largo <= casella, "un avviso lungo sta in riga con la casella, mai da bordo a bordo", `avviso ${largo}, casella ${casella}`);
      togliAvviso();
      S.chat.D.push(...Array.from({ length: 12 }, (_, i) => S.msg(i % 2 ? "assistant" : "user", "Una riga lunga abbastanza da riempire lo schermo di un telefono. ".repeat(3))),
        S.msg("user", "e la porta?"), S.msg("assistant", "_Non sono riuscito a rispondere: il servizio non ha risposto in tempo. Riprova tra un minuto._"));
      await apriConversazione("C");
      await apriConversazione("D");
      await finche(() => messaggiEl.querySelector(".scheda-jack .btn-rigenera"), 6000);
      await pausa(400);
      const manca = messaggiEl.scrollHeight - messaggiEl.scrollTop - messaggiEl.clientHeight;
      ver(messaggiEl.scrollTop > 100 && manca <= 2, "una chat che finisce con una risposta non riuscita si apre proprio in fondo", `mancano ${manca} px`);
      S.chat.D.splice(-14);
      stretti.forEach((x) => { x.style.width = ""; });
      const finestra = () => document.querySelector("dialog.finestra-app[open]");
      let risposta = chiediConferma({ titolo: "Eliminare questa chat?", testo: "Non si può recuperare.", ok: "Elimina", pericolo: true });
      ver(!!finestra() && finestra().textContent.includes("Eliminare questa chat?"), "«sei sicuro?» e' una finestra di Jack, non del sistema");
      [...finestra().querySelectorAll("button")].find((b) => b.textContent === "Elimina").click();
      ver((await risposta) === true && !finestra(), "«Elimina»: si'");
      risposta = chiediConferma({ titolo: "Eliminare questa chat?", ok: "Elimina" });
      finestra().querySelector(".btn-annulla").click();
      ver((await risposta) === false, "«Annulla»: no");
    });
  }

  // La pagina si apre gia' senza rete, con l'elenco e l'ultima chat salvati sul dispositivo.
  async function avvioConCopia() {
    const pronto = await finche(() => typeof conversazioni !== "undefined" && conversazioni.length === 5 && messaggiEl.querySelectorAll(".riga").length === 2, 8000);
    await pausa(600);
    ver(pronto && conversazioneAttivaId === "A" && !caricamento() && righe().join(" | ") === "U:ciao A | J:risposta A",
      "avvio senza rete: l'ultima chat resta a schermo (dalla copia sul dispositivo)", righe().join(" | "));
    ver(menu().includes("Chat B") && menu().includes("Chat A"), "avvio senza rete: nel menu ci sono le chat salvate");
    await apriConversazione("B");
    const c = caricamento();
    ver(!!c && c.classList.contains("non-riuscito") && c.querySelector("button")?.textContent === "Riprova", "chat non salvata: «Riprova», non «Caricamento…» per sempre");
    S.online = true;
    c?.querySelector("button")?.click();
    await finche(() => messaggiEl.querySelectorAll(".riga").length === 4, 8000);
    ver(conversazioneAttivaId === "B" && !caricamento() && righe().length === 4, "tornata la rete, «Riprova» apre la chat", righe().join(" | "));
  }

  // La pagina si apre senza rete e senza niente di salvato.
  async function avvioSenzaCopia() {
    const detto = await finche(() => typeof conversazioni !== "undefined" && testoAvviso() === SENZA_RETE, 8000);
    ver(detto, "avvio senza rete e senza copia: lo dice", testoAvviso());
    ver(!caricamento() && righe().length === 0 && conversazioneAttivaId === null && !inviandoOra,
      "avvio senza rete e senza copia: niente «Caricamento…» per sempre", righe().join(" | "));
    S.online = true;
    S.chatHandler = S.rispondi("eccomi");
    await inviaMessaggio("ci sei?", []);
    ver(righe().join(" | ") === "U:ci sei? | J:eccomi" && !inviandoOra && conversazioneAttivaId === "N1", "tornata la rete si scrive subito", righe().join(" | "));
  }

  // /chat?testo=...: il testo finisce nella casella e basta.
  async function parametro() {
    const pronto = await finche(() => typeof conversazioni !== "undefined" && conversazioni.length === 5 && conversazioneAttivaId === "A", 8000);
    await pausa(600);
    ver(pronto && inputEl.value.length === 500 && /^a+$/.test(inputEl.value), "?testo=: finisce nella casella, al massimo 500 caratteri", String(inputEl.value.length));
    ver(!S.richieste.some((x) => x.startsWith("POST /api/chat")) && righe().length === 2 && !inviandoOra, "?testo=: non viene mandato da solo");
    ver(!location.search.includes("testo="), "?testo=: sparisce dall'indirizzo", location.search);
  }

  // Il movimento della chat (22/12/2026, static/moto.js): dal pensiero alla risposta e' sempre la stessa riga, i passaggi
  // hanno il loro tempo, a schermo non passa mai un simbolo di formattazione a meta', la chat nuova non aspetta il server.
  // Una risposta a pezzi coi suoi tempi: [[millesimi da aspettare, evento], ...], poi la fine.
  const flusso = (pezzi, risposta) => (corpo, signal) => {
    const conv = corpo.get("conversation_id") || ("N" + (++S.nuove));
    const tronca = corpo.get("tronca_da");
    const riga = (e) => new TextEncoder().encode("data:" + JSON.stringify(e) + "\n\n");
    let fermata = false;
    const body = new ReadableStream({
      async start(c) {
        signal?.addEventListener("abort", () => { if (!fermata) { fermata = true; try { c.error(new DOMException("aborted", "AbortError")); } catch { /* gia' chiuso */ } } });
        c.enqueue(riga({ t: "conv", d: conv }));
        for (const [ms, e] of pezzi) { await pausa(ms); if (fermata) return; c.enqueue(riga(e)); }
        if (fermata) return;
        S.chat[conv] = S.chat[conv] || [];
        if (tronca !== null) S.chat[conv] = S.chat[conv].slice(0, Number(tronca));
        S.chat[conv].push(S.msg("user", corpo.get("message")), S.msg("assistant", risposta));
        c.enqueue(riga({ t: "fine", d: { status: 200, corpo: { reply: risposta, conversation_id: conv } } }));
        fermata = true;
        c.close();
      },
    });
    return new Response(body, { status: 200, headers: { "Content-Type": "text/event-stream" } });
  };
  const aPezzi = (testo, quanto = 7, ogni = 30) => testo.match(new RegExp(`[\\s\\S]{1,${quanto}}`, "g")).map((d) => [ogni, { t: "testo", d }]);

  async function movimento() {
    await finche(() => typeof conversazioni !== "undefined" && conversazioneAttivaId === "A" && righe().length === 2);
    window.saltaNovita?.();
    const testo = "## Quanto serve\n\nEcco **le dosi** per *quattro* persone:\n\n- uova fresche\n- pecorino\n\n| Cosa | Quanto |\n|---|---|\n| Uova | 4 |\n| Pecorino | 100 g |\n\n"
      + "```python\nfor x in range(3):\n    print(x)\n```\n\nTutto qui.";
    const ultima = (chi) => [...messaggiEl.querySelectorAll(`.riga.${chi}`)].pop();

    await scenario("pensiero e risposta", async () => {
      S.chatHandler = flusso([[60, { t: "stato", d: "Penso a come procedere…" }], [900, { t: "stato", d: "Cerco sul web: «dosi»…" }], [1300, { t: "testo", d: "" }], ...aPezzi(testo)], testo);
      const sporchi = new Set();
      let riga = null;
      const occhio = new MutationObserver(() => {
        const t = riga?.querySelector(".testo-msg")?.textContent || "";
        for (const segno of ["**", "|", "```", "## ", "---"]) if (t.includes(segno)) sporchi.add(segno);
      });
      occhio.observe(messaggiEl, { childList: true, subtree: true, characterData: true });
      const invio = inviaMessaggio("le dosi?", []);
      await finche(() => ultima("jack")?.querySelector(".ragiona.vivo"));
      riga = ultima("jack");
      await finche(() => riga.querySelector(".ragiona-frase")?.textContent === "Penso a come procedere", 3000);
      ver(riga.querySelector(".ragiona-frase").textContent === "Penso a come procedere" && !riga.querySelector(".ragiona-elenco li"),
        "mentre pensa si legge cosa sta facendo", riga.textContent);
      await finche(() => riga.querySelector(".ragiona-elenco li"), 3000);
      const primo = riga.querySelector(".ragiona-elenco li");
      ver(primo?.querySelector(".ragiona-cosa").textContent === "Penso a come procedere" && /^\d,\d s$/.test(primo.querySelector(".ragiona-quanto")?.textContent || "")
        && riga.querySelector(".ragiona-frase").textContent === "Cerco sul web: «dosi»", "il passaggio finito sale nell'elenco col suo tempo", riga.textContent);
      await finche(() => /^\d+ s$/.test(riga.querySelector(".ragiona-tempo")?.textContent || ""), 3000);
      ver(/^[1-9] s$/.test(riga.querySelector(".ragiona-tempo")?.textContent || ""), "e i secondi scorrono", riga.textContent);
      await invio;
      occhio.disconnect();
      ver(ultima("jack") === riga && riga.isConnected, "dal pensiero alla risposta e' sempre la stessa riga: niente si toglie e si rimette");
      ver(!sporchi.size, "mentre arriva non si vede mai un simbolo di formattazione a meta'", [...sporchi].join(" "));
      ver(riga.querySelector(".ragiona-frase")?.textContent === "2 passaggi" && /^\d s$/.test(riga.querySelector(".ragiona-conta")?.textContent || "") && riga.querySelectorAll(".ragiona-rotta i").length === 2,
        "sopra la risposta resta la rotta: quanti passaggi e in quanto tempo", riga.querySelector(".ragiona")?.textContent);
      const attesa = document.createElement("div");
      attesa.append(window.renderizzaMarkdown(testo));
      const piatto = (x) => x.textContent.replace(/\s+/g, " ").trim();
      ver(piatto(riga.querySelector(".testo-msg")) === piatto(attesa) && riga.querySelectorAll("tr").length === 3 && riga.querySelectorAll("li:not(.ragiona-elenco li)").length === 2,
        "il testo scritto a pezzi e' uguale a quello intero", piatto(riga.querySelector(".testo-msg")).slice(0, 200));
      ver(riga.querySelector('.azioni-risposta:not(.in-attesa) [aria-label="Copia"]') && !riga.querySelector(".in-attesa, .in-streaming"), "i pulsanti hanno preso il posto dell'atomo");
      await finche(() => !riga.querySelector(".par"), 6000);
      ver(!riga.querySelector(".par"), "finito di affiorare, le parole tornano testo normale");
      riga.querySelector(".ragiona-testa").click();
      ver(riga.querySelector(".ragiona").classList.contains("aperto") && riga.querySelectorAll(".ragiona:not(.sfuma) .ragiona-elenco li").length === 2 && !riga.querySelector(".ragiona-piega").inert,
        "un tocco riapre i passaggi", `${riga.querySelectorAll(".ragiona-elenco li").length} passi, chiusa ${riga.querySelector(".ragiona-piega").inert}: ${riga.querySelector(".ragiona-piega").innerText}`);
      riga.querySelector(".ragiona-testa").click();
    });

    // Finisce con un blocco, senza niente dopo: il quiz restava per sempre «Preparo il quiz», il codice senza «Copia».
    await scenario("risposta che finisce con un blocco", async () => {
      const prova = async (testo) => {
        S.chatHandler = flusso(aPezzi(testo, 9, 20), testo);
        await inviaMessaggio("ancora", []);
        return ultima("jack");
      };
      let r = await prova("Ecco il codice:\n\n```python\nprint(1)\nprint(2)\n```");
      ver(!!r.querySelector(".btn-copia-codice") && r.querySelector("pre")?.textContent.trim() === "print(1)\nprint(2)" && !r.querySelector(".in-arrivo"),
        "risposta che finisce col codice: c'e' «Copia»", r.querySelector(".testo-msg")?.innerHTML.slice(0, 200));
      r = await prova("Tre domande.\n\n```quiz\n# Capitali\n? La capitale dell'Australia?\n- Sydney\n- Canberra *\n> Un compromesso.\n```");
      ver(!!r.querySelector(".qz-carta") && !r.textContent.includes("Preparo"), "che finisce con un quiz: il quiz si apre", r.querySelector(".testo-msg")?.innerHTML.slice(0, 200));
      r = await prova("Prima dimmi.\n\n```scelta\nChe tono?\n- Formale\n- Cordiale\n```");
      ver(r.querySelectorAll(".jk-opzione").length === 2 && !r.textContent.includes("Preparo"), "che finisce con una scelta: si puo' scegliere", r.querySelector(".testo-msg")?.innerHTML.slice(0, 200));
      r = await prova("Ecco:\n\n| A | B |\n|---|---|\n| 1 | 2 |");
      ver(r.querySelectorAll("tr").length === 2 && !r.querySelector(".testo-msg").textContent.includes("|"), "che finisce con una tabella: intera", r.querySelector(".testo-msg")?.innerHTML.slice(0, 200));
    });

    await scenario("rigenera", async () => {
      S.chatHandler = flusso([[80, { t: "stato", d: "Penso a come procedere…" }], [300, { t: "testo", d: "" }], ...aPezzi("un'altra versione")], "un'altra versione");
      const domanda = ultima("utente");
      const quante = righe().length;
      let sparita = false;
      const occhio = new MutationObserver(() => { if (!domanda.isConnected) sparita = true; });
      occhio.observe(messaggiEl, { childList: true });
      ultima("jack").querySelector(".btn-rigenera").click();
      await finche(() => libero() && righe().at(-1) === "J:un'altra versione", 9000);
      occhio.disconnect();
      ver(ultima("utente") === domanda && !sparita && righe().length === quante && righe().at(-1) === "J:un'altra versione",
        "Rigenera: la domanda resta dov'e', cambia solo la risposta", righe().join(" | "));
    });

    await scenario("stop", async () => {
      S.suFerma = () => { S.chat.A.push(S.msg("user", "racconta"), S.msg("assistant", "C'era una volta un re che" + "\n\n_(risposta interrotta)_")); };
      S.chatHandler = flusso([[50, { t: "testo", d: "C'era una volta un re che " }], [9000, { t: "testo", d: "mai arrivato" }]], "mai");
      const invio = inviaMessaggio("racconta", []);
      await finche(() => ultima("jack")?.querySelector(".testo-msg")?.textContent.includes("un re che"), 4000);
      const riga = ultima("jack");
      let vuota = false;
      const occhio = new MutationObserver(() => { if (!riga.isConnected || !riga.textContent.includes("un re che")) vuota = true; });
      occhio.observe(messaggiEl, { childList: true, subtree: true, characterData: true });
      fermaRisposta();
      await invio;
      occhio.disconnect();
      ver(!vuota && ultima("jack") === riga && !!riga.querySelector(".btn-riprendi") && !riga.textContent.includes("risposta interrotta"),
        "Stop: quello che era scritto resta a schermo, con «Riprendi»", `${vuota} ${riga.isConnected} ${ultima("jack") === riga} ${!!riga.querySelector(".btn-riprendi")} ${righe().slice(-2).join(" | ")}`);
    });

    await scenario("stop prima che Jack scriva", async () => {
      // Il server dice «fermato» e, un attimo dopo, nella risposta che era in corso arriva la fine, che dice dov'e' il messaggio.
      for (const [salvato, chiesto] of [[true, "scrivi a Verdolini che arrivo"], [false, "apri il calendario"]]) {
        let fine;
        S.chatHandler = (corpo, signal) => S.sse([{ t: "conv", d: "A" }, { t: "stato", d: "Apro WhatsApp" }],
          { status: 409, corpo: { error: "Risposta fermata.", fermato: true, salvato, conversation_id: "A" } }, signal, new Promise((ok) => (fine = ok)));
        S.suFerma = () => {
          if (salvato) S.chat.A.push(S.msg("user", chiesto), S.msg("assistant", "_(risposta interrotta)_"));
          setTimeout(fine, 250);
        };
        const invio = inviaMessaggio(chiesto, []);
        await finche(() => inviandoOra && fermaRisposta && ultima("jack")?.querySelector(".ragiona.vivo"), 4000);
        fermaRisposta();
        await invio;
        const inChat = [...messaggiEl.querySelectorAll(".riga.utente")].filter((r) => testoRiga(r) === chiesto).length;
        ver(inChat === (salvato ? 1 : 0) && inputEl.value === (salvato ? "" : chiesto) && !inviandoOra,
          salvato ? "Stop con Jack gia' al lavoro: il messaggio sta nella chat, e non anche nella casella" : "Stop prima di cominciare: il messaggio torna nella casella, e basta", `${inChat} «${inputEl.value}» ${righe().slice(-2).join(" | ")}`);
        inputEl.value = "";
      }
      S.chatHandler = (corpo, signal) => S.sse([{ t: "conv", d: "A" }, { t: "stato", d: "Apro WhatsApp" }], null, signal, new Promise(() => {}));
      S.suFerma = null;
      const invio = inviaMessaggio("e la fine non arriva", []), da = Date.now();
      await finche(() => inviandoOra && fermaRisposta && ultima("jack")?.querySelector(".ragiona.vivo"), 4000);
      fermaRisposta();
      await invio;
      ver(!inviandoOra && inputEl.value === "e la fine non arriva", "Stop, e la fine non arriva mai: ci si ferma lo stesso", `${Date.now() - da} «${inputEl.value}»`);
      inputEl.value = "";
      // Il messaggio non e' ancora arrivato al server (gli allegati salgono): lo Stop lo ferma subito, se no partirebbe dopo.
      let parte;
      S.chatHandler = async (corpo, signal) => {
        await new Promise((ok, no) => { parte = ok; signal.addEventListener("abort", () => no(new DOMException("aborted", "AbortError"))); });
        return S.rispondi("partito lo stesso")(corpo, signal);
      };
      const terzo = inviaMessaggio("con una foto grande", []);
      await finche(() => inviandoOra && fermaRisposta && parte, 4000);
      setTimeout(parte, 700);
      fermaRisposta();
      await terzo;
      ver(!inviandoOra && inputEl.value === "con una foto grande" && !messaggiEl.textContent.includes("partito lo stesso"), "Stop prima che il messaggio parta: non parte piu'", `«${inputEl.value}» ${righe().slice(-2).join(" | ")}`);
      inputEl.value = "";
    });

    await scenario("chat nuova", async () => {
      let crea;
      S.attese["/api/conversations"] = new Promise((ok) => (crea = ok));
      nuovaConversazione();
      await pausa(400);
      ver(document.body.classList.contains("chat-vuota") && righe().length === 0 && conversazioneAttivaId === null, "chat nuova: si vede subito, il server la crea intanto", righe().join(" | "));
      S.chatHandler = flusso([[50, { t: "testo", d: "eccomi" }]], "eccomi");
      const prima = S.richieste.filter((x) => x === "POST /api/chat").length;
      const invio = inviaMessaggio("primo messaggio", []);
      await pausa(300);
      ver(righe()[0] === "U:primo messaggio" && S.richieste.filter((x) => x === "POST /api/chat").length === prima, "scrivi prima che sia pronta: il messaggio e' gia' a schermo e la aspetta", righe().join(" | "));
      crea();
      delete S.attese["/api/conversations"];
      await invio;
      const nate = S.richieste.filter((x) => x === "POST /api/conversations").length;
      ver(righe().join(" | ") === "U:primo messaggio | J:eccomi" && /^N\d+$/.test(conversazioneAttivaId) && S.chat[conversazioneAttivaId]?.length === 2 && nate === 1,
        "e finisce in quella chat, una sola", `${righe().join(" | ")} ${conversazioneAttivaId} ${nate}`);
    });

    await scenario("da una chat all'altra in fretta", async () => {
      window.svuotaCacheJack();
      const giri = ["B", "D", "C", "A", "B"].map((id) => apriConversazione(id));
      await Promise.all(giri);
      await finche(() => !document.documentElement.classList.contains("cambia-chat"), 8000);
      ver(conversazioneAttivaId === "B" && righe().join(" | ") === "U:domanda B | J:risposta B | U:seconda B | J:seconda risposta B"
        && !messaggiEl.classList.contains("in-arrivo") && !document.documentElement.classList.contains("cambia-chat") && !caricamento(),
        "cinque chat toccate di fila: resta l'ultima, intera", `${conversazioneAttivaId} ${righe().join(" | ")} ${messaggiEl.className} ${document.documentElement.className}`);
      ver([...messaggiEl.querySelectorAll(".riga")].every((r) => r.classList.contains("ferma")), "i messaggi di una chat che si apre non rientrano uno per uno");
      ver(["A", "B", "C", "D"].every((id) => conversazioni.some((c) => c.id === id)) && !S.richieste.some((x) => x.startsWith("DELETE /api/conversations/")),
        "e nessuna sparisce dal menu (quella che stava arrivando sembrava vuota)", conversazioni.map((c) => c.id) + " " + S.richieste.filter((x) => x.startsWith("DELETE")));
    });

    await scenario("chat col PIN", async () => {
      window.svuotaCacheJack();
      S.chiuse = { C: true };
      await apriConversazione("D");
      await apriConversazione("C"); // il PIN non viene messo
      await finche(() => righe().length === 2 && !messaggiEl.classList.contains("in-arrivo"), 4000);
      ver(conversazioneAttivaId === "D" && righe().join(" | ") === "U:domanda D | J:risposta D" && !caricamento(),
        "PIN non messo: si torna alla chat di prima (restava «Caricamento…» per sempre)", `${conversazioneAttivaId} ${righe().join(" | ")} ${!!caricamento()}`);
      S.chiuse = {};
    });

    await scenario("chat | code", async () => {
      const scelta = document.getElementById("cambia-app");
      Passaggio.voci(true, false);
      ver(!scelta.hidden && scelta.querySelector("a.attiva")?.getAttribute("href") === "/chat" && scelta.style.getPropertyValue("--quante") === "2" && scelta.style.getPropertyValue("--quale") === "0",
        "il selettore Chat | Code segna la pagina giusta", scelta.style.cssText);
      Passaggio.voci(false, false);
      ver(scelta.hidden, "e non si vede se non c'e' da scegliere");
    });
  }

  try {
    if (window.PROVA === "avvio-con-copia") await avvioConCopia();
    else if (window.PROVA === "movimento") await movimento();
    else if (window.PROVA === "avvio-senza-copia") await avvioSenzaCopia();
    else if (window.PROVA === "parametro") await parametro();
    else await tutto();
  } catch (e) {
    esiti.push("FAIL eccezione generale: " + String(e && (e.stack || e.message || e)).split("\n").slice(0, 3).join(" "));
  }
  const pre = document.createElement("pre");
  pre.id = "esito-prove";
  pre.textContent = [...esiti, ...window.__errori.map((e) => "ERRORE-PAGINA " + e), "FINE-PROVE"].join("\n");
  document.body.appendChild(pre);
})();
'''

MIEI = ("chat-base.js", "moto.js", "chat-menu.js", "chat-messaggi.js", "chat-invio.js", "passaggio.js", "chat-avvio.js", "uso.js", "sistema.js", "limite.js")
# (nome della prova, coda dell'indirizzo, quanti controlli almeno ci si aspetta)
PROVE = [("tutto", "", 88), ("avvio-con-copia", "", 4), ("avvio-senza-copia", "", 3), ("movimento", "", 25), ("parametro", "&testo=" + "a" * 550, 3)]


def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if pathlib.Path(scelto).exists() else None
    candidati = []
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            candidati += [pathlib.Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe",
                          pathlib.Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"]
    candidati += [pathlib.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                  pathlib.Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for c in candidati:
        if c.exists():
            return str(c)
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"):
        trovato = shutil.which(nome)
        if trovato:
            return trovato
    return None


def prepara(cartella):
    """La pagina vera, con i file presi dalla cartella static/ del progetto e le due aggiunte della prova."""
    pagina = (RADICE / "static" / "chat.html").read_text(encoding="utf-8")
    statici = (RADICE / "static").as_uri() + "/"

    def dentro(m):
        # I file caricati subito finiscono DENTRO la pagina: aperta da file, il browser nasconde gli errori non gestiti
        # dei file esterni («Script error.»), e cosi' invece si vede in quale file e a quale riga succedono.
        nome, resto = m.group(1), m.group(2)
        file = RADICE / "static" / nome
        if "defer" in resto or "async" in resto or not file.is_file():
            return m.group(0)
        sorgente = file.read_text(encoding="utf-8")
        if "<!--" in sorgente:
            return m.group(0)
        return "<script>\n" + sorgente.replace("</script", "<\\/script") + "\n//# sourceURL=" + nome + "\n</script>"

    pagina = re.sub(r'<script src="/static/([^"?]+)"([^>]*)></script>', dentro, pagina)
    pagina = re.sub(r'(src|href)="/static/([^"]+)"', lambda m: f'{m.group(1)}="{statici}{m.group(2)}"', pagina)
    pagina = re.sub(r'<link rel="manifest"[^>]*>', "", pagina)
    pagina, messo = re.subn(r"<head[^>]*>", lambda m: m.group(0) + '\n<meta charset="utf-8" />\n<script src="finto_server.js"></script>', pagina, count=1)
    prima, corpo, dopo = pagina.rpartition("</body>")
    if not messo or not corpo:
        return False
    (cartella / "pagina.html").write_text(prima + '<script src="scenari.js"></script>\n</body>' + dopo, encoding="utf-8")
    (cartella / "finto_server.js").write_text(FINTO_SERVER, encoding="utf-8")
    (cartella / "scenari.js").write_text(SCENARI, encoding="utf-8")
    return True


def apri(browser, cartella, prova, coda):
    """Apre la pagina senza finestra, senza rete (nessun nome di sito si risolve) e con un profilo usa e getta."""
    comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking",
               "--disable-component-update", "--disable-default-apps", "--mute-audio", "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND",
               f"--user-data-dir={cartella / 'profilo'}", "--window-size=1280,900", "--virtual-time-budget=240000", "--dump-dom",
               (cartella / "pagina.html").as_uri() + "?prova=" + prova + coda]
    try:
        esito = subprocess.run(comando, capture_output=True, timeout=180)
    except (subprocess.TimeoutExpired, OSError) as e:
        return None, repr(e)[:200]
    return esito.stdout.decode("utf-8", "replace"), esito.stderr.decode("utf-8", "replace")[-300:]


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: la prova sulla pagina vera non e' stata fatta")
    sys.exit(0)
ver(all((RADICE / "static" / n).exists() for n in MIEI), "ci sono i file della chat")
cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-prova-chat-"))
try:
    ver(prepara(cartella), "pagina di prova preparata da static/chat.html")
    for prova, coda, almeno in PROVE:
        dom, errore = apri(browser, cartella, prova, coda)
        if dom is None or "<html" not in dom:
            # il browser c'e' ma qui non riesce a partire (niente schermo, permessi...): non e' un difetto di Jack
            print(f"SALTATA  {prova}: il browser non ha aperto la pagina ({errore.strip()[:160]})")
            continue
        trovato = re.search(r'<pre id="esito-prove">(.*?)</pre>', dom, re.S)
        if not trovato:
            ver(False, f"{prova}: la pagina ha finito le prove", "nessun esito nella pagina: un file della chat non si carica?")
            continue
        righe = html.unescape(trovato.group(1)).split("\n")
        buone = 0
        for riga in righe:
            if riga.startswith("OK   "):
                buone += 1
                ver(True, f"{prova}: {riga[5:]}")
            elif riga.startswith("FAIL "):
                ver(False, f"{prova}: {riga[5:]}")
            elif riga.startswith("ERRORE-PAGINA "):
                # errori non presi di un file della chat: sono difetti. Quelli degli altri file si segnalano soltanto.
                if any(n in riga for n in MIEI):
                    ver(False, f"{prova}: nessun errore non gestito nei file della chat", riga[14:300])
                else:
                    print(f"NOTA  {prova}: errore in un altro file della pagina: {riga[14:300]}")
        ver("FINE-PROVE" in righe and buone >= almeno, f"{prova}: prove arrivate in fondo ({buone} controlli)", f"attesi almeno {almeno}")
finally:
    shutil.rmtree(cartella, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
