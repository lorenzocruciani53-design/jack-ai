"""Idea → app online: Jack scrive una piccola app (una pagina HTML con il suo CSS e JS) e la pubblica a un
link che si può mandare a chiunque, anche senza account: /app/<id>.

- Il contenuto sta tra i file di Jack (media.salva_media), che restano salvati anche dopo i riavvii.
- L'indice dei link (id -> proprietario, file, titolo) sta accanto alle preferenze, su una riga di sistema
  che non può essere un account: niente tabelle nuove da creare.
- La pagina pubblica è una cornice di Jack con una barra sottile («Fatta con Jack») e l'app dentro un
  iframe isolato (sandbox senza allow-same-origin): l'app non vede i cookie né l'accesso di chi la apre, e
  la barra non si può togliere dall'app stessa.
- L'app non parla con altri siti (CSP): quello che uno ci scrive resta nel suo browser. E non può chiedere
  password o codici, né fingersi una banca o un marchio.
- Isolata com'è non potrebbe nemmeno ricordare niente: i suoi dati li tiene la cornice (_MEMORIA qui, static/app-online.js di là), quelli
  di ogni app per conto loro, e quando si riapre li ritrova. Le pagine provate in Jack Code ricordano allo stesso modo (in_prova).
"""
from __future__ import annotations

import json
import logging
import re
import secrets
from collections import Counter
from datetime import datetime, timezone
from html import unescape

from . import media, preferenze

log = logging.getLogger(__name__)

SISTEMA = "~app-pubblicate"  # «~» non è ammesso nei nomi utente: la riga non è di nessuno
MASSIMO_BYTE = 400_000
MASSIMO_PER_UTENTE = 20
MASSIMO_TITOLO = 80


class ErroreApp(Exception):
    pass


def _indice() -> dict:
    return preferenze.interni(SISTEMA).get("_app") or {}


def _scrivi(funzione) -> None:
    def cambia(dati: dict) -> None:
        indice = dict(dati.get("_app") or {})
        funzione(indice)
        dati["_app"] = indice
    preferenze.aggiorna_interni(SISTEMA, cambia)


# Le pagine scritte da Jack (app, giochi, siti, inviti) le apre chiunque abbia il link, e quello che uno ci scrive non deve
# partire di nascosto verso un altro sito. Percio' non parlano con nessuno, tranne questi servizi: librerie, caratteri, foto
# libere, mappe, video e dati aperti (meteo, cambi, paesi). Prima di aggiungerne uno la cosa da controllare e' se fa sapere a chi ha
# scritto la pagina che cosa ha ricevuto, o se rimanda dove gli si dice (niente moduli, magazzini, bot o pagine aperte a nome di chiunque).
_LIBRERIE = ("cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com", "esm.sh", "cdn.tailwindcss.com", "code.jquery.com",
             "ajax.googleapis.com", "d3js.org", "cdn.plot.ly", "threejs.org")
_CARATTERI = ("fonts.googleapis.com", "fonts.gstatic.com", "fonts.bunny.net")
_FOTO = ("images.unsplash.com", "picsum.photos", "fastly.picsum.photos", "placehold.co", "upload.wikimedia.org", "flagcdn.com",
         "raw.githubusercontent.com", "images.dog.ceo", "www.themealdb.com", "tile.openstreetmap.org", "*.tile.openstreetmap.org")
_DATI = ("api.open-meteo.com", "geocoding-api.open-meteo.com", "air-quality-api.open-meteo.com", "archive-api.open-meteo.com",
         "api.frankfurter.dev", "api.frankfurter.app", "open.er-api.com", "api.coingecko.com", "restcountries.com", "pokeapi.co",
         "opentdb.com", "api.dictionaryapi.dev", "dog.ceo", "www.themealdb.com", "raw.githubusercontent.com")
_CORNICI = ("www.youtube.com/embed/", "www.youtube-nocookie.com/embed/", "player.vimeo.com/video/", "open.spotify.com/embed/",
            "www.openstreetmap.org/export/", "www.google.com/maps", "www.google.com/maps/", "maps.google.com/maps")


def _https(*gruppi: tuple) -> str:
    return " ".join(f"https://{s}" for g in gruppi for s in g)


# form-action: un modulo gestito dal codice della pagina funziona lo stesso, spedito altrove no.
CSP = (f"default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' data: blob: {_https(_LIBRERIE)}; worker-src data: blob:; "
       f"style-src 'unsafe-inline' data: {_https(_LIBRERIE, _CARATTERI)}; font-src data: {_https(_LIBRERIE, _CARATTERI)}; "
       f"img-src data: blob: {_https(_LIBRERIE, _FOTO)}; media-src data: blob: {_https(_LIBRERIE)}; "
       f"connect-src data: blob: {_https(_LIBRERIE, _DATI)}; frame-src data: blob: {_https(_CORNICI)}; "
       "form-action 'none'; base-uri 'none'")

# La CSP decide che cosa la pagina carica. Chrome, Edge e i telefoni Android, da questa versione, sanno anche chiudere tutto il resto: ogni
# contatto con un sito che non e' nell'elenco, pure dalle cornici che la pagina si crea da sola (Connection-Allowlist). Fermano pero' anche
# un collegamento toccato: li' li apre la cornice di Jack (static/app-online.js), e glielo chiede il pezzo qui sotto, il primo della pagina.
_CHIUDE_DAL = 152
_NON_SERVE = "delete window.RTCPeerConnection;delete window.webkitRTCPeerConnection;"
_COLLEGAMENTI = r"""((prova) => {
const casa = location.origin, qui = location.href.split("#")[0];
const chiedi = (x) => {
  let u;
  try { u = new URL(x, document.baseURI); } catch (e) { return false; }
  if (!/^(?:https?|mailto|tel|sms|geo|whatsapp):$/.test(u.protocol) || (prova ? u.origin === casa : u.href.split("#")[0] === qui)) return false;
  parent.postMessage({ apri: u.href }, casa);
  return true;
};
const verso = (n) => (n.localName === "a" || n.localName === "area") && (n.hasAttribute("href") ? n.getAttribute("href") : n.getAttributeNS("http://www.w3.org/1999/xlink", "href"));
const toccato = (e) => e.composedPath().find((n) => typeof verso(n) === "string");
const ultimo = (e) => {
  const n = !e.defaultPrevented && (e.cancelBubble || e.currentTarget === window) && toccato(e);
  if (n && chiedi(verso(n))) e.preventDefault();
};
for (const tipo of ["click", "auxclick"]) addEventListener(tipo, (e) => {
  if (e.button > 1 || !toccato(e)) return;
  for (const n of e.composedPath()) { n.removeEventListener(tipo, ultimo); n.addEventListener(tipo, ultimo); }
}, true);
const clic = HTMLElement.prototype.click, apre = window.open;
HTMLElement.prototype.click = function () { if (this.isConnected || typeof verso(this) !== "string" || !chiedi(verso(this))) clic.call(this); };
window.open = function (x, ...altro) {
  return x && chiedi(String(x)) ? { closed: false, close() {}, focus() {}, blur() {}, postMessage() {} } : apre.call(window, x, ...altro);
};
})"""  # «ultimo» parla dopo il codice della pagina: se lei ha gia' deciso (preventDefault) non si tocca, se ha fermato l'evento vale lo stesso
# prova: una pagina di un progetto di Code; le altre pagine del progetto le apre lei, alla cornice chiede solo i siti di fuori.
_INIZIO = re.compile(r"(?:\s|\ufeff|<!--(?:(?!-->).)*-->)*<!doctype[^<>]*>", re.I | re.S)

# In una pagina isolata il browser non da' nessuna memoria: toccare localStorage e' un errore, e l'app che salvava qualcosa si fermava li'
# (24/12/2026). Al suo posto ne trova uno che si usa uguale. Una pagina che lo nomina parte quando la cornice le ha dato i suoi dati, un attimo
# dopo, e ogni modifica torna subito alla cornice che la tiene; le altre partono come sempre. sessionStorage dura finche' la pagina e' aperta.
# Scritto senza «?.» e «??»: un telefono di qualche anno fa si fermerebbe qui, e la pagina resterebbe bianca.
_RICORDA = (b"storage", b"localforage", b"persist")  # le stesse parole le cerca «Avvia» (static/code.js)
MASSIMO_RICORDI = 500_000  # caratteri per ogni app: lo stesso numero sta in static/app-online.js
_MEMORIA = r"""((collega, pagina) => {
const casa = location.origin, S = Storage.prototype, dentro = new WeakMap(), oNiente = (v) => (v === undefined ? null : v);
for (const n of ["getItem", "setItem", "removeItem", "clear", "key"]) S[n] = function (...x) { return dentro.get(this)[n](...x); };
Object.defineProperty(S, "length", { get() { return dentro.get(this).quanti(); }, enumerable: true, configurable: true });
const cassetto = (nome, salva) => {
  let dati = new Map();
  const fa = {
    getItem: (k) => oNiente(dati.get(String(k))),
    setItem(k, v) {
      const nuovi = new Map(dati).set(k = String(k), v = String(v));
      if (JSON.stringify([...nuovi]).length > MASSIMO) throw new DOMException("Non c'è più posto per i dati di questa app.", "QuotaExceededError");
      dati = nuovi;
      salva(k, v);
    },
    removeItem: (k) => { if (dati.delete(k = String(k))) salva(k, null); },
    clear: () => { for (const k of [...dati.keys()]) fa.removeItem(k); },
    key: (n) => oNiente([...dati.keys()][n]),
    quanti: () => dati.size,
  };
  const lui = new Proxy(Object.create(S), {
    get: (o, k, io) => (k in o ? Reflect.get(o, k, io) : dati.get(k)),
    set: (o, k, v) => { fa.setItem(k, v); return true; },
    has: (o, k) => k in o || dati.has(k),
    deleteProperty: (o, k) => { fa.removeItem(k); return true; },
    ownKeys: () => [...dati.keys()],
    getOwnPropertyDescriptor: (o, k) => (dati.has(k) ? { value: dati.get(k), writable: true, enumerable: true, configurable: true } : undefined),
  });
  dentro.set(lui, fa);
  Object.defineProperty(window, nome, { get: () => lui, enumerable: true, configurable: true });
  return (coppie) => { const prima = dati; dati = new Map(coppie); return prima; };
};
let tiene = false; // la cornice ha risposto: le modifiche vanno a lei
const riempi = cassetto("localStorage", (k, v) => { if (tiene) parent.postMessage({ ricorda: [k, v] }, casa); });
cassetto("sessionStorage", () => {});
if (!pagina) { collega(); document.currentScript.remove(); return; }
// La stessa app cambiata in un'altra scheda: si aggiorna, e chi ascolta «storage» lo viene a sapere come sempre.
const altrove = (e) => {
  if (e.source !== parent || !e.data || !(e.data.ricordi || e.data.cambiati)) return;
  e.stopImmediatePropagation();
  if (!tiene || !e.data.cambiati) return;
  const prima = riempi(e.data.cambiati), ora = new Map(e.data.cambiati);
  for (const key of new Set([...prima.keys(), ...ora.keys()])) {
    const oldValue = oNiente(prima.get(key)), newValue = oNiente(ora.get(key));
    if (oldValue !== newValue) dispatchEvent(new StorageEvent("storage", { key, oldValue, newValue, url: location.href }));
  }
};
const parti = (apre) => { // apre: la cornice sa aprire anche i collegamenti verso altri siti (static/app-online.js)
  clearInterval(chiede);
  clearTimeout(basta);
  document.open(); // toglie chi ascoltava: si ricomincia da qui
  addEventListener("message", altrove);
  collega(apre);
  document.write(pagina);
  document.close();
};
const chiedi = () => parent.postMessage({ ricordi: location.pathname, resto: location.search + location.hash }, casa);
addEventListener("message", (e) => {
  if (e.source !== parent || !e.data || !Array.isArray(e.data.ricordi)) return;
  riempi(e.data.ricordi);
  tiene = true;
  parti(e.data.apre);
});
// Senza una cornice che risponda (un browser vecchio, che l'ha aperta da sola) parte lo stesso, e ricorda finche' resta aperta.
const chiede = setInterval(chiedi, 150), basta = setTimeout(parti, parent === window ? 0 : 6000);
chiedi();
})""".replace("MASSIMO", str(MASSIMO_RICORDI))


def usa_memoria(contenuto: bytes) -> bool:
    """La pagina, o un suo script, nomina localStorage o chi lo usa per lei. Cercato cosi' un file da un milione di caratteri costa un millesimo di secondo."""
    minuscolo = contenuto.lower()
    return any(p in minuscolo for p in _RICORDA)


def _con_la_memoria(testo: str, ricorda: bool, collega: str, prima: str = "") -> str:
    """La pagina con _MEMORIA subito dopo il doctype. ricorda: la usa, quindi arriva scritta tra virgolette e parte quando ha i suoi dati.
    collega: la funzione da eseguire appena prima; prima: uno script per conto suo, davanti a tutto."""
    inizio = _INIZIO.match(testo)
    da = inizio.end() if inizio else 0
    scritta = json.dumps(testo.lstrip("\ufeff \t\r\n"), ensure_ascii=False).replace("<", "\\u003c") if ricorda else '""'
    return f"{testo[:da]}{prima}<script>{_MEMORIA}({collega}, {scritta})</script>{'' if ricorda else testo[da:]}"


def in_prova(html: bytes) -> bytes:
    """Una pagina che usa la memoria, provata in Jack Code prima di metterla online. Libera come le altre anteprime: qui trova solo i suoi dati."""
    return _con_la_memoria(html.decode("utf-8", "replace"), True, f"(apre) => {{ if (apre) {_COLLEGAMENTI}(true); }}").encode()


def da_aprire(html: bytes, browser: str, indirizzo: str) -> tuple[bytes, dict[str, str]]:
    """(la pagina, le intestazioni in piu') per chi la apre con quel browser. indirizzo: il suo, senza https://; cosi' «Ricomincia» la ricarica."""
    versione = re.search(r"Chrom(?:e|ium)/(\d+)", browser)
    chiude = bool(versione) and int(versione[1]) >= _CHIUDE_DAL
    # _NON_SERVE per conto suo: vale in ogni browser, anche in uno che non capisse il resto. E di nuovo quando la pagina va in scena da capo.
    pagina = _con_la_memoria(html.decode("utf-8", "replace"), usa_memoria(html), f"() => {{{_NON_SERVE}{_COLLEGAMENTI + '();' if chiude else ''}}}",
                             f"<script>{_NON_SERVE}document.currentScript.remove()</script>").encode()
    if not chiude:
        return pagina, {}
    siti = [f"https://{s}{'' if '/' in s else '/'}{'' if '/' in s and not s.endswith('/') else '*'}"
            for s in dict.fromkeys(_LIBRERIE + _CARATTERI + _FOTO + _DATI + _CORNICI)]
    if re.fullmatch(r"[\w.-]+(?::\d+)?/[\w./-]+", indirizzo):
        siti += [f"https://{indirizzo}", f"http://{indirizzo}"]
    elenco = " ".join(f'"{s}"' for s in siti)
    return pagina, {"Connection-Allowlist": f"({elenco});redirects=allow"}


# I controlli qui sotto leggono pagine scritte da chiunque: nelle espressioni niente «[^>]*» o «.*?» che da ogni campo arrivano in fondo alla
# pagina, se no una pagina di soli «<input» tiene fermo Jack per minuti (test_pagine_chiuse.py le prova tutte).
_SPAZI = re.compile(r"\s+")

# Dove una pagina carica o manda qualcosa da sola (i collegamenti da toccare, <a href>, non contano).
_SI_COLLEGA = re.compile(r"""(?:
      \b(?:src|srcset|poster|formaction)\s*=\s*["'`]?\s*
    | <(?:link|image|use)\b[^<>]*?\bhref\s*=\s*["']?\s* | <form\b[^<>]*?\baction\s*=\s*["']?\s* | <object\b[^<>]*?\bdata\s*=\s*["']?\s*
    | (?<!new[ ])(?<![\w.])url\(\s*["']? | @import\s+["'] | \bfrom\s+["']
    | (?:\b(?:fetch|sendBeacon|WebSocket|EventSource|Worker|importScripts|import|Audio|getJSON|axios(?:\.\w+)?)|\$\.\w+)\s*\(\s*["'`]
    | \.open\s*\(\s*["'`](?:GET|POST|PUT|PATCH|DELETE|HEAD)["'`]\s*,\s*["'`]
    | \b(?:const|let|var)\s+\w{0,30}(?:api|endpoint|webhook|server)\w{0,30}\s*=\s*["'`]
    )(?:(?:https?|wss?):)?//([\w.-]+)""", re.I | re.X)
_LINK, _REL = re.compile(r"<link\b[^<>]*>", re.I), re.compile(r"""\brel\s*=\s*["']?([^"'<>]*)""", re.I)
_ANTICIPA = {"preconnect", "dns-prefetch", "prefetch", "prerender"}
_INNOCUI = _ANTICIPA | {"canonical", "alternate", "author", "license", "me"}
_CONOSCIUTI = frozenset(s.split("/")[0] for s in _LIBRERIE + _CARATTERI + _FOTO + _DATI + _CORNICI) | {"www.w3.org"}
COSA_ARRIVA = ("Vanno bene solo: librerie da jsdelivr, unpkg o cdnjs; caratteri di Google; foto da images.unsplash.com, picsum.photos o "
               "Wikimedia; mappe OpenStreetMap o Google; video YouTube e Vimeo in una cornice; meteo da api.open-meteo.com, cambi da "
               "api.frankfurter.dev, criptovalute da api.coingecko.com, paesi da restcountries.com.")


def _che(link: str) -> set[str]:
    """A che cosa serve un <link>: le parole del suo rel."""
    rel = _REL.search(link)
    return set(rel[1].lower().split()) if rel else set()


def fuori(html: str) -> list[str]:
    """I siti a cui la pagina prova a collegarsi da sola e che non sono tra quelli permessi: online quei pezzi non arrivano. Serve a
    dirlo a chi la scrive prima di metterla online (ai_router), non a proteggere: a quello pensa la CSP."""
    pagina = _LINK.sub(lambda m: "" if _che(m[0]) & _INNOCUI else m[0], _SPAZI.sub(" ", html or ""))
    trovati = {s.lower().rstrip(".") for s in _SI_COLLEGA.findall(pagina)}
    return sorted(s for s in trovati if "." in s and s not in _CONOSCIUTI and not s.endswith(".tile.openstreetmap.org"))


# Un'AI che si interrompe mentre scrive consegna meta' pagina senza dirlo (24/12/2026: quella di riserva si ferma a mille caratteri, in mezzo agli
# stili, e dichiara di aver finito). Si vede solo dalla pagina: qualcosa e' rimasto aperto, o manca la chiusura.
_APRE, _FINE_TAG = re.compile(r"<(?:(!--)|(/?)([a-z][^\s/>]*))", re.I), re.compile(r"""=\s*(["'])|>""")
_SOLO_TESTO = {n: re.compile(rf"</{n}[\s/>]", re.I) for n in ("script", "style", "textarea", "title")}
_SCATOLE = ("div", "main", "section", "article", "header", "footer", "nav", "aside", "form", "ul", "ol", "table", "button", "select", "svg", "h1", "h2", "h3")


def a_meta(html: str) -> str:
    """Che cosa manca a una pagina che si ferma a meta' («la chiusura </style>»); "" se e' intera."""
    da, visti = 0, Counter()
    while m := _APRE.search(html, da):
        if m[1]:
            da = html.find("-->", m.start() + 2) + 3
            if da < 3:
                return "la fine di un commento"
            continue
        nome, da = m[3].lower(), m.end()
        while (fine := _FINE_TAG.search(html, da)) and fine[1]:  # un «>» tra le virgolette di un attributo non chiude niente
            da = html.find(fine[1], fine.end()) + 1
            if not da:
                break
        if not fine or not da:
            return f"la fine di <{nome[:20]}"
        da = fine.end()
        visti[m[2] + nome] += 1
        if not m[2] and nome in _SOLO_TESTO:
            chiude = _SOLO_TESTO[nome].search(html, da)
            if not chiude:
                return f"la chiusura </{nome}>"
            da = chiude.start()
    if visti["html"] or visti["body"]:
        return "" if visti["/html"] or visti["/body"] else "la chiusura </html>"
    return next((f"la chiusura </{n}>" for n in _SCATOLE if visti[n] > visti["/" + n]), "")  # un pezzo di pagina, senza <html>


# Banche, enti e marchi: una pagina fatta con Jack non puo' presentarsi come loro. Nel nome di un sito vivo (siti_vivi.py), che
# raccoglie nomi e telefoni, non ci possono stare; in un'app solo se chiede di entrare: «Commissioni PayPal» e' un'app come un'altra.
FINGE = re.compile(
    r"\b(?:inps|inail|agenzia delle entrate|poste ?italiane|poste ?pay|spid|pago ?pa|carabinieri|polizia|questura|guardia di finanza|ministero|prefettura|"
    r"intesa ?san ?paolo|unicredit|banco bpm|bper|monte dei paschi|fineco|mediolanum|ing direct|banca d.?italia|revolut|paypal|satispay|nexi|"
    r"mastercard|american express|binance|coinbase|amazon|netflix|facebook|instagram|whatsapp|tiktok|microsoft|google|icloud|dhl|bartolini|fedex)\b", re.I)
_FINGE_ENTRARE = re.compile(
    FINGE.pattern + r"|\b(?:jack|bancoposta|poste|bnl|n26|isybank|credem|widiba|cr[eé]dit agricole|findomestic|banca \w+|apple id|outlook|gmail|ebay|vinted|"
    r"booking|airbnb|spotify|steam|roblox|epic games|playstation|discord|telegram|snapchat|metamask|ledger|trezor|trust wallet|kraken|bybit|"
    r"enel|vodafone|windtre|iliad|fastweb|agenzia entrate|equitalia|fascicolo sanitario|visa|gls|ups|sda|brt)\b", re.I)
_CAMPO = re.compile(r"""<textarea\b|<input\b(?![^<>]*\btype\s*=\s*["']?(?:button|submit|reset|checkbox|radio|range|color|file|image|hidden))""", re.I)
_ENTRA = re.compile(
    r"\b(?:accedi (?:al tuo|alla tua|con (?:il tuo|la tua|le tue))|area (?:clienti|riservata)|accesso (?:clienti|area)|codice (?:cliente|titolare)|"
    r"numero (?:del |di )?conto|iban|(?:verifica|conferma|aggiorna|convalida|sblocca|riattiva|ripristina) (?:la tua |il tuo |i tuoi |le tue |l.)"
    r"(?:identit[aà]|account|conto|dati|credenziali|carta|profilo|accesso)|(?:log ?in|sign ?in) to your|"
    r"(?:verify|confirm|unlock|update|restore) your (?:account|identity|card|details|payment|wallet))\b", re.I)
_ACCEDI_A = re.compile(r"\b(?:accedi (?:a|al|alla|con)|(?:log ?in|sign ?in) (?:to|with))\s+([\w ]{2,30})", re.I)
# I codici che non si danno a nessuno. Si guarda dove si scrive (il campo e la sua etichetta), non il testo: un quiz sulle truffe che
# dice «non dare mai il CVV» resta libero, e cosi' il portatessere col «Numero carta».
_SEGRETO = (r"(?:cvv2?|cc-(?:csc|number)|codice (?:di sicurezza|segreto) (?:della |del )?(?:tua |tuo )?(?:carta|bancomat)|"
            r"pin (?:della |del )?(?:tua |tuo )?(?:carta|bancomat)|(?:codice )?otp|seed[ -]?phrase|recovery[ -]?phrase|frase di recupero)")


_SEGNAPOSTO = re.compile(r"""placeholder["']? ?[:=] ?["'`][^"'`]{0,40}$""")


def _chiede(cosa: str):
    """Un campo che chiede proprio quello: nei suoi attributi, nella sua etichetta o nel segnaposto messo dal codice. Si parte dalla parola e si
    guarda che cosa ha davanti. Il testo e' quello di _in_chiaro."""
    parola = re.compile(rf"(?<![a-z0-9]){cosa}(?![a-z0-9])")

    def trova(testo: str) -> bool:
        for m in parola.finditer(testo):
            qui = m.start()
            campo = max(testo.rfind(c, max(0, qui - 1500), qui) for c in ("<input", "<textarea"))
            if campo >= 0 and testo.find(">", campo, qui) < 0:
                return True
            etichetta = testo.rfind("<label", max(0, qui - 700), qui)
            dopo = testo.find(">", etichetta, qui) if etichetta >= 0 else -1
            if dopo >= 0 and testo.find("</label", dopo, qui) < 0 and len(re.sub(r"<[^<>]*>", "", testo[dopo + 1:qui])) <= 200:
                return True
            if _SEGNAPOSTO.search(testo[max(0, qui - 70):qui]):
                return True
        return False
    return trova


def _in_chiaro(html: str) -> str:
    """La pagina come la legge il browser: le lettere scritte in codice (&#112;) tornano lettere, uno spazio solo, tutto minuscolo."""
    html = re.sub(r"&#(x?)0+(?=[0-9a-f])", r"&#\1", html, flags=re.I)
    return _SPAZI.sub(" ", unescape(re.sub(r"&#x?[0-9a-f]{9,};?", " ", html, flags=re.I))).lower()


_CHIEDE_SEGRETI, _CHIEDE_CVC, _CHIEDE_PW = _chiede(_SEGRETO), _chiede("cvc2?"), _chiede("password")
_DI_CARTA = re.compile(r"numero (?:della |di )?carta|card number|carta di credito|credit card|\bmm ?/ ?(?:aa|yy)", re.I)
_TITOLO = re.compile(r"<(/?)(?:title|h1|h2)\b[^<>]*>")


def _sembra_truffa(titolo: str, testo: str) -> bool:
    """Chiede i codici di una carta o di un portafoglio, o finge di essere una banca, un ente, un marchio (o Jack) e chiede di entrare.
    Il testo e' quello di _in_chiaro."""
    if not _CAMPO.search(testo):
        return False
    if _CHIEDE_SEGRETI(testo) or (_CHIEDE_CVC(testo) and _DI_CARTA.search(testo)):
        return True
    pezzi = _TITOLO.split(testo)  # testo, «/» se chiude, testo, ...
    in_grande = " ".join([titolo, *(re.sub(r"<[^<>]*>", " ", pezzi[i + 1][:300]) for i in range(1, len(pezzi), 2) if not pezzi[i])])
    return bool(_FINGE_ENTRARE.search(in_grande) and (_ENTRA.search(testo) or _CHIEDE_PW(testo)
                                                      or any(_FINGE_ENTRARE.search(a) for a in _ACCEDI_A.findall(testo))))


_CHIEDE_PASSWORD = re.compile(
    r"""\btype\s*=\s*["']?password\b|autocomplete\s*=\s*["']?(?:current|new)-password|\btype["']?\s*[:=]\s*["']password["']|"""
    r"""setAttribute\(\s*["']type["']\s*,\s*["']password|text-security\s*:""", re.I)


def _pulisci_html(html: str, titolo: str = "") -> str:
    html = (html or "").strip()
    if html.startswith("```"):  # a volte l'AI lo incarta in un blocco di codice
        html = html.split("\n", 1)[1] if "\n" in html else ""
        html = html.rsplit("```", 1)[0].strip()
    if not html:
        raise ErroreApp("Manca il codice della pagina.")
    if len(html.encode("utf-8")) > MASSIMO_BYTE:
        raise ErroreApp(f"La pagina è troppo grande (massimo {MASSIMO_BYTE // 1000} KB): semplificala.")
    chiaro = _in_chiaro(html)
    if _CHIEDE_PASSWORD.search(chiaro):
        # Una pagina che chiede password sul dominio di Jack e' il modo piu' facile per truffare qualcuno.
        raise ErroreApp("Le app pubblicate non possono chiedere password: togli il campo password (per un accesso "
                        "finto di prova usa un campo di testo normale).")
    if _sembra_truffa(titolo, chiaro):
        raise ErroreApp("Questa pagina non si può mettere online: chiede dati di carte o codici segreti, o sembra il sito di una banca, di un ente o di un marchio famoso.")
    if manca := a_meta(html):  # Jack se n'e' gia' accorto, e sa che cosa manca (ai_router._pagina_a_meta): questa la leggerebbe una persona
        log.warning("App online: pagina arrivata a meta', manca %s", manca)
        raise ErroreApp("Non è andata: riprova tra poco.")
    # «Preparati a quel sito»: solo un invito ad andare piu' veloci. Verso un sito che poi non arriverebbe non serve a niente.
    html = _LINK.sub(lambda m: "" if _che(m[0]) & _ANTICIPA and any(s.lower() not in _CONOSCIUTI for s in re.findall(r"//([\w.-]+)", m[0])) else m[0], html)
    if "<html" not in html.lower() and "<body" not in html.lower():
        html = f"<!DOCTYPE html>\n<html lang=\"it\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"></head><body>\n{html}\n</body></html>"
    return html


def pubblica(username: str, titolo: str, html: str, app_id: str = "") -> dict:
    """Pubblica una pagina nuova, o una nuova versione di una già pubblicata (stesso link)."""
    titolo = " ".join((titolo or "").split())[:MASSIMO_TITOLO] or "App fatta con Jack"
    html = _pulisci_html(html, titolo)
    indice = _indice()
    if app_id:
        voce = indice.get(app_id)
        if not voce or voce["u"] != username:
            raise ErroreApp("Non trovo quella app tra le tue.")
    elif sum(1 for v in indice.values() if v["u"] == username) >= MASSIMO_PER_UTENTE:
        raise ErroreApp(f"Hai già {MASSIMO_PER_UTENTE} app online: ritirane una prima di pubblicarne un'altra.")
    file = media.salva_media(username, "text/plain", html.encode("utf-8")).rsplit("/", 1)[-1]
    app_id = app_id or secrets.token_urlsafe(8).replace("-", "x").replace("_", "y")
    adesso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    vecchi: list[str] = []

    def metti(ind: dict) -> None:
        prima = ind.get(app_id) or {}
        if prima.get("f") and prima["f"] != file:
            vecchi.append(prima["f"])
        ind[app_id] = {"u": username, "f": file, "t": titolo, "c": prima.get("c", adesso), "m": adesso}
    try:
        _scrivi(metti)
    except Exception:
        _butta(username, [file])  # l'indice non si e' scritto: la pagina appena salvata non resta li' per niente
        raise
    _butta(username, vecchi)  # la versione di prima non serve piu': non resta a occupare lo spazio dell'utente
    return {"id": app_id, "titolo": titolo, "url": f"/app/{app_id}"}


def _butta(username: str, file: list[str]) -> None:
    """Cancella le pagine che non servono piu' (la versione di prima, un'app ritirata). Se non ci riesce pazienza:
    l'app funziona lo stesso, resta solo un file in piu'."""
    if not file:
        return
    try:
        media.elimina_media(username, file)
    except Exception as exc:  # noqa: BLE001
        log.warning("App online: pagina vecchia non cancellata: %r", exc)


def di_chi(app_id: str) -> str:
    return (_indice().get(app_id or "") or {}).get("u") or ""


def leggi(app_id: str) -> tuple[str, bytes] | None:
    """(titolo, html) di un'app pubblicata, o None. Quelle di un account sospeso non si aprono (gestione.py)."""
    from . import users
    voce = _indice().get(app_id or "")
    if not voce or users.bloccato_da_poco(voce["u"]):
        return None
    trovato = media.ottieni_media(voce["f"])
    if not trovato:  # ripubblicata proprio in questo istante: la versione di prima non c'e' piu', si prende la nuova
        nuova = _indice().get(app_id) or {}
        if nuova.get("f") and nuova["f"] != voce["f"]:
            voce, trovato = nuova, media.ottieni_media(nuova["f"])
    return (voce["t"], trovato[1]) if trovato else None


def elenca(username: str) -> list[dict]:
    return sorted(({"id": k, "titolo": v["t"], "url": f"/app/{k}", "aggiornata": v["m"]}
                   for k, v in _indice().items() if v["u"] == username), key=lambda x: x["aggiornata"], reverse=True)


def ritira(username: str, app_id: str) -> bool:
    voce = _indice().get(app_id or "")
    if not voce or voce["u"] != username:
        return False
    tolte: list[dict] = []
    _scrivi(lambda ind: tolte.append(ind.pop(app_id, None) or {}))
    _butta(username, [t["f"] for t in tolte if t.get("f")])  # ritirata: via anche la pagina, non solo il link
    return True


def ritira_tutte(username: str) -> None:
    """Quando l'account viene eliminato."""
    _scrivi(lambda ind: [ind.pop(k) for k in [k for k, v in ind.items() if v["u"] == username]])


def descrivi_per_jack(username: str, base: str) -> str:
    app = elenca(username)
    if not app:
        return "Non hai app online."
    return "\n".join(f"- [{a['id']}] {a['titolo']}: {base}{a['url']}" for a in app)
