"""Prepara Jack per il Play Store: la stessa app Android di mobile/, con le regole del negozio di Google.

L'app che si scarica dal sito resta quella di sempre (mobile/prepara_android.py) e qui non cambia. Questa e' diversa in poco:
- il progetto lo crea un Capacitor piu' nuovo (negozio/package.json), perche' il negozio vuole la versione di Android dell'anno;
- non si aggiorna da sola scaricando un file: gli aggiornamenti li da' il negozio, e altrimenti la rifiuterebbe;
- l'orario preciso dei promemoria si chiede all'utente (SCHEDULE_EXACT_ALARM): l'altro permesso e' solo per sveglie e calendari;
- ogni versione ha un numero piu' alto di quella prima (JACK_NUMERO);
- senza internet, alla prima apertura, c'e' una pagina di Jack con «Riprova» (senza_rete.html) e non quella d'errore di Android;
- esce un .aab, il formato del negozio, da firmare a casa.
Il resto (icone, notifiche, «Jack ti chiama», colori delle barre) e' lo stesso codice di mobile/.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / "mobile"))
import prepara_android as pa  # noqa: E402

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


def numero(testo: str) -> str:
    n = int(os.environ.get("JACK_NUMERO") or 1)
    testo, a = re.subn(r"versionCode\s*=?\s*\d+", f"versionCode {n}", testo, count=1)
    testo, b = re.subn(r'versionName\s*=?\s*"[^"]*"', f'versionName "1.{n}"', testo, count=1)
    assert a == b == 1, "app/build.gradle: numero di versione non trovato"
    return testo


def cambia(file: Path, come) -> None:
    file.write_text(come(file.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


def main() -> None:
    pa.gradle_ufficiale()
    ids, versione = pa.icone(), pa.versione_icone()
    pa.scrivi_mipmap(ids)
    pa.patch_manifest(ids, versione)
    notifiche = pa.firebase()
    pa.aggiungi_plugin(versione)
    java = pa.ANDROID / "java" / Path(*pa.PACCHETTO.split("."))
    (java / "AggiornamentoFile.java").unlink()
    (pa.ANDROID / "res" / "xml" / "jack_aggiornamento.xml").unlink()
    cambia(java / "IconaAppPlugin.java", componente)
    cambia(java / "MainActivity.java", finestra)
    (pa.ANDROID / "assets").mkdir(parents=True, exist_ok=True)
    (pa.ANDROID / "assets" / "senza_rete.html").write_bytes((QUI / "senza_rete.html").read_bytes())
    cambia(pa.ANDROID / "AndroidManifest.xml", manifesto)
    cambia(pa.ANDROID.parents[1] / "build.gradle", numero)
    print(f"Jack per il negozio pronto: {len(ids)} icone, notifiche ad app chiusa {'accese' if notifiche else 'spente'}")


if __name__ == "__main__":
    main()
