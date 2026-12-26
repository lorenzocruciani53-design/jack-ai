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
provider_claude._letta[0] = float("-inf")
chk("dopo un riavvio la spesa del mese c'e' ancora", abs(provider_claude.spesa()["dollari"] - 4.0) < 1e-6, provider_claude.spesa())

config.ANTHROPIC_API_KEY = "finta"
crediti._UTENTE.set({"username": "chi-paga", "piano": "plus", "claude": True, "non_pagante": False})
provider_claude._conta(uso)  # 8 dollari su 10
chk("chi paga lo usa fino al tetto", provider_claude.disponibile())
crediti._UTENTE.set({"username": "in-prova", "piano": "plus", "claude": True, "non_pagante": True})
chk("chi e' in prova ha il suo tetto, a parte", provider_claude.disponibile() and provider_claude.tetto_prove() == 10)
for _ in range(3):
    provider_claude._conta(uso)  # 12 dollari di prove
chk("finito quello, le prove si fermano", not provider_claude.disponibile())
crediti._UTENTE.set({"username": "chi-paga", "piano": "plus", "claude": True, "non_pagante": False})
chk("e a chi paga non hanno tolto niente", provider_claude.disponibile() and provider_claude.spesa()["paganti"] == 8, provider_claude.spesa())
provider_claude._conta(uso)  # 12 dollari di chi paga: oltre il tetto
crediti._UTENTE.set({"username": "chi-paga", "piano": "plus", "claude": True, "non_pagante": False})
chk("oltre il tetto nessuno", not provider_claude.disponibile())
# Fine della prova: l'uso resta nella stessa percentuale, non blocca Gratis fino a lunedi'.
plus, gratis = crediti.CREDITI["plus"], crediti.CREDITI["gratis"]
s = crediti._stato({}, "plus")
s["settimana_usati"] = plus["settimana"] // 2
d = {crediti._CHIAVE: s}
s2 = crediti._stato(d, "gratis")
chk("meta' Plus usato -> meta' Gratis, non Gratis finito", abs(s2["settimana_usati"] - gratis["settimana"] / 2) <= 1, s2["settimana_usati"])
d = {crediti._CHIAVE: s2, "_abbonamento": {"id": "sub_1", "piano": "pro", "stato": "active", "fine": "2099-01-01T00:00:00+00:00"}}
s3 = crediti._stato(d, "pro")
chk("abbonandosi dopo i numeri restano (piu' spazio vero)", s3["settimana_usati"] == s2["settimana_usati"])
s4 = crediti._stato({crediti._CHIAVE: s2}, "plus")
chk("risalendo senza un pagamento nuovo torna l'uso di prima (test_giri_di_piano)", s4["settimana_usati"] == s["settimana_usati"])

# Il ragionamento profondo parte solo se i crediti che restano bastano anche nel caso peggiore.
import asyncio
provider_claude.disponibile = lambda: True
partiti = []


async def flusso_finto(anthropic, parametri, su_testo, veloce, piu_forte=False):
    partiti.append(parametri)
    raise provider_claude.ClaudeNonDisponibile("finta: nessuna chiamata vera")


provider_claude._flusso = flusso_finto
domanda = [{"role": "user", "content": "Ciao " * 2000}]  # ~10.000 caratteri


# Per finire una risposta gia' cominciata c'e' un piccolo margine oltre il limite: l'app scrive tutti e due i numeri (crediti._chi).
MARGINE = int(crediti.MARGINE * crediti.CREDITI["plus"]["batteria"])


def prova(disponibili, team_rimasti=None, veloce=False):
    chi = {"username": "u", "piano": "plus", "claude": True, "disponibili": disponibili, "in_fondo": disponibili + MARGINE}
    if team_rimasti is not None:
        chi.update(team="t", team_rimasti=team_rimasti)
    crediti._UTENTE.set(chi)
    partiti.clear()
    try:
        asyncio.run(provider_claude.chiama(domanda, veloce=veloce))
    except provider_claude.ClaudeNonDisponibile as exc:
        return str(exc)
    return ""


chk("pochi crediti: il ragionamento profondo non parte", "non bastano" in prova(20) and not partiti)
chk("a limite appena finito nemmeno: il margine basta solo per finire", "non bastano" in prova(0) and not partiti)
ingresso = provider_claude._stima_ingresso(None, domanda, [])
for restano in (50, 500):  # quello che va oltre, al piu' il margine, si scala dal periodo dopo (crediti._ore)
    prova(restano)
    massimo = partiti and partiti[0]["max_tokens"]
    costo_peggiore = ingresso + (massimo or 0) * provider_claude.PREZZO_USCITA / 1_000_000
    chk(f"con {restano} crediti: la risposta non puo' costare piu' di quelli e del margine per finire", partiti and
        costo_peggiore <= (restano + MARGINE) / crediti.CREDITI_PER_DOLLARO and massimo < provider_claude.MAX_TOKEN,
        (massimo, costo_peggiore))
prova(100_000)
chk("con tanti crediti: lunghezza piena", partiti and partiti[0]["max_tokens"] == provider_claude.MAX_TOKEN)
chk("Team: conta anche quello che resta nella scorta", "non bastano" in prova(100_000, team_rimasti=30) and not partiti)
prova(10, veloce=True)
chk("il modello veloce (costa poco) non si tocca", partiti and partiti[0]["max_tokens"] == 16000)
chk("niente resta impegnato dopo", not crediti._IN_VOLO, crediti._IN_VOLO)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
