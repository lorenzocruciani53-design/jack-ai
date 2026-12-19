"""Falle trovate nel controllo di piani e pagamenti: amministratore con l'email giusta, Claude gratis da un
account eliminato, carta finta di Stripe sul server vero. Niente servizi veri."""
import os, sys, asyncio, pathlib
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="",
                  PIANI_ASSEGNATI="regalato.prova:max", AMMINISTRATORI="capo.prova", ANTHROPIC_API_KEY="",
                  STRIPE_SECRET_KEY="sk_test_finta", STRIPE_WEBHOOK_SECRET="", STRIPE_PROVA_PER="", SECRET_KEY="k",
                  BREVO_API_KEY="", RESEND_API_KEY="", SITE_URL="https://jack.prova")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import crediti, pagamenti, piani, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for amm in sorted(piani._amministratori()):
    nome = users.nome_da_email(f"{amm}@sito-qualsiasi.it")
    chk(f"registrarsi con l'email di un amministratore non da' quel nome ({amm})", nome != amm and not piani.amministratore(nome), nome)
chk("ne' quello di un piano regalato", users.nome_da_email("regalato.prova@x.it") != "regalato.prova")
chk("un nome normale resta com'e'", users.nome_da_email("mario.rossi@x.it") == "mario.rossi")
chk("i nomi del banco di prova non si danno a una persona", not users.nome_da_email("banco_jack@x.it").startswith("banco_"))

chi = crediti._chi("account.eliminato")
chk("account che non esiste piu': niente Claude gratis", chi and not chi.get("interno") and chi.get("claude") is False, chi)
chk("il banco di prova resta interno", crediti._chi("banco_jack").get("interno"))

users.registra("anna.soldi", "anna@x.it", "password123", confermata=True)
try:
    asyncio.run(pagamenti.crea_pagamento("anna.soldi", {"euro": 10}))
    chk("chiave di prova sul server vero: una persona qualsiasi non paga con la carta finta", False)
except pagamenti.PagamentoError as e:
    chk("chiave di prova sul server vero: una persona qualsiasi non paga con la carta finta", "non sono ancora aperti" in str(e), str(e))
chk("l'amministratore invece puo' provare", not pagamenti._solo_prove_per("capo.prova"))
os.environ["STRIPE_SECRET_KEY"] = "sk_live_finta"
chk("con la chiave vera vale per tutti", not pagamenti._solo_prove_per("anna.soldi"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
