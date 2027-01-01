"""I siti che Jack legge da solo si aprono anche da un server? Una domanda per ognuno, una volta sola."""
import asyncio, sys, time
sys.path.insert(0, ".")
from app import cerca_bene, film_in_chat as F, pagine_dirette as P, treni_diretti as TR, tv_stasera as T, webpage
P.ACCESE = True
async def tutto():
    for u in ("https://www.comingsoon.it/cinema/lecce/", "https://www.mymovies.it/cinema/roma/", "https://www.superguidatv.it/serata/", "https://www.momondo.it/hotel/rimini", "https://www.casa.it/affitto/residenziale/bilocali/bologna/", "https://www.e656.net/orario/collegamenti/lecce/bari_centrale.html"):
        t = time.perf_counter()
        try: r = f"{len(await webpage.leggi_pagina(u, 60_000))} caratteri"
        except Exception as e: r = f"{type(e).__name__}: {e}"
        print(f"PAGINA {u}: {r} in {time.perf_counter() - t:.1f} s", flush=True)
    for f, fai in (("che film danno stasera a Lecce?", lambda f: F.leggi(f)), ("che film danno stasera a Roma?", lambda f: F.leggi(f)), ("cosa danno stasera in tv?", lambda f: T.leggi(T.vuole(f))), ("hotel a Rimini il 9 gennaio", lambda f: P.trova(f)),
                   ("treni da Lecce a Bari domani", lambda f: P.trova(f)), ("bilocale in affitto a Bologna", lambda f: P.trova(f))):
        t = time.perf_counter()
        try: r = await fai(f)
        except Exception as e: r = f"{type(e).__name__}: {e}"
        print(f"JACK «{f}»: {'LETTO' if r else 'NIENTE'} in {time.perf_counter() - t:.1f} s | {str(r)[:260]}".replace("\n", " / "), flush=True)
asyncio.run(tutto())
