import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="prova", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import asyncio, sys
sys.path.insert(0, str(RADICE))
import os; os.environ.setdefault("SECRET_KEY", "t")
from app import ai_router, preferenze
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)
p, e = preferenze.valida({"istruzioni_personali": "  Dammi del tu.  "}); chk("valida e ripulisce", p == {"istruzioni_personali": "Dammi del tu."} and not e)
chk("troppo lunghe rifiutate", preferenze.valida({"istruzioni_personali": "x" * 1501})[1] is not None)
chk("tipo sbagliato rifiutato", preferenze.valida({"istruzioni_personali": 5})[1] is not None)
chk("predefinito vuoto", preferenze.ottieni("nessuno")["istruzioni_personali"] == "")
preferenze.imposta("prova_istr", {"istruzioni_personali": "Rispondi sempre in rima."})
chk("salvate per utente", preferenze.ottieni("prova_istr")["istruzioni_personali"] == "Rispondi sempre in rima.")
catturato = {}
async def finto(messages, model, tools):
    catturato["sys"] = messages[0]["content"]
    return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
ai_router._chiama_openrouter = finto
asyncio.run(ai_router.chat_completion([], "ciao", username="prova_istr"))
chk("entrano nel prompt di sistema", "Rispondi sempre in rima." in catturato["sys"] and "regole di sicurezza" in catturato["sys"])
asyncio.run(ai_router.chat_completion([], "ciao", username="altro_utente"))
chk("non si mescolano tra utenti", "in rima" not in catturato["sys"])
sys.exit(0 if ok else 1)
