"""«Quante battute ha Viola in questo copione?», «quanti messaggi ha scritto Marta in questa chat salvata?»: le conta il programma, non un'AI (25/12/2026).

Provando Jack con un'AI vera: aveva letto il copione giusto e di tredici battute ne ha contate otto, elencandole pure.
- nota(): quante volte parla ognuno; se le vuole avere, anche le sue battute una per una;
- a_mente() e verita() sono quelle di medie.py: il numero giusto ce l'ha gia'.
Contano le righe che cominciano col nome di chi parla («VIOLA: …», «VIOLA (piano): …», o il nome da solo sulla riga sopra), non quelle dove qualcuno la nomina. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_BATTUTE = re.compile(r"\bbattut[ae]\b|\bparte di\b|\bchi parla\b|\bparla(?:no|re)?\b|\bintervien\w+|\binterventi?\b|\brepliche?\b|\bmessagg[io]\b|\blines?\b|\bspeaks?\b|\bspeech(?:es)?\b|\bmessages?\b|\brepliken?\b|\bsprech\w+|\bspricht\b|\bnachrichten\b|\brepliques?\b|\bparle(?:nt)?\b"
                      r"|\bintervenci\w+|\bhabla(?:n)?\b|\bmensajes?\b|\bfalas?\b|\bmensage\w+")
_QUANTE = re.compile(r"\bquant[eio]\b|\bcont\w{1,5}\b|\bhow (?:many|often)\b|\bcount\b|\bwie (?:viele\w?|oft)\b|\bcombien\b|\bcuant[ao]s\b|\bquant[ao]s\b|\bnumero (?:di|delle|dei)\b|\bnumber of\b|\bdivider\w*\b")
_LE_VUOLE = re.compile(r"\b(?:tutte le|solo le|le sue|elenc\w+|list\w*|copia\w*|estra\w+|dammi|mett\w+|scriv\w+|stamp\w+|all (?:of )?(?:the|his|her)|extract|copy|print|alle|toutes les|todas las|todas as)\b")
# «25/12/26, 10:31 - Marta: ciao», «[25/12/26, 10:31:05] Marta: ciao»: una chat salvata
_DATA_DAVANTI = re.compile(r"[\u200e\s]{0,3}\[?\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4},?\s{1,2}\d{1,2}[:.]\d{2}(?:[:.]\d{2})?(?:\s?[ap]\.?m\.?)?\]?\s{0,2}[-–]?\s{0,2}", re.I)
_NON_UN_NOME = re.compile(r"(?:personagg\w*|scena|scene|atto|act|luogo|tempo|epoca|nota|note|n\.?b|regia|autore|autrice|titolo|durata|musica|luci|sipario|buio|fine|characters?|cast|setting|time|place|personnages|figuren|personajes|ps|p\.s|esempio|totale|data|ora|ore|dove|quando|oggetto|da|a|tel|telefono"
                          r"|email|e-mail|indirizzo|prezzo|costo|quantita|ingredienti|preparazione)\b.*")
_DI_REGIA = re.compile(r"(?:scena|scene|atto|act|akt|acte|acto|int\b|est\b|ext\b|sipario|buio|fine|prologo|epilogo|intervallo|the end|personaggi|interni|esterno)\b")
_COLLEGA = {"e", "ed", "di", "del", "della", "de", "la", "il", "lo", "von", "and", "und", "et", "y"}


def vuole(chiesto) -> bool:
    if not isinstance(chiesto, str):
        return False
    t = liscio(chiesto[:4000])
    return bool(_BATTUTE.search(t) and (_QUANTE.search(t) or _LE_VUOLE.search(t)))


def _nome_buono(nome: str) -> bool:
    """«Viola», «IL SIGNOR BIANCHI», «Uomo 1», «+39 333 …»: non «Attenzione» in mezzo a una frase, ne' «Personaggi»."""
    parole = nome.split()
    if not nome or len(nome) > 40 or len(parole) > 5 or _NON_UN_NOME.fullmatch(liscio(nome)):
        return False
    if re.fullmatch(r"\+?\d[\d \-]{6,18}", nome):
        return True
    return all(p[0].isupper() or p.isdigit() or liscio(p) in _COLLEGA or not p[0].isalpha() for p in parole) and any(c.isalpha() for c in nome)


def _taglia(riga: str) -> tuple[str, str] | None:
    """(chi parla, che cosa dice) di «VIOLA (piano): Aspetti.». Il nome sta prima dei due punti, le parentesi non contano."""
    r = " ".join(riga[:4000].split()).lstrip("*_>•- ")
    due = r.find(":", 0, 160)
    if due < 1:
        return None
    nome = re.sub(r"\([^()]{0,140}\)|\[[^\[\]]{0,140}\]", " ", r[:due])
    nome = " ".join(nome.strip(" *_.,").split())
    return (nome, r[due + 1:].strip(" *_")) if _nome_buono(nome) and "(" not in nome else None


def _coi_due_punti(righe: list[str]) -> list[tuple[str, str]]:
    return [x for r in righe if (x := _taglia(r))]


def _nome_da_solo(righe: list[str]) -> list[tuple[str, str]]:
    """«VIOLA» su una riga e quello che dice sotto, come nei copioni stampati."""
    fuori = []
    for i, riga in enumerate(righe):
        r = " ".join(re.sub(r"\([^()]{0,140}\)", " ", riga[:200]).split()).strip(" .*_")
        if 2 <= len(r) <= 40 and r.upper() == r and any(c.isalpha() for c in r) and len(r.split()) <= 4 and not _DI_REGIA.match(liscio(r)) and not re.search(r"[!?,;:…]", r) and _nome_buono(r):
            sotto = next((x.strip() for x in righe[i + 1:i + 3] if x.strip()), "")
            if sotto and sotto.upper() != sotto:
                fuori.append((r, sotto))
    return fuori


def _insieme(nome: str) -> list[str]:
    """«VIOLA e BRUNO», «Viola/Bruno»: parlano tutti e due."""
    pezzi = [p.strip() for p in re.split(r"\s(?:e|ed|and|und|et|y|&)\s|\s?/\s?|,\s", nome) if p.strip()]
    return pezzi if len(pezzi) > 1 else [nome]


def _chiave(nome: str) -> str:
    return " ".join(liscio(nome).split())


def battute(testo: str) -> tuple[dict[str, tuple[str, list[str]]], bool]:
    """({chi: (il nome com'e' scritto, le sue battute)}, e' una chat salvata). Vuoto = non e' un copione."""
    righe = str(testo or "")[:2_000_000].splitlines()[:40_000]
    senza = [r[m.end():] if (m := _DATA_DAVANTI.match(r)) else None for r in righe]
    una_chat = sum(r is not None for r in senza) >= max(3, 0.3 * sum(bool(r.strip()) for r in righe))
    dette = _coi_due_punti([r for r in senza if r is not None]) if una_chat else _coi_due_punti(righe)
    volte: dict[str, int] = {}
    for nome, _d in dette:
        volte[_chiave(nome)] = volte.get(_chiave(nome), 0) + 1
    if not una_chat and sum(n > 1 for n in volte.values()) < 2:
        altre = _nome_da_solo(righe)
        conta: dict[str, int] = {}
        for nome, _d in altre:
            conta[_chiave(nome)] = conta.get(_chiave(nome), 0) + 1
        if sum(n > 1 for n in conta.values()) < 2:
            return {}, False
        dette, volte = altre, conta
    noti = {k for k, n in volte.items() if n > 1}
    personaggi = liscio("\n".join(r for r in righe[:60] if re.match(r"\s*(?:personaggi|characters|cast|personnages|figuren|personajes|personagens)\b", liscio(r))))
    fuori: dict[str, tuple[str, list[str]]] = {}
    for nome, detto in dette:
        for uno in _insieme(nome):
            k = _chiave(uno)
            if una_chat or k in noti or len(_insieme(nome)) > 1 or re.search(rf"\b{re.escape(k)}\b", personaggi) or uno.upper() == uno and not uno.isdigit() and any(x.upper() == x for x, _d in dette[:3]):
                fuori.setdefault(k, (uno, []))[1].append(detto)
    return fuori, una_chat


def _nominati(chiesto: str, chi: dict) -> list[str]:
    """Chi ha nominato l'utente tra quelli che parlano: prima il nome intero, poi una sua parola se non ce l'ha anche un altro."""
    parole = set(re.findall(r"[a-z0-9]+", liscio(chiesto)))
    interi = [k for k in chi if (p := set(re.findall(r"[a-z0-9]+", k))) and p <= parole]
    if interi:
        lungo = max(len(k.split()) for k in interi)
        return [k for k in interi if len(k.split()) == lungo or not any(set(k.split()) < set(x.split()) for x in interi)]
    fuori = []
    for k in chi:
        sue = {p for p in re.findall(r"[a-z]+", k) if len(p) > 2 and p not in ("signor", "signora", "signorina", "dottor", "dottore", "dottoressa", "uomo", "donna", "voce", "mister", "miss")} & parole
        if sue and not any(sue & set(x.split()) for x in chi if x != k):
            fuori.append(k)
    return fuori


def nota(testo: str, chiesto: str) -> tuple[str, list]:
    """(la nota per Jack, quello che la risposta deve dire). ("", []) = non e' un copione, o non l'ha chiesto."""
    if not vuole(chiesto):
        return "", []
    chi, chat = battute(testo)
    if len(chi) < 2:
        return "", []
    t, cosa = liscio(chiesto[:4000]), ("messaggi", "messaggio") if chat else ("battute", "battuta")
    dette = _nominati(chiesto, chi)
    conto = sorted(chi.items(), key=lambda x: -len(x[1][1]))
    quante = lambda n: f"{n} {cosa[1] if n == 1 else cosa[0]}"  # noqa: E731
    fuori = (f"\n\nCONTI GIA' FATTI da Jack, riga per riga, esatti (usa questi, senza ricontarli): " + "; ".join(f"{nome} {quante(len(b))}" for _k, (nome, b) in conto[:30]) + "."
             + ("" if chat else " Contate le righe che cominciano col nome di chi parla; non quelle dove un altro lo nomina, ne' le didascalie."))
    servono = [(f"{cosa[0]} di {chi[k][0]}", float(len(chi[k][1])), str(len(chi[k][1]))) for k in dette[:3]] if _QUANTE.search(t) else []
    if dette and _LE_VUOLE.search(t) and len(dette) == 1:
        nome, sue = chi[dette[0]]
        elenco, lungo = [], 0
        for i, b in enumerate(sue, 1):
            lungo += len(b)
            if lungo > 9000:
                elenco.append(f"… e altre {len(sue) - i + 1}: per averle tutte leggi il documento a pezzi.")
                break
            elenco.append(f"{i}) {b}")
        fuori += f"\nLe {cosa[0]} di {nome}, nell'ordine:\n" + "\n".join(elenco)
    return fuori, servono
