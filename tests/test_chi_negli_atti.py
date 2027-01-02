"""Chi nasce, chi muore e chi si sposa negli atti vecchi (app/chi_negli_atti.py)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import chi_negli_atti as C, date_degli_atti as D  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("ok " if ok else "NO ", nome, "" if ok else f"-> {str(extra)[:900]}")


CASA = "nella casa comunale di Fontanella. "
ATTI = {
    "atto 01": f"ATTO DI MORTE\nL'anno millenovecentocinquantuno, addì sei di gennaio, {CASA}È comparso Giovanni Battista Verdolini, di anni cinquantatré, falegname, il quale ha dichiarato che ieri, alle ore quattro del pomeriggio, è morta Caterina Verdolini, sua zia, di anni settantasette, nubile, casalinga, figlia del fu Giovanni Battista Verdolini e della fu Maria Orsola Prati.",
    "atto 02": f"ATTO DI NASCITA\nL'anno milleottocentosettantuno, addì tre di marzo, {CASA}È comparso Giovanni Battista Verdolini, di anni trenta, mugnaio, il quale mi ha presentato una bambina nata ieri l'altro, alle ore undici di sera, da lui e da Maria Orsola Prati sua moglie, e ha dichiarato di darle il nome di Caterina.",
    "atto 03": f"ATTO DI MATRIMONIO\nL'anno milleottocentonovantacinque, addì nove di febbraio, {CASA}Si sono uniti oggi in matrimonio Pietro Verdolini, di anni ventisei, mugnaio, figlio di Giovanni Battista Verdolini e di Maria Orsola Prati, e Rosa Ulivi, di anni venti, tessitrice, nata a Montalto il dodici di marzo milleottocentosettantaquattro, figlia di Angelo Ulivi e di Assunta Gialli.",
    "atto 05": f"ATTO DI MORTE\nL'anno millenovecentonove, addì quattro di novembre, {CASA}È comparso Pietro Verdolini, di anni quarantuno, mugnaio, il quale ha dichiarato che ieri, alle ore nove di sera, è morto Giovanni Battista Verdolini, suo padre, di anni sessantotto, marito di Maria Orsola Prati, figlio del fu Domenico Verdolini e della fu Lucia Ferretti.",
    "atto 06": f"ATTO DI NASCITA\nL'anno milleottocentosessantotto, addì ventidue di aprile, {CASA}È comparso Giovanni Battista Verdolini, di anni ventisette, mugnaio, il quale mi ha presentato un bambino nato ieri, alle ore cinque del mattino, da lui e da Maria Orsola Prati sua moglie, e ha dichiarato di dargli il nome di Pietro.",
    "atto 07": f"ATTO DI MORTE\nL'anno millenovecentotrentotto, addì trenta di settembre, {CASA}È comparso Ugo Verdolini, di anni quarantuno, falegname, il quale ha dichiarato che questa mattina, alle ore due, è morta Rosa Ulivi, sua madre, di anni sessantasei, nata a Montalto il dodici di marzo milleottocentosettantadue, vedova di Pietro Verdolini, figlia del fu Angelo Ulivi e della fu Assunta Gialli.",
    "atto 08": f"ATTO DI MATRIMONIO\nL'anno milleottocentosessantasei, addì dodici di maggio, {CASA}Si sono uniti oggi in matrimonio Giovanni Battista Verdolini, di anni venticinque, mugnaio, nato il quattordici di febbraio milleottocentoquarantuno, figlio di Domenico Verdolini e di Lucia Ferretti, e Maria Orsola Prati, di anni ventitré, figlia di Antonio Prati e di Teresa Mori.",
    "atto 09": f"ATTO DI MORTE\nL'anno milleottocentosettantuno, addì dieci di agosto, {CASA}È comparso Giovanni Battista Verdolini, di anni trenta, mugnaio, il quale ha dichiarato che questa mattina, alle ore tre, è morta Caterina Verdolini, sua figlia, di mesi cinque, nata da lui e da Maria Orsola Prati sua moglie.",
    "atto 10": f"ATTO DI NASCITA\nL'anno milleottocentosettantatré, addì diciannove di dicembre, {CASA}È comparso Giovanni Battista Verdolini, di anni trentadue, mugnaio, il quale mi ha presentato una bambina nata ieri, alle ore otto del mattino, da lui e da Maria Orsola Prati sua moglie, e ha dichiarato di darle il nome di Caterina, come la sorella che non c'è più."}


def letto(t):
    return C.leggi(t, D.leggi(t))


tutti = {f: letto(t) for f, t in ATTI.items()}
ver(all(tutti.values()), "si capiscono tutti", [f for f, x in tutti.items() if not x])
p = tutti["atto 05"]["chi"][0]
ver(p["nome"] == "Giovanni Battista Verdolini" and p["padre"] == "Domenico Verdolini" and p["madre"] == "Lucia Ferretti" and p["anni"] == 68 and p["con"] == "Maria Orsola Prati", "muore il padre, e non il figlio che lo dichiara", p)
ver(tutti["atto 05"]["dichiara"] == "Pietro Verdolini" and tutti["atto 05"]["e_suo"] == "suo padre" and "NON e' chi muore" in C.riga(tutti["atto 05"]), "e lo dice", C.riga(tutti["atto 05"]))
p = tutti["atto 09"]["chi"][0]
ver(p["padre"] == "Giovanni Battista Verdolini" and p["madre"] == "Maria Orsola Prati" and p["mesi"] == 5, "«nata da lui e da…» in un atto di morte", p)
ver([(q["nome"], q["padre"], q["madre"], q["con"]) for q in tutti["atto 03"]["chi"]] == [("Pietro Verdolini", "Giovanni Battista Verdolini", "Maria Orsola Prati", "Rosa Ulivi"), ("Rosa Ulivi", "Angelo Ulivi", "Assunta Gialli", "Pietro Verdolini")], "gli sposi e i loro genitori", tutti["atto 03"])
ver(str(tutti["atto 08"]["chi"][0]["nato"]) == "1841-02-14" and "nato" not in tutti["atto 08"]["chi"][1], "«nato il quattordici di febbraio» e' di lui, non di lei", tutti["atto 08"])
ver(tutti["atto 10"]["chi"][0]["nome"] == "Caterina Verdolini" and str(tutti["atto 10"]["quando"]) == "1873-12-18", "il nome della bambina, col cognome del padre", tutti["atto 10"])

rr = "\n".join(C.insieme(tutti))
ver("5 gennaio 1951 («atto 01») e' chi e' nato/a il 18 dicembre 1873 («atto 10»), e non chi e' nato/a il 1 marzo 1871" in rr, "le due Caterine: la zia", rr)
ver("10 agosto 1871 («atto 09») e' chi e' nato/a il 1 marzo 1871" in rr, "le due Caterine: la bambina", rr)
ver("NON c'e' quello della morte di: Pietro Verdolini (nato/a il 21 aprile 1868)" in rr, "di Pietro l'atto di morte non c'e'", rr)
ver(rr.count("NON COINCIDONO") == 1 and "Rosa Ulivi" in rr and "12 marzo 1874" in rr and "12 marzo 1872" in rr, "le due nascite di Rosa non coincidono", rr)

s = {}
n = D.nota(s, {f"Documenti/atti/{f}.txt": t for f, t in ATTI.items()})
ver("MESSI INSIEME" in n and "MUORE Giovanni Battista Verdolini, di 68 anni" in n and "14 febbraio 1841" in n, "sotto alla lettura", n)
s, pezzi = {}, []
for f, t in ATTI.items():   # l'AI li apre anche uno alla volta
    pezzi.append(D.nota(s, {f"Documenti/atti/{f}.txt": t}))
ver("18 dicembre 1873 («atto 10.txt»)" in pezzi[-1] and "NON COINCIDONO" in pezzi[-1] and "MESSI INSIEME" not in pezzi[0], "anche aperti uno alla volta", pezzi[-1])

# altre formule
T = f"ATTO DI NASCITA\nL'anno milleottocentoottanta, addì cinque di giugno, {CASA}"
x = letto(T + "È comparsa Ida Bruni, levatrice, la quale mi ha presentato un bambino nato ieri, alle ore due, da Anna De Santis, di anni venti, moglie di Carlo Riva, e ha dichiarato di dargli il nome di Ugo.")
ver(x is None, "la levatrice non e' la madre: non si sa, e sta zitto", x)
x = letto(T + "È comparsa Ida Bruni, levatrice, la quale mi ha presentato un bambino nato ieri, alle ore due, da Carlo Riva, fabbro, e da Anna De Santis sua moglie, e ha dichiarato di dargli i nomi di Ugo Mario.")
ver(x and x["chi"][0]["nome"] == "Ugo Mario Riva" and x["chi"][0]["madre"] == "Anna De Santis", "«da Carlo Riva, fabbro, e da Anna De Santis»", x)
x = letto(T + "È comparso Carlo De Santis, di anni trenta, il quale mi ha presentato una bambina nata ieri da lui e da Ida Riva sua moglie, e ha dichiarato di darle il nome di Ines De Santis.")
ver(x and x["chi"][0]["nome"] == "Ines De Santis", "col cognome gia' detto non lo ripete", x)
M = f"ATTO DI MORTE\nL'anno milleottocentoottanta, addì cinque di giugno, {CASA}"
x = letto(M + "Sono comparsi Carlo Riva, di anni trenta, e Ugo Bruni, di anni quaranta, i quali hanno dichiarato che ieri, alle ore tre, nella casa posta in via Roma al numero dieci, è morto Mario De Santis, di anni ottanta, contadino, figlio del fu Luca De Santis, fabbro, e della fu Ida Neri.")
ver(x and x["chi"][0]["nome"] == "Mario De Santis" and x["chi"][0]["padre"] == "Luca De Santis" and x["chi"][0]["madre"] == "Ida Neri" and x["chi"][0]["anni"] == 80, "due testimoni, la via e un mestiere in mezzo", x)
x = letto(M + "È comparso Carlo Riva, il quale ha dichiarato che ieri è morto nella casa posta in via Roma al numero dieci Mario Bruni, di anni ottanta.")
ver(x and x["chi"][0]["nome"] == "Mario Bruni" and "padre" not in x["chi"][0], "la casa prima del nome", x)
for storto in (M + "È comparso Carlo Riva, il quale ha dichiarato che ieri è morto un uomo sconosciuto.", "ATTO DI MORTE. È morto Carlo Riva.", "Caro Ugo, ieri è morto Carlo Riva, di anni ottanta, e ci vediamo al funerale.", ""):
    ver(letto(storto) is None, f"zitto: «{storto[-60:]}»", letto(storto))
ver(C.insieme({}) == [] and C.insieme({"a": tutti["atto 02"]}) == [], "con un atto solo non c'e' niente da mettere insieme")
gemelle = {"a": tutti["atto 02"], "b": {**tutti["atto 02"]}, "c": tutti["atto 09"]}
ver(not any("e' chi e' nato" in r for r in C.insieme(gemelle)), "due nascite uguali: non sceglie", C.insieme(gemelle))
fratelli = C.insieme({"a": tutti["atto 02"], "b": tutti["atto 10"]})
ver(not any("COINCIDONO" in r for r in fratelli), "due sorelle con lo stesso nome non sono una data sbagliata", fratelli)
zio = letto(M + "È comparso Carlo Riva, il quale ha dichiarato che ieri è morto Pietro Verdolini, di anni dodici, figlio di Giovanni Battista Verdolini e di Maria Orsola Prati.")
ver(zio and "e' chi e' nato/a il 21 aprile 1868" in "\n".join(C.insieme({"n": tutti["atto 06"], "m": zio})), "12 anni nel 1880: e' lui", C.insieme({"n": tutti["atto 06"], "m": zio}))

t0 = time.time()
for base in (ATTI["atto 03"] * 200, ("Ugo " * 8000), ("Ugo Verdolini, e " * 3000), ("figlio di Ugo Verdolini e " * 2000), ("è morto " * 4000), ("nata da Ugo Riva " * 2000), ("D'" * 9000), ("Aa-" * 6000), ("nome di Ugo, " * 3000)):
    for davanti in ATTI.values():
        letto(davanti[:110] + base)
ver(time.time() - t0 < 5, "coi testi enormi resta svelto", f"{time.time() - t0:.1f} s")
print(f"\n{sum(esiti)}/{len(esiti)} prove passate")
sys.exit(0 if all(esiti) else 1)
