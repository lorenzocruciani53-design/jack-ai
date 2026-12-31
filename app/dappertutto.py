"""«Me lo cambi dappertutto? L'anno scorso ne ho dimenticato uno» (31/12/2026).

Provando Jack con un'AI vera, nel sito del minigolf: il ridotto passava da 6 a 7 euro, lei ha cambiato il listino e ha risposto che era tutto a posto. Restavano la pagina principale, quella dei gruppi e il
calcolo del totale. Contare dove sta ancora il valore di prima e' un lavoro da programma: dopo ogni cambio si guardano gli altri file della stessa cartella, e quello che c'e' ancora si dice subito, con la riga.

Gira sul PC (file_pc.cambia_testo) e sul server (i file della cartella aperta in Jack Code). Solo regole: chi decide se una riga parla della stessa cosa e' l'AI, che le ha tutte davanti."""
from __future__ import annotations

import html
import re

_I = re.IGNORECASE
_DETTO = re.compile(r"\b(?:dappertutto|dovunque|ovunque|da tutte le parti|in ogni (?:file|pagina|document\w|foglio|posto|punto|parte)|tutte le volte che (?:c['’]è|compare|appare)|nelle pagine|nei file|in tutto il sito|everywhere|wherever|[üu]berall|partout|en todas partes|em todo lugar)\b|"
                    r"\b(?:in|su|da|nei|nelle|negli)\s{0,2}(?:tutt[ie]\s{1,3}(?:(?:i|gli|le|quei|quelle)\s{1,3})?)(?:file|pagin\w{1,2}|document\w|fogli|post\w|punt\w)\b|\bin all (?:the )?(?:files|pages|documents)\b", _I)
_NUMERO = re.compile(r"(?<![\w.,])\d{1,7}(?:[.,]\d{1,3}){0,3}(?![\w]|[.,]\d)")
_FILA = re.compile(r"\+?\d(?:[ ./\-]{0,2}\d){5,17}")
# quello che c'e' accanto a qualunque numero, o in qualunque richiesta: non dice di che cosa si parla
_GENERICHE = frozenset("euro euros prezzo prezzi costo costa costano cifra importo totale anno anni mese mesi giorno giorni ore minuti metri litri chili persona persone dalle alle dopo prima fino oltre sotto sopra cambia cambiare cambi cambiami passa passano "
                       "diventa sito pagina pagine file foglio documento documenti cartella testo nome tutto tutti tutte ogni quello quella questo questa solo della delle dello degli nella nelle nello price cost total year month from with that this change page".split())
SEGNO = "ANCORA DA CAMBIARE"
MASSIMO = 12


def chiesto(testo) -> bool:
    return isinstance(testo, str) and bool(_DETTO.search(testo[:6000]))


def _liscio(t) -> str:
    return " ".join(html.unescape(str(t or "")).replace("\xa0", " ").lower().split())


def _n(x: str) -> str:
    """«6,00» e «6» sono lo stesso numero, «1.200» e «1200» anche."""
    x = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", x)
    x = x.replace(",", ".")
    return x.rstrip("0").rstrip(".") if "." in x else x


def _numeri(t: str) -> list[str]:
    return [_n(m[0]) for m in _NUMERO.finditer(t)]


def che_cosa(cerca, nuovo) -> tuple[str, str] | None:
    """Che cosa e' cambiato davvero: ("numero", «6») o ("testo", «via roma 5»). None = non si sa, o e' troppo poco per cercarlo altrove."""
    a, b = _liscio(cerca), _liscio(nuovo)
    if not a or a == b or len(a) > 400:
        return None
    if b and _NUMERO.sub("#", a) == _NUMERO.sub("#", b):
        soli = list(dict.fromkeys(x for x, y in zip(_numeri(a), _numeri(b)) if x != y))
        if len(soli) == 1 and len(soli[0].replace(".", "")) <= 5:
            return "numero", soli[0]
    pa, pb = a.split(" "), b.split(" ") if b else []
    while pa and pb and pa[0] == pb[0]:
        pa, pb = pa[1:], pb[1:]
    while pa and pb and pa[-1] == pb[-1]:
        pa, pb = pa[:-1], pb[:-1]
    resto = " ".join(pa).strip(" .,;:!?\"'«»()<>/")
    return ("testo", resto) if len(re.sub(r"[\W_]", "", resto)) >= 4 else None


def di_che_parla(cerca, righe, sue) -> list[str]:
    """Le parole dell'utente che stanno anche accanto a quello che ha cambiato: «ridotto»."""
    li = set(re.findall(r"[^\W\d_]{4,}", _liscio(f"{cerca} {' '.join(map(str, righe))}"[:4000])))
    dette = re.findall(r"[^\W\d_]{4,}", _liscio(sue if isinstance(sue, str) else " ".join(map(str, sue or ())))[:6000])
    return list(dict.fromkeys(p for p in dette if p in li and p not in _GENERICHE))[:6]


def _nella_riga(riga: str, che: str, vecchio: str, parole: list[str]) -> bool:
    r = _liscio(riga[:4000])
    if che == "testo":
        cifre = re.sub(r"\D", "", vecchio)
        if len(cifre) >= 6 and len(cifre) * 2 >= len(re.sub(r"[\W_]", "", vecchio)):   # un telefono: «0773 555061», «0773-555061», «+39 0773555061»
            return any(re.sub(r"\D", "", m[0]).endswith(cifre) for m in _FILA.finditer(r))
        return bool(re.search(rf"(?<!\w){re.escape(vecchio)}(?!\w)", r))
    return any(_n(m[0]) == vecchio and any(p in r[max(0, m.start() - 80):m.end() + 80] for p in parole) for m in _NUMERO.finditer(r))


def restano(file, cerca, nuovo, righe=(), sue="") -> list[tuple[str, int, str]]:
    """(il file, la riga, che cosa c'e' scritto) di ogni posto dove c'e' ancora quello di prima. file: [(nome, le sue righe)]; righe: quelle appena cambiate; sue: le parole dell'utente."""
    if not (cosa := che_cosa(cerca, nuovo)):
        return []
    parole = di_che_parla(cerca, righe, sue) if cosa[0] == "numero" else []
    if cosa[0] == "numero" and not parole:
        return []
    fuori = []
    for nome, testo in file:
        for n, riga in enumerate(testo, 1):
            n, riga = riga if isinstance(riga, tuple) else (n, riga)
            if riga and _nella_riga(riga, *cosa, parole):
                fuori.append((nome, n, " ".join(riga.split())[:200]))
                if len(fuori) >= MASSIMO:
                    return fuori
    return fuori


def nota(rimaste: list[tuple[str, int, str]]) -> str:
    if not rimaste:
        return ""
    return (f"\n{SEGNO}: l'utente ha detto dappertutto, e qui c'e' ancora quello di prima:\n" + "\n".join(f"- {f}, riga {n}: {r}" for f, n, r in rimaste)
            + "\nCambia ADESSO tutte quelle che parlano della stessa cosa, ognuna con le parole che ha accanto li'; quelle che parlano d'altro lasciale come sono.")


async def nella_cartella(testo, cerca, nuovo, cerca_testo) -> str:
    """Lo stesso, per la cartella aperta in Jack Code. cerca_testo(parola): le righe «file:numero: testo» dove c'e'."""
    cosa = che_cosa(cerca, nuovo) if chiesto(testo) else None
    if not cosa:
        return ""
    trovate: dict[str, dict[int, str]] = {}
    for parola in di_che_parla(cerca, [nuovo], testo)[:3] if cosa[0] == "numero" else [str(cerca).strip().splitlines()[0][:200] if len(str(cerca)) < 60 else cosa[1]]:
        for riga in str(await cerca_testo(parola) or "").splitlines()[:150]:
            if m := re.match(r"(.{1,300}?):(\d{1,6}): (.*)", riga):
                trovate.setdefault(m[1], {})[int(m[2])] = m[3]
    return nota(restano([(f, sorted(rr.items())) for f, rr in trovate.items()], cerca, nuovo, [nuovo], testo))


def segna(stato: dict, nome: str, argomenti, esito) -> None:
    """L'ultimo cambio dice che cosa resta: quando non resta niente, e' finito."""
    if nome not in ("modifica_file", "scrivi_file") and not (nome == "pc_file_cambia" and isinstance(argomenti, dict) and argomenti.get("azione") in ("cambia_testo", "scrivi")):
        return
    if isinstance(esito, str) and not re.match(r"\s*(?:Errore|NON |FERMATO|PAUSA|L'utente NON)", esito):
        stato["ancora_da_cambiare"] = esito.partition(SEGNO)[2][:2500]


def manca(stato: dict) -> str:
    """Sta per rispondere, e l'elenco non e' vuoto. Lo stesso elenco si ripete una volta sola: se non l'ha toccato, quelle righe parlano d'altro."""
    resta = stato.get("ancora_da_cambiare") or ""
    if not resta or resta == stato.get("ancora_detto"):
        return ""
    stato["ancora_detto"] = resta
    return "(Controllo automatico di Jack, non dell'utente) " + SEGNO + resta + " Se restano fuori apposta, dillo nella risposta."
