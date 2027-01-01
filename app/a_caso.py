"""Password, sorteggi, squadre, dadi e numeri a caso: li estrae il programma (31/12/2026).

Un'AI non sceglie a caso: ripete le stesse password e gli stessi nomi, e chi li indovina non deve faticare. Qui il caso e' quello del sistema (secrets)."""
from __future__ import annotations

import re
import secrets

from . import conti_detti

_CASO = secrets.SystemRandom()
_PIANO = str.maketrans("àèéìòùÀÈÉÌÒÙ", "aeeiouAEEIOU")
_SEGNI = "!#$%&*+-=?@_"
_NON_QUI = re.compile(r"\b(?:app|sito|gioco|indovin\w+|programma|codice|script|python|javascript|html|funzione|excel|word|formula|generatore|come (?:si|faccio|posso|fai)|perche|dimentica\w+|recuper\w+|cambi\w+|wi-?fi del|sicura e'|e sicura|e' sicura)\b")
_PASSWORD = re.compile(r"\b(?:fammi|dammi|crea(?:mi|ne)?|genera(?:mi|ne)?|inventa(?:mi|ne)?|mi serve|suggerisci(?:mi)?|voglio|vorrei|mi fai|scrivi\w*|puoi (?:farmi|darmi|generarmi|crearmi))\b(?: (?:tu|un|una|delle|qualche|per favore|a caso|bella|buona|nuova))*? (?:(\d{1,2}|una?|due|tre|quattro|cinque) )?(?:nuov[ae] )?password\b")
_SORTE = re.compile(r"\b(?:(?:estrai(?:mi|ne)?|estrarre|sorteggi(?:a|ami|ane|are)?|scegli(?:mi|ne)?|pesca(?:mi|ne)?|tira(?:mi)? (?:a sorte|fuori))\b[^:.!?]{0,40}|\ba (?:sorte|caso)\b[^:.!?]{0,30})(?:\b(?:tra|fra)\b|:) ?(?:questi |queste |i seguenti )?(?:nomi|persone|amici)? ?:? ?")
_DA_UN_TESTO = re.compile(r"\bestrai\w* (?:solo )?(?:tutt[ie] )?(?:i |gli |le |l'|la |il )?(?:indirizz\w+ |date|dati|importi|prezzi|e-?mail|mail|link|numer[oi]|telefon\w+|cellular\w+|parole|testo|informazion\w+|punti)\b(?!.{0,60}\b(?:a caso|a sorte|tra|fra)\b)")   # «estrai i numeri da: ho 3 cani e 12 gatti» non e' un sorteggio
_SCEGLI_TU = re.compile(r"(?i)(?:(?:jack|ok|dai|per favore),? )*(?:scegli(?:mi)?|decidi)(?: (?:tu|per me|tu per me))?(?:: ?| (?:tra|fra) )(?:[:] ?)?([^.!?:]{5,90})")
# Le scelte che pesano non si tirano a sorte: ci pensa l'AI, con le domande giuste.
_SCELTE_SERIE = re.compile(r"\b(?:lavor\w+|cas[ae]|affitto|mutuo|comprare|medic\w+|farmac\w+|cur[ae]|operazion\w+|intervent\w+|universit\w+|facolta|laure\w+|scuol\w+|liceo|istituto|econom\w+|ingegner\w+|giurisprudenza|psicolog\w+|lasciar\w*|divorzi\w+|separa\w+|figli\w*|abort\w+|invest\w+|azion[ei]|fondi|btp|bitcoin|assicurazion\w+|auto|diesel|benzina|telefon\w+|iphone|samsung|android|windows|tachipirina|oki|ibuprofene|paracetamolo|aspirina|avvocat\w+|contratt\w+|risposte?|opzion[ei]|parol[ae]|verbo|corrett[oa])\b")
_SQUADRE = re.compile(r"\b(\d{1,2}) (squadre|gruppi|team|coppie)\b")
_NUMERI = re.compile(r"\b(?:(\d{1,2}|un|uno) )?(?:numer[oi]|estrazion[ei])\b[^.!?\d]{0,30}(?:a caso|casual\w+|a sorte|random)?[^.!?\d]{0,20}\b(?:tra|fra|da|dall?')(?: l'| il)? ?(\d{1,7}) (?:e|a|al|ed)(?: il)? ?(\d{1,7})\b")


def _nomi(t: str) -> list[str]:
    t = re.split(r"[.!?\n]", t)[0]
    n = [x.strip(" «»\"'") for x in re.split(r",|;|\s+(?:e|ed|o)\s+", t)]
    n = [x for x in n if x]
    return n if 2 <= len(n) <= 200 and all(len(x) <= 40 and len(x.split()) <= 4 for x in n) else []


def password(lunga: int = 20) -> str:
    """Lettere, cifre e segni, senza quelli che si confondono (0 e O, 1, l e I)."""
    gruppi = ("abcdefghijkmnpqrstuvwxyz", "ABCDEFGHJKLMNPQRSTUVWXYZ", "23456789", _SEGNI)
    c = [secrets.choice(g) for g in gruppi] + [secrets.choice("".join(gruppi)) for _ in range(max(8, min(64, lunga)) - 4)]
    _CASO.shuffle(c)
    return "".join(c)


def _elenco(nomi: list[str]) -> str:
    return f"{', '.join(nomi[:-1])} e {nomi[-1]}" if len(nomi) > 1 else nomi[0]


def risposta(testo) -> str:
    """La risposta gia' pronta. "" = non chiede niente a caso, o non si capisce tra che cosa."""
    if not isinstance(testo, str) or not 6 <= len(testo.strip()) <= 1500:
        return ""
    originale = re.sub(r"(?i)^(?:scegli(?:mi)?|pesca(?:mi)?|dimmi|dammi) (?:un nome|uno|una persona) (?:a caso )?(?:tra|fra) ", "Estrai un nome a caso tra ", " ".join(testo.split()).translate(_PIANO))
    t = conti_detti.cifre(originale.lower())
    if _NON_QUI.search(t.split(":")[0]):
        return ""
    if len(t) < 200 and (m := _PASSWORD.search(t)):
        lunga = re.search(r"\b(\d{1,3}) (?:caratter\w+|lettere|cifre|segni)\b|\b(?:lunga|da|di) (\d{1,3})\b", t)
        n = int(next(x for x in lunga.groups() if x)) if lunga else 20
        if re.search(r"\b(?:solo|senza|facile|pin|parole|ricordare|ricordabile|pronunci\w+|frase|netflix|instagram|account di)\b", t) or not 8 <= n <= 64:
            return ""
        quante = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5}.get(m[1] or "", int(m[1]) if (m[1] or "").isdigit() else 1)
        nuove = "\n".join(password(n) for _ in range(max(1, min(10, quante))))
        return f"```testo\n{nuove}\n```\nÈ fatta a caso, {n} caratteri, senza quelli che si confondono (0 e O, 1 e l). Salvala nel gestore delle password del telefono e usala per un sito solo." if quante == 1 else \
               f"```testo\n{nuove}\n```\nSono fatte a caso, {n} caratteri l'una, senza quelli che si confondono (0 e O, 1 e l). Usane una diversa per ogni sito."
    if re.fullmatch(r"(?:jack |ok |dai |per favore )*(?:(?:lancia|tira|fai|facciamo)(?:mi)? )?(?:una |la )?(?:moneta|testa o croce)[ .!?]*(?:testa o croce[ .!?]*)?", t):
        return f"È uscita **{secrets.choice(('testa', 'croce'))}**."
    if len(originale) < 120 and (m := _SCEGLI_TU.fullmatch(originale.strip(" .!?"))) and not _SCELTE_SERIE.search(t):   # «scegli tra pizza e sushi», «scegli tu: mare o montagna»
        nomi = _nomi(m[1])
        return f"Ho tirato a sorte: **{secrets.choice(nomi)}**." if 2 <= len(nomi) <= 12 and len({x.lower() for x in nomi}) == len(nomi) and all(len(x.split()) <= 3 for x in nomi) else ""
    if m := re.fullmatch(r"(?:jack |ok |dai |per favore )*(?:lancia|tira|lanciami|tirami) (un|il|i|\d) dad[oi](?: a (\d{1,3}) facce| da (\d{1,3}))?[ .!?]*", t):
        n, facce = int(m[1]) if m[1].isdigit() else 2 if m[1] == "i" else 1, int(m[2] or m[3] or 6)
        if not 1 <= n <= 9 or facce < 2:
            return ""
        usciti = [secrets.randbelow(facce) + 1 for _ in range(n)]
        return f"È uscito **{usciti[0]}**." if n == 1 else f"Sono usciti **{_elenco([str(x) for x in usciti])}**, in tutto {sum(usciti)}."
    if (m := _NUMERI.search(t)) and re.search(r"\b(?:a caso|casual\w+|a sorte|random|estrai(?:mi|ne)?|sorteggi(?:a|ami)?|(?:scegli|pesca|dammi|dimmi|di) un numero)\b", t) and len(t) < 110:
        n, a, b = int(m[1]) if (m[1] or "").isdigit() else 1, int(m[2]), int(m[3])
        if not (a < b and 1 <= n <= b - a + 1 and n <= 50):
            return ""
        usciti = sorted(_CASO.sample(range(a, b + 1), n))
        return f"È uscito il **{usciti[0]}**." if n == 1 else f"Sono usciti **{_elenco([str(x) for x in usciti])}**."
    if (m := _SQUADRE.search(t)) and re.search(r"\ba caso\b|\bcasual\w+|\ba sorte\b|\bsorteggi\w*|\bdivid\w+|\bfa[im]\w*\b", t) and not re.search(r"\b(?:livello|forti|brav[ie]|equilibrat\w+|eta|maschi|femmine|somm\w+|pes[oi]|stess[oaie]|ugual\w*|vicin\w+|bilanciat\w+|simil\w+|insieme|separat\w+|evita\w*|differenza)\b", t):
        dopo = originale.split(":", 1)[1] if ":" in originale else re.split(r"(?i)\b(?:squadre|gruppi|team|coppie)\b(?: a caso| casuali)?(?: con| tra| fra| di)?", originale, maxsplit=1)[-1]
        nomi, n = _nomi(dopo), int(m[1])
        if n < 2 or len(nomi) < n * 2 or not any(c.isalpha() for c in "".join(nomi)) or m[2] == "coppie" and len(nomi) != n * 2:
            return ""
        _CASO.shuffle(nomi)
        nome = {"gruppi": "Gruppo", "coppie": "Coppia"}.get(m[2], "Squadra")
        return "Sorteggio fatto:\n\n" + "\n".join(f"- **{nome} {k + 1}:** {_elenco(nomi[k::n])}" for k in range(n)) + ("" if len(nomi) % n == 0 else "\n\nNon si dividono in parti uguali: le prime hanno una persona in più.")
    if (m := _SORTE.search(t)) and not _DA_UN_TESTO.search(t) and re.search(r"\b(?:a sorte|a caso|sorteggi(?:a|ami|ane|are)?|estrai(?:mi|ne)?|estrarre|pesca(?:mi|ne)?)\b", t):
        vero = _SORTE.search(originale.lower())
        nomi = _nomi(originale[vero.end():]) if vero else []
        quanti = re.search(r"\b(\d{1,2}) (?:nomi|persone|vincitor\w+|di loro|amic\w+)\b", t[:m.end()])
        n = int(quanti[1]) if quanti else 1
        if not nomi or not 1 <= n < len(nomi):
            return ""
        usciti = _CASO.sample(nomi, n)
        return f"È uscito: **{usciti[0]}**." if n == 1 else f"Sono usciti: **{_elenco(usciti)}**."
    return ""
