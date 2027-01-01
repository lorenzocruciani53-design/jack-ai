"""«In cima, al posto di Caro Pietro, mettici Gentile dottor Salani» è un ordine, e non finisce scritto nella lettera (app/ordine_non_testo.py)."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from app import ordine_non_testo as O, tappe

L = ("Ho scritto una lettera al direttore, e gli ho dato del tu. È lettera direttore, un Word nei Documenti: me la sistemi tutta? In cima, al posto di Caro Pietro, mettici Gentile dottor Salani. "
     "Cambia solo quello che serve per dargli del lei. Negli appunti scrivi: metti il latte in frigo e chiama Ines.")
for t, si in (("\nIn cima, al posto di Caro Pietro, metti Gentile dottor Salani.", True), ("Cambia solo quello che serve per dargli del lei.", True), ("Gentile dottor Salani,\nle scrivo per mia zia", False),
              ("metti il latte in frigo e chiama Ines", False), ("", False), (None, False), ("Caro Pietro,\nti scrivo per chiederti di cambiare il giorno della visita.", False)):
    ver(bool(O.trovata(L, t)) == si, f"{'un ordine' if si else 'testo'}: {str(t)[:60]!r}", O.trovata(L, t))
ver(not O.trovata("Aggiungi in fondo la frase «Per il pranzo porta il dolce e metti la torta in frigo»", "Per il pranzo porta il dolce e metti la torta in frigo"), "quello che detta fra virgolette si scrive")
st = {}
ver(O.fermo(st, L, ["In cima, al posto di Caro Pietro, mettici Gentile dottor Salani."], "rifai").startswith("NON SCRITTO ANCORA") and not O.fermo(st, L, ["In cima, al posto di Caro Pietro, mettici Gentile dottor Salani."], "rifai"),
    "si ferma una volta: se ripete, passa")
ver(not O.fermo({}, L, [None, 3, ["x"]], "rifai"), "argomenti storti")
t0 = time.thread_time()
O.trovata("metti " * 4000, "metti la tenda e " * 5000)
ver(time.thread_time() - t0 < 2, "testi enormi", round(time.thread_time() - t0, 2))
ver(len(tappe.dividi(L.rpartition(" Negli appunti")[0])) < 2, "la lettera resta un lavoro solo", tappe.dividi(L.rpartition(" Negli appunti")[0]))

pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "lettera.txt").write_text("Caro Pietro,\nti scrivo per mia zia.\nA presto, Ada", encoding="utf-8")
ORDINE = "In cima, al posto di Caro Pietro, mettici Gentile dottor Salani."
r, v = jack("Apri lettera.txt nei Documenti. " + ORDINE, [("pc_file_cambia", {"azione": "scrivi", "file": "Documenti/lettera.txt", "testo": ORDINE, "modo": "aggiungi"})],
            [("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/lettera.txt", "da": "Caro Pietro", "a": "Gentile dottor Salani"})], "Ho cambiato l'inizio della lettera.")
t = (DOC / "lettera.txt").read_text(encoding="utf-8")
ver("mettici" not in t and t.startswith("Gentile dottor Salani"), "nel file non c'è la frase della richiesta, e l'inizio è cambiato", (t, r["reply"]))
fine()
