"""«Iscrizione completata», e il modulo e' ancora li' tutto vuoto (AI vera, 27/12/2026).

Aveva letto le quote, scelto in quanti erano e aperto la pagina coi campi; poi ha risposto con l'elenco dei dati «inseriti», lo sconto e il totale. Nel sito non era arrivato niente.
Qui si guarda la pagina davanti: aperta e mai toccata, con un modulo da riempire. Se la risposta racconta che e' fatto, si torna a riempirlo; se insiste, la verita' si aggiunge in fondo. Solo regole, sul server."""
from __future__ import annotations

import re

from . import elenco_visto, estranei
from .quale_riga import liscio

_CAMPI = ("campo di testo", "area di testo")
_FATTO = re.compile(r"\b(?:iscri(?:tt[oaie]|zion[ei] (?:\w+ ){0,3}(?:completat|fatt|inviat|mandat|confermat|registrat|effettuat)\w*)|completat[oaie]|prenotat[oaie]|inviat[oaie]|mandat[oaie]|spedit[oaie]|compilat[oaie]|inserit[oaie]|registrat[oaie]|confermat[oaie]|salvat[oaie]|"
                    r"fatto|obiettivo raggiunto|done|completed|submitted|sent|booked|registered|signed up|filled|erledigt|abgeschickt|gebucht|angemeldet|envoye\w*|inscrit\w*|reserve\w*|enviad[oa]s?|inscrit[oa]s?|reservad[oa]s?|hecho|feito)\b")
_NON_ANCORA = re.compile(r"\b(?:non (?:l'?\s?ho |li ho |le ho |ho |e' |e |sono )?(?:ancora |stat[oaie] )*(?:mandat|inviat|compilat|riempit|iscritt|prenotat|complet|fatt|registrat|inserit|salvat)\w*|(?:e'|e|resta) (?:ancora )?(?:tutto )?vuot[oaie]|(?<!non )manca(?:no)? (?:ancora |solo )?|"
                         r"not (?:yet )?(?:sent|submitted|done|filled|completed|booked|registered)|haven'?t|hasn'?t|noch nicht|pas encore|todavia no|ainda nao)\b")
_VUOLE = re.compile(r"\b(?:iscri\w+|prenot\w+|compil\w+|riemp\w+|mand\w+|invi\w+|registr\w+|richie\w+|ordin\w+|segnal\w+|comunic\w+|modulo|moduli|form|book\w*|register\w*|sign up|submit\w*|fill\w*|send\w*|apply|anmeld\w*|buch\w*|ausfull\w*|inscri\w+|reserv\w+|rempli\w*|envi\w+|rellen\w*|preench\w*)\b")
FRASE = "Attenzione: il modulo è ancora vuoto, quindi non è partito niente."


def _davanti(stato: dict) -> tuple[str, list[str]] | None:
    """(la mano, i campi vuoti) della pagina aperta e mai toccata che ha un modulo da riempire."""
    for mano, intatta in reversed(list((stato.get("pagine_intatte") or {}).items())):
        if not intatta:
            continue
        elenco = elenco_visto._elenco(stato, "pc_browser_clicca", {"mano": int(mano) if str(mano).isdigit() else 1})
        testi = [(str(v[1]), str(v[2] or "")) for v in elenco.values() if v[0] in _CAMPI]
        vuoti = [n for n, dentro in testi if not dentro.strip()]
        if len(vuoti) >= 2 and len(vuoti) * 2 > len(testi) and any(v[0] == "pulsante" for v in elenco.values()):
            return str(mano), vuoti
    return None


def _racconta(stato: dict, risposta) -> tuple[str, list[str]] | None:
    if not isinstance(risposta, str) or not stato.get("pagine_intatte") or stato.get("mandato_davvero") or stato.get("moduli_spediti"):
        return None
    testo = liscio(risposta[:12_000]).replace("’", "'")
    if not _FATTO.search(testo) or _NON_ANCORA.search(testo) or not _VUOLE.search(liscio(str(estranei.intera(stato) or "")[:6000])):
        return None
    return _davanti(stato)


def manca(stato: dict, risposta) -> str:
    """Detto a Jack prima che risponda. "" = va bene."""
    if not (qui := _racconta(stato, risposta)):
        return ""
    mano, vuoti = qui
    return (f"nella pagina davanti il modulo e' ancora TUTTO VUOTO ({', '.join(f'«{v[:50]}»' for v in vuoti[:6])}): non hai scritto niente, e non e' partito niente. Riempilo adesso coi dati dell'utente, tutti in una chiamata "
            f"(pc_passi con dove = browser, mano {mano}: uno «scrivi» o «spunta» per campo), poi premi il suo pulsante. «Fatto» solo quando il sito conferma.")


def verita(stato: dict, risposta) -> str:
    return FRASE if _racconta(stato, risposta) else ""
