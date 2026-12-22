"""Gestione: regalare un piano senza riavviare il server; allarme quando la spesa del mese passa le soglie."""
import asyncio, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", JACK_PERSONALE="", CLAUDE_TETTO_MESE="10",
                  BREVO_API_KEY="", RESEND_API_KEY="")
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from app import gestione, piani, preferenze, provider_claude, users

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


users.registra("teo", "teo@esempio.it", "password-123", confermata=True)
preferenze.aggiorna_interni("teo", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2020-01-01T00:00:00+00:00"}))
ver(piani.piano_di("teo") == "gratis", "teo parte da Gratis")
esito = asyncio.run(gestione.agisci("capo", "teo", "regala", piano="pro"))
ver(piani.piano_di("teo") == "pro" and "Pro" in esito, "regalato Pro: vale subito")
ver(gestione.scheda("teo")["regalo"] == "pro", "la scheda lo mostra")
try:
    asyncio.run(gestione.agisci("capo", "teo", "regala", piano="oro"))
    ver(False, "piano inventato: rifiutato")
except ValueError:
    ver(True, "piano inventato: rifiutato")
preferenze.aggiorna_interni("teo", lambda d: d["_piano_regalato"].update(fino=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat()))
ver(piani.piano_di("teo") == "gratis", "dopo 30 giorni torna da solo a Gratis")
asyncio.run(gestione.agisci("capo", "teo", "regala", piano="plus"))
asyncio.run(gestione.agisci("capo", "teo", "togli-regalo"))
ver(piani.piano_di("teo") == "gratis", "regalo tolto a mano")

avvisi = []
provider_claude._allarme_spesa = lambda soglia, dollari: avvisi.append(soglia)
provider_claude._letta[0] = float("-inf")
for _ in range(6):  # 6 $ su 10: passa il 50%
    provider_claude._conta(SimpleNamespace(input_tokens=250_000, output_tokens=0))
    provider_claude._salva()
ver(avvisi == [0.5], f"allarme al 50% una volta sola ({avvisi})")
for _ in range(5):  # 11 $: passano 80% e 100%
    provider_claude._conta(SimpleNamespace(input_tokens=250_000, output_tokens=0))
    provider_claude._salva()
ver(avvisi == [0.5, 0.8, 1.0], f"poi 80% e tetto ({avvisi})")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
