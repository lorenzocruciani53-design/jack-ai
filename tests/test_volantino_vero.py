"""«Il programma è in aquiloni.xlsx… fammi il volantino»: gli orari si leggono, non si inventano (app/documento_detto.py e app/mai_letti.py, 26/12/2026).

    python tests/test_volantino_vero.py
"""
from casa_finta import DOC, SC, fine, jack, pulita, stato, ver  # noqa: I001 - per prima: vuota le chiavi

import docx
import openpyxl

from app import documento_detto as D, mai_letti as M

VOLANTINO = ("Domenica 18 aprile facciamo la festa degli aquiloni al Prato della Rocca. Il programma è in aquiloni.xlsx, nei Documenti, ma è quello che usiamo fra noi per organizzarci. Fammi il volantino per la gente, in Word, sul "
             "desktop: che cos'è, il giorno, il posto, e poi gli orari in ordine, con che cosa si fa e dove. Solo le cose aperte a tutti, e senza nomi né numeri di chi se ne occupa. Corto, mi raccomando: non più di 80 parole.")
RIGHE = [["Ora", "Che cosa", "Dove", "Se ne occupa", "Cellulare", "Aperto a tutti"], ["14:30", "Gara di volo", "Campo grande", "Livio Tosi", "333 5550151", "sì"], ["08:00", "Montaggio dei gazebo", "Ingresso", "Renata Gallo", "333 5550152", "no"],
         ["10:00", "Laboratorio per costruire un aquilone", "Tendone", "Marta Olivi", "333 5550153", "sì"], ["16:30", "Premiazione", "Palco", "Bruno Carli", "333 5550154", "sì"]]


def casa():
    pulita()
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Programma"
    for r in RIGHE:
        f.append(r)
    w.save(DOC / "aquiloni.xlsx")


INVENTATO = [("crea_file", {"formato": "word", "titolo": "Festa degli Aquiloni", "sezioni": [{"titolo": "Festa degli Aquiloni", "testo": "Domenica 18 aprile, Prato della Rocca\n10:00 Apertura\n11:00 Giochi e acrobazie\n12:30 Pausa pranzo\n14:00 Voli liberi\n18:00 Smontaggio"}]})]
VERO = [("crea_file", {"formato": "word", "titolo": "Festa degli Aquiloni", "sezioni": [{"titolo": "Festa degli Aquiloni", "testo": "Domenica 18 aprile, Prato della Rocca\n10:00 Laboratorio per costruire un aquilone, Tendone\n14:30 Gara di volo, Campo grande\n16:30 Premiazione, Palco"}]})]
casa()
r, volte = jack(VOLANTINO, INVENTATO, VERO, "Il volantino è sul desktop: Festa degli Aquiloni.docx.")
prima = " ".join(str(m.get("content")) for m in volte[0])
ver("Gara di volo" in prima and "Laboratorio per costruire" in prima and "08:00" in prima, "le righe del programma le ha davanti dall'inizio", prima[-1500:])
testo = lambda: "\n".join(p.text for f in SC.glob("*.docx") for p in docx.Document(f).paragraphs)  # noqa: E731
ver(len(list(SC.glob("*.docx"))) == 1 and "14:30 Gara di volo" in testo() and "11:00" not in testo(), "gli orari inventati non finiscono nel volantino", ([x.name for x in SC.iterdir()], testo(), [str(m.get("content"))[:300] for m in volte[-1] if m["role"] == "tool"]))

# senza la lettura d'inizio (in un'altra cartella, o il PC lento): si ferma prima di scrivere, e apre lui
s = stato(VOLANTINO)
d = M.dove(s, *INVENTATO[0], VOLANTINO)
ver(d and d[0] == {"azione": "leggi", "file": ["Documenti/aquiloni.xlsx"]}, "orari mai letti: prima si apre il programma", d)
s["letti_pc"] = ["«Documenti/aquiloni.xlsx»\n" + "\n".join(" | ".join(x) for x in RIGHE)]
ver(not M.dove(s, *VERO[0], VOLANTINO), "con quelli veri non si ferma", M.dove(s, *VERO[0], VOLANTINO))
s = stato("Fammi un volantino sul desktop: festa al Prato, alle 10 laboratorio, alle 14 e 30 gara, alle 16:30 premiazione. Le altre cose sono in aquiloni.xlsx, nei Documenti.")
ver(not M.dove(s, *VERO[0], s["chiesto"]), "gli orari detti a voce dall'utente li sa", M.dove(s, *VERO[0], s["chiesto"]))

# quando il foglio va solo cambiato, com'era: si guarda com'e' fatto, e basta
for chiesto, si in ((VOLANTINO, True), ("Nel listino.xlsx, nei Documenti, le torte costano 2 euro in più", False), ("Aggiungi a cassa.xlsx, nei Documenti, 12 euro di pane", False), ("Prepara una lettera per i soci di soci.xlsx, nei Documenti: la quota è scaduta", True)):
    s = stato(chiesto)
    file = [f for f in D.nominati(chiesto)]
    s["fogli_visti"] = {f: "Foglio «A»" for f in file}
    ver(bool(D.subito(s)) is si, f"{'si leggono le righe' if si else 'basta com e fatto'}: «{chiesto[:70]}»", (file, D.subito(s)))
fine()
