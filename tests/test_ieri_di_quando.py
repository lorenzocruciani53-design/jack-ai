"""«Giovedì 19 novembre. Ieri sono venuti a montare la cucina»: era il 18, e lo conta il programma (2/1/2027)."""
import datetime
import time

from casa_finta import DOC, RIGA, F, fine, jack, pulita, ver  # noqa: F401

from app import ieri_di_quando as I
from app import ordine_chiesto as O

OGGI = datetime.date(2027, 1, 2)


def una(testo, nome="appunti.txt"):
    return [r.rpartition(" = ")[2] for r in I.righe({nome: testo}, OGGI)]


for testo, giorni in (
        ("giovedì 19 novembre\nIeri sono venuti a montare la cucina", ["mercoledì 18 novembre"]),
        ("giovedì 10 dicembre\nIeri non è venuto nessuno. Stamattina ho telefonato, vengono mercoledì prossimo", ["mercoledì 9 dicembre", "giovedì 10 dicembre", "mercoledì 16 dicembre"]),
        ("MAIL SALVATA\nDa: Il Tasso\nData: 29/10/2026, 16:40\n\ndomani non riusciamo a consegnare", ["venerdì 30 ottobre 2026"]),
        ("19/11/26, 09:12 - Ada: ieri ho pagato il gas", ["mercoledì 18 novembre 2026"]),
        ("[20/11/26, 09:12:33] Ugo: tre giorni fa è passato, torna fra due settimane", ["martedì 17 novembre 2026", "venerdì 4 dicembre 2026"]),
        ("## 3 marzo 2026\nl'altro ieri neve, dopodomani si parte", ["domenica 1 marzo 2026", "giovedì 5 marzo 2026"]),
        ("lunedì 9 marzo 2026: venerdì scorso ferie", ["venerdì 6 marzo 2026"]),
        ("5 maggio\nieri pioggia", ["4 maggio"])):
    ver(una(testo) == giorni, "che giorno era", (testo, una(testo)))
for testo in ("lunedì 19 novembre 2026\nieri niente", "1 marzo\nieri pioggia", "lunedì 9 marzo 2026: mercoledì prossimo dal medico", "giovedì 19 novembre\nDall'oggi al domani è cambiato tutto, un domani si vedrà", "pagare il gas ieri",
              "19.90 - domani offerta", "19 novembre pagare il gas\nieri", "MAIL SALVATA\nData: 29/10/2026, 16:40\n\nVa bene\n\nIl 20/10/2026 Nora ha scritto:\ndomani vengo", "giovedì 19 novembre\nOggi come oggi costa troppo"):
    ver(not una(testo), "nel dubbio niente", (testo, una(testo)))
ver(una("19/11/2026\nieri", "spese.xlsx") == [], "in una tabella la data ha la sua colonna")
ver(I.nota({"a.txt": "niente di che"}, OGGI) == "" and "= mercoledì 18 novembre" in I.nota({"Documenti/a.txt": "giovedì 19 novembre\nIeri montata"}, OGGI), "la nota")
for brutto in ("ieri " * 40_000, "1/1 " * 40_000, "19 novembre: " + "fra " * 50_000, "lunedì " * 30_000, "> " * 80_000, "\n".join(["giovedì 19 novembre: ieri x"] * 8000), "[" * 100_000, "19/11/26, 09:12 - " * 12_000, " " * 150_000, "giovedì 19 novembre: " + "a " * 900 + "ieri"):
    da = time.thread_time()
    I.righe({"a.txt": brutto}, OGGI)
    ver(time.thread_time() - da < .6, "testi enormi", (brutto[:20], time.thread_time() - da))

# ---- i fatti in fila, dal primo all'ultimo
for chiede in ("Mi serve la storia dei fatti in fila, dal primo all'ultimo: una tabella, una riga per ogni fatto", "Metti tutti i fatti in ordine in una tabella", "Fammi la cronistoria in Word", "I fatti uno dopo l'altro, col giorno"):
    t = {"tabella": [["Data", "Che cosa è successo"], ["14/09/2026", "Contratto"], ["30/10/2026", "Non consegnano"], ["29/10/2026", "Avviso"], ["18/11/2026", "Montaggio"], ["16/11/2026", "Saldo"]]}
    O.nel_documento(t, chiede)
    ver([r[0][:5] for r in t["tabella"][1:]] == ["14/09", "29/10", "30/10", "16/11", "18/11"], "in fila per data", (chiede, t))
for chiede in ("Racconta la storia dei fatti di Verdolini", "Metti i nomi in una tabella, dal primo della classifica all'ultimo"):
    ver(not O.voluti(chiede), "qui nessun ordine di data", (chiede, O.voluti(chiede)))

# ---- letti dal PC: la nota arriva all'AI
pulita()
(DOC / "appunti cucina.txt").write_text("giovedì 19 novembre\nIeri sono venuti a montare la cucina.\n", encoding="utf-8")
r, _ = jack("Leggi appunti cucina.txt nei Documenti e dimmi quando hanno montato la cucina", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/appunti cucina.txt"]})], "L'hanno montata mercoledì 18 novembre.")
ver("18 novembre" in r["reply"], "la risposta giusta resta", r["reply"])
fine()
