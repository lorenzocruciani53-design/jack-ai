"""La risposta nella lingua di chi ha scritto (31/12/2026).

«Hoteles baratos en Roma», «trenes de Lecce a Bari mañana»: la lingua si riconosce, e sta scritta in fondo all'ultima cosa che l'AI legge (voce_veloce.in_fondo). Dopo una pagina di risultati in italiano, pero', una
risposta su quattro usciva in italiano lo stesso. Allora la traduce un'AI svelta, e quella nuova vale solo se dentro ci sono tutti i numeri, i link e i pulsanti di prima: se no resta com'era."""
from __future__ import annotations

import re
from collections import Counter

TEMPO, GETTONI = 18.0, 3_500   # secondi; una tabella di trenta treni ne vuole duemila
_CORTA, _LUNGA = 60, 9_000
# «Come si dice in italiano…», «write it in Italian», una traduzione: quell'italiano l'ha chiesto lui.
_VUOLE_L_ITALIANO = re.compile(r"(?i)\bital(?:ian|ien|iano|iana|ienisch|ienne|iaans)\w{0,3}\b|\b(?:translat\w{1,4}|tradu[cizs]\w{1,8}|übersetz\w{1,5}|how do you say|how to say|c[oó]mo se dice|comment dit|wie sagt|como se diz)\b")
_RIQUADRI = frozenset(("", "suggerimenti", "scelta"))   # quelli di Jack. In uno di codice non si mette le mani
_LINK = re.compile(r"https?://[^\s<>()\[\]\"'«»|]+")
_APERTI = re.compile(r"^[ \t]*```[ \t]*([\w-]*)", re.M)
# «Vicolo del Molo 6/7», «Via della Riva 21»: le vie restano in italiano in ogni lingua, e venti ristoranti di Roma facevano sembrare italiano anche il francese (AI vera, 31/12/2026).
_VIE = re.compile(r"\b(?:Via|Viale|Piazza|Piazzale|Piazzetta|Corso|Vico|Vicolo|Salita|Largo|Borgo|Strada|Contrada|Lungomare|Lungotevere|Galleria)\s[^|,;:\n–—()]{1,50}")


def quale(stato: dict, risposta) -> str:
    """In che lingua va riscritta. "" = va bene cosi'."""
    chiesto = stato.get("chiesto")
    if (not isinstance(chiesto, str) or not isinstance(risposta, str) or not _CORTA <= len(risposta) <= _LUNGA or stato.get("vocale") or _VUOLE_L_ITALIANO.search(chiesto[:600])
            or not set(_APERTI.findall(risposta)) <= _RIQUADRI):
        return ""
    from . import basta_cosi, fatto_lingue, preferenze, voce_veloce   # qui: si appoggiano a mezzo programma
    prima = [{"role": "user" if chi == "user" else "assistant", "content": t} for chi, t in stato.get("detti_prima") or ()]
    lingua = voce_veloce._che_lingua_vuole(chiesto, stato.get("prefs") or {}, prima)
    if lingua not in preferenze.LINGUE or fatto_lingue.lingua(senza := _VIE.sub(" ", risposta)) != "it":
        return ""
    punti = fatto_lingue._punti(senza)
    # «In Lecce tonight: Bentornati al Sud, Nella Gioia e nel Dolore…» e' inglese coi titoli dei film
    return "" if punti.get(lingua, 0) * 3 > punti["it"] or basta_cosi.vuole_un_testo(stato) else lingua


def richiesta(risposta: str, lingua: str) -> list[dict]:
    from . import preferenze
    return [{"role": "system", "content": f"Traduci in {preferenze.LINGUE[lingua]} il testo dell'utente: e' la risposta che un assistente da' a una persona che non sa l'italiano. Restano uguali i numeri, i prezzi, gli orari (19:15 resta 19:15), "
                                          "i link, i nomi propri, i titoli dei film e gli indirizzi, e la forma: titoli, elenchi, tabelle, grassetti, e i riquadri che cominciano con ``` con la loro prima riga cosi' com'e'. "
                                          "Non aggiungere e non togliere niente. Scrivi solo la traduzione."},
            {"role": "user", "content": risposta}]


def _numeri(testo: str) -> Counter:
    return Counter(int(x) for x in re.findall(r"\d{1,9}", _LINK.sub(" ", testo)))


def _rimasta(prima: str, dopo: str) -> bool:
    """Una frase intera e' rimasta com'era, in italiano: ha tradotto solo un pezzo. Le righe di elenchi e tabelle sono nomi e vie, e li' va bene."""
    from . import fatto_lingue
    era = {r.strip() for r in prima.split("\n")}
    return any(len(r.split()) > 4 and r.strip() in era and not re.match(r"\s*(?:[-*•]\s|\|)", r) and fatto_lingue.lingua(_VIE.sub(" ", r)) == "it" for r in dopo.split("\n"))


def va_bene(prima: str, dopo) -> bool:
    """C'e' tutto quello che c'era, ed e' in un'altra lingua."""
    if not isinstance(dopo, str) or not len(prima) * 0.5 < len(dopo.strip()) < len(prima) * 2:
        return False
    from . import fatto_lingue
    sue, mancano = _numeri(prima), _numeri(prima) - _numeri(dopo)
    return (fatto_lingue.lingua(_VIE.sub(" ", dopo)) != "it" and mancano.total() <= max(1, sue.total() // 40) and set(_LINK.findall(prima)) <= set(_LINK.findall(dopo))
            and _APERTI.findall(prima) == _APERTI.findall(dopo) and not _rimasta(prima, dopo))
