"""Quale programma indica la guida (app/guida.py, app/guida_strade.py): quello per il suo computer o il suo telefono, della versione che ha detto, e non un plugin. E quando la pagina dice
davvero che il file arriva da solo (app/pc_guida.py). Con pagine finte e senza AI: non consuma niente.   python tests/test_guida_scarica.py"""
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN"):
    os.environ[nome] = ""

from app import guida as G, guida_strade as S, pc_guida as P  # noqa: E402
from sito_guida import Sito, link, puls  # noqa: E402

fatte, giuste = 0, 0


def ver(si, cosa_, visto=""):
    global fatte, giuste
    fatte, giuste = fatte + 1, giuste + bool(si)
    print(("OK   " if si else "FAIL ") + cosa_ + ("" if si else f"   -> {str(visto)[:900]}"))


def scarica(obiettivo, *cose, pc=("windows", ""), titolo="Scarica Verdolini", url="https://www.verdolini.it/scarica", utente=None):
    """Il primo passo che indica, e come finisce."""
    voci = [link("Aiuto"), *(x if isinstance(x, dict) else link(x) for x in cose)]
    s = Sito({"a": {"titolo": titolo, "url": url, "voci": voci, "va": {"*": "a", **{v["n"]: "a" for v in voci}}, "scarica": {v["n"]: "verdolini" for v in voci}, "pc": list(pc)}}, "a", utente=utente or {2: {"esito": "chiudi"}})
    return s, s.guida(G.Richiesta("guida", obiettivo, se_aperta=True))


MAC, WIN, ANDROID, IPHONE = "Scarica per Mac", "Scarica per Windows", "Scarica per Android", "Scarica per iPhone"
for ob in ("scaricare WhatsApp", "scaricare l'app di WhatsApp", "scaricare l'app di WhatsApp per il computer", "scaricare LibreOffice", "scaricare PDF24", "scaricare Photoshop", "scaricare un programma per montare i video", "scaricare il driver della stampante", "installare Apple Music"):
    for cose in ((MAC, WIN), (ANDROID, IPHONE, WIN), (MAC, "Scarica da Microsoft Store", ANDROID, IPHONE)):
        s, fine = scarica(ob, *cose)
        ver(s.grandi() == [f"Clicca «{WIN if WIN in cose else 'Scarica da Microsoft Store'}»"] and s.visti[0]["perche"] == "È quello per il tuo computer" and not s.chieste, f"«{ob}» su Windows, fra {', '.join(cose)}", (s.visti, fine))
for pc, atteso in ((("mac", "arm"), "Download for Mac – Apple Silicon"), (("mac", ""), "Download for Mac – Intel Chip"), (("linux", ""), "Download for Linux (.deb)")):
    s, fine = scarica("scaricare Docker Desktop", "Download for Windows – AMD64", "Download for Mac – Apple Silicon", "Download for Mac – Intel Chip", "Download for Linux (.deb)", pc=pc)
    ver(s.grandi() == [f"Clicca «{atteso}»"], f"{pc}: «{atteso}»", s.grandi())
s, fine = scarica("scaricare Android Studio", "Scarica Android Studio per Mac", "Scarica Android Studio per Windows")
ver(s.grandi() == ["Clicca «Scarica Android Studio per Windows»"], "Android Studio è un programma per il computer", (s.grandi(), fine))
s, fine = scarica("installare Zoom", link("Scarica il plugin per Outlook", file="msi"), link("Scarica Zoom Workplace per Windows (64-bit)", file="exe"), link("Zoom Rooms per Windows", file="exe"))
ver(s.visti and s.visti[0]["nome"].startswith("Scarica Zoom Workplace"), "Zoom, e non il plugin per Outlook", (s.grandi(), fine))
s, fine = scarica("scaricare il plugin di Zoom", link("Scarica Zoom Workplace per Windows (64-bit)", file="exe"), link("Scarica il plugin per Outlook", file="msi"))
ver(s.grandi() == ["Clicca «Scarica il plugin per Outlook»"], "…se il plugin non è proprio quello che vuole", (s.grandi(), fine))
s, fine = scarica("scaricare un libro", MAC, WIN, "App Store")
ver(not s.visti, "vuole un libro: «Scarica per Mac» e «App Store» sono un'altra cosa", (s.grandi(), fine))
s, fine = scarica("scaricare il manuale", "Scarica per Windows", "Scarica il manuale per Windows")
ver(s.grandi() == ["Clicca «Scarica il manuale per Windows»"], "…ma il manuale per Windows va bene", (s.grandi(), fine))

# ---- la versione che ha detto
RIGHE = [link("Download", g=f"Python {v}") for v in ("3.14.2", "3.13.11", "3.12.12", "3.12.11", "3.1.5")]
PAGINA = {"titolo": "Download Python", "url": "https://www.python.org/downloads/"}
for ob, quale in (("scaricare Python 3.12", 4), ("scaricare Python 3.1", 6), ("scaricare Python 3.12.11", 5)):
    s, fine = scarica(ob, *RIGHE, **PAGINA)
    ver(len(s.visti) == 1 and s.visti[0]["numero"] == quale, f"«{ob}»: la riga giusta, la più nuova di quella versione", (s.visti, fine))
s, fine = scarica("scaricare Python 3.12", puls("Download Python 3.14.2", file="exe"), puls("Download Python install manager", file="msix"), link("Older versions"), **PAGINA)
ver(not any("3.14" in x or "manager" in x for x in s.grandi()), "«Python 3.12»: il 3.14 no", (s.grandi(), fine))
s, fine = scarica("scaricare Python 3.12", link("Windows installer (32-bit)", file="exe"), link("Windows installer (64-bit)", file="exe"), link("macOS installer", file="pkg"), titolo="Python Release Python 3.12.10 | Python.org", url="https://www.python.org/downloads/release/python-31210/")
ver(s.grandi() == ["Clicca «Windows installer (64-bit)»"], "nella pagina del 3.12.10 il link non ripete la versione: va bene", (s.grandi(), fine))
for ob, atteso in (("scaricare VLC a 32 bit", "VLC win32"), ("scaricare VLC", "VLC win64")):
    s, fine = scarica(ob, link("VLC win32", file="exe"), link("VLC win64", file="exe"))
    ver(s.grandi() == [f"Clicca «{atteso}»"], f"«{ob}»: «{atteso}»", (s.grandi(), fine))
s, fine = scarica("scaricare VLC portable", link("VLC installer 64 bit", file="exe"), link("VLC portable 64 bit", file="exe"))
ver(s.grandi() == ["Clicca «VLC portable 64 bit»"], "«VLC portable»", (s.grandi(), fine))

# ---- «Download» del menu e quello della tabella, un riquadro intero per ogni sistema (7-zip.org, audacityteam.org, 27/12/2026)
MENU_7 = [link("Home", g="7z Format LZMA SDK Download FAQ"), link("7z Format"), link("Download", g="Home 7z Format LZMA SDK FAQ Support")]
s, fine = scarica("scaricare 7-Zip", *MENU_7, link("Download", g=".exe 64-bit x64 1.6 MB", file="exe"), link("Download", g=".exe 32-bit x86 1.3 MB", file="exe"), link("Download", g=".exe 64-bit ARM64 1.5 MB", file="exe"), titolo="7-Zip", url="https://www.7-zip.org/")
ver(len(s.visti) == 1 and s.visti[0]["numero"] == 5 and not s.chieste, "7-Zip: il file per il suo computer, e non il «Download» del menu che ha accanto «7z Format»", (s.visti, fine))
s = Sito({"a": {"titolo": "7-Zip", "url": "https://www.7-zip.org/", "voci": MENU_7, "va": {"Download": "b"}, "pc": ["windows", ""]},
          "b": {"titolo": "Download", "url": "https://www.7-zip.org/download.html", "voci": [link("Home"), link("Download", g=".exe 64-bit Windows x64 7-Zip installer for Windows", file="exe"), link("Download", g=".tar.xz 64-bit Linux x86-64", file="xz"), link("Download p7zip")], "va": {}, "scarica": {"Download": "7z"}, "pc": ["windows", ""]}}, "a")
fine = s.guida(G.Richiesta("guida", "scaricare 7-Zip", se_aperta=True))
ver([x["numero"] for x in s.visti] == [3, 2], "premuto «Download» nel menu, il file di dopo si chiama uguale e non è già premuto", (s.visti, fine))
AUDACITY = [link("Audacity 4"), link("Downloads", "sei qui"), link("Your system Windows x86_64 and ARM64 installers Download for Windows →", l="Windows"), link("macOS Universal DMG installer Download for macOS →", l="macOS"), link("Linux AppImage x86_64 Download for Linux →", l="Linux"), link("Link to Windows")]
s, fine = scarica("scaricare Audacity", *AUDACITY, titolo="Download Audacity | Windows, macOS and Linux", url="https://www.audacityteam.org/download/")
ver(len(s.visti) == 1 and s.visti[0]["numero"] == 4 and s.visti[0]["perche"] == "È quello per il tuo computer" and not s.chieste, "Audacity: il riquadro di Windows, e non «Audacity 4» del menu", (s.visti, fine))
s, fine = scarica("scaricare Audacity", *AUDACITY, pc=("mac", ""), titolo="Download Audacity | Windows, macOS and Linux", url="https://www.audacityteam.org/download/")
ver(len(s.visti) == 1 and s.visti[0]["numero"] == 5, "…e su un Mac quello per il Mac", (s.visti, fine))

# ---- il telefono
s = Sito({"a": {"titolo": "Scarica", "url": "https://www.verdolini.it/scarica", "voci": [link(ANDROID), link(IPHONE), link(WIN)], "pc": ["windows", ""], "va": {}},
          "b": {"titolo": "Verdolini", "url": "https://www.verdolini.it/telefono", "voci": [link("Scarica dall'App Store"), link("Scarica da Google Play"), link("Scarica per Windows")], "pc": ["windows", ""], "va": {"*": "c"}}, "c": {"titolo": "Verdolini", "voci": []}}, "a",
         utente={1: {"esito": "fatto", "quale": ANDROID, "altra": True, "va": "b"}, 3: {"esito": "chiudi"}})
fine = s.guida(G.Richiesta("guida", "scaricare l'app sul telefono", se_aperta=True))
ver(s.grandi()[:2] == ["Clicca quello del tuo telefono", "Clicca «Scarica da Google Play»"] and s.visti[0]["numeri"] == [1, 2], "che telefono ha lo dice lui, e poi si va avanti con quello", (s.grandi(), fine))
s, fine = scarica("scaricare l'app per Android", "App Store", "Google Play")
ver(s.grandi() == ["Clicca «Google Play»"], "per Android: Google Play", (s.grandi(), fine))
s, fine = scarica("scaricare l'app per iPhone", "Google Play", "App Store")
ver(s.grandi() == ["Clicca «App Store»"], "per iPhone: App Store", (s.grandi(), fine))
s, fine = scarica("scaricare l'app della banca", "Google Play", "App Store")
ver(not s.visti and fine.testo == "Questa app c'è solo per il telefono: cercala da lì, su App Store o Google Play." and not s.chieste, "un'app che c'è solo per il telefono: si dice", (s.grandi(), fine))
s, fine = scarica("scaricare l'app sul telefono", MAC, WIN)
ver(not s.visti, "sul telefono, e qui ci sono solo quelle per il computer: niente", (s.grandi(), fine))

# ---- le frasi: il nome, la versione e «sul telefono» restano
for frase, atteso in (("guidami a scaricare Python 3.12", ("scaricare Python 3.12", "https://www.python.org/downloads/")), ("guidami a scaricare Blender 4.2 LTS", ("scaricare Blender 4.2 LTS", "https://www.blender.org/download/")),
                      ("guidami a scaricare l'app di Verdolini sul telefono", ("scaricare l'app sul telefono", "")), ("guidami a scaricare Android Studio", ("scaricare Android Studio", "https://developer.android.com/studio")),
                      ("guidami a scaricare Photoshop", ("scaricare Photoshop", "https://www.adobe.com/it/products/photoshop.html")), ("guidami a scaricare Excel", ("scaricare Excel", "https://www.microsoft.com/it-it/microsoft-365/download-office")),
                      ("guidami a cambiare la password. Grazie.", ("cambiare la password", ""))):
    r = G.chiede(frase)
    ver(r and (r.obiettivo, r.url) == atteso, f"«{frase}»: {atteso}", r)
r = G.chiede("guidami a scaricare l'excel delle spese")
ver(not r or not r.url, "«l'excel delle spese» è un file suo, non un programma", r)
ver(all(u.startswith("https://") and " " not in u for _n, u in S._DA_SCARICARE.values()), "le pagine di chi fa i programmi sono tutte https", [u for _n, u in S._DA_SCARICARE.values() if not u.startswith("https://")])

# ---- «il download partirà a breve», e quello che gli somiglia
SI = ("Your download will begin shortly", "Your download should begin automatically", "If your download doesn't start, click here", "Your download will start in 5 seconds", "Il download dovrebbe iniziare automaticamente", "Il download partirà a breve", "Se il download non parte, clicca qui",
      "Il tuo download sta per iniziare", "Thanks for downloading! Your download is starting", "Il download è iniziato", "Downloading Verdolini Setup...", "Downloading Verdolini…", "Your download will start automatically. Not working? Try again", "Il download inizierà tra pochi secondi", "Download in corso",
      "Your download has started", "Il file si sta scaricando", "Grazie per aver scaricato Verdolini", "Your download is about to start", "Your download will be ready in a few seconds", "Votre téléchargement va commencer", "Ihr Download beginnt in Kürze", "La descarga comenzará en breve",
      "Thanks! Your download will start in few seconds... If not, click here.", "Your download will begin.", "Your download should start soon — if not, click the link")
NO = ("Download Verdolini to get started", "Download the app and start chatting", "Il download partirà quando premi «Scarica»", "Downloading apps from other sites can be risky", "Download starts at 9 euro", "Start your free download", "Your download is one click away", "Click Download to start",
      "Il download inizia dopo la registrazione", "Il download partirà automaticamente dopo aver premuto Accetto", "Accept the terms: your download will start automatically", "Click the button and the download will start", "Download for Windows will require 200 MB", "Premi Scarica: il download inizierà subito",
      "Before the download starts, choose your system", "The download will be about 500 MB", "Free download, should work on Windows 10 and 11", "Il download inizierà dopo aver accettato la licenza", "Downloading and installing software updates", "Once you click, your download will start automatically", "Il file parte dal nostro magazzino")
for x in SI:
    ver(P.parte_da_se(f"Verdolini\n{x}\nAssistenza"), f"arriva da solo: «{x}»")
for x in NO:
    ver(not P.parte_da_se(f"Verdolini\n{x}\nAssistenza"), f"non arriva da solo: «{x}»")
ver(not P.parte_da_se(""), "una pagina vuota non dice niente")

print(f"\n{giuste} su {fatte}")
sys.exit(giuste != fatte)
