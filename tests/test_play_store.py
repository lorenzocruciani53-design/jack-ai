"""L'app presa dal Play Store (app/play_store.py, negozio/): da li' non si compra niente, ne' dai pulsanti ne' dal server; disdire si puo'
sempre; sul sito e nelle altre app non cambia niente. Ha un nome interno suo, e Chrome riapre proprio lei dopo un accesso. Poi la pagina per
eliminare l'account, il nome nella privacy e la mappa del sito. Niente servizi veri."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SITE_URL="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="sk_test_finta", STRIPE_WEBHOOK_SECRET="",
                  R2_ACCESS_KEY_ID="", AMMINISTRATORI="", STRIPE_PROVA_PER="bea", PIANI_ASSEGNATI="", SUPPORTO_EMAIL="", JACK_APERTO="", TITOLARE_NOME="",
                  GOOGLE_CLIENT_ID="x", GOOGLE_CLIENT_SECRET="x")
from fastapi.testclient import TestClient
from app import accesso_esterno, ai_router, assistenza, config, connettori, crediti, main, pagamenti, play_store, rotte_accesso, rotte_connettori, rotte_legale, users

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


SITO = {"user-agent": "Mozilla/5.0 (Linux; Android 15) Chrome/140 Mobile"}
NEGOZIO = {"user-agent": SITO["user-agent"] + " JackNegozio"}
users.registra("bea", "bea@prova.it", "segreta123", confermata=True)
c = TestClient(main.app, base_url="https://testserver", headers={"Origin": "https://testserver"}, follow_redirects=False)
c.post("/login", data={"username": "bea", "password": "segreta123"})

# --- Il server: dall'app del negozio non parte nessun acquisto
chiamate = []
async def finto(metodo, percorso, *a, **k):
    chiamate.append(percorso)
    raise pagamenti.PagamentoError("arrivato a Stripe")
pagamenti._stripe = finto
COMPRA = [("/api/pagamenti/piano", {"piano": "plus", "consenso": True}), ("/api/pagamenti/crediti", {"pacchetto": 0, "consenso": True}),
          ("/api/pagamenti/ricarica", {"attiva": True, "consenso": True}), ("/api/pagamenti/portale", {})]
for dove, corpo in COMPRA:
    chiamate.clear()
    r = c.post(dove, json=corpo, headers=NEGOZIO)
    ver(r.status_code == 400 and r.json()["error"] == play_store.NON_SI_COMPRA and not chiamate, f"{dove}: dal negozio no", r.text)
    ver(play_store.NON_SI_COMPRA not in c.post(dove, json=corpo, headers=SITO).text, f"{dove}: dal sito come prima")
ver(play_store.NON_SI_COMPRA not in c.post("/api/pagamenti/disdici", json={}, headers=NEGOZIO).text, "disdire si puo' anche da li'")
ver(c.get("/api/whoami", headers=NEGOZIO).json()["pagamenti"]["si_compra"] is False, "l'app sa che non si compra")
ver(c.get("/api/whoami", headers=SITO).json()["pagamenti"]["si_compra"] is True, "il sito invece si'")
pagine = [c.get(p, headers=NEGOZIO) for p in ("/scopri", "/scopri/piani", "/scopri/team")]
ver(all(r.status_code == 302 and r.headers["location"] == "/" and "no-store" in r.headers["cache-control"] for r in pagine), "le pagine coi prezzi li' non si aprono")
ver(c.get("/scopri/aiuto", headers=NEGOZIO).status_code == 200 and c.get("/scopri/piani", headers=SITO).status_code == 200, "l'assistenza si', e dal sito si aprono tutte")

# --- Le AI, e la frase del limite
play_store._QUI.set(True)
ver(play_store.ALL_AI in ai_router._riempi_novita("x{{PROVA_ADESSO}}") and play_store.ALL_AI in assistenza.conoscenza(), "le AI sanno di non proporre acquisti")
vende, crediti._si_vende = crediti._si_vende, lambda: True
ver("Plus" not in crediti._frase_gratis("finiti"), "a limite finito non propone Plus")
play_store._QUI.set(False)
ver("Plus" in crediti._frase_gratis("finiti") and play_store.ALL_AI not in ai_router._riempi_novita("x{{PROVA_ADESSO}}") + assistenza.conoscenza(), "altrove come prima")
crediti._si_vende = vende

# --- Il ritorno da Chrome riapre l'app giusta
impronta = "a" * 43
for dal, schema in (("", "com.lorenzocruciani.jack"), ("&dal=negozio", play_store.SCHEMA_NEGOZIO), ("&dal=altro", "com.lorenzocruciani.jack")):
    r = TestClient(main.app, base_url="https://testserver", follow_redirects=False).get(f"/auth/google?app={impronta}{dal}")
    stato = re.search(r"state=([^&]+)", r.headers["location"])[1]
    pagina = rotte_accesso._pagina_torna_app("codice", bool(accesso_esterno.app_dello_stato(stato, "s"))).body.decode()
    ver(f"scheme={schema};" in pagina, f"accesso con Google{dal or ' dal sito'}: torna in {schema}")
for dal_negozio in (False, True):
    connettori._FLUSSI["s"] = {"u": "bea", "servizio": "gmail", "scade": 9e12, "negozio": dal_negozio}
    corpo = rotte_connettori._pagina_codice_connettore({"esito": "codice", "codice": "123456", "negozio": dal_negozio}, True).body.decode()
    ver(f"scheme={play_store.schema(dal_negozio)};" in corpo, "app collegate: torna nell'app giusta")
connettori._FLUSSI.clear()

# --- L'app si costruisce col suo nome, e quello di prima non resta da nessuna parte
with tempfile.TemporaryDirectory() as cartella:
    tmp = pathlib.Path(cartella)
    for d in ("mobile", "negozio"):
        shutil.copytree(RADICE / d, tmp / d, ignore=shutil.ignore_patterns("node_modules", "android", "__pycache__"))
    (tmp / "static").mkdir()
    shutil.copytree(RADICE / "static/icons", tmp / "static/icons")
    principale = tmp / "negozio/android/app/src/main"
    (principale / "res/values").mkdir(parents=True)
    scheda = tmp / "negozio/android/gradle/wrapper/gradle-wrapper.properties"
    scheda.parent.mkdir(parents=True)
    scheda.write_text("distributionUrl=https\\://services.gradle.org/distributions/gradle-8.14.3-all.zip\nnetworkTimeout=10000\n", encoding="utf-8")
    (principale / "AndroidManifest.xml").write_text(
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n    <application android:icon="@mipmap/ic_launcher" android:roundIcon="@mipmap/ic_launcher_round">\n        <activity android:name=".MainActivity"><intent-filter>'
        '<action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent-filter></activity>\n    </application>\n</manifest>', encoding="utf-8")
    (principale.parents[1] / "build.gradle").write_text('versionCode 1\nversionName "1.0"\n// google-services.json\n', encoding="utf-8")
    (principale.parents[2] / "build.gradle").write_text("// google-services\n", encoding="utf-8")
    (principale / "res/values/styles.xml").write_text("<resources>\n</resources>\n", encoding="utf-8")
    subprocess.run([sys.executable, str(tmp / "negozio/prepara_negozio.py"), "config"], check=True)
    conf = json.loads((tmp / "negozio/capacitor.config.json").read_text(encoding="utf-8"))
    di_mobile = json.loads((RADICE / "mobile/capacitor.config.json").read_text(encoding="utf-8"))
    ver(conf["appId"] == play_store.SCHEMA_NEGOZIO and conf["android"]["appendUserAgent"] == play_store.SEGNO and conf["server"] == di_mobile["server"],
        "nome interno e segno sono quelli che Jack conosce", conf)
    ver(di_mobile["appId"] == play_store.SCHEMA_SITO and "appendUserAgent" not in di_mobile["android"], "l'app del sito resta com'era")
    r = subprocess.run([sys.executable, str(tmp / "negozio/prepara_negozio.py")], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "JACK_NUMERO": "7", "PYTHONIOENCODING": "utf-8"})
    ver(r.returncode == 0, "l'app del negozio si prepara", r.stderr[-900:])
    java = principale / "java/space/jack/app"
    testi = {f.name: f.read_text(encoding="utf-8") for f in [*java.glob("*.java"), principale / "AndroidManifest.xml"] if f.exists()}
    ver(len(testi) >= 6 and not [n for n, t in testi.items() if "lorenzocruciani" in t.lower()], "nessun nome di persona dentro l'app", [n for n, t in testi.items() if "lorenzocruciani" in t.lower()])
    ver(all(t.startswith("package space.jack.app;") for n, t in testi.items() if n.endswith(".java")) and 'android:scheme="space.jack.app"' in testi.get("AndroidManifest.xml", ""), "tutto col nome nuovo")
    conosce = any(c_["client_info"]["android_client_info"]["package_name"] == "space.jack.app" for f in ("mobile/android-extra", "negozio") if (RADICE / f / "google-services.json").exists()
                  for c_ in json.loads((RADICE / f / "google-services.json").read_text(encoding="utf-8"))["client"])
    ver((principale.parents[1] / "google-services.json").exists() == conosce and ("accese" in r.stdout) == conosce, "Firebase entra solo se conosce questo nome", r.stdout)

# --- «Elimina il tuo account», il nome nella privacy, la mappa
s = TestClient(main.app, base_url="https://testserver", follow_redirects=False)
t = s.get("/elimina-account")
ver(t.status_code == 200 and "{{" not in t.text and "Elimina l'account" in t.text and 'href="/scopri/aiuto?assistenza=1"' in t.text and "Apri Jack" not in t.text, "la pagina per eliminare l'account si apre senza entrare")
ver('href="/elimina-account"' in s.get("/privacy").text, "e la privacy ci porta")
mappa = s.get("/sitemap.xml").text
ver("/elimina-account<" in mappa and "/scarica<" not in mappa, "nella mappa c'e' lei, e non «Scarica» finche' rimanda al sito")
os.environ["JACK_APERTO"] = "1"
ver("/scarica<" in s.get("/sitemap.xml").text, "aperto Jack, «Scarica» torna nella mappa")
ver("il gestore di Jack" in s.get("/privacy").text, "su un Jack qualunque nessun nome")
prima, config.TITOLARE_PRIVACY = config.TITOLARE_PRIVACY, "Bea Verdolini"
ver("<strong>Bea Verdolini</strong>" in s.get("/privacy").text and not [p for p in ("/condizioni-team", "/vendita", "/scopri") if "Bea Verdolini" in s.get(p).text], "il nome sta nella privacy, e non nelle pagine di vendita")
ver("Bea Verdolini" in s.get("/note-legali").text and "Bea Verdolini" in s.get("/termini").text, "nelle note legali, e nei termini quando Jack e' aperto")
os.environ["JACK_APERTO"] = ""
ver("Bea Verdolini" in s.get("/note-legali").text and "il gestore di Jack" in s.get("/termini").text and "Bea Verdolini" not in s.get("/termini").text, "finche' e' chiuso i termini non lo dicono ancora")
os.environ["JACK_APERTO"] = "1"
config.TITOLARE_PRIVACY = prima
for dove, atteso in (("https://jack-ai-eu.onrender.com", True), ("https://un-altro.esempio.it", False)):
    r = subprocess.run([sys.executable, "-c", "from app import config; print(bool(config.TITOLARE_PRIVACY))"], cwd=RADICE, capture_output=True, text=True,
                       env={**os.environ, "RENDER_EXTERNAL_URL": dove, "SITE_URL": "https://dominio.esempio.it"})
    ver(r.stdout.strip().endswith(str(atteso)), f"il nome compare solo sul Jack vero ({dove})", r.stdout + r.stderr[-300:])
sys.exit(0 if ok else 1)
