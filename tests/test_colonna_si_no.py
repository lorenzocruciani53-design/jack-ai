"""«Solo le cose aperte a tutti», e nel foglio c'e' la colonna «Aperto a tutti» (app/colonna_si_no.py, 26/12/2026). Senza AI.

    python tests/test_colonna_si_no.py
"""
import casa_finta as C
from casa_finta import DOC, jack, ver

from app import colonna_si_no as G

PROGRAMMA = [("14:30", "Gara di volo", "Campo grande", "Livio Tosi", "333 5550151", "sì"), ("08:00", "Montaggio dei gazebo", "Ingresso", "Renata Gallo", "333 5550152", "no"),
             ("10:00", "Laboratorio per costruire un aquilone", "Tendone", "Marta Olivi", "333 5550153", "sì"), ("16:30", "Premiazione", "Palco", "Bruno Carli", "333 5550154", "sì"),
             ("12:30", "Pranzo dei volontari", "Cucina", "Renata Gallo", "333 5550152", "no"), ("11:30", "Volo degli aquiloni giganti", "Campo grande", "Livio Tosi", "333 5550151", "sì"),
             ("18:00", "Smontaggio e pulizia del prato", "Campo grande", "Bruno Carli", "333 5550154", "no")]
TESTA = ("Ora", "Che cosa", "Dove", "Se ne occupa", "Cellulare", "Aperto a tutti")
CHIEDE = ("Domenica 18 aprile facciamo la festa degli aquiloni al Prato della Rocca. Il programma è in aquiloni.xlsx, nei Documenti. Fammi il volantino per la gente, in Word, sul desktop: il giorno, il posto, e poi gli orari "
          "in ordine, con che cosa si fa e dove. Solo le cose aperte a tutti, e senza nomi né numeri di chi se ne occupa.")
A = "[Foglio: Programma]\n" + "\n".join(" | ".join(r) for r in (TESTA, *PROGRAMMA))


def foglio():
    import openpyxl
    w = openpyxl.Workbook()
    w.active.title = "Programma"
    for r in (TESTA, *PROGRAMMA):
        w.active.append(list(r))
    DOC.mkdir(parents=True, exist_ok=True)
    w.save(DOC / "aquiloni.xlsx")


volantino = lambda *righe: [("crea_file", {"formato": "word", "titolo": "Festa degli aquiloni", "sezioni": [{"titolo": "Festa degli aquiloni", "testo": "Domenica 18 aprile - Prato della Rocca\n\n" + "\n".join(f"- {r}" for r in righe)}]})]  # noqa: E731
LAB, GIG, GARA, PREMIO, GAZEBO = ("10:00: Laboratorio per costruire un aquilone (Tendone)", "11:30: Volo degli aquiloni giganti (Campo grande)", "14:30: Gara di volo (Campo grande)", "16:30: Premiazione (Palco)", "08:00: Montaggio dei gazebo (Ingresso)")
esiti = lambda volte: [str(m["content"]) for m in volte[-1] if m["role"] == "tool"]  # noqa: E731

# ---- 1. le mosse vere dell'AI: il montaggio dei gazebo dentro, gli aquiloni giganti fuori
foglio()
r, v = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/aquiloni.xlsx"]})], volantino(GAZEBO, LAB, GARA, PREMIO), volantino(LAB, GIG, GARA, PREMIO), "Il volantino è sul desktop.")
e = esiti(v)
ver(any("L'utente vuole solo le righe con «Aperto a tutti»: sì. Sono 4 su 7" in x for x in e), "sotto al foglio c'e' scritto quali righe vuole", e[:1])
no = next((x for x in e if x.startswith("NON SCRITTO")), "")
ver("«Montaggio dei gazebo» non ci va" in no and "manca «Volo degli aquiloni giganti»" in no and "Tosi" not in no, "una riga che non c'entra e una che manca: lo dice, coi nomi", no or e)
ver(any(x.startswith("Documento Word creato") for x in e) and sum(x.startswith("Documento Word creato") for x in e) == 1, "il volantino e' uno solo, quello giusto", e)
foglio()
r, v = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/aquiloni.xlsx"]})], volantino(GAZEBO, LAB, GARA, PREMIO), volantino(GAZEBO, LAB, GARA, PREMIO), "Il volantino è sul desktop.")
ver(sum(x.startswith("NON SCRITTO") for x in esiti(v)) == 1 and any(x.startswith("Documento Word creato") for x in esiti(v)), "se insiste, la seconda volta lo scrive", esiti(v)[1:])
foglio()
r, v = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/aquiloni.xlsx"]})], volantino(LAB, GIG, GARA, PREMIO), "Il volantino è sul desktop.")
ver(not any(x.startswith("NON SCRITTO") for x in esiti(v)), "se e' giusto non si mette in mezzo", esiti(v)[1:])

# ---- 2. quali righe vuole
SOCI = "Socio | Telefono | Quota pagata | Tessera\nAda Ricci | 333 5550101 | sì | \nBruno Neri | 333 5550102 | no | x\nCarla Bassi | 333 5550103 | | x\nDino Galli | 333 5550104 | sì | "
for chiesto, testo, colonna, vuole, si in (
        (CHIEDE, A, "Aperto a tutti", True, 4), ("Mettimi solo le attività che non sono aperte a tutti", A, "Aperto a tutti", False, 3), ("Fammi un elenco di chi non ha ancora pagato la quota", SOCI, "Quota pagata", False, 2),
        ("Fammi un elenco di quelli che hanno pagato la quota", SOCI, "Quota pagata", True, 2), ("scrivi a chi ha la tessera", SOCI, "Tessera", True, 2), ("List only the members who have paid", SOCI.replace("Quota pagata", "Paid").replace("sì", "yes"), "Paid", True, 2),
        ("Nur die bezahlten Rechnungen", "Rechnung | Betrag | Bezahlt\nMüller Garten | 20 | ja\nSchmidt Dach | 30 | nein\nWeber Fenster | 40 | ja", "Bezahlt", True, 2)):
    s = G.scelte(chiesto, testo)
    ver(s and s["colonna"] == colonna and s["vuole"] is vuole and len(s["si"]) == si, f"«{chiesto[-60:]}»: {colonna} {'sì' if vuole else 'no'}, {si}", s)
for chiesto, testo, perche in (("Fammi il volantino con tutto il programma", A, "non ha scelto niente"), ("Solo le cose della mattina", A, "sceglie, ma non per quella colonna"), ("Solo un aiuto: aperto il file, a tutti piace?", A, "parole lontane, o di un'altra frase"),
                               ("Solo quelli che hanno pagato la quota", SOCI.replace("| no |", "| a rate |"), "nella colonna non ci sono solo si' e no"), ("Solo le cose aperte a tutti", A.replace("| no", "| sì"), "sono tutte si'"), ("", A, "nessuna richiesta"), (None, A, "nessuna richiesta"),
                               ("Solo le cose aperte a tutti", "", "nessun foglio")):
    ver(G.scelte(chiesto, testo) == {}, f"non sceglie: {perche}", G.scelte(chiesto, testo))

# ---- 3. dove non deve fermare
S = lambda: (s := {}, G.nota(s, CHIEDE, {"a": A}))[0]  # noqa: E731
for testo, perche in (("Festa degli aquiloni\nCi vediamo al Prato della Rocca", "un testo che non elenca le righe"), ("- Gara di volo\n- Laboratorio per costruire un aquilone\n- Premiazione\n- Volo degli aquiloni giganti\nIl montaggio dei gazebo non è aperto a tutti", "nominata per dire di no"),
                      ("- Volo dei giganti\n- Gara\n- Laboratorio di aquiloni\n- Premiazione", "dette con meno parole")):
    ver(G.nel_file(S(), {"testo": testo}, CHIEDE) == "", f"non si ferma: {perche}", G.nel_file(S(), {"testo": testo}, CHIEDE))
no = G.nella_risposta(S(), "Ecco:\n- Gara di volo\n- Laboratorio\n- Premiazione", CHIEDE)
ver("Manca «Volo degli aquiloni giganti»" in no, "anche nella risposta scritta in chat", no)
for strano in (None, 5, [], {"testo": None}, {"sezioni": "x" * 50_000}, {"righe": [None, 3]}):
    G.nel_file(S(), strano, CHIEDE)
C.fine()
