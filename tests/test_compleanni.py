"""«Mi dici chi compie gli anni a febbraio 2027, che giorno, e quanti ne fa?» (1/1/2027): una data era scritta «12.2.1961» e le altre come date di Excel, e Jack ne ha detti quattro su cinque."""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import openpyxl  # noqa: E402
from casa_finta import DOC, fine, jack, ver  # noqa: E402

from app import compleanni as C  # noqa: E402

OGGI, D = datetime.date(2027, 1, 1), datetime.datetime
for scritta, vuole in (("12.2.1961", (1961, 2, 12)), ("1951-11-03 00:00:00", (1951, 11, 3)), ("3/11/51", (1951, 11, 3)), ("3/11/07", (2007, 11, 3)), ("12 febbraio 1961", (1961, 2, 12)), ("1° marzo 1970", (1970, 3, 1)), ("12 feb", (None, 2, 12)),
                       ("Feb", None), ("29/02/1960", (1960, 2, 29)), ("31/02/1960", None), ("12/2", (None, 2, 12)), ("non so", None), ("333 5550412", None), ("4 May 1980", (1980, 5, 4))):
    ver(C._data(scritta, OGGI) == vuole, f"«{scritta}»", C._data(scritta, OGGI))
for chiede, vuole in (("chi compie gli anni a febbraio 2027?", ("2027-02-01", "2027-02-28")), ("compleanni di marzo", ("2027-03-01", "2027-03-31")), ("chi è nato ad aprile?", ("2027-04-01", "2027-04-30")), ("chi compie gli anni questo mese?", ("2027-01-01", "2027-01-31")),
                      ("i compleanni del mese prossimo", ("2027-02-01", "2027-02-28")), ("compleanni di questa settimana", ("2026-12-28", "2027-01-03")), ("chi compie gli anni nei prossimi 15 giorni?", ("2027-01-01", "2027-01-16")), ("chi compie gli anni oggi?", ("2027-01-01", "2027-01-01")),
                      ("i compleanni di febbraio e marzo", ("2027-02-01", "2027-03-31")), ("whose birthday is in February?", ("2027-02-01", "2027-02-28")), ("fammi l'elenco dei compleanni", None), ("la festa è il 5 febbraio: chi compie gli anni oggi?", ("2027-01-01", "2027-01-01"))):
    p = C._giorni_di(chiede, OGGI)
    ver((p and (str(p[0][0][0]), str(p[0][-1][1]))) == vuole, f"«{chiede}»", p)

SOCI = [("Bassi", "Carlo", D(1951, 11, 3)), ("Conti", "Ida", D(1972, 2, 27)), ("Pace", "Renzo", D(1955, 2, 19)), ("Riva", "Lea", "12.2.1961"), ("Serra", "Ivo", D(1966, 3, 1)), ("Tozzi", "Bruno", D(1947, 2, 4)), ("Villa", "Nora", D(1988, 2, 9)), ("Villa", "Sergio", "boh")]
w = openpyxl.Workbook()
f = w.active
f.title = "Soci"
f.append(["Bocciofila di Fontanella - soci 2027"])
f.append([])
f.append(["Tessera", "Cognome", "Nome", "Data di nascita", "Telefono"])
for i, x in enumerate(SOCI, 1):
    f.append([100 + i, *x, f"333 55504{i + 20}"])
w.save(DOC / "soci bocciofila.xlsx")
CHIEDE = "In soci bocciofila.xlsx, nei Documenti, c'è quando sono nati tutti. Mi dici chi compie gli anni a febbraio 2027, che giorno, e quanti ne fa? In ordine di giorno."
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/soci bocciofila.xlsx"]})]
TUTTI = "A febbraio 2027 compiono gli anni in cinque:\n- 4 febbraio, Bruno Tozzi: 80\n- 9 febbraio, Nora Villa: 39\n- 12 febbraio, Lea Riva: 66\n- 19 febbraio, Renzo Pace: 72\n- 27 febbraio, Ida Conti: 55"
QUATTRO = TUTTI.replace("- 12 febbraio, Lea Riva: 66\n", "").replace("in cinque", "in quattro")
letto = lambda volte: next(str(m["content"]) for m in volte[-1] if m.get("role") == "tool")  # noqa: E731
note = lambda volte: [str(m["content"])[50:260] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]  # noqa: E731
r, volte = jack(CHIEDE, LEGGI, *[TUTTI] * 4)
n = letto(volte)
ver("Lea Riva, ne compie 66" in n and "Ida Conti, ne compie 55" in n and ": 5.\n" in n and "Serra" not in n.split("Dall'app")[-1], "l'app ne trova cinque, comunque siano scritte le date", n[-900:])
ver("Sergio" in n.split("Dall'app")[-1] and "boh" in n.split("Dall'app")[-1], "la data che non si legge si dice", n[-300:])
ver(r["reply"] == TUTTI and not note(volte), "la risposta giusta resta com'e'", (note(volte), r["reply"][-200:]))
r, volte = jack(CHIEDE, LEGGI, QUATTRO, *[TUTTI] * 3)
ver(r["reply"] == TUTTI and any("Lea Riva il 12 febbraio (66)" in x for x in note(volte)), "ne manca uno: se ne accorge, e la rifa'", (note(volte), r["reply"][-200:]))
r, volte = jack(CHIEDE, LEGGI, *[QUATTRO] * 5)
ver("anche Lea Riva il 12 febbraio (66)" in r["reply"], "non lo rifa': lo aggiunge l'app", r["reply"][-200:])

T = "[Foglio: Soci]\nNome | Nato il\nAda Rossi | 03/02/1950\nUgo Berti | 29/02/1960\nInes Verdolini | 05/02/2012"
ver("29 febbraio (domenica, il 29 nel 2027 non c’e’): Ugo Berti, ne compie 67" in C.nota({}, "chi compie gli anni a febbraio?", {"a": T}, OGGI), "nato il 29 febbraio", C.nota({}, "chi compie gli anni a febbraio?", {"a": T}, OGGI))
ver("Ada Rossi: 76 (ne compie 77 il 3 febbraio)" in C.nota({}, "chi è il più vecchio?", {"a": T}, OGGI) and "Ines Verdolini: 14" in C.nota({}, "ci sono minorenni?", {"a": T}, OGGI), "gli anni di oggi", C.nota({}, "chi è il più vecchio?", {"a": T}, OGGI))
ver(C.nota({}, "quanti anni ha Ugo?", {"a": T}, OGGI).count("\n- ") == 1, "di uno solo")
for altro in ("dammi il telefono di Ada", "aggiungi un socio", "fai una tabella con nome e data di nascita"):
    ver(not C.nota({}, altro, {"a": T}, OGGI), f"«{altro}»: niente")
ver(not C.nota({}, "chi compie gli anni a febbraio?", {"a": "Nome | Telefono\nAda | 333 5550412\nUgo | 333 5550413"}, OGGI), "senza le nascite niente")
ver(not C.manca({"compleanni": {"chi": C.nel_periodo([("Ada Rossi", (1950, 2, 3)), ("Ugo Berti", (1960, 2, 9))], OGGI, datetime.date(2027, 2, 28))}}, "Vuoi che prepari i biglietti?"), "una domanda non li deve elencare")
# l'elenco e' nel file che ha fatto: la risposta puo' essere corta
RIGHE = [["Chi", "Giorno", "Anni"], ["Bruno Tozzi", "4 febbraio", "80"], ["Nora Villa", "9 febbraio", "39"], ["Lea Riva", "12 febbraio", "66"], ["Renzo Pace", "19 febbraio", "72"], ["Ida Conti", "27 febbraio", "55"]]
CORTA = "Il foglio «Compleanni di febbraio» è nei Documenti: cinque soci, dal 4 febbraio (Bruno Tozzi, 80 anni) al 27 (Ida Conti, 55)."
r, volte = jack("In soci bocciofila.xlsx, nei Documenti, c'è quando sono nati tutti. Mi fai un foglio con chi compie gli anni a febbraio 2027, che giorno, e quanti ne fa?", LEGGI, [("crea_file", {"formato": "excel", "titolo": "Compleanni di febbraio", "righe": RIGHE})], *[CORTA] * 4)
ver(r["reply"].startswith(CORTA) and not any("compie gli anni" in x for x in note(volte)) and "Attenzione" not in r["reply"], "se sono nel file, la risposta corta va bene", (note(volte), r["reply"][-250:]))
for chiede, vuole in (("chi è nato a Gaeta?", ""), ("aggiungi Ada Neri nata a Gaeta il 3 maggio 1980", ""), ("mettili in ordine di età", ""), ("fammi gli auguri di compleanno per Ada", ""), ("per il compleanno di mio figlio prenota il gazebo, domenica 10 gennaio", ""), ("chi è nato prima del 1960?", "Ada Rossi: 3 febbraio 1950"),
                      ("quanti sono nati negli anni 50?", "nati dal 1950 al 1959, contati su tutte le 3 date"), ("i nati dal 2000 in poi", "Ines Verdolini: 5 febbraio 2012"), ("il prossimo compleanno di chi è?", "3 febbraio 2027 (mercoledì): Ada Rossi, ne compie 77"),
                      ("chi compie gli anni dal 1 al 4 febbraio?", "dal 1 febbraio al 4 febbraio 2027, contato su tutte le 3 date del documento, comunque siano scritte: 1."), ("chi ha compiuto gli anni a febbraio?", "a febbraio 2026"), ("chi è nato a febbraio o a maggio?", "a febbraio e maggio 2027"),
                      ("compleanni da gennaio a marzo", "a gennaio, febbraio e marzo 2027"), ("quando compie gli anni Ugo?", "28 febbraio 2027 (domenica): Ugo Berti, ne compie 67")):
    n = C.nota({}, chiede, {"a": T}, OGGI)
    ver(vuole in n if vuole else not n, f"«{chiede}»", n[:300])


# Ricontrollo dell'1/1/2027: l'elenco sbagliato con scritto «sono tutti», e le risposte giuste sporcate
G = "Nome | Data di nascita\nAda Rossi | 03/02/2009\nUgo Berti (papà di Leo) | 09/02/1960\nLea Mori | 20/02/2013\nIvo Sala | 05/03/2023\nNora Neri | 12/03/2023\nGino Pace | 01/01/1950\nMara Riva | 02/01/1980\nTea Villa | 10/12/1970\nEzio Conti | 08/11/1965\nRita Fonti | 07/02/1950"
def conta(chiede, prima="", testo=G):  # noqa: E302
    stato = {"chiesto": chiede}
    n = C.nota(stato, f"{prima}\n{chiede}".strip(), {"a": testo}, OGGI)
    return n, [x["chi"].split()[0] for x in (stato.get("compleanni") or {}).get("chi") or ()], stato


for chiede, prima, ci, non_ci, tutti in (("quali bambini sono nati a marzo 2023?", "", ("Ivo", "Nora"), ("Ada",), ()), ("chi è nato a febbraio 1950?", "", ("Rita",), ("Ada", "Ugo"), ()), ("chi compie gli anni da novembre a febbraio?", "", ("Ezio", "Tea", "Gino", "Mara", "Ada", "Ugo", "Lea"), ("Ivo",), 8),
                                         ("chi compie gli anni a febbraio dell'anno prossimo?", "", ("Ada Rossi, ne compie 19",), ("compie 18",), 4), ("chi compie gli anni oggi o domani?", "", ("Gino", "Mara"), ("Ada",), 2), ("compleanni di questa settimana o la prossima?", "", ("Gino", "Mara"), ("Ada",), 2),
                                         ("a marzo facciamo una gita: chi compie gli anni oggi?", "", ("Gino",), ("Ivo", "Mara"), 1), ("chi compie gli anni a febbraio, così a marzo faccio una festa?", "", ("Ada",), ("Ivo",), 4), ("e a marzo?", "chi compie gli anni a febbraio?", ("Ivo", "Nora"), ("Ada",), 2),
                                         ("chi compie gli anni a marzo?", "chi compie gli anni a febbraio?", ("Ivo",), ("Ada",), 2), ("chi compie 18 anni a febbraio?", "", ("Ada Rossi, ne compie 18",), ("Ugo", "Lea"), 1), ("chi compie gli anni a gennaio, febbraio e marzo?", "", ("Gino", "Ada", "Ivo"), ("Tea",), 8)):
    n, loro, _s = conta(chiede, prima)
    ver(all(x in n for x in ci) and not any(x in n for x in non_ci) and (tutti == () or len(loro) == tutti), f"«{chiede}»", (n[:500], loro))
for chiede in ("chi dell'Under 14 compie gli anni a febbraio?", "chi compie gli anni nella prima settimana di febbraio?", "chi compie gli anni nella seconda metà di febbraio?", "quanti compiono gli anni a febbraio, e chi è il più vecchio?", "quali bambini compiono gli anni a febbraio?", "chi compie gli anni a fine febbraio?",
               "chi della squadra compie gli anni a febbraio?", "c'è qualcuno che compie gli anni a febbraio?"):
    n, loro, s = conta(chiede)
    ver("Ada Rossi" in n and "la scegli tu da qui" in n and not loro and not C.manca(s, "Lea Mori, il 20 febbraio."), f"ne vuole una parte: «{chiede}»", (n[-200:], loro))
n, loro, s = conta("chi compie gli anni a febbraio?")
ver(not C.manca(s, "A febbraio: Ada Rossi il 3, Rita Fonti il 7, Ugo Berti il 9 e Lea Mori il 20."), "«(papà di Leo)» non serve ripeterlo")
ver("Ugo Berti" in C.manca(s, "A febbraio: Ada Rossi il 3, Rita Fonti il 7 e Lea Mori il 20."), "ma lui si'")
n = C.nota({}, "chi compie gli anni a febbraio?", {"a": "Nome genitore | Telefono | Nome bambino | Data di nascita\nPaolo Rossi | 333 5550401 | Ada Rossi | 03/02/2022\nRita Mori | 333 5550402 | Lea Mori | 05/02/2021"}, OGGI)
ver("Ada Rossi, ne compie 5" in n and "Paolo" not in n.split("Dall'app")[-1], "la data e' del bambino", n[-300:])
n = C.nota({}, "chi compie gli anni a febbraio?", {"a": "Nome | Data di nascita\nRossi Ada | 03/02/2009\nMori Lea | 20/02/2013", "b": "Nome | Data di nascita\nAda Rossi | 3 febbraio 2009\nUgo Berti | 09/05/1960"}, OGGI)
ver(n.count("3 febbraio (") == 1 and ": 2.\n" in n, "la stessa persona in due fogli si conta una volta", n[-300:])
ver(C.nota({}, CHIEDE, {"a": T}, OGGI).count("Sono tutti") == 1, "la richiesta vera resta come prima")
fine()
