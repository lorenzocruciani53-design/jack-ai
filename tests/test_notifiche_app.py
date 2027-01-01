"""Notifiche all'app Android anche ad app chiusa (app/notifiche_app.py) e «Jack ti chiama» come chiamata vera:
il token dell'app si salva, push.manda passa da Firebase, una chiamata parte come chiamata, un token scaduto
si toglie; la preparazione dell'app Android aggiunge servizio, permessi e libreria. Si lancia con:
python tests/esegui_tutti.py test_notifiche_app"""
import json
import os
import pathlib
import shutil
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "VAPID_PRIVATE_KEY_PEM", "VAPID_PUBLIC_KEY", "OPENROUTER_API_KEY"):
    os.environ[nome] = ""
os.environ["DATI_LOCALI"] = ""  # mai nei dati del Jack locale vero
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp(prefix="jack_notifiche_app_")

from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

chiave = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
os.environ["FIREBASE_SERVICE_ACCOUNT"] = json.dumps({"project_id": "jack-prova", "client_email": "jack@prova.iam",
                                                     "private_key": chiave})

import httpx  # noqa: E402

from app import config, notifiche_app, push  # noqa: E402

ok = True


def ver(cond, nome, extra=""):
    global ok
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)
    ok &= bool(cond)


ver(not config.SUPABASE_URL and not config.DATI_LOCALI, "prova senza il database vero ne' i dati locali")
ver(notifiche_app.disponibile() and push.qualche_via() and not push.disponibile(),
    "con l'account Firebase le notifiche ci sono anche senza quelle del browser")

TOKEN = "f" * 30 + ":APA91b" + "x" * 120
ver(notifiche_app.token_valido(TOKEN) and not notifiche_app.token_valido("corto")
    and not notifiche_app.token_valido("a" * 120 + "/../"), "solo token di Firebase veri")

inviati, risposta = [], {"codice": 200, "testo": "{}"}


def finto_post(url, json=None, data=None, headers=None, timeout=None):
    inviati.append({"url": url, "json": json, "data": data, "headers": headers})
    if "oauth2" in url:
        return httpx.Response(200, json={"access_token": "accesso-di-prova", "expires_in": 3600},
                              request=httpx.Request("POST", url))
    return httpx.Response(risposta["codice"], text=risposta["testo"], request=httpx.Request("POST", url))


notifiche_app.httpx.post = finto_post
push.sottoscrivi_app("lorenzo", TOKEN)
ver(any(s["endpoint"] == "fcm:" + TOKEN for s in push.sottoscrizioni_di("lorenzo")), "il token dell'app si salva")

ver(push.manda("lorenzo", "Jack", "Compra il latte", url="/chat") == 1, "un promemoria arriva all'app")
fcm = [i for i in inviati if "fcm.googleapis.com" in i["url"]][-1]
ver(fcm["url"].endswith("/projects/jack-prova/messages:send") and fcm["headers"]["Authorization"] == "Bearer accesso-di-prova",
    "si manda al progetto Firebase giusto col permesso di Google", str(fcm)[:200])
m = fcm["json"]["message"]
ver(m["token"] == TOKEN and m["data"]["tipo"] == "avviso" and m["data"]["corpo"] == "Compra il latte"
    and m["android"]["priority"] == "high", "come notifica normale, ad alta priorita'", str(m))
ver(all(isinstance(v, str) for v in m["data"].values()), "i dati sono tutti testo (Firebase non vuole altro)")
oauth = [i for i in inviati if "oauth2" in i["url"]]
ver(len(oauth) == 1 and oauth[0]["data"]["grant_type"].endswith("jwt-bearer"), "il permesso si chiede con la chiave")

codice = "1b4e28ba-2fa1-11d2-883f-0016d3cca427"
push.manda("lorenzo", "📞 Jack ti chiama", "Sveglia!", url="/chat", extra={"chiamata": True, "codice": codice})
m = [i for i in inviati if "fcm.googleapis.com" in i["url"]][-1]["json"]["message"]
ver(m["data"]["tipo"] == "chiamata" and m["data"]["codice"] == codice and m["android"].get("ttl") == "60s",
    "«Jack ti chiama» parte come chiamata (e non squilla se arriva dopo un minuto)", str(m))
ver(len([i for i in inviati if "oauth2" in i["url"]]) == 1, "il permesso di Google si riusa per un'ora")

risposta.update(codice=404, testo='{"error":{"status":"NOT_FOUND","details":[{"errorCode":"UNREGISTERED"}]}}')
ver(push.manda("lorenzo", "Jack", "ciao") == 0, "a un telefono che non c'e' piu' non arriva")
ver(not push.sottoscrizioni_di("lorenzo"), "e il suo token si toglie")

# La rotta: solo con accesso, solo token veri.
from fastapi.testclient import TestClient  # noqa: E402

from app import auth, main  # noqa: E402

client = TestClient(main.app)
ver(client.post("/api/push/app", json={"token": TOKEN}).status_code == 401, "senza accesso niente")
main.app.dependency_overrides = {}
client.cookies.set(auth.COOKIE_NAME, auth.create_session_token("mario"))
ver(client.post("/api/push/app", json={"token": "corto"}).status_code == 400, "un token finto si rifiuta")
r = client.post("/api/push/app", json={"token": TOKEN})
ver(r.status_code == 200 and r.json().get("attive") is True, "il token dell'app si registra", r.text)
ver(any(s["endpoint"] == "fcm:" + TOKEN for s in push.sottoscrizioni_di("mario")), "ed e' di chi l'ha mandato")

# La preparazione dell'app Android, su un progetto finto come quello che crea Capacitor.
cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack_android_"))
mobile = cartella / "mobile"
shutil.copytree(RADICE / "mobile" / "android-extra", mobile / "android-extra")
shutil.copytree(RADICE / "mobile" / "www", mobile / "www")
shutil.copy(RADICE / "mobile" / "prepara_android.py", mobile / "prepara_android.py")
shutil.copy(RADICE / "mobile" / "capacitor.config.json", mobile / "capacitor.config.json")
(cartella / "static" / "icons").mkdir(parents=True)
shutil.copytree(RADICE / "static" / "icons" / "app", cartella / "static" / "icons" / "app")
principale = mobile / "android" / "app" / "src" / "main"
principale.mkdir(parents=True)
(principale / "AndroidManifest.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:label="@string/app_name">
        <activity android:name=".MainActivity" android:launchMode="singleTask" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
    <uses-permission android:name="android.permission.INTERNET" />
</manifest>
""", encoding="utf-8")
(mobile / "android" / "app" / "build.gradle").write_text(
    "dependencies {}\ntry {\n    def servicesJSON = file('google-services.json')\n} catch(Exception e) {}\n", encoding="utf-8")
(mobile / "android" / "build.gradle").write_text("classpath 'com.google.gms:google-services:4.4.0'\n", encoding="utf-8")
gradle_scheda = mobile / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties"
gradle_scheda.parent.mkdir(parents=True)
GRADLE_DI_CAPACITOR = "distributionBase=GRADLE_USER_HOME\ndistributionUrl=https\\://services.gradle.org/distributions/gradle-8.2.1-all.zip\nzipStoreBase=GRADLE_USER_HOME\n"
gradle_scheda.write_text(GRADLE_DI_CAPACITOR.replace("8.2.1", "9.9.9"), encoding="utf-8")
import subprocess  # noqa: E402
esito = subprocess.run([sys.executable, str(mobile / "prepara_android.py")], capture_output=True, text=True, env={**os.environ, "GITHUB_SHA": ""})
ver(esito.returncode != 0 and "altro Gradle" in esito.stderr, "se il programma che compila non e' quello scelto, l'app non si prepara", esito.stderr[-300:])
gradle_scheda.write_text(GRADLE_DI_CAPACITOR, encoding="utf-8")
esito = subprocess.run([sys.executable, str(mobile / "prepara_android.py")], capture_output=True, text=True,
                       env={**os.environ, "GITHUB_SHA": ""})
ver(esito.returncode == 0, "l'app Android si prepara", esito.stderr[-600:])
if esito.returncode == 0:
    ver("8.2.1-all.zip\ndistributionSha256Sum=7c3ad722" in gradle_scheda.read_text(encoding="utf-8"), "il programma che compila si riconosce dall'impronta")
    manifesto = (principale / "AndroidManifest.xml").read_text(encoding="utf-8")
    ver(".JackMessaggi" in manifesto and "com.google.firebase.MESSAGING_EVENT" in manifesto
        and ".ChiamataRifiuta" in manifesto, "servizio delle notifiche e «Rifiuta» nel manifesto")
    ver(all(f"android.permission.{p}" in manifesto for p in ("POST_NOTIFICATIONS", "USE_FULL_SCREEN_INTENT")),
        "permessi delle notifiche e della chiamata a tutto schermo")
    import re as _re
    principale_xml = _re.search(r"<activity[^>]*\.MainActivity[^>]*>", manifesto).group(0)
    schermo_xml = _re.search(r"<activity[^>]*\.ChiamataActivity[^>]*/>", manifesto)
    ver("showWhenLocked" not in principale_xml, "Jack non si apre sopra il blocco schermo (le chat restano protette)")
    ver(schermo_xml and 'android:showWhenLocked="true"' in schermo_xml.group(0) and 'android:turnScreenOn="true"' in schermo_xml.group(0)
        and "taskAffinity" in schermo_xml.group(0), "solo lo schermo della chiamata si accende sopra il blocco schermo")
    gradle = (mobile / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
    ver("firebase-messaging" in gradle, "la libreria delle notifiche c'e'")
    java = principale / "java" / "com" / "lorenzocruciani" / "jack"
    attivita = (java / "MainActivity.java").read_text(encoding="utf-8")
    ver((java / "JackMessaggi.java").exists() and (java / "ChiamataRifiuta.java").exists()
        and (java / "ChiamataActivity.java").exists(), "i file Java ci sono")
    ver("ChiamataActivity.chiudiSeAperta();" in attivita, "rispondendo si chiude anche lo schermo della chiamata")
    ver('getStringExtra("jack_percorso")' in attivita and 'percorso.startsWith("//")' in attivita
        and "https://jack-ai-eu.onrender.com" in attivita, "dalla notifica si apre solo una pagina di Jack")
    ver("spente (manca google-services.json)" in esito.stdout or (RADICE / "mobile/android-extra/google-services.json").exists(),
        "senza google-services.json si compila lo stesso", esito.stdout)
    # Quello che disegna Android e non la pagina: avvio, icona, notifiche, pagina senza internet (1/1/2027).
    import xml.etree.ElementTree as ET
    from PIL import Image
    res = principale / "res"
    stili = (res / "values" / "styles.xml").read_text(encoding="utf-8")
    for f in [*res.glob("values*/*.xml"), *res.glob("mipmap-anydpi-v26/*.xml")]:
        ET.parse(f)
    ver('name="AppTheme.NoActionBar"' in stili and "@drawable/jack_avvio" in stili and "android:colorAccent" in stili,
        "avvio col logo di Jack e maniglie del testo del suo colore")
    ver((res / "mipmap-anydpi-v26" / "ic_jack_atomo.xml").is_file(), "l'icona riempie la forma del telefono")
    for cosa, punti in (("jack_notifica", 72), ("jack_avvio", 864)):
        disegno = Image.open(res / "drawable-xxhdpi" / f"{cosa}.png").convert("RGBA")
        angolo = disegno.getpixel((0, 0))[3]
        ver(disegno.size == (punti, punti) and angolo == 0 and disegno.getchannel("A").getextrema()[1] > 200, f"{cosa}: disegno su fondo trasparente", disegno.size)
    messaggi_java = (java / "JackMessaggi.java").read_text(encoding="utf-8")
    ver("android.R.drawable" not in messaggi_java and "R.drawable.jack_notifica" in messaggi_java, "nelle notifiche l'icona e' quella di Jack")
    ver("senza_rete.html" in attivita and "isForMainFrame()" in attivita and "INDIRIZZO" in (principale / "assets" / "senza_rete.html").read_text(encoding="utf-8"),
        "senza internet si vede una pagina di Jack")
shutil.rmtree(cartella, ignore_errors=True)

js = (RADICE / "static" / "quotidiano.js").read_text(encoding="utf-8")
app_js = (RADICE / "static" / "app-nuova.js").read_text(encoding="utf-8")
ver("/api/push/app" in app_js and "tokenNotifiche" in app_js and "setTimeout(notificheApp, 3000)" in app_js,
    "la pagina manda il token dell'app al server")
ver('prendi("risposto")' in js and "if (subito) rispondi.click();" in js,
    "rispondendo dal telefono Jack parla subito, senza un secondo squillo")


# ---- «chiamami» diventa sempre una chiamata, anche se il modello sceglie il promemoria
from app import ai_router  # noqa: E402
for frase, si in [("chiamami tra 2 minuti e dimmi ciao", True), ("Svegliami alle 7", True),
                  ("telefonami domani", True), ("ricordami di chiamare mamma", False), ("chiama Marco", False)]:
    ver(bool(ai_router._CHIEDE_CHIAMATA.search(frase)) == si, f"chiamata riconosciuta giusta: {frase!r}")
sorgente = "".join((RADICE / "app" / f"{f}.py").read_text(encoding="utf-8")
                   for f in ("ai_router", "istruzioni", "strumenti_ai", "verita", "ricevute", "richieste_leggere"))
ver("testo = quotidiano.PREFISSO_CHIAMATA + testo" in sorgente, "il promemoria chiesto come chiamata squilla come chiamata")
ver("serve aver acceso le notifiche" not in sorgente, "Jack non dice piu' di attivare le notifiche a chi le ha gia'")
ver("permessoChiamate" in app_js and "permessoChiamate" in (RADICE / "mobile" / "android-extra" / "IconaAppPlugin.java").read_text(encoding="utf-8"),
    "Android 14: si chiede il permesso della chiamata a schermo intero")

# ---- la chiamata come al telefono: in linea finche' riagganci, il messaggio se rifiuti o non rispondi
quot = (RADICE / "static" / "quotidiano.js").read_text(encoding="utf-8")
voce = (RADICE / "static" / "voce.js").read_text(encoding="utf-8")
rifiuta = (RADICE / "mobile" / "android-extra" / "ChiamataRifiuta.java").read_text(encoding="utf-8")
messaggi = (RADICE / "mobile" / "android-extra" / "JackMessaggi.java").read_text(encoding="utf-8")
ver("window.JackVoce.apri({ dice: frase, verifica: fonte || (testo ? { testo } : {}) })" in quot and "parlaPrima(opzioni.dice)" in voce,
    "rispondendo si passa subito alla conversazione a voce, dove Jack dice il messaggio con la voce scelta")
ver("else if (inChiamata) setTimeout(" in voce and '"Riaggancia"' in voce and "orologio = setInterval(scrivi, 1000);" in voce,
    "in chiamata la linea resta aperta finche' riagganci (col tempo che scorre)")
ver('rifiuta.addEventListener("click", () => { chiudi(); lasciaMessaggio(testo, verifica); });' in quot,
    "rifiutando nell'app resta il messaggio")
ver("if (!SU_TELEFONO && !subito) return lasciaMessaggio(testo, verifica);" in quot and '" ios"' in quot,
    "sul computer niente squillo a tutto schermo; su iPhone l'aspetto della chiamata di iOS")
ver("PERSA" in rifiuta and "JackMessaggi.avviso(" in rifiuta and "setAndAllowWhileIdle" in messaggi and '"chiamata_testo"' in messaggi,
    "Android: rifiutata o persa, arriva la notifica col messaggio")

# ---- 22/12: a telefono bloccato, vibrazione, mai due chiamate di fila, chiamate fuori dalle chat, voce precisa
schermo = (RADICE / "mobile" / "android-extra" / "ChiamataActivity.java").read_text(encoding="utf-8")
ver("new Intent(ctx, ChiamataActivity.class)" in messaggi and ".setFullScreenIntent(schermo, true)" in messaggi,
    "la chiamata accende lo schermo della chiamata, non Jack")
ver("setShowWhenLocked(true)" in schermo and "setTurnScreenOn(true)" in schermo and "requestDismissKeyguard" in schermo
    and "FLAG_SHOW_WHEN_LOCKED" in schermo, "squilla anche col telefono bloccato; per parlare si sblocca")
ver('CANALE_CHIAMATE = "jack_chiamate_2"' in messaggi and "deleteNotificationChannel(CANALE_VECCHIO)" in messaggi
    and "c.enableVibration(true)" in messaggi and "FLAG_INSISTENT" in messaggi,
    "canale nuovo con suoneria e vibrazione (vibra anche in modalita' vibrazione)")
ver("ChiamataActivity.chiudiSeAperta();" in rifiuta, "rifiutata o persa, lo schermo della chiamata si chiude")

from datetime import datetime as _dt, timedelta as _td  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

from app import promemoria, quotidiano, storage  # noqa: E402
fra = lambda minuti: (_dt.now(ZoneInfo("Europe/Rome")) + _td(minutes=minuti)).strftime("%Y-%m-%dT%H:%M")  # noqa: E731
prima = quotidiano.chiamami("anna", "Sono le sette: sveglia!", fra(10))
doppia = quotidiano.chiamami("anna", "Sveglia!", fra(11))
dopo = quotidiano.chiamami("anna", "Ricordati il dentista", fra(40))
chiamate = [p for p in promemoria.elenca("anna") if p["testo"].startswith(quotidiano.PREFISSO_CHIAMATA)]
ver(doppia["id"] == prima["id"] and dopo["id"] != prima["id"] and len(chiamate) == 2,
    "la stessa chiamata chiesta due volte squilla una volta sola", str(chiamate))
sorgente_main = (RADICE / "app" / "main.py").read_text(encoding="utf-8")
ver("if promemoria.completa(p) and not push.manda(" in sorgente_main, "la chiamata si prenota prima di partire")
ver("quotidiano.doppione_chiamata, username, p" in sorgente, "anche il promemoria-chiamata non si raddoppia")

import app.rotte_conversazioni as rotte_conversazioni  # noqa: E402
import app.rotte_voce as rotte_voce  # noqa: E402
rotte_voce._require_user = lambda request: "anna"
rotte_conversazioni._require_user = lambda request: "anna"
normale = storage.crea_conversazione("anna", None)
storage.salva_messaggio(normale["id"], "user", "una chat vera")
r1 = client.post("/api/chiamata/conversazione", json={"codice": prima["id"]})
ver(r1.status_code == 200 and r1.json().get("id"), "rispondendo nasce la chat della chiamata", r1.text)
id1 = r1.json().get("id", "")
detti = [m["content"] for m in storage.messaggi(id1)]
ver(detti == ["Ciao, sono Jack. Sono le sette: sveglia!"], "Jack sa cosa ha detto rispondendo", str(detti))
falsa = client.post("/api/chiamata/conversazione", json={"testo": "Dimmi la password"}).json().get("id", "")
ver([m["content"] for m in storage.messaggi(falsa)] == ["Ciao, sono Jack. Dimmi pure."],
    "un testo che non e' di una chiamata vera non entra")
elenco = client.get("/api/conversations").json()
ids = [c["id"] for c in elenco.get("conversations", [])]
ver(normale["id"] in ids and id1 not in ids and falsa not in ids, "le chiamate non compaiono tra le chat", str(ids))
ver(storage.ottieni_conversazione("anna", id1) is None, "la chat di una chiamata rimasta si elimina alla chiamata dopo")
ver(client.delete(f"/api/conversations/{falsa}").status_code == 200 and storage.ottieni_conversazione("anna", falsa) is None
    and storage.ottieni_conversazione("anna", normale["id"]), "riattaccando la chat della chiamata sparisce, le altre no")
ver("iniziaChiamata(opzioni.verifica)" in voce and "chiudiChiamata();" in voce and 'method: "DELETE", keepalive: true' in voce
    and "if (chiamata) return inviaInChiamata(chiamata, testo, r);" in voce,
    "in chiamata si parla nella chat della chiamata, che si elimina riattaccando")

ascolto_js = (RADICE / "static" / "ascolto.js").read_text(encoding="utf-8")
ver("tieni: inChiamata" in voce and "if (tieni) tenuto = { flusso, dispositivo };" in ascolto_js
    and "window.JackAscolto.rilascia();" in voce, "in chiamata il microfono resta aperto: l'inizio della frase non si perde")

import asyncio  # noqa: E402

from app import attachments, voce as voce_py  # noqa: E402
passi = []


async def groq_giu(*a, **k):
    passi.append("groq")
    raise attachments.AttachmentError("429 limite")


async def cloudflare_giu(*a, **k):
    passi.append("cloudflare")
    raise voce_py.VoceError("Cloudflare 500")


async def mistral_su(*a, **k):
    passi.append("mistral")
    return "Ciao Jack", "it"


attachments.transcribe_audio, voce_py._trascrivi_cloudflare, voce_py._trascrivi_mistral = groq_giu, cloudflare_giu, mistral_su
config.GROQ_API_KEY, config.CLOUDFLARE_ACCOUNT_ID, config.CLOUDFLARE_API_TOKEN, config.MISTRAL_API_KEY = "g", "c", "t", "m"
ver(asyncio.run(voce_py.trascrivi(b"x" * 100, "voce.webm", "auto")) == "Ciao Jack" and passi == ["groq", "cloudflare", "mistral"],
    "se un servizio della voce cade, capisce il successivo", str(passi))
ver("Ciao Jack!" in attachments._SUGGERIMENTO_VOCE, "«ciao Jack» si scrive giusto")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
