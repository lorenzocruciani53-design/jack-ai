"""Quali righe di un foglio rispettano i limiti detti dall'utente: righe_adatte.py (27/12/2026)."""
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for k in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[k] = ""
from app import righe_adatte as R  # noqa: E402

OGGI, esiti = datetime.date(2026, 12, 27), []


def ver(cond, che, extra=""):
    esiti.append(bool(cond))
    print("ok  " if cond else "FAIL", che, "" if cond else extra)


CASE = """[Foglio: Affitti]
Rif. | Indirizzo | Comune | Camere | Affitto al mese | Condominio al mese | Libero dal | Proprietario
101 | Via dei Cappuccini 14 | Gaeta | 2 | 480 | 70 | subito | Verdolini Piero
102 | Via Firenze 8 | Formia | 2 | 430 | 50 | subito | Zanni Anna
103 | Via delle Ginestre 27 | Gaeta | 2 | 560 | 65 | subito | Pettini Ugo
104 | Via del Faro 5 | Gaeta | 3 | 520 | 75 | 2027-01-15 00:00:00 | Quadri Elsa
105 | Via San Rocco 40 | Gaeta | 1 | 410 | 40 | subito | Verdolini Piero
107 | Via dei Pescatori 9 | Gaeta | 2 | 500 | 55 | 2027-03-15 00:00:00 | Sparta Livio
108 | Vicolo del Forno 6 | Gaeta | 2 | 530 | 45 | affittato | Pettini Ugo
109 | Via Garibaldi 71 | GAETA | 2 | 540 | 30 | subito | Bravi Nora
110 | Via Mazzini 18 | Gaeta | 4 | 750 | 90 | subito | Viscio Tullio"""
MORO = ("Ha chiamato la signora Moro: cerca casa in affitto a Gaeta, con almeno due camere, e più di 600 euro al mese non può spendere, spese di condominio comprese. Dal primo febbraio deve starci dentro. "
        "Quello che abbiamo è in affitti.xlsx. Preparale una lettera in Word con le case che fanno al caso suo: di ognuna l'indirizzo, quante camere ha e quanto paga in tutto al mese.")
SOCI = """Nome | Età | Quota | Assenze | Paese
Anna Bianchi | 71 | 40 | 2 | Itri
Bruno Rossi | 34 | 120,50 | 0 | Fondi
Carla Neri | 65 | 100 | 5 | Itri
Dario Blu | 18 | 1.250,00 | 3 | Fondi"""


def chi(frase, foglio=SOCI):
    s = R.scelte(frase, foglio, OGGI)
    return [n.split()[0] for n, _x in s["restano"]] if s else None


s = R.scelte(MORO, CASE, OGGI)
ver([n for n, _x in s.get("restano", [])] == ["Via dei Cappuccini 14", "Via del Faro 5", "Via Garibaldi 71"], "le tre case giuste", s)
ver("595" in dict(s["restano"])["Via del Faro 5"] and "625" in s["via"]["Via delle Ginestre 27"], "col conto gia' fatto", s)
ver("15/03/2027" in s["via"]["Via dei Pescatori 9"] and "affittato" in s["via"]["Vicolo del Forno 6"], "si libera tardi, o e' gia' presa", s)
for frase, giusti in (
        ("Fammi l'elenco di chi ha più di 65 anni", ["Anna"]), ("Quali soci hanno almeno 65 anni?", ["Anna", "Carla"]), ("Scrivi a quelli che hanno meno di 3 assenze", ["Anna", "Bruno"]),
        ("Quelli con non più di tre assenze", ["Anna", "Bruno", "Dario"]), ("Trovami chi paga fino a 100 euro", ["Anna", "Carla"]), ("Trovami chi versa sopra i 100 euro", ["Bruno", "Dario"]),
        ("Cerco quelli tra 100 e 200 euro", ["Bruno", "Carla"]), ("Quali quote sono sotto i 100 euro?", ["Anna"]), ("which members pay more than 100 euro?", ["Bruno", "Dario"]), ("find those with at least 3 assenze", ["Carla", "Dario"]),
        ("Voglio quelli di Itri con almeno 65 anni e meno di 5 assenze", ["Anna"]), ("Quali soci hanno non meno di 65 anni?", ["Anna", "Carla"]),
        # qui si tace
        ("Fai un foglio con tutti i soci, e segna in rosso chi ha più di 65 anni", None), ("Chi ha più di 65 anni ha lo sconto: scrivi quanto paga ognuno", None), ("Aumenta di 5 euro chi paga meno di 100 euro", None),
        ("Se qualcuno ha più di 3 assenze dimmelo", None), ("Cerco quelli sotto i 100 euro, più o meno", None), ("Vorrei, se possibile, quelli sotto i 100 euro", None), ("Scrivi una lettera di non più di 80 parole a chi abita a Itri", None),
        ("Quelli sotto i 100 euro in un foglio e quelli sopra i 100 euro in un altro", None), ("Chi è socio da più di due anni?", None), ("Trovami chi paga oltre il 20% di quota", None), ("Scrivi una lettera ai soci", None),
        ("Fai due elenchi: chi ha più di 65 anni e gli altri", None), ("Quelli che costano meno di 100 euro alla settimana", None) if False else ("Chi ha versato entro le 20:30?", None)):
    ver(chi(frase) == giusti, f"«{frase}» → {giusti}", chi(frase))
ANNO = "Casa | Prezzo annuo | Zona\nVilla Rosa | 5000 | mare\nVilla Alba | 9000 | mare\nCasa Lupo | 700 | monte"
ver(R.scelte("Cerco quelle sotto i 600 euro al mese", ANNO, OGGI) == {}, "al mese contro all'anno: non si confronta")
DUE = "Modello | Prezzo base | Prezzo scontato\nAlfa uno | 500 | 400\nBeta due | 700 | 550\nGamma tre | 900 | 800"
ver(R.scelte("Trovami quelli sotto i 600 euro", DUE, OGGI) == {}, "due prezzi, e non si sa quale")
ver(R.scelte("Cerca casa a Gaeta o a Formia, con almeno due camere", CASE, OGGI)["via"].keys() == {"Via San Rocco 40"}, "due paesi: il posto non conta, le camere si'")
ver("Via Firenze 8" not in R.scelte("Abita a Gaeta e cerca casa con almeno due camere", CASE, OGGI)["via"], "abita a Gaeta, ma non la cerca li'")

AUTO = "Modello | Posti | Prezzo | Stato\nPanda bianca | 5 | 8.900 | disponibile\nYaris rossa | 5 | 12.500 | disponibile\nDoblo blu | 7 | 9.800 | venduto\nZafira nera | 7 | 11.000 | disponibile"
for frase, giusti in (("Un cliente cerca un'auto con almeno 7 posti sotto i 12.000 euro: scrivigli una mail", ["Zafira"]), ("Quali auto vendute costano più di 9.000 euro?", ["Yaris", "Doblo", "Zafira"]),
                      ("Vuole spendere al massimo 10.000 euro, ma può arrivare a 12.000 per una automatica. Quali propongo?", None), ("Scarta quelle con meno di 6 posti e scrivi al cliente", None), ("Togli dal foglio quelle sopra i 9.000 euro", None),
                      ("Un volantino con tutte le auto, sotto i 10.000 euro scrivi OCCASIONE", None), ("Scrivi al cliente che la Panda costa meno di 9.000 euro", None)):
    ver(chi(frase, AUTO) == giusti, f"«{frase}» → {giusti}", chi(frase, AUTO))

VOCE = {101: "Via dei Cappuccini 14: 2 camere, 550 euro", 103: "Via delle Ginestre 27: 2 camere, 625 euro", 104: "Via del Faro 5: 3 camere, 595 euro", 107: "Via dei Pescatori 9: 2 camere, 555 euro", 109: "Via Garibaldi 71: 2 camere, 570 euro"}
stato = {}
n = R.nota(stato, MORO, {"Documenti/affitti.xlsx": CASE}, OGGI)
ver("Vanno bene 3 righe su 9" in n and "Condominio al mese" in n, "la nota sotto al foglio", n)
a = {"titolo": "Case", "sezioni": [{"titolo": "", "testo": "Gentile signora Moro,\n\nqueste le case:\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(VOCE.values(), 1)) + "\n\nTiziana Leoni"}]}
ver(R.nel_file(stato, a, MORO) == "", "le toglie l'app")
t = a["sezioni"][0]["testo"]
ver("Ginestre" not in t and "Pescatori" not in t and "1. Via dei Cappuccini" in t and "2. Via del Faro" in t and "3. Via Garibaldi" in t and "Tiziana Leoni" in t, "restano tre, contate da capo", t)
ver("Ginestre" in R.tolte(stato) and R.tolte(stato) == "", "lo sa anche l'AI, una volta")
a = {"sezioni": [{"testo": "Le propongo Via dei Cappuccini 14, Via del Faro 5 e Via delle Ginestre 27."}]}
no = R.nel_file(stato, a, MORO)
ver(no.startswith("NON SCRITTO") and "625" in no and R.nel_file(stato, a, MORO) == "", "in mezzo a una frase: lo si dice una volta sola", no)
ver(R.nel_file({**stato, "righe_adatte_dette": False}, {"sezioni": [{"testo": "Via dei Cappuccini 14\nVia delle Ginestre 27 non va bene, costa troppo"}]}, MORO) == "", "detta per scartarla")
ver(R.nel_file({**stato, "righe_adatte_dette": False}, {"file": ["Documenti/affitti.xlsx"], "testo": CASE}, MORO) == "", "riscrive il foglio dell'utente: le sue righe restano")
ver("Ginestre" in R.nella_risposta(stato, "Ecco:\n- Via del Faro 5\n- Via delle Ginestre 27") and not R.nella_risposta(stato, "Ecco:\n- Via del Faro 5\n- Via Garibaldi 71"), "nella risposta")
for strano in (None, "", 7, [], "più di", "almeno due", "tra 5 e 3 euro", "🙂 | 🙂"):
    R.scelte(strano, strano), R.scelte(MORO, strano), R.nella_risposta({}, strano), R.nel_file({}, strano, strano)
t0 = time.process_time()
for lungo in ("almeno 3 camere " * 300, "cerco più di 600 euro non può " * 200, "non " * 1500 + "più di 6 euro", "spese comprese " * 400 + "sotto i 6 euro cerco", "tra 5 e 6 " * 500, "a " * 3000):
    R.scelte(lungo, CASE, OGGI), R.scelte(MORO, CASE + "\n" + lungo, OGGI)
R.scelte(MORO, CASE.split("\n")[1] + "\n" + "\n".join(f"{i} | Via Lunga {i} | Gaeta | 2 | {i} | 5 | subito | Tizio" for i in range(390)), OGGI)
ver(time.process_time() - t0 < 3, "svelto coi testi grandi", round(time.process_time() - t0, 2))
print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
