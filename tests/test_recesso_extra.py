"""Recesso da un acquisto di uso extra: i crediti non usati si tolgono UNA volta sola, anche quando poi Stripe
avvisa del rimborso (charge.refunded). Stripe finto: niente soldi veri."""
import os, sys, pathlib, tempfile, asyncio
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", DATI_LOCALI="", STRIPE_SECRET_KEY="sk_test_finta", SECRET_KEY="t",
                  DATI_LOCALI_DIR=tempfile.mkdtemp())
from app import users, preferenze, pagamenti, crediti, piani

ok = True
def chk(nome, cond, dettaglio=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL"), nome, "" if cond else dettaglio)

rimborsi = []
async def finto_stripe(metodo, percorso, dati=None, chiave_unica=None, **k):
    if percorso == "/refunds":
        rimborsi.append(dati)
    return {}
pagamenti._stripe = finto_stripe

users.registra("lia", "lia@example.com", "password123", confermata=True)
piano = piani.piano_di("lia")
def metti(d):
    s = crediti._stato(d, piano)
    s["extra"] = 1500  # due acquisti: 1000 (questo) + 500 (un altro)
    d[crediti._CHIAVE] = s
    d["_acquisti"] = [{"id": "a1", "pi": "pi_1", "crediti": 1000, "centesimi": 1000},
                      {"id": "a2", "pi": "pi_2", "crediti": 500, "centesimi": 500}]
preferenze.aggiorna_interni("lia", metti)
esito = asyncio.run(pagamenti._recedi_acquisto("lia", "a1"))
extra = lambda: crediti._stato(preferenze.interni("lia"), piano)["extra"]
chk("il recesso toglie i crediti di quell'acquisto e li rimborsa", esito["crediti_resi"] == 1000 and extra() == 500 and rimborsi, (esito, extra()))
# Stripe avvisa del rimborso appena fatto: non si toglie niente di nuovo.
tolti = pagamenti._togli_rimborsati("lia", "pi_1", 1.0)
chk("l'avviso del rimborso non toglie una seconda volta (l'altro acquisto resta intero)", tolti == 0 and extra() == 500, (tolti, extra()))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
