"""Jack locale: il paese dell'utente (dal fuso del dispositivo o scelto in Impostazioni), la sua valuta, la sua ora e
le regole del suo paese nelle istruzioni di Jack. Nessuna AI vera."""
import os
import pathlib
import sys
from datetime import datetime, timezone

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="k", OPENROUTER_API_KEY="",
                  JACK_PERSONALE="", JACK_SFONDO="")
sys.path.insert(0, str(RADICE))
from fastapi.testclient import TestClient
from app import main, paesi, preferenze, users

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


# --- il modulo
ver(paesi.da_fuso("Europe/Madrid") == "ES" and paesi.da_fuso("America/Chicago") == "US", "dal fuso al paese")
ver(paesi.da_fuso("Etc/UTC") == "", "un fuso che non dice il paese: niente")
ver(paesi.valuta("GB") == "GBP" and paesi.valuta("IT") == "EUR" and paesi.valuta("JP") == "JPY", "valute")
ver(paesi.valido("FR") and not paesi.valido("fra") and not paesi.valido(""), "codici validi")
ver(paesi.fuso_valido("Asia/Tokyo") and not paesi.fuso_valido("Marte/Base"), "fusi validi")
ver(paesi.prompt_per({}) == "" and paesi.prompt_per({"paese": "??"}) == "", "senza paese niente istruzioni")
p = paesi.prompt_per({"paese": "US", "fuso": "America/Los_Angeles"},
                     datetime(2026, 12, 19, 20, 0, tzinfo=timezone.utc))
ver("Stati Uniti" in p and "USD" in p and "911" in p and "12:00" in p and "IRS" in p, "Stati Uniti: valuta, 911, ora di LA, IRS", p)
ver("ricerca web" in p, "le date delle scadenze si controllano sul web")
p = paesi.prompt_per({"paese": "IT", "fuso": "Europe/Rome"})
ver("Italia" in p and "112" in p and "730" in p and "fuso" not in p, "Italia: niente riga del fuso (e' gia' l'ora di Jack)")
p = paesi.prompt_per({"paese": "BR"})
ver("BRL" in p and "BR" in p and "Numeri utili" not in p, "paese senza dettagli: valuta e regola generale")

# --- preferenze e server
ver(preferenze.valida({"paese": "es"})[0] == {"paese": "ES"}, "paese in minuscolo diventa maiuscolo")
ver(preferenze.valida({"paese": "Spagna"})[1], "paese non valido rifiutato")
ver(preferenze.valida({"fuso": "Nowhere/X"})[1], "fuso non valido rifiutato")

users.registra("viaggiatore", "viaggiatore@example.com", "password-lunga-1", confermata=True)
c = TestClient(main.app)
ver(c.post("/login", data={"username": "viaggiatore", "password": "password-lunga-1"}, follow_redirects=False).status_code == 303, "login")
r = c.patch("/api/preferenze", json={"fuso": "Europe/Berlin"})
ver(r.status_code == 200 and r.json()["preferenze"]["paese"] == "DE" and r.json()["preferenze"]["fuso"] == "Europe/Berlin",
    "il primo fuso dal dispositivo dice anche il paese", r.text)
r = c.patch("/api/preferenze", json={"paese": "GB"})
ver(r.json()["preferenze"]["paese"] == "GB", "l'utente sceglie il paese")
r = c.patch("/api/preferenze", json={"fuso": "Europe/Rome"})
ver(r.json()["preferenze"]["paese"] == "GB" and r.json()["preferenze"]["fuso"] == "Europe/Rome",
    "un fuso nuovo (in viaggio) non cambia il paese scelto")
ver(c.patch("/api/preferenze", json={"paese": "XYZ"}).status_code == 400, "paese inventato: 400")

# --- pagina
imp = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
avvio = (RADICE / "static" / "chat-avvio.js").read_text(encoding="utf-8")
ver("sceltaPaese" in imp and "Intl.DisplayNames" in imp, "Impostazioni > Personalizzazione > Paese")
ver("resolvedOptions().timeZone" in avvio and "jack-fuso" in avvio, "all'avvio si manda il fuso (una volta)")
ver('id: "jack-del-tuo-paese"' in (RADICE / "static" / "novita.js").read_text(encoding="utf-8"), "passo novita'")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
