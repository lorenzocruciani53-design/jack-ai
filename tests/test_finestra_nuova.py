"""«Blocco note a sinistra e calcolatrice a destra»: la finestra che si affianca e' quella del programma, non un'altra nata nello stesso momento (24/12/2026).

    python tests/test_finestra_nuova.py      Finestre finte: non apre e non sposta niente."""
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
for flusso in (sys.stdout, sys.stderr):
    flusso.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("JACK_SENZA_CORNICE", "1")

from app import finestre_pc as F  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print("OK  " if c else "FAIL", nome, "" if c else f"  -> {extra!r}"[:500])


def finestra(numero, titolo, exe="x.exe", ridotta=False):
    return {"numero": numero, "titolo": titolo, "exe": exe, "ridotta": ridotta}


def prova(nome, *quando, misure=None, **attese):
    """quando: (dopo quanti secondi, finestra). Restituisce (quella scelta, quanto ha aspettato)."""
    inizio = time.monotonic()
    F._aperte = lambda: [CLIENTI, *(f for dopo, f in quando if time.monotonic() - inizio >= dopo)]
    F._riquadro = lambda n: (misure or {}).get(n, (10, 10, 500, 400))
    scelta = F._la_nuova(nome, {CLIENTI["numero"]}, **{"conosciuto": 1.0, "nuova": 0.4, "niente": 0.7, **attese})
    return (scelta or {}).get("numero"), time.monotonic() - inizio


CLIENTI = finestra(1, "Gestionale Verdolini - Clienti")
CONSOLE, CALC = finestra(2, r"C:\Windows\system32\wsl.exe", "wsl.exe"), finestra(3, "Calcolatrice", "applicationframehost.exe")

n, s = prova("Calcolatrice", (0, CALC))
ver(n == 3 and s < 0.2, "la finestra giusta c'e' gia': nessuna attesa", (n, s))
n, s = prova("Calcolatrice", (0, CONSOLE), (0.5, CALC))
ver(n == 3 and s < 0.9, "prima compare una console, poi la calcolatrice: aspetta la calcolatrice", (n, s))
n, s = prova("Calcolatrice", (0, CONSOLE), misure={2: (0, 0, 0, 0)})
ver(n is None and s >= 1.0, "una console vuota che si sta chiudendo non e' la calcolatrice", (n, s))
n, s = prova("Calcolatrice", (0, finestra(4, "Rechner X", "calcx.exe")))
ver(n == 4 and s >= 1.0, "se il nome non si riconosce proprio, alla fine prende quella nata adesso", (n, s))
n, s = prova("il programma dei preventivi", (0.1, finestra(5, "ACME 3", "acme.exe")))
ver(n == 5 and 0.35 < s < 0.9, "un programma che si presenta con un altro nome: poca attesa", (n, s))
n, s = prova("il programma dei preventivi", (0.1, finestra(6, "ACME 3", "acme.exe", ridotta=True)), misure={6: (0, 0, 0, 0)})
ver(n == 6, "anche se si apre ridotta a icona", (n, s))
n, s = prova("il programma dei preventivi")
ver(n is None and 0.6 < s < 1.2, "non si e' aperto niente: lo dice, senza prendere quella che c'era", (n, s))

# ---------------------------------------------------------------- una finestra rimasta dove c'era un altro schermo torna dentro (25/12/2026)
from types import SimpleNamespace as N  # noqa: E402

from app import pc_schermo as S  # noqa: E402

UNO, DUE = [(0, 0, 1280, 720)], [(0, 0, 1280, 720), (1280, 0, 1920, 1040)]
for riquadro, schermi, si, nome in (((100, 100, 600, 400), UNO, True, "in mezzo"), ((-2593, 160, 626, 463), UNO, False, "a sinistra, dove non c'e' piu' niente"), ((1400, 50, 600, 400), UNO, False, "a destra, staccato"),
                                    ((1400, 50, 600, 400), DUE, True, "a destra, col secondo schermo acceso"), ((-8, -8, 1296, 736), UNO, True, "ingrandita, col suo bordo"), ((900, 100, 600, 400), UNO, True, "un po' di fuori, l'ha messa cosi' lui"),
                                    ((1000, -380, 600, 400), UNO, False, "sopra: la barra non si prende piu'"), ((1100, 100, 400, 700), DUE, True, "a cavallo di due schermi")):
    ver(F._si_vede(riquadro, schermi) is si, f"una finestra {nome}: {'si vede' if si else 'non si vede'}", riquadro)
SUA, mosse = [(-2593, 160, 626, 463)], []
finte = {"_riquadro": lambda n: SUA[0], "_schermi_win": lambda: UNO, "_area": lambda n, s: UNO[0], "_disponi": lambda n, z: (mosse.append(z), SUA.__setitem__(0, z)), "WINDOWS": True,
         "_win": lambda: (None, None, N(IsIconic=lambda n: False), None)}
vere = {k: getattr(F, k) for k in finte}
altrove, F.mac.altrove = F.mac.altrove, lambda: False
for k, v in finte.items():
    setattr(F, k, v)
r = F.rientra(7)
ver("riportata dentro" in r and mosse == [(327, 128, 626, 463)], "torna al centro, grande com'era", (r, mosse))
ver(F.rientra(7) == "" and len(mosse) == 1, "adesso si vede: non si tocca piu'")
SUA[0], F._disponi = (5000, 100, 600, 400), lambda n, z: None
ver("non si lascia spostare" in F.rientra(7), "un programma che non si lascia spostare: si dice, non «fatto»")
F._riquadro = lambda n: (_ for _ in ()).throw(OSError("chiusa"))
ver(F.rientra(7) == "" and F.rientra(0) == "", "una finestra che non dice dov'e': si lavora come prima")
for k, v in vere.items():
    setattr(F, k, v)
APERTE = [{"numero": 5, "titolo": "Etichette in Dispensa 2.0 - foglio non salvato", "exe": "etichette.exe", "ridotta": False}, {"numero": 6, "titolo": "Posta", "exe": "posta.exe", "ridotta": False}]
vera, F._aperte = F._aperte, lambda: APERTE
W = [N(_hWnd=a["numero"], title=a["titolo"]) for a in APERTE]
for detto, giusta in (('"etichette in dispensa 2.0 - foglio non salvato"', 5), ("«posta»", 6), ("etichette dispensa", 5), ("fatture", None), ('""', None), ("etichette in dispenza", 5), ("fatture in dispenza", None), ("dispenza", None)):
    t = S._quella_che_dice(detto, W, lambda w: w._hWnd)
    ver([w._hWnd for w in t] == ([giusta] if giusta else []), f"porta davanti {detto}: {'trovata' if giusta else 'non c e'}", t)
F._aperte, F.mac.altrove = vera, altrove

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
