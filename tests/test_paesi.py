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

# --- cambi BCE: dal file della BCE, senza mai aspettare la rete
from app import cambi
XML = """<gesmes:Envelope><Cube><Cube time='2026-12-18'><Cube currency='USD' rate='1.0850'/><Cube currency='GBP' rate='0.8400'/>
""" + "".join(f"<Cube currency='X{chr(65+i)}Z' rate='1.{i}'/>" for i in range(10)) + "</Cube></Cube></gesmes:Envelope>"
tassi, data = cambi.leggi_xml(XML)
ver(tassi["USD"] == 1.085 and tassi["GBP"] == 0.84 and data == "2026-12-18", "legge i cambi e la data della BCE")
chiamate = []
class Risposta:
    text = XML
    def raise_for_status(self): pass
cambi.httpx.get = lambda *a, **k: chiamate.append(a) or Risposta()
cambi._STATO.update(preso=0, tentato=0)
ver(cambi.per_paese("EUR") is None, "per l'euro nessuna riga in piu'")
cambi.per_paese("USD")  # la prima volta parte il download in sottofondo
import time as _t
for _ in range(50):
    if cambi._CAMBI: break
    _t.sleep(0.05)
c1 = cambi.per_paese("USD")
ver(c1 and c1["tasso"] == 1.085 and c1["simbolo"] == "$" and c1["data"] == "2026-12-18", "dollaro al cambio BCE", str(c1))
cambi.per_paese("GBP"); cambi.per_paese("USD")
ver(len(chiamate) == 1, "la BCE si chiama una volta sola, poi vale la memoria")
r = c.get("/api/whoami")
ver(r.status_code == 200 and (r.json().get("cambio") or {}).get("valuta") == "GBP", "l'account manda il cambio del suo paese (GB)", r.text[:200])

# --- pagina
imp = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
avvio = (RADICE / "static" / "chat-avvio.js").read_text(encoding="utf-8")
ver("sceltaPaese" in imp and "Intl.DisplayNames" in imp, "Impostazioni > Personalizzazione > Paese")
ver("resolvedOptions().timeZone" in avvio and "jack-fuso" in avvio, "all'avvio si manda il fuso (una volta)")
ver("inValuta(a.cambio" in imp and "al cambio di oggi" in imp, "piani: prezzo anche nella valuta del paese")
leg = (RADICE / "static" / "legale" / "privacy.html").read_text(encoding="utf-8")
ver("UK GDPR" in leg and "Non vendiamo i tuoi dati" in leg, "privacy: Regno Unito e Stati Uniti")
ver('id: "jack-del-tuo-paese"' in (RADICE / "static" / "novita.js").read_text(encoding="utf-8"), "passo novita'")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
