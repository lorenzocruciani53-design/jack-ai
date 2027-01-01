"""Date, ferie e fusi orari con una risposta sola (app/date_piccole.py, 1/1/2027)."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import json, pathlib, re, sys, time
from datetime import date, datetime
from zoneinfo import ZoneInfo
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import date_piccole as D, ragionamento

male = []
def chk(nome, c, extra=""):
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:300])
    male.extend([] if c else [nome])

ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ZoneInfo("Europe/Rome"))
ESTATE = datetime(2027, 7, 1, 9, 0, tzinfo=ZoneInfo("Europe/Rome"))
for chiesto, dentro in {
    "se sono le 9 a Roma che ore sono a New York?": "**03:00** (6 ore indietro)", "che ore sono a Tokyo adesso?": "**17:20** (8 ore avanti)", "quando qui sono le 18 che ora è a Londra?": "**17:00** (1 ora indietro)",
    "riunione alle 15 di New York, che ora è da noi?": "Qui sono le **21:00**", "se a Los Angeles sono le 20 che ore sono qui?": "**05:00** del giorno dopo", "che ore sono a Mumbai?": "**13:50** (4 ore e 30 minuti avanti)",
    "che giorno è l'ultimo venerdì di marzo?": "**venerdì 26 marzo 2027**", "il primo lunedì di febbraio": "**lunedì 1° febbraio 2027**", "quanti lunedì ci sono a maggio 2027?": "**5**: 3, 10, 17, 24 e 31", "quanti giorni ha febbraio 2028?": "**29 giorni**",
    "quando cambia l'ora?": "**domenica 28 marzo 2027**", "quando torna l'ora solare?": "**domenica 31 ottobre 2027**", "in che settimana dell'anno siamo?": "**53** del 2026",
    "quanti giorni di ferie mi servono dal 4 al 15 gennaio?": "**9 giorni**, se lavori dal lunedì al venerdì (mercoledì 6 gennaio è festa e non si conta). Se lavori anche il sabato sono 10.",
    "quanti giorni di ferie mi servono dal 27 dicembre al 7 gennaio?": "**7 giorni**", "in che anno compio 50 anni se sono del 1984?": "**2034**", "sono nato nel 1995 quanti anni ho?": "**31**", "mio nonno è nato nel 1938 e morto nel 2011 quanti anni aveva?": "**73**",
    "quanti giorni mancano al 30 febbraio?": "non esiste", "che giorno è il 31 aprile?": "ha 30 giorni", "ho 25 anni, tra quanti anni ne avrò 40?": "**15 anni**",
}.items():
    r = D.risposta(chiesto, ORA)
    chk(chiesto[:70], dentro in r, r)
chk("d'estate Tokyo e' a sette ore", "**16:00** (7 ore avanti)" in D.risposta("che ore sono a Tokyo?", ESTATE), D.risposta("che ore sono a Tokyo?", ESTATE))
chk("chi sta altrove parte da casa sua", "Qui" not in D.risposta("che ore sono a Roma?", ORA.astimezone(ZoneInfo("America/New_York"))) and "**09:20** (6 ore avanti)" in D.risposta("che ore sono a Roma?", ORA.astimezone(ZoneInfo("America/New_York"))))
chk("tutti i posti hanno un fuso vero", all(D.risposta(f"che ore sono a {c}?", ORA) for c in D._CITTA if c not in ("roma",)), [c for c in D._CITTA if not D.risposta(f"che ore sono a {c}?", ORA)])
for altro in ("che ore sono?", "che ore sono a Verdolandia?", "a che ora chiude la farmacia a Roma?", "che tempo fa a Tokyo?", "quanti giorni mancano a marzo?", "quando cambia l'orario dei treni?", "il primo marzo", "quanti giorni mancano al 30 marzo?", "che giorno è il 29 febbraio 2028?", "ferie dal 4 al 15 gennaio, scrivi la mail",
              "che giorno è oggi?", "quanti lunedì devo lavorare?", "se sono le 27 a Roma che ore sono a Londra?", None, 5, ""):
    chk(f"non e' sua: {altro!r}", D.risposta(altro, ORA) == "", D.risposta(altro, ORA))
n = ragionamento.fatti_certi("incinta, ultime mestruazioni il 10 novembre, quando nasce?", datetime(2027, 1, 1, 9))
chk("le ultime mestruazioni sono passate", "17 agosto 2027" in n and "7 settimane e 3 giorni" in n and "novembre 2027" not in n, n)
n = ragionamento.fatti_certi("volo di 11 ore e 20, parto alle 13:10, fuso +7, che ora è quando arrivo?", datetime(2027, 1, 1, 9))
chk("all'arrivo l'ora e' quella di la'", "07:30 del giorno dopo" in n, n)
chk("il fuso indietro", "le 18:00" in D.volo("parto alle 14, volo di 10 ore, fuso -6") and "segna le 18:00" in D.volo("parto alle 14, volo di 10 ore, fuso -6"), D.volo("parto alle 14, volo di 10 ore, fuso -6"))
for chiesto, dentro in {
    "dal 28 dicembre al 3 gennaio quante notti?": ("6 notti", "28 dicembre 2026"), "quanti giorni tra il 15 marzo e il 2 aprile?": ("18 giorni",), "3 giorni prima del 2 marzo": ("sabato 27 febbraio 2027",), "il 31 gennaio più un mese": ("28 febbraio 2027",),
    "ogni 15 giorni a partire dal 7 gennaio, dimmi le prossime 4 date": ("22 gennaio", "6 febbraio", "21 febbraio"), "antibiotico ogni 8 ore, prima dose alle 7": ("07:00, 15:00, 23:00", "3 volte"), "ho 14 giorni per restituire, pacco arrivato il 28 dicembre": ("lunedì 11 gennaio 2027",),
    "garanzia 2 anni comprato il 15/3/2025": ("15 marzo 2027",), "turno 22-6 quante ore sono?": ("sono 8 ore",), "quando è carnevale 2027?": ("martedì 9 febbraio 2027", "10 febbraio"), "quando è la pentecoste 2027?": ("domenica 16 maggio 2027",),
}.items():
    n = ragionamento.fatti_certi(chiesto, datetime(2027, 1, 1, 9, 20))
    chk(chiesto[:60], all(x in n for x in dentro), n)
for altro in ("il 15 marzo ho il dentista e poi 2 giorni di ferie", "quando è il compleanno di Ada?", "turno 22-6 domani, avvisa Ada", "ogni 8 ore bevo", "ho saltato la dose, ogni 8 ore dalle 7", "30 giorni lavorativi prima del 2 marzo", "compleanno il 12 luglio", "", None):
    chk(f"niente scadenza: {altro!r}", D.scadenze_e_orari(altro, datetime(2027, 1, 1, 9)) == "", D.scadenze_e_orari(altro, datetime(2027, 1, 1, 9)))
frasi = set()
for f in [*RADICE.glob("scripts/**/*.json"), *RADICE.glob("app/manuale_dati/*.json")]:
    frasi |= {x for x in re.findall(r'"((?:[^"\\]|\\.){8,160})"', f.read_text(encoding="utf-8", errors="replace"))}
t = time.time()
prese = [x for x in frasi if D.risposta(x, ORA)]
sole = [(x, r) for x in frasi if (r := D.scadenze_e_orari(x, datetime(2027, 1, 1, 9)))]
print("   scadenze:", len(sole), *sole[:25], sep="\n      ")
chk(f"su {len(frasi)} frasi vere ne prende poche", len(prese) < 40, prese[:10])
print("   ", prese[:20])
for x in ("se " * 50, "che ore sono a " * 10, "quanti giorni di ferie " * 7, "parto alle 1 fuso " * 20):
    D.risposta(x, ORA); D.volo(x); D.scadenze_e_orari(x, ORA); D.gravidanza(x, date(2027, 1, 1))
chk("veloce", time.time() - t < 15, time.time() - t)
from app import tempo
for detto, atteso in {"sono nato il dodici maggio del duemila quanti anni ho?": "26 anni, 7 mesi e 20 giorni", "nato il tre giugno millenovecentottantacinque, quanti anni ho?": "41 anni", "tra quanto è Pasqua?": "86 giorni",
                      "dormo dalle undici e mezza di sera alle sette quante ore sono?": "7 ore e 30 minuti", "lavoro dalle 8 di sera alle 10 quante ore sono?": "passano 2 ore"}.items():   # l'anno a parole si perdeva (1/1/2027)
    chk(f"a voce: {detto}", atteso in " ".join(tempo.fatti(detto, ORA)), tempo.fatti(detto, ORA))
for detto, atteso in {"mia nonna ha novantadue anni in che anno è nata?": "**1935**", "ho 34 anni in che anno sono nato?": "**1993**", "sono nato nel duemila quanti anni ho?": "**27**"}.items():
    chk(f"a voce: {detto}", atteso in D.risposta(detto, ORA), D.risposta(detto, ORA))
chk("duemila euro non e' un anno", tempo.anni_in_cifre("quanto manca del duemila euro di maggio") == "quanto manca del duemila euro di maggio")
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
