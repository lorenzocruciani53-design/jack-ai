"""Tentativi sbagliati: pause che crescono, e il registro che resta dopo un riavvio del server."""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
from app import auth, preferenze, rotte_accesso as ra, tentativi

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


tentativi.carica()  # come all'avvio: da qui in poi si salva
for _ in range(4):
    ra._pin_errato("anna")
ver(ra._pin_in_pausa("anna") == 0, "4 errori: si può ancora provare")
ra._pin_errato("anna")
ver(290 <= ra._pin_in_pausa("anna") <= 300, "5 errori: pausa di 5 minuti")
for _ in range(5):
    ra._pin_errato("anna")
ver(590 <= ra._pin_in_pausa("anna") <= 600, "10 errori: la pausa raddoppia")
for _ in range(50):
    ra._pin_errato("anna")
ver(ra._pin_in_pausa("anna") <= 86400 and ra._pin_in_pausa("anna") > 80000, "pausa al massimo un giorno")
ver(ra.tra_quanto(86400) == "tra 24 ore" and ra.tra_quanto(30) == "tra un minuto", "testo dell'attesa")
auth.registra_fallimento("1.2.3.4", "bruno")
time.sleep(2.5)
salvati = preferenze.interni("_tentativi").get("_registri") or {}
ver("anna" in (salvati.get("pin") or {}) and "1.2.3.4|bruno" in (salvati.get("login") or {}), "salvato nel database in sottofondo")
# riavvio: la memoria si svuota, poi si rilegge
dict.clear(ra._TENTATIVI_PIN); dict.clear(auth._FALLITI)
ver(ra._pin_in_pausa("anna") == 0, "(memoria vuota come dopo un riavvio)")
tentativi.carica()
ver(ra._pin_in_pausa("anna") > 80000, "dopo il riavvio la pausa c'è ancora")
ver(len(auth._recenti("1.2.3.4|bruno")) == 1, "anche gli errori di password")
ra._TENTATIVI_PIN.pop("anna", None)
ver(ra._pin_in_pausa("anna") == 0, "PIN giusto: si riparte da zero")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
