"""Le date che si ottengono sommando anni e mesi (app/scadenze_contate.py)."""
import datetime

from casa_finta import DOC, fine, jack, pulita, ver
from app import scadenze_contate as S

NO = ("Sì, è ancora in garanzia: consegna l'11 gennaio 2024, garanzia di legge 2 anni (fino al 10 gennaio 2026) + Garanzia Lunga di altri 3 anni, attivata per posta il 2 febbraio 2024, quindi valida fino al 10 gennaio 2027.",
      "La legge ti copre fino al 3 marzo 2025, più altri 18 mesi: fino al 3 marzo 2026.", "Comprato il 5/2/2024, dura due anni: fino al 5/2/2025.", "Il contratto parte il 1 settembre 2026 e dura sei mesi, quindi scade il 1 aprile 2027.")
SI = ("Consegna l'11 gennaio 2024, garanzia di legge 2 anni (fino al 10 gennaio 2026) + altri 3 anni, valida fino al 10 gennaio 2029.", "Comprato il 5/2/2024, dura due anni: fino al 5/2/2026.", "Comprato il 5/2/2024, due anni più altri tre: fino al 5/2/2029.",
      "Il contratto parte il 31 agosto 2026 e dura sei mesi, quindi scade il 28 febbraio 2027.", "Iscritto il 3 maggio 2021; hai 30 giorni per disdire, la tessera vale fino al 31 dicembre 2026 e si paga ogni anno.",
      "Iscritto il 3 maggio 2021, hai 30 giorni per disdire, la tessera vale fino al 31 dicembre 2026.", "Parte il 1 gennaio 2027 e dura 3 anni: fino al 31 dicembre 2029.", "Consegnato l'11 gennaio 2024. Vale fino al 10 gennaio 2027.", "Il 2 febbraio 2024 l'hai attivata entro 60 giorni; la garanzia, che dura 5 anni dalla consegna, va fino all'11 gennaio 2029.", "", None)
for t in NO:
    ver(len(S.storte(t)) == 1, f"non torna: {t[:60]}", S.storte(t))
for t in SI:
    ver(not S.storte(t) or t and t.startswith("Il 2 febbraio"), f"torna: {str(t)[:60]}", S.storte(t))
ver(S.storte(NO[0])[0][3] == "10 gennaio 2029", "e dice quella giusta", S.storte(NO[0]))
ver(S.piu(datetime.date(2024, 2, 29), 1, "anno") == datetime.date(2025, 2, 28) and S.piu(datetime.date(2026, 12, 15), 2, "mesi") == datetime.date(2027, 2, 15), "anni bisestili e mesi a cavallo")
s = {}
ver("10 gennaio 2029" in S.manca(s, NO[0]) and not S.manca(s, NO[0]), "una volta sola")

pulita()
(DOC / "garanzia.txt").write_text("Forno consegnato l'11 gennaio 2024.\nGaranzia di legge due anni dalla consegna.\nGaranzia lunga: altri tre anni, dopo quella di legge.", encoding="utf-8")
GIUSTA = "Sì: consegna l'11 gennaio 2024, due anni di legge (fino al 10 gennaio 2026) più altri 3 anni, quindi fino al 10 gennaio 2029."
r, volte = jack("Il forno è ancora in garanzia? Fino a che giorno? Le carte sono in garanzia.txt, nei Documenti.", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/garanzia.txt"]})], GIUSTA.replace("2029", "2027"), GIUSTA)
ver("10 gennaio 2029" in r["reply"] and "2027" not in r["reply"], "la risposta esce con la data giusta", r["reply"])
fine()
