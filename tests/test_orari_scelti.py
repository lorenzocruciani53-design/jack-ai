"""«Vogliono fare per forza queste cinque cose: che cosa facciamo, a che ora e dove, senza che si accavalli niente?» (app/orari_scelti.py, app/programma_a_ore.py)."""
import asyncio
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import casa_finta  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver

from app import fine_lavoro, lavoro_pc, nella_cartella, orari_scelti as O, programma_a_ore as P

PR = {"SABATO 8 MAGGIO": [("10:00", "11:00", "Si apre con la banda", "piazza Dante"), ("11:00", "11:45", "Planetario gonfiabile", "palestra Rodari"), ("11:00", "12:15", "Laboratorio dei vulcani", "biblioteca, sala ragazzi"), ("11:30", "12:30", "Passeggiata fra gli alberi", "parco della Rocca"),
                          ("14:30", "15:30", "Le api da vicino", "cortile della biblioteca"), ("15:00", "15:45", "Planetario gonfiabile", "palestra Rodari"), ("15:00", "16:00", "Bolle giganti", "piazza Dante"), ("16:30", "17:30", "Robot da guidare", "ex filanda"),
                          ("17:00", "18:00", "Musica coi bicchieri", "teatro"), ("21:00", "22:30", "Le stelle col telescopio", "parco della Rocca")],
      "DOMENICA 9 MAGGIO": [("10:00", "11:00", "Le api da vicino", "cortile della biblioteca"), ("11:00", "11:45", "Planetario gonfiabile", "palestra Rodari"), ("11:15", "12:30", "Scavo dei fossili", "parco della Rocca"), ("11:30", "12:45", "Laboratorio dei vulcani", "scuola media, aula di scienze"),
                            ("14:00", "15:00", "Robot da guidare", "ex filanda"), ("14:30", "15:15", "Planetario gonfiabile", "palestra Rodari"), ("16:30", "17:30", "Robot da guidare", "ex filanda"), ("17:00", "18:00", "Bolle giganti", "piazza Dante")]}
SAPERE = ("\nDA SAPERE\nTutto è gratis. Non serve prenotare, tranne che per lo scavo dei fossili: i posti sono\nventi e bisogna chiamare il 333 0000000 entro venerdì 30 aprile.\nSe piove le bolle giganti si fanno sotto i portici.\n"
          "Si mangia al chiosco di piazza Dante, dalle 12 alle 14:30.\nPer chi viene in macchina: parcheggio della stazione, dieci minuti a piedi.")


def festival(riga="{a} - {b}   {c}\n                        {d}", capo="{g}", prima="CURIOSI\nFestival della scienza per bambini\n8 e 9 maggio 2027\n", dopo=SAPERE) -> str:
    return prima + "\n".join("\n".join([*([capo.format(g=g)] if capo else []), *(riga.format(a=a, b=b, c=c, d=d, g=g.capitalize(), ap=a.replace(":", "."), bp=b.replace(":", ".")) for a, b, c, d in x)]) for g, x in PR.items()) + dopo


FEST = festival()
FILE = {"Download/curiosi.pdf": FEST}
CINQUE = "il planetario, le bolle giganti, i vulcani, i robot e lo scavo dei fossili"
CHIESTO = (f"Sabato 8 e domenica 9 maggio portiamo i bambini al festival della scienza. Il programma è nei Download, curiosi. Loro vogliono fare per forza {CINQUE}. Mi prepari un foglietto in Word, sul desktop, con che cosa facciamo, a che ora e dove, "
           "in modo che non si accavalli niente? Sabato arriviamo alle dieci e mezza e stiamo fino a sera, domenica alle quattro dobbiamo essere in macchina. Se c'è qualcosa da fare prima di andare dimmelo.")
GIUSTI = [("Sabato 8 maggio", "11:00", "Laboratorio dei vulcani"), ("Sabato 8 maggio", "15:00", "Bolle giganti"), ("Sabato 8 maggio", "16:30", "Robot da guidare"), ("Domenica 9 maggio", "11:15", "Scavo dei fossili"), ("Domenica 9 maggio", "14:30", "Planetario gonfiabile")]


def scelti(chiesto, testi=None):
    """([(giorno, ora, titolo)], quante, perche')."""
    x = O.trova({}, chiesto, testi or FILE)
    if not x or not x.get("c"):
        return [], 0, x.get("perche", "non lo chiede")
    nomi = O._nomi(x["programma"])
    return [(nomi[v["giorno"]], P.ora(v["da"]), x["aa"][k]["titolo"]) for k, v in x["c"]["scelta"]], x["c"]["quante"], "; ".join(f"{x['aa'][k]['titolo']}: {p}" for k, p in x["c"]["fuori"])


# ---- il programma, com'e' scritto
VOCI = sum(len(x) for x in PR.values())
for nome, testo in (("come esce dal PDF", FEST), ("il posto nella stessa riga", festival("{a} - {b} {c}, {d}")), ("col punto, e una lineetta lunga", festival("{ap}–{bp} {c} ({d})")), ("«dalle 10 alle 11»", festival("dalle {a} alle {b}: {c} – {d}")),
                    ("«ore 10.00 - 11.00»", festival("ore {ap} - {bp} {c}, {d}")), ("una tabella, col giorno in colonna", festival("{g} | {a} | {b} | {c} | {d}", "", "Giorno | Inizio | Fine | Attività | Dove\n", "")),
                    ("un csv", festival("{g};{a};{b};{c};{d}", "", "Giorno;Inizio;Fine;Attività;Dove\n", "")), ("prima il titolo", festival("{c}, {d}\n{a} - {b}"))):
    x = P.leggi(testo)
    ver(x and len(x["voci"]) == VOCI and len(x["giorni"]) == 2, f"il programma: {nome}", x and (len(x["voci"]), x["giorni"]))
    s = scelti(CHIESTO, {"Download/curiosi.pdf": testo})
    ver(s[:2] == (GIUSTI, 1), f"la combinazione giusta, {nome}", s)
for nome, testo in (("una lettera", "Gentile signora,\nle scrivo per la riunione delle 10:00 di sabato 8 maggio.\nCordiali saluti"), ("una ricetta", "Torta\nForno a 180 gradi\n30 minuti\n200 g di farina"), ("vuoto", ""), ("niente", None)):
    ver(not P.leggi(testo), f"non e' un programma: {nome}", P.leggi(testo))

# ---- la richiesta, detta in tanti modi: la combinazione e' sempre quella
V = f"Vogliono fare {CINQUE}. "
for t in (CHIESTO, re.sub(r"[.,?]", "", CHIESTO).lower(), f"I bambini vogliono vedere {CINQUE}. Sabato arriviamo alle 10:30, domenica andiamo via alle 16. Mi fai il programma?",
          f"Mi fai un programma per il festival? Vogliamo fare {CINQUE}. Arriviamo sabato alle 10 e mezza e domenica dobbiamo ripartire per le quattro del pomeriggio.",
          f"Ci incastri {CINQUE}? Il sabato ci siamo dalle 10.30 in poi, la domenica fino alle 16", f"Organizzaci il weekend: {CINQUE}. Sabato dopo le 10 e mezza, domenica entro le 16:00.",
          "organizzaci il fine settimana con queste cinque cose: planetario, bolle, vulcani, robot, fossili. sabato non prima delle 10 e mezza, domenica al massimo fino alle quattro",
          f"A che ora facciamo {CINQUE}? Domenica alle 4 abbiamo il treno. Sabato arriviamo verso le 10 e mezza.",
          "Vogliono fare queste cinque cose:\n- il planetario\n- le bolle giganti\n- il laboratorio dei vulcani\n- i robot\n- lo scavo dei fossili\nMi prepari un foglietto? Sabato dalle 10:30, domenica fino alle 16.",
          f"Mi fai la scaletta? Ci interessano {CINQUE}; sabato siamo lì dalle dieci e mezza fino a sera e domenica dobbiamo andar via alle quattro del pomeriggio",
          V + "Mi fai il programma? Il 9 alle 4 dobbiamo essere in macchina, l'8 arriviamo alle 10 e mezza.", V + "Mi fai il programma? Sabato arriviamo alle 10 e mezza e alle 18 ce ne andiamo. Domenica invece dalle 10 alle 16.",
          V + "Mi fai il programma? Sabato dalle 12:30 alle 14:30 siamo a pranzo dai nonni. Domenica alle 16 andiamo via.",
          f"Riusciamo a fare tutto: {CINQUE}? Se non ci sta tutto dimmi cosa togliere. Sabato dalle 10:30, domenica fino alle 16",
          "Can you plan our weekend? The kids want to do the planetario, the bolle, the vulcani, the robot and the fossili. Saturday we arrive at 10:30, Sunday we must leave by 4."):
    s = scelti(t)
    ver(s[:2] == (GIUSTI, 1), f"«{t[:60]}…»", s)

# ---- le condizioni
s = scelti("Mi fai il programma? Vogliono i robot, le bolle e il planetario. Tra un laboratorio e l'altro lascia almeno 20 minuti per spostarci.")
ver(len(s[0]) == 3 and s[1] > 1 and len({g for g, *_ in s[0]}) == 1, "piu' d'una: quella con meno giorni, e quante sono", s)
s = scelti("Mi prepari il foglietto coi bambini: planetario, bolle e robot. Sabato pomeriggio e domenica mattina")
ver(s[:2] == ([("Sabato 8 maggio", "15:00", "Bolle giganti"), ("Sabato 8 maggio", "16:30", "Robot da guidare"), ("Domenica 9 maggio", "11:00", "Planetario gonfiabile")], 1), "«sabato pomeriggio e domenica mattina»", s)
s = scelti(V + "Mi fai il programma? Massimo tre cose al giorno.")
ver(len(s[0]) == 5, "«massimo tre cose al giorno»", s)
s = scelti("Mi fai il programma? Vogliono fare i vulcani e i robot nello stesso giorno")
ver(len({g for g, *_ in s[0]}) == 1, "«nello stesso giorno»", s)
s = scelti(V + "Mi fai il programma? Domenica non possiamo.")
ver(len(s[0]) == 3 and "Scavo dei fossili: Domenica 9 maggio 11:15 - 12:30: quel giorno non ci sono" in s[2] and all(g.startswith("Sabato") for g, *_ in s[0]), "non ci stanno tutte: quante se ne fanno, e perche' le altre no", s)
s = scelti("Mi fai il programma? Vogliono fare i vulcani, le api e i robot, solo il pomeriggio.")
ver(len(s[0]) == 2 and "Laboratorio dei vulcani" in s[2], "«solo il pomeriggio»: i vulcani restano fuori", s)

# ---- altri programmi
CONGRESSO = ("CONVEGNO DEGLI APICOLTORI\nVenerdì 12 marzo 2027\nore 9.30 - 10.30 Apertura dei lavori, Sala Blu\nore 10.45 - 11.30 La cera e i suoi usi, Sala Blu\nore 10.45 - 11.45 Malattie delle api, Sala Rossa\nore 14.00 - 15.00 Potare le siepi, Sala Blu\n"
             "ore 14.30 - 15.30 Malattie delle api (replica), Sala Verde\nSabato 13 marzo 2027\nore 9.30 - 10.30 Il miele di castagno, Sala Blu\nore 10.00 - 11.00 Potare le siepi, Sala Rossa\nore 11.15 - 12.15 Regine e sciami, Sala Blu")
s = scelti("Vado al convegno, mi interessano la cera, le malattie delle api, potare le siepi e le regine. Mi fai la mia scaletta? Venerdì devo andare via alle 15 e mezza", {"Documenti/convegno.docx": CONGRESSO})
ver([x[1] for x in s[0]] == ["10:45", "14:30", "10:00", "11:15"] and s[1] == 1, "un congresso: di sabato non ha detto niente, e ci va", s)
CORSI = ("Giorno | Ora | Corso | Sala\nLunedì | 18:00 - 19:00 | Yoga dolce | sala 1\nLunedì | 18:30 - 19:30 | Pilates | sala 2\nMercoledì | 18:00 - 19:00 | Pilates | sala 2\nMercoledì | 19:00 - 20:00 | Ginnastica posturale | sala 1\n"
         "Venerdì | 17:30 - 18:30 | Yoga dolce | sala 1\nVenerdì | 18:30 - 19:30 | Ginnastica posturale | sala 1")
s = scelti("Voglio fare yoga, pilates e posturale, mi dici come li incastro? Il venerdì non posso", {"Documenti/corsi.xlsx": CORSI})
ver(s[:2] == ([("Lunedì", "18:00", "Yoga dolce"), ("Mercoledì", "18:00", "Pilates"), ("Mercoledì", "19:00", "Ginnastica posturale")], 1), "i corsi della settimana", s)
OPEN = ("OPEN DAY - sabato 16 gennaio 2027\n9:00 - 9:45 Presentazione della scuola (aula magna)\n10:00 - 10:30 Visita ai laboratori (ritrovo nell'atrio)\n10:00 - 10:45 Lezione di latino (aula 12)\n11:00 - 11:45 Lezione di latino (aula 12)\n"
        "11:00 - 11:30 Visita ai laboratori (ritrovo nell'atrio)\n12:00 - 12:30 Incontro con i professori (biblioteca)")
s = scelti("Mia figlia vuole fare la lezione di latino, la visita ai laboratori e l'incontro con i professori. In che ordine? Arriviamo alle 10.", {"Download/open day.pdf": OPEN})
ver(len(s[0]) == 3 and s[1] == 2 and s[0][0][0] == "Sabato 16 gennaio", "un open day: «visita ai laboratori» non si perde", s)
st = {}
n = O.nota(st, "Vogliamo vedere Il bosco segreto e La torre di carta sabato, a che ora andiamo?", {"Download/cinema.pdf": "Il bosco segreto\nSala 1\nsabato 16:30 18:45 21:00\nLa torre di carta\nsabato 15:00 17:30"})
ver("due ore" in n and "non c'e' scritto quando finisce" in n, "il cinema: quando finisce non c'e' scritto, e lo si dice", n)

# ---- dove non e' sicuro si sta zitti
for t in (f"Vogliono fare queste quattro cose: {CINQUE}. Mi prepari un foglietto?", V + "E la mostra dei dinosauri? Mi prepari un foglietto per domani?", f"Mi prepari un foglietto? Vogliono fare la mostra dei dinosauri, {CINQUE}.",
          "Mi prepari un foglietto? Vogliono vedere la mostra, i robot e i vulcani.", "Mi prepari un foglietto? Vogliono fare i vulcani, e se avanza tempo le api e i robot.", "Mi prepari un foglietto? Vogliono i robot oppure le bolle, e il planetario",
          "Mi prepari un foglietto? Vogliono fare i vulcani sabato e i robot domenica.", "Mi prepari un foglietto? Vogliono fare i vulcani e i robot, ma prima i robot.",
          *(f"Mi prepari un foglietto? {V}{x}" for x in ("Sabato il piccolo dorme dalle 14 alle 16.", "Sabato arriviamo alle 10:30, alle quattro Luca ha la partita.", "Il planetario deve essere l'ultima cosa.", "Mia moglie arriva alle 15.", "Dario arriva alle 15.",
                                                         "I nonni vengono solo domenica.", "Ma il pomeriggio di sabato no.", "Poi mandalo a mia sorella alle 18.", "Io sabato lavoro fino alle 13.", "Ci andiamo domani.", "Solo cose al chiuso.", "Sabato partiamo da casa alle 9.")),
          "Mi impagini il programma del festival? Con il planetario e i robot in grassetto.", "A che ora c'è il planetario?", "Quanti sono i laboratori? I vulcani e i robot a che ora sono?", "Mi prepari un foglietto con tutti gli orari di planetario, bolle e robot?",
          "Io voglio fare i robot e mia moglie le bolle: a che ora ci vediamo? Ci dividiamo.", "Mi prepari un foglietto per Luca e uno per Anna? Luca fa i robot e i vulcani, Anna le bolle e il planetario.",
          "Ho visto ieri i robot e il planetario, mi fai un programma con le altre cose?", "Mi riassumi il programma?", "Mi traduci il programma in inglese? Vogliono vedere i robot e le bolle", ""):
    s = scelti(t)
    ver(not s[0], f"zitto: «{t[-70:]}»", s)
ver(not scelti(CHIESTO, {"Download/lettera.docx": "Gentile direttrice,\nla ringrazio."})[0], "zitto: il file non e' un programma")
ver(not scelti(CHIESTO, {"a.pdf": FEST, "b.pdf": FEST.replace("15:00 - 16:00", "15:30 - 16:30")})[0], "zitto: due programmi degli stessi giorni, e non si sa quale vale")

# ---- la nota
st = {}
n = O.nota(st, CHIESTO, FILE)
ver(n.index("11:00 - 12:15: Laboratorio dei vulcani, biblioteca, sala ragazzi") < n.index("Domenica 9 maggio\n- 11:15 - 12:30: Scavo dei fossili, parco della Rocca") and "333 0000000 entro venerdì 30 aprile" in n and "sotto i portici" in n and "Ce n'e' una sola" in n
    and "Sabato 8 maggio dalle 10:30" in n and "Domenica 9 maggio fino alle 16:00" in n, "la nota: le righe, da sapere, e gli orari della famiglia", n)
ver("chiosco" not in n.split("c'e' scritto anche")[1][:420] and st["letti_pc"] == [n], "quello che non c'entra non c'e'", n)
ver(O.nota(st, CHIESTO, {"Documenti/altro.txt": "Gentile signora, a presto."}) == "", "un altro foglio letto dopo: non si ripete")

# ---- il documento
doc = lambda righe, **k: {"formato": "word", "titolo": "Il nostro festival", "sezioni": [{"titolo": g, "testo": "\n".join(r)} for g, r in righe], **k}  # noqa: E731
BUONO = [("Sabato 8 maggio", ["11:00 - 12:15 Laboratorio dei vulcani, biblioteca", "15:00 - 16:00 Bolle giganti, piazza Dante", "16:30 - 17:30 Robot da guidare, ex filanda"]), ("Domenica 9 maggio", ["11:15 - 12:30 Scavo dei fossili, parco della Rocca", "14:30 - 15:15 Planetario, palestra Rodari"])]
STORTO = [("Sabato 8 maggio", ["11:00 - 12:15: Laboratorio dei vulcani", "15:00 - 15:45: Planetario gonfiabile", "15:00 - 16:00: Bolle giganti", "16:30 - 17:30: Robot da guidare"]), ("Domenica 9 maggio", ["14:00 - 15:00: Robot da guidare", "14:30 - 15:15: Planetario gonfiabile"])]
TABELLA = [["Giorno", "Ora", "Cosa", "Dove"], ["Sabato 8 maggio", "11:00 - 12:15", "Vulcani", "biblioteca"], ["", "15:00 - 16:00", "Bolle giganti", "piazza Dante"], ["", "16:30 - 17:30", "Robot", "ex filanda"], ["Domenica 9 maggio", "11:15 - 12:30", "Fossili", "parco"], ["", "14:30 - 15:15", "Planetario", "palestra"]]


def fermato(a, chiesto=CHIESTO, testi=None):
    s = {}
    O.nota(s, chiesto, testi if testi is not None else FILE)
    return O.fermo(s, a, chiesto), s


for nome, a in (("quello giusto", doc(BUONO)), ("in tabella", doc([], tabella=TABELLA)), ("con l'arrivo, il pranzo e le cose da fare prima", doc([("Sabato 8 maggio", ["10:30 Arrivo", *BUONO[0][1], "12:15 - 15:00 Pranzo al chiosco"]), ("Domenica 9 maggio", [*BUONO[1][1], "16:00 In macchina"]),
                                                                                                                                                   ("Da fare prima", ["Chiamare il 333 0000000 entro venerdì 30 aprile per lo scavo dei fossili."])])),
                ("a parole", doc([("", ["Sabato alle 11 i vulcani in biblioteca, poi alle 15 le bolle giganti e alle 16:30 i robot. Domenica alle 11:15 lo scavo dei fossili e alle 14:30 il planetario."])])), ("un'altra cosa", doc([("Lettera", ["Gentile direttrice, la ringrazio."])]))):
    ver(not fermato(a)[0], f"il documento passa: {nome}", fermato(a)[0])
f, s = fermato(doc(STORTO))
ver(f.startswith("NON CREATO ANCORA: ") and "«Scavo dei fossili» non c'e'" in f and "«Robot da guidare» c'e' 2 volte" in f and "si accavallano" in f and "- 14:30 - 15:15: Planetario gonfiabile, palestra Rodari" in f, "due volte la stessa, due che si accavallano, una che manca", f)
ver(O.fermo(s, doc(STORTO), CHIESTO) == "", "rimandato uguale: passa")
righe = [r[:] for r in TABELLA]
righe[5][1] = "14:00 - 14:45"
ver("nel programma a quell'ora non c'e'" in fermato(doc([], tabella=righe))[0], "un'ora che nel programma non c'e'", fermato(doc([], tabella=righe))[0])
ver("finisce alle 12:15" in fermato({"azione": "scrivi", "testo": "\n".join([BUONO[0][0], *BUONO[0][1], BUONO[1][0], *BUONO[1][1]]).replace("12:15", "12:30")})[0], "la fine sbagliata, in un file scritto sul PC")
libera = "Mi fai il programma? Vogliono i robot, le bolle e il planetario."
ver(not fermato(doc([("Domenica 9 maggio", ["11:00 - 11:45 Planetario", "14:00 - 15:00 Robot", "17:00 - 18:00 Bolle giganti"])]), libera)[0], "un'altra combinazione giusta va bene lo stesso")

# ---- l'accavallamento, quando la combinazione non l'ha trovata nessuno
DUBBIA = "Mi prepari un foglietto per il festival? Vogliono fare il planetario, le bolle giganti, i vulcani e i robot. Sabato mia suocera arriva alle 15 e va aspettata."
f, s = fermato(doc(STORTO), DUBBIA)
ver("orari_scelti" not in s and "si accavallano" in f and "«Sabato 8 maggio, 15:00 - 15:45 Planetario gonfiabile» e «Sabato 8 maggio, 15:00 - 16:00 Bolle giganti»" in f, "due cose alla stessa ora, con le righe precise", f)
ver(O.fermo(s, doc(STORTO), DUBBIA) == "", "una volta sola")
ver("Mercato" in fermato(doc([("Sabato", ["9:00 - 10:30 Mercato", "10:00 - 11:30 Piscina"])]), "Mi prepari un foglietto con quello che facciamo sabato, senza che si accavalli niente? Vogliamo andare al mercato e in piscina", {})[0], "anche senza un programma, se ha chiesto che non si accavalli niente")
TUTTO = doc([(g.capitalize(), [f"{a} - {b} {c}, {d}" for a, b, c, d in x]) for g, x in PR.items()])
for nome, q, a, t in (("il programma intero", "Mi fai un programma più bello del festival? Vogliono appenderlo in classe", TUTTO, FILE), ("tutto il sabato", "Mi fai un foglietto col programma di sabato? Vogliono appenderlo", doc([(TUTTO["sezioni"][0]["titolo"], [TUTTO["sezioni"][0]["testo"]])]), FILE),
                      ("i turni dei volontari", "Mi fai il programma dei turni dei volontari? Vogliono sapere chi sta dove", doc([("Sabato 8 maggio", ["10:00 - 13:00 Planetario: Ada", "11:00 - 14:00 Bolle giganti: Bruno"])]), FILE),
                      ("due figli", "Mi fai un foglietto? Luca vuole i robot e Anna la musica, mia suocera arriva alle 15", doc([("Sabato 8 maggio", ["16:30 - 17:30 Robot da guidare (Luca)", "17:00 - 18:00 Musica coi bicchieri (Anna)"])]), FILE),
                      ("una in alternativa", "Mi fai un foglietto? Vogliono i robot e la musica, mia suocera arriva alle 15", doc([("Sabato 8 maggio", ["16:30 - 17:30 Robot da guidare", "17:00 - 18:00 Musica coi bicchieri (in alternativa)"])]), FILE),
                      ("le classi", "Mi prepari l'orario delle classi senza sovrapposizioni? Voglio vedere tutto", doc([("Lunedì", ["8:00 - 9:00 Matematica 1A", "8:00 - 9:00 Italiano 2A"])]), {}),
                      ("due sale", "Mi prepari il programma del convegno? Voglio due sale in parallelo", doc([("Venerdì", ["9:30 - 10:30 Cera, Sala Blu", "9:30 - 10:30 Siepi, Sala Rossa"])]), {})):
    ver(not fermato(a, q, t)[0], f"accavallarsi li' e' normale: {nome}", fermato(a, q, t)[0])

# ---- la risposta
BENE = "Ecco il foglietto, è sul desktop.\n\n**Sabato 8 maggio**\n- 11:00–12:15: vulcani (biblioteca)\n- 15:00–16:00: bolle giganti\n- 16:30–17:30: robot\n\n**Domenica 9 maggio**\n- 11:15–12:30: scavo dei fossili\n- 14:30–15:15: planetario\n\nPer lo scavo bisogna chiamare entro venerdì 30 aprile."
MALE = "Lo scavo dei fossili non si può fare perché si accavalla con i vulcani.\n\n**Sabato 8 maggio**\n- 11:00–12:15: vulcani\n- 15:00–15:45: planetario\n- 15:00–16:00: bolle giganti\n- 16:30–17:30: robot"
for r in (BENE, "Il foglietto è sul desktop: ci stanno tutte e cinque le cose, senza accavallarsi.", "Fatto.", None):
    ver(O.manca(dict(st), r) == "", f"la risposta va bene: «{str(r)[:40]}»", O.manca(dict(st), r))
s = dict(st)
ver("«Scavo dei fossili» non c'e'" in (m := O.manca(s, MALE)) and "si accavallano" in m and O.manca(s, MALE) == "", "la risposta con due cose alla stessa ora, una volta sola", m)
ver("si puo' fare" in O.manca(dict(st), "Il foglietto è pronto. Purtroppo lo scavo dei fossili non ci sta."), "«lo scavo non ci sta», e invece ci sta")
ver("si accavallano" in (m := fine_lavoro._scadenze_contate(dict(st), MALE)), "agganciato ai controlli della risposta", m)

# ---- una condizione che le regole non leggono: due AI, ognuna per conto suo
STRANA = f"Mi prepari un foglietto? {V}Sabato arriviamo alle 10:30 e alle quattro e un quarto Luca ha la partita, fino alle 18. Domenica alle 16 andiamo via."
REGOLE = {"volute": [2, 3, 6, 7, 10], "giorni": {"0": ["10:30", "24:00"], "1": ["00:00", "16:00"]}, "pausa": 0, "occupati": [["0", "16:15", "18:00"]], "solo": {}, "prima": [], "un_giorno": False, "al_giorno": 0, "altro": ""}


def con_due(*risposte, chiesto=STRANA, **altro):
    fatte, s = [], {"sul_pc": True, **altro}

    async def chiedi(m, calore=0):
        fatte.append(m)
        return risposte[len(fatte) - 1]
    return asyncio.run(O.pronta(s, chiesto, FILE, chiedi, "Oggi e' venerdi' 1 gennaio 2027.")), len(fatte), s


n, quante, s = con_due(json.dumps(REGOLE), "```json\n" + json.dumps(REGOLE) + "\n```")
ver(quante == 2 and "TUTTE INSIEME NON CI STANNO" in n and "occupati dalle 16:15 alle 18:00" in n and s.get("orari_scelti"), "due AI che leggono la stessa condizione: si cerca con quella", n[:600])
for nome, due in (("dicono cose diverse", (json.dumps(REGOLE), json.dumps({**REGOLE, "occupati": []}))), ("una condizione che non si puo' scrivere", (json.dumps({**REGOLE, "altro": "solo se non piove"}),) * 2), ("altre cose volute", (json.dumps({**REGOLE, "volute": [2, 3, 6]}),) * 2),
                  ("non e' JSON", ("non so", "boh")), ("numeri che non ci sono", (json.dumps({**REGOLE, "volute": [2, 77]}),) * 2), ("vuota", ("", ""))):
    ver(con_due(*due)[0] == "", f"due AI, e si tace: {nome}", con_due(*due)[0][:200])
ver(con_due("", "", chiesto=CHIESTO)[1] == 0 and con_due("", "", modo="piano")[1] == 0 and con_due("", "", chiesto="Mi riassumi il programma?")[1] == 0, "se le regole bastano, o non lo chiede, nessuna domanda all'AI")

# ---- il posto detto: «un foglietto in Word, sul desktop»
for t in (CHIESTO, "Mi prepari un foglio in Word sul desktop?", "Mi prepari un foglietto sul desktop?", "Mi prepari un foglietto in Word, e lo lasci sul desktop?", "Mi serve un biglietto in PDF, sul desktop, con i turni", "Preparami una scaletta in PDF sulla scrivania"):
    ver(lavoro_pc.cartella_chiesta(t) == "Desktop", f"il desktop: «{t[-60:]}»", lavoro_pc.cartella_chiesta(t))
ver(nella_cartella.dove({"documenti_letti": {"C:/Casa/Downloads/curiosi.pdf": "x"}}, CHIESTO)[0] == "Desktop", "il desktop vale piu' della cartella del file letto")
for t in ("Mi scrivi un elenco dei file sul desktop?", "Leggi il foglietto sul desktop e dimmi che c'è", "Ho un foglietto in Word sul desktop: me lo correggi?", "Non mi serve un foglietto sul desktop, dimmelo qui", "Mi prepari un preventivo partendo dal foglietto sul desktop?", "Scrivi nel foglietto sul desktop che arriviamo alle 10"):
    ver(lavoro_pc.cartella_chiesta(t) == "", f"li' c'e' gia', o non ce lo vuole: «{t}»", lavoro_pc.cartella_chiesta(t))

# ---- un giro intero
pulita()
(DOWN / "curiosi.txt").write_text(FEST, encoding="utf-8")
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["curiosi.txt"], "cartella": str(DOWN)})]
r, volte = jack(CHIESTO, LEGGI, [("crea_file", doc(STORTO))], [("crea_file", doc(BUONO))], MALE, BENE, BENE, BENE)
tutto = "\n".join(str(m.get("content") or "") for m in volte[-1])
ver("GLI ORARI, SCELTI DA UN PROGRAMMA" in tutto and "NON CREATO ANCORA: gli orari" in tutto, "il giro: la nota arriva col file, e il documento storto si ferma", tutto[-1500:])
ver([p.suffix for p in SC.iterdir()] == [".docx"] and [p.name for p in DOWN.iterdir()] == ["curiosi.txt"] and not list(DOC.iterdir()), "il giro: un documento solo, sul desktop e non nei Download", [list(x.iterdir()) for x in (SC, DOWN, DOC)])
ver("14:30–15:15: planetario" in r["reply"] and "non si può fare" not in r["reply"], "il giro: la risposta con gli orari giusti", r)
pulita()
(DOWN / "curiosi.txt").write_text(FEST, encoding="utf-8")
r, volte = jack("Mi dici in due righe di che cosa parla curiosi.txt, nei Download?", LEGGI, "È il programma di un festival della scienza per bambini, di due giorni.")
ver("SCELTI DA UN PROGRAMMA" not in str(volte) and r["reply"].startswith("È il programma"), "il giro: se non lo chiede, niente", r)

pulita()
(DOWN / "curiosi.txt").write_text(FEST, encoding="utf-8")
casa_finta.RIGA[0] = lambda m, *a, **k: json.dumps(REGOLE) if "LE COSE CHE CI SONO" in str(m) else None
r, volte = jack(STRANA.replace("un foglietto?", "un foglietto in Word, sul desktop? Il programma è curiosi.txt, nei Download."), LEGGI, "Non ci stanno tutte e cinque: ne faccio di meno, e ti dico quale resta fuori. Va bene?")
casa_finta.RIGA[0] = None
ver("TUTTE INSIEME NON CI STANNO" in str(volte) and "occupati dalle 16:15 alle 18:00" in str(volte), "il giro: la condizione letta da due AI", str(volte)[-900:])

# ---- testi enormi
lento = []
for pezzo in (" ", "\t", "a", "1", "\n", "- ", "10:00 ", "a 10:00 - 11:00 ", "sabato ", "alle ", "fra un ", "un'ora ", "prima ", "se non ", "e lo "):
    grande = (pezzo * 60_000)[:60_000]
    for nome, fai in (("richiesta", lambda: O.nota({}, CHIESTO + " " + grande, FILE)), ("programma", lambda: O.nota({}, CHIESTO, {"f": FEST + "\n" + grande})), ("documento", lambda: O.fermo(dict(st), {"testo": grande}, CHIESTO)),
                      ("risposta", lambda: O.manca(dict(st), grande)), ("posto", lambda: lavoro_pc.cartella_chiesta(grande)), *((n, lambda x=x: x.search(grande)) for m in (O, P) for n, x in vars(m).items() if isinstance(x, re.Pattern))):
        t0 = time.perf_counter()
        fai()
        if (d := time.perf_counter() - t0) > .6:
            lento.append((nome, pezzo, round(d, 2)))
ver(not lento, "testi enormi: niente si blocca", lento)
t0 = time.perf_counter()
molti = "Sabato 8 maggio\n" + "\n".join(f"{8 + i % 12:02d}:{i % 4 * 15:02d} - {9 + i % 12:02d}:{i % 4 * 15:02d} Cosa{chr(97 + i % 26)}{chr(97 + i // 26)}x, sala {i % 9}" for i in range(390))
O.nota({}, "Mi fai il programma? Vogliono fare " + ", ".join(f"cosa{chr(97 + i)}ax" for i in range(9)) + " e cosakax.", {"f": molti})
ver(time.perf_counter() - t0 < 2, "quattrocento voci, e dieci cose volute", time.perf_counter() - t0)
# ---- dal ricontrollo dell'1/1/2027
for t in ("Mi fai il programma? Vogliono fare i vulcani e non i robot", V.replace(". ", ", non le api. ") + "Mi fai il programma?", "Mi fai il programma? Vogliono fare i vulcani e i robot, il planetario no", "Mi fai il programma? Vogliono i vulcani e i robot. Ci mettiamo un'ora ad arrivare, partiamo alle 10",
          "Mi fai il programma? Vogliono i vulcani e i robot. Partiamo alle 9", "Mi fai il programma? Vogliono i vulcani e i robot. Dobbiamo mangiare tra le 12 e le 14", "Mi fai il programma? Vogliono i vulcani e i robot. Abbiamo mezza giornata"):
    ver(not scelti(t)[0], f"zitto: «{t[-60:]}»", scelti(t))
for t in ("i bambini vogliono vulcani robot bolle planetario e fossili sabato arriviamo alle dieci e mezza domenica alle quattro andiamo via mi fai un programma", "sabato arriviamo alle dieci e mezza e domenica andiamo via alle quattro vogliono fare vulcani robot bolle planetario e fossili mi prepari un foglietto",
          V + "Mi fai il programma? Sabato arriviamo alle 10:30, domenica via alle 16. Stampalo in 2 copie, grazie"):
    ver(scelti(t)[:2] == (GIUSTI, 1), f"dettato, e non si perde niente: «{t[:50]}…»", scelti(t))
quando = lambda t: sorted((x["giorni"][v["giorno"]]["sett"], v["da"] // 60, v["titolo"]) for v in x["voci"]) if (x := P.leggi(t)) else None  # noqa: E731
SETTE = [(0, 18, "Yoga"), (2, 19, "Zumba"), (3, 18, "Yoga")]
for nome, t in (("prima il titolo", "Yoga: lunedì e giovedì 18:00 - 19:00\nZumba: mercoledì 19:00 - 20:00"), ("prima i giorni", "Lun/Gio 18:00 - 19:00 Yoga\nMercoledì 19:00 - 20:00 Zumba"), ("il titolo sopra, e l'ultima riga", "Yoga\nlunedì e giovedì 18:00 - 19:00\nZumba\nmercoledì 19:00 - 20:00"),
                ("in tabella", "Corso | Giorni | Orario\nYoga | lun e gio | 18:00 - 19:00\nZumba | Mer | 19:00 - 20:00"), ("i giorni corti in cima", "Ora | LUN | MER | GIO\n18:00 - 19:00 | Yoga |  | Yoga\n19:00 - 20:00 |  | Zumba | ")):
    ver(quando(t) == SETTE, f"lo stesso corso in due giorni: {nome}", quando(t))
ver(len(quando("Ginnastica: dal lunedì al venerdì 9:00 - 10:00\nZumba: mercoledì 19:00 - 20:00") or ()) == 6, "«dal lunedi' al venerdi'»: cinque giorni")
ver(not scelti("Mi fai il programma? Vogliono i robot e le api", {"a.pdf": "SABATO 8 E DOMENICA 9 MAGGIO\n10:00 - 11:00 Robot\n10:00 - 11:00 Api\n12:00 - 13:00 Vulcani"})[0], "zitto: gli stessi orari valgono tutti e due i giorni")
fine()
