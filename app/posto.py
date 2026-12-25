"""Dove lavora ogni chat sullo schermo, e come ci torna (22/12/2026).

Lo schermo e' uno solo e ci passano in tanti: l'utente, le altre chat, un altro Jack acceso sullo stesso PC. Di ogni chat si
ricorda la finestra dove stava lavorando e com'era l'ultima volta che l'ha vista. Prima di un clic o di scrivere:
- nessuno ha toccato niente: si va avanti, senza perdere tempo;
- e' passato l'utente o un'altra chat: si aspetta che l'utente lasci il mouse, si rimette davanti la finestra (o la scheda del
  browser) della chat e la si rilegge. Uguale: si continua come se niente fosse. Diversa: non si tocca niente, e Jack riceve
  cosa c'e' adesso e perche'.

Prima bastava premere «Manda» nella finestra di Jack per fargli perdere WhatsApp, e due chat scrivevano una nella finestra
dell'altra. Chi non dice la chat (un Jack online di prima) resta coi controlli di mano.py.
Tutto in memoria, finche' Jack e' acceso: niente finisce sul disco. Le funzioni che parlano con Windows sono separate, cosi'
le prove le sostituiscono.
"""
from __future__ import annotations

import os
import re
import threading
import time
from collections import Counter, OrderedDict
from contextvars import ContextVar

from . import elementi, foto, insieme, mano, turno_schermo
from .strato import mac

WINDOWS = os.name == "nt"
MASSIMO = 50             # chat di cui ci si ricorda il posto
RIPOSO_ALTROVE = 5.0     # l'utente lavora in un'altra finestra: non gliela si toglie da sotto appena si ferma un attimo
RIPOSO_JACK = 1.0        # ha appena risposto a Jack nella sua finestra e aspetta che vada avanti
SOPRA = 7.0              # secondi: un avviso di Windows comparso sopra al punto da cliccare di solito se ne va da solo
POCHI = 4                # meno elementi di cosi': la finestra non si lascia leggere (un gioco, un disegno), ci si fida della foto
FOTO = (384, 216)        # la foto rimpicciolita con cui si vede se qualcosa e' cambiato
PRONTA = 1.2             # secondi: una finestra appena tornata davanti puo' non essere ancora pronta da leggere


class Posto:
    """La finestra di una chat, com'era l'ultima volta che l'ha vista."""

    def __init__(self, finestra: int = 0, titolo: str = "", voci: list[dict] | None = None, zona: tuple | None = None):
        voci = voci or []
        self.finestra, self.titolo, self.zona = finestra, titolo, zona
        self.cose = _cose(voci)
        self.campi = _campi(voci)
        self.cursore = _cursore(voci)
        self.foto: tuple | None = None   # (foto rimpicciolita, che pezzo di schermo e')
        self.pila: list[tuple] = []      # le finestre in vista quando ha guardato, dall'alto in basso (_pila)
        self.n = -1                      # quanti gesti c'erano stati in tutto quando questa chat ha finito il suo ultimo
        self.prima = 0                   # la finestra in cui la chat lavorava prima di questa
        self.quando = time.time()

    @property
    def nome(self) -> str:
        return f"«{self.titolo[:70]}»" if self.titolo else "la finestra di prima"


_POSTI: OrderedDict[str, Posto] = OrderedDict()
_BLOCCO = threading.Lock()
_GESTO: ContextVar[dict | None] = ContextVar("jack_gesto", default=None)  # il gesto in corso in questo filo


# ------------------------------------------------------------------ Windows e Mac (le prove li sostituiscono)

def _davanti() -> int:
    """La finestra in primo piano (sul Mac il suo numero); 0 = non si sa."""
    if mac.altrove():
        try:
            return int((mac.finestre() or [{}])[0].get("numero") or 0)
        except Exception:  # noqa: BLE001
            return 0
    if not WINDOWS:
        return 0
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    for _ in range(6):  # mentre il primo piano passa da una finestra all'altra per un attimo non ce l'ha nessuna
        h = int(u.GetForegroundWindow() or 0)
        if h:
            return h
        time.sleep(0.05)
    return 0


def _titolo(finestra: int) -> str:
    if mac.altrove():
        try:
            return next((mac.nome_finestra(w) for w in mac.finestre() if w["numero"] == finestra), "")
        except Exception:  # noqa: BLE001
            return ""
    if not WINDOWS:
        return ""
    import ctypes
    from ctypes import wintypes
    buf = ctypes.create_unicode_buffer(512)
    ctypes.windll.user32.GetWindowTextW(wintypes.HWND(finestra), buf, 512)
    return buf.value.strip()


def _zona(finestra: int) -> tuple | None:
    if not WINDOWS or mac.altrove():
        return None
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    if not ctypes.windll.user32.GetWindowRect(wintypes.HWND(finestra), ctypes.byref(r)):
        return None
    return r.left, r.top, r.right, r.bottom


def _esiste(finestra: int) -> bool:
    """La finestra c'e' ancora (anche ridotta a icona)? Non se e' su un altro desktop di Windows."""
    if mac.altrove():
        try:
            return any(w["numero"] == finestra for w in mac.finestre(ridotte=True))
        except Exception:  # noqa: BLE001
            return False
    if not WINDOWS:
        return False
    import ctypes
    from ctypes import wintypes

    from . import pc_chiudi
    u, h = ctypes.windll.user32, wintypes.HWND(finestra)
    return bool(u.IsWindow(h)) and (bool(u.IsIconic(h)) or bool(u.IsWindowVisible(h)) and not pc_chiudi._coperta(finestra))


def bloccata_da(finestra: int) -> int:
    """«Nuovo cliente» aperto sul gestionale: finche' non si chiude il gestionale non ascolta. La finestrella che lo tiene fermo; 0 = nessuna."""
    if not WINDOWS or mac.altrove() or not finestra:
        return 0
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    if u.IsWindowEnabled(wintypes.HWND(finestra)):
        return 0
    u.GetWindow.restype = wintypes.HWND
    popup = int(u.GetWindow(wintypes.HWND(finestra), 6) or 0)   # GW_ENABLEDPOPUP
    return popup if popup and popup != finestra and u.IsWindowVisible(wintypes.HWND(popup)) else 0


def _sua_domanda(davanti: int, finestra: int) -> int:
    """La finestrella aperta su quella della chat («Salvare le modifiche?», «Apri»): e' davanti, o la tiene bloccata. 0 = no."""
    if not WINDOWS or mac.altrove():
        return 0
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetWindow.restype = u.GetLastActivePopup.restype = wintypes.HWND
    h = davanti
    for _ in range(6):
        h = int(u.GetWindow(wintypes.HWND(h), 4) or 0)  # GW_OWNER: di chi e'
        if not h:
            break
        if h == finestra:
            return davanti
    if u.IsWindowEnabled(wintypes.HWND(finestra)):
        return 0
    popup = int(u.GetLastActivePopup(wintypes.HWND(finestra)) or 0)
    return popup if popup != finestra else 0


def _processo(finestra: int) -> int:
    if os.name != "nt":
        return 0
    import ctypes
    from ctypes import wintypes
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(finestra), ctypes.byref(pid))
    return pid.value


def _pila() -> list[tuple]:
    """Le finestre in vista dall'alto in basso: (quale, il suo programma, sinistra, alto, destra, basso). Non quelle che
    lasciano passare i clic, come la cornice di Jack."""
    if not WINDOWS or mac.altrove():
        return []
    import ctypes
    from ctypes import wintypes

    from . import pc_chiudi
    u, out = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(h, _l):
        w = wintypes.HWND(h)
        if u.IsWindowVisible(w) and not u.IsIconic(w) and not u.GetWindowLongW(w, -20) & 0x20:  # GWL_EXSTYLE, WS_EX_TRANSPARENT
            r = wintypes.RECT()
            if u.GetWindowRect(w, ctypes.byref(r)) and r.right > r.left and r.bottom > r.top and not pc_chiudi._coperta(h):
                out.append((int(h), _processo(h), r.left, r.top, r.right, r.bottom))
        return True

    u.EnumWindows(una, 0)
    return out


def _in_pila(pila: list[tuple], x: int, y: int) -> tuple:
    """(quale, il suo programma) della finestra piu' in alto in quel punto; (0, 0) = nessuna."""
    return next(((h, pid) for h, pid, x0, y0, x1, y1 in pila if x0 <= x < x1 and y0 <= y < y1), (0, 0))


def _sotto(x: int, y: int) -> int:
    """La finestra che riceverebbe un clic in quel punto (lo sa Windows, anche con quelle trasparenti); 0 = non si sa."""
    if not WINDOWS or mac.altrove():
        return 0
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    u.GetAncestor.restype = wintypes.HWND
    h = u.WindowFromPoint(wintypes.POINT(int(x), int(y)))
    return int(u.GetAncestor(wintypes.HWND(h), 2) or h or 0) if h else 0  # GA_ROOT


def _porta_davanti(finestra: int) -> bool:
    from . import pc_schermo
    return pc_schermo._metti_davanti(finestra)


def _programma(finestra: int) -> str:
    from . import dove_app
    return dove_app._exe(finestra)


def _mostra_scheda(finestra: int, titolo: str, quale: int) -> bool:
    from . import pc_chiudi
    return pc_chiudi.mostra_scheda(finestra, titolo, quale)


def _rileggi() -> dict:
    return elementi._interroga()


def _scatta(geo: tuple) -> bytes:
    """Quel pezzo di schermo (left, top, width, height), rimpicciolito e in bianco e nero."""
    return _piccola(foto.prendi(*geo))


def _piccola(img) -> bytes:
    from PIL import Image
    return img.convert("L").resize(FOTO, Image.BILINEAR).tobytes()


# ------------------------------------------------------------------ com'era e com'e'

_CONTATORI = re.compile(r"[\d●•*]+")


def _piano(testo) -> str:
    """Senza numeri, pallini e spazi strani: «(3) WhatsApp» e «(4) WhatsApp» sono la stessa finestra."""
    return " ".join(_CONTATORI.sub(" ", str(testo or "").replace("\u200b", "")).lower().split()).replace("( )", "").strip()


def _cose(voci: list[dict]) -> dict[tuple, tuple]:
    """Cosa si vede, e dove: {(tipo, nome): (x, y)}."""
    out: dict[tuple, tuple] = {}
    for e in voci:
        out.setdefault((e.get("t"), _piano(e.get("n"))), (e.get("x", 0), e.get("y", 0)))
    return out


def _campi(voci: list[dict]) -> Counter:
    """I campi con quello che c'e' scritto. Il nome esatto: in WhatsApp e' «Scrivi un messaggio per Mamma»."""
    return Counter((e["t"], _piano(e["n"]) if e["t"] == "Document" else " ".join(str(e["n"]).split()), "" if e.get("img") else e.get("v") or "")
                   for e in voci if e.get("t") in elementi._CAMPI)


def _cursore(voci: list[dict]) -> tuple | None:
    return next(((e["t"], " ".join(str(e.get("vero", e["n"])).split())) for e in voci if e.get("c") and e["t"] in elementi._CAMPI), None)


def _che_campo(prima: Counter, ora: Counter) -> str:
    """Il campo che non e' piu' come prima, a parole."""
    for (_t, nome, _v) in list((prima - ora).keys()) + list((ora - prima).keys()):
        if nome:
            return f"il campo «{nome[:60]}» non e' piu' come prima"
    return "in un campo non c'e' piu' scritto quello che c'era"


def diversa(p: Posto, voci: list[dict], titolo: str, tastiera: bool = False, posizioni: bool = False) -> str:
    """Perche' la finestra non e' piu' com'era ("" = e' com'era). Un orologio, un contatore o un messaggio nuovo non contano;
    un'altra pagina, un'altra conversazione o un campo cambiato si'. Con la tastiera si e' piu' severi: si scrive li' dentro."""
    ora = _cose(voci)
    campi = _campi(voci)
    if campi != p.campi:
        return _che_campo(p.campi, campi)
    cambiate = max(len(p.cose.keys() - ora.keys()), len(ora.keys() - p.cose.keys()))
    altro_titolo = _piano(titolo) != _piano(p.titolo)
    quota, minimo = (0.05, 2) if altro_titolo else (0.10, 4) if tastiera else (0.20, 4)
    if cambiate > max(minimo, len(p.cose) * quota):
        return "dentro c'e' altro"
    if posizioni:
        comuni = p.cose.keys() & ora.keys()
        spostate = sum(1 for k in comuni if max(abs(a - b) for a, b in zip(p.cose[k], ora[k])) > 6)
        if spostate > max(2, len(comuni) * 0.2):
            return "le cose non sono piu' nello stesso punto"
    return ""


def _foto_diversa(p: Posto, punto: tuple | None) -> str:
    """Le finestre che non si lasciano leggere, e i clic presi da una foto: si confrontano le immagini (solo dentro la
    finestra della chat, se il punto e' li')."""
    from PIL import Image, ImageChops
    prima, geo = p.foto
    try:
        a, b = (Image.frombytes("L", FOTO, x) for x in (prima, _scatta(geo)))
    except Exception:  # noqa: BLE001 - lo schermo non si lascia fotografare: non e' una prova che sia cambiato
        return ""
    if p.zona and (punto is None or p.zona[0] <= punto[0] < p.zona[2] and p.zona[1] <= punto[1] < p.zona[3]):
        fx, fy = FOTO[0] / max(1, geo[2]), FOTO[1] / max(1, geo[3])
        ritaglio = (max(0, int((p.zona[0] - geo[0]) * fx)), max(0, int((p.zona[1] - geo[1]) * fy)),
                    min(FOTO[0], int((p.zona[2] - geo[0]) * fx) + 1), min(FOTO[1], int((p.zona[3] - geo[1]) * fy) + 1))
        if ritaglio[2] - ritaglio[0] > 4 and ritaglio[3] - ritaglio[1] > 4:
            a, b = a.crop(ritaglio), b.crop(ritaglio)
    diversi = sum(ImageChops.difference(a, b).histogram()[26:])
    return "sullo schermo c'e' altro" if diversi > a.width * a.height * 0.04 else ""


def _com_era(p: Posto, tastiera: bool, punto: tuple | None) -> tuple[str, dict | None]:
    """Rilegge la finestra davanti e la confronta con quella che la chat aveva visto."""
    fine = time.time() + PRONTA
    messo_cursore = False
    while True:
        dati, perche = None, ""
        try:
            dati = _rileggi()
        except Exception:  # noqa: BLE001 - non si lascia leggere: restano la foto, il titolo e il punto dov'e'
            pass
        voci = (dati or {}).get("elementi") or []
        titolo, zona = _titolo(p.finestra) or (dati or {}).get("finestra") or "", _zona(p.finestra)
        if punto is not None and p.zona and zona != p.zona:
            return "l'hanno spostata o ha cambiato misura", None
        if punto is not None and p.foto:
            perche = _foto_diversa(p, punto)
        elif len(p.cose) >= POCHI:
            perche = diversa(p, voci, titolo, tastiera, punto is not None)
        elif p.foto:
            perche = _foto_diversa(p, None)
        elif _piano(titolo) != _piano(p.titolo):
            perche = "dentro c'e' altro"
        if not perche and tastiera and p.cursore and _cursore(voci) != p.cursore:
            # Tornata davanti col cursore da un'altra parte: lo si rimette nel campo dov'era, senza mouse.
            perche = "il cursore non e' piu' nel campo di prima"
            if not messo_cursore:
                messo_cursore = elementi.cursore_in(*p.cursore)
        if not perche or time.time() >= fine:
            return perche, dati
        time.sleep(0.25)


# ------------------------------------------------------------------ il gesto in corso

def mio() -> Posto | None:
    """Il posto della chat di adesso (None: non lo si sa ancora, o chi chiede non ha detto la chat)."""
    chat = insieme.chat_adesso()
    with _BLOCCO:
        return _POSTI.get(chat) if chat else None


def dimentica() -> None:
    """Una richiesta nuova: si riparte da quello che l'utente ha davanti. Anche i numeri dell'ultimo elenco non valgono piu': senza
    sapere di che finestra erano, «Campo di testo» poteva essere quello della finestra di un'altra chat (prova del 22/12)."""
    with _BLOCCO:
        _POSTI.pop(insieme.chat_adesso(), None)
    if insieme.chat_adesso():
        elementi._elenco().clear()


def _segna(p: Posto) -> None:
    try:
        p.pila = _pila()
    except Exception:  # noqa: BLE001
        pass
    gesto = _GESTO.get()
    if gesto is None:  # guardato senza il turno: i gesti fatti fin qui
        p.n = turno_schermo.leggi()["n"]
    else:  # il numero giusto lo mette finisci()
        gesto["altri"] = ""
    with _BLOCCO:
        if vecchio := _POSTI.get(insieme.chat_adesso()):
            p.prima = vecchio.finestra if vecchio.finestra != p.finestra else vecchio.prima
        _POSTI[insieme.chat_adesso()] = p
        _POSTI.move_to_end(insieme.chat_adesso())
        while len(_POSTI) > MASSIMO:
            _POSTI.popitem(last=False)


def comincia(stato: dict, nome: str = "") -> None:
    """Un gesto col turno in mano. «stato»: com'era lo schermo prima (turno_schermo.prendi). «nome»: quale gesto."""
    p = mio()
    altri = ""
    if p is not None and stato["n"] != p.n:
        chat, nome = stato.get("ultimo") or ["", ""]
        altri = ("intanto si e' aperta un'altra finestra di Jack" if chat == insieme.chat_adesso() else
                 f"intanto sullo schermo ha lavorato {nome or 'un altro lavoro di Jack'}")
    _GESTO.set({"altri": altri, "mosso": False, "nome": nome})


def finisci(n: int) -> None:
    """Il gesto e' finito; «n» = quanti ce ne sono stati in tutto, di tutte le chat."""
    p, gesto = mio(), _GESTO.get()
    _GESTO.set(None)
    if p is not None and gesto is not None and not gesto["altri"]:
        p.n = n


def ha_mosso() -> bool:
    """In questo gesto si e' cambiata la finestra davanti?"""
    return bool((_GESTO.get() or {}).get("mosso"))


def letto(dati: dict) -> None:
    """Jack ha appena ricevuto l'elenco di questa finestra: da qui in poi e' il posto della chat."""
    if not insieme.chat_adesso():
        return
    finestra = int(dati.get("hwnd") or 0)
    # Il titolo sempre dalla stessa parte: quello letto coi pulsanti in Chrome ha in piu' il nome del profilo.
    titolo = (_titolo(finestra) if finestra else "") or str(dati.get("finestra") or "")
    p = Posto(finestra, titolo, dati.get("elementi") or [], _zona(finestra) if finestra else None)
    if finestra and len(p.cose) < POCHI:
        _aggiungi_foto(p)
    _segna(p)
    mano.visto(dati.get("tick"))


def illeggibile() -> None:
    """Il gesto e' fatto ma la finestra davanti non si lascia leggere: il posto e' quella, com'e' adesso."""
    if not insieme.chat_adesso():
        return
    tick, finestra = mano.adesso(), _davanti()
    p = Posto(finestra, _titolo(finestra) if finestra else "", None, _zona(finestra) if finestra else None)
    if finestra:
        _aggiungi_foto(p)
    _segna(p)
    mano.visto(tick)


def _aggiungi_foto(p: Posto) -> None:
    if not WINDOWS or mac.altrove():
        return
    try:
        from . import pc_schermo
        geo = pc_schermo._geometria()
        p.foto = (_scatta(geo), geo)
    except Exception:  # noqa: BLE001 - senza foto restano il titolo e la finestra
        p.foto = None


def fotografato(img, geo: tuple, tick: int | None) -> str:
    """Jack ha appena avuto la foto dello schermo. Ritorna una nota per lui, se davanti c'e' il lavoro di un'altra chat."""
    if not insieme.chat_adesso():
        mano.guardato()
        return ""
    altro = turno_schermo.un_altro()
    if altro:
        return (f"Adesso lo schermo lo sta usando {altro['nome'] or 'un altro lavoro di Jack'} ({altro['cosa'] or 'in corso'}): "
                "quello che si vede davanti e' il suo lavoro, non il tuo.")
    finestra, vecchio = _davanti(), mio()
    p = Posto(finestra, _titolo(finestra) if finestra else "", None, _zona(finestra) if finestra else None)
    if vecchio and vecchio.finestra == finestra and _piano(vecchio.titolo) == _piano(p.titolo):
        p.cose, p.campi, p.cursore = vecchio.cose, vecchio.campi, vecchio.cursore
    if WINDOWS and not mac.altrove():
        try:
            p.foto = (_piccola(img), geo)
        except Exception:  # noqa: BLE001
            pass
    _segna(p)
    mano.visto(tick)
    return ""


# ------------------------------------------------------------------ prima di agire

def _di_jack(finestra: int) -> bool:
    from . import pc_chiudi
    return bool(finestra) and pc_chiudi.e_jack(_titolo(finestra), _programma(finestra))


def nota_jack(finestra: int | None = None) -> str:
    """Se davanti c'e' la finestra di Jack: li' l'utente gli sta scrivendo, il lavoro si fa in un'altra."""
    finestra = _davanti() if finestra is None else finestra
    if not insieme.chat_adesso() or not _di_jack(finestra):
        return ""
    from . import pc_schermo
    aperte = "; ".join(t.lstrip("» ")[:60] for t in pc_schermo.finestre_aperte()[:12])
    return ("\n(ATTENZIONE: questa e' la finestra di Jack, dove l'utente ti scrive. Se devi lavorare in un altro programma "
            f"portalo davanti con pc_finestre (porta_davanti) o pc_apri. Aperte adesso: {aperte or 'nessuna'}.)")


def _cambiato(perche: str) -> mano.Cambiato:
    """Non si e' toccato niente: a Jack arrivano il perche' e quello che c'e' adesso, per decidere da li'."""
    testo = (f"Non ho toccato niente: {perche}. Decidi da quello che c'e' adesso:" + elementi.dopo_azione(1.5) + nota_jack())
    return mano.Cambiato(testo)


def _riposo(p: Posto) -> float:
    davanti = _davanti()
    if _di_jack(davanti):
        return RIPOSO_JACK
    return mano.RIPOSO if davanti == p.finestra else RIPOSO_ALTROVE


def _aspetta_utente(p: Posto) -> None:
    while True:
        serve = _riposo(p)
        mano.aspetta(preso=True, riposo=serve)
        if _riposo(p) <= serve:  # nel frattempo puo' essersi spostato a lavorare in un'altra finestra
            return


def _chi(gesto: dict) -> str:
    return gesto.get("altri") or "l'utente ha usato il PC"


def _torna(p: Posto, gesto: dict) -> None:
    """Rimette davanti la finestra della chat (alla scheda del browser ci pensa _ritrova)."""
    davanti = _davanti()
    if davanti == p.finestra:
        if gesto.get("altri"):  # puo' averne una sopra anche se la tastiera e' ancora sua (una mano del browser di Jack)
            _porta_davanti(p.finestra)
        return
    if not _esiste(p.finestra):
        raise _cambiato(f"{_chi(gesto)} e {p.nome}, dove stavi lavorando, non c'e' piu'")
    gesto["mosso"] = True
    domanda = _sua_domanda(davanti, p.finestra)
    if domanda:
        if domanda != davanti:
            _porta_davanti(domanda)
        raise _cambiato(f"{_chi(gesto)} e su {p.nome} si e' aperta un'altra finestra")
    if not _porta_davanti(p.finestra):
        raise _cambiato(f"{_chi(gesto)} e Windows non mi lascia rimettere davanti {p.nome}")


def _ritrova(p: Posto, gesto: dict, tastiera: bool, punto: tuple | None) -> dict | None:
    """La finestra e' davanti: e' com'era? In un browser puo' esserci un'altra scheda (di solito quella di Jack): si torna
    sulla sua, senza mouse."""
    from . import pc_chiudi
    if _piano(_titolo(p.finestra)) != _piano(p.titolo) and _programma(p.finestra) in pc_chiudi._NOMI_BROWSER:
        for quale in range(4):
            if not _mostra_scheda(p.finestra, p.titolo, quale):
                break
            gesto["mosso"] = True
            perche, dati = _com_era(p, tastiera, punto)
            if not perche:
                return dati
    perche, dati = _com_era(p, tastiera, punto)
    if perche:
        raise _cambiato(f"{_chi(gesto)} e {p.nome} non e' piu' come l'avevi vista ({perche})")
    return dati


_NERE = {"ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS"}   # cmd, PowerShell e il Terminale di Windows
_DI_WINDOWS = {"svchost.exe", "services.exe", "taskeng.exe", "taskhostw.exe", "wininit.exe"}   # da qui partono le manutenzioni e le attivita' pianificate


def _intrusa(davanti: int, p: Posto) -> bool:
    """Una finestra nera comparsa da sola davanti al lavoro (una manutenzione di Windows, un programma pianificato): quando la chat ha guardato non c'era. Non quella che ha chiesto
    l'utente («apri il prompt»), non quella che si e' messo davanti lui, e non quella che ha aperto il programma in cui Jack lavora."""
    if not WINDOWS or mac.altrove() or not davanti or not p.finestra or davanti == p.finestra or not p.pila or davanti in {h for h, *_ in p.pila}:
        return False
    if (_GESTO.get() or {}).get("nome") == "apri" or mano.toccato():
        return False
    from . import pc_chiudi
    return pc_chiudi._classe(davanti) in _NERE and pc_chiudi._classe(p.finestra) not in _NERE and _esiste(p.finestra) and _da_sola(davanti, p)


def _da_sola(davanti: int, p: Posto) -> bool:
    """L'ha fatta partire Windows? Si risale chi ha aperto chi: «Esegui backup» in un gestionale apre un .bat che puo' fare una domanda (S/N), e nasconderlo dicendo «il clic non ha
    fatto niente» lo faceva partire due volte. Se non si sa, no: resta davanti e la si legge."""
    try:
        albero = _albero()
        chi, lavoro = _processo(davanti), {_processo(p.finestra), os.getpid()}
        if albero.get(chi, (0, ""))[1] == "windowsterminal.exe":   # il Terminale ospita la finestra di un altro: chi l'ha aperta ha appena fatto nascere un conhost
            nati = {pid: padre for pid, (padre, nome) in albero.items() if nome == "conhost.exe" and _nato(pid) >= p.quando - 2}
            if len(nati) > 1 and not all(_viene_da_windows(x, lavoro, albero) for x in nati.values()):   # un altro programma ha lanciato un comando in questo momento: quello dura un attimo, la finestra nera resta
                time.sleep(0.4)
                ancora = _albero()
                nati = {pid: padre for pid, padre in nati.items() if pid in ancora}
            nuovi = list(nati.values())
        else:
            nuovi = [chi]
        return bool(nuovi) and all(_viene_da_windows(x, lavoro, albero) for x in nuovi)
    except Exception:  # noqa: BLE001 - nel dubbio non si nasconde niente
        return False


def _viene_da_windows(pid: int, lavoro: set[int], albero: dict) -> bool:
    for _ in range(16):
        if pid in lavoro or pid not in albero:
            return False
        padre, nome = albero[pid]
        if nome in _DI_WINDOWS:
            return True
        if padre in albero and _nato(padre) > _nato(pid):   # quel numero adesso e' di un altro programma
            return False
        pid = padre
    return False


def _albero() -> dict[int, tuple[int, str]]:
    """{ogni programma acceso: (chi l'ha fatto partire, come si chiama)}."""
    import ctypes
    from ctypes import wintypes as w

    class Uno(ctypes.Structure):
        _fields_ = [("grande", w.DWORD), ("usi", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("modulo", w.DWORD), ("fili", w.DWORD), ("padre", w.DWORD), ("precedenza", w.LONG),
                    ("segni", w.DWORD), ("nome", w.WCHAR * 260)]
    k = ctypes.WinDLL("kernel32")
    k.CreateToolhelp32Snapshot.argtypes, k.CreateToolhelp32Snapshot.restype = (w.DWORD, w.DWORD), w.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (w.HANDLE, ctypes.POINTER(Uno))
    k.CloseHandle.argtypes = (w.HANDLE,)
    foto_, uno, tutti = k.CreateToolhelp32Snapshot(2, 0), Uno(), {}
    uno.grande = ctypes.sizeof(uno)
    try:
        ce = k.Process32FirstW(foto_, ctypes.byref(uno))
        while ce:
            tutti[uno.pid] = (uno.padre, uno.nome.lower())
            ce = k.Process32NextW(foto_, ctypes.byref(uno))
    finally:
        k.CloseHandle(foto_)
    return tutti


def _nato(pid: int) -> float:
    """Quando e' partito, come time.time(). 0 = non si sa."""
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.argtypes, k.OpenProcess.restype, k.CloseHandle.argtypes = (w.DWORD, w.BOOL, w.DWORD), w.HANDLE, (w.HANDLE,)
    k.GetProcessTimes.argtypes = (w.HANDLE, *[ctypes.POINTER(w.FILETIME)] * 4)
    if not (h := k.OpenProcess(0x1000, False, pid)):
        return 0.0
    try:
        t = [w.FILETIME() for _ in range(4)]
        return ((t[0].dwHighDateTime << 32) + t[0].dwLowDateTime) / 1e7 - 11_644_473_600 if k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)) else 0.0
    finally:
        k.CloseHandle(h)


def scosta_intrusa() -> str:
    """La si lascia lavorare dietro e davanti torna la finestra della chat: Jack nei terminali non lavora mai, e quella finestra gli rubava il clic a meta' (24/12/2026).
    Ritorna come si chiama; "" = non c'era niente da scostare."""
    p = mio()
    if p is None or not _intrusa(davanti := _davanti(), p) or not _porta_davanti(p.finestra):
        return ""
    mano.mio()
    return _titolo(davanti)[:60] or "una finestra nera"


def pronto(tastiera: bool = False, punto: tuple | None = None, preso: bool = False, ovunque: bool = False) -> dict | None:
    """Prima di un clic, dei tasti o della rotella: davanti c'e' la finestra che la chat ha visto, com'era? Se no la si rimette;
    se non e' piu' la stessa, mano.Cambiato e non si tocca niente. «punto»: si agisce a coordinate prese da una foto;
    «preso»: l'utente ha appena afferrato il mouse; «ovunque»: tasti che non riguardano la finestra davanti (win+d, alt+tab).
    Ritorna l'elenco riletto, se si e' dovuto rileggere."""
    p, gesto = mio(), _GESTO.get() or {}
    if not insieme.chat_adesso():
        mano.prima_di_agire(tastiera, preso)
        return None
    if ovunque or p is None or not p.finestra:
        mano.aspetta(preso)
        if tastiera and not ovunque and _di_jack(_davanti()):
            raise _cambiato("davanti c'e' la finestra di Jack, dove l'utente ti sta scrivendo, e i tasti finirebbero li'")
        mano.mio()
        return None
    toccato = preso or mano.toccato()
    if not toccato and not gesto.get("altri"):
        davanti = _davanti()
        if davanti in (0, p.finestra) or mac.altrove():  # sul Mac davanti possono risultare anche menu e finestrelle
            return None
        if punto is None and not tastiera and davanti == p.prima and not _esiste(p.finestra):
            # Una finestra di passaggio (un aggiornamento, un terminale) si e' aperta sopra al programma e se n'e' gia' andata: davanti c'e' di nuovo quella di prima. Si rilegge e si continua.
            dati = _rileggi()
            letto(dati)
            return dati
        if intrusa := scosta_intrusa():
            return _ritrova(p, {"altri": f"si era aperta da sola la finestra «{intrusa}»"}, tastiera, punto)
        raise _cambiato(f"davanti adesso c'e' «{_titolo(davanti)[:70]}», non piu' {p.nome} (si e' aperta da sola)")
    if toccato:
        _aspetta_utente(p)
    _torna(p, gesto)
    dati = _ritrova(p, gesto, tastiera, punto)
    if gesto:
        gesto["altri"] = ""
    mano.mio()
    return dati


def nostro(x: int, y: int) -> bool:
    """In quel punto c'e' la finestra davanti (o un suo menu)? True anche quando non si puo' sapere."""
    if not insieme.chat_adesso():
        return True
    davanti, sotto = _davanti(), _sotto(x, y)
    return not davanti or not sotto or sotto == davanti or _processo(sotto) == _processo(davanti)


def _come_nella_foto(x: int, y: int) -> bool:
    """In quel punto c'e' la stessa finestra (o lo stesso programma) che c'era quando questa chat ha guardato?"""
    p = mio()
    prima, ora = _in_pila(p.pila, x, y) if p else (0, 0), _in_pila(_pila(), x, y)
    return not prima[0] or not ora[0] or prima[0] == ora[0] or prima[1] == ora[1]


def scoperto(x: int, y: int, foto: bool = False) -> None:
    """Subito prima di cliccare: il clic lo prenderebbe un avviso di Windows, o una finestra comparsa sopra? Allora si porta
    su quella giusta, si aspetta che l'avviso se ne vada, e se resta li' non si clicca. «foto»: il punto viene da una foto, e
    puo' stare anche fuori dalla finestra davanti (la barra delle applicazioni)."""
    if not insieme.chat_adesso() or not WINDOWS or mac.altrove():
        return
    giusto = _come_nella_foto if foto else nostro
    fine, alzata = time.time() + SOPRA, False
    while not giusto(x, y):
        if not alzata:
            alzata = True
            _porta_davanti(_davanti())
            continue
        if time.time() >= fine:
            sopra = _titolo(_sotto(x, y)) or "un avviso di Windows"
            raise _cambiato(f"proprio in quel punto adesso c'e' sopra «{sopra[:70]}», e il clic l'avrebbe preso lei")
        time.sleep(0.3)


def per_leggere() -> str:
    """Prima di leggere la finestra davanti: se ce ne ha messa una un'altra chat, si rimette quella di questa. Se e' stato
    l'utente si legge quella che ha davanti lui, dicendolo (la nota da aggiungere all'elenco)."""
    p, gesto = mio(), _GESTO.get() or {}
    if p is None or not p.finestra:
        return ""
    davanti = _davanti()
    if davanti == p.finestra or not davanti:
        return ""
    if scosta_intrusa():   # una finestra nera di Windows, aperta da sola fra un gesto e l'altro: Jack leggeva quella, e scriveva il nome del file nel vuoto (24/12/2026)
        return ""
    if gesto.get("altri") and not mano.toccato() and _esiste(p.finestra) and not _sua_domanda(davanti, p.finestra):
        gesto["mosso"] = True
        if _porta_davanti(p.finestra):
            return ""
    if not _esiste(p.finestra):
        return f"\n({p.nome}, dove stavi lavorando, non c'e' piu': questa e' un'altra finestra.)"
    if _sua_domanda(davanti, p.finestra):
        return ""
    return (f"\n(Questa non e' la finestra dove stavi lavorando: era {p.nome}, ed e' ancora aperta. Per tornarci: pc_finestre con "
            "porta_davanti.)")


def cambiata_intanto(prima: Posto | None) -> str:
    """Appena letta: era un'altra, comparsa proprio in quel momento sopra a quella dove Jack stava lavorando? Senza dirlo l'AI credeva sparito il programma di prima (24/12/2026)."""
    ora = mio()
    if not WINDOWS or mac.altrove() or prima is None or ora is None or not prima.finestra or ora.finestra in (0, prima.finestra) or not _esiste(prima.finestra) \
            or _sua_domanda(ora.finestra, prima.finestra) or _processo(ora.finestra) == _processo(prima.finestra):
        return ""
    return (f"\n(Questa non e' la finestra dove stavi lavorando: era {prima.nome}, ed e' ancora aperta. Per tornarci: pc_finestre con "
            "porta_davanti.)")


def da_rimettere() -> bool:
    """Per una foto: un'altra chat ha lasciato davanti la sua finestra, e adesso ha finito?"""
    p = mio()
    if p is None or not p.finestra or turno_schermo.leggi()["n"] == p.n or turno_schermo.un_altro() or mano.toccato():
        return False
    davanti = _davanti()
    return davanti not in (0, p.finestra) and _esiste(p.finestra) and not _sua_domanda(davanti, p.finestra)


def rimetti() -> None:
    p, gesto = mio(), _GESTO.get() or {}
    if p is not None and p.finestra and _davanti() != p.finestra:
        gesto["mosso"] = True
        _porta_davanti(p.finestra)


def altra_finestra(prima: int) -> bool:
    """Mentre si scrive: davanti e' comparsa un'altra finestra? (Il menu Start ne cambia una da solo appena si scrive.)"""
    if not insieme.chat_adesso() or mac.altrove():
        return False
    ora = _davanti()
    return bool(prima and ora and ora != prima) and not (_di_start(prima) or _di_start(ora))


_START = {"searchhost.exe", "startmenuexperiencehost.exe", "searchapp.exe", "searchui.exe", "shellexperiencehost.exe",
          "textinputhost.exe"}


def _di_start(finestra: int) -> bool:
    """Start, la ricerca, il pannello delle emoji: si aprono e si chiudono sopra a tutto. A ogni Windows cambiano nome, ma stanno sempre
    nella stessa cartella."""
    from . import dove_app
    return _programma(finestra) in _START or "\\systemapps\\" in dove_app._percorso(finestra).lower()


# ------------------------------------------------------------------ per il server

def dove(a: dict) -> dict:
    """La finestra dove andrebbe il prossimo gesto di questa chat: «titolo» e «id». Con «id» (quello di prima) dice anche se
    quella finestra, o quella scheda, e' ancora «aperta»."""
    from . import pc_chiudi, pc_schermo
    p = mio()
    finestra = p.finestra if p is not None and p.finestra and _esiste(p.finestra) else _davanti()
    titolo = _titolo(finestra) if finestra else pc_schermo.finestra_davanti()
    if p is not None and finestra == p.finestra and _programma(finestra) in pc_chiudi._NOMI_BROWSER \
            and not pc_chiudi._stesso(titolo, p.titolo):
        titolo = p.titolo or titolo  # davanti c'e' un'altra scheda: prima del gesto si torna sulla sua
    esito = {"titolo": titolo, "id": finestra}
    if a.get("id"):
        try:
            prima = int(a["id"])
        except (TypeError, ValueError):
            return esito
        esito["aperta"] = _esiste(prima) and (not a.get("era") or pc_chiudi._stesso(_titolo(prima), str(a["era"])))
    return esito
