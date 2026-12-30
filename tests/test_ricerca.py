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
# I siti dei Comuni: il nome sta dopo «comune», e «comune» non vuol dire che sia quello giusto (23/12/2026).
assert _rp._ufficiale("comune.valfresca.bo.it", "quando si paga la tari a Valfresca 2026"), "il Comune di cui si parla e' ufficiale"
assert not _rp._ufficiale("comune.altopoggio.bo.it", "orari del comune di Valfresca"), "un altro Comune no"
from datetime import datetime as _dt, timedelta as _td  # noqa: E402
_anno = (_dt.now() - _td(days=60)).year   # come fa Jack: a gennaio e febbraio la pagina dell'anno appena finito vale ancora
_pagine = [{"titolo": f"Mensa {_anno - 2}: tariffe", "url": f"https://www.comune.valfresca.bo.it/archivio/mensa-{_anno - 2}", "testo": ""},
           {"titolo": "La mensa di Valfresca costa troppo", "url": "https://www.giornalino.it/mensa", "testo": ""},
           {"titolo": f"Mensa {_anno - 1}: tariffe", "url": f"https://www.comune.valfresca.bo.it/archivio/mensa-{_anno - 1}", "testo": ""},
           {"titolo": f"Mensa {_anno}/{_anno + 1}", "url": "https://www.comune.valfresca.bo.it/scuola/mensa", "testo": ""}]
_quali = lambda domanda: [p["url"].rsplit("/", 1)[-1] for p in _rp._scegli(_pagine, domanda, None)]
assert _quali("quanto costa la mensa a Valfresca")[0] == "mensa" and f"mensa-{_anno}" not in _quali("quanto costa la mensa a Valfresca"), _quali("quanto costa la mensa a Valfresca")
assert _quali(f"quanto costava la mensa a Valfresca nel {_anno - 2}")[0] == f"mensa-{_anno - 2}", "se si chiede di un anno passato, vale la sua pagina"
print("OK   prima la pagina di quest'anno, anche se il sito e' uno solo")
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

# Riletto il 30/12/2026: i risultati giusti che lo scrivono in un altro modo non si buttano, e quelli a caso si'.
_r = lambda *t: [{"title": x, "body": "", "href": "https://esempio.it/a"} for x in t]  # noqa: E731
for _q, _t, _quanti in (("ps5 prezzo", ("PlayStation 5 Slim 449 €", "Sony PlayStation 5 Digital", "Offerte console PlayStation"), 3), ("Rome weather tomorrow", ("Meteo Roma domani", "Che tempo fa a Roma", "Previsioni Lazio"), 3), ("where is Florence cathedral", ("Duomo di Firenze", "Firenze, come arrivare", "Cattedrale di Firenze"), 3),
                        ("meteo Lecce domani", ("Previsioni del tempo Lecce", "Lecce: sole e vento", "Il tempo a Lecce"), 3), ("ps5 prezzo", ("Free online games", "Microsoft Support", "Zhihu question"), 0), ("orari biblioteca Verdolini Lecce", ("Free online games", "Microsoft Support", "Zhihu question"), 0)):
    assert len(_s.in_tema(_q, _r(*_t))) == _quanti, f"in tema: «{_q}» → {_quanti}"
print("OK   «ps5» e «PlayStation 5» sono la stessa cosa")

# 28/12/2026: Brave, nella pagina pubblica, al posto degli indirizzi mette un codice. Dieci risultati, e nessuno che si potesse aprire.
_giri = []


class _Finti:
    def __init__(self, **_k):
        pass

    def text(self, q, max_results=10, timelimit=None, backend="auto", **_k):
        _giri.append((backend, timelimit))
        if backend != "yahoo":
            return [{"title": "Comune", "href": "/go/v1/abc", "body": "carta d'identita'"}, {"title": "Senza", "href": "", "body": "x"}]
        return [{"title": "Comune di Verdolini", "href": "https://www.comune.verdolini.it/carta", "body": "carta d'identita'"}]


_s._brave, _s.DDGS = (lambda *a, **k: []), _Finti
_trovato = _s.web_search("carta d'identita' Verdolini")
assert "https://www.comune.verdolini.it/carta" in _trovato and "/go/v1/" not in _trovato, "solo indirizzi che si aprono"
assert all("brave" not in b and "," not in b and b != "auto" for b, _t in _giri) and "yahoo" in [b for b, _t in _giri], f"i motori: {_giri}"
assert "brave" not in _s._MOTORI, "nemmeno nella ricerca veloce"
_giri.clear()
_pc = _s.risultati_per_browser("carta d'identita' Verdolini", 5)
assert _pc and all(str(r.get("url")).startswith("https://") for r in _pc) and all("brave" not in b and b != "auto" for b, _t in _giri), f"e nemmeno nel browser del PC: {_pc} {_giri}"
_s._brave, _s.DDGS = _vero_brave, _vero_ddgs
print("OK   solo pagine che si possono aprire")

# 30/12/2026: da certi computer i motori, invece di dire di no, danno pagine a caso: per «materasso matrimoniale offerta» arrivavano righelli e siti per adulti. Quelle si buttano; e se erano tutte cosi' non e' «nessun risultato».
def _p(titolo, url, testo=""):
    return {"title": titolo, "href": url, "body": testo}


CERCA = "materasso matrimoniale offerta"
A_CASO = [_p("Righello da cucito 30 cm", "https://www.merceria.test/righello", "In plastica trasparente"), _p("Cerniere e bottoni", "https://www.merceria.test/bottoni"), _p("Solitario online", "https://www.giochi.test/solitario")]
ADULTI = [_p("Materasso e amiche", "https://www.xvideos.test/1", "materasso matrimoniale")]
BUONI = [_p("Materassi matrimoniali in memory", "https://www.letti.test/memory", "Da 249 €"), _p("Rete e materasso", "https://www.casa.test/letti")]
_storti = [(q, len(r)) for q, dati, quanti in (
    (CERCA, A_CASO, 0), (CERCA, ADULTI, 0), (CERCA, BUONI + A_CASO, 5), (CERCA, BUONI[:1] + A_CASO, 1), (CERCA, BUONI + ADULTI, 2), (CERCA, [], 0),
    ("MATERASSI", BUONI, 2), ("caffè a Lecce", [_p("I caffe storici del centro", "https://www.bar.test/")], 1), ("ford escort ricambi", [_p("Ricambi Ford Escort", "https://www.escort-ricambi.test/")], 1),
    ("amazon", [_p("Le offerte di oggi", "https://www.amazon.test/offerte")], 1), ("migliori offerte online", A_CASO, 3), ("погода в москве", A_CASO, 3), ("", A_CASO, 3), (None, A_CASO, 3)) if len(r := _s.in_tema(q, list(dati))) != quanti]
ok(not _storti, f"in_tema: le pagine a caso si buttano, le buone restano tutte {_storti or ''}")


class _Motori:
    """dati: per ogni volta che si chiede a Yahoo la lista che da', o None se non trova niente. Gli altri motori non trovano mai niente."""
    dati, giri = [], []

    def __init__(self, **_k):
        pass

    def text(self, q, max_results=10, timelimit=None, backend="", **_k):
        if backend != "yahoo":
            raise RuntimeError("No results found.")
        self.giri.append(timelimit)
        d = self.dati[min(len(self.giri), len(self.dati)) - 1]
        if d is None:
            raise RuntimeError("No results found.")
        return list(d)


def _coi_motori(che, *dati):
    _Motori.dati = dati
    _Motori.giri.clear()
    prima = _s._brave, _s.DDGS, _s._PAUSA, rp.search.risultati_per_browser
    _s._brave, _s.DDGS, _s._PAUSA, rp.search.risultati_per_browser = (lambda *a, **k: []), _Motori, 0, _risultati_veri
    try:
        return che()
    finally:
        _s._brave, _s.DDGS, _s._PAUSA, rp.search.risultati_per_browser = prima


NESSUNO, ROTTI = "(nessun risultato trovato", "la ricerca sul web adesso non funziona"
for _dati, _atteso, _che in (([A_CASO], ROTTI, "tutte a caso: i motori non funzionano"), ([ADULTI], ROTTI, "solo siti per adulti: lo stesso"), ([A_CASO, []], ROTTI, "a caso, e poi niente: lo stesso"), ([A_CASO, None], ROTTI, "a caso, e poi nessuna risposta"),
                             ([[_p("Materasso", "/go/v1/abc")]], ROTTI, "indirizzi che non si aprono"), ([None], ROTTI, "non rispondono"), ([[]], ROTTI, "liste vuote: lo stesso"), ([A_CASO, BUONI], "https://www.letti.test/memory", "al secondo giro quelle buone")):
    _r = _coi_motori(lambda: _s.web_search(CERCA), *_dati)
    ok(_atteso in _r and NESSUNO not in _r and "merceria" not in _r and "xvideos" not in _r, f"{_che}: {_r[:120]}")
ok("nessun risultato:" not in (_r := _coi_motori(lambda: asyncio.run(rp.approfondisci(CERCA)), A_CASO)) and ROTTI in _r, f"e la ricerca approfondita lo stesso: {_r[:120]}")
ok(_coi_motori(lambda: _risultati_veri(CERCA, 5), A_CASO) == [] == _coi_motori(lambda: _s.risultati_subito(CERCA, 5), A_CASO), "nemmeno nel browser del PC, ne' prima della risposta")
_coi_motori(lambda: _s.web_search("sciopero treni stasera"), None)
ok(set(_Motori.giri) == {"w", None} and _Motori.giri == sorted(_Motori.giri, key=lambda x: x is None), f"«stasera»: prima l'ultima settimana, poi senza limiti {_Motori.giri}")
