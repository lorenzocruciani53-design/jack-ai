"""Jack lavora nel browser suo, mai in quello dell'utente (28/12/2026: «il browser ha usato il mio, non il suo»). Solo regole: niente AI e niente browser."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import chi_paga, lavoro_pc as L, lo_fa_jack  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


# ---- un sito da aprire: nel browser di Jack, se c'e' da farci qualcosa
for frase, cosa, suo in (("Vai su trattoria-verdolini.it e prenota un tavolo per 4", "trattoria-verdolini.it", True), ("apri il sito della trattoria e dimmi gli orari", "trattoria-verdolini.it", True), ("Fammi vedere sullo schermo quanto costa su scarpe-verdolini.it", "scarpe-verdolini.it", True),
                         ("guidami a mettere Wikipedia in inglese", "https://en.wikipedia.org/wiki/Main_Page", True), ("fammi vedere quanto costa un abbonamento a Spotify", "https://www.spotify.com/it/premium/", True), ("cercami un video di gattini su YouTube", "https://www.youtube.com/results?search_query=gattini", True),
                         ("mostrami il sito di Verdolini", "https://verdolini.it", True), ("che orari fa la posta di Rimini", "https://www.poste.it/cerca", True),
                         ("Apri il sito trattoria-verdolini.it", "trattoria-verdolini.it", False), ("Apri trattoria-verdolini.it", "trattoria-verdolini.it", False), ("apri YouTube", "https://www.youtube.com", False), ("Apri subito.it in Chrome e cerca una bici", "https://subito.it", False),
                         ("mostrami il sito di Verdolini su Chrome", "verdolini.it", False), ("Apri gmail.com e cerca la mail di Conti", "https://mail.google.com", False), ("metti su spotify la mia playlist", "https://open.spotify.com", False), ("manda un messaggio a Mario su WhatsApp", "https://web.whatsapp.com", False),
                         ("apri localhost:3000 e guarda se va", "http://localhost:3000", False)):
    ver(bool(L.nel_browser_di_jack(frase, cosa)) == suo, f"«{frase}»: {'nel suo' if suo else 'dove vuole l utente'}", L.nel_browser_di_jack(frase, cosa))

# ---- il browser dell'utente, preso per lavorarci
for frase, nome, a, fermo in (("fammi vedere quanto costa un abbonamento a Spotify", "pc_apri", {"cosa": "chrome"}, True), ("cercami un treno", "pc_apri", {"cosa": "Microsoft Edge"}, True), ("cercami un treno", "pc_comando", {"comando": "start chrome https://www.trenitalia.com"}, True),
                              ("cercami un treno", "pc_comando", {"comando": 'Start-Process "https://www.trenitalia.com"'}, True), ("apri Chrome", "pc_apri", {"cosa": "Google Chrome"}, False), ("apri il browser", "pc_apri", {"cosa": "browser"}, False),
                              ("apri il sito che hai fatto", "pc_comando", {"comando": "start http://localhost:3000"}, False), ("apri il sito", "pc_comando", {"comando": "start index.html"}, False), ("apri la calcolatrice", "pc_apri", {"cosa": "calcolatrice"}, False),
                              ("prova la pagina", "pc_comando", {"comando": "start chrome C:/x/pagina.html"}, False), ("che ore sono", "pc_comando", {"comando": "date"}, False)):
    ver(bool(L.il_suo_browser(frase, nome, a)) == fermo, f"«{frase}» con {a}: {'fermato' if fermo else 'va'}", L.il_suo_browser(frase, nome, a))
ver("pc_browser_apri" in L.il_suo_browser("cercami un treno", "pc_apri", {"cosa": "chrome"}), "e gli si dice dove lavorare", L.il_suo_browser("cercami un treno", "pc_apri", {"cosa": "chrome"}))

# ---- quello che si guarda in rete
for frase, url in (("fammi vedere quanto costa un abbonamento a Spotify", "https://www.spotify.com/it/premium/"), ("guidami a vedere quanto costa Netflix", "https://www.netflix.com/"), ("fammi vedere gli orari di Trenitalia", "https://www.trenitalia.com/"), ("mostrami le tariffe di Enel", "https://www.enel.it/")):
    ver(lo_fa_jack.da_guardare(frase) == url and lo_fa_jack.sul_web(frase) and lo_fa_jack.in_rete(frase), f"«{frase}»: dritto nel suo sito", lo_fa_jack.da_guardare(frase))
for frase in ("fammi vedere il mio abbonamento Netflix", "mostrami i prezzi del mio listino", "fammi vedere quanto costa Spotify nel mio excel", "fammi vedere quanto costa la PlayStation 5"):
    ver(not lo_fa_jack.da_guardare(frase) and not lo_fa_jack.sul_web(frase), f"«{frase}»: roba sua, o un sito che non si sa", lo_fa_jack.da_guardare(frase))

# ---- come lo racconta: la pagina e' nel browser di Jack
aperta = {"browser_dove": {"1": "https://www.verdolini.it/"}, "chiesto": "fammi entrare nel sito", "fatti_pc": [("pc_browser_apri", "{}", "ok")]}
detto = L.nel_suo_browser(aperta, "Entra tu nella finestra di Chrome sul tuo PC, poi dimmelo.")
ver("Chrome" not in detto and "nella pagina aperta nel browser di Jack" in detto, "non lo manda a cercare una finestra che non c'e'", detto)
for stato in ({}, {**aperta, "chiesto": "aprilo in Chrome"}, {**aperta, "fatti_pc": [("pc_apri", "{}", "ok")]}):
    ver("finestra di Chrome" in L.nel_suo_browser(stato, "Guarda nella finestra di Chrome."), "se c'e' davvero, resta detta cosi'", stato)

# ---- «Acquista online» porta a scegliere il giorno: si paga dopo
for nome, finestra, cassa in (("Acquista online", "Biglietti | Uffizi", False), ("Acquista biglietti", "Museo", False), ("Compra i biglietti", "", False), ("Buy tickets", "", False), ("Acquista biglietti 58 €", "", True), ("Acquista biglietti", "Checkout", True), ("Acquista ora", "", True), ("Acquista", "", True),
                              ("Compra ora", "", True), ("Acquista il biglietto", "Riepilogo ordine", True)):
    ver(bool(chi_paga.paga(nome, finestra, "pulsante", "browser")) == cassa, f"«{nome}» in «{finestra}»: {'resta un clic dell utente' if cassa else 'lo preme Jack'}")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
