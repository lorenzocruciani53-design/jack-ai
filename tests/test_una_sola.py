"""«La fattura Bellini in Pagate» e' una fattura sola: le altre non le ha nominate nessuno. E «È nei Documenti, in Fatture» dice dov'e' adesso, non dove va (app/in_ordine.py, 26/12/2026).
Prima ogni «la fattura Bellini» diventava la regola «le fatture»: sotto l'elenco c'era gia' pronta la chiamata che portava nelle Pagate anche «fattura Marchetti febbraio.txt»."""
from casa_finta import CHIESTE, DOC, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import in_ordine as O

FILE = ["fattura Bellini gennaio.txt", "fattura Marchetti febbraio.txt", "contratto Verdolini.pdf", "contratto Orsini.pdf", "bolletta luce.pdf", "bolletta gas.pdf", "gatto.jpg", "cane 3.jpg", "IMG_1.jpg", "fattura 118.pdf", "ricevuta dentista.pdf", "note.txt"]
FATTURE, CONTRATTI, BOLLETTE = [f for f in FILE if f.startswith("fattura")], [f for f in FILE if f.startswith("contratto")], [f for f in FILE if f.startswith("bolletta")]


def divise(detto, piano, dubbi=(), file=FILE, testi=None, cartella="Desktop/Vari"):
    r = O.dividi(detto, file, testi, cartella=cartella)
    ver({c: sorted(ff) for c, ff in r["piano"].items()} == {c: sorted(ff) for c, ff in piano.items()} and sorted(r["dubbi"]) == sorted(dubbi), detto, r)
    return r


# ---- una sola: le altre restano fuori
divise("Sposta il contratto Verdolini in Archivio e la fattura Bellini in Pagate.", {"Archivio": ["contratto Verdolini.pdf"], "Pagate": ["fattura Bellini gennaio.txt"]})
divise("La fattura di febbraio in Pagate, il resto in Varie.", {"Pagate": ["fattura Marchetti febbraio.txt"], "Varie": [f for f in FILE if f != "fattura Marchetti febbraio.txt"]})
divise("La fattura 118 in Pagate e la bolletta della luce in Casa.", {"Pagate": ["fattura 118.pdf"], "Casa": ["bolletta luce.pdf"]})
divise("La ricevuta del dentista in Salute e la foto del cane in Animali.", {"Salute": ["ricevuta dentista.pdf"], "Animali": ["cane 3.jpg"]})
divise("Mettimi l'attestato di Bruni in Corsi e quell'elenco Orsini in Elenchi.", {"Corsi": ["attestato Bruni.pdf"], "Elenchi": ["elenco Orsini.pdf"]}, file=["attestato Bruni.pdf", "attestato Galli.pdf", "elenco Orsini.pdf", "elenco soci.pdf"])
# non si vede quale sia, o ce ne sono due: non si indovina
divise("Il contratto Bassetti in Archivio e le bollette in Bollette.", {"Bollette": BOLLETTE}, CONTRATTI)
divise("La fattura Bellini in Pagate e i contratti in Contratti.", {}, ["fattura Bellini gennaio.pdf", "fattura Bellini marzo.pdf"], ["fattura Bellini gennaio.pdf", "fattura Bellini marzo.pdf", "fattura Orsini.pdf"])
divise("La fattura Bellini in Pagate e i contratti in Contratti.", {"Pagate": ["fattura Bellini.pdf", "fattura Bellini.xml"]}, (), ["fattura Bellini.pdf", "fattura Bellini.xml", "fattura Orsini.pdf"])   # la stessa, in due formati
divise("La fattura Bellini in Pagate e i contratti in Contratti.", {"Pagate": ["fattura 13.pdf"]}, (), ["fattura 12.pdf", "fattura 13.pdf"], {"fattura 13.pdf": "Spett. Bellini Giorgio, fattura n. 13", "fattura 12.pdf": "Spett. Orsini"})   # sta scritto dentro

# ---- tante, ma dice di chi: quelle che portano il nome di un altro no. Quelle che non lo dicono restano da guardare
r = divise("Metti le fatture Bellini in Pagate e i contratti in Contratti.", {"Pagate": ["fattura Bellini gennaio.txt", "fattura 118.pdf"], "Contratti": CONTRATTI})
ver("fattura 118.pdf" in r["deboli"] and "fattura 118.pdf" not in r["sicuri"], "«fattura 118.pdf» puo' essere di Bellini: non e' sicura", r)
divise("Metti le foto del matrimonio di Elena in Matrimonio e i video in Video.", {"Matrimonio": ["matrimonio 3.jpg", "matrimonio elena 1.jpg"], "Video": ["torta.mp4"]}, (), ["matrimonio 3.jpg", "matrimonio elena 1.jpg", "matrimonio Sara 2.jpg", "torta.mp4"])

# ---- e quando parla di tutte non cambia niente
divise("Metti le fatture in Pagate e i contratti in Contratti.", {"Pagate": FATTURE, "Contratti": CONTRATTI})
divise("Le bollette in Casa e le ricevute in Casa.", {"Casa": [*BOLLETTE, "ricevuta dentista.pdf"]})   # due regole per la stessa cartella: contava solo l'ultima
divise("Dividi le foto della cartella Mare per anno, quelle col cane in Cane e quelle col gatto in Gatto", {"Cane": ["cane 3.jpg"], "Gatto": ["gatto.jpg"]}, (), ["cane 3.jpg", "gatto.jpg", "onda.jpg"], cartella="Immagini/Mare")
divise("Classe les factures dans Factures et les devis dans Devis.", {"Factures": ["facture Dupont.pdf"], "Devis": ["devis cuisine.pdf"]}, (), ["facture Dupont.pdf", "devis cuisine.pdf"])
divise("Ciao Jack, le fatture in Fatture e i contratti in Contratti", {"Fatture": ["fattura Verdolini.pdf"], "Contratti": ["contratto casa.pdf"]}, (), ["fattura Verdolini.pdf", "contratto casa.pdf"])
divise("Il materiale della gita in Gita e la musica in Musica.", {"Gita": ["programma gita.pdf", "gita mappa.pdf"], "Musica": ["coro.mp3", "banda.mp3"]}, (), ["programma gita.pdf", "gita mappa.pdf", "coro.mp3", "banda.mp3"])
divise("I contratti firmati in Archivio e le bolle in Bolle.", {"Archivio": ["contratto Verdolini.pdf", "contratto firmato Orsini.pdf"], "Bolle": ["bolla 12.pdf"]}, (), ["contratto Verdolini.pdf", "contratto firmato Orsini.pdf", "bolla 12.pdf"])
divise("I file sui corsi in Formazione e le foto dal cantiere in Cantiere.", {"Formazione": ["corso sicurezza.pdf"], "Cantiere": ["cantiere 1.jpg"]}, (), ["corso sicurezza.pdf", "cantiere 1.jpg", "suite.pdf"])

# «nei Documenti» e' un posto, e non i documenti: le copie dei ricordi finivano tutte in «Nonno» (26/12/2026)
for detto in ("Ho combinato un guaio con i ricordi di nonno Aldo: nel file, che sta nei Documenti dentro Nonno, ho cancellato dei capitoli. Poi sposta tutte le copie in una cartella Vecchie.",
              "Il file che sta nei Documenti in Nonno è rotto, sposta le copie in Vecchie.", "The file is in my Documents, in Nonno. Move the copies to Vecchie."):
    ver("Nonno" not in O.dividi(detto, ["ricordi 12 dicembre.txt", "ricordi di nonno Aldo.txt", "copia ricordi.txt"], cartella="Documenti/Altro")["piano"], f"e' dove sta: {detto}", O.regole(detto))
for detto, che in (("I documenti in Carte e le foto in Foto.", ["luce.pdf", "lettera.docx"]), ("I miei documenti mettili in Carte, le foto in Foto.", ["luce.pdf", "lettera.docx"]), ("Put my documents in Papers and the photos in Photos.", ["luce.pdf", "lettera.docx"])):
    ver(set(O.dividi(detto, [*che, "gita.jpg"], cartella="Desktop/Vari")["sicuri"]) == {*che, "gita.jpg"}, f"i documenti: {detto}", O.dividi(detto, [*che, "gita.jpg"], cartella="Desktop/Vari"))

# ---- quelli «sicuri» li sposta l'app da sola: (la richiesta, i file, quelli che NON lo sono)
FATT = ["fattura Bellini.pdf", "fattura Marchetti.pdf", "fattura 2024 Orsini.pdf", "fattura 2025 Orsini.pdf", "fattura pagata Bassetti.pdf"]
CONT = ["contratto Verdolini.pdf", "contratto firmato Orsini.pdf", "contratto scaduto Bassetti.pdf"]
FOTO = ["IMG_1.jpg", "foto 2023 mare.jpg", "foto 2024 gita.jpg", "anna 1.jpg", "luca 1.jpg"]
for detto, file, no in (("Le fatture Bellini mettile in Pagate, i contratti in Contratti.", FATT, ["fattura Marchetti.pdf", "fattura 2024 Orsini.pdf"]), ("I contratti firmati spostali in Archivio, le bolle in Bolle.", CONT, ["contratto Verdolini.pdf", "contratto scaduto Bassetti.pdf"]),
                        ("In Archivio mettici i contratti firmati, in Bolle le bolle.", CONT, ["contratto Verdolini.pdf", "contratto scaduto Bassetti.pdf"]), ("Le fatture del 2025 in Nuove e i contratti in Contratti.", FATT, ["fattura Bellini.pdf", "fattura 2024 Orsini.pdf"]),
                        ("Le fatture del 2025 in Fatture 2025, quelle del 2024 in Fatture 2024.", FATT, ["fattura Bellini.pdf"]), ("Le foto del 2023 in Vecchie e quelle del 2024 in Nuove.", FOTO, ["IMG_1.jpg", "anna 1.jpg"]),
                        ("Le foto del 2024 mettile in Album e i PDF in Carte.", FOTO, ["IMG_1.jpg", "foto 2023 mare.jpg", "anna 1.jpg"]), ("I contratti scaduti in Archivio, gli altri in Contratti.", CONT, ["contratto Verdolini.pdf", "contratto firmato Orsini.pdf"]),
                        ("I contratti in Contratti tranne quello di Orsini, le fatture in Fatture.", CONT, ["contratto firmato Orsini.pdf"]), ("Le fatture non pagate in Da pagare e i contratti in Contratti.", FATT, FATT), ("Le fatture ancora da pagare in Da pagare, i contratti in Contratti.", FATT, FATT),
                        ("Tutte le fatture tranne quelle di Orsini in Clienti, i contratti in Contratti.", FATT, ["fattura 2024 Orsini.pdf", "fattura 2025 Orsini.pdf"]), ("Le foto più vecchie in Vecchie, le altre in Nuove.", FOTO, FOTO), ("Le foto senza Anna in Altre e i PDF in Carte.", FOTO, FOTO),
                        ("Le fatture sopra i mille euro in Grandi, le altre in Piccole.", FATT, FATT), ("Le ultime tre fatture in Nuove, i contratti in Contratti.", FATT, FATT), ("Le fatture che mi hai fatto vedere ieri in Pagate, i contratti in Contratti.", FATT, FATT),
                        ("Metti due fatture in Prova e i contratti in Contratti.", FATT, FATT), ("Metti una fattura in Prova e i contratti in Contratti.", FATT, FATT), ("Metti qualche foto in Prova e i PDF in Carte.", FOTO, FOTO),
                        ("Put the 2025 invoices in New and the contracts in Contracts.", ["invoice 2024 Smith.pdf", "invoice Smith.pdf"], ["invoice 2024 Smith.pdf", "invoice Smith.pdf"]), ("Put the unpaid invoices in To pay and the contracts in Contracts.", ["invoice Smith.pdf"], ["invoice Smith.pdf"]),
                        ("Les factures de 2025 dans Nouvelles et les contrats dans Contrats.", ["facture 2024 Dupont.pdf", "facture Dupont.pdf"], ["facture 2024 Dupont.pdf", "facture Dupont.pdf"]),
                        ("Die Rechnungen von 2025 in Neu und die Verträge in Verträge.", ["Rechnung 2024 Huber.pdf", "Rechnung Huber.pdf"], ["Rechnung 2024 Huber.pdf", "Rechnung Huber.pdf"])):
    r = O.dividi(detto, file, cartella="Desktop/Vari")
    ver(not set(r["sicuri"]) & set(no), f"non e' sicura: {detto}", [f for f in r["sicuri"] if f in no])
# e questi si'
for detto, file in (("Le 12 fatture in Fatture e i 5 contratti in Contratti.", ["fattura 1.pdf", "contratto a.pdf"]), ("Le foto non sono in ordine: mettile in Foto. I PDF in Carte.", ["gita.jpg", "luce.pdf"]), ("Le foto mettile in Foto, i PDF spostali in Carte.", ["gita.jpg", "luce.pdf"]),
                    ("Vorrei che le foto andassero in Foto e i PDF in Carte.", ["gita.jpg", "luce.pdf"]), ("Le fatture del 2025 in Nuove e i contratti in Contratti.", ["fattura 2025 Orsini.pdf", "contratto a.pdf"]), ("Le foto del 2024 in Album e i PDF in Carte.", ["foto 2024 gita.jpg", "IMG_20240811.jpg", "luce.pdf"]),
                    ("Le scarpine le voglio per conto loro in Neonato e gli schemi in Schemi.", ["scarpine rosa.pdf", "schema borsa.pdf"]), ("Le fatture Bellini mettile in Pagate, i contratti in Contratti.", ["fattura Bellini.pdf", "contratto a.pdf"]),
                    ("Tutte le foto in Foto, tutti i PDF in Carte.", ["gita.jpg", "luce.pdf"]), ("Put all the photos in Photos and the 3 PDFs in Papers.", ["trip.jpg", "power.pdf"])):
    r = O.dividi(detto, file, cartella="Desktop/Vari")
    ver(set(r["sicuri"]) == set(file), f"sicuri: {detto}", r)
ver(set(O.dividi("Le foto del 2024 in Foto e i PDF in Carte.", ["IMG_1.jpg", "luce.pdf"], cartella="Immagini/Gita 2024")["sicuri"]) == {"IMG_1.jpg", "luce.pdf"}, "l'anno e' nel nome della cartella: sono tutte del 2024")

# ---- la richiesta intera: due file, e gli altri non si toccano
for detto in ("Nella cartella Vari, sul desktop, sposta il contratto Verdolini in Archivio e la fattura Bellini in Pagate.", "Sul desktop c'è la cartella Vari: la fattura Bellini mettila in Pagate, il contratto Verdolini in Archivio. Il resto lascialo lì."):
    pulita()
    d = SC / "Vari"
    d.mkdir()
    for f in FILE:
        (d / f).write_text(f, encoding="utf-8")
    r, volte = jack(detto, [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Vari"})], "Fatto: la fattura Bellini in Pagate e il contratto Verdolini in Archivio.")
    dove = {f.name: f.parent.name for f in d.rglob("*") if f.is_file() and f.parent != d}
    ver(dove == {"fattura Bellini gennaio.txt": "Pagate", "contratto Verdolini.pdf": "Archivio"}, f"due e basta: {detto[:70]}", (dove, [c for c in CHIESTE if c.get("azione") == "sposta"]))

# ---- dove sta adesso non e' dove va
for si, che in ((1, " È nei Documenti, "), (1, "Nei Documenti, "), (1, " sono nei Documenti, cartella Presepi, "), (1, " Adesso le trovi tutte "), (1, " Stanno "), (1, "E' sul desktop, "), (1, " Sta nei Documenti, "), (1, "It is "), (1, " Sono tutti nella cartella Vacanze, "),
                (0, "Nei Documenti le foto "), (0, "Nei Documenti, le foto "), (0, "Le foto stanno "), (0, " e i PDF "), (0, "Nella cartella Casa le bollette "), (0, " Sono fatture, "), (0, "le foto nelle Immagini mettile "), (0, "È tutto da sistemare: i conti "),
                (0, " Sono nei Documenti, i contratti ")):
    ver(bool(O._DOVE_SONO.search(che)) == bool(si), f"{'dove sta' if si else 'dice che cosa'}: «{che.strip()}»")
for detto, giuste in (("Mettimi la fattura Bellini in una cartella Pagate nei Documenti, non in quella delle fatture. È nei Documenti, in Fatture.", ["Pagate"]), ("La bolletta Enel di marzo l'ho pagata: spostala in Pagate. Sono nei Documenti, in Bollette.", ["Pagate"]),
                      ("Il contratto Verdi, quello con la firma, mettilo sul desktop. Sta nei Documenti, in Contratti.", []), ("Nei Documenti, in Clienti, metti un file leggimi.txt con scritto: ciao.", []),
                      ("Nei Documenti le foto in Foto e i PDF in Carte.", ["Foto", "Carte"]), ("Nei Documenti, le foto in Foto e i PDF in Carte.", ["Foto", "Carte"])):
    ver([r["in"] for r in O.regole(detto)] == giuste, f"va in {giuste}: {detto[:90]}", O.regole(detto))
ver(not O.vuole("Mettimi la fattura Bellini in una cartella Pagate nei Documenti, non in quella delle fatture. È nei Documenti, in Fatture."), "un file solo non e' una cartella da dividere")

# ---- testi enormi
for grande in ("la fattura Bellini 12 in Pagate e " * 3000, "È nei " + "a" * 60000, "Nei " + "x' " * 20000, "la fattura " * 9000 + "in Pagate"):
    t = time.perf_counter()
    O.dividi(grande, FILE, cartella="Desktop/Vari")
    ver(time.perf_counter() - t < 1.5, f"in fretta: {grande[:30]}…", round(time.perf_counter() - t, 2))
assert DOC
fine()
