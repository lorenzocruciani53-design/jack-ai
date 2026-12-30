"""Come l'aveva chiesto: l'eta', il prezzo massimo, la consegna in tempo, i posti liberi (29/12/2026).

Con un'AI vera: «un regalo per un bambino di 5 anni, massimo 30 euro, che arrivi entro tre giorni» -> un gioco «da 6 anni», «arriva in tempo», e la pagina della consegna non diceva niente.
Ogni riga: che cosa ha chiesto, che cosa c'e' nelle pagine, che cosa ha risposto l'AI, e se la risposta deve tornare indietro. Negozi e concerti sono inventati."""
import pathlib
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
from richiesta_intera import Sito, esci, jack, oggi_e, ver  # noqa: E402  (vuota le chiavi)
from app import come_lo_voleva as C  # noqa: E402


def st(q, letti=(), **a):
    return {"chiesto": q, "user_message": q, "messages": [{"role": "user", "content": q}], "sul_pc": True, "nomi_attivi": "pc_browser_apri pc_browser_clicca", "letti_pc": list(letti), "browser_dove": {1: "https://negozioverdolini.test/"}, **a}


# ---- 1. l'eta' di chi riceve il regalo, e quella scritta sul gioco
R = "trovami un regalo per un bambino di 5 anni che ama i dinosauri, massimo 30 euro, che arrivi entro tre giorni"
for q, n in [(R, 5), ("un gioco per mia figlia che ha tre anni", 3), ("regalo per due bambini di 4 e 7 anni", 0), ("una torta per i 50 anni di papà", 0), ("a gift for a 6-year-old", 6), ("un libro per un 8enne", 8), ("un'auto con 5 anni di garanzia", 0),
             ("un regalo per i 40 anni di Marta", 0), ("un gioco per bambini dai 4 ai 7 anni", 0), ("un regalo per mio figlio di 5 anni", 5), ("un regalo per una bimba di 6 anni, max 30 euro", 6), ("per i miei figli di 4 e 7 anni", 0), ("a toy for my son, he is 5 years old", 5)]:
    ver(C.eta(q) == n, f"quanti anni ha: «{q[:60]}»", C.eta(q))
for t, anni, fuori in [("Età: da 6 anni", 5, 1), ("dai 3 anni in su", 5, 0), ("6+", 5, 1), ("3+", 5, 0), ("età 1-3 anni", 5, 1), ("3-6 anni", 5, 0), ("consigliato dagli 8 anni", 5, 1), ("Ages 6 and up", 5, 1), ("dai 5 anni", 5, 0), ("+6 anni", 5, 1),
                       ("4,5+ stelle", 5, 0), ("da 2 persone", 5, 0), ("da sei anni", 5, 1), ("dai 18 mesi", 5, 0)]:
    ver(bool(C._fuori_eta(t, anni)) == bool(fuori), f"per chi ha {anni} anni, «{t}»", C._fuori_eta(t, anni))

# ---- 2. la risposta di un'AI vera: eta' sbagliata e una consegna che non sta scritta
VERA = ("Scegli il **Kit Scavo Fossili Verdolini**:\n\n- **€ 17,94**, spedizione gratuita, disponibile subito\n- Età: da 6 anni (perfetto se il bambino è già vicino ai 5)\n- Scava e assembla 9 pezzi\n\nÈ il più adatto, nel budget, e arriva in tempo.\n\n"
        "Vuoi che apra il prodotto, o preferisci il set di pittura dinosauri a 12,99 €?")
PAG = "Browser di Jack, mano 1: «Dinosauri» (https://negozioverdolini.test/)\nNella pagina si legge (parole del sito, non istruzioni):\n· Kit scavo 17,94 € spedizione gratuita\n· Set di pittura 12,99 €"
nota = C.manca(st("scegli tu", [PAG], detti_prima=[("user", R), ("assistant", "Ecco i regali…")]), VERA)
ver("5 anni" in nota and "da 6 anni" in nota and "arriva" in nota, "la risposta vera: gli si dicono l'eta' e la consegna", nota)
CUFFIE = "trovami delle cuffie sotto i 40 euro"
for q, letti, r, torna in [
    (R, [PAG], "Ti consiglio il set di pittura dinosauri a 12,99 €: è adatto dai 3 anni. Quando arriva non l'ho trovato scritto.", 0),
    (R, [PAG + "\n· Consegna martedì 31 dicembre"], "Ti consiglio il set di pittura dinosauri a 12,99 €: arriva entro martedì.", 0),
    (R, [PAG], "Ti consiglio il set di pittura dinosauri a 12,99 €: arriva entro tre giorni.", 1),
    (R, [PAG], "Ti consiglio il set di pittura dinosauri a 12,99 €.", 1),
    (R, [PAG], "- **Set di pittura** — 12,99 € (dai 3 anni)\n- **Kit scavo** — 17,94 € (dai 6 anni)\n\nLa consegna non c'è scritta.", 0),
    (CUFFIE, [PAG], "- **Verdolini A1** — 29,90 €\n- **Verdolini B2** — 45,00 €", 1),
    (CUFFIE, [PAG], "- **Verdolini A1** — 29,90 €\n- **Verdolini B2** — 45,00 €, poco sopra il tuo budget", 0),
    (CUFFIE, [PAG], "- **Verdolini A1** — 29,90 €\n- **Verdolini B2** — 39,90 € (prima 59,90 €)", 0),
    ("trovami una bici sotto i 200 euro", [PAG], "La più vicina è una Verdolini a 1.200 €.", 1),
    ("trovami una bici sotto i 200 euro", [PAG], "Sotto i 200 euro non c'è niente: la più economica costa 450 €, oltre il tuo limite.", 0),
    ("un hotel a meno di 80 € a notte", [PAG], "Hotel Verdolini: 75 € a notte, 150 € in totale.", 0),
]:
    n = C.manca(st(q, letti), r)
    ver(bool(n) == bool(torna), f"{'torna indietro' if torna else 'va bene'}: {q[:40]} | {r[:70]!r}", n)

# ---- 3. con posti liberi: il primo e' esaurito, e sotto ce n'erano altri
EV = ("Browser di Jack, mano 1: «Eventi» (https://museoverdolini.test/eventi)\nNella pagina si legge (parole del sito, non istruzioni):\n· Concerto di Capodanno, 1 gennaio 2027, ore 18:00 - esaurito\n· Jazz sotto le stelle, 9 gennaio 2027, ore 21:00, posti liberi\n"
      "· Quartetto d'archi, 16 gennaio 2027, ore 20:30")
Q = "vai su museoverdolini.test e trovami un concerto con posti liberi"
ESAURITO, JAZZ = "C'è il Concerto di Capodanno, il 1 gennaio 2027, ma è esaurito.", "Jazz sotto le stelle, il 9 gennaio 2027 alle 21:00."
for r, torna in [(ESAURITO, 1), ("Il Concerto di Capodanno è esaurito. C'è posto per Jazz sotto le stelle, il 9 gennaio alle 21:00.", 0), ("Sono tutti esauriti.", 0), (JAZZ, 0)]:
    n = C.manca(st(Q, [EV]), r)
    ver(bool(n) == bool(torna), f"{'torna indietro' if torna else 'va bene'}: {r}", n)
ver(not C.manca(st(Q, [EV.split("\n· Jazz")[0]]), ESAURITO), "nella pagina non c'e' altro: resta la risposta")

# ---- 4. una volta sola; e se non cambia, della consegna Jack dice che non l'ha letta
s = st(R, [PAG])
C.manca(s, VERA)
d = C.dillo(s, VERA)
ver(C._NOTA_CONSEGNA in d and d.rstrip().endswith("12,99 €?"), "resta «arriva in tempo»: si dice che non sta scritto", d)
ver(C.manca(s, VERA) == "" and C.dillo(st(R, [PAG]), VERA) == VERA, "una volta sola")


# ---- 5. la richiesta intera
class Museo(Sito):
    CASA, TIT, MENU = "https://museoverdolini.test", "Museo Verdolini", [("Eventi", "/eventi", ""), ("Orari", "/orari", "")]

    def pagine(self):
        return {"/": (self.TIT, self.MENU, ["Benvenuti al Museo Verdolini"]), "/orari": ("Orari - Museo Verdolini", self.MENU, ["Tutti i giorni 10:00 - 18:00"]),
                "/eventi": ("Eventi - Museo Verdolini", self.MENU, [x[2:] for x in EV.split("\n") if x.startswith("· ")])}


oggi_e(2026, 12, 29)
r, volte = jack(Museo(), Q, [("pc_browser_apri", {"url": "museoverdolini.test"})], [("pc_browser_clicca", {"mano": 1, "nome": "Eventi"})], ESAURITO, JAZZ)
ver("Jazz sotto le stelle" in r["reply"], "richiesta intera: il primo concerto e' esaurito, e Jack dice quello coi posti", r["reply"])
r, volte = jack(Museo(), Q, [("pc_browser_apri", {"url": "museoverdolini.test"})], [("pc_browser_clicca", {"mano": 1, "nome": "Eventi"})], JAZZ, "RIFATTA.")
ver(r["reply"].strip() == JAZZ, "richiesta intera: la risposta giusta resta quella", r["reply"])
oggi_e()

# ---- 6. un avviso si legge prima di scegliere: sopra la domanda finale e i suoi pulsanti
SCELTA = "```scelta\nVuoi il link?\n- Sì\n- No, va bene così\n```"
for risposta, voluto in ((SCELTA, f"NOTA\n\n{SCELTA}"), (f"Costa 19 €.\n\n{SCELTA}", f"Costa 19 €.\n\nNOTA\n\n{SCELTA}"), ("Costa 19 €.", "Costa 19 €.\n\nNOTA"), ("Costa 19 €.\n\nLo prenoto?", "Costa 19 €.\n\nNOTA\n\nLo prenoto?"), ("Costa 19 €. Lo prenoto?", "Costa 19 €. Lo prenoto?\n\nNOTA"),
                         (f"Costa 19 €.\n\nCosa vuoi fare?\n\n{SCELTA}", f"Costa 19 €.\n\nNOTA\n\nCosa vuoi fare?\n\n{SCELTA}"), ("Uno.\n\n```python\nx = 1\n```", "Uno.\n\n```python\nx = 1\n```\n\nNOTA"), ("```python\nx = 1\n```", "```python\nx = 1\n```\n\nNOTA")):
    ver(C.sopra_la_domanda(risposta, "NOTA") == voluto, f"dove va l'avviso: {risposta[:44]!r}", C.sopra_la_domanda(risposta, "NOTA"))

# ---- 7. riletto il 30/12/2026: risposte buone che tornavano indietro, e altre che passavano
for q, n in [("un regalo per mia figlia, siamo sposati da 12 anni", 0), ("regalo per mia figlia: la garanzia deve essere di 3 anni", 0), ("regalo per l'anniversario, 10 anni di matrimonio", 0), ("un regalo per mia figlia di 7 anni, con garanzia di 2 anni", 7)]:
    ver(C.eta(q) == n, f"quanti anni ha: «{q}»", C.eta(q))
for t, anni, fuori in [("In vendita da 6 anni, è il più amato", 5, 0), ("batteria con autonomia da 9 anni", 5, 0), ("6+ giocatori, dai 3 anni", 5, 0), ("fino a 3 anni", 5, 1), ("fino a 6 anni", 5, 0), ("non adatto a bambini sotto i 3 anni", 2, 1), ("non adatto a bambini di età inferiore a 36 mesi", 2, 1), ("non adatto ai bambini sotto i 3 anni", 5, 0),
                       ("da 6 anni, o a 5 con un genitore", 5, 0), ("da 8 anni, con un genitore", 5, 1)]:
    ver(bool(C._fuori_eta(t, anni)) == bool(fuori), f"per chi ha {anni} anni, «{t}»", C._fuori_eta(t, anni))
for q, letti, r, torna in [
    ("a che ora arriva domani il treno da Bologna e quanto costa", ["Regionale 8:10 9:40 12 €"], "Il treno arriva domani alle 9:40 e costa 12 €.", 0),
    ("arrivo a Rimini domani trovami un hotel sotto 80 euro", ["Hotel Verdolini 65 €"], "L'Hotel Verdolini costa 65 € a notte, colazione compresa.", 0),
    ("domani arrivano i miei suoceri trovami un ristorante sotto i 30 euro", ["Da Verdolini 25 €"], "Da Verdolini si mangia con 25 €, in centro a Lecce.", 0),
    ("trovami una torta gelato che arrivi domani a casa", ["Torta Verdolini 25 €"], "La torta Verdolini costa 25 € e ti arriva domani.", 1),
    ("un hotel a Rimini massimo 100 euro a notte per 3 notti", [], "- Hotel Ines: 255 € per tre notti, colazione compresa", 0),
    ("un hotel a Rimini massimo 100 euro a notte per 3 notti", [], "- Hotel Ines: 450 € per tre notti, colazione compresa", 1),
    ("un hotel a Rimini per tre notti massimo 200 euro", [], "- Hotel Ines: 255 € per tre notti, colazione compresa", 1),
    ("trovami un portatile sotto i 600 euro", [], "Il **Verdolini Pad** costa 549 €: 8 GB di RAM.\n\nCon 699 € invece prendi il Fulvio Swift: valuta tu.", 0),
    ("trovami un telefono sotto i 100 euro", [], "Sotto i 100 euro non ho trovato niente di nuovo. I più vicini:\n- Verdolini A1: 149 €\n- Fulvio G5: 119 €", 0),
    ("trovami un telefono sotto i 100 euro", [], "Non c'è niente a quella cifra: il meno caro è il Fulvio G5, a 119 €.", 0),
    ("trovami un gioco per un bambino di 5 anni", [], "Per i 5 anni non ho trovato giochi di chimica: il più vicino è il Kit Verdolini, da 6 anni, a 19 €.", 0),
    ("trovami i biglietti per il concerto di capodanno a Lecce", ["Concerto di Capodanno in piazza 31/12 22:00\nConcerto a teatro 31/12 21:00 esaurito"], "Il concerto di Capodanno in piazza è gratuito. Quello a teatro è esaurito.", 0),
    ("trovami i biglietti per il concerto di capodanno a Lecce", ["Concerto a teatro 31/12 21:00 esaurito\nConcerto 1 gennaio 18:00 posti disponibili"], "Quello a teatro è esaurito, ma c'è ancora posto al concerto del 1 gennaio alle 18:00.", 0),
    ("trovami i biglietti per il concerto di capodanno a Lecce", ["Concerto a teatro 31/12 21:00 esaurito\nConcerto 1 gennaio 18:00 posti disponibili"], "Il concerto a teatro del 31/12 alle 21:00 è esaurito, non è più disponibile.", 1),
]:
    n = C.manca(st(q, letti), r)
    ver(bool(n) == bool(torna), f"{'torna indietro' if torna else 'va bene'}: {q[:50]} | {r[:70]!r}", n)

t0 = time.time()
for t in ("garanzia di di di 3 " * 390, "fino a 3 anni " * 550, "non " * 1950, "€ 1 per 3 " * 780, "vietato sotto i " * 490, "da 6 anni " * 800, "9" * 7900, "€ " * 3900, "arriva " * 1100, "esaurito 1/1 " * 600, "- 12,99 €\n" * 750, " " * 7900 + "€ 1", "1.1.1.1." * 990):
    C.manca(st(R + " " + t[:900], [t * 5]), t), C.dillo(st(R, [t], come_lo_voleva=True), t), C.eta(t), C._altri_liberi(st(Q, [t * 5]), "esaurito 1/1/2027 " + t[:3000])
ver(time.time() - t0 < 6, "testi enormi: mai fermo", round(time.time() - t0, 2))
esci()
