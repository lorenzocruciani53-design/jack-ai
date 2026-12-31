"""I testi pubblici col Gratis a gradini (app/gratis.py): spento si legge quello di sempre, acceso i limiti nuovi, coi numeri veri di
crediti.py. Sito, pagina Piano, Termini e privacy."""
import os; os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", MISTRAL_API_KEY="", NVIDIA_NIM_API_KEY="",
                             CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                             AMMINISTRATORI="capo", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", GRATIS_TETTO_MESE="")
import html, pathlib, re, sys, warnings
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import config, crediti, gratis, main, rotte_scarica

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


c = TestClient(main.app)
PAGINE = ("/scopri/piani", "/scopri/aiuto", "/scopri/studenti", "/termini", "/privacy")


def leggi():
    pulito = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S))))
    grezze = {p: c.get(p).text for p in PAGINE}
    ver(not [p for p, t in grezze.items() if re.search(r"<!--/?(?:SE|NO):|\{\{", t)], "nessun segnaposto in pagina")
    return {p: pulito(t) for p, t in grezze.items()}


g, giorno, primi = crediti.CREDITI["gratis_gradini"], crediti.CREDITI["gratis"]["giorno"], crediti.SOGLIA_RISERVE_GRATIS
# (pagina, si legge da spento, si legge da acceso)
FRASI = [
    ("/scopri/piani", f"Fino a {giorno} messaggi al giorno, i primi {primi} al meglio", f"Circa {g['settimana']} messaggi semplici a settimana, fino a {g['batteria']} ogni {g['ore']} ore"),
    ("/scopri/piani", f"Con Gratis arrivi a {giorno} messaggi al giorno", "contano più di un messaggio"),
    ("/scopri/piani", f"Con Gratis fino a {giorno} messaggi al giorno.", f"({g['ore']} con Gratis e Plus, 4 con Pro)"),
    ("/scopri/piani", "quello di Gratis a mezzanotte", f"dopo {g['ore']} ore con Gratis e Plus"),
    ("/scopri/aiuto", "Con Gratis contano i messaggi del giorno", "Con Gratis, Plus e Pro c'è il limite di poche ore"),
    ("/scopri/studenti", f"Fino a {giorno} messaggi al giorno, senza pagare", f"Circa {g['settimana']} messaggi semplici a settimana, senza pagare"),
    ("/termini", "Il piano Gratis ha un limite al giorno, che riparte a mezzanotte.", "Il piano Gratis ha un limite della settimana"),
]
SOLO_ACCESO = [("/scopri/piani", "Un sito a settimana con una modifica, finché c'è disponibilità nel mese"),
               ("/privacy", "Anche con il piano Gratis i messaggi e gli allegati possono essere inviati ad Anthropic"),
               ("/termini", "ma non è garantito")]

ver(not gratis.acceso(), "si parte da spento")
t = leggi()
for p, vecchia, nuova in FRASI:
    ver(vecchia in t[p] and nuova not in t[p], f"spento, {p}: «{vecchia[:50]}»")
for p, nuova in SOLO_ACCESO:
    ver(nuova not in t[p], f"spento, {p}: non si promette «{nuova[:50]}»")

config.ANTHROPIC_API_KEY = "finta"
gratis.imposta_tetto(50)
ver(gratis.acceso() and rotte_scarica.interruttori()["gradini"], "acceso davvero, col massimo del mese e la chiave")
t = leggi()
for p, vecchia, nuova in FRASI:
    ver(nuova in t[p] and vecchia not in t[p], f"acceso, {p}: «{nuova[:50]}»")
for p, nuova in SOLO_ACCESO:
    ver(nuova in t[p], f"acceso, {p}: «{nuova[:50]}»")
ver(not [p for p in PAGINE if re.search(rf"\b{giorno} messaggi al giorno|Gratis a mezzanotte", t[p])], "acceso, da nessuna parte restano i limiti vecchi")
riga = re.search(r"Messaggi a settimana (\S+).*?Limite a ore (Ogni \d+ ore|Nessuno)", t["/scopri/piani"])
ver(riga and riga.groups() == (str(g["settimana"]), f"Ogni {g['ore']} ore"), "acceso, anche la tabella", riga and riga.groups())

# La pagina Piano sceglie i testi dai dati del server
ver(c.get("/health").status_code < 500 and crediti.stato("")["piani"]["gratis"].get("extra"), "acceso, il server dice all'app che ci sono i gradini")
gratis.imposta_tetto(0)
ver(not crediti.stato("")["piani"]["gratis"].get("extra") and crediti.stato("")["piani"]["gratis"]["giorno"] == giorno, "spento, il giorno come prima")
js = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver("const gradini = (c) => !!c?.piani?.gratis?.extra;" in js and js.count("fermoTesto(a.crediti)") == 2 and js.count("limitiTesto(a.crediti)") == 1,
    "la pagina Piano e l'assistenza seguono quel dato")
ver(js.count("quello di Gratis a mezzanotte") == 1 and js.count("dopo 6 ore con Gratis e Plus") == 2, "i testi vecchi restano solo dove si sceglie", (js.count("quello di Gratis a mezzanotte"), js.count("dopo 6 ore con Gratis e Plus")))
print("falliti:", falliti)
sys.exit(1 if falliti else 0)
