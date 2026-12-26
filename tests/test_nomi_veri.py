"""«Greta Sorrentino 2A.docx», e quel file non c'e' (26/12/2026): dopo una rinomina la risposta dice i nomi veri (app/nomi_veri.py). Senza AI."""
from casa_finta import DOC, R, fine, jack, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import fine_lavoro, nomi_veri as V, note_tradotte

NOMI = {"tema.docx": "Marchesi Viola 2B.docx", "tema (1).docx": "Ruggeri Matteo 2A.docx", "compito italiano.docx": "Sorrentino Greta 2A bis.docx", "italiano.docx": "Sorrentino Greta 2A.docx", "la mia estate.docx": "Ricci Samuele 2B.docx"}


def dopo():
    s = {}
    V.visti(s, {"testo": "In Documenti/Temi: 7 file\n- " + "\n- ".join([*NOMI, "traccia.docx", "Neri Ada.docx"])})
    V.segna(s, "rinomina", {"testo": "Rinominati in Documenti/Temi: 5, controllato. " + ", ".join(f"«{a}» → «{b}»" for a, b in NOMI.items()) + ". Per tornare com'era: azione «annulla».", "quanti": 5, "file": list(NOMI.values())})
    return s


# ---- a posto da solo: le stesse parole in un altro ordine, o il nome vecchio accanto
for risposta, giusta in (
        ("Fatto:\n- **Viola Marchesi 2B.docx**\n- **Greta Sorrentino 2A.docx**\n- **Greta Sorrentino 2A bis.docx**", "Fatto:\n- **Marchesi Viola 2B.docx**\n- **Sorrentino Greta 2A.docx**\n- **Sorrentino Greta 2A bis.docx**"),
        ("- compito italiano.docx → Greta Sorrentino 2A.docx\n- italiano.docx → Greta Sorrentino 2A.docx", "- compito italiano.docx → Sorrentino Greta 2A bis.docx\n- italiano.docx → Sorrentino Greta 2A.docx"),
        ("| Prima | Adesso |\n|---|---|\n| tema.docx | Viola Marchesi 2B.docx |", "| Prima | Adesso |\n|---|---|\n| tema.docx | Marchesi Viola 2B.docx |"),
        ("compito italiano.docx adesso si chiama Greta Sorrentino 2A.docx.", "compito italiano.docx adesso si chiama Sorrentino Greta 2A bis.docx."),
        ("«italiano.docx» è diventato «Sorrentino Greta 2A bis.docx».", "«italiano.docx» è diventato «Sorrentino Greta 2A.docx»."), ("tema.docx is now called Viola_Marchesi_2B.docx", "tema.docx is now called Marchesi Viola 2B.docx"),
        ("Adesso: Viola Marchesi 2B.docx, Matteo Ruggeri 2A.docx e Samuele Ricci 2B.docx.", "Adesso: Marchesi Viola 2B.docx, Ruggeri Matteo 2A.docx e Ricci Samuele 2B.docx.")):
    ver(V.corretta(dopo(), risposta) == giusta and V.nota(dopo(), risposta) == "", "a posto: " + risposta[:60].replace("\n", " "), (V.corretta(dopo(), risposta), V.nota(dopo(), risposta)))

# ---- non si sa quale: torna indietro una volta, e poi i nomi veri in fondo
for risposta in ("- **Greta Sorrentino 2A.docx**\n- **Greta Sorrentino 2A.docx**", "Adesso c'è «Greta Sorrentino.docx», e gli altri.", "Ecco i file: «Viola Marchesi 2B italiano.docx»."):
    ver(V.corretta(dopo(), risposta) == risposta and "sul computer un file con quel nome non c'e'" in V.nota(dopo(), risposta) and V.verita(dopo(), risposta).startswith("I nomi giusti, adesso, sono questi: «"), "da rifare: " + risposta[:60].replace("\n", " "), (V.corretta(dopo(), risposta), V.nota(dopo(), risposta)))
ver("«Sorrentino Greta 2A bis.docx», «Sorrentino Greta 2A.docx»" in V.verita(dopo(), "- Greta Sorrentino 2A.docx\n- Greta Sorrentino 2A.docx"), "li dice tutti e due", V.verita(dopo(), "- Greta Sorrentino 2A.docx\n- Greta Sorrentino 2A.docx"))

# ---- qui sta zitta
for risposta in ("tema.docx è diventato Marchesi Viola 2B.docx, e traccia.docx è rimasto com'era.", "Fatto: ho rinominato i cinque temi con cognome, nome e classe.", "Ho rinominato tutto. Neri Ada.docx c'era già.", "Neri Ada 2B.docx non esiste.",
                 "Di «uno.docx» non so qual è il cognome: lo chiamo «Viola Marchesi 2B.docx»?", "Vuoi che «Ricci Samuele 2B.docx» diventi «Samuele Ricci 2B.docx»?", "Il file «Greta Sorrentino.docx» non c'è, adesso è «Sorrentino Greta 2A.docx».", "«Marchesi…docx» e «Sorrentino Greta….docx» sono a posto.",
                 "Ho rinominato tema.docx - italiano.docx - la mia estate.docx.", "Ho messo tema.docx in archivio.zip.", "Li ho chiamati «[Cognome] [Nome] [Classe].docx».", "Ho rinominato Documenti/Temi/tema.docx in Documenti/Temi/Marchesi Viola 2B.docx.", "Ho creato «Greta 2A.docx».", "marchesi viola 2b.docx",
                 "I temi sono a posto. Nel foglio voti.xlsx ho aggiunto una riga.", "Ho letto traccia.docx: è tua, e non l'ho toccata.", "", "Come «Rossi Anna 2B.docx», per capirci."):
    ver(V.corretta(dopo(), risposta) == risposta and V.nota(dopo(), risposta) == "" and V.verita(dopo(), risposta) == "", "zitta: " + risposta[:70], (V.corretta(dopo(), risposta), V.nota(dopo(), risposta)))
for strana in (None, 7, ["a.docx"]):
    ver(V.corretta(dopo(), strana) == strana and V.nota(dopo(), strana) == "", "dati storti")
ver(V.corretta({}, "Viola Marchesi 2B.docx") == "Viola Marchesi 2B.docx" and V.nota({}, "Viola Marchesi 2B.docx") == "", "senza rinomine non dice niente")

# ---- che cosa si ricorda
s = {}
V.segna(s, "rinomina", {"testo": "«a.txt» → «b.txt», «b.txt» → «a.txt»", "quanti": 2, "file": ["b.txt", "a.txt"]})
ver(s["nomi_veri"]["da"] == {"a.txt": "b.txt", "b.txt": "a.txt"}, "due nomi scambiati", s)
s = dopo()
V.segna(s, "rinomina", {"testo": "«Marchesi Viola 2B.docx» → «Marchesi Viola 3B.docx»", "quanti": 1, "file": ["Marchesi Viola 3B.docx"]})
ver(s["nomi_veri"]["da"]["tema.docx"] == "Marchesi Viola 3B.docx" and V.corretta(s, "tema.docx → Viola Marchesi 2B.docx") == "tema.docx → Marchesi Viola 3B.docx", "rinominato due volte: vale l'ultimo", s["nomi_veri"])
V.segna(s, "rinomina", {"testo": "Si chiamano gia' cosi'", "quanti": 0, "file": []}), V.segna(s, "crea", {"testo": "Creato", "quanti": 1, "file": ["x.docx"]}), V.segna(s, "rinomina", None)
ver("x.docx" not in s["nomi_veri"]["ora"], "gli altri gesti non contano")
V.segna(s, "copia", {"testo": "Copiato 1 file", "quanti": 1, "file": ["Marchesi Viola 2B copia.docx"]}), V.segna(s, "unisci", {"testo": "Uniti in «Ricci Samuele tutti.docx»"})
r = "Ho fatto anche una copia, «Marchesi Viola 2B copia.docx», e «Ricci Samuele tutti.docx»."
ver(V.corretta(s, r) == r and V.nota(s, r) == "" and V.nota(s, "Adesso ci sono «Marchesi Viola 3B finale.docx» e gli altri.") != "", "una copia o un file nuovo ci sono davvero", V.nota(s, r))
V.segna(s, "annulla", {"quanti": 1})
ver("nomi_veri" not in s, "dopo «annulla» si ricomincia")
s = {}
V.segna(s, "sposta", {"testo": "Spostati 2", "quanti": 2, "file": ["fattura_12.pdf", "tema (2).docx"], "erano": ["fattura_12.pdf", "tema.docx"]})
ver(V.corretta(s, "Ho spostato Fattura 12.pdf in Fatture.") == "Ho spostato fattura_12.pdf in Fatture.", "anche dopo uno spostamento", V.corretta(s, "Ho spostato Fattura 12.pdf in Fatture."))

# ---- dentro a Jack: gli stessi controlli di fine lavoro, e la nota nella lingua della risposta
s = {**dopo(), "sul_pc": True, "messaggi": [], "rimandato": []}
storta = "Ecco i temi:\n- Greta Sorrentino 2A.docx\n- Greta Sorrentino 2A.docx"
no = fine_lavoro._CONTROLLI["nomi veri"](s, storta)
s["rimandato"].append("nomi veri")
ver("Riscrivi la risposta con questi" in no and fine_lavoro.la_verita(s, storta).endswith("I nomi giusti, adesso, sono questi: «Sorrentino Greta 2A bis.docx», «Sorrentino Greta 2A.docx»."), "torna indietro, e poi si dice in fondo", (no, fine_lavoro.la_verita(s, storta)))
ver(fine_lavoro.la_verita({**dopo(), "sul_pc": True, "messaggi": []}, "tema.docx → Viola Marchesi 2B.docx") == "tema.docx → Marchesi Viola 2B.docx", "a posto anche senza essere tornata indietro")
inglese = "I have renamed the files in your folder, here they are now, one after the other.\n\n" + V.verita(dopo(), storta)
ver(note_tradotte.nella_sua(inglese).endswith("The correct file names are now: “Sorrentino Greta 2A bis.docx”, “Sorrentino Greta 2A.docx”."), "in inglese la nota e' in inglese", note_tradotte.nella_sua(inglese))

pulita()
d = DOC / "Lettere"
d.mkdir(parents=True)
for n in ("lettera 1.txt", "lettera 2.txt"):
    (d / n).write_text("ciao", encoding="utf-8")
r, volte = jack("Nella cartella Lettere, nei Documenti, rinomina lettera 1.txt in Neri Ada banca.txt", [("pc_file_cambia", {"azione": "rinomina", "cartella": "Documenti/Lettere", "file": ["lettera 1.txt"], "nomi": ["Neri Ada banca.txt"]})], "Fatto: adesso si chiama «Ada Neri banca.txt».")
ver((d / "Neri Ada banca.txt").exists() and r["reply"] == "Fatto: adesso si chiama «Neri Ada banca.txt».", "una richiesta intera: la risposta dice il nome vero", (r["reply"], [p.name for p in d.iterdir()]))

# ---- testi enormi e strani
peggio = (0, "")
tanti = {}
V.segna(tanti, "sposta", {"quanti": 400, "file": [f"Fattura Rossi {i}.pdf" for i in range(400)], "erano": [f"Fattura Rossi {i}.pdf" for i in range(400)]})
for x in ("a.docx " * 4000, "«" * 30_000, "tema.docx → " * 2400, "Viola Marchesi 2B.docx, " * 1200, ".docx" * 6000, " " * 29_000 + ".docx", "a b " * 7000 + ".docx", "|" * 29_990 + ".pdf", "tema.docx" + "«" * 20_000 + "x.docx", "Rossi Fattura 3.pdf, " * 1400, "tema.docx" + "| " * 200 + "x.docx", "tema.docx " + "è in " * 60 + "x.docx"):
    for s in (dopo(), tanti):
        t = time.time()
        V.corretta(s, x), V.nota(s, x), V.verita(s, x), V.segna({}, "rinomina", {"testo": x, "quanti": 1, "file": [x]})
        peggio = max(peggio, (time.time() - t, x[:20]))
ver(peggio[0] < 1.5, "con risposte enormi resta svelto", peggio)
fine()
