"""«fammi un sudocu», «sveglia ore 7 dmn»: la frase coi tasti giusti, solo per chi risponde senza AI (app/battitura.py, 1/1/2027)."""
import glob
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="", NVIDIA_API_KEY="", GROQ_API_KEY="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import pathlib
import re
import sys
import time
from collections import Counter

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, battitura as B, config, promemoria  # noqa: E402
assert not config.SUPABASE_URL
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for detto, atteso in (("fammi un sudocu", "fammi un sudoku"), ("qunati giorni mancano a natale", "quanti giorni mancano a natale"), ("quando fa 25 per 4", "quanto fa 25 per 4"), ("qnt giorni mancano", "quanti giorni mancano"), ("ricordami dmn alle 9", "ricordami domani alle 9"), ("fammi un cruci verba", "fammi un cruciverba"),
                      ("tabellina 7", "tabellina del 7"), ("fammi un sudoku", ""), ("foglia di quercia", ""), ("la cartella del castello", ""), ("quando arriva Marco?", ""), ("fammi un cartello con scritto: sudocu", ""), ("fammi un cartelo con scritto calendaro", "fammi un cartello con scritto calendaro"),
                      ("scrivi a pasword@esempio.it", ""), ("apri www.calendaro.it", ""), ("aprilo adesso", ""), ("quando è san gennaro", ""), ("rimani qui", ""), ("che tempo fa a manzano", ""), ("mio figlio è mancino", ""), ("", ""), (None, "")):
    chk(f"{detto}", B.corretta(detto) == atteso, B.corretta(detto))
# Nessuna parola vera viene cambiata: tutte quelle usate almeno tre volte nei testi del manuale.
parole = Counter()
for f in glob.glob(str(RADICE / "app/manuale_dati/*.json")):
    parole.update(re.findall(r"(?<![\w\\])[a-zà-ÿ]{5,20}", open(f, encoding="utf-8").read().lower()))
cambiate = [p for p, n in parole.items() if n >= 3 and B._una(p, "") is False and re.sub(r"\w+", B._parola, p) != p]
chk(f"{len(parole)} parole vere: nessuna cambiata", len(parole) > 5000 and not cambiate, cambiate)


def chat(q):
    return asyncio.run(ai_router.chat_completion([], q, username="ada_battitura"))["reply"]


chk("dalla chat: il sudoku parte", "Sudoku.pdf" in chat("fammi un sudocu"))
r = chat("sveglia ore 7 dmn")
chk("dalla chat: la sveglia", "sveglia" in r and len(promemoria.elenca("ada_battitura")) == 1, r)
r = chat("ricordami dmn alle 18 di chiamare Leo")
chk("«dmn» e' il giorno, non il testo", r.startswith("Va bene: domani,") and "alle 18:00 ti ricordo di chiamare Leo." in r, r)
t0 = time.perf_counter()
for brutto in ("quanot " * 28, "a" * 199, "sudocu " * 28, "è" * 199):
    B.corretta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
