"""«Ricordami di chiamare Ada domani alle 9», «svegliami alle 7», «che promemoria ho?»: giorno e ora detti, senza AI (app/promemoria_detto.py, 1/1/2027)."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="", NVIDIA_API_KEY="", GROQ_API_KEY="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import pathlib
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, config, promemoria, promemoria_detto as P  # noqa: E402
assert not config.SUPABASE_URL

ROMA = ZoneInfo("Europe/Rome")
ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ROMA)   # venerdi'
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


for detto, quando, testo, ripeti in (
        ("ricordami di chiamare Ada domani alle 9", "2027-01-02 09:00", "Chiamare Ada", ""), ("Ricordami tra 2 ore di togliere la torta.", "2027-01-01 11:20", "Togliere la torta", ""), ("svegliami alle 7", "2027-01-02 07:00", "Sveglia", ""),
        ("metti una sveglia per domani alle 6 e mezza", "2027-01-02 06:30", "Sveglia", ""), ("svegliami domani alle sei meno un quarto", "2027-01-02 05:45", "Sveglia", ""), ("metti un promemoria per il dentista il 12 gennaio alle 15:30", "2027-01-12 15:30", "Il dentista", ""),
        ("fra 20 minuti ricordami la pasta", "2027-01-01 09:40", "La pasta", ""), ("domani alle 9, ricordami di chiamare Ada", "2027-01-02 09:00", "Chiamare Ada", ""), ("ricordami tra un'ora e mezza la lavatrice", "2027-01-01 10:50", "La lavatrice", ""),
        ("ricordami fra mezz'ora di spegnere il forno", "2027-01-01 09:50", "Spegnere il forno", ""), ("ricordami di chiamare Ada alle 5 del pomeriggio", "2027-01-01 17:00", "Chiamare Ada", ""), ("ricordami di chiamare Ada alle 18", "2027-01-01 18:00", "Chiamare Ada", ""),
        ("ricordami di comprare due pizze stasera alle 7", "2027-01-01 19:00", "Comprare due pizze", ""), ("ricordami di pagare la bolletta il 15 gennaio alle dieci", "2027-01-15 10:00", "Pagare la bolletta", ""), ("mi ricordi di innaffiare tra 3 giorni alle 8?", "2027-01-04 08:00", "Innaffiare", ""),
        ("ricordami venerdì alle 9 di chiamare la banca e il commercialista", "2027-01-08 09:00", "Chiamare la banca e il commercialista", ""), ("ricordami lunedì sera alle 8 di chiamare Leo", "2027-01-04 20:00", "Chiamare Leo", ""), ("ricordami il 30/12 alle 9 di fare il conto", "2027-12-30 09:00", "Fare il conto", ""),
        ("ogni giorno alle 8 ricordami le pastiglie", "2027-01-02 08:00", "Le pastiglie", "giorno"), ("ricordami ogni lunedì alle 19 di buttare la carta", "2027-01-04 19:00", "Buttare la carta", "settimana"), ("ricordami dal lunedì al venerdì alle 7 e 30 lo zaino di Leo", "2027-01-04 07:30", "Lo zaino di Leo", "lavorativi"),
        ("ricordami ogni mese il 5 alle 9 di pagare l'affitto", "2027-01-05 09:00", "Pagare l'affitto", "mese"), ("ricordami alle 13 di mangiare", "2027-01-01 13:00", "Mangiare", ""), ("ricordami alle 11 di uscire", "2027-01-01 11:00", "Uscire", "")):
    r = P.chiesto(detto, ORA)
    chk(detto, r and (f"{r['quando']:%Y-%m-%d %H:%M}", r["testo"], r["ripeti"]) == (quando, testo, ripeti), r)
for detto in ("ricordami ogni lunedì di buttare la carta", "ricordami che domani alle 15 ho il dentista", "ricordami la riunione di domani alle 15", "ricordami di chiamare Ada alle 5", "ricordami alle 8 di chiamare Ada", "ricordami lunedì alle 9 di chiamare la banca e scrivi una mail a Leo",
              "ricordami cosa abbiamo detto ieri alle 9", "ricordami il 31 febbraio alle 9 di ridere", "ricordami di uscire un'ora prima della partita di domani alle 18", "ogni mattina alle 7 dimmi il meteo", "ricordami il compleanno di Leo il 3 maggio alle 9", "ricordamelo domani", "ricordami domani",
              "ricordami domani alle 9", "ricordami domani alle 9 o alle 10 di uscire", "come faccio a svegliarmi alle 7?", "ricordami di uscire entro domani alle 9", "svegliami", "ricordami domani alle 25 di uscire", "ricordami di chiamare Leo se domani alle 9 piove", "ricordami domani alle 8 di finirlo", "ricordami sabato alle 10 di pagare", "ricordami domani alle 9 di…", "ricordami se piove domani alle 9 di prendere l'ombrello", "ricordami il 2 gennaio 2026 alle 9 di uscire",
              "ricordami domani mattina alle 15 di uscire", "ricordami di prendere Leo a scuola alle 16 e Ada alle 17", "ricordami domani alle 3 di uscire", "ti ricordi cosa ho mangiato domani alle 9?", "", None, 7):
    r = P.chiesto(detto, ORA)
    chk(f"all'AI: {detto}", r is None, r)

# --- dalla chat, senza AI
CHI = "ada_promemoria"
def chat(q):
    return asyncio.run(ai_router.chat_completion([], q, username=CHI))["reply"]
adesso = datetime.now(ROMA)
domani = adesso.date() + timedelta(days=1)
r = chat("ricordami domani alle 9 di chiamare Leo")
p = promemoria.elenca(CHI)
chk("salvato davvero, alle 9 italiane", len(p) == 1 and datetime.fromisoformat(p[0]["quando"]).astimezone(ROMA).replace(tzinfo=None) == datetime(domani.year, domani.month, domani.day, 9) and p[0]["testo"] == "Chiamare Leo", p)
chk("lo dice bene", "alle 09:00 ti ricordo di chiamare Leo" in r and "notifiche sono spente" in r, r)
chk("chiesto due volte, uno solo", chat("ricordami domani alle 9 di chiamare Leo").startswith("Questo promemoria c'era già") and len(promemoria.elenca(CHI)) == 1)
r = chat("ricordami fra due ore di spegnere il forno")
chk("fra due ore, e due volte uno solo", r.startswith("Va bene: oggi alle ") | r.startswith("Va bene: domani") and "ti ricordo di spegnere il forno." in r and "notifiche sono spente" in r and len(promemoria.elenca(CHI)) == 2, r)
promemoria.elimina(CHI, str(next(x["id"] for x in promemoria.elenca(CHI) if "forno" in x["testo"])))
r = chat("svegliami domani alle 6 e mezza")
chk("la sveglia squilla come una chiamata", "sveglia domani" in r.lower() and any(x["testo"].startswith("📞") for x in promemoria.elenca(CHI)), (r, promemoria.elenca(CHI)))
chat("ricordami ogni lunedì alle 19 di buttare la carta")
chk("ripetuto due volte: uno solo", chat("ricordami ogni lunedì alle 19 di buttare la carta").startswith("Questo promemoria c'era già: ogni lunedì") and len(promemoria.elenca(CHI)) == 3, promemoria.elenca(CHI))
r = chat("che promemoria ho?")
chk("l'elenco", "3 promemoria" in r and "Ogni lunedì alle 19:00**: Buttare la carta" in r and "sveglia" in r and "📞" not in r and "[" not in r, r)
r = chat("togli il promemoria di Leo")
chk("tolto quello giusto", r.startswith("Tolto: «Chiamare Leo», domani") and len(promemoria.elenca(CHI)) == 2, r)
chk("quale? lo chiede l'AI", P.gestisci(CHI, ("togli", "annulla il promemoria"), adesso) == "" and P.gestisci(CHI, ("togli", "annulla il promemoria del dentista"), adesso) == "" and len(promemoria.elenca(CHI)) == 2)
r = chat("annulla la sveglia")
chk("la sveglia sola", r.startswith("Tolto: «sveglia»") and len(promemoria.elenca(CHI)) == 1, r)
chk("nessuna sveglia da togliere", "Non hai sveglie" in chat("annulla la sveglia"))
chat("togli il promemoria della carta")
chk("nessun promemoria", chat("che promemoria ho?") == "Non hai promemoria in attesa." and not promemoria.elenca(CHI))
for detto in ("elimina tutti i promemoria", "togli la sveglia dal telefono", "che promemoria di marketing ho per il blog?", "cancella il promemoria e scrivi a Leo"):
    chk(f"non lo gestisce: {detto}", P.gestisce(detto) is None, P.gestisce(detto))
t0 = time.perf_counter()
for brutto in ("ricordami " + "domani alle 9 " * 13, "ricordami " + "e " * 90, "ricordami alle " + "1" * 180, "alle 9 " * 28, "svegliami tra " * 14, "togli la sveglia " + "del " * 30, "ricordami" + " " * 185, "jack " * 39):
    P.chiesto(brutto, ORA), P.gestisce(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .5, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
