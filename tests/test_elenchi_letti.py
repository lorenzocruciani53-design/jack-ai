"""Una classifica, le estrazioni del lotto, le partite, i treni, gli annunci: la risposta e' un elenco, e dalla pagina letta deve arrivare all'AI tutto intero (app/elenchi_letti.py, 31/12/2026).

Con tre pezzetti per pagina rispondeva «apri la pagina ufficiale», e la classifica completa l'aveva letta. Le pagine qui sono finte e in disordine come quelle vere: cookie, menu, una cella per riga,
voci scritte due volte. Senza AI e senza rete; squadre e citta' vere, case e alberghi inventati."""
from richiesta_intera import esci, oggi_e, ver  # noqa: I001 - per primo: svuota le chiavi

import asyncio
import re
import time
from datetime import date

from app import elenchi_letti as E, ricerca_profonda as P, search, webpage

oggi_e(2026, 12, 31, 12)   # un giovedi'
OGGI = date(2026, 12, 31)
COOKIE = ["Questo sito usa i cookie", "Noi e i nostri 842 partner archiviamo informazioni sul dispositivo.", "Accetta tutti", "Rifiuta",
          *(x for nome, giorni in (("_ga", 730), ("_gid", 1), ("_fbp", 90), ("NID", 180), ("IDE", 390), ("_gcl_au", 90)) for x in (nome, "Statistica", str(giorni), "giorni"))]
MENU = ["Home", "Classifica Serie A", "Calendario e partite", "Estrazioni del lotto", "Treni Lecce - Bari", "Case in affitto a Lecce", "Abbonati", "Accedi", "Cerca"]
PIEDE = ["Pubblicità", "Chi siamo", "Privacy", "© 2026 Verdolini Editore - P.IVA 00000000000", "Seguici su", "Instagram"]
CLASSIFICA, LOTTO, PARTITE, TRENI, CASE = "classifica serie A", "ultime estrazioni del lotto", "calendario serie A", "treni da Lecce a Bari domani", "case in affitto a Lecce"


def pagina(*righe):
    return "\n".join([*COOKIE, *MENU, *righe, *PIEDE])


STORTE = []   # gli elenchi con una riga che nella pagina non c'e', o che ha cambiato posto


def voci(testo, domanda):
    """Le righe dell'elenco, una per una. Vengono tutte dalla pagina e nello stesso ordine: intere, o accorciate coi puntini."""
    v, resto = re.split(r" / |\n\s*", E.trova(testo, domanda, OGGI)[1]), iter(E._unite([" ".join(r.split()) for r in testo.split("\n") if r.strip()]))
    if v != [""] and not all(any(x == r or x.endswith("…") and r.startswith(x[:-1]) for r in resto) for x in v if not x.startswith("…")):
        STORTE.append((domanda, v))
    return v


def di_fila(pezzo, righe):
    """Ci sono tutte, una attaccata all'altra: il numero sta accanto a chi e' suo."""
    return any(righe[i:i + len(pezzo)] == list(pezzo) for i in range(len(righe)))


# ---- 1. che elenco vuole, e quando non ne vuole nessuno
for tipo, domande in {
        "classifica": (CLASSIFICA, "Com'è messo il Lecce in CLASSIFICA?", "la graduatoria del concorso per la scuola a Lecce", "Premier League standings"),
        "numeri": ("estrazioni del lotto di ieri", "che numeri sono usciti al Superenalotto?", "10 e lotto di stasera", "i numeri vincenti dell'Eurojackpot"),
        "partite": ("prossima giornata di serie A", "quando gioca il Lecce?", "che partite ci sono stasera in Serie A?", "Juventus fixtures"),
        "viaggi": ("treni da Lecce a Bari domani mattina", "a che ora parte l'ultimo treno per Bari?", "orari degli autobus Lecce Gallipoli", "trains from Rome to Florence tomorrow"),
        "annunci": ("bilocale in affitto a Lecce sotto i 600 euro", "hotel a Rimini", "offerte di lavoro a Lecce", "Panda usata a Bari"),
        "": ("chi ha vinto ieri il Lecce?", "ricetta della carbonara per 4 persone", "ho litigato con mia sorella, che faccio?", "è stata una bella partita", "posso portare il cane in treno?", "c'è sciopero dei treni domani?",
             "scrivimi un annuncio per vendere la bici", "quante tasse si pagano sull'affitto?", "")}.items():
    male = [(d, E._tipo(d)) for d in domande if E._tipo(d) != tipo or E.lo_vuole(d) != bool(tipo)]
    ver(not male, f"{len(domande)} domande: {tipo or 'nessun elenco'}", male)

# ---- 2. la classifica: venti squadre, ognuna coi suoi numeri
TESTA = ["#", "Squadra", "Pt", "G", "V", "N", "P", "GF", "GS", "DR"]
SQUADRE = [[str(posto), *r.split(), f"{int(r.split()[-2]) - int(r.split()[-1]):+d}"] for posto, r in enumerate((
    "Inter 42 17 13 3 1 40 15; Napoli 38 17 12 2 3 30 13; Milan 36 17 10 6 1 28 14; Juventus 33 17 9 6 2 26 14; Roma 32 17 10 2 5 22 12; Como 31 17 9 4 4 25 13; Bologna 28 17 8 4 5 27 17; "
    "Atalanta 26 17 7 5 5 24 20; Lazio 25 17 7 4 6 19 15; Udinese 24 17 7 3 7 20 26; Sassuolo 23 17 6 5 6 22 21; Torino 21 17 5 6 6 18 27; Cagliari 19 17 4 7 6 19 23; Genoa 18 17 4 6 7 18 24; "
    "Parma 17 17 4 5 8 12 20; Lecce 16 17 4 4 9 12 24; Monza 14 17 3 5 9 15 27; Venezia 13 17 3 4 10 14 28; Frosinone 12 17 2 6 9 13 26; Fiorentina 9 17 1 6 10 16 29").split("; "), 1)]
FASCE = {"5": ["Europa League"], "7": ["Conference League"], "18": ["Zona retrocessione"]}   # scritte in mezzo alla tabella
A_CELLE = ["Classifica Serie A 2026/2027", "Aggiornata alla 17ª giornata", *TESTA, *(c for r in SQUADRE for c in FASCE.get(r[0], []) + r), "Regolamento", "In caso di parità contano gli scontri diretti."]
v = voci(pagina(*A_CELLE), CLASSIFICA)
ver(not (male := [r for r in SQUADRE if not di_fila(r, v)]), "una cella per riga: ci sono tutte e venti, coi punti di ognuna", (male, v))
ver([x for x in v if x in {r[1] for r in SQUADRE}] == [r[1] for r in SQUADRE], "nell'ordine della pagina, e una volta sola", v)
ver(not {x for x in v if x in {*COOKIE, *PIEDE, "Regolamento"} and not x.isdigit()}, "quello che c'e' intorno resta fuori", v)
RIGHE = [" | ".join(r) for r in SQUADRE]
v = voci(pagina("Classifica Serie A 2026/2027", " | ".join(TESTA), *RIGHE), "com'è messo il Lecce in classifica?")
ver([x for x in v if x[:1].isdigit()] == RIGHE and "Classifica Serie A 2026/2027" in v, "a tabella: le venti righe intere, col titolo sopra", v)
NOTIZIE = ["Lecce, buona la prima del 2027", "di Fulvio Verdolini", "30 dicembre 2026", "Il tecnico parla alle 15:00 della partita di sabato: «La classifica della Serie A non la guardo».", "I biglietti costano da 12 a 45 euro, i treni partono ogni ora.",
           "Leggi anche", "Lotto, a Lecce una vincita da ricordare", "Affitti in salita: un bilocale costa 40 euro in più"]
v = voci(pagina(*NOTIZIE * 90, *A_CELLE), CLASSIFICA)
ver(all(di_fila(r, v) for r in SQUADRE), "in fondo a una pagina lunghissima: c'e' lo stesso", v)

# ---- 3. il lotto: undici ruote, e solo l'ultima estrazione
RUOTE = {"Bari": "71 65 20 3 88", "Cagliari": "12 45 7 90 33", "Firenze": "5 61 28 74 19", "Genova": "82 14 39 56 2", "Milano": "44 9 67 31 85", "Napoli": "23 78 50 16 62", "Palermo": "36 4 81 57 11", "Roma": "69 27 40 8 73",
         "Torino": "52 86 13 34 60", "Venezia": "18 77 25 49 6", "Nazionale": "30 63 1 84 47"}
ULTIMA, VECCHIA = [[r, *n.split()] for r, n in RUOTE.items()], [[r, *(str(int(x) % 90 + 1) for x in n.split())] for r, n in RUOTE.items()]
SOPRA = ["Estrazione di martedì 29 dicembre 2026", "Concorso n. 207"], ["Estrazione di sabato 26 dicembre 2026", "Concorso n. 206"]
v = voci(pagina(*SOPRA[0], *(x for r in ULTIMA for x in r), *SOPRA[1], *(x for r in VECCHIA for x in r)), LOTTO)
ver(all(di_fila(r, v) for r in ULTIMA) and SOPRA[0][0] in v, "una cella per riga: undici ruote coi cinque numeri, e di che giorno sono", v)
ver(not any(di_fila(r, v) for r in VECCHIA), "l'estrazione di prima non si mescola", v)
v = voci(pagina(*SOPRA[0], *(" | ".join(r) for r in ULTIMA)), LOTTO)
ver([x for x in v if x.split(" | ")[0] in RUOTE] == [" | ".join(r) for r in ULTIMA], "a tabella: undici righe intere", v)

VENTI = "2 3 5 9 12 14 20 23 36 44 45 52 61 65 69 71 78 82 86 88".split()
v = voci(pagina("Lotto e 10eLotto", SOPRA[0][0], "Numeri estratti", *VENTI, "Numero Oro", "71"), "numeri del 10 e lotto")
ver(di_fila(VENTI, v), "il 10eLotto: venti numeri in fila", v)

# ---- 4. le partite: a chi chiede la prossima giornata, quelle gia' giocate no
CASA, FUORI = ["Lecce", "Juventus", "Como", "Inter", "Milan", "Lazio", "Bologna", "Cagliari", "Atalanta", "Fiorentina"], ["Parma", "Roma", "Napoli", "Genoa", "Torino", "Udinese", "Monza", "Venezia", "Frosinone", "Sassuolo"]
ORE = ["20:45", "15:00", "18:00", "20:45", "12:30", "15:00", "18:00", "20:45", "18:30", "20:45"]
GIORNATE = {17: [date(2026, 12, 19)] * 4 + [date(2026, 12, 20)] * 6, 18: [OGGI] + [date(2027, 1, 2)] * 4 + [date(2027, 1, 3)] * 5, 19: [date(2027, 1, 9)] * 5 + [date(2027, 1, 10)] * 5}
INCONTRI = [(n, g, ora, *((a, b) if n == 17 else (b, a) if n == 18 else (a, FUORI[i - 1]))) for n, giorni in GIORNATE.items() for i, (g, ora, a, b) in enumerate(zip(giorni, ORE, CASA, FUORI))]
GIORNI, MESI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(), "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def calendario(scritto):
    righe, prima = ["Calendario Serie A 2026/2027"], (0, None)
    for n, g, ora, a, b in INCONTRI:
        righe += ([f"{n}ª Giornata"] if n != prima[0] else []) + ([scritto(g)] if g != prima[1] else []) + [ora, a, "2 - 1" if n == 17 else "-", b, "Dettagli"]
        prima = n, g
    return pagina(*righe)


for come, scritto in {"Sabato 2 gennaio 2027": lambda g: f"{GIORNI[g.weekday()].title()} {g.day} {MESI[g.month - 1]} {g.year}", "sab 2 gen": lambda g: f"{GIORNI[g.weekday()][:3]} {g.day} {MESI[g.month - 1][:3]}",
                      "02/01/2027": lambda g: f"{g:%d/%m/%Y}", "02/01": lambda g: f"{g:%d/%m}", "02.01.2027": lambda g: f"{g:%d.%m.%Y}"}.items():
    v = voci(calendario(scritto), PARTITE)
    manca = [i for i in INCONTRI if i[0] > 17 and not di_fila(i[2:], v)]
    ver(not manca and "2 - 1" not in v and scritto(date(2026, 12, 19)) not in v, f"date come «{come}»: tutte quelle da giocare, anche oggi, e nessuna di quelle giocate", (manca, v))
TABELLA = [(g, f"{g:%d/%m/%Y} | {ora} | {a} | {b}" + (" | 2 - 1" if n == 17 else "")) for n, g, ora, a, b in INCONTRI]
v = voci(pagina("Calendario Serie A 2026/2027", "Data | Ora | Casa | Ospite", *(r for _g, r in TABELLA)), PARTITE)
ver([x for x in v if x[:1].isdigit()] == [r for g, r in TABELLA if g >= OGGI], "a tabella, con la data in ogni riga: lo stesso", v)
v = voci(calendario(lambda g: f"{g.day} {MESI[g.month - 1]}"), "risultati dell'ultima giornata di serie A")
ver(all(di_fila((a, "2 - 1", b), v) for n, _g, _o, a, b in INCONTRI if n == 17), "chiede i risultati: quelle giocate ci sono, col punteggio", v)
# Il sito di una squadra: il mese e' un titolo, il giorno un numero da solo, e i gol due celle
MESE = {"Novembre": (("7", "Roma", "0", "1"), ("28", "Como", "2", "2")), "Dicembre": (("13", "Genoa", "3", "0"), ("19", "Parma", "2", "1")), "Gennaio": tuple((g, s) for g, s in zip(("2", "9", "16", "23", "30"), FUORI[3:])),
        "Febbraio": tuple((g, s) for g, s in zip(("6", "13", "20", "27"), CASA[1:])), "Marzo": (("6", "Atalanta"), ("13", "Fiorentina"))}
v = voci(pagina("Calendario Lecce 2026/27", *(x for m, giorni in MESE.items() for x in (m, *(y for g, s, *gol in giorni for y in (g, "Serie A", "15:00", "Lecce", *gol, s))))), "calendario del Lecce")
ver(all(di_fila((g, "Serie A", "15:00", "Lecce", s), v) for m in ("Gennaio", "Febbraio", "Marzo") for g, s in MESE[m]) and {"Febbraio", "Marzo"} <= set(v), "la squadra, mese per mese: tutte quelle da giocare", v)
ver(not any(di_fila(("Lecce", *gol, s), v) for m in ("Novembre", "Dicembre") for _g, s, *gol in MESE[m]) and "Dicembre" not in v, "e quelle di novembre e dicembre no", v)

# ---- 5. i treni, scritti due volte (per il telefono e per il computer)
CORSE = [("05:08", "06:52", "Regionale", "10,60 €"), ("06:05", "07:28", "Frecciargento 8302", "19,90 €"), ("07:12", "08:55", "Regionale", "10,60 €"), ("08:10", "09:36", "Intercity 610", "14,50 €"), ("10:11", "11:52", "Regionale", "10,60 €"),
         ("12:08", "13:49", "Regionale Veloce", "10,60 €"), ("14:30", "15:53", "Frecciarossa 8820", "24,90 €"), ("18:12", "19:55", "Regionale", "10,60 €"), ("21:05", "22:46", "Regionale", "10,60 €")]


def dei_treni(corse):
    return [x for p, a, treno, costa in corse for x in (p, "Lecce", a, "Bari Centrale", treno, "da", costa, "Acquista") * 2]


v = voci(pagina("Treni Lecce - Bari", "mercoledì 30 dicembre 2026", *dei_treni([("04:01", "05:44", "Regionale", "10,60 €"), ("23:17", "23:59", "Regionale", "10,60 €")]), "venerdì 1 gennaio 2027", *dei_treni(CORSE)), TRENI)
ver(all(di_fila((p, "Lecce", a), v) for p, a, *_ in CORSE), "nove treni, ognuno col suo arrivo", v)
ver([x for x in v if x in {c[0] for c in CORSE}] == [c[0] for c in CORSE], "in fila, e una volta sola", v)
ver(di_fila(("14:30", "Lecce", "15:53", "Bari Centrale", "Frecciarossa 8820", "da", "24,90 €"), v), "il prezzo sta col suo treno", v)
A_TABELLA = [" | ".join(c) for c in CORSE]
ver([x for x in voci(pagina("Treni Lecce - Bari", "Partenza | Arrivo | Treno | Prezzo", *A_TABELLA), TRENI) if x[:1].isdigit()] == A_TABELLA, "a tabella: nove righe intere")
ver("04:01" not in v and "23:17" not in v and "venerdì 1 gennaio 2027" in v, "quelli di ieri no", v)

# ---- 6. gli annunci: «€», «420», «50», «m²», «2», «local», «i»
ALLOGGI = [("Bilocale in affitto in Via Verdolini 16, Lecce", "420", "50", 2), ("Bilocale in Via dei Tigli 8, zona Salsedine, Lecce", "480", "55", 2), ("Trilocale in Viale Aurora 3, Lecce", "590", "80", 3), ("Appartamento in Via del Molo 21, Lecce", "1.150", "90", 4),
           ("Monolocale in Piazza del Faro 2, Lecce", "350", "30", 1), ("Bilocale in Via Salsedine 5, Lecce", "500", "60", 2)]
FILTRI = ["Prezzo", *(f"{come} €{n}" for come in ("Da", "Fino a") for n in ("200", "300", "400", "500", "600", "800", "1.000", "1.500")), "Superficie", "Locali", "1", "2", "3", "4", "5+"]
RACCONTO = "Proponiamo in affitto un luminoso appartamento al secondo piano di una palazzina tranquilla, vicino a scuole, negozi e fermata dell'autobus."
v = voci(pagina("Case in affitto a Lecce", "6 annunci", *FILTRI, *(x for t, e, m, n in ALLOGGI for x in ("7 foto", t, "€", e, "/mese", m, "m²", str(n), "local", "e" if n == 1 else "i", "1", "bagn", "o", RACCONTO, "Contatta", "Salva", "Immobiliare Verdolini") * 2)), CASE)
ver(all(di_fila((t, f"€ {e}", f"{m} m²", "1 locale" if n == 1 else f"{n} locali", "1 bagno"), v) for t, e, m, n in ALLOGGI), "ogni casa col suo prezzo, i metri e i locali", v)
ver([x for x in v if x in {a[0] for a in ALLOGGI}] == [a[0] for a in ALLOGGI], "nell'ordine del sito, e una volta sola", v)
ver(not {"Contatta", "Salva", "Immobiliare Verdolini", "7 foto"} & set(v) and not any(x.startswith(RACCONTO[:20]) for x in v), "pulsanti, agenzia e descrizione restano fuori", v)
ALBERGHI = [("Hotel Verdolini", "Viale Salsedine 12, Rimini", "7,7", "34 €"), ("Pensione Fulvio", "Via del Faro 7, Rimini", "8,1", "48 €"), ("Residenza Ines", "Via dei Tigli 90, Rimini", "9,0", "72 €"), ("Hotel Il Molo", "Lungomare Aurora 4, Rimini", "7,2", "39 €")]
v = voci(pagina("Hotel a Rimini", *(x for a in ALBERGHI for x in (*a, "a notte", "Vedi offerta"))), "hotel a Rimini")
ver(all(di_fila(a, v) for a in ALBERGHI), "gli alberghi: nome, via, voto e prezzo", v)
ver(E._unite(["€", "600", "60", "m²", "2", "local", "i", "1", "bagn", "o"]) == ["€ 600", "60 m²", "2 locali", "1 bagno"], "le celle tagliate tornano intere")
INTERE = ["Bari", "71", "65", "2 locali", "", "km", "50", "Lecce", "3", "local"]
ver(E._unite(INTERE) == INTERE and E._unite([]) == [] and E._unite(["€"]) == ["€"], "e le altre restano com'erano", E._unite(INTERE))

# ---- 7. qui l'elenco non c'e', o e' di un'altra cosa
for nome, righe in {"solo cookie, menu e fondo": [], "le notizie": NOTIZIE, "gli orari di un bar": ["Bar Aurora, Lecce", "Aperti tutti i giorni", "Lunedì - sabato", "06:00 - 21:00", "Domenica", "07:00 - 13:00"], "i filtri di un sito di case": ["Case in affitto a Lecce", *FILTRI],
                    "una ricetta": ["Carbonara per 4 persone", "350 g di spaghetti", "150 g di guanciale", "4 tuorli", "Cuoci per 10 minuti.", "Pronta in 25 minuti", "Costa circa 6 euro"]}.items():
    male = [(d, x) for d in (CLASSIFICA, LOTTO, PARTITE, TRENI, CASE) if (x := E.trova(pagina(*righe), d, OGGI)) != (0.0, "")]
    ver(not male, f"{nome}: niente", male)
male = [(d, x) for d in (TRENI, PARTITE) if (x := E.trova(pagina("Il bar della stazione", *(x for i in range(5, 24) for x in (f"Piatto {i}", f"{i}.50 €"))), d, OGGI)[1])]
ver(not male, "«12.50 €» e' un prezzo, non un'ora", male)
male = [(d, x) for d in ("chi ha vinto ieri il Lecce?", "ricetta della carbonara", TRENI, CASE) if (x := E.trova(pagina(*A_CELLE), d, OGGI)[1])]
ver(not male, "la classifica non esce per chi chiede un'altra cosa", male)

# ---- 8. quanto e' lungo: si ferma alla fine di una riga, e comincia dalla prima
LUNGHE = {CLASSIFICA: lambda i: (f"Squadra {i}", str(i % 90), "17"), LOTTO: lambda i: (f"Ruota {i}", "71", "65", "20", "3", "88"), PARTITE: lambda i: ("20:45", f"Casa {i}", f"Ospite {i}"), TRENI: lambda i: (f"Regionale {i}", "06:05", "07:28"),
          CASE: lambda i: (f"Bilocale numero {i} in Via del Faro, Lecce", "€", "420")}
for domanda, una in LUNGHE.items():
    righe = [x for i in range(1, 500) for x in una(i)]
    testo = pagina(domanda.capitalize(), *righe)
    e, v = E.trova(testo, domanda, OGGI)[1], voci(testo, domanda)
    numeri = [int(m[1]) for m in re.finditer(r"(?:Squadra|Ruota|Casa|Regionale|numero) (\d+)", e)]
    massimo = E.QUANTO * (E.QUANTE if domanda in (CLASSIFICA, PARTITE, TRENI) else 1)   # la classifica, il calendario e tutti i treni del giorno prendono anche il posto dell'altra pagina
    ver(massimo * .7 < len(e) <= massimo and e.endswith(E.CONTINUA), f"«{domanda}»: pieno, mai oltre {massimo} caratteri, e dice che continua", (len(e), e[-60:]))
    ver(numeri == list(range(1, len(numeri) + 1)), f"«{domanda}»: dalla prima e senza buchi", v[-3:])
infinita = "Bilocale in affitto a Lecce in Via del Faro, 420 € al mese, " + "luminoso e silenzioso " * 20
v = [x for x in voci(pagina(*(f"{i} {infinita}" for i in range(8))), CASE) if "420 €" in x]
ver(len(v) == 8 and all(x.endswith("…") and f"{i} {infinita}".startswith(x[:-1]) and f"{i} {infinita}"[len(x) - 1] == " " for i, x in enumerate(v)), "una riga lunghissima si accorcia alla fine di una parola, e lo dice", v)

ver(not STORTE, "in tutti gli elenchi fin qui: nessuna riga inventata, spostata o tagliata senza dirlo", STORTE)

# ---- 9. pagine rotte o enormi
for testo, domanda in (("", CLASSIFICA), (None, CLASSIFICA), (12, CLASSIFICA), (pagina(*A_CELLE), None), (pagina(*A_CELLE), ""), (None, None)):
    ver(E.trova(testo, domanda, OGGI) == (0.0, ""), f"{str(testo)[:9]!r} e {domanda!r}: niente, senza cadere")
ver(not E.lo_vuole(None) and not E.lo_vuole(5) and not E.lo_vuole(""), "una domanda che non e' un testo non vuole niente")
STRANE = ["½", "Ⅷ", "٣", "31/02/2026", "99/99", "0/0/0000", "00:00", "€", "€ €", "|", "| |", "1|", ":12", "12:", "\u200b", "…", "+", "1.000.000", "\x00", "🚆"]
caduti = []
for domanda in LUNGHE:
    for strana in STRANE:
        try:
            E.trova("\n".join(["Gennaio", strana, *(x for i in range(9) for x in LUNGHE[domanda](i)), strana, "Febbraio 2027", strana, strana]), domanda, OGGI)
        except Exception as x:  # noqa: BLE001 - qui conta che non cada niente
            caduti.append((strana, domanda, repr(x)))
ver(not caduti, "righe senza senso: non cade", caduti)
N = 300_000
ENORMI = {"lettere": "a" * N, "parole": "ab " * (N // 3), "spazi": " " * N, "numeri": "1" * N, "numeri staccati": "12 " * (N // 3), "a capo": "\n" * N, "un numero per riga": "7\n" * (N // 2), "numeri diversi": "\n".join(str(i % 97) for i in range(N // 3)),
          "un'ora per riga": "\n".join(f"{i % 24}:{i % 50 + 10}" for i in range(N // 6)), "un prezzo per riga": "\n".join(f"{i % 900 + 100} €" for i in range(N // 6)), "celle": "€\n1\n" * (N // 4), "stanghette": "|" * N, "date": "\n".join(f"{i % 28 + 1}/{i % 12 + 1}" for i in range(N // 5)),
          "mesi": "gennaio\n1\n" * (N // 10), "gruppi": "\n".join(x for i in range(N // 40) for x in ("10:00 11:00", "12:00 13:00", *(f"riga {i} {j}" for j in range(11))))}
for nome, testo in ENORMI.items():
    tempi = []
    for domanda in LUNGHE:
        da = time.process_time()
        E.trova(testo, domanda, OGGI)
        tempi.append(round(time.process_time() - da, 2))
    ver(max(tempi) < 1, f"{N} caratteri, {nome}: in un attimo", tempi)
da = time.process_time()
E.trova(pagina(*A_CELLE), f"{CLASSIFICA} " * 15_000, OGGI)
ver(time.process_time() - da < 1, "anche una domanda di 300000 caratteri", time.process_time() - da)

# ---- 10. di tante pagine, le migliori
TROVATI = [(2.0, "05:08 / Lecce / 06:52"), (0.0, ""), *((3.0 + n, f"Bari {n} / 7{n} / 6{n}") for n in range(E.QUANTE))]
ver(E.i_migliori(TROVATI) == ["", "", *(t for _v, t in TROVATI[2:])], f"le {E.QUANTE} che valgono di piu', ognuna dov'era", E.i_migliori(TROVATI))
B, C = (3.5, "Bari / 71 / 65 / 20"), (2.5, "1 | Inter | 42\n    2 | Napoli | 38")
ver(E.i_migliori([C, B, (3.0, B[1] + " / 3")]) == [C[1], B[1], ""], "lo stesso elenco su due pagine: una volta", E.i_migliori([C, B, (3.0, B[1] + " / 3")]))
ver(E.i_migliori([]) == [] and E.i_migliori([(0.0, "")] * 3) == [""] * 3, "nessun elenco: niente")

# ---- 11. nella ricerca: la pagina letta porta con se' il suo elenco, e la fonte resta scritta
GIRONI = {f"https://calcio{n}.verdolini.test/girone": [f"{i} | {r[1]} {n} | {int(r[2]) + n} | 17" for i, r in enumerate(SQUADRE, 1)] for n in range(1, E.QUANTE + 2)}
PAGINE = {u: pagina(f"Classifica Serie A, girone {n}", *righe) for n, (u, righe) in enumerate(GIRONI.items(), 1)}
PAGINE |= {"https://notizie.aurora.test/lecce": pagina(*NOTIZIE), "https://lunga.aurora.test/": pagina(*NOTIZIE * 60, *A_CELLE), "https://partite.aurora.test/": calendario(lambda g: f"{g:%d/%m/%Y}")}
RISULTATI = [{"titolo": f"Fonte {n}", "url": u, "testo": f"Anteprima numero {n}"} for n, u in enumerate([*GIRONI, "https://notizie.aurora.test/lecce", "https://chiusa.aurora.test/"][:P.FONTI], 1)]
CHIESTE = []


async def leggi_pagina(url, massimo=webpage.MAX_CHARS):
    CHIESTE.append((url, massimo))
    if url not in PAGINE:
        raise webpage.LetturaLinkError("non si apre")
    return PAGINE[url][:massimo]


webpage.leggi_pagina = leggi_pagina
search.risultati_subito = search.risultati_per_browser = lambda *_a, **_k: [dict(r) for r in RISULTATI]


def letta(url, domanda):
    return asyncio.run(P._leggi({"titolo": "Fonte", "url": url, "testo": "Anteprima"}, domanda, 4.0))


url, righe = next(iter(GIRONI.items()))
x = letta(url, CLASSIFICA)
ver(isinstance(x, P.Letta) and all(r in x.elenco[1] for r in righe) and x.startswith("  · ") and righe[-1] not in x, "la pagina letta: i pezzi come sempre, e accanto l'elenco intero", (x, x.elenco))
ver("16 / Lecce / 16" in letta("https://lunga.aurora.test/", CLASSIFICA).elenco[1], "la classifica in fondo: la pagina si legge piu' a lungo", CHIESTE[-1])
x = letta("https://partite.aurora.test/", PARTITE)
ver("02/01/2027" in x.elenco[1] and "19/12/2026" not in x.elenco[1], "le partite passate si contano dal giorno di oggi", x.elenco)
x = letta(url, "chi ha vinto ieri il Lecce?")
ver(getattr(x, "elenco", (0.0, "")) == (0.0, "") and CHIESTE[-1][1] == webpage.MAX_CHARS, "un'altra domanda: niente elenco, e la pagina si legge come prima", CHIESTE[-1])
ver(letta("https://chiusa.aurora.test/", CLASSIFICA) == "", "una pagina che non si apre: niente")

for nome, cerca in (("subito", P.subito), ("approfondisci", P.approfondisci)):
    testo = asyncio.run(cerca(CLASSIFICA))
    blocchi = {r["url"]: next((b for b in re.split(r"\n(?=- )", testo) if b.startswith(f"- {r['titolo']}: {r['testo']} ({r['url']})\n")), "") for r in RISULTATI}
    ver(all(blocchi.values()), f"{nome}: di ogni pagina resta scritto da dove viene", testo)
    intere = [u for u, sue in GIRONI.items() if all(r in blocchi[u] for r in sue)]
    ver(len(intere) == E.QUANTE and sum(sue[-1] in testo for sue in GIRONI.values()) == E.QUANTE, f"{nome}: {len(GIRONI)} pagine con la classifica, l'elenco intero solo da {E.QUANTE}, ognuno sotto la sua", testo)
    ver(testo.count(E.DILLO) == 1, f"{nome}: all'AI si dice di scriverlo, una volta", testo[:900])
    testo = asyncio.run(cerca("chi ha vinto ieri il Lecce?"))
    ver("Fonte 1" in testo and E.DILLO not in testo and not any(all(r in testo for r in sue) for sue in GIRONI.values()), f"{nome}: un'altra domanda, e resta com'era", testo)

PREZZI = [pagina("Case in affitto a Lecce", *(x for t, e, m, _n in ALLOGGI for x in (t, f"{int(e.replace('.', '')) + piu} €", f"{m} m²"))) for piu in (0, 7)]
PAGINE |= {f"https://case{n}.aurora.test/": p for n, p in enumerate(PREZZI)}
fonti = [{"titolo": f"Case {n}", "url": f"https://case{n}.aurora.test/", "testo": ""} for n in (0, 1)]
testo = P._scrivi(fonti, [letta(f["url"], CASE) for f in fonti])
ver("420 €" in testo and "427 €" in testo and "ATTENZIONE" not in testo, "due siti di case hanno prezzi diversi, e non e' una contraddizione", testo)
testo = P._scrivi(fonti, ["  · Il biglietto costa 12 €", "  · Il biglietto costa 15 €"])
ver("ATTENZIONE" in testo and E.DILLO not in testo, "per un prezzo solo si', come prima", testo)
testo = P._scrivi(fonti, [letta(f["url"], CASE) for f in fonti], "", [{"titolo": "Case in affitto a Lecce", "url": "https://dirette.aurora.test/", "testo": "annunci di adesso", "elenco": "Bilocale in Via Verdolini 16 | 420 €"}])
ver(testo.index("dirette.aurora.test") < testo.index("case0.aurora.test") and "Trilocale in Viale Aurora 3, Lecce / 590 €" not in testo and testo.count(E.DILLO) == 1, "se c'e' gia' l'elenco pronto, basta quello", testo)

# ================================================================== i difetti trovati rileggendo il codice, coi dati piu' piccoli per rifarli
def esce(domanda, *righe, oggi=OGGI):   # senza cookie e senza menu: conta solo quello che c'e' scritto
    return E.trova("\n".join(righe), domanda, oggi)[1]


DI_CASA, OSPITI = "Lecce Juventus Como Inter Milan Lazio Bologna Cagliari Atalanta Fiorentina".split(), "Parma Roma Napoli Genoa Torino Udinese Monza Venezia Frosinone Sassuolo".split()
ORARIO = [f"{h:02}:10 | {h + 1:02}:19 | Regionale | 10,60 €" for h in range(5, 21, 2)]

# una data qualsiasi sopra l'elenco lo cancella
for sopra in ("Orario in vigore dal 13 dicembre 2026 al 12 giugno 2027", "Pagina aggiornata il 30/12/2026"):
    e = esce(TRENI, "Treni Lecce - Bari", sopra, *ORARIO)
    ver("05:10" in e and "19:10" in e, sopra, repr(e))
e = esce("prossima giornata di serie A", "Serie A, le partite della 18ª giornata", "29 dicembre 2026 | 11:20", "Sabato", *(x for a, b in zip(DI_CASA, OSPITI) for x in ("15:00", b, a)))
ver("Parma / Lecce" in e, "un articolo di due giorni fa coi giorni a parole", repr(e))
e = esce(TRENI, "Treni Lecce - Bari", "Dicembre 2026", *map(str, range(1, 32)), "Cerca", *ORARIO)
ver("05:10" in e, "il calendarietto del sito, sopra i treni", repr(e))

# si ferma a QUANTO e non lo dice
corse = [(f"{p // 60:02}:{p % 60:02}", f"{(p + 101) // 60 % 24:02}:{(p + 101) % 60:02}") for p in range(300, 300 + 28 * 38, 38)]
e = esce("a che ora parte l'ultimo treno da Lecce per Bari?", "Treni Lecce - Bari", *(x for p, a in corse for x in (p, "Lecce", a, "Bari Centrale", "1h 41m", "Regionale", "diretto", "da", "10,60 €")))
ver(corse[-1][0] in e or "…" in e[-60:], f"28 treni: l'ultimo ({corse[-1][0]}) c'e', o si dice che ce ne sono altri", e[-80:])
e = esce("chi è ultimo in classifica?", "Classifica Serie A", *(f"{i} | {n} | {60 - i} | " + " | ".join(["17 | 10 | 4 | 3 | 28 | 14"] * 3) for i, n in enumerate(DI_CASA + OSPITI, 1)))
ver("20 | Sassuolo" in e or "…" in e[-60:], "la classifica con totale, casa e fuori: l'ultima c'e', o si dice che manca", e[-90:])

# un numero scritto in modo strano fa cadere il conto, e con lui tutta la ricerca
for strana in ("②", "²"):
    try:
        E.trova(f"Gennaio 2027\n{strana}\n10:00\n11:00\n12:00\n13:00", TRENI, OGGI)
        ver(True, f"«{strana}» da solo sotto al mese")
    except ValueError as x:
        ver(False, f"«{strana}» da solo sotto al mese", repr(x))

# il risultato e l'ora presi per una data
dopo = ["Sabato 2 gennaio 2027", *(x for a, b in zip(DI_CASA, OSPITI) for x in ("15:00", b, a))]
e = esce("prossima giornata di serie A", "Serie A, giornata per giornata", "Sabato 19 dicembre 2026", "18:00 Lecce - Parma 2-1", "20:45 Juventus - Roma 1-1", *dopo)
ver("Parma / Lecce" in e and "2-1" not in e and "1-1" not in e, "«2-1» non e' il 2 gennaio: le partite giocate restano fuori", e[:120])
e = esce(TRENI, "Treni Lecce - Bari", *(x for p, a in (("5.08", "6.52"), ("7.12", "8.55"), ("10.11", "11.52"), ("12.08", "13.49"), ("18.12", "19.55")) for x in (p, "Lecce", a, "Bari")))
ver("7.12 / Lecce / 8.55" in e, "«7.12» e «18.12» sono ore, non il 7 e il 18 dicembre", repr(e))
e = esce(TRENI, "Treni Lecce - Bari", "Aggiornato 2 settimane fa", *ORARIO)
ver("05:10" in e, "«2 settimane» non e' il 2 settembre", repr(e))
e = esce("che partite di tennis ci sono domani", "Tennis, il programma di domani", "Precedenti: 3 set a 1", *(x for h in range(11, 22) for x in (f"{h}:00", f"Giocatore {h}", f"Avversario {h}")))
ver("11:00" in e, "«3 set» non e' il 3 settembre", repr(e))

# due righe senza numeri in mezzo
e = esce("classifica serie A", "Classifica Serie A", *(x for i, n in enumerate(DI_CASA, 1) for x in (str(i), n, n[:3].upper(), str(50 - i), "17", "10", "4", "3")))
ver("10 / Fiorentina" in e, "il nome e la sigla", repr(e))
e = esce("classifica piloti formula 1", "Classifica piloti Formula 1", *(x for i in range(1, 11) for x in (str(i), f"Pilota {i}", "Ferrari", str(400 - i))))
ver("Pilota 10" in e, "il pilota e la scuderia", repr(e))
meta = [f"{i} | {n} | {60 - i} | 17 | 10 | 4" for i, n in enumerate(DI_CASA + OSPITI, 1)]
e = esce("com'è messo il Venezia in classifica?", "Classifica Serie A", *meta[:10], "Pubblicità", "Scopri le gomme Verdolini", *meta[10:])
ver("Venezia" in e and "Lecce" in e, "due righe di pubblicità a meta' tabella: non se ne perde mezza", e[-60:])

# il titolo del primo mese sparisce
e = esce("calendario del Lecce", "Calendario Lecce", "Dicembre", "19", "15:00", "Lecce", "2", "1", "Parma", "Gennaio", *(x for g in ("2", "9", "16", "23", "30") for x in (g, "15:00", "Lecce", "Genoa")), "Febbraio", *(x for g in ("6", "13", "20", "27", "28") for x in (g, "15:00", "Lecce", "Roma")))
ver("Gennaio / 2 / 15:00" in e, "«2 / 15:00 / Lecce / Genoa»: di che mese?", e[:80])

# passa quello che non c'entra
e = esce("ultime estrazioni del lotto", "Notizie dal Salento", "Dicembre 2026", *map(str, range(1, 32)))
ver(not e, "i giorni di un calendarietto non sono i numeri del lotto", e[:80])
e = esce("classifica serie A", "Tutte le notizie sulla classifica di Serie A", *map(str, range(1, 13)), "Successiva")
ver(not e, "i numeri di pagina non sono la classifica", e[:80])
e = esce(TRENI, "Milano - Torino", *(f"{h:02}:10 | {h + 1:02}:12 | Frecciarossa" for h in range(6, 16)))
ver(not e, "i treni di un'altra tratta", e[:80])

# e resta fuori quello buono
pagina = ["Calendario Serie A 2026/2027", "17ª Giornata", "Sabato 19 dicembre 2026", *(x for a, b in zip(DI_CASA, OSPITI) for x in ("15:00", a, "2 - 1", b)), "18ª Giornata", *dopo]
for domanda in ("che partite ci sono nella prossima giornata di serie A", "calendario serie A"):
    ver("Parma / Lecce" in esce(domanda, *pagina), f"dieci partite da giocare, «{domanda}»", "niente")

# che elenco vuole
for domanda in ("la classifica dei libri che ho letto", "quanto costa aprire la partita iva a Lecce", "calendario della raccolta differenziata a Lecce", "cosa vedere a Roma in una giornata", "quando sono le elezioni regionali in Puglia",
                "quanto costa l'estrazione di un dente", "lotto di terreno in vendita a Lecce"):
    ver(E._tipo(domanda) in ("", "annunci"), f"«{domanda}»", E._tipo(domanda))

# il resto
RUOTE = [x for r in "Bari Cagliari Firenze Genova Milano Napoli Palermo Roma Torino Venezia Nazionale".split() for x in (r, "71", "65", "20", "3", "88")]
e = esce("numeri del superenalotto", "Lotto", *RUOTE, "SuperEnalotto", "Concorso n. 208", "8", "17", "29", "45", "61", "90", "Jolly", "33")
ver("Bari / 71" not in e, "chiede il Superenalotto, e non sono le ruote del Lotto", e[:60])
e = esce("classifica della gara", "Classifica della gara", *(f"{i % 90} | Ines | {i % 80}" for i in range(400)))
ver(E.QUANTO < len(e) <= E.QUANTO * E.QUANTE and e.endswith(E.CONTINUA), "una tabella lunghissima si ferma, e dice che continua", len(e))
u = E._unite(["Bilocale", "50", "m²", "1", "€", "420", "/mese"])
ver("€ 420" in u, "«1» bagno, «€», «420»: il prezzo e' 420", u)
e = esce(TRENI, "Treni Lecce - Bari", *(x for p, a in corse[:9] for x in (p, "Lecce", a, "Bari Centrale", "Regionale", "10,60 €")))
ver(e.endswith("Bari Centrale / Regionale / 10,60 €"), "l'ultimo treno ha anche dove arriva, che treno e' e quanto costa", e[-60:])
una = lambda g: [g, "12:30", "Leeds", "Fulham", "15:00", "Arsenal", "Everton", "17:30", "Chelsea", "Brentford"]  # noqa: E731
e = esce("Premier League fixtures", "Premier League fixtures", *(x for g in ("Saturday 28 November 2026", "Saturday 2 January 2027", "Saturday 9 January 2027", "Saturday 16 January 2027") for x in una(g)))
ver("2 January 2027" in e, "le date in inglese: dopo il 28 novembre resta tutto passato", repr(e))
e = esce("dove vedere in tv le partite di serie A", "Serie A in tv, sabato 2 gennaio 2027", *(x for a, b in zip(DI_CASA, OSPITI) for x in ("15:00", b, a, "DAZN")))
ver("DAZN" in e, "«dove vedere»: il canale e' la risposta", e[:80])
CAL = [x for m, giorni in (("Settembre", "12 19 26"), ("Ottobre", "3 17 24"), ("Novembre", "7 21 28"), ("Dicembre", "5 12 19"), ("Gennaio", "9 16 23"), ("Febbraio", "6 13 20"), ("Marzo", "5 12 19"), ("Aprile", "2 9 16"), ("Maggio", "7 14 21")) for x in (m, *(y for g in giorni.split() for y in (g, "15:00", "Lecce")))]
e = esce("calendario del Lecce", "Calendario Lecce 2027/28", *CAL, oggi=date(2027, 9, 1))
ver("Maggio" in e, "il 1° settembre, le partite da marzo in poi non sono passate", re.sub(r"^.*?(?=.{60}$)", "", e))

# ---- 11. quello che hanno insegnato le pagine vere e un'AI vera (31/12/2026)
TABELLA_A = ["Pos | Squadra | Punti | G", *(f"{i} | {n} | {60 - i} | 17" for i, n in enumerate(DI_CASA, 1))]
for domanda in ("mi dici la classifica di serie A", "sapresti dirmi la classifica della serie A per favore?", "senti, com'è messa la classifica di serie A adesso?"):
    ver("1 | Lecce | 59" in esce(domanda, "Classifica Serie A", *TABELLA_A), f"«{domanda}»: «mi dici» non e' una cosa da trovare nella pagina")
ver("1 | Lecce | 59" in esce(CLASSIFICA, "Classifica Serie A", "Classifica", "Marcatori", *TABELLA_A), "«Marcatori» sopra alla tabella e' l'altra linguetta: la classifica e' quella giusta")
MARCATORI = ["Club | Num | Calciatori | G", *(f"{i} | Verdolini {i} | {20 - i}" for i in range(1, 11))]
ver(not esce(CLASSIFICA, "Classifica Serie A", "top scorer 2025-26", *MARCATORI) and "Verdolini 1" in esce("classifica marcatori serie A", "Classifica marcatori Serie A", *MARCATORI), "i marcatori solo a chi chiede quelli")
ver([E._tipo(d) for d in ("prossima partita Lecce", "partita Lecce orario", "calendario del Lecce", "quando gioca Sinner?", "che partita danno al palazzetto a Lecce?", "calendario della raccolta a Lecce")] == ["partite"] * 4 + [""] * 2, "«partita Lecce» e' la squadra, «a Lecce» il posto", E._tipo("prossima partita Lecce"))


def giornate(quali, giocate):
    """Come la pagina di un campionato intero: dalla prima giornata all'ultima, e a meta' c'e' oggi."""
    righe = []
    for n in quali:
        giorno = date(2026, 8, 22) + 7 * n * (date(2026, 1, 2) - date(2026, 1, 1))
        righe += [f"Giornata {n}", f"{giorno.day} {MESI[giorno.month - 1]} {giorno.year}", *(f"{a} {n} | {f'{n % 5} - 1' if n <= giocate else '15:00'} | {b} {n}" for a, b in zip(DI_CASA, OSPITI))]
    return righe


e = esce("risultati serie A", "Serie A, calendario e risultati", *giornate(range(1, 31), 17))
ver(all(f"{a} 17 | 2 - 1 | {b} 17" in e for a, b in zip(DI_CASA, OSPITI)) and "Lecce 1 |" not in e and "Lecce 18 |" not in e and len(e) <= E.QUANTO, "«risultati serie A»: l'ultima giornata giocata, non quella di agosto", (e[:200], e[-200:]))
e = esce("risultati serie A", "Serie A, i risultati", *giornate(range(17, 0, -1), 17))
ver("Lecce 17 | 2 - 1 | Parma 17" in e and "Lecce 1 |" not in e, "e se la pagina mette l'ultima in cima, si parte da li'", e[:200])

GARE = [f"{n} | GP di Riva {n} | Circuito numero {n} | {n} {MESI[(n + 1) % 12]} 2027 | 15:00 | confermato" for n in range(1, 25)]
e = esce("calendario formula 1 2027", "Calendario Formula 1 2027", "Round | Gran Premio | Circuito | Data | Partenza | Stato", *GARE)
ver(all(f"GP di Riva {n} |" in e for n in range(1, 25)) and "confermato" not in e and E.CONTINUA not in e, "un calendario di 24 gare: tutte, senza la colonna che dice sempre la stessa cosa", (len(e), e[:300]))
tradotto = e.replace("GP di Riva", "GP de Riva")
ver(E.i_migliori([(5.4, tradotto), (5.5, e)]) == ["", e] and E.i_migliori([(5.4, "1 | Lecce | 60\n    2 | Como | 40"), (5.5, e)]) == ["1 | Lecce | 60\n    2 | Como | 40", e], "la stessa pagina in un'altra lingua non ruba il posto a un'altra")

ESTRATTI = lambda di: ["Estrazioni del lotto", di, *(x for i, r in enumerate("Bari Cagliari Firenze Genova Milano Napoli Palermo Roma Torino Venezia Nazionale".split()) for x in (r, *(str((i * 7 + k * 13 + len(di) * 5) % 90 + 1) for k in range(5))))]  # noqa: E731
uno, ieri = (E.trova("\n".join(ESTRATTI(di)), LOTTO, OGGI) for di in ("Concorso del 29 dicembre 2026", "Concorso del 28 dicembre"))
ver(E.i_migliori([uno, uno]) == [uno[1], ""] and E.i_migliori([uno, ieri]) == [uno[1], ieri[1]] and uno[1] != ieri[1], "la stessa estrazione su due pagine una volta, due estrazioni tutte e due", (uno, ieri))

PROSSIME = [f"0{n}/01/2027 {12 + n}:30 | Inter - Avversaria {n}" for n in range(3, 9)]
senza, con = "\n".join(["Prossime partite Inter", *PROSSIME, *PROSSIME]), "\n".join(["Prossime partite Inter", *(f"{p} | DAZN" for p in PROSSIME)])
vale = {d: (E.trova(senza, d, OGGI)[0], E.trova(con, d, OGGI)[0]) for d in ("quando gioca l'Inter la prossima partita e dove si vede", "quando gioca l'Inter la prossima partita")}
ver([a < b for a, b in vale.values()] == [True, False], "«e dove si vede»: prima la pagina che dice il canale", vale)

CORSE = [(f"{h:02}:12", f"{(h + 7) % 24:02}:40", "Stazione di Lecce", "Roma Termini", "9:28", f"Regionale veloce {h}", "1 cambio", "79 €", "Scegli") for h in range(4, 22)]
e = esce("ho il treno alle 9 da Lecce a Roma domani, a che ora arriva?", "Treni Lecce Roma", *(x for c in CORSE for x in c))
ver("08:12 / 15:40" in e and "09:12 / 16:40" in e and "04:12" not in e and "/ … / 08:12" in e, "«il treno alle 9»: da quello di poco prima, contando quando parte e non quanto ci mette", e[:200])
ver("20:12 / 03:40" in esce("treni da Lecce a Roma stasera", "Treni Lecce Roma", *(x for c in CORSE for x in c)), "«stasera»: quelli della sera")

e = esce("bilocale in affitto a Lecce sotto i 700 euro", "Bilocali in affitto a Lecce", "fino a 700 €", "solo bilocali", "Filtri", "Ordina risultati", "Più rilevanti", "Prezzo crescente", "Superficie", "Data", *(x for i in range(1, 9) for x in (f"Bilocale in Via Verdolini {i}", "€", str(500 + i), "60", "m²", "2", "local", "i")))
ver("fino a 700 €" not in e and all(f"Via Verdolini {i} / € {500 + i} / 60 m² / 2 locali" in e for i in range(1, 9)), "«fino a 700 €» e' il filtro che ha messo lui, non una casa", e[:200])

# ---- 12. rileggendo il codice (31/12/2026): le ore «7.10» e i risultati «2-1» letti come date, e l'elenco dato a chi non lo vuole
GIOCATE = [f"{o} | {a} | {n % 4}-{n % 3} | {b}" for n, (o, a, b) in enumerate(zip(["12:30", "15:00", "18:00", "20:45", "15:00"] * 2, DI_CASA, OSPITI))]
DA_GIOCARE = [r.replace(f" {n % 4}-{n % 3} ", " - ") for n, r in enumerate(GIOCATE)]
for domanda in ("quali sono le prossime partite di serie a?", "prossima giornata di serie A", "quando gioca il Lecce?"):
    e = esce(domanda, "Calendario Serie A 2026/27", "Serie A, le partite della 18ª giornata", "domenica 20 dicembre 2026", *GIOCATE, "Articoli correlati")
    ver(not e, f"«{domanda}», e la pagina ha solo la giornata gia' giocata: non e' la prossima", e[:200])
    e = esce(domanda, "Calendario Serie A 2026/27", "domenica 20 dicembre 2026", *GIOCATE, "Serie A, le partite della 19ª giornata", "domenica 3 gennaio 2027", *DA_GIOCARE)
    ver("3 gennaio 2027" in e and "15:00 | Juventus | - | Roma" in e and "20 dicembre" not in e and not re.search(r"\d-\d", e), f"«{domanda}»: solo quelle da giocare, col loro giorno", e[:300])
e = esce("prossime partite serie A", "Calendario Serie A 2026/27", "Giornata 18", *GIOCATE, "Giornata 19", *DA_GIOCARE)
ver("12:30 | Lecce | - | Parma" in e and not re.search(r"\d-\d", e), "la pagina non dice il giorno: quelle col risultato sono giocate lo stesso", e[:300])
e = esce("risultati serie A", "Risultati Serie A", "domenica 20 dicembre 2026", *GIOCATE)
ver(all(r in e for r in GIOCATE), "chi chiede i risultati li ha tutti", e[:300])
e = esce("prossima giornata di serie A", "Serie A, le partite della 18ª giornata", "29 dicembre 2026", *DA_GIOCARE)
ver("15:00 | Juventus | - | Roma" in e, "una data sola, quella dell'articolo, e nessun risultato: restano", e[:200])
PUNTI = [f"{h}.{m:02} | {h + 1}.{m2:02}" for h, m, m2 in ((6, 5, 0), (7, 10, 5), (7, 40, 30), (8, 15, 5), (9, 0, 50), (10, 10, 0), (11, 45, 35), (12, 30, 20), (13, 5, 55), (14, 10, 0), (15, 20, 10), (16, 15, 5), (17, 10, 0), (18, 0, 50), (19, 30, 20), (20, 20, 10), (21, 12, 5))]
for domanda in ("orari autobus Lecce Gallipoli", "orari pullman Lecce Gallipoli domani", "a che ora c'è l'autobus da Lecce a Gallipoli?"):
    e = esce(domanda, "Autobus Lecce - Gallipoli, orari feriali", "Partenza | Arrivo", *PUNTI)
    ver(all(r in e for r in PUNTI), f"«{domanda}»: «7.10 | 8.05» sono ore, e le diciassette corse ci sono tutte", [r for r in PUNTI if r not in e])
for che, frasi in {
        "": ("aprire la partita iva a Lecce quanto costa", "quanto costa il bollo di un'auto usata?", "chi ha vinto la partita Roma Lazio?", "com'è finita la partita del Lecce?", "chi arbitra la partita Lecce Bari?", "biglietti partita Lecce Bari prezzo", "chi ha segnato nella partita dell'Inter?", "passaggio di proprietà di una moto usata", "assicurazione auto usata", "come si vende un'auto usata?",
             "chi paga la caldaia in una casa in affitto?", "casa di riposo a Lecce in affitto", "vorrei mettere in vendita la casa a Lecce", "stage non pagato è legale?", "quanto guadagna un infermiere al lavoro a Milano?", "omicidio in hotel a Rimini", "come si toglie la muffa da una stanza?", "hotel california significato", "classifica fifa come si calcola", "graduatoria asilo nido Lecce come funziona",
             "incidente treno da Lecce a Bari oggi", "c'è il wifi sul treno da Lecce a Roma?", "quanto inquina il treno da Lecce a Roma?"),
        "partite": ("chi ha vinto le partite di serie A di ieri?", "com'è finita la giornata di serie A?", "com'è finita l'ultima partita del Lecce?", "risultati delle partite di ieri della Champions", "che risultato ha fatto il Lecce?", "dove vedo la partita del Lecce?", "a che ora gioca il Lecce?"),
        "annunci": ("auto usate a Lecce sotto i 5000 euro", "cerco una moto usata a Bari", "quanto vale un iPhone 12 usato", "bilocale in affitto a Bari", "hotel a Rimini", "offerte di lavoro a Lecce", "auto usata con garanzia a Lecce"),
        "viaggi": ("che treno prendo da Lecce a Bari domani mattina?", "quanto costa il traghetto per la Sardegna?")}.items():
    male = [(d, E._tipo(d)) for d in frasi if E._tipo(d) != che or E.lo_vuole(d) != bool(che)]
    ver(not male, f"{len(frasi)} domande vere: {che or 'nessun elenco'}", male)
for che, pezzo in (("numeri uno sotto l'altro", "1\n"), ("una partita dopo l'altra", "15:00 | Lecce | 2-1 | Bari\n"), ("una data dopo l'altra", "2 gennaio 2027\n"), ("solo «2-1»", "2-1 "), ("solo barre", " | "), ("spazi", " ")):
    prima = time.process_time()
    for domanda in ("prossime partite di serie A", "classifica serie A", "treni da Lecce a Bari domani"):
        E.trova(pezzo * (1_500_000 // len(pezzo)), domanda, OGGI)
    ver(time.process_time() - prima < 1.5, f"un milione e mezzo di caratteri, {che}: meno di mezzo secondo a domanda", time.process_time() - prima)

E_trova = E.trova
E.trova = lambda *_a: 1 / 0
x = letta(url, CLASSIFICA)
E.trova = E_trova
ver(x.startswith("  · ") and x.elenco == (0.0, ""), "se un elenco fa cadere il conto, i pezzi della pagina restano", x)

# ================================================================== tecnici e studi col telefono, e le farmacie di turno (31/12/2026): i numeri erano nella pagina e all'AI non arrivavano. Nomi, vie e numeri inventati
DITTE = [("Aurora Impianti", "Via del Molo, 5 - 73100 Lecce (LE)", "0832 111111"), ("Onda", "Via Salsedine, 12 - 73100 Lecce (LE)", "333 1234567"), ("Cometa Service", "Viale Fanale, 8 - 73100 Lecce (LE)", "0832 888888"),
         ("Verdolini Fulvio", "Via Scoglio, 3 - 73100 Lecce (LE)", "0832 999999"), ("Nebbia S.r.l.", "Piazza Vela, 1 - 73100 Lecce (LE)", "800 000 000")]
FOGLIO = lambda *r: "\n".join([*COOKIE, *MENU, *r, *PIEDE])  # noqa: E731
GIALLE = FOGLIO("Idraulici a Lecce", "Vedi su mappa", "Cerca per provincia", "Bari", "Brindisi", "Taranto", "124", "risultati", *(x for n, v, t in DITTE for x in (n, "(12)", "Impianti idraulici e termoidraulici", v, f"{n} lavora da anni con passione in tutta la provincia, per case, negozi e uffici, con personale qualificato e preventivi chiari.", "Telefono", t, "WhatsApp", "Chiedi preventivo")))
for domanda in ("idraulico Lecce", "un idraulico a Lecce che venga subito", "trovami un idraulico a Lecce"):
    _q, e = E.trova(GIALLE, domanda, OGGI)
    ver(all(n in e and v.split(" - ")[0] in e and t in e for n, v, t in DITTE), f"«{domanda}»: di ognuno il nome, la via e il numero", e)
    ver("con passione" not in e and "Chiedi preventivo" not in e and "Cerca per provincia" not in e, "... senza la descrizione e senza i pulsanti", e)
    ver(all(e.index(n) < e.index(t) for n, _v, t in DITTE) and [e.index(t) for _n, _v, t in DITTE] == sorted(e.index(t) for _n, _v, t in DITTE), "... ognuno col suo", e)
UNA_SOLA = FOGLIO("Verdolini Fulvio, idraulico a Lecce", *(x for _k in range(6) for x in ("Chiamaci", "0832 999999", "Pronto intervento", "Via Scoglio, 3 - 73100 Lecce (LE)")))
ver(E.trova(UNA_SOLA, "idraulico Lecce", OGGI)[1] == "", "il sito di una ditta sola, col numero ripetuto sei volte, non e' un elenco", E.trova(UNA_SOLA, "idraulico Lecce", OGGI))
DATE_E_CODICI = FOGLIO("Idraulici: gli articoli", *(x for n in range(1, 9) for x in (f"Come cambiare un rubinetto, parte {n}", f"{n:02}.09.2025", "P.IVA 00000000000", f"Prot. 083211111{n}")))
ver(E.trova(DATE_E_CODICI, "idraulico Lecce", OGGI)[1] == "", "le date, le partite IVA e i protocolli non sono telefoni", E.trova(DATE_E_CODICI, "idraulico Lecce", OGGI))
for domanda in ("quanto costa un idraulico a Lecce?", "come si diventa idraulico?", "segna il dentista alle 9", "ricordami l'avvocato domani", "scrivi una mail all'avvocato di Lecce", "lavoro come idraulico a Lecce", "il film Il dentista"):
    ver(E._tipo(domanda) != "recapiti", f"«{domanda}»: non cerca nessuno da chiamare", E._tipo(domanda))
F_DI = lambda nome, via, ore, tel: ["\n".join([nome, via, "73100", "Lecce", "(", "LE", ")", *ore, "Telefono", tel, "Portami li'"])]  # noqa: E731
TURNO = "\n".join(["Farmacie di turno Lecce", "Turni e orari di apertura di venerdì 1 gennaio 2027", "Cerca", *F_DI("Farmacia Aurora", "Via del Molo, 5", ["CHIUSA"], "0832 111111"), *F_DI("Farmacia Onda", "Via Salsedine, 12", ["Apertura: 08:30 - 13:00 e 16:30 - 20:00"], "0832 000000"),
                   *F_DI("Farmacia Cometa", "Viale Fanale, 8", ["Turno*: Tutto il giorno (0:00 - 24:00)", "*per urgenze"], "0832 888888"), *F_DI("Farmacia Nebbia", "Piazza Vela, 1", ["CHIUSA"], "0832 999999")])
_q, e = E.trova(TURNO, "farmacia di turno Lecce domani", OGGI)
ver("Turni e orari di apertura di venerdì 1 gennaio 2027" in e and "Farmacia Cometa, Viale Fanale, 8, Lecce: di turno Tutto il giorno" in e and "tel. 0832 888888" in e, "la farmacia di turno: quando, dove e che numero ha", e)
ver("Farmacia Onda" in e and "aperta 08:30 - 13:00 e 16:30 - 20:00" in e and e.index("Cometa") < e.index("Onda"), "prima chi e' di turno, poi chi e' aperta", e)
ver("Farmacia Aurora" not in e and "Nebbia" not in e and "(le altre 2 risultano chiuse)" in e, "le chiuse si contano e basta", e)
ver(E.trova(TURNO, "farmacia Verdolini Lecce recensioni", OGGI)[1] == "", "chi non chiede ne' turni ne' orari non ha l'elenco")
FD = "https://www.farmaciediturno.org/comune.asp?cod=99999"
for domanda, giusto in (("farmacia di turno Lecce domani", FD + "&domani=1"), ("farmacia di turno Lecce domani mattina", FD + "&domani=1"), ("farmacia di turno Lecce oggi", FD), ("farmacia di turno Lecce", FD), ("farmacia di turno Lecce sabato", FD)):
    r = P._di_domani({"titolo": "Farmacie", "url": FD, "testo": ""}, domanda)
    ver(r["url"] == giusto, f"«{domanda}»: la pagina di {'domani' if giusto != FD else 'oggi'}", r)
ver(P._di_domani({"titolo": "x", "url": "https://notizie.aurora.test/comune.asp?cod=99999", "testo": ""}, "farmacia di turno Lecce domani")["url"] == "https://notizie.aurora.test/comune.asp?cod=99999", "un altro sito resta com'e'")
# il numero che sta solo nel link
PULSANTI = '<html><body><h2>Farmacia Aurora</h2><p>Via del Molo, 5</p><a href="tel:+390832111111">Telefono</a><h2>Farmacia Onda</h2><a class="b" href="tel:0832 888888"><i class="ico"></i></a><p>Aperta</p><h2>Farmacia Cometa</h2><a href="tel:0832999999">0832 999999</a><a href="mailto:a@b.test">Scrivici</a></body></html>'
t = webpage._leggi(PULSANTI, 5000, True)
t = t if isinstance(t, str) else str(t)
ver("+390832111111" in t and "0832 888888" in t and t.index("Aurora") < t.index("+390832111111") < t.index("Onda") < t.index("0832 888888") < t.index("Cometa"), "«Telefono», col numero solo nel link: il numero c'e', e sta accanto al suo nome", t)
ver(t.replace(" ", "").count("0832999999") == 1, "se il numero e' gia' scritto non si ripete", t)

# ---- 13. dove si mangia (31/12/2026): per «ristorante sushi a Bari» all'AI arrivavano pezzetti senza nomi, e i nomi li inventava. Le pagine sono scritte riga per riga come quelle vere; locali, vie e numeri inventati
for che, frasi in {
        "ristoranti": ("ristoranti di pesce a Lecce", "dove mangiare sushi a Bari stasera", "pizzeria economica Lecce", "trattoria tipica a Matera", "dove si mangia bene a Napoli?", "un agriturismo vicino a Lecce per domenica", "mi consigli un'osteria a Reggio Emilia?", "il ristorante più vicino a Lecce", "ristorante vista mare a Otranto",
                       "pizzeria senza glutine a Bari", "un ristorante dove portare i bambini a Lecce", "sushi all you can eat a Bari", "ristoranti aperti a Natale a Lecce", "trovami tre trattorie a Palermo", "cena di pesce a Santa Cesarea Terme, che ristorante?", "best restaurants in Rome"),
        "": ("ristoranti di pesce", "un ristorante in centro", "ristorante aperto a San Valentino", "ricetta della pizza come in pizzeria a Napoli", "aprire un ristorante a Lecce", "quanto costa aprire una pizzeria a Bari?", "lavorare in un ristorante a Lecce", "cercasi cameriere per ristorante a Bari", "corso da pizzaiolo a Lecce",
             "trattoria Verdolini Lecce recensioni", "menu del ristorante Verdolini a Lecce", "a che ora apre la pizzeria Verdolini a Lecce?", "telefono della trattoria da Verdolini a Lecce", "ristorante Il Verdolino Lecce", "la pizzeria Verdolini a Lecce è aperta stasera?", "trattoria-verdolini-lecce.it",
             "scrivi una mail a un ristorante di Lecce per prenotare", "messaggio per il ristorante a Lecce: siamo in otto", "traduci in inglese: un ristorante a Lecce", "un nome per una pizzeria a Lecce", "inventa il menu di una trattoria a Matera", "burger king a domicilio a Lecce", "sono allergico alle noci, un ristorante a Lecce mi deve avvisare?",
             "quanto si spende in media in un ristorante a Lecce?", "posso portare il cane al ristorante a Lecce?", "differenza tra osteria e trattoria a Roma", "quanto guadagna un ristorante a Lecce?", "rapina in una pizzeria a Napoli", "vendo ristorante a Lecce"),
        "annunci": ("agriturismo con camere vicino a Lecce", "agriturismo in Puglia per il weekend", "un agriturismo a Lecce per due notti")}.items():
    male = [(d, E._tipo(d)) for d in frasi if E._tipo(d) != che or E.lo_vuole(d) != bool(che)]
    ver(not male, f"dove si mangia, {len(frasi)} domande: {che or 'nessun elenco'}", male)

TAVOLA = lambda titolo, *r: "\n".join([titolo, *COOKIE, *MENU, *r, *PIEDE])  # noqa: E731
# Un elenco di ditte: il nome spezzato in due righe, le recensioni fra parentesi, la categoria (anche lei spezzata), la via col CAP e la provincia, il menu di vie sopra, i locali di altri paesi in mezzo
GIALLA = TAVOLA("Migliori Ristoranti a Lecce | Elenco Verdolini", "Vedi su mappa", "Tavoli all'aperto", "Parcheggio", "Karaoke", "Indirizzi suggeriti", "Via Salsedine", "Viale Fanale", "Lecce Via Verdi 1", "124", "risultati", "Un assistente personale a tua disposizione!", "www.verdolini.test", "CHIAMA",
                "Trattoria Pizzeria", "Verdolini", "Suggerito", "(16)", "Ristoranti", "Via Verdi, 1 - 73100 Lecce (LE)", "Trattoria Pizzeria Verdolini a Lecce: pesce crudo e cotto, cucina mediterranea e piatti senza glutine, nel centro storico.", "Parcheggio", "Da asporto", "Telefono", "0832 111111", "333 1234567", "WhatsApp",
                "Pasta Nebbia - Gastronomia dal", "1999", "2.1km", "(8)", "Ristoranti", "Viale Fanale, 8 - 73100 Lecce (LE)", "Telefono", "0832 888888", "Altre sedi",
                "Tenuta", "Cometa", "(4)", "ristoranti", "e trattorie", "Via Salsedine, 12 - 73048 Nardò (LE)", "Ristorante con giardino", "Telefono", "080 5555555", "Prenota con TheFork",
                "Osteria Aurora S.r.l.", "Ristoranti", "Via Scoglio Mario, 3 - 73100 Lecce (LE)", "Telefono", "0832 999999", "Sito web",
                "Sushi", "Marea", "(134)", "Ristoranti", "Piazza Vela, 1/A - 73100 Lecce (LE)", "Telefono", "0832 000000", "Scrivici",
                "Vela", "Ristoranti", "Via del Molo - 73100 Lecce (LE)", "Tavoli all'aperto",
                "Osteria Aurora", "Ristoranti", "Via Mario Scoglio 3 - 73100 Lecce (LE)", "Telefono", "800 000 000",
                "Mostra altri risultati", "Ricerche correlate", "Ristoranti", "Pizza", "Quali sono i migliori Ristoranti a Lecce ?", "Tra i migliori Ristoranti a Lecce puoi trovare", "Trattoria Pizzeria Verdolini")
TITOLO, VERDOLINI, NEBBIA, COMETA = "Migliori Ristoranti a Lecce | Elenco Verdolini", "Trattoria Pizzeria Verdolini, Via Verdi, 1, Lecce (LE): tel. 0832 111111", "Pasta Nebbia - Gastronomia dal 1999, Viale Fanale, 8, Lecce (LE): tel. 0832 888888", "Tenuta Cometa, Via Salsedine, 12, Nardò (LE): tel. 080 5555555"
AURORA, MAREA, VELA = "Osteria Aurora, Via Scoglio Mario, 3, Lecce (LE): tel. 0832 999999", "Sushi Marea, Piazza Vela, 1/A, Lecce (LE): tel. 0832 000000", "Vela, Via del Molo, Lecce (LE)"
QUI_NO = lambda *che: f"(qui non c'e' scritto: {', '.join(che)}. Non darlo per certo)"  # noqa: E731


def tavole(domanda, testo):
    return E.trova(testo, domanda, OGGI)[1].split("\n    ")


for domanda, attese, che in (
        ("ristoranti a Lecce", [VERDOLINI, NEBBIA, AURORA, MAREA, VELA], "ognuno con la sua via e il suo numero, una volta sola; niente menu, niente pubblicita', niente altri paesi"),
        ("un ristorante vicino a Lecce", [VERDOLINI, NEBBIA, AURORA, MAREA, VELA, COMETA], "«vicino»: poi quelli della provincia, col loro paese"),
        ("sushi a Lecce", [MAREA], "la pagina e' di tutti i ristoranti: solo chi dice che fa sushi"),
        ("ristoranti di pesce a Lecce", [VERDOLINI], "... o che fa pesce, anche se lo dice sotto alla via"),
        ("una trattoria di mare a Lecce", [VERDOLINI], "«di mare» vuol dire il pesce"),
        ("ristorante messicano a Lecce", [""], "... e se non lo dice nessuno, niente"),
        ("ristoranti a Lecce aperti stasera", [VERDOLINI, NEBBIA, AURORA, MAREA, VELA, QUI_NO("gli orari")], "gli orari non ci sono: si dice, o li inventa"),
        ("ristorante a Lecce col parcheggio", [VERDOLINI + "; parcheggio", NEBBIA, AURORA, MAREA, VELA], "chi ha quello che ha chiesto e' il primo, e c'e' scritto accanto a lui solo"),
        ("ristorante romantico con terrazza a Lecce", [VERDOLINI, NEBBIA, AURORA, MAREA, VELA, QUI_NO("terrazza", "romantico")], "quello che la pagina non dice di nessuno"),
        ("ristorante a Taranto", [""], "un altro paese: niente")):
    e = tavole(domanda, GIALLA)
    ver(e == ([TITOLO] if attese != [""] else []) + attese, f"«{domanda}»: {che}", e)

VOTI = TAVOLA("Top cucina Pesce in Puglia / Lecce | Ristoranti Verdolini", "Scopri la classifica", "8.2", "Taverna Verdolini", "Tricase (LE)", "L.mare Verdi, 121", "Tricase", "(LE)", "Fascia di prezzo", "Best Puglia", "Il riconoscimento assegnato ai migliori ristoranti della regione",
              "8.0", "L'Onda", "Otranto (LE)", "S.da prov.le 100 Litoranea Verdi-Torre Fanale", "Otranto", "(LE)", "Fascia di prezzo", "7.4", "Da Nebbia", "Lecce (LE)", "Via Salsedine 15", "Lecce", "(LE)", "Fascia di prezzo", "7.3", "Osteria Cometa", "Lecce (LE)", "V.le Fanale, 22/C", "Lecce", "(LE)", "Fascia di prezzo")
e = tavole("ristoranti di pesce a Lecce", VOTI)
ver(e[1:] == ["Da Nebbia, Via Salsedine 15, Lecce (LE): voto 7.4", "Osteria Cometa, V.le Fanale, 22/C, Lecce (LE): voto 7.3", "Taverna Verdolini, L.mare Verdi, 121, Tricase (LE): voto 8.2", "L'Onda, S.da prov.le 100, Otranto (LE): voto 8.0"],
    "il voto sta sopra al nome, e resta col suo; prima quelli di Lecce, e se sono pochi gli altri della provincia", e)
e = tavole("ristoranti di pesce a Otranto", VOTI)
ver(len(e) > 3 and e[1].startswith("L'Onda, ") and "Lecce (LE)" in e[2] + e[3], "chi chiede Otranto ha per primo quello di Otranto", e)

GUIDA = TAVOLA("Ristoranti a Napoli - la Guida Verdolini", "Aggiungi un filtro", "Verdolini a Mare", "Napoli, Italia", "€€", "·", "Pesce e frutti di mare", "Prenota un tavolo", "Da Onda", "Napoli, Italia", "€", "·", "Pizza", "Nebbia", "Napoli, Italia", "€€€€", "·", "Creativa",
               "Scopri i nuovi ristoranti selezionati", "Cometa", "Firenze, Italia", "€€€", "·", "Italiana contemporanea")
MARE, ONDA, CREATIVA = "Verdolini a Mare, Napoli: €€; Pesce e frutti di mare", "Da Onda, Napoli: €; Pizza", "Nebbia, Napoli: €€€€; Creativa"
for domanda, attese, che in (("dove si mangia bene a Napoli?", [MARE, ONDA, CREATIVA], "la guida non da' le vie: il nome, i prezzi e la cucina, e solo di Napoli"), ("un ristorante economico a Napoli", [ONDA, MARE, CREATIVA], "«economico»: prima chi costa meno"), ("pizzeria a Napoli", [ONDA], "le pizzerie sole")):
    e = tavole(domanda, GUIDA)
    ver(e[1:] == attese, f"«{domanda}»: {che}", e)

# ---- 14. le guide e i blog: ogni sito mette il nome, la via e il telefono a modo suo
LOCALI = [("Trattoria Verdolini", "Via Verdi, 1", "0832 111111"), ("Da Nebbia", "Vicolo Salsedine, 39", "0832 888888"), ("Osteria Cometa", "P.zza Fanale 8/A", "0832 999999"), ("Onda", "Corso Vela, 7", "080 5555555")]
for che, uno, attesa in (
        ("«Nome — racconto», e «Indirizzo:»", lambda n, v, t: [f"{n} — la regina del quartiere", "Indirizzo:", f"{v} — Fuorigrotta", "Cosa la rende speciale:", "Aperta nel 1952, la conoscono", "tutti", ", e d'estate c'è la fila."], "{n}, {v}, Fuorigrotta"),
        ("«Nome (che cucina)», e «– Via, 1 Tel (+39)»", lambda n, v, t: [f"{n} (cucina tradizionale, piatti di pesce, pizze senza glutine e dolci della casa fatti al momento)", f"– {v} Tel (+39) {t}."], "{n}, {v}: tel. {t}"),
        ("«si trova in»", lambda n, v, t: [n, f"si trova in {v} Tel (+39) {t}. E' il posto per chi vuole spendere poco."], "{n}, {v}: tel. {t}"),
        ("il racconto fra il nome e la via, spezzato da un link", lambda n, v, t: ["Osteria-Bistrot", n, "Una cucina semplice e di gusto, gestita dai figli del fondatore (", "ne abbiamo già parlato qui", f") che da {len(n)} anni servono la caponata come una volta.", f"{v} Lecce", "@verdolini", t], "{n}, {v}, Lecce: tel. {t}"),
        ("«Via, 1 – Lecce. Tel.», e sotto quanto costa", lambda n, v, t: ["12 –", n, f"{v} – Lecce. Tel. {t}", "Orari: lun – ven: 12 – 15; 19:30 – 23:30 – chiuso domenica", "Prezzo medio: 30 €", "Menu", "Si mangia bene e si spende poco."], "{n}, {v}, Lecce: tel. {t}; 30 €"),
        ("il nome in mezzo a una frase", lambda n, v, t: ["Da non perdere la", n, f"({v}) dove il ripieno ha una nota di pepe e noce moscata.", "Molto amata anche la"], "{n}, {v}"),
        ("la categoria sopra e il prezzo in mezzo", lambda n, v, t: ["Osterie · Lecce", n, "Vicino alla chiesa, per la pasta fatta in casa e i legumi.", "€€", v, "Indicazioni e recensioni ↗", "Segnala un errore"], "{n}, {v}: €€"),
        ("il CAP e la cucina", lambda n, v, t: [n, f"{v}, 73100 Lecce", "€€€", "·", "Pugliese", "L'elemento più intrigante della sala è il bancone, da dove si vede la cucina al lavoro.", "Maggiori informazioni"], "{n}, {v}, Lecce: €€€; Pugliese")):
    e = tavole("dove si mangia bene a Lecce?", TAVOLA("Dove mangiare a Lecce, i nostri indirizzi", "di Mario Verdolini", "31 dicembre 2026", *(x for locale in LOCALI for x in uno(*locale))))
    ver(e[1:] == [attesa.format(n=n, v=v, t=t) for n, v, t in LOCALI], che, e)
    if "costa" in che:
        e = tavole("dove si mangia bene a Lecce stasera?", TAVOLA("Dove mangiare a Lecce, i nostri indirizzi", *(x for locale in LOCALI for x in uno(*locale))))
        ver(len(e) == 5 and all(r.endswith("; Orari: lun – ven: 12 – 15; 19:30 – 23:30 – chiuso domenica") for r in e[1:]), "«stasera»: gli orari ci sono, e si scrivono", e)

CON_VIA = lambda *r: [x for n, v, _t in LOCALI for x in (n, *r, v)]  # noqa: E731
for domanda, testo, che in (
        ("ristorante a Lecce", TAVOLA("Trattoria Verdolini, ristorante a Lecce", *(x for _k in range(5) for x in ("Trattoria Verdolini", "Via Verdi, 1 - 73100 Lecce (LE)", "Tel. 0832 111111"))), "il sito di un ristorante solo, che ripete la sua via"),
        ("ristoranti a Lecce", TAVOLA("Dove mangiare a Lecce", *(x for n, _v, _t in LOCALI for x in (n, "Un posto del cuore, con la pasta fatta in casa."))), "i nomi senza le vie: potrebbero essere piatti, o titoli"),
        ("ristoranti a Lecce", TAVOLA("Dove mangiare tra Lecce e Gallipoli", *CON_VIA()), "due paesi nel titolo, e i locali non dicono di quale sono"),
        ("hamburgeria a Lecce", TAVOLA("Verdolini Burger, i nostri locali", *(x for p, v in (("Lecce", "Via Verdi, 1 - 73100 Lecce (LE)"), ("Bari", "Via Vela, 3 - 70100 Bari (BA)"), ("Taranto", "Via Fanale, 9 - 74100 Taranto (TA)"), ("Matera", "Via Molo, 4 - 75100 Matera (MT)")) for x in (p, v))), "la pagina di una catena: «Lecce» non e' un ristorante"),
        ("pizzeria a Lecce", TAVOLA("Ristoranti, pizzerie e pub di Lecce", *CON_VIA()), "una pagina di tutto un po', e nessuno dice che fa la pizza")):
    ver(E.trova(testo, domanda, OGGI) == (0.0, ""), che, tavole(domanda, testo))
e = tavole("pizzeria a Lecce", TAVOLA("Le pizzerie di Lecce", *CON_VIA("Suggerito", "Foto di Mario Verdolini", "Senza glutine")))
ver(e[1:] == [f"{n}, {v}" for n, v, _t in LOCALI], "la foto, i servizi e «Suggerito» fra il nome e la via non sono il nome", e)

# un agriturismo dove pranzare: se la pagina ha le vie i posti sono questi, se ha solo le camere coi prezzi resta l'elenco che c'era
DOMENICA = "un agriturismo vicino a Lecce per domenica"
e = tavole(DOMENICA, TAVOLA("Agriturismi con ristorante a Lecce", *CON_VIA()))
ver(e[1:] == [*(f"{n}, {v}" for n, v, _t in LOCALI), QUI_NO("gli orari")], f"«{DOMENICA}»: il nome e la via", e)
CAMERE = TAVOLA("Agriturismo a Lecce: 80 strutture", "Agriturismi a Lecce", "Filtri", "Piscina", "(40)", "Ristorante", "(41)", *(x for i in range(1, 9) for x in (f"Masseria Verdolini {i}", f"€{80 + i}", "per 2 ospiti", "11 posti letto", "Lecce", "5,0", "3 recensioni")))
e = E.trova(CAMERE, DOMENICA, OGGI)
ver(all(f"Masseria Verdolini {i} / €{80 + i}" in e[1] for i in range(1, 9)), "... e se ha solo le camere, i nomi coi prezzi per notte come prima", e)

# quanto spazio prende, quanto ci mette, e che cosa arriva all'AI
TANTI = TAVOLA("Ristoranti a Lecce", *(x for i in range(1, 90) for x in (f"Trattoria Verdolini {i}", "Ristoranti", f"Via Verdi, {i} - 73100 Lecce (LE)", "Telefono", "0832 111111")))
for domanda, ultima in (("ristoranti a Lecce", E.CONTINUA), ("ristoranti a Lecce aperti domani", QUI_NO("gli orari"))):
    e = E.trova(TANTI, domanda, OGGI)[1]
    ver(E.QUANTO * 0.8 < len(e) <= E.QUANTO and E.CONTINUA in e and e.endswith(ultima) and "Verdolini 12, Via Verdi, 12, Lecce (LE): tel. 0832 111111" in e, f"ottantanove locali, «{domanda}»: quelli che ci stanno, e si dice che continua", (len(e), e[-200:]))
for che, testo in {"spazi": " " * 100_000, "cifre": "1" * 100_000, "lettere": "a" * 100_000, "a capo": "\n" * 100_000, "virgole": "," * 100_000, "parentesi": " (a)" * 25_000, "«Via» senza numero": "Via " + "a" * 100_000, "locali": "".join(f"Trattoria {i}\nVia Verdi {i} - 73100 Lecce (LE)\n" for i in range(3_000))}.items():
    da = time.process_time()
    for domanda in ("ristoranti di pesce a Lecce aperti stasera", "un ristorante economico vicino a Lecce", DOMENICA):
        E.trova(testo, domanda, OGGI)
    ver(time.process_time() - da < 1.5, f"tre domande su centomila caratteri, {che}: meno di mezzo secondo l'una", time.process_time() - da)
PAGINE |= {"https://gialla.aurora.test/": GIALLA, "https://guida.aurora.test/": TAVOLA("Dove mangiare a Lecce", *CON_VIA())}
fonti = [{"titolo": f"Ristoranti {n}", "url": u, "testo": ""} for n, u in enumerate(("https://gialla.aurora.test/", "https://guida.aurora.test/"))]
testo = P._scrivi(fonti, [letta(f["url"], "ristoranti a Lecce") for f in fonti])
ver(testo.count(E.DILLO) == 1 and all(r in testo for r in (VERDOLINI, NEBBIA, AURORA, MAREA, "Da Nebbia, Vicolo Salsedine, 39")) and testo.index(VERDOLINI) < testo.index("guida.aurora.test") < testo.index("Da Nebbia, Vicolo"), "all'AI arrivano i due elenchi, ognuno sotto la sua pagina, e le si dice di scriverli", testo)

esci()
