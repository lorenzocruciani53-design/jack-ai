"""Falle trovate nel controllo di piani e pagamenti: amministratore con l'email giusta, Claude gratis da un
account eliminato, carta finta di Stripe sul server vero. Niente servizi veri."""
import os, sys, asyncio, pathlib
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="",
                  PIANI_ASSEGNATI="regalato.prova:max", AMMINISTRATORI="capo.prova", ANTHROPIC_API_KEY="",
                  STRIPE_SECRET_KEY="sk_test_finta", STRIPE_WEBHOOK_SECRET="", STRIPE_PROVA_PER="", SECRET_KEY="k",
                  BREVO_API_KEY="", RESEND_API_KEY="", SITE_URL="https://jack.prova")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import crediti, pagamenti, piani, preferenze, users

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

# ---- prova di Plus: una volta per casella email, non per account
users.registra("primo.prova", "mario.rossi+a@gmail.com", "x", confermata=True)
chk("il primo account ha la prova", piani.piano_di("primo.prova") == "plus")
users.registra("secondo.prova", "MarioRossi@googlemail.com", "x", confermata=True)
chk("la stessa email scritta diversa non ha una seconda prova", piani.piano_di("secondo.prova") == "gratis")
try:
    piani.avvia_prova("secondo.prova"); chk("ne' la puo' avviare a mano", False)
except ValueError:
    chk("ne' la puo' avviare a mano", True)
users.registra("terzo.prova", "altra.persona@x.it", "x", confermata=True)
chk("un'altra email la prova ce l'ha", piani.piano_di("terzo.prova") == "plus")
chk("lo stesso account non perde la sua prova", piani.piano_di("primo.prova") == "plus")

# ---- rimborsi e contestazioni tolgono i crediti comprati
os.environ["STRIPE_SECRET_KEY"] = "sk_test_finta"
users.registra("bruno.soldi", "bruno@x.it", "x", confermata=True)
crediti.aggiungi_extra("bruno.soldi", 1000)
preferenze.aggiorna_interni("bruno.soldi", lambda d: pagamenti._segna_acquisto(d, {"id": "cs_1", "pi": "pi_1", "centesimi": 1000, "crediti": 4000, "quando": "x"}))
crediti.aggiungi_extra("bruno.soldi", 4000)
prima = crediti._stato(preferenze.interni("bruno.soldi"), piani.piano_di("bruno.soldi"))["extra"]
carica = {"id": "ch_1", "object": "charge", "amount": 1000, "amount_refunded": 500, "payment_intent": "pi_1", "metadata": {"username": "bruno.soldi"}}
asyncio.run(pagamenti.gestisci_evento({"type": "charge.refunded", "data": {"object": carica}}))
dopo = crediti._stato(preferenze.interni("bruno.soldi"), piani.piano_di("bruno.soldi"))["extra"]
chk("rimborso di meta': tolti meta' dei crediti", prima - dopo == 2000, (prima, dopo))
asyncio.run(pagamenti.gestisci_evento({"type": "charge.refunded", "data": {"object": carica}}))
chk("lo stesso avviso due volte non toglie di nuovo", crediti._stato(preferenze.interni("bruno.soldi"), "gratis")["extra"] == dopo)
async def finto_stripe(metodo, percorso, dati=None, chiave_unica=None):
    return {**carica, "amount_refunded": 0}
vero = pagamenti._stripe; pagamenti._stripe = finto_stripe
asyncio.run(pagamenti.gestisci_evento({"type": "charge.dispute.created", "data": {"object": {"id": "dp_1", "charge": "ch_1"}}}))
pagamenti._stripe = vero
finale = crediti._stato(preferenze.interni("bruno.soldi"), "gratis")["extra"]
chk("contestazione: tolti tutti i crediti di quel pagamento", dopo - finale == 2000, (dopo, finale))

# ---- ricarica in attesa della banca: conta nel tetto e non ne parte un'altra
r = {"attiva": True, "euro": 10, "tetto": 25, "speso": 1000, "pi": "pi_sepa", "in_attesa": 1000, "pi_ts": 1000.0}
chk("con un addebito SEPA in attesa non parte un'altra ricarica", not crediti.ricarica_possibile(r, 2000.0))
chk("ne' dopo 8 giorni se supera il tetto", not crediti.ricarica_possibile({**r, "speso": 1000}, 1000.0 + 9 * 86400))
chk("senza niente in attesa si puo'", crediti.ricarica_possibile({**r, "pi": "", "in_attesa": 0}, 2000.0))

# ---- soldi veri: servono anche il segreto degli avvisi e i dati di chi vende
os.environ.update(STRIPE_SECRET_KEY="sk_live_finta", TITOLARE_NOME="N", TITOLARE_INDIRIZZO="I", TITOLARE_PIVA="1", SUPPORTO_EMAIL="e@x.it", STRIPE_WEBHOOK_SECRET="")
chk("chiave vera senza segreto degli avvisi: pagamenti spenti", not pagamenti.attivi())
os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_x"
chk("con il segreto si accendono", pagamenti.attivi())
# ---- soldi veri senza il cervello a pagamento: non si compra, ma si disdice e si spegne la ricarica
from app import config
def _errore(chiamata):
    try:
        asyncio.run(chiamata)
    except pagamenti.PagamentoError as exc:
        return str(exc)
    return ""
_chiave_ai, config.ANTHROPIC_API_KEY = config.ANTHROPIC_API_KEY, ""
CHIUSI = "non sono ancora aperti"
chk("senza chiave AI: niente crediti", CHIUSI in _errore(pagamenti.crea_pagamento("bruno.soldi", {"euro": 10, "consenso": True})))
chk("senza chiave AI: niente piano", CHIUSI in _errore(pagamenti.scegli_piano("bruno.soldi", "plus", consenso=True)))
chk("senza chiave AI: la ricarica si spegne lo stesso",
    CHIUSI not in _errore(pagamenti.imposta_ricarica("bruno.soldi", {"attiva": False, "euro": 10, "soglia": crediti.SOGLIA_MIN, "tetto": 50})))
chk("senza chiave AI: disdire resta possibile", CHIUSI not in _errore(pagamenti.disdici("bruno.soldi")))
def _chiuso():
    try:
        pagamenti._controlla_vendita()
    except pagamenti.PagamentoError:
        return True
    return False
config.ANTHROPIC_API_KEY = "finta"
chk("con la chiave AI si vende", not _chiuso())
config.ANTHROPIC_API_KEY = ""
os.environ["STRIPE_SECRET_KEY"] = "sk_test_finta"
chk("coi soldi finti si prova anche senza chiave AI", not _chiuso())
os.environ["STRIPE_SECRET_KEY"] = "sk_live_finta"
config.ANTHROPIC_API_KEY = _chiave_ai
os.environ.update(TITOLARE_PIVA="")
from app import main
chk("senza partita IVA non si inventa «persona fisica»", "persona fisica" not in main._dati_titolare())

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
