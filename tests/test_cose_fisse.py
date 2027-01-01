"""Elementi chimici, regioni, pianeti, elenchi di scuola (app/cose_fisse.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import cose_fisse as C, luoghi  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("simbolo chimico dell'oro", "**Au**"), ("qual è il simbolo del ferro?", "**Fe**"), ("fe che elemento è", "**Ferro**"), ("numero atomico del carbonio", "**6**"), ("che elemento ha numero atomico 79", "**Oro**"), ("formula dell'acqua", "H₂O"), ("formula chimica del sale da cucina", "NaCl"), ("quante regioni ha l'Italia?", "**Venti**"),
                  ("capoluogo della Toscana", "**Firenze**"), ("qual è il capoluogo dell'Abruzzo", "**L'Aquila**"), ("province dell'umbria", "Perugia (PG), Terni (TR)"), ("quali sono le province della lombardia", "**12 province**"), ("regioni italiane e capoluoghi", "| Molise | Campobasso |"), ("pianeti in ordine", "8. Nettuno"), ("distanza terra luna", "384.400"),
                  ("velocità della luce", "299.792.458"), ("come si chiamano i sette nani", "Mammolo"), ("7 re di roma", "4. Anco Marzio"), ("quanto dura una partita di calcio", "**90 minuti**"), ("quanto dura una partita di pallavolo", "non ha un tempo fisso"), ("in quanti si gioca a pallavolo", "**6**"), ("quanti giocatori ha una squadra di calcio", "**11**, portiere"),
                  ("alfabeto nato", "**J** Juliett"), ("jack nell'alfabeto nato", "Juliett, Alfa, Charlie, Kilo"), ("spelling di Verdolini", "Venezia, Empoli, Roma, Domodossola"), ("mesi con 30 giorni", "aprile, giugno")):
    chk(q, dentro in C.risposta(q), C.risposta(q))
for q in ("oro", "prezzo dell'oro", "elemento d'arredo", "simbolo della pace", "che elemento è il fuoco", "formula uno", "formula dell'area del cerchio", "regione lazio bollo", "province", "capoluogo", "giocatori dell'inter", "quanto dura una partita di scacchi", "pianeti abitabili scoperti", "colori per la cucina", "velocità", "quante carte devo scartare",
          "i dieci comandamenti del buon venditore", "sensi di colpa", "spelling", "fiume più lungo del mondo", "province della sardegna"):
    chk(f"tace: {q}", not C.risposta(q), C.risposta(q))
chk("118 elementi, simboli e nomi tutti diversi", len(C._ELEMENTI) == 118 and len({s for s, _ in C._ELEMENTI}) == 118 and len({n for _, n in C._ELEMENTI}) == 118 and C._ELEMENTI[117] == ("Og", "oganesson"))
for i, (s, n) in enumerate(C._ELEMENTI, 1):
    if f"numero atomico **{i}**" not in C.risposta(f"simbolo chimico di {n}") or f"**{s}**" not in C.risposta(f"numero atomico {i} che elemento è"):
        chk(n, False, C.risposta(f"simbolo chimico di {n}"))
chk("venti regioni, le stesse delle province, e ogni capoluogo e' una provincia", len(C._CAPOLUOGHI) == 20 and {r for _n, r in luoghi._dati()["sigle"].values()} == set(C._CAPOLUOGHI) and all(c.lower() in luoghi._dati()["province"] for c in C._CAPOLUOGHI.values()), set(C._CAPOLUOGHI) ^ {r for _n, r in luoghi._dati()["sigle"].values()})
chk("le province, sommate, fanno quelle d'Italia", sum(len(re.findall(r"\([A-Z]{2}\)", C.risposta(f"province di {r}") or C.risposta(f"province della {r}"))) for r in C._CAPOLUOGHI if r != "Sardegna") == 102, [(r, C.risposta(f"province di {r}")[:20]) for r in C._CAPOLUOGHI])
chk("alfabeti di 26 parole in ordine", all([x[0].upper() for x in a] == [chr(65 + i) for i in range(26)] for a in (C._NATO, C._CITTA)))
t0 = time.perf_counter()
for brutto in ("quali sono i " * 6, "regioni " * 11, "nomi dei " * 9, "spelling di " * 7, "a " * 45):
    C.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
