"""«Paola Sarti» e «Sarti Paola» nello stesso foglio (app/nome_al_rovescio.py): 2/1/2027. Nomi inventati."""
import time

from casa_finta import fine, ver

from app import nome_al_rovescio as N

RATE = "[Foglio: Rate]\nAllievo | Chi paga | Importo | Note\nMarta Conti | Paola Sarti | 140 | (vuota)\nNora Ferri | Dario Ferri | 135 | (vuota)\nElio Conti | Sarti Paola | 120 | (vuota)\nBruno Fonti | Olga Fonti | 120 | (vuota)"
ver(N.coppie(RATE) == [("Paola Sarti", "Sarti Paola")], "la stessa in due modi", N.coppie(RATE))
s = {}
n = N.nota(s, {"Documenti/rate.xlsx": RATE})
ver("«Paola Sarti» e «Sarti Paola» (rate.xlsx)" in n and "una sola" in n, "lo dice prima che conti", n)
ver(N.nota(s, {"Documenti/rate.xlsx": RATE}) == "", "una volta basta")
ver(N.nota({}, {"Documenti/rate.docx": RATE}) == "", "solo nei fogli")
for che, a, b in (("due vie", "Via Roma", "Roma Via"), ("un nome solo", "Paola Paola", "Paola Paola"), ("due persone", "Paola Sarti", "Paolo Sarti"), ("padre e figlia", "Ugo Sarti", "Paola Sarti"), ("giorni", "Marzo Aprile", "Aprile Marzo"), ("due codici", "A12 B3", "B3 A12"), ("tutto minuscolo", "pane olio", "olio pane")):
    t = RATE.replace("Paola Sarti", a).replace("Sarti Paola", b)
    ver(N.coppie(t) == [], f"zitto: {che}", N.coppie(t))
ver(N.coppie(RATE.replace("Elio Conti | Sarti Paola", "Sarti Paola | Ugo Conti")) == [], "in due colonne diverse: può essere l'allieva")
ver(N.coppie(RATE.replace("Paola Sarti", "Maria Pia De Santis").replace("Sarti Paola", "De Santis Maria Pia")) in ([], [("Maria Pia De Santis", "De Santis Maria Pia")]), "quattro parole")
t0 = time.time()
for storto in (None, 4, "", "a | b\n" * 50000, "[Foglio: x]\nA | B\n" + "Paola Sarti | Sarti Paola\n" * 2900, "A" * 400000):
    N.nota({}, {"x.xlsx": storto})
ver(time.time() - t0 < 4, "svelto", round(time.time() - t0, 2))
fine()
