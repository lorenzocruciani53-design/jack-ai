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
for chiede, scritto, si in (("Aggiungi al file ricette questo passaggio.\nAggiungi il burro fuso e mescola per dieci minuti.", "Aggiungi il burro fuso e mescola per dieci minuti.", False), ("Nel file note scrivi queste righe:\n\nMetti in moto il furgone la mattina presto.\nTogli la neve davanti al garage.", "Metti in moto il furgone la mattina presto.\nTogli la neve davanti al garage.", False),
                            ("Traduci in inglese questo.\nSalva il file prima di chiudere il programma.", "Salva il file prima di chiudere il programma.", False), ("Aggiungi al file ricette il testo qui sotto\nAggiungi il burro fuso e mescola bene.\n\nPoi togli la riga sul cane e salva tutto.", "Poi togli la riga sul cane e salva tutto.", True),
                            ("Nella lettera metti a posto queste cose:\nIn cima, al posto di Caro Pietro, mettici Gentile dottor Salani.", "In cima, al posto di Caro Pietro, mettici Gentile dottor Salani.", True), ("Fai queste modifiche.\nTogli la frase sul cane e salva tutto.", "Togli la frase sul cane e salva tutto.", True),
                            ("Aggiungi questa riga in fondo e poi salva.\nTogli la neve davanti al garage ogni mattina.", "Togli la neve davanti al garage ogni mattina.", False)):
    ver(bool(O.trovata(chiede, scritto)) == si, f"{'un ordine' if si else 'dettato a capo'}: {chiede[:70]!r}", O.trovata(chiede, scritto))
st = {}
ver(O.fermo(st, L, ["In cima, al posto di Caro Pietro, mettici Gentile dottor Salani."], "rifai").startswith("NON SCRITTO ANCORA") and not O.fermo(st, L, ["In cima, al posto di Caro Pietro, mettici Gentile dottor Salani."], "rifai"),
    "si ferma una volta: se ripete, passa")
ver(not O.fermo({}, L, [None, 3, ["x"]], "rifai"), "argomenti storti")
t0 = time.thread_time()
O.trovata("metti " * 4000, "metti la tenda e " * 5000)
ver(time.thread_time() - t0 < 2, "testi enormi", round(time.thread_time() - t0, 2))
for pezzo in (" ", "\t", "a", "1", "scrivi ", "questo ", "metti questo\n", "\n"):
    t0 = time.thread_time()
    O._DETTA_SOTTO.search((pezzo * 400)[:400])
    O._NON_DETTA.search((pezzo * 60_000)[:60_000])
    O.trovata(pezzo * 60_000, "metti il latte in frigo e chiama Ines. " * 400)
    ver(time.thread_time() - t0 < 1, f"sessantamila volte {pezzo!r}", round(time.thread_time() - t0, 2))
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
