"""«Da consumare entro: durano un anno e mezzo da quando le ho fatte», e nel foglio ogni marmellata ha la sua data (1/1/2027).

Provando Jack con un'AI vera: cinque etichette scritte bene, e due scadenze su cinque sbagliate di un mese, contate a mente. Qui le conta un programma, una per ogni cosa: «18 mesi da», «6 mesi dopo la consegna», «la revisione ogni due anni».
- nota():  le date pronte, sotto al documento appena letto. La durata l'ha detta l'utente, o sta scritta nel documento (anche riga per riga); dove manca l'anno vale quello scritto nel titolo o nel nome del file, se no l'ultima volta che e' passato quel giorno;
- fermo(): nel documento che sta per scrivere, accanto a quella cosa, c'e' un'altra scadenza. Una volta sola;
- manca(): lo stesso nella risposta. Una volta sola.
«Le conserve 12 mesi, le marmellate 18»: a ognuna la sua, se si sa di tutte. Una riga con due date, una cosa con due durate, un nome che torna due volte, una durata che non si sa di chi e': non si dice niente.
Nemmeno quando la data che vuole e' un'altra («la disdetta 30 giorni prima della scadenza», «60 giorni fine mese»), quando nel foglio c'e' gia' l'arrivo (il titolo «Da consumare entro», una data che deve ancora venire), o quando la data e' di
un'altra cosa («sei mesi dopo l'apertura», e nel foglio c'e' quando l'ha comprata). Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import scadenze_contate
from .quale_riga import liscio

_NOMI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_MESI = {n: k for k, m in enumerate(_NOMI, 1) for n in (m, m[:3], *(["sett"] if k == 9 else []))}
_MESE = "|".join(sorted(_MESI, key=len, reverse=True))
_DATA = re.compile(rf"(?<![\w/.,-])(?:(?P<a3>20\d\d)-(?P<m3>\d\d)-(?P<g3>\d\d)|(?P<g>\d{{1,2}})(?:°|º|o)?\s(?P<m>{_MESE})\b\.?(?:\s(?:del\s)?(?P<a>20\d\d)\b)?|(?P<g2>\d{{1,2}})(?P<s>[/.-])(?P<m2>\d{{1,2}})(?:(?P=s)(?P<a2>20\d\d|\d\d))?)(?![\d/-]|[.,]\d)")
_UN_ANNO = re.compile(r"(?<![\d/.,-])(20[0-4]\d)(?![\d/,-]|\.\d)")
_PAROLE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "quindici": 15, "diciotto": 18, "venti": 20, "ventiquattro": 24, "trenta": 30, "trentasei": 36, "quaranta": 40, "sessanta": 60, "novanta": 90}
_N = r"(?:\d{1,3}|" + "|".join(sorted(_PAROLE, key=len, reverse=True)) + ")"
_DURA = rf"(?:(?P<mezzanno>mezz'?\s?anno|mezzo anno)|(?P<n>{_N})\s(?P<u>ann[oi]|mes[ei]|settiman[ae]|giorn[oi])(?:\s(?P<mezzo>e mezz[oa])|\se\s(?P<n2>{_N})\smes[ei])?)"
_DA = re.compile(rf"(?<![\w.,/]){_DURA}\s(?:di tempo\s)?(?:dopo\b|successiv\w\b|(?:a (?:partire|contare|decorrere) )?da(?:l(?:la|lo|le)?\b|ll'|i\b|gli\b| quando\b))(?!\s(?:oggi|ora|adesso|domani|qui))(?P<da>[^.;:!?\n]{{0,60}})")
_DURANO = re.compile(rf"\b(?:dur\w{{1,4}}|val(?:e|gono|id\w)(?: per)?|garanzia(?: \w{{1,12}}){{0,2}}(?: di)?|scad\w{{1,4}}(?: \w{{1,10}})? (?:dopo|ogni)|(?:si )?(?:conserva(?:no)?|tengono|tiene)(?: per)?|dopo)\s{_DURA}(?!\w)(?!\s(?:fa|prima|al|alla|di (?:fila|lavoro|anticipo))\b)")
_OGNI = re.compile(rf"\bogni\s(?:{_DURA}|(?P<solo>anno|mese))(?!\w)")
_CHIEDE = re.compile(r"\b(?:scad\w+|entro|dura(?:no|ta)?|valid\w+|vale|valgono|garanzi\w+|consum\w+|conserv\w+|rinnov\w+|rifar\w*|rifatt\w|revision\w*|controll[oi]\b|manutenzion\w*|tagliand\w*|richiam[oi]\b|vaccin\w+|prossim\w+|fino a|sostitui\w+|ricaric\w+|"
                     r"quando (?:va|vanno|devo|dobbiamo|bisogna|tocca|finisc\w+|termin\w+))")
_SI_RIFA = re.compile(r"\b(?:scad\w+|rinnov\w+|rifa\w*|revision\w*|controll\w+|manutenzion\w*|tagliand\w*|richiam\w*|vaccin\w+|prossim\w+|sostitui\w+|cambia\w*|ricaric\w+|puli\w+|verific\w+)")
# accanto alla data del documento: qui la data e' gia' l'arrivo, o non c'entra
_E_UNA_FINE = re.compile(r"\b(?:scad\w*|entro|fino a\w*|termin\w+|consumare\w*|valid\w* fino|prossim\w*|nascita|compleann\w*|appuntament\w*|riunion\w*)\W{0,3}(?:\w{1,12}\W{1,2}){0,2}$|\bnat[oaie]\W{0,3}(?:\w{1,20}\W{1,2}){0,6}$")
_ETICHETTA = (r"(?:fatt\w|preparat\w|confezionat\w|invasat\w|prodott\w|produzione|imbottigliat\w|comprat\w|pres[oaie]|acquistat\w|acquisto|consegn\w+|installat\w|installazione|montat\w|messo|messa|cambiat\w|sostituit\w|apert\w|iniziat\w|ricevut\w|arrivat\w|stipulat\w|firmat\w|rinnovat\w|revision\w+|"
              r"controll\w+|verific\w+|vaccin\w+|richiam\w+|collaudat\w|ritirat\w|cominciat\w|raccolt\w|congelat\w|data|ultim\w|di|in|il|lo|la|le|l'|l'ho|le ho|li ho|del|dell'|della|al|dal|dall'|nel|giorno|e'|e|era|sono|stat\w|anno|a|volta)")
_CODA = re.compile(rf"(?:[\s,:;(\[|–—-]|(?<![\w']){_ETICHETTA}(?![\w']))+$")
_TESTA = re.compile(r"^\s{0,12}(?:[-•*–#]{1,3}|\d{1,3}[.)])?\s{0,6}")
_E_UN_TITOLO = re.compile(r"^[^.;:!?]{3,60}$")
_PASSATO = re.compile(r"\b(?:fatt[oaie]|ho|abbiamo|ultim\w+|da quando|preparat\w|comprat\w|acquist\w+|installat\w|cambiat\w|apert\w|scors\w|confezionat\w|invasat\w|imbottigliat\w|ricevut\w|consegnat\w|messo|messa|montat\w|congelat\w|raccolt\w)\b")
_ARRIVO = re.compile(r"\b(?:entro|scad\w*|consum\w+|fino|valid\w*|vale|preferibilmente|garanzi\w+|rinnov\w*|prossim\w*|best before|revision\w*|controllo|rifar\w*|tagliand\w*|richiamo|dura|durano|sostitu\w*|ricaric\w*|termine|fine)\b")
_MESE_ANNO = re.compile(rf"(?<![\d/.,-])(?:(?P<m>0?[1-9]|1[0-2])\s?[/.-]\s?(?P<a>20\d\d|[2-5]\d)|(?<!\d )(?P<n>{_MESE})\b\.?\s(?:del\s)?(?P<b>20\d\d))(?![\d/-]|[.,]\d)")
# la data che vuole non e' quella che si conta qui: la disdetta va mandata prima, la fattura si paga a fine mese
_DISDETTA = re.compile(r"\b(?:disdett\w|disdir\w*|preavvis\w*|prima (?:della|delle|dell'|del|dei|che|di)\s?(?:(?:la|le|il|i|su[ao]|loro) ){0,2}(?:scad\w*|termin\w*|fin[ei]\w*|rinnov\w*))")
_FINE_MESE = re.compile(r"(?<!entro )(?<!entro la )\bfin[ei] (?:del |di |dello stesso )?(?:mese|trimestre|semestre|anno)\b|\b(?:ultimo|primo) (?:giorno )?(?:utile|lavorativo|feriale|del mese|di ogni mese)\b|\bgiorn[oi] (?:lavorativ|ferial|util)[io]\b|\bf\.m\b|\bd\.?f\.?f\.?m\b|\b(?:giorni|gg\.?) fm\b")
_AVVISO = re.compile(r"\b(?:avvis\w+|promemoria|ricord\w+|anticip\w+|(?:giorn[oi]|settiman[ae]|mes[ei]) prima)\b")
_ALTRA_DATA = re.compile(r"\b(?:disdett\w|disdir\w*|preavvis\w*|avvis\w+|promemoria|ricord\w+|anticip\w+|per sicurezza|meglio|prenot\w+|appuntament\w+|prima)\b")
# «DATE DI SCADENZA», e sotto le date: sono gia' l'arrivo
_TITOLO_FINE = re.compile(r"\b(?:scad\w*|consumar\w*|entro|rinnov[oi]|prossim\w*|fino a\w*|termin[ei])\b")
_COMINCIA = re.compile(r"\b(?:consegn\w+|arriv\w+|inizi\w+|cominci\w+|part(?:e|enza|ire|ono)|install\w+|montagg\w+|firm\w+|decorr\w+|attiv\w+|dal(?:la|l')?)(?!\w)")
_EVENTI = {n: re.compile(rf"\b(?:{r})") for n, r in {"acquisto": r"compr\w+|acquist\w+|pres[oaie]\b", "apertura": r"apert\w+|apr(?:o|i|e|iamo|ono|ire|irl[aeio])\b", "consegna": r"consegn\w+|arriv\w+|ricev\w+|ritir\w+", "firma": r"firm\w+|stipul\w+", "iscrizione": r"iscri\w+",
                                                                "fatta": r"fatt[oaie]\b|faccio\b|prepar\w+|produ\w+|prodott\w|confezion\w+|invas\w+|imbottigli\w+", "ordine": r"ordinat\w|ordine\b", "prestito": r"prestit\w+|prestat\w"}.items()}
_VUOTE = frozenset("il lo la i gli le l un una uno di del dello della dei degli delle d e ed con da in per a al alla su".split())
MASSIMO, QUANTE = 200_000, 60


def _piano(x) -> str:
    return liscio(re.sub(r"[*_`]", "", str(x if x is not None else "")))


def _riga(x) -> str:
    return " ".join(_piano(x).split())


def _quanto(m: re.Match) -> tuple[int, str] | None:
    """(18, «mesi») da «un anno e mezzo»."""
    g = m.groupdict()
    if g.get("solo"):
        return (12 if g["solo"] == "anno" else 1), "mesi"
    if g["mezzanno"]:
        return 6, "mesi"
    n = int(g["n"]) if g["n"].isdigit() else _PAROLE[g["n"]]
    che = g["u"][:3]
    if che != "ann" and (g["mezzo"] or g["n2"]) or not n:   # «un mese e mezzo»: quarantacinque giorni, o quarantasei
        return None
    if che == "ann":
        return n * 12 + (6 if g["mezzo"] else 0) + ((int(g["n2"]) if g["n2"].isdigit() else _PAROLE[g["n2"]]) if g["n2"] else 0), "mesi"
    return n, {"mes": "mesi", "set": "settimane", "gio": "giorni"}[che]


def durate(testo) -> dict[tuple[int, str], str]:
    """Le durate che partono da una data: {(18, «mesi»): «un anno e mezzo da quando le ho fatte»}."""
    piano, fuori = _piano(testo)[:MASSIMO], {}
    for come in (_DA, _DURANO, _OGNI):
        for m in come.finditer(piano):
            if come is _OGNI and not _SI_RIFA.search(piano[max(0, m.start() - 90):m.end() + 60]) or not (q := _quanto(m)) or q[0] * {"mesi": 30, "settimane": 7, "giorni": 1}[q[1]] > 366 * 40:
                continue
            fuori.setdefault(q, " ".join(m[0].split())[:80])
    return fuori


def _eventi(testo: str) -> set[str]:
    return {n for n, r in _EVENTI.items() if r.search(testo)}


def _da_che(testo) -> set[str]:
    """Da che cosa si conta: «6 mesi dopo l'apertura» → apertura."""
    return {e for m in _DA.finditer(_piano(testo)[:MASSIMO]) for e in _eventi(m["da"])}


_QUALUNQUE = re.compile(rf"(?<![\w.,/]){_DURA}(?!\w)(?!\s(?:fa|prima)\b)")
_SI_SA_GIA = re.compile(r"\b(?:prossim[ie]|scors[ie]|ultim[ie]|per) $")   # «nei prossimi 6 mesi»: e' quando guarda, non quanto durano
_UN_GIORNO = re.compile(r"(?:un giorno|una settimana)\Z")
_NUDO = re.compile(rf"(?<![\w.,/:€'-]){_N}(?=\s?(?:[,;:?!)]|\.(?!\d)|$)|\s(?:quell\w|le|la|lo|il|i|gli|per (?:il|la|lo|le|i|gli|quell\w)|e|ma|se|da|dal|dalla|quando|entro|invece|circa|dopo|anche|al|alla|in|perche|direi|scriv\w+|mett\w+)\b)")
_NON_DURA = re.compile(r"(?:\b(?:alle|ore|il|del|dal|al|dell|numero|n|pagina|foglio|capitolo|primi|prime|tutt[ie] e)[. ]{1,2}|[€$] ?)$")
_COSA_E_QUANTO = re.compile(r"\b(?:le|la|il|lo|i|gli|quell[aeio])\s\w{2,20}(?:\s(?:di|del|della|al|alla|con)\s\w{3,20}|\s\w{3,20})?\s$")


def _tutte(piano: str) -> list[tuple[tuple[int, str] | None, int, int]]:
    """Ogni durata nominata, anche senza verbo («le marmellate 18 mesi») e anche col numero nudo («dopo 18», «3 per la lavatrice»): (quanto, da dove, a dove). None = c'e', e non si sa quanto."""
    fuori = [(_quanto(m), m.start(), m.end()) for m in _QUALUNQUE.finditer(piano) if not (_UN_GIORNO.match(m[0]) or _SI_SA_GIA.search(piano[max(0, m.start() - 12):m.start()]) and not re.search(r"\b(?:dur\w+|val\w+|garanzi\w+|conserv\w+) per $", piano[max(0, m.start() - 24):m.start()]))]
    fuori += [(_quanto(m), m.start(), m.end()) for m in _OGNI.finditer(piano) if m["solo"] and _SI_RIFA.search(piano[max(0, m.start() - 90):m.end() + 60])]
    if not fuori:
        return []
    for m in _NUDO.finditer(piano):
        (x, y), davanti = m.span(), piano[max(0, m.start() - 60):m.start()]
        if any(a < y and x < b for _q, a, b in fuori) or _NON_DURA.search(davanti) or m[0] in ("un", "una", "uno") and not (m[0] == "uno" and piano[y:y + 5] == " per ") or m[0] == "sei" and not re.search(r"\w{4} $", davanti):
            continue
        vicina = max((f for f in fuori if f[2] <= x), key=lambda f: f[1], default=None) or (min(fuori, key=lambda f: f[1]) if _COSA_E_QUANTO.search(davanti) else None)
        if vicina:   # «3 per la lavatrice», dopo «2 anni»: anni
            n, u = int(m[0]) if m[0].isdigit() else _PAROLE[m[0]], re.search(r"(ann|mes|settiman|giorn)[a-z]{1,2}(?: e (?:mezz[oa]|\w{1,12} mes[ei]))?$", piano[vicina[1]:vicina[2]])
            fuori.append(((n * 12, "mesi") if u and u[1] == "ann" else (n, {"mes": "mesi", "settiman": "settimane", "giorn": "giorni"}[u[1]]) if u else None, x, y))
    return sorted(fuori, key=lambda f: f[1])


def _radici(testo) -> set[str]:
    """«marmellate» e «marmellata», «conserve» e «conserva»."""
    return {re.sub(r"h?[aeiou]{1,2}$", "", p) for p in re.findall(r"[a-z]{4,}", _piano(testo))} - {"quand", "sono", "dell", "dall", "dura", "scad"}


def _intorno(piano: str, tutte: list) -> tuple[list[set[str]], list[set[str]]]:
    """Le parole davanti e quelle dietro a ogni durata, fino alla durata vicina o alla fine della frase."""
    fermi = [m.start() for m in re.finditer(r"[.;!?\n](?!\d)", piano)]
    prima, dopo = [], []
    for k, (_q, a, b) in enumerate(tutte):
        prima.append(_radici(piano[max([0, *(f for f in fermi if f < a), *(t[2] for t in tutte[:k])]):a]))
        dopo.append(_radici(piano[b:min([len(piano), *(f for f in fermi if f >= b), *(t[1] for t in tutte[k + 1:])])]))
    return prima, dopo


_DI_PIU = r"(?:il doppio|la meta|il triplo|(?:un po' |molto )?(?:di piu|di meno|piu a lungo))"
_TRANNE = re.compile(rf"\b(?:(?:tranne|eccetto|esclus[oaie]|salvo|a parte)\s(?:per\s)?(?:il|la|lo|le|i|gli|l'|quell\w|\w{{4,}})|ma quell\w|dur\w{{1,4}}\s{_DI_PIU}"
                     rf"|(?:le|la|il|lo|i|gli|quell[aeio])\s(?:(?:di|del|della|dei|al|alla|con)\s)?\w{{4,20}}(?:\s(?:di|del|della|dei|al|alla|con)\s\w{{3,20}})?\s(?:invece|no|(?:anche )?{_DI_PIU}))\b")


def _sue_parole(c: dict, vicine: set[str]) -> set[str]:
    """Le parole con cui e' nominata: quelle della sua riga, o se li' non c'e' il titolo che ha sopra («CONSERVE»)."""
    riga, sezione = (_radici(re.sub(rf"(?<![\w'])(?:{_ETICHETTA}|{_MESE})(?![\w'])", " ", _piano(c[k]))) for k in ("riga", "sezione"))
    return riga & vicine or sezione & vicine


def _solo_di(piano: str, tutte: list, cose: list[dict]) -> list[dict]:
    """«Le conserve durano 12 mesi», e nel foglio ci sono anche le marmellate: vale per le conserve. Nessuna nominata: vale per tutte."""
    vicine = set().union(*(p for pezzi in _intorno(piano, tutte) for p in pezzi))
    if any(_TRANNE.search(piano[max(0, a - 120):b + 120]) for _q, a, b in tutte):   # «le marmellate il doppio», «tranne quelle di more»
        return []
    return [c for c in cose if _sue_parole(c, vicine)] or cose


def _a_ognuna(piano: str, tutte: list, cose: list[dict]) -> dict[str, tuple[int, str]]:
    """«Le conserve durano 12 mesi, le marmellate 18»: {la cosa: la sua}. {} = ce n'e' una che resta senza, o che potrebbe averne due."""
    if not cose or any(q is None for q, _a, _b in tutte):
        return {}
    (prima, dopo), buone = _intorno(piano, tutte), []
    for pezzi, avanza in ((prima, dopo[-1]), (dopo, prima[0])):   # il nome davanti, o il nome dietro
        fuori = {}
        for c in cose:
            sue = _sue_parole(c, set().union(*pezzi, avanza))
            quali = [k for k, p in enumerate(pezzi) if sue & p]
            if len(quali) != 1 or sue & avanza:
                break
            fuori[c["nome"]] = quali[0]
        else:
            if set(fuori.values()) == set(range(len(tutte))):
                buone.append({n: tutte[k][0] for n, k in fuori.items()})
    return buone[0] if len(buone) == 1 else {}


def _giorno(m: re.Match, anno: int | None, oggi: datetime.date, passato: bool) -> datetime.date | None:
    mese = _MESI[m["m"]] if m["m"] else int(m["m2"] or m["m3"])
    g, suo = int(m["g"] or m["g2"] or m["g3"]), m["a"] or m["a2"] or m["a3"]
    scelte = [int(suo) + (2000 if len(suo) == 2 else 0)] if suo else [anno] if anno else [oggi.year, oggi.year - 1] if passato else []
    for a in scelte:
        try:
            d = datetime.date(a, mese, g)
        except ValueError:
            continue
        if suo or anno or d <= oggi:
            return d
    return None


def _date(piana: str) -> list[re.Match]:
    """Le date di una riga. «4/7» senza l'anno vale solo dopo «il», «del», «fatta»; «3.5» e' un numero."""
    return [m for m in _DATA.finditer(piana) if not (m["m"] and not m["a"] and re.match(r"\s?(?:del\s)?1\d{3}\b", piana[m.end():])) and (not m["g2"] or m["a2"] and not (m["s"] == "." and len(m["a2"]) == 2) or m["s"] == "/" and re.search(r"\b(?:il|del|dal|fatt\w|data|comprat\w|apert\w)\s?:?\s$", piana[max(0, m.start() - 14):m.start()]))]


def _nome(testo: str) -> str:
    t = _CODA.sub("", _TESTA.sub("", testo)).strip(" \t,;:|–—-()[]«»\"")
    return t if 1 < len(t) <= 60 and re.search(r"[a-z]{2}", t) else ""


def _celle(riga: str) -> list[str]:
    for s in ("\t", "|", ";"):
        if riga.count(s) >= (2 if s == ";" else 1) and len(celle := [c.strip() for c in riga.strip().strip("|").split(s)]) > 1:
            return celle
    return []


def _cose(testo: str, nome_file: str, detto: str, oggi: datetime.date) -> list[dict]:
    """[{"cosa", "da", "durate"}]: le righe, o i pezzi con un titolo, che hanno una data sola."""
    righe = str(testo or "")[:MASSIMO].splitlines()[:4000]
    nei_nomi = {int(x) for x in _UN_ANNO.findall(re.split(r"[\\/]", liscio(nome_file))[-1])} or {int(x) for x in _UN_ANNO.findall(detto)}
    anno, titolo, titolo_intero = (nei_nomi.pop() if len(nei_nomi) == 1 else None), "", ""
    fuori, testata, pezzo, sezione, finisce, da_che = [], [], None, "", False, _da_che(detto)
    for grezza in righe:
        nuda = re.sub(r"[*_`]", "", grezza)
        piana = liscio(nuda)
        if len(piana) != len(nuda) or not piana.strip():   # un accento scritto a parte: le posizioni non tornano
            nuda = piana
        if not piana.strip():
            titolo, testata, pezzo = "", [], None
            continue
        date, celle = _date(piana), _celle(nuda)
        if not date:
            if len(anni := {int(x) for x in _UN_ANNO.findall(piana)}) == 1 and len(piana.split()) <= 6 and _E_UN_TITOLO.match(piana.strip(" #")):
                anno = anni.pop()
            if celle and not testata:
                testata = [_riga(c) for c in celle]
            if len(piana.split()) <= 8 and not celle and not _QUALUNQUE.search(piana) and (_TITOLO_FINE.search(piana) or _eventi(piana)):
                finisce = not _eventi(piana)   # «Da consumare entro:» vale finche' un altro titolo non dice «fatte», «comprate»
            if not titolo and len(piana.split()) <= 6 and not celle and _E_UN_TITOLO.match(piana.strip(" #:")) and not _QUALUNQUE.search(piana):
                sezione = piana
            if not titolo:
                titolo, titolo_intero = _nome(piana), _TESTA.sub("", nuda).strip()[:60]
            if pezzo is not None:
                pezzo["righe"].append(piana)
            continue
        if len(date) > 1 or _E_UNA_FINE.search(piana[max(0, date[0].start() - 40):date[0].start()]):
            if pezzo is not None or titolo:
                fuori.append({"cosa": titolo_intero or nuda[:60], "nome": titolo or _nome(piana[:date[0].start()]), "da": None, "righe": [piana]})
            continue
        m, colonna = date[0], ""
        if celle:
            k = next((i for i, c in enumerate(celle) if _date(liscio(c)) or _DATA.search(liscio(c))), None)
            colonna = testata[k] if k is not None and len(testata) == len(celle) else ""
            if colonna and _E_UNA_FINE.search(colonna + " "):
                continue
            scelto = next((c for i, c in enumerate(celle) if i != k and re.search(r"[^\W\d_]{2}", c)), "")
            nome, intero = _nome(liscio(scelto)), scelto
        davanti = f"{colonna} {piana[:m.start()]}"
        if finisce and not _eventi(davanti) and not _COMINCIA.search(davanti):
            continue
        if not celle:
            prima = piana[:m.start()]
            fetta = re.split(r"[,:;(|–—]|\s-\s", _TESTA.sub("", prima), maxsplit=1)[0]
            nome = _nome(fetta)
            intero = nuda[piana.find(nome):][:len(nome)] if nome else ""
            if not nome and not _TESTA.sub("", prima).strip():   # «4 luglio: albicocche»
                nome = _nome(re.split(r"[,:;(|]|\s[-–—]\s", piana[m.end():].lstrip(" ,:;-–—|"), maxsplit=1)[0])
                intero = nome
            if not nome or nome == titolo:
                nome, intero = titolo, titolo_intero
        da = _giorno(m, anno, oggi, bool(_PASSATO.search(detto) or _PASSATO.search(piana) or _PASSATO.search(colonna)))
        if da and da > oggi and not _COMINCIA.search(davanti) and (_ARRIVO.search(davanti) or not _COMINCIA.search(" ".join(da_che))):   # il rinnovo del 4 luglio che viene: e' gia' l'arrivo, e allora in questo foglio le date sono cosi'
            return []
        pezzo = {"cosa": " ".join(intero.split()), "nome": nome, "da": da, "righe": [piana], "sezione": sezione, "eventi": _eventi(davanti if davanti.strip(" -•*") else piana)}
        fuori.append(pezzo)
    conta: dict[str, int] = {}
    for x in fuori:
        conta[x["nome"]] = conta.get(x["nome"], 0) + 1
    return [{"cosa": x["cosa"], "nome": x["nome"], "da": x["da"], "durate": durate("\n".join(x["righe"])), "riga": x["righe"][0], "sezione": x["sezione"], "righe": "\n".join(x["righe"]), "eventi": x["eventi"]} for x in fuori if x["nome"] and x["da"] and conta[x["nome"]] == 1]


def _bella(d: datetime.date) -> str:
    return f"{d.day} {_NOMI[d.month - 1]} {d.year}"


def _detta(q: tuple[int, str]) -> str:
    n, che = q
    if che == "mesi" and n % 12 == 0:
        return "un anno" if n == 12 else f"{n // 12} anni"
    return "un anno e mezzo" if q == (18, "mesi") else f"{n} {che}" if n > 1 else {"mesi": "un mese", "settimane": "una settimana", "giorni": "un giorno"}[che]


def nota(stato: dict, chiesto, testi: dict, oggi: datetime.date | None = None) -> str:
    """Sotto al documento. "" = non chiede fino a quando durano, o non si capisce."""
    oggi, detto = oggi or datetime.date.today(), _riga(str(chiesto or "")[:20_000])
    if not _CHIEDE.search(detto) or _DISDETTA.search(detto) or _FINE_MESE.search(detto):
        return ""
    sue, fuori, dette = durate(detto), [], _tutte(detto)
    piu = len({q for q, _a, _b in dette} | set(sue)) > 1   # «le conserve 12 mesi, le marmellate 18»: a ognuna la sua, o niente
    for dove, testo in testi.items():
        if _FINE_MESE.search(piano := _piano(str(testo or "")[:MASSIMO])):
            continue
        cose = _cose(testo, str(dove), detto, oggi)
        quali, ognuna = sue, _a_ognuna(detto, dette, cose) if piu else {}
        if piu and not ognuna:
            continue
        if not sue and not piu:
            generali = "\n".join(p for r in str(testo or "")[:MASSIMO].splitlines()[:4000] if not _DATA.search(p := _riga(r)))
            quali, nel_testo = durate(generali), _tutte(generali)
            if len({q for q, _a, _b in nel_testo} | set(quali)) > 1:
                quali, ognuna = {}, _a_ognuna(generali, nel_testo, cose)
            if quali and dette and {q for q, _a, _b in dette} != set(quali):   # lui ne dice una, e nel foglio ce n'e' un'altra
                continue
            if quali and not dette:
                cose = _solo_di(generali, nel_testo, cose)
        if dette and not piu:
            cose = _solo_di(detto, dette, cose)
        righe, da_che = [], _da_che(detto) or (_da_che(generali) if not sue and not piu else set())
        for c in cose:
            if da_che and c["eventi"] and not da_che & c["eventi"]:   # sei mesi dall'apertura, e qui c'e' quando l'ha comprata
                continue
            altre = {q for q, _a, _b in _tutte(c["riga"])}
            if c["durate"] and {q for q, _a, _b in _tutte(c["righe"])} - set(c["durate"]) or not c["durate"] and any(q is None or q[1] == "mesi" and q not in {*quali, ognuna.get(c["nome"])} for q in altre):
                continue
            detta = {ognuna[c["nome"]]} if ognuna else set(sue)
            if len(c["durate"]) > 1 or detta and c["durate"] and set(c["durate"]) != detta:
                continue
            if not (q := next(iter(c["durate"] or detta or quali), None)) or not (fine := scadenze_contate.piu(c["da"], *q)):
                continue
            righe.append({"cosa": c["cosa"], "nome": c["nome"], "da": c["da"], "fine": fine, "quanto": _detta(q)})
        if 2 <= len(righe) <= QUANTE:
            prima, nuove = stato.get("date_contate") or [], {r["nome"]: r["fine"] for r in righe}
            opposte = {r["nome"] for r in prima if nuove.get(r["nome"], r["fine"]) != r["fine"]}   # due documenti, due date per la stessa cosa: quale vale non si sa
            stato["date_contate"] = [r for r in [*(x for x in prima if x["nome"] not in nuove), *righe] if r["nome"] not in opposte]
            if _AVVISO.search(detto) or _DISDETTA.search(piano):   # ci andra' anche un'altra data, accanto a queste: le mie si dicono, le sue non si giudicano
                stato["date_contate_e_altre"] = True
            quanto = {r["quanto"] for r in righe}
            fuori.append(f"(«{re.split(r'[\\/]', str(dove))[-1]}»" + (f", {quanto.copy().pop()} dopo" if len(quanto) == 1 else "") + ")\n" + "\n".join(
                f"- {r['cosa']}: dal {_bella(r['da'])}" + (f", {r['quanto']} dopo" if len(quanto) > 1 else "") + f", arriva al {_bella(r['fine'])} ({r['fine']:%m/%Y})" for r in righe))
    if not fuori:
        return ""
    testo = "\n\nDATE GIA' CONTATE da un programma, una per ogni cosa " + "\n".join(fuori) + "\nUsa queste, e non rifare il conto a mente. Nel documento scrivile come le vuole l'utente (se basta mese e anno, solo quelli)."
    stato.setdefault("letti_pc", []).append(testo)
    return testo


# ------------------------------------------------------------------ nel documento, e nella risposta
def _parole(nome: str) -> list[str]:
    return [p for p in re.findall(r"[a-z0-9]+", _piano(nome)) if p not in _VUOTE]


def _chi(piana: str, contate: list[dict]) -> list[dict]:
    """Le cose nominate in questo pezzo. «Estintore cucina» e «Estintore garage»: ci vogliono tutte le parole, vicine."""
    fuori = []
    for c in contate:
        pp = _parole(c["nome"])
        if pp and re.search(r"(?<!\w)" + r"(?:\W{1,4}(?:\w{1,5}\W{1,3}){0,2}?)".join(re.escape(p) for p in pp[:6]) + r"(?!\w)", piana):
            fuori.append(c)
    return [c for c in fuori if not any(c is not d and set(_parole(c["nome"])) < set(_parole(d["nome"])) for d in fuori)]


def _scadenze(piana: str) -> list[tuple[int, int, int | None, str, int]]:
    """Le date scritte: (anno, mese, giorno o None, com'e' scritta, dove)."""
    fuori, presi = [], []
    for m in _DATA.finditer(piana):
        a = m["a"] or m["a2"] or m["a3"]
        mese = _MESI[m["m"]] if m["m"] else int(m["m2"] or m["m3"])
        if a and 1 <= mese <= 12:
            fuori.append((int(a) + (2000 if len(a) == 2 else 0), mese, int(m["g"] or m["g2"] or m["g3"]), m[0], m.start()))
        if a or mese <= 12:   # «12/27» e' dicembre del 2027
            presi.append((m.start(), m.end()))
    for m in _MESE_ANNO.finditer(piana):
        if not any(x < m.end() and m.start() < y for x, y in presi):
            a = m["a"] or m["b"]
            fuori.append((int(a) + (2000 if len(a) == 2 else 0), _MESI[m["n"]] if m["n"] else int(m["m"]), None, m[0], m.start()))
    return fuori


def _storta(c: dict, piana: str, testata: str = "") -> str:
    """La scadenza scritta accanto a questa cosa, se non e' quella contata. "" = torna, non c'e', o non si sa."""
    date = [x for x in _scadenze(piana) if (x[0], x[1]) != (c["da"].year, c["da"].month)]
    buone = {c["fine"], *([c["fine"] + datetime.timedelta(1)] if c["fine"].day != c["da"].day else [])}
    giusta = lambda x: any((x[0], x[1]) == (b.year, b.month) and (x[2] is None or abs(x[2] - b.day) <= 1) for b in buone)  # noqa: E731
    if not date or any(giusta(x) for x in date) or _ALTRA_DATA.search(piana):
        return ""
    for x in date:
        if (x[0], x[1]) > (c["da"].year, c["da"].month) and (_ARRIVO.search(re.split(r"[\n;|]", piana[max(0, x[4] - 60):x[4]])[-1]) or _ARRIVO.search(testata)):
            return x[3]
    return ""


def _nelle_righe(testo: str, contate: list[dict]) -> list[tuple[dict, str]]:
    """Il testo riga per riga: una riga col nome apre il pezzo di quella cosa, che va avanti finche' non se ne nomina un'altra."""
    fuori, aperto, quante, prima = [], None, 0, ""
    for r in testo.split("\n"):
        if not (piana := _riga(r)):
            continue
        chi = _chi(piana, contate)
        if chi and not (aperto and re.match(r"\W{0,3}(?:ingredient\w*|contiene|con|dentro)\b", piana)) and not re.search(r"\bingredient\w*\W*$", prima):   # «ingredienti: prugne, zucchero» sta nel pezzo di prima
            aperto, quante = (chi[0] if len(chi) == 1 else None), 0
        quante += 1
        if aperto and quante <= 10 and (no := _storta(aperto, piana)):
            fuori.append((aperto, no))
        prima = piana
    return fuori


def _nella_tabella(righe: list[list], contate: list[dict]) -> list[tuple[dict, str]]:
    """Una riga per cosa, o le etichette una accanto all'altra (una per casella, o una per colonna)."""
    fuori, testata, colonne = [], [_riga(c) for c in righe[0]], {}
    for r in righe:
        intera = _riga(" | ".join(str(c if c is not None else "") for c in r))
        chi = _chi(intera, contate)
        if len(chi) == 1 and not colonne:
            for k, cella in enumerate(r):
                for x in str(cella if cella is not None else "").split("\n"):
                    if no := _storta(chi[0], _riga(x), testata[k] if k < len(testata) and r is not righe[0] else ""):
                        fuori.append((chi[0], no))
            continue
        di_chi = {k: q[0] for k, c in enumerate(r) if len(q := _chi(_riga(str(c if c is not None else "").split("\n")[0]), contate)) == 1}
        if len(di_chi) > 1:
            colonne = di_chi
        for k, c in colonne.items():
            for x in str(r[k] if k < len(r) and r[k] is not None else "").split("\n"):
                if no := _storta(c, _riga(x), _riga(r[0])):
                    fuori.append((c, no))
    return fuori


def _pezzi(x, fondo: int = 0) -> list:
    """I testi e le tabelle dentro agli argomenti, nell'ordine in cui vanno nel documento."""
    if fondo > 6:
        return []
    if isinstance(x, str):
        if x[:1] in "[{":
            try:
                return _pezzi(json.loads(x), fondo + 1)
            except (ValueError, RecursionError):
                pass
        return [x[:MASSIMO]]
    if isinstance(x, dict):
        if isinstance(x.get("righe"), list) and isinstance(t := x.get("intestazioni") or x.get("colonne"), list):
            return [[t, *(r for r in x["righe"] if isinstance(r, list))]]
        return [p for k in ("titolo", *(k for k in x if k not in ("titolo", "formato"))) if k in x for p in _pezzi(x[k], fondo + 1)]
    if isinstance(x, list):
        if x and all(isinstance(r, list) for r in x):
            return [x]
        if x and all(isinstance(r, dict) and not any(isinstance(v, (list, dict)) for v in r.values()) and not {"testo", "titolo"} & set(r) for r in x):
            nomi = list(dict.fromkeys(k for r in x for k in r))
            return [[nomi, *([r.get(k) for k in nomi] for r in x)]]
        return [p for v in x[:400] for p in _pezzi(v, fondo + 1)]
    return []


def storte(dove, contate: list[dict]) -> list[tuple[dict, str]]:
    """[(la cosa, la data sbagliata)] in un testo, o negli argomenti di crea_file."""
    fuori, testo = [], []
    for p in _pezzi(dove):
        if isinstance(p, str):
            testo.append(p)
        elif p:
            fuori += _nella_tabella(p, contate)
    intero, tabella, righe = "\n".join(testo), [], []
    for r in [*intero.split("\n"), ""]:
        if r.count("|") >= 2:
            celle = [c.strip() for c in r.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in celle):
                tabella.append([re.sub(r"<br\s?/?>", "\n", c) for c in celle])
            continue
        if tabella:
            fuori += _nella_tabella(tabella, contate)
            tabella = []
        righe.append(r)
    fuori += _nelle_righe("\n".join(righe), contate)
    visti: dict[str, tuple[dict, str]] = {}
    for c, no in fuori:
        visti.setdefault(c["nome"], (c, no))
    return list(visti.values())


def _dette(no: list[tuple[dict, str]]) -> str:
    return "; ".join(f"{c['cosa']}: hai scritto «{scritta}», ma {c['quanto']} dopo il {_bella(c['da'])} e' il {_bella(c['fine'])} ({c['fine']:%m/%Y})" for c, scritta in no[:12])


def fermo(stato: dict, a) -> str:
    """Il documento che sta per scrivere ha una scadenza diversa da quella contata. Una volta sola: se lo rimanda uguale, parte."""
    contate = stato.get("date_contate")
    if not contate or stato.get("date_contate_fermo") or stato.get("date_contate_e_altre") or not isinstance(a, dict) or not (no := storte({k: a[k] for k in ("testo", "sezioni", "tabella", "tabelle", "fogli", "righe", "punti", "contenuto") if a.get(k)}, contate)):
        return ""
    stato["date_contate_fermo"] = True
    return f"NON CREATO: le date le ha contate un programma, e queste non tornano. {_dette(no)}. Rifai la stessa chiamata con le date giuste, e il resto uguale."


def manca(stato: dict, risposta) -> str:
    """Lo stesso, in quello che sta per rispondere. Una volta sola."""
    contate = stato.get("date_contate")
    if not contate or stato.get("date_contate_detto") or stato.get("date_contate_e_altre") or not isinstance(risposta, str) or not (no := storte(re.sub(r"(?s)```.*?```", " ", risposta[:MASSIMO]), contate)):
        return ""
    stato["date_contate_detto"] = True
    return f"le date le ha contate un programma, e queste non tornano. {_dette(no)}. Se le hai scritte cosi' anche nel documento correggile anche li', e ridai la risposta per intero con quelle giuste"
