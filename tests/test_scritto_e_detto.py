"""I numeri della risposta sono quelli scritti nel foglio (app/scritto_e_detto.py)."""
import openpyxl

from casa_finta import DOC, fine, jack, pulita, ver
from app import scritto_e_detto as S

FATTO = {"quanti": 2, "testo": ""}


def con(*righe, che="compila", **a):
    s = {}
    S.segna(s, "foglio", {"che": che, "righe": list(righe), **a}, FATTO)
    return s


MEDIE = ({"Alunno": "Conti Ivan", "Media": 5.6}, {"Alunno": "Ferri Lea", "Media": "8,46"}, {"Alunno": "Greco Anna", "Media": 6.93})
TAB = "| Alunno | Media | Note |\n|---|---|---|\n| Conti Ivan | {} | 5, 6 |\n| **Ferri Lea** | {} | |\n| Greco Anna | 6,93 | |"
ver([x[0] for x in S.diversi(con(*MEDIE), TAB.format("5,50", "8,46"))] == ["Conti Ivan"], "in tabella un numero diverso", S.diversi(con(*MEDIE), TAB.format("5,50", "8,46")))
ver(not S.diversi(con(*MEDIE), TAB.format("**5,60**", "8,5")), "«5,60» e «8,5»: sono gli stessi, uno arrotondato")
ver(len(S.diversi(con(*MEDIE), "- **Conti Ivan**: 5,50\n- Ferri Lea: 8,46\n- Greco Anna → 6,39")) == 2, "anche in un elenco")
ver(not S.diversi(con(*MEDIE), "| Alunno | Voti |\n|---|---|\n| Conti Ivan | 5 |\n\n- Conti Ivan: 5 voti, due scritti\nConti Ivan: assente 11 volte"), "un'altra colonna, o una frase: sono altre cose")
ver(not S.diversi({}, TAB.format("5,50", "1")) and not S.diversi(con(*MEDIE), None), "se non ha scritto niente, niente")
s = con(*MEDIE)
ver("5,6" in S.manca(s, TAB.format("5,50", "8,46")) and not S.manca(s, TAB.format("5,50", "8,46")), "lo dice una volta sola")
s = con(*MEDIE)
S.segna(s, "foglio", {"che": "scrivi", "quale": "Conti Ivan", "colonna": "Media", "valore": "5,72"}, FATTO)
ver(S.diversi(s, TAB.format("5,60", "8,46")) and not S.diversi(s, TAB.format("5,72", "8,46")), "conta l'ultimo che ha scritto")
S.segna(s, "annulla", {}, FATTO)
ver(not S.diversi(s, TAB.format("1", "2")), "dopo «annulla» non si sa piu'")
s = {}
S.segna(s, "foglio", {"che": "colonna", "nome_colonna": "Ore", "valori": ["3", "4"]}, {"quanti": 2, "testo": "Aggiunta la colonna, riletta:\n       - riga 4: Giorno: lunedì 1 | Entrata: 09:00 | Ore: 3\n       - riga 5: Giorno: martedì 2 | Entrata: 09:00 | Ore: 4"})
ver(S.diversi(s, "| Giorno | Ore |\n|---|---|\n| lunedì 1 | 3 |\n| martedì 2 | 4,5 |") == [("martedì 2", "ore", "4,5", 4.0)], "e una colonna nuova, coi numeri riletti", (s, S.diversi(s, "| Giorno | Ore |\n|---|---|\n| lunedì 1 | 3 |\n| martedì 2 | 4,5 |")))
ver(not S.diversi(con({"Voce": "Affitto", "Importo": "1.250,00 €"}), "| Voce | Importo |\n|---|---|\n| Affitto | 1.250 € |"), "«1.250,00 €» e «1.250 €»")
ver(not S.diversi(con({"Voce": "Affitto", "Importo": "=C2*2"}), "| Voce | Importo |\n|---|---|\n| Affitto | 10 |"), "una formula: quanto fa non si sa")
S.segna(s2 := {}, "foglio", {"che": "compila", "righe": list(MEDIE)}, {"quanti": 0})
ver(not s2, "se non ha scritto niente non si segna")

for a, si in (({"che": "colonna", "valori": [3, "3,5", None]}, True), ({"che": "colonna", "valori": "=(D2-C2)*30"}, False), ({"che": "scrivi", "valore": "=SOMMA(B4:B13)"}, True), ({"che": "scrivi", "valore": "103,30"}, False),
              ({"che": "compila", "righe": [{"Alunno": "Ivo", "Media": 5}, {"Alunno": "Lea", "Media": 6}]}, True), ({"che": "aggiungi", "righe": [{"Barca": "TOTALE", "Da pagare": "=SOMMA(F2:F5)"}]}, True), ({"che": "guarda"}, False), ({}, False)):
    ver(S.alla_cieca(a) == si, f"alla cieca: {a}")

ver(not S.alla_cieca({"che": "aggiungi", "righe": [{"Barca": "TOTALE", "Da pagare": "=SOMMA(F2:F5)"}]}, {("a.xlsx", "da pagare")}), "il totale di una colonna appena fatta da Jack no")

# intero
pulita()
b = openpyxl.Workbook()
for r in (["Alunno", "Uno", "Due", "Tre", "Media"], ["Conti Ivan", 5, 6, 6], ["Ferri Lea", 8, 9, 8]):
    b.active.append(r)
b.save(DOC / "voti 2C.xlsx")
SUO = {"file": ["Documenti/voti 2C.xlsx"]}
r, volte = jack("Nel file voti 2C, nei Documenti, mi riempi la colonna Media, con due cifre dopo la virgola?", [("pc_file_leggi", {"azione": "leggi", **SUO})],
                [("pc_foglio", {**SUO, "che": "compila", "righe": [{"Alunno": "Conti Ivan", "Media": "5,67"}, {"Alunno": "Ferri Lea", "Media": "8,33"}]})],
                "Ho riempito la colonna Media.\n\n| Alunno | Media |\n|---|---|\n| Conti Ivan | 5,50 |\n| Ferri Lea | 8,33 |", "Ho riempito la colonna Media.\n\n| Alunno | Media |\n|---|---|\n| Conti Ivan | 5,67 |\n| Ferri Lea | 8,33 |")
ver("5,67" in r["reply"] and "5,50" not in r["reply"], "la risposta esce coi numeri del foglio", r)
ver(any("nel foglio c'e' 5,67" in str(m.get("content")) for v in volte for m in v), "e all'AI e' stato detto quale")
# un conto che il foglio rifa' da solo: 62, e la risposta sommava a mente 24 + 42 (1/1/2027)
st = {"documenti_letti": {"l.xlsx": "[Foglio: Offerte]\nOfferta | Comprende | Prezzo\nCasa nuova | Chiave blindata + telecomando | 60\nScarpe | Mezze suole + tacchi | 24"}}
S.segna(st, "foglio", {"che": "scrivi", "quale": "40", "colonna": "Prezzo", "valore": "42"}, {"quanti": 1, "testo": "PC1: Cambiata 1 riga\nSi sono aggiornati da soli i conti: Offerte!C4 («Chiave blindata + telecomando») da 60,00 € a 62,00 €; Offerte!C2 («Mezze suole + tacchi») da 24,00 € a 24,50 €.\nIl resto"})
ver({n: next(iter(v.values()))[0] for n, v in st["rifatti_dal_foglio"].items()} == {"chiave blindata + telecomando": 62.0, "casa nuova": 62.0, "mezze suole + tacchi": 24.5, "scarpe": 24.5}, "i conti rifatti dal foglio, col nome della riga", st.get("rifatti_dal_foglio"))
ver([x[3] for x in S.diversi(st, "- **Casa nuova**: 66,00 € (chiave blindata 24 € + telecomando 42 €)\n- Scarpe: 24,50 €")] == [62.0], "66 non e' 62", S.diversi(st, "- **Casa nuova**: 66,00 € (chiave blindata 24 € + telecomando 42 €)"))
ver(not S.diversi(st, "- Casa nuova: 62 € (era 60 €)\n- Scarpe: 24,50 €\n- Casa nuova e scarpe insieme: 86,50 €"), "giusti")

fine()
