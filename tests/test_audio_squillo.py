"""«Jack ti chiama» (static/quotidiano.js, sw.js, app-nuova.js, stile-impostazioni.css), 22/12: lo squillo come la
specifica §10.

- Al posto della foto la Sfera; intorno due anelli in ::before e ::after coi numeri dello squillo nativo (B17: niente
  piu' ombra animata a ogni fotogramma).
- Lo squillo suona sul motore audio condiviso (JackAscolto.sblocca) e lo riprende se e' fermo (B17, piattaforme-b9); la
  vibrazione solo dopo un tocco.
- La frase di Jack si calcola una volta sola: mentre squilla se ne prepara la voce (JackVoce.prepara, B18) e «Rispondi»
  usa la stessa. «Rispondi» sblocca altoparlante e microfono nel tocco, prima di ogni attesa (conv-b7).
- Toccare la notifica e' gia' rispondere: niente secondo squillo, la notifica si chiude rispondendo o rifiutando dalla
  pagina, e una pagina che squilla gia' viene solo portata davanti (piattaforme-b10). La chiamata gia' risposta parte
  appena la pagina e' pronta e il testo si chiede subito (piattaforme-l1).
- Gli avvisi dell'app aspettano la fine della chiamata e della conversazione a voce (piattaforme-b8).

Prima i controlli sul codice; poi pagine vere in Chrome senza finestra (servite da questo file su 127.0.0.1:8807) con
server, voce e service worker finti. Niente rete, niente servizi, niente server di Jack. Senza browser la seconda parte
si salta.
"""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import base64
import json
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ok = True


def chk(nome, condizione, extra=""):
    global ok
    if condizione:
        print(f"OK   {nome}")
    else:
        ok = False
        print(f"FAIL {nome}" + (f"  ({extra})" if extra else ""))


STATIC = RADICE / "static"
leggi = lambda nome: (STATIC / nome).read_text(encoding="utf-8") if (STATIC / nome).exists() else ""  # noqa: E731
quot, sw, nuova, css = leggi("quotidiano.js"), leggi("sw.js"), leggi("app-nuova.js"), leggi("stile-impostazioni.css")
nativo = (RADICE / "mobile" / "android-extra" / "ChiamataActivity.java").read_text(encoding="utf-8")

# --- Il codice ------------------------------------------------------------------------------------------------------
squillo = quot.split("function squillo() {", 1)[-1].split("\n  }\n", 1)[0]
chk("B17: lo squillo suona sul motore condiviso; uno suo solo se manca, e solo quello si chiude",
    "window.JackAscolto?.sblocca?.()" in squillo and squillo.count("new (window.AudioContext") == 1 and "mio = true" in squillo
    and squillo.count(".close") == 1 and "if (mio) Promise.resolve(ctx?.close?.())" in squillo)
chk("B17/b9: se il motore e' fermo lo si riprende (una richiesta alla volta) e appena parte squilla",
    'if (ctx.state !== "running")' in squillo and "if (!riprende)" in squillo and 'if (ctx.state === "running") suona();' in squillo)
chk("b9: al primo tocco sullo schermo che squilla il motore parte", 'addEventListener(tipo, tocco, { capture: true, passive: true })' in squillo
    and "removeEventListener(tipo, tocco, true)" in squillo)
chk("b9: la vibrazione solo dove c'e' e dopo un tocco", "navigator.userActivation?.hasBeenActive !== false" in quot and "navigator.vibrate?.(schema)" in quot)
ios = quot[quot.index("if (SU_IOS) {"):quot.index("async function lasciaMessaggio(")] if "if (SU_IOS) {" in quot else ""
chk("b9: su iPhone il motore dei suoni si sblocca al primo tocco sulla pagina (il lettore della voce no)",
    "window.JackAscolto?.sblocca?.()" in ios and "JackAudio" not in ios)
rispondi = quot.split('rispondi.addEventListener("click", async () => {', 1)[-1].split("\n    });", 1)[0]
attesa = rispondi.find("await")
chk("conv-b7: «Rispondi» sblocca altoparlante e microfono nel tocco, prima di ogni attesa",
    0 <= rispondi.find("window.JackAudio?.sblocca?.();") < attesa and 0 <= rispondi.find("window.JackAscolto?.sblocca?.();") < attesa)
chk("B18: la frase di Jack si calcola in una funzione sola, usata mentre squilla e da «Rispondi»",
    quot.count("= saluto(testo)") == 1 and "const frase = await fraseDaDire();" in rispondi and "window.JackVoce?.prepara?.(frase)" in quot)
chk("B18: con la chiamata gia' risposta niente anticipo; mentre squilla si'", "else anticipa();" in quot)
chk("le chiamate si ricordano solo nella scheda: niente localStorage", "localStorage" not in quot)
chk("b10: la notifica si chiude rispondendo o rifiutando dalla pagina",
    'getNotifications?.({ tag: "jack-chiamata" })' in quot and "togliNotifica();" in rispondi and 'rifiuta.addEventListener("click", togliNotifica);' in quot)
chk("b10: toccare la notifica e' gia' rispondere (sw.js)",
    '"/chat?chiamata=" + encodeURIComponent(dati.codice || dati.corpo || "") + "&risposto=1"' in sw)
chk("b10: sw.js chiede alla pagina se la chiamata squilla gia', e la pagina risponde",
    'client.postMessage({ tipo: "chiamata?" }, [canale.port2])' in sw and 'e.data?.tipo === "chiamata?"' in quot and "e.ports?.[0]?.postMessage(" in quot)
chk("b10: sul computer anche la notifica toccata lascia solo il messaggio",
    "if (!SU_TELEFONO && subito) return lasciaMessaggio(testo, verifica);" in quot)
chk("l1: il testo si chiede appena letto l'indirizzo, una richiesta per codice",
    "if (CODICE_CHIAMATA.test(codiceSubito)) testoDaCodice(codiceSubito);" in quot and "if (!chiesti.has(codice)) chiesti.set(codice, chiediTesto(codice));" in quot)
chk("l1: la chiamata gia' risposta parte a DOMContentLoaded, il resto dopo il caricamento come prima",
    'document.addEventListener("DOMContentLoaded", daIndirizzo, { once: true })' in quot and 'window.addEventListener("load", () => setTimeout(daIndirizzo, 700));' in quot)
chk("§10: la Sfera al posto della foto (90 puntini, 60 su iPhone, «presenta», scena della chiamata); senza puntini la foto",
    'stato: "presenta", punti: SU_IOS ? 60 : 90, tema: "chiamata", attivo: viva' in quot and "if (!viva) sfera.disegnaUnaVolta();" in quot
    and 'typeof window.PuntiniVoce !== "function") return foto();' in quot)
chk("§10: i colori della voce dalla radice (--voce-scuro, --voce-chiaro), la prima volta Giulia",
    '["--voce-scuro", "--voce-chiaro"]' in quot and '["#ffb37a", "#f2708a"]' in quot)
chk("i5: il volo della sfera e' solo transform, una misura per parte, e solo con la sfera viva",
    "const da = sfera?.viva ? sfera.tela.getBoundingClientRect() : null;" in quot and 'duration: 280' in quot)
libera = nuova[nuova.index("function libera() {"):nuova.index("function ricarica() {")]
chk("b8: gli avvisi dell'app aspettano Novita', chiamata, conversazione a voce e scelta della voce",
    '".novita, .chiamata, .voce-galleria:not([hidden])"' in nuova and 'document.body.classList.contains("voce-attiva")' in nuova.split("const occupato", 1)[-1][:200])
chk("b8: una chiamata che squilla non si perde ricaricando la pagina", ".novita, .chiamata, dialog[open]" in libera)

sezione = css[css.index("/* Jack ti chiama (static/quotidiano.js) */"):css.index("/* Registra una riunione")] if "/* Registra una riunione" in css else ""
fotogrammi = re.findall(r"@keyframes ([\w-]+) \{(.*?)\}\s*\}", sezione, re.S)
chk("B17: niente piu' chi-pulsa ne' ombre animate nello squillo", "chi-pulsa" not in css and all("box-shadow" not in corpo for _, corpo in fotogrammi), [n for n, _ in fotogrammi])
chk("le animazioni dello squillo muovono solo transform e opacita'",
    fotogrammi and all(set(re.findall(r"([a-z-]+)\s*:", corpo)) <= {"opacity", "transform"} for _, corpo in fotogrammi), fotogrammi)
chk("anelli in ::before e ::after: da 0,94 a 1,32, opacita' da 0,6 a 0, 1,4 s, il secondo dopo 0,7 s",
    "@keyframes chi-onda { from { transform: scale(0.94); opacity: 0.6; } to { transform: scale(1.32); opacity: 0; } }" in sezione
    and "animation: chi-onda 1.4s cubic-bezier(0.2, 0.8, 0.2, 1) infinite;" in sezione and ".chi-avatar::after { animation-delay: 0.7s; }" in sezione
    and "border: 1.5px solid rgba(255, 255, 255, 0.22)" in sezione)
chk("...gli stessi numeri dello squillo nativo (che non cambia)", "setScaleX(0.94f)" in nativo and "scaleX(1.32f)" in nativo and "setDuration(1400)" in nativo)
chk("anelli fermi (ma visibili) con «riduci movimento» e sui telefoni leggeri",
    'html[data-animazioni="off"] .chi-avatar::before { transform: scale(1.06); opacity: 0.6; }' in sezione
    and "@media (prefers-reduced-motion: reduce) {\n  .chi-avatar::before, .chi-avatar::after { animation: none; }" in sezione)
chk("in linea gli anelli si fermano", ".chiamata.in-linea .chi-avatar::before, .chiamata.in-linea .chi-avatar::after { animation: none; opacity: 0; }" in sezione)
chk("la regola morta della modalita' guida non c'e' piu'", ".voce-guida .voce-sfera i" not in css)
MARCHI = re.compile(r"claude|chatgpt|\bgpt\b|gpt-|gemini|grok|openai|anthropic|llama|mistral|copilot|deepseek|whisper|groq|cloudflare|google", re.I)
# Del foglio di stile solo la parte della chiamata: il resto e' di altri.
for nome, testo in (("quotidiano.js", quot), ("sw.js", sw), ("app-nuova.js", nuova), ("stile-impostazioni.css (la chiamata)", sezione)):
    righe = [f"{i + 1}: {r.strip()[:60]}" for i, r in enumerate(testo.split("\n")) if MARCHI.search(r)]
    chk(f"{nome}: nessun nome di servizi di intelligenza artificiale", not righe, righe[:3])

# --- Le pagine vere ---------------------------------------------------------------------------------------------------
CODICE = "3f2b8c1e-5a7d-4e2f-9b1c-0d6e8a4f7c21"

COMUNE = r"""
window.R = [];
const FASE = CONF.fase, CODICE = CONF.codice;
const ok = (nome, cond, extra) => R.push({ nome: FASE + ": " + nome, ok: !!cond, extra: extra === undefined ? "" : String(typeof extra === "string" ? extra : JSON.stringify(extra)).slice(0, 300) });
const errori = [];
window.addEventListener("error", (e) => errori.push(String(e.message)));
window.addEventListener("unhandledrejection", (e) => errori.push("promessa: " + String((e.reason && (e.reason.stack || e.reason.message)) || e.reason)));
const attesa = (ms) => new Promise((r) => setTimeout(r, ms));
const aspetta = (cond, ms) => new Promise((fatto) => {
  const t0 = performance.now();
  const giro = () => { let v = false; try { v = cond(); } catch (e) { v = false; } if (v) fatto(true); else if (performance.now() - t0 > ms) fatto(false); else setTimeout(giro, 10); };
  giro();
});
const TEMPI = {};
document.addEventListener("DOMContentLoaded", () => { TEMPI.pronta = performance.now(); });
window.addEventListener("load", () => { TEMPI.caricata = performance.now(); });
// Un telefono (dito, non mouse): sul computer la chiamata lascia solo il messaggio.
if (CONF.telefono) {
  const _mm = window.matchMedia.bind(window);
  window.matchMedia = (q) => (/pointer:\s*coarse/.test(q) ? { matches: true, media: q, addEventListener() {}, removeEventListener() {} } : _mm(q));
}
// Una pagina che non puo' ancora suonare senza un tocco (come l'iPhone): il silenzio di prova viene rifiutato.
if (CONF.autoplayNo) {
  window.Audio = class { constructor() { this.volume = 1; } play() { return Promise.reject(new DOMException("nessun tocco", "NotAllowedError")); } pause() {} };
}
// Il server finto
const RICHIESTE = [];
const fetchVero = window.fetch.bind(window);
const risposta = (dati, stato = 200) => new Response(JSON.stringify(dati), { status: stato, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, o = {}) => {
  const u = String(url);
  if (!u.startsWith("/api/")) return fetchVero(url, o);
  RICHIESTE.push({ url: u, corpo: o.body ? JSON.parse(o.body) : null, quando: performance.now(), stato: document.readyState });
  if (u === "/api/chiamata/verifica") { await attesa(150); return risposta({ vera: true, testo: "Prendi la medicina" }); }
  if (u === "/api/versione-app") return risposta({ scarica_windows: "/scarica" });
  return risposta({}, 404);
};
const verifiche = () => RICHIESTE.filter((r) => r.url === "/api/chiamata/verifica");
// Il motore audio condiviso (come JackAscolto.sblocca di ascolto.js) e l'altoparlante (JackAudio): si contano i motori
// creati, i toni dello squillo e gli sblocchi.
const CONTA = { motori: 0, toni: 0, ascolto: 0, audio: 0, notifiche: 0 };
const AC = window.AudioContext;
window.AudioContext = function (...a) { CONTA.motori++; return new AC(...a); };
window.AudioContext.prototype = AC.prototype;
const creaTono = AC.prototype.createOscillator;
AC.prototype.createOscillator = function () { CONTA.toni++; return creaTono.call(this); };
let motore = null;
window.JackAscolto = { sblocca() { CONTA.ascolto++; if (!motore || motore.state === "closed") motore = new window.AudioContext(); if (motore.state !== "running") motore.resume().catch(() => {}); return motore; } };
window.JackAudio = { sblocca() { CONTA.audio++; } };
// La conversazione a voce (voce.js), finta: uno schermo con la sua sfera, dove vola quella della chiamata.
const APERTE = [], PREPARATE = [], AVVISI = [];
let schermo = null;
document.addEventListener("DOMContentLoaded", () => {
  schermo = document.createElement("div");
  schermo.className = "voce-schermo";
  schermo.hidden = true;
  schermo.style.cssText = "position:fixed;inset:0;display:none;align-items:center;justify-content:center;z-index:900";
  schermo.innerHTML = '<button class="voce-sfera" style="width:300px;height:300px;border:0;background:none"></button>';
  document.body.append(schermo);
});
window.JackVoce = {
  prepara: (f) => PREPARATE.push(f),
  apri: (o) => {
    APERTE.push({ dice: o && o.dice, quando: performance.now(), stato: document.readyState });
    schermo.hidden = false; schermo.style.display = "flex"; schermo.classList.toggle("in-chiamata", !!(o && o.dice));
  },
};
const chiudiSchermo = () => { schermo.hidden = true; schermo.style.display = "none"; schermo.classList.remove("in-chiamata"); };
window.avviso = (t) => AVVISI.push(t);
// Il service worker finto: da qui arrivano le notifiche, e qui si chiudono.
const sw = new EventTarget();
sw.getRegistration = async () => ({ getNotifications: async (f) => (f && f.tag === "jack-chiamata" ? [{ close() { CONTA.notifiche++; } }] : []) });
Object.defineProperty(navigator, "serviceWorker", { value: sw, configurable: true });
// Come sw.js toccando la notifica: «la chiamata e' gia' qui?», con la risposta su un canale.
const chiediChiamata = () => new Promise((fatto) => {
  const c = new MessageChannel();
  const t = setTimeout(() => fatto("nessuna risposta"), 500);
  c.port1.onmessage = (e) => { clearTimeout(t); fatto(e.data); };
  sw.dispatchEvent(new MessageEvent("message", { data: { tipo: "chiamata?" }, ports: [c.port2] }));
});
const fine = async (prossima) => {
  ok("nessun errore nella pagina", errori.length === 0, errori.join(" | "));
  await fetchVero("/esito?fase=" + FASE, { method: "POST", body: JSON.stringify(R) });
  if (prossima) location.href = prossima;
};
"""

# A. Notifica toccata, pagina che puo' gia' suonare (Jack installato): Jack parla subito, senza squillo; il testo si
#    chiede appena letto l'indirizzo e la chiamata parte prima che finisca il caricamento (un'immagine lenta).
FASE_A = r"""
window.addEventListener("load", async () => {
  try {
    await aspetta(() => APERTE.length > 0, 12000);
    const v = verifiche();
    ok("l1: il testo si chiede appena letto l'indirizzo, prima che la pagina sia pronta", v.length === 1 && v[0].quando < TEMPI.pronta && v[0].corpo.codice === CODICE, { v, TEMPI });
    ok("l1: la chiamata gia' risposta non aspetta il caricamento della pagina", APERTE.length === 1 && APERTE[0].quando < TEMPI.caricata && APERTE[0].stato !== "complete", { APERTE, TEMPI });
    ok("b10: notifica toccata e pagina che puo' suonare: Jack parla subito, senza squillo", APERTE[0] && APERTE[0].dice === "Ciao, sono Jack. Prendi la medicina" && CONTA.toni === 0, { APERTE, CONTA });
    ok("...senza saluto chiesto in anticipo (si risponde subito)", PREPARATE.length === 0, PREPARATE);
    ok("conv-b7: anche cosi' si sbloccano altoparlante e microfono", CONTA.audio === 1 && CONTA.ascolto >= 1, CONTA);
    await attesa(300);
    ok("lo schermo della chiamata se ne va", !document.querySelector(".chiamata"));
    ok("l'indirizzo viene ripulito (gli altri parametri restano)", !/chiamata|risposto/.test(location.search) && location.search.includes("_x=1"), location.search);
  } catch (e) { ok("la prova arriva in fondo", false, e && e.stack); }
  fine("/b.html?chiamata=" + CODICE + "&risposto=1");
});
"""

# B. Notifica toccata, pagina che non puo' ancora suonare (come l'iPhone): un tasto solo, «Parla con Jack».
FASE_B = r"""
window.addEventListener("load", async () => {
  try {
    const el = document.querySelector(".chiamata");
    await aspetta(() => el && !el.classList.contains("in-linea"), 2000);
    const tasti = el ? [...el.querySelectorAll(".chi-comandi > div")].filter((d) => !d.hidden) : [];
    ok("b10: la pagina non puo' ancora far parlare Jack: un tasto solo, «Parla con Jack»",
      el && tasti.length === 1 && tasti[0].textContent.trim() === "Parla con Jack" && !el.classList.contains("in-linea"), el && el.outerHTML.slice(0, 300));
    ok("...niente squillo: hai gia' risposto", CONTA.toni === 0, CONTA);
    await aspetta(() => PREPARATE.length === 1, 1000);
    ok("B18: intanto la voce del saluto si prepara, una volta", PREPARATE.length === 1 && PREPARATE[0] === "Ciao, sono Jack. Prendi la medicina", PREPARATE);
    ok("...e Jack non parla da solo", APERTE.length === 0);
    const a0 = CONTA.audio;
    el.querySelector(".chi-rispondi").click();
    ok("conv-b7: il tocco sblocca subito l'altoparlante", CONTA.audio === a0 + 1, CONTA);
    await aspetta(() => APERTE.length === 1, 1000);
    ok("...e Jack parla", APERTE.length === 1 && APERTE[0].dice === "Ciao, sono Jack. Prendi la medicina", APERTE);
    ok("una richiesta sola al server", verifiche().length === 1, verifiche().length);
    chiudiSchermo();
  } catch (e) { ok("la prova arriva in fondo", false, e && e.stack); }
  fine("/c.html");
});
"""

# C. Lo squillo vero (una notifica con Jack aperto davanti): Sfera, anelli, motore condiviso, saluto pronto, «Rispondi»,
#    «Rifiuta», motore a riposo, animazioni spente.
FASE_C = r"""
window.addEventListener("load", async () => {
  try {
    window.JackAnima.qualita = 2;  // come un telefono che ce la fa: la sfera si muove
    ok("senza notifiche non squilla niente, e nessuna richiesta", !document.querySelector(".chiamata") && RICHIESTE.length === 0);
    ok("«chiamata?» senza chiamata: no", (await chiediChiamata()) === false);
    // 1. Squilla
    sw.dispatchEvent(new MessageEvent("message", { data: { tipo: "chiamata", testo: "Prendi la medicina" } }));
    const el = document.querySelector(".chiamata");
    const avatar = el && el.querySelector(".chi-avatar");
    const tela = avatar && avatar.querySelector("canvas");
    ok("§10: al posto della foto c'e' la Sfera", !!tela && !avatar.querySelector("img"), avatar && avatar.innerHTML);
    const lato = avatar.offsetWidth, w = tela.offsetWidth;  // le misure senza l'entrata (scale 1,02)
    ok("la sfera sta nel cerchio di 112 px, col canvas un po' piu' grande per l'alone (124%)", lato === 112 && Math.abs(w - lato * 1.24) <= 1, [lato, w]);
    await aspetta(() => tela.width !== 300, 1500);
    await attesa(150);
    const px = tela.getContext("2d").getImageData(0, 0, tela.width, tela.height).data;
    let pieni = 0;
    for (let i = 3; i < px.length; i += 4) if (px[i] > 0) pieni++;
    ok("la sfera e' disegnata", pieni > 50, pieni);
    const prima = getComputedStyle(avatar, "::before"), dopo = getComputedStyle(avatar, "::after");
    ok("anelli in ::before e ::after: chi-onda, 1,4 s, il secondo dopo 0,7 s",
      prima.animationName === "chi-onda" && prima.animationDuration === "1.4s" && dopo.animationName === "chi-onda" && dopo.animationDelay === "0.7s",
      [prima.animationName, prima.animationDuration, dopo.animationName, dopo.animationDelay]);
    ok("B17: sul cerchio niente piu' ombra animata", getComputedStyle(avatar).animationName === "none" && getComputedStyle(avatar).boxShadow === "none");
    ok("il nome resta sopra l'alone della sfera", getComputedStyle(el.querySelector(".chi-alto strong")).position === "relative");
    await aspetta(() => CONTA.toni >= 4, 1500);
    ok("B17: lo squillo suona sul motore condiviso, senza crearne uno nuovo", CONTA.toni >= 4 && CONTA.motori === 1 && CONTA.ascolto >= 1, CONTA);
    await aspetta(() => PREPARATE.length === 1, 1000);
    ok("B18: la voce del saluto si prepara mentre squilla, una volta", PREPARATE.length === 1 && PREPARATE[0] === "Ciao, sono Jack. Prendi la medicina", PREPARATE);
    ok("b10: «chiamata?» mentre squilla: si'", (await chiediChiamata()) === true);
    // 2. Rispondi
    const a0 = CONTA.audio, s0 = CONTA.ascolto;
    el.querySelector(".chi-rispondi").click();
    ok("conv-b7: nel tocco, prima di ogni attesa, si sbloccano altoparlante e microfono", CONTA.audio === a0 + 1 && CONTA.ascolto === s0 + 1, CONTA);
    ok("subito in linea, gli anelli si fermano", el.classList.contains("in-linea") && getComputedStyle(avatar, "::before").animationName === "none");
    await aspetta(() => APERTE.length === 1, 1000);
    ok("Jack dice il messaggio", APERTE.length === 1 && APERTE[0].dice === "Ciao, sono Jack. Prendi la medicina", APERTE);
    const volo = schermo.querySelector(".voce-sfera").getAnimations();
    const passi = volo[0] ? volo[0].effect.getKeyframes() : [];
    ok("i5: la sfera della chiamata vola al centro (solo transform, 280 ms)",
      volo.length === 1 && volo[0].effect.getTiming().duration === 280 && /translate\(.*scale\(/.test(passi[0] && passi[0].transform) && Object.keys(passi[0]).every((k) => ["transform", "offset", "easing", "composite", "computedOffset"].includes(k)),
      passi);
    await aspetta(() => CONTA.notifiche === 1, 1000);
    ok("b10: rispondendo la notifica si chiude", CONTA.notifiche === 1, CONTA.notifiche);
    ok("b10: «chiamata?» in linea: si'", (await chiediChiamata()) === true);
    await attesa(300);
    ok("lo schermo della chiamata se ne va", !document.querySelector(".chiamata"));
    const t1 = CONTA.toni;
    await attesa(2400);
    ok("risposto, lo squillo tace", CONTA.toni === t1, CONTA.toni - t1);
    chiudiSchermo();
    ok("chiamata finita, «chiamata?»: no", (await chiediChiamata()) === false);
    // 3. Rifiuta
    sw.dispatchEvent(new MessageEvent("message", { data: { tipo: "chiamata", testo: "Sveglia!" } }));
    document.querySelector(".chiamata:not(.via) .chi-rifiuta").click();
    await aspetta(() => CONTA.notifiche === 2 && AVVISI.length === 1, 1000);
    ok("b10: rifiutando, la notifica si chiude e resta il messaggio", CONTA.notifiche === 2 && AVVISI[0] === "Jack: Sveglia!", [CONTA.notifiche, AVVISI]);
    await attesa(300);
    // 4. Il motore a riposo (sospeso): lo squillo lo riprende e suona, un giro solo
    await motore.suspend();
    const t2 = CONTA.toni;
    sw.dispatchEvent(new MessageEvent("message", { data: { tipo: "chiamata", testo: "Terza" } }));
    await aspetta(() => CONTA.toni >= t2 + 4, 1500);
    await attesa(400);
    ok("B17: motore a riposo: lo squillo lo riprende e suona, senza toni doppi", CONTA.toni === t2 + 4 && motore.state === "running", [CONTA.toni - t2, motore.state]);
    // 5. Animazioni spente: anelli fermi ma visibili, sfera ferma, niente volo
    document.documentElement.dataset.animazioni = "off";
    sw.dispatchEvent(new MessageEvent("message", { data: { tipo: "chiamata", testo: "Quarta" } }));
    const vecchia = document.querySelector(".chiamata.via");
    ok("la chiamata di prima, mentre svanisce, non si tocca piu'", !!vecchia && getComputedStyle(vecchia).pointerEvents === "none");
    vecchia.querySelector(".chi-rifiuta").click();
    ok("...e un tocco tardivo su quella non chiude la chiamata nuova", (await chiediChiamata()) === true && !!document.querySelector(".chiamata:not(.via)"));
    const av = document.querySelector(".chiamata:not(.via) .chi-avatar");
    const pf = getComputedStyle(av, "::before"), df = getComputedStyle(av, "::after");
    ok("animazioni spente: gli anelli restano, fermi", pf.animationName === "none" && pf.opacity === "0.6" && df.animationName === "none" && df.opacity === "0.3", [pf.animationName, pf.opacity, df.opacity]);
    ok("...e la sfera c'e' lo stesso (un fotogramma fermo)", !!av.querySelector("canvas"));
    document.querySelector(".chiamata:not(.via) .chi-rispondi").click();
    await aspetta(() => APERTE.length === 2, 1000);
    ok("...e niente volo della sfera", APERTE.length === 2 && schermo.querySelector(".voce-sfera").getAnimations().length === 0, [APERTE.length, schermo.querySelector(".voce-sfera").getAnimations().length]);
    chiudiSchermo();
    delete document.documentElement.dataset.animazioni;
  } catch (e) { ok("la prova arriva in fondo", false, e && e.stack); }
  fine("/d.html?chiamata=" + CODICE + "&risposto=1");
});
"""

# D. Sul computer la notifica toccata lascia solo il messaggio, come prima.
FASE_D = r"""
window.addEventListener("load", async () => {
  try {
    await aspetta(() => AVVISI.length === 1, 2000);
    ok("sul computer la notifica toccata lascia solo il messaggio", AVVISI[0] === "Jack: Prendi la medicina" && !document.querySelector(".chiamata") && APERTE.length === 0, AVVISI);
    ok("...con una richiesta sola", verifiche().length === 1, verifiche().length);
  } catch (e) { ok("la prova arriva in fondo", false, e && e.stack); }
  fine("/e.html");
});
"""

# E. sw.js in un ambito finto (self, clients, registration): la notifica e il tocco; poi, con la pagina vera, la
#    domanda «chiamata?» passa davvero da sw.js a quotidiano.js e ritorno.
FASE_E = r"""
window.addEventListener("load", async () => {
  try {
    const SW = await (await fetchVero("/static/sw.js")).text();
    const io = new EventTarget();
    const mostrate = [], aperte = [];
    let finestre = [];
    io.skipWaiting = () => {};
    io.location = location;
    io.registration = { showNotification: async (titolo, o) => { mostrate.push({ titolo, ...o }); } };
    io.clients = { matchAll: async () => finestre, openWindow: async (u) => { aperte.push(u); }, claim: async () => {} };
    new Function("self", "caches", SW)(io, { keys: async () => [], open: async () => ({}), match: async () => null });
    const finestra = (risponde) => ({
      url: location.origin + "/chat", messaggi: [], fuoco: 0, vie: [],
      postMessage(m, porte) { this.messaggi.push(m); if (risponde !== null && porte && porte[0]) setTimeout(() => porte[0].postMessage(risponde), 5); },
      focus() { this.fuoco++; return Promise.resolve(this); },
      navigate(u) { this.vie.push(u); return Promise.resolve(this); },
    });
    const evento = (tipo, campi) => Object.assign(new Event(tipo), campi);
    const tocca = async (url) => {
      let p = null, chiusa = false;
      io.dispatchEvent(evento("notificationclick", { notification: { data: { url }, close() { chiusa = true; } }, waitUntil(x) { p = x; } }));
      await p;
      return chiusa;
    };
    const muta = finestra(null);
    finestre = [muta];
    const push = [];
    io.dispatchEvent(evento("push", { data: { json: () => ({ titolo: "Jack ti chiama", corpo: "Prendi la medicina", chiamata: true, codice: CODICE }) }, waitUntil(x) { push.push(x); } }));
    await Promise.all(push);
    const n = mostrate[0] || {};
    const url = (n.data && n.data.url) || "";
    ok("b10: la notifica apre la chiamata gia' risposta (&risposto=1)", url === "/chat?chiamata=" + CODICE + "&risposto=1" && n.tag === "jack-chiamata" && n.requireInteraction === true, n);
    ok("...e la pagina aperta lo sa subito", muta.messaggi.some((m) => m.tipo === "chiamata" && m.testo === "Prendi la medicina"), muta.messaggi);
    // 1. Una finestra che squilla gia': solo davanti, niente ricarica e niente secondo squillo.
    const squilla = finestra(true);
    finestre = [squilla];
    ok("toccata, la notifica si chiude", await tocca(url));
    ok("b10: la finestra che squilla gia' viene solo portata davanti", squilla.fuoco === 1 && squilla.vie.length === 0 && aperte.length === 0 && squilla.messaggi.some((m) => m.tipo === "chiamata?"), squilla);
    // 2. Una finestra senza chiamata: ci va la chiamata gia' risposta.
    const libera = finestra(false);
    finestre = [libera];
    await tocca(url);
    ok("una finestra senza chiamata: ci va la chiamata gia' risposta", libera.vie.length === 1 && libera.vie[0] === url && aperte.length === 0, libera);
    // 3. Una pagina che non risponde (addormentata, o vecchia): dopo mezzo secondo, come prima.
    const zitta = finestra(null);
    finestre = [zitta];
    const t0 = performance.now();
    await tocca(url);
    const dt = performance.now() - t0;
    ok("una pagina che non risponde: dopo mezzo secondo la chiamata va li'", zitta.vie.length === 1 && dt >= 450 && dt < 2000, dt);
    // 4. Nessuna finestra: se ne apre una.
    finestre = [];
    await tocca(url);
    ok("nessuna finestra aperta: se ne apre una", aperte.length === 1 && aperte[0] === url, aperte);
    // 5. Le altre notifiche come prima, senza domande alle pagine.
    const altra = finestra(true);
    finestre = [altra];
    await tocca("/chat?scrivi=interrogami");
    ok("le altre notifiche come prima, senza domande alla pagina", altra.messaggi.length === 0 && altra.vie.length === 1, altra);
    // 6. Tutto insieme: sw.js chiede a questa pagina (quotidiano.js) se la chiamata squilla.
    const vera = {
      url: location.href, fuoco: 0, vie: [],
      postMessage(m, porte) { sw.dispatchEvent(new MessageEvent("message", { data: m, ports: porte || [] })); },
      focus() { this.fuoco++; return Promise.resolve(this); },
      navigate(u) { this.vie.push(u); return Promise.resolve(this); },
    };
    finestre = [vera];
    sw.dispatchEvent(new MessageEvent("message", { data: { tipo: "chiamata", testo: "Prendi la medicina" } }));
    ok("(la pagina squilla)", !!document.querySelector(".chiamata"));
    await tocca(url);
    ok("b10: la pagina che squilla risponde a sw.js: davanti, senza ricaricarla", vera.fuoco === 1 && vera.vie.length === 0, vera);
    document.querySelector(".chiamata:not(.via) .chi-rifiuta").click();
    await attesa(300);
    await tocca(url);
    ok("...e senza chiamata ci va quella gia' risposta", vera.vie.length === 1 && vera.vie[0] === url, vera);
  } catch (e) { ok("la prova arriva in fondo", false, e && e.stack); }
  fine("/f.html");
});
"""

# F. app-nuova.js: l'avviso del Jack nuovo per il PC aspetta la fine della chiamata e della conversazione a voce.
FASE_F = r"""
window.pywebview = { api: { finta() {} } };  // il vecchio Jack.exe: non sa dire la sua versione
window.addEventListener("load", async () => {
  try {
    const finta = document.createElement("div");
    finta.className = "chiamata";
    document.body.append(finta);
    await attesa(4800);
    ok("app-nuova: senza chiamata l'avviso ci sarebbe (il controllo e' partito)", RICHIESTE.some((r) => r.url === "/api/versione-app"), RICHIESTE.map((r) => r.url));
    ok("b8: mentre squilla una chiamata l'avviso aspetta", !document.querySelector(".avviso-app"));
    finta.remove();
    document.body.classList.add("voce-attiva");
    await attesa(2500);
    ok("b8: anche durante la conversazione a voce", !document.querySelector(".avviso-app"));
    document.body.classList.remove("voce-attiva");
    await attesa(800);
    ok("b8: finita, ancora un momento", !document.querySelector(".avviso-app"));
    ok("b8: poi l'avviso compare", await aspetta(() => document.querySelector(".avviso-app"), 4000));
  } catch (e) { ok("la prova arriva in fondo", false, e && e.stack); }
  fine(null);
});
"""

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
FASI = {
    "a": ({"fase": "A", "telefono": True}, FASE_A, ["puntini-voce.js", "quotidiano.js"], True),
    "b": ({"fase": "B", "telefono": True, "autoplayNo": True}, FASE_B, ["puntini-voce.js", "quotidiano.js"], False),
    "c": ({"fase": "C", "telefono": True}, FASE_C, ["puntini-voce.js", "quotidiano.js"], False),
    "d": ({"fase": "D", "telefono": False}, FASE_D, ["puntini-voce.js", "quotidiano.js"], False),
    "e": ({"fase": "E", "telefono": True}, FASE_E, ["puntini-voce.js", "quotidiano.js"], False),
    "f": ({"fase": "F", "telefono": False}, FASE_F, ["app-nuova.js"], False),
}


def pagina(chiave):
    conf, prova, script, lenta = FASI[chiave]
    conf = {**conf, "codice": CODICE}
    difesi = "".join(f'<script src="/static/{s}" defer></script>' for s in script)
    immagine = '<img src="/lenta.png" alt="">' if lenta else ""
    return ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>Prova squillo</title><link rel="stylesheet" href="/static/stile-impostazioni.css">'
            f"<script>const CONF = {json.dumps(conf)};\n{COMUNE}</script>{difesi}</head>"
            f'<body style="margin:0;background:#101012">{immagine}'
            f"<script>{prova}</script></body></html>").encode("utf-8")


SERVITI = {"quotidiano.js", "puntini-voce.js", "app-nuova.js", "sw.js", "stile-impostazioni.css"}
ESITI = {}
servita = threading.Event()
finito = threading.Event()


class Gestore(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def manda(self, corpo, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        percorso = urlparse(self.path).path
        if re.fullmatch(r"/[a-f]\.html", percorso):
            servita.set()
            return self.manda(pagina(percorso[1]), "text/html; charset=utf-8")
        if percorso.startswith("/static/") and percorso[8:] in SERVITI:
            nome = percorso[8:]
            tipo = "text/css" if nome.endswith(".css") else "text/javascript"
            return self.manda((STATIC / nome).read_bytes(), tipo + "; charset=utf-8")
        if percorso == "/lenta.png":
            time.sleep(1.5)  # un'immagine lenta: il caricamento della pagina finisce dopo
            return self.manda(PNG, "image/png")
        self.send_error(404)

    def do_POST(self):
        dati = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        fase = (parse_qs(urlparse(self.path).query).get("fase") or ["?"])[0]
        try:
            ESITI[fase] = json.loads(dati.decode("utf-8"))
        except ValueError:
            ESITI[fase] = [{"nome": fase + ": esito leggibile", "ok": False, "extra": dati[:300].decode("utf-8", "replace")}]
        self.send_response(204)
        self.end_headers()
        if fase == "F":
            finito.set()


def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if _pl.Path(scelto).exists() else None
    candidati = []
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            candidati += [_pl.Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe",
                          _pl.Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"]
    candidati += [_pl.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                  _pl.Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for c in candidati:
        if c.exists():
            return str(c)
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"):
        trovato = shutil.which(nome)
        if trovato:
            return trovato
    return None


def chiudi_browser(proc):
    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: la prova nelle pagine vere non e' stata fatta")
elif not quot:
    chk("le pagine di prova hanno quotidiano.js", False)
else:
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8807), Gestore)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Gestore)  # 8807 occupata: una porta libera qualsiasi
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    cartella = _pl.Path(tempfile.mkdtemp(prefix="jack-prova-squillo-"))
    proc = None
    try:
        indirizzo = f"http://127.0.0.1:{server.server_address[1]}/a.html?chiamata={CODICE}&risposto=1&_x=1"
        comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                   "--disable-sync", "--disable-background-networking", "--disable-component-update", "--disable-default-apps",
                   "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
                   "--mute-audio", "--autoplay-policy=no-user-gesture-required",
                   "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",  # nessun sito fuori da questa prova
                   f"--user-data-dir={cartella / 'profilo'}", "--window-size=420,860", indirizzo]
        proc = subprocess.Popen(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=(os.name != "nt"))
        inizio = time.monotonic()
        while not finito.is_set() and time.monotonic() - inizio < 150:
            if not servita.is_set() and (proc.poll() is not None or time.monotonic() - inizio > 45):
                break
            finito.wait(0.25)
        if not servita.is_set():
            # il browser c'e' ma qui non riesce a partire (niente schermo, permessi...): non e' un difetto di Jack
            print("SALTATA  il browser non ha aperto le pagine di prova")
        else:
            for fase in "ABCDEF":
                if fase not in ESITI:
                    chk(f"pagina {fase}: arriva in fondo", False, "nessun esito: la pagina si e' fermata prima?")
                    continue
                for r in ESITI[fase]:
                    chk("pagina " + r["nome"], r["ok"], r.get("extra", ""))
            fatte = sum(len(v) for v in ESITI.values())
            chk("pagine: tutte le prove fatte", fatte >= 60, fatte)
    finally:
        if proc:
            chiudi_browser(proc)
        server.shutdown()
        server.server_close()
        for _ in range(10):
            shutil.rmtree(cartella, ignore_errors=True)
            if not cartella.exists():
                break
            time.sleep(0.5)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
