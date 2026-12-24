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

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
