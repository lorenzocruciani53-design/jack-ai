"""La prova di Plus finche' gli abbonamenti non sono aperti: le funzioni di Plus con l'uso di Gratis, meno passi per messaggio, e
«Avvisami quando apre Plus». Quando si vende davvero la prova torna piena da sola e parte l'email, una volta."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", MISTRAL_API_KEY="", NVIDIA_NIM_API_KEY="",
                             CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                             AMMINISTRATORI="", PIANI_ASSEGNATI="dono:plus", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="",
                             SUPPORTO_EMAIL="", SEGNALAZIONI_EMAIL="")  # Niente servizi e dati veri
import asyncio, pathlib, sys, warnings
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
import in_prova
from app import ai_router, avvisami, crediti, email_sender, gestione, main, pagamenti, piani, preferenze, tappe, users

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


domani = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
for n in ("prova", "dono", "paga", "regalo"):
    users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)
in_prova.account("prova", "paga", "regalo")   # la prova era gia' in corso
preferenze.aggiorna_interni("paga", lambda d: d.__setitem__("_abbonamento", {"id": "s", "piano": "plus", "stato": "active", "fine": domani}))
preferenze.aggiorna_interni("regalo", lambda d: d.__setitem__("_piano_regalato", {"piano": "plus", "fino": domani}))

ver(piani.piano_di("prova") == "plus" and piani.ammette("prova", "jack_code"), "in prova restano le funzioni di Plus, Jack Code compreso")
ver(crediti._piano("prova") == "plus_prova", "ma con l'uso della prova", crediti._piano("prova"))
ver([crediti._piano(n) for n in ("dono", "paga", "regalo")] == ["plus"] * 3, "chi paga o ha Plus in regalo ha l'uso intero", [crediti._piano(n) for n in ("dono", "paga", "regalo")])
s = crediti.stato("prova")
ver(s["regola"]["giorno"] == 50 and not s["conta_ore"] and not s["conta_settimana"] and s["giorno_rimasti"] == 50, "conta solo il giorno, come con Gratis", s)
ver("plus_prova" not in s["piani"], "non e' un piano da scegliere")

for _ in range(50):
    crediti.prenota_messaggio("prova")
try:
    crediti.prenota_messaggio("prova"); fermo = None
except crediti.Esauriti as e:
    fermo = e
ver(fermo and fermo.quale == "giorno" and "Plus" not in str(fermo), "dopo 50 messaggi ci si ferma fino a mezzanotte, senza proporre Plus", fermo)
ver(preferenze.gratis_attivi(crediti._oggi()) == 1, "la Gestione conta anche chi prova: usa le stesse risposte gratuite")
preferenze.aggiorna_interni("prova", lambda d: d["_prova"].__setitem__("fino", datetime.now(timezone.utc).isoformat()))
ver(crediti._piano("prova") == "gratis" and crediti.stato("prova")["giorno_rimasti"] == 0, "finita la prova non si ricomincia da capo", crediti.stato("prova"))

users.registra("anna", "anna@prova.it", "segreta123", confermata=True)
in_prova.account("anna")
asyncio.run(crediti.inizia("anna"))


def passi(nome):
    async def dentro():
        await crediti.inizia(nome)
        return crediti.in_prova_stretta(), tappe.in_tutto(), ai_router.situazione_per_jack()
    return asyncio.run(dentro())


stretta, tetto, detto = passi("anna")
ver(stretta and tetto == tappe.GIRI_IN_PROVA and ai_router.MAX_GIRI_PC_PROVA < ai_router.MAX_GIRI_PC, "un messaggio di Jack Code fa meno passi")
ver("piano Plus in prova" in detto and "50 messaggi" in detto, "Jack lo sa", detto)
ver(not passi("paga")[0] and passi("paga")[1] == tappe.GIRI_IN_TUTTO, "chi paga ha i passi di sempre")
ver("{{" not in ai_router._riempi_novita("a{{PROVA_ADESSO}}b") and "Avvisami" in ai_router._riempi_novita("{{PROVA_ADESSO}}"), "le istruzioni lo spiegano")

# ---- «Avvisami quando apre Plus»
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
ver(c.post("/api/avvisami-plus", json={}).status_code in (401, 403), "senza account no")
r = c.post("/login", data={"identificatore": "anna", "username": "anna", "email": "anna", "password": "segreta123"})
io = c.get("/api/whoami").json()
ver(io.get("vendita_aperta") is False and io.get("avvisami_plus") is False and io.get("ragionamento_profondo") is False, "la pagina sa che non si vende", (r.status_code, list(io)[:5]))
r = c.post("/api/avvisami-plus", json={}, headers={"Origin": "https://testserver"})
ver(r.status_code == 200 and c.get("/api/whoami").json()["avvisami_plus"] is True and gestione.numeri()["aspettano_plus"] == 1, "lo si chiede una volta, e la Gestione lo conta", r.text)

mandate = []


async def finta(email, *a, **k):
    mandate.append((email, a[0]))


email_sender.invia_avviso, email_sender.servizio_configurato = finta, lambda: True
ver(asyncio.run(avvisami.manda()) == 0 and not mandate, "finche' non si vende non parte niente")
pagamenti.vendita_aperta = lambda: True
avvisami.chiedi("paga")
ver(asyncio.run(avvisami.manda()) == 1 and mandate == [("anna@prova.it", "Plus è aperto")], "quando apre parte l'email, non a chi l'ha gia' preso", mandate)
ver(asyncio.run(avvisami.manda()) == 0 and avvisami.quanti() == 0, "una volta sola")
ver(crediti._piano("anna") == "plus" and "Plus" in crediti._messaggio_finiti("giorno", 0), "e la prova torna piena da sola")
sys.exit(1 if falliti else 0)
