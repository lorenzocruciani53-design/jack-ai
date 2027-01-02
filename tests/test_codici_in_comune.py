"""«Mi prepari un foglio con i libri che restano da comprare? Guarda il codice» (1/1/2027): tre che le passava la cugina erano rimasti nell'elenco e nel totale."""
import json
import re
import time

from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver
from app import codici_in_comune as C

SCUOLA = """SCUOLA MEDIA DI CAMPO VECCHIO
Libri di testo della classe 2A
Materia - Titolo - Codice - Prezzo
Italiano - Parole in cammino 2
     codice 5550-2018     euro 24,90     da comprare
Epica - Il cavallo di legno
     codice 5550-2127     euro 11,50     da comprare
Scienze - La goccia e il vulcano 2
     codice 5550-4164     euro 16,40     lo presta la scuola
Inglese - Blue Kites 2
     codice 5550-5079     euro 26,30     da comprare
Arte - L'occhio curioso
     codice 5550-6192     euro 23,70     da comprare
pagina 1 di 2"""
GIADA = """I miei libri di seconda
Ciao zia, questi sono quelli che ho ancora, chiamami al 333 5550641.
Parole in cammino 2, codice 5550 2011
Il cavallo di legno, codice 5550 2127
L'occhio curioso, codice 5550 6192
Sono tenuti bene dal 2025. Giada"""
CHIEDE = ("Mia figlia va in una seconda media nuova. L'elenco dei libri è nei Download, libri 2A. Sua cugina Giada le passa i suoi, sono scritti in libri di Giada, nei Documenti. Mi prepari un foglio da portare in libreria con quelli che restano da comprare, con titolo, codice, "
          "prezzo e il totale? Guarda il codice, che certi di Giada sono un'altra edizione e non vanno bene. Salvamelo sul desktop.")
x = C.confronta(SCUOLA, GIADA)
ver(set(x["tutti"]) == {"55502127", "55506192"} and set(x["solo_a"]) == {"55502018", "55504164", "55505079"} and set(x["solo_b"]) == {"55502011"} and x["quasi"] == {"55502018": "55502011"}, "chi sta in tutti e due, e l'altra edizione", x)
ver("Il cavallo di legno / codice 5550-2127" in x["tutti"]["55502127"][1], "il titolo sta nella riga prima")
ver(C.confronta("il 12 dicembre 2026 ho speso 24,90 euro\ntel. 333 5550641", "il 12 dicembre 2026 alle 15.30\ntel. 333 5550641") is None and C.confronta("", "") is None and C.confronta(SCUOLA, "Cara zia, come stai?") is None, "date, prezzi e telefoni non sono codici")
ver(C.confronta("vite AB-1200 zincata\ndado AB-1300", "AB1200: vite zincata\nAB1400: rondella")["tutti"].keys() == {"AB1200"}, "anche con le lettere")
inizio = time.process_time()
C.confronta("\n".join(f"voce numero {i}, codice {10000 + i}" for i in range(2500)), "\n".join(f"voce numero {i}, codice {11000 + i}" for i in range(2500)))
C.codici("1 2 3 4-5-6 " * 30000)
ver(time.process_time() - inizio < 2.5, "due elenchi lunghi", time.process_time() - inizio)
ver(not C.nota({}, "quanto costa il viaggio?", {"a.txt": SCUOLA, "b.txt": GIADA}) and not C.nota({}, CHIEDE, {"a.xlsx": SCUOLA, "b.csv": GIADA}), "se non c'entra, o sono due fogli, niente")

pulita()
DOWN.mkdir(parents=True, exist_ok=True)
(DOWN / "libri 2A.txt").write_text(SCUOLA, encoding="utf-8")
(DOC / "libri di Giada.txt").write_text(GIADA, encoding="utf-8")
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Download/libri 2A.txt"]})], [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/libri di Giada.txt"]})]
RIGHE = [["Parole in cammino 2", "5550-2018", 24.9], ["Il cavallo di legno", "5550-2127", 11.5], ["Blue Kites 2", "5550-5079", 26.3]]
FA = lambda righe, tot: [("crea_file", {"formato": "excel", "titolo": "Libri da comprare", "fogli": [{"nome": "Libri", "intestazioni": ["Titolo", "Codice", "Prezzo"], "righe": [*righe, ["Totale", "", tot]]}], "cartella": "Desktop"})]  # noqa: E731
FATTO = "Ho messo sul desktop «Libri da comprare»: Parole in cammino 2 e Blue Kites 2, in tutto 51,20 €. Il cavallo di legno e L'occhio curioso glieli passa Giada, La goccia e il vulcano lo presta la scuola."
r, volte = jack(CHIEDE, *LEGGE, FA(RIGHE, 62.7), FA([RIGHE[0], RIGHE[2]], 51.2), FATTO, FATTO)
strumenti = [str(m["content"]) for v in volte for m in v if m.get("role") == "tool"]
ver(any(re.search(r"Stanno in tutti e due \(2\): 5550[- ]2127", t) and re.search(r"con un altro codice, 5550( 2011|-2018)", t) for t in strumenti), "sotto al secondo documento c'è il confronto", strumenti[-1][-900:])
ver(any(t.startswith("NON CREATO ANCORA") and re.search(r"5550[- ]2127 \((?:Epica - )?Il cavallo di legno", t) for t in strumenti), "quello che ha già non va fra quelli da comprare", [t[:200] for t in strumenti])
ver(len(list(SC.glob("Libri da comprare*"))) == 1 and "51,20" in r["reply"], "e poi si crea, una volta sola", [p.name for p in SC.iterdir()])
pulita()
DOWN.mkdir(parents=True, exist_ok=True)
(DOWN / "libri 2A.txt").write_text(SCUOLA, encoding="utf-8")
(DOC / "libri di Giada.txt").write_text(GIADA, encoding="utf-8")
r, volte = jack(CHIEDE, *LEGGE, FA([RIGHE[0], RIGHE[2]], 51.2), FATTO, FATTO)
ver("NON CREATO ANCORA: fra quelli" not in json.dumps(volte[-1], ensure_ascii=False) and len(list(SC.glob("Libri*"))) == 1, "un foglio giusto passa subito")
fine()
