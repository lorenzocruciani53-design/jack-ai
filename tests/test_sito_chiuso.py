"""Finche' Jack non e' aperto a tutti (app/sito_chiuso.py) il sito lo dice in grande, non porta dentro Jack, non invita a cominciare
gratis e non promette nessuna data, neanche «a breve». Con JACK_APERTO=1 torna tutto com'era. Niente servizi veri."""
import html, json, os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SITE_URL="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="",
                  R2_ACCESS_KEY_ID="", AMMINISTRATORI="", PIANI_ASSEGNATI="", SUPPORTO_EMAIL="", JACK_APERTO="")
from fastapi.testclient import TestClient
from app import main, sito_chiuso, users
from app.rotte_scarica import PAGINE_SITO

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


c = TestClient(main.app, base_url="https://testserver", follow_redirects=False)
PAGINE = ["/scopri"] + [f"/scopri/{p}" for p in PAGINE_SITO]
for ind in PAGINE:
    r = c.get(ind)
    t = html.unescape(r.text)
    corpo = re.sub(r"<(script|style).*?</\1>", "", t, flags=re.S)
    ver(r.status_code == 200 and '<p class="non-ancora">' in t and f"<h2>{sito_chiuso.NON_ANCORA}</h2>" in t, f"{ind}: lo dice in cima e in fondo")
    dentro = re.findall(r'(?:href|action)="/(?:\?[^"]*|scarica[^"]*|team|code|chat[^"]*|password-dimenticata)?"', corpo)
    ver(not dentro, f"{ind}: nessun ingresso in Jack", dentro)
    inviti = re.findall(r"a breve|In arrivo|[Ii]nizi\w* gratis|[Pp]rova Jack|[Cc]omincia gratis|Crea l'account|14 giorni gratis|giorni di prova|[Pp]rova gratuita|Gratis per ora", corpo)
    ver(not inviti, f"{ind}: nessun invito a cominciare, nessuna promessa", inviti)
    for tag in ("section", "div", "a", "p", "details", "form", "nav", "span"):
        n = len(re.findall(rf"<{tag}\b", corpo)), len(re.findall(rf"</{tag}>", corpo))
        if n[0] != n[1]:
            ver(False, f"{ind}: ogni <{tag}> si chiude", n)

for ind in ("/termini", "/privacy", "/scopri/niente"):
    t = c.get(ind, headers={"accept": "text/html"}).text
    ver("Apri Jack" not in t and 'href="/scopri"' in t, f"{ind}: riporta al sito, non dentro Jack")
r = c.get("/scarica")
ver(r.status_code == 302 and r.headers["location"] == "/scopri" and "no-store" in r.headers["cache-control"], "la pagina Scarica riporta al sito", r.headers)
ver(c.get("/scarica/windows").status_code != 404, "gli aggiornamenti delle app gia' installate restano al loro indirizzo")
ver(c.get("/").status_code == 200, "chi ha un account entra come sempre")
users.registra("dentro", "dentro@prova.it", "segreta123", confermata=True)
d = TestClient(main.app, base_url="https://testserver", headers={"Origin": "https://testserver"}, follow_redirects=False)
d.post("/login", data={"username": "dentro", "password": "segreta123"})
r = d.get("/scarica")
ver(r.status_code == 200 and "no-store" in r.headers["cache-control"], "chi e' gia' dentro la vede", r.status_code)

mancano = []
for f in (RADICE / "static/lingue").glob("*.js"):
    t = f.read_text(encoding="utf-8")
    voci = json.loads(t[t.index("{"):t.rindex("}") + 1])
    mancano += [f.stem for frase in (sito_chiuso.NON_ANCORA, sito_chiuso.INTANTO) if not voci.get(frase)]
ver(not mancano, "le due frasi ci sono in ogni lingua", mancano)

# «Avvisami quando apre»: la casella c'e' in ogni pagina, l'email si salva una volta sola e non finisce tra i messaggi dell'assistenza
from app import config, rotte_gestione, segnalazioni
ver(all(t.count('id="avvisami-modulo"') == 1 and 'href="#avvisami"' in t and "sito-avvisami.js" in t for t in (c.get(i).text for i in PAGINE)), "«Avvisami» c'e' in ogni pagina")
A = "/api/avvisami/sito"
ver(c.post(A, json={"email": "Bea@Prova.it", "testo": "i preventivi"}).json() == {"ok": True} and c.post(A, json={"email": "bea@prova.it"}).status_code == 200, "l'email si lascia")
chi = segnalazioni.chi_aspetta()
ver(len(chi) == 1 and chi[0]["email"] == "bea@prova.it" and chi[0]["per_cosa"] == "i preventivi" and segnalazioni.quanti_aspettano() == 1, "una volta sola", chi)
ver(not segnalazioni.elenco(), "non e' un messaggio a cui rispondere")
ver(c.post(A, json={"email": "no"}).status_code == 400 and c.post(A, json={"email": "x@prova.it", "sito": "x"}).status_code == 200 and segnalazioni.quanti_aspettano() == 1, "email sbagliata e programmi: niente")
ver(c.post(A, json={"email": "y@prova.it"}, headers={"sec-fetch-site": "cross-site", "origin": "https://altro.it"}).status_code == 403, "da un altro sito no")
config.SITO_SOCIAL = "https://social.esempio.it"
r = c.post(A, content='{"email": "z@prova.it"}', headers={"sec-fetch-site": "cross-site", "origin": "https://social.esempio.it", "content-type": "text/plain"})
ver(r.status_code == 200 and r.headers.get("access-control-allow-origin") == "https://social.esempio.it" and segnalazioni.quanti_aspettano() == 2, "dal sito dei social si'", r.text)
config.SITO_SOCIAL = ""
ver(c.get("/api/gestione/aspettano").status_code in (401, 403) and d.get("/api/gestione/aspettano").status_code in (401, 403, 404), "l'elenco lo vede solo chi gestisce")
rotte_gestione._IN_ATTESA.clear()
from datetime import datetime
date, vero = [], segnalazioni._ottieni_backend().conta_recenti
segnalazioni._ottieni_backend().conta_recenti = lambda chi, dal: date.append(dal) or vero(chi, dal)
c.post(A, json={"email": "bea@prova.it"})
ver(date and all(len(x) >= 19 and datetime.fromisoformat(x).tzinfo for x in date), "al database si chiede con una data intera (31/12: «2000» la rifiutava)", date)
del segnalazioni._ottieni_backend().conta_recenti
prima, segnalazioni._ottieni_backend = segnalazioni._ottieni_backend, lambda: 1 / 0
ver(c.post(A, json={"email": "w@prova.it"}).status_code == 503, "database fermo: non dice «fatto»")
segnalazioni._ottieni_backend = prima
segnalazioni._ottieni_backend()._segnalazioni[0]["creata_at"] = "2020-01-01T00:00:00+00:00"
segnalazioni.pulisci_dal_sito()
ver(segnalazioni.quanti_aspettano() == 1, "dopo 12 mesi si cancella")

os.environ["JACK_APERTO"] = "1"
for ind in PAGINE:
    ver("non-ancora" not in (t := c.get(ind).text) and 'href="/?modo=registrati"' in t, f"{ind}: aperto, torna com'era")
ver(c.get("/scarica").status_code == 200, "aperto, la pagina Scarica torna per tutti")
sys.exit(0 if ok else 1)
