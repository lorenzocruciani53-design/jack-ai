"""Prepara Jack per il Play Store: la stessa app Android di mobile/, con le regole del negozio di Google.

L'app che si scarica dal sito resta quella di sempre (mobile/prepara_android.py) e qui non cambia. Questa e' diversa in poco:
- il progetto lo crea un Capacitor piu' nuovo (negozio/package.json), perche' il negozio vuole la versione di Android dell'anno;
- non si aggiorna da sola scaricando un file: gli aggiornamenti li da' il negozio, e altrimenti la rifiuterebbe;
- l'orario preciso dei promemoria si chiede all'utente (SCHEDULE_EXACT_ALARM): l'altro permesso e' solo per sveglie e calendari;
- ogni versione ha un numero piu' alto di quella prima (JACK_NUMERO);
- esce un .aab, il formato del negozio, da firmare a casa;
- ha un nome interno tutto suo (PACCHETTO), senza nomi di persone: dopo la prima pubblicazione non si cambia piu';
- si fa riconoscere da Jack (SEGNO, app/play_store.py): da quest'app non si compra niente, e i pulsanti per pagare non si vedono.

Si chiama due volte: «prepara_negozio.py config» prima di creare il progetto, e senza niente dopo.
Il resto (icone, avvio, pagina senza internet, notifiche, «Jack ti chiama», colori delle barre) e' lo stesso codice di mobile/.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
PACCHETTO = "space.jack.app"   # lo stesso di app/play_store.py (SCHEMA_NEGOZIO): con questo nome Chrome riapre l'app dopo un accesso
SEGNO = "JackNegozio"          # lo stesso di app/play_store.py


def configura() -> None:
    """La configurazione di mobile/, col nome interno e il segno del negozio. Va scritta prima che Capacitor crei il progetto."""
    dati = json.loads((QUI.parent / "mobile" / "capacitor.config.json").read_text(encoding="utf-8"))
    dati["appId"] = PACCHETTO
    dati["android"]["appendUserAgent"] = SEGNO
    (QUI / "capacitor.config.json").write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if sys.argv[1:] == ["config"]:   # qui le librerie delle icone non ci sono ancora
    configura()
    sys.exit()

sys.path.insert(0, str(QUI.parent / "mobile"))
import prepara_android as pa  # noqa: E402

NOME_DEL_SITO, pa.PACCHETTO = pa.PACCHETTO, PACCHETTO
pa.ANDROID = QUI / "android" / "app" / "src" / "main"
# Da https://gradle.org/release-checksums/, come in prepara_android.py: quello che vuole questo Capacitor.
pa.GRADLE = "https\\://services.gradle.org/distributions/gradle-8.14.3-all.zip"
pa.GRADLE_IMPRONTA = "ed1a8d686605fd7c23bdf62c7fc7add1c5b23b2bbc3721e661934ef4a4911d7c"


def senza(testo: str, inizio: str, fine: str) -> str:
    """Toglie il pezzo da «inizio» fino a «fine» (escluso). Se non lo trova si ferma: vuol dire che mobile/ e' cambiato."""
    a = testo.index(inizio)
    return testo[:a] + testo[testo.index(fine, a):]


def manifesto(testo: str) -> str:
    testo = re.sub(r'\s*<uses-permission android:name="android\.permission\.REQUEST_INSTALL_PACKAGES" />', "", testo)
    testo = testo.replace("android.permission.USE_EXACT_ALARM", "android.permission.SCHEDULE_EXACT_ALARM")
    testo, tolti = re.subn(r"\s*<provider\s[^>]*AggiornamentoFile.*?</provider>", "", testo, flags=re.S)
    assert tolti == 1, "AndroidManifest: il fornitore degli aggiornamenti non c'e' piu'"
    # Due volte lo stesso permesso (anche il modulo dei promemoria lo chiede) e' un avviso, non uno sbaglio: si tiene uno.
    riga = '<uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />'
    primo = testo.index(riga) + len(riga)
    return testo[:primo] + testo[primo:].replace(riga, "")


def componente(testo: str) -> str:
    """IconaApp senza la parte che scarica e installa l'app nuova."""
    testo = senza(testo, "    @PluginMethod\n    public void aggiorna(", "    @SuppressWarnings(\"deprecation\")\n    private static Signature[] firme(")
    testo = senza(testo, "    @SuppressWarnings(\"deprecation\")\n    private static Signature[] firme(", "    private SharedPreferences prefs()")
    testo = senza(testo, "    private static final String APK =", "    /** Le barre del telefono")
    testo, n = re.subn(r'FIRMA_APP = "\w+"', 'FIRMA_APP = "negozio"', testo)
    assert n == 1, "IconaAppPlugin: FIRMA_APP non trovata"
    for vietato in ("canRequestPackageInstalls", "package-archive", "releases/download"):
        assert vietato not in testo, f"IconaAppPlugin: resta «{vietato}»"
    return testo


def numero(testo: str) -> str:
    n = int(os.environ.get("JACK_NUMERO") or 1)
    testo, a = re.subn(r"versionCode\s*=?\s*\d+", f"versionCode {n}", testo, count=1)
    testo, b = re.subn(r'versionName\s*=?\s*"[^"]*"', f'versionName "1.{n}"', testo, count=1)
    assert a == b == 1, "app/build.gradle: numero di versione non trovato"
    return testo


def notifiche() -> bool:
    """Le notifiche ad app chiusa passano da Firebase, che conosce le app per nome interno: serve il file con dentro questo nome
    (negozio/google-services.json, o quello di mobile/ se li ha tutti e due). Con un file che non lo conosce l'app non si compila:
    si lascia fuori, e quelle notifiche restano spente."""
    accese, file = pa.firebase(), pa.ANDROID.parents[1] / "google-services.json"
    if (QUI / "google-services.json").is_file():
        shutil.copy(QUI / "google-services.json", file)
        accese = True
    if accese and PACCHETTO not in [c["client_info"]["android_client_info"]["package_name"] for c in json.loads(file.read_text(encoding="utf-8"))["client"]]:
        file.unlink()
        accese = False
    return accese


def cambia(file: Path, come) -> None:
    file.write_text(come(file.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


def main() -> None:
    pa.gradle_ufficiale()
    ids, versione = pa.icone(), pa.versione_icone()
    pa.scrivi_mipmap(ids)
    pa.aspetto()
    pa.patch_manifest(ids, versione)
    accese = notifiche()
    pa.aggiungi_plugin(versione)
    java = pa.ANDROID / "java" / Path(*pa.PACCHETTO.split("."))
    (java / "AggiornamentoFile.java").unlink()
    (pa.ANDROID / "res" / "xml" / "jack_aggiornamento.xml").unlink()
    cambia(java / "IconaAppPlugin.java", componente)
    for file in java.glob("*.java"):   # i file di mobile/ hanno il nome dell'app del sito
        cambia(file, lambda testo: testo.replace(NOME_DEL_SITO, PACCHETTO))
    cambia(pa.ANDROID / "AndroidManifest.xml", manifesto)
    cambia(pa.ANDROID.parents[1] / "build.gradle", numero)
    print(f"Jack per il negozio pronto: {len(ids)} icone, notifiche ad app chiusa {'accese' if accese else 'spente: Firebase non conosce ' + PACCHETTO}")


if __name__ == "__main__":
    main()
