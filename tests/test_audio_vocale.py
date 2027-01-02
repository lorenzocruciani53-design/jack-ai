"""Vocali e dettatura (22/12). Il vocale: si tiene premuto il microfono (o «Registra un vocale» nel menu +), lasciando
parte come audio allegato «Vocale 7s.weba»; a sinistra si annulla, in su si blocca; troppo corto non parte. Il server
manda la trascrizione alla pagina (evento «trascrizione»: il tasto sotto il vocale). La dettatura: bip e «Ti ascolto»
solo quando il microfono registra davvero, «Scrivo» e il bip di fine appena il microfono si chiude, il segnaposto
nella lingua di Jack, il Filo al posto delle 120 barre, una pausa di 2,5 s invece di 4. A voce la chat sotto non scorre
e «jack-risposta» parte una volta sola, appena arriva la fine.

Niente rete e nessun servizio vero: il server e il microfono sono finti. La parte sulla pagina vera usa Chrome o Edge
senza finestra (se non c'e' viene SALTATA e lo dice; per saltarla apposta: JACK_SENZA_BROWSER=1)."""
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
os.environ.setdefault("RENDER_EXTERNAL_URL", "")
import asyncio
import html
import json
import re
import shutil
import subprocess
import tempfile

from app import allegati, attachments, media, piani, suoni, web_comune

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# ---------------------------------------------------------------- il server: la trascrizione va anche alla pagina
VOCALE = {"nome": "Vocale 7s.weba", "tipo": "audio/webm", "url": "/media/vocale7.weba", "dati": None, "chiave": None, "peso": 9000}


def leggi_con(salvato, trascrizione=(None, ""), nome="Vocale 7s.weba", trascritto="raccogli"):
    """allegati.leggi con un vocale gia' sul server, servizi finti. Torna (letti, [(nome, testo) passati alla pagina])."""
    detti = []
    copie = (media.leggi_testo, media.salva_testo, piani.regole_allegati, allegati._ricevi, allegati._sorgente_media,
             attachments.durata, attachments.trascrivi_lungo, suoni.descrivi, media.archivio_attivo)
    media.leggi_testo = lambda url: salvato
    media.salva_testo = lambda *a, **k: None
    media.archivio_attivo = lambda: False
    piani.regole_allegati = lambda user, archivio: ("gratis", {"per_messaggio": 5, "leggi_subito": 60000,
                                                               "audio_minuti": 10, "video_minuti": 1})

    async def ricevi(*a, **k):
        return [dict(VOCALE, nome=nome)], 0

    async def sorgente(v, cartella):
        return "vocale.weba"

    async def trascrivi(*a, **k):
        return trascrizione

    async def descrivi(*a, **k):
        return ""
    allegati._ricevi, allegati._sorgente_media = ricevi, sorgente
    attachments.durata = lambda s: 7.0
    attachments.trascrivi_lungo, suoni.descrivi = trascrivi, descrivi
    if trascritto == "raccogli":
        trascritto = lambda n, t: detti.append((n, t))  # noqa: E731
    try:
        letti = asyncio.run(allegati.leggi("prova.vocale", [], [{"url": VOCALE["url"], "nome": nome}], domanda="",
                                           trascritto=trascritto))
    finally:
        (media.leggi_testo, media.salva_testo, piani.regole_allegati, allegati._ricevi, allegati._sorgente_media,
         attachments.durata, attachments.trascrivi_lungo, suoni.descrivi, media.archivio_attivo) = copie
    return letti, detti


letti, detti = leggi_con(None, ("Ciao Marco, ci vediamo alle 8.", ""))
chk("vocale nuovo: la trascrizione va alla pagina col nome del vocale", detti == [("Vocale 7s.weba", "Ciao Marco, ci vediamo alle 8.")], detti)
chk("e Jack la legge come prima", any("ci vediamo alle 8" in p for p in letti.pezzi), letti.pezzi)
letti, detti = leggi_con("Testo gia' salvato.")
chk("«Rigenera» su un vocale gia' trascritto: la pagina riceve il testo salvato", detti == [("Vocale 7s.weba", "Testo gia' salvato.")], detti)
letti, detti = leggi_con(None, ("", ""))
chk("vocale senza parole: niente trascrizione alla pagina", detti == [], detti)
letti, detti = leggi_con(None, ("Nota uno.", ""), nome="nota [1].m4a")
chk("il nome e' quello del marcatore (lo stesso della bolla)", detti == [("nota (1).m4a", "Nota uno.")], detti)


def rotto(nome, testo):
    raise RuntimeError("la pagina e' andata via")


letti, _ = leggi_con(None, ("Ciao.", ""), trascritto=rotto)
chk("un errore nel passarla alla pagina non ferma la risposta", any("Ciao." in p for p in letti.pezzi), letti.pezzi)
letti, _ = leggi_con(None, ("Ciao.", ""), trascritto=None)
chk("senza chi la riceve, tutto come prima", any("Ciao." in p for p in letti.pezzi), letti.pezzi)

ROTTE = (RADICE / "app" / "rotte_chat.py").read_text(encoding="utf-8")
chk("la chat manda l'evento «trascrizione» con nome e testo (al massimo 2000 caratteri)",
    re.search(r'trascritto=lambda nome, testo: ai_router\._evento\(\s*"trascrizione", \{"nome": nome, "testo": testo\[:2000\]\}\)', ROTTE))
riga = web_comune._sse("trascrizione", {"nome": "Vocale 7s.weba", "testo": "ciao"}).decode("utf-8")
chk("e l'evento arriva alla pagina come JSON", json.loads(riga[len("data: "):]) == {"t": "trascrizione", "d": {"nome": "Vocale 7s.weba", "testo": "ciao"}}, riga)

# ---------------------------------------------------------------- il codice della pagina
INVIO = (RADICE / "static" / "chat-invio.js").read_text(encoding="utf-8")
STILE = (RADICE / "static" / "stile-chat.css").read_text(encoding="utf-8")
chk("dettatura: il Filo al posto delle 120 barre (B9)", "JackAscolto.onde(120)" not in INVIO and "JackAscolto.onde()" in INVIO)
chk("dettatura: una riga sola finche' non ci sono parole; lo stato tradotto lo sente chi usa il lettore di schermo (B22)",
    'content: "Ti ascolto' not in STILE and ".dettatura-testo:empty { display: none; }" in STILE and "traduciFrase(segnaposto)" in INVIO)
chk("dettatura: i segnaposti senza puntini, e niente finche' il microfono si prepara",
    all(s in INVIO for s in ('statoDettatura("prepara", "")', 'statoDettatura("ascolto", "Ti ascolto")', 'statoDettatura("trascrive", "Scrivo")')))
chk("le vecchie barre non hanno piu' regole", ".onde i" not in STILE)
chk("vocale: senza i due punti nel nome (Windows non li accetta)", re.search(r"const nome = `Vocale \$\{[^`]*\}\.\$\{est\}`", INVIO) and '":"' not in INVIO.split("function finisciVocale", 1)[1].split("function mandaVocale", 1)[0])
chk("su iPhone il tocco lungo sul microfono non apre il menu del sistema", "-webkit-touch-callout: none" in STILE)
inizio = STILE.index("/* Dettatura: il testo si scrive mentre parli")
fine = STILE.index("/* Menu del microfono */")
pezzo = STILE[inizio:fine]
chk("le animazioni della dettatura e del vocale muovono solo transform e opacita'",
    all(set(re.findall(r"([a-z-]+)\s*:", corpo)) <= {"opacity", "transform"}
        for corpo in re.findall(r"@keyframes [\w-]+ \{ (?:from|\d+%) \{ ([^}]*) \} \}", pezzo)), pezzo[:200])
chk("transizioni solo su transform e opacita'", all(t.split()[0] in ("transform", "opacity") for t in re.findall(r"transition: ([^;]+);", pezzo)))
VIETATI = re.compile(r"\b(claude|anthropic|gemini|google|gpt|openai|groq|mistral|whisper|cloudflare|llama)\b", re.I)
nuove = [r[1:] for f in ("static/chat-invio.js", "static/stile-chat.css") for r in subprocess.run(
    ["git", "diff", "-U0", "--", f], cwd=RADICE, capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    if r.startswith("+") and not r.startswith("+++")]
chk("nessun nome di servizi di intelligenza artificiale nelle righe nuove", not any(VIETATI.search(r) for r in nuove),
    [r for r in nuove if VIETATI.search(r)][:3])

# ---------------------------------------------------------------- la pagina vera, con server e microfono finti
FINTO_SERVER = r'''
// Un finto server di Jack dentro la pagina: nessuna rete, nessun server vero.
(() => {
  window.__errori = [];
  window.addEventListener("error", (e) => window.__errori.push(`errore: ${e.message} @${String(e.filename || "").split("/").pop()}:${e.lineno}`));
  window.addEventListener("unhandledrejection", (e) => window.__errori.push(`promessa: ${String((e.reason && (e.reason.stack || e.reason.message)) || e.reason).split("\n").slice(0, 3).join(" ")}`));
  const adesso = () => new Date().toISOString();
  const msg = (role, content) => ({ role, content, created_at: adesso() });
  const S = window.SERVER = {
    elenco: [{ id: "A", title: "Chat A", updated_at: adesso() }],
    chat: { A: [msg("user", "ciao A"), msg("assistant", "risposta A")] },
    inviati: [],
    chatHandler: null,
  };
  try { localStorage.clear(); localStorage.setItem("jack-lingua-app", "it"); } catch { /* niente */ }
  const json = (dati, status = 200) => new Response(JSON.stringify(dati), { status, headers: { "Content-Type": "application/json" } });
  // La risposta in diretta: gli eventi, dopo «ritardo» ms (il tempo che il server pensa), poi la fine.
  S.rispondi = (testo, prima = [], ritardo = 0) => (corpo) => {
    const conv = corpo.get("conversation_id") || "A";
    const enc = new TextEncoder();
    const eventi = [{ t: "conv", d: conv }, ...prima, { t: "testo", d: testo }, { t: "fine", d: { status: 200, corpo: { reply: testo, conversation_id: conv } } }];
    S.chat[conv] = S.chat[conv] || [];
    S.chat[conv].push(msg("user", corpo.get("message")), msg("assistant", testo));
    const body = new ReadableStream({
      async start(c) {
        if (ritardo) await new Promise((ok) => setTimeout(ok, ritardo));
        for (const e of eventi) c.enqueue(enc.encode("data:" + JSON.stringify(e) + "\n\n"));
        c.close();
      },
    });
    return new Response(body, { status: 200, headers: { "Content-Type": "text/event-stream" } });
  };
  window.fetch = async (input, init = {}) => {
    const url = typeof input === "string" ? input : input.url;
    const metodo = (init.method || "GET").toUpperCase();
    const percorso = String(url).replace(/^file:\/\/\/[A-Za-z]:/, "");
    if (!percorso.startsWith("/api/")) return new Response("", { status: 404 });
    const m = percorso.match(/^\/api\/conversations\/([^/?]+)\/messages/);
    if (m && metodo === "GET") return S.chat[m[1]] ? json({ messages: S.chat[m[1]] }) : json({ error: "Chat non trovata" }, 404);
    if (percorso === "/api/conversations" && metodo === "GET") return json({ conversations: S.elenco, projects: [], pin_impostato: false, sbloccato: false, memoria_persistente: false });
    if (percorso === "/api/whoami") return json({ username: "prova", email: "prova@esempio.it" });
    if (percorso === "/api/preferenze" && metodo === "GET") return json({ preferenze: { nome_preferito: "Prova" } });
    if (percorso.startsWith("/api/chat/in-corso")) return json({ in_corso: false });
    if (percorso === "/api/chat" && metodo === "POST") { S.inviati.push(init.body); return S.chatHandler(init.body, init.signal); }
    return json({ error: "non c'e'" }, 404);
  };
})();
'''

SCENARI = r'''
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
  const scenario = async (nome, f) => {
    await finche(() => !inviandoOra, 12000);
    try { await f(); } catch (e) { esiti.push(`FAIL ${nome}: eccezione ${String(e && (e.stack || e.message || e)).split("\n").slice(0, 2).join(" ")}`); }
  };
  // Il microfono finto: chi prova decide quando registra (pronto), cosa sente e quando finisce.
  const M = { aperti: [], suoni: [], suStop: null, subito: null };
  window.JackAscolto.avvia = (o) => {
    const r = { o, fermato: false, annullato: false };
    r.stop = () => { r.fermato = true; M.suStop?.(r); };
    r.annulla = () => { r.annullato = true; };
    M.aperti.push(r);
    M.subito?.(r);
    return r;
  };
  window.JackAscolto.suono = (inizio) => { M.suoni.push(inizio ? "inizio" : "fine"); };
  const ultimo = () => M.aperti[M.aperti.length - 1];
  const barra = () => document.querySelector(".barra-dettatura");
  const vuoto = () => document.querySelector(".dettatura-testo").dataset.vuoto;
  const vbarra = () => document.querySelector(".barra-vocale");
  const pillola = () => document.querySelector(".vocale-lucchetto");
  const visibili = () => [...vbarra().children].filter((x) => getComputedStyle(x).display !== "none").map((x) => x.className || x.tagName);
  const dito = (tipo, x, y, dove = window) => dove.dispatchEvent(new PointerEvent(tipo, { pointerId: 7, isPrimary: true, button: 0, buttons: tipo === "pointerup" ? 0 : 1, clientX: x, clientY: y, pointerType: "touch", bubbles: true, cancelable: true }));
  const audio = (tipo, durata, n = 23) => ({ blob: new Blob([new Uint8Array(3000)], { type: tipo }), tipo, durata, livelli: Array.from({ length: n }, (_, i) => 0.2 + (i % 5) * 0.15), parlato: true });
  const ultimoFile = () => S.inviati[S.inviati.length - 1]?.getAll("file")[0];

  const partito = await finche(() => typeof conversazioni !== "undefined" && conversazioneAttivaId === "A" && messaggiEl.querySelectorAll(".riga").length === 2);
  ver(partito, "la chat si apre");
  window.saltaNovita?.();

  await scenario("dettatura", async () => {
    M.suoni.length = 0;
    inputEl.value = "";
    const traduci = window.traduciTesto;
    window.traduciTesto = (f) => f && "<" + f + ">";
    btnMic.focus();
    btnMic.click();
    window.traduciTesto = traduci;
    const r = ultimo();
    const annuncio = document.querySelector(".dettatura-annuncio");
    ver(r && !r.o.registra && !barra().hidden && vbarra().hidden, "dettatura: un tocco detta, non registra un vocale");
    ver(document.activeElement === document.querySelector(".dettatura-ok"), "dettatura: col fuoco sul microfono, il fuoco passa a ✓ (dettatura-e11)", document.activeElement?.className);
    ver(!document.querySelector(".dettatura-testo").hasAttribute("aria-live") && annuncio?.getAttribute("role") === "status" && annuncio.textContent === "",
      "dettatura: il lettore di schermo non ripete ogni parola provvisoria (dettatura-e11)");
    ver(barra().dataset.stato === "prepara" && vuoto() === "" && M.suoni.length === 0,
      "dettatura: niente scritte e nessun bip finche' il microfono non registra (B1, B22)", `${barra().dataset.stato} ${vuoto()} ${M.suoni}`);
    ver(r.o.silenzio === 2500, "dettatura: si ferma dopo 2,5 s di silenzio, non 4", r.o.silenzio);
    r.o.pronto();
    ver(barra().dataset.stato === "ascolto" && vuoto() === "Ti ascolto" && M.suoni.join() === "inizio", "dettatura: microfono pronto: bip e «Ti ascolto»", `${barra().dataset.stato} ${vuoto()} ${M.suoni}`);
    ver(annuncio.textContent === "Ti ascolto", "dettatura: e il lettore di schermo lo dice", annuncio.textContent);
    r.o.parole("ciao");
    r.o.chiuso();
    ver(barra().dataset.stato === "trascrive" && vuoto() === "Scrivo" && M.suoni.join() === "inizio,fine", "dettatura: microfono chiuso: subito il bip di fine e «Scrivo»", `${barra().dataset.stato} ${vuoto()} ${M.suoni}`);
    r.o.fine("ciao Jack");
    ver(barra().hidden && inputEl.value === "ciao Jack" && M.suoni.join() === "inizio,fine" && !formEl.classList.contains("in-dettatura"),
      "dettatura: il testo nella casella, il bip di fine una volta sola", `${inputEl.value} ${M.suoni}`);
    ver(document.activeElement === inputEl, "dettatura: sul computer il cursore torna nella casella (dettatura-e4)", document.activeElement?.id);
    inputEl.value = "";
    ridimensionaInputMessaggio();
  });

  await scenario("dettatura senza microfono", async () => {
    M.subito = (r) => r.o.errore("Il microfono non e' disponibile.");
    btnMic.click();
    M.subito = null;
    ver(barra().hidden && !btnMic.classList.contains("attivo"), "dettatura: microfono che non si apre: la barra si chiude");
    const quanti = M.aperti.length;
    btnMic.click();
    ver(M.aperti.length === quanti + 1 && !barra().hidden, "e il tocco dopo riapre il microfono (prima restava bloccato)");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    ver(barra().hidden && ultimo().annullato, "Esc chiude la dettatura");
    togliAvviso();
  });

  await scenario("vocale", async () => {
    M.suoni.length = 0;
    const quanti = M.aperti.length, inviati = S.inviati.length;
    const livelli = [];
    window.JackLivelliVocali = new (class extends Map { set(k, v) { livelli.push([k, v]); return super.set(k, v); } })();
    const trascrizioni = [];
    const ascolta = (e) => trascrizioni.push(e.detail);
    window.addEventListener("jack-trascrizione", ascolta);
    dito("pointerdown", 600, 860, btnMic);
    await pausa(150);
    ver(M.aperti.length === quanti && vbarra().hidden, "vocale: a 150 ms non parte ancora");
    await pausa(250);
    const r = ultimo();
    ver(M.aperti.length === quanti + 1 && r.o.registra === true && !vbarra().hidden && formEl.classList.contains("in-vocale") && !pillola().hidden && vbarra().dataset.stato === "prepara",
      "vocale: tenuto 300 ms registra, la barra prende il posto della casella, sopra il lucchetto", `${M.aperti.length - quanti} ${vbarra().dataset.stato}`);
    ver(visibili().join() === "dettatura-punto,dettatura-tempo,onde filo,vocale-scorri", "vocale: punto, tempo, Filo e «Scorri per annullare»", visibili().join());
    r.o.pronto();
    await pausa(1300);
    ver(vbarra().dataset.stato === "registra" && vbarra().querySelector(".dettatura-tempo").textContent === "0:01" && M.suoni.length === 0,
      "vocale: registra, il tempo scorre, nessun bip", `${vbarra().dataset.stato} ${vbarra().querySelector(".dettatura-tempo").textContent} ${M.suoni}`);
    M.suStop = (reg) => setTimeout(() => reg.o.fine(audio("audio/webm;codecs=opus", 1.6)), 30);
    S.chatHandler = S.rispondi("Ricevuto!", [{ t: "trascrizione", d: { nome: "Vocale 2s.weba", testo: "ciao Jack, a domani" } }]);
    dito("pointerup", 600, 860);
    ver(r.fermato && vbarra().dataset.stato === "manda", "vocale: lasciato il dito si ferma");
    await finche(() => S.inviati.length === inviati + 1 && !inviandoOra);
    const f = ultimoFile();
    ver(f && f.name === "Vocale 2s.weba" && f.type === "audio/webm" && S.inviati[S.inviati.length - 1].get("message") === "",
      "vocale: parte come audio allegato «Vocale 2s.weba», senza testo", f && `${f.name} ${f.type}`);
    ver(vbarra().hidden && !formEl.classList.contains("in-vocale") && pillola().hidden, "vocale: mandato, torna la casella");
    const l = livelli[0]?.[1] || [];
    ver(livelli[0]?.[0] === "Vocale 2s.weba" && l.length === 28 && l.every((x) => x >= 0 && x <= 1) && Math.max(...l) === 1,
      "vocale: 28 livelli da 0 a 1 per la bolla", JSON.stringify(livelli));
    ver(trascrizioni.some((d) => d.nome === "Vocale 2s.weba" && d.testo === "ciao Jack, a domani"), "vocale: la trascrizione del server arriva alla pagina", JSON.stringify(trascrizioni));
    const bolla = messaggiEl.querySelector('.riga.utente .vocale[data-nome="Vocale 2s.weba"]');
    if (!bolla) esiti.push("NOTA la bolla del vocale non c'e' (e' del pacchetto dei messaggi)");
    window.removeEventListener("jack-trascrizione", ascolta);
    M.suStop = null;
  });

  await scenario("vocale annullato", async () => {
    const inviati = S.inviati.length;
    dito("pointerdown", 600, 860, btnMic);
    await pausa(400);
    const r = ultimo();
    r.o.pronto();
    dito("pointermove", 560, 862);
    await pausa(120);
    const scorri = vbarra().querySelector(".vocale-scorri");
    ver(scorri.style.transform === "translateX(-40px)", "vocale: «Scorri per annullare» segue il dito", scorri.style.transform);
    dito("pointermove", 480, 862);
    ver(r.annullato, "vocale: scorrendo a sinistra si annulla");
    await pausa(250);
    ver(vbarra().hidden && !formEl.classList.contains("in-vocale") && S.inviati.length === inviati, "vocale annullato: niente parte, torna la casella");
    dito("pointerup", 480, 862);
    const quanti = M.aperti.length;
    btnMic.click(); // il clic che il browser manda alzando il dito
    ver(M.aperti.length === quanti && barra().hidden, "alzando il dito dopo un vocale non parte la dettatura");
  });

  await scenario("vocale bloccato", async () => {
    await pausa(600);
    const inviati = S.inviati.length;
    dito("pointerdown", 600, 860, btnMic);
    await pausa(400);
    const r = ultimo();
    r.o.pronto();
    dito("pointermove", 600, 780);
    ver(vbarra().classList.contains("bloccato") && pillola().hidden && !r.fermato, "vocale: scorrendo in su si blocca", vbarra().className);
    dito("pointerup", 600, 780);
    ver(!r.fermato && !vbarra().hidden, "vocale bloccato: lasciando il dito continua a registrare");
    ver(visibili().join() === "dettatura-no,dettatura-punto,dettatura-tempo,onde filo,dettatura-invia", "vocale bloccato: ✕ e ↑ ai lati", visibili().join());
    await pausa(1000);
    M.suStop = (reg) => setTimeout(() => reg.o.fine(audio("audio/mp4", 65.4)), 20);
    S.chatHandler = S.rispondi("Ok.");
    vbarra().querySelector(".dettatura-invia").click();
    await finche(() => S.inviati.length === inviati + 1 && !inviandoOra);
    const f = ultimoFile();
    ver(f && f.name === "Vocale 1m05s.m4a" && f.type === "audio/mp4", "vocale bloccato: ↑ lo manda, «Vocale 1m05s.m4a»", f && f.name);
    M.suStop = null;
  });

  await scenario("vocale troppo corto", async () => {
    await pausa(600);
    const inviati = S.inviati.length;
    dito("pointerdown", 600, 860, btnMic);
    await pausa(400);
    const r = ultimo();
    r.o.pronto();
    M.suStop = (reg) => setTimeout(() => reg.o.fine(audio("audio/webm", 0.3)), 10);
    dito("pointerup", 600, 860);
    await pausa(80);
    ver(vbarra().dataset.stato === "corto" && visibili().join() === "vocale-corto" && S.inviati.length === inviati,
      "vocale troppo corto: «Tieni premuto per registrare» e niente parte", `${vbarra().dataset.stato} ${visibili()}`);
    await pausa(1600);
    ver(vbarra().hidden && !formEl.classList.contains("in-vocale"), "poi torna la casella");
    M.suStop = null;
  });

  await scenario("tocco breve", async () => {
    await pausa(600);
    const quanti = M.aperti.length;
    dito("pointerdown", 600, 860, btnMic);
    await pausa(100);
    dito("pointerup", 600, 860);
    btnMic.click();
    await pausa(400);
    ver(M.aperti.length === quanti + 1 && !ultimo().o.registra && !barra().hidden && vbarra().hidden, "un tocco breve resta la dettatura");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    ver(barra().hidden, "e Esc la chiude");
  });

  await scenario("menu +", async () => {
    const voce = document.querySelector("#menu-piu [data-vocale]");
    ver(voce && voce.previousElementSibling?.dataset.cam === "video" && voce.textContent.trim() === "Registra un vocale", "menu +: «Registra un vocale» accanto a «Registra un video»");
    btnAllega.click();
    voce.click();
    const r = ultimo();
    ver(menuPiu.hidden && r.o.registra && !vbarra().hidden && vbarra().classList.contains("bloccato") && pillola().hidden, "menu +: il vocale parte gia' bloccato");
    r.o.pronto();
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    ver(r.annullato, "Esc butta il vocale");
    await pausa(250);
    ver(vbarra().hidden && !formEl.classList.contains("in-vocale"), "e torna la casella");
  });

  await scenario("a voce", async () => {
    let dette = 0;
    const conta = () => { dette += 1; };
    window.addEventListener("jack-risposta", conta);
    window.JACK_VOCE_ATTIVA = true;
    const lunga = Array.from({ length: 80 }, (_, i) => `Riga numero ${i + 1} della risposta.`).join("\n\n");
    S.chatHandler = S.rispondi(lunga, [], 800);
    await inviaMessaggio("dimmi tante cose", []);
    const fondo = () => messaggiEl.scrollHeight - messaggiEl.clientHeight;
    ver(dette === 1, "a voce: «jack-risposta» parte una volta sola", dette);
    ver(messaggiEl.scrollTop < fondo() - 300, "a voce: la chat sotto non scorre mentre Jack parla (B10)", `${messaggiEl.scrollTop}/${fondo()}`);
    window.JACK_VOCE_ATTIVA = false;
    window.dispatchEvent(new Event("jack-voce-chiusa"));
    await pausa(50);
    ver(Math.abs(fondo() - messaggiEl.scrollTop) < 4, "chiusa la voce: un salto solo, in fondo", `${messaggiEl.scrollTop}/${fondo()}`);
    window.removeEventListener("jack-risposta", conta);
  });

  const pre = document.createElement("pre");
  pre.id = "esito-prove";
  pre.textContent = [...esiti, ...window.__errori.map((e) => "ERRORE-PAGINA " + e), "FINE-PROVE"].join("\n");
  document.body.appendChild(pre);
})();
'''


def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if _pl.Path(scelto).exists() else None
    candidati = []
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            candidati += [_pl.Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe",
                          _pl.Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"]
    candidati += [_pl.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    for c in candidati:
        if c.exists():
            return str(c)
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(nome):
            return shutil.which(nome)
    return None


def prepara(cartella):
    """La pagina vera (static/chat.html) col finto server prima di tutto e le prove in fondo. I file caricati subito
    finiscono dentro la pagina: aperta da file, il browser nasconderebbe in quale file e riga succede un errore."""
    pagina = (RADICE / "static" / "chat.html").read_text(encoding="utf-8")
    statici = (RADICE / "static").as_uri() + "/"

    def dentro(m):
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


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: la prova sulla pagina vera non e' stata fatta")
else:
    cartella = _pl.Path(tempfile.mkdtemp(prefix="jack-prova-vocale-"))
    try:
        chk("pagina di prova preparata da static/chat.html", prepara(cartella))
        comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync",
                   "--disable-background-networking", "--disable-component-update", "--disable-default-apps", "--mute-audio",
                   "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={cartella / 'profilo'}",
                   "--window-size=1280,900", "--virtual-time-budget=120000", "--dump-dom", (cartella / "pagina.html").as_uri()]
        try:
            esito = subprocess.run(comando, capture_output=True, timeout=180)
            dom = esito.stdout.decode("utf-8", "replace")
        except (subprocess.TimeoutExpired, OSError) as e:
            dom = ""
            print("SALTATA  il browser non ha aperto la pagina:", repr(e)[:160])
        if "<html" in dom:
            trovato = re.search(r'<pre id="esito-prove">(.*?)</pre>', dom, re.S)
            chk("la pagina ha finito le prove", trovato, "nessun esito: un file della chat non si carica?")
            righe = html.unescape(trovato.group(1)).split("\n") if trovato else []
            MIEI = ("chat-base.js", "moto.js", "chat-messaggi.js", "chat-invio.js", "ascolto.js")
            for r in righe:
                if r.startswith("OK   "):
                    chk(r[5:], True)
                elif r.startswith("FAIL "):
                    chk(r[5:], False)
                elif r.startswith("ERRORE-PAGINA "):
                    if any(n in r for n in MIEI):
                        chk("nessun errore non gestito nei file della chat", False, r[14:300])
                    else:
                        print("NOTA  errore in un altro file della pagina:", r[14:300])
                elif r.startswith("NOTA "):
                    print(r)
            chk("prove arrivate in fondo", "FINE-PROVE" in righe and sum(r.startswith("OK   ") for r in righe) >= 30,
                f"{sum(r.startswith('OK   ') for r in righe)} controlli")
        elif dom == "":
            pass
        else:
            print("SALTATA  il browser non ha aperto la pagina")
    finally:
        shutil.rmtree(cartella, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
