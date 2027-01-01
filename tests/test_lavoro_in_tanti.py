"""Operai che si ammalano, e il posto pagato di piu' ma lontano (app/lavoro_in_tanti.py)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
for _n in ("SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_API_KEY"):
    os.environ[_n] = ""
from app import conti_comuni  # noqa: E402

fallite = 0
for domanda, *attesi in (
        ("Ho 4 operai che finiscono un muro in 6 giorni. Dopo 2 giorni uno si ammala. Quanti giorni in tutto?", "giorno di lavoro numero 8", "7,33"),
        ("Quattro operai finiscono un lavoro in 9 giorni. Dopo 3 giorni se ne aggiungono 2. Quanto ci mettono in tutto?", "in tutto 7 giorni"),
        ("4 operai fanno un muro in 6 giorni, quanto ci mettono 3 operai?", "= 8 giorni"),
        ("3 rubinetti riempiono una vasca in 4 ore, e con 2?", "6 ore"),
        ("se 2 persone fanno il viaggio in 4 ore, in 4 persone quanto ci mettono?", "sempre 4 ore"),
        ("se 5 macchine fanno 5 pezzi in 5 minuti, quanto ci mettono 100 macchine a fare 100 pezzi?", "5 minuti"),
        ("Consigliami cosa fare: ho due offerte, 1.450 netti vicino casa o 1.700 a 50 minuti di auto", "250 € al mese", "35 ore"),
        ("Mi offrono 1600 a 40 minuti di treno, oggi prendo 1400 sotto casa. Conviene?", "200 € al mese", "28 ore"),
        ("conviene un lavoro a 30 km da casa se mi pagano 150 euro in più?", "1.250"),
        ("Trova l'errore: 3/4 + 1/2 = 4/6", "minimo comune multiplo di 4 e 2 è 4", "5/4"),
        ("è giusto 1/3 + 1/6 = 1/2?", "è giusto"),
        ("controlla: 5/6 - 1/3 = 4/3", "= 3/6", "1/2"),
        ("Se compro una casa a 180.000 euro con il 20% di anticipo, quanto devo chiedere alla banca e quanto mi serve subito?", "144.000 €", "47.000-54.000 €"),
        # qui non si dice niente
        ("4 amici vanno in montagna in 3 giorni, quanto spendono a testa se sono 5?",),
        ("4 operai fanno 3 muri in 6 giorni, quanti muri fanno in 9 giorni 2 operai?", "|lavoro è"),
        ("Ho due offerte: 28.000 euro lordi l'anno o 31.000 a 40 minuti, quale conviene?",),
        ("L'appartamento costa 1200 al mese a 30 minuti dal lavoro o 900 a 50 minuti, quale conviene?",),
        ("Consigliami un film di 90 minuti per 2 persone",)):
    detto = " ".join(conti_comuni.fatti(domanda))
    ok = all((a[1:] not in detto) if a.startswith("|") else a in detto for a in attesi) if attesi else not detto
    fallite += not ok
    print("ok  " if ok else "FAIL", domanda[:90], "" if ok else detto)
print("\nTutto a posto." if not fallite else f"\n{fallite} da guardare")
sys.exit(bool(fallite))
