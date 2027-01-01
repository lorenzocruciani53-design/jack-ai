"""Le corse del sabato, con le lettere accanto agli orari (app/orari_a_lettere.py, 1/1/2027). Linee e paesi inventati."""
import datetime

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import orari_a_lettere as O

OGGI = datetime.date(2027, 1, 1)
# ---- 1. la legenda
for detto, giorni in (("feriale, dal lunedì al sabato", {0, 1, 2, 3, 4, 5}), ("dal lunedì al venerdì", {0, 1, 2, 3, 4}), ("solo il sabato", {5}), ("domenica e festivi", {6, 7}), ("tutti i giorni", set(range(8))), ("si effettua nei giorni feriali escluso il sabato", {0, 1, 2, 3, 4}),
                      ("lun-ven", {0, 1, 2, 3, 4}), ("lun/sab", {0, 1, 2, 3, 4, 5}), ("martedì e giovedì", {1, 3}), ("tutti i giorni tranne i festivi", {0, 1, 2, 3, 4, 5}), ("soppressa fino a nuovo avviso", set()), ("solo nei giorni di scuola, dal lunedì al venerdì", {0, 1, 2, 3, 4}),
                      ("Saturdays only", {5}), ("Mon-Fri", {0, 1, 2, 3, 4}), ("daily", set(range(8))), ("dal venerdì alla domenica", {4, 5, 6})):
    ver(O._giorni(detto) == frozenset(giorni), f"si capisce: {detto}", O._giorni(detto))
for detto in ("glutine", "solo nei giorni di scuola", "ferma a richiesta", "servizio con pedana", "feriale tranne il periodo natalizio"):
    ver(O._giorni(detto) is None, f"non si sa: {detto}", O._giorni(detto))
for detto, giorni in (("mia mamma il sabato va al mercato", [5]), ("le corse della domenica", [6]), ("sabato e domenica", [5, 6]), ("quali passano nei festivi?", [7]), ("dal lunedì al venerdì", []), ("quando passa la corriera?", []), ("lunedì martedì mercoledì", []), ("che corse ci sono domani?", [5]), ("a mare con la corriera", [])):
    ver(O.quale_giorno(detto, OGGI) == giorni, f"il giorno: {detto}", O.quale_giorno(detto, OGGI))

# ---- 2. lo stesso orario, scritto in quattro modi
CORSE = [("6.20", "6.56", "5"), ("7.10", "7.46", "F"), ("7.40", "8.18", "SC"), ("9.15", "9.51", ""), ("11.05", "11.41", "F*"), ("12.30", "13.06", "6"), ("19.00", "19.36", "D")]
LEG = ["F: feriale, dal lunedì al sabato", "5: dal lunedì al venerdì", "6: solo il sabato", "SC: solo nei giorni di scuola, dal lunedì al venerdì", "D: domenica e festivi"]
AVVISO = "La corsa con l'asterisco (*) è soppressa per i lavori sul ponte."
tabella = "\n".join(["Montefaro | Rocca Pineta | Note", *(" | ".join(c) for c in CORSE)])
spazi = "\n".join(" ".join(x for x in c if x) for c in CORSE)
girata = "\n".join([" | ".join(["Montefaro", *(c[0] for c in CORSE)]), " | ".join(["Rocca Pineta", *(c[1] for c in CORSE)])])
girata = " | ".join(["Note", *(c[2] for c in CORSE)]) + "\n" + girata
pagina = ("<html><head><style>td{padding:1px}</style><script>var a='6.20 | 5';</script></head><body><h3>Montefaro &rarr; Rocca Pineta</h3><table><tr><th>Montefaro</th><th>Rocca Pineta</th><th>Note</th></tr>"
          + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>" for c in CORSE) + "</table>{}</body></html>")
TESTI = {"una tabella": f"Linea 7\n{AVVISO}\n{tabella}\nLegenda\n" + "\n".join(LEG), "il testo di un PDF": f"Linea 7\n{AVVISO}\nMontefaro Rocca Pineta Note\n{spazi}\nLegenda: " + "; ".join(LEG), "girata": f"Linea 7\n{AVVISO}\n{girata}\n" + "\n".join(LEG),
         "una pagina salvata": pagina.replace("{}", f"<p>{AVVISO}</p><ul>" + "".join(f"<li>{x.replace('ì', '&igrave;')}</li>" for x in LEG) + "</ul>")}
prime = lambda voci: [o[0] for o, _s, _p in voci]  # noqa: E731
for come, testo in TESTI.items():
    for giorno, si in ((5, ["7.10", "9.15", "12.30"]), (6, ["9.15", "19.00"]), (0, ["6.20", "7.10", "7.40", "9.15"])):
        tutte = O.corse(testo, giorno, OGGI)
        ver(len(tutte) == 1 and prime(tutte[0]["si"]) == si and len(tutte[0]["no"]) == len(CORSE) - len(si), f"{come}, {O.GIORNI[giorno]}: solo le corse che ci sono", tutte)

# ---- 3. inverno ed estate: vale quella di adesso
due = (f"{AVVISO}\nOrario invernale, dal 14 settembre 2026 al 12 giugno 2027\n{tabella}\n" + "\n".join(LEG) + "\nOrario estivo, dal 13 giugno al 13 settembre 2027\n" + tabella.replace("7.10", "7.11"))
ver(len(O.corse(due, 5, OGGI)) == 1 and "7.10" in prime(O.corse(due, 5, OGGI)[0]["si"]), "d'inverno l'orario estivo non c'entra")
ver("7.11" in prime(O.corse(due, 5, datetime.date(2027, 7, 3))[0]["si"]), "e d'estate vale l'altro")

# ---- 4. dove non c'entra non dice niente
MENU = "Piatto | Prezzo | Note\nLasagne | 8.50 | A\nCaponata | 6.00 | \nTiramisù | 4.50 | A\nA: glutine\nL: latte"
TURNI = "Nome | lun 4 | mar 5 | sab 9\nTea | 6.00 | 14.00 | 6.00\nUgo | 14.00 | 6.00 | 14.00\nM: mattina\nP: pomeriggio"
SENZA = "Montefaro | Rocca Pineta\n7.10 | 7.46\n9.15 | 9.51"
for come, testo in (("un menu", MENU), ("i turni", TURNI), ("un orario senza lettere", SENZA), ("vuoto", ""), ("una lettera che non si sa", tabella.replace("| SC", "| ZZ") + "\n" + "\n".join(LEG))):
    ver(not O.nota({}, "che cosa c'è il sabato?", {"x": testo * (3 if come == "vuoto" else 1)}), f"zitto: {come}", O.nota({}, "che cosa c'è il sabato?", {"x": testo}))
ver(not O.nota({}, "a che ora passa la corriera per Rocca Pineta?", {"x": TESTI["una tabella"]}), "senza un giorno non sceglie")

# ---- 5. il foglietto
s = {}
detto = O.nota(s, "un foglietto con le corse del sabato", {"linea.html": TESTI["una tabella"]})
ver("7.10 – 7.46 (F: feriale" in detto and "9.15 – 9.51 (senza lettera)" in detto and "NON ci sono: 6.20 (5: dal lunedì al venerdì)" in detto, "sotto al documento c'è già la scelta", detto)
no = O.manca({**s, "scritti_davvero": [{"testo": "Partenza 12.30 arrivo 13.06\n19.00 19.36"}]}, "Fatto.")
ver("7.10, 9.15" in no and "19.00 (D: domenica e festivi)" in no, "ne mancano due e una non c'è: lo dice", no)
ver(not O.manca({**s, "scritti_davvero": [{"testo": "7.10 7.46\n9:15 9:51\n12.30 13.06"}]}, "Fatto."), "quello giusto passa, anche coi due punti")
ver(not O.manca(dict(s), "Il sabato la prima corsa è alle 7.10, arriva alle 7.46."), "«qual è la prima?»: una sola va bene")
ver(not O.manca(dict(s), "Il sabato: 7.10, 9.15 e 12.30. Quella delle 19.00 non passa."), "dice anche quale non passa: va bene")
ver("19.00" in O.manca(dict(s), "Il sabato ci sono 7.10, 9.15, 12.30 e 19.00."), "nella risposta ce n'è una di troppo")
ver(not O.manca({}, "7.10 e 9.15"), "senza orari letti non dice niente")
pulita()
(DOC / "linea 7.txt").write_text(TESTI["una tabella"], encoding="utf-8")
crea = lambda *ore: [("crea_file", {"formato": "word", "titolo": "Corriera del sabato", "testo": "Montefaro - Rocca Pineta\n" + "\n".join(ore)})]  # noqa: E731
r, v = jack("Fammi un foglietto in Word con le corse del sabato, l'orario è linea 7.txt nei Documenti", [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/linea 7.txt"})], crea("12.30 – 13.06", "19.00 – 19.36"), "Ecco il foglietto.",
            crea("7.10 – 7.46", "9.15 – 9.51", "12.30 – 13.06"), "Ecco il foglietto con le tre corse del sabato.")
visto = "\n".join(str(m["content"]) for x in v for m in x)
ver("Contato dall'app con la legenda" in visto and "mancano le corse delle 7.10, 9.15" in visto and len(v) >= 5, "nel giro intero: la scelta c'è, e il foglietto sbagliato si rifà", (len(v), r["reply"][:200]))
fine()
