"""In quale programma l'utente vuole il disegno: «disegna una casa in GIMP», «dipingi un tramonto su Krita», «sulla lavagna di Excalidraw». Se non lo dice: Paint su Windows, e sul Mac o su
Linux uno di quelli che il computer ha (lo sceglie app/disegno_ovunque.py, che gira la' e impara il programma provando). Solo regole, niente AI."""
from __future__ import annotations

import re

VERSIONE_PC = 19   # da qui il Jack per il computer disegna anche fuori da Paint, sul Mac e su Linux (pc_strumenti.VERSIONE): quello di prima lo farebbe in Paint

_NOMI = (("GIMP", r"(?:the )?gimp"), ("Krita", r"krita"), ("Photoshop", r"(?:adobe )?photo ?shop"), ("paint.net", r"paint ?\.? ?net"), ("Pinta", r"pinta"), ("KolourPaint", r"[kc]olou?r ?paint"),
         ("MyPaint", r"mypaint"), ("mtPaint", r"mtpaint"), ("Drawing", r"drawing(?= *(?:[.,;:!?]|$))"), ("Paintbrush", r"paint ?brush"), ("JS Paint", r"js ?paint(?:\.app)?"), ("tldraw", r"tl ?draw"), ("Aseprite", r"aseprite"),
         ("MediBang", r"medi ?bang(?: paint)?"), ("FireAlpaca", r"fire ?alpaca"), ("Clip Studio", r"clip ?studio(?: paint)?"), ("Sketchbook", r"(?:autodesk )?sketchbook"), ("Affinity", r"affinity(?: photo)?"),
         ("Pixelmator", r"pixelmator(?: pro)?"), ("Excalidraw", r"excalidraw|lavagna|white ?board"))
_TUTTI = "|".join(r for _, r in _NOMI)
# Ci vuole «in», «su», «usando»…: «disegna la lavagna di una scuola» e «una pinta di birra» sono soggetti, non programmi.
IN_UNO = (r"\b(?:in|su|sul|sullo|sulla|con|col|dentro|nel|nella|on|onto|with|inside|en|dans|sur|mit|auf|no|na|em|usa|usando|using|use|apri|open|abre|ouvre)\s+"
          r"(?:(?:il|lo|la|l'|the|un|una|a|an|mio|mia|my|programma|program|app|lavagna|whiteboard|online|di|of|chiamat[oa])\s+){0,4}(?:" + _TUTTI + r")\b(?!\s*3d)")
_DETTO = re.compile(IN_UNO + r"|^\W*(?:gimp|krita|photoshop|excalidraw|kolourpaint|paint\.net)\b(?=\s*[,:])", re.I)
_PAINT = re.compile(r"^(?:ms\s*|microsoft\s+)?paint(?:\.exe)?$|^mspaint(?:\.exe)?$", re.I)
_DA_DISEGNO = re.compile(r"\b(?:gimp|krita|photoshop|paint\.net|pinta|kolourpaint|mypaint|mtpaint|excalidraw|tldraw|aseprite|medibang|firealpaca|sketchbook|pixelmator)\b|clip studio|js ?paint|gnu image manipulation", re.I)


def nominato(chiesto) -> str:
    """Il programma detto dall'utente, col suo nome giusto. "" = non l'ha detto, o e' Paint."""
    m = _DETTO.search(" ".join(str(chiesto or "").replace("’", "'").split()))
    return next((nome for nome, regola in _NOMI if re.search(rf"\b(?:{regola})\W*$", m[0], re.I)), "") if m else ""


def sa(pc: dict) -> bool:
    """Il Jack di quel computer sa disegnare anche fuori da Paint?"""
    versione = str(pc.get("versione") or "")
    return versione.isdigit() and int(versione) >= VERSIONE_PC


def windows(sistema) -> bool:
    return str(sistema or "win").lower().startswith("win")


def programma(argomenti: dict, chiesto, sistema) -> str:
    """Quello da mandare al computer: "" = Paint su Windows (come sempre), o su un Mac e su Linux uno da disegno che c'e'. Le parole dell'utente contano piu' di quello che scrive l'AI."""
    detto = nominato(chiesto) or " ".join(str(argomenti.get("programma") or "").split())[:60]
    return "" if _PAINT.search(detto) else detto


def da_disegno(testo) -> bool:
    """Il nome di un programma (o il titolo di una finestra) dove si disegna, che non e' Paint."""
    return bool(_DA_DISEGNO.search(str(testo or "")))


def manca(pc: dict) -> str:
    return (f"NON DISEGNATO: Jack su {pc.get('nome')} e' una versione che disegna solo in Paint su Windows. Di' all'utente in una frase che chiudendo e riaprendo Jack su quel computer si aggiorna, "
            "e poi disegna anche in altri programmi. Non aprirne uno per provarci a mano.")
