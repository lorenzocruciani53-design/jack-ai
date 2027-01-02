"""«I conti della giornata li fai tu?»: punti, cambi, risultati e classifica del fantacalcio (app/fantacalcio.py), 2/1/2027. Squadre e giocatori inventati; le due giornate sono contate a mano qui sotto."""
import time
from decimal import Decimal as D

from casa_finta import fine, ver

from app import fantacalcio as F

CHIEDE = "senti faccio il fantacalcio coi colleghi e i conti della giornata sette toccano a me mi dici quanti punti ha fatto ogni squadra e come sono finite le partite poi aggiorna la classifica e rimettila in ordine"
CASA = "Documenti/fanta/"

# ---- chi lo fa partire
for t in (CHIEDE, "Mi calcoli i punti del fantacalcio?", "come è finita la giornata 12 del fantacalcio", "aggiorna la classifica della lega con i voti e le formazioni di domenica", "fantacalcio: chi ha vinto?",
          "quanti punti ha fatto la mia squadra al fanta, avevo schierato Zuffoli", "della giornata nove ho le formazioni e i voti, mi fai i risultati"):
    ver(F.vuole(t), f"lo vuole: {t[:60]}")
for t in ("chi mi consigli da schierare al fantacalcio?", "chi schiero al fantacalcio per salire in classifica", "come si calcolano i punti al fantacalcio?", "fammi un'app per il fantacalcio che calcola la classifica",
          "quanti voti ha preso la Lega alle elezioni, e la classifica dei partiti?", "la classifica della serie A", "i voti di Marta a scuola questa giornata e i punti della verifica", "aggiorna la classifica delle vendite", "", None):
    ver(not F.vuole(t), f"non c'entra: {str(t)[:60]}")

# ---- le regole
REGOLE = """# Lega dei colleghi
**I punti.** Si parte dal voto. Ogni gol vale 3 punti, ogni assist un punto. L'ammonizione toglie mezzo punto, l'espulsione un punto. Al portiere ogni gol subito toglie un punto, un rigore parato ne dà 3 in più.
Chi sbaglia un rigore perde 3 punti.
**I cambi.** Se un titolare è senza voto (s.v.) entra il primo della panchina dello stesso ruolo che ha il voto. Al massimo tre cambi.
**Il campo.** Due punti in più a chi gioca in casa.
**I gol.** Il primo gol si fa a 66 punti, poi un gol ogni sei punti.
**La classifica.** Chi vince prende 3 punti, chi pareggia 1. A pari punti sta davanti chi ha la differenza reti migliore.
L'ultimo paga la cena: 20 euro a testa."""
r = F.regole(REGOLE)
ver((r["gol"], r["assist"], r["ammonizione"], r["espulsione"], r["gol_subito"], r["rigore_parato"], r["rigore_sbagliato"]) == (3, 1, D("-0.5"), -1, -1, 3, -3), "bonus e malus dalle frasi", r)
ver((r["casa"], r["soglia"], r["passo"], r["cambi"], r["panchina"], r["vittoria"], r["pareggio"], r["criterio"]) == (2, 66, 6, 3, "stesso ruolo", 3, 1, ["differenza"]), "campo, soglie, cambi e classifica dalle frasi", r)
ver({"gol", "casa", "soglia", "passo", "cambi", "criterio"} <= set(r["dette"]) and not {"autogol", "sconfitta", "imbattuto"} & set(r["dette"]), "sa quali erano scritte e quali no", r["dette"])
vuote = F.regole("")
ver(F.regole("Chi sbaglia un rigore perde 3 punti. Chi perde prende 0 punti.")["sconfitta"] == 0, "«chi sbaglia un rigore perde 3 punti» non e' la sconfitta")
ver(vuote["dette"] == [] and (vuote["gol"], vuote["autogol"], vuote["casa"], vuote["soglia"], vuote["passo"], vuote["cambi"], vuote["sconfitta"]) == (3, -2, 0, 66, 6, 3, 0), "se non dice niente valgono le solite", vuote)
r = F.regole("Gol +3, assist +0,5, ammonizione -0,5, espulsione -1, autogol -2, rigore parato +3, rigore sbagliato -3, portiere imbattuto +1. Cambi illimitati. Niente fattore campo.")
ver((r["assist"], r["imbattuto"], r["autogol"], r["cambi"], r["casa"]) == (D("0.5"), 1, -2, None, 0) and "casa" in r["dette"], "tutto in una riga, coi segni", r)
r = F.regole("| Evento | Punti |\n| Gol fatto | 3 |\n| Assist | 2 |\n| Cartellino giallo | -1 |\n| Cartellino rosso | -2 |")
ver((r["gol"], r["assist"], r["ammonizione"], r["espulsione"]) == (3, 2, -1, -2), "le regole in una tabella", r)
r = F.regole("+3 per ogni gol, +1 per ogni assist. 2 punti a chi vince e uno a chi pareggia, niente a chi perde.")
ver((r["gol"], r["assist"], r["vittoria"], r["pareggio"], r["sconfitta"]) == (3, 1, 2, 1, 0), "il numero prima del nome", r)
r = F.regole("Il gol di un difensore vale 4 punti, quello di un centrocampista 3,5, quello di un attaccante 3, del portiere 5.")
ver(r["gol_ruolo"] == {"D": 4, "C": D("3.5"), "A": 3, "P": 5}, "il gol vale secondo il ruolo", r)
r = F.regole("Soglie gol: 66, 72, 77, 81. Fino a 5 sostituzioni.")
ver(r["soglie"] == [66, 72, 77, 81] and [F._gol(D(x), r) for x in ("65.5", "72", "76.5", "77", "81", "85")] == [0, 2, 2, 3, 4, 5] and r["cambi"] == 5, "fasce diverse", r)
r = F.regole("Da 66 a 71,5 punti un gol, da 72 a 77,5 due gol.")
ver((r["soglia"], r["passo"], r["soglie"]) == (66, 6, [66]), "le fasce scritte da... a...", r)
r = F.regole("A parità di punti conta lo scontro diretto, poi i gol fatti e infine i punti totali.")
ver(r["criterio"] == ["scontri", "gol_fatti", "totali"], "a pari punti, piu' criteri in fila", r["criterio"])
r = F.regole("L'ammonito senza voto prende 5,5. L'espulso senza voto parte da 4 meno il malus. Se in panchina non c'è nessuno, 4 d'ufficio.")
ver(r["ammonito_sv"] == {"voto": D("5.5"), "malus": False} and r["espulso_sv"] == {"voto": D(4), "malus": True} and r["voto_ufficio"] == 4, "chi e' ammonito senza voto, e il voto d'ufficio", r)
r = F.regole("L'anno scorso il gol valeva 2 punti. Il gol vale 3 punti. Chi prende un'espulsione paga 5 euro. Chi perde paga 2 caffè. Si guarda la partita a casa di Ezio alle 9. C'è il modificatore di difesa.")
ver((r["gol"], r["espulsione"], r["sconfitta"], r["casa"]) == (3, -1, 0, 0) and "espulsione" not in r["dette"] and len(r["non_contate"]) == 1, "euro, caffe', orari e regole vecchie non sono punti; il modificatore lo segnala", r)
r = F.regole("Chi fa più gol vince 50 euro. Il primo gol si fa a 62 punti, poi uno ogni 4; chi non ci arriva, niente gol. Chi perde va a casa. Tripletta +1. Chi dimentica la formazione perde 2 punti.")
ver((r["soglia"], r["passo"], r["gol"], r["vittoria"], r["sconfitta"], r["casa"]) == (62, 4, 3, 3, 0, 0) and len(r["non_contate"]) == 2, "premi in euro e frasi strane non diventano punti; quelle coi punti le segnala", (r, r["non_contate"]))
r = F.regole("Se la differenza fra le due squadre è di meno di 4 punti è pareggio. Se nessuno segna vince chi ha fatto almeno 5 punti in più.")
ver((r["vittoria"], r["pareggio"]) == (3, 1) and len(r["non_contate"]) == 2, "gli scarti non li conta, e lo dice", r["non_contate"])
r = F.regole("Non c'è il modificatore di difesa. Il fattore campo non c'è. Il portiere imbattuto non è previsto. Non c'è limite ai cambi.")
ver(r["non_contate"] == [] and {"casa", "imbattuto", "cambi"} <= set(r["dette"]) and r["cambi"] is None and r["casa"] == r["imbattuto"] == 0, "quello che dice che non c'e'", (r, r["non_contate"]))
ver("due valori diversi" in str(F.regole("Gol vale 3 punti. Ogni gol 4 punti.")["non_contate"]), "due valori per la stessa cosa: lo dice")

# ---- le soglie
solite = F.regole("")
ver([F._gol(D(x), solite) for x in ("65.5", "66", "71.5", "72", "77.5", "78", "0")] == [0, 1, 1, 2, 2, 3, 0], "65,5 zero gol, 66 uno, 71,5 uno, 72 due")

# ---- la prima giornata, contata a mano
FORMAZIONI = """GIORNATA 7

Bradipi Volanti - Real Cassapanca
Lontre Pigre - Dopolavoro Tortello

BRADIPI VOLANTI (Gino)
Portiere: Zuffoli
Difensori: Ambrosetti, Bolognini, Carlessi, Tiraboschi
Centrocampisti: Dalpozzo, Ercolessi, Finotti, Gavazzi
Attaccanti: Iacopelli, Lanzoni
Panchina, in ordine: P: Nocentini - D: Orsatti, Quarantini - C: Pizzolato - A: Quattrini

REAL CASSAPANCA (Pina)
Portiere: Rambaldi
Difensori: Sgarzi, Tonelli, Ugolini
Centrocampisti: Valbonesi, Zagnoli, Albertazzi, Baruzzi
Attaccanti: Cicognani, Domenicali, Errani
Panchina, in ordine: P: Fuschini - D: Guerrini - C: Lolli - A: Montanari

LONTRE PIGRE (Ezio)
Portiere: Sartorelli
Difensori: Vecchietti, Zambrini, Beltrami
Centrocampisti: Casadei, Donattini, Fabbroni, Galassini
Attaccanti: Lambertini, Mazzotti, Nerozzi
Panchina, in ordine: P: Olivucci - D: Patuelli - C: Ravaioli - A: Savini

DOPOLAVORO TORTELLO (Wanda)
Portiere: Pasquini
Difensori: Stefanelli, Trebbi, Vaccari, Zanottini
Centrocampisti: Amadori, Bertozzi, Ceccarelli
Attaccanti: Dreossi, Farolfi, Gurioli
Panchina, in ordine: P: Ridolfi - D: Tassani - C: Urbinati - A: Versari
"""
VOTI = """Giocatore;Ruolo;Voto;Gol fatti;Gol subiti;Assist;Ammonizioni;Espulsioni;Rigori parati;Rigori sbagliati;Autogol
Zuffoli;P;6;0;1;0;0;0;0;0;0
Ambrosetti;D;6,5;0;0;0;0;0;0;0;0
Bolognini;D;s.v.;0;0;0;0;0;0;0;0
Carlessi;D;6;0;0;1;0;0;0;0;0
Tiraboschi;D;5,5;0;0;0;0;0;0;0;0
Dalpozzo;C;7;1;0;0;0;0;0;0;0
Ercolessi;C;6;0;0;0;0;0;0;0;0
Finotti;C;5;0;0;0;1;0;0;0;0
Gavazzi;C;6,5;0;0;0;0;0;0;0;0
Iacopelli;A;6;0;0;0;0;0;0;0;0
Lanzoni;A;5;0;0;0;0;0;0;1;0
Nocentini;P;7;0;0;0;0;0;0;0;0
Orsatti;D;s.v.;0;0;0;0;0;0;0;0
Quarantini;D;6;0;0;0;1;0;0;0;0
Pizzolato;C;8;1;0;0;0;0;0;0;0
Quattrini;A;7;0;0;0;0;0;0;0;0
Rambaldi;P;7;0;1;0;0;0;1;0;0
Sgarzi;D;6;0;0;0;0;0;0;0;0
Tonelli;D;5;0;0;0;0;0;0;0;1
Ugolini;D;6,5;0;0;0;0;0;0;0;0
Valbonesi;C;6;0;0;0;0;0;0;0;0
Zagnoli;C;6,5;0;0;1;0;0;0;0;0
Albertazzi;C;s.v.;0;0;0;0;0;0;0;0
Baruzzi;C;5,5;0;0;0;1;0;0;0;0
Cicognani;A;7;1;0;0;0;0;0;0;0
Domenicali;A;6;0;0;0;0;0;0;0;0
Errani;A;s.v.;0;0;0;0;0;0;0;0
Fuschini;P;6;0;0;0;0;0;0;0;0
Guerrini;D;7;0;0;0;0;0;0;0;0
Lolli;C;6;0;0;0;0;0;0;0;0
Montanari;A;s.v.;0;0;0;0;0;0;0;0
Sartorelli;P;6,5;0;0;0;0;0;0;0;0
Vecchietti;D;6;0;0;0;0;0;0;0;0
Zambrini;D;6;0;0;0;0;0;0;0;0
Beltrami;D;6,5;0;0;0;1;0;0;0;0
Casadei;C;6;0;0;0;0;0;0;0;0
Donattini;C;7;2;0;0;0;0;0;0;0
Fabbroni;C;6;0;0;1;0;0;0;0;0
Galassini;C;5,5;0;0;0;0;0;0;0;0
Lambertini;A;6;0;0;0;0;0;0;0;0
Mazzotti;A;6,5;0;0;0;0;0;0;0;0
Nerozzi;A;5;0;0;0;0;1;0;0;0
Olivucci;P;6;0;0;0;0;0;0;0;0
Patuelli;D;6;0;0;0;0;0;0;0;0
Ravaioli;C;6;0;0;0;0;0;0;0;0
Savini;A;6;0;0;0;0;0;0;0;0
Pasquini;P;s.v.;0;0;0;0;0;0;0;0
Stefanelli;D;6;0;0;0;0;0;0;0;0
Trebbi;D;6,5;0;0;0;0;0;0;0;0
Vaccari;D;7;1;0;0;0;0;0;0;0
Zanottini;D;5,5;0;0;0;0;0;0;0;0
Amadori;C;6;0;0;0;0;0;0;0;0
Bertozzi;C;6,5;0;0;1;0;0;0;0;0
Ceccarelli;C;6;0;0;0;0;0;0;0;0
Dreossi;A;7,5;1;0;1;0;0;0;0;0
Farolfi;A;5,5;0;0;0;0;0;0;0;0
Gurioli;A;6;0;0;0;1;0;0;0;0
Ridolfi;P;6;0;2;0;0;0;0;0;0
Tassani;D;6;0;0;0;0;0;0;0;0
Urbinati;C;6;0;0;0;0;0;0;0;0
Versari;A;6;0;0;0;0;0;0;0;0
"""
CLASSIFICA = """[Foglio: Campionato]
Posto | Squadra | Giocate | Vinte | Pari | Perse | Gol fatti | Gol subiti | Punti
1 | Real Cassapanca | 6 | 4 | 0 | 2 | 9 | 6 | 12
2 | Lontre Pigre | 6 | 3 | 2 | 1 | 8 | 5 | 11
3 | Bradipi Volanti | 6 | 3 | 0 | 3 | 7 | 7 | 9
4 | Dopolavoro Tortello | 6 | 0 | 2 | 4 | 4 | 10 | 2
"""
r, f, v, c = F.regole(REGOLE), F.formazioni(FORMAZIONI), F.voti(VOTI), F.classifica(CLASSIFICA)
ver(f["partite"] == [("Bradipi Volanti", "Real Cassapanca"), ("Lontre Pigre", "Dopolavoro Tortello")] and f["giornata"] == 7, "le partite, con i nomi scritti bene", f["partite"])
b = f["squadre"]["Bradipi Volanti"]
ver(b["di"] == "Gino" and len(b["titolari"]) == 11 and b["titolari"][0] == ("Zuffoli", "P") and b["panchina"] == [("Nocentini", "P"), ("Orsatti", "D"), ("Quarantini", "D"), ("Pizzolato", "C"), ("Quattrini", "A")], "titolari e panchina in ordine", b)
ver(len(v) == VOTI.count("\n") - 1, "un voto per riga", len(v))
ver(v["bolognini"]["voto"] is None and v["ambrosetti"]["voto"] == D("6.5") and v["rambaldi"]["rigori_parati"] == 1 and v["tonelli"]["autogol"] == 1, "voti, s.v. e mezzi voti", v["ambrosetti"])
g = F.giornata(r, f, v)
q = g["squadre"]
# 5 + 6,5 + (Quarantini 5,5) + 7 + 5,5 + 10 + 6 + 4,5 + 6,5 + 6 + 2 = 64,5, e 2 del campo
ver((q["Bradipi Volanti"]["punti"], q["Bradipi Volanti"]["gol"], q["Bradipi Volanti"]["campo"]) == (D("66.5"), 1, 2), "Bradipi: 64,5 e due del campo, un gol", q["Bradipi Volanti"])
# 9 + 6 + 3 + 6,5 + 6 + 7,5 + (Lolli 6) + 5 + 10 + 6, e al posto di Errani nessuno = 65
ver((q["Real Cassapanca"]["punti"], q["Real Cassapanca"]["gol"]) == (65, 0), "Cassapanca: in dieci, 65 e niente gol", q["Real Cassapanca"])
# 6,5 + 6 + 6 + 6 + 6 + 13 + 7 + 5,5 + 6 + 6,5 + 4 = 72,5, e 2
ver((q["Lontre Pigre"]["punti"], q["Lontre Pigre"]["gol"]) == (D("74.5"), 2), "Lontre: 72,5 e due del campo, due gol", q["Lontre Pigre"])
# (Ridolfi 4) + 6 + 6,5 + 10 + 5,5 + 6 + 7,5 + 6 + 11,5 + 5,5 + 5,5 = 74
ver((q["Dopolavoro Tortello"]["punti"], q["Dopolavoro Tortello"]["gol"]) == (74, 2), "Tortello: 74, due gol", q["Dopolavoro Tortello"])
ver(all(isinstance(x["punti"], D) for x in q.values()), "i punti sono Decimal")
ver([(p["gol_casa"], p["gol_fuori"]) for p in g["partite"]] == [(1, 0), (2, 2)], "i risultati", g["partite"])
ver([x["detto"] for x in q["Bradipi Volanti"]["cambi"]] == ["fuori Bolognini (senza voto), dentro Quarantini: Orsatti non ha il voto neanche lui"], "il primo della panchina senza voto si salta, e lo dice", q["Bradipi Volanti"]["cambi"])
ver([x["giocatore"] for x in q["Real Cassapanca"]["senza"]] == ["Errani"] and "Montanari" in q["Real Cassapanca"]["senza"][0]["perche"] and len(q["Real Cassapanca"]["giocano"]) == 10, "finito il ruolo, nessuno entra: il difensore da 7 resta in panchina", q["Real Cassapanca"]["senza"])
ver(any("un autogol" in d and "Tonelli" in d for d in g["dubbi"]) and len(g["dubbi"]) == 1, "l'autogol non e' nelle regole e ha contato: e' l'unico dubbio", g["dubbi"])
nuove = F.aggiorna(c, g["partite"], r)
ver([(x["posto"], x["squadra"], x["giocate"], x["vinte"], x["pari"], x["perse"], x["gol_fatti"], x["gol_subiti"], x["punti"]) for x in nuove]
    == [(1, "Lontre Pigre", 7, 3, 3, 1, 10, 7, 12), (2, "Real Cassapanca", 7, 4, 0, 3, 9, 7, 12), (3, "Bradipi Volanti", 7, 4, 0, 3, 8, 7, 12), (4, "Dopolavoro Tortello", 7, 0, 3, 4, 6, 12, 3)], "tre squadre a 12 punti: decide la differenza reti", nuove)
ver(c["righe"][0]["punti"] == 12 and c["righe"][0]["giocate"] == 6, "la classifica letta non si sporca")

# ---- tutto insieme
TESTI = {CASA + "classifica.xlsx": CLASSIFICA, CASA + "formazioni giornata 7.txt": FORMAZIONI, CASA + "regole.docx": REGOLE, CASA + "voti giornata 7.csv": "\ufeff" + VOTI.replace("\n", "\r\n")}
n = F.nota(TESTI, CHIEDE)
ver(n.startswith("\n\nFANTACALCIO, gia' contato da un programma con le regole scritte nei documenti: usa questi, non rifare i conti."), "la nota comincia come deve", n[:200])
ver("Bradipi Volanti (Gino): 66,5 punti (64,5 +2 del campo), 1 gol" in n and "- Bradipi Volanti - Real Cassapanca: 1-0 (66,5 a 65)" in n and "- Lontre Pigre - Dopolavoro Tortello: 2-2 (74,5 a 74)" in n, "i punti e i risultati", n)
ver("Posto | Squadra | Giocate | Vinte | Pari | Perse | Gol fatti | Gol subiti | Punti\n1 | Lontre Pigre | 7 | 3 | 3 | 1 | 10 | 7 | 12\n2 | Real Cassapanca | 7" in n, "la classifica nuova, riga per riga", n)
scritte, _, altre = n.split("Solite, non dette nei documenti: ")[0], 0, n.split("Solite, non dette nei documenti: ")[1].split("\n")[0]
ver("a chi gioca in casa +2" in scritte and "rigore sbagliato -3" in scritte and "autogol -2" in altre and "gol +3" not in altre, "le regole scritte da una parte, le solite dall'altra", (scritte, altre))
t = F.tabella_nuova(TESTI, CHIEDE)
ver(t == {"dove": CASA + "classifica.xlsx", "foglio": "Campionato", "colonne": c["colonne"], "righe": [[1, "Lontre Pigre", 7, 3, 3, 1, 10, 7, 12], [2, "Real Cassapanca", 7, 4, 0, 3, 9, 7, 12], [3, "Bradipi Volanti", 7, 4, 0, 3, 8, 7, 12], [4, "Dopolavoro Tortello", 7, 0, 3, 4, 6, 12, 3]]}, "la tabella da scrivere nel file", t)
ver(F.nota(TESTI, "chi mi consigli da schierare al fantacalcio?") == "" and F.tabella_nuova(TESTI, "ciao") is None, "se chiede altro tace")
ver(F.nota({k: x for k, x in TESTI.items() if "voti" not in k}, CHIEDE) == "" == F.nota({k: x for k, x in TESTI.items() if "formazioni" not in k}, CHIEDE) == F.nota({}, CHIEDE), "senza voti o senza formazioni tace")
# la classifica c'era gia'
GIA = CLASSIFICA.split("\n", 2)[0] + "\n" + "\n".join(" | ".join(map(str, x)) for x in [t["colonne"], *t["righe"]])
n = F.nota({**TESTI, CASA + "classifica.xlsx": GIA}, CHIEDE)
ver("la giornata 7 c'e' gia', non aggiungerla un'altra volta. E' in ordine" in n and "| 8 |" not in n.split("La classifica in")[1].split("\nDubbi")[0].replace("| 8 | 7 | 12", "") and F.tabella_nuova({**TESTI, CASA + "classifica.xlsx": GIA}, CHIEDE) is None, "gia' alla settima: non la aggiunge due volte", n)
righe = GIA.split("\n")
STORTA = "\n".join([*righe[:2], "1 | " + righe[4].split(" | ", 1)[1], "2 | " + righe[3].split(" | ", 1)[1], "3 | " + righe[2].split(" | ", 1)[1], righe[5]])
n, t2 = F.nota({**TESTI, CASA + "classifica.xlsx": STORTA}, CHIEDE), F.tabella_nuova({**TESTI, CASA + "classifica.xlsx": STORTA}, CHIEDE)
ver("L'ordine pero' non e' giusto" in n and t2["righe"] == t["righe"], "i numeri ci sono gia', l'ordine no: cambia solo quello", t2)
META = CLASSIFICA.replace("Real Cassapanca | 6", "Real Cassapanca | 7")
n = F.nota({**TESTI, CASA + "classifica.xlsx": META}, CHIEDE)
ver("aggiornata a meta'" in n and "Classifica nuova" not in n and F.tabella_nuova({**TESTI, CASA + "classifica.xlsx": META}, CHIEDE) is None, "aggiornata a meta': si ferma e lo dice", n)
n = F.nota({**TESTI, CASA + "classifica.xlsx": CLASSIFICA.replace("| 6 | 4 | 0 | 2", "| 5 | 3 | 0 | 2")}, CHIEDE)
ver("prima della giornata 7 le giocate dovrebbero essere 6" in n, "manca una giornata nella classifica: lo dice", n)
n = F.nota({**TESTI, CASA + "classifica.xlsx": "[Foglio: Campionato]\nSquadra | G | V | N | P | GF | GS | Pt | Forma\nR. Cassapanca | 6 | 4 | 0 | 2 | 9 | 6 | 12 | VVP\nLontre | 6 | 3 | 2 | 1 | 8 | 5 | 11 | N\nBradipi | 6 | 3 | 0 | 3 | 7 | 7 | 9 | P\nTortello | 6 | 0 | 2 | 4 | 4 | 10 | 2 | P"}, CHIEDE)
ver("Squadra | G | V | N | P | GF | GS | Pt | Forma\nLontre | 7 | 3 | 3 | 1 | 10 | 7 | 12 | N\nR. Cassapanca | 7 | 4 | 0 | 3 | 9 | 7 | 12 | VVP\n" in n and "«Forma» della classifica le ho lasciate" in n, "nomi abbreviati e colonne con le sigle", n[-900:])
# senza regolamento, senza classifica, la regola detta a voce, la giornata sbagliata
n = F.nota({k: x for k, x in TESTI.items() if "regole" not in k}, CHIEDE)
ver("un regolamento non l'ho trovato" in n and "Bradipi Volanti (Gino): 64,5 punti, 0 gol" in n and "Regole scritte" not in n, "senza regolamento: le solite, niente campo, e lo dice", n)
ver("Risultati" in (n := F.nota({k: x for k, x in TESTI.items() if "classifica" not in k}, CHIEDE)) and "Classifica nuova" not in n, "senza la classifica da' punti e risultati")
n = F.nota(TESTI, CHIEDE + " ah da quest'anno chi gioca in casa ha quattro punti in più")
ver("68,5 punti (64,5 +4 del campo)" in n and "nel regolamento c'e' scritto +2" in n, "la regola che dice lui vale piu' del file, e si dice", n)
n = F.nota(TESTI, CHIEDE + " che l'altra volta i Bradipi in casa avevano due punti in meno")
ver("66,5 punti (64,5 +2 del campo)" in n and "l'utente dice" not in n, "«in casa avevano due punti in meno» non e' una regola", n[-600:])
n = F.nota(TESTI, CHIEDE + " da noi si fanno al massimo cinque cambi")
ver("sembra dire 5 cambi: ho usato quello del regolamento (3)" in n, "un'altra regola detta a voce: si chiede", n[-600:])
n = F.nota(TESTI, CHIEDE.replace("sette", "otto"))
ver("la giornata chiesta e' la 8, ma le formazioni che trovo sono della 7" in n, "chiede l'ottava e i file sono della settima", n)
VECCHI = {CASA + "voti giornata 6.csv": VOTI.replace("Dalpozzo;C;7;1", "Dalpozzo;C;4;0"), **TESTI}
ver("Bradipi Volanti (Gino): 66,5 punti" in F.nota(VECCHI, CHIEDE), "di due file di voti prende quello della giornata")
UNICO = "[Foglio: Voti]\n" + VOTI.replace(";", " | ") + CLASSIFICA
ver(F.nota({"lega.xlsx": UNICO, "formazioni 7.txt": FORMAZIONI, "regolamento.docx": REGOLE}, CHIEDE).count("1-0 (66,5 a 65)") == 1, "voti e classifica in un Excel solo")
pezzi = FORMAZIONI.split("\n\n")
SPARSE = {f"formazione {i}.txt": p for i, p in enumerate(pezzi[2:])}
ver("1-0 (66,5 a 65)" in F.nota({**SPARSE, "calendario.txt": "Settima giornata\n" + pezzi[1], "voti giornata 7.csv": VOTI, "regole.txt": REGOLE}, CHIEDE), "una formazione per file, e il calendario a parte", F.nota({**SPARSE, "calendario.txt": "Settima giornata\n" + pezzi[1], "voti giornata 7.csv": VOTI, "regole.txt": REGOLE}, CHIEDE))

SENZA_PARTITE = FORMAZIONI.replace(pezzi[1], "")
for come, calendario in (("a righe", "Giornata 6\nReal Cassapanca - Bradipi Volanti\nDopolavoro Tortello - Lontre Pigre\nGiornata 7\nBradipi Volanti - Real Cassapanca\nLontre Pigre - Dopolavoro Tortello"), ("in tabella", "[Foglio: Calendario]\nGiornata | Casa | Fuori\n6 | Real Cassapanca | Lontre Pigre\n7 | Bradipi Volanti | Real Cassapanca\n7 | Lontre Pigre | Dopolavoro Tortello\n8 | Lontre Pigre | Bradipi Volanti")):
    n = F.nota({**TESTI, CASA + "formazioni giornata 7.txt": SENZA_PARTITE, CASA + "calendario": calendario}, CHIEDE)
    ver("- Bradipi Volanti - Real Cassapanca: 1-0 (66,5 a 65)\n- Lontre Pigre - Dopolavoro Tortello: 2-2 (74,5 a 74)" in n and "Classifica nuova" in n, f"le partite dal calendario {come}, solo di quella giornata", n)
n = F.nota({**TESTI, CASA + "formazioni giornata 7.txt": SENZA_PARTITE}, CHIEDE)
ver("non c'e' scritto chi gioca contro chi" in n and "Classifica nuova" not in n and "Risultati" not in n and "74,5" not in n, "senza le partite da' i punti e non inventa chi sta in casa", n)
n = F.nota({**TESTI, CASA + "formazioni giornata 7.txt": FORMAZIONI.split("DOPOLAVORO TORTELLO (Wanda)")[0]}, CHIEDE)
ver("la formazione di Dopolavoro Tortello non c'e'" in n and "1-0 (66,5 a 65)" in n and "Classifica nuova" not in n, "uno non ha mandato la formazione: la classifica si ferma", n)
n = F.nota({**TESTI, CASA + "formazioni giornata 7.txt": FORMAZIONI.replace("Lontre Pigre - Dopolavoro Tortello\n", "")}, CHIEDE)
ver("la classifica non l'ho aggiornata" in n, "due squadre senza partita: la classifica si ferma", n[-900:])
n = F.nota({**TESTI, CASA + "voti giornata 7.csv": VOTI.replace("Giocatore;", "Nome;").replace("i;", "o;").replace("a;", "u;")}, CHIEDE)
ver("giocatori delle formazioni nei voti non ci sono" in n and n.count("nei voti non c'e'") == 0, "un file di voti che non c'entra: un dubbio solo, non quaranta", n[-900:])

# ---- la seconda giornata, con altre regole e altre forme
REGOLE2 = """Regolamento
Gol: attaccanti 3, centrocampisti 3,5, difensori 4, portiere 5.
Assist 1. Portiere imbattuto +1. Ammonizione -0,5; espulsione -1; gol subito -1.
Non c'è fattore campo.
Primo gol a 64 punti, poi uno ogni 5.
Si possono fare fino a 5 cambi, ruolo per ruolo. Se in panchina non c'è nessuno si prende 4 d'ufficio.
L'ammonito senza voto prende 5,5.
Vittoria 2 punti, pareggio 1, sconfitta 0. A pari punti contano i punti totali."""
FORM2 = "8ª giornata: Gufi Reali vs Talpe Veloci\n\nGufi Reali\n" + "\n".join("P Abbondi,D Bugli,D Corbara,D Dovadola,C Erbacci,C Fusconi,C Gaudenzi,C Lusuardi,A Minardi,A Novellini,A Orioli,P Pierantoni,D Querci".split(",")) \
    + "\n\nTalpe Veloci\n" + "\n".join("P Pezzoli,D Querzola,D Raggini,D Spadolini,C Turcato,C Urbini,C Vespignani,C Zolini,A Altini,A Benelli,A Cortesi".split(",")) + "\nPanchina\nP Dallavalle\nA Emiliani\n"
VOTI2 = """[Foglio: Giornata 8]
LECCO | (vuota) | (vuota)
Cod. | R | Calciatore | V | Gf | Gs | Ass | Amm | Esp
1 | P | ABBONDI | 6.5 | 0 | 0 | 0 | 0 | 0
2 | D | Bugli T. | 6 | 1 | 0 | 0 | 0 | 0
3 | D | Corbara | 6 | 0 | 0 | 0 | 0 | 0
4 | D | Dovadola | - | 0 | 0 | 0 | 1 | 0
5 | C | Erbacci | 6 | 1 | 0 | 0 | 0 | 0
6 | C | Fusconi | 5.5 | 0 | 0 | 0 | 0 | 0
7 | C | Gaudenzi | 6 | 0 | 0 | 0 | 0 | 0
8 | C | Lusuardi | sv | 0 | 0 | 0 | 0 | 0
9 | A | Minardi | 6 | 1 | 0 | 0 | 0 | 0
10 | A | Novellini | 5 | 0 | 0 | 0 | 0 | 0
11 | A | Orioli | 6.5 | 0 | 0 | 0 | 0 | 0
12 | P | Pierantoni | 6 | 0 | 0 | 0 | 0 | 0
13 | D | Querci | 7 | 0 | 0 | 0 | 0 | 0
VARESE | (vuota) | (vuota)
Cod. | R | Calciatore | V | Gf | Gs | Ass | Amm | Esp
21 | P | Pezzoli | 5.5 | 0 | 3 | 0 | 0 | 0
22 | D | Querzola | 6 | 0 | 0 | 0 | 0 | 0
23 | D | Raggini | 6 | 0 | 0 | 0 | 0 | 0
24 | D | Spadolini | 5.5 | 0 | 0 | 0 | 0 | 0
25 | C | Turcato | 6.5 | 0 | 0 | 0 | 0 | 0
26 | C | Urbini | 6 | 0 | 0 | 0 | 0 | 0
27 | C | Vespignani | 7 | 0 | 0 | 2 | 0 | 0
28 | C | Zolini | 6 | 0 | 0 | 0 | 0 | 0
29 | A | Altini | 5.5 | 0 | 0 | 0 | 0 | 0
30 | A | Benelli | 6 | 0 | 0 | 0 | 0 | 1
31 | A | Cortesi | 6 | 0 | 0 | 0 | 0 | 0
"""
CLASS2 = "Pos;Squadra;Mister;G;V;N;P;GF;GS;DR;Pt;Pt. Totali\n1°;Talpe Veloci;Ada;7;5;2;0;12;5;+7;12;520\n2°;Gufi Reali;Ivo;7;4;2;1;9;6;+3;10;500"
DUE = {"reg.txt": REGOLE2, "form.txt": FORM2, "v.xlsx": VOTI2, "cl.csv": CLASS2}
CHIEDE2 = "Ottava giornata del fantacalcio: mi calcoli i punti, i risultati e la classifica?"
tutto = F._tutto(DUE, CHIEDE2)
q = tutto["giornata"]["squadre"]
# 7,5 + 10 + 6 + 5,5 (ammonito s.v.) + 9,5 + 5,5 + 6 + 4 (d'ufficio) + 9 + 5 + 6,5 = 74,5: 64, 69, 74
ver((q["Gufi Reali"]["punti"], q["Gufi Reali"]["gol"], q["Gufi Reali"]["cambi"]) == (D("74.5"), 3, []), "Gufi: gol per ruolo, imbattuto, ammonito s.v. e voto d'ufficio", q["Gufi Reali"])
# 2,5 + 6 + 6 + 5,5 + 6,5 + 6 + 9 + 6 + 5,5 + 5 + 6 = 64
ver((q["Talpe Veloci"]["punti"], q["Talpe Veloci"]["gol"]) == (64, 1), "Talpe: 64 giusti, un gol", q["Talpe Veloci"])
t = F.tabella_nuova(DUE, CHIEDE2)
ver(t["righe"] == [["1°", "Talpe Veloci", "Ada", 8, 5, 2, 1, 13, 8, 5, 12, 584], ["2°", "Gufi Reali", "Ivo", 8, 5, 2, 1, 12, 7, 5, 12, 574.5]] and t["foglio"] == "", "due punti a vittoria, e a pari punti contano i punti totali", t)
ver(f["squadre"] and F.formazioni(FORM2)["squadre"]["Gufi Reali"]["panchina"] == [("Pierantoni", "P"), ("Querci", "D")], "un elenco solo in ordine: dal dodicesimo in poi e' panchina")
ver(tutto["dubbi"] == [], "qui non c'e' nessun dubbio", tutto["dubbi"])

# ---- cambi, soglie e casi piccoli
RUOLI = "P D D D D C C C C A A".split()


def squadra(voti_, panchina=(), regola="", casa=True):
    """Undici inventati coi voti dati (None = s.v.), contro nessuno."""
    nomi = [f"Tizio{chr(97 + i) * 3}" for i in range(11)]
    righe = ["Giocatore;Ruolo;Voto;Gf;Gs;Ass;Amm;Esp"] + [f"{a};{b};{'sv' if x is None else x};0;0;0;0;0" for a, b, x in [*zip(nomi, RUOLI, voti_), *panchina]]
    return F.giornata(F.regole(regola), {"partite": [], "squadre": {"Prova": {"di": "", "titolari": list(zip(nomi, RUOLI)), "panchina": [(a, b) for a, b, _ in panchina]}}}, F.voti("\n".join(righe)))


QUATTRO = [6, None, None, None, None, 6, 6, 6, 6, 6, 6]
DIFESA = [("Pancauno", "D", 7), ("Pancadue", "D", 6), ("Pancatre", "D", 5), ("Pancaquattro", "D", 8)]
x = squadra(QUATTRO, DIFESA)
ver(x["squadre"]["Prova"]["punti"] == 42 + 18 and len(x["squadre"]["Prova"]["cambi"]) == 3 and "finiti i cambi (3)" in x["squadre"]["Prova"]["senza"][0]["perche"] and any("non dice quanti cambi" in d for d in squadra(QUATTRO, DIFESA, "Gol 3 punti.")["dubbi"]), "quattro s.v. e tre cambi: il quarto resta fuori", x)
ver(squadra(QUATTRO, DIFESA, "Cambi illimitati.")["squadre"]["Prova"]["punti"] == 42 + 26, "senza limite entrano tutti e quattro")
ver(squadra(QUATTRO, DIFESA, "Al massimo 1 cambio.")["squadre"]["Prova"]["punti"] == 42 + 7, "un cambio solo")
x = squadra([None] + [6] * 10, [("Attacca", "A", 8)], "Entra il primo della panchina, di qualsiasi ruolo.")
ver(x["squadre"]["Prova"]["punti"] == 60, "un attaccante non va in porta neanche con «qualsiasi ruolo»", x)
ver(squadra([6, None] + [6] * 9, [("Attacca", "A", 8)], "Entra il primo della panchina, di qualsiasi ruolo.")["squadre"]["Prova"]["punti"] == 68 and squadra([6, None] + [6] * 9, [("Attacca", "A", 8)])["squadre"]["Prova"]["punti"] == 60, "con «qualsiasi ruolo» entra chiunque, se no solo il suo")
ver(any("dice «sopra»" in d for d in squadra([6] * 11, regola="Si segna solo sopra i 66 punti, poi un gol ogni 6 punti.")["dubbi"]), "66 giusti e «sopra i 66»: e' un dubbio")
ver(any("ogni quanti punti" in d for d in squadra([7] * 11, regola="Il primo gol si fa a 66 punti.")["dubbi"]), "il passo non e' scritto e conta: lo dice")
# nomi che non tornano
v = F.voti("Nome;Squadra;R;Voto\nFerrettini;Lecco;D;6\nFerrettini;Varese;A;7\nMartinelli Ugo;Lecco;C;5\nMartinelli Pio;Varese;C;8\nLanfranconi;Lecco;C;6\nZauli;Lecco;A;6")
ind = F._indice(v)
x, d = F._trova("Ferrettini", "A", v, ind)
ver(x["voto"] == 7 and "ci sono 2 «Ferrettini»" in d, "due con lo stesso cognome: quello del ruolo giusto, e lo dice", (x, d))
x, d = F._trova("Martinelli", "C", v, ind)
ver(x is None and "non so qual e' il suo" in d, "due con lo stesso cognome e lo stesso ruolo: non sceglie", (x, d))
ver(F._trova("Martinelli P.", "C", v, ind)[0]["voto"] == 8 and F._trova("ferrettini (Lecco)", "", v, ind)[0]["voto"] == 6, "l'iniziale o la squadra bastano")
x, d = F._trova("Lanfranconni", "C", v, ind)
ver(x is None and "forse e' «Lanfranconi»" in d, "un nome scritto male non si indovina: si chiede", d)
ver("nei voti e' attaccante, nella formazione difensore" in F._trova("Zauli", "D", v, ind)[1], "il ruolo non torna: lo dice")

# quello che nei voti non torna
uno = lambda riga, testa="Nome;R;Voto;Gf;Gs;Ass;Amm;Esp", regola=REGOLE: F.giornata(F.regole(regola), {"partite": [], "squadre": {"Prova": {"di": "", "titolari": [("Zauli", "A")], "panchina": []}}}, F.voti(testa + "\nAltri;D;6;0;0;0;0;0\n" + riga))
x = uno("Zauli;A;s.v.;0;0;0;1;0")
ver(x["squadre"]["Prova"]["punti"] == 0 and any("ammonito ma senza voto" in d for d in x["dubbi"]), "ammonito senza voto e il regolamento non ne parla: dubbio", x["dubbi"])
x = uno("Zauli;A;6;1;0;0;0;0;10", "Nome;R;Voto;Gf;Gs;Ass;Amm;Esp;Fm")
ver(x["squadre"]["Prova"]["punti"] == 9 and any("il fantavoto e' 10, con le regole scritte viene 9" in d for d in x["dubbi"]), "il fantavoto del file non torna con le regole: lo dice", x["dubbi"])
x = uno("Zauli;A;6;0;0;0;0;0;1", "Nome;R;Voto;Gf;Gs;Ass;Amm;Esp;Rf")
ver(x["squadre"]["Prova"]["punti"] == 9, "i rigori segnati in una colonna loro", x)
ver(any("la colonna per un assist, un'ammonizione" in d for d in uno("Zauli;A;6", "Nome;R;Voto;Gf;Gs")["dubbi"]), "manca la colonna degli assist: lo dice", uno("Zauli;A;6", "Nome;R;Voto;Gf;Gs")["dubbi"])
ver(any("leggo 1 titolari invece di 11" in d for d in x["dubbi"]), "una formazione corta: lo dice")
# i ruoli presi dai voti, quando la formazione e' un elenco di nomi
x = F.formazioni("Bradipi: Zuffoli, Ambrosetti, Bolognini, Carlessi, Tiraboschi, Dalpozzo, Ercolessi, Finotti, Gavazzi, Iacopelli, Lanzoni. Panchina: Nocentini, Pizzolato, Orsatti, Quarantini")
x = F.giornata(F.regole(REGOLE), x, F.voti(VOTI))["squadre"]["Bradipi"]
ver(x["punti"] == D("64.5") and x["cambi"][0]["dentro"] == "Quarantini", "un elenco di soli nomi: i ruoli li prende dai voti", x)

# ---- altre forme
v = F.voti("nome,voto,r,gf,amm\nZuffoli,6,5,P,0,1\nCarlessi,6,D,0,0\n\"Dalpozzo\",\"5,5\",C,1,x\nFinotti,-,C,,")
ver((v["zuffoli"]["voto"], v["zuffoli"]["ammonizioni"], v["dalpozzo"]["voto"], v["dalpozzo"]["ammonizioni"], v["finotti"]["voto"], v["carlessi"]["voto"]) == (D("6.5"), 1, D("5.5"), 1, None, 6), "voti con le virgole, anche nei mezzi voti", v["zuffoli"])
v = F.voti("Assist | Rs | Calciatore | Au | Voto | Gs | Rp | Gf\n1 | 0 | D’Alberti | 1 | s.v. | 0 | 0 | 2")
ver(v["dalberti"]["voto"] is None and (v["dalberti"]["assist"], v["dalberti"]["autogol"], v["dalberti"]["gol"]) == (1, 1, 2), "colonne in un altro ordine, con le sigle", v)
v = F.voti("Calciatore;Fm\nZuffoli;5,5\nCarlessi;sv\n")
ver(v["zuffoli"]["voto"] == D("5.5") and v["zuffoli"]["gia_fatto"] and F.voti("Calciatore;V;Fm;Gf\nZuffoli;6;9,5;1")["zuffoli"]["voto"] == 6, "il fantavoto gia' fatto si usa solo se non c'e' il voto", v)
ver(F.voti("Nome;Voto\nZuffoli;6*\nCarlessi;6")["zuffoli"]["strano"] and F.voti("Ciao, come va?\nBene, grazie") == {}, "«6*» e' strano, una lettera non ha voti")
x = F.formazioni("Giornata 3: Gino - Pina\nBradipi (Gino): Zuffoli, Ambrosetti, Bolognini, Carlessi, Dalpozzo, Ercolessi, Finotti, Gavazzi, Iacopelli, Lanzoni, Mambelli. Panchina: Nocentini, Orsatti\nCassapanca (Pina): P: Rambaldi; D: Sgarzi, Tonelli, Ugolini; C: Valbonesi, Zagnoli, Albertazzi, Baruzzi; A: Cicognani, Domenicali ed Errani. Panchina: P: Fuschini; D: Guerrini")
ver(x["partite"] == [("Bradipi", "Cassapanca")] and len(x["squadre"]["Bradipi"]["titolari"]) == 11 and x["squadre"]["Bradipi"]["panchina"] == [("Nocentini", ""), ("Orsatti", "")] and x["squadre"]["Cassapanca"]["titolari"][-1] == ("Errani", "A") and x["squadre"]["Cassapanca"]["panchina"] == [("Fuschini", "P"), ("Guerrini", "D")], "tutto su una riga, e la partita coi nomi di chi gioca", x)
x = F.formazioni("**Bradipi** (4-4-2)\nAllenatore: Gino\n\nPortiere\nZuffoli\n\nDifensori\nAmbrosetti\nBolognini\nCarlessi\nTiraboschi\n\nCentrocampisti\nDalpozzo\nErcolessi\nFinotti\nGavazzi\n\nAttaccanti\nIacopelli\nLanzoni\n\nPanchina\nDifensori\nOrsatti\n\nBuona giornata a tutti!\nBradipi in trasferta contro Lontre\n\nLontre\nPortiere\nSartorelli\nDifensori\nVecchietti\nZambrini\nBeltrami\nPatuelli\nCentrocampisti\nCasadei\nDonattini\nAttaccanti\nLambertini")
ver(x["squadre"]["Bradipi"]["di"] == "Gino" and len(x["squadre"]["Bradipi"]["titolari"]) == 11 and x["squadre"]["Bradipi"]["panchina"] == [("Orsatti", "D")] and x["partite"] == [("Lontre", "Bradipi")], "un nome per riga sotto al ruolo, e «in trasferta contro»", x)
x = F.formazioni("Bradipi - Lontre\n\nBradipi\nPortieri: Zuffoli, Nocentini\nDifensori: Ambrosi, Bolli, Carli, Denti, Elmi\nCentrocampisti: Foschi, Galli, Hubler, Ilari, Lotti\nAttaccanti: Merli, Nanni, Ossi")
ver(x["squadre"]["Bradipi"].get("incerta") and F.giornata(F.regole(""), x, F.voti(VOTI))["squadre"]["Bradipi"]["punti"] is None, "quindici nomi senza panchina: non inventa chi gioca", x["dubbi"])
c = F.classifica("Squadra;G;V;P;S;Punti\nBradipi;4;3;0;1;9\nLontre;4;1;0;3;3")
ver((c["righe"][0]["pari"], c["righe"][0]["perse"]) == (0, 1) and F.classifica("Nome | Cosa\nA | 3\nB | 4") is None and F.classifica(VOTI) is None, "«G V P S»: la P sono i pari", c)
somma = F.classifica("Pos,Squadra,Punti\n1,Bradipi,281.5\n2,Lontre,280")
ver([(x["squadra"], x["totali"]) for x in F.aggiorna(somma, [], None, {"Bradipi": D(60), "Lontre": D("70.5")})] == [("Lontre", D("350.5")), ("Bradipi", D("341.5"))], "una lega a somma di punti")
pari = [{"squadra": s, "punti": D(10), "gol_fatti": D(a), "gol_subiti": D(b), "totali": D(z), "celle": ["", s, 10, a, b, z]} for s, a, b, z in (("Uno", 9, 5, 300), ("Due", 12, 9, 290), ("Tre", 8, 4, 310))]
C3 = {"foglio": "", "colonne": [], "campi": {"posto": 0, "squadra": 1, "punti": 2, "gol_fatti": 3, "gol_subiti": 4, "totali": 5}, "righe": pari}
ver([[x["squadra"] for x in F.aggiorna(C3, [], {"criterio": k})] for k in (["differenza", "gol_fatti"], ["gol_fatti"], ["totali"])] == [["Uno", "Tre", "Due"], ["Due", "Uno", "Tre"], ["Tre", "Uno", "Due"]], "a pari punti, il criterio che dicono le regole")

# ---- testi enormi
t0, lento = time.time(), ("", 0)
for pezzo in ("gol 3 punti, ", "P: ", "a | ", "Zuffoli;6;", "1", " ", "\n", "sei ", "ogni 66 ", "Panchina: ", "(", "- ", "Bradipi - ", "ammonito senza voto ", "P Zuffoli\n", "Giocatore;Voto\n", "Squadra | Punti\nAa | 3\n", "giornata ", "3-1-", "66,72,", "fantacalcio classifica ", "'", "e "):
    grande = (pezzo * (200_000 // len(pezzo)))[:200_000]
    t1 = time.time()
    F.vuole(grande), F.regole(grande), F.formazioni(grande), F.voti(grande), F.classifica(grande)
    lento = max(lento, (pezzo, time.time() - t1), key=lambda x: x[1])
ver(lento[1] < 4, "duecentomila caratteri di qualunque cosa", lento)
t1 = time.time()
F.nota({**TESTI, "altro.txt": "gol 3 punti, P: a - b | " * 9000, "altro2.csv": "a;b;c\n" * 30_000}, CHIEDE)
ver(time.time() - t1 < 4, "e dentro alla nota", time.time() - t1)

# ---- la classifica si scrive solo se l'ha chiesto
for q in ("aggiornami la classifica del fantacalcio con i punti di questa giornata", "fantacalcio: dimmi i punti e poi aggiorna anche la classifica", "fammi i conti del fantacalcio e rimettila in ordine, la classifica", CHIEDE):
    ver(F.da_scrivere(q), f"da scrivere: {q[:60]}")
for q in ("dimmi quanti punti ha fatto ogni squadra del fantacalcio", "mi dici la classifica aggiornata del fantacalcio?", "com'e' la classifica del fantacalcio adesso?", "aggiornami la classifica della gara di torte"):
    ver(not F.da_scrivere(q), f"solo da dire: {q[:60]}")

# ---- la richiesta intera: il regolamento l'AI non l'ha letto, i punti li tira a indovinare e la classifica non la tocca
import openpyxl  # noqa: E402
from casa_finta import DOC, jack, pulita  # noqa: E402

pulita()
(DOC / "fanta").mkdir(parents=True, exist_ok=True)
for nome, testo in TESTI.items():
    nome = nome.rsplit("/", 1)[1]
    if nome.endswith(".docx"):
        import docx
        d = docx.Document()
        for riga in testo.split("\n"):
            d.add_paragraph(riga)
        d.save(DOC / "fanta" / nome)
    elif nome.endswith(".xlsx"):
        w = openpyxl.Workbook()
        g = w.active
        g.title = "Campionato"
        righe = [r.split(" | ") for r in testo.split("\n")[1:] if " | " in r]
        iP = righe[0].index(next(c for c in righe[0] if c.lower().startswith("punti")))
        iV, iN = (righe[0].index(next(c for c in righe[0] if c.lower().startswith(x))) for x in ("vint", "pari"))
        for k, r in enumerate(righe):
            g.append([int(c) if c.isdigit() else c for c in r] if not k or True else r)
            if k:
                g.cell(k + 1, iP + 1).value = f"={chr(65 + iV)}{k + 1}*3+{chr(65 + iN)}{k + 1}"
        w.save(DOC / "fanta" / nome)
    else:
        (DOC / "fanta" / nome).write_text(testo.lstrip("\ufeff"), encoding="utf-8")
senza_regole = [n.rsplit("/", 1)[1] for n in TESTI if not n.endswith(".docx")]
r, volte = jack(CHIEDE + ", è tutto nei documenti nella cartella fanta", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/fanta", "file": senza_regole})], *["Ho fatto i conti e ho aggiornato la classifica: i punti sono quelli della giornata sette."] * 5)
s_ = str(volte)
ver("FANTACALCIO, gia" in s_ and "un regolamento non l" not in s_, "il regolamento l'ha aperto l'app", s_[-3000:-1000])
g = openpyxl.load_workbook(DOC / "fanta" / "classifica.xlsx").active
nuova = F.tabella_nuova(TESTI, CHIEDE)
vere = [[c if not (isinstance(c, str) and c.startswith("=")) else None for c in x] for x in g.iter_rows(min_row=2, max_row=1 + len(nuova["righe"]), values_only=True)]
ver([[v for k, v in enumerate(x) if k != iP] for x in vere] == [[v for k, v in enumerate(x[:len(vere[0])]) if k != iP] for x in nuova["righe"]], "la classifica è quella nuova, in ordine", (vere, nuova["righe"]))
ver(all(str(x[iP].value).startswith("=") for x in g.iter_rows(min_row=2, max_row=1 + len(nuova["righe"]))), "le formule dei punti ci sono ancora")
# ---- il revisore, 2/1/2027: tre regole scritte e non applicate, senza dirlo
uno_con = lambda regola, riga, r="A": F.giornata(F.regole(regola), {"partite": [], "squadre": {"Prova": {"di": "", "titolari": [("Zauli", r)], "panchina": []}}}, F.voti("Nome;R;Voto;Gf;Gs;Ass;Amm;Esp\nAltri;D;6;0;0;0;0;0\n" + riga))  # noqa: E731
for frase, subiti, vuole in (("Ogni due gol subiti il portiere perde un punto.", 2, 5), ("Ogni due gol subiti il portiere perde un punto.", 3, 5), ("Ogni due gol subiti il portiere perde un punto.", 1, 6), ("Ogni due gol subiti il portiere perde un punto.", 4, 4), ("-1 ogni 2 gol subiti", 2, 5), ("Gol subito: -1 ogni due.", 2, 5), ("Gol subiti: -1 (ogni 2 gol).", 3, 5), ("Per ogni coppia di gol subiti -1.", 2, 5), ("Gol 3 punti; ogni due gol subiti dal portiere mezzo punto in meno; assist 1", 2, "5.5"),
                             ("Gol subito -1.", 2, 4), ("Il portiere prende -1 per ogni gol subito.", 2, 4), ("I gol fatti valgono 3, quelli subiti -1.", 2, 4)):
    x = uno_con(frase, f"Zauli;P;6;0;{subiti};0;0;0", "P")
    ver(x["squadre"]["Prova"]["punti"] == D(vuole) and not any("gol subito" in d for d in x["dubbi"]), f"{subiti} subiti: {frase}", (x["squadre"]["Prova"]["punti"], x["dubbi"]))
ver("gol subito (portiere) -1 ogni 2" in F._regole_dette(F.regole("Ogni due gol subiti il portiere perde un punto.")) and "gol subito (portiere) -1." in F._regole_dette(F.regole("Gol subito -1.")), "e si dice", F._regole_dette(F.regole("Ogni due gol subiti il portiere perde un punto.")))
MALUS = "Ammonizione -0,5, espulsione -1."
for frase, vuole, dubbio in ((" Se un giocatore è ammonito e poi espulso conta solo l'espulsione.", 5, False), (" Le due non si sommano.", 5, False), (" L'espulsione annulla l'ammonizione.", 5, False), (" Chi è ammonito e poi espulso prende solo -1.", 5, False), (" Ammonizione ed espulsione si sommano.", "4.5", False), ("", "4.5", True)):
    x = uno_con(MALUS + frase, "Zauli;A;6;0;0;0;1;1")
    ver(x["squadre"]["Prova"]["punti"] == D(vuole) and any("sia l'ammonizione sia l'espulsione" in d for d in x["dubbi"]) == dubbio, f"ammonito e poi espulso:{frase or ' non lo dice, ed è un dubbio'}", (x["squadre"]["Prova"]["punti"], x["dubbi"]))
ver(uno_con(MALUS + " Ammonito e poi espulso: conta solo l'espulsione.", "Zauli;A;6;0;0;0;1;0")["squadre"]["Prova"]["punti"] == D("5.5"), "solo ammonito: l'ammonizione si toglie")
for frase, gol, detta in (("Il gol vale 3 punti, quello della vittoria 4.", 3, "gol della vittoria 4"), ("Il gol vale 3 punti. Quello della vittoria 4.", 3, "gol della vittoria 4"), ("Il gol vale 3 punti, 4 se è della vittoria.", 3, "della vittoria"), ("Il gol vale 3 punti, 4 se decide la partita.", 3, "4 se decide la partita"), ("Il gol-vittoria vale 1 punto, il gol 3 punti.", 3, "gol-vittoria"),
                          ("La vittoria vale 3 punti, quella con più di tre gol 4.", 3, "quella con piu di 3 gol 4"), ("Ogni 2 assist +1.", 3, "ogni 2 assist"), ("Ogni due gol subiti oltre il primo il portiere perde un punto.", 3, "oltre il primo"), ("Il portiere perde un punto dal secondo gol subito in poi.", 3, "in poi"), ("Se il portiere subisce 2 gol perde 1 punto.", 3, "subisce 2 gol"), ("Fattore campo: 2 punti (non vale nelle ultime tre giornate).", 3, "ultime 3 giornate"), ("Portiere imbattuto: +1 (solo se gioca almeno 60 minuti).", 3, "almeno 60 minuti"), ("Il giocatore ammonito e poi espulso prende -1,5.", 3, "prende -1.5")):
    r = F.regole(frase)
    ver((r["gol"], r["vittoria"]) == (gol, 3) and any(detta in x for x in r["non_contate"]), f"non so contarla, e la dico: {frase}", (r["gol"], r["vittoria"], r["non_contate"]))
for frase, campi in (("Vittoria 3 punti, pareggio 1, sconfitta 0.", {"vittoria": 3, "pareggio": 1}), ("Il gol vale 3 punti e quello su rigore 2.", {"gol": 3, "rigore_segnato": 2}), ("Il gol vale 3 punti, quello di un difensore 4.", {"gol": 3, "gol_ruolo": {"D": 4}}), ("Il rigore parato vale 3 punti, quello sbagliato -3.", {"rigore_parato": 3, "rigore_sbagliato": -3}), ("Un gol ogni 6 punti.", {"passo": 6}),
                     ("Cartellino giallo -0,5, cartellino rosso -1.", {"ammonizione": D("-0.5"), "espulsione": -1, "solo_espulsione": None}), ("Si entra solo se il titolare non ha il voto. Massimo 3 cambi.", {"cambi": 3}), ("Si segna solo sopra i 66 punti, poi un gol ogni 6 punti.", {"soglia": 66, "passo": 6})):
    r = F.regole(frase)
    ver({k: r[k] for k in campi} == campi and not r["non_contate"], f"queste si capiscono, e non c'è niente da dire: {frase}", ({k: r[k] for k in campi}, r["non_contate"]))
r = F.regole("Gol subito -1.")
ver(any("-1 ogni 2" in d for d in F._dell_utente(r, "fammi i conti del fantacalcio: da noi ogni due gol subiti si toglie un punto")) and r["gol_subito_ogni"] == 2, "anche se la regola la dice lui", r["gol_subito_ogni"])

# ---- due giornate nello stesso file: conta quella chiesta, e la stessa squadra non diventa «(bis)»
TUTTI = "Aprili P,Berti D,Conti D,Dossi D,Elmi C,Fusi C,Gatti C,Lodi C,Monti A,Nardi A,Orsi A,Pini P,Quaglia D,Ricci C,Sarti A,Tosi P,Ulivi D,Valli D,Zani D,Abate C,Bruni C,Carli C,Denti C,Erba A,Fabbri A,Greco A,Lenzi P,Manni D,Neri C,Olmi A".split(",")
I_VOTI = "Giocatore;Ruolo;Voto;Gol fatti;Gol subiti\n" + "\n".join(f"{x.split()[0]};{x.split()[1]};6;{int(x == 'Monti A')};0" for x in TUTTI)
ALFA = "ALFA (Ugo)\nPortiere: Aprili\nDifensori: Berti, Conti, Dossi\nCentrocampisti: Elmi, Fusi, Gatti, Lodi\nAttaccanti: {}, Nardi, Orsi\nPanchina: P: Pini - D: Quaglia - C: Ricci"
BETA = "BETA (Ida)\nPortiere: Tosi\nDifensori: Ulivi, Valli, Zani\nCentrocampisti: Abate, Bruni, Carli, Denti\nAttaccanti: Erba, Fabbri, Greco\nPanchina: P: Lenzi - D: Manni - C: Neri"
LA_6, LA_7 = f"GIORNATA 6\nBeta - Alfa\n\n{ALFA.format('Sarti')}\n\n{BETA}\n", f"GIORNATA 7\nAlfa - Beta\n\n{ALFA.format('Monti')}\n\n{BETA}\n"
LA_LORO = "[Foglio: Campionato]\nPosto | Squadra | Giocate | Vinte | Pari | Perse | Gol fatti | Gol subiti | Punti\n1 | Beta | 6 | 4 | 0 | 2 | 9 | 6 | 12\n2 | Alfa | 6 | 3 | 2 | 1 | 8 | 5 | 11\n"
CHIEDE_LA = "Mi fai i conti della giornata {} del fantacalcio? Dimmi i punti e i risultati, e aggiorna la classifica"
REG = "Gol +3, assist +1, ammonizione -0,5, espulsione -1, gol subito -1.\nIl primo gol a 66 punti, poi uno ogni 6.\nVittoria 3 punti, pareggio 1.\n"
conto_di = lambda forma, giorno, voti=I_VOTI: F._tutto({"f/regolamento.txt": REG, "f/formazioni.txt": forma, "f/voti.csv": voti, "f/classifica.xlsx": LA_LORO}, CHIEDE_LA.format(giorno) if giorno else CHIEDE_LA.replace("della giornata {} ", ""))  # noqa: E731
CAL = "CALENDARIO\n" + "\n".join(f"Giornata {n}: {'Alfa - Beta' if n % 2 else 'Beta - Alfa'}" for n in range(1, 11)) + "\n\n"
UNA_ALLA_VOLTA = "\n\n".join(f"{q.split(chr(10), 1)[0]}\n\n{g}\n{q.format(a).split(chr(10), 1)[1]}" if g == "GIORNATA 6" else f"{g}\n{q.format(a).split(chr(10), 1)[1]}" for q in (ALFA, BETA) for g, a in (("GIORNATA 6", "Sarti"), ("GIORNATA 7", "Monti")))
for titolo, forma, giorno, numero, punti, in_casa in (("la 6 sopra e la 7 sotto", f"{LA_6}\n{LA_7}", 7, 7, 69, "Alfa"), ("la 7 sopra e la 6 sotto", f"{LA_7}\n{LA_6}", 7, 7, 69, "Alfa"), ("chiesta la 6", f"{LA_6}\n{LA_7}", 6, 6, 66, "Beta"), ("«Formazioni 7ª giornata»", f"{LA_6}\n{LA_7}".replace("GIORNATA 7", "Formazioni 7ª giornata:"), 7, 7, 69, "Alfa"),
                                                      ("il calendario in cima", CAL + LA_7, 7, 7, 69, "Alfa"), ("una riga che nomina la 8", LA_7.replace("\nBETA", "\nRicordatevi che per la giornata 8 si consegna venerdì\n\nBETA"), 7, 7, 69, "Alfa"), ("non ha detto quale: l'ultima", f"{LA_6}\n{LA_7}", 0, 7, 69, "Alfa")):
    t = conto_di(forma, giorno)
    g = t["giornata"]
    ver((t["numero"], sorted(k.lower() for k in g["squadre"]), g["squadre"]["Alfa"]["punti"], g["partite"][0]["casa"]) == (numero, ["alfa", "beta"], punti, in_casa), f"più giornate nello stesso file, {titolo}", (t["numero"], g["squadre"].keys(), g["partite"], t["dubbi"]))
t = conto_di(UNA_ALLA_VOLTA, 7)
ver({k: v["punti"] for k, v in t["giornata"]["squadre"].items()} == {"ALFA": 69, "BETA": 66}, "una squadra alla volta, con la sua 6 e la sua 7", t["giornata"]["squadre"])
for forma, giorno, c_e in ((f"{LA_6}\n{LA_7}", 8, 7), (LA_6, 7, 6)):
    t = conto_di(forma, giorno)
    ver(any(f"la giornata chiesta e' la {giorno}, ma le formazioni che trovo sono della {c_e}" in d for d in t["dubbi"]) and (t["numero"], t["stato"], t["righe"]) == (c_e, "ferma", None), f"la {giorno} non c'è: lo dice, non chiama {giorno} quella che ha contato e non tocca la classifica", (t["numero"], t["stato"], t["dubbi"]))
t = conto_di(LA_6, 7, "GIORNATA 7\n" + I_VOTI)
ver(t["stato"] == "ferma" and not t["righe"] and any("non sono della stessa giornata" in d for d in t["dubbi"]), "formazioni della 6 coi voti della 7: la classifica non si tocca", (t["stato"], t["dubbi"]))
t = conto_di(f"{LA_6}\n{LA_7}", 7, "GIORNATA 6\n" + I_VOTI.replace("Monti;A;6;1", "Monti;A;5;0") + "\n\nGIORNATA 7\n" + I_VOTI)
ver(t["numero"] == 7 and t["giornata"]["squadre"]["Alfa"]["punti"] == 69, "anche i voti di due giornate nello stesso file", (t["numero"], t["giornata"]["squadre"]["Alfa"]["punti"], t["dubbi"]))
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('fammi i conti della lega, formazioni e voti sono nella cartella fanta', 1), ('quanti punti ha fatto la mia squadra al fantacalcio?', 1), ('chi schiero al fantacalcio?', 0), ('fammi i conti della lega antifumo', 0), ('chi ha vinto ieri Inter Milan?', 0)):
    ver(bool(F.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
