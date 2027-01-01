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
def prova_android(con_firma: bool, a_casa: bool = False, gradle: str = "8.2.1") -> tuple[str, str, dict, str]:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = _pl.Path(tmp)
        shutil.copytree(RADICE / "mobile" / "android-extra", tmp / "mobile" / "android-extra")
        shutil.copytree(RADICE / "mobile" / "www", tmp / "mobile" / "www")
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
        scheda = tmp / "mobile" / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties"
        scheda.parent.mkdir(parents=True)
        scheda.write_text("distributionPath=wrapper/dists\ndistributionUrl=https\\://services.gradle.org/distributions/"
                          f"gradle-{gradle}-all.zip\nnetworkTimeout=10000\n", encoding="utf-8")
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
        chk("Gradle parte solo se e' quello ufficiale", re.search(r"(?m)^distributionUrl=\S+\ndistributionSha256Sum=[0-9a-f]{64}$", scheda.read_text(encoding="utf-8")),
            scheda.read_text(encoding="utf-8"))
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
    try:
        prova_android(False, gradle="9.9")
        fermato = ""
    except subprocess.CalledProcessError as e:
        fermato = e.stderr.decode("utf-8", "replace")
    chk("se Capacitor vuole un altro Gradle ci si ferma e si guarda", "Capacitor vuole un altro Gradle" in fermato, fermato[-300:])
except Exception as e:  # noqa: BLE001
    chk("prepara_android", False, repr(e))
sorgente = (RADICE / "mobile" / "android-extra" / "IconaAppPlugin.java").read_text(encoding="utf-8")
chk("l'APK si scarica solo dalla release di Jack", f'"{main._APP_SCARICABILI["android"]}"' in sorgente.replace("\n            ", ""))
chk("stessa autorita' del FileProvider", 'getPackageName() + ".aggiornamento"' in sorgente)
chk("controlla pacchetto e firma", "getPackageArchiveInfo" in sorgente and "Arrays.equals" in sorgente)
flusso = (RADICE / ".github" / "workflows" / "build-android.yml").read_text(encoding="utf-8")
chk("CI: firma dai segreti e versione pubblicata", "secrets.ANDROID_FIRMA" in flusso and "arrivo/versione-android.json" in flusso
    and "arrivo/Jack.apk" in flusso and "assembleRelease" in flusso)
chk("CI senza segreti: non sostituisce mai Jack.apk con uno non firmato", "app-release-unsigned.apk ../Jack-da-firmare.apk" in flusso
    and "assembleDebug" not in flusso and "if: needs.build.outputs.a_casa != '1'" in flusso
    and re.search(r"a_casa == '1'\n\s+run: [^\n]* arrivo/Jack-da-firmare\.apk arrivo/versione-da-firmare\.json\n", flusso))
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

# ---- Jack per Linux: un file solo, che si mette nel menu dei programmi e si cambia da solo
import base64, hashlib, io  # noqa: E402
import platform as _pf  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
privata = Ed25519PrivateKey.generate()
NUOVA, PRIMA = "b" * 40, "a" * 40
veri = {k: getattr(jw, k) for k in ("MAC", "LINUX", "COMPILATO", "MENU_LINUX", "AVVIO_LINUX", "COMANDO_APRI", "COMANDO_SFONDO", "CHIAVE_AGGIORNAMENTI", "versione_mia",
                                    "_ALL_AVVIO", "programma", "urllib", "sys")}
macchina_vera, tubo_vero = _pf.machine, os.environ.get("APPIMAGE")
with tempfile.TemporaryDirectory() as tmp:
    tmp = _pl.Path(tmp)
    mio = tmp / "Programmi miei" / "Jack-Linux.AppImage"
    mio.parent.mkdir(); mio.write_bytes(b"\x7fELF" + b"vecchio" * 10)
    rete, chieste = {}, []

    def apri_rete(indirizzo, timeout=0):
        chieste.append(getattr(indirizzo, "full_url", indirizzo).split("/")[-1])
        if chieste[-1] not in rete:
            raise OSError("404")
        return io.BytesIO(rete[chieste[-1]])

    def pubblica(nome="Jack-Linux.AppImage", corpo=b"\x7fELF" + b"n" * 20_000_100, firma=True, versione=NUOVA):
        rete.clear(); chieste.clear()
        rete.update({nome: corpo, f"versione-{nome}.txt": versione.encode()})
        if firma:
            rete[nome + ".firma"] = base64.b64encode(privata.sign(f"jack-aggiornamento|{versione}|{hashlib.sha256(corpo if firma is True else firma).hexdigest()}".encode()))
        jw._ALL_AVVIO = jw.impronta_programma()

    jw.MAC, jw.LINUX, jw.COMPILATO = False, True, True
    jw.MENU_LINUX, jw.AVVIO_LINUX = tmp / "share" / "applications" / "jack.desktop", tmp / "config" / "autostart" / "jack.desktop"
    jw.COMANDO_APRI, jw.COMANDO_SFONDO = [str(mio)], [str(mio), "--sfondo"]
    jw.CHIAVE_AGGIORNAMENTI = base64.b64encode(privata.public_key().public_bytes_raw()).decode()
    jw.versione_mia, jw.programma = lambda: PRIMA, lambda: mio
    jw.urllib = types.SimpleNamespace(request=types.SimpleNamespace(urlopen=apri_rete, Request=lambda u, **k: types.SimpleNamespace(full_url=u)))
    os.environ["APPIMAGE"] = str(mio)
    try:
        (tmp / "dentro").mkdir(); (tmp / "dentro" / "jack.png").write_bytes(b"logo")
        jw.sys = types.SimpleNamespace(_MEIPASS=str(tmp / "dentro"), executable=str(mio), argv=["Jack"], platform="linux")
        jw.nel_menu_linux()
        scheda = jw.MENU_LINUX.read_text(encoding="utf-8")
        chk("Linux: si mette nel menu dei programmi, col suo logo", "Name=Jack" in scheda and f'Exec="{mio}"'.replace("\\", "\\\\") in scheda and "StartupWMClass=Jack" in scheda
            and list((tmp / "share").glob("icons/**/jack.png")), scheda)
        jw.avvio_automatico(True)
        chk("Linux: parte all'accesso, in sottofondo", '"--sfondo"' in jw.AVVIO_LINUX.read_text(encoding="utf-8") and "NoDisplay=true" in jw.AVVIO_LINUX.read_text(encoding="utf-8"))
        jw.avvio_automatico(False)
        chk("Linux: scollegato non parte piu'", not jw.AVVIO_LINUX.exists())
        _pf.machine = lambda: "aarch64"
        chk("Linux con ARM: il suo pacchetto", jw.nome_linux() == "Jack-Linux-ARM.AppImage")
        _pf.machine = lambda: "x86_64"
        chk("Linux: il pacchetto di tutti gli altri", jw.nome_linux() == "Jack-Linux.AppImage")
        com_era = mio.read_bytes()
        pubblica(versione=PRIMA); jw.scarica_aggiornamento_linux()
        chk("Linux: se e' gia' l'ultima non scarica niente", chieste == ["versione-Jack-Linux.AppImage.txt"], chieste)
        pubblica(firma=False); jw.scarica_aggiornamento_linux()
        chk("Linux: senza firma non lo scarica nemmeno", "Jack-Linux.AppImage" not in chieste and mio.read_bytes() == com_era, chieste)
        pubblica(firma=b"un altro file"); jw.scarica_aggiornamento_linux()
        chk("Linux: con la firma di un altro file resta quello di prima", mio.read_bytes() == com_era and not list(mio.parent.glob(".*nuovo")), list(mio.parent.iterdir()))
        pubblica(corpo=b"<html>pagina strana</html>" * 900_000); jw.scarica_aggiornamento_linux()
        chk("Linux: una pagina al posto del programma non si installa", mio.read_bytes() == com_era)
        jw.AGGIORNAMENTO["pronto"] = False
        pubblica(); jw.aggiorna_da_solo()
        chk("Linux: quello nuovo e firmato prende il posto del vecchio", mio.read_bytes() == rete["Jack-Linux.AppImage"] and jw.AGGIORNAMENTO["pronto"] and [f.name for f in mio.parent.iterdir()] == [mio.name],
            list(mio.parent.iterdir()))
        chk("Linux: e si puo' aprire", os.name == "nt" or os.access(mio, os.X_OK))
        chieste.clear(); jw.scarica_aggiornamento_linux()
        chk("Linux: gia' cambiato, non lo riscarica", chieste == [], chieste)
        os.environ.pop("APPIMAGE")
        jw._ALL_AVVIO = jw.impronta_programma(); jw.scarica_aggiornamento_linux()
        chk("Linux: dal codice non si aggiorna", chieste == [], chieste)
    finally:
        for k, v in veri.items():
            setattr(jw, k, v)
        _pf.machine = macchina_vera
        os.environ.pop("APPIMAGE", None)
        if tubo_vero:
            os.environ["APPIMAGE"] = tubo_vero

code = (RADICE / "static" / "jackcode.js").read_text(encoding="utf-8")
chk("Jack Code: «Collega questo Mac» col link giusto", "Collega questo Mac" in code and '"/scarica/mac"' in code
    and "/scarica/mac-intel" in code)
chk("Jack Code: dal telefono il link da aprire sul computer", "Collega un computer" in code and "Copia il link" in code)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
