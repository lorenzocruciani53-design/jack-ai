"""«✓ Prova slittata a giovedì 21 gennaio 2027», e il 21 gennaio non l'ha scritto da nessuna parte (26/12/2026).

Provando Jack con un'AI vera sul programma di una sartoria: aveva corretto la vita, non aveva mai aperto «Prova il», e ha detto fatto anche per quella. Il giorno l'ha detto l'utente, la risposta dice che adesso
e' quello, e in tutto il lavoro non c'e' un gesto che lo scriva ne' una pagina che lo mostri: non puo' essere vero.
- manca(): che cosa dirgli, con la chiamata gia' pronta se quel campo l'ha visto;
- verita(): se lo ripete, la nota in fondo alla risposta.
Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import json
import re

from . import date_campo, pc_pagina, quando_detto

_DICE = re.compile(
    r"^\W{0,6}[✓✔✅☑]|(?i:(?<!\w)(?:slittat|spostat|rimandat|anticipat|posticipat|cambiat|corrett|aggiornat|modificat|impostat|mess|portat|fissat|inserit|registrat|segnat|sistemat|prenotat)[oaie](?!\w)|"
    r"(?<!\w)(?:moved|changed|updated|rescheduled|corrected|booked|postponed|verschoben|ge[aä]ndert|aktualisiert|eingetragen|gebucht|d[eé]plac[eé]e?s?|modifi[eé]e?s?|chang[eé]e?s?|report[eé]e?s?|corrig[eé]e?s?|"
    r"movid[oa]s?|cambiad[oa]s?|modificad[oa]s?|actualizad[oa]s?|corregid[oa]s?|reservad[oa]s?|alterad[oa]s?|atualizad[oa]s?|corrigid[oa]s?)(?!\w))")
_NO = re.compile(r"(?i)(?<!\w)(?:non|not|nicht|pas|não|nao|senza|without|manca\w*|resta\w*|da (?:fare|spostare|cambiare|correggere)|vuoi|want|m[oö]chtest|veux|quieres|quer)(?!\w)|\?")
_SCRIVONO = re.compile(r"scrivi|clicca|passi|foglio|file_cambia|crea_file|messaggio|manda|invia|ognuno|incolla|tasti|comando|codice|calendario|evento|promemoria")
_ANDATO_MALE = re.compile(r"\A\s{0,6}(?:[^:\n]{1,40}: )?(?:Errore|NON |FERMATO|PAUSA|L'utente NON)")


def _righe(risposta: str) -> list[str]:
    return [r.strip() for r in re.split(r"\n|(?<=[.;!])\s+(?=[A-ZÀ-Ý✓✔✅☑-])", risposta[:8000]) if r.strip()]


def _detti(stato: dict, risposta, tutto) -> list[tuple[tuple[int, int], str, str]]:
    """[((mese, giorno), com'e' scritto, la riga)] che dice di aver messo, che ha chiesto l'utente, e che non si vedono da nessuna parte."""
    if not isinstance(risposta, str) or not isinstance(tutto, str) or not 0 < len(stato.get("fatti_pc") or ()) < 60:   # oltre, i primi passi non ci sono piu'
        return []
    chiesti = {int(n) for n in re.findall(r"(?<!\d)(\d{1,2})(?!\d)", tutto[:6000])}
    dette = [(g, com_e, r) for r in _righe(risposta) if _DICE.search(r) and not _NO.search(r) for g, com_e in quando_detto.giorni(r).items() if g[1] in chiesti]
    if not dette:
        return []
    letti = [str(t) for t in stato.get("letti_pc") or () if not _ANDATO_MALE.match(str(t))]
    scritti = [f"{a} {e}" for n, a, e in stato["fatti_pc"] if _SCRIVONO.search(str(n)) and '"fai": "leggi"' not in str(a)]
    interi = [str(c["function"].get("arguments")) for x in stato.get("messages") or () if isinstance(x, dict) for c in x.get("tool_calls") or () if isinstance(c, dict) and isinstance(c.get("function"), dict)
              and _SCRIVONO.search(str(c["function"].get("name"))) and '"leggi"' not in str(c["function"].get("arguments"))]
    if len(interi) < sum(len(str(a)) >= 390 for _n, a, _e in stato["fatti_pc"]):   # delle chiamate lunghe qui resta solo l'inizio, e nei messaggi non ci sono piu': non si sa
        return []
    scritti += interi
    fuori = []
    for (m, g), com_e, r in dette:
        numero = re.compile(rf"(?<!\d)0?{g}(?!\d)")
        if any(numero.search(s) for s in scritti) or any((m, g) in quando_detto.giorni(t) for t in letti if numero.search(t)):
            continue
        fuori.append(((m, g), com_e, r))
    return fuori[-1:]   # «dal 14 al 21 gennaio»: quello nuovo e' l'ultimo


def _campo(stato: dict, riga: str) -> tuple[str, str, str]:
    """(il campo della data che c'entra con quella riga, che cosa conteneva, la linguetta dove sta); ("", "", "") = non si sa."""
    parole = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(riga))}
    trovati: dict[str, str] = {}
    for t in list(stato.get("letti_pc") or ())[-30:]:
        for m in re.finditer(r"(?m)^\d+\. campo di testo: ([^\n(]{2,60}?)(?: \(una data\))? \(contiene «(\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4})»", str(t)):
            if parole & {p[:5] for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(m[1]))}:
                trovati[m[1].strip()] = m[2]
    if len(trovati) != 1:
        return "", "", ""
    campo, valore = next(iter(trovati.items()))
    sotto = next((s for viste in (stato.get("sotto_schede") or {}).values() for s, nomi in viste.items() if pc_pagina.piano(campo) in nomi), "")
    return campo, valore, sotto


def _come(valore: str, anno: int, m: int, g: int) -> str:
    """Il giorno scritto come lo scrive quel campo."""
    s = next((c for c in valore if c in "/.-"), "/")
    return f"{anno:04d}{s}{m:02d}{s}{g:02d}" if re.match(r"\d{4}", valore) else f"{g:02d}{s}{m:02d}{s}{anno if re.search(r'[0-9]{4}$', valore) else anno % 100:0{4 if re.search(r'[0-9]{4}$', valore) else 2}d}"


def manca(stato: dict, risposta, tutto) -> str:
    detti = _detti(stato, risposta, tutto)
    if not detti:
        return ""
    import datetime
    (m, g), com_e, riga = detti[0]
    anno = next((a for a, mm, gg in date_campo._giorni(com_e, datetime.date.today()) if (mm, gg) == (m, g)), 0)
    campo, valore, sotto = _campo(stato, riga)
    testa = f"Hai scritto «{riga[:120]}», ma «{com_e}» non l'hai messo da nessuna parte: nessun gesto l'ha scritto, e nessuna pagina letta lo mostra. "
    if campo and anno and "pc_scrivi_testo" in str(stato.get("nomi_attivi") or ""):
        return (testa + "Mettilo adesso: pc_scrivi_testo " + json.dumps({"nome": campo, "testo": _come(valore, anno, m, g), "sostituisci": True}, ensure_ascii=False)
                + (f" (sta sotto la linguetta «{sotto}»: la apre l'app)" if sotto else "") + ", poi salva col pulsante che hai gia' usato. Se non si puo', di' che quella parte non e' fatta.")
    return testa + "Mettilo adesso, davvero; se non si puo', di' chiaro all'utente che quella parte non e' fatta."


def verita(stato: dict, risposta, tutto) -> str:
    """Glielo si e' detto, e lo ripete lo stesso."""
    detti = _detti(stato, risposta, tutto)
    return f"Attenzione: «{detti[0][1]}» non risulta scritto da nessuna parte. Controlla quella data." if detti else ""
