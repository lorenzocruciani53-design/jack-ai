"""Il tetto di spesa del ragionamento profondo: salvato nel database (non riparte da zero a ogni riavvio)
e con una parte riservata a chi paga. Nessuna chiamata vera: si finge l'uso."""
import os, sys, pathlib, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", DATI_LOCALI="")
os.environ["CLAUDE_TETTO_MESE"] = "10"
from app import provider_claude, crediti, config
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True
def chk(nome, cond, dettaglio=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL"), nome, "" if cond else dettaglio)

uso = types.SimpleNamespace(input_tokens=1_000_000, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0)
costo = provider_claude._conta(uso)  # 4 dollari
chk("una risposta costa quanto dice il listino", abs(costo - 4.0) < 1e-6, costo)
for _ in range(50):
    if not provider_claude._salvataggio_in_corso[0]:
        break
    time.sleep(0.05)
chk("la spesa si somma al database in sottofondo", provider_claude._da_salvare["dollari"] == 0, provider_claude._da_salvare)
# Server appena ripartito: niente in memoria, si rilegge dal database.
provider_claude._spesa.update(dollari=0.0, richieste=0)
provider_claude._letta[0] = 0.0
chk("dopo un riavvio la spesa del mese c'e' ancora", abs(provider_claude.spesa()["dollari"] - 4.0) < 1e-6, provider_claude.spesa())

config.ANTHROPIC_API_KEY = "finta"
crediti._UTENTE.set({"username": "chi-paga", "piano": "plus", "claude": True, "non_pagante": False})
provider_claude._conta(uso)  # 8 dollari su 10: oltre il 60%
chk("chi paga lo usa fino al tetto", provider_claude.disponibile())
crediti._UTENTE.set({"username": "in-prova", "piano": "plus", "claude": True, "non_pagante": True})
chk("chi e' in prova si ferma al 60% del tetto", not provider_claude.disponibile())
provider_claude._conta(uso)  # 12 dollari: oltre il tetto
crediti._UTENTE.set({"username": "chi-paga", "piano": "plus", "claude": True, "non_pagante": False})
chk("oltre il tetto nessuno", not provider_claude.disponibile())
# Fine della prova: l'uso resta nella stessa percentuale, non blocca Gratis fino a lunedi'.
plus, gratis = crediti.CREDITI["plus"], crediti.CREDITI["gratis"]
s = crediti._stato({}, "plus")
s["settimana_usati"] = plus["settimana"] // 2
d = {crediti._CHIAVE: s}
s2 = crediti._stato(d, "gratis")
chk("meta' Plus usato -> meta' Gratis, non Gratis finito", abs(s2["settimana_usati"] - gratis["settimana"] / 2) <= 1, s2["settimana_usati"])
d = {crediti._CHIAVE: s2}
s3 = crediti._stato(d, "pro")
chk("salendo di piano i numeri restano (piu' spazio vero)", s3["settimana_usati"] == s2["settimana_usati"])
print("TUTTO OK" if ok else "QUALCOSA NON VA")
