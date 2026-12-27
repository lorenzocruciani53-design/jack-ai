"""«Mettimi la fattura Bellini in una cartella Pagate. È nei Documenti, in Fatture.»: e' UNA fattura, e l'app spostava da sola tutte e tre (app/in_ordine.py, 27/12/2026).

Due sbagli insieme. «È nei Documenti, in Fatture» dice dov'e', e veniva letta come una seconda cartella dove mettere le cose: con due cartelle la richiesta diventava «metti in ordine», e la divisione la faceva l'app.
E «fattura Marchetti febbraio.txt», che ha la parola «fattura» ma non «Bellini», finiva fra quelle «da guardare» e poi nelle chiamate promesse. Un nome proprio che non c'e' nel nome del file e nemmeno dentro: non e' la sua."""
from casa_finta import CHIESTE, DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import in_ordine as O

# ---- dice dov'e': non e' una cartella dove mettere le cose
for frase, quante, vuole in (
        ("Mettimi la fattura Bellini in una cartella Pagate nei Documenti, non in quella delle fatture. È nei Documenti, in Fatture.", 1, False),
        ("Mettimi la fattura Bellini in una cartella Pagate. Sta nei Documenti, in Fatture.", 1, False),
        ("La pratica Marchetti è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche.", 0, False),
        ("Sposta la foto del gatto nella cartella Animali. È sul desktop, in Varie.", 1, False),
        ("Sposta la foto del gatto nella cartella Animali. La trovi sul desktop, in Varie.", 1, False),
        ("Move the Bellini invoice to Paid. It's in Documents, in Invoices.", 1, False),
        ("Sono foto delle vacanze: mettile in Foto, e i PDF in Carte.", 2, True),
        ("Sono da mettere in Foto le immagini e in Carte i PDF.", 2, True),
        ("Le foto sono sul desktop, mettile in Foto, e i PDF in Carte.", 2, True),
        ("Metti le fatture in Pagate e i preventivi in Lavori", 2, True),
        ("È tutto nella cartella Download: metti i pdf in Carte e le foto in Foto.", 2, True)):
    r = O.regole(frase)
    ver(len(r) == quante and O.vuole(frase) is vuole, f"{quante} cartelle, mettere in ordine {vuole}: «{frase[:70]}»", ([(x["in"], x["parole"]) for x in r], O.vuole(frase)))

# ---- un nome proprio stringe davvero
DUE = "Metti la fattura Bellini in Pagate e il preventivo Rossi in Lavori."
FILE = ["fattura Bellini gennaio.txt", "fattura Marchetti febbraio.txt", "preventivo Rossi.txt", "preventivo Conti.txt", "scansione 12.txt"]
r = {x["in"]: x for x in O.regole(DUE)}
ver(r["Pagate"].get("solo_di") == ["bellin"] and r["Pagate"].get("una") and r["Lavori"].get("solo_di") == ["ross"], "il nome proprio e' quello che stringe, e «la fattura» e' una", {c: (x.get("solo_di"), x.get("una")) for c, x in r.items()})
ver(not any(x.get("solo_di") for x in O.regole("Metti i contratti firmati in Archivio e le bollette pagate in Casa.")), "«firmati», «pagate»: non sono nomi, e si continua a guardare dentro")
letti = {f: f"{f}\nGentile cliente, in allegato il documento.\n" for f in FILE}
d = O.dividi(DUE, FILE, {**letti, "scansione 12.txt": "Fattura n. 12\nSpett. Bellini Rosa\n"})
ver("Pagate" not in d["piano"] and set(d["dubbi"]) == {"fattura Bellini gennaio.txt", "scansione 12.txt"} and d["piano"].get("Lavori") == ["preventivo Rossi.txt"],
    "aperti: di Bellini ce ne sono due, quella col nome e quella che lo dice dentro. Ha detto «la fattura»: non si sceglie, si chiede", (d["piano"], d["dubbi"]))
una = O.dividi(DUE, FILE, letti)
ver(una["piano"].get("Pagate") == ["fattura Bellini gennaio.txt"] and "scansione 12.txt" in una["fuori"], "aperti, e di Bellini ce n'e' una sola: va in Pagate", (una["piano"], una["fuori"]))
ver({"fattura Marchetti febbraio.txt", "preventivo Conti.txt"} <= set(d["fuori"]), "e di quelli si dice che restano dove sono", d["fuori"])
d = O.dividi(DUE, FILE)
ver("fattura Marchetti febbraio.txt" not in d["sicuri"] and "preventivo Conti.txt" not in d["sicuri"] and "fattura Bellini gennaio.txt" in d["sicuri"], "non ancora aperti: non sono sicuri, e l'app da sola non li sposta", d["sicuri"])
d = O.dividi("Metti i contratti firmati in Archivio e le bollette in Casa.", ["contratto affitto.txt", "bolletta luce.txt"], {"contratto affitto.txt": "Contratto di locazione\n", "bolletta luce.txt": "Bolletta\n"})
ver(d["piano"].get("Archivio") == ["contratto affitto.txt"], "«firmati» non c'e' scritto, ma firmato puo' esserlo: resta fra quelli da guardare", d)


# ---- la richiesta intera, con un'AI che guarda la cartella e dice «Fatto»
def casa(file):
    pulita()
    f = DOC / "Fatture"
    f.mkdir(parents=True)
    for n in file:
        (f / n).write_text(f"{n}\nGentile cliente, in allegato il documento.\n", encoding="utf-8")
    return f


elenca = lambda c: [("pc_file_leggi", {"azione": "elenca", "cartella": c})]  # noqa: E731
F = casa(FILE[:2] + ["fattura Marchetti gennaio.txt"])
r, v = jack("Mettimi la fattura Bellini in una cartella Pagate. È nei Documenti, in Fatture.", elenca("Documenti/Fatture"),
            [("pc_file_cambia", {"azione": "sposta", "file": ["fattura Bellini gennaio.txt"], "cartella": "Documenti/Fatture", "in": "Documenti/Fatture/Pagate"})], "Fatto.")
ver(sorted(x.name for x in F.iterdir() if x.is_file()) == ["fattura Marchetti febbraio.txt", "fattura Marchetti gennaio.txt"] and (F / "Pagate" / "fattura Bellini gennaio.txt").is_file(),
    "una fattura sola: si sposta quella, e le altre due restano dov'erano", sorted(str(x.relative_to(DOC)) for x in DOC.rglob("*")))
ver(not any(len(a.get("file") or []) > 1 for a in CHIESTE if a.get("azione") == "sposta"), "nessuno spostamento di piu' file", [a for a in CHIESTE if a.get("azione") == "sposta"])

F = casa(FILE)
r, v = jack(DUE + " Sono nei Documenti, in Fatture.", elenca("Documenti/Fatture"), "Fatto.")
rimasti = sorted(x.name for x in F.iterdir() if x.is_file())
ver("fattura Marchetti febbraio.txt" in rimasti and "preventivo Conti.txt" in rimasti, "due cose da spostare, e un'AI che non fa niente: quelle degli altri non si muovono", sorted(str(x.relative_to(DOC)) for x in DOC.rglob("*")))
ver(not (F / "Pagate" / "fattura Marchetti febbraio.txt").exists() and not (F / "Lavori" / "preventivo Conti.txt").exists(), "e non finiscono nelle cartelle nuove")

fine()
