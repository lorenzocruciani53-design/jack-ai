import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import asyncio, io, pathlib, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI_DIR=tempfile.mkdtemp())
from pptx import Presentation
from app import ai_router, main, presentazioni, promemoria as pm, push, storage
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))

dati = presentazioni.crea("Il mare", [{"titolo": "Coste", "punti": ["una", "due"]}, {"titolo": "Fondali", "punti": "solo uno"}], "prova")
ok(len(Presentation(io.BytesIO(dati)).slides) == 3, "PowerPoint vero: copertina e due diapositive")
try: presentazioni.crea("x", []); ok(False, "vuota")
except ValueError: ok(True, "senza diapositive dice cosa manca")

domani = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
a = pm.crea("u", "notizie del mattino", domani, ripeti="giorno", esegui=True)
ok(pm.da_eseguire(a) == "notizie del mattino" and pm.ripetizione(a) == "giorno", "attività ripetuta riconosciuta")
s = pm.crea("u", "latte", domani)
ok(not pm.da_eseguire(s) and not pm.ripetizione(s), "un promemoria normale resta tale")

interno = pm._ottieni_backend()._promemoria
ieri = (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat()
interno[a["id"]]["quando"] = ieri
avvisi = []
push.manda = lambda *x, **k: avvisi.append(x) or 1
async def finta(history, testo, **k): return {"reply": "ecco le notizie"}
ai_router.chat_completion = finta
da_fare = main._manda_promemoria_scaduti()
ok(len(da_fare) == 1 and main._manda_promemoria_scaduti() == [], "parte una volta sola")
ok(interno[a["id"]]["quando"] > datetime.now(timezone.utc).isoformat() and not interno[a["id"]]["notificato"], "spostata a domani")
asyncio.run(main._esegui_attivita(da_fare[0]))
conv = storage.elenca_conversazioni("u")
ok(conv and storage.messaggi(conv[0]["id"])[-1]["content"] == "ecco le notizie", "il risultato è in una chat nuova")
# Non piu' «Ho fatto: …» scritto dal codice a prescindere (21/12/2026): l'avviso porta l'inizio della risposta vera.
ok(avvisi[-1][2] == "ecco le notizie" and avvisi[-1][1].startswith("⏰"), "arriva l'avviso, con la risposta vera")
