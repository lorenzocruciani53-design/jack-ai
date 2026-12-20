# La ricerca approfondita: piu' fonti insieme, solo i passi che rispondono, con la fonte.
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")  # Niente servizi veri nelle prove
import asyncio, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router as r, ricerca_profonda as rp


def ok(c, m):
    print("OK  " if c else "FAIL", m, flush=True)
    if not c:
        sys.exit(1)


pagina = "\n".join(["menu", "contatti", "chi siamo"] * 20 + ["I biglietti del museo", "Il biglietto intero costa 12 euro", "ridotto 8"])
ok(any("12 euro" in p for p in rp.passi(pagina, "quanto costa il biglietto del museo")) and not rp.passi(pagina, "orario treni"), "tiene solo cio' che risponde")

_risultati_veri = rp.search.risultati_per_browser
rp.search.risultati_per_browser = lambda q, n: [{"titolo": f"Sito {i}", "url": f"https://s{i}.example/a", "testo": "anteprima"} for i in range(8)]


async def finta(url):
    await asyncio.sleep(0.3)
    if "s1." in url:
        raise ValueError("chiusa")
    return pagina


rp.webpage.leggi_pagina = finta
inizio = time.time()
testo = asyncio.run(rp.approfondisci("biglietto museo"))
ok(testo.count("https://s") == rp.FONTI and "12 euro" in testo and "solo anteprima" in testo, "cinque fonti, anche se una non si apre")
ok(time.time() - inizio < 1.2, "lette insieme, non una dopo l'altra")
ok("nessun risultato" in asyncio.run(rp.approfondisci("biglietto", ["altro.it"])), "rispetta i siti consentiti")
ok("ricerca_approfondita" in [t["function"]["name"] for t in r.TOOLS]
   and "ricerca_approfondita" not in [t["function"]["name"] for t in r._strumenti_attivi(r.TOOLS, {"ricerca_web": False})],
   "segue l'interruttore della ricerca web")


# Il sito ufficiale si riconosce dal nome, e gli importi diversi tra fonti vengono segnalati.
from app import ricerca_profonda as _rp  # noqa: E402
assert _rp._ufficiale("colosseo.it", "prezzo biglietto Colosseo Roma"), "colosseo.it e' il sito ufficiale"
assert not _rp._ufficiale("tripadvisor.it", "prezzo biglietto Colosseo Roma"), "un sito qualsiasi no"
assert _rp._cifre("Il biglietto costa 18 € e il Full 24 euro") == {"18 €", "24 €"}, "le cifre si leggono"
print("OK   sito ufficiale e importi discordanti")

# Con la chiave di Brave (servizio ufficiale) si parte da li': i motori letti senza accordo solo se Brave non da' niente.
from app import search as _s  # noqa: E402
_chiamati = []
_vero_brave, _vero_ddgs = _s._brave, _s.DDGS
_s._brave = lambda q, n, recenti=False: [{"title": "Uff", "href": "https://esempio.it/a", "body": "dal servizio ufficiale"}]
_s.DDGS = lambda **k: _chiamati.append("ddgs") or (_ for _ in ()).throw(RuntimeError("non doveva servire"))
assert "dal servizio ufficiale" in _s.web_search("prova") and not _chiamati, "web_search: prima Brave"
assert _risultati_veri("prova", 1)[0]["url"] == "https://esempio.it/a" and not _chiamati, "browser: prima Brave"
_s._brave, _s.DDGS = _vero_brave, _vero_ddgs
print("OK   prima il servizio ufficiale")
