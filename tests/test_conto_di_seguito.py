"""«E se siamo in 8?», «e a Tokyo?»: la domanda intera ripresa da quella di prima (app/conto_di_seguito.py). Senza AI."""
import asyncio
import os
import pathlib
import re
import sys
import time

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if (RADICE / ".env").exists():   # mai le chiavi vere in una prova
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
            os.environ[m[1]] = ""
os.environ["SECRET_KEY"] = "prova"
from app import ai_router, config, conto_di_seguito as Q  # noqa: E402

assert not config.SUPABASE_URL
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else extra)


def dopo(prima, risposta="ok"):
    return [{"role": "user", "content": prima}, {"role": "assistant", "content": risposta}]


for prima, seguito, atteso in (
        ("siamo in 6 e il conto è 90 euro, quanto a testa?", "e se siamo in 8?", "siamo in 8 e il conto è 90 euro, quanto a testa"),
        ("20% di 150", "e di 300?", "20% di 300"), ("20% di 150", "e il 30%?", "30% di 150"), ("20% di 150", "e il trenta per cento?", "30% di 150"),
        ("che ore sono a New York?", "e a Tokyo?", "che ore sono a tokyo"), ("quanti giorni mancano a Natale?", "e a Pasqua?", "quanti giorni mancano a pasqua"),
        ("quanti giorni ha febbraio 2028?", "e marzo?", "quanti giorni ha marzo"), ("il 12 marzo che giorno è?", "e il 15 aprile?", "il 15 aprile che giorno è"),
        ("quanti giorni al 20 gennaio?", "e al 3 febbraio?", "quanti giorni al 3 febbraio"), ("testa o croce", "di nuovo", "testa o croce"),
        ("leggo 20 pagine al giorno, il libro ne ha 480 quanti giorni?", "e se ne leggo 30?", "leggo 30 pagine al giorno, il libro ne ha 480 quanti giorni"),
        ("la benzina costa 1,80, 40 litri quanto spendo?", "e 50 litri?", "la benzina costa 1,80, 50 litri quanto spendo"), ("2 elevato alla 10", "e alla 12?", "2 elevato alla 12"),
        # non e' chiaro che cosa cambia, o si parla d'altro: si tace
        ("siamo in 6 e il conto è 90 euro, quanto a testa?", "e 2 non pagano?", ""), ("ho 3 gatti", "e 2 cani?", ""), ("compra 3 mele", "e 5 pere?", ""), ("quanto fa 7+5, 11?", "o 12?", ""),
        ("quanti anni ha Totti?", "e Del Piero?", ""), ("ho 20 euro", "e tu?", ""), ("20% di 150", "grazie", ""), ("20% di 150", "ho 300 euro", ""), ("scrivi una poesia", "di nuovo", "")):
    chk(f"«{prima[:40]}» poi «{seguito}»", Q.intera(seguito, dopo(prima)) == atteso, Q.intera(seguito, dopo(prima)))
chk("due di fila", Q.intera("e il 30%?", dopo("20% di 150") + dopo("e di 300?")) == "30% di 300", Q.intera("e il 30%?", dopo("20% di 150") + dopo("e di 300?")))
chk("dopo un'altra domanda non si torna indietro", Q.intera("e di 300?", dopo("20% di 150") + dopo("chi era Dante?")) == "")
chk("dopo un testo lungo non si torna indietro", Q.intera("e di 300?", dopo("20% di 150") + dopo("parola " * 200)) == "")
chk("il risultato di prima", Q.operazione("e diviso 2?", dopo("quanto fa 25 x 4", "25 × 4 = **100**.")) == "quanto fa 100 diviso 2")
chk("niente risultato, niente conto", Q.operazione("più 3", dopo("ciao", "Ciao! Come va?")) == "")
chk("un altro timer non parte da solo", Q.conto("e 10 minuti?", dopo("metti un timer di 5 minuti")) == "e 10 minuti?")
for strano in (None, 5, "", "e", "e " * 30, "e 5" * 30, "se", "e\n5"):
    chk(f"regge {str(strano)[:12]!r}", isinstance(Q.intera(strano, dopo("20% di 150")), str) and isinstance(Q.operazione(strano, [{"role": "assistant"}]), str))
da = time.perf_counter()
for brutto in ("e " + "9" * 60, "e " + "a" * 66, "e " + " " * 60 + "5", "e " + "1 " * 30):
    Q.intera(brutto, dopo("1 " * 290))
    Q.intera(brutto, dopo("a" * 590))
chk("veloce", time.perf_counter() - da < 1, time.perf_counter() - da)


async def dalla_chat():
    for prima, seguito, atteso in (("20% di 150", "e di 300?", "60"), ("che ore sono a New York?", "e a Tokyo?", "A Tokyo"), ("quanto fa 25 x 4", "e diviso 2?", "50"), ("quanti giorni ha febbraio 2028?", "e marzo?", "31")):
        r = await asyncio.wait_for(ai_router.chat_completion(dopo(prima, "25 × 4 = **100**." if "x 4" in prima else "ok"), seguito, username="ada_di_prova"), 15)
        chk(f"dalla chat, senza AI: «{seguito}»", atteso in r["reply"], r["reply"][:200])


asyncio.run(dalla_chat())
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
