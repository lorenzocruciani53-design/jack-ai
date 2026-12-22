"""Le pagine del sito (/scopri/...): si aprono tutte, l'anteprima dei link ha l'indirizzo vero del sito, sono nella
mappa per i motori di ricerca, il piè di pagina porta a tutte, e nessuna nomina i fornitori di IA. Niente servizi veri."""
import os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="https://jack.esempio", INDIRIZZO_APP_PUBBLICATE="")
from fastapi.testclient import TestClient
from app import main
from app.rotte_scarica import PAGINE_SITO

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


c = TestClient(main.app, follow_redirects=False)
mappa = c.get("/sitemap.xml").text
indirizzi = ["/scopri"] + [f"/scopri/{p}" for p in PAGINE_SITO] + ["/scarica"]
for ind in indirizzi:
    r = c.get(ind)
    t = r.text
    ver(r.status_code == 200 and "<title>" in t, f"{ind} si apre", r.status_code)
    ver("{{SITO}}" not in t and 'og:image" content="https://jack.esempio/static/sito-img/anteprima.png"' in t,
        f"{ind}: l'anteprima del link ha l'indirizzo intero del sito")
    ver(f"<loc>https://jack.esempio{ind}</loc>" in mappa, f"{ind} e' nella mappa del sito")
    ver('src="/static/lingua.js"' in t and 'id="lingua-sito"' in t, f"{ind}: si traduce e si sceglie la lingua")
    for link in ("/scopri/sicurezza", "/scopri/aiuto", "/scopri/novita", "/scopri/artigiani", "/scopri/studenti"):
        if link not in t:
            ver(False, f"{ind}: il piè di pagina porta a {link}")
    visibile = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", t, flags=re.S))
    nomi = [n for n in ("Claude", "Anthropic", "Gemini", "OpenAI", "GPT", "Grok", "Mistral", "Groq", "OpenRouter") if re.search(rf"\b{n}\b", visibile)]
    ver(not nomi, f"{ind}: nessun nome di fornitori di IA", nomi)
# Le foto top: il sito le promette solo quando sono accese davvero (chiave e modello).
from app import piani
vera = piani.foto_qualita_attive
for accese in (False, True):
    piani.foto_qualita_attive = lambda: accese
    viste = [p for p in PAGINE_SITO if "foto top" in c.get(f"/scopri/{p}").text.lower() and p != "novita"]
    ver(set(viste) == ({"piani", "aiuto", "attivita"} if accese else set()), f"foto top {'accese' if accese else 'spente'}: il sito dice il vero", viste)
piani.foto_qualita_attive = vera
ver(c.get("/scopri/niente").status_code == 404, "una pagina che non c'e' risponde 404")
ver(c.get("/static/sito-img/anteprima.png").status_code == 200, "l'immagine dell'anteprima c'e'")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
