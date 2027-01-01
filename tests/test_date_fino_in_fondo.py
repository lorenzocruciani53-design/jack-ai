"""Le etichette delle marmellate e il piano della corsa, dall'inizio alla fine: il documento letto sul computer, quello che vede Jack, e che cosa c'e' davvero nel file (1/1/2027).
Un'AI finta che scrive le date a mente, come aveva fatto quella vera: nel file devono esserci quelle giuste."""
import datetime

import openpyxl
from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver

MARMELLATE = "MARMELLATE DEL 2026\n\nALBICOCCHE, fatta il 4 luglio\n   zucchero 1 chilo e 2\n   albicocche 3 kg\n\nPRUGNE, fatta il 30 agosto\n   prugne 4 kg\n\nFICHI E NOCI, fatta il 12 settembre\n   noci 300 g\n"
pulita()
(DOC / "marmellate 2026.txt").write_text(MARMELLATE, encoding="utf-8")
CHIEDE = "In marmellate 2026, nei Documenti, ho segnato che cosa ci ho messo e quando le ho fatte. Mi prepari le etichette in un Excel sul desktop, una per tipo? Il nome e da consumare entro: durano un anno e mezzo da quando le ho fatte, basta mese e anno."
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/marmellate 2026.txt"]})]


def etichette(*entro):
    return [("crea_file", {"formato": "excel", "titolo": "Etichette", "fogli": [{"nome": "Etichette", "righe": [["Marmellata", "Da consumare entro"], *map(list, zip(("Albicocche", "Prugne", "Fichi e noci"), entro))]}]})]


def dette(volte):
    return " ".join(str(m.get("content")) for v in volte for m in v if m.get("role") == "tool")


r, volte = jack(CHIEDE, LEGGI, etichette("12/2027", "12/2027", "03/2028"), etichette("01/2028", "02/2028", "03/2028"), "Ecco le etichette, sul desktop:\n\n- Albicocche, entro 01/2028\n- Prugne, entro 02/2028\n- Fichi e noci, entro 03/2028")
ver("ALBICOCCHE: dal 4 luglio 2026, arriva al 4 gennaio 2028 (01/2028)" in dette(volte), "le date contate arrivano sotto al documento", dette(volte)[:1500])
ver("NON CREATO: le date le ha contate un programma" in dette(volte), "quelle sbagliate tornano indietro")
quali = [[str(c) for c in x] for p in SC.glob("*.xlsx") for x in openpyxl.load_workbook(p).active.iter_rows(min_row=2, values_only=True)]
ver(len(list(SC.glob("*.xlsx"))) == 1 and ("2028" in str(quali[0]) and "2027" not in str(quali)), "nel file, una volta sola, ci sono quelle giuste", quali)
ver("Albicocche, entro 01/2028" in r["reply"], "e la risposta resta la sua", r["reply"])

pulita()
PIANO = [("Corsa facile, 5 km", "Ripetute, 4 volte 400 metri", "Lungo, 9 km"), ("Corsa facile, 6 km", "Ripetute, 5 volte 400 metri", "Lungo, 10 km"), ("Corsa facile, 7 km", "Salite, 8 volte 100 metri", "Lungo, 12 km"), ("Corsa facile, 5 km", "Corsa facile, 4 km", "GARA, 21 km")]
(DOWN / "piano corsa.txt").write_text("IL PIANO\n" + "\n".join(f"SETTIMANA {n}\nMartedì: {a}\nVenerdì: {b}\nDomenica: {c}" for n, (a, b, c) in enumerate(PIANO, 1)) + "\n", encoding="utf-8")
GARA = datetime.date.today() + datetime.timedelta(70)
GARA += datetime.timedelta(6 - GARA.weekday())
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
CHIEDE = (f"Mi sono iscritto alla mezza maratona di domenica {GARA.day} {MESI[GARA.month - 1]} {GARA.year} e mi hanno dato un piano di quattro settimane, è piano corsa, nei Download, però c'è scritto solo settimana 1, settimana 2 e così via, e l'ultima finisce col giorno della gara. "
          "Mi fai un Excel sul desktop con le date vere? Una riga per ogni allenamento. Il venerdì però faccio tardi al lavoro, quelli del venerdì spostameli tutti al giovedì.")
inizio = datetime.date.today() + datetime.timedelta(7 - datetime.date.today().weekday())
a_mente = [[f"{inizio + datetime.timedelta(7 * n + g):%d/%m/%Y}", x] for n, s in enumerate(PIANO) for g, x in zip((1, 3, 6), s)]
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Download/piano corsa.txt"]})], [("crea_file", {"formato": "excel", "titolo": "Piano con le date", "fogli": [{"nome": "Piano", "righe": [["Data", "Allenamento"], *a_mente]}]})], "Fatto: il piano con le date è sul desktop.")
ver("CALENDARIO GIA' CONTATO" in dette(volte) and "Le date e i giorni li ho messi io" in dette(volte), "il calendario contato, e le date rimesse", dette(volte)[-1500:])
file = list(SC.glob("*.xlsx"))
righe = [x for p in file for x in openpyxl.load_workbook(p).active.iter_rows(min_row=2, values_only=True)]
giorno = lambda v: v.date() if isinstance(v, datetime.datetime) else datetime.datetime.strptime(str(v), "%d/%m/%Y").date()  # noqa: E731
vere = [(GARA - datetime.timedelta(7 * (3 - n) + 6 - g), x) for n, s in enumerate(PIANO) for g, x in zip((1, 3, 6), s)]
ver(len(file) == 1 and [(giorno(d), x) for d, x in (r_[:2] for r_ in righe if r_[1])] == vere, "nel file le date vere, contate dalla gara", righe)
fine()
