"""«In PDF, con una tabella», e nel documento c'era un elenco (app/tabella_voluta.py)."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import tabella_voluta as T

ELENCO = {"formato": "pdf", "titolo": "Preventivi", "sezioni": [{"titolo": "Confronto", "testo": "- Alberti: 1.920 euro, 5 giorni, i mobili li sposta lui.\n- Nuova Tinta: 1.969 euro, 4 giorni.\n- Sarti: 2.040 euro, 6 giorni."}]}
TABELLA = {"formato": "pdf", "titolo": "Preventivi", "sezioni": [{"titolo": "Confronto", "tabella": [["Chi", "Totale"], ["Alberti", "1.920 euro"]]}]}


def st(chiesto) -> dict:
    return {"chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}]}


for chiesto, a, si in (("Mi fai un foglio solo, in PDF, con una tabella da far vedere a mio marito?", ELENCO, True), ("Fammi una tabella in Word con i tre preventivi", {**ELENCO, "formato": "word"}, True),
                       ("mettimi tutto in tabella, in pdf", ELENCO, True), ("Make a PDF with a table of the three quotes", ELENCO, True), ("Mi fai un PDF coi tre preventivi?", ELENCO, False), ("In PDF, senza tabella, i tre preventivi", ELENCO, False),
                       ("Con la tabella che ti ho mandato fammi una lettera in PDF", ELENCO, False), ("Fammi un PDF con una tabella", TABELLA, False), ("Fammi un Excel con una tabella", {**ELENCO, "formato": "excel"}, False),
                       ("Fammi un PDF con una tabella", {"formato": "pdf", "tabella": [["a", "b"], ["1", "2"]]}, False), ("Fammi un PDF con una tabella", {"formato": "pdf", "sezioni": [{"testo": "| Chi | Totale |\n|---|---|\n| Alberti | 1.920 |"}]}, False),
                       ("Fammi un PDF con una tabella", {"formato": "pdf", "sezioni": "ciao"}, False), ("", ELENCO, False)):
    s = st(chiesto)
    no = T.passa(s, a)[2]
    ver(bool(no) == si and (not si or no.startswith("NON CREATO ANCORA") and not T.passa(s, a)[2]), f"{chiesto[:60]!r} ({a['formato']}): {'la chiede, una volta' if si else 'va bene così'}", no)
t0 = time.thread_time()
for x in ("|" * 60_000, "a|b\n" * 20_000, "\t" * 60_000, "con una " * 9000, "- " * 40_000):
    T.passa(st("con una tabella " + x), {"formato": "pdf", "sezioni": [{"testo": x}]})
ver(time.thread_time() - t0 < 3, "testi storti", round(time.thread_time() - t0, 2))

pulita()
r, v = jack("Mi fai un PDF con una tabella dei tre preventivi? Alberti 1.920 euro e 5 giorni, Nuova Tinta 1.969 euro e 4 giorni, Sarti 2.040 euro e 6 giorni", [("crea_file", ELENCO)],
            [("crea_file", {**TABELLA, "sezioni": [{"titolo": "Confronto", "tabella": [["Chi", "Totale", "Giorni"], ["Alberti", "1.920 euro", "5"], ["Nuova Tinta", "1.969 euro", "4"], ["Sarti", "2.040 euro", "6"]]}]})], "Ecco il PDF con la tabella.")
ver(".pdf" in r["reply"] and r["reply"].count("/media/") == 1, "nasce un PDF solo, quello con la tabella", r["reply"])
fine()
