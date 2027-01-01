"""«Di ogni capitolo lasciami solo l'ultima versione» (1/1/2027): l'AI teneva quella che si chiama «definitivo», anche se era la piu' vecchia. Le date le guarda il programma."""
import datetime
import os

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import ultima_versione as U

FILE = {"cap 1 DEFINITIVO.docx": (11, 15), "capitolo 1 corretto da Ines.docx": (12, 2), "capitolo 1.docx": (11, 10), "capitolo 2 definitivo.docx": (11, 20), "capitolo 2.docx": (12, 3), "cap 3 - Copia.docx": (12, 8), "cap 3.docx": (12, 5), "quarto capitolo.docx": (12, 9), "cap 4.docx": (12, 1),
        "capitolo 10.docx": (12, 18), "cap. 10 finale nuovo.docx": (12, 12), "personaggi.docx": (10, 4)}


def cartella():
    pulita()
    (DOC / "Romanzo").mkdir(parents=True)
    for n, (m, g) in FILE.items():
        p = DOC / "Romanzo" / n
        p.write_bytes(n.encode())
        t = datetime.datetime(2026, m, g, 20, 0).timestamp()
        os.utime(p, (t, t))


def qui(dove="Romanzo"):
    return {p.name: p.read_bytes().decode() for p in (DOC / dove).glob("*.docx")} if (DOC / dove).is_dir() else {}


TIENI = "Nella cartella Romanzo dei Documenti di ogni capitolo ci sono più versioni: mi lasci lì solo l'ultima di ognuno, e la chiami Capitolo 1, Capitolo 2 e così via? Le altre versioni spostale in una cartella Vecchie."
ELENCA = ("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Romanzo"})
SPOSTA = lambda *f: ("pc_file_cambia", {"azione": "sposta", "file": list(f), "cartella": "Documenti/Romanzo", "in": "Documenti/Romanzo/Vecchie"})  # noqa: E731
RINOMINA = lambda d: ("pc_file_cambia", {"azione": "rinomina", "cartella": "Documenti/Romanzo", "file": list(d), "nomi": list(d.values())})  # noqa: E731

for t, si in ((TIENI, True), ("tieni solo la versione più recente di ogni preventivo", True), ("keep only the latest version of each chapter", True), ("apri l'ultima fattura", False), ("di ogni capitolo fammi un riassunto", False), ("l'ultima settimana di ogni mese controlla le bollette", False)):
    ver(U.vuole(t) == si, f"{'la vuole' if si else 'parla d altro'}: {t[:60]}")
for nome, cosa in (("cap. 10 finale nuovo.docx", "capitolo 10"), ("quarto capitolo.docx", "capitolo 4"), ("capitolo 1 corretto da Lea.docx", "capitolo 1"), ("cap 3 - Copia.docx", "capitolo 3"), ("Capitolo 02 v3.docx", "capitolo 2"), ("preventivo Bassi (2).pdf", "preventivo bassi"), ("preventivo Bassi def.pdf", "preventivo bassi"),
                   ("definitivo.docx", ""), ("IMG 2027.jpg", "img 2027")):
    ver(U._che_cosa(nome)[0] == cosa, f"che cosa è: {nome}", U._che_cosa(nome))

cartella()
r, volte = jack(TIENI, [ELENCA], [SPOSTA("cap 1 DEFINITIVO.docx", "capitolo 1.docx", "cap 3.docx", "cap 4.docx", "cap. 10 finale nuovo.docx")], [SPOSTA("capitolo 2.docx")], [SPOSTA("capitolo 2 definitivo.docx")],
                [RINOMINA({"capitolo 1 corretto da Ines.docx": "Capitolo 1.docx", "capitolo 2.docx": "Capitolo 2.docx", "cap 3 - Copia.docx": "Capitolo 3.docx", "quarto capitolo.docx": "Capitolo 4.docx", "capitolo 10.docx": "Capitolo 10.docx"})], "Fatto: in Romanzo c'è l'ultima versione di ogni capitolo.")
detto = "\n".join(str(m.get("content")) for v in volte for m in v)
ver("di ogni cosa qual e' l'ultima versione" in detto and "«capitolo 2.docx» (3/12/2026 20:00)" in detto, "sotto all'elenco c'è scritto qual è l'ultima", detto[:900])
ver("NON FATTO" in detto and "«capitolo 2.docx» (3/12/2026" in detto, "sta per mettere via la più nuova: si ferma")
ver(qui().get("Capitolo 2.docx") == "capitolo 2.docx" and "capitolo 2 definitivo.docx" in qui("Romanzo/Vecchie") and len(qui()) == 6, "alla fine resta quella giusta", (qui(), qui("Romanzo/Vecchie")))

cartella()
r, volte = jack(TIENI, [ELENCA], [RINOMINA({"capitolo 2 definitivo.docx": "Capitolo 2 finito.docx"})], "Fatto.")
ver("capitolo 2 definitivo.docx" in qui() or any("NON FATTO" in str(m) for v in volte for m in v), "dare il nome buono alla vecchia: si ferma", qui())
cartella()
r, volte = jack(TIENI, [ELENCA], [SPOSTA("cap 1 DEFINITIVO.docx", "capitolo 1.docx")], "Fatto.")
ver({"cap 1 DEFINITIVO.docx", "capitolo 1.docx"} <= set(qui("Romanzo/Vecchie")), "le vecchie giuste si spostano senza domande", qui("Romanzo/Vecchie"))

cartella()
CONSEGNA = "Nella cartella Romanzo metti l'ultima versione di ogni capitolo in una cartella Consegna."
copia = lambda *f: ("pc_file_cambia", {"azione": "copia", "file": list(f), "cartella": "Documenti/Romanzo", "in": "Documenti/Romanzo/Consegna"})  # noqa: E731
r, volte = jack(CONSEGNA, [ELENCA], [copia("capitolo 1 corretto da Ines.docx", "capitolo 2.docx", "cap 3 - Copia.docx", "quarto capitolo.docx", "capitolo 10.docx")], "Fatto.")
ver(len(qui("Romanzo/Consegna")) == 5, "qui vanno via le ultime, ed è giusto", qui("Romanzo/Consegna"))
cartella()
r, volte = jack(CONSEGNA, [ELENCA], [copia("capitolo 2 definitivo.docx")], [copia("capitolo 2.docx")], "Fatto.")
ver(set(qui("Romanzo/Consegna")) == {"capitolo 2.docx"}, "la vecchia al posto dell'ultima: si ferma, e poi va quella giusta", qui("Romanzo/Consegna"))
cartella()
r, volte = jack("Nella cartella Romanzo sposta capitolo 2.docx in una cartella Vecchie", [ELENCA], [SPOSTA("capitolo 2.docx")], "Fatto.")
ver(set(qui("Romanzo/Vecchie")) == {"capitolo 2.docx"}, "se dice lui quale, si fa", qui("Romanzo/Vecchie"))
fine()
