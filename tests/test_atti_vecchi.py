"""Le date negli atti vecchi (app/date_degli_atti.py) e «se non c'è lasciala vuota» (app/lasciala_vuota.py), 2/1/2027. Nomi inventati."""
import datetime
import time

from casa_finta import fine, ver

from app import date_degli_atti as D, lasciala_vuota as L

NATA = "ATTO DI NASCITA\n\nL'anno milleottocentosettantuno, addì tre di marzo, nella casa comunale di Fontanella. È comparso Ugo Fonti, di anni trenta, mugnaio, il quale mi ha presentato una bambina nata {}, alle ore undici di sera."
for detto, atteso in (("ieri l'altro", (1871, 3, 1)), ("l'altro ieri", (1871, 3, 1)), ("ieri", (1871, 3, 2)), ("questa mattina", (1871, 3, 3)), ("avantieri", (1871, 3, 1)), ("il giorno primo del corrente mese", (1871, 3, 1)), ("il giorno ventotto del mese scorso", (1871, 2, 28)),
                      ("il due di questo mese", (1871, 3, 2)), ("il ventotto di febbraio milleottocentosettantuno", (1871, 2, 28)), ("il dì 2 andante", (1871, 3, 2))):
    x = D.leggi(NATA.format(detto))
    ver(x and x["che"] == "nascita" and x["atto"] == datetime.date(1871, 3, 3) and [d for _s, d, _v in x["giorni"]] == [datetime.date(*atteso)], f"nata {detto}", x)
for t, atteso in (("ATTO DI MORTE\nL'anno millenovecentotrentotto, addì trenta di settembre, nella casa comunale", (1938, 9, 30)), ("Atto di matrimonio. L'anno 1895, il giorno 9 del mese di febbraio, avanti di me ufficiale dello stato civile", (1895, 2, 9)),
                  ("Addì ventuno aprile milleottocentosessantotto fu battezzato", (1868, 4, 21)), ("L'anno del Signore millesettecentonovantanove, addì uno di gennaio", (1799, 1, 1)), ("L'anno duemilauno, il giorno otto di agosto", (2001, 8, 8))):
    x = D.leggi(t)
    ver(x and x["atto"] == datetime.date(*atteso), t[:60], x)
for t in ("Il contratto dura dall'anno 2026, il giorno 3 marzo, per un anno. Ieri ho pagato.", "Ada è nata ieri.", "", None, "L'anno milleottocentosettantuno, addì quaranta di marzo", "L'anno mille, addì tre di marzo piovve"):
    ver(not (x := D.leggi(t)) or not x["giorni"], f"niente: {str(t)[:40]}", x)
s, T = {}, {"Documenti/atti/atto 02.txt": NATA.format("ieri l'altro"), "Documenti/famiglia.xlsx": "[Foglio: A]\nChi | Nascita", "Documenti/atti/atto 07.txt": "ATTO DI MORTE\n\nL'anno millenovecentotrentotto, addì trenta di settembre. È comparso Ugo Fonti, il quale ha dichiarato che "
        "questa mattina è morta Ines Galli, nata a Montalto il dodici di marzo milleottocentosettantadue.", "atto 03.txt": "ATTO DI MATRIMONIO\n\nL'anno milleottocentonovantacinque, addì nove di febbraio. Si sono uniti oggi in matrimonio Ugo Fonti e Ines Galli."}
n = D.nota(s, T)
ver("«atto 02.txt»: atto di nascita scritto il 3 marzo 1871; dentro: «ieri l'altro» = 1 marzo 1871" in n, "la nascita", n)
ver("«questa mattina» = 30 settembre 1938, «dodici di marzo milleottocentosettantadue» = 12 marzo 1872 (la nascita di questa persona, non l'atto)" in n, "la morte, e la nascita detta lì", n)
ver("le nozze sono quel giorno, 9 febbraio 1895" in n and "xlsx" not in n, "le nozze", n)
ver(D.nota(s, T) == "" and D.nota({}, {"a.txt": "Ciao Ada, ci vediamo ieri"}) == "", "una volta sola, e solo per gli atti")

# ---- «se non c'è lasciala vuota»
CHIEDE = "Mi riempi le caselle vuote? Se per una casella l'atto non c'è lasciala vuota."
A = {"che": "compila", "righe": [{"Chi": "Ines Galli", "Nascita": "non scritto nell'atto", "Morte": "30 settembre 1938", "Padre": "non c'è"}, {"Chi": "Ugo Fonti", "Nascita": "n.d.", "Morte": "?"}]}
r = L.pulisci(A, CHIEDE)
ver(r["righe"] == [{"Chi": "Ines Galli", "Morte": "30 settembre 1938"}], "le frasi che dicono niente spariscono", r)
ver(L.pulisci(A, "Mi riempi le caselle vuote?") is A, "non l'ha chiesto: restano")
ver(L.pulisci({"che": "scrivi", "valore": "Non disponibile"}, CHIEDE)["valore"] == "" and L.pulisci({"che": "scrivi", "valore": "Manca la firma"}, CHIEDE)["valore"] == "Manca la firma", "una casella sola")
for v in ("nessuno dei due", "non vuole il pesce", "manca il telefono di Ada", "no", "0", 0, None, "assente", "nubile"):
    x = {"che": "compila", "righe": [{"Chi": "Ada", "Nota": v}]}
    ver(L.pulisci(x, CHIEDE)["righe"] == x["righe"], f"resta: {v}")
t0 = time.time()
for p in ("ieri ", "nato il due di marzo ", "mille ", "mille", "addi ", "l'anno ", "a", "il giorno ", "lasciala "):
    D.nota({}, {"a.txt": "L'anno milleottocentosettantuno, addì tre di marzo " + p * 60_000})
    L.pulisci({"che": "compila", "righe": [{"a": p * 50_000, "b": p}]}, p * 60_000)
ver(time.time() - t0 < 8, "testi enormi", time.time() - t0)

# ---- il revisore, 2/1/2027: l'anno scritto staccato, «jeri», e «lascia vuota» detto di una colonna sola
for come_, giusta_ in (("mille ottocento settantuno", "1871-03-03"), ("milleottocento settantuno", "1871-03-03"), ("milleottocentosettantuno", "1871-03-03"), ("milleottocento novanta due", "1892-03-03")):
    x_ = D.leggi(f"Atto di nascita. Addì tre di marzo {come_}, nella casa comunale è comparso Ugo Verdolini, il quale dichiara che ieri è nata una bambina")
    ver(x_ and str(x_["atto"]) == giusta_ and [str(g[1]) for g in x_["giorni"]] == [giusta_[:8] + "02"], f"l'anno «{come_}»", x_)
    x_ = D.leggi(f"Atto di nascita. L'anno {come_}, addì tre di marzo, nella casa comunale è comparso Ugo Verdolini")
    ver(x_ and str(x_["atto"]) == giusta_, f"e con l'anno davanti: «{come_}»", x_)
x_ = D.leggi("L'anno milleottocentosettantuno otto di marzo, nella casa comunale è comparso Ugo Verdolini")
ver(x_ and str(x_["atto"]) == "1871-03-08", "il giorno subito dopo l'anno non finisce nell'anno", x_)
for come_, giorno_ in (("alle ore dieci di jeri", "1871-03-02"), ("ier l'altro", "1871-03-01"), ("jer l'altro", "1871-03-01"), ("ieri l'altro", "1871-03-01")):
    x_ = D.leggi(f"L'anno milleottocentosettantuno, addì tre di marzo, è comparso Ugo Verdolini che dichiara essere nata {come_} una bambina")
    ver(x_ and [str(g[1]) for g in x_["giorni"]] == [giorno_], f"«{come_}»", x_)
for chiesto_, riga_, resta_ in (
        ("dove manca il telefono scrivi n.d., e lascia vuota la colonna Note", {"Nome": "Anna", "Telefono": "n.d.", "Note": "non c'è"}, {"Nome": "Anna", "Telefono": "n.d."}),
        ("metti un trattino per Luce e Gas, e lascia in bianco l'acqua", {"Mese": "marzo", "Luce": "-", "Gas": "-", "Acqua": "-"}, {"Mese": "marzo", "Luce": "-", "Gas": "-"}),
        ("Ugo e Ida no, scrivi «manca». Le note lasciale in bianco", {"Nome": "Ugo", "Pagato": "manca", "Note": "manca"}, {"Nome": "Ugo", "Pagato": "manca"}),
        ("Lasciami vuota la colonna della firma e dove non c'è il telefono scrivi n.d.", {"Nome": "Anna", "Telefono": "n.d."}, {"Nome": "Anna", "Telefono": "n.d."}),
        ("se l'atto non c'è lasciala vuota", {"Nome": "Anna", "Nata": "non scritto nell'atto", "Madre": "Ida"}, {"Nome": "Anna", "Madre": "Ida"}),
        ("il serbatoio resta sempre vuoto, aggiorna lo stato del mezzo", {"Mezzo": "Ducato", "Serbatoio": "vuoto"}, {"Mezzo": "Ducato", "Serbatoio": "vuoto"})):
    r_ = L.pulisci({"che": "compila", "righe": [riga_]}, chiesto_)["righe"]
    ver(r_ == [resta_], f"«{chiesto_}»", r_)
ver(L.pulisci({"che": "scrivi", "casella": "B4", "valore": "n.d."}, "nella colonna Telefono di Anna metti «n.d.», e lascia vuota la colonna Note")["valore"] == "n.d.", "«n.d.» chiesto per una casella resta")

fine()
