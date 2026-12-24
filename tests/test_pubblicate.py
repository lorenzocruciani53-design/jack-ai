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

# --- Una pagina arrivata a meta' (24/12: l'AI di riserva si ferma a mille caratteri e dice di aver finito): online non va niente
pubblicate.ritira_tutte("lia")
SPESA = ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>Spesa</title><style>body{margin:0}h1>b{color:red}</style></head><body><!-- la lista --><h1 title="a > b">La spesa</h1>'
         "<ul id=l><li>pane<li>latte</ul><textarea>note</textarea><button onclick=\"if (2 > 1) x('</p>')\">Via</button><script>const l = '<div>'; if (1 < 2) alert(l)</script></body></html>")
FRASI = (pathlib.Path(__file__).resolve().parents[1] / "static" / "lingue" / "_frasi.json").read_text(encoding="utf-8")  # quelle che ci sono in tutte le lingue
tagli = range(SPESA.index("<html") + 5, SPESA.index("</body"))
ok(not [i for i in tagli if not pubblicate.a_meta(SPESA[:i])] and not pubblicate.a_meta(SPESA), f"tagliata in uno qualsiasi dei {len(tagli)} punti si riconosce, intera va bene")
for intera in ("<p>x</p>", "<h1>Gatti</h1>🐈", "<h1>Tris</h1><script>1</script>", "solo testo", "<ul><li>uno<li>due</ul>", "<table><tr><td>1<td>2</table>", "<html><body><p>uno<p>due</body>", "<HTML><BODY>x</BODY></HTML>",
               "<!--[if IE]><p>x</p><![endif]--><p>y</p>", "<html><style>a>b{content:'<'}</style><body title='a>b' data-x = \"c>d\">3 < 5</body></html>", "<html><body><script src='a.js'></script ></body></html>", "<svg viewBox='0 0 1 1'><path d='M0 0'/></svg>"):
    ok(not pubblicate.a_meta(intera), f"intera, anche se scritta alla buona: {intera[:40]}")
buona = pubblicate.pubblica("lia", "Spesa", SPESA)
for monca in (SPESA[:SPESA.index("}h1")], SPESA[:SPESA.index("alert")], SPESA[:SPESA.index("</body")], SPESA[:SPESA.index("latte") - 3], "```html\n" + SPESA[:300] + "\n```", "<div><p>Un pezzo</p>"):
    for id in ("", buona["id"]):
        try:
            pubblicate.pubblica("lia", "Spesa", monca, id); ok(False, f"a meta' non doveva andare online: {monca[-40:]}")
        except pubblicate.ErroreApp as exc:
            ok(str(exc) == "Non è andata: riprova tra poco." and f'"{exc}"' in FRASI and len(pubblicate.elenca("lia")) == 1 and pubblicate.leggi(buona["id"])[1] == SPESA.encode(), f"a metà non va online, e quella buona resta: {exc}")

# Jack la fa rifare a un'altra AI; se nemmeno lei la finisce lo dice, e non racconta che e' online
import httpx  # noqa: E402
from app import detto_fatto, provider_ai, quote_ai, storage, verita  # noqa: E402
os.environ["PIANI_ASSEGNATI"] = "lia:plus"
MONCA = SPESA[:SPESA.index("}h1")]
TAGLIA, SANA = "qwen/qwen3.8-27b", "openai/gpt-oss-120b"   # quella che taglia, e una che la scrive intera
progetto = storage.crea_progetto("lia", "Prova", "", "codice")["id"]


async def _occupata(*a, **k): raise ai_router.AIRouterError("troppe richieste al minuto", puo_cambiare_modello=True)
async def _nessuna(*a, **k): return None
async def _uguale(stato, testo): return testo
async def _modelli(p): return [TAGLIA, SANA]
ai_router._chiama_openrouter, ai_router._chiama_gemello_nvidia, ai_router._secondo_parere = _occupata, _nessuna, _uguale
ai_router._servizi_di_riserva = lambda: [provider_ai.Provider(id="groq", nome="groq", base_url="http://finto.invalid", chiave=lambda: "x")]
provider_ai.modelli_disponibili = _modelli


def giro(scrive, dice, code=True, id="", occupate=lambda model, esiti: SANA in model and not esiti):
    """Una risposta intera con AI finte. scrive(model, quante volte ci ha gia' provato): la pagina, o None se smette e parla; dice(esiti): che cosa racconta.
    All'inizio la sana e' occupata. Ritorna la risposta, chi ha parlato e che cosa ha saputo Jack dallo strumento."""
    quote_ai.azzera(); ai_router._RIPOSA.clear(); ai_router._LENTE.clear()
    chi, saputo = [], []

    async def chiama(p, messages, model, tools, *a, **k):
        esiti = [m["content"] for m in messages if m.get("role") == "tool"]
        if occupate(model, esiti):
            raise httpx.HTTPStatusError("429", request=httpx.Request("POST", "http://finto.invalid"), response=httpx.Response(429, text="rate limit"))
        chi.append(model)
        quote_ai.azzera(); ai_router._RIPOSA.clear()   # intanto la sana si e' liberata
        saputo[:] = esiti
        html = None if not tools or esiti and "App online" in esiti[-1] else scrive(model, len(esiti))
        if html is None:
            return {"choices": [{"message": {"role": "assistant", "content": dice(esiti)}}]}
        argomenti = html if html.startswith("{") else json.dumps({"titolo": "Spesa", "html": html, **({"id": id} if id else {})})
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [{"id": f"c{len(chi)}", "type": "function", "function": {"name": "pubblica_app", "arguments": argomenti}}]}}]}
    provider_ai.chiama = chiama
    e = asyncio.run(ai_router.chat_completion([], "fammi un'app per la lista della spesa e mettila online", username="lia", **({"progetto_codice": progetto} if code else {})))
    return e, chi, saputo


il_link = lambda esiti: "Ecco la tua lista della spesa: " + re.search(r"https?://\S+", esiti[-1])[0] if esiti and "App online" in esiti[-1] else "Questa volta non sono riuscito a finire la pagina: me la richiedi tra qualche minuto?"
NUOVA = SPESA.replace("La spesa", "La spesa nuova")
for nome, code, taglia in (("in Code", True, MONCA), ("in chat", False, MONCA), ("in Code, con la richiesta tagliata", True, json.dumps({"titolo": "Spesa", "html": NUOVA})[:-60])):
    pubblicate.ritira_tutte("lia")
    e, chi, saputo = giro(lambda model, n: taglia if model == TAGLIA else NUOVA, il_link, code)
    tutte = pubblicate.elenca("lia")
    ok(len(tutte) == 1 and b"nuova" in pubblicate.leggi(tutte[0]["id"])[1] and tutte[0]["url"] in e["reply"] and "non è arrivata intera" in saputo[0], f"{nome}: chi la taglia passa la mano, e online va quella intera ({e['reply'][:60]!r})")
    ok(chi[0] == TAGLIA and TAGLIA not in chi[1:], f"{nome}: chi l'ha tagliata non la riscrive ({chi})")
buona = pubblicate.pubblica("lia", "Spesa", SPESA)
prima = {a["id"] for a in pubblicate.elenca("lia")}
SEMPRE = lambda model, n: MONCA + " " * n if n < 2 else None  # noqa: E731
e, chi, saputo = giro(SEMPRE, il_link, id=buona["id"])
ok(e["reply"] == il_link([]) and not e["ricevute"] and "fermati qui" in saputo[-1] and "id" not in saputo[-1][:20], f"due volte a metà: Jack si ferma e lo dice ({e['reply']!r})")
e, chi, _ = giro(SEMPRE, il_link, occupate=lambda model, esiti: SANA in model)
ok(e["reply"] == il_link([]) and set(chi) == {TAGLIA}, "se non risponde nessun'altra, almeno lei dice com'è andata")
for bugia in ("Fatto! La tua app è online: https://jack.example/app/abc12345", "La tua lista della spesa è online! Ecco il link: https://jack.example/app/abc12345", "Ecco la tua app: https://jack.example/app/abc12345",
              "✅ App pubblicata! Puoi mandarla a chi vuoi.", "L'app è pronta e la trovi al link di prima."):
    e, _, _ = giro(SEMPRE, lambda esiti: bugia, id=buona["id"])
    ok(e["reply"] == verita._NON_ONLINE and not e["ricevute"], f"non è online, e l'AI non può raccontarlo: «{bugia[:44]}…» ({e['reply'][:50]!r})")
e, _, _ = giro(SEMPRE, lambda esiti: "Questa lista ti fa aggiungere gli articoli e spuntarli mentre fai la spesa.", id=buona["id"])
ok(e["reply"].endswith(verita._NON_ONLINE), "se tace, la verità si aggiunge in fondo")
ok({a["id"] for a in pubblicate.elenca("lia")} == prima and pubblicate.leggi(buona["id"])[1] == SPESA.encode(), "e dopo tutti questi giri online c'è ancora solo la versione buona")
VERE = ["Non sono riuscito a metterla online.", "La versione di prima è ancora online.", "Appena è pronta ti do il link.", "Vuoi che riprovi a metterla online?", "Ho provato due volte a metterla online senza riuscirci.", "Quando è online ti mando il link.",
        "Hai già 20 app online: per pubblicarne un'altra ritirane una.", "Una pagina online può usare solo certe librerie.", "La tua app di prima è sempre qui: https://x.it/app/vera1234", "Se vuoi la rifaccio più corta e la pubblico.", "Ti spiego cosa farà: aggiungi gli articoli e li spunti."]
FALSE = ["L'app è ora online e pronta all'uso.", "App pubblicata con successo.", "Puoi aprirla qui: https://x.it/app/abc12345", "La trovi qui.", "Tutto pronto! Condividi il link con chi vuoi.", "Fatto! Eccola qui.", "Your app is live: https://x.it/app/abc12345",
         "La tua lista della spesa è online, non serve installare niente!", "Sono riuscito a metterla online.", "Lista della spesa online ✅", "Ho aggiornato la tua app.", "Vuoi mandarla? Il link è https://x.it/app/abc12345"]
ok(not [f for f in VERE if detto_fatto.dice_online(f, {"vera1234"})] and all(detto_fatto.dice_online(f, {"vera1234"}) for f in FALSE), "le frasi oneste restano, quelle che la danno per online no")
print("tutto ok")
