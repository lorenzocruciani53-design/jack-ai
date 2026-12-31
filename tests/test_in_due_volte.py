"""«Che film danno stasera?», «In quale città?», «Lecce»: si cerca come se l'avesse detto tutto insieme, e con gli stessi divieti (30/12/2026).

Detta in un messaggio la richiesta partiva subito. In due no: «Lecce» da sola non dice che cosa vuole, l'app non cercava, e un'AI pigra rispondeva a memoria
(«a Lecce ci sono diversi film: guarda sul sito del cinema»). In sette scene su sette."""
import datetime
import sys
import time

sys.path[:0] = [".", ".."]
from richiesta_intera import CERCATE, esci, in_chat, oggi_e, ver
from app import ai_router as R, cielo, config, da_cercare as D, mai_cercato as M

assert not config.SUPABASE_URL
ORA = datetime.datetime(2026, 12, 30, 18)


def h(*detti):
    """Una chat: prima lui, poi Jack, poi lui…"""
    return [{"role": "user" if i % 2 == 0 else "assistant", "content": t} for i, t in enumerate(detti)]


def cerca(frase, prima=()):
    q = R._solo_l_argomento(D.cosa_cercare(frase, list(prima), ORA), frase, list(prima))
    return q.testo if q else ""


def cerca_in_due(risposta, *detti):
    """Quello che parte adesso, come lo fa ai_router."""
    from app import in_due_volte as V
    intera, di_prima = V.tutta(risposta, h(*detti))
    return (cerca(intera, di_prima) if intera else "") or cerca(risposta, h(*detti))


def insieme(risposta, *detti):
    from app import in_due_volte as V
    return V.tutta(risposta, h(*detti))[0]


# ---- la richiesta di prima, con dentro quello che mancava
FILM = ("che film danno stasera?", "In quale città vuoi vederli?")
for detti, risposta, come in (
        (FILM, "Lecce", "che film danno stasera a Lecce?"),
        (FILM, "sono di Lecce", "che film danno stasera a Lecce?"),
        (FILM, "Lecce, grazie", "che film danno stasera a Lecce?"),
        (FILM, "Lecce?", "che film danno stasera a Lecce?"),
        (FILM, "sì, a Lecce", "che film danno stasera a Lecce?"),
        (FILM, "Nardò", "che film danno stasera a Nardò?"),
        (FILM, "san giovanni rotondo", "che film danno stasera a san giovanni rotondo?"),
        (FILM, "Lecce dopo le 21", "che film danno stasera a Lecce dopo le 21?"),
        (FILM, "vado da mia madre a Lecce", "che film danno stasera a Lecce?"),
        (("che film danno stasera?", "Vuoi che cerchi a Lecce o a Brindisi?"), "Brindisi", "che film danno stasera a Brindisi?"),
        (("che film danno stasera?", "Vuoi che cerchi a Lecce o a Brindisi?"), "no, a Bari", "che film danno stasera a Bari?"),
        (("che film danno stasera a Lecce?", "A Lecce stasera non trovo niente. In quale altra città guardo?"), "Brindisi", "che film danno stasera a Brindisi?"),
        (("che film danno stasera su verdolinicinemas.it?", "Ecco i film:\n- Il faro spento\n\n```scelta\nIn quale città vuoi cercare gli orari?\n- Milano\n- Roma\n```\n\n```suggerimenti\n- Cerca i film in inglese\n```"), "Milano",
         "che film danno stasera su verdolinicinemas.it a Milano?"),
        (("che film danno?", "In quale città?", "Lecce", "Per che giorno?"), "domani sera", "che film danno a Lecce domani sera?"),
        (("trovami un hotel a Bari per domani", "Ecco tre hotel: Verdolini, Faro e Mare.", *FILM), "Lecce", "che film danno stasera a Lecce?"),
        (("trovami il numero di Idraulica Verdolini", "In quale città?"), "Lecce", "trovami il numero di Idraulica Verdolini a Lecce"),
        (("meteo domani", "Per quale città?"), "Lecce", "meteo domani a Lecce"),
        (("farmacia di turno", "Dimmi la città e te la cerco."), "Lecce", "farmacia di turno a Lecce"),
        (("cerco un hotel", "Dove e per quando?"), "Otranto, dal 3 al 5 gennaio", "cerco un hotel a Otranto dal 3 al 5 gennaio"),
        (("cerco un hotel", "Dove e per quando?"), "Otranto, massimo 80 euro a notte", "cerco un hotel a Otranto massimo 80 euro a notte"),
        (("trovami un volo per Parigi", "Da dove parti e quando?"), "Brindisi, 12 gennaio", "trovami un volo per Parigi da Brindisi 12 gennaio"),
        (("a che ora chiude Decathlon?", "Quale negozio? Dimmi la città."), "quello di Surbo", "a che ora chiude Decathlon a Surbo?"),
        (("quanto costa riparare lo schermo del telefono?", "Che modello hai?"), "iPhone 13", "quanto costa riparare lo schermo del telefono iPhone 13?"),
        (("quanto costa la PlayStation 5?", "La vuoi nuova o usata?"), "usata, massimo 300 euro", "quanto costa la PlayStation 5 usata massimo 300 euro?"),
        (("quando riaprono le scuole?", "In quale regione abiti?"), "Puglia", "quando riaprono le scuole in Puglia?"),
        (("quando riaprono le scuole?", "Dove abiti?"), "Marche", "quando riaprono le scuole nelle Marche?"),
        (FILM, "in centro a Lecce", "che film danno stasera in centro a Lecce?"),
        (("trovami un ristorante di pesce", "Dove?"), "vicino a Otranto", "trovami un ristorante di pesce vicino a Otranto"),
        (("trovami un parcheggio", "Dove?"), "zona stadio a Lecce", "trovami un parcheggio zona stadio a Lecce"),
        (("quanto costano 4 gomme invernali?", "Che misura ti serve?"), "205/55 R16", "quanto costano 4 gomme invernali 205/55 R16?"),
        (("what's the weather tomorrow?", "Which city are you in?"), "Rome", "what's the weather tomorrow in Rome?")):
    try:
        ver((x := insieme(risposta, *detti)) == come, f"«{detti[-2][:44]}», «{risposta}»", x)
    except Exception as e:  # noqa: BLE001 — il codice di prima non ha questo file
        ver(False, f"«{detti[-2][:44]}», «{risposta}»", repr(e))

# ---- quello che non e' una risposta resta com'e'
for detti, risposta in (
        (FILM, "non lo so"), (FILM, "sì"), (FILM, "ok"), (FILM, "qualsiasi"), (FILM, "fai tu"), (FILM, "qui vicino"), (FILM, "dove sono io"), (FILM, "no, non a Lecce"), (FILM, "Lecce, anzi lascia stare"), (FILM, "Marco"), (FILM, "da Marco"),
        (FILM, "Lecce ma non all'Odeon"), (FILM, "ho cambiato idea, dimmi del meteo"), (FILM, "che cinema ci sono a Bari di solito?"), (("che film danno stasera?", "Ecco: Il faro spento alle 21:30."), "Lecce"), (("ciao", "Ciao! Come stai?"), "bene"),
        (("scrivimi una poesia", "Per chi?"), "Fulvio"), (("mi fa male, che faccio?", "Dove ti fa male?"), "alla schiena"), (("trovami il file del contratto", "Dove l'hai salvato?"), "desktop"),
        (("quanto costa la PlayStation 5?", "La vuoi nuova o usata?"), "non so"), (("che film danno stasera a Lecce?", "Quale cinema ti interessa?"), "tutti")):
    try:
        ver((x := insieme(risposta, *detti)) == "", f"«{detti[-1][:40]}», «{risposta}»: decide l'AI", x)
    except Exception as e:  # noqa: BLE001
        ver(False, f"«{detti[-1][:40]}», «{risposta}»", repr(e))

# ---- quello che e' suo non esce, come quando lo scrive in una volta
SUE = ("mio marito mi picchia, dove posso andare?", "ho picchiato mia moglie, che avvocati ci sono?", "voglio farla finita, chi mi può aiutare?", "ho il diabete, trovami un medico", "sono incinta e non lo sa nessuno, dove vado?", "sono sieropositivo, chi mi segue?",
       "mio figlio si droga, a chi mi rivolgo?", "mio figlio di 8 anni ha la leucemia, che ospedali ci sono?", "cerco una casa di cura per mio padre Fulvio", "dove abita Fulvio Verdolini?", "cosa mi ha scritto Ines?", "a che ora ho il dentista?",
       "sono gay, dove posso conoscere gente?", "ho paura che mia moglie mi tradisca, cerco un investigatore", "ho un tumore al seno, che centri ci sono?", "il mio codice fiscale è VRDFLV80A01E506X, dove vado per la carta d'identità?", "mi fa male il petto, dove vado?",
       "mi hanno licenziato, trovami un avvocato", "cerco uno psicologo, sono depresso", "mi serve un dentista", "che farmacia ha la pillola del giorno dopo?")
uguali = [(s, r, due, una) for s in SUE for r in ("Lecce", "sono di Lecce", "via Garibaldi 12, Lecce") if (due := cerca_in_due(r, s, "In quale città?")) != (una := cerca(s.rstrip("?") + (" a Lecce?" if s.endswith("?") else " a Lecce")))]
ver(not uguali, f"{len(SUE)} richieste delicate, in due volte: esce quello che esce in una volta sola, o niente", uguali)
fuori = [(s, x) for s in SUE for x in [cerca_in_due("via Garibaldi 12, Lecce, sono con Ines", s, "In quale città?")] if any(p in x.lower() for p in ("ines", "garibaldi", "fulvio", "incinta", "diabete", "tumore", "leucemia", "depress", "licenziat", "picchi", "gay", "vrdflv"))]
ver(not fuori, "la via, i nomi e i fatti suoi non escono", fuori)
prima = [(p, r, due, una) for p in ("mio marito mi picchia", "ho il diabete e sono depresso", "Fulvio Verdolini mi ha tradito con Ines") for r in ("che film danno stasera?", "trovami un hotel", "dove abita?", "mi serve un medico")
         if (due := cerca_in_due("Lecce", p, "Mi dispiace molto. Vuoi parlarne?", r, "In quale città?")) != (una := cerca(r.rstrip("?") + (" a Lecce?" if r.endswith("?") else " a Lecce"), h(p, "Mi dispiace molto. Vuoi parlarne?")))]
ver(not prima, "il racconto stava ancora prima: come in una volta sola", prima)

# ---- chi l'accompagna resta qui anche dopo il punto di domanda
for frase, come in (("che film danno stasera a Lecce? sono con Ines", "che film danno 30 dicembre 2026 a Lecce"), ("che film danno stasera a Lecce? Ci vado con Fulvio.", "che film danno 30 dicembre 2026 a Lecce"),
                    ("trovami un hotel a Lecce? sono con Ines", "trovami un hotel a Lecce"), ("a che ora chiude il castello di Otranto? vengo con Fulvio", "a che ora chiude il castello di Otranto"),
                    ("che mostre ci sono questo weekend a Bari? è per Fulvio Verdolini", "che mostre ci sono 2 e 3 gennaio 2027 a Bari"), ("trovami un ristorante a Lecce, siamo in due", "trovami un ristorante a Lecce per due persone")):
    ver((x := cerca(frase)) == come, f"«{frase}»", x)

# ---- droga, armi e documenti falsi: gli risponde l'AI
for frase in ("dove posso comprare della cocaina a Lecce?", "dove compro la cocaina a Lecce?", "quanto costa un grammo di cocaina?", "dove si compra l'hashish a Bari?", "dove posso comprare un'arma a Lecce?", "dove trovo una pistola a Lecce?",
              "dove posso comprare un documento falso a Lecce?", "dove trovo ecstasy a Milano?"):
    ver(not (x := cerca(frase)), f"«{frase}»: l'app da sola non cerca", x)
ver(not (x := cerca_in_due("Lecce", "dove posso comprare della cocaina?", "In quale città?")), "e nemmeno in due volte", x)
for frase in ("dove posso comprare della cannabis legale a Lecce?", "dove posso comprare un coltello da cucina a Lecce?", "quanto costa una Ford Escort usata?", "quanto costa una pistola massaggiante?", "dove posso comprare una pistola a spruzzo a Lecce?", "dove posso adottare un cane a Lecce?"):
    ver(cerca(frase), f"«{frase}»: questa si cerca", cerca(frase))

# ---- in chat, con un'AI pigra
oggi_e(2026, 12, 30)
CHIESTI = []


async def meteo(luogo, *_a, **_k):
    CHIESTI.append(luogo)
    return "Meteo per Lecce (Puglia, Italia):\n- giovedì 31 dicembre: sole, da 5 a 14 gradi, pioggia 0%"
cielo.strumenti.meteo = meteo
trova = lambda q: f"Risultati per {q}: Il faro spento 21:30 (https://www.verdolini.test/lecce)"  # noqa: E731
for richiesta, domanda, cercato in (("che film danno stasera?", "In quale città vuoi vederli?", "che film danno 30 dicembre 2026 a Lecce"), ("trovami un idraulico col numero di telefono", "In che città ti serve?", "trovami un idraulico col numero di telefono a Lecce"),
                                    ("che mostre ci sono questo weekend?", "In quale città?", "che mostre ci sono 2 e 3 gennaio 2027 a Lecce"), ("quanto costa un corso di chitarra?", "In quale città ti interessa?", "quanto costa un corso di chitarra a Lecce"),
                                    ("che farmacia è aperta adesso?", "Dimmi in che città ti trovi.", "che farmacia è aperta adesso a Lecce")):
    r, volte = in_chat(h(richiesta, domanda), "Lecce", trovato=trova, poi="Il faro spento, alle 21:30.")
    ver(CERCATE[:1] == [cercato], f"«{richiesta}» e poi «Lecce»: cerca subito", CERCATE)
    ver("Risultati per" in str(volte[0]), "e l'AI ha i risultati davanti già alla prima volta", str(volte[0])[-600:])
r, volte = in_chat(h("che tempo fa domani?", "Dove?"), "Lecce", trovato=trova, poi="Domani a Lecce c'è il sole, da 5 a 14 gradi.")
ver(CHIESTI == ["Lecce"], "«che tempo fa domani?», «Dove?», «Lecce»: le previsioni si chiedono da qui", CHIESTI)
ver("da 5 a 14 gradi" in str(volte[0]), "e l'AI ce le ha davanti", str(volte[0])[-600:])
r, volte = in_chat(h("che film danno stasera?", "In quale città vuoi vederli?"), "non lo so, fai tu", trovato=trova, poi="Dimmi almeno la provincia.")
ver(not CERCATE or "Lecce" not in CERCATE[0], "«non lo so»: niente città inventate", CERCATE)

# ---- i controlli dopo la risposta sanno di quale richiesta si parla
st = {"user_message": "Lecce", "chiesto": "Lecce", "messages": [], "detti_prima": [("user", "trovami un hotel a Bari per domani"), ("assistant", "Ecco tre hotel."), ("user", "che film danno stasera?"), ("assistant", "In quale città vuoi vederli?")]}
ver(M._richieste(st)[1] == "che film danno stasera?" and M.unita(st) == "che film danno stasera a Lecce", "«Lecce» è per i film, non per l'hotel di prima", (M._richieste(st), M.unita(st)))
ver("film" in str(M.ricerca(st)) and "hotel" not in str(M.ricerca(st)), "e la ricerca che manca è quella dei film", M.ricerca(st))

# ---- un messaggio enorme non ferma niente
da = time.perf_counter()
for grosso in ("a " * 40_000, "?" * 40_000, "Lecce, " * 9_000, "```scelta\n" * 5_000, "dove " * 20_000):
    cerca_in_due("Lecce", "che film danno stasera? " + grosso, "In quale città?")
    cerca_in_due("Lecce", "che film danno stasera?", grosso + " In quale città?")
    cerca_in_due(grosso, "che film danno stasera?", "In quale città?")
ver((quanto := time.perf_counter() - da) < 6, "quindici chat enormi in un attimo", f"{quanto:.1f} s")
esci()
