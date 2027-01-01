"""Nel menù la colazione c'è due volte, e il programma la contava una volta sola (1/1/2027)."""
from casa_finta import BASE, fine, jack, ver  # noqa: I001

from app import due_volte as D  # noqa: E402

qui = BASE / "cambusa"
qui.mkdir()
MENU = "quando;piatto\nvenerdì sera;maccheroni\nsabato mattina;colazione\nsabato a pranzo;risotto\nsabato sera;minestrone\ndomenica mattina;colazione\ndomenica sera;frittata\n"
RICETTE = "piatto;ingrediente;a testa\nmaccheroni;pasta;100\nmaccheroni;olio;10\ncolazione;latte;200\ncolazione;pane;60\nrisotto;riso;90\nminestrone;pasta;40\nfrittata;uova;2\n"
VECCHIO = "import csv\ndef menu():\n    return [r['piatto'] for r in csv.DictReader(open('menu.csv', encoding='utf-8'), delimiter=';')]\ndef spesa():\n    return []\n"
numerate = lambda t: "menu.csv (7 righe; i numeri a sinistra NON fanno parte del file):\n" + "\n".join(f"    {i}| {r}" for i, r in enumerate(t.strip().split("\n"), 1))  # noqa: E731
s = {}
n = D.nota(s, "menu.csv", numerate(MENU))
ver("«piatto» «colazione» c'e' 2 volte" in n and "quando" not in n, "la voce ripetuta si dice", n)
ver("piatto" not in D.nota({}, "ricette.csv", numerate(RICETTE)) and "«pasta» c'e' 2 volte" in D.nota({}, "ricette.csv", numerate(RICETTE)) and not D.nota({}, "menu.py", numerate(MENU)) and not D.nota({}, "menu.csv", "") and not D.nota({}, "m.csv", numerate("a;b\n1;2\n1;2\n3;4\n1;2")) and not D.nota({}, "m.csv", numerate(MENU.replace("domenica mattina;colazione", "domenica mattina;yogurt"))), "i gruppi no, e dove non si ripete niente nemmeno")
CATTIVO = "def spesa(persone):\n    piatti = leggi_menu()\n    ingredienti = {piatto: ricette[piatto] for piatto in piatti if piatto in ricette}\n    return ingredienti"
ver("tiene ogni voce una volta sola" in (g := D.guarda(s, "spesa.py", CATTIVO)) and "menu.csv «colazione» c'e' 2 volte" in g and not D.guarda(s, "spesa.py", CATTIVO), "il dizionario si dice, e una volta sola", g)
ver("volta sola" in D.guarda({"due_volte": s["due_volte"]}, "a.py", "    x = {p: f(p) for p in menu()}\n    return x"), "anche un pezzo rientrato")
for buono in ("for p in menu():\n    for i, q in ricette[p]:\n        tot[i] += q", "x = {r['ingrediente']: r for r in dispensa}", "x = {p: menu().count(p) for p in menu()}", "x = {p: 0 for p in set(menu())}", "x = {p: 0 for p in menu()}", "non e' python {", "x = {p: sum(v for q, v in righe if q == p) for p in piatti}"):
    ver(not D.guarda({"due_volte": s["due_volte"]}, "a.py", buono), f"va bene: {buono[:40]}")
ver(not D.guarda({}, "a.py", CATTIVO) and not D.guarda(s, "a.js", CATTIVO) and not D.guarda(s, "b.py", None), "senza ripetizioni, o in un altro linguaggio, niente")


def prova(*mosse):
    (qui / "menu.csv").write_text(MENU, encoding="utf-8")
    (qui / "ricette.csv").write_text(RICETTE, encoding="utf-8")
    (qui / "spesa.py").write_text(VECCHIO, encoding="utf-8")
    _r, volte = jack("Il programma spesa.py mi deve dare una riga sola per ingrediente, col totale", [("leggi_file", {"percorso": "spesa.py"})], [("leggi_file", {"percorso": "menu.csv"})], *mosse, *["Fatto: adesso ogni ingrediente ha una riga sola."] * 4, cartella=str(qui))
    return "\n".join(str(m.get("content") or "") for v in volte for m in v if m.get("role") == "tool")


t = prova([("modifica_file", {"percorso": "spesa.py", "vecchio": "def spesa():\n    return []", "nuovo": "def spesa():\n    return {p: p.upper() for p in menu()}"})])
ver("«colazione» c'e' 2 volte: se il programma conta" in t and "ATTENZIONE: «{p: p.upper() for p in menu()}»" in t, "giro intero, con una modifica", t[-900:])
t = prova([("scrivi_file", {"percorso": "spesa.py", "contenuto": VECCHIO.replace("return []", "return {p: p.upper() for p in menu()}")})])
ver("ATTENZIONE: «{p: p.upper() for p in menu()}»" in t, "e riscrivendolo intero", t[-900:])
t = prova([("modifica_file", {"percorso": "spesa.py", "vecchio": "    return []", "nuovo": "    tot = {}\n    for p in menu():\n        tot[p] = tot.get(p, 0) + 1\n    return tot"})])
ver("ATTENZIONE" not in t, "scritto bene: niente", t[-500:])
fine()
