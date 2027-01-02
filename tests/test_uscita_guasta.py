"""Il programma gira, e quello che ha scritto è rovinato: accenti rotti, colonne spostate. python tests/test_uscita_guasta.py"""
import sys
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi
from app import uscita_guasta as U

BUONA = "nome;paese;note\nÉlodie Brun;Collina;\nAda Cipressi;Borgo;\"vicino all'entrata; ha il furgone\"\nIvo Conti;Marina;niente\nLia Però;Marina;caffè\n"
def guarda(testo, nome="uscita/tutti.csv", uscita="", prima=""):  # noqa: E302
    return U.guarda({}, {nome: testo}, uscita, prima)
ver(guarda(BUONA) == "", "va bene", guarda(BUONA))
ver("«Ã‰lodie»" in guarda(BUONA.encode().decode("cp1252", "replace").replace("\ufffd", "?")) and "cp1252" in guarda(BUONA.encode().decode("cp1252", "replace")), "letto con la codifica sbagliata", guarda(BUONA.encode().decode("cp1252", "replace")))
ver("andata persa" in guarda("nome;x\n\ufffdlodie;1\na;2\nb;3"), "la lettera che manca")
ver(guarda("nome;x\nÃ‰lodie;1\na;2\nb;3", prima="  3| Ã‰lodie;1") == "", "era già così nel file dell'utente")
STORTA = BUONA.replace('"', "")
ver("la riga 3 ha 4 colonne e l'intestazione 3" in guarda(STORTA) and "modulo csv" in guarda(STORTA), "il punto e virgola dentro alla nota", guarda(STORTA))
ver(guarda(STORTA, prima=STORTA) == "", "quella riga era già così")
ver("ha 2 colonne e l'intestazione 3" in guarda("a;b;c\n1;2;3\n4;5\n6;7;8"), "una riga corta")
for nome, testo in (("x.csv", "Elenco dei soci; 2026\nAda;Borgo;3\nIvo;Marina;4\nLia;Collina;5"), ("x.csv", "solo una colonna\na\nb\nc"), ("x.txt", "a;b;c\n1;2\n3"), ("x.csv", ""), ("x.csv", "a,b\n\"uno\ndue\",3\n4,5"), ("x.csv", "nome;prezzo\nolio;3,50\npane;2,10"), ("x.html", "<p>Perché, città, È</p>"), ("x.csv", "nome;età\nJürgen;4\nSão;5\nÂngela;6")):
    ver(guarda(testo, nome) == "", f"zitto: {testo[:40]!r}", guarda(testo, nome))
ver("in quello che ha stampato" in U.guarda({}, {}, "30 iscritti\nprimo: Ã‰lodie", ""), "nell'uscita stampata")
st = {}
ver([bool(U.guarda(st, {"a.csv": STORTA}, "", "")) for _ in range(5)] == [True, True, True, False, False], "al massimo tre volte")
ver(U.da_riaprire([["uscita/tutti.csv", "nato"], ["a.py", "cambiato"], ["vecchio.csv", "sparito"], [".git/x.txt", "nato"], ["foto.png", "nato"]]) == ["uscita/tutti.csv"] and U.da_riaprire(None) == [] == U.da_riaprire("x"), "quali si riaprono")

# ---- dentro Jack Code, col programma lanciato davvero
pulita()
qui = DOC / "mercatino"
(qui / "arrivi").mkdir(parents=True, exist_ok=True)
(qui / "arrivi" / "borgo.csv").write_bytes("nome;note\nÉlodie;uno\nAda;due\nIvo;tre\n".encode("utf-8-sig"))
(qui / "arrivi" / "marina.csv").write_bytes("nome;note\nLia Però;quattro\n".encode("cp1252"))
MALE = '''import csv, pathlib
righe = []
for p in sorted(pathlib.Path("arrivi").glob("*.csv")):
    with open(p, encoding="latin-1", newline="") as f:
        righe += list(csv.reader(f, delimiter=";"))[1:]
pathlib.Path("tutti.csv").write_text("nome;note\\n" + "\\n".join(";".join(r) for r in righe) + "\\n", encoding="utf-8")
print(len(righe), "iscritti")
'''
(qui / "unisci.py").write_text(MALE, encoding="utf-8")
LANCIA = ("esegui_comando", {"comando": f'"{sys.executable}" unisci.py'})
BENE = MALE.replace('''    with open(p, encoding="latin-1", newline="") as f:
        righe += list(csv.reader(f, delimiter=";"))[1:]''', '''    try:
        t = p.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        t = p.read_bytes().decode("cp1252")
    righe += list(csv.reader(t.splitlines(), delimiter=";"))[1:]''')
r, volte = jack("Con unisci.py metto insieme gli iscritti, ma in qualche nome mancano delle lettere. Me lo sistemi e lo lanci?", [("leggi_file", {"percorso": "unisci.py"})], [LANCIA], [("scrivi_file", {"percorso": "unisci.py", "contenuto": BENE})], [LANCIA], "Ora ci sono tutti e 4, con gli accenti giusti.", cartella=str(qui))
esiti = [str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"]
ver(any("Controllo fatto da Jack riaprendo" in e and "lodie» : gli accenti" in e.replace("»:", "» :") for e in esiti), "glielo dice subito, nel risultato del comando", [e[-500:] for e in esiti])
ver(sum("Controllo fatto da Jack riaprendo" in e for e in esiti) == 1 and "Élodie" in (qui / "tutti.csv").read_text("utf-8"), "corretto: non dice più niente", [e[-200:] for e in esiti])
t0 = time.monotonic()
U.guarda({}, {"a.csv": "Ã" * 200_000, "b.csv": ";" * 300_000, "c.csv": "\"" * 200_000, "d.txt": "a" * 300_000 + "\ufffd"}, "x" * 200_000, "")
ver(time.monotonic() - t0 < 3, "testi enormi", round(time.monotonic() - t0, 2))
fine()
