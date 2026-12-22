"""Il browser di Jack (21/12): Jack usa i siti SENZA muovere il mouse e la tastiera veri.

Apre Chrome (o Edge, che su Windows c'e' sempre) con un profilo tutto suo, separato da quello dell'utente, e lo
comanda «da dentro» come fanno gli strumenti per sviluppatori (Chrome DevTools Protocol): clic, scrittura,
scorrimento e lettura della pagina arrivano alla pagina, non al cursore. Per questo:
- l'utente intanto puo' continuare a lavorare in un'altra finestra;
- piu' «mani» lavorano insieme, ognuna nella sua finestra (una per sito), disposte affiancate sullo schermo;
- ogni mano ha una freccia col suo colore e il suo nome nella cornice di Jack (cornice.frecce), che sparisce quando
  l'utente prende il mouse; mentre l'utente usa mouse e tastiera le mani aspettano (mano.aspetta_squadra).

Piu' chat insieme (22/12/2026): ognuna ha le sue mani, coi suoi numeri. La «mano 1» di una non apre i siti nella finestra
della «mano 1» di un'altra, e una chat che finisce chiude solo le sue finestre. Le finestre si aprono senza prendere la
tastiera a chi sta scrivendo. Il browser si spegne quando non ha piu' finestre, chiunque le abbia chiuse.

Sicurezza: il browser ascolta solo su 127.0.0.1, su una porta scelta a caso, ha un profilo suo (Chrome dalla 136 non
permette di comandare il profilo normale: e' una protezione) e si chiude quando non ci sono piu' mani. Jack non
scrive password e non risolve le verifiche «non sono un robot»: le lascia all'utente. Gli accessi ai siti li fa
l'utente la prima volta nella finestra di Jack e restano nel profilo di Jack.

Solo libreria standard + websockets (come agente_pc): finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote_plus

from . import cornice, insieme, mano, turno_schermo

ATTESA_PAGINA = 15        # secondi per caricare una pagina
MASSIMO_ELEMENTI = 60
MASSIMO_DOPO = 35         # dopo un'azione l'elenco e' piu' corto
MASSIMO_TESTO = 12000
MASSIMO_MANI = 20
PER_MONITOR = 6           # finestre affiancate sullo schermo: oltre, le altre mani lavorano in finestre dietro
VIVE = 120                # secondi: una mano ferma da piu' di cosi' non ha piu' la freccia sullo schermo

_LOCK = threading.RLock()
_STATO: dict = {"loop": None, "cdp": None, "processo": None, "controllo": None}
_MANI: dict[str, dict] = {}  # di tutte le chat: la chiave la fa _chiave


class ErroreBrowser(Exception):
    pass


class Fermato(Exception):
    pass


# ------------------------------------------------------------------ trovare e avviare il browser

def _candidati() -> list[str]:
    if os.environ.get("JACK_BROWSER"):
        return [os.environ["JACK_BROWSER"]]
    if os.name == "nt":
        basi = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        return [str(Path(b) / p) for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")
                for b in basi if b]
    if sys.platform == "darwin":
        return ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    return [p for p in (shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")) if p]


def trova_browser() -> str:
    return next((p for p in _candidati() if Path(p).exists()), "")


def _profilo() -> Path:
    from .pc_strumenti import cartella_dati
    return cartella_dati() / "browser"


def _indirizzo_attivo(profilo: Path) -> str:
    """L'indirizzo di controllo del browser di Jack gia' acceso (file DevToolsActivePort nel suo profilo)."""
    try:
        righe = (profilo / "DevToolsActivePort").read_text(encoding="utf-8").split()
        return f"ws://127.0.0.1:{int(righe[0])}{righe[1]}" if len(righe) >= 2 else ""
    except (OSError, ValueError):
        return ""


def _loop() -> asyncio.AbstractEventLoop:
    """Un filo a parte con il suo ciclo asyncio: tiene il collegamento col browser per tutte le richieste (che
    arrivano ognuna nel suo filo, anche insieme)."""
    loop = _STATO["loop"]
    if loop is None or not loop.is_running():
        loop = asyncio.new_event_loop()
        threading.Thread(target=loop.run_forever, daemon=True, name="jack-browser").start()
        _STATO["loop"] = loop
    return loop


class _Cdp:
    """Il collegamento col browser: una richiesta numerata, una risposta con lo stesso numero."""

    def __init__(self, ws) -> None:
        self.ws, self.n, self.attese, self.chiuso = ws, 0, {}, False
        self.chiuse: set[str] = set()   # finestre chiuse dall'utente
        self.lettore = asyncio.ensure_future(self._leggi())

    async def _leggi(self) -> None:
        try:
            async for testo in self.ws:
                d = json.loads(testo)
                if "id" in d:
                    attesa = self.attese.pop(d["id"], None)
                    if attesa and not attesa.done():
                        attesa.set_result(d)
                elif d.get("method") in ("Target.targetDestroyed", "Target.detachedFromTarget"):
                    p = d.get("params") or {}
                    self.chiuse.add(str(p.get("targetId") or p.get("sessionId") or ""))
                    _controlla_tra_poco()
        except Exception:  # noqa: BLE001 - browser chiuso o collegamento perso
            pass
        finally:
            self.chiuso = True
            for attesa in self.attese.values():
                if not attesa.done():
                    attesa.set_exception(ErroreBrowser("Il browser di Jack si è chiuso."))

    async def manda(self, metodo: str, params: dict | None = None, sessione: str = "", attesa: float = 30) -> dict:
        if self.chiuso:
            raise ErroreBrowser("Il browser di Jack si è chiuso.")
        self.n += 1
        numero = self.n
        futuro = asyncio.get_running_loop().create_future()
        self.attese[numero] = futuro
        messaggio = {"id": numero, "method": metodo, "params": params or {}}
        if sessione:
            messaggio["sessionId"] = sessione
        await self.ws.send(json.dumps(messaggio))
        try:
            d = await asyncio.wait_for(futuro, attesa)
        finally:
            self.attese.pop(numero, None)
        if "error" in d:
            raise ErroreBrowser(str((d["error"] or {}).get("message") or d["error"]))
        return d.get("result") or {}


async def _collega(indirizzo: str) -> _Cdp:
    import websockets
    ws = await websockets.connect(indirizzo, max_size=64 * 2**20, ping_interval=None, open_timeout=10)
    cdp = _Cdp(ws)
    await cdp.manda("Target.setDiscoverTargets", {"discover": True})
    return cdp


def _sincrono(coro, attesa: float = 60):
    return asyncio.run_coroutine_threadsafe(coro, _loop()).result(attesa)


@contextmanager
def _da_soli(secondi: float = 30):
    """Accendere il browser, aprirci una finestra e spegnerlo quando e' vuoto: una cosa alla volta, anche fra due Jack accesi
    sullo stesso PC (usano lo stesso browser). Mai con _LOCK gia' in mano: prima questo, poi quello."""
    lucchetto = turno_schermo.Lucchetto(_profilo().with_name("browser.turno"))
    fine = time.time() + secondi
    while not lucchetto.prendi():
        if time.time() > fine:
            raise ErroreBrowser("Il browser di Jack si sta aprendo o chiudendo per un altro lavoro: riprova tra poco.")
        time.sleep(0.1)
    try:
        yield
    finally:
        lucchetto.lascia()


def _collegati_a_quello_acceso() -> _Cdp | None:
    """Il collegamento col browser di Jack gia' acceso (da questo Jack, da un altro o da uno di prima); None = e' spento."""
    cdp = _STATO["cdp"]
    if cdp and not cdp.chiuso:
        return cdp
    _MANI.clear()
    indirizzo = os.environ.get("JACK_BROWSER_WS", "") or _indirizzo_attivo(_profilo())  # le prove: un browser finto
    if not indirizzo:
        return None
    try:
        _STATO["cdp"] = _sincrono(_collega(indirizzo), 15)
    except Exception:  # noqa: BLE001 - era rimasto il file di un browser chiuso
        return None
    return _STATO["cdp"]


def _avvia() -> _Cdp:
    """Il browser di Jack, acceso e collegato (se serve lo accende). Con _da_soli() e _LOCK in mano."""
    cdp = _collegati_a_quello_acceso()
    if cdp:
        return cdp
    _STATO["cdp"] = _sincrono(_collega(_accendi(_profilo())), 20)
    return _STATO["cdp"]


def _ancora_acceso(profilo: Path) -> bool:
    """Un browser sta usando quel profilo? (Il file lo toglie il sistema quando il browser finisce, anche male.)"""
    return (profilo / "lockfile").exists() if os.name == "nt" else os.path.lexists(profilo / "SingletonLock")


def _aspetta_che_si_chiuda(profilo: Path) -> None:
    """Il browser di prima puo' metterci un po' a chiudersi: finche' tiene il profilo, quello nuovo non parte."""
    vecchio, fine = _STATO["processo"], time.time() + 8
    while _ancora_acceso(profilo) and time.time() < fine:
        time.sleep(0.1)
    if _ancora_acceso(profilo) and vecchio and vecchio.poll() is None:
        vecchio.kill()  # l'aveva acceso questo Jack, e gli aveva gia' chiesto di chiudersi
        fine = time.time() + 4
        while _ancora_acceso(profilo) and time.time() < fine:
            time.sleep(0.1)


def _accendi(profilo: Path) -> str:
    """Accende il browser di Jack e ne ritorna l'indirizzo di controllo."""
    eseguibile = trova_browser()
    if not eseguibile:
        raise ErroreBrowser("Su questo PC non trovo né Chrome né Edge: per il browser di Jack ne serve uno. "
                            "Usa pc_apri, oppure chiedi all'utente di installare Chrome.")
    profilo.mkdir(parents=True, exist_ok=True)
    _aspetta_che_si_chiuda(profilo)
    # Senza la finestra vuota dell'avvio: prendeva la tastiera a chi stava scrivendo e restava li'. Se un browser cosi' non
    # parte, si accende come prima.
    for inizio in ("--no-startup-window", "about:blank"):
        try:
            (profilo / "DevToolsActivePort").unlink(missing_ok=True)
        except OSError:
            pass
        processo = _STATO["processo"] = subprocess.Popen(
            [eseguibile, f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1",
             "--no-first-run", "--no-default-browser-check",
             # le finestre coperte da altre non rallentano: le mani lavorano anche dietro
             "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", "--disable-background-timer-throttling",
             "--disable-features=Translate",  # niente fumetto «Tradurre la pagina?» sopra la pagina
             "--hide-crash-restore-bubble",   # ne' «Ripristinare le pagine?» dopo che il PC si e' spento di colpo
             inizio],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fine = time.time() + 20
        while time.time() < fine and processo.poll() is None:
            time.sleep(0.1)
            if indirizzo := _indirizzo_attivo(profilo):
                return indirizzo
        if processo.poll() is None:
            raise ErroreBrowser("Il PC è lento e il browser di Jack non è ancora pronto: riprova tra qualche secondo.")
        if _ancora_acceso(profilo):  # ha passato la mano a quello di prima, che non ha ancora finito
            raise ErroreBrowser("Il browser di Jack di prima si sta ancora chiudendo: riprova tra qualche secondo.")
    raise ErroreBrowser("Il browser di Jack non si è acceso: riprova, o usa pc_apri.")


def _cdp(metodo: str, params: dict | None = None, sessione: str = "", attesa: float = 30) -> dict:
    cdp = _STATO["cdp"]
    if not cdp or cdp.chiuso:
        raise ErroreBrowser("Il browser di Jack è chiuso: apri di nuovo la pagina con pc_browser_apri.")
    return _sincrono(cdp.manda(metodo, params, sessione, attesa), attesa + 5)


def _js(m: dict, codice: str, attesa: float = 20):
    r = _cdp("Runtime.evaluate", {"expression": codice, "returnByValue": True, "awaitPromise": True}, m["sessione"], attesa)
    if r.get("exceptionDetails"):
        raise ErroreBrowser("La pagina non si lascia leggere in questo momento: riprova tra poco.")
    return (r.get("result") or {}).get("value")


# ------------------------------------------------------------------ le mani (una finestra ciascuna)

def nome_mano(m) -> str:
    cifre = re.sub(r"\D", "", str(m or "1"))
    n = min(MASSIMO_MANI, max(1, int(cifre or 1)))
    return f"m{n}"


def _chiave(nome: str) -> str:
    """La mano di questa chat: la «mano 1» di un'altra e' un'altra finestra."""
    chat = insieme.chat_adesso()
    return f"{chat}/{nome}" if chat else nome


def _di_questa_chat() -> list[dict]:
    chat = insieme.chat_adesso()
    return sorted((m for m in list(_MANI.values()) if m["chat"] == chat), key=lambda m: m["numero"])


def _colore(numero: int) -> str:
    """Quello del suo numero; se ce l'ha gia' la mano di un'altra chat, il primo libero."""
    usati = {m["colore"] for m in _MANI.values() if _viva(m)}
    suo = cornice.COLORI_MANI[(numero - 1) % len(cornice.COLORI_MANI)]
    return suo if suo not in usati else next((c for c in cornice.COLORI_MANI if c not in usati), suo)


def _viva(m: dict) -> bool:
    cdp = _STATO["cdp"]
    return bool(cdp and not cdp.chiuso and m["target"] not in cdp.chiuse and m["sessione"] not in cdp.chiuse)


def _aperta(nome: str, etichetta: str = "") -> dict | None:
    with _LOCK:
        m = _MANI.get(_chiave(nome))
        if m and not _viva(m):
            _MANI.pop(_chiave(nome), None)
            return None
        if m and etichetta:
            m["etichetta"] = etichetta[:24]
        return m


class _Coprirebbe(ErroreBrowser):
    """Una finestra nuova finirebbe sopra al lavoro di un'altra chat. «chi»: {"nome", "cosa"}."""

    def __init__(self, chi: dict):
        di = ": ".join(x for x in (chi.get("nome"), chi.get("cosa")) if x) or "in corso"
        super().__init__(f"Un altro lavoro di Jack sta usando il mouse ({di}) e una finestra nuova glielo coprirebbe: riprova "
                         "appena finisce.")
        self.chi = chi


def _mano(nome: str, crea: bool = False, etichetta: str = "", attesa: float = 30) -> dict:
    numero = int(nome[1:])
    m = _aperta(nome, etichetta)
    if m:
        return m
    if not crea:
        raise ErroreBrowser(f"La finestra della mano {numero} non è aperta (o l'utente l'ha chiusa): aprila con "
                            "pc_browser_apri.")
    try:
        # Una finestra nuova va sopra le altre: non mentre un'altra chat sta cliccando li' sotto.
        with turno_schermo.fermi_tutti(attesa, cornice.fermato), _da_soli(), _LOCK:
            m = _aperta(nome, etichetta)
            if m:
                return m  # aperta intanto, da una richiesta arrivata insieme
            if sum(map(_viva, _MANI.values())) >= MASSIMO_MANI:
                raise ErroreBrowser(f"Nel browser di Jack ci sono già {MASSIMO_MANI} finestre aperte, anche di altre chat: chiudi "
                                    "quelle che non ti servono più con pc_browser_chiudi, o usa una mano già aperta.")
            _avvia()
            # «background»: si apre senza prendere la tastiera a chi sta scrivendo (l'utente, o un'altra chat).
            bersaglio = _cdp("Target.createTarget", {"url": "about:blank", "newWindow": True, "background": True})["targetId"]
            sessione = _cdp("Target.attachToTarget", {"targetId": bersaglio, "flatten": True})["sessionId"]
            try:  # la pagina si crede quella attiva: se no i campi che si aprono al clic (aeroporti, date) restano chiusi
                _cdp("Emulation.setFocusEmulationEnabled", {"enabled": True}, sessione)
            except ErroreBrowser:
                pass
            m = {"nome": nome, "chat": insieme.chat_adesso(), "numero": numero, "target": bersaglio, "sessione": sessione,
                 "elementi": [], "colore": _colore(numero), "etichetta": (etichetta or f"Mano {numero}")[:24], "punta": None,
                 "ultimo": time.time(), "fermo": threading.Lock()}
            _MANI[_chiave(nome)] = m
            _disponi()
            turno_schermo.comparsa()
            return m
    except turno_schermo.Occupato as exc:
        raise _Coprirebbe(exc.chi) from exc
    except turno_schermo.Fermato as exc:
        raise Fermato() from exc


def _disponi() -> None:
    """Le finestre delle mani affiancate sullo schermo (al massimo PER_MONITOR, le altre restano dietro): ogni mano si
    vede lavorare. Con una mano sola la finestra resta dove la mette il browser. Quelle di un'altra chat ci stanno accanto
    se sta lavorando adesso; se no restano dove sono."""
    chat, adesso, ordine = insieme.chat_adesso(), time.time(), list(dict.fromkeys(m["chat"] for m in _MANI.values()))
    mani = sorted((m for m in _MANI.values() if _viva(m) and (m["chat"] == chat or adesso - m["ultimo"] < VIVE)),
                  key=lambda m: (ordine.index(m["chat"]), m["numero"]))
    if len(mani) < 2:
        return
    try:
        area = _js(mani[0], "/*jack:schermo*/({l: screen.availLeft || 0, t: screen.availTop || 0, "
                            "w: screen.availWidth, h: screen.availHeight})")
    except ErroreBrowser:
        return
    visibili = mani[:PER_MONITOR]
    colonne = math.ceil(math.sqrt(len(visibili)))
    righe = math.ceil(len(visibili) / colonne)
    largo, alto = int(area["w"]) // colonne, int(area["h"]) // righe
    for i, m in enumerate(visibili):
        if not m["fermo"].acquire(timeout=3):  # sta cliccando: cambiandole misura cliccherebbe un'altra cosa
            continue
        try:
            finestra = _cdp("Browser.getWindowForTarget", {"targetId": m["target"]})["windowId"]
            _cdp("Browser.setWindowBounds", {"windowId": finestra, "bounds": {"windowState": "normal"}})
            _cdp("Browser.setWindowBounds", {"windowId": finestra, "bounds": {
                "left": int(area["l"]) + (i % colonne) * largo, "top": int(area["t"]) + (i // colonne) * alto,
                "width": largo, "height": alto}})
        except ErroreBrowser:
            continue
        finally:
            m["fermo"].release()


# ------------------------------------------------------------------ le frecce delle mani nella cornice

_FRECCE_ACCESE = {"filo": None}


def _aggiorna_frecce() -> None:
    adesso = time.time()
    punte = [{"x": m["punta"][0], "y": m["punta"][1], "colore": m["colore"], "etichetta": m["etichetta"]}
             for m in sorted(list(_MANI.values()), key=lambda m: m["numero"]) if m.get("punta") and adesso - m["ultimo"] < VIVE]
    cornice.frecce(punte or None, di="mani")


def _tieni_frecce() -> None:
    """La cornice dimentica le frecce dopo 3 secondi senza notizie: finche' ci sono mani al lavoro si ripetono."""
    while any(time.time() - m["ultimo"] < VIVE for m in list(_MANI.values())):
        _aggiorna_frecce()
        time.sleep(1)
    cornice.frecce(None, di="mani")
    _FRECCE_ACCESE["filo"] = None


def _punta(m: dict, x: float, y: float) -> None:
    """La freccia della mano sul punto (x, y) della pagina: da coordinate della pagina a quelle dello schermo."""
    try:
        g = _js(m, "/*jack:finestra*/({sx: screenX, sy: screenY, ow: outerWidth, oh: outerHeight, iw: innerWidth, "
                   "ih: innerHeight, dpr: devicePixelRatio})")
        bordo = max(0, (g["ow"] - g["iw"]) / 2)
        sopra = max(0, g["oh"] - g["ih"] - bordo)
        m["punta"] = (int((g["sx"] + bordo + x) * g["dpr"]), int((g["sy"] + sopra + y) * g["dpr"]))
    except (ErroreBrowser, KeyError, TypeError):
        return
    m["ultimo"] = time.time()
    _aggiorna_frecce()
    with _LOCK:
        if _FRECCE_ACCESE["filo"] is None:
            _FRECCE_ACCESE["filo"] = threading.Thread(target=_tieni_frecce, daemon=True, name="jack-frecce")
            _FRECCE_ACCESE["filo"].start()


# ------------------------------------------------------------------ leggere la pagina

_ELEMENTI_JS = r"""/*jack:elementi*/(() => {
  const sel = 'a[href],button,input:not([type=hidden]),textarea,select,summary,[role=button],[role=link],[role=tab],' +
    '[role=checkbox],[role=radio],[role=switch],[role=menuitem],[role=option],[role=combobox],[role=textbox],' +
    '[contenteditable=""],[contenteditable=true],[onclick]';
  const tipo = (el) => {
    const t = el.tagName.toLowerCase(), r = (el.getAttribute("role") || "").toLowerCase(), ty = (el.type || "").toLowerCase();
    if (t === "a" || r === "link") return "link";
    if (t === "textarea" || el.isContentEditable || r === "textbox") return "area di testo";
    if (t === "select" || (r === "combobox" && t !== "input")) return "menu a tendina";
    if (t === "input") {
      if (ty === "checkbox") return "casella";
      if (ty === "radio") return "scelta";
      if (["submit", "button", "reset", "image"].includes(ty)) return "pulsante";
      return "campo di testo";
    }
    return { tab: "scheda", checkbox: "casella", switch: "casella", radio: "scelta", menuitem: "voce di menu",
             option: "voce di elenco" }[r] || "pulsante";
  };
  const nome = (el) => {
    const etichetta = el.labels && el.labels[0] ? el.labels[0].innerText : "";
    const img = el.querySelector ? el.querySelector("img[alt]") : null;
    const bottone = el.tagName === "INPUT" && ["submit", "button"].includes(el.type) ? el.value : "";
    return String(el.getAttribute("aria-label") || etichetta || el.innerText || bottone || el.placeholder || el.title ||
      el.getAttribute("alt") || (img && img.alt) || el.name || "").replace(/\s+/g, " ").trim().slice(0, 80);
  };
  const tutti = [], out = [];
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > innerHeight * 3) continue;
    const s = getComputedStyle(el);
    if (s.visibility === "hidden" || s.display === "none" || +s.opacity === 0) continue;
    const t = tipo(el), campo = t === "campo di testo" || t === "area di testo" || t === "menu a tendina";
    tutti.push(el);
    out.push({ t, n: nome(el), v: campo && el.type !== "password" ? String(el.value || el.innerText || "").slice(0, 60) : "",
               p: el.type === "password", c: document.activeElement === el, x: r.left + r.width / 2, y: r.top + r.height / 2,
               vista: r.top >= 0 && r.bottom <= innerHeight });
  }
  window.__jack = tutti;
  const verifica = /\/sorry\/|captcha/i.test(location.href) || !!document.querySelector('iframe[src*="recaptcha"],iframe[src*="hcaptcha"],iframe[src*="challenges.cloudflare"],#challenge-form')
    || /just a moment|verifica che tu sia umano|verify you are human|non sono un robot/i.test(document.title + " " + (document.body ? document.body.innerText.slice(0, 400) : ""));
  return { titolo: document.title, url: location.href, caricando: document.readyState !== "complete", verifica, elementi: out };
})()"""

_LEGGI_JS = r"""/*jack:leggi*/(() => ({ titolo: document.title, url: location.href,
  testo: (document.body ? document.body.innerText : "").replace(/\n\s*\n+/g, "\n").trim() }))()"""


def _aspetta_pagina(m: dict, secondi: float = ATTESA_PAGINA) -> None:
    fine = time.time() + secondi
    time.sleep(0.3)
    while time.time() < fine:
        try:
            if _js(m, "/*jack:pronta*/document.readyState", 5) == "complete":
                return
        except ErroreBrowser:
            pass
        time.sleep(0.3)


def _elenco(m: dict, cerca: str = "", dopo: bool = False) -> str:
    dati = _js(m, _ELEMENTI_JS) or {}
    tutti = list(enumerate(dati.get("elementi") or []))
    # prima quelli che si vedono, poi quelli piu' giu' nella pagina
    tutti.sort(key=lambda p: (not p[1].get("vista"), p[1].get("y", 0)))
    filtro = cerca.strip().lower()
    scelti = [p for p in tutti if not filtro or filtro in str(p[1].get("n", "")).lower()
              or filtro in str(p[1].get("v", "")).lower()]
    massimo = MASSIMO_DOPO if dopo else MASSIMO_ELEMENTI
    testa = (f"Browser di Jack, mano {m['numero']}: «{dati.get('titolo') or 'pagina'}» ({str(dati.get('url') or '')[:120]})")
    if not scelti:
        if filtro:
            return (f"{testa}\nNon c'è niente con «{cerca}» (i numeri dell'ultimo elenco valgono ancora): prova "
                    "pc_browser_leggi per il testo della pagina, o scorri.")
        m["elementi"] = []
        return f"{testa}\nNon trovo niente da cliccare: prova pc_browser_leggi o pc_browser_scorri."
    m["elementi"] = [(i, e.get("n", "")) for i, e in scelti[:massimo]]
    righe = []
    for numero, (_, e) in enumerate(scelti[:massimo], 1):
        righe.append(f"{numero}. {e.get('t')}: {e.get('n') or '(senza nome)'}" + (f" (contiene «{e['v']}»)" if e.get("v") else "")
                     + (" [password]" if e.get("p") else "") + (" [cursore qui]" if e.get("c") else ""))
    if len(scelti) > massimo:
        righe.append(f"… altri {len(scelti) - massimo}: pc_browser_elementi con «cerca» per trovarli.")
    if dati.get("caricando"):
        righe.append("(sta ancora caricando: se manca qualcosa, rileggi tra poco)")
    if dati.get("verifica"):
        righe.append(f"TOCCA ALL'UTENTE: il sito chiede una verifica «non sono un robot». Non provare a risolverla: "
                     f"chiedi all'utente di farla lui nella finestra della mano {m['numero']} e di dirti quando ha fatto.")
    return (f"{testa}. Usa questi numeri con pc_browser_clicca (mano {m['numero']}):\n" if dopo else
            f"{testa}. Per cliccare usa pc_browser_clicca con mano, numero e nome:\n") + "\n".join(righe)


def _trova(m: dict, numero, nome: str) -> int:
    """L'indice nella pagina dell'elemento «numero» dell'ultimo elenco: si controlla che il nome sia quello."""
    try:
        indice, visto = m["elementi"][int(numero) - 1]
    except (ValueError, TypeError, IndexError):
        raise ErroreBrowser(f"Nell'ultimo elenco della mano {m['numero']} non c'è il numero {numero}: rileggi con "
                            "pc_browser_elementi.") from None
    voluto = " ".join(str(nome or "").split()).lower()
    if voluto and voluto not in visto.lower() and visto.lower() not in voluto:
        raise ErroreBrowser(f"Il numero {numero} è «{visto}», non «{nome}»: rileggi l'elenco con pc_browser_elementi.")
    return indice


def _centro(m: dict, indice: int) -> tuple[float, float]:
    r = _js(m, f"/*jack:centro*/(() => {{ const el = (window.__jack || [])[{int(indice)}]; if (!el || !el.isConnected) return null; "
               "el.scrollIntoView({block: 'center', inline: 'center'}); const r = el.getBoundingClientRect(); "
               "return {x: r.left + r.width / 2, y: r.top + r.height / 2, p: el.type === 'password'}; })()")
    if not r:
        raise ErroreBrowser("La pagina è cambiata e quell'elemento non c'è più: rileggi con pc_browser_elementi.")
    return float(r["x"]), float(r["y"])


def _clicca_elemento(m: dict, indice: int) -> None:
    """Va sull'elemento e ci clicca, senza che intanto la finestra cambi misura (_disponi)."""
    with m["fermo"]:
        x, y = _centro(m, indice)
        _punta(m, x, y)
        _clic(m, x, y)


def _clic(m: dict, x: float, y: float) -> None:
    for tipo in ("mouseMoved", "mousePressed", "mouseReleased"):
        _cdp("Input.dispatchMouseEvent", {"type": tipo, "x": x, "y": y, "button": "none" if tipo == "mouseMoved" else "left",
                                          "clickCount": 0 if tipo == "mouseMoved" else 1}, m["sessione"])


_TASTI = {"invio": ("Enter", 13, "\r"), "enter": ("Enter", 13, "\r"), "esc": ("Escape", 27, ""), "tab": ("Tab", 9, ""),
          "giu": ("ArrowDown", 40, ""), "su": ("ArrowUp", 38, ""), "sinistra": ("ArrowLeft", 37, ""),
          "destra": ("ArrowRight", 39, ""), "backspace": ("Backspace", 8, ""), "spazio": (" ", 32, " "),
          "pagina giu": ("PageDown", 34, ""), "pagina su": ("PageUp", 33, ""), "canc": ("Delete", 46, "")}


def _tasto(m: dict, nome: str) -> None:
    chiave = " ".join(nome.lower().replace("ù", "u").replace("↓", "giu").split())
    if chiave not in _TASTI:
        raise ErroreBrowser(f"Tasto «{nome}» non previsto nel browser di Jack: usa {', '.join(_TASTI)}.")
    key, codice, testo = _TASTI[chiave]
    base = {"key": key, "code": "Space" if key == " " else key, "windowsVirtualKeyCode": codice, "nativeVirtualKeyCode": codice}
    _cdp("Input.dispatchKeyEvent", {"type": "keyDown", **base, **({"text": testo} if testo else {})}, m["sessione"])
    _cdp("Input.dispatchKeyEvent", {"type": "keyUp", **base}, m["sessione"])


def _indirizzo(cosa: str) -> str:
    cosa = cosa.strip()
    if re.match(r"(?i)^(https?|about|file):", cosa):
        return cosa
    if " " not in cosa and re.search(r"\.[a-z]{2,}(/|$)", cosa, re.I):
        return "https://" + cosa
    # Non Google: a un browser comandato da dentro risponde subito con «verifica che non sei un robot» (prova del 21/12).
    return "https://duckduckgo.com/?q=" + quote_plus(cosa)


# ------------------------------------------------------------------ le azioni

def _prima(m: dict | None = None) -> None:
    if cornice.fermato():
        raise Fermato()
    mano.aspetta_squadra()  # l'utente sta usando mouse o tastiera: le mani si fermano e le frecce spariscono
    if m:
        m["ultimo"] = time.time()


def esegui(azione: str, a: dict) -> dict:
    """Azioni «browser_*» (vedi pc_strumenti.esegui): ritorna {"ok": ...}."""
    nome = azione.removeprefix("browser_")
    turno_schermo.comincia_entro(a.get("entro"))
    try:
        if nome == "fine":
            chiudi_tutto()
            return {"ok": True, "testo": "Browser di Jack chiuso."}
        if nome == "stato":
            return {"ok": True, "browser": bool(trova_browser() or os.environ.get("JACK_BROWSER_WS")),
                    "mani": [m["nome"] for m in _di_questa_chat() if _viva(m)]}
        chi = nome_mano(a.get("mano"))
        cornice.azione("browser")
        if nome == "apri":
            _prima()
            m = _mano(chi, crea=True, etichetta=" ".join(str(a.get("etichetta") or "").split()),
                      attesa=min(30.0, float(a.get("attesa_turno") or 30)))
            indirizzo = _indirizzo(str(a.get("url") or a.get("cosa") or ""))
            if not a.get("etichetta"):
                m["etichetta"] = (re.sub(r"^www\.", "", re.sub(r"^\w+://", "", indirizzo).split("/")[0]) or m["etichetta"])[:24]
            segno = cornice.passo(f"{m['etichetta']}: apro la pagina")
            _cdp("Page.navigate", {"url": indirizzo}, m["sessione"])
            _aspetta_pagina(m)
            cornice.esito(segno, 1)
            _punta(m, 60, 40)
            return {"ok": True, "testo": _elenco(m)}
        m = _mano(chi)
        _prima(m)
        if nome == "elementi":
            return {"ok": True, "testo": _elenco(m, str(a.get("cerca") or ""))}
        if nome == "leggi":
            d = _js(m, _LEGGI_JS) or {}
            testo = str(d.get("testo") or "")
            corto = testo[:MASSIMO_TESTO] + (f"\n… (altri {len(testo) - MASSIMO_TESTO} caratteri: scorri o cerca)"
                                             if len(testo) > MASSIMO_TESTO else "")
            return {"ok": True, "testo": f"Mano {m['numero']}: «{d.get('titolo') or ''}» ({str(d.get('url') or '')[:120]})\n{corto}"}
        if nome == "clicca":
            indice = _trova(m, a.get("numero"), str(a.get("nome") or ""))
            segno = cornice.passo(f"{m['etichetta']}: clicco «{str(a.get('nome') or '')[:40]}»")
            _clicca_elemento(m, indice)
            cornice.esito(segno, 1)
            _aspetta_pagina(m, 8)
            return {"ok": True, "testo": _elenco(m, dopo=True)}
        if nome == "scrivi":
            testo = str(a.get("testo") or "")
            if a.get("numero"):
                _clicca_elemento(m, _trova(m, a.get("numero"), str(a.get("nome") or "")))
                time.sleep(0.15)
            if _js(m, "/*jack:password*/!!(document.activeElement && document.activeElement.type === 'password')"):
                raise ErroreBrowser("Quello è un campo password: Jack non scrive password. Chiedi all'utente di entrare "
                                    f"lui nella finestra della mano {m['numero']} e di dirti quando ha fatto.")
            if a.get("sostituisci"):
                _js(m, "/*jack:seleziona*/(() => { const a = document.activeElement; if (!a) return; "
                       "if (a.select) a.select(); else document.execCommand('selectAll'); })()")
            segno = cornice.passo(f"{m['etichetta']}: scrivo «{testo[:40]}»")
            if testo:
                _cdp("Input.insertText", {"text": testo}, m["sessione"])
            if a.get("invio"):
                _tasto(m, "invio")
                _aspetta_pagina(m, 8)
            cornice.esito(segno, 1)
            return {"ok": True, "testo": _elenco(m, dopo=True)}
        if nome == "tasti":
            _tasto(m, str(a.get("tasti") or ""))
            _aspetta_pagina(m, 5)
            return {"ok": True, "testo": _elenco(m, dopo=True)}
        if nome == "scorri":
            g = _js(m, "/*jack:misure*/({w: innerWidth, h: innerHeight})") or {"w": 800, "h": 600}
            verso = -1 if str(a.get("direzione") or "giu").lower().startswith("s") else 1
            quanto = max(1, min(10, int(a.get("quantita") or 1)))
            _cdp("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": g["w"] / 2, "y": g["h"] / 2, "deltaX": 0,
                                              "deltaY": verso * 500 * quanto}, m["sessione"])
            time.sleep(0.4)
            _punta(m, g["w"] / 2, g["h"] / 2)
            return {"ok": True, "testo": _elenco(m, dopo=True)}
        if nome == "chiudi":
            chiudi([m])
            return {"ok": True, "testo": f"Finestra della mano {m['numero']} chiusa."}
        return {"ok": False, "errore": "Azione del browser sconosciuta: aggiorna Jack su questo PC."}
    except Fermato:
        return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» sul PC. Non toccare più "
                "niente: digli dove sei arrivato e chiedi come vuole proseguire."}
    except mano.Fermato:
        return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» mentre aspettavi."}
    except mano.Occupato:
        return {"ok": False, "errore": "L'utente sta usando il PC e non l'ha lasciato: chiedigli se puoi continuare."}
    except _Coprirebbe as exc:
        return {"ok": False, "occupato": exc.chi, "errore": str(exc)}
    except ErroreBrowser as exc:
        return {"ok": False, "errore": str(exc)}
    except Exception as exc:  # noqa: BLE001 - un browser che non risponde non deve far cadere Jack
        return {"ok": False, "errore": f"Problema col browser di Jack ({exc.__class__.__name__}): riprova."}


def chiudi(mani: list[dict]) -> None:
    """Chiude le finestre di queste mani, con quelle aperte dalle loro pagine. Gli accessi ai siti restano nel profilo."""
    with _LOCK:
        for m in mani:
            _MANI.pop(next((k for k, v in _MANI.items() if v is m), ""), None)
        for bersaglio in _con_le_figlie([m["target"] for m in mani if _viva(m)]):
            try:
                _cdp("Target.closeTarget", {"targetId": bersaglio}, attesa=10)
            except ErroreBrowser:
                pass
        _aggiorna_frecce()
    _spegni_se_vuoto()


def chiudi_tutto() -> None:
    """La chat di adesso ha finito col browser: si chiudono le sue finestre, non quelle delle altre."""
    chiudi(_di_questa_chat())


def _pagine() -> list[dict]:
    return [t for t in _cdp("Target.getTargets", attesa=10).get("targetInfos") or [] if t.get("type") == "page"]


def _con_le_figlie(bersagli: list[str]) -> list[str]:
    """Quelle finestre, e quelle che le loro pagine hanno aperto da sole (un accesso, un annuncio): prima le figlie."""
    try:
        pagine, tutte = _pagine() if bersagli else [], list(bersagli)
    except ErroreBrowser:
        return bersagli
    delle_mani = {m["target"] for m in _MANI.values()}
    for t in tutte:  # la lista cresce mentre si scorre: anche le figlie delle figlie
        tutte += [p["targetId"] for p in pagine if p.get("openerId") == t and p["targetId"] not in tutte
                  and p["targetId"] not in delle_mani]
    return tutte[::-1]


def _controlla_tra_poco() -> None:
    """Si e' chiusa una pagina, magari l'ha chiusa l'utente: tra un attimo si guarda se il browser e' rimasto vuoto."""
    if _STATO["controllo"] is None:
        _STATO["controllo"] = threading.Timer(1.0, _spegni_se_vuoto)
        _STATO["controllo"].daemon = True
        _STATO["controllo"].start()


def _spegni_se_vuoto() -> None:
    """Il browser di Jack senza piu' finestre si spegne: non si vedrebbe, ma terrebbe occupata la memoria."""
    _STATO["controllo"] = None
    try:
        with _da_soli(), _LOCK:
            cdp = _STATO["cdp"]
            if not cdp or cdp.chiuso or _pagine():
                return
            _MANI.clear()
            try:
                _sincrono(cdp.manda("Browser.close", {}, attesa=10), 15)
            except Exception:  # noqa: BLE001 - gia' chiuso
                pass
            _STATO["cdp"] = None
            try:  # l'indirizzo di un browser che si sta chiudendo non serve piu' a nessuno
                (_profilo() / "DevToolsActivePort").unlink(missing_ok=True)
            except OSError:
                pass
    except Exception:  # noqa: BLE001 - occupato, o si e' chiuso proprio adesso
        return
    cornice.frecce(None, di="mani")


def ritrova() -> None:
    """All'avvio di Jack: un browser rimasto acceso da prima (Jack chiuso di colpo) si tiene d'occhio, e se e' rimasto senza
    finestre si spegne."""
    try:
        profilo = _profilo()
        if not _indirizzo_attivo(profilo) or not _ancora_acceso(profilo):
            return
        with _da_soli(), _LOCK:
            trovato = _collegati_a_quello_acceso()
        if trovato:
            _spegni_se_vuoto()
    except Exception:  # noqa: BLE001 - non deve mai fermare l'avvio
        pass
