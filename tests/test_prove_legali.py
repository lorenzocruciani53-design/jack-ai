"""Account eliminato: le prove di acquisti, consensi e recessi restano a parte per 10 anni; il resto va via."""
from datetime import datetime
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", JACK_PERSONALE="", STRIPE_SECRET_KEY="")
from app import pagamenti, preferenze, rotte_account, users

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


users.registra("rita", "rita@esempio.it", "password-123", confermata=True)
pagamenti._registra_consenso("rita", "abbonamento Plus")
preferenze.aggiorna_interni("rita", lambda d: d.update(_acquisti=[{"id": "cs_1", "centesimi": 1000}],
                                                      _stripe={"cliente": "cus_1", "carta": {"ultime": "4242"}}))
ver(preferenze.interni("rita")["_consensi"][0].get("maggiorenne") is True, "il consenso dice anche 18 anni o permesso")
rotte_account._elimina_tutto_di("rita")
ver(not preferenze.interni("rita"), "i dati dell'account sono andati")
archivio = preferenze.interni(pagamenti._ARCHIVIO_LEGALE).get("_voci") or {}
voce = next((v for v in archivio.values() if v["username"] == "rita"), None)
ver(voce and voce["email"] == "rita@esempio.it" and voce["acquisti"] and voce["consensi"], "le prove restano a parte")
ver(voce and "carta" not in str(voce) and voce["cliente_stripe"] == "cus_1", "della carta niente, solo il cliente Stripe")
ver(voce and voce["fino"][:4] == str(int(voce["eliminato"][:4]) + 10), "per 10 anni")
_giorno = lambda da: pagamenti._fra_anni(datetime.fromisoformat(da), 10).isoformat()[:10]
ver([_giorno(d) for d in ("2027-01-01", "2026-12-31", "2028-02-29")] == ["2037-01-01", "2036-12-31", "2038-03-01"], "dieci anni giusti, anche il 1° gennaio e il 29 febbraio")
users.registra("zeno", "zeno@esempio.it", "password-123", confermata=True)
rotte_account._elimina_tutto_di("zeno")
ver(not any(v["username"] == "zeno" for v in (preferenze.interni(pagamenti._ARCHIVIO_LEGALE).get("_voci") or {}).values()),
    "chi non ha mai pagato: niente da tenere")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
