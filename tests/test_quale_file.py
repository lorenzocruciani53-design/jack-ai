"""Due pratiche con lo stesso cognome: la domanda la fa l'app, e la cartella d'arrivo e' quella che c'e' gia' (app/quale_file.py, 26/12/2026).

    python tests/test_quale_file.py
"""
import shutil
import sys

import casa_finta as C
from casa_finta import DOC, jack, ver

from app import quale_file as Q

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

# Le mosse vere dell'AI (26/12/2026): sposta tutte e due insieme, e «la pratica Marchetti» era una
insieme = [("pc_file_cambia", {"azione": "sposta", "file": ["Documenti/Pratiche/Aperte/Marchetti Luisa", "Documenti/Pratiche/Aperte/Marchetti Aldo"], "cartella": "Documenti/Pratiche", "in": "Documenti/Pratiche/Chiuse"})]
for chiesto, ferma in ((CHIEDE, True), ("Butta la cartella di Marchetti fra le chiuse, no scusa: sposta la cartella Marchetti fra le chiuse.", True), ("Move the Marchetti folder to the closed ones.", True), ("Il materiale di Marchetti va fra le chiuse: spostalo.", False),
                       ("Le pratiche Marchetti sono finite: spostale fra quelle chiuse.", False), ("Marchetti ha finito tutto: sposta fra le chiuse la pratica Marchetti, tutte e due.", False), ("Marchetti ha finito, sposta tutto fra le chiuse.", False)):
    casa()
    r, v = jack(chiesto, *GUARDA, insieme, "Fatto.")
    ver(("Pratiche/Aperte/Marchetti Aldo" in com_e() and "Pratiche/Aperte/Marchetti Luisa" in com_e() and "Fatto" not in r["reply"] and ("Marchetti Luisa" in r["reply"] or any("ce ne sono due" in str(m.get("content")) for m in v[-1]))) if ferma else ("Pratiche/Chiuse/Marchetti Aldo" in com_e() and "Pratiche/Chiuse/Marchetti Luisa" in com_e()),
        f"tutte e due insieme, {'chiede quale' if ferma else 'va bene'}: {chiesto[:70]}", (com_e(), r["reply"][:300]))
casa()
cerca = [("pc_file_leggi", {"azione": "cerca", "cerca": "Marchetti", "cartella": "Documenti/Pratiche"})]
for nome, mossa in (("tutte e due", insieme), ("la prima trovata", sposta("Documenti/Pratiche/Aperte/Marchetti Aldo", da="Documenti/Pratiche"))):
    casa()
    r, v = jack(CHIEDE, cerca, mossa, "Fatto.")
    ver("Pratiche/Aperte/Marchetti Aldo" in com_e() and "Pratiche/Aperte/Marchetti Luisa" in com_e() and "Marchetti Luisa" in r["reply"] and "Fatto" not in r["reply"], f"trovate con la ricerca, {nome}: chiede quale", (com_e(), r["reply"][:300]))
casa()
r, v = jack("Tutte e due, grazie.", *GUARDA, insieme, "Fatto.", prima=DUE)
ver("Pratiche/Chiuse/Marchetti Aldo" in com_e() and "Pratiche/Chiuse/Marchetti Luisa" in com_e(), "«tutte e due» in risposta alla domanda: le sposta", (com_e(), r["reply"][:300]))

# Il quaderno dell'app ripete il nome dell'ultimo file provato: non l'ha detto l'utente
casa()
s = C.stato(CHIEDE)
s["letti_pc"] = [C.leggi(s, azione="elenca", cartella="Documenti/Pratiche/Aperte")]
ver(Q.fermo(s, "sposta", {"file": ["Marchetti Luisa"], "cartella": "Documenti/Pratiche/Aperte", "in": "Documenti/Pratiche/Chiuse"}, CHIEDE, CHIEDE) != "", "due Marchetti: chiede")
s["messages"].append({"role": "user", "content": "QUADERNO DI LAVORO (nota automatica dell'app, non dell'utente)\nPASSI FATTI:\n1. pc_file_cambia sposta «Marchetti Luisa»: NON FATTO"})
ver(Q.fermo(s, "sposta", {"file": ["Marchetti Luisa"], "cartella": "Documenti/Pratiche/Aperte", "in": "Documenti/Pratiche/Chiuse"}, CHIEDE, CHIEDE) != "", "il nome sta solo nel quaderno dell'app: chiede lo stesso")

# «La pratica Marchetti e quella Bellini»: due insieme, e di Marchetti ce ne sono due lo stesso
casa()
r, v = jack("La pratica Marchetti e quella Bellini sono finite: mettile fra quelle chiuse.", *GUARDA, [("pc_file_cambia", {"azione": "sposta", "file": ["Marchetti Aldo", "Bellini Rosa"], "cartella": "Documenti/Pratiche/Aperte", "in": "Documenti/Pratiche/Chiuse"})], "Quale?")
ver("Pratiche/Aperte/Marchetti Aldo" in com_e() and "Marchetti Luisa" in r["reply"], "due nominate insieme: chiede quale Marchetti", (com_e(), r["reply"][:300]))

# dove deve stare zitta: ripassando le mosse vere di 550 lavori fermava queste (26/12/2026)
casa()
K = DOC / "Cantieri"
K.mkdir()
FOTO = ["IMG_2031.jpg", "crepa scala.jpg", "nocera facciata.jpg", "tetto lato nord.png"]
for n in (*FOTO, "contratto NOCERA.pdf", "spese nocera.xlsx", "Rilievo Nocera.dwg"):
    (K / n).write_text(n, encoding="utf-8")
DIVIDI = "Nella cartella Cantieri, nei Documenti, ci butto dentro di tutto. Me la dividi? Le foto in Foto, i PDF in Carte. Quello che riguarda la casa di Nocera va tutto insieme in una cartella Nocera."
PARLA = "Nella cartella Cantieri dei Documenti sposta le foto in Immagini. Della casa di Nocera poi ne parliamo."
for chiesto, file, a in ((DIVIDI, FOTO, "Documenti/Cantieri/Foto"), (DIVIDI, ["nocera facciata.jpg"], "Documenti/Cantieri/Nocera"), (PARLA, FOTO, "Documenti/Cantieri/Foto")):
    s = C.stato(chiesto)
    s["letti_pc"] = [C.leggi(s, azione="elenca", cartella="Documenti/Cantieri")]
    no = Q.fermo(s, "sposta", {"file": file, "cartella": "Documenti/Cantieri", "in": a}, chiesto, chiesto)
    ver(no == "", f"divide una cartella: non chiede quale Nocera ({len(file)} file)", no[:300])
D4 = DOC / "Discorso"
D4.mkdir()
for n in range(1, 5):
    (D4 / f"discorso {n}.txt").write_text("cari sposi", encoding="utf-8")
for chiesto, a, chiede, perche in (
        ("Sto scrivendo il discorso di mia sorella, nella cartella Discorso ci sono le versioni. Dall'ultima mi è sparito un pezzo: rimettilo.", {"azione": "copia", "in": "Documenti/Discorso/discorso 4 copia.txt"}, False, "una copia di riserva lì accanto"),
        ("Sposta l'ultimo Discorso nel Desktop.", {"azione": "sposta", "in": "Desktop"}, False, "ha detto l'ultimo"),
        ("Sposta il Discorso sul Desktop.", {"azione": "sposta", "in": "Desktop"}, True, "quattro uguali, e non ha detto quale")):
    s = C.stato(chiesto)
    s["letti_pc"] = [C.leggi(s, azione="elenca", cartella="Documenti/Discorso")]
    no = Q.fermo(s, a["azione"], {"file": ["discorso 4.txt"], "cartella": "Documenti/Discorso", "in": a["in"]}, chiesto, chiesto)
    ver(bool(no) is chiede, f"versioni numerate: {perche}", no[:300])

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

# «La pratica Marchetti è finita: spostala», e l'AI vera sposta solo «Marchetti Aldo/relazione.docx», senza chiedere quale (27/12/2026)
casa()
for x in (P / "Aperte").iterdir():
    (x / "relazione.txt").write_text("Relazione", encoding="utf-8")
prima = com_e()
DENTRO = (*GUARDA, elenca("Documenti/Pratiche/Aperte/Marchetti Aldo"), elenca("Documenti/Pratiche/Aperte/Marchetti Luisa"))
r, v = jack(CHIEDE, *DENTRO, sposta("Marchetti Aldo/relazione.txt"), "Fatto.")
ver(com_e() == prima and (P / "Aperte" / "Marchetti Aldo" / "relazione.txt").exists() and "Quale" in r["reply"] and "Marchetti Luisa" in r["reply"], "un foglio solo di una delle due pratiche: chiede quale", (com_e(), r["reply"][:300]))
for chiesto, file, da in (("La pratica Bellini è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.", "Bellini Rosa/relazione.txt", "Documenti/Pratiche/Aperte"),
                          ("The Bellini file is finished: move it to the closed ones.", "relazione.txt", "Documenti/Pratiche/Aperte/Bellini Rosa")):
    casa()
    (P / "Aperte" / "Bellini Rosa" / "relazione.txt").write_text("Relazione", encoding="utf-8")
    r, v = jack(chiesto, *GUARDA, elenca("Documenti/Pratiche/Aperte/Bellini Rosa"), sposta(file, da), "Fatto.")
    ver(sorted(x.name for x in (P / "Chiuse" / "Bellini Rosa").glob("*")) == ["note.txt", "relazione.txt"] and not (P / "Aperte" / "Bellini Rosa").exists(), f"la pratica e' la cartella, e va tutta: {chiesto}", com_e())
for chiesto in ("Dalla pratica Bellini sposta la relazione fra le chiuse.", "Apri la cartella Bellini e sposta il file con la relazione fra le chiuse.", "La relazione della pratica Bellini mettila fra le chiuse."):
    casa()
    (P / "Aperte" / "Bellini Rosa" / "relazione.txt").write_text("Relazione", encoding="utf-8")
    r, v = jack(chiesto, *GUARDA, elenca("Documenti/Pratiche/Aperte/Bellini Rosa"), sposta("Bellini Rosa/relazione.txt"), "Fatto.")
    ver((P / "Aperte" / "Bellini Rosa" / "note.txt").exists(), f"vuole solo quel foglio: {chiesto}", com_e())

# «sposta «Marchetti»», che non esiste: l'AI vera provava una cartella dopo l'altra, otto volte (27/12/2026)
for file, da in (("Marchetti", "Documenti/Pratiche/Aperte"), ("Marchetti", "Documenti/Pratiche"), ("Documenti/Pratiche/Marchetti", "Documenti/Pratiche"), ("Aperte/Marchetti", "Documenti/Pratiche"), ("Marchetti", "Documenti/Pratiche/Chiuse"), ("Marchetti", "Documenti/Pratiche/Pratiche")):
    casa()
    prima = com_e()
    r, v = jack(CHIEDE, sposta(file, da), "Non la trovo.")
    ver(com_e() == prima and "Quale" in r["reply"] and "Marchetti Aldo" in r["reply"] and "Marchetti Luisa" in r["reply"] and "Marchetto" not in r["reply"], f"un nome a metà, {file} in {da}: chiede subito quale", r["reply"][:300])
for chiesto, nome, giusta in (("La pratica Bellini è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.", "Bellini", "Bellini Rosa"), ("La pratica Marchetti di Luisa è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.", "Marchetti", "Marchetti Luisa")):
    casa()
    r, v = jack(chiesto, sposta(nome), sposta(giusta), "Fatto.")
    ver(any(f"c'e' «{giusta}»" in str(m.get("content")) for m in v[-1]) and f"Pratiche/Chiuse/{giusta}" in com_e(), f"ce n'è una: le dice il nome intero ({giusta})", (com_e(), r["reply"][:200]))
casa()
r, v = jack("La pratica di Marchetti Luisa è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.", sposta("Marchetti Luisa", "Documenti/Pratiche"), sposta("Marchetti Luisa"), "Fatto.")
ver(any("«Marchetti Luisa» non sta li', sta in Documenti/Pratiche/Aperte" in str(m.get("content")) for m in v[-1]) and "Pratiche/Chiuse/Marchetti Luisa" in com_e(), "il nome è giusto e la cartella no: dice dove sta", com_e())
casa()
r, v = jack("La pratica Marchetti, quella delle finestre, è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.", sposta("Marchetti"), "Guardo.")
ver("Quale" not in r["reply"] and any("ce ne sono 2" in str(m.get("content")) for m in v[-1]), "ha detto altro per farla riconoscere: non chiede, dice di guardare dentro", r["reply"][:200])
casa()
r, v = jack("Le pratiche Marchetti sono finite: spostale fra quelle chiuse.", sposta("Marchetti"), "Non la trovo.")
ver("Quale" not in r["reply"], "le vuole tutte e due: non chiede", r["reply"][:200])
for strano in (None, 7, "", {}, []):
    ver(Q.da_cercare("sposta", {"file": strano}, strano, strano) is None and Q.tra_questi({}, {"file": ["x"], "cartella": "y"}, strano, strano, strano) == "", f"non cade con {strano!r}")
C.fine()
