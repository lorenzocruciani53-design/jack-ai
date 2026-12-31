"""Quello che il server mostra a chi non ha un account (app/main.py): l'elenco dei comandi interni (/docs, /redoc,
/openapi.json) non c'e' piu'; robots.txt e sitemap.xml dicono ai motori di ricerca quali pagine leggere; le pagine
private rispondono «noindex». Niente servizi veri: l'app gira in memoria."""
import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="", INDIRIZZO_APP_PUBBLICATE="")
import xml.etree.ElementTree as ET
from fastapi.testclient import TestClient
from app import config, main

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


c = TestClient(main.app, follow_redirects=False)

# --- L'elenco dei comandi interni non si legge piu'
for indirizzo in ("/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"):
    r = c.get(indirizzo)
    ver(r.status_code == 404 and "openapi" not in r.text.lower() and "swagger" not in r.text.lower(), f"{indirizzo}: non c'e'", r.status_code)
ver(main.app.openapi_url is None and main.app.docs_url is None and main.app.redoc_url is None, "spenti nell'app, non solo nascosti")
ver(c.get("/salute").json().get("ok") is True, "/salute risponde ancora (lo usano la sveglia e l'app del PC)")

# --- robots.txt
r = c.get("/robots.txt")
righe = [x.strip() for x in r.text.splitlines()]
vietati = [x.split(":", 1)[1].strip() for x in righe if x.lower().startswith("disallow:")]
ver(r.status_code == 200 and r.headers["content-type"].startswith("text/plain") and "User-agent: *" in righe, "robots.txt c'e', come testo", r.status_code)
ver(all(v.startswith("/") and len(v) > 1 for v in vietati) and vietati, "ogni divieto e' un percorso vero (mai «/», che chiuderebbe tutto il sito)", vietati)


def chiuso(percorso):
    return any(percorso.startswith(v) for v in vietati)


pubbliche = ["/"] + list(main._PAGINE_PUBBLICHE)
ver(not any(chiuso(p) for p in pubbliche + ["/static/sito.css", "/sitemap.xml"]), "nessuna pagina pubblica e' chiusa ai motori di ricerca",
    [p for p in pubbliche if chiuso(p)])
for privata in ("/api/whoami", "/api/conversations", "/media/foto.jpg", "/chat", "/chat?c=1", "/code", "/team", "/logout",
                "/auth/google", "/conferma/abc", "/reset-password/abc", "/scarica/windows", "/connettori/ritorno"):
    ver(chiuso(privata), f"robots.txt: {privata} non si apre")
# I link privati con un codice rispondono «noindex»: un motore di ricerca deve poterli aprire per saperlo, se no
# mostrerebbe lo stesso l'indirizzo nudo quando qualcuno lo mette su un sito.
for con_codice in ("/condivisi/abc", "/p/abc", "/app/abc"):
    ver(not chiuso(con_codice), f"robots.txt: {con_codice} si puo' aprire (risponde noindex)")
mappe = [x for x in righe if x.lower().startswith("sitemap:")]
ver(len(mappe) == 1 and mappe[0].endswith("/sitemap.xml") and "://" in mappe[0], "robots.txt indica la sitemap con l'indirizzo intero", mappe)

# --- sitemap.xml
r = c.get("/sitemap.xml")
ver(r.status_code == 200 and "xml" in r.headers["content-type"], "sitemap.xml c'e'", (r.status_code, r.headers.get("content-type")))
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
radice = ET.fromstring(r.text)
indirizzi = [u.findtext(f"{NS}loc") for u in radice.findall(f"{NS}url")]
ver(radice.tag == f"{NS}urlset" and len(indirizzi) == len(main._PAGINE_PUBBLICHE) and len(set(indirizzi)) == len(indirizzi),
    "XML valido, una voce per ogni pagina pubblica", indirizzi)
ver(all(i.startswith("http") and i.endswith(p) for i, p in zip(indirizzi, main._PAGINE_PUBBLICHE)), "indirizzi interi", indirizzi)
for pagina in main._PAGINE_PUBBLICHE:
    p = c.get(pagina)
    ver(p.status_code == 200 and "text/html" in p.headers["content-type"], f"la pagina {pagina} della sitemap esiste", p.status_code)
    ver("noindex" not in p.headers.get("x-robots-tag", ""), f"{pagina} puo' finire nei risultati")

# Con l'indirizzo vero del sito impostato (sul server lo e' sempre) vale quello, mai l'indirizzo scritto da chi chiama.
vecchio = config.SITE_URL
config.SITE_URL = "https://jack.esempio.it"
try:
    r = c.get("/robots.txt", headers={"host": "sito-di-un-altro.example"})
    ver("Sitemap: https://jack.esempio.it/sitemap.xml" in r.text and "sito-di-un-altro" not in r.text, "robots.txt: la sitemap sull'indirizzo vero", r.text[-120:])
    r = c.get("/sitemap.xml", headers={"host": "sito-di-un-altro.example"})
    ver("<loc>https://jack.esempio.it/scopri</loc>" in r.text and "sito-di-un-altro" not in r.text, "sitemap.xml: pagine sull'indirizzo vero", r.text[:200])
finally:
    config.SITE_URL = vecchio

# Se il file robots.txt non si legge: una risposta di riserva, mai un errore (per i motori di ricerca un errore qui
# vuol dire «non leggere niente del sito»).
vera_cartella = main.STATIC
main.STATIC = pathlib.Path(tempfile.mkdtemp())
try:
    r = c.get("/robots.txt")
    ver(r.status_code == 200 and "Disallow: /api/" in r.text and "Sitemap:" in r.text, "senza il file: risposta di riserva", (r.status_code, r.text[:80]))
finally:
    main.STATIC = vera_cartella

# --- «noindex» sulle pagine private, non su quelle pubbliche
for privata in ("/chat", "/code", "/team", "/api/whoami", "/condivisi/non-esiste", "/password-dimenticata", "/media/non-esiste.jpg",
                "/p/non-esiste", "/app/non-esiste", "/salute", "/pagina-che-non-esiste"):
    r = c.get(privata)
    ver(r.headers.get("x-robots-tag") == "noindex", f"{privata}: noindex", (r.status_code, r.headers.get("x-robots-tag")))
for pubblica in ("/", "/robots.txt", "/sitemap.xml", "/static/robots.txt"):
    r = c.get(pubblica)
    ver(r.status_code == 200 and "x-robots-tag" not in r.headers, f"{pubblica}: senza noindex", (r.status_code, r.headers.get("x-robots-tag")))
r = c.get("/chat")
ver(r.headers.get("x-content-type-options") == "nosniff" and "frame-ancestors" in r.headers.get("content-security-policy", ""),
    "le altre intestazioni di sicurezza ci sono ancora")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
