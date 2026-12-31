"""«hotel Rimini 2 gennaio», «ristoranti pesce Lecce»: scritte come in un motore di ricerca, dentro a Jack Code (31/12/2026).

Nella chat normale partivano già da sole (test_due_parole.py). In Jack Code invece l'AI le prendeva per l'inizio di un discorso: chiedeva «che cosa ti serve?», mandava a cercare su Google Maps, o dava ristoranti e telefoni a memoria.
Adesso: per alberghi, case e treni la pagina giusta si apre subito, le altre l'AI le riceve anche per intero, e se risponde a memoria la ricerca la fa l'app. Una cosa delicata o un nome di persona non si tocca. Tutto finto: niente rete, niente browser, niente AI.

    python tests/test_domande_corte_code.py
"""
from richiesta_intera import FATTI, Sito, esci, jack, oggi_e, ver   # prima di app: spegne il database

from app import search

oggi_e(2026, 12, 30, 18)
TROVATO = ("- Ristorante Verdolini: pesce fresco a Lecce, via Porto 12, tel. 0832 000000, chiuso il lunedì (https://verdolini.test/pesce)\n"
           "- Osteria del Faro: cucina di mare a Lecce, via Riva 7, tel. 0832 111111 (https://faro.test/)")
CERCATE = []


def trova(query, *_a, **_k):
    CERCATE.append(query)
    return TROVATO


search.web_search = trova


class Vuoto(Sito):
    CASA, TIT, MENU = "https://sitovero.test", "Sito", []

    def pagine(self):
        return {"/": ("Risultati", [("Aurora", "/aurora", "")], ["Hotel Aurora 72 €", "Via Porto 12"])}


def chiede(testo, *mosse):
    """(la risposta, che cosa ha letto l'AI al primo giro, gli indirizzi aperti, quante volte ha parlato l'AI)"""
    CERCATE.clear(), FATTI.clear()
    r, volte = jack(Vuoto(), testo, *(mosse or ("Ecco che cosa ho trovato: Hotel Aurora a 72 €.",) * 2))
    letto = [str(m["content"]) for m in volte[0] if m["role"] == "user"][-1] if volte else ""
    return r["reply"], letto, [d for che, d in FATTI if che == "browser_apri"], volte


print("== la pagina giusta si apre da sola, prima ancora che l'AI parli")
for testo, pezzi in (("hotel Rimini 2 gennaio", ("booking.com", "ss=Rimini", "checkin=2027-01-02", "checkout=2027-01-03")), ("bilocale affitto Bologna", ("immobiliare.it", "affitto", "bologna")),
                     ("treni Lecce Roma domani", ("lefrecce.it", "departureStation=Lecce", "arrivalStation=Roma", "departureDate=31-12-2026"))):
    risposta, letto, aperti, volte = chiede(testo)
    ver(len(aperti) == 1 and all(p in aperti[0] for p in pezzi), f"«{testo}»", aperti)

print("== le altre le riceve anche per intero")
for testo, intera in (("ristoranti pesce Lecce", "trovami ristoranti pesce a Lecce"), ("idraulico Lecce", "trovami idraulico a Lecce"), ("gommista Lecce", "trovami gommista a Lecce"), ("hotel Rimini 2 gennaio", "trovami hotel a Rimini 2 gennaio")):
    risposta, letto, aperti, volte = chiede(testo)
    ver(letto.startswith(testo) and intera in letto, f"«{testo}» vuol dire «{intera}»", letto[-300:])
    ver("motore di ricerca" not in risposta and "Vuol dire" not in risposta and "Cercalo tu" not in risposta, "  e la spiegazione non si legge nella risposta", risposta)

print("== una cosa delicata, un nome, una frase intera: niente aggiunte e niente pagine aperte da sole")
for testo in ("farmaci pressione alta", "psichiatra Lecce", "ansia notte", "dentista Verdolini Lecce", "foto Ines Verdolini", "volantino hotel Rimini", "hotel Rimini per il funerale di Fulvio", "ciao"):
    risposta, letto, aperti, volte = chiede(testo)
    ver("Vuol dire" not in letto and not [a for a in aperti if "Fulvio" in a or "Verdolini" in a or "funerale" in a], f"«{testo}» resta com'è", (letto[-200:], aperti))

print("== risponde a memoria, o rimanda a Google: la ricerca la fa l'app")
A_MEMORIA = "Ecco alcuni ristoranti di pesce a Lecce:\n- **Trattoria Inventata**, via Finta 1, 0832 999999\n- **Osteria Mai Vista**, via Finta 2, 0832 888888"
VERA = "Ecco dove mangiare pesce a Lecce:\n- **Ristorante Verdolini**, via Porto 12, 0832 000000, chiuso il lunedì\n- **Osteria del Faro**, via Riva 7, 0832 111111"
for prima in (A_MEMORIA, "A Lecce ci sono diversi ristoranti di pesce: per trovarne uno guarda su Google Maps o su PagineGialle."):
    risposta, letto, aperti, volte = chiede("ristoranti pesce Lecce", prima, VERA, VERA)
    ver(CERCATE and "lecce" in CERCATE[0].lower() and "pesce" in CERCATE[0].lower(), f"dopo «{prima[:45]}…» cerca da sola", CERCATE)
    ver(any(m["role"] == "tool" and "0832 000000" in str(m["content"]) for m in volte[-1]), "  l'AI legge quello che è stato trovato davvero")
    ver("0832 000000" in risposta and "Inventata" not in risposta and "Google Maps" not in risposta and "non li ho letti" not in risposta, "  e la risposta ha i dati veri", risposta)

esci()
