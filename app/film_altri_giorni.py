"""«Che film danno domani a Lecce?»: gli orari dei prossimi giorni, dalla pagina dei biglietti di ogni film (31/12/2026).

Le pagine dei cinema (film_in_chat.py) dicono solo oggi. Su comingsoon.it, sotto «Acquista biglietto e vedi tutte le date», ci sono anche i giorni dopo: una pagina per ogni film di ogni cinema, quattordici in poco piu' di un secondo.
Li hanno i cinema che vendono i biglietti online; degli altri si dice che per quel giorno non si sa. L'indirizzo «/domani/» di mymovies.it e' un tranello: con qualunque parola da' la stessa pagina, senza orari. Lo chiama pagine_dirette.trova."""
from __future__ import annotations

import datetime
import re

from . import cerca_bene, dove_andare, film_in_chat, giorno_giusto, in_che_citta, programma_film, siti_lenti, tempo

CINEMA, PAGINE, FINO_A, RIGHE = 18, 70, 9, 60   # quanti cinema, quante pagine di biglietti, fra quanti giorni al massimo
_I = re.IGNORECASE
_PARLA_DI_FILM = re.compile(r"\b(?:film|cinema|multisala|multicinema|spettacol\w|proiezion\w|movies?)\b", _I)
_NON_AL_CINEMA = re.compile(r"\b(?:in tv|televisione|rai\w*|netflix|prime|streaming|sky|canale|teatro|concert\w)\b", _I)
_BIGLIETTI = re.compile(r'href="(/cinema/[a-z0-9/-]{3,160}/ticket/\?idf=\d{1,9})"')
_UN_GIORNO = re.compile(r'class="day">\s*(\d{1,2})\s*</span>\s*<span class="month">\s*([A-Za-z]{3})')
_UN_ORARIO = re.compile(r"<button[^>]{0,900}>\s*(\d{1,2}[:.]\d\d)\s*</button>")


def _minuti(ora: str) -> int:
    return programma_film._tardi((int(ora[:2]), int(ora[3:])))


def che_giorno(domanda: str) -> datetime.date | None:
    """Il giorno che vuole, se e' uno solo e non e' oggi."""
    if not isinstance(domanda, str) or not 8 < len(domanda) <= 300 or not _PARLA_DI_FILM.search(domanda) or _NON_AL_CINEMA.search(domanda):
        return None
    oggi, giorni = cerca_bene.oggi_da_lui(), cerca_bene.capisci(tempo.giorni_in_chiaro(domanda, cerca_bene.oggi_da_lui())).giorni or []
    return giorni[0] if len(giorni) == 1 and 0 < (giorni[0] - oggi).days <= FINO_A else None


def _i_biglietti(pagina: str) -> list[str]:
    return [film_in_chat._CASA + u for u in dict.fromkeys(_BIGLIETTI.findall(pagina))]


def _del_film(pagina: str, giorno: datetime.date) -> tuple[str, list[str]] | None:
    """(il titolo, le ore di quel giorno)."""
    m = re.search(r"Acquisto biglietti - ([^<]{1,160})<", pagina)
    if not m:
        return None
    segni, ore = list(_UN_GIORNO.finditer(pagina)), []
    for s, dopo in zip(segni, [*segni[1:], None]):
        if (int(s[1]), s[2].lower()) == (giorno.day, giorno_giusto.MESI[giorno.month - 1][:3]):
            ore += [f"{int(o.replace('.', ':').split(':')[0]):02d}:{o[-2:]}" for o in _UN_ORARIO.findall(pagina, s.end(), dopo.start() if dopo else s.end() + 20_000)]
    return dove_andare._testo(m[1]), sorted(set(ore), key=_minuti)


async def trova(domanda: str, citta: str, detto: str = "") -> dict | None:
    """detto: la frase dell'utente. «E sabato sera?» diventa «che film danno sabato 2 gennaio a Pisa»: il giorno resta, e la sera si perdeva."""
    giorno = che_giorno(domanda)
    if not giorno or not citta or not siti_lenti.si_aspetta(film_in_chat._CASA):
        return None
    capoluogo = cerca_bene._zona(citta).partition("/")[2]
    provincia = cerca_bene.di_comingsoon(capoluogo or citta) or cerca_bene.di_comingsoon(await cerca_bene._provincia(citta) or "")
    if not provincia:
        return None
    url = f"{film_in_chat._CASA}/cinema/{provincia}/"
    tutti = await siti_lenti.in_tempo(url, film_in_chat._elenco(url), dove_andare.ATTESA) or []
    chi, posti = cerca_bene._trattini(citta), in_che_citta._posti(citta)
    suoi = [q for q in tutti if cerca_bene._trattini(q[1]) == chi or in_che_citta._posti(q[1]) & posti]
    intorno = [(f"{n} a {p}", p, u) for n, p, u in tutti if (n, p, u) not in suoi]
    detti = film_in_chat._detti([q[0] for q in suoi], domanda, posti) or film_in_chat._detti([q[0] for q in intorno], domanda, posti)
    quali = [q for q in suoi + intorno if q[0] in detti] if detti else suoi + intorno if suoi and len(suoi) < 4 and len(suoi + intorno) <= CINEMA + 6 else suoi or intorno   # a Lecce due cinema, e il multisala e' a Surbo
    if not quali or not suoi and len(quali) > CINEMA:   # di tutta una provincia non si fa un elenco
        return None
    altri, quali = quali[CINEMA:], quali[:CINEMA]
    schede = await dove_andare.insieme([u for _n, _p, u in quali], _i_biglietti, 8, 4)
    da_aprire = [(n, u) for (n, _p, _u), s in zip(quali, schede) for u in s or []]
    non_letti = len(da_aprire[PAGINE:])
    letti = await dove_andare.insieme([u for _n, u in da_aprire[:PAGINE]], lambda p: _del_film(p, giorno), 8, dove_andare.ATTESA)
    da, a = programma_film.fascia(programma_film._liscio(domanda))
    if detto and len(detto) <= 300 and (sua := programma_film.fascia(programma_film._liscio(detto))) != (0, 1800):
        da, a = sua
    righe, con_orari, persi = [], [], non_letti
    for (n, _u), letto in zip(da_aprire, letti):
        persi += letto is None
        if letto and letto[1]:
            con_orari.append(n)
            if ore := [o for o in letto[1] if da <= _minuti(o) < a]:
                righe.append(f"{n} | {letto[0]} | {', '.join(ore)}")
    if not con_orari:
        return None
    if len(righe) > RIGHE:   # a Roma sono centoventi: i primi cinema, interi
        altri = [*altri, *dict.fromkeys(r.split(" | ")[0] for r in righe[RIGHE:])]
        righe = righe[:RIGHE]
    nomi = lambda x: ", ".join(dict.fromkeys(x))   # noqa: E731
    senza = [n for n, _p, _u in quali if n not in con_orari]
    note = [f"di questi, per quel giorno gli orari non sono ancora online: {nomi(senza)}" if senza else "", f"ci sono altri {len(altri)} cinema che qui non stanno: se ne vuole uno, dica quale" if altri else "", "qualche film può mancare: la sua pagina non si è aperta" if persi else ""]
    return {"titolo": f"Film al cinema a {citta}, {tempo.giorno_scritto(giorno)}", "url": url, "testo": "da ComingSoon, dalle pagine dei biglietti: cinema, film, orari di quel giorno. Prezzi e distanze lì non ci sono",
            "elenco": "\n    ".join(righe or ["a quell'ora non c'è niente nei cinema letti: gli spettacoli di quel giorno sono in altri orari"]) + "".join(f"\n    ({x})" for x in note if x)}
