"""«Entro che giorno li devo avvisare?», e nella polizza c'è scritto «entro 5 giorni da quando è successo, il giorno stesso non si conta» (1/1/2027, con un'AI vera).

Il tubo si è rotto martedì 29 dicembre: la risposta diceva «entro lunedì 4 gennaio, 5 giorni contando da mercoledì 30». È domenica 3. Chi si fida perde i soldi. Qui il conto lo fa un programma:
- nota():  sotto al documento letto, ogni «entro N giorni» contato da ogni giorno detto dall'utente;
- manca(): la risposta dice «entro il…», e il giorno non è uno di quelli contati.
Si conta come si fa per legge: il giorno del fatto no, l'ultimo sì. I giorni lavorativi saltano sabati, domeniche e feste. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from .programmino import festivo
from .quale_riga import liscio

_CHIEDE = re.compile(r"\b(?:entro (?:quando|che|quale|quanti|quanto)|fino a (?:quando|che giorno)|per quando|(?:quanto|che) tempo (?:ho|abbiamo|mi resta|ci resta|c'e')|(?:sono|siamo|faccio|facciamo|arrivo) (?:ancora )?in tempo|quando scad\w+|che giorno scad\w+|quanti giorni (?:ho|abbiamo|mi restano|ci sono)|ultimo giorno|by when|deadline|how (?:long|many days) do i have)\b")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_SETTIMANA = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_DATA = re.compile(rf"(?:\b({'|'.join(_SETTIMANA)})\s)?(?<![\d/.,:])(\d{{1,2}})[°º]?(?:\s({'|'.join(_MESI)})(?:\s(?:del\s)?((?:19|20)\d\d))?|[/.-](\d{{1,2}})(?:[/.-]((?:19|20)?\d\d))?)(?![\d])")
_IERI = ((re.compile(r"\b(?:l'altro ieri|ieri l'altro|avantieri|altroieri)\b"), 2), (re.compile(r"(?<!altro )(?<!avant)\bieri\b(?! l'altro)"), 1), (re.compile(r"\b(?:stamattina|stamani|stanotte|poco fa|oggi (?:pomeriggio|mattina))\b"), 0))
# «entro 5 giorni da quando», «entro e non oltre 30 giorni dal ricevimento», «nei 10 giorni successivi», «hai 14 giorni di tempo»
_REGOLA = re.compile(r"\b(?:entro(?: e non oltre)?|non oltre|nei|nelle|per|hai|ha|avete|avra'|massimo|al massimo|within|dopo)\s(?:(?:il termine|un termine|massimo|i|le|gli|di|primi|prime)\s){0,3}(\d{1,3})\s(giorn[oi]|settiman[ae]|mes[ei]|days?|weeks?|months?|or[ae])\b(?P<dopo>[^.;\n]{0,140})")
_LAVORATIVI = re.compile(r"\b(?:lavorativ[oi]|feriali|working|business)\b")
_DA = re.compile(r"\b(?:da(?:l|lla|ll'|i|gli|lle|llo)?\b|dopo|successiv\w+|seguent\w+|di tempo|from|of|after)")
_CONTA_LO_STESSO = re.compile(r"\b(?:compreso|incluso) (?:il giorno|quello)\b|\bil giorno (?:stesso|in cui)\b[^.\n]{0,40}\b(?:si conta|conta|compreso|incluso)\b")
_NON_LO_STESSO = re.compile(r"\bnon (?:si |va |viene )?cont\w+|\besclus[oa]\b")
MASSIMO = 6


def chiede(chiesto) -> bool:
    return bool(_CHIEDE.search(_piano(chiesto)))


def _piano(t) -> str:
    from .mai_detto import _in_cifre
    return " ".join(liscio(_in_cifre(str(t or "")[:60_000])).replace("’", "'").split(" "))


def date_dette(chiesto, oggi: datetime.date) -> list[datetime.date]:
    """I giorni detti dall'utente. Senza l'anno e' quello piu' vicino: «il 29 dicembre», detto il primo gennaio, era tre giorni fa."""
    fuori, piano = [], _piano(chiesto)
    for m in _DATA.finditer(piano):
        mese = _MESI.index(m[3]) + 1 if m[3] else int(m[5])
        anno = m[4] or m[6]
        anni = [int(anno) + (2000 if len(anno) == 2 else 0)] if anno else [oggi.year, oggi.year - 1, oggi.year + 1]
        scelte = []
        for a in anni:
            try:
                scelte.append(datetime.date(a, mese, int(m[2])))
            except ValueError:
                continue
        giuste = [d for d in scelte if not m[1] or d.weekday() == _SETTIMANA.index(m[1])] or scelte
        if giuste:
            fuori.append(min(giuste, key=lambda d: abs((d - oggi).days)))
    fuori += [oggi - datetime.timedelta(k) for r, k in _IERI if r.search(piano)]
    return list(dict.fromkeys(d for d in fuori if abs((d - oggi).days) <= 800))[:4]


def regole(testo) -> list[tuple[int, str, bool, str]]:
    """[(quanti, giorni/settimane/mesi, lavorativi, la frase com'e' scritta)]."""
    fuori = []
    for riga in re.split(r"\n+", str(testo or "")[:400_000])[:6000]:
        if len(fuori) >= MASSIMO:
            break
        if not re.search(r"(?i)giorn|settiman|mes[ei]|day|week|month", riga):
            continue
        for scritta in re.split(r"(?<=[^\d])[.;](?=\s|$)", riga[:3000]):
            m = _REGOLA.search(_piano(scritta))
            if m and m[2][:2] != "or" and 0 < int(m[1]) <= 400 and (_DA.search(m["dopo"]) or _LAVORATIVI.search(m["dopo"])):
                fuori.append((int(m[1]), {"g": "giorni", "d": "giorni", "s": "settimane", "w": "settimane", "m": "mesi"}[m[2][0]], bool(_LAVORATIVI.search(m["dopo"])), " ".join(scritta.split())[:200]))
    return list(dict.fromkeys(fuori))


def arriva(da: datetime.date, quanti: int, che: str, lavorativi: bool) -> datetime.date:
    if che == "mesi":
        import calendar
        k = da.year * 12 + da.month - 1 + quanti
        return datetime.date(k // 12, k % 12 + 1, min(da.day, calendar.monthrange(k // 12, k % 12 + 1)[1]))
    if not lavorativi:
        return da + datetime.timedelta(quanti * (7 if che == "settimane" else 1))
    d = da
    while quanti:
        d += datetime.timedelta(1)
        quanti -= d.weekday() < 5 and not festivo(d)
    return d


def _bella(d: datetime.date) -> str:
    return f"{('lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica')[d.weekday()]} {d.day} {_MESI[d.month - 1]} {d.year}"


def nota(stato: dict, chiesto, testi: dict, oggi: datetime.date | None = None) -> str:
    """Sotto al documento. "" = non chiede entro quando, o non c'e' nessuna regola coi giorni."""
    oggi = oggi or datetime.date.today()
    if not chiede(chiesto) or not (date := date_dette(chiesto, oggi)):
        return ""
    righe, contati = [], stato.setdefault("entro_contati", [])
    for dove, testo in testi.items():
        stesso = (x := _CONTA_LO_STESSO.search(_piano(testo))) and not _NON_LO_STESSO.search(x[0])
        for quanti, che, lav, frase in regole(testo):
            for da in date:
                fine = arriva(da - datetime.timedelta(1) if stesso else da, quanti, che, lav)
                if (da, fine) not in [(c["da"], c["fine"]) for c in contati]:
                    contati.append({"da": da, "fine": fine, "quanti": quanti, "che": che, "frase": frase})
                    resta = (fine - oggi).days
                    righe.append(f"- «{frase}» («{re.split(r'[\\/]', str(dove))[-1]}»), se si parte da {_bella(da)}: l'ultimo giorno e' {_bella(fine)}" + (f", fra {resta} giorn{'o' if resta == 1 else 'i'}" if resta > 0 else ", ed e' oggi" if not resta else f", ed e' gia' passato da {-resta} giorn{'o' if resta == -1 else 'i'}"))
    if not righe:
        return ""
    fuori = "\n\nGIORNI GIA' CONTATI da un programma, coi giorni detti dall'utente (il giorno in cui si parte " + ("conta" if stesso else "non conta") + ", l'ultimo si'):\n" + "\n".join(righe[:12]) + "\nUsa quello che riguarda la sua domanda, e non rifare il conto a mente."
    stato.setdefault("letti_pc", []).append(fuori)
    return fuori


_ENTRO = re.compile(r"\b(?:entro|non oltre|fino a|l'ultimo giorno (?:utile )?(?:e'|per \w+ e')|scade|scadenza:?|by)\s(?:(?:e non oltre|il|l'|al|di|il giorno|la sera di|la mezzanotte di)\s?){0,3}$")


def manca(stato: dict, risposta) -> str:
    """«Entro lunedì 4 gennaio», e contando si arriva a domenica 3. Una volta sola."""
    contati = stato.get("entro_contati") or []
    if not contati or stato.get("entro_detto") or not isinstance(risposta, str):
        return ""
    piano, giuste = _piano(re.sub(r"[*_`]", "", risposta[:20_000])), {c["fine"] for c in contati}
    for m in _DATA.finditer(piano):
        if not _ENTRO.search(piano[max(0, m.start() - 60):m.start()]):
            continue
        detta = date_dette(m[0], contati[0]["fine"])
        if detta and detta[0] not in giuste and (c := next((c for c in contati if abs((detta[0] - c["fine"]).days) <= 4), None)):
            stato["entro_detto"] = True
            return f"dici «entro {m[0]}», ma «{c['frase']}», partendo da {_bella(c['da'])}, l'ultimo giorno e' {_bella(c['fine'])}: l'ha contato un programma. Ridai la risposta per intero con la data giusta"
    return ""
