"""All'avvio: gli avvisi sulle impostazioni che mancano (solo sul server pubblico)."""
import importlib, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
from app import config, controllo_avvio

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


config.SERVER_PUBBLICO = False
ver(controllo_avvio.avvisi() == [], "Jack di casa: nessun avviso")
config.SERVER_PUBBLICO = True
config.SITE_URL = "https://jack-ai.local"
os.environ.update(STRIPE_SECRET_KEY="sk_test_x", STRIPE_WEBHOOK_SECRET="", BREVO_API_KEY="", RESEND_API_KEY="")
testi = " ".join(controllo_avvio.avvisi())
ver("SITE_URL" in testi and "STRIPE_WEBHOOK_SECRET" in testi and "chiavi di prova" in testi, "sito, webhook e chiavi di prova")
ver("servizio email" in testi, "niente email")
os.environ["STRIPE_SECRET_KEY"] = ""
t2 = " ".join(controllo_avvio.avvisi())
ver("STRIPE_WEBHOOK_SECRET" not in t2 and "chiavi di prova" not in t2, "senza Stripe nessun avviso sul webhook")
# Google: per utenti europei solo a pagamento (condizioni dell'API Gemini)
from app import provider_ai
config.GOOGLE_API_KEY, config.GOOGLE_A_PAGAMENTO = "chiave-finta", False
ver("GOOGLE_A_PAGAMENTO" in " ".join(controllo_avvio.avvisi()), "chiave Google senza fatturazione: avviso")
ver("gemini" not in [x.id for x in provider_ai.provider_configurati()], "e Gemini non fa da riserva")
config.GOOGLE_A_PAGAMENTO = True
ver("GOOGLE_A_PAGAMENTO" not in " ".join(controllo_avvio.avvisi()), "con la fatturazione nessun avviso")
ver("gemini" in [x.id for x in provider_ai.provider_configurati()], "e Gemini torna di riserva")
config.GOOGLE_API_KEY, config.GOOGLE_A_PAGAMENTO = "", False
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
