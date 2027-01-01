"""Prepara il progetto Android generato da Capacitor (lanciato dalla CI dopo `cap add android`).

- icona di Jack (atomo) al posto di quella predefinita di Capacitor;
- un'icona Home per ognuna di quelle in static/icons/app (activity-alias, una sola accesa);
- l'avvio col logo di Jack, i colori di Jack sul testo selezionato, la sua icona nelle notifiche;
- senza internet, alla prima apertura, una pagina di Jack (www/senza_rete.html) e non quella d'errore di Android;
- il plugin IconaApp, che le cambia su richiesta dalle Impostazioni e aggiorna l'app con un tocco;
- la firma fissa di Jack (se la CI ha la chiave: JACK_FIRMA e JACK_FIRMA_PASSWORD; se no la si mette a casa, vedi
  scripts/firma_android.py), cosi' ogni APK nuovo si installa sopra quello vecchio invece di chiedere di disinstallarlo;
- versione-android.json, che la CI pubblica accanto all'APK: il sito lo legge per proporre «Aggiorna»;
- l'impronta di Gradle, il programma che compila: la compilazione lo scarica da sola, e deve essere proprio quello ufficiale;
- le notifiche ad app chiusa (Firebase) e «Jack ti chiama» come una chiamata vera (JackMessaggi.java):
  servono mobile/android-extra/google-services.json (dal progetto Firebase di Jack); senza, l'app si compila
  lo stesso, solo senza notifiche ad app chiusa.
Richiede Pillow.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

MOBILE = Path(__file__).resolve().parent
RADICE = MOBILE.parent
ANDROID = MOBILE / "android" / "app" / "src" / "main"
ICONE = RADICE / "static" / "icons" / "app"
PACCHETTO = "com.lorenzocruciani.jack"
# Il server di Jack, come nell'app (capacitor.config.json): serve se Capacitor non lo dicesse.
try:
    SERVER = json.loads((MOBILE / "capacitor.config.json").read_text(encoding="utf-8"))["server"]["url"]
except (OSError, ValueError, KeyError):
    SERVER = "https://jack-ai-eu.onrender.com"
# Da https://gradle.org/release-checksums/. Se Capacitor ne vuole un altro la compilazione si ferma: si guarda, e si cambia qui.
GRADLE = "https\\://services.gradle.org/distributions/gradle-8.2.1-all.zip"
GRADLE_IMPRONTA = "7c3ad722e9b0ce8205b91560fd6ce8296ac3eadf065672242fd73c06b8eeb6ee"
DENSITA = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def arrotonda(img: Image.Image) -> Image.Image:
    lato = img.width
    maschera = Image.new("L", (lato * 4, lato * 4), 0)
    ImageDraw.Draw(maschera).rounded_rectangle((0, 0, lato * 4 - 1, lato * 4 - 1), radius=lato * 4 * 0.22, fill=255)
    fuori = img.convert("RGBA")
    fuori.putalpha(maschera.resize((lato, lato), Image.LANCZOS))
    return fuori


def icone() -> list[str]:
    return sorted(f.name[:-8] for f in ICONE.glob("*-512.png"))


def versione_icone() -> str:
    """Cambia quando cambia un disegno: il nome dell'icona nel launcher diventa nuovo e Android la
    ridisegna (con lo stesso nome alcuni telefoni tenevano in memoria il logo vecchio)."""
    impronta = hashlib.sha256()
    for f in sorted(ICONE.glob("*-512.png")):
        impronta.update(f.read_bytes())
    return impronta.hexdigest()[:8]


def scrivi_mipmap(ids: list[str]) -> None:
    res = ANDROID / "res"
    # Via le icone adattive di Capacitor: altrimenti Android userebbe quelle invece delle nostre.
    shutil.rmtree(res / "mipmap-anydpi-v26", ignore_errors=True)
    for nome, lato in DENSITA.items():
        cartella = res / f"mipmap-{nome}"
        cartella.mkdir(parents=True, exist_ok=True)
        for f in cartella.glob("ic_launcher*"):
            f.unlink()
        for id_ in ids:
            img = arrotonda(Image.open(ICONE / f"{id_}-512.png").resize((lato, lato), Image.LANCZOS))
            img.save(cartella / f"ic_jack_{id_}.png", optimize=True)
            if id_ == "atomo":
                img.save(cartella / "ic_launcher.png", optimize=True)
                img.save(cartella / "ic_launcher_round.png", optimize=True)
                img.save(cartella / "jack_logo.png", optimize=True)  # il logo cosi' com'e': la foto di chi chiama
            # Da Android 8 l'icona riempie la forma scelta dal telefono. Prima finiva piccola dentro un cerchio bianco.
            intero = lato * 108 // 48
            img = Image.open(ICONE / f"{id_}-512.png").convert("RGB")
            fondo = img.getpixel((0, 0))
            disegno = Image.new("RGB", (intero, intero), fondo)
            dentro = round(intero * 0.84)
            disegno.paste(img.resize((dentro, dentro), Image.LANCZOS), ((intero - dentro) // 2,) * 2)
            disegno.save(cartella / f"ic_jack_{id_}_disegno.png", optimize=True)
            bianca(disegno).save(cartella / f"ic_jack_{id_}_sagoma.png", optimize=True)  # le icone a tinta unita di Android 13
    adattive = res / "mipmap-anydpi-v26"
    adattive.mkdir(parents=True, exist_ok=True)
    for id_ in ids:
        xml = f"""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@mipmap/ic_jack_{id_}_disegno" />
    <foreground android:drawable="@mipmap/ic_jack_{id_}_disegno" />
    <monochrome android:drawable="@mipmap/ic_jack_{id_}_sagoma" />
</adaptive-icon>
"""
        nomi = [f"ic_jack_{id_}"] + (["ic_launcher", "ic_launcher_round"] if id_ == "atomo" else [])
        for nome in nomi:
            (adattive / f"{nome}.xml").write_text(xml, encoding="utf-8", newline="\n")


def bianca(img: Image.Image) -> Image.Image:
    """La sagoma bianca del logo (che e' bianco su nero): Android la colora da se'."""
    fuori = Image.new("RGBA", img.size, (255, 255, 255, 0))
    fuori.putalpha(img.convert("L"))
    return fuori


STILI = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="Theme.AppCompat.DayNight.NoActionBar">
        <item name="colorPrimary">@color/jack_accento</item>
        <item name="colorPrimaryDark">@color/jack_fondo</item>
        <item name="colorAccent">@color/jack_accento</item>
        <item name="android:colorAccent">@color/jack_accento</item>
        <item name="android:windowBackground">@color/jack_fondo</item>
    </style>
    <style name="AppTheme.NoActionBar" parent="AppTheme">
        <item name="windowActionBar">false</item>
        <item name="windowNoTitle">true</item>
        <item name="android:background">@null</item>
    </style>
    <!-- L'avvio: lo stesso logo, della stessa misura e nello stesso punto di quello con cui si apre la pagina (#apertura). -->
    <style name="AppTheme.NoActionBarLaunch" parent="Theme.SplashScreen">
        <item name="windowSplashScreenBackground">@color/jack_fondo</item>
        <item name="windowSplashScreenAnimatedIcon">@drawable/jack_avvio</item>
        <item name="postSplashScreenTheme">@style/AppTheme.NoActionBar</item>
    </style>
</resources>
"""


def aspetto() -> None:
    """Le parti disegnate da Android, prima e attorno alla pagina: avvio, maniglie del testo selezionato, notifiche."""
    res = ANDROID / "res"
    for cartella, fondo, accento in (("values", "#FFFFFF", "#2563EB"), ("values-night", "#11141C", "#5B8DEF")):
        (res / cartella).mkdir(parents=True, exist_ok=True)
        (res / cartella / "jack_colori.xml").write_text(
            f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="jack_fondo">{fondo}</color>\n'
            f'    <color name="jack_accento">{accento}</color>\n</resources>\n', encoding="utf-8", newline="\n")
    (res / "values" / "styles.xml").write_text(STILI, encoding="utf-8", newline="\n")
    logo = Image.open(ICONE / "atomo-512.png").convert("RGB")
    sagoma = bianca(logo)
    sagoma = sagoma.crop(sagoma.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox())
    for nome, lato in DENSITA.items():
        cartella = res / f"drawable-{nome}"
        cartella.mkdir(parents=True, exist_ok=True)
        uno = lato / 48  # quanti punti fa un dp
        # Android mostra l'avvio su 288 dp: il logo ne prende 72, come nella pagina.
        tela = Image.new("RGBA", (round(288 * uno),) * 2, (0, 0, 0, 0))
        piccolo = arrotonda(logo.resize((round(72 * uno),) * 2, Image.LANCZOS))
        tela.paste(piccolo, ((tela.width - piccolo.width) // 2,) * 2, piccolo)
        tela.save(cartella / "jack_avvio.png", optimize=True)
        # L'icona delle notifiche e' una sagoma bianca di 24 dp.
        tela = Image.new("RGBA", (round(24 * uno),) * 2, (255, 255, 255, 0))
        largo = round(22 * uno)
        piccolo = sagoma.resize((largo, round(largo * sagoma.height / sagoma.width)), Image.LANCZOS)
        tela.paste(piccolo, ((tela.width - piccolo.width) // 2, (tela.height - piccolo.height) // 2))
        tela.save(cartella / "jack_notifica.png", optimize=True)


def patch_manifest(ids: list[str], versione: str) -> None:
    manifest = ANDROID / "AndroidManifest.xml"
    testo = manifest.read_text(encoding="utf-8")
    # L'attivita' principale non compare piu' da sola nel launcher: ci pensano gli alias.
    testo = re.sub(r"\s*<category android:name=\"android.intent.category.LAUNCHER\"\s*/>", "", testo, count=1)
    alias = "".join(
        f'''
        <activity-alias
            android:name="{PACCHETTO}.Icona_{id_}_{versione}"
            android:targetActivity=".MainActivity"
            android:icon="@mipmap/ic_jack_{id_}"
            android:roundIcon="@mipmap/ic_jack_{id_}"
            android:label="@string/app_name"
            android:enabled="{'true' if id_ == 'atomo' else 'false'}"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity-alias>'''
        for id_ in ids
    )
    testo = testo.replace("</application>", alias + "\n    </application>", 1)
    # Ritorno dai connettori: la pagina finale in Chrome riapre Jack con il codice (com.lorenzocruciani.jack://...).
    if f'android:scheme="{PACCHETTO}"' not in testo:
        profondo = f'''
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="{PACCHETTO}" />
            </intent-filter>
        </activity>'''
        testo = testo.replace("</activity>", profondo, 1)
        assert f'android:scheme="{PACCHETTO}"' in testo, "AndroidManifest: MainActivity non trovata"
    # Aggiornamento con un tocco: l'APK scaricato passa all'installatore da un FileProvider tutto suo.
    if ".AggiornamentoFile" not in testo:
        fornitore = f"""
        <provider
            android:name="{PACCHETTO}.AggiornamentoFile"
            android:authorities="${{applicationId}}.aggiornamento"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/jack_aggiornamento" />
        </provider>
    </application>"""
        testo = testo.replace("</application>", fornitore, 1)
    # Notifiche da Firebase (anche ad app chiusa) e «Rifiuta» della chiamata di Jack.
    if ".JackMessaggi" not in testo:
        servizi = f"""
        <service
            android:name="{PACCHETTO}.JackMessaggi"
            android:exported="false">
            <intent-filter>
                <action android:name="com.google.firebase.MESSAGING_EVENT" />
            </intent-filter>
        </service>
        <receiver android:name="{PACCHETTO}.ChiamataRifiuta" android:exported="false" />
    </application>"""
        testo = testo.replace("</application>", servizi, 1)
    # Lo schermo di «Jack ti chiama»: sopra il blocco schermo e a schermo spento, in un compito tutto suo (finita la
    # chiamata torna il blocco schermo, non Jack con le chat).
    if ".ChiamataActivity" not in testo:
        schermo = f"""
        <activity
            android:name="{PACCHETTO}.ChiamataActivity"
            android:exported="false"
            android:showWhenLocked="true"
            android:turnScreenOn="true"
            android:excludeFromRecents="true"
            android:launchMode="singleTask"
            android:taskAffinity="{PACCHETTO}.chiamata"
            android:screenOrientation="portrait"
            android:theme="@android:style/Theme.DeviceDefault.NoActionBar.Fullscreen" />
    </application>"""
        testo = testo.replace("</application>", schermo, 1)
    # Fotocamera («Scatta una foto», «Registra un video», Jack che guarda dal vivo): senza dirlo qui Android la nega e basta,
    # senza nemmeno chiedere. Non e' obbligatoria: Jack si installa anche dove non c'e'.
    if "android.hardware.camera" not in testo:
        testo = testo.replace("<application", """<uses-feature android:name="android.hardware.camera" android:required="false" />
    <uses-feature android:name="android.hardware.camera.autofocus" android:required="false" />
    <application""", 1)
    # Microfono per la conversazione vocale, orario preciso per i promemoria, aggiornamenti dall'app,
    # notifiche (Android 13+) e chiamata a tutto schermo.
    for permesso in ("CAMERA", "RECORD_AUDIO", "MODIFY_AUDIO_SETTINGS", "USE_EXACT_ALARM", "REQUEST_INSTALL_PACKAGES",
                     "POST_NOTIFICATIONS", "USE_FULL_SCREEN_INTENT", "VIBRATE"):
        riga = f'<uses-permission android:name="android.permission.{permesso}" />'
        if f"android.permission.{permesso}" not in testo:
            testo = testo.replace("<application", riga + "\n    <application", 1)
    manifest.write_text(testo, encoding="utf-8")


def versione_app() -> str:
    """Il commit da cui si compila (nella CI); provando a mano resta «sviluppo» e non propone aggiornamenti."""
    sha = os.environ.get("GITHUB_SHA", "")
    return sha[:12] if re.fullmatch(r"[0-9a-f]{40}", sha) else "sviluppo"


def aggiungi_plugin(versione: str, firmata: bool = False) -> None:
    java = ANDROID / "java" / Path(*PACCHETTO.split("."))
    java.mkdir(parents=True, exist_ok=True)
    for nome in ("AggiornamentoFile.java", "JackMessaggi.java", "ChiamataRifiuta.java", "ChiamataActivity.java"):
        shutil.copy(MOBILE / "android-extra" / nome, java / nome)
    xml = ANDROID / "res" / "xml"
    xml.mkdir(parents=True, exist_ok=True)
    (xml / "jack_aggiornamento.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<paths>\n    <cache-path name="aggiornamento" path="aggiornamento/" />\n</paths>\n',
        encoding="utf-8")
    plugin = (MOBILE / "android-extra" / "IconaAppPlugin.java").read_text(encoding="utf-8")
    plugin = plugin.replace('VERSIONE_APP = "sviluppo"', f'VERSIONE_APP = "{versione_app()}"')
    assert f'VERSIONE_APP = "{versione_app()}"' in plugin, "IconaAppPlugin: VERSIONE_APP non trovata"
    if firmata:
        plugin = plugin.replace('FIRMA_APP = "prova"', 'FIRMA_APP = "jack"')
        assert 'FIRMA_APP = "jack"' in plugin, "IconaAppPlugin: FIRMA_APP non trovata"
    plugin = plugin.replace('".Icona_" + id)', f'".Icona_" + id + "_{versione}")')
    assert f"_{versione}" in plugin, "IconaAppPlugin: nome degli alias non trovato"
    plugin = plugin.replace('VERSIONE_ICONE = "sviluppo"', f'VERSIONE_ICONE = "{versione}"')
    assert f'VERSIONE_ICONE = "{versione}"' in plugin, "IconaAppPlugin: VERSIONE_ICONE non trovata"
    (java / "IconaAppPlugin.java").write_text(plugin, encoding="utf-8")
    (ANDROID / "assets").mkdir(parents=True, exist_ok=True)
    (ANDROID / "assets" / "senza_rete.html").write_bytes((MOBILE / "www" / "senza_rete.html").read_bytes())
    (java / "MainActivity.java").write_text(finestra(
        f"""package {PACCHETTO};

import android.app.NotificationManager;
import android.content.Intent;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {{
    @Override
    public void onCreate(Bundle savedInstanceState) {{
        registerPlugin(IconaAppPlugin.class);
        super.onCreate(savedInstanceState);
        IconaAppPlugin.coloraDaMemoria(this);  // le barre del telefono del colore di Jack, da subito
        apri(getIntent());
    }}

    @Override
    protected void onNewIntent(Intent intent) {{
        super.onNewIntent(intent);
        apri(intent);
    }}

    // Da una notifica di Jack (JackMessaggi): apre quella pagina di Jack, mai un altro sito.
    private void apri(Intent intent) {{
        if (intent == null) return;
        String percorso = intent.getStringExtra("jack_percorso");
        if (percorso == null || !percorso.startsWith("/") || percorso.startsWith("//")) return;
        intent.removeExtra("jack_percorso");
        if (percorso.contains("chiamata=")) {{  // si risponde o si guarda la chiamata: smette di squillare
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).cancel(JackMessaggi.ID_CHIAMATA);
            ChiamataActivity.chiudiSeAperta();
        }}
        String base = getBridge().getConfig().getServerUrl();
        if (base == null || base.isEmpty()) base = "{SERVER}";
        while (base.endsWith("/")) base = base.substring(0, base.length() - 1);
        final String indirizzo = base + percorso;
        getBridge().getWebView().post(() -> getBridge().getWebView().loadUrl(indirizzo));
    }}
}}
"""),
        encoding="utf-8",
    )


def finestra(testo: str) -> str:
    """Senza rete la prima pagina non arriva: al posto dell'errore di Android si mostra senza_rete.html. Solo quando manca la connessione:
    una risposta di Jack con un errore (la password sbagliata e' una di queste) si vede come sempre."""
    prima = "        IconaAppPlugin.coloraDaMemoria(this);"
    assert testo.count(prima) == 1, "MainActivity: il punto dove si apre la finestra e' cambiato"
    testo = testo.replace(prima, """        getBridge().setWebViewClient(new com.getcapacitor.BridgeWebViewClient(getBridge()) {
            @Override
            public void onReceivedError(android.webkit.WebView vista, android.webkit.WebResourceRequest richiesta, android.webkit.WebResourceError errore) {
                super.onReceivedError(vista, richiesta, errore);
                if (richiesta.isForMainFrame()) senzaRete(vista, richiesta.getUrl().toString());
            }
        });
""" + prima)
    return testo[:testo.rindex("}")] + """
    private void senzaRete(android.webkit.WebView vista, String indirizzo) {
        try (java.io.InputStream file = getAssets().open("senza_rete.html"); java.util.Scanner tutto = new java.util.Scanner(file, "UTF-8").useDelimiter("\\\\A")) {
            String pagina = tutto.next().replace("\\"INDIRIZZO\\"", org.json.JSONObject.quote(indirizzo));  // quote scrive anche </ in modo innocuo
            vista.loadDataWithBaseURL(indirizzo, pagina, "text/html", "UTF-8", indirizzo);
        } catch (java.io.IOException e) {
            // senza la pagina resta quella di Android
        }
    }
}
"""


FIREBASE_GRADLE = """
// Notifiche di Jack anche ad app chiusa (mobile/prepara_android.py, JackMessaggi.java).
dependencies {
    implementation "com.google.firebase:firebase-messaging:23.4.1"
}
"""


def firebase() -> bool:
    """La libreria delle notifiche si aggiunge sempre; il collegamento al progetto Firebase di Jack solo se c'e'
    google-services.json (il modello di Capacitor applica da solo il plugin di Google quando il file c'e')."""
    gradle = ANDROID.parents[1] / "build.gradle"
    testo = gradle.read_text(encoding="utf-8")
    if "firebase-messaging" not in testo:
        gradle.write_text(testo + FIREBASE_GRADLE, encoding="utf-8")
    sorgente = MOBILE / "android-extra" / "google-services.json"
    if not sorgente.is_file():
        return False
    # Col file, il plugin di Google deve esserci davvero: se no l'app uscirebbe senza notifiche, in silenzio.
    radice = ANDROID.parents[2] / "build.gradle"
    assert "google-services" in radice.read_text(encoding="utf-8"), "build.gradle: manca il plugin google-services"
    assert "google-services.json" in testo, "app/build.gradle: Capacitor non applica piu' google-services da solo"
    shutil.copy(sorgente, ANDROID.parents[1] / "google-services.json")
    return True


FIRMA_GRADLE = """
// Firma fissa di Jack (mobile/prepara_android.py): ogni APK nuovo si installa sopra quello di prima.
android {
    signingConfigs {
        jack {
            storeFile file(System.getenv("JACK_FIRMA"))
            storePassword System.getenv("JACK_FIRMA_PASSWORD")
            keyAlias "jack"
            keyPassword System.getenv("JACK_FIRMA_PASSWORD")
            storeType "pkcs12"
        }
    }
    buildTypes {
        release {
            signingConfig signingConfigs.jack
        }
    }
}
"""


def firma() -> bool:
    """Con la chiave di Jack (dai segreti della CI) l'APK si firma sempre allo stesso modo."""
    chiave = os.environ.get("JACK_FIRMA", "")
    if not (chiave and Path(chiave).is_file() and os.environ.get("JACK_FIRMA_PASSWORD")):
        return False
    gradle = ANDROID.parents[1] / "build.gradle"
    testo = gradle.read_text(encoding="utf-8")
    if "signingConfigs.jack" not in testo:
        gradle.write_text(testo + FIRMA_GRADLE, encoding="utf-8")
    return True


def firma_a_casa() -> bool:
    """Senza la chiave nei segreti l'app esce non firmata e riceve la firma fissa sul PC di Lorenzo
    (scripts/firma_android.py): per chi la installa e' gia' un'app con la firma di Jack."""
    return os.environ.get("JACK_FIRMA_A_CASA") == "1"


def gradle_ufficiale() -> None:
    """Con l'impronta scritta accanto all'indirizzo, gradlew non fa partire un Gradle diverso da quello scelto."""
    scheda = ANDROID.parents[2] / "gradle" / "wrapper" / "gradle-wrapper.properties"
    testo = scheda.read_text(encoding="utf-8")
    assert f"distributionUrl={GRADLE}\n" in testo, "Capacitor vuole un altro Gradle: guarda GRADLE in mobile/prepara_android.py"
    if "distributionSha256Sum" not in testo:
        testo = testo.replace(f"distributionUrl={GRADLE}\n", f"distributionUrl={GRADLE}\ndistributionSha256Sum={GRADLE_IMPRONTA}\n")
        scheda.write_text(testo, encoding="utf-8", newline="\n")
    assert f"distributionSha256Sum={GRADLE_IMPRONTA}\n" in testo, "l'impronta di Gradle non e' quella scelta"


def main() -> None:
    gradle_ufficiale()
    ids = icone()
    versione = versione_icone()
    scrivi_mipmap(ids)
    aspetto()
    patch_manifest(ids, versione)
    firmata = firma() or firma_a_casa()
    notifiche = firebase()
    aggiungi_plugin(versione, firmata)
    (MOBILE / "versione-android.json").write_text(
        json.dumps({"versione": versione_app(), "firma": "jack" if firmata else "prova", "icone": versione}),
        encoding="utf-8")
    print(f"Android pronto: {len(ids)} icone, versione {versione_app()}, firma {'di Jack' if firmata else 'di prova'}, "
          f"notifiche ad app chiusa {'accese' if notifiche else 'spente (manca google-services.json)'}")


if __name__ == "__main__":
    main()
