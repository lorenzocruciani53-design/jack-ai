"""Prepara il progetto Android generato da Capacitor (lanciato dalla CI dopo `cap add android`).

- icona di Jack (atomo) al posto di quella predefinita di Capacitor;
- un'icona Home per ognuna di quelle in static/icons/app (activity-alias, una sola accesa);
- il plugin IconaApp, che le cambia su richiesta dalle Impostazioni.
Richiede Pillow.
"""
from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

MOBILE = Path(__file__).resolve().parent
RADICE = MOBILE.parent
ANDROID = MOBILE / "android" / "app" / "src" / "main"
ICONE = RADICE / "static" / "icons" / "app"
PACCHETTO = "com.lorenzocruciani.jack"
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
    # Microfono per la conversazione vocale, orario preciso per i promemoria.
    for permesso in ("RECORD_AUDIO", "MODIFY_AUDIO_SETTINGS", "USE_EXACT_ALARM"):
        riga = f'<uses-permission android:name="android.permission.{permesso}" />'
        if f"android.permission.{permesso}" not in testo:
            testo = testo.replace("<application", riga + "\n    <application", 1)
    manifest.write_text(testo, encoding="utf-8")


def aggiungi_plugin(versione: str) -> None:
    java = ANDROID / "java" / Path(*PACCHETTO.split("."))
    java.mkdir(parents=True, exist_ok=True)
    plugin = (MOBILE / "android-extra" / "IconaAppPlugin.java").read_text(encoding="utf-8")
    plugin = plugin.replace('".Icona_" + id)', f'".Icona_" + id + "_{versione}")')
    assert f"_{versione}" in plugin, "IconaAppPlugin: nome degli alias non trovato"
    plugin = plugin.replace('VERSIONE_ICONE = "sviluppo"', f'VERSIONE_ICONE = "{versione}"')
    assert f'VERSIONE_ICONE = "{versione}"' in plugin, "IconaAppPlugin: VERSIONE_ICONE non trovata"
    (java / "IconaAppPlugin.java").write_text(plugin, encoding="utf-8")
    (java / "MainActivity.java").write_text(
        f"""package {PACCHETTO};

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {{
    @Override
    public void onCreate(Bundle savedInstanceState) {{
        registerPlugin(IconaAppPlugin.class);
        super.onCreate(savedInstanceState);
    }}
}}
""",
        encoding="utf-8",
    )


def main() -> None:
    ids = icone()
    versione = versione_icone()
    scrivi_mipmap(ids)
    patch_manifest(ids, versione)
    aggiungi_plugin(versione)
    print(f"Android pronto: {len(ids)} icone")


if __name__ == "__main__":
    main()
