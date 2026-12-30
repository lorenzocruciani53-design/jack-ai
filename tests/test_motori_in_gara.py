"""Una ricerca sul web restava ferma 12 secondi, a volte 27, perche' uno dei motori non rispondeva, e una su otto finiva con «i motori non rispondono» mentre un altro le pagine le dava in tre (30/12/2026).
Adesso si chiede a tutti insieme e vale il primo che risponde con pagine che c'entrano. Motori finti, senza rete."""
from __future__ import annotations

import os
import pathlib
import sys
import threading
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", BRAVE_API_KEY="")
from app import config, search as S  # noqa: E402

assert not config.SUPABASE_URL and not config.BRAVE_API_KEY
fatte = giuste = 0
S._PAUSA = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


class TimeoutException(Exception):
    pass


def pagine(n, sito="buono", parola="traghetto Olbia"):
    return [{"title": f"{parola} {i}", "href": f"https://{sito}{i}.test/", "body": f"{parola}: partenza numero {i}"} for i in range(n)]


CASO = [{"title": "Righelli per cucire", "href": f"https://righelli{i}.test/", "body": "sewing rulers"} for i in range(8)]
NIENTE = RuntimeError("No results found.")
chiesti, chiave = [], threading.Lock()


def motori(**come):
    """come: motore -> elenco di risposte, una per volta (l'ultima resta). Ogni risposta: (secondi, risultati o guasto)."""
    chiesti.clear()

    class Finto:
        def __init__(self, timeout=None, **_k):
            self.timeout = timeout

        def text(self, q, max_results=10, timelimit=None, backend="", region=""):
            with chiave:
                volta = sum(b == backend for b, _l in chiesti)
                chiesti.append((backend, timelimit))
            risposte = come.get(backend, [(0, NIENTE)])
            secondi, cosa = risposte[min(volta, len(risposte) - 1)]
            time.sleep(min(secondi, self.timeout or 99))
            if isinstance(cosa, Exception):
                raise cosa
            return [dict(r) for r in cosa][:max_results]
    S.DDGS = Finto


def misura(f, *a, **k):
    t = time.perf_counter()
    r = f(*a, **k)
    return r, time.perf_counter() - t


vero, Q = S.DDGS, "traghetto Olbia agosto"
try:
    # ---- uno muto non fa aspettare gli altri
    S._a_riposo.clear()
    motori(yahoo=[(0.05, pagine(8))], duckduckgo=[(4, TimeoutException("operation timed out"))])
    r, quanto = misura(S.web_search, Q)
    ver(r.count("(https://buono") == 5 and quanto < 1.5, "vale il primo che risponde", (quanto, r))
    r, quanto = misura(S.risultati_subito, Q)
    ver(len(r) == 8 and quanto < 1.5, "anche per chi sta aspettando la risposta", (quanto, r))
    r, quanto = misura(S.risultati_per_browser, Q, 6)
    ver(len(r) == 6 and quanto < 1.5, "e per la pagina di ricerca del browser", (quanto, r))

    # ---- il primo dice «niente» per capriccio: glielo si richiede, senza aspettare quello muto
    S._a_riposo.clear()
    motori(yahoo=[(0, NIENTE)] * 4 + [(0, pagine(6))], duckduckgo=[(3, TimeoutException("operation timed out"))])
    r, quanto = misura(S.web_search, Q)
    ver("https://buono0.test/" in r and quanto < 1.5 and sum(b == "yahoo" for b, _l in chiesti) == 5, "quattro «niente» e poi le pagine", (quanto, chiesti, r))

    # ---- chi non ha risposto in tempo riposa, e dopo un po' ci si riprova
    S._a_riposo.clear()
    motori(yahoo=[(0.3, pagine(1))], duckduckgo=[(0.05, TimeoutException("operation timed out"))])
    S.web_search(Q)
    ver("duckduckgo" in S._a_riposo and "yahoo" not in S._a_riposo, "riposa quello muto", S._a_riposo)
    motori(yahoo=[(0, pagine(6))])
    S.web_search(Q)
    ver("duckduckgo" not in [b for b, _l in chiesti] and "yahoo" in [b for b, _l in chiesti], "e intanto non lo si chiama", chiesti)
    S._a_riposo["duckduckgo"] = time.monotonic() - 1
    motori(yahoo=[(0.1, pagine(6))])
    S.web_search(Q)
    ver("duckduckgo" in [b for b, _l in chiesti], "passato il riposo si richiama", chiesti)
    S._a_riposo.clear()
    motori(yahoo=[(0, TimeoutException("operation timed out"))], duckduckgo=[(0.1, pagine(6))])
    ver("https://buono0.test/" in S.web_search(Q) and "yahoo" not in S._a_riposo, "il primo non riposa mai: senza di lui possono non restarne", S._a_riposo)

    # ---- pagine a caso: non sono una risposta, e se le danno tutti si dice che non funziona
    S._a_riposo.clear()
    motori(yahoo=[(0, CASO)], startpage=[(0.1, pagine(5, "giusto"))])
    ver("https://giusto0.test/" in (r := S.web_search(Q)) and "righelli" not in r, "a caso il primo, giuste il terzo", r)
    motori(yahoo=[(0, CASO)], duckduckgo=[(0, CASO)])
    ver(S.web_search(Q) == S.NON_RISPONDONO and S.NON_RISPONDONO.startswith("Errore:") and "Non e' «nessun risultato»" in S.NON_RISPONDONO, "tutti a caso: non e' «nessun risultato»", S.web_search(Q))
    motori()
    r, quanto = misura(S.web_search, Q)
    ver(r == S.NON_RISPONDONO and quanto < 1.5 and S.risultati_subito(Q) == [] and S.risultati_per_browser(Q) == [], "nessuno ha niente", (quanto, r))

    # ---- quello con l'archivio piu' povero vale solo se gli altri non hanno niente
    motori(yahoo=[(0.3, pagine(6))], mojeek=[(0, pagine(6, "povero"))])
    ver("https://buono0.test/" in (r := S.web_search(Q)) and "povero" not in r, "si aspetta quello buono", r)
    motori(mojeek=[(0, pagine(6, "povero"))])
    ver("https://povero0.test/" in S.web_search(Q), "ma da solo va bene")

    # ---- pochi risultati: si aspettano gli altri un paio di secondi, e si mettono insieme
    motori(yahoo=[(0, pagine(2))], startpage=[(0.3, pagine(2, "altro"))])
    r = S.web_search(Q)
    ver("https://buono1.test/" in r and "https://altro1.test/" in r, "due e due fanno quattro", r)
    motori(yahoo=[(0, pagine(1))], duckduckgo=[(9, pagine(6, "tardi"))])
    r, quanto = misura(S.web_search, Q)
    ver("https://buono0.test/" in r and quanto < 4, "ma non per sempre", (quanto, r))

    # ---- «oggi»: prima l'ultima settimana, poi tutte
    S._a_riposo.clear()

    class Recenti:
        def __init__(self, **_k):
            pass

        def text(self, q, timelimit=None, **_k):
            chiesti.append(("", timelimit))
            if timelimit:
                raise NIENTE
            return pagine(5)
    S.DDGS = Recenti
    chiesti.clear()
    ver("https://buono0.test/" in S.web_search("traghetto Olbia oggi") and chiesti[0][1] == "w" and chiesti[-1][1] is None, "prima le pagine fresche", chiesti)

    # ---- i titoli e i testi incollati uno all'altro
    uno, due, tre = "Ultimo Tickets - TicketOne", "Ultimo Roma 2027 biglietti | prezzi", "Ultimo su fanSALE - Acquista e vendi"
    testi = ["Acquista i biglietti ufficiali per Ultimo.", "Biglietti, date e prevendita a Roma nel 2027.", "Rivendi il tuo biglietto su fanSALE."]
    incollati = [{"title": uno + due + tre, "href": "https://a.test/", "body": " ".join(testi)}, {"title": due, "href": "https://b.test/", "body": testi[1]}, {"title": tre, "href": "https://c.test/", "body": testi[2]}]
    r = S._scolla(incollati)
    ver([x["title"] for x in r] == [uno, due, tre] and [x["body"] for x in r] == testi and incollati[0]["title"] == uno + due + tre, "ognuno il suo", r)
    normali = [{"title": "Orari Museo Egizio di Torino", "href": "https://a.test/", "body": "x"}, {"title": "Museo Egizio di Torino", "href": "https://b.test/", "body": "y"}, {"title": None, "href": "https://c.test/"}]
    ver([x.get("title") for x in S._scolla(normali)] == [x["title"] for x in normali], "un titolo che ne contiene un altro resta com'e'", S._scolla(normali))
    ver(S._scolla([]) == [], "senza risultati niente")
finally:
    S.DDGS = vero

print(f"{giuste}/{fatte}")
sys.stdout.flush()
os._exit(giuste != fatte)   # i motori finti che dormono non si aspettano
