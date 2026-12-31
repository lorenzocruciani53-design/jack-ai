"""Quante parole ha un testo, un IBAN scritto bene o no, che giorno sara' tra 45 giorni lavorativi: li conta il programma (31/12/2026).

L'AI contava 11 parole dove erano 10, l'IBAN mandava a controllarlo altrove e coi giorni lavorativi si arrendeva."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from . import codice_fiscale, conti_detti, da_stampare

_GIORNI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
_MESI = da_stampare._MESI
_LUNGHI = {"IT": 27, "SM": 27, "FR": 27, "DE": 22, "ES": 24, "GB": 22, "CH": 21, "AT": 20, "BE": 16, "NL": 18, "PT": 25, "IE": 22, "LT": 20, "LU": 20, "RO": 24, "PL": 28, "GR": 27, "MT": 31, "HR": 21, "SI": 19, "BG": 22, "SE": 24, "DK": 18, "FI": 18, "NO": 15, "CZ": 24, "SK": 24, "HU": 28, "EE": 20, "LV": 21, "CY": 28, "MC": 27, "AL": 28}
_CONTROLLA = re.compile(r"(?i)\b(?:giust[oa]|corrett[oa]|valid[oa]|sbagliat[oa]|controll\w+|verific\w+|esist\w+|scritt[oa] bene|va bene|a posto)\b")
_QUANTE = re.compile(r"(?i)\A\W*(?:(?:mi )?(?:dici|sai dirmi|conta(?:mi)?|dimmi) )?(?:quant[ei] )?(parole|caratteri|lettere|battute)(?: (?:e caratteri )?)?(?:ci sono|ha|hanno|contiene|sono|di|in|del|nel)\b[^:\n]{0,40}(?::|\n)\s*(.+)\Z", re.S)
_DATA = r"(\d{1,2})(?:°|º)? (" + "|".join(_MESI) + r")(?: (\d{4}))?"


def iban(testo: str) -> str:
    v = ""
    for pezzo in re.split(r"[\s\-.,;:()«»\"?!]+", testo):
        su = pezzo.upper()
        if not v:
            if re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]*", su) and su[:2] in _LUNGHI:
                v = su
        elif re.fullmatch(r"[A-Z0-9]{1,30}", su) and (any(c.isdigit() for c in su) or pezzo.isupper() and len(su) <= 4) and len(v) < 34:
            v += su
        else:
            break
    if len(v) < 12:
        return ""
    bello = " ".join(v[i:i + 4] for i in range(0, len(v), 4))
    if (serve := _LUNGHI[v[:2]]) != len(v):
        return f"No, **{bello}** è sbagliato: un IBAN che comincia con {v[:2]} ha {serve} caratteri, e questo ne ha {len(v)}. Ricontrollalo con chi te l'ha dato."
    torna = int("".join(str(int(c, 36)) for c in v[4:] + v[:4])) % 97 == 1
    if torna and v[:2] in ("IT", "SM"):   # la lettera dopo le prime quattro ha il suo controllo
        torna = bool(re.fullmatch(r"[A-Z]\d{10}[A-Z0-9]{12}", v[4:])) and codice_cin(v[5:]) == v[4]
    if not torna:
        return f"No, **{bello}** è sbagliato: la lunghezza va bene, ma i numeri di controllo non tornano. Di solito c'è una cifra scambiata o copiata male. Non farci bonifici: fattelo rimandare."
    return f"Sì, **{bello}** è scritto bene: lunghezza e numeri di controllo tornano. Da qui non si vede a chi è intestato: prima del bonifico guarda il nome che ti mostra la banca."


def codice_cin(ventidue: str) -> str:
    pari = lambda c: int(c) if c.isdigit() else ord(c) - 65   # noqa: E731
    return chr(65 + sum(codice_fiscale._DISPARI[c] if i % 2 == 0 else pari(c) for i, c in enumerate(ventidue)) % 26)


def partita_iva(n: str) -> bool:
    s = sum(int(c) if i % 2 == 0 else sum(divmod(int(c) * 2, 10)) for i, c in enumerate(n))
    return s % 10 == 0 and n != "0" * 11


def _codici(t: str) -> str:
    if len(t) > 260 or not _CONTROLLA.search(t):
        return ""
    if re.search(r"(?i)\biban\b", t):
        return iban(t)
    if re.search(r"(?i)\b(?:partita iva|p\.? ?iva)\b", t) and len(n := re.findall(r"(?<!\d)\d{8,14}(?!\d)", t)) == 1:
        if len(n[0]) != 11:
            return f"No, **{n[0]}** è sbagliata: una partita IVA italiana ha 11 cifre, e questa ne ha {len(n[0])}."
        return f"Sì, **{n[0]}** è scritta bene: la cifra di controllo torna. Se è attiva e di chi è lo dice il sito dell'Agenzia delle Entrate, alla voce «Verifica partita IVA»." if partita_iva(n[0]) else \
               f"No, **{n[0]}** è sbagliata: la cifra di controllo non torna, quindi c'è almeno un numero copiato male."
    if re.search(r"(?i)\bcodice fiscale\b", t) and (m := re.search(r"(?<![A-Z0-9])([A-Z]{6}\d\d[A-Z]\d\d[A-Z]\d{3}[A-Z])(?![A-Z0-9])", t.upper())):
        return f"Sì, **{m[1]}** è scritto bene: la lettera di controllo torna. Che sia proprio di quella persona lo dice la sua tessera sanitaria." if codice_fiscale.controllo(m[1][:15]) == m[1][15] else \
               f"No, **{m[1]}** è sbagliato: la lettera finale non torna, quindi c'è almeno un carattere copiato male."
    return ""


def _parole(t: str) -> str:
    if not (m := _QUANTE.match(t)):
        return ""
    corpo = m[2].strip().strip("«»\"“”")
    parole = len(re.findall(r"[^\W_]+(?:['’][^\W_]+)*(?:-[^\W_]+)*['’]?", corpo.replace("'", "' ").replace("’", "’ ")))
    if not parole:
        return ""
    senza = len("".join(corpo.split()))
    return f"{'Sono' if parole > 1 else 'È'} **{parole} parol{'e' if parole > 1 else 'a'}** e {len(corpo)} caratteri, spazi compresi ({senza} senza)."


def _data(m: re.Match, dopo: date) -> date | None:
    try:
        d = date(int(m[3]) if m[3] else dopo.year, _MESI.index(m[2]) + 1, int(m[1]))
        return d if m[3] or d >= dopo else date(dopo.year + 1, d.month, d.day)
    except ValueError:
        return None


def _di_lavoro(d: date, feste: dict) -> bool:
    if d.year not in feste:
        feste[d.year] = da_stampare.feste(d.year)
    return d.weekday() < 5 and d not in feste[d.year]


def _lavorativi(t: str, oggi: date) -> str:
    p = conti_detti.cifre(" ".join(t.lower().split()))
    if len(p) > 160 or not re.search(r"\bgiorn[oi] lavorativ[oi]\b|\bgiorni feriali\b", p):
        return ""
    feste: dict = {}
    spiega = "Ho contato dal lunedì al venerdì, senza le feste nazionali."
    scrivi = lambda d: f"{_GIORNI[d.weekday()]} {d.day} {_MESI[d.month - 1]} {d.year}"   # noqa: E731
    if m := re.search(r"\b(?:tra|fra|dopo|entro|aggiung\w+|passati)? ?(\d{1,3}) giorn[oi] (?:lavorativ[oi]|feriali)\b", p):
        if not re.search(r"\bche (?:giorno|data)\b|\bquando\b|\bin che data\b|\bquale giorno\b|\bscad\w+", p) or not (n := int(m[1])):
            return ""
        resto = p[:m.start()] + " " + p[m.end():]
        da = _data(x, oggi) if (x := re.search(rf"\b(?:dal|dall'|da) (?:giorno )?(?:\w+ )?{_DATA}", resto)) else oggi
        if da is None or re.search(r"\d", resto) and not x:   # un'altra data, detta in un altro modo
            return ""
        d = da
        while n:
            d += timedelta(1)
            n -= _di_lavoro(d, feste)
        return f"{m[1]} giorni lavorativi da {'oggi' if da == oggi else scrivi(da)} portano a **{scrivi(d)}**. {spiega}"
    if not re.search(r"\bquanti\b", p):
        return ""
    if m := re.search(rf"\b(?:dal|tra il|fra il|da) {_DATA} (?:al|e il|a) {_DATA}", p):
        try:
            a, b = date(int(m[3] or m[6] or oggi.year), _MESI.index(m[2]) + 1, int(m[1])), date(int(m[6] or m[3] or oggi.year), _MESI.index(m[5]) + 1, int(m[4]))
        except ValueError:
            return ""
        dove = f"Dal {a.day} {_MESI[a.month - 1]} al {b.day} {_MESI[b.month - 1]} {b.year}, compresi i due giorni,"
    elif m := re.search(rf"\b(?:a|ad|in|di|nel mese di) ({'|'.join(_MESI)})(?: (\d{{4}}))?\b", p):
        mese = _MESI.index(m[1]) + 1
        anno = int(m[2]) if m[2] else oggi.year + (mese < oggi.month)
        a = date(anno, mese, 1)
        b = date(anno + mese // 12, mese % 12 + 1, 1) - timedelta(1)
        dove = f"A {m[1]} {anno}" if m[1][0] != "a" else f"Ad {m[1]} {anno}"
    else:
        return ""
    if not 0 <= (b - a).days <= 1100:
        return ""
    n = sum(_di_lavoro(a + timedelta(k), feste) for k in range((b - a).days + 1))
    return f"{dove} ci sono **{n} giorni lavorativi**. {spiega}"


def risposta(testo, oggi: date | None = None) -> str:
    """La risposta gia' pronta e giusta. "" = non e' uno di questi conti."""
    if not isinstance(testo, str) or not 10 <= len(testo) <= 6000:
        return ""
    if oggi is None:
        from .promemoria import FUSO
        oggi = datetime.now(FUSO).date()
    return _codici(testo) or _parole(testo) or _lavorativi(testo, oggi)
