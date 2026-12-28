"""Al posto della lettera, un testo che non dice niente: non si crea, e si riprende quella di prima (26/12/2026).

Con un'AI vera: la lettera con quattro corsi invece di tre viene fermata, con l'elenco giusto gia' scritto. Lei rimanda «sezioni»: "[{\\"titolo\\", \\"\\"}, {\\"titolo\\", \\"\\"}…]", parentesi e virgolette senza
una parola, e nella cartella nasce un secondo Word con dentro quelle. Un documento di testo senza una parola non e' un documento («Uova e guanciale.» si': due parole bastano, e all'inizio non bastavano). Se quello di prima era stato fermato per una cosa che l'app sa
mettere a posto da sola (l'elenco delle scadenze: entro_quando.py), si riprende quello, e la correzione la fa l'app.
- tieni():    la lettera appena fermata;
- vuoto():    non dice niente;
- al_posto(): gli argomenti da usare, la nota per l'AI, o perche' non si crea.
Solo regole. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import copy
import re

from . import tabelle_scritte

_DI_TESTO = frozenset(("word", "docx", "doc", "documento", "pdf", "testo", "txt", "text", "md", "markdown", "odt", "rtf"))
_NOMI_DEI_CAMPI = frozenset("titolo testo sezioni tabella title text content contenuto sections heading body paragrafo paragraph null none".split())


def _formato(argomenti: dict) -> str:
    return str(argomenti.get("formato") or "").strip().lower().lstrip(".")


def vuoto(argomenti) -> bool:
    """Un documento di testo in cui non c'e' una parola ne' un numero: solo titoli vuoti, parentesi, i nomi dei campi."""
    if not isinstance(argomenti, dict) or _formato(argomenti) not in _DI_TESTO:
        return False
    pezzi = [f"{p.get('titolo') or ''}\n{p.get('testo') or ''}" for p in tabelle_scritte.parti(argomenti.get("sezioni"))][:400]
    pezzi += [str(c) for f in tabelle_scritte.fogli(argomenti.get("tabella")) for r in f["righe"][:400] for c in r[:40]] + [str(argomenti.get("testo") or "")]
    return not any(re.search(r"\d", p[:20_000]) or any(x not in _NOMI_DEI_CAMPI for x in re.findall(r"[^\W\d_]{2,}", p[:20_000].lower())) for p in pezzi)


def tieni(stato: dict, argomenti: dict) -> None:
    """Fermata adesso, per una cosa che alla seconda l'app sistema da sola: se la seconda arriva vuota, vale questa."""
    if isinstance(argomenti, dict) and not vuoto(argomenti):
        stato["lettera_fermata"] = copy.deepcopy(argomenti)


def _e_lei(tenuta: dict, adesso: dict) -> bool:
    """La stessa lettera: lo stesso titolo, o quasi tutte le sue parole."""
    titoli = [" ".join(str(x.get("titolo") or "").lower().split()) for x in (tenuta, adesso)]
    if titoli[0] and titoli[0] == titoli[1]:
        return True
    prima, ora = (set(re.findall(r"[^\W\d_]{4,}", " ".join(str(p.get("testo") or "")[:20_000] for p in tabelle_scritte.parti(x.get("sezioni"))[:400]).lower())) for x in (tenuta, adesso))
    return len(prima) > 5 and len(prima & ora) * 2 >= len(prima)


def al_posto(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per l'AI, perche' non si crea). Se non e' vuoto, tutto com'era."""
    if not vuoto(argomenti):
        tenuta = stato.get("lettera_fermata")   # la stessa lettera, rifatta e che dice qualcosa: quella tenuta da parte non serve piu'. Restava li', e tornava al posto di un documento chiesto dopo (27/12/2026). Un cartello creato in mezzo non la tocca
        if isinstance(tenuta, dict) and isinstance(argomenti, dict) and _formato(argomenti) in _DI_TESTO and _e_lei(tenuta, argomenti):
            stato.pop("lettera_fermata", None)
        return argomenti, "", ""
    prima = stato.pop("lettera_fermata", None)
    if isinstance(prima, dict) and _formato(prima) in _DI_TESTO:
        return ({**prima, **{k: v for k, v in argomenti.items() if k in ("cartella", "in", "pc") and v}},
                " (Quello che hai mandato adesso non diceva niente: ho ripreso il testo di prima, e l'ho corretto io dov'era sbagliato.)", "")
    if not any(argomenti.get(k) for k in ("sezioni", "tabella", "testo")):   # non ha mandato proprio niente: lo dice gia' chi crea il file
        return argomenti, "", ""
    return argomenti, "", ("NON CREATO: il documento e' vuoto, in quello che hai mandato non c'e' una frase. Scrivi tu il contenuto completo: «sezioni»: [{\"titolo\": \"\", \"testo\": \"tutto il testo, dalla prima riga all'ultima\"}].")
