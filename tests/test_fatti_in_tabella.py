"""L'elenco dei fatti che doveva essere una tabella, e in ordine (app/fatti_in_tabella.py): 2/1/2027. Nomi inventati."""
import time

from casa_finta import fine, ver

from app import fatti_in_tabella as F

CHIEDE = "L'associazione mi ha chiesto la storia dei fatti in fila, dal primo all'ultimo: una tabella, una riga per ogni fatto, col giorno preciso"
ELENCO = "- 14/09/2026: Firma del contratto n. 88. Acconto: 1.920 euro.\n- 16/11/2026: saldo con bonifico: 4.480 euro.\n- 29/10/2026: il mobilificio sposta la consegna.\n- **18 novembre 2026**: montaggio, manca il piano."
doc = lambda testo, **k: {"formato": "word", "titolo": "Storia", "sezioni": [{"titolo": "Cronologia", "testo": testo}], **k}  # noqa: E731
a, detto = F.a_posto(doc(ELENCO), CHIEDE)
ver([r[0] for r in a["tabella"]] == ["Giorno", "14/09/2026", "29/10/2026", "16/11/2026", "18 novembre 2026"] and detto, "l'elenco diventa la tabella, in ordine", a)
ver(a["tabella"][3][1] == "Saldo con bonifico: 4.480 euro." and a["tabella"][1][1] == "Firma del contratto n. 88. Acconto: 1.920 euro." and a["sezioni"][0]["testo"] == "", "nemmeno una parola cambiata", a)
a, _ = F.a_posto(doc("Ecco i fatti.\n\n" + ELENCO), CHIEDE)
ver(a["sezioni"][0]["testo"] == "Ecco i fatti." and len(a["tabella"]) == 5, "quello che c'è sopra resta sopra", a)
a, _ = F.a_posto(doc(ELENCO), "Fammi una tabella con una riga per ogni fatto")
ver([r[0] for r in a["tabella"]][2] == "16/11/2026", "se l'ordine non l'ha chiesto resta il suo", a)
RIGHE = [["Data", "Fatto"], ["16/11/2026", "saldo"], ["14/09/2026", "contratto"], ["29/10/2026", "mail"]]
a, _ = F.a_posto(doc("", tabella=RIGHE), CHIEDE)
ver([r[0] for r in a["tabella"]] == ["Data", "14/09/2026", "29/10/2026", "16/11/2026"], "la tabella che c'è va in ordine", a)
for che, prima, chiesto in (("non ha chiesto una tabella", doc(ELENCO), "Scrivimi la storia dei fatti in fila"), ("due righe sole", doc("\n".join(ELENCO.split("\n")[:2])), CHIEDE), ("sotto c'è altro testo", doc(ELENCO + "\n\nDistinti saluti"), CHIEDE),
                            ("c'è già una tabella nel testo", doc("Giorno | Fatto\n14/09/2026 | contratto\n\n" + ELENCO), CHIEDE), ("dall'ultimo al primo", doc("", tabella=RIGHE), CHIEDE.replace("dal primo all'ultimo", "dall'ultimo al primo")),
                            ("una riga senza giorno", doc("", tabella=[*RIGHE, ["Totale", "3"]]), CHIEDE), ("un testo normale", doc("Il contratto è del 14/09/2026.\nPoi più niente."), CHIEDE), ("una data che non esiste", doc("", tabella=[*RIGHE, ["31/02/2026", "x"]]), CHIEDE)):
    ver(F.a_posto(prima, chiesto) == (prima, ""), f"resta com'era: {che}", F.a_posto(prima, chiesto)[0])
t0 = time.time()
for storto in (None, [], {"sezioni": 3}, {"sezioni": [None, {"testo": 4}]}, doc("- 14/09/2026: " * 20000), doc("- 14/09/2026: x\n" * 2400), {"tabella": [[], []]}, {"tabella": [["a"], [None], [1], [2]]}):
    F.a_posto(storto, CHIEDE)
ver(time.time() - t0 < 2, "chiamate storte e lunghissime", round(time.time() - t0, 2))
fine()
