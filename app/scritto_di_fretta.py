"""«nn so se posso bere con lantibiotico», «ho la febre», «quanto costa il pasaporto» (1/1/2027): la frase scritta di fretta, raddrizzata per CERCARE nel manuale.

L'AI e l'utente vedono sempre quella vera. Si corregge solo una parola che in italiano non esiste, e solo verso una parola che nel manuale c'e': un apostrofo saltato, una doppia
in piu' o in meno, una lettera sbagliata."""
from __future__ import annotations

import re
import unicodedata

_CORTE = {"nn": "non", "x": "per", "xke": "perche", "xche": "perche", "xchè": "perche", "xché": "perche", "perke": "perche", "perkè": "perche", "ke": "che", "k": "che", "cs": "cosa", "csa": "cosa", "cm": "come", "cn": "con", "qnd": "quando", "qnt": "quanto", "qnto": "quanto", "qnti": "quanti",
          "qnta": "quanta", "qlcs": "qualcosa", "qlc": "qualche", "qlcn": "qualcuno", "sn": "sono", "cmq": "comunque", "dmn": "domani", "gg": "giorni", "tt": "tutto", "tnt": "tanto", "dv": "dove", "dp": "dopo", "anke": "anche", "kosa": "cosa", "kome": "come", "msg": "messaggio", "cell": "cellulare", "cel": "cellulare",
          "tel": "telefono", "ank": "anche", "prox": "prossimo", "appunt": "appuntamento", "compu": "computer", "doc": "documento", "ragax": "ragazzi", "pome": "pomeriggio", "risp": "risposta", "nnt": "niente", "nnte": "niente", "min": "minuti", "sett": "settimana", "poss": "posso"}
_ANNO = re.compile(r"(?i)\b(mi|ti|ci|vi|gli|le|si|me l[oaie]|non|che|lo|la|li) anno (?=\w+(?:at|ut|it|es|ss|tt|st|rt|nt|ns|rs|lt)[oaie]\b)")
_LEGATE = re.compile(r"(all|dall|dell|nell|sull|quell|quest|un|l|d)([aeiou]\w{2,})")
_DOPO_COME = re.compile(r"(?i) (?:si|mi|ti|ci|lo|la|li|le|va|vanno|stai|sta|mai|faccio|fare|fai|fa|posso|puo|può|funziona\w*|devo|togli\w*|puli\w*|cucin\w*)\b")
_PAROLA = re.compile(r"[a-zà-ÿ]+", re.I)
_LETTERE = "abcdefghilmnopqrstuvzjkwxy"


def _piatta(p: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", p.lower()) if not unicodedata.combining(c))


def _esiste(p: str) -> bool:
    from . import parole_italiane
    testo = parole_italiane._testo()[0]
    dove, riga = testo.find(f"\n{p}"), f"\n{p}"
    while dove >= 0:
        dopo = testo[dove + len(riga):dove + len(riga) + 3].split("\n")[0]
        if not dopo or dopo.isdigit():   # «perche5»: il numero dice dove cade l'accento
            return True
        dove = testo.find(riga, dove + 1)
    return False


_SI = re.compile(r"(?:mi|ti|ci|vi|lo|la|li|le|ne|si|gli)\Z")


def _c_e(p: str) -> bool:
    """C'e' nel vocabolario, o c'e' un'altra forma della stessa parola: «progetti» (progetto), «venderli» (vendere)."""
    return _esiste(p) or any(_esiste(p[:-1] + x) for x in "oaei") or bool(m := _SI.search(p)) and len(p) > 6 and _esiste(p[:m.start()] + "e")


def _a_una(p: str) -> set[str]:
    """Tutte le parole a una lettera di distanza, e quelle con due lettere vicine scambiate. Chi la chiama tiene solo quelle con la stessa fine: «litigato» non e' «litigano»."""
    tagli = [(p[:i], p[i:]) for i in range(len(p) + 1)]
    return ({a + b[1:] for a, b in tagli if b} | {a + b[1] + b[0] + b[2:] for a, b in tagli if len(b) > 1}
            | {a + c + b[1:] for a, b in tagli if b for c in _LETTERE} | {a + c + b for a, b in tagli for c in _LETTERE})


def _senza_doppie(p: str) -> str:
    return re.sub(r"(.)\1+", r"\1", p)


def doppie(conosciute: dict[str, int]) -> dict[str, str]:
    """Di ogni parola senza le doppie, la piu' usata del manuale: «febre» → «febbre»."""
    fuori: dict[str, str] = {}
    for p, quante in conosciute.items():
        if len(p) > 4 and (k := _senza_doppie(p)) and quante > conosciute.get(fuori.get(k, ""), 0):
            fuori[k] = p
    return fuori


def _e_un_nome(t: str, inizio: int) -> bool:
    """«avvisa Marta», «fatture Bellini»: una maiuscola dentro la frase e' un nome, non un errore."""
    return t[inizio].isupper() and bool(re.search(r"[\w,;)»] *\Z", t[:inizio]))


def _una(vera: str, conosciute: dict[str, int], senza_doppie: dict[str, str]) -> str:
    p = _piatta(vera)
    if p in _CORTE:
        return _CORTE[p]
    if len(p) < 5 or p in conosciute or _esiste(vera.lower()) or _c_e(p):
        return vera
    if (m := _LEGATE.fullmatch(p)) and m[2] in conosciute:
        return m[1] + "'" + m[2]
    if giusta := senza_doppie.get(_senza_doppie(p)):
        return giusta
    vicine = sorted(((conosciute[c], c) for c in _a_una(p) if c in conosciute and len(c) > 4 and c[-3:] == p[-3:] and c[:2] == p[:2]), reverse=True)
    if len(p) > 5 and vicine and (len(vicine) == 1 or vicine[0][0] >= 3 * vicine[1][0] or vicine[0][1][:5] == vicine[1][1][:5]):
        return vicine[0][1]
    return vera


def raddrizza(frase, conosciute: dict[str, int], senza_doppie: dict[str, str]) -> str:
    """La frase raddrizzata, o "" se non c'era niente da raddrizzare."""
    if not isinstance(frase, str) or not 4 <= len(frase) <= 300 or "\n" in frase.strip() or "http" in frase or "@" in frase:
        return ""
    t = frase.replace("’", "'")
    t = _ANNO.sub(r"\1 hanno ", t)
    t = re.sub(r"(?i)\b(l|d|all|dell|nell|sull|dall|un) (?='\w|e\b)|(?<=\w\w)' (?=[aeiou])", lambda m: m[0].strip() if "'" in m[0] else m[0], t)
    def metti(m: re.Match) -> str:
        prima, dopo = t[:m.start()], t[m.end():]
        if prima[-1:].isdigit() or prima[-1:] == "." or _e_un_nome(t, m.start()) or dopo[:1] == "." and dopo[1:2].isalpha():
            return m[0]
        corta = m[0].lower()
        if corta == "cm" and not _DOPO_COME.match(dopo) or corta in ("x", "min", "gg", "sett", "k", "cm") and re.search(r"\d ?\Z", prima):
            return m[0]   # «55 pollici in cm», «2 x 3»
        return _una(m[0], conosciute, senza_doppie)
    nuova = _PAROLA.sub(metti, t)
    return nuova if nuova != frase else ""
