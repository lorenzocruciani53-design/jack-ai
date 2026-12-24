import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", OPENROUTER_API_KEY="", SECRET_KEY="prova-app")  # Niente servizi veri nelle prove
"""Idea → app online: pubblicare, aggiornare con lo stesso link, la pagina pubblica isolata (cornice di Jack +
iframe in sandbox), elenco, ritiro, limiti e lo strumento di Jack. Nessuna AI vera."""
import asyncio, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from app import ai_router, auth, config, main, pubblicate, users
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))
config.SECRET_KEY = "prova-app"
users.registra("lia", "lia@esempio.it", "UnaPasswordLunga5", confermata=True)
users.registra("max", "max@esempio.it", "UnaPasswordLunga6", confermata=True)
GIOCO = "<!DOCTYPE html><html><head><title>Tris</title></head><body><h1>Tris</h1><script>document.cookie</script></body></html>"

# --- Pubblicare e aggiornare
a = pubblicate.pubblica("lia", "  Il   mio Tris ", GIOCO)
ok(a["url"] == f"/app/{a['id']}" and a["titolo"] == "Il mio Tris" and len(a["id"]) >= 10, "pubblicata con un link non indovinabile")
ok(pubblicate.leggi(a["id"]) == ("Il mio Tris", GIOCO.encode()), "si rilegge com'era")
b = pubblicate.pubblica("lia", "Il mio Tris", GIOCO.replace("Tris", "Tris 2"), a["id"])
ok(b["id"] == a["id"] and b"Tris 2" in pubblicate.leggi(a["id"])[1], "aggiornata: stesso link, versione nuova")
try:
    pubblicate.pubblica("max", "Rubata", "<p>mia</p>", a["id"]); ok(False, "doveva rifiutare")
except pubblicate.ErroreApp:
    ok(b"Tris 2" in pubblicate.leggi(a["id"])[1], "un altro account non può sovrascriverla")
pezzo = pubblicate.pubblica("max", "Saluto", "```html\n<p>Ciao</p>\n```")
ok(pubblicate.leggi(pezzo["id"])[1].startswith(b"<!DOCTYPE html>") and b"<p>Ciao</p>" in pubblicate.leggi(pezzo["id"])[1]
   and b"```" not in pubblicate.leggi(pezzo["id"])[1], "toglie il blocco di codice e completa la pagina")
for male, perche in (("", "vuota"), ("x" * (pubblicate.MASSIMO_BYTE + 1), "troppo grande")):
    try:
        pubblicate.pubblica("max", "x", male); ok(False, perche)
    except pubblicate.ErroreApp:
        ok(True, f"rifiutata: {perche}")
ok([x["id"] for x in pubblicate.elenca("lia")] == [a["id"]] and pubblicate.leggi("inventato") is None, "elenco per account")

# --- La pagina pubblica
web = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
r = web.get(f"/app/{a['id']}")
csp = r.headers.get("content-security-policy", "")
ok(r.status_code == 200 and "Fatta con Jack" in r.text and f'src="/app/{a["id"]}/pagina"' in r.text
   and 'sandbox="allow-scripts' in r.text and "allow-same-origin" not in r.text, "cornice di Jack con l'app in un iframe isolato, senza account")
import re  # noqa: E402
ok("frame-ancestors 'none'" in csp and "default-src 'none'" in csp and re.findall(r"<script[^>]*>[^<]*", r.text) == ['<script src="/static/app-online.js">']
   and "script-src testserver/static/;" in csp, "la cornice esegue solo il suo script e non si incornicia")
ok(r.headers.get("x-robots-tag") == "noindex", "non finisce sui motori di ricerca")
r = web.get(f"/app/{a['id']}/pagina")
ok(r.status_code == 200 and b"Tris 2" in r.content and r.headers["content-security-policy"].startswith("sandbox ")
   and "allow-same-origin" not in r.headers["content-security-policy"], "l'app gira isolata anche aperta da sola")
cattiva = pubblicate.pubblica("max", '<script>alert(1)</script>"><b>', "<p>x</p>")
ok("<script>alert(1)" not in web.get(f"/app/{cattiva['id']}").text, "il titolo non può iniettare codice nella cornice")
ok(web.get("/app/inesistente").status_code == 404 and web.get("/app/inesistente/pagina").status_code == 404, "link inesistente: 404")

# --- Le mie app: elenco e ritiro
ok(web.get("/api/app-pubblicate").status_code == 401, "l'elenco richiede l'accesso")
web.cookies.set(auth.COOKIE_NAME, auth.create_session_token("max"))
ok(web.delete(f"/api/app-pubblicate/{a['id']}", headers={"Origin": "https://testserver"}).status_code == 404, "non si ritira l'app di un altro")
web.cookies.set(auth.COOKIE_NAME, auth.create_session_token("lia"))
r = web.get("/api/app-pubblicate")
ok(r.status_code == 200 and r.json()["app"][0]["id"] == a["id"], "elenco delle mie app")
ok(web.delete(f"/api/app-pubblicate/{a['id']}", headers={"Origin": "https://testserver"}).json() == {"ok": True}
   and web.get(f"/app/{a['id']}").status_code == 404, "ritirata: il link smette di funzionare")

# --- Limite
pubblicate.MASSIMO_PER_UTENTE = 2
pubblicate.pubblica("lia", "Una", "<p>1</p>"); pubblicate.pubblica("lia", "Due", "<p>2</p>")
try:
    pubblicate.pubblica("lia", "Tre", "<p>3</p>"); ok(False, "limite")
except pubblicate.ErroreApp as e:
    ok("ritirane" in str(e), "troppe app: chiede di ritirarne una")
pubblicate.ritira_tutte("lia")
ok(pubblicate.elenca("lia") == [] and pubblicate.elenca("max"), "account eliminato: via le sue app, non quelle degli altri")
pubblicate.MASSIMO_PER_UTENTE = 20

# --- Lo strumento di Jack
def strumento(nome, **argomenti):
    stato = {"messages": [], "username": "lia", "prefs": {}, "user_message": "", "nomi_attivi": {nome}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": nome, "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"]


uscita = strumento("pubblica_app", titolo="Lista spesa", html="<!DOCTYPE html><html><body>lista</body></html>")
ok("/app/" in uscita and config.SITE_URL in uscita, "Jack pubblica e dà il link completo")
nuovo = pubblicate.elenca("lia")[0]["id"]
ok(nuovo in strumento("app_online", azione="elenca"), "Jack elenca le app online")
ok("ritirata" in strumento("app_online", azione="ritira", id=nuovo) and not pubblicate.elenca("lia"), "Jack ritira un'app")
ok("Manca il codice" in strumento("pubblica_app", titolo="x", html=""), "senza codice spiega il problema")
# --- Contro le truffe (20/12): niente pagine che chiedono password, «Segnala», dominio a parte se c'e'
for trappola in ('<form><input name="p" type="password"></form>', "<input type='PASSWORD'>", '<input autocomplete="current-password">'):
    try:
        pubblicate.pubblica("lia", "Accedi", trappola); ok(False, "doveva rifiutare la password")
    except pubblicate.ErroreApp as exc:
        ok("password" in str(exc), "una pagina che chiede password non si pubblica")
g = pubblicate.pubblica("lia", "Gioco", GIOCO)
c = TestClient(main.app)
pagina = c.get(f"/app/{g['id']}").text
ok("Segnala" in pagina and "mailto:" in pagina, "nella barra c'è «Segnala»")
config.INDIRIZZO_APP, config.HOST_APP = "https://app.esempio.it", "app.esempio.it"
r = c.get(f"/app/{g['id']}", follow_redirects=False)
ok(r.status_code == 301 and r.headers["location"] == f"https://app.esempio.it/app/{g['id']}", "col dominio delle app, i link vecchi ci rimandano")
fuori = TestClient(main.app, base_url="https://app.esempio.it")
ok(fuori.get(f"/app/{g['id']}").status_code == 200 and fuori.get("/chat").status_code == 404 and fuori.get("/api/whoami").status_code == 404,
   "sul dominio delle app c'è solo l'app, niente Jack")
ok("https://app.esempio.it/app/" in strumento("pubblica_app", titolo="X", html="<p>x</p>"), "Jack dà il link sul dominio delle app")
config.INDIRIZZO_APP, config.HOST_APP = config.SITE_URL, ""
print("tutto ok")
