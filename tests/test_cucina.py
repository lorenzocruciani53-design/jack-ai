"""Le misure di cucina e di casa (app/cucina.py, 1/1/2027): giuste, uguali alle schede del manuale, e zitte quando la domanda dice altro. Senza AI e senza rete."""
import json
import pathlib
import re
import sys
import time
from datetime import datetime

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import cucina as C, risposte_svelte  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("quanti grammi è una tazza di farina?", "120 g"), ("quanti grammi sono 2 cups di zucchero", "400 g"), ("quanti grammi sono mezza tazza di burro?", "113 g"), ("quanti grammi in un cucchiaio di farina", "**7 g** se raso, **15 g** se colmo"),
                  ("quanto pesano 3 cucchiai rasi di zucchero", "27 g"), ("quanti grammi sono 2 cucchiaini di sale", "14 g"), ("quanti cucchiai di zucchero sono 100 grammi?", "11 cucchiai rasi**, o **6 colmi"), ("quanti cucchiai sono 50 g di farina", "7 cucchiai rasi**, o **3 colmi"),
                  ("quanto è un bicchiere d'acqua in ml", "200 ml"), ("quanti bicchieri d'acqua sono 1,5 litri", "7,5 bicchieri"), ("quanti cucchiaini ci sono in un cucchiaio?", "**2**"), ("quanta pasta per 4 persone?", "320 g"), ("quanto riso a testa?", "**80 g** a testa, pesato crudo"),
                  ("quanti ravioli per 4 persone", "500 g"), ("quanto riso per 15 persone", "1,2 kg"), ("quanta acqua per 500 g di pasta", "5 litri"), ("quanto sale per 3 litri d'acqua della pasta", "21-30 g"), ("200 gradi statico quanto è in ventilato?", "180 °C"), ("180 ventilato in statico", "200 °C"),
                  ("quanto cuoce un uovo sodo?", "9 minuti"), ("quanti minuti per le uova sode?", "9 minuti"), ("tempo di cottura uovo alla coque", "3-4 minuti"), ("quanto cuoce il riso integrale", "45 minuti"), ("quanto lievito per 1 kg di farina", "50 g fresco"), ("quanto lievito di birra per 500 g di farina", "25 g fresco"),
                  ("quanto pesa un litro di latte?", "1,03 kg"), ("quanto pesano 10 litri d'acqua", "10 kg"), ("quanti litri sono 10 kg di olio", "10,9 litri"), ("quanta vernice per 40 metri quadri?", "7 a 13 litri"), ("quanto consuma una stufa da 2000 watt in 3 ore", "6 kWh"), ("quanto consuma un forno da 2000 watt in un'ora", "")):
    r = C.risposta(q)
    chk(q, dentro in r if dentro else True, r)
for q in ("quanta pasta per un celiaco?", "quanta pasta integrale per 4 persone con poco appetito?", "quanto riso venere per 4 persone", "quanti grammi è una tazza di quinoa", "quanto cuoce un uovo di struzzo?", "quanto cuoce un uovo sodo nel microonde?", "quanto pesa un litro di sangue", "quanto lievito per dolci per 500 g di farina",
          "quanta pasta posso mangiare a dieta?", "200 gradi in friggitrice ad aria quanto è in forno", "quanta pasta per 4 bambini", "quanta pasta fredda per 4 persone", "quanto riso per 0 persone", "quanto cuoce la pasta?", "quanto sale per 5 litri di brodo", "quanti cucchiai di sciroppo per 20 kg", "quanta vernice per una porta"):
    chk(f"tace: {q}", not C.risposta(q), C.risposta(q))
# Gli stessi numeri delle schede, controllate sulle fonti
schede = {s["nome"]: s["sapere"] for f in ("cucina", "casa") for s in json.loads((RADICE / f"app/manuale_dati/{f}.json").read_text(encoding="utf-8"))}
cup, posate = schede["Cup delle ricette americane in grammi"], schede["Cucchiai e cucchiaini: quanti grammi sono"]
chk("le tazze come nel manuale", all(re.search(rf"{c}(?: pressato)? {g}\b", cup) for c, g in C._A_CUP.items()), C._A_CUP)
chk("i cucchiai come nel manuale", all(re.search(rf"{c}(?: grattugiato)? {r}" + (rf" e {co}" if co else ""), posate) for c, (r, co, _a, _b) in C._A_CUCCHIAI.items()))
chk("il cucchiaio italiano e' da 10 ml anche nelle risposte svelte", "circa 10 ml" in posate and "**10 ml**" in risposte_svelte.risposta("quanti ml sono un cucchiaio?", datetime(2027, 1, 1, 9)), risposte_svelte.risposta("quanti ml sono un cucchiaio?", datetime(2027, 1, 1, 9)))
for nome, pezzo in (("Uova sode, barzotte e alla coque: i minuti", "alla coque 3-4 minuti, barzotte 5-6, sode 9"), ("Forno statico o ventilato: quanti gradi cambiano", "si tolgono 20 gradi"), ("Acqua e sale per la pasta", "7-10 g di sale ogni 100 g"), ("Imbiancare casa: quanta pittura e come", "7-12 metri quadri"),
                    ("Lievito di birra: fresco e secco, quanto usarne", "con 7 g di fresco in 3-4; con 4 g"), ("Riso: quanto a testa e quanto cresce", "80 g a testa a crudo"), ("Quanta pasta a testa", "80 g a testa di pasta secca")):
    chk(f"come nel manuale: {nome}", pezzo in schede[nome], schede[nome])
t0 = time.perf_counter()
for brutto in ("quanti grammi " * 9, "quanta pasta " + "a " * 60, "quanti cucchiai di " + "a " * 55, "1" * 139, "quanto consuma un " + "a " * 55, "200 gradi " * 13):
    C.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
