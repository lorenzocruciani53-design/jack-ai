"""Quello che il programma disegna da se', prima che Jack risponda: l'apertura, «senza rete» e la domanda prima di collegare
il computer. Lo usano Jack.exe e Jack.app (jack_windows.py) e il Jack della cartella del progetto (scripts/scripts/app_jack.py).

Ha lo stile dell'app e il tema scelto in Jack: il logo sta dove lo mette la pagina (static/stile-chat.css, #apertura), che poi
continua da li' senza rifarlo entrare (static/apertura.js, «#aperta»). Niente scritte d'attesa: se ci vuole di piu', il pianeta
gira sulla sua orbita. I colori sono quelli di static/stile-base.css: «fondo» e' il cielo (--bg-lato), la barra della finestra ci si perde dentro.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CHIARO = {"fondo": "#edf0f7", "scheda": "#ffffff", "tenue": "#f1f4fa", "testo": "#12151d", "muto": "#5d6577", "bordo": "#e1e6f0", "accento": "#2563eb"}
SCURO = {"fondo": "#090b11", "scheda": "#181c27", "tenue": "#1d2230", "testo": "#edf0f7", "muto": "#959eb2", "bordo": "#212737", "accento": "#5b8def"}
CARATTERE = 'Inter, "Segoe UI Variable Text", "Segoe UI", -apple-system, system-ui, sans-serif'
DA_QUI = "#aperta"  # in fondo all'indirizzo: alla pagina dice che il logo e' gia' a schermo
_COLORE = re.compile(r"#[0-9a-fA-F]{6}")


# ---- il tema scelto in Jack: lo dice la pagina (static/aspetto.js), la volta dopo si apre gia' cosi'

def _file(dati: Path) -> Path:
    return dati / "aspetto.json"


def _sistema_scuro() -> bool | None:
    try:
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            r = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True, timeout=2)
            return r.stdout.strip() == "Dark"
    except Exception:  # noqa: BLE001
        pass
    return None  # non si sa (Linux)


def colori(dati: Path) -> dict:
    """I colori con cui aprirsi: il tema scelto l'ultima volta; se e' «automatico», o la prima volta, quello del computer.
    Dove il computer non lo dice vale l'ultimo visto; se no chiaro, come Jack la prima volta."""
    try:
        a = json.loads(_file(dati).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        a = {}
    if not isinstance(a, dict):
        a = {}
    scuro = a.get("scuro") is True
    if a.get("auto") or not isinstance(a.get("scuro"), bool):
        sistema = _sistema_scuro()
        scuro = scuro if sistema is None else sistema
    c = {**(SCURO if scuro else CHIARO), "scuro": scuro}
    accento = a.get("accento")
    if isinstance(accento, str) and _COLORE.fullmatch(accento) and scuro == a.get("scuro"):
        c["accento"] = accento  # quello scelto in Jack: cambia un po' tra chiaro e scuro
    return c


def vista(dati: Path) -> str:
    """L'indirizzo da cui Jack si e' aperto qui l'ultima volta ("" = mai)."""
    try:
        return str(json.loads(_file(dati).read_text(encoding="utf-8"))["da"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def ricorda(dati: Path, aspetto, da: str) -> dict:
    """Arriva dalla pagina: si tengono solo due si'/no e un colore. Ritorna i colori da mettere adesso."""
    aspetto = aspetto if isinstance(aspetto, dict) else {}
    scuro, accento = aspetto.get("scuro") is True, aspetto.get("accento")
    a = {"da": da, "scuro": scuro, "auto": aspetto.get("auto") is True,
         "accento": accento if isinstance(accento, str) and _COLORE.fullmatch(accento) else ""}
    try:
        if not _file(dati).exists() or json.loads(_file(dati).read_text(encoding="utf-8")) != a:
            _file(dati).write_text(json.dumps(a), encoding="utf-8")
    except (OSError, ValueError):
        pass
    return {**(SCURO if scuro else CHIARO), "scuro": scuro}


def barra(finestra, c: dict) -> None:
    """La barra in alto (Windows 11) del colore della pagina: la finestra e' un pezzo solo. Altrove resta quella di sistema."""
    if os.name != "nt" or finestra is None:
        return
    try:
        import ctypes
        maniglia = int(finestra.native.Handle.ToInt64())
        bgr = lambda x: int(x[5:7] + x[3:5] + x[1:3], 16)  # noqa: E731 - Windows vuole prima il blu
        # Finche' la finestra non e' comparsa Windows la riempie col colore del bordo: si parte da quello dello sfondo, se no c'e' un
        # lampo piu' chiaro. Il bordo vero lo mette la pagina, che appena arriva dice i suoi colori (static/aspetto.js).
        bordo = c["bordo" if finestra.events.shown.is_set() else "fondo"]
        # 20/19 tema scuro, 35 sfondo, 34 bordo, 36 titolo
        for attributo, valore in ((20, int(c["scuro"])), (19, int(c["scuro"])), (35, bgr(c["fondo"])), (34, bgr(bordo)), (36, bgr(c["testo"]))):
            v = ctypes.c_int(valore)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(maniglia), attributo, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:  # noqa: BLE001 - al peggio resta la barra di sistema
        pass


def di_casa(finestra, pagina: str, indirizzo: str) -> None:
    """L'apertura la da' il programma, ma con l'indirizzo di Jack: tra due pagine dello stesso sito il motore di Windows tiene a
    schermo la prima finche' la seconda non ha disegnato. Se no, nel passaggio, il logo spariva per un attimo (visto fotogramma per
    fotogramma il 24/12). Va chiamata in before_show; se non si puo' fare, la pagina resta quella passata alla finestra.
    Finche' la pagina non c'e' il motore resta nascosto e si vede la finestra, del colore giusto: con Windows scuro e Jack chiaro
    partiva da un lampo nero."""
    if os.name != "nt":
        return
    try:
        from System.IO import MemoryStream
        vista, qui = finestra.native.webview, f"{indirizzo}/apertura"

        def chiesta(motore, r):
            if str(r.Request.Uri) == qui:
                r.Response = motore.Environment.CreateWebResourceResponse(MemoryStream(pagina.encode("utf-8")), 200, "OK", "Content-Type: text/html; charset=utf-8")
                motore.WebResourceRequested -= chiesta

        def pronta(v, esito):
            if esito.IsSuccess:
                v.CoreWebView2.WebResourceRequested += chiesta

        def arrivata(v, _):
            v.NavigationCompleted -= arrivata
            v.Visible = True
            v.Focus()

        vista.CoreWebView2InitializationCompleted += pronta
        vista.NavigationCompleted += arrivata
        vista.Visible = False
        finestra.real_url = qui  # pywebview apre questa al posto dell'HTML (dopo «pronta»: la richiesta parte a motore libero)
    except Exception:  # noqa: BLE001
        pass


def avanti(finestra, indirizzo: str) -> None:
    """Dal logo a Jack: ci va la pagina del logo stessa (_ENTRA). Altrove, o se non c'e' ancora, ci si va e basta."""
    dove = f"{indirizzo}/chat{DA_QUI}"
    if os.name == "nt" and finestra.events.loaded.is_set():
        finestra.run_js(f"(window.entra||((u)=>location.replace(u)))({json.dumps(dove)})")
    else:
        finestra.load_url(dove)


def arrotonda(finestra) -> None:
    """Gli angoli tondi a una finestra senza barra (Windows 11), come le finestre dell'app."""
    try:
        import ctypes
        v = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(finestra.native.Handle.ToInt64())), 33, ctypes.byref(v), 4)
    except Exception:  # noqa: BLE001 - Windows 10: restano dritti
        pass


def _scritta_su(colore: str) -> str:
    """Bianco o nero, quello che si legge su quel colore (come testoLeggibileSu in static/aspetto.js)."""
    r, g, b = (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(colore[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return "#111111" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.4 else "#ffffff"


class Tema:
    """Il ponte con la pagina per chi non ne ha gia' uno suo: riceve il tema scelto (static/aspetto.js) e lo da' alla finestra."""

    def __init__(self, dati: Path, da: str) -> None:
        self._dati, self._da, self._finestra = dati, da, None

    def barre(self, aspetto) -> None:
        barra(self._finestra, ricorda(self._dati, aspetto, self._da))

    def versione_app(self) -> dict:
        """C'e': qui il codice e' quello della cartella, la pagina non propone di scaricare Jack (static/app-nuova.js)."""
        return {}


# ---- le pagine

# Lo stesso segno di static/icons/jack-logo.webp (e della sigla in static/chat.html), ma disegnato: cosi' il pianeta si puo'
# muovere. L'orbita e' un cerchio schiacciato: «giro» porta in giro il pianeta, «contro» lo tiene dritto e la seconda scala tondo.
# Ogni giro si ferma un attimo a casa, dove lo ritrova la pagina.
LOGO = """<svg class="logo" viewBox="-17.1 -17.1 134.2 134.2" aria-hidden="true">
<rect x="-17.1" y="-17.1" width="134.2" height="134.2" rx="32.2"/>
<g transform="translate(50 50)" fill="none" stroke="#fff" stroke-width="6"><ellipse rx="41" ry="14.5" transform="rotate(32)"/><ellipse rx="41" ry="14.5" transform="rotate(-32)"/></g>
<circle cx="50" cy="50" r="10.5" fill="#fff"/>
<g transform="translate(50 50) rotate(-32) scale(1 .353659)"><g class="giro"><g transform="translate(41 0)"><g class="contro"><g transform="scale(1 2.827586)"><circle r="10.5"/><circle r="6.8" fill="#fff"/></g></g></g></g></g>
</svg>"""

# Da qui a Jack. La pagina prende il posto del logo anche nella cronologia (se no «indietro», il tasto di lato del mouse, ci tornava)
# e sa da quando gira il pianeta: continua da li', senza saltare (static/apertura.js).
_ENTRA = """<script>function entra(u){const a=document.getAnimations().find((a)=>a.animationName==="giro");location.replace(u+(a?"="+Math.round(Date.now()-a.currentTime):""))}</script>"""

_BASE = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>Jack</title><style>
*{box-sizing:border-box}html{color-scheme:__SCHEMA__}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-thumb{border:3px solid transparent;border-radius:99px;background:__BORDO__ padding-box}
html,body{height:100%;margin:0;overflow:hidden;background:__FONDO__;color:__TESTO__;font:16px/1.5 __CARATTERE__;-webkit-user-select:none;user-select:none;cursor:default}
__STILE__</style></head><body>__CORPO__</body></html>"""

_STILE_APERTURA = """
body{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px}
.logo{flex:none;width:72px;height:72px;animation:entra .36s cubic-bezier(.2,.8,.2,1) both}
.nome{height:27px}
.giro{animation:giro 2.2s cubic-bezier(.45,0,.4,1) 1.1s infinite}.contro{animation:contro 2.2s cubic-bezier(.45,0,.4,1) 1.1s infinite}
.detto{position:absolute;top:calc(50% + 30.5px);display:grid;gap:4px;max-width:340px;padding:0 24px;text-align:center;text-wrap:balance;animation:sale .36s cubic-bezier(.2,.8,.2,1) both}
.detto b{font-size:18px;font-weight:500;letter-spacing:-.01em}.detto span{color:__MUTO__;font-size:15px}
.detto details{margin-top:12px;color:__MUTO__;font-size:13px}.detto summary{cursor:pointer}
.detto pre{max-height:180px;margin:10px 0 0;padding:12px;overflow:auto;border:1px solid __BORDO__;border-radius:12px;background:__SCHEDA__;text-align:left;white-space:pre-wrap;user-select:text;-webkit-user-select:text}
.largo{max-width:620px}
@keyframes entra{from{opacity:0;transform:scale(.94)}}@keyframes sale{from{opacity:0;transform:translateY(5px)}}
@keyframes giro{to{transform:rotate(360deg)}}@keyframes contro{to{transform:rotate(-360deg)}}
.quieto .giro,.quieto .contro{animation:none}
@media (prefers-reduced-motion:reduce){.logo,.detto,.giro,.contro{animation:none}}
"""

_STILE_DOMANDA = """
html,body{background:__SCHEDA__}body{display:flex;flex-direction:column;padding:24px 24px 22px}
h1{margin:0 0 8px;font-size:18px;font-weight:650;letter-spacing:-.01em}
p{margin:0 0 6px;color:__MUTO__;font-size:15px;text-wrap:pretty}p b{color:__TESTO__;font-weight:600;overflow-wrap:anywhere}
div{display:flex;justify-content:flex-end;gap:8px;margin-top:auto}
button{padding:10px 18px;border:0;border-radius:12px;background:__TENUE__;color:__TESTO__;font:600 15px/1.4 __CARATTERE__;cursor:pointer;transition:opacity .2s}
button:active{transform:scale(.97)}button:focus-visible{outline:2px solid __ACCENTO__;outline-offset:2px}
#si{background:__ACCENTO__;color:__SCRITTA__}#si:disabled{opacity:.45;cursor:default}
"""


def _monta(c: dict, stile: str, corpo: str) -> str:
    # Il corpo per ultimo: quello che c'e' scritto dentro (il nome di un account) non viene mai toccato dalle altre sostituzioni.
    pezzi = {"STILE": stile, "SCHEMA": "dark" if c["scuro"] else "light", "CARATTERE": CARATTERE, "FONDO": c["fondo"], "SCHEDA": c["scheda"],
             "TENUE": c["tenue"], "TESTO": c["testo"], "MUTO": c["muto"], "BORDO": c["bordo"], "ACCENTO": c["accento"], "SCRITTA": _scritta_su(c["accento"]), "CORPO": corpo}
    pagina = _BASE
    for nome, valore in pezzi.items():
        pagina = pagina.replace(f"__{nome}__", valore)
    return pagina


def _detto(titolo: str, nota: str, dettagli: str = "") -> str:
    return f'<div class="detto{" largo" if dettagli else ""}" role="status"><b>{html.escape(titolo)}</b><span>{html.escape(nota)}</span>' + \
        (f"<details><summary>Dettagli</summary><pre>{html.escape(dettagli)}</pre></details>" if dettagli else "") + "</div>"


def apertura(c: dict) -> str:
    """Il logo in mezzo, sullo sfondo dell'app, e nient'altro."""
    return _monta(c, _STILE_APERTURA, LOGO + '<i class="nome"></i>' + _ENTRA)


def non_aperto(c: dict, dettagli: str) -> str:
    return _monta(c, _STILE_APERTURA, LOGO.replace('class="logo"', 'class="logo quieto"') + '<i class="nome"></i>' + _detto("Jack non si è aperto", "Chiudilo e riaprilo.", dettagli))


def senza_rete(indirizzo: str) -> str:
    """JavaScript per l'apertura: sotto il logo dice che manca la connessione, e appena torna va avanti da sola. Lo prova la
    pagina, che passa dalla stessa strada di Jack (anche dove c'e' un proxy)."""
    detto = _detto("Connessione assente", "Jack si apre da solo appena torna.")
    return f"""document.body.insertAdjacentHTML("beforeend",{json.dumps(detto)});
(function prova(){{fetch({json.dumps(indirizzo + "/salute")},{{mode:"no-cors",cache:"no-store"}}).then(()=>entra({json.dumps(indirizzo + "/chat" + DA_QUI)}),()=>setTimeout(prova,2500))}})();1"""


def domanda(c: dict, titolo: str, righe: list[str], si: str) -> str:
    """Una domanda del programma, come quelle dell'app. righe: HTML gia' ripulito. «Annulla» ha gia' la tastiera (un Invio di troppo non dice di si'),
    e il si' si accende dopo un momento: un clic fatto per altro, proprio mentre compare, non deve valere."""
    corpo = f"<h1>{html.escape(titolo)}</h1>" + "".join(f"<p>{r}</p>" for r in righe) + \
        f'<div><button id="no" type="button">Annulla</button><button id="si" type="button" disabled>{html.escape(si)}</button></div>' + """<script>
const no=document.getElementById("no"),si=document.getElementById("si");let detto=false;
const rispondi=(v)=>{if(detto)return;detto=true;const manda=()=>window.pywebview.api.rispondi(v);if(window.pywebview?.api?.rispondi)manda();else addEventListener("pywebviewready",manda,{once:true})};
no.onclick=()=>rispondi(false);si.onclick=(e)=>{if(e.isTrusted)rispondi(true)};
addEventListener("keydown",(e)=>{if(e.key==="Escape")rispondi(false)});
setTimeout(()=>{si.disabled=false},900);no.focus();
</script>"""
    return _monta(c, _STILE_DOMANDA, corpo)
