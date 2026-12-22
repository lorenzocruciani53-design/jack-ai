"""Jack si aggiorna da solo: la pagina (versione del sito), l'app Android (firma fissa, «Aggiorna» con un
tocco), Jack per Mac (pacchetto nuovo applicato alla riapertura, avvio all'accesso). Niente rete vera."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
import asyncio, json, plistlib, re, shutil, subprocess, sys, tempfile, time, types
# I dati del PC collegato in una cartella di prova: con quella vera, la prova dell'aggiornamento del Mac leggeva il pid
# di Jack in sottofondo VERO di questo PC e lo chiudeva (il PC si scollegava a ogni giro di prove, 21/12/2026).
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jack_aggiornamenti_pc_")
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import httpx
from fastapi.testclient import TestClient
from app import main

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

c = TestClient(main.app)

# ---- la pagina: versione del sito
r = c.get("/api/versione-sito")
v = r.json().get("v", "")
chk("versione del sito", r.status_code == 200 and re.fullmatch(r"[0-9a-f]{12}", v), r.text)
chk("mai in cache", r.headers.get("cache-control") == "no-store", r.headers.get("cache-control"))
chk("stabile tra due richieste", c.get("/api/versione-sito").json()["v"] == v)
js = (RADICE / "static" / "app-nuova.js").read_text(encoding="utf-8")
chk("si ricarica solo se libera", all(x in js for x in ("inviandoOra", "input-messaggio", "voce-attiva", "scrivendo")))
chk("si ricarica sulla stessa chat", 'searchParams.set("c", conversazioneAttivaId)' in js)
chk("«Aggiorna» solo tra app con la firma fissa", 'mia.firma === "jack" && sito.android_firma === "jack"' in js)
chk("pagina che usa lo script", "/static/app-nuova.js" in (RADICE / "static" / "chat.html").read_text(encoding="utf-8"))

# ---- l'app Android pubblicata (dalla release su GitHub, finta)
def finto(gestore):
    vero = httpx.AsyncClient
    def nuovo(*a, **k):
        k["transport"] = httpx.MockTransport(gestore)
        return vero(*a, **k)
    return vero, nuovo

vero, nuovo = finto(lambda req: httpx.Response(200, json={"versione": "0123456789ab", "firma": "jack", "icone": "x"}))
main.httpx.AsyncClient = nuovo
main._ANDROID_PUBBLICATA.update(quando=0.0, dati={})
try:
    d = c.get("/api/versione-app").json()
finally:
    main.httpx.AsyncClient = vero
chk("versione Android pubblicata", d.get("android_versione") == "0123456789ab" and d.get("android_firma") == "jack", d)
chk("link per il Mac", d.get("scarica_mac") == "/scarica/mac")
vero, nuovo = finto(lambda req: httpx.Response(200, json={"versione": "<script>", "firma": "jack"}))
main.httpx.AsyncClient = nuovo
main._ANDROID_PUBBLICATA.update(quando=0.0, dati={})
try:
    d = c.get("/api/versione-app").json()
finally:
    main.httpx.AsyncClient = vero
chk("versione strana ignorata", d.get("android_versione") == "", d)
def giu(req):
    raise httpx.ConnectError("giu")
vero, nuovo = finto(giu)
main.httpx.AsyncClient = nuovo
main._ANDROID_PUBBLICATA.update(quando=0.0, dati={})
try:
    r = c.get("/api/versione-app")
finally:
    main.httpx.AsyncClient = vero
chk("rete giu': risponde lo stesso", r.status_code == 200 and r.json().get("android_versione") == "")

# ---- prepara_android su un progetto finto: aggiornamento con un tocco e firma
MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:label="@string/app_name">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""
def prova_android(con_firma: bool, a_casa: bool = False) -> tuple[str, str, dict, str]:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = _pl.Path(tmp)
        shutil.copytree(RADICE / "mobile" / "android-extra", tmp / "mobile" / "android-extra")
        shutil.copy(RADICE / "mobile" / "prepara_android.py", tmp / "mobile" / "prepara_android.py")
        shutil.copytree(RADICE / "static" / "icons" / "app", tmp / "static" / "icons" / "app")
        main_dir = tmp / "mobile" / "android" / "app" / "src" / "main"
        main_dir.mkdir(parents=True)
        (main_dir / "AndroidManifest.xml").write_text(MANIFEST, encoding="utf-8")
        # Come il progetto vero di Capacitor: col plugin di Google gia' previsto (serve con google-services.json)
        (tmp / "mobile" / "android" / "app" / "build.gradle").write_text(
            'android { namespace "x" }\n// google-services.json -> apply plugin google-services\n', encoding="utf-8")
        (tmp / "mobile" / "android" / "build.gradle").write_text("classpath 'com.google.gms:google-services:4.4.0'\n",
                                                                 encoding="utf-8")
        ambiente = {**os.environ, "GITHUB_SHA": "0123456789abcdef0123456789abcdef01234567"}
        ambiente.pop("JACK_FIRMA", None)
        ambiente.pop("JACK_FIRMA_A_CASA", None)
        if a_casa:
            ambiente["JACK_FIRMA_A_CASA"] = "1"
        if con_firma:
            (tmp / "k.p12").write_bytes(b"x")
            ambiente.update(JACK_FIRMA=str(tmp / "k.p12"), JACK_FIRMA_PASSWORD="segreta")
        subprocess.run([sys.executable, str(tmp / "mobile" / "prepara_android.py")], check=True, env=ambiente,
                       capture_output=True)
        java = main_dir / "java" / "com" / "lorenzocruciani" / "jack"
        return ((main_dir / "AndroidManifest.xml").read_text(encoding="utf-8"),
                (tmp / "mobile" / "android" / "app" / "build.gradle").read_text(encoding="utf-8"),
                json.loads((tmp / "mobile" / "versione-android.json").read_text(encoding="utf-8")),
                (java / "IconaAppPlugin.java").read_text(encoding="utf-8")
                + ("AGG" if (java / "AggiornamentoFile.java").exists() else "")
                + ("XML" if (main_dir / "res" / "xml" / "jack_aggiornamento.xml").exists() else ""))

try:
    manifest, gradle, versione, plugin = prova_android(True)
    chk("permesso di installare aggiornamenti", "android.permission.REQUEST_INSTALL_PACKAGES" in manifest)
    chk("FileProvider tutto suo", 'android:name="com.lorenzocruciani.jack.AggiornamentoFile"' in manifest
        and "${applicationId}.aggiornamento" in manifest and "AGG" in plugin and "XML" in plugin)
    chk("plugin con la versione dell'app e la firma", 'VERSIONE_APP = "0123456789ab"' in plugin and 'FIRMA_APP = "jack"' in plugin)
    chk("firma fissa nel gradle", "signingConfigs.jack" in gradle and 'System.getenv("JACK_FIRMA")' in gradle)
    chk("versione pubblicata con la firma", versione == {"versione": "0123456789ab", "firma": "jack", "icone": versione["icone"]}, versione)
    manifest2, gradle2, versione2, plugin2 = prova_android(False)
    chk("senza chiave: firma di prova", "signingConfigs" not in gradle2 and versione2["firma"] == "prova"
        and 'FIRMA_APP = "prova"' in plugin2, versione2)
    # Senza segreti su GitHub la firma si mette sul PC di Lorenzo (scripts/firma_android.py, 22/12/2026).
    _m3, gradle3, versione3, plugin3 = prova_android(False, a_casa=True)
    chk("da firmare a casa: niente chiave nel gradle, ma l'app sa di avere la firma di Jack", "signingConfigs" not in gradle3
        and versione3["firma"] == "jack" and 'FIRMA_APP = "jack"' in plugin3, versione3)
except Exception as e:  # noqa: BLE001
    chk("prepara_android", False, repr(e))
sorgente = (RADICE / "mobile" / "android-extra" / "IconaAppPlugin.java").read_text(encoding="utf-8")
chk("l'APK si scarica solo dalla release di Jack", f'"{main._APP_SCARICABILI["android"]}"' in sorgente.replace("\n            ", ""))
chk("stessa autorita' del FileProvider", 'getPackageName() + ".aggiornamento"' in sorgente)
chk("controlla pacchetto e firma", "getPackageArchiveInfo" in sorgente and "Arrays.equals" in sorgente)
flusso = (RADICE / ".github" / "workflows" / "build-android.yml").read_text(encoding="utf-8")
chk("CI: firma dai segreti e versione pubblicata", "secrets.ANDROID_FIRMA" in flusso and "mobile/versione-android.json" in flusso
    and "mobile/Jack.apk" in flusso and "assembleRelease" in flusso)
chk("CI senza segreti: non sostituisce mai Jack.apk con uno non firmato", "app-release-unsigned.apk ../Jack-da-firmare.apk" in flusso
    and "assembleDebug" not in flusso and "if: env.JACK_FIRMA_A_CASA != '1'" in flusso)
casa = (RADICE / "scripts" / "firma_android.py").read_text(encoding="utf-8")
controllo = (RADICE / ".github" / "workflows" / "pubblica-android-firmata.yml").read_text(encoding="utf-8")
impronta = re.search(r'IMPRONTA = "([0-9a-f]{64})"', casa).group(1)
chk("si pubblica solo un'app con la firma di Jack", f"SHA-256 digest: {impronta}" in controllo and "! grep -q" in controllo)
chk("la chiave non va mai su GitHub", "Jack-chiavi" in casa and not any(x in casa.split("def pubblica")[1] for x in (".p12", "password", "CHIAVI"))
    and '"android-firmata"' in casa and "refs/heads/main" not in casa.split("def pubblica")[1].split("def main")[0])

# ---- Jack per Mac (desktop/jack_windows.py con le parti del Mac)
sys.path.insert(0, str(RADICE / "desktop"))
import jack_windows as jw  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    tmp = _pl.Path(tmp)
    jw.MAC, jw.COMPILATO = True, True
    jw.AGENTE_MAC = tmp / "LaunchAgents" / "com.lorenzocruciani.jack.sfondo.plist"
    app = tmp / "Applications" / "Jack.app"
    (app / "Contents" / "MacOS").mkdir(parents=True)
    (app / "Contents" / "MacOS" / "Jack").write_text("vecchio")
    sys_vero = jw.sys
    jw.sys = types.SimpleNamespace(executable=str(app / "Contents" / "MacOS" / "Jack"), argv=["Jack"], platform="darwin")
    jw.COMANDO_SFONDO = [jw.sys.executable, "--sfondo"]
    try:
        chk("pacchetto riconosciuto", jw.pacchetto_mac() == app.resolve())
        chk("in Applicazioni: niente da spostare", not jw.da_spostare())
        jw.avvio_automatico(True)
        dati = plistlib.loads(jw.AGENTE_MAC.read_bytes())
        chk("parte all'accesso (LaunchAgent)", dati["ProgramArguments"] == [jw.sys.executable, "--sfondo"] and dati["RunAtLoad"])
        jw.avvio_automatico(False)
        chk("scollegato: non parte piu'", not jw.AGENTE_MAC.exists())
        # Il pacchetto nuovo gia' scaricato prende il posto del vecchio alla riapertura.
        nuovo = app.with_name(".Jack-nuovo.app")
        (nuovo / "Contents" / "MacOS").mkdir(parents=True)
        (nuovo / "Contents" / "MacOS" / "Jack").write_text("nuovo")
        ripartito = []
        os_vero = jw.os.execv
        jw.os.execv = lambda *a: ripartito.append(a)
        try:
            jw.applica_aggiornamento_mac()
        finally:
            jw.os.execv = os_vero
        chk("aggiornamento applicato", (app / "Contents" / "MacOS" / "Jack").read_text() == "nuovo" and not nuovo.exists()
            and not app.with_name(".Jack-vecchio.app").exists())
        chk("e riparte dal nuovo", ripartito and ripartito[0][0].endswith("Jack.app/Contents/MacOS/Jack".replace("/", os.sep))
            or (ripartito and ripartito[0][0].replace("\\\\", "/").endswith("Jack.app/Contents/MacOS/Jack")), ripartito)
        ripartito.clear()
        jw.os.execv = lambda *a: ripartito.append(a)
        try:
            jw.applica_aggiornamento_mac()
        finally:
            jw.os.execv = os_vero
        chk("senza pacchetto nuovo non fa niente", not ripartito)
        # Quale pacchetto: coi chip Apple il suo; Intel sotto Rosetta prima prova quello Apple, poi resta Intel.
        import platform as _pf
        macchina_vera, run_vero = _pf.machine, jw.subprocess.run
        try:
            _pf.machine = lambda: "arm64"
            chk("chip Apple: pacchetto Apple", jw.tipi_mac() == ["Apple"])
            _pf.machine = lambda: "x86_64"
            jw.subprocess.run = lambda *a, **k: types.SimpleNamespace(stdout="1\n")
            chk("Intel con Rosetta: passa ad Apple appena c'e'", jw.tipi_mac() == ["Apple", "Intel"])
            jw.subprocess.run = lambda *a, **k: types.SimpleNamespace(stdout="0\n")
            chk("Mac Intel: pacchetto Intel", jw.tipi_mac() == ["Intel"])
        finally:
            _pf.machine, jw.subprocess.run = macchina_vera, run_vero
        # Aperto da Download (copia temporanea di macOS): niente avvio all'accesso ne' aggiornamenti.
        strano = tmp / "AppTranslocation" / "X" / "d" / "Jack.app" / "Contents" / "MacOS"
        strano.mkdir(parents=True)
        (strano / "Jack").write_text("x")
        jw.sys.executable = str(strano / "Jack")
        chk("da spostare in Applicazioni", jw.da_spostare())
        jw.avvio_automatico(True)
        chk("e niente LaunchAgent che punta li'", not jw.AGENTE_MAC.exists())
        stato = jw.Ponte().stato_pc()
        chk("la pagina sa che e' un Mac da spostare", stato.get("sistema") == "mac" and stato.get("da_spostare") is True, stato)
    finally:
        jw.sys = sys_vero
        jw.MAC, jw.COMPILATO = sys.platform == "darwin", False

code = (RADICE / "static" / "jackcode.js").read_text(encoding="utf-8")
chk("Jack Code: «Collega questo Mac» col link giusto", "Collega questo Mac" in code and '"/scarica/mac"' in code
    and "/scarica/mac-intel" in code)
chk("Jack Code: dal telefono il link da aprire sul computer", "Collega un computer" in code and "Copia il link" in code)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
