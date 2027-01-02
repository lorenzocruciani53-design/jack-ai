"""Negli appunti c'e' scritto «giovedì 19 novembre. Ieri sono venuti a montare la cucina»: la cucina l'hanno montata il 18 (2/1/2027).

Provando Jack con un'AI vera: nella storia dei fatti, da dare a un'associazione, il montaggio stava al giorno della nota, o a quello della mail dopo. «Ieri», «domani», «tre giorni fa», «mercoledì prossimo» in un diario, in una mail, in una chat salvata si contano dal giorno scritto li' sopra, e lo fa il programma.
- nota(): sotto ai documenti appena letti, che giorno era ogni volta;
- righe(): le stesse, per chi scrive un programmino con quei documenti.
Se il giorno della settimana non torna con la data, o «mercoledì prossimo» detto di lunedi' puo' essere dopodomani, non si dice niente. L'anno si scrive solo se c'e' nel documento. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from .quale_riga import liscio

TETTO, LUNGO = 16, 200_000
_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_G = "|".join(liscio(g) for g in _GIORNI)
# «giovedì 19 novembre», «19/11/2026, 09:12 - Ada: …», «[19/11/26, 09:12:33] Ada: …», «Data: 29/10/2026, 16:40», «## 3 marzo 2026», «Lun 4/5:»
_IN_CIMA = re.compile(
    rf"[\s>#*_•–—-]{{0,8}}\[?(?:(?:data|inviato|il|in data|addi)\s{{0,2}}:?\s{{1,3}})?(?:(?P<g>{_G}|lun|mar|mer|gio|ven|sab|dom)\b\.?,?\s{{1,3}})?(?:il\s)?(?P<n>\d{{1,2}})(?:°|º)?"
    rf"(?:\s{{1,2}}(?P<m>{'|'.join(_MESI)}|gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\b\.?(?:\s{{1,2}}(?P<a>(?:19|20)\d\d)\b)?|[/.-](?P<mm>\d{{1,2}})(?:[/.-](?P<aa>(?:19|20)?\d\d))?)(?![\d/])"
    r"(?:,?\s{1,2}(?:alle |ore |h )?\d{1,2}[:.]\d\d(?:[:.]\d\d)?)?\]?[*_]{0,3}\s{0,3}(?P<resto>$|[:–—-].*|\(.*|(?<=\]).*|(?<=\]\s).*|\.\s.*)")
_QUANTI = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "quindici": 15}
_N = rf"(?P<q>{'|'.join(_QUANTI)}|\d{{1,2}})"
_DETTO = re.compile(
    rf"(?<![\w'])(?:(?P<altroieri>l'altro ieri|l'altroieri|ieri l'altro|avantieri|altro ieri)|(?<!dall')(?<!come )(?<!d')(?P<oggi>oggi|stamattina|stamani|stamane|questa mattina|questo pomeriggio|stasera|questa sera)(?! come oggi| giorno)|"
    rf"(?P<ieri>ieri)|(?P<dopo>dopodomani|domani l'altro)|(?<!un )(?<!il )(?<!al )(?<!del )(?P<domani>domani)|{_N} (?P<che>giorn[oi]|settiman[ae]) (?P<fa>fa)|(?:fra|tra) (?P<q2>{'|'.join(_QUANTI)}|\d{{1,2}}) (?P<che2>giorn[oi]|settiman[ae])|"
    rf"(?P<gs>{_G}) (?:(?P<poi>prossimo|prossima|che viene)|(?P<prima>scorso|scorsa|passato|passata))|(?:(?P<poi2>prossimo|prossima)|(?P<prima2>scorso|scorsa)) (?P<gs2>{_G}))(?!\w)")
_DI_UN_ALTRO = re.compile(r"\s{0,4}>|[\s-]{0,8}(?:messaggio (?:originale|inoltrato)|il \d.{4,80} ha scritto:)")


def _numero(t) -> int:
    return int(t) if str(t).isdigit() else _QUANTI.get(str(t), 0)


def _che_giorno(m: re.Match, oggi: datetime.date) -> tuple[datetime.date, bool, bool] | None:
    """(il giorno, si sa che giorno della settimana era, l'anno e' scritto). None = non torna."""
    mese = int(m["mm"]) if m["mm"] else next(i for i, x in enumerate(_MESI, 1) if x.startswith(m["m"][:3]))
    anno = m["a"] or m["aa"]
    try:
        if anno:
            giorno = datetime.date(int(anno) + (2000 if len(anno) == 2 else 0), mese, int(m["n"]))
        elif m["g"]:   # l'ultimo anno in cui quel giorno era davvero un giovedi'
            quale = next(i for i, x in enumerate(_GIORNI) if liscio(x).startswith(m["g"][:3]))
            giorno = next((d for a in range(oggi.year + 1, oggi.year - 7, -1) if not (mese == 2 and m["n"] == "29" and a % 4) and (d := datetime.date(a, mese, int(m["n"]))).weekday() == quale and d <= oggi + datetime.timedelta(40)), None)
        else:
            giorno = datetime.date(oggi.year, mese, int(m["n"]))
            giorno = giorno if giorno <= oggi + datetime.timedelta(40) else datetime.date(oggi.year - 1, mese, int(m["n"]))
    except ValueError:
        return None
    if giorno is None or m["g"] and not liscio(_GIORNI[giorno.weekday()]).startswith(m["g"][:3]):
        return None
    return giorno, bool(anno or m["g"]), bool(anno)


def _spostato(m: re.Match, da: datetime.date, certo: bool) -> datetime.date | None:
    quanti = lambda q, che: _numero(q) * (7 if che.startswith("sett") else 1)  # noqa: E731
    if g := m["gs"] or m["gs2"]:
        quale = next(i for i, x in enumerate(_GIORNI) if liscio(x) == g)
        if not certo:
            return None
        if m["poi"] or m["poi2"]:   # «mercoledì prossimo» detto di giovedi': quello dopo. Detto di lunedi': chissa' quale dei due
            return da + datetime.timedelta((quale - da.weekday()) % 7 or 7) if quale <= da.weekday() else None
        return da - datetime.timedelta((da.weekday() - quale) % 7 or 7) if quale >= da.weekday() else None
    passi = -2 if m["altroieri"] else 0 if m["oggi"] else -1 if m["ieri"] else 2 if m["dopo"] else 1 if m["domani"] else -quanti(m["q"], m["che"]) if m["fa"] else quanti(m["q2"], m["che2"])
    arrivo = da + datetime.timedelta(passi)
    return None if not certo and {(da.month, da.day), (arrivo.month, arrivo.day)} & {(2, 28), (2, 29), (3, 1)} else arrivo


def _bello(d: datetime.date, certo: bool, anno: bool) -> str:
    return f"{_GIORNI[d.weekday()] + ' ' if certo else ''}{d.day} {_MESI[d.month - 1]}{f' {d.year}' if anno else ''}"


def righe(testi: dict, oggi: datetime.date) -> list[str]:
    """«- «appunti.txt», sotto a «giovedì 19 novembre»: «Ieri sono venuti a montare la cucina» = mercoledì 18 novembre»."""
    fuori = []
    for nome, testo in testi.items():
        sotto = None
        if str(nome).lower().endswith((".xlsx", ".xlsm", ".xls", ".csv", ".ods", ".tsv")):   # in una tabella la data sta nella sua colonna
            continue
        for riga in str(testo or "")[:LUNGO].split("\n"):
            piana = liscio(riga[:2000]).replace("’", "'")
            if len(piana) != len(riga[:2000]):   # «ﬁ» e pochi altri: le posizioni non tornano
                piana = riga[:2000].lower().replace("’", "'")
            if _DI_UN_ALTRO.match(piana):   # la mail di prima, copiata in fondo alla risposta: «domani» e' di un altro giorno
                sotto = None if not riga.lstrip().startswith(">") else sotto
                continue
            da = 0
            if m := _IN_CIMA.match(piana):
                if not (trovato := _che_giorno(m, oggi)):
                    sotto = None
                    continue
                sotto, da = (trovato, " ".join(riga[:m.start("resto")].split()).strip(" :*_#[]–—-")), m.start("resto")
            if not sotto:
                continue
            (giorno, certo, anno), detta = sotto
            detti = list(_DETTO.finditer(piana, da))
            for k, m in enumerate(detti):
                if arrivo := _spostato(m, giorno, certo):
                    dopo = re.match(r"[^.!?;]{0,70}", riga[m.end():detti[k + 1].start() if k + 1 < len(detti) else None])[0]
                    prima = re.search(r"(?:(?<=\s)|\A)[^.!?;:,\s]{1,20}(?:\s{1,2}[^.!?;:,\s]{1,20}){0,3}\s{0,2}\Z", riga[max(detti[k - 1].end() if k else da, m.start() - 60):m.start()])   # «vengono mercoledì prossimo»
                    frase = (prima[0] if prima else "") + riga[m.start():m.end()] + (dopo.rsplit(" ", 1)[0] + "…" if len(dopo) == 70 else dopo.rstrip(" ,:"))
                    fuori.append(f"- «{re.split(r'[/]', str(nome).replace(chr(92), '/'))[-1]}», sotto a «{detta}»: «{' '.join(frase.split())}» = {_bello(arrivo, certo, anno)}")
                    if len(fuori) >= TETTO:
                        return fuori
    return fuori


def nota(testi: dict, oggi: datetime.date) -> str:
    quali = righe(testi, oggi)
    return "\n\nCHE GIORNO ERA (contato col calendario, dal giorno scritto sopra a ogni appunto o nella data della mail: e' il giorno di cui parla la frase, e vale questo):\n" + "\n".join(quali) if quali else ""
