"""Tentativi sbagliati: pause che crescono, e il registro che resta dopo un riavvio del server."""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
from app import auth, preferenze, rotte_accesso as ra, tentativi, web_comune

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
ver([ra.troppi(s) for s in (86400, 7200, 300, 30, 0)] == ["Troppi tentativi: riprova tra " + q for q in ("24 ore.", "2 ore.", "6 minuti.", "un minuto.", "un minuto.")], "testo dell'attesa")
rete = web_comune.impronta_indirizzo("1.2.3.4")  # nel database mai l'indirizzo in chiaro: solo la sua impronta
ver(rete.startswith("ip.") and "1.2.3.4" not in rete and rete == web_comune.impronta_indirizzo("1.2.3.4")
    and rete != web_comune.impronta_indirizzo("1.2.3.5"), "l'impronta dell'indirizzo: sempre uguale, senza l'indirizzo dentro")
auth.registra_fallimento(rete, "bruno")
auth.registra_fallimento("9.8.7.6", "carla")  # come scriveva il Jack di prima: indirizzo in chiaro
auth.registra_fallimento("2001:db8::1", "carla")
time.sleep(2.5)
salvati = preferenze.interni("_tentativi").get("_registri") or {}
ver("anna" in (salvati.get("pin") or {}) and f"{rete}|bruno" in (salvati.get("login") or {}), "salvato nel database in sottofondo")
# riavvio: la memoria si svuota, poi si rilegge
dict.clear(ra._TENTATIVI_PIN); dict.clear(auth._FALLITI)
ver(ra._pin_in_pausa("anna") == 0, "(memoria vuota come dopo un riavvio)")
tentativi.carica()
ver(ra._pin_in_pausa("anna") > 80000, "dopo il riavvio la pausa c'è ancora")
ver(len(auth._recenti(f"{rete}|bruno")) == 1, "anche gli errori di password")
ver(not any(k.startswith(("9.8.7.6", "2001:")) for k in auth._FALLITI), "gli indirizzi in chiaro di prima non si ricaricano")
time.sleep(2.5)
salvati = preferenze.interni("_tentativi").get("_registri") or {}
ver(not any(k.startswith(("9.8.7.6", "2001:")) for k in salvati.get("login") or {}) and f"{rete}|bruno" in (salvati.get("login") or {}),
    "...e spariscono dal database al salvataggio dopo")
ra._TENTATIVI_PIN.pop("anna", None)
ver(ra._pin_in_pausa("anna") == 0, "PIN giusto: si riparte da zero")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
