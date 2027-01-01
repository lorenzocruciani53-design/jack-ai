"""Le frasi di sempre in sette lingue (app/frasario.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import re
import sys
import time
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import feste_e_giorni, forme_corte, frasario as F  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("come si dice grazie in giapponese?", "(arigatō)"), ("come si dice ti amo in francese", "**Je t'aime**."), ("buon compleanno in spagnolo", "**¡Feliz cumpleaños!**"), ("traduci buongiorno in inglese", "**Good morning**."), ("come si dice in tedesco aiuto", "**Hilfe!**"),
                  ("il conto per favore in francese", "**L'addition, s'il vous plaît**."), ("come si dice «quanto costa» in tedesco", "**Wie viel kostet das?**"), ("traduci in inglese: a domani", "**See you tomorrow**."), ("frasi utili in spagnolo", "| Dov'è il bagno | ¿Dónde está el baño? |"), ("frasario tedesco", "| Grazie | Danke |")):
    chk(q, dentro in F.risposta(q), F.risposta(q))
for q in ("traduci domani vado al mare in inglese", "grazie in cinese", "ho preso 8 in inglese", "grazie mille per l'aiuto in inglese", "compito in tedesco", "verifica in francese", "traduci in inglese", "come si dice in inglese", "salute in inglese", "grazie", "sono bravo in inglese", "ciao in inglese e in francese", "frasi d'amore in francese"):
    chk(f"tace: {q}", not F.risposta(q), F.risposta(q))
righe = [[x.strip() for x in r.split(" | ")] for r in F._RIGHE.split("\n")]
chk("ogni frase c'e' in tutte le lingue", all(len(r) == 1 + len(F._LINGUE) and all(r) for r in righe), [r[0] for r in righe if len(r) != 1 + len(F._LINGUE)])
chk("giapponese e greco hanno sempre la pronuncia", all(re.search(r"\([a-zāēīōūáéíóúA-Z' ,?….-]+\)", r[i]) for r in righe for i in (6, 7)), [r[0] for r in righe for i in (6, 7) if "(" not in r[i]])
chk("le risposte: grassetto chiuso, maiuscola e fine", all((x := F.risposta(f"come si dice {k} in {l}")).count("**") == 2 and re.match(r"\*\*[¡¿]?[^a-z]", x) and x[-1] in ".!?)*" for k in F._FRASI for l in F._LINGUE), [(k, l, F.risposta(f"come si dice {k} in {l}")) for k in F._FRASI for l in F._LINGUE if not re.match(r"\*\*[¡¿]?[^a-z]", F.risposta(f"come si dice {k} in {l}"))][:5])
for q, dentro in (("domani è festa?", "non è festa"), ("è festa il 2 giugno?", "Festa della Repubblica"), ("il 15 agosto è festa", "Ferragosto"), ("domenica è festa?", "domenica"), ("mercoledì si lavora?", "Epifania")):
    r = feste_e_giorni.risposta(q, date(2027, 1, 1))
    chk(q, dentro in r, r)
for q, lunga in (("che segno zodiacale sono se nato il 3 marzo", "che segno è il 3 marzo"), ("quanti giorni a natale", "quanti giorni mancano a natale"), ("password sicura", "crea una password")):
    chk(q, forme_corte.lunga(q) == lunga, forme_corte.lunga(q))
t0 = time.perf_counter()
for brutto in ("come si dice " * 6, "traduci in inglese " * 4, "frasi utili " * 6, "in inglese " * 7):
    F.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .1, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
