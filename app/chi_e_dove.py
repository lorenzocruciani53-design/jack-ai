"""«In cambi turno.txt ci sono i messaggi di chi mi ha chiesto di cambiare, me li riporti nel foglio?» (1/1/2027).

Provando Jack con un'AI vera: ha messo alla guida chi era soccorritore, non ha visto che il «venerdì 14» era un giovedì, e un cambio ritirato due righe sotto
l'ha fatto lo stesso, dicendo che «resta com'era». Chi sta dove, in una griglia di turni, si legge senza AI:
- nota():  ha letto una griglia coi giorni e dei messaggi «Dina: mercoledì 6 non riesco, viene Lea». Per ogni messaggio: in che casella sta quel giorno chi scrive, e chi e'
           nominato; se quel ruolo lo puo' fare (la colonna sì/no di un altro foglio); se il giorno e la data non tornano; se dopo ci ha ripensato. Solo quello che c'e'
           scritto: che cosa fare lo decide la richiesta. Se non si capisce di sicuro, niente;
- manca(): la risposta dice che un giorno «resta com'era», e in quel giorno una casella e' stata cambiata. Una volta sola.
Solo regole, sta sul server. Italiano e inglese."""
from __future__ import annotations

import collections
import datetime
import functools
import json
import re
import unicodedata

from . import cambi_pronti, per_intero
from .colonna_si_no import _NO, _SI
from .quale_riga import liscio

_NOMI_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_INTERI = {n: i for nomi in ("lunedi martedi mercoledi giovedi venerdi sabato domenica", "monday tuesday wednesday thursday friday saturday sunday") for i, n in enumerate(nomi.split())}
_CORTI = {n: i for nomi in ("lun mar mer gio ven sab dom", "mon tue wed thu fri sat sun", "mon tues wed thurs fri sat sun") for i, n in enumerate(nomi.split())}
_SETTE = _INTERI | _CORTI
_MESI = {n[:k]: i for nomi in ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "january february march april may june july august september october november december")
         for i, n in enumerate(nomi.split(), 1) for k in (3, len(n))} | {"sett": 9, "sept": 9}
_alt = lambda x: "|".join(sorted(x, key=len, reverse=True))  # noqa: E731
_M, _I7, _C7 = _alt(_MESI), _alt(_INTERI), _alt(_CORTI)
_G = rf"(?:(?P<g>{_I7}|(?:{_C7})(?=\.?,? ?\d))\.?,? (?:il |the |l' ?)?)"
_ORD = r"(?:st|nd|rd|th|[°º])?"
_ANNO = r"(?:,? (?P<a>20\d\d))?"

# i giorni detti in un messaggio, dal piu' sicuro. «debole»: vale solo se quel giorno nel foglio c'e'
_DAL_AL = re.compile(rf"\b(?:dal(?:l')?|from) ?(?:the )?(?:(?:{_I7}|{_C7})\.? )?(?P<n>\d{{1,2}}){_ORD}(?: (?P<m>{_M}))? (?:al(?:l')?|to|until|till) ?(?:the )?(?:(?:{_I7}|{_C7})\.? )?(?P<n2>\d{{1,2}}){_ORD}(?![\d:.,/]\d|\d)(?: (?P<m2>{_M})\b)?")
_RIFERIMENTI = (
    (re.compile(rf"(?<!\w){_G}(?P<n>\d{{1,2}}){_ORD}(?!\d|[:.,]\d|-\d)(?:/(?P<mm>\d{{1,2}})(?:/(?:20)?\d\d)?(?!\d)|(?: of| di)? (?P<m>{_M})\b{_ANNO})?"), False),
    (re.compile(rf"(?<!\w)(?P<g>{_I7}|{_C7}),? (?P<m>{_M}) (?P<n>\d{{1,2}}){_ORD}(?![\d:.,/]\d|\d){_ANNO}"), False),
    (re.compile(rf"(?<![\w/:.,])(?P<n>\d{{1,2}}){_ORD}(?: of| di)? (?P<m>{_M})\b{_ANNO}"), False),
    (re.compile(rf"(?<!\w)(?P<m>{_M}) (?P<n>\d{{1,2}})(?:st|nd|rd|th)\b"), False),
    (re.compile(rf"(?<!\w)(?P<m>{_alt(k for k in _MESI if len(k) > 5)}) (?P<n>\d{{1,2}})(?![\w%€]|[:.,/-]\d)"), False),
    (re.compile(r"(?<![\w/:.,])(?P<n>\d{1,2})/(?P<mm>\d{1,2})(?:/(?:20)?\d\d)?(?![\d/])"), True),
    (re.compile(r"\b(?:il |l' ?|del |dell' ?|al |all' ?|nel )(?P<n>\d{1,2})(?![\d%€°]|[:.,/-]\d)(?! ?(?:euro|eur|per ?cento|anni|mesi|ore|volte|persone|minuti|giorni|km|kg|piano|posto|campo)\b)"), True),   # al singolare e' quasi sempre una data
    (re.compile(r"\b(?:the )(?P<n>\d{1,2})(?:(?:st|nd|rd|th)\b(?! (?:floor|time|place|person|shift|one)\b)|(?=\s{0,2}(?:[,;:!?)]|\.(?!\d)|$|(?:in (?:the )?)?(?:morning|afternoon|evening|night)|(?:i|we|is|because|but|at)\b)))"), True),
    (re.compile(rf"(?<!\w)(?P<g>{_I7})(?!\w)"), False),
)
_PARTI = {"mattina": re.compile(r"\bmattin|\bmattut|\bmornings?\b"), "pomeriggio": re.compile(r"\bpomerig|\bafternoons?\b"), "sera": re.compile(r"\bsera(?:le|li|ta)?\b|\bevenings?\b|\bcen[ae]\b|\bdinner\b"),
          "notte": re.compile(r"\bnott[ei]\b|\bnotturn|\bnights?\b"), "pranzo": re.compile(r"\bpranz[oi]\b|\blunch\b")}
_TITOLO_SLOT = re.compile(r"\b(?:turn[oi]|or[ae]|orari[oa]?|fasci[ae]|camp[oi]|sal[ae]|repart[oi]|zon[ae]|palestr[ae]|shifts?|times?|slots?|rooms?|where|dove|luogo|sed[ei]|postazion[ei]|attivita|tipo|from|to|dalle|alle|inizio|fine|start|end|hours?|settimana|week|partit[ae]|match)\b")
_TITOLO_NO = re.compile(r"\b(?:not[ae]|comment[io]?|notes?|telefon[oi]|tel|cell\w*|phone|mail|e-?mail|firm[ae]|total[ei]|tot|totals?)\b")
_SOLDI = re.compile(r"\b(?:import[oi]|prezz[oi]|quanto|cost[oi]|spes[ae]|euro|eur|pagat[oaie]|saldo|incass[oi]|entrat[ae]|uscit[ae]|amount|price|cost|paid|total due|quantita|qta|qty)\b|[€$£]")
_TITOLO_GIORNO = re.compile(r"(?:giorn[oi]|dat[ae]|gg|g|days?|dates?)\W?")
_NON_NOMI = frozenset("""mattina mattino pomeriggio sera serale notte pranzo cena riposo ferie chiuso chiusa libero libera festa festivo nessuno nessuna vuota vuoto malattia permesso assente scoperto coprire morning afternoon evening night lunch
dinner off closed holiday rest free nobody none tbd tba sick leave vacation open annullato annullata rinviata cancelled totale total ok si no x turno shift riserva da definire""".split()) | set(_INTERI) | {m for m in _MESI if len(m) > 3 and m != "may"}
_NOME = re.compile(r"[A-ZÀ-ÖØ-Ý][\w'’.-]{0,24}(?: [\w'’.-]{1,24}){0,3}")
_IN_MEZZO = frozenset("di de da del della dei dalla degli lo la li van von der den el al bin ben dos das".split())
_E_DI_TURNI = re.compile(r"\b(?:turn[oi]|guardi[ae]|reperibil\w+|presenze|volontari|rota|roster|shifts?|schedule|on[- ]?call)\b")
_TITOLI = re.compile(r"(?:dott(?:\.?ssa|oressa|ore|or)?|dr(?:\.?ssa)?|prof(?:\.?ssa|essoressa|essore|essor)?|sig(?:\.?ra|\.?na|nora|nor)?|ing|avv|don|suor|mister|mr|mrs|ms|miss)\.? ")
# nomi che sono anche parole: scritti minuscoli, o in cima alla frase, non si prendono
_ANCHE_PAROLE = frozenset("""rosa viola franco franca marina gioia serena sereno bruno bruna bianca bianchi bianco rossi rosso neri nero riva villa conti conte pace moro greco costa fontana alba aurora stella luce bella bello grande piccolo monti serra leone
gatti forte valle campo croce ferrari ferro fabbri sarti marini longo basso bassi gentile grazia vera vero speranza pia pio angela angelo celeste clemente fausto felice primo sesto marco grace hope joy rose lily may june april mark will
bill young hill wood price rich page hall king long short green brown white black grant faith dawn summer autumn guy art""".split())
_MITTENTE = re.compile(r"^\s{0,6}(?:[-•*–>]\s{0,3})?(?:\[?\d{1,2}[/.]\d{1,2}(?:[/.]\d{2,4})?,?\s{1,3}\d{1,2}[:.]\d\d(?:[:.]\d\d)?(?:\s?[AaPp][Mm])?\]?\s{0,3}[-–]?\s{0,3})?"
                       r"(?P<chi>[^\W\d_][^\n:|\d]{1,40}?)\s{0,3}(?:\([^()\n]{1,30}\)\s{0,2})?(?P<segno>:|\s[-–—](?=\s))\s{0,3}(?P<testo>\S.{0,1500})?$")
_ALTRA_VOCE = re.compile(r"(?:oggetto|subject|re|data|date|inviat[oa](?: il)?|sent|a|to|cc|ore|ora|luogo|nota|nb|p\.?s)\Z")
_DA = re.compile(r"(?:da|from|mittente|nome|name|chi)\Z")
_PARLA_DI_CAMBI = re.compile(r"\b(?:non (?:riesco|posso|ci sono|ci saro|vengo|potro|ce la|sono disponibil\w)|al (?:mio |suo )?posto|sostitu\w+|copr\w{1,4}|rimpiazz\w+|(?:s?cambi|scambi)\w*|vengo|viene|venga|vieni|assent[ei]|manco|mancher\w|in ferie|malat[oa]|impegn\w+|salt\w{1,3}|"
                             r"can'?t|cannot|won'?t|unable|not able|swap\w*|switch\w*|cover\w*|instead|replac\w+|away|sick|take my|off|busy)\b")
_SCAMBIO = re.compile(r"\b(?:(?:facciamo|fare|fatto|facciam) (?:a )?(?:s?cambio|cambio)|ci scambiamo|scambi(?:amo|amoci|arci|o)|facciamo a cambio|cambio con|swap\w*|switch(?:ing)? with|trade\w* (?:shifts?|with))\b")
_RITIRA = re.compile(r"(?<!non )\b(?:vengo (?:io|lo stesso|comunque)(?! al posto| per | invece d| con )|ci sono io|(?:alla fine|invece) (?:ci sono|vengo|riesco|posso|ce la faccio)|ce la faccio|come (?:prima|non detto|era)|annull\w{1,6}|lasci\w{0,3} (?:stare|perdere|com'era|tutto)|"
                     r"non (?:serve|occorre) piu|non c'e' piu bisogno|falso allarme|ci ho ripensato|never ?mind|i can (?:make it|do it|come)(?: after all| now)?|as (?:before|planned|it was)|ignore (?:that|my|the)|cancel (?:that|my)|scratch that|false alarm|no longer needed|i'll be there)\b")
_FORSE_RITIRA = re.compile(r"(?<!non )\b(?:tutto (?:risolto|a posto|ok|sistemato)|(?:ho )?risolto|all (?:sorted|good|fine))\b")   # «risolto, viene Lea» non ritira niente: dice chi viene
_LO_CHIEDE = re.compile(r"\b(?:cambi\w*|scambi\w*|sostitu\w+|riport\w+|aggiorn\w+|sistem\w+|spost\w+|modific\w+|applic\w+|segna\w*|mett\w+|corregg\w+|turn\w+|messagg\w+|richiest\w+|copr\w+|chi\b|swap\w*|shift\w*|rota\w*|roster|schedul\w+|updat\w+|chang\w+|who|messag\w+|requests?)")
_CHI_VIENE = re.compile(r"\b(?:viene|venga|verrebbe|copre|sostituisce|rimpiazza|sostituira|coprira|can cover|covers|will cover|covering|replaces|is coming|con|with) (?:me )?([A-ZÀ-ÖØ-Ý][a-zà-öø-ÿ]{2,20})(?![\w'])")
_PRIMA_DI_UN_NOME = frozenset("viene venga copre sostituisce con guida rimpiazza with and covers cover".split())
_ORARIO = re.compile(r"(?:h|ore|dalle)?\s?\d{1,2}(?:[:.,]\d\d)?\s?(?:-|–|/|alle|to|a)\s?\d{1,2}(?:[:.,]\d\d)?(?:\s?[ap]m)?|\d{1,2}[:.]\d\d(?:\s?[ap]m)?|\d{1,2}\s?[ap]m")
_BUCHI = "sta in una riga con delle caselle vuote, e da qui non si legge in che giorno: guardalo nel foglio"
_LUNGO, _RIGHE, _CASELLE_MAX, _DETTI_MAX, _CARATTERI = 150_000, 800, 6000, 120, 7000


# ------------------------------------------------------------------ i giorni

def _completo(g: dict) -> dict:
    """Con giorno, mese e anno si sa che giorno della settimana e'."""
    if g.get("d") and g.get("m") and g.get("a"):
        try:
            g["g"] = datetime.date(g["a"], g["m"], g["d"]).weekday()
        except ValueError:
            return {}
    return g


_CASELLE = tuple(re.compile(x) for x in (
    r"(?P<a>20\d\d)-(?P<mm>\d\d)-(?P<n>\d\d)(?:[ t]00:00(?::00)?)?",
    rf"(?:(?P<g>{_I7}|{_C7})\.?,? ?)?(?P<n>\d{{1,2}})/(?P<mm>\d{{1,2}})(?:/(?P<a>(?:20)?\d\d))?",   # «8-9» sono due ore
    rf"(?:(?P<g>{_I7}|{_C7})\.?,? ?)?(?P<n>\d{{1,2}})[.-](?P<mm>\d{{1,2}})[.-](?P<a>(?:20)?\d\d)",
    rf"(?P<g>{_I7}|{_C7})\.?,? ?(?P<n>\d{{1,2}})[.-](?P<mm>\d{{1,2}})",
    rf"(?P<g>{_I7}|{_C7})\.?,? ?(?P<n>\d{{1,2}}){_ORD}(?: (?:of |di )?(?P<m>{_M})\.?)?(?:,? (?P<a>20\d\d))?",
    rf"(?:(?P<g>{_I7}|{_C7}),? )?(?P<m>{_M})\.? (?P<n>\d{{1,2}}){_ORD}(?:,? (?P<a>20\d\d))?",
    rf"(?P<n>\d{{1,2}}){_ORD} (?:of |di )?(?P<m>{_M})\.?(?:,? (?P<a>20\d\d))?",
    rf"(?P<g>{_I7}|{_C7})\.?"))


def _giorno(casella, mese: int = 0, anno: int = 0) -> dict:
    """«2027-01-14 00:00:00», «gio 14/01», «Lunedì 4 mattina» → {"g", "d", "m", "a", "parte"}. {} = non e' un giorno."""
    t = " ".join(liscio(str(casella or "")[:60]).split())
    if not t or len(t) > 45:
        return {}
    parte = ""
    for forma in _CASELLE:
        m = forma.fullmatch(t)
        if not m and (p := re.fullmatch(r"(.{3,30}?)[ ,(-]{1,3}([a-z]{3,12})\)?", t)) and (parte := _parte(p[2])):
            m = forma.fullmatch(p[1])
        if m:
            x = m.groupdict()
            d, mm = int(x.get("n") or 0), _MESI.get(x.get("m") or "", 0) or int(x.get("mm") or 0)
            if d > 31 or mm > 12 or x.get("n") and not d:
                return {}
            a = int(x["a"]) if x.get("a") else 0
            g = {"g": _SETTE.get(x.get("g") or ""), "d": d, "m": mm or (mese if d else 0), "a": (a + 2000 if 0 < a < 100 else a) or (anno if d else 0), "parte": parte if parte and not forma.fullmatch(t) else ""}
            return _completo(g)
    return {}


def _bello(g: dict) -> str:
    if g.get("d") and g.get("m"):
        return (f"{_NOMI_GIORNI[g['g']]} " if g.get("g") is not None else "") + f"{g['d']:02}/{g['m']:02}" + (f"/{g['a']}" if g.get("a") else "")
    return " ".join(x for x in (_NOMI_GIORNI[g["g"]] if g.get("g") is not None else "", str(g.get("d") or "")) if x)


def _parte(t: str) -> str:
    """La parte del giorno, se ne nomina una sola."""
    trovate = [n for n, r in _PARTI.items() if r.search(t)]
    return trovate[0] if len(trovate) == 1 else ""


def _stesso(rif: dict, g: dict) -> bool:
    """Il giorno detto e' questo del foglio: uguale in tutto quello che si sa di tutti e due."""
    if not rif.get("d") and rif.get("g") is None:
        return False
    pari = [rif.get(k) == g.get(k) for k in ("d", "m", "a") if rif.get(k) and g.get(k)]
    if rif.get("g") is not None and g.get("g") is not None:
        pari.append(rif["g"] == g["g"])
    return all(pari) and (bool(rif.get("d") and g.get("d")) or rif.get("g") is not None and g.get("g") is not None)


def riferimenti(piano: str) -> list[dict]:
    """I giorni nominati in un messaggio, gia' liscio: [{g, d, m, a, da, a_, debole}]."""
    fuori, presi = [], []
    libero = lambda m: all(m.end() <= a or m.start() >= b for a, b in presi)  # noqa: E731
    for m in list(_DAL_AL.finditer(piano))[:10]:
        da, a = int(m["n"]), int(m["n2"])
        if 0 < da < a <= 31 and a - da <= 15:
            presi.append(m.span())
            fuori += [{"g": None, "d": d, "m": _MESI.get(m["m2"] or m["m"] or "", 0), "a": 0, "da": m.start(), "fino": m.end(), "debole": True} for d in range(da, a + 1)]
    for forma, debole in _RIFERIMENTI:
        for m in list(forma.finditer(piano))[:20]:
            x = m.groupdict()
            d, mm = int(x.get("n") or 0), _MESI.get(x.get("m") or "", 0) or int(x.get("mm") or 0)
            if not libero(m) or d > 31 or mm > 12 or x.get("n") and not d:
                continue
            presi.append(m.span())
            fuori.append({"g": _SETTE.get(x.get("g") or ""), "d": d, "m": mm, "a": int(x.get("a") or 0), "da": m.start(), "fino": m.end(), "debole": debole})
    return sorted(fuori, key=lambda r: (r["da"], r["d"]))[:20]


def _che_parte(piano: str, rifs: list[dict], i: int) -> str:
    """«sabato 9 il pomeriggio ho una cena»: pomeriggio, quella accanto al giorno."""
    r = rifs[i]
    dopo = min([x["da"] for x in rifs if x["da"] >= r["fino"]], default=len(piano))
    coda = re.match(r"[ ,]{0,2}(?:(?:di|il|la|nel|in|al|alla|the|turno|nella|del|a|on|shift) ){0,3}([a-z]{3,12})", piano[r["fino"]:min(dopo, r["fino"] + 34)])
    if coda and (p := _parte(coda[1])):
        return p
    testa = re.search(r"([a-z]{3,12}) (?:(?:di|del|dell'|of|on|the) ?){0,2}\Z", piano[max(0, r["da"] - 26):r["da"]])
    if testa and (p := _parte(testa[1])):
        return p
    return _parte(piano) if len({(x["g"], x["d"], x["m"]) for x in rifs}) == 1 else ""


# ------------------------------------------------------------------ i nomi

def _senza_titolo(nome: str) -> str:
    return _TITOLI.sub("", " ".join(liscio(nome).split()), count=1)


def _nomi_in(casella) -> list[str]:
    return list(_nomi_di(str(casella or "")[:160]))


@functools.lru_cache(maxsize=4096)
def _nomi_di(casella: str) -> tuple[str, ...]:
    """«Ada Serra, Ivo (fino alle 12)» → i nomi; «Riposo», «9-13», «M» → niente."""
    t = re.sub(r"\([^()]{0,60}\)", " ", casella)
    fuori = []
    for p in re.split(r"\s{0,3}[,;/+&\n]\s{0,3}|\s(?:e|ed|and)\s", t):
        p = " ".join(p.split()).strip(" .*-")
        if 2 < len(p) <= 40 and _NOME.fullmatch(p) and not any(c.isdigit() for c in p) and all(q[0].isupper() or q.lower() in _IN_MEZZO for q in p.split()) and not set(re.findall(r"[a-z]+", liscio(p))) & _NON_NOMI:
            fuori.append(p)
    return tuple(fuori)


class _Gente:
    """Chi c'e' nel foglio. Un nome detto e' di qualcuno solo se le parole sono quelle, intere."""

    def __init__(self):
        self.nomi: dict[str, str] = {}
        self.parole: dict[str, set[str]] = {}
        self.a_sigle: set[str] = set()   # chi ha una riga sua, con una sigla per giorno: se manca, quella casella e' vuota

    def metti(self, nome: str) -> str:
        k = _senza_titolo(nome)
        if k not in self.nomi:
            self.nomi[k] = nome
            for p in re.findall(r"[^\W\d_]{2,}", k):
                self.parole.setdefault(p, set()).add(k)
        return k

    def chi(self, detto: str) -> set[str]:
        k = _senza_titolo(detto).strip(" .")
        if k in self.nomi:
            return {k}
        parole = re.findall(r"[^\W\d_]{2,}", k)
        iniziali = re.findall(r"(?<![^\W_])([^\W\d_])(?![^\W_])", _senza_titolo(detto))
        if not parole:
            return set()
        fuori = set.intersection(*(self.parole.get(p, set()) for p in parole))
        for i in iniziali:
            fuori = {x for x in fuori if any(q[0] == i for q in re.findall(r"[^\W\d_]{2,}", x) if q not in parole)}
        return fuori


def _nominati(gente: _Gente, testo: str, io: set[str]) -> tuple[list[tuple[set[str], str]], list[str]]:
    """(le persone nominate nel messaggio, oltre a chi scrive; i nomi che nel foglio non ci sono)."""
    testo = unicodedata.normalize("NFC", testo)[:1500]
    parole = list(re.finditer(r"[^\W\d_]+\.?", testo))[:250]
    fuori, i = [], 0
    while i < len(parole):
        preso = 0
        for quante in (3, 2, 1):
            gruppo = parole[i:i + quante]
            if len(gruppo) < quante or any(b.start() - a.end() > 1 for a, b in zip(gruppo, gruppo[1:])):
                continue
            detto = testo[gruppo[0].start():gruppo[-1].end()]
            sola = liscio(gruppo[0][0]).strip(".")
            if len(sola) < 2 or not (chi := gente.chi(detto if quante > 1 else sola)):
                continue
            if quante > 1 and not all(len(re.sub(r"\W", "", p[0])) == 1 or liscio(p[0]).strip(".") in gente.parole for p in gruppo):
                continue
            grande = gruppo[0][0][0].isupper()
            if quante == 1:
                inizio = not testo[:gruppo[0].start()].strip(" «\"'(") or testo[:gruppo[0].start()].rstrip(" «\"'(")[-1:] in ".!?\n"
                prima = liscio(parole[i - 1][0]).strip(".") if i else ""
                if sola in _ANCHE_PAROLE and (not grande or inizio) or not grande and prima not in _PRIMA_DI_UN_NOME:
                    continue
            elif not grande:
                continue
            if chi - io or quante > 1:
                resta = chi - io
                if resta and resta not in [x for x, _d in fuori]:
                    fuori.append((resta, detto.strip(" .")))
            preso = quante
            break
        i += preso or 1
    altri = [m[1] for m in _CHI_VIENE.finditer(testo) if not gente.chi(m[1]) and liscio(m[1]) not in _SETTE and liscio(m[1]) not in _MESI]
    return fuori[:4], list(dict.fromkeys(altri))[:3]


# ------------------------------------------------------------------ le griglie

def _vuota(c) -> bool:
    return liscio(str(c if c is not None else "")).strip() in ("", "(vuota)", "-", "—", "–", "/", "nan", "none")


def _contesto(t: str) -> tuple[int, int]:
    """Mese e anno del titolo, se ce n'e' uno solo: «Turni gennaio 2027»."""
    piano = liscio(t)
    mesi = {_MESI[x] for x in re.findall(rf"\b(?:{_alt(k for k in _MESI if len(k) > 4 or k in ('may', 'june', 'july'))})\b", piano)}
    anni = {int(x) for x in re.findall(r"\b20[2-4]\d\b", piano)}
    return next(iter(mesi)) if len(mesi) == 1 else 0, next(iter(anni)) if len(anni) == 1 else 0


def _blocchi(testo: str) -> list[tuple[str, list[list[str]]]]:
    """(il nome del foglio, le righe divise in caselle)."""
    pezzi = re.split(r"(?m)^\[Foglio: ([^\]\n]{1,80})\][ \t]*$", testo[:_LUNGO])
    coppie = [("", pezzi[0]), *zip(pezzi[1::2], pezzi[2::2])]
    fuori = []
    for nome, corpo in coppie[:30]:
        righe = []
        for r in corpo.split("\n")[:_RIGHE + 1]:
            celle = [c.strip() for c in r.strip()[:4000].split("|")] if "|" in r else [r.strip()[:300]]
            if len(celle) > 3 and not celle[0] and not celle[-1]:
                celle = celle[1:-1]
            if any(celle) and not set("".join(celle)) <= set("-: "):
                righe.append(celle)
        if righe and len(righe) <= _RIGHE:
            fuori.append((nome.strip(), righe))
    return fuori


def _riga_di_giorni(celle: list[str], mese: int, anno: int) -> tuple[int, list[dict]] | None:
    """La riga coi giorni in cima: (quante caselle prima, i giorni)."""
    if len(celle) < 2 or len(celle) > 60:
        return None
    gg = [_giorno(c, mese, anno) for c in celle]
    da = next((i for i, g in enumerate(gg) if g), None)
    if da is None:
        numeri = [int(c) if re.fullmatch(r"\d{1,2}", c) else 0 for c in celle]
        da = next((i for i, n in enumerate(numeri) if n), len(celle))
        fila = [n for n in numeri[da:] if n]
        if len(fila) < 5 or da > 3 or any(b != a + 1 and b != 1 for a, b in zip(fila, fila[1:])) or max(fila) > 31:
            return None
        return da, [_completo({"g": None, "d": n, "m": mese, "a": anno, "parte": ""}) if n else {} for n in numeri[da:]]
    buoni = sum(bool(g) for g in gg[da:])
    return (da, gg[da:]) if da <= 3 and buoni >= 2 and buoni * 4 >= 3 * (len(celle) - da) else None


def _lettere(stato: dict, doc: str, foglio: str) -> int:
    """La tabella comincia dalla colonna A? L'ha detto il PC guardando il foglio. 0 = A, -1 = non si sa."""
    file = re.split(r"[\\/]", doc)[-1].lower()
    adesso = [{"role": "tool", "content": stato["com_e_fatto"]}] if stato.get("com_e_fatto") else []   # l'ha appena guardato l'app, e l'AI non l'ha ancora visto
    for m in adesso + list(reversed(stato.get("messages") or [])):
        t = str(per_intero.di(m.get("content")) or "")[:60_000] if m.get("role") == "tool" else ""
        if file and file in t.lower() and (k := re.search(rf"Foglio «{re.escape(foglio)}»: (?:senza i nomi in cima, colonne|nomi delle colonne alla riga \d+:) ([A-Z]{{1,2}})\b", t)):
            return ord(k[1]) - 65 if len(k[1]) == 1 else -1
    return -1


def _dov_e(colonna: int, da: int) -> str:
    return f"colonna {chr(65 + da + colonna)}" if 0 <= da and da + colonna < 26 else f"la {colonna + 1}a colonna"


def _coi_buchi(nomi: list[str], giorno: dict) -> dict:
    """Una riga con delle caselle vuote che nel testo non si vedono: «Ada | Zoe | Teo» sotto a quattro colonne."""
    return {"giorno": giorno, "momento": "", "ruolo": "", "dove": "", "nomi": nomi, "sigla": "", "buchi": True}


def _per_riga(righe: list[list[str]], mese: int, anno: int, da: int) -> list[dict]:
    """Un giorno per riga, e nelle colonne chi c'e': le caselle [{giorno, momento, ruolo, dove, nomi}]."""
    col = None
    for c in (0, 1):
        quanti = [k for k, r in enumerate(righe) if c < len(r) and _giorno(r[c], mese, anno)]
        if len(quanti) >= 2:
            col, prima = c, quanti[0]
            break
    if col is None:   # «Giorno | …» e sotto 4, 5, 6
        for k, r in enumerate(righe[:12]):
            if r and len(r) > 1 and _TITOLO_GIORNO.fullmatch(liscio(r[0])) and mese and sum(bool(re.fullmatch(r"\d{1,2}", x[0])) for x in righe[k + 1:k + 6]) >= 2:
                col, prima = 0, k + 1
                break
    if col is None:
        return []
    corpo = righe[prima:]
    larga = max(len(r) for r in (*corpo, *righe[max(0, prima - 2):prima]))
    testa, sopra = [], []
    for k in range(prima - 1, max(-1, prima - 4), -1):
        r = righe[k]
        if len(r) > 1 and len(r) in (larga, larga - 1, larga - 1 - col) and not any(re.fullmatch(r"[\d.,/ ]+", c) for c in r):
            testa = ["", *r] if len(r) == larga - 1 and not _TITOLO_GIORNO.fullmatch(liscio(r[0])) else r
            sopra = righe[k - 1] if k and 1 < len(righe[k - 1]) < len(r) else []
            break
    testa = testa + [""] * (larga - len(testa))
    if any(_SOLDI.search(liscio(t)) for t in testa):
        return []
    n, colonne = len(sopra), larga - col - 1
    if sopra and colonne % n == 0 and (passo := colonne // n) > 1 and all(liscio(testa[col + 1 + k]) == liscio(testa[col + 1 + k % passo]) for k in range(colonne)):
        titoli = [sopra[k // passo] for k in range(colonne)]
    else:
        titoli = [""] * colonne
    di_nomi, di_slot = [], []
    for c in range(col + 1, larga):
        piene = [r[c] for r in corpo if c < len(r) and not _vuota(r[c])]
        t = liscio(testa[c])
        if not piene or _TITOLO_NO.search(t):
            continue
        if _TITOLO_SLOT.search(t) and not any(_parte(liscio(x)) for x in (testa[c],)) or sum(bool(_parte(liscio(x)) or _ORARIO.fullmatch(liscio(x))) for x in piene) * 2 > len(piene):
            di_slot.append(c)
        elif sum(bool(_nomi_in(x)) for x in piene) * 5 >= len(piene) * 3:
            di_nomi.append(c)
    fuori, giorno, slot = [], {}, ""
    for r in corpo:
        nuovo = _giorno(r[col], mese, anno) if col < len(r) else {}
        if not nuovo and col < len(r) and re.fullmatch(r"\d{1,2}", r[col]) and mese:
            nuovo = _completo({"g": None, "d": int(r[col]), "m": mese, "a": anno, "parte": ""})
        if nuovo:
            giorno = nuovo
        elif len(r) < 2 or not _vuota(r[col]):
            giorno = {}
        if not giorno or len(r) < larga:   # le caselle vuote nel testo sono sparite: chi c'e' si legge, in che colonna no
            if nomi := [n for x in r if len(r) > 1 and not _giorno(x) for n in _nomi_in(x)]:
                fuori.append(_coi_buchi(nomi, giorno))
            continue
        slot = ", ".join(r[c] for c in di_slot if c < len(r) and not _vuota(r[c]))
        for c in di_nomi:
            momento = titoli[c - col - 1] or slot or (testa[c] if _parte(liscio(testa[c])) else "")
            fuori.append({"giorno": giorno, "momento": momento or giorno.get("parte", ""), "ruolo": testa[c] if testa[c] != momento else "", "dove": _dov_e(c, da), "nomi": _nomi_in(r[c]), "sigla": ""})
    return fuori


def _per_colonna(righe: list[list[str]], mese: int, anno: int) -> list[dict]:
    """I giorni in cima. Nelle caselle i nomi, e a sinistra il turno; oppure a sinistra i nomi, e nelle caselle la sigla del turno."""
    fuori, k = [], 0
    while k < len(righe):
        if not (testa := _riga_di_giorni(righe[k], mese, anno)):
            k += 1
            continue
        prima, giorni = testa
        nomi_testa = righe[k][prima:]
        fine = next((j for j in range(k + 1, len(righe)) if _riga_di_giorni(righe[j], mese, anno)), len(righe))
        corpo = righe[k + 1:fine]
        k = fine
        if not corpo:
            continue
        sposta = 1 if not prima and max(len(r) for r in corpo) > len(giorni) else 0
        if not prima and not sposta and any("00:00" in t for t in nomi_testa):   # «Ada | M | M» sotto a tre date: manca un buco, e «Ada» sembra il primo giorno
            continue
        sezione, etichetta, voci = "", "", []
        for r in corpo:
            if not _vuota(r[0]) and all(map(_vuota, r[1:])):   # «MATTINA», e sotto i suoi
                sezione = r[0][:60]
                continue
            sinistra = [c for c in r[:prima + sposta] if not _vuota(c)]
            if prima + sposta and _vuota(r[0]) and etichetta:
                sinistra = [etichetta, *sinistra]
            elif sinistra:
                etichetta = sinistra[0]
            if sinistra and re.match(r"(?:tot|somma|present|legenda|not[ae]\b)", liscio(sinistra[0])):
                continue
            posti = []
            for c in r[prima + sposta:]:
                nome, due, v = c.partition(": ")
                posti.append((nomi_testa.index(nome), v) if due and nome in nomi_testa else (len(posti), c))
            if len(r) < prima + sposta + len(giorni) and not any(": " in c and c.partition(": ")[0] in nomi_testa for c in r[prima + sposta:]):
                if nomi := [n for x in r for n in _nomi_in(x)]:
                    fuori.append(_coi_buchi(nomi, {}))
                continue
            voci.append((sinistra, sezione, [(i, v) for i, v in posti if i < len(giorni) and giorni[i] and not _vuota(v)]))
        caselle = [v for _s, _z, pp in voci for _i, v in pp]
        coi_nomi = sum(bool(_nomi_in(v)) and len(v) > 2 for v in caselle)
        persone = [s[0] for s, _z, _pp in voci if s]
        if caselle and coi_nomi * 5 >= len(caselle) * 3:
            for s, z, pp in voci:
                riga = ", ".join(s)
                momento = next((x for x in (*s, z) if _parte(liscio(x)) or _ORARIO.fullmatch(liscio(x))), "")
                for i, v in pp:
                    fuori.append({"giorno": giorni[i], "momento": momento or giorni[i].get("parte", ""), "ruolo": ", ".join(x for x in (z, *s) if x and x != momento), "dove": f"riga «{riga}»" if riga else "", "nomi": _nomi_in(v), "sigla": ""})
        elif caselle and len(persone) >= 2 and sum(bool(_nomi_in(x)) for x in persone) * 5 >= len(persone) * 4 and not any(re.search(r"[€$£]|\d[.,]\d\d\b", v) for v in caselle):
            for s, _z, pp in voci:
                for i, v in pp:
                    if s and (chi := _nomi_in(s[0])):
                        fuori.append({"giorno": giorni[i], "momento": "", "ruolo": "", "dove": "", "nomi": chi[:1], "sigla": v[:40]})
    return fuori


def griglie(testo, stato: dict | None = None, doc: str = "") -> list[dict]:
    """[{"foglio", "caselle"}]: i fogli dove si legge chi c'e' giorno per giorno."""
    fuori = []
    for nome, righe in _blocchi(str(testo or "")):
        if sum(len(r) > 1 for r in righe) < 3:
            continue
        mese, anno = _contesto(" ".join([nome, *(r[0] for r in righe[:4] if len(r) == 1), "" if nome else doc]))
        caselle = _per_riga(righe, mese, anno, _lettere(stato or {}, doc, nome)) or _per_colonna(righe, mese, anno)
        sicure = [c for c in caselle if not c.get("buchi")]
        volte = collections.Counter(_senza_titolo(n) for c in caselle for n in c["nomi"])
        if sum(bool(c["nomi"]) for c in sicure) < 3 or len({_bello(c["giorno"]) for c in sicure}) < 2:
            continue
        if max(volte.values()) > 1 or _E_DI_TURNI.search(liscio(f"{nome} {doc} {' '.join(x for r in righe[:4] for x in r)}")):   # «Bollo», «Dentista Ada»: ognuno una volta sola, non sono persone di turno
            fuori.append({"foglio": nome, "caselle": caselle})
    return fuori


def _si_e_no(testo: str, gente: _Gente) -> dict[str, dict[str, str]]:
    """{«Può guidare»: {la persona: «no»}}, dai fogli con una riga per persona."""
    fuori: dict[str, dict[str, str]] = {}
    for _nome, righe in _blocchi(testo):
        k = next((i for i, r in enumerate(righe[:8]) if len(r) > 1 and not any(_vuota(c) or re.search(r"\d", c) for c in r) and not any(gente.chi(c) for c in r)), None)
        if k is None or len(righe) < k + 3:
            continue
        testa, corpo = righe[k], [r for r in righe[k + 1:] if len(r) > 1]
        chi = next((c for c in range(min(3, len(testa))) if sum(bool(_nomi_in(r[c])) for r in corpo if c < len(r)) * 5 >= len(corpo) * 4), None)
        for c in range(len(testa)) if chi is not None and len(corpo) >= 2 else ():
            dette = [(r[chi], r[c]) for r in corpo if chi < len(r) and c < len(r) and not _vuota(r[c])]
            if c != chi and len(dette) >= 2 and all(liscio(v).strip(" .!") in _SI or liscio(v).strip(" .!") in _NO for _n, v in dette):
                for n, v in dette:
                    if len(k_ := gente.chi(n)) == 1 or _nomi_in(n) and (k_ := {gente.metti(n)}):
                        fuori.setdefault(testa[c][:60], {})[next(iter(k_))] = v
    return fuori


def _del_ruolo(titolo: str, ruolo: str) -> bool:
    """«Può guidare» parla di «Alla guida»: una parola che comincia uguale."""
    a, b = ([p for p in re.findall(r"[a-z]{4,}", liscio(x)) if p not in ("puo'", "alla", "alle", "della", "turno", "fare", "with", "from")] for x in (titolo, ruolo))
    for x in a:
        for y in b:
            n = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
            if n >= max(4, min(len(x), len(y)) - 2):
                return True
    return False


# ------------------------------------------------------------------ i messaggi

def _messaggi(testo: str, gente: _Gente) -> list[tuple[str, str]]:
    """[(chi scrive, che cosa)]: «Dina: …», l'esportazione di una chat, il nome da solo su una riga e sotto il messaggio, «Da: Dina»."""
    fuori: list[list[str]] = []
    aperto = ""   # il nome da solo sulla sua riga
    righe = testo[:_LUNGO].split("\n")
    for riga in righe if len(righe) <= 4000 else ():   # una chat di mesi: meglio niente che l'elenco dei primi
        if " | " in riga:
            celle = [c.strip() for c in riga.strip().strip("|").split(" | ")]
            lunga = max(celle, key=len)
            if 2 <= len(celle) <= 5 and len(lunga) >= 14 and " " in lunga and (chi := next((c for c in celle if c != lunga and len(gente.chi(c)) == 1 and _nomi_in(c)), "")) and riferimenti(liscio(lunga[:600])):
                fuori.append([chi, lunga])
            aperto = ""
            continue
        corta = riga.strip()
        if not corta:
            aperto = aperto if aperto and (not fuori or fuori[-1][0] != aperto or not fuori[-1][1]) else ""
            fuori.append(["", ""])
            continue
        m = _MITTENTE.match(riga[:1700])
        if m and m["segno"] == ":" and _DA.match(liscio(m["chi"])) and m["testo"] and len(gente.chi(m["testo"][:60])) == 1:
            aperto = m["testo"][:60].strip()
            continue
        if m and m["segno"] == ":" and _ALTRA_VOCE.match(liscio(m["chi"])):
            continue
        if m and m["testo"] and (gente.chi(m["chi"]) if m["segno"] != ":" else gente.chi(m["chi"]) or _nomi_in(m["chi"])):
            fuori.append([m["chi"].strip(), m["testo"].strip()])
            aperto = ""
            continue
        if len(corta) <= 40 and _nomi_in(corta) == [corta.strip(" .*-")] and len(gente.chi(corta)) == 1:
            aperto = corta
            continue
        if aperto:
            fuori.append([aperto, corta])
            aperto = ""
        elif fuori and fuori[-1][0] and len(fuori[-1][1]) < 1400:   # va a capo nello stesso messaggio
            fuori[-1][1] += " " + corta
    return [(a, b) for a, b in fuori if a and b]


def _sta(caselle: list[dict], chi: str) -> list[dict]:
    return [c for c in caselle if chi in c["chi"]]


def _detta(c: dict) -> str:
    """«Mattina (7-14), Alla guida (colonna B)»."""
    foglio = f", foglio «{c['foglio']}»" if c.get("foglio") else ""
    if c.get("buchi"):
        return "quella riga, che però ha delle caselle vuote: la colonna guardala nel foglio" + foglio
    if c["sigla"]:
        return f"«{c['sigla']}»" + foglio
    nome = ", ".join(x for x in (c["momento"], c["ruolo"]) if x)
    return (nome + (f" ({c['dove']})" if c["dove"] and c["dove"] != f"riga «{nome}»" else "") if nome else c["dove"])[:140] + foglio


def _insieme(caselle: list[dict]) -> str:
    return ("ha " if caselle[0]["sigla"] else "è in ") + " e ".join(_detta(c) for c in caselle[:4])


def _nel_momento(c: dict, parte: str) -> bool:
    return not parte or bool(c.get("buchi")) or parte == c["parte"]


def _a_giorni(tutte: list[dict]) -> dict[str, tuple[dict, list[dict]]]:
    """{«mercoledì 06/01/2027»: (il giorno, le sue caselle)}. Con «» quelle che non si sa di che giorno sono."""
    fuori: dict[str, tuple[dict, list[dict]]] = {}
    for c in tutte:
        fuori.setdefault(_bello(c["giorno"]), (c["giorno"], []))[1].append(c)
    return fuori


def _un_giorno(rif: dict, per_giorno: dict, lui: str, altri: list[tuple[set[str], str]], gente: _Gente, sino: dict, parte: str, scambio: bool) -> tuple[list[str], list[dict], tuple[list[dict], str]]:
    """(che cosa si legge nel foglio per quel giorno, i giorni trovati, (gli stessi giorni anche quando non tornano, perche' non tornano))."""
    tutti = [g for k, (g, _c) in per_giorno.items() if k]
    giorni = [g for g in tutti if _stesso(rif, g)]
    ignoto = lambda k: bool(_sta(per_giorno.get("", ({}, []))[1], k))  # noqa: E731
    righe = []
    storto = False
    if not giorni and rif.get("g") is not None and rif.get("d"):   # «venerdì 14», e il 14 e' giovedi'
        col_numero = [g for g in tutti if _stesso({**rif, "g": None}, g) and g.get("g") is not None]
        vicini = {abs(g["d"] - rif["d"]): g for g in tutti if g.get("d") and g.get("g") == rif["g"] and abs(g["d"] - rif["d"]) <= 6 and (not rif.get("m") or g.get("m") == rif["m"])}
        if not col_numero:
            return [f"«{_bello(rif)}»: nel foglio non c'è"], [], ([], "")
        g = col_numero[0]
        storto = True
        giorni = [g, *([vicini[min(vicini)]] if vicini else [])]
        righe.append(f"NON TORNA: il {g['d']} è {_NOMI_GIORNI[g['g']]}, non {_NOMI_GIORNI[rif['g']]}" + (f"; {_NOMI_GIORNI[rif['g']]} è il {giorni[1]['d']}" if vicini else "") + ". Dal messaggio non si sa quale dei due giorni intende")
    elif not giorni:
        return ([] if rif.get("debole") else [f"{_bello(rif)}: nel foglio non c'è"]), [], ([], "")
    elif len(giorni) > 1:
        righe.append(f"«{_bello(rif)}» nel foglio c'è {len(giorni)} volte: {', '.join(map(_bello, giorni[:6]))}. Dal messaggio non si sa quale")
        if len(giorni) > 3:
            return righe, giorni, ([], "")
    chi = gente.nomi[lui]
    for g in giorni:
        oggi = per_giorno[_bello(g)][1]
        vale = parte if any(_nel_momento(c, parte) for c in oggi) else ""   # una parte del giorno che nel foglio non c'e' non si guarda
        sue = _sta(oggi, lui)
        qui = [c for c in sue if _nel_momento(c, vale)]
        pezzi = [f"{_bello(g)}{', ' + vale if vale else ''}: " + (f"{chi} {_insieme(qui)}" + (f", e anche {_insieme([c for c in sue if c not in qui]).removeprefix('è ')}" if len(sue) > len(qui) else "") if qui else
                 f"{chi} di {vale} non c'è, {_insieme(sue)}" if sue else f"{chi} {_BUCHI}" if ignoto(lui) else f"{chi} quel giorno ha la casella vuota" if lui in gente.a_sigle else f"{chi} nel foglio quel giorno non c'è")]
        for a, _detto in altri:
            if len(a) > 1:
                continue
            k = next(iter(a))
            loro = _sta(oggi, k)
            stessi = [c for c in loro if any(c is not q and c["momento"] and liscio(c["momento"]) == liscio(q["momento"]) for q in qui)]
            pezzi.append(f"{gente.nomi[k]} " + (f"quel giorno {_insieme(loro)}" + (", nello STESSO momento" if stessi and not scambio else "") if loro else _BUCHI if ignoto(k) else "quel giorno ha la casella vuota" if k in gente.a_sigle else "quel giorno non è in nessuna casella"))
            for titolo, valori in sino.items():
                if any(c.get("buchi") or _del_ruolo(titolo, c["ruolo"] or c["momento"]) for c in qui):
                    pezzi.append(f"{gente.nomi[k]}, «{titolo}»: {valori[k] if k in valori else 'non è in quel foglio'}")
                if scambio and any(_del_ruolo(titolo, c["ruolo"] or c["momento"]) for c in loro if _nel_momento(c, vale)):
                    pezzi.append(f"{chi}, «{titolo}»: {valori[lui] if lui in valori else 'non è in quel foglio'}")
        righe.append("; ".join(pezzi))
    dubbio = righe[0][0].lower() + righe[0][1:] if storto else "nel foglio quel giorno c'è più volte" if len(giorni) > 1 else ""
    return righe, [] if storto else giorni, (giorni, dubbio.replace("nON TORNA", "non torna"))


def _racconta(messaggi: list[tuple[str, str]], per_giorno: dict, gente: _Gente, sino: dict, cambi: list | None = None) -> str:
    voci, sicuri, troppi = [], 0, 0
    conosciuti = sum(bool(gente.chi(n)) for n, _t in messaggi)
    if not conosciuti or conosciuti * 2 < len(messaggi):   # «Orario: sabato 9 alle 10»: non sono messaggi di queste persone
        return ""
    for nome, testo in messaggi:
        piano = liscio(unicodedata.normalize("NFC", testo))[:1500]
        rifs, ritira = riferimenti(piano), bool(_RITIRA.search(piano))
        if len(messaggi) > 30 and not rifs and not ritira and not _FORSE_RITIRA.search(piano):   # in una chat lunga, solo quelli che parlano di un giorno
            continue
        if len(voci) >= _DETTI_MAX:
            troppi += 1
            continue
        io = gente.chi(nome)
        voci.append({"nome": nome, "testo": testo, "piano": piano, "rifs": rifs, "io": io, "cambia": bool(_PARLA_DI_CAMBI.search(piano)), "ritira": ritira, "righe": [], "giorni": set()})
    for v in voci:
        if len(v["io"]) != 1:
            if v["rifs"]:
                v["righe"].append(f"«{v['nome']}» " + (f"può essere {' o '.join(sorted(gente.nomi[k] for k in v['io'])[:4])}: dal messaggio non si sa" if v["io"] else "nel foglio non c'è"))
            continue
        lui = next(iter(v["io"]))
        altri, ignoti = _nominati(gente, v["testo"], v["io"])
        v["ritira"] = v["ritira"] or not altri and not ignoti and bool(_FORSE_RITIRA.search(v["piano"]))
        scambio = bool(_SCAMBIO.search(v["piano"]))
        v["altri"], v["ignoti"], v["scambio"] = altri, ignoti, scambio
        for i, rif in enumerate(v["rifs"][:8]):
            parte = _che_parte(v["piano"], v["rifs"], i)
            righe, giorni, (suoi, dubbio) = _un_giorno(rif, per_giorno, lui, altri, gente, sino, parte, scambio)
            v.setdefault("posti", []).append((suoi, dubbio, parte))
            v["righe"] += [r for r in righe if r not in v["righe"]]
            v["giorni"] |= {_bello(g) for g in giorni}
        if v["righe"]:
            v["righe"] += [f"«{detto}» può essere {' o '.join(sorted(gente.nomi[k] for k in a)[:4])}: dal messaggio non si sa" for a, detto in altri if len(a) > 1]
            v["righe"] += [f"«{x}» nel foglio non c'è" for x in ignoti]
            if scambio and len(v["giorni"]) > 1:
                v["righe"].append("è uno scambio: le caselle da cambiare sono una per ognuno di quei giorni")
        sicuri += bool(v["giorni"] and v["cambia"])
    if not sicuri:
        return ""
    for j, v in enumerate(voci):   # «per mercoledì 6 tutto risolto, vengo io»
        if len(v["io"]) != 1 or not v["ritira"]:
            continue
        prima = [x for x in voci[:j] if x["io"] == v["io"] and x["giorni"] and not x.get("ritirato") and (x["giorni"] & v["giorni"] if v["giorni"] else True)]
        if prima and (v["giorni"] or len(prima) == 1 and not v["rifs"]):
            prima[-1]["ritirato"] = v["testo"]
            v["righe"] = [f"riguarda il suo messaggio di prima, «{prima[-1]['testo'][:60]}»: ci ha ripensato"]
    if cambi is not None and not troppi:
        cambi += [x for v in voci for x in cambi_pronti.esiti(v, per_giorno, gente, sino, _bello, _nel_momento, _del_ruolo)]
    fuori, lungo, restano = [], 0, troppi
    for v in voci:
        if v.get("ritirato"):
            v["righe"].append(f"RITIRATO dopo dalla stessa persona: «{v['ritirato'][:120]}»")
        if not v["righe"] and len(messaggi) > 30:
            continue
        una = f"- {v['nome']}: «{v['testo'][:130]}{'…' if len(v['testo']) > 130 else ''}»" + "".join(f"\n  · {r}." for r in v["righe"][:10]) + ("" if v["righe"] else " — qui non ho riconosciuto un giorno del foglio.")
        if restano > troppi or lungo + len(una) > _CARATTERI:
            restano += 1
            continue
        fuori.append(una)
        lungo += len(una) + 1
    if restano:
        fuori.append(f"(Ce ne sono altri {restano} con un giorno, dopo questi: non sono in questo elenco, guardali tu uno per uno.)")
    return "\n".join(fuori)


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Chi sta dove, messaggio per messaggio. Il foglio e i messaggi di solito li legge in due volte: quello di prima si tiene a mente."""
    if not _LO_CHIEDE.search(liscio(str(chiesto or "")[:6000])):
        return ""
    mente = stato.setdefault("chi_e_dove", {"testi": {}, "griglie": {}, "detti": set()})
    for d, t in (testi or {}).items():
        if isinstance(t, str) and t.strip() and len(t) <= _LUNGO and (d in mente["testi"] or len(mente["testi"]) < 12):
            mente["testi"].setdefault(d, t)   # com'era la prima volta: dopo i cambi, chi c'era prima non si legge piu'
            if d not in mente["griglie"]:
                mente["griglie"][d] = griglie(t, stato, d) if " | " in t else []
    fogli = [(d, g) for d, gg in mente["griglie"].items() for g in gg]
    if not fogli or sum(len(g["caselle"]) for _d, g in fogli) > _CASELLE_MAX:
        return ""
    gente = _Gente()
    file = lambda d: re.split(r"[\\/]", d)[-1][:60]  # noqa: E731
    tutte = [{**c, "foglio": "" if len(fogli) < 2 else g["foglio"] if len({d for d, _g in fogli}) < 2 else f"{g['foglio']}» di «{file(d)}" if g["foglio"] else file(d), "doc": d, "nome_foglio": g["foglio"]} for d, g in fogli for c in g["caselle"]]
    for c in tutte:
        c["chi"], c["parte"] = {gente.metti(n) for n in c["nomi"]}, _parte(liscio(f"{c['momento']} {c['ruolo']} {c['sigla']}"))
        gente.a_sigle |= c["chi"] if c["sigla"] else set()
    sino = {}
    for t in mente["testi"].values():
        if " | " in t:
            sino.update({k: v for k, v in _si_e_no(t, gente).items() if k not in sino})
    per_giorno, fuori, cambi = _a_giorni(tutte), [], []
    for dove, t in (*mente["testi"].items(), ("", str(chiesto or ""))):
        if dove in mente["detti"] or not (mm := _messaggi(t, gente)) or not (detto := _racconta(mm, per_giorno, gente, sino, cambi)):
            continue
        mente["detti"].add(dove)
        fuori.append(detto)
    if not fuori:
        return ""
    if cambi and not stato.get("cambi"):
        stato["cambi"] = cambi[:60]
    return ("\n\nCHI È DOVE, letto da Jack nel foglio messaggio per messaggio, com'era quando l'ha letto. Le caselle sono queste, non ricavarle a occhio; quali cambi fare lo dicono le regole dell'utente:\n" + "\n".join(fuori) + "\n")


# ------------------------------------------------------------------ «resta com'era»

_RESTA = re.compile(r"\b(?:(?:resta|rimane|restano|rimangono|e' rimast[oa]|sono rimast[ei]|lasciat[oaie]|lascio|lasciamo|ho lasciato) (?:il turno |tutto |quel turno )?(?:com'e(?:'|ra(?:no)?)?|come (?:era|prima|sta)|cosi(?: com'era)?|uguale|invariat[oaie])|invariat[oaie]|non (?:l'ho |ho |e' stato )?(?:toccat[oaie]|cambiat[oaie]|modificat[oaie])(?: niente)?|"
                    r"nessun (?:cambio|cambiamento)|unchanged|left (?:it )?as (?:is|it was)|stays? (?:the same|as (?:is|it was))|not changed|no change)\b")
_IL_RESTO = re.compile(r"\b(?:(?:tutto )?il resto|gli altri|le altre|tutti gli altri|everything else|the rest|the other\w*)\b")
_COM_ERA = re.compile(r"(?m)^\s{0,4}- riga (\d{1,7}), com'era: ([^\n]{1,900})\n\s{1,6}adesso: ([^\n]{1,900})$")
_RIEMPITA = re.compile(r"(?m)^\s{0,4}- riga (\d{1,7}), ([^\n:«»]{1,80}): da «([^\n«»]{1,120})» a «([^\n«»]{0,120})»")
_IN_CHE_FOGLIO = re.compile(r" in ([^\n]{1,300}?), foglio «([^»\n]{1,80})»")


def _caselle_di(riga: str) -> dict[str, str]:
    return {k: v for p in riga.split(" | ") if ": " in p for k, v in (p.split(": ", 1),)}


def cambiate(stato: dict) -> list[dict]:
    """Le caselle cambiate in questa richiesta, e rimaste cambiate: [{file, foglio, riga, colonna, era, adesso, giorno}]."""
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "")[:60_000] for m in stato.get("messages") or [] if m.get("role") == "tool"}
    passi: list[list[tuple]] = []
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            nome, e = str(f.get("name") or ""), esiti.get(c.get("id"), "")
            if nome not in ("pc_foglio", "pc_file_cambia", "pc_annulla") or not e:
                continue
            try:
                a = json.loads(f.get("arguments") or "{}")
            except (ValueError, TypeError, RecursionError):
                continue
            a = a if isinstance(a, dict) else {}
            if str(a.get("azione") or a.get("che") or "") == "annulla" or nome == "pc_annulla":
                if not re.match(r"\s{0,9}(?:\S{1,30}: )?(?:errore|non )", liscio(e)) and passi:
                    passi.pop()
                continue
            if nome != "pc_foglio" or not (dove := _IN_CHE_FOGLIO.search(e)):
                continue
            passo = []
            for n, prima, dopo in _COM_ERA.findall(e)[:60]:
                p, d = _caselle_di(prima), _caselle_di(dopo)
                suo = next((g for v in p.values() if (g := _giorno(v))), {})
                passo += [(dove[1], dove[2], n, k, p.get(k, ""), d.get(k, ""), _giorno(k) or suo) for k in {**p, **d} if p.get(k, "") != d.get(k, "")]
            for n, k, prima, dopo in _RIEMPITA.findall(e)[:60]:
                sua = next((r for r in a.get("righe") or () if isinstance(r, dict) and liscio(str(r.get(k) or "")) == liscio(dopo)), {}) if isinstance(a.get("righe"), list) else {}
                passo.append((dove[1], dove[2], n, k, prima, dopo, _giorno(k) or next((g for v in sua.values() if (g := _giorno(v))), {})))
            if passo:
                passi.append(passo)
    ora: dict[tuple, dict] = {}
    for passo in passi:
        for file, foglio, n, k, prima, dopo, g in passo:
            c = ora.setdefault((file, foglio, n, k), {"file": file, "foglio": foglio, "riga": n, "colonna": k, "era": prima, "giorno": g})
            c["adesso"], c["giorno"] = dopo, c["giorno"] or g
    return [c for c in ora.values() if c["giorno"] and liscio(c["era"]).strip() != liscio(c["adesso"]).strip()]


def _sua_parte(stato: dict, c: dict) -> str:
    """Di che parte del giorno e' quella casella: lo dice il titolo, o dove stava chi c'era prima."""
    if p := _parte(liscio(c["colonna"])) or c["giorno"].get("parte", ""):
        return p
    chi = _senza_titolo(c["era"])
    trovate = set()
    for gg in ((stato.get("chi_e_dove") or {}).get("griglie") or {}).values():
        for g in gg:
            trovate |= {_parte(liscio(f"{x['momento']} {x['ruolo']}")) for x in g["caselle"] if _stesso(c["giorno"], x["giorno"]) and any(_senza_titolo(n) == chi for n in x["nomi"])}
    return trovate.pop() if len(trovate) == 1 else "?"


def manca(stato: dict, risposta) -> str:
    """«Il 6 gennaio mattina resta com'era», e quella casella l'ha cambiata. Una volta sola."""
    if stato.get("chi_e_dove_detto") or not isinstance(risposta, str) or not _RESTA.search(liscio(risposta[:30_000])) or not (fatte := cambiate(stato)):
        return ""
    gente = _Gente()
    for c in fatte:
        for n in (c["era"], c["adesso"]):
            if _nomi_in(n):
                gente.metti(n)
    for gg in ((stato.get("chi_e_dove") or {}).get("griglie") or {}).values():
        for g in gg:
            for x in g["caselle"]:
                for n in x["nomi"]:
                    gente.metti(n)
    no = []
    for riga in risposta[:30_000].replace("*", "").split("\n")[:400]:
        for frase in re.split(r"(?<=[.!?;])\s{1,3}(?=\S)", riga[:1200]):
            vera = unicodedata.normalize("NFC", frase)
            piano = liscio(vera)
            for m in list(_RESTA.finditer(piano))[:4]:
                inizio = max((x.end() for x in re.finditer(r"[,;(]|→|->|:\s", piano[:m.start()])), default=0)
                pezzo = piano[inizio:m.end()]
                if _IL_RESTO.search(piano[max(0, m.start() - 40):m.start()]):
                    continue
                rifs = riferimenti(pezzo) or riferimenti(piano)
                if len({(r["g"], r["d"], r["m"]) for r in rifs}) != 1:
                    continue
                parte = _parte(pezzo) or _parte(piano)
                if not parte and len([1 for r in _PARTI.values() if r.search(piano)]) > 1:
                    continue
                insieme = lambda t: set().union(*(x for x, _d in _nominati(gente, t, set())[0]))  # noqa: E731
                nel_pezzo, in_tutta = (insieme(vera[inizio:m.end()]), insieme(vera)) if len(vera) == len(piano) else (set(), set())
                for c in fatte:
                    era, adesso = _senza_titolo(c["era"]), _senza_titolo(c["adesso"])
                    if not _stesso(rifs[0], c["giorno"]) or nel_pezzo and not nel_pezzo & {era, adesso} or in_tutta and era not in in_tutta:
                        continue
                    if parte and (sua := _sua_parte(stato, c)) != parte and not (sua == "?" and era in in_tutta):
                        continue
                    if c not in no:
                        no.append(c)
    if not no:
        return ""
    stato["chi_e_dove_detto"] = True
    return ("nella risposta dici che " + "; ".join(f"{_bello(c['giorno'])} resta com'era, e invece in «{c['file']}», foglio «{c['foglio']}», riga {c['riga']}, colonna {c['colonna']}, c'era «{c['era'] or 'niente'}» e adesso hai scritto «{c['adesso'] or 'niente'}»" for c in no[:6])
            + ". Se doveva restare com'era, rimetti adesso con pc_foglio quello che c'era; se il cambio è giusto, correggi la risposta")
