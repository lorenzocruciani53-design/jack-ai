"""Chi sta dove in una griglia di turni, messaggio per messaggio, e «resta com'era» quando l'ha cambiato (app/chi_e_dove.py)."""
import datetime
import io
import json
import random
import time

from casa_finta import DOC, R, fine, fine_lavoro, jack, pulita, ver
import openpyxl
from app import chi_e_dove as C, estranei, ragionamento, ufficio

CHIESTO = "Riportami i cambi turno nel foglio"


def D(g, m=1):
    return datetime.datetime(2027, m, g)


def libro(fogli, unite=()):
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli.items():
        f = w.create_sheet(nome)
        for r in righe:
            f.append(list(r))
    for z in unite:
        w.worksheets[0].merge_cells(z)
    return w


def testo(fogli, unite=()):
    """Il foglio come arriva all'AI."""
    b = io.BytesIO()
    libro(fogli, unite).save(b)
    return ufficio.testo_excel(io.BytesIO(b.getvalue()), 200_000)[0]


def nota(foglio, messaggi, chiesto=CHIESTO, guardato=""):
    """Prima il foglio, e da solo non dice niente; poi i messaggi."""
    s = {"messages": [{"role": "tool", "content": guardato}]}
    prima = C.nota(s, chiesto, {"Documenti/foglio.xlsx": foglio if isinstance(foglio, str) else testo(foglio)})
    return prima + C.nota(s, chiesto, {"Documenti/messaggi.txt": messaggi})


def dice(nome, t, *si, no=()):
    ver(all(x in t for x in si) and not any(x in t for x in no), nome, ([x for x in si if x not in t], [x for x in no if x in t], t))


# ------------------------------------------------------------------ l'ambulanza: il foglio, i volontari, otto messaggi
TURNI = {4: ("Marco Riva", "Elio Pace", "Dina Moro", "Sara Greco"), 5: ("Ugo Tozzi", "Nora Villa", "Ivo Longo", "Marco Bassi"), 6: ("Dina Moro", "Marco Bassi", "Lea Conti", "Elio Pace"),
         9: ("Dina Moro", "Nora Villa", "Marco Riva", "Marco Bassi"), 11: ("Lea Conti", "Elio Pace", "Dina Moro", "Marco Bassi"), 12: ("Marco Riva", "Sara Greco", "Ugo Tozzi", "Nora Villa"),
         14: ("Ivo Longo", "Elio Pace", "Lea Conti", "Sara Greco"), 15: ("Marco Riva", "Nora Villa", "Lea Conti", "Marco Bassi"), 17: ("Lea Conti", "Marco Bassi", "Ugo Tozzi", "Elio Pace")}
GUIDA = {"Marco Riva": "sì", "Marco Bassi": "no", "Dina Moro": "sì", "Elio Pace": "no", "Lea Conti": "sì", "Ugo Tozzi": "sì", "Sara Greco": "no", "Nora Villa": "no", "Ivo Longo": "sì"}
AMBULANZA = ({"Turni": [["Turni ambulanza - dal 4 al 17 gennaio 2027"], [None, "Mattina (7-14)", None, "Pomeriggio (14-21)"], ["Giorno", "Alla guida", "Soccorritore", "Alla guida", "Soccorritore"],
                        *[[D(g), *v] for g, v in TURNI.items()]], "Volontari": [["Nome", "Può guidare", "Turni"], *[[n, g, 6] for n, g in GUIDA.items()]]}, ("B2:C2", "D2:E2"))
CAMBI = """Dina Moro: ciao, mercoledì 6 di mattina non riesco, guida Lea al posto mio
Marco Bassi: sabato 9 il pomeriggio ho una cena dai suoceri, viene Sara, già sentita
Elio Pace: io e Nora facciamo a cambio, lei fa il mio di lunedì 11 mattina e io il suo di martedì 12 pomeriggio
Sara Greco: ma i giubbotti nuovi sono arrivati?
Ivo Longo: giovedì 14 mattina ho il dentista, mi sostituisce Nora
Dina Moro: per mercoledì 6 tutto risolto, vengo io, lasciate come prima
Lea Conti: venerdì 14 pomeriggio non ci sono, viene Ugo per me
Ugo Tozzi: domenica 17 pomeriggio ho un battesimo, mi copre Marco Riva
"""
ambulanza = testo(*AMBULANZA)
t = nota(ambulanza, CAMBI, guardato="PC1: Documenti/foglio.xlsx. Foglio «Turni»: senza i nomi in cima, colonne A, B, C, D, E; 17 righe")
voce = {k: next((p for p in t.split("\n- ") if p.startswith(k)), "") for k in ("Dina Moro: «ciao", "Marco Bassi", "Elio Pace", "Sara Greco", "Ivo Longo", "Dina Moro: «per", "Lea Conti", "Ugo Tozzi")}
dice("Dina il 6 è alla guida, e poi ci ripensa", voce["Dina Moro: «ciao"], "Dina Moro è in Mattina (7-14), Alla guida (colonna B)", "Lea Conti quel giorno è in Pomeriggio (14-21), Alla guida (colonna D)", "RITIRATO dopo dalla stessa persona: «per mercoledì 6 tutto risolto")
dice("Marco Bassi il 9 è soccorritore, non alla guida", voce["Marco Bassi"], "Marco Bassi è in Pomeriggio (14-21), Soccorritore (colonna E)", "Sara Greco quel giorno non è in nessuna casella", no=("Può guidare",))
dice("lo scambio sono due caselle", voce["Elio Pace"], "Elio Pace è in Mattina (7-14), Soccorritore (colonna C)", "Nora Villa quel giorno è in Pomeriggio (14-21), Soccorritore (colonna E)", "è uno scambio")
dice("i giubbotti non c'entrano", voce["Sara Greco"], "non ho riconosciuto un giorno del foglio")
dice("Nora non può guidare", voce["Ivo Longo"], "Ivo Longo è in Mattina (7-14), Alla guida (colonna B)", "Nora Villa, «Può guidare»: no")
dice("il secondo messaggio di Dina riguarda il primo", voce["Dina Moro: «per"], "ci ha ripensato")
dice("venerdì 14 non torna, e dice i due giorni", voce["Lea Conti"], "NON TORNA: il 14 è giovedì, non venerdì; venerdì è il 15", "giovedì 14/01/2027", "venerdì 15/01/2027")
dice("Ugo il 17, e Marco Riva può guidare", voce["Ugo Tozzi"], "Ugo Tozzi è in Pomeriggio (14-21), Alla guida (colonna D)", "Marco Riva, «Può guidare»: sì", no=("Marco Bassi",))
ver(t.count("NON TORNA") == 1 and t.count("RITIRATO") == 1, "una sola data storta e un solo ritiro", t)
s = {"messages": []}
ver(not C.nota(s, CHIESTO, {"m.txt": CAMBI}) and "RITIRATO" in C.nota(s, CHIESTO, {"t.xlsx": ambulanza}) and not C.nota(s, CHIESTO, {"t.xlsx": ambulanza, "m.txt": CAMBI}), "anche prima i messaggi e poi il foglio, e una volta sola")
ver("RITIRATO" in C.nota({"messages": []}, CHIESTO + ":\n" + CAMBI, {"t.xlsx": ambulanza}), "i messaggi incollati nella richiesta")
ver(not ragionamento.fallito("pc_foglio", t), "la nota non sembra un errore")

# ------------------------------------------------------------------ altre griglie
dice("negozio: i giorni in cima, il turno a sinistra", nota({"Settimana": [[None, "Lunedì 4", "Martedì 5", "Mercoledì 6"], ["Mattina", "Ada", "Ivo", "Ada"], ["Pomeriggio", "Ivo", "Zoe Neri", "Teo"]]},
     "Ivo: martedì mattina non posso, viene Zoe\nAda: mercoledì 6 mattina sto male"), "martedì 5, mattina: Ivo è in Mattina; Zoe Neri quel giorno è in Pomeriggio", "mercoledì 6, mattina: Ada è in Mattina")
dice("persone a sinistra, sigle", nota({"Gennaio": [["Turni gennaio 2027"], ["Nome", *[D(g) for g in range(4, 9)]], ["Ada Verdi", "M", "P", "R", "M", "P"], ["Ivo Serra", "P", "M", "M", "R", "M"], ["Zoe Neri", "R", "M", "P", "P", "M"]]},
     "Ada Verdi: il 5 non riesco, mi copre Zoe\nIvo: facciamo a cambio io e Ada, giovedì 7 vengo io e venerdì 8 viene lei"), "Ada Verdi ha «P»; Zoe Neri quel giorno ha «M»", "giovedì 07/01/2027: Ivo Serra ha «R»; Ada Verdi quel giorno ha «M»", "è uno scambio", no=("RITIRATO",))
dice("trentuno giorni", nota({"Gennaio 2027": [["Nome", "Reparto", *range(1, 32)], *[[n, "Sala", *["MPRN"[(i + k) % 4] for i in range(31)]] for k, n in enumerate(("Ada Verdi", "Ivo Serra", "Zoe Neri", "Teo Galli"))]]},
     "Ada: sabato 9 non ci sono, viene Teo\nIvo: domenica 9 non posso"), "Ada Verdi ha «M»; Teo Galli quel giorno ha «N»", "NON TORNA: il 9 è sabato, non domenica; domenica è il 10")
dice("calcetto: chi può stare in porta", nota({"Calcetto": [["Data", "Portiere", "Difesa", "Attacco"], ["gio 7/1", "Ada", "Ivo", "Zoe"], ["gio 14/1", "Teo", "Ada", "Lia"], ["gio 21/1", "Ivo", "Zoe", "Teo"]], "Giocatori": [["Nome", "Fa il portiere"], ["Ada", "sì"], ["Ivo", "no"], ["Teo", "sì"]]},
     "Teo: giovedì 14 non vengo, mi sostituisce Ivo\nZoe: il 21/1 non ci sono"), "Teo è in Portiere", "Ivo, «Fa il portiere»: no", "Zoe è in Difesa")
dice("una riga per turno", nota({"Turni": [["Data", "Turno", "Volontario"], *[[D(g), x, n] for g, x, n in ((4, "Mattina", "Ada"), (4, "Pomeriggio", "Ivo"), (5, "Mattina", "Zoe"), (5, "Pomeriggio", "Ada"), (6, "Mattina", "Teo"), (6, "Pomeriggio", "Zoe"))]]},
     "Ada: lunedì 4 mattina non posso, viene Ivo\nZoe: dal 5 al 6 sono via"), "Ada è in Mattina, Volontario", "Ivo quel giorno è in Pomeriggio", "mercoledì 06/01/2027: Zoe è in Pomeriggio")
dice("il giorno su due righe unite", nota({"Turni": [["Giorno", "Turno", "Cassa", "Banco"], ["lunedì", "mattina", "Ada", "Ivo"], [None, "pomeriggio", "Zoe", "Teo"], ["martedì", "mattina", "Teo", "Lia"], [None, "pomeriggio", "Ada", "Ivo"]], "Chi": [["Nome", "Può stare in cassa"], ["Ada", "sì"], ["Ivo", "no"], ["Teo", "no"]]},
     "Ada: martedì pomeriggio ho una visita, mi sostituisce Teo"), "Ada è in pomeriggio, Cassa", "Teo quel giorno è in mattina, Cassa", "Teo, «Può stare in cassa»: no")
dice("in inglese", nota({"Rota": [["Rota - January 2027"], ["Day", "Morning", "Evening"], *[[D(g), a, b] for g, a, b in ((4, "Alice Green", "Bob Stone"), (5, "Carol Reed", "Alice Green"), (6, "Bob Stone", "Dan Fox"), (7, "Dan Fox", "Carol Reed"))]]},
     "Alice: I can't do Tuesday 5th evening, Dan will cover\nBob Stone: Thursday 6 morning I'm away, can Carol cover?\nAlice: never mind, I can make it after all\nDan: swap with Carol on Jan 7th?", "Please update the rota with the swaps"),
     "Alice Green è in Evening", "RITIRATO dopo dalla stessa persona: «never mind", "NON TORNA: il 6 è mercoledì, non giovedì", "Dan Fox è in Morning", "Carol Reed quel giorno è in Evening")
dice("ambulatori, coi titoli", nota({"Ambulatori": [["Ambulatori gennaio 2027"], ["Stanza", "Lun 4", "Mar 5", "Mer 6"], ["Studio 1", "Dott.ssa Verdolini", "Dott. Serra", "Dott.ssa Verdolini"], ["Studio 2", "Dott. Serra", "Dott.ssa Neri", "Dott. Galli"]]},
     "Verdolini: lunedì 4 sono a un convegno, mi sostituisce Neri"), "Dott.ssa Verdolini è in Studio 1; Dott.ssa Neri quel giorno non è in nessuna casella")
dice("pulizie, dall'esportazione di una chat", nota({"Pulizie": [["Data", "Scale", "Cortile"], ["04/01/2027", "Famiglia Serra", "Famiglia Neri"], ["11/01/2027", "Famiglia Galli", "Famiglia Serra"], ["18/01/2027", "Famiglia Neri", "Famiglia Galli"]]},
     "[02/01/27, 10:22:03] Serra: l'11 non possiamo, siamo via, facciamo a cambio con Galli?\n[02/01/27, 10:30:00] Galli: ok"), "Famiglia Serra è in Cortile", "Famiglia Galli quel giorno è in Scale")
dice("classi: «8-9» sono ore, non una data", nota({"Orario": [["Ora", "Lunedì", "Martedì", "Mercoledì"], ["8-9", "Verdolini", "Serra", "Neri"], ["9-10", "Serra", "Neri", "Verdolini"], ["10-11", "Neri", "Verdolini", "Serra"]]},
     "Serra: martedì sono assente, viene Neri\nNeri: mercoledì 8-9 non posso"), "martedì: Serra è in 8-9; Neri quel giorno è in 9-10", "mercoledì: Neri è in 8-9", no=("08/09", "nel foglio non c'è"))
dice("reparti a sezioni", nota({"Turni": [["Gennaio 2027"], [None, "lun 4", "mar 5", "mer 6"], ["MATTINA"], ["Cassa", "Ada", "Ivo", "Ada"], ["Banco", "Zoe", "Teo", "Zoe"], ["POMERIGGIO"], ["Cassa", "Ivo", "Ada", "Teo"], ["Banco", "Teo", "Zoe", "Lia"]]},
     "Ivo: martedì 5 mattina non posso, viene Ada"), "Ivo è in MATTINA, Cassa", "Ada quel giorno è in POMERIGGIO, Cassa")
SERE = {"Turni": [["Data", "Mattina", "Sera"], ["04/01/2027", "Ada Verdi", "Ivo Serra"], ["05/01/2027", "Ivo Serra", "Zoe Neri"], ["06/01/2027", "Zoe Neri", "Ada Verdi"]]}
dice("un'email, e un nome da solo sulla riga", nota(SERE, "Da: Ada Verdi\nOggetto: turno\nMercoledì 6 non riesco a venire la sera, viene Ivo\n\nIvo Serra\nil 4 sera non posso\n"), "- Ada Verdi: «Mercoledì 6 non riesco", "- Ivo Serra: «il 4 sera non posso»", no=("Oggetto",))
ver("Ada Verdi è in Sera" in C.nota({"messages": []}, CHIESTO, {"t.xlsx": testo({**SERE, "Richieste": [["Chi", "Messaggio"], ["Ada Verdi", "mercoledì 6 sera non posso, viene Ivo"]]})}), "i messaggi in un altro foglio")
dice("una tabella scritta a mano", nota("Turni di gennaio 2027\n| Giorno | Mattina | Sera |\n| --- | --- | --- |\n| 4 | Ada | Ivo |\n| 5 | Ivo | Zoe |\n| 6 | Zoe | Ada |", "Ada: mercoledì 6 sera non posso, viene Ivo"), "mercoledì 06/01/2027, sera: Ada è in Sera")
MARCO = {"Turni": [["Data", "Mattina", "Sera"], ["04/01/2027", "Marco Riva", "Ivo"], ["05/01/2027", "Ivo", "Marco Bassi"], ["06/01/2027", "Zoe", "Ivo"]]}
dice("due Marco: non ne sceglie uno", nota(MARCO, "Marco: lunedì 4 non posso\nIvo: martedì 5 mattina viene Marco al posto mio\nMarco B.: martedì 5 sera non vengo, viene Gino\nZoe: mercoledì 6 mattina sostituitemi, viene rosa"),
     "- Marco: «lunedì 4 non posso»\n  · «Marco» può essere Marco Bassi o Marco Riva", "Marco Bassi è in Sera", "«Gino» nel foglio non c'è", no=("«rosa»",))
dice("due mesi, due fogli", nota({m: [["Data", "Mattina", "Sera"], [D(4, n), "Ada", "Ivo"], [D(6, n), "Ivo", "Zoe"]] for n, m in ((1, "Gennaio"), (2, "Febbraio"))}, "Ada: il 4 non posso\nZoe: il 30 gennaio non ci sono"), "nel foglio c'è 2 volte", "foglio «Gennaio»", "foglio «Febbraio»", "30/01: nel foglio non c'è")

# le caselle vuote, che nel testo di certi fogli spariscono: mai una colonna o un giorno a caso
t = nota({"Turni": [["Turni gennaio 2027"], [None, "Mattina", None, "Pomeriggio"], ["Giorno", "Guida", "Aiuto", "Guida", "Aiuto"], [D(4), "Ada", "Ivo", "Zoe", "Teo"], [D(5), "Ada", None, "Zoe", "Teo"], [D(6), "Ivo", "Ada", "Teo", None], [D(7), "Zoe", "Ada", "Teo", "Ivo"]], "Chi": [["Nome", "Può guidare"], ["Ada", "sì"], ["Ivo", "no"]]},
         "Zoe: martedì 5 pomeriggio non posso, viene Ivo\nTeo: il 7 pomeriggio non vengo, viene Ivo")
dice("una riga coi buchi: la colonna non la dice", t, "Zoe è in quella riga, che però ha delle caselle vuote", "Ivo, «Può guidare»: no", "Teo è in Pomeriggio, Guida", "Ivo quel giorno è in Pomeriggio, Aiuto (la 5a colonna), nello STESSO momento", no=("Zoe è in Mattina",))
DATE = "2027-01-04 00:00:00 | 2027-01-05 00:00:00 | 2027-01-06 00:00:00\n"
dice("le date in cima, e dei buchi che non si vedono: il giorno non lo dice", nota(DATE + "Ada | M | M\nIvo | M | P | M\nZoe | P | M | P", "Ivo: il 5 non posso, mi copre Ada"), "Ivo ha «P»; Ada sta in una riga con delle caselle vuote", no=("Ada quel giorno",))
dice("e se si vedono, la sua casella è vuota", nota(DATE + "Ada | M | (vuota) | M\nIvo | M | P | M\nZoe | P | M | P", "Ivo: il 5 non posso, mi copre Ada"), "Ivo ha «P»; Ada quel giorno ha la casella vuota")
t = nota({"Persone": [["Turni gennaio"], [None, D(4), D(5), D(6)], ["Ada", "M", None, "M"], ["Ivo", "M", "P", "M"], ["Zoe", "P", "M", "P"]]}, "Ivo: il 5 non posso, mi copre Ada")
ver("Ivo ha «P»" in t and "Ada ha «M»" not in t and "Ada quel giorno ha «M»" not in t, "con un Excel vero, il giorno giusto", t)
ver(not C.griglie(DATE + "Ada | M | M\nIvo | P | M"), "tutte coi buchi: niente")

# i giorni come si scrivono davvero
for detto, giorni in (("il 7 alle 20 non posso", [7]), ("il 6 devo andare dal medico", [6]), ("l'11 e il 12 non ci sono", [11, 12]), ("dal 5 al 7 sono via", [5, 6, 7]), ("martedì 5 alle 8 arrivo alle 10.30, costa 6 euro", [5]), ("il 3% e il 20 per cento, 15/20 persone", []), ("on the 6th i can't", [6]),
                      ("the 6 people of the 2nd floor", []), ("i'm away on january 6", [6]), ("alle 6 al campo 2", []), ("mercoledì 06/01/2027", [6]), ("il 6 gennaio 2027 e il 7/1", [6, 7])):
    trovati = [r["d"] for r in C.riferimenti(C.liscio(detto)) if r["d"]]
    ver(trovati == giorni, f"i giorni di «{detto}»", trovati)

# chi ritira, e chi no
t = nota(SERE, "Ada: mercoledì 6 sera non posso\nAda: per mercoledì 6 ho risolto, viene Ivo\nZoe: martedì 5 sera non riesco\nIvo: lunedì 4 sera non posso\nIvo: lunedì 4 vengo io al posto di Ada la mattina\nZoe: il 5 tutto risolto")
ver(t.count("RITIRATO") == 1 and "RITIRATO dopo dalla stessa persona: «il 5 tutto risolto»" in t, "«risolto, viene Ivo» e «vengo io al posto di Ada» non ritirano niente", t)
t = nota(SERE, "\n".join(f"{n}: {g} gennaio sera non posso, viene {m}" for g in (4, 5, 6) * 30 for n, m in (("Ada", "Ivo"), ("Zoe", "Ada"))))
ver(len(t) < 8000 and "non sono in questo elenco" in t, "se sono troppi lo dice", (len(t), t[-300:]))

# ------------------------------------------------------------------ letture normali: zitta
POCHI = testo({"Turni": [["Data", "Mattina", "Sera"], ["04/01/2027", "Ada", "Ivo"], ["05/01/2027", "Ivo", "Zoe"], ["06/01/2027", "Zoe", "Ada"]]})
for nome, letti, chiesto in (
    ("spese", {"s.xlsx": testo({"Spese": [["Giorno", "Che cosa", "Chi ha pagato", "Quanto"], [D(4), "Voli", "Sara", 480], [D(5), "Taxi", "Ugo", 40], [D(6), "Cena", "Sara", 50]]}), "m.txt": "Ugo: il 5 non ho pagato io, ha pagato Sara\nSara: lunedì 4 vengo io"}, "Sistemami le spese coi messaggi"),
    ("rubrica", {"r.xlsx": testo({"Rubrica": [["Nome", "Telefono", "Compleanno"], ["Ada Verdi", "333 5550111", D(4)], ["Ivo Serra", "333 5550112", D(6)], ["Zoe Neri", "333 5550113", D(7)]]}), "m.txt": "Ada Verdi: sabato 9 non vengo, cambio numero: 333 5550199"}, "Aggiorna la rubrica coi messaggi"),
    ("orario dei treni", {"t.txt": "Partenza | Arrivo | Treno | Giorni\n08:10 | 09:02 | RV 2011 | feriali\n10:10 | 11:02 | RV 2013 | sabato\n12:10 | 13:02 | RV 2015 | domenica", "m.txt": "Ada: sabato 9 vengo io in treno, viene anche Ivo"}, "Segnami gli orari dei messaggi"),
    ("ordini", {"o.xlsx": testo({"Ordini": [["Data", "Cliente", "Prodotto", "Quantità", "Importo"], [D(4), "Ada Verdi", "Miele", 2, 17], [D(5), "Ivo Serra", "Farina", 3, 6], [D(6), "Ada Verdi", "Miele", 1, 8.5]]}), "m.txt": "Ada Verdi: il 4 non posso ritirare, viene Ivo"}, "Aggiorna gli ordini coi messaggi"),
    ("solo il foglio", {"t.xlsx": POCHI}, "Chi lavora il 5? Sistemami i turni"), ("solo i messaggi", {"m.txt": CAMBI}, "Riassumimi i messaggi dei turni"),
    ("una chat che parla d'altro", {"t.xlsx": POCHI, "m.txt": "Ada: avete visto la partita?\nIvo: sì, bella\nZoe: io no"}, CHIESTO), ("un giorno, ma nessun cambio", {"t.xlsx": POCHI, "m.txt": "Ada: auguri per il 6 gennaio!\nIvo: grazie, il 5 è il compleanno di mia madre"}, CHIESTO),
    ("un verbale", {"t.xlsx": POCHI, "v.txt": "Orario: sabato 9 alle 10\nLuogo: sala comune\nPresenti: Ada, Ivo\nNota: il 6 non possiamo usare la sala\nDecisione: lunedì 4 viene il tecnico"}, CHIESTO),
    ("menu", {"m.xlsx": testo({"Menu": [[None, "Lunedì", "Martedì", "Mercoledì"], ["Pranzo", "Pasta al sugo", "Riso", "Minestra"], ["Cena", "Pollo", "Pesce", "Uova"]]}), "c.txt": "Ada: martedì non ci sono a cena, cambiate il riso"}, "Cambia il menu coi messaggi"),
    ("ore", {"o.xlsx": testo({"Ore": [["Nome", D(4), D(5), D(6)], ["Ada", 8, 7.5, 8], ["Ivo", 6, 8, 8], ["Zoe", 8, 8, 4]]}), "c.txt": "Bilancio: ok\nTotale: 20"}, "Sommami le ore e segnale"),
    ("scadenze", {"s.xlsx": testo({"Scadenze": [["Data", "Che cosa"], [D(4), "Pagare la luce"], [D(5), "Bollo"], [D(6), "Dentista Ada"]]}), "c.txt": "Ada: il 6 non posso andare dal dentista, sposta tutto al 7"}, "Aggiorna le scadenze coi messaggi"),
    ("una domanda che non parla di cambi", {"t.xlsx": ambulanza, "m.txt": CAMBI}, "Traduci in inglese il documento")):
    ver(not (t := C.nota({"messages": []}, chiesto, letti)), f"zitta: {nome}", t)

# ------------------------------------------------------------------ «resta com'era»


def passo(i, riga, prima, dopo, nome="pc_foglio", a=None):
    return [{"role": "assistant", "tool_calls": [{"id": f"t{i}", "function": {"name": nome, "arguments": json.dumps(a or {"che": "scrivi"})}}]},
            {"role": "tool", "tool_call_id": f"t{i}", "content": f"PC1: Cambiata 1 riga in Documenti/turni.xlsx, foglio «Turni» (riga {riga}), riletta:\n- riga {riga}, com'era: {prima}\n  adesso: {dopo}" if riga else dopo}]


def dopo_i_passi(*passi):
    s = {"messages": [m for p in passi for m in p]}
    C.nota(s, CHIESTO, {"t.xlsx": ambulanza})
    return s


SEI = passo(1, 6, "A: 06/01/2027 | B: Dina Moro | C: Marco Bassi | D: Lea Conti | E: Elio Pace", "A: 06/01/2027 | B: Lea Conti | C: Marco Bassi | D: Lea Conti | E: Elio Pace")
RIMESSA = passo(2, 6, "A: 06/01/2027 | B: Lea Conti | C: Marco Bassi", "A: 06/01/2027 | B: Dina Moro | C: Marco Bassi")
QUATTORDICI = passo(3, 14, "A: 14/01/2027 | B: Ivo Longo | C: Elio Pace | D: Lea Conti | E: Sara Greco", "A: 14/01/2027 | B: Ivo Longo | C: Elio Pace | D: Ugo Tozzi | E: Sara Greco")
ANNULLATA = passo(4, 0, "", "PC1: Annullato: cambiato il foglio Documenti/turni.xlsx.", "pc_file_cambia", {"azione": "annulla"})
RIEMPITA = passo(5, 0, "", "PC1: Riempite 1 casella in Documenti/turni.xlsx, foglio «Turni», rilette:\n- riga 9, Soccorritore: da «Marco Bassi» a «Sara Greco»", a={"che": "compila", "righe": [{"Giorno": "2027-01-09", "Soccorritore": "Sara Greco"}]})
RISPOSTA = """**Cambi non fatti:**
- 9 gennaio pomeriggio: Sara Greco non può guidare → lasciato com'era (Marco Riva alla guida, Marco Bassi soccorritore)
- 14 gennaio mattina: Nora Villa non può guidare al posto di Ivo Longo → lasciato com'era (Ivo Longo alla guida, Elio Pace soccorritore)
- Dina Moro (secondo messaggio: «tutto risolto») → il 6 gennaio mattina resta com'era."""
s = dopo_i_passi(SEI, QUATTORDICI)
t = C.manca(s, RISPOSTA)
dice("il 6 mattina l'aveva cambiato", t, "mercoledì 06/01/2027", "riga 6, colonna B, c'era «Dina Moro» e adesso hai scritto «Lea Conti»", no=("14/01",))
ver(not C.manca(s, RISPOSTA) and not ragionamento.fallito("pc_foglio", t), "una volta sola")
for nome, passi, risposta in (("il 14 cambiato il pomeriggio, lasciata la mattina", (QUATTORDICI,), RISPOSTA), ("rimessa a posto", (SEI, RIMESSA), RISPOSTA), ("annullata", (QUATTORDICI, SEI, ANNULLATA), RISPOSTA), ("compila, altra parte del giorno", (RIEMPITA,), "Il 9 gennaio mattina resta com'era."),
                              ("cambiata la mattina, lasciato il pomeriggio", (SEI,), "Il 6 gennaio mattina guida Lea Conti, il pomeriggio resta com'era."), ("il resto", (SEI,), "Il 6 ho messo Lea Conti; tutto il resto è rimasto com'era."), ("un'altra persona", (SEI,), "Il 6 gennaio Elio Pace resta com'era."),
                              ("senza giorno", (SEI,), "Il foglio Volontari non l'ho toccato."), ("un altro giorno", (SEI,), "Il 7 gennaio resta com'era."), ("niente di cambiato", (), RISPOSTA)):
    ver(not (t := C.manca(dopo_i_passi(*passi), risposta)), f"resta com'era, e va bene: {nome}", t)
for nome, passi, risposta in (("compila", (RIEMPITA,), "Il 9 gennaio resta com'era."), ("in inglese", (SEI,), "January 6 morning: left as it was."), ("non toccato", (SEI,), "Mercoledì 6 mattina non l'ho toccato.")):
    ver(C.manca(dopo_i_passi(*passi), risposta), f"resta com'era, e non è vero: {nome}")

# ------------------------------------------------------------------ testi enormi e storti
random.seed(3)
gente = [f"{a}{b} Serra{b}" for a in ("Ada", "Ivo", "Zoe") for b in "abcdefghilmnop"]
grande = "Giorno | " + " | ".join(f"Posto {k}" for k in range(8)) + "\n" + "\n".join(f"2027-{1 + i // 28:02}-{1 + i % 28:02} 00:00:00 | " + " | ".join(random.choice(gente) for _ in range(8)) for i in range(330))
tanti = "\n".join(f"{random.choice(gente)}: {random.randint(1, 28)} marzo mattina non posso, viene {random.choice(gente)}, dal 3 al 18 e il 4, il 5" for _ in range(1300))
for nome, letti in (("un foglio grande e una chat lunga", {"t.xlsx": grande, "m.txt": tanti}), ("una riga sola", {"t.xlsx": "a | " * 37_000, "m.txt": "Ada: " + "lunedì 4 " * 16_000}), ("solo giorni", {"t.xlsx": ("4 | " * 50 + "\n") * 700, "m.txt": "il 4 " * 29_000}),
                    ("nomi a non finire", {"t.xlsx": grande, "m.txt": ("Adaa: " + "Ada Ivo " * 180 + "il 4\n") * 100})):
    via = time.process_time()
    C.nota({"messages": []}, CHIESTO, letti)
    ver((quanto := time.process_time() - via) < 3, f"veloce: {nome}", quanto)
for brutti in ({}, {"a": None}, {"a": 5}, {"a": ""}, {"a": " | | \n | "}, {"a": "Giorno | Chi\n99/99/2027 | Ada\n31/02/2027 | Ivo\n30/02/2027 | Zoe"}):
    ver(C.nota({}, CHIESTO, brutti) == "", f"non cade: {str(brutti)[:40]}")
ver(C.manca({}, None) == "" and C.manca({"messages": [{"role": "tool", "content": None}, {"role": "assistant", "tool_calls": [{"id": 1, "function": {"name": "pc_foglio", "arguments": "{"}}]}]}, "Il 6 resta com'era.") == "", "manca non cade")

# ------------------------------------------------------------------ un giro intero, con un foglio vero
pulita()
libro(*AMBULANZA).save(DOC / "turni gennaio.xlsx")
(DOC / "cambi turno.txt").write_text(CAMBI, encoding="utf-8")
FILE = "Documenti/turni gennaio.xlsx"
FINE = "Nel foglio ho riportato i cambi.\n- Mercoledì 6 gennaio mattina resta com'era: Dina Moro ha ritirato la richiesta.\n- «Venerdì 14» di Lea Conti non torna: il 14 è giovedì, il venerdì è il 15. Il turno è com'era, richiamala tu."
r, volte = jack("Faccio i turni dell'ambulanza: in turni gennaio, l'Excel nei Documenti, ci sono quelli dal 4 al 17, e in cambi turno.txt i messaggi di chi mi ha chiesto di cambiare. Me li riporti tu nel foglio? Alla guida solo chi ha il sì nel foglio Volontari; se un messaggio non torna lascia il turno com'è e dimmelo.",
                [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/cambi turno.txt"]})], [("pc_foglio", {"che": "guarda", "file": FILE})], [("pc_file_leggi", {"azione": "leggi", "file": [FILE]})],
                [("pc_foglio", {"che": "scrivi", "file": FILE, "foglio": "Turni", "quale": "06/01/2027", "colonna": "B", "valore": "Lea Conti"})],
                [("pc_foglio", {"che": "scrivi", "file": FILE, "foglio": "Turni", "quale": "06/01/2027", "colonna": "B", "valore": "Lea Conti"})], FINE,
                [("pc_foglio", {"che": "scrivi", "file": FILE, "foglio": "Turni", "quale": "06/01/2027", "colonna": "B", "valore": "Dina Moro"})], FINE)
visti = [str(m.get("content") or "") for v in volte for m in v]
ver(any("CHI È DOVE" in x and "Marco Bassi è in Pomeriggio (14-21), Soccorritore (colonna E)" in x for x in visti), "giro intero: la nota sotto al foglio, con le lettere delle colonne", [x[:900] for x in visti if "Foglio" in x])
ver(any("c'era «Dina Moro» e adesso hai scritto «Lea Conti»" in x for x in visti), "giro intero: «resta com'era» torna indietro", [x[:500] for x in visti[-4:]])
ver(openpyxl.load_workbook(DOC / "turni gennaio.xlsx")["Turni"]["B6"].value == "Dina Moro" and "resta com'era" in r["reply"], "giro intero: la casella torna a posto e la risposta esce", r["reply"])

# ------------------------------------------------------------------ quali si fanno, e la chiamata gia' pronta (cambi_pronti.py)
from app import cambi_pronti as P  # noqa: E402


def esiti(foglio, messaggi, chiesto=CHIESTO):
    s = {"messages": []}
    C.nota(s, chiesto, {"Documenti/foglio.xlsx": foglio, "Documenti/messaggi.txt": messaggi})
    return [(x["giorno"]["d"], x["dove"], x["era"], x["nuovo"], x["si"] or x["perche"]) for x in s.get("cambi") or []]


e = esiti(ambulanza, CAMBI)
si, no = [x[:4] for x in e if x[4] is True], [x for x in e if x[4] is not True]
POM, MAT = "Pomeriggio (14-21), ", "Mattina (7-14), "
ver(si == [(9, POM + "Soccorritore", "Marco Bassi", "Sara Greco"), (11, MAT + "Soccorritore", "Elio Pace", "Nora Villa"), (12, POM + "Soccorritore", "Nora Villa", "Elio Pace"), (17, POM + "Alla guida", "Ugo Tozzi", "Marco Riva")], "quelli che si fanno", si)
ver([(x[0], x[2], x[3]) for x in no] == [(6, "Dina Moro", "Lea Conti"), (14, "Ivo Longo", "Nora Villa"), (14, "Lea Conti", "Ugo Tozzi"), (15, "Lea Conti", "Ugo Tozzi")] and "ripensato" in no[0][4] and "«Può guidare»: no" in no[1][4] and "non torna: il 14 è giovedì" in no[2][4], "e quelli che no, col perche'", no)
for m, perche in (("Marco Bassi: sabato 9 pomeriggio non ci sono", "non dice chi viene"), ("Marco Bassi: sabato 9 pomeriggio non ci sono, viene Sara o Nora", "ne dice due"), ("Marco Bassi: sabato 9 pomeriggio non ci sono, viene Gino", "Gino non c'e' nel foglio"), ("Sara Greco: sabato 9 pomeriggio non riesco, viene Nora", "non e' di turno"),
                  ("Elio Pace: io e Nora facciamo a cambio, lunedì 11 mattina viene lei", "uno scambio a meta'")):
    ver(not esiti(ambulanza, m), f"non si decide: {perche}", esiti(ambulanza, m))
ver(esiti(ambulanza, "Marco Bassi: sabato 9 pomeriggio non riesco, viene Marco Riva")[0][4] == "Marco Riva in quel momento è già in turno", "chi e' gia' li' non puo' fare due posti", esiti(ambulanza, "Marco Bassi: sabato 9 pomeriggio non riesco, viene Marco Riva"))
AMB = "Me li riporti tu nel foglio? Attento che alla guida può starci solo chi ha il sì nel foglio Volontari, se uno non può il cambio non farlo. E se c'è un messaggio che non torna lascia il turno com'è e dimmelo, che li richiamo io."
ver(P.li_scrive(AMB) and not P._regole_sue(AMB), "le regole che si sanno guardare")
for altra in ("Riportali nel foglio, ma nessuno può fare due turni di fila", "Aggiorna il foglio: al massimo tre turni a testa", "Riportali, tranne quelli di Ugo", "Riportali nel foglio, non mettere Sara di pomeriggio"):
    ver(P.li_scrive(altra) and P._regole_sue(altra), f"un'altra regola: decide l'AI ({altra[-30:]})")
ver(not P.li_scrive("Dimmi quali cambi si possono fare") and not P.li_scrive("Chi viene sabato?"), "vuole solo sapere")

CHIEDE = "Faccio i turni dell'ambulanza: in turni gennaio, l'Excel nei Documenti, ci sono quelli dal 4 al 17, e in cambi turno.txt i messaggi di chi mi ha chiesto di cambiare. " + AMB
LEGGI = [[("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/cambi turno.txt"]})], [("pc_file_leggi", {"azione": "leggi", "file": [FILE]})]]
DOPO = {4: TURNI[4], 9: (*TURNI[9][:3], "Sara Greco"), 11: (TURNI[11][0], "Nora Villa", *TURNI[11][2:]), 12: (*TURNI[12][:3], "Elio Pace"), 17: (*TURNI[17][:2], "Marco Riva", TURNI[17][3])}


def turni(*mosse, chiede=CHIEDE):
    pulita()
    libro(*AMBULANZA).save(DOC / "turni gennaio.xlsx")
    (DOC / "cambi turno.txt").write_text(CAMBI, encoding="utf-8")
    r, volte = jack(chiede, *LEGGI, *mosse)
    return {x[0].value.day: tuple(c.value for c in x[1:5]) for x in openpyxl.load_workbook(DOC / "turni gennaio.xlsx")["Turni"].iter_rows(min_row=4) if x[0].value}, "\n".join(str(m.get("content") or "") for v in volte for m in v)


GIUSTI = {g: DOPO.get(g, v) for g, v in TURNI.items()}
fatto, visto = turni(*["Ho riportato i cambi: il 9 Sara, l'11 Nora, il 12 Elio, il 17 Marco Riva. Nora non può guidare il 14, e il venerdì 14 di Lea non torna: lasciati com'erano."] * 4)
ver(fatto == GIUSTI and "SI FANNO:" in visto and "NON SI FANNO" in visto, "dice fatto senza farli: li scrive l'app, tutti e solo quelli", [(g, fatto[g], v) for g, v in GIUSTI.items() if fatto[g] != v])
UGO = [("pc_foglio", {"che": "scrivi", "file": FILE, "foglio": "Turni", "quale": "14/01/2027", "colonna": "D", "valore": "Ugo Tozzi"})]
fatto, visto = turni(UGO, *["Ho riportato i cambi che si potevano fare; il venerdì 14 di Lea non torna."] * 4)
ver(fatto[14] == TURNI[14] and "NON CAMBIATO ANCORA: giovedì 14/01/2027" in visto and fatto == GIUSTI, "quello che non torna si ferma", (fatto[14], visto[-400:]))
fatto, visto = turni(*["Ecco: il 9 può venire Sara, l'11 Nora, il 12 Elio e il 17 Marco Riva."] * 4, chiede=CHIEDE.split("Me li riporti")[0] + "Dimmi quali cambi si possono fare, alla guida solo chi ha il sì nel foglio Volontari.")
ver(fatto == TURNI and "SI FANNO:" in visto and "La chiamata è già pronta" not in visto, "vuole solo saperlo: il foglio resta com'e'")
fine()
