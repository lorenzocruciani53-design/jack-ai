"""«Mi potresti fare un sudoku?», «avrei bisogno di un calendario», «mi prepari 20 moltiplicazioni?»: e' sempre «fammi…» (1/1/2027).

Venti fogli chiesti in venti modi: su 400 ne partivano 239, perche' ogni riconoscitore sapeva solo i suoi verbi. Qui la maniera si toglie in un punto solo; che cosa fare lo decide chi chiama, sulla frase che resta."""
from __future__ import annotations

import re

_SALUTO = r"(?:(?:ciao|ehi|hey|buongiorno|buonasera|ok|okay|allora|senti|scusa|scusami|jack|per favore|per piacere|gentilmente)\b[ ,!.]{0,3}){0,4}"
_FARE = r"(?:far|crear|preparar|generar|disegnar|stampar|dar|realizzar|inventar|costruir|produrr|compilar|scaricar|trovar)"
_MODO = re.compile(rf"""(?ix)\A{_SALUTO}(?:
    (?:mi\ |ce\ )?(?:puoi|potresti|riesci|riusciresti|sai|sapresti|saresti\ in\ grado|sei\ in\ grado|sei\ capace)\ (?:anche\ )?(?:a\ |di\ )?{_FARE}(?:e|mi|ci|mene)\ |
    (?:mi|ci)\ (?:fai|faresti|prepari|prepareresti|crei|creeresti|generi|disegni|stampi|dai|daresti|realizzi|butti\ giù)\ |
    (?:avrei|ho|abbiamo|avremmo)\ (?:proprio\ )?bisogno\ (?:di\ |d')|
    (?:mi|ci)\ (?:serve|servono|servirebbe|servirebbero|occorre|occorrono|piacerebbe(?:\ avere)?)\ |
    (?:vorrei|volevo|voglio|vorremmo|desidero|gradirei)\ (?:che\ (?:tu\ )?mi\ facessi\ |avere\ |chiederti\ (?:se\ (?:puoi|potresti)\ farmi\ )?)?|
    (?:fai|fammi|facci|fare|farmi|crea|creami|creare|genera|generami|generare|prepara|preparami|prepararmi|preparare|disegna|disegnami|disegnare|stampa|stampami|stampare|dammi|realizza|realizzami|produci|costruisci|costruiscimi)\ 
)(?=\S)""")
_NUDO = re.compile(r"(?i)\A(?:un |una |uno |un'|\d{1,3} |(?:due|tre|quattro|cinque|sei|sette|otto|dieci|dodici|quindici|venti|trenta|cinquanta) (?=[a-z]{4,}))")
_CODE = ("grazie mille", "grazie", "per favore", "per piacere")


def _senza_coda(t: str) -> str:
    """Via «?», «per favore», «grazie mille» in fondo, uno alla volta: una ricerca sola per tutti si bloccava sui testi fatti apposta."""
    prima = t
    for _ in range(6):
        corto = t.rstrip(" .!?\n,")
        coda = next((c for c in _CODE if corto.lower().endswith(c) and corto[:-len(c)][-1:] in (" ", ",", "?", "\n")), "")
        if not coda:
            break
        t = corto[:-len(coda)]
    resto = t.rstrip(" .!?\n,")
    return resto if "?" in prima[len(resto):] or len(t) < len(prima) else prima


def liscia(testo) -> str:
    """«fammi …», o "" se non e' una richiesta cosi' (o lo era gia')."""
    if not isinstance(testo, str) or not 6 <= len(testo) <= 12000:
        return ""
    t = testo.strip()
    if m := _MODO.match(t):
        resto = t[m.end():]
    elif len(t) <= 110 and "\n" not in t and _NUDO.match(t):
        resto = t
    else:
        return ""
    # «con scritto: chiudere la porta, grazie»: li' il grazie e' del cartello
    if re.search(r"(?i)\bscritt[oa]\b|\btesto\b|[:«\"“\n]", resto):
        # il punto di domanda e' di chi chiede («mi fai un cartello con scritto chiuso?»), se non e' una domanda anche quello che c'e' scritto («fammi un cartello con scritto hai spento la luce?»)
        sua = re.match(r"(?i)\A\W*(?:(?:mi|ci) (?!serv|occorr)|puoi|potresti|riesci|riusciresti|sai|sapresti|ciao|ehi|jack)", t) and not re.search(r"(?i)\bscritt[oa]:? [«\"“]?(?:hai|avete|ti|vi|sei|siete|dove|chi|come|quando|perché|vuoi|volete|quanto|cosa|che) ", resto)
        resto = resto[:fine].rstrip(" ?\n") if sua and (fine := resto.rfind("?")) >= 0 and resto[fine + 1:].strip(" .!\n").lower() in ("", "grazie", "grazie mille") else resto
    else:
        resto = _senza_coda(resto)
    nuova = "fammi " + re.sub(r"(?i)\A(fammi|facci) ", "", resto)
    return nuova if len(resto) > 3 and nuova != t else ""
