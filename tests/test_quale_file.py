"""Due pratiche con lo stesso cognome: la domanda la fa l'app, e la cartella d'arrivo e' quella che c'e' gia' (app/quale_file.py, 26/12/2026).

    python tests/test_quale_file.py
"""
import shutil
import sys

import casa_finta as C
from casa_finta import DOC, jack, ver

P = DOC / "Pratiche"
APERTE = {"Bellini Rosa": "la recinzione del giardino", "Marchetti Aldo": "il tetto della rimessa", "Marchetti Luisa": "il cambio delle finestre", "Marchetto Igor": "la scala esterna"}


def casa():
    for x in list(DOC.iterdir()):
        shutil.rmtree(x) if x.is_dir() else x.unlink()
    for dove, chi in (("Aperte", APERTE), ("Chiuse", {"Donati Piero": "la veranda", "Fontana Ada": "il muro di cinta"})):
        for nome, cosa in chi.items():
            (P / dove / nome).mkdir(parents=True)
            (P / dove / nome / "note.txt").write_text(f"{nome}\n{cosa}\ntelefonare la mattina\n", encoding="utf-8")


com_e = lambda: sorted(str(x.relative_to(DOC)).replace("\\", "/") for x in DOC.rglob("*") if x.is_dir() and x.parent.name in ("Aperte", "Chiuse"))  # noqa: E731
elenca = lambda c: [("pc_file_leggi", {"azione": "elenca", "cartella": c})]  # noqa: E731
sposta = lambda f, da="Documenti/Pratiche/Aperte", a="Documenti/Pratiche/Chiuse": [("pc_file_cambia", {"azione": "sposta", "file": [f], "cartella": da, "in": a})]  # noqa: E731
CHIEDE = "La pratica Marchetti è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche."
GUARDA = (elenca("Documenti/Pratiche"), elenca("Documenti/Pratiche/Aperte"))

casa()
prima = com_e()
r, v = jack(CHIEDE, *GUARDA, sposta("Marchetti Aldo", a="Documenti/Chiuse"), "Fatto: ho spostato la pratica Marchetti fra quelle chiuse.")
ver(com_e() == prima and not (DOC / "Chiuse").exists(), "due pratiche Marchetti: non sposta niente", com_e())
ver("Marchetti Aldo" in r["reply"] and "Marchetti Luisa" in r["reply"] and "Quale" in r["reply"] and "Marchetto" not in r["reply"] and "Fatto" not in r["reply"], "e chiede quale delle due", r["reply"])
DUE = [{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": r["reply"]}]
r, v = jack("Quella di Luisa, le finestre.", *GUARDA, sposta("Marchetti Luisa", a="Documenti/Chiuse"), "Fatto: la pratica di Luisa Marchetti è fra quelle chiuse.", prima=DUE)
ver("Pratiche/Chiuse/Marchetti Luisa" in com_e() and "Pratiche/Aperte/Marchetti Aldo" in com_e() and not (DOC / "Chiuse").exists(), "con la risposta va avanti, nella cartella Chiuse che c'era già", com_e())

for chiesto, mosse, dopo, perche in (
        ("Le pratiche Marchetti sono finite: spostale fra quelle chiuse. Sono nei Documenti, in Pratiche, Aperte.", (sposta("Marchetti Aldo"), sposta("Marchetti Luisa")), ("Marchetti Aldo", "Marchetti Luisa"), "le pratiche: tutte e due"),
        ("I file di Marchetti spostali fra le chiuse.", (sposta("Marchetti Aldo"),), ("Marchetti Aldo",), "i file di Marchetti"),
        ("La pratica di Aldo Marchetti è finita: spostala fra quelle chiuse.", (sposta("Marchetti Aldo"),), ("Marchetti Aldo",), "ha detto anche il nome"),
        ("La pratica Bellini è finita: spostala fra quelle chiuse.", (sposta("Bellini Rosa"),), ("Bellini Rosa",), "di Bellini ce n'è una"),
        ("La pratica Marchetto è finita: spostala fra quelle chiuse.", (sposta("Marchetto Igor"),), ("Marchetto Igor",), "Marchetto non è Marchetti"),
        ("La pratica Marchetti, quella delle finestre, è finita: spostala fra quelle chiuse.", ([("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Pratiche/Aperte/Marchetti Luisa", "file": ["note.txt"]}),
                                                                                                 ("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Pratiche/Aperte/Marchetti Aldo", "file": ["note.txt"]})], sposta("Marchetti Luisa")), ("Marchetti Luisa",), "quella delle finestre, e l'ha letto"),
        ("Sposta tutte le pratiche aperte fra quelle chiuse.", (sposta("Marchetti Aldo"),), ("Marchetti Aldo",), "tutte")):
    casa()
    r, v = jack(chiesto, *GUARDA, *mosse, "Fatto.")
    ver(all(f"Pratiche/Chiuse/{n}" in com_e() for n in dopo) and "Quale" not in r["reply"], f"non si mette in mezzo: {perche}", (com_e(), r["reply"][:300]))

for chiesto in ("I paid the Marchetti file: move it to the closed ones.", "Déplace le dossier Marchetti dans les dossiers fermés.", "Sposta Marchetti nelle chiuse, ha finito.", "Butta la cartella Marchetti."):
    casa()
    azione = "cestina" if chiesto.startswith("Butta") else "sposta"
    r, v = jack(chiesto, *GUARDA, [("pc_file_cambia", {"azione": azione, "file": ["Marchetti Aldo"], "cartella": "Documenti/Pratiche/Aperte", **({"in": "Documenti/Pratiche/Chiuse"} if azione == "sposta" else {})})], "Aldo o Luisa?")
    ver("Pratiche/Aperte/Marchetti Aldo" in com_e() and any("ce ne sono due" in str(m.get("content")) for m in v[-1]) or "ce ne sono due" in r["reply"], f"chiede: {chiesto}", (com_e(), r["reply"][:200]))

# le fatture: file, non cartelle
casa()
F = DOC / "Fatture"
F.mkdir()
(F / "Pagate").mkdir()
for n in ("fattura Marchetti gennaio.txt", "fattura Marchetti febbraio.txt", "fattura Bellini gennaio.txt"):
    (F / n).write_text(n, encoding="utf-8")
r, v = jack("La fattura Marchetti l'ho pagata: mettila nelle Pagate. È nei Documenti, in Fatture.", elenca("Documenti/Fatture"), sposta("fattura Marchetti gennaio.txt", "Documenti/Fatture", "Documenti/Fatture/Pagate"), "Fatto.")
ver(not list((F / "Pagate").iterdir()) and "gennaio" in r["reply"] and "febbraio" in r["reply"], "due fatture dello stesso: chiede quale", r["reply"])
r, v = jack("La fattura Marchetti di gennaio l'ho pagata: mettila nelle Pagate. È nei Documenti, in Fatture.", elenca("Documenti/Fatture"), sposta("fattura Marchetti gennaio.txt", "Documenti/Fatture", "Documenti/Pagate"), "Fatto.")
ver([x.name for x in (F / "Pagate").iterdir()] == ["fattura Marchetti gennaio.txt"] and not (DOC / "Pagate").exists(), "col mese non chiede, e la mette nelle Pagate che ci sono", [x.name for x in (F / "Pagate").iterdir()])
r, v = jack("Mettimi la fattura Bellini in una cartella Pagate nei Documenti, non in quella delle fatture. È nei Documenti, in Fatture.", elenca("Documenti/Fatture"), elenca("Documenti"), sposta("fattura Bellini gennaio.txt", "Documenti/Fatture", "Documenti/Fatture Bellini"), "Fatto.")
ver((DOC / "Fatture Bellini" / "fattura Bellini gennaio.txt").exists(), "una cartella nuova con un altro nome resta quella")
C.fine()
