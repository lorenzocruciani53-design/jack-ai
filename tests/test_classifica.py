"""«Le classifiche in un foglio nuovo, una per categoria»: i posti li da' un programma (app/classifica.py, 1/1/2027)."""
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import classifica as K, fine_lavoro

GENTE = [(101, "Ugo Salici", 2018, "1:02,40"), (102, "Viola Tesi", 2015, "44,25"), (103, "Ada Roda", 2014, "41,05"), (104, "Leo Basso", 2018, "59,70"), (105, "Ivo Parodi", 2018, "ritirato"), (106, "Emma Cortile", 2019, "1:08,05"), (107, "Luca Mannino", 2019, "1:03,90"),
         (108, "Sara Orsetti", 2016, "52,35"), (109, "Noemi Salina", 2017, "52,35"), (110, "Bianca Dosso", 2017, "57,60"), (111, "Diego Fante", 2014, "squalificato"), (112, "Nico Bertone", 2016, "43,70"), (113, "Tea Rocca", 2015, "")]
FASCE = [("Esordienti A", 2014, 2015), ("Esordienti B", 2016, 2017), ("Esordienti C", 2018, 2019)]
T = lambda testa, righe: " | ".join(testa) + "\n" + "\n".join(" | ".join(str(x) if x not in ("", None) else "(vuota)" for x in r) for r in righe)  # noqa: E731
ARRIVI = "[Foglio: Arrivi]\nGara sociale - 50 stile libero\n" + T(("Pettorale", "Nome", "Anno di nascita", "Tempo"), GENTE)
CATEGORIE = "\n[Foglio: Categorie]\n" + T(("Categoria", "Nati dal", "Nati al"), FASCE)
CHIESTO = ("Sabato abbiamo fatto la gara, e i tempi stanno nei Documenti, in gara sociale. Mi fai le classifiche in un foglio nuovo dello stesso file, una per categoria, con il posto, il nome e il tempo? Le categorie vanno per anno di nascita, le ho segnate nel secondo foglio. "
           "Chi ha fatto lo stesso tempo sta allo stesso posto. I fogli che ci sono già non me li cambiare.")
DOVE = "Documenti/gara sociale.xlsx"
GIUSTA = {"Esordienti A": [(1, "Ada Roda"), (2, "Viola Tesi")], "Esordienti B": [(1, "Nico Bertone"), (2, "Sara Orsetti"), (2, "Noemi Salina"), (4, "Bianca Dosso")], "Esordienti C": [(1, "Leo Basso"), (2, "Ugo Salici"), (3, "Luca Mannino"), (4, "Emma Cortile")]}
breve = lambda c: c and {g: [(n, p["nome"]) for n, p in pp] for g, pp in c["gruppi"].items()}  # noqa: E731


def una(testo, chiesto="Mi fai la classifica?", nome="Documenti/gara.xlsx"):
    return breve(K.fai(chiesto, {nome: testo} if isinstance(testo, str) else testo))


# ---- la classifica
c = K.fai(CHIESTO, {DOVE: ARRIVI + CATEGORIE})
ver(breve(c) == GIUSTA, "ognuno nella sua categoria, col posto giusto, e a pari merito si salta", breve(c))
ver([(p["nome"], p["gruppo"], p["perche"]) for p in c["fuori"]] == [("Ivo Parodi", "Esordienti C", "ritirato"), ("Diego Fante", "Esordienti A", "squalificato"), ("Tea Rocca", "Esordienti A", "senza tempo")], "chi non ha finito è senza posto, e si dice perché", c["fuori"])
for q in ("Fammi le classifiche per categoria", "mi prepari una classifica per ogni categoria per favore le categorie sono nel secondo foglio", "Chi ha vinto in ogni categoria?", "Mi serve la graduatoria divisa per fasce d'età", "Make the ranking by category", "voglio le classifiche coi primi tre di ogni categoria"):
    ver(una(ARRIVI + CATEGORIE, q) == GIUSTA, f"detto in un altro modo: {q}", una(ARRIVI + CATEGORIE, q))
ver(una({DOVE: ARRIVI, "Documenti/categorie.docx": "Le categorie di quest'anno\n" + T(("Categoria", "Anni"), [(n, f"{a}-{b}") for n, a, b in FASCE])}, CHIESTO) == GIUSTA, "le fasce in un altro documento, in una casella sola")
ver(una(ARRIVI, "Fammi le classifiche per categoria: Esordienti A 2014-2015, Esordienti B 2016-2017, Esordienti C 2018 e 2019.") == GIUSTA, "le fasce scritte nella richiesta", K._fasce_dette("Fammi le classifiche per categoria: Esordienti A 2014-2015, Esordienti B 2016-2017, Esordienti C 2018 e 2019."))
ver(una("Nome;Anno;Tempo\n" + "\n".join(f"{n};{a};{t}" for _p, n, a, t in GENTE), "le classifiche per categoria: Esordienti A nati dal 2014 al 2015, Esordienti B nati dal 2016 al 2017, Esordienti C nati dal 2018 al 2019", "Documenti/gara.csv") == GIUSTA, "da un CSV, e «nati dal… al…»",
    una("Nome;Anno;Tempo\n" + "\n".join(f"{n};{a};{t}" for _p, n, a, t in GENTE), "le classifiche per categoria: Esordienti A nati dal 2014 al 2015, Esordienti B nati dal 2016 al 2017, Esordienti C nati dal 2018 al 2019", "Documenti/gara.csv"))
date = ARRIVI.replace("| 2014 |", "| 2014-03-02 00:00:00 |").replace("| 2016 |", "| 12/11/2016 |")
ver(una(date + CATEGORIE, CHIESTO) == GIUSTA, "la data di nascita intera", una(date + CATEGORIE, CHIESTO))
ver(una(date + "\n[Foglio: Categorie]\n" + T(("Categoria", "Nati dal", "Nati al"), [("A", "01/09/2014", "31/08/2016"), ("B", "01/09/2016", "31/08/2019")]), CHIESTO) is None, "le fasce tagliano a metà l'anno, e di qualcuno c'è solo l'anno: non si sa")
eta = T(("Atleta", "Età", "Punti"), [("Rosa Ferri", 7, 12), ("Elio Gatti", 9, 31), ("Mara Pozzi", 8, 18), ("Tino Sarti", 10, 31), ("Dina Lupi", 6, 15)]) + "\nFasce\n" + T(("Fascia", "Età"), [("Pulcini", "6-8"), ("Grandi", "9 e oltre")])
ver(una(eta, "una classifica per fascia", "Documenti/punti.docx") == {"Pulcini": [(1, "Mara Pozzi"), (2, "Dina Lupi"), (3, "Rosa Ferri")], "Grandi": [(1, "Elio Gatti"), (1, "Tino Sarti")]}, "età, punti (vince chi ne ha di più), in un Word", una(eta, "una classifica per fascia", "Documenti/punti.docx"))
classi = T(("Cognome", "Nome", "Classe", "Voto"), [("Ferri", "Rosa", "3A", "8,5"), ("Gatti", "Elio", "3B", "7"), ("Pozzi", "Mara", "3A", "9"), ("Sarti", "Tino", "3B", "9,25"), ("Lupi", "Dina", "3A", "assente")])
ver(una(classi, "la graduatoria per classe") == {"3A": [(1, "Pozzi Mara"), (2, "Ferri Rosa")], "3B": [(1, "Sarti Tino"), (2, "Gatti Elio")]}, "una colonna per i gruppi, cognome e nome, i voti", una(classi, "la graduatoria per classe"))
misti = T(("Nome", "Sesso", "Tempo"), [("Rosa Ferri", "F", "12:40"), ("Elio Gatti", "M", "11:05"), ("Mara Pozzi", "F", "10:59"), ("Tino Sarti", "M", "13:20")])
ver(una(misti, "la classifica, maschi e femmine separati") == {"Femmine": [(1, "Mara Pozzi"), (2, "Rosa Ferri")], "Maschi": [(1, "Elio Gatti"), (2, "Tino Sarti")]}, "maschi e femmine", una(misti, "la classifica, maschi e femmine separati"))
ver(una(misti) == {"": [(1, "Mara Pozzi"), (2, "Elio Gatti"), (3, "Rosa Ferri"), (4, "Tino Sarti")]}, "una sola, di tutti", una(misti))
ver(una(T(("Nome", "Punti"), [("Rosa Ferri", 5), ("Elio Gatti", 5), ("Mara Pozzi", 3)]), "la classifica, e a pari merito non saltare il posto dopo") == {"": [(1, "Rosa Ferri"), (1, "Elio Gatti"), (2, "Mara Pozzi")]}, "senza saltare, se lo dice")
ver(una(T(("Squadra", "Punti"), [("Rione Alto", "18"), ("Rione Basso", "21"), ("Borgo", "1.250")]), "la classifica delle squadre") == {"": [(1, "Borgo"), (2, "Rione Basso"), (3, "Rione Alto")]}, "le squadre, e 1.250 è milleduecentocinquanta")
ver(una(T(("Nome", "Metri"), [("Rosa Ferri", "3.45"), ("Elio Gatti", "3.5"), ("Mara Pozzi", "2.98")])) == {"": [(1, "Elio Gatti"), (2, "Rosa Ferri"), (3, "Mara Pozzi")]}, "i metri, scritti da Excel col punto")
ver(una(T(("Nome", "Tempo", "Note"), [("Rosa Ferri", "12:40", ""), ("Elio Gatti", "11:05", "squalificato per falsa partenza"), ("Mara Pozzi", "10:59", "brava"), ("Tino Sarti", "13:20", "")])) == {"": [(1, "Mara Pozzi"), (2, "Rosa Ferri"), (3, "Tino Sarti")]}, "squalificato nelle note, col tempo scritto")

# ---- i tempi
for a, b in (("1:02,40", 62.4), ("44,25", 44.25), ('59"8', 59.8), ("1'02\"40", 62.4), ("1’02”4", 62.4), ("2:15:30", 8130), ("3 min 20 s", 200), ("1.02.40", 62.4), ("00:01:02.400000", 62.4), ("58 sec", 58), ("12'", 720), ("1:75", None), ("boh", None), ("", None), ("12:40", 760)):
    t = K._tempo(a)
    ver((t and round(t[0], 3)) == b, f"tempo: {a}", t)
ver(K._come_si_scrive(["00:01:02.400000", "44.25", "01:02:30"], True) == ["1:02,40", "44,25", "1:02:30"] and K._come_si_scrive(["01:02:00", "00:58:00"], True) == ["1:02", "58:00"], "scritti come li vede lui", K._come_si_scrive(["01:02:00", "00:58:00"], True))
for come, tt in (("1.02 e 59.80: uno è in minuti", ["1.02", "59.80", "58.10"]), ("ore e secondi insieme", ["01:02:00", "44,25", "58,10"]), ("uno non si capisce", ["1:02,40", "boh", "44,25"]), ("zero", ["0", "12", "13"])):
    ver(K._tempi(tt) is None, f"tempi che non si confrontano: {come}")

# ---- dove tace
N = [("Rosa Ferri", 7, 12), ("Elio Gatti", 9, 31), ("Mara Pozzi", 8, 18)]
for come, testo, q in (("due colonne di tempi", T(("Nome", "Tempo 1", "Tempo 2"), [("Rosa Ferri", "12,1", "12,5"), ("Elio Gatti", "11,9", "13,5"), ("Mara Pozzi", "12,0", "12,2")]), "la classifica"), ("le penalità", T(("Nome", "Tempo", "Penalità"), [("Rosa Ferri", "12,1", 2), ("Elio Gatti", "11,9", 0), ("Mara Pozzi", "12,0", 0)]), "la classifica"),
                       ("da sommare", T(("Nome", "Punti", "Tappa"), [*N, ("Rosa Ferri", 5, 2)]), "la classifica generale, sommando le tappe"), ("lo stesso due volte", T(("Nome", "Punti"), [("Rosa Ferri", 12), ("Elio Gatti", 9), ("Rosa Ferri", 7), ("Mara Pozzi", 3)]), "la classifica"),
                       ("vince chi ne fa meno", T(("Nome", "Età", "Punti"), N), "la classifica, vince chi fa meno punti"), ("lo spareggio", T(("Nome", "Età", "Punti"), N), "la classifica: a parità di punti va davanti il più giovane"), ("lo spareggio, scritto nel foglio", T(("Nome", "Età", "Punti"), N) + "\nA parità di punti vince il più giovane", "la classifica"),
                       ("cambia qualcosa a uno", T(("Nome", "Età", "Punti"), N), "la classifica. Gatti è squalificato"), ("c'è la categoria e non ne ha parlato", T(("Nome", "Categoria", "Punti"), [("Rosa Ferri", "A", 12), ("Elio Gatti", "B", 9), ("Mara Pozzi", "A", 7)]), "la classifica"),
                       ("vuole le categorie e non ci sono", T(("Nome", "Punti"), [(a, c) for a, _b, c in N]), "le classifiche per categoria"), ("gare diverse", T(("Nome", "Categoria", "Distanza", "Tempo"), [("Rosa Ferri", "A", "50", "44,1"), ("Elio Gatti", "B", "100", "1:30,2"), ("Mara Pozzi", "A", "100", "1:20,7")]), "le classifiche per categoria"),
                       ("i prezzi", T(("Cosa", "Prezzo"), [("Pane", "3"), ("Latte", "2"), ("Uova", "4")]), "la classifica"), ("non la chiede", T(("Nome", "Età", "Punti"), N), "Quanti sono?"), ("«classifica queste spese» è un verbo", T(("Nome", "Punti"), [(a, c) for a, _b, c in N]), "classificami questi documenti"),
                       ("la classifica c'è già", T(("Posto", "Nome", "Punti"), [(1, "Rosa Ferri", 12), (2, "Elio Gatti", 9), (3, "Mara Pozzi", 7)]), "la classifica"), ("fasce che si accavallano", T(("Nome", "Età", "Punti"), N) + "\nFasce\n" + T(("Fascia", "Età"), [("Piccoli", "6-8"), ("Grandi", "8-12")]), "una classifica per fascia"),
                       ("i voti col più", T(("Nome", "Voto"), [("Rosa Ferri", "7+"), ("Elio Gatti", "7"), ("Mara Pozzi", "7-")]), "la graduatoria"), ("un titoletto in mezzo", T(("Nome", "Punti"), [("Rosa Ferri", 5), ("Elio Gatti", 6), ("Mara Pozzi", 7)]) + "\nSeconda batteria\nTino Sarti | 9\nDina Lupi | 8", "la classifica"),
                       ("persone in una tabella di squadre", T(("Nome", "Squadra", "Punti"), [("Rosa Ferri", "Rossi", 5), ("Elio Gatti", "Blu", 6), ("Mara Pozzi", "Rossi", 7)]), "la classifica per squadre"), ("le ore di arrivo e di partenza", T(("Nome", "Ora di partenza", "Ora di arrivo"), [("Rosa Ferri", "9:00", "10:12"), ("Elio Gatti", "9:05", "10:10"), ("Mara Pozzi", "9:10", "10:30")]), "la classifica")):
    ver(una(testo, q) is None, f"tace: {come}", una(testo, q))
ver(una({"Documenti/a.xlsx": ARRIVI, "Documenti/b.xlsx": ARRIVI.replace("Ada", "Ida")}, "la classifica di tutti") is None, "due tabelle: non si sa quale")

# ---- la nota, e la chiamata pronta
st = {}
n = K.nota(st, CHIESTO, {DOVE: ARRIVI + CATEGORIE})
ver("3 | Luca Mannino | 1:03,90\n4 | Emma Cortile | 1:08,05\nsenza posto | Ivo Parodi | ritirato" in n and not re.search(r"(?m)^\s*NON ", n), "la classifica riga per riga", n[:900])
pronta = next((a for nome, a in st["da_fare_lei"] if nome == "pc_foglio"), {})
ver(pronta.get("che") == "foglio" and pronta["foglio"] == "Classifiche" and pronta["righe"][0] == {"Categoria": "Esordienti A", "Posto": 1, "Nome": "Ada Roda", "Tempo": "41,05"} and len(pronta["righe"]) == 13, "la chiamata pronta, tutta in un foglio", pronta)
ver(K.nota(st, CHIESTO, {DOVE: ARRIVI + CATEGORIE}) == "", "riletto lo stesso foglio: non si ripete")
c = K.fai(CHIESTO.replace("in un foglio nuovo dello stesso file, una per categoria", "nello stesso file, un foglio nuovo per ogni categoria"), {DOVE: ARRIVI + CATEGORIE})
ver([a["foglio"] for _n, a in K.chiamate(c, "nello stesso file, un foglio nuovo per ogni categoria, le classifiche", ARRIVI + CATEGORIE)] == list(GIUSTA), "un foglio per categoria", K.chiamate(c, "nello stesso file, un foglio nuovo per ogni categoria, le classifiche", ARRIVI + CATEGORIE))
ver(K.chiamate(c, CHIESTO, "[Foglio: Classifiche]\n") == [] and K.chiamate(c, "fammi la classifica in un word", ARRIVI) == [], "il nome c'è già, o la vuole altrove: niente chiamata")
st2 = {}
ver("[1, 3, 4, 2, 5]" in K.nota(st2, "Aggiungi una colonna col posto in classifica", {"Documenti/p.xlsx": T(("Nome", "Punti"), [("Rosa Ferri", 9), ("Elio Gatti", 5), ("Mara Pozzi", 4), ("Tino Sarti", 7), ("Dina Lupi", 1)])}), "il posto riga per riga, per una colonna")
ver(bool(K.fermo(st2, {"che": "colonna", "nome_colonna": "Posto", "valori": [1, 2, 3, 4, 5]})) and not K.fermo({**st2, "classifica_dette": []}, {"che": "colonna", "nome_colonna": "Posto", "valori": [1, 3, 4, 2, 5]}), "la colonna sbagliata si ferma, quella giusta no")

# ---- quello che sta per scrivere
R = lambda *xx: [{"Posto": p, "Nome": n, "Tempo": t} for p, n, t in xx]  # noqa: E731
B = R(("1°", "Nico Bertone", "43,70"), ("2°", "Sara Orsetti", "52,35"), ("2°", "Noemi Salina", "52,35"), ("4°", "Bianca Dosso", "57,60"))
C_STORTA = R(("1°", "Leo Basso", "59,70"), ("2°", "Ugo Salici", "1:02,40"), ("3°", "Emma Cortile", "1:08,05"), ("4°", "Luca Mannino", "1:03,90"))
ferma = lambda a: K.fermo({"classifica": st["classifica"]}, {"file": [DOVE], "che": "foglio", **a})  # noqa: E731
no = ferma({"foglio": "Esordienti C", "righe": C_STORTA})
ver(no.startswith("NON SCRITTO ANCORA") and "Luca Mannino (1:03,90) e' 3°, non 4°" in no and "Esordienti A" not in no, "due nell'ordine sbagliato", no)
no = ferma({"foglio": "Esordienti A", "righe": R((1, "Ada Roda", "41,05"), (2, "Nico Bertone", "43,70"), (3, "Viola Tesi", "44,25"))})
ver("Nico Bertone sta in «Esordienti B», non in «Esordienti A»" in no and "Viola Tesi (44,25) e' 2°, non 3°" in no, "uno nella categoria sbagliata", no)
ver("Ivo Parodi non ha un posto: ritirato" in ferma({"foglio": "Esordienti C", "righe": [*C_STORTA[:2], *R((3, "Luca Mannino", "1:03,90"), (4, "Emma Cortile", "1:08,05"), (5, "Ivo Parodi", "ritirato"))]}), "un ritirato col posto")
ver("manca Ugo Salici, che e' 2°" in ferma({"foglio": "Esordienti C", "righe": R((1, "Leo Basso", "59,70"), (3, "Luca Mannino", "1:03,90"), (4, "Emma Cortile", "1:08,05"))}), "ne manca uno in mezzo")
ver("2°, non 3°" in ferma({"foglio": "Esordienti B", "righe": [B[0], B[1], {**B[2], "Posto": 3}, B[3]]}), "a pari merito, due posti diversi")
for come, a in (("giusta", {"foglio": "Esordienti B", "righe": B}), ("la pronta", pronta), ("l'elenco degli arrivi ricopiato", {"foglio": "Copia", "righe": [{"Pettorale": p, "Nome": n, "Tempo": t} for p, n, _a, t in GENTE]}), ("a liste", {"foglio": "Classifiche", "righe": [["Esordienti A"], ["Posto", "Nome", "Tempo"], ["1°", "Ada Roda", "41,05"], ["2°", "Viola Tesi", "44,25"], [], ["Esordienti B"], ["Posto", "Nome", "Tempo"], *(list(r.values()) for r in B)]}),
                ("quella di tutti insieme", {"foglio": "Assoluta", "righe": R(*((n, p["nome"], p["valore"]) for n, p in st["classifica"]["tutti"]))}), ("altra gente", {"foglio": "Soci", "righe": [{"Posto": 1, "Nome": "Gino Alfa"}, {"Posto": 2, "Nome": "Pina Beta"}]})):
    ver(ferma(a) == "", f"passa: {come}", ferma(a))
ver(bool(ferma({"foglio": "Classifiche", "righe": [["Esordienti A"], ["Posto", "Nome", "Tempo"], ["1°", "Ada Roda", "41,05"], ["2°", "Viola Tesi", "44,25"], [], ["Esordienti C"], ["Posto", "Nome", "Tempo"], *(list(r.values()) for r in C_STORTA)]})), "a liste, e una storta")
s = {"classifica": st["classifica"]}
ver(bool(K.fermo(s, {"che": "foglio", "foglio": "Esordienti C", "righe": C_STORTA})) and not K.fermo(s, {"che": "foglio", "foglio": "Esordienti C", "righe": C_STORTA}), "ferma una volta sola: rimandata uguale, passa")
s = {"classifica": st["classifica"]}
ver(all(K.fermo(s, {"che": "foglio", "foglio": f, "righe": C_STORTA}) for f in ("Uno", "Due", "Tre")), "tre fogli storti, uno per uno: si fermano tutti e tre")
for come, a in (("le sezioni", {"sezioni": [{"titolo": "Esordienti C", "testo": "1° Leo Basso 59,70\n2° Ugo Salici 1:02,40\n3° Emma Cortile 1:08,05\n4° Luca Mannino 1:03,90"}]}), ("una tabella nel testo", {"testo": "# Esordienti C\n| Posto | Nome | Tempo |\n|---|---|---|\n" + "\n".join(f"| {r['Posto']} | {r['Nome']} | {r['Tempo']} |" for r in C_STORTA)}),
                ("i fogli di un Excel nuovo", {"formato": "excel", "fogli": [{"nome": "Esordienti C", "righe": [["Posto", "Nome", "Tempo"], *(list(r.values()) for r in C_STORTA)]}]}), ("una sezione con la tabella", {"sezioni": [{"titolo": "Esordienti C", "tabella": {"intestazioni": ["Posto", "Nome", "Tempo"], "righe": [list(r.values()) for r in C_STORTA]}}]})):
    _a, _n, no = K.passa({"classifica": st["classifica"]}, a)
    ver(no.startswith("NON CREATO ANCORA") and "Luca Mannino (1:03,90) e' 3°" in no, f"nei documenti: {come}", no)
taglia = {"classifica": {**st["classifica"], "taglia": True}}
ver(K.fermo(taglia, {"che": "foglio", "foglio": "Classifica", "righe": R((1, "Nico Bertone", "43,70"), (2, "Bianca Dosso", "57,60"))}) == "", "«solo quelli che…»: i posti si contano fra quelli", K.fermo(taglia, {"che": "foglio", "foglio": "Classifica", "righe": R((1, "Nico Bertone", "43,70"), (2, "Bianca Dosso", "57,60"))}))

# ---- senza averla fatta: i posti e i valori accanto
G = lambda testa, righe, titolo="Foglio", s=None: K.fermo(s if s is not None else {}, {"che": "foglio", "foglio": titolo, "righe": [dict(zip(testa, r)) for r in righe]})  # noqa: E731
storti = [(1, "Rosa Ferri", "59,70"), (2, "Elio Gatti", "1:02,40"), (3, "Mara Pozzi", "1:08,05"), (4, "Tino Sarti", "1:03,90")]
ver("«3 | Mara Pozzi | 1:08,05» sta davanti a «4 | Tino Sarti | 1:03,90»" in G(("Posto", "Nome", "Tempo"), storti), "i tempi non sono in ordine", G(("Posto", "Nome", "Tempo"), storti))
ver(G(("Posizione", "Squadra", "Punti"), [(1, "Alfa", 30), (2, "Beta", 21), (3, "Gamma", 25)]).startswith("NON SCRITTO ANCORA"), "i punti non sono in ordine")
ver(bool(G(("Categoria", "Posto", "Nome", "Punti"), [("A", 1, "Rosa", 9), ("A", 2, "Elio", 7), ("A", 3, "Mara", 8), ("B", 1, "Tino", 5), ("B", 2, "Dina", 4), ("B", 3, "Ugo", 3)])), "per categoria, e una è storta")
for come, testa, righe in (("giusta", ("Posto", "Nome", "Tempo"), [*storti[:2], (3, "Tino Sarti", "1:03,90"), (4, "Mara Pozzi", "1:08,05")]), ("chi resiste di più", ("Posto", "Nome", "Tempo"), [(1, "Rosa", "3:20"), (2, "Elio", "2:10"), (3, "Mara", "1:05")]), ("il golf", ("Posto", "Nome", "Punti"), [(1, "Rosa", 68), (2, "Elio", 70), (3, "Mara", 75)]),
                           ("conta un'altra colonna", ("Posto", "Squadra", "Punti", "Gol"), [(1, "Alfa", 30, 12), (2, "Beta", 25, 40), (3, "Gamma", 21, 22)]), ("i posti a tavola", ("Posto", "Nome", "Tavolo", "Punti"), [(1, "Rosa", 1, 5), (2, "Elio", 1, 9), (3, "Mara", 2, 7)]), ("i posti auto", ("Posto", "Auto", "Metri"), [(1, "Panda", 12), (2, "Ape", 15), (3, "Furgone", 11)]),
                           ("i turni", ("Posto", "Turno", "Tempo"), [(1, "mattina", "3:00"), (2, "sera", "5:00"), (3, "notte", "4:00")]), ("i posti non cominciano da uno", ("Posto", "Nome", "Punti"), [(12, "Rosa", 5), (14, "Elio", 9), (13, "Mara", 7)]), ("con le penalità", ("Posto", "Nome", "Tempo", "Penalità"), [(1, "Rosa", "12,0", 0), (2, "Elio", "11,0", 5), (3, "Mara", "13,0", 0)]),
                           ("uno non ha il tempo", ("Posto", "Nome", "Tempo"), [(1, "Rosa", "12,0"), (2, "Elio", ""), (3, "Mara", "11,0")]), ("due persone", ("Posto", "Nome", "Punti"), [(1, "Rosa", 3), (2, "Elio", 5)]), ("senza valori", ("Posto", "Nome", "Premio"), [(1, "Rosa", "coppa"), (2, "Elio", "medaglia"), (3, "Mara", "targa")])):
    ver(G(testa, righe) == "", f"passa: {come}", G(testa, righe))
ver(G(("Posto", "Nome", "Tempo"), storti, s={"documenti_letti": {"Documenti/vecchia.xlsx": T(("Posto", "Nome", "Tempo"), storti)}}) == "", "i posti erano già scritti in un documento: li ricopia")
ver(K.fermo({}, {"che": "guarda"}) == "" and K.fermo({}, {"che": "aggiungi", "righe": "x"}) == "" and K.passa({}, {"testo": "primo classificato: Rosa"})[2] == "", "niente da guardare")

# ---- la risposta
di = lambda t: K.manca({"classifica": st["classifica"]}, t)  # noqa: E731
OK_ = "Ecco: il foglio «Classifiche» è pronto.\n- **Esordienti A** (2014-2015): 1° Ada Roda 41,05 · 2° Viola Tesi 44,25\n- **Esordienti C**: 1° Leo Basso 59,70 · 2° Ugo Salici 1:02,40 · 3° Luca Mannino 1:03,90 · 4° Emma Cortile 1:08,05\nSenza posto: Ivo Parodi (ritirato), Diego Fante (squalificato) e Tea Rocca, che non ha un tempo."
ver(di(OK_) == "", "la risposta giusta", di(OK_))
ver("Luca Mannino (1:03,90) e' 3°" in di(OK_.replace("3° Luca Mannino 1:03,90 · 4° Emma Cortile 1:08,05", "3° Emma Cortile 1:08,05 · 4° Luca Mannino 1:03,90")), "due scambiati")
ver("non dici chi e' rimasto senza posto" in di("Fatto, il foglio «Classifiche» è pronto.") and di("Fatto. I ritirati e gli squalificati sono in fondo, senza numero.") == "", "chi è senza posto va detto")
domanda = {"classifica": K.fai("Chi ha vinto fra gli Esordienti A?", {DOVE: ARRIVI + CATEGORIE}) or K.fai("Chi ha vinto in ogni categoria?", {DOVE: ARRIVI + CATEGORIE})}
ver(domanda["classifica"] and K.manca(domanda, "Ada Roda, con 41,05.") == "", "«chi ha vinto?»: dei ritirati non serve parlare")
ver(di(OK_ + "\n\nDa fare:\n1. Ada Roda va iscritta ai regionali\n2. Leo Basso deve portare il certificato\n3. Viola Tesi ritira la coppa") == "", "un elenco numerato di altro")
ver(di(OK_.replace("2° Ugo Salici 1:02,40 · 3° Luca Mannino", "2° Ugo Salici · 3° Luca Mannino")) == "" and K.manca({}, "1° Rosa") == "" and K.manca({"classifica": st["classifica"]}, "") == "", "senza i tempi, o senza classifica")
s = {"classifica": st["classifica"]}
ver(bool(fine_lavoro._scadenze_contate(s, "Fatto.")) and not K.manca(s, "Fatto."), "è attaccato alla fine del lavoro, e lo dice una volta sola")


# ---- il giro intero, su un Excel vero
def casa():
    import openpyxl
    pulita()
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Arrivi"
    f["A1"] = "Gara sociale - 50 stile libero"
    for i, r in enumerate([("Pettorale", "Nome", "Anno di nascita", "Tempo"), *GENTE], 3):
        for k, x in enumerate(r, 1):
            f.cell(i, k, x or None)
    g = w.create_sheet("Categorie")
    for r in [("Categoria", "Nati dal", "Nati al"), *FASCE]:
        g.append(r)
    w.save(DOC / "gara sociale.xlsx")


def fogli():
    import openpyxl
    w = openpyxl.load_workbook(DOC / "gara sociale.xlsx")
    return {f.title: [[x for x in r] for r in f.iter_rows(values_only=True)] for f in w}


GUARDA = [("pc_foglio", {"file": DOVE, "che": "guarda", "spiegazione": "guardo"})]
SCRIVI = lambda nome, righe: ("pc_foglio", {"file": DOVE, "che": "foglio", "foglio": nome, "righe": righe, "spiegazione": "scrivo"})  # noqa: E731
FINE = "Fatto: il foglio nuovo è pronto. Ivo Parodi (ritirato), Diego Fante (squalificato) e Tea Rocca, che non ha un tempo, sono senza posto."
casa()
prima = fogli()
r, volte = jack(CHIESTO, GUARDA, [SCRIVI("Classifiche", pronta["righe"])], FINE)
dopo = fogli()
nuovo = [x for x in dopo if x not in prima]
righe = [tuple(x) for x in dopo.get("Classifiche", [])]
ver(nuovo == ["Classifiche"] and {k: dopo[k] for k in prima} == prima and ("Esordienti C", 3, "Luca Mannino") in [x[:3] for x in righe] and ("Esordienti B", 2, "Noemi Salina") in [x[:3] for x in righe], "il giro intero: il foglio nuovo, e gli altri com'erano", (nuovo, righe[:6]))
visto = "\n".join(str(x.get("content")) for v in volte for x in v)
ver("LA CLASSIFICA l'ha fatta un programma" in visto and not any(str(x.get("content")).startswith("NON ") for v in volte for x in v), "la nota c'è, e la chiamata pronta non la ferma nessuno", [str(x.get("content"))[:300] for v in volte for x in v if str(x.get("content")).startswith("NON ")])
casa()
r, volte = jack(CHIESTO, GUARDA, [SCRIVI("Esordienti C", C_STORTA)], [SCRIVI("Classifiche", pronta["righe"])], FINE)
dopo = fogli()
ver([x for x in dopo if x not in prima] == ["Classifiche"] and any(str(x.get("content")).startswith("NON SCRITTO ANCORA: la classifica") for v in volte for x in v), "scritta a occhio: si ferma, e poi si scrive quella giusta", ([x for x in dopo if x not in prima], [str(x.get("content"))[:200] for x in volte[-1][-4:]]))
casa()
TRE = [SCRIVI(g, [{"Posto": f"{n}°", "Nome": chi, "Tempo": next(x[3] for x in GENTE if x[1] == chi)} for n, chi in pp]) for g, pp in GIUSTA.items()]
r, volte = jack(CHIESTO, GUARDA, TRE, FINE)
ver([x for x in fogli() if x not in prima] == list(GIUSTA) and not any(str(x.get("content")).startswith("NON ") for v in volte for x in v), "tre fogli fatti bene dall'AI: restano quelli, e l'app non ne aggiunge un altro", [x for x in fogli() if x not in prima])
casa()
r, volte = jack(CHIESTO, GUARDA, FINE)
ver("Classifiche" in fogli(), "dice fatto senza averlo scritto: lo scrive l'app", list(fogli()))

# ---- i testi enormi
tanti = "[Foglio: A]\n" + T(("Nome", "Anno", "Tempo"), [(f"Persona{i} Cognome{i}", 2014 + i % 6, f"1:{i % 60:02d},{i % 100:02d}") for i in range(590)]) + CATEGORIE
t0 = time.thread_time()
c = K.fai(CHIESTO, {DOVE: tanti})
K.fermo({"classifica": c}, {"che": "foglio", "foglio": "Tutti", "righe": [{"Posto": i + 1, "Nome": f"Persona{i} Cognome{i}", "Tempo": "1:00"} for i in range(590)]})
ver(c and time.thread_time() - t0 < 2, "cinquecentonovanta persone", round(time.thread_time() - t0, 2))
for nome, pezzo in (("spazi", " "), ("tab", "\t"), ("lettere", "a"), ("cifre", "1"), ("barre", " | "), ("gradi", "1° "), ("numeri", "1. a "), ("due punti", "1:02"), ("virgolette", "1\""), ("fogli", "[Foglio: "), ("vince", "vince chi "), ("con", "con il nome "), ("anni", "a 2014-2015, "), ("parentesi", "[[")):
    lungo = (pezzo * (60_000 // len(pezzo) + 1))[:60_000]
    for quale in [v for v in vars(K).values() if isinstance(v, re.Pattern)] + list(K._MINUTI) + [x for x, _c in K._APERTO]:
        t0 = time.thread_time()
        quale.search(lungo), quale.match(lungo), quale.fullmatch(lungo)
        ver(time.thread_time() - t0 < 0.3, f"regola veloce: {nome}", (quale.pattern[:60], round(time.thread_time() - t0, 2))) if time.thread_time() - t0 >= 0.3 else None
    t0 = time.thread_time()
    K.nota({}, "la classifica " + lungo, {DOVE: lungo, "b.csv": lungo}), K.fermo({"classifica": st["classifica"]}, {"che": "foglio", "foglio": "x", "righe": lungo}), K.passa({}, {"testo": lungo}), K.manca({"classifica": st["classifica"]}, lungo)
    ver(time.thread_time() - t0 < 2, f"testi storti: {nome}", round(time.thread_time() - t0, 2))
# ---- dal ricontrollo dell'1/1/2027
TRE = "Nome | Presenze | Punti\nRosa Ferri | 7 | 12\nElio Gatti | 3 | 31\nMara Pozzi | 5 | 18"
TEMPI = "Nome | Sesso | Tempo\nRosa Ferri | F | 3:20\nElio Gatti | M | 2:10\nMara Pozzi | F | 1:05\nUgo Salici | M | 4:00"
for t in ("la classifica delle presenze", "la classifica senza Gatti", "la classifica, ma Gatti ha fatto 13 punti", "la classifica, aggiungi anche Gino che ha fatto 15 punti", "la classifica dal punteggio più basso al più alto", "fammi la classifica del torneo di golf", "non voglio la classifica, dimmi solo quanti sono", "la classifica l'ho già fatta io, dimmi quanti sono"):
    ver(una(TRE, t) is None, f"zitto: «{t}»", una(TRE, t))
for t in ("la classifica della gara di apnea", "la classifica di chi ha resistito di più", "la classifica delle donne", "la classifica di chi è nato nel 2014"):
    ver(una(TEMPI, t) is None, f"zitto: «{t}»", una(TEMPI, t))
ver(una(TEMPI, "la classifica dal più veloce al più lento") is not None, "«dal piu' veloce al piu' lento» non e' il contrario")
ver("Record" not in str(una("Nome | Tempo\nRosa | 12,3\nElio | 12,7\nMara | 13,5\nRecord della gara | 11,5", "la classifica")), "il record della gara non e' uno che ha corso")
nuova = {"classifica": K.fai("la classifica", {DOVE: TEMPI})}
BUONA = "1° Mara Pozzi 1:05\n2° Elio Gatti 2:10\n3° Rosa Ferri 3:20\n4° Ugo Salici 4:00\n\n"
for nome, coda in (("quella dell'anno scorso", "L'anno scorso:\n1° Rosa Ferri\n2° Ugo Salici\n3° Elio Gatti"), ("quella femminile, coi posti contati fra loro", "Classifica femminile:\n1° Mara Pozzi\n2° Rosa Ferri")):
    ver(not K.manca(dict(nuova), BUONA + coda), f"accanto c'e' un'altra classifica, e va bene: {nome}", K.manca(dict(nuova), BUONA + coda))
ver(K.manca(dict(nuova), BUONA.replace("1° Mara Pozzi 1:05\n2° Elio Gatti 2:10", "1° Elio Gatti 2:10\n2° Mara Pozzi 1:05")), "due posti scambiati si vedono ancora")
for titolo, testa in (("Scaletta", "Canzone"), ("Il viaggio", "Tappa")):
    ver(not K.passa({}, {"titolo": titolo, "tabella": {"intestazioni": ["Posizione", testa, "Tempo"], "righe": [["1", "Alfa", "3:20"], ["2", "Beta", "4:10"], ["3", "Gamma", "2:50"]]}})[2], f"{titolo.lower()}: l'ordine l'ha scelto qualcuno")
fine()
