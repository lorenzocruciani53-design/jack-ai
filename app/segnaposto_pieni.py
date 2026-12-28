"""«Spett.le [NOME_DITTA], accetto il preventivo n. [NUMERO_PREVENTIVO] al prezzo di € [PREZZO_TOTALE]», e quei dati Jack li aveva appena letti (AI vera, 28/12/2026: una volta la lettera e' nata cosi',
un'altra l'AI si e' arresa e ha chiesto i dati all'utente).

Se l'utente vuole la lettera per la ditta che costa meno, si sa qual e' il documento: il nome, il numero e il prezzo li mette l'app. Il resto (firma, date, i dati di chi scrive) non lo tocca: ci pensa
da_non_scrivere.py. Solo regole, sul server. Se il documento non e' uno solo, o il dato li' non c'e', non si tocca niente."""
from __future__ import annotations

import datetime
import re

from . import chi_costa_meno, da_non_scrivere, entro_quando, una_riga_ognuno
from .quale_riga import liscio

_CASELLA = re.compile(r"\[([^\[\]\n\"\\]{2,60})\]")
_DI_CHI_SCRIVE = re.compile(r"\b(?:mi[ao]|tu[ao]|su[ao]|nostr[ao]|vostr[ao]|mittente|your?|my|our|firma|cliente)\b")
_DITTA = re.compile(r"\b(?:ditta|azienda|impresa|societa|fornitore|company|supplier|firm)\b")
_NUMERO = re.compile(r"\b(?:numero|num|n|nr|number|no)\b[^\]]*\b(?:preventivo|offerta|quote|offer)\b|\b(?:preventivo|offerta|quote|offer)\b[^\]]*\b(?:numero|num|n|nr|number|no)\b")
_PREZZO = re.compile(r"\b(?:prezzo|importo|totale|cifra|costo|price|amount|total)\b")
_ALTRO = re.compile(r"\b(?:indirizzo|telefono|mail|email|citta|cap|iva|data|address|phone|date|referente|persona|contatto)\b")
_IL_SUO_NUMERO = re.compile(r"\b(?:preventivo|offerta|quote|offer)\s{1,3}(?:n(?:\.|r\.?|°|umero|o\.)?|number|#)\s{0,3}([A-Za-z0-9][\w/-]{0,14})", re.I)


def _prezzi(stato: dict, chiesto, oggi: datetime.date) -> list[tuple[float, str]]:
    """[(il totale, il testo del documento)] di quelli che l'utente vuole, dal meno caro. [] = la lettera non e' per chi costa meno, o di uno il prezzo non si legge."""
    if not chi_costa_meno._la_vuole_per_lui(chiesto):
        return []
    sue = stato.get("scadenze_lette") or {}
    v, _li = entro_quando.del_documento(chiesto, "lettera", oggi)
    buoni = {d for d, _g in entro_quando.voluti(sue, v, oggi)} if v and len(sue) >= 2 else set(sue)
    carte = [(t, una_riga_ognuno._carta(d, t, oggi)) for d, t in una_riga_ognuno._letti(stato) if d in buoni]
    prezzi = sorted(((max(c["campi"]["totale",]["numeri"]), t) for t, c in carte if ("totale",) in c["campi"]), key=lambda x: x[0])
    if len(prezzi) < 2 or len(prezzi) < len(carte) or prezzi[0][0] == prezzi[1][0]:   # di uno il prezzo non si legge: potrebbe essere lui
        return []
    return prezzi


def _nome(testo: str) -> str:
    """La ditta: la prima riga del documento, se sembra un nome."""
    prima = next((" ".join(r.split()) for r in testo.splitlines() if r.strip()), "")
    return (prima.title() if prima.isupper() else prima) if re.fullmatch(r"[^\W\d_][^\d\"\\:;]{3,60}", prima) and len(prima.split()) <= 7 else ""


def quanto_chiedono(stato: dict, argomenti: dict, chiesto, oggi: datetime.date | None = None) -> None:
    """Prima di guardare a chi e' la lettera (chi_costa_meno.a_chi): i prezzi li dicono i documenti, non il foglio dell'AI. Col foglio venuto storto non si sapevano, e due lettere su sei accettavano
    il preventivo da 2.150 euro invece di quello da 1.551 (AI vera, 28/12/2026)."""
    if str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in entro_quando._TESTO:
        return
    tutti = [(_nome(t), n, _coi_punti(n)) for n, t in _prezzi(stato, chiesto, oggi or datetime.date.today())]
    if tutti and all(x[0] for x in tutti) and len({x[0] for x in tutti}) == len(tutti):
        stato["quanto_chiedono"] = tutti


def _in_ogni(x, fai, quanto: int = 0):
    """La stessa cosa in ogni testo degli argomenti, com'erano fatti."""
    if isinstance(x, str):
        return fai(x)
    if quanto > 8:
        return x
    return {k: _in_ogni(v, fai, quanto + 1) for k, v in x.items()} if isinstance(x, dict) else [_in_ogni(v, fai, quanto + 1) for v in x] if isinstance(x, list) else x


def numero_suo(stato: dict, argomenti: dict, chiesto, oggi: datetime.date | None = None) -> tuple[dict, str]:
    """«Gentile Serramenti Pontelungo, accettiamo il preventivo n. 118»: il 118 e' di un'altra ditta, il suo e' il 2231 (AI vera, 28/12/2026). Si cambia solo se la lettera nomina lei e nessun'altra, e quel numero sta
    sul documento di un'altra."""
    if not isinstance(argomenti, dict) or str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in entro_quando._TESTO or not (tutti := _prezzi(stato, chiesto, oggi or datetime.date.today())):
        return argomenti, ""
    campi = [k for k in ("titolo", "sezioni", "testo", "contenuto") if argomenti.get(k)]
    scritto = " ".join(str(argomenti[k]) for k in campi)[:20_000]
    numeri = [{m[1] for m in _IL_SUO_NUMERO.finditer(t[:6000]) if re.search(r"\d", m[1])} for _n, t in tutti]
    nomi, piano = [liscio(_nome(t)) for _n, t in tutti], liscio(scritto)
    detti = {m[1] for m in _IL_SUO_NUMERO.finditer(scritto) if re.search(r"\d", m[1])}
    if len(numeri[0]) != 1 or len(detti) != 1 or not nomi[0] or nomi[0] not in piano or any(n and n in piano for n in nomi[1:]):
        return argomenti, ""
    (suo,), (detto,) = numeri[0], detti
    if detto == suo or not any(detto in n for n in numeri[1:]):
        return argomenti, ""
    cambia = lambda t: _IL_SUO_NUMERO.sub(lambda m: m[0][:m.start(1) - m.start()] + suo if m[1] == detto else m[0], t)  # noqa: E731
    return {k: _in_ogni(v, cambia) if k in campi else v for k, v in argomenti.items()}, f" (Il preventivo di {_nome(tutti[0][1])} e' il n. {suo}: il {detto} e' di un'altra ditta, e l'ho corretto.)"


def _coi_punti(n: float) -> str:
    return f"{n:,.2f}".translate({44: 46, 46: 44})


def riempi(stato: dict, argomenti: dict, chiesto, oggi: datetime.date | None = None) -> tuple[dict, str]:
    """(gli argomenti coi dati veri al posto dei segnaposto, la nota per Jack)."""
    if not isinstance(argomenti, dict) or str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in entro_quando._TESTO \
            or not any(k in argomenti and _CASELLA.search(str(argomenti[k])) for k in ("sezioni", "testo", "contenuto")) or da_non_scrivere._UN_MODELLO.search(str(chiesto or "")):
        return argomenti, ""
    if not (tutti := _prezzi(stato, chiesto, oggi or datetime.date.today())):
        return argomenti, ""
    prezzo, testo = tutti[0]
    nome = _nome(testo)
    numeri = {m[1] for m in _IL_SUO_NUMERO.finditer(testo[:6000]) if re.search(r"\d", m[1])}
    messi = []

    def uno(m: re.Match) -> str:
        che = liscio(m[1]).replace("_", " ")
        if _DI_CHI_SCRIVE.search(che) or _ALTRO.search(che):
            return m[0]
        if _NUMERO.search(che):
            v = next(iter(numeri)) if len(numeri) == 1 else ""
        elif _PREZZO.search(che):
            intorno = m.string[max(0, m.start() - 6):m.start()] + m.string[m.end():m.end() + 7]
            v = _coi_punti(prezzo) + ("" if re.search(r"€|euro", intorno, re.I) else " euro")
        else:
            v = nome if _DITTA.search(che) else ""
        if v:
            messi.append(v)
        return v or m[0]

    nuovi = {k: _in_ogni(v, lambda t: _CASELLA.sub(uno, t)) if k in ("sezioni", "testo", "contenuto") else v for k, v in argomenti.items()}
    if not messi:
        return argomenti, ""
    return nuovi, f" (Al posto dei segnaposto ho messo i dati del documento di quella che costa meno: {', '.join(f'«{v}»' for v in dict.fromkeys(messi))}.)"
