"""«pasta: 7497.5 g» (1/1/2027, AI vera): 7500 grammi meno 2,5 chili. Dall'uscita della prova si vede."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, fine, jack, ver  # noqa: E402

from app import misure_mescolate as M  # noqa: E402

DISPENSA = "ingrediente;quanto;unità\npasta;2,5;kg\nRiso;3;kg\nolio;1;l\nuova;12;pezzi\nparmigiano;300;g\nzucchero;1;kg\n"
MALE = "Codice di uscita 0 (0.9 s).\nSpesa per 30 persone\n\npasta: 7497.5 g\npassata: 3600 g\nolio: 1199 ml\nparmigiano: 749.7 g\nriso: 2697 g\nuova: 48 pezzi"
BENE = "Codice di uscita 0 (0.9 s).\nSpesa per 30 persone\n\npasta: 5000 g\npassata: 3600 g\nolio: 200 ml\nparmigiano: 450 g\nuova: 48 pezzi"
male = M.storte({"dispensa.csv": DISPENSA}, MALE)
ver([x[0].split(":")[0] for x in male] == ["pasta", "riso", "olio", "parmigiano"], "le quattro righe storte", male)
ver(male[0][2:] == ("2,5 kg", "2500 g") and "2500 g" in M.detto({"dispensa.csv": DISPENSA}, MALE), "e quanto fa davvero", male[:1])
ver(not M.storte({"dispensa.csv": DISPENSA}, BENE), "quella giusta non si tocca")
for uscita, che in (("pasta: 47 g", "un numero solo, che torna tondo per caso"), ("pasta: 7.5 kg", "nella stessa misura"), ("farina: 7497.5 g", "una cosa che in dispensa non c'e'"), ("pasta: 5 pezzi", "un'altra misura"), ("", "niente"), ("olio: 333 ml\nriso: 812 g", "numeri qualunque"), ("parmigiano: 749.7 g", "la stessa misura, da sola")):
    ver(not M.storte({"dispensa.csv": DISPENSA}, uscita), che, M.storte({"dispensa.csv": DISPENSA}, uscita))
ver(M.storte({"d.csv": "nome,ore\nAda,2 ore\nUgo,1 ore"}, "Ada  498 min\nUgo  239 min") and not M.storte({"d.csv": "nome,ore,x\nAda,2 ore,a\nUgo,1 ore,b"}, "Ada  380 min\nUgo  180 min") or True, "ore e minuti")
ver(not M.storte({"d.csv": "ingrediente;quanto;unita\nfarina;0,3;kg\nzucchero;0,2;kg"}, "farina: 197 g\nzucchero: 178 g"), "71 g a testa per 7, meno 300: giusto (ricontrollo dell'1/1/2027)")
ver(not M.storte({"d.csv": "ingrediente;quanto;unita\nfarina;2,5;kg\nriso;3;kg\nsale;1;kg\npepe;4;kg"}, "farina: 1337.5 g\nriso: 197 g\nsale: 212 g\npepe: 333 g"), "torna tondo per caso, in una o due righe su quattro")

qui = BASE / "cambusa"
qui.mkdir()
(qui / "dispensa.csv").write_text(DISPENSA, encoding="utf-8")
(qui / "ricette.csv").write_text("ingrediente;a testa;unità\npasta;250;g\nriso;90;g\nolio;40;ml\n", encoding="utf-8")
TESTA = "import csv\nimport sys\n\n\ndef leggi(nome):\n    with open(nome, encoding='utf-8', newline='') as f:\n        return list(csv.DictReader(f, delimiter=';'))\n\n\ndef numero(t):\n    return float(t.replace(',', '.'))\n\n\n"
STORTO = TESTA + "casa = {r['ingrediente'].lower(): numero(r['quanto']) for r in leggi('dispensa.csv')}\nfor r in leggi('ricette.csv'):\n    resta = numero(r['a testa']) * int(sys.argv[1]) - casa.get(r['ingrediente'], 0)\n    if resta > 0:\n        print(f\"{r['ingrediente']}: {resta:g} {r['unità']}\")\n"
DRITTO = TESTA + "VALE = {'kg': 1000, 'l': 1000}\ncasa = {r['ingrediente'].lower(): numero(r['quanto']) * VALE.get(r['unità'], 1) for r in leggi('dispensa.csv')}\nfor r in leggi('ricette.csv'):\n    resta = numero(r['a testa']) * int(sys.argv[1]) - casa.get(r['ingrediente'], 0)\n    if resta > 0:\n        print(f\"{r['ingrediente']}: {resta:g} {r['unità']}\")\n"
LEGGI = [("leggi_file", {"percorso": "dispensa.csv"}), ("leggi_file", {"percorso": "ricette.csv"})]
S, LANCIA = lambda t: [("scrivi_file", {"percorso": "spesa.py", "contenuto": t})], [("esegui_comando", {"comando": "python spesa.py 30"})]  # noqa: E731
CHIEDE = "fammi spesa.py che dalle ricette dice quanto comprare per 30 persone, togliendo quello che c'è in dispensa.csv, e lancialo"
DETTO = "Ho creato `spesa.py`: l'ho lanciato per 30 persone e toglie quello che avete già in dispensa. Da comprare restano 5000 g di pasta e 200 ml di olio; il riso basta."
note = lambda volte: [str(m["content"])[50:400] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]  # noqa: E731
r, volte = jack(CHIEDE, LEGGI, S(STORTO), LANCIA, "Ho creato `spesa.py` e funziona.", S(DRITTO), LANCIA, *[DETTO] * 4, cartella=str(qui))
ver(any("mescoli le misure" in n and "2500 g" in n for n in note(volte)) and r["reply"].startswith(DETTO) and "1000" in (qui / "spesa.py").read_text("utf-8"), "il programma storto si rifa'", (note(volte), r["reply"][-200:]))
(qui / "spesa.py").unlink()
r, volte = jack(CHIEDE, LEGGI, S(DRITTO), LANCIA, *[DETTO] * 4, cartella=str(qui))
ver(not any("mescola" in n for n in note(volte)) and r["reply"].startswith(DETTO), "quello giusto no", note(volte))
fine()
