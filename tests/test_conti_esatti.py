"""Parole, IBAN, partita IVA, codice fiscale e giorni lavorativi (app/conti_esatti.py). Senza AI."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="", NVIDIA_API_KEY="", GROQ_API_KEY="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, pathlib, sys, time
from datetime import date, timedelta
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router, config, conti_esatti as C, da_stampare
assert not config.SUPABASE_URL
OGGI = date(2026, 12, 31)
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

BUONO = "IT60X0542811101000000123456"   # l'esempio che si trova in tutte le guide
for q, inizio in ((f"questo iban è giusto? {BUONO}", "Sì"), ("controlla questo iban: IT60 X054 2811 1010 0000 0123 456", "Sì"), ("l'iban DE89 3704 0044 0532 0130 00 è valido?", "Sì"), ("l'iban GB82 WEST 1234 5698 7654 32 è giusto?", "Sì"),
                  ("questo iban è giusto? IT60X0542811101000001234567", "No"), ("iban giusto? IT60X05428111010000012345", "No"), ("la partita iva 00743110157 è corretta?", "Sì"), ("la partita iva 00743110158 è corretta?", "No"), ("la partita iva 0074311015 è corretta?", "No"),
                  ("il codice fiscale RSSMRA85T10A562S è giusto?", "Sì"), ("il codice fiscale rssmra85t10a562t è giusto?", "No")):
    chk(f"{inizio}: {q}", C.risposta(q, OGGI).startswith(inizio), C.risposta(q, OGGI))
sbagli = [BUONO[:k] + str((int(BUONO[k]) + 1) % 10) + BUONO[k + 1:] for k in range(5, 27)] + [BUONO[:k] + BUONO[k + 1] + BUONO[k] + BUONO[k + 2:] for k in range(5, 26) if BUONO[k] != BUONO[k + 1]]
chk("una cifra sbagliata o due scambiate si vedono sempre", all(C.iban(x).startswith("No") for x in sbagli))
for testo, n in (("il gatto dorme sul divano e sogna un topo rosso", 10), ("l'albero è alto", 4), ("Un po' di sale, 3 uova\ne pepe.", 8), ("ciao", 1)):
    chk(f"parole: {testo[:30]}", f"**{n} parol" in C.risposta(f"quante parole ha questo testo: {testo}", OGGI), C.risposta(f"quante parole ha questo testo: {testo}", OGGI))
chk("i caratteri", "15 caratteri, spazi compresi (13 senza)" in C.risposta("quanti caratteri ha questo testo: l'albero è alto", OGGI), C.risposta("quanti caratteri ha questo testo: l'albero è alto", OGGI))
for q, atteso in (("che giorno sarà tra 45 giorni lavorativi?", "lunedì 8 marzo 2027"), ("quanti giorni lavorativi ci sono a gennaio 2027?", "**19 giorni"), ("quanti giorni lavorativi ci sono ad aprile?", "Ad aprile 2027 ci sono **22"), ("quanti giorni lavorativi dal 4 gennaio al 15 gennaio 2027?", "**9 giorni"),
                  ("che giorno è 10 giorni lavorativi dal 24 dicembre 2026?", "martedì 12 gennaio 2027")):
    chk(q, atteso in C.risposta(q, OGGI), C.risposta(q, OGGI))
# contati in un altro modo
feste = {**da_stampare.feste(2027), **da_stampare.feste(2028)}
giorni = [OGGI + timedelta(k) for k in range(1, 700)]
lavoro = [g for g in giorni if g.isoweekday() < 6 and g not in feste]
chk("tutti i giorni fino a 300", all(f" {lavoro[n - 1].day} {C._MESI[lavoro[n - 1].month - 1]} {lavoro[n - 1].year}**" in C.risposta(f"che giorno sarà tra {n} giorni lavorativi?", OGGI) for n in range(2, 300)))
for q in ("cos'è un iban valido?", "quante parole conosce un bambino?", "ho 5 giorni lavorativi di ferie, che faccio?", "il mio iban dove lo trovo?", "scrivimi un testo di 100 parole: tema il mare", "quanti giorni lavorativi ha il preavviso?", "il codice fiscale è giusto metterlo nel curriculum?", "che giorno sarà tra 45 giorni lavorativi dal 3/2?"):
    chk(f"non è suo: {q}", C.risposta(q, OGGI) == "", C.risposta(q, OGGI))
r = asyncio.run(ai_router.chat_completion([], f"questo iban è giusto? {BUONO}", username="prova_conti"))["reply"]
chk("dalla chat", r.startswith("Sì, **IT60"), r)
prima = time.process_time()
for t in ("iban giusto? " + "IT60 " * 1100, "quante parole ha questo testo: " + "a'" * 2900, "che giorno sarà tra 9 giorni lavorativi " + "dal " * 25, "quante parole " + "ha " * 1900, "iban valido " + "A1" * 100):
    C.risposta(t, OGGI)
chk("i testi strani non rallentano", time.process_time() - prima < 1, time.process_time() - prima)
print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
