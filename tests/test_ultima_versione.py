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

# ricontrollato l'1/1/2027: cose diverse che si chiamano quasi uguale, e cartelle dove va proprio l'ultima
ELENCO = lambda *f: f"PC1: Documenti/Libro (C:\\x): 1 cartella, {len(f)} file.\n" + "\n".join(f"- {n} — 12 KB, {d}/2026 20:00" for n, d in f)  # noqa: E731
for a, b in (("verbale 12-03-2026.docx", "verbale 15-04-2026.docx"), ("fattura 3.pdf", "fattura 3 bis.pdf"), ("lettera vecchia casa.docx", "lettera nuova casa.docx"), ("Foto (1).jpg", "Foto (2).jpg"), ("capitolo 1.docx", "capitolo 11.docx"), ("Rossi 2025.xlsx", "Rossi 2026.xlsx"), ("Anna.docx", "Di Anna.docx"), ("curriculum.docx", "curriculum.pdf")):
    ver(U.gruppi(ELENCO((a, "01/02"), (b, "03/02"))) == {}, f"sono due cose: {a}, {b}", U.gruppi(ELENCO((a, "01/02"), (b, "03/02"))))
ver(len(U.gruppi(ELENCO(("cap 1.docx", "01/02"), ("capitolo 1 def.docx", "03/02"), ("capitolo 1.pdf", "05/02"), ("capitolo 1 finale.pdf", "06/02")))) == 2, "lo stesso capitolo in Word e in PDF: due gruppi, e nessuno dei due sparisce")
for t in ("di ogni capitolo mi serve la versione più vecchia, non l'ultima", "Apri l'ultima versione di Word con ogni file", "di ogni capitolo l'ultima parola qual è?"):
    ver(not U.vuole(t), f"non vuole l'ultima versione: {t}")
LIBRO = ELENCO(("cap 1 DEFINITIVO.docx", "15/11"), ("cap 1 rivisto.docx", "02/12"), ("cap 1.docx", "01/11"), ("cap 2 finale.docx", "20/11"), ("cap 2.docx", "03/12"))
NUOVE, VECCHIE = ["cap 1 rivisto.docx", "cap 2.docx"], ["cap 1 DEFINITIVO.docx", "cap 1.docx", "cap 2 finale.docx"]


def ferma(chiede, a):
    st = {}
    return bool(U.nota(st, chiede, LIBRO)) and bool(U.fermo(st, "pc_file_cambia", a, chiede))


IN = lambda f, dove, che="sposta": {"azione": che, "file": f, "cartella": "Documenti/Libro", "in": f"Documenti/Libro/{dove}"}  # noqa: E731
for chiede, a, si in (("L'ultima versione di ogni capitolo mettila in Consegna e le altre in Archivio", IN(NUOVE, "Consegna"), False), ("L'ultima versione di ogni capitolo mettila in Consegna e le altre in Archivio", IN(VECCHIE, "Archivio"), False), ("L'ultima versione di ogni capitolo mettila in Consegna e le altre in Archivio", IN(VECCHIE, "Consegna"), True),
                      ("Metti l'ultima versione di ogni capitolo nella cartella Archivio", IN(NUOVE, "Archivio"), False), ("Metti l'ultima versione di ogni capitolo nella cartella Archivio", IN(VECCHIE, "Archivio", "copia"), True), ("Sposta tutte le versioni tranne l'ultima di ogni capitolo in Archivio", IN(NUOVE, "Archivio"), True),
                      (TIENI, {"azione": "rinomina", "file": ["cap 2 finale.docx"], "nomi": ["Capitolo 2 bozza.docx"]}, False), (TIENI, {"azione": "rinomina", "file": ["cap 2 finale.docx"], "nomi": ["Capitolo 2.docx"]}, True)):
    ver(ferma(chiede, a) == si, f"{'si ferma' if si else 'va bene'}: {chiede[:60]} / {a['azione']} {a['file'][0]} {a.get('in') or a.get('nomi')}")
st = {"fatti_pc": [("pc_file_cambia", "{}", "PC1: Spostati in Documenti/Libro/Vecchie: 3, controllato. " + ", ".join(f"«{f}»" for f in VECCHIE) + ". Per tornare")]}
ver(U.nota(st, TIENI, ELENCO(("cap 1 DEFINITIVO.docx", "15/11"), ("cap 1.docx", "01/11"), ("cap 2 finale.docx", "20/11"))) == "", "nella cartella Vecchie appena riempita non c'è un'ultima versione")
st = {}
U.nota(st, TIENI, LIBRO)
st["fatti_pc"] = [("pc_file_cambia", "{}", "PC1: Spostati in Documenti/Libro/Vecchie: 1, controllato. «cap 2.docx». Per")]
ver(bool(U.manca(dict(st), TIENI)), "alla fine: l'ultima è stata messa via")
st["fatti_pc"].append(("pc_file_cambia", "{}", "PC1: Spostati in Documenti/Libro: 1, controllato. «cap 2.docx». Per"))
ver(U.manca(st, TIENI) == "", "se l'ha già rimessa a posto non si dice più")
ver(U.nota({}, TIENI, LIBRO + "\n… altri 180: restringi con «cerca».") == "", "un elenco tagliato non dice qual è l'ultima")
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('qual è il file più recente fra questi?', 1), ('usa quello più aggiornato', 1), ('che versione di Windows ho?', 0), ('trova la foto più recente', 0)):
    ver(bool(U.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
