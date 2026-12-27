"""Un programma ancora acceso che da' errore (attivita.py, sul PC), e i file dell'errore letti insieme alle sue scritte (dove_rompe.py). Programmi veri, piccoli."""
import asyncio, os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp()
from app import attivita, dove_rompe
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def rompe(riga):
    return bool((attivita._NOME_ERRORE.match(riga) or attivita._GUASTO.search(riga)) and not attivita._NIENTE_GUASTI.search(riga)) and not attivita._DI_NUOVO_BENE.search(riga)


for riga in ("Traceback (most recent call last):", "ValueError: manca il prezzo", "TypeError: Cannot read properties of undefined (reading 'x')", "    sqlite3.OperationalError: no such column: x",
             "2026-12-26 10:00:01,123 ERROR in app: Exception on /ordini [POST]", "[ERROR] Rollup failed", 'INFO:     127.0.0.1:5000 - "POST /ordini HTTP/1.1" 500 Internal Server Error', "✘ [ERROR] Expected \";\"",
             "Failed to compile.", "Module not found: Can't resolve './x'", "Error: listen EADDRINUSE: address already in use :::3000", "panic: runtime error", "error[E0425]: cannot find value", "Internal Server Error: /ordini",
             "Uncaught ReferenceError: x is not defined", "10:12:01 PM [vite] Internal server error: x" if False else "Error: Cannot find module 'express'"):
    ver(rompe(riga), f"e' un guasto: {riga[:60]}")
for riga in ("Found 0 errors. Watching for file changes.", "compiled successfully", "GET /error 200 in 4ms", "errors: 0", "Error: 0", "handling errors gracefully", "webpack compiled with 0 errors", "INFO: gestione error page",
             '127.0.0.1 - "GET / HTTP/1.1" 200 -', "controllo i conti...", "", "ErrorBoundary caricato", "test_error_page PASSED", "No errors found", "prezzo 500 euro"):
    ver(not rompe(riga), f"non e' un guasto: {riga[:60]}")
lunga = "a" * 60_000 + "\n" + " " * 60_000 + "\n" + "9:" * 30_000 + "\n"
finta = attivita.Attivita.__new__(attivita.Attivita)
finta.meta_riga, finta.rotto, finta.guasti, finta.guasto_t, finta.guasto_riga = "", False, 0, 0.0, ""
t = time.perf_counter()
for _ in range(20):
    finta._come_va(lunga)
ver(time.perf_counter() - t < 1, "righe enormi non rallentano", time.perf_counter() - t)

casa = pathlib.Path(tempfile.mkdtemp())
(casa / "conti.py").write_text("def sconto(p):\n    raise ValueError('manca il prezzo')\n")
(casa / "sito.py").write_text("""import sys, time, traceback
from conti import sconto
print('Running on http://127.0.0.1:5055', flush=True)
for riga in sys.stdin:
    if 'rompi' in riga:
        try: sconto(3)
        except ValueError: traceback.print_exc()
        sys.stderr.flush()
    else: print('Application startup complete.', flush=True)
""")
x = attivita.avvia(casa, f'"{sys.executable}" sito.py', "chat")


def aspetta(come):
    fine = time.time() + 15
    while time.time() < fine and not come():
        time.sleep(0.05)
    return x.scheda()


s = aspetta(lambda: x.indirizzo)
ver(s["accesa"] and "guasto" not in s, "acceso e sano: niente guasti", s)
x.scrivi("rompi")
s = aspetta(lambda: "guasto" in x.scheda() and "ValueError" in x.guasto_riga)
ver(s.get("guasto") == 1 and s["accesa"], "un errore a programma acceso si vede, ed e' uno solo", s)
segno = s.get("guasto_segno")
scritte = x.leggi(0, 0)
ver(scritte.get("guasto") == 1, "anche leggendo le scritte")
x.scrivi("aggiusta")
ver("guasto" not in aspetta(lambda: not x.rotto), "ripartito bene: il guasto non c'e' piu'", x.scheda())
time.sleep(0.1)
x.scrivi("rompi")
s = aspetta(lambda: x.guasti == 2 and "ValueError" in x.guasto_riga)
ver(s.get("guasto") == 2 and s["guasto_segno"] == segno, "rotto di nuovo: un guasto nuovo, con lo stesso segno", s, segno)
x.ferma()
aspetta(lambda: not x.accesa)
ver("guasto" not in x.scheda(), "fermato: niente guasto")

nomi = dove_rompe.nominati(scritte["testo"], str(casa))
ver(nomi[0] == "conti.py" and "sito.py" in nomi, "i file dell'errore, la causa per prima", nomi)
ver(dove_rompe.nominati("  at f (/x/node_modules/a/b.js:3:1)\n at g (C:\\altrove\\z.js:2:2)\n at h (/x/src/App.jsx:12:5)\n ../fuori.py:3\n .env.js:1", "/x") == ["src/App.jsx"], "niente librerie, niente fuori dalla cartella",
    dove_rompe.nominati("  at f (/x/node_modules/a/b.js:3:1)\n at g (C:\\altrove\\z.js:2:2)\n at h (/x/src/App.jsx:12:5)\n ../fuori.py:3\n .env.js:1", "/x"))
ver(dove_rompe.usati("src/App.jsx", "import {a} from './conti'\nimport b from '../lib/b.ts'\nimport React from 'react'") == ["src/conti.jsx", "lib/b.ts"], "e quelli che usa")
DISCO = {"prove.py": "from conti import sconto\nassert sconto(1)", "conti.py": "def sconto(p): return 0", "segreti.py": "x"}


async def leggi(p):
    return DISCO.get(p, "")
r = asyncio.run(dove_rompe.aperti('File "C:\\Casa\\prove.py", line 2, in <module>\nAssertionError', "C:/casa", leggi))
ver("--- prove.py" in r and "--- conti.py" in r and "segreti" not in r, "letti insieme: quello rotto e quello che usa", r)
ver(asyncio.run(dove_rompe.aperti("tutto bene", "C:/casa", leggi)) == "", "senza errori niente")
t = time.perf_counter()
dove_rompe.nominati("a/" * 6000, "/x"), dove_rompe.nominati("a.b" * 4000, "/x"), dove_rompe.usati("a.js", "import '" * 4000)
ver(time.perf_counter() - t < 1.5, "testi strani non rallentano", time.perf_counter() - t)
VISTA = "src/\n  App.jsx (2 KB)\n  index.css (1 KB)\nnode_modules/ (…)\nindex.html (3 KB)\ngrande.js (900 KB)\nserver.py (300 B)\na/\n  doppio.py (1 KB)\nb/\n  doppio.py (1 KB)"
for frase, atteso in {"aggiungi gli orari a index.html": ["index.html"], "In App.jsx il titolo e' sbagliato": ["src/App.jsx"], "avvia server.py e poi cambia index.html": ["index.html"], "correggi grande.js": [], "crea nuovo.html": [],
                      "sistema doppio.py": [], "sistema a/doppio.py e src/index.css.": ["a/doppio.py", "src/index.css"], "ciao": [], "": [], "vai su verdolini.it/index.html": []}.items():
    ver(dove_rompe.detti(frase, VISTA) == atteso, f"«{frase}» legge subito {atteso or 'niente'}", dove_rompe.detti(frase, VISTA))
for frase, atteso in {"Avvia prove.py in sottofondo": True, "tieni acceso il server": True, "lancia npm run dev": True, "fai partire i test": True, "Fammi una ricerca in sottofondo sui fornitori": False, "in sottofondo scrivi la relazione": False}.items():
    ver(dove_rompe.e_un_programma(frase) == atteso, f"«{frase}» {'è' if atteso else 'non è'} un programma")
t = time.perf_counter()
dove_rompe.detti("a-" * 1500, VISTA), dove_rompe.detti("a/" * 1500, VISTA), dove_rompe.e_un_programma("avvia " * 400), dove_rompe.detti("x.py", "a " * 20000)
ver(time.perf_counter() - t < 1.5, "anche qui niente testi che bloccano", time.perf_counter() - t)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(not ok)
