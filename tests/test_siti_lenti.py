"""Un sito che apre l'app e non risponde (siti_lenti.py): tre volte di fila si aspetta, poi per cinque minuti no, e la risposta arriva subito con la ricerca di sempre. E le pagine lunghe si leggono fuori dal giro principale. 31/12/2026. python test_siti_lenti.py"""
from richiesta_intera import esci, ver  # noqa: E402  (vuota le chiavi: va per primo)

import asyncio  # noqa: E402
import datetime  # noqa: E402
import threading  # noqa: E402

from app import cerca_bene, elenchi_letti, film_in_chat, pagine_dirette, programma_film, ricerca_profonda, siti_lenti as S, treni_diretti, tv_stasera, webpage  # noqa: E402

cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 31, 11, 0))
pagine_dirette.ACCESE = True
ora = [1000.0]
S.time = type("Tempo", (), {"monotonic": staticmethod(lambda: ora[0])})
aperte = []


async def lento(*_a, **_k):
    aperte.append(_a[0] if _a else "")
    await asyncio.sleep(5)


async def rotto(*_a, **_k):
    aperte.append(_a[0] if _a else "")
    raise webpage.LetturaLinkError("la pagina ha risposto con errore 403.")


print("== il contatore")
A, B = "https://www.verdolini.test/cinema/lecce/", "https://verdolini.test/altro?x=1"


async def prova(url, quanto, fine=0.02):
    async def lavoro():
        await asyncio.sleep(quanto)
        return "letta"
    try:
        return await S.in_tempo(url, lavoro(), fine)
    except TimeoutError:
        return "niente"

for n in range(3):
    ver(S.si_aspetta(A) and asyncio.run(prova(A, 1)) == "niente", f"la volta {n + 1} si aspetta ancora")
ver(not S.si_aspetta(A) and not S.si_aspetta(B), "dopo tre volte no, per tutte le pagine di quel sito, con o senza www")
ver(S.si_aspetta("https://www.altro.test/"), "gli altri siti si'")
ora[0] += 301
ver(S.si_aspetta(A), "dopo cinque minuti si riprova")
ver(asyncio.run(prova(A, 1)) == "niente" and not S.si_aspetta(A), "e se e' ancora fermo basta una volta")
ora[0] += 301
ver(asyncio.run(prova(A, 0, 5)) == "letta" and not S._ANDATE_MALE, "una risposta, e si ricomincia da capo", S._ANDATE_MALE)
asyncio.run(prova(A, 1)), asyncio.run(prova(A, 1)), asyncio.run(prova(A, 0, 5)), asyncio.run(prova(A, 1)), asyncio.run(prova(A, 1))
ver(S.si_aspetta(A), "due e due, con una buona in mezzo: non sono tre di fila")

print("== i siti veri")
vera, scarica, elenco = webpage.leggi_pagina, treni_diretti._scarica, film_in_chat._elenco
giuste = pagine_dirette.ATTESA, tv_stasera.ATTESA
pagine_dirette.ATTESA = tv_stasera.ATTESA = 0.05
CHI = (("la guida tv", lambda: tv_stasera.leggi(tv_stasera.vuole("cosa danno stasera in tv?"))), ("gli alberghi", lambda: pagine_dirette.trova("hotel a Rimini il 9 gennaio")), ("le case", lambda: pagine_dirette.trova("bilocale in affitto a Bologna")))
for nome, fai in CHI:
    for finta, si_ferma in ((lento, True), (rotto, False)):
        S._ANDATE_MALE.clear(), aperte.clear()
        webpage.leggi_pagina = finta
        esiti = [asyncio.run(fai()) for _ in range(5)]
        ver(not any(esiti) and len(aperte) == (3 if si_ferma else 5), f"{nome}: " + ("la quarta volta non si aspetta" if si_ferma else "se risponde subito di no si riprova sempre: non costa niente"), (esiti, len(aperte)))
webpage.leggi_pagina = vera
pagine_dirette.ATTESA, tv_stasera.ATTESA = giuste

aspetta = asyncio.wait_for
S.asyncio = type("Svelto", (), {"wait_for": staticmethod(lambda lavoro, secondi: aspetta(lavoro, 0.05))})
S._ANDATE_MALE.clear(), aperte.clear()
treni_diretti._scarica = lento
esiti = [asyncio.run(pagine_dirette.trova("treni da Lecce a Bari domani")) for _ in range(5)]
ver(not any(esiti) and len(aperte) == 3, "i treni: la quarta volta non si aspetta", (esiti, len(aperte)))
S._ANDATE_MALE.clear(), aperte.clear(), film_in_chat._LETTE.clear()
film_in_chat._elenco = webpage.leggi_pagina = lento
esiti = [asyncio.run(film_in_chat.leggi("che film danno stasera a Lecce?")) for _ in range(5)]
ver(not any(esiti) and len(aperte) == 6 and {S._casa(u) for u in aperte} == {"comingsoon.it", "mymovies.it"}, "i cinema: tre volte l'uno e tre l'altro, poi basta", (esiti, aperte))
treni_diretti._scarica, film_in_chat._elenco, webpage.leggi_pagina = scarica, elenco, vera
S._ANDATE_MALE.clear()

print("== le pagine lunghe si leggono fuori dal giro principale")
dove, dei_cinema = [], programma_film.dei_cinema
programma_film.dei_cinema = lambda testo: dove.append(threading.current_thread() is threading.main_thread()) or dei_cinema(testo)


async def pagina(url, massimo=0):
    return "FILM IN PROGRAMMAZIONE A LECCE: I CINEMA DI OGGI\n" + "SALSEDINE!\nCinema Aurora\n18:20\n" * 3
webpage.leggi_pagina = pagina
asyncio.run(film_in_chat._una_citta("https://www.mymovies.it/cinema/lecce/"))
ver(dove == [False], "una citta' con quaranta film non tiene fermi gli altri", dove)
programma_film.dei_cinema, webpage.leggi_pagina = dei_cinema, vera
da_solo, trova = [], elenchi_letti.trova
elenchi_letti.trova = lambda testo, *altro: da_solo.append(threading.current_thread() is threading.main_thread()) or trova(testo, *altro)


async def classifica(url, massimo=0):
    return "Classifica serie A 2026/2027\n" + "\n".join(f"{n}\nSquadra {n}\n{60 - n}\n17" for n in range(1, 21))
webpage.leggi_pagina = classifica
letta = asyncio.run(ricerca_profonda._leggi({"url": "https://www.verdolini.test/classifica"}, "classifica serie A", 5))
ver(da_solo == [False] and "Squadra 20" in letta.elenco[1], "nemmeno la classifica intera di una pagina lunga", (da_solo, letta.elenco))
elenchi_letti.trova, webpage.leggi_pagina = trova, vera

esci()
