"""«Calendario delle partite per 6 squadre», «tabellone a 8», «turni di pulizia per Ada, Leo, Ugo e Mia»: ognuno incontra tutti, nessuno salta un giro (1/1/2027).

Un'AI qui ripete una partita e ne dimentica un'altra. Le partite escono dal metodo del cerchio; gli abbinamenti del tabellone si sorteggiano."""
from __future__ import annotations

import math
import random
import re
from datetime import date, timedelta

from . import maniere
from .conti_detti import cifre
from .tempo import GIORNI, MESI

_caso = random.SystemRandom()
_GIOCA = r"(?:squadre|giocatori|giocatrici|persone|coppie|partecipanti|amici|amiche|concorrenti|ragazzi|bambini)"
_NOMI = re.compile(r"(?i)\A[a-zà-ÿ0-9][a-zà-ÿ0-9 '.-]{0,24}\Z")


def _nomi(x: str) -> list[str]:
    fuori = [p.strip(" .") for p in re.split(r"[,;\n]|\s(?:e|ed)\s", x) if p.strip(" .")]
    return fuori if len(fuori) >= 2 and all(_NOMI.match(p) for p in fuori) and len({p.lower() for p in fuori}) == len(fuori) else []


def giornate(chi: list[str]) -> list[list[tuple[str, str]]]:
    """Il girone: ognuno contro tutti una volta. Se sono dispari, a turno uno riposa ("")."""
    giro = list(chi) + ([""] if len(chi) % 2 else [])
    n, fuori = len(giro), []
    for k in range(n - 1):
        coppie = [(giro[i], giro[n - 1 - i]) for i in range(n // 2)]
        if k % 2:   # una volta in casa e una fuori, per quanto si puo'
            coppie[0] = coppie[0][::-1]
        fuori.append(coppie)
        giro = [giro[0], giro[-1], *giro[1:-1]]
    return fuori


def _girone(chi: list[str], ritorno: bool, nomi: bool) -> str:
    andata = giornate(chi)
    righe = []
    for k, coppie in enumerate(andata, 1):
        vere, riposa = [c for c in coppie if all(c)], next((a or b for a, b in coppie if not (a and b)), "")
        righe.append(f"**{k}ª giornata:** " + ", ".join(f"{a} - {b}" for a, b in vere) + (f" (riposa {riposa})" if riposa else ""))
    partite = len(chi) * (len(chi) - 1) // 2
    testa = f"{len(chi)} {'partecipanti' if nomi else 'squadre'}, {len(andata)} giornate, {partite} partite: ognuna incontra tutte le altre una volta." if not nomi else f"{len(andata)} giornate, {partite} partite: ognuno incontra tutti gli altri una volta."
    return testa + "\n\n" + "\n".join(f"- {r}" for r in righe) + (f"\n\nAl **ritorno** si rigioca nello stesso ordine, a campi invertiti: in tutto {partite * 2} partite." if ritorno else "")


def _tabellone(chi: list[str], sorteggiati: bool) -> str:
    n = len(chi)
    if sorteggiati:
        _caso.shuffle(chi)
    posti = 2 ** math.ceil(math.log2(n))
    passano = posti - n   # chi salta il primo turno
    turni = {2: "Finale", 4: "Semifinali", 8: "Quarti di finale", 16: "Ottavi di finale", 32: "Sedicesimi di finale"}
    dentro, gare = chi[:passano], chi[passano:]
    righe = [f"**{turni[posti]}**" + (f" ({', '.join(dentro)} {'passa' if passano == 1 else 'passano'} senza giocare)" if passano else "")]
    righe += [f"- {k}. {gare[2 * k - 2]} - {gare[2 * k - 1]}" for k in range(1, len(gare) // 2 + 1)]
    vivi = dentro + [f"vincente {k}" for k in range(1, len(gare) // 2 + 1)]
    conta = len(gare) // 2
    while len(vivi) > 1:
        righe += ["", f"**{turni[len(vivi)]}**"]
        nuovi = []
        for i in range(len(vivi) // 2):   # il primo con l'ultimo: chi e' passato senza giocare non incontra subito un altro cosi'
            conta += 1
            righe.append(f"- {conta}. {vivi[i]} - {vivi[-1 - i]}")
            nuovi.append(f"vincente {conta}")
        vivi = nuovi
    return f"{n} {'partecipanti' if sorteggiati else 'squadre'}, {n - 1} partite: chi perde esce." + (" Gli abbinamenti li ho sorteggiati." if sorteggiati else "") + "\n\n" + "\n".join(righe)


def _pulizie(chi: list[str], cosa: str, settimane: int, oggi: date, ogni_giorno: bool) -> str:
    da = oggi + timedelta(-oggi.weekday() % 7)   # dal prossimo lunedi' (oggi, se e' lunedi')
    detto = lambda d: f"{d.day} {MESI[d.month - 1]}"   # noqa: E731
    if ogni_giorno:
        testa = "| Settimana | " + " | ".join(g[:3] for g in GIORNI) + " |\n|" + "---|" * 8
        righe = [f"| {detto(da + timedelta(7 * s))} | " + " | ".join(chi[(7 * s + g) % len(chi)] for g in range(7)) + " |" for s in range(settimane)]
        return f"Turni {cosa}, un giorno a testa:\n\n{testa}\n" + "\n".join(righe)
    righe = [f"| {detto(da + timedelta(7 * s))} - {detto(da + timedelta(7 * s + 6))} | {chi[s % len(chi)]} |" for s in range(settimane)]
    volte = settimane / len(chi)
    return f"Turni {cosa}, una settimana a testa:\n\n| Settimana | Tocca a |\n|---|---|\n" + "\n".join(righe) + (f"\n\nOgnuno la fa {int(volte)} volt{'a' if volte == 1 else 'e'}, poi si ricomincia da {chi[0]}." if volte == int(volte) else f"\n\nPoi si va avanti con {chi[settimane % len(chi)]}.")


def risposta(testo, oggi: date) -> str:
    if not isinstance(testo, str) or not 12 <= len(testo) <= 600:
        return ""
    t = (maniere.liscia(testo) or testo).replace("’", "'").strip()
    t = re.sub(r"(?i)\A(?:fammi |fai |crea |dammi |organizza |prepara )?(?:un |il |i |dei |una |la |l')?", "", t).strip(" ?!.")
    testa, _, coda = t.partition(":")
    p = " ".join(cifre(testa).split())
    nomi = _nomi(coda) if coda.strip() else []
    if coda.strip() and not nomi:
        return ""
    quanti = rf"(?: (?:di |delle |con )?(?:tutte )?(?:le )?partite)?(?: (?:di|del) (?:un )?(?:torneo|campionato|girone)(?: di (?:calcetto|calcio|pallavolo|tennis|ping pong|briscola|burraco|carte|padel|basket|fifa))?)?(?: (?:all'italiana|di sola andata|andata e ritorno|con andata e ritorno))?(?: (?:con|a|di|per|tra|fra) (?:(\d{{1,2}}) )?{_GIOCA})?(?: (?:di sola andata|andata e ritorno|con andata e ritorno|di andata e ritorno))?"
    if re.match(r"calendario\b|girone\b|campionato\b|torneo all'italiana\b", p) and (m := re.fullmatch(rf"(?:calendario|girone|campionato|torneo all'italiana){quanti}", p)) and (m[1] or nomi):
        n = int(m[1]) if m[1] else len(nomi)
        if nomi and n != len(nomi) or not 3 <= n <= 20 or not re.search(r"partite|torneo|campionato|girone", p):
            return ""
        return _girone(nomi or [f"Squadra {k}" for k in range(1, n + 1)], "ritorno" in p, bool(nomi))
    if (m := re.fullmatch(rf"(?:tabellone|torneo)(?: (?:di|del|per un|per il) (?:torneo|calcetto|calcio|pallavolo|tennis|ping pong|briscola|burraco|carte|padel|basket|fifa|torneo di [a-z ]{{3,15}}))?(?: (?:ad|a) eliminazione(?: diretta)?)?(?: (?:con|a|di|da|per|tra|fra) (?:(\d{{1,2}}) ?)?(?:{_GIOCA})?)?(?: (?:ad|a) eliminazione(?: diretta)?)?", p)) and (m[1] or nomi):
        n = int(m[1]) if m[1] else len(nomi)
        if nomi and n != len(nomi) or not 3 <= n <= 32:
            return ""
        return _tabellone(nomi or [f"Squadra {k}" for k in range(1, n + 1)], bool(nomi))
    if nomi and (m := re.fullmatch(rf"turni ((?:di |della |delle |per la |per le |per |dei |del |in |a )?(?:pulizi[ae]|cucina|piatti|spazzatura|cane|lavare i piatti|cucinare|guardia|bagno|casa|spesa|portare fuori il cane))(?: (?:per|tra|fra|di|a) (\d{{1,2}}) {_GIOCA})?(?: (?:(?:per|di) (?:(un|1|2|3|4|5|6) mes[ei]|(\d{{1,2}}) settimane)|(ogni giorno|giornalieri|un giorno a testa|a giorni|per un anno)))?", p)):
        if m[2] and int(m[2]) != len(nomi) or not 2 <= len(nomi) <= 14 or m[5] == "per un anno":
            return ""
        settimane = int(m[4]) if m[4] else 4 * (1 if m[3] in ("un", "1") else int(m[3])) if m[3] else max(4, len(nomi)) if not m[5] else 4
        return _pulizie(nomi, m[1], settimane, oggi, bool(m[5])) if 1 <= settimane <= 27 else ""
    return ""
