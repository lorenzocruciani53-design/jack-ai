"""Un messaggio su WhatsApp in un colpo solo: finestra davanti, cerca il contatto, controlla il
nome in cima alla chat, scrive e invia. Senza modello AI di mezzo: pochi secondi invece di minuti.
Regola ferma: se il nome in cima non e' esattamente quello chiesto, non spedisce niente."""
from __future__ import annotations

import os
import re
import time
import unicodedata

from . import elementi, pc_avanzato as av


class Errore(Exception):
    """Messaggio comprensibile, da mostrare cosi' com'e'."""


def _pulito(testo: str) -> str:
    """Per confrontare i nomi: senza accenti, emoji, cuoricini e maiuscole."""
    t = unicodedata.normalize("NFKD", testo or "").casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in t if not unicodedata.combining(c)).split())


# --- quello che tocca davvero il PC (nelle prove si sostituisce) ---------------------

def _vedi() -> tuple[tuple[int, int, int, int], list[dict]]:
    """(sinistra, alto, larghezza, altezza) della finestra davanti e quello che contiene."""
    import ctypes
    from ctypes import wintypes

    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    r = wintypes.RECT()
    u.GetWindowRect(wintypes.HWND(u.GetForegroundWindow()), ctypes.byref(r))
    dati = elementi._interroga(altri=("Text",), limite=2500)
    return (r.left, r.top, r.right - r.left, r.bottom - r.top), dati["elementi"]


def _clic(x: int, y: int) -> None:
    pg = av._pyautogui()
    av.mano.prima_di_agire()
    av.mano.muovi(x, y, 0.2)
    pg.click(x, y)
    av.mano.mio()


def _tasti(*tasti: str) -> None:
    pg = av._pyautogui()
    av.mano.prima_di_agire(tastiera=True)
    pg.hotkey(*tasti)
    av.mano.mio()


def _scrivi(testo: str) -> None:
    esito, _ = av.scrivi_testo(testo)
    if esito.startswith("PAUSA"):
        raise Errore("Ti sei messo a usare il PC mentre scrivevo: non ho inviato niente.")


def _apri() -> None:
    """Porta davanti WhatsApp: la finestra gia' aperta, o l'app, o il sito."""
    if av.porta_davanti("WhatsApp"):
        return
    try:
        os.startfile("whatsapp:")  # type: ignore[attr-defined]  # l'app di WhatsApp, se c'e'
        time.sleep(2.5)
        if av.porta_davanti("WhatsApp"):
            return
    except OSError:
        pass
    os.startfile("https://web.whatsapp.com")  # type: ignore[attr-defined]
    time.sleep(3)


# --- il giro ------------------------------------------------------------------------

def _casella_cerca(finestra, voci) -> dict | None:
    sin, alto, largo, altezza = finestra
    campi = [e for e in voci if e["t"] in ("Edit", "ComboBox") and e["x"] < sin + largo * 0.45 and e["y"] < alto + altezza * 0.4]
    con_nome = [e for e in campi if re.search(r"cerca|ricerca|search", e["n"], re.I)]
    return (con_nome or campi or [None])[0]


def _casella_messaggio(finestra, voci) -> dict | None:
    sin, alto, largo, altezza = finestra
    campi = [e for e in voci if e["t"] in ("Edit", "Document", "ComboBox")
             and e["x"] > sin + largo * 0.35 and e["y"] > alto + altezza * 0.7]
    return max(campi, key=lambda e: e["y"]) if campi else None


def _aspetta(cosa, secondi: float):
    fine = time.monotonic() + secondi
    while True:
        finestra, voci = _vedi()
        usa = next((e for e in voci if e["t"] == "Button" and _pulito(e["n"]) in ("usa qui", "usa in questa finestra", "use here")), None)
        if usa:  # «WhatsApp e' aperto in un'altra finestra»
            _clic(usa["x"], usa["y"])
            time.sleep(1.5)
            continue
        trovato = cosa(finestra, voci)
        if trovato or time.monotonic() > fine:
            return trovato, finestra, voci
        time.sleep(0.5)


def manda(contatto: str, testo: str) -> str:
    """Spedisce e ritorna la frase da dire all'utente; Errore se non e' sicuro di dove scrive."""
    contatto, testo = " ".join(contatto.split()), (testo or "").strip()
    if not contatto or not testo:
        raise Errore("Mi serve sia a chi mandarlo sia cosa scrivere.")
    voluto = _pulito(contatto)
    _apri()
    cerca, finestra, _ = _aspetta(_casella_cerca, 25)
    if not cerca:
        raise Errore("Non ho inviato: non trovo la casella di ricerca di WhatsApp. È collegato e aperto?")
    _clic(cerca["x"], cerca["y"])
    _tasti("ctrl", "a")
    _scrivi(contatto)
    time.sleep(1.2)
    finestra, voci = _vedi()
    sin, alto, largo, altezza = finestra
    riga = next((e for e in voci if _pulito(e["n"]) == voluto and e["x"] < sin + largo * 0.45 and e["y"] > cerca["y"] + 20), None)
    if riga:
        _clic(riga["x"], riga["y"])
    else:
        _tasti("enter")  # apre il primo risultato; il nome si controlla comunque qui sotto
    time.sleep(0.9)

    def in_cima(f, v):
        return [e["n"] for e in v if e["n"] and e["x"] > f[0] + f[2] * 0.32 and e["y"] < f[1] + f[3] * 0.22]

    finestra, voci = _vedi()
    nomi = in_cima(finestra, voci)
    if not any(_pulito(n) == voluto for n in nomi):
        simile = next((n for n in nomi if voluto in _pulito(n)), "")
        raise Errore(f"Non ho inviato: in WhatsApp trovo «{simile}», non «{contatto}». Se è quel contatto, ripetimi il comando con quel nome."
                     if simile else f"Non ho inviato: non trovo in WhatsApp una chat che si chiami «{contatto}». Scrivimi il nome esatto del contatto.")
    campo = _casella_messaggio(finestra, voci)
    if not campo:
        raise Errore(f"Ho aperto la chat di {contatto} ma non trovo dove scrivere: non ho inviato niente.")
    _clic(campo["x"], campo["y"])
    _tasti("ctrl", "a")  # una bozza lasciata li' non deve partire insieme
    _scrivi(testo)
    time.sleep(0.2)
    _tasti("enter")
    return f"Messaggio inviato a {contatto} su WhatsApp: «{testo}»"


# --- capire la frase ------------------------------------------------------------------

# Come si chiama qualcuno per parentela: il nome vero del contatto si chiede una volta sola.
_LEGAMI = (r"(?:mia|mio)\s+(?:ragazza|ragazzo|fidanzata|fidanzato|moglie|marito|mamma|madre|pap[aà]|padre|sorella|fratello|"
           r"nonna|nonno|amica|amico)|mamma|pap[aà]")
_INIZIO = (r"^\s*(?:(?:ehi|ciao)\s+)?(?:jack[\s,]+)?(?:(?:per favore|per piacere)[\s,]+)?(?:(?:mi\s+)?(?:puoi|potresti)\s+)?"
           r"(?:in?i?via(?:re)?|manda(?:re)?|scrivi(?:re)?|spedisci)\s+"
           r"(?:(?:un\s+)?(?:messaggio|whatsapp|messaggino)\s+)?(?:(?:su|con)\s+whatsapp\s+)?")
_A = r"(?:a|ad|al|alla)\s+(?:(?:la|il|l')\s*)?"
_DICENDO = r"(?:\s*[:,]\s*|\s+(?:dicendo(?:le|gli)?|con\s+scritto|scrivendo(?:le|gli)?|con\s+il\s+testo|che\s+dice|che)\s+)"
_SALUTO = r"(?=(?:ciao|ehi|buongiorno|buonasera|buonanotte|hey|salve)\b)"
_CONTATTO = r"(?P<chi>" + _LEGAMI + r"|[^\s:,]+(?:\s+[^\s:,]+){0,2}?)"
_FRASI = (
    re.compile(_INIZIO + _A + _CONTATTO + r"(?:\s+(?:su|in)\s+whatsapp)?" + _DICENDO + r"(?P<cosa>.+)$", re.I | re.S),
    # senza «dicendo» il confine deve essere chiaro: un legame, o un nome solo seguito da un saluto
    re.compile(_INIZIO + _A + r"(?P<chi>" + _LEGAMI + r")(?:\s+(?:su|in)\s+whatsapp)?\s+(?P<cosa>.+)$", re.I | re.S),
    re.compile(_INIZIO + _A + r"(?P<chi>[^\s:,]+)(?:\s+(?:su|in)\s+whatsapp)?\s+" + _SALUTO + r"(?P<cosa>.+)$", re.I | re.S),
)
_NON_QUI = re.compile(r"\b(mail|e-mail|email|sms|telegram|instagram|discord)\b", re.I)
_NON_TESTO = re.compile(r"^(?:(?:la|il|lo|le|i|gli|una?|quell[ao]|quest[ao])\s+)?(?:foto|file|documento|video|allegato|audio|posizione|pdf)\b|\?$", re.I)


def riconosci(messaggio: str) -> tuple[str, str] | None:
    """(contatto, testo) se la frase chiede senza dubbi di spedire un testo, altrimenti None."""
    t = (messaggio or "").strip().replace("’", "'")
    if not t or len(t) > 600 or _NON_QUI.search(t[:60]):
        return None
    for frase in _FRASI:
        m = frase.match(t)
        if m:
            chi, cosa = " ".join(m.group("chi").split()), m.group("cosa").strip().strip("\"«»“”").strip()
            cosa = re.sub(r"^(?:il\s+messaggio|sto\s+messaggio|questo\s+messaggio)\s*:?\s*", "", cosa, flags=re.I)
            cosa = re.sub(r"\s+(?:sto|questo)\s+messaggio(?:\s+tipo)?\s*$", "", cosa, flags=re.I)
            if chi.split()[0].lower() in ("schermo", "capo", "mano", "macchina", "video"):  # «scrivi a schermo che...»
                return None
            if not cosa or _NON_TESTO.search(cosa):
                return None
            return chi, cosa
    return None


def e_un_legame(chi: str) -> bool:
    return bool(re.fullmatch(_LEGAMI, chi.strip(), re.I))


_RICORDO = re.compile(r"Su WhatsApp «(?P<legame>[^»]+)» è «(?P<nome>[^»]+)»")


def ricordo(legame: str, nome: str) -> str:
    return f"Su WhatsApp «{legame.lower()}» è «{nome}»"


def nome_ricordato(legame: str, fatti: list[dict]) -> str:
    for f in reversed(fatti):
        m = _RICORDO.search(str(f.get("testo", "")))
        if m and _pulito(m.group("legame")) == _pulito(legame):
            return m.group("nome")
    return ""
