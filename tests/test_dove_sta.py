"""«Non trovo più il foglio delle misure: dimmi dov'è», e la risposta diceva le misure e non dov'era il foglio (app/dove_sta.py, 26/12/2026). Dati inventati.

    python tests/test_dove_sta.py
"""
from casa_finta import DOC, DOWN, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import documenti

from app import dove_sta as D

CHIESTO = ("Non trovo più il foglio dove avevo segnato le misure delle finestre per farmi fare le tende. Non mi ricordo né come l'ho chiamato né dove l'ho messo! Me lo cerchi? Dimmi dov'è e quanto è larga la finestra della cucina, "
           "che ho la sarta che aspetta.")
APPUNTI = "Finestra della cucina: larga 118, alta 140\nFinestra della camera: larga 92, alta 150\nPortafinestra della sala: larga 163, alta 232"
RISPOSTA = "Ecco quello che hai annotato nell'appunti di martedì:\n\n- **Finestra della cucina**: larga **118 cm**, alta 140 cm\n- Finestra della camera: larga 92 cm, alta 150 cm\n\nTi serve altro per le tende?"
TROVATO = ("PC1: Nel nome di nessun file c'e' «finestre misure tende».\nC'E' SCRITTO DENTRO questo documento:\n- Download/catalogo tende 2026.pdf, 26/12/2026 02:28 — «Tende Verdolini - Catalogo 2026 / Come prendere le misure: da muro a muro,»\n"
           "Questi hanno solo una parte:\n- Documenti/Varie/appunti martedì.docx, 26/12/2026 02:28 — «Finestra della cucina: larga 118, alta 140 / Finestra della camera: larga 92, alta 150»")
CERCA = ("pc_file_guarda", '{"azione": "cerca", "cerca": "finestre misure tende"}', TROVATO)
LETTO = {"fatti_pc": [CERCA], "documenti_letti": {"Documenti/Varie/appunti martedì.docx": APPUNTI}}
RIGA = "Il documento è «appunti martedì.docx» e sta in «Documenti / Varie».\n\n"

ver(D.dillo(LETTO, RISPOSTA, CHIESTO) == RIGA + RISPOSTA, "il caso vero: nome e cartella in cima", D.dillo(LETTO, RISPOSTA, CHIESTO)[:200])
ver(D.dillo({"fatti_pc": [CERCA]}, RISPOSTA, CHIESTO) == RIGA + RISPOSTA, "senza averlo aperto: la riga della ricerca da cui vengono quei numeri", D.dillo({"fatti_pc": [CERCA]}, RISPOSTA, CHIESTO)[:200])
ver(D.dillo(LETTO, RIGA + RISPOSTA, CHIESTO) == RIGA + RISPOSTA, "una volta sola")
BENE = "Il foglio è «appunti martedì», nella cartella Varie dei Documenti. La finestra della cucina è larga 118 cm."
ver(D.dillo(LETTO, BENE, CHIESTO) == BENE, "lo dice gia': com'era")
ver(D.dillo(LETTO, "Si chiama appunti martedì. La cucina è larga 118 cm.", CHIESTO).startswith(RIGA), "dice il nome e non dove: si aggiunge")
ver(D.dillo(LETTO, RISPOSTA, "Quanto è larga la finestra della cucina? Sta negli appunti di martedì") == RISPOSTA, "non ha chiesto dov'e': com'era")
ver(D.dillo({"documenti_letti": LETTO["documenti_letti"]}, RISPOSTA, CHIESTO) == RISPOSTA, "non ha cercato niente: com'era")
ver(D.dillo({"fatti_pc": [CERCA], "documenti_letti": {"Documenti/a.txt": APPUNTI, "Documenti/b.txt": APPUNTI}}, RISPOSTA, CHIESTO) == RISPOSTA, "due documenti uguali: non si sa quale, zitto")
ver(D.dillo(LETTO, "Non l'ho trovato: come si chiamava?", CHIESTO) == "Non l'ho trovato: come si chiamava?", "la risposta non viene da nessun documento: com'era")
for chiesto, inizio in (("I can't find the sheet with the window measurements. Tell me where it is and how wide the kitchen one is.", "The document is “appunti martedì.docx”"), ("Ich finde den Zettel mit den Maßen nicht mehr. In welchem Ordner liegt er?", "Das Dokument heißt „appunti martedì.docx“"),
                        ("Je ne trouve plus le document avec les mesures, dis-moi où il est.", "Le document s’appelle « appunti martedì.docx »"), ("No encuentro el documento de las medidas. ¿Dónde lo puse?", "El documento se llama «appunti martedì.docx»"),
                        ("Não encontro o documento das medidas. Onde o guardei?", "O documento chama-se «appunti martedì.docx»"), ("In che cartella sta il contratto?", "Il documento è"), ("dov'è finita quella fattura del gas?", "Il documento è"), ("Dove l'ho salvato?", "Il documento è")):
    ver(D.dillo(LETTO, RISPOSTA, chiesto).startswith(inizio), f"«{chiesto[:50]}»", D.dillo(LETTO, RISPOSTA, chiesto)[:120])
for chiesto in ("Dov'è la farmacia più vicina?", "Dove si trova il ristorante?", "Non mi ricordo il compleanno di Rosa", "Where is the nearest pharmacy?", "Trovami i documenti di dicembre e fanne una copia", "Non trovo le chiavi", ""):
    ver(D.dillo(LETTO, RISPOSTA, chiesto) == RISPOSTA, f"non parla di un documento perso: «{chiesto[:40]}»")
for s in ({}, {"fatti_pc": [("x", None, None)]}, {"fatti_pc": [CERCA], "documenti_letti": {"solo.txt": APPUNTI}}):
    ver(D.dillo(s, RISPOSTA, CHIESTO) in (RISPOSTA, RIGA + RISPOSTA), f"dati a meta': {str(s)[:40]}")
ver(D.dillo(LETTO, None, CHIESTO) is None and D.dillo(LETTO, "", None) == "", "senza risposta: niente")
t0 = time.time()
D.dillo({"fatti_pc": [("a", '"cerca"', "- x" * 60_000)] * 5, "documenti_letti": {str(i): "parola lunga " * 400 for i in range(40)}}, "parola " * 3000, "non trovo più il foglio " * 200)
ver(time.time() - t0 < 1.5, "svelta", f"{time.time() - t0:.2f} s")

# ---- la richiesta intera
pulita()
(DOC / "Varie").mkdir()
(DOC / "Varie" / "appunti martedì.docx").write_bytes(documenti.crea("word", "", [{"testo": APPUNTI}])[1])
(DOWN / "catalogo tende 2026.txt").write_text("Tende Verdolini - Catalogo 2026\nCome prendere le misure: si misura la finestra da muro a muro", encoding="utf-8")
r, v = jack(CHIESTO, [("pc_file_leggi", {"azione": "cerca", "cerca": "finestre misure tende"})], [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Varie/appunti martedì.docx"]})], RISPOSTA)
ver(r["reply"].startswith("Il documento è «appunti martedì.docx» e sta in «Documenti / Varie».") and "118" in r["reply"] and len(v) == 3, "nella risposta vera, senza un'altra domanda all'AI", (r["reply"][:200], len(v)))
fine()
