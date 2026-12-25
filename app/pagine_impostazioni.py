"""«Impostazioni mouse», «le impostazioni del bluetooth», «Einstellungen Drucker»: la pagina giusta delle Impostazioni, aperta subito (25/12/2026).

Provando Jack con un'AI vera: pc_apri «Impostazioni mouse» rispondeva «su questo PC non c'e' un programma che si chiama cosi'», e Jack girava fra le pagine una alla volta.
Windows, Mac e i Linux con GNOME o KDE hanno un indirizzo per ogni pagina, uguale in tutte le lingue. Gira sul server (per Windows: vale anche con i programmi vecchi) e sul PC."""
from __future__ import annotations

import os
import re

from .quale_riga import liscio

_LE_IMPOSTAZIONI = re.compile(r"\b(?:impostazion[ei]|settings?|system preferences|preferenze(?: di sistema)?|opzioni|configurazion[ei]|einstellung(?:en)?|systemeinstellung(?:en)?|parametres?|reglages?|preferences|configuracion(?:es)?|ajustes?|definicoes|"
                              r"configuracoes|configuracao|pannello di controllo|control panel)\b")
# le parole con cui si chiama, la pagina di Windows, quella del Mac nuovo (dal 13), quella del Mac di prima, GNOME, KDE. L'ordine conta: «puntatore del mouse» prima di «mouse».
_PAGINE = (
    (r"touch ?pad|trackpad|tappetino", "devices-touchpad", "com.apple.Trackpad-Settings.extension", "com.apple.preference.trackpad", "mouse", "kcm_touchpad"),
    (r"(?:dimension\w*|grandezza|colore?|size|colou?r|gross\w*|taille|tamano|tamanho) \w* ?\w* ?(?:puntatore|cursore|freccia|pointer|cursor|zeiger|pointeur|puntero|ponteiro)", "easeofaccess-mousepointer", "com.apple.Accessibility-Settings.extension",
     "com.apple.preference.universalaccess", "universal-access", "kcm_cursortheme"),
    (r"mouse|maus|souris|raton|rato\b|puntatore|doppio clic\w*|double ?click", "mousetouchpad", "com.apple.Mouse-Settings.extension", "com.apple.preference.mouse", "mouse", "kcm_mouse"),
    (r"stampant\w*|scanner|printers?|drucker|imprimantes?|impresoras?|impressoras?", "printers", "com.apple.Print-Scan-Settings.extension", "com.apple.preference.printfax", "printers", "kcm_printer_manager"),
    (r"bluetooth", "bluetooth", "com.apple.BluetoothSettings", "com.apple.preferences.Bluetooth", "bluetooth", "kcm_bluetooth"),
    (r"vpn", "network-vpn", "com.apple.NetworkExtensionSettingsUI.NESettingsUIExtension", "com.apple.preference.network", "network", "kcm_networkmanagement"),
    (r"wi ?-?fi|wlan|senza fili|wireless", "network-wifi", "com.apple.wifi-settings-extension", "com.apple.preference.network", "wifi", "kcm_networkmanagement"),
    (r"hotspot", "network-mobilehotspot", "com.apple.Sharing-Settings.extension", "com.apple.preferences.sharing", "wifi", "kcm_networkmanagement"),
    (r"(?:modalita |modo )?aereo|airplane|flugmodus|avion", "network-airplanemode", "com.apple.wifi-settings-extension", "com.apple.preference.network", "wifi", "kcm_networkmanagement"),
    (r"rete|internet|network|netzwerk|reseau|red\b|rede\b|ethernet", "network-status", "com.apple.Network-Settings.extension", "com.apple.preference.network", "network", "kcm_networkmanagement"),
    (r"luce notturna|night ?light|night shift|nachtlicht|eclairage nocturne|luz nocturna|luz noturna", "nightlight", "com.apple.Displays-Settings.extension", "com.apple.preference.displays", "display", "kcm_nightlight"),
    (r"schermata di blocco|blocco schermo|lock ?screen|sperrbildschirm", "lockscreen", "com.apple.Lock-Screen-Settings.extension", "com.apple.preference.security", "background", "kcm_screenlocker"),
    (r"salvaschermo|screen ?saver", "lockscreen", "com.apple.ScreenSaver-Settings.extension", "com.apple.preference.desktopscreeneffect", "background", "kcm_screenlocker"),
    (r"(?:dimension\w*|grandezza) (?:de\w+ )?(?:test[oi]|caratter\w+|scritt\w+)|text size|testo piu grande|schriftgrosse|taille du texte|tamano del texto", "easeofaccess-display", "com.apple.Accessibility-Settings.extension", "com.apple.preference.universalaccess",
     "universal-access", "kcm_fonts"),
    (r"schermo|monitor|display|risoluzione|resolution|bildschirm|anzeige|ecran|affichage|pantalla|tela\b|ecra\b|luminosita|brightness", "display", "com.apple.Displays-Settings.extension", "com.apple.preference.displays", "display", "kcm_kscreen"),
    (r"microfono|microphone|mikrofon|micro\b", "privacy-microphone", "com.apple.preference.security?Privacy_Microphone", "com.apple.preference.security?Privacy_Microphone", "sound", "kcm_pulseaudio"),
    (r"fotocamera|webcam|camera\b|kamera|telecamera", "privacy-webcam", "com.apple.preference.security?Privacy_Camera", "com.apple.preference.security?Privacy_Camera", "privacy", "kcm_kscreen"),
    (r"audio|suono|suoni|volume|sound|ton\b|klang|\bson\b|sonido|som\b|altoparlant\w*|cuffie", "sound", "com.apple.Sound-Settings.extension", "com.apple.preference.sound", "sound", "kcm_pulseaudio"),
    (r"non disturbare|do not disturb|focus|concentrazione|nicht storen", "quiethours", "com.apple.Focus-Settings.extension", "com.apple.preference.notifications", "notifications", "kcm_notifications"),
    (r"notific\w*|notification\w*|benachrichtigung\w*", "notifications", "com.apple.Notifications-Settings.extension", "com.apple.preference.notifications", "notifications", "kcm_notifications"),
    (r"batteri\w*|risparmio energetico|battery|akku", "batterysaver", "com.apple.Battery-Settings.extension", "com.apple.preference.battery", "power", "kcm_powerdevilprofilesconfig"),
    (r"alimentazione|energia|sospensione|spegnimento|power|sleep|energie|veille|energy", "powersleep", "com.apple.Battery-Settings.extension", "com.apple.preference.battery", "power", "kcm_powerdevilprofilesconfig"),
    (r"archiviazione|spazio su disco|spazio|memoria di massa|storage|speicher|stockage|almacenamiento|armazenamento", "storagesense", "com.apple.settings.Storage", "com.apple.preference.storage", "info-overview", "kcm_about-distro"),
    (r"tastiera|digitazione|keyboard|typing|tastatur|clavier|teclado", "typing", "com.apple.Keyboard-Settings.extension", "com.apple.preference.keyboard", "keyboard", "kcm_keyboard"),
    (r"sfondo|wallpaper|background|hintergrund|fond d ecran|fondo de pantalla", "personalization-background", "com.apple.Wallpaper-Settings.extension", "com.apple.preference.desktopscreeneffect", "background", "kcm_wallpaper"),
    (r"barra delle applicazioni|taskbar|taskleiste|barre des taches|barra de tareas|barra de tarefas|dock\b", "taskbar", "com.apple.Desktop-Settings.extension", "com.apple.preference.dock", "multitasking", "kcm_kwinoptions"),
    (r"temi|tema|colori|aspetto|theme|colors|farben|design|apparence|couleurs|colores|apariencia|personalizzazione|personali[sz]ation", "personalization-colors", "com.apple.Appearance-Settings.extension", "com.apple.preference.general", "background",
     "kcm_lookandfeel"),
    (r"app predefinit\w*|programmi predefiniti|default apps?|standard ?apps|applications par defaut|aplicaciones predeterminadas", "defaultapps", "com.apple.Desktop-Settings.extension", "com.apple.preference.general", "default-apps", "kcm_componentchooser"),
    (r"app (?:di|all) avvio|programmi all avvio|avvio automatico|startup|autostart|login items|elementi login|demarrage|inicio automatico", "startupapps", "com.apple.LoginItems-Settings.extension", "com.apple.preferences.users", "applications", "kcm_autostart"),
    (r"app(?:licazioni)? (?:installate|e funzionalita)|installed apps|disinstall\w*|programmi|applicazioni|apps?\b|applications", "appsfeatures", "com.apple.settings.Storage", "com.apple.preference.general", "applications", "kcm_componentchooser"),
    (r"opzioni di accesso|accesso|pin\b|impronta|sign ?-?in|windows hello|anmeldeoptionen|touch ?id", "signinoptions", "com.apple.Touch-ID-Settings.extension", "com.apple.preferences.password", "user-accounts", "kcm_users"),
    (r"account|utent[ei]|users?|konten|benutzer|comptes|cuentas|contas", "yourinfo", "com.apple.Users-Groups-Settings.extension", "com.apple.preferences.users", "user-accounts", "kcm_users"),
    (r"data(?: e ora)?|ora\b|orologio|fuso orario|date|time ?zone|datum|uhrzeit|heure|fecha|hora", "dateandtime", "com.apple.Date-Time-Settings.extension", "com.apple.preference.datetime", "datetime", "kcm_clock"),
    (r"lingu[ae]|language|sprache|langue|idioma", "regionlanguage", "com.apple.Localization-Settings.extension", "com.apple.Localization", "region", "kcm_regionandlang"),
    (r"area geografica|region|paese", "regionformatting", "com.apple.Localization-Settings.extension", "com.apple.Localization", "region", "kcm_regionandlang"),
    (r"lente|magnifier|zoom", "easeofaccess-magnifier", "com.apple.Accessibility-Settings.extension", "com.apple.preference.universalaccess", "universal-access", "kcm_access"),
    (r"accessibilit\w*|barrierefreiheit|bedienungshilfen|ease of access", "easeofaccess", "com.apple.Accessibility-Settings.extension", "com.apple.preference.universalaccess", "universal-access", "kcm_access"),
    (r"posizione|location|standort|ubicacion|localizacao", "privacy-location", "com.apple.preference.security?Privacy_LocationServices", "com.apple.preference.security?Privacy_LocationServices", "privacy", "kcm_kscreen"),
    (r"privacy|sicurezza|security|datenschutz|confidentialite|privacidad", "privacy", "com.apple.settings.PrivacySecurity.extension", "com.apple.preference.security", "privacy", "kcm_recentFiles"),
    (r"aggiornament\w*|updates?|windows update|mises? a jour|actualizacion\w*|atualizacoes", "windowsupdate", "com.apple.Software-Update-Settings.extension", "com.apple.preferences.softwareupdate", "info-overview", "kcm_updates"),
    (r"ripristino|recovery|wiederherstellung", "recovery", "com.apple.Transfer-Reset-Settings.extension", "com.apple.preference.general", "info-overview", "kcm_about-distro"),
    (r"backup|copia di sicurezza", "backup", "com.apple.Time-Machine-Settings.extension", "com.apple.prefs.backup", "info-overview", "kcm_about-distro"),
    (r"appunti|clipboard", "clipboard", "com.apple.Keyboard-Settings.extension", "com.apple.preference.keyboard", "keyboard", "kcm_keyboard"),
    (r"desktop remoto|remote desktop", "remotedesktop", "com.apple.Sharing-Settings.extension", "com.apple.preferences.sharing", "sharing", "kcm_krdpserver"),
    (r"multitasking|finestre affiancate|snap", "multitasking", "com.apple.Desktop-Settings.extension", "com.apple.preference.dock", "multitasking", "kcm_kwinoptions"),
    (r"giochi|gaming|game ?mode", "gaming-gamemode", "com.apple.Game-Center-Settings.extension", "com.apple.preference.general", "applications", "kcm_gamecontroller"),
    (r"informazioni(?: sul (?:pc|sistema|computer))?|about|nome del pc|info\b", "about", "com.apple.SystemProfiler.AboutExtension", "com.apple.preference.general", "info-overview", "kcm_about-distro"),
)
_PAGINE = tuple((re.compile(rf"\b(?:{p})\b"), *resto) for p, *resto in _PAGINE)


def quale(cosa) -> tuple | None:
    """La riga della pagina chiesta, se si parla proprio delle Impostazioni e di una cosa sola."""
    testo = " ".join(re.sub(r"[^\w-]+", " ", liscio(str(cosa or "")[:160]).replace("'", " ")).split())
    if not testo or not _LE_IMPOSTAZIONI.search(testo):
        return None
    resto = " ".join(_LE_IMPOSTAZIONI.sub(" ", testo).split())
    if not resto:
        return None
    # «Impostazioni > Bluetooth e dispositivi > Mouse»: vale l'ultima detta
    trovate = [(m.start(), -i, r) for i, r in enumerate(_PAGINE) if (m := list(r[0].finditer(resto)) or None) and (m := m[-1])]
    if not trovate:
        return None
    strade = re.split(r"[>/→»]", str(cosa))
    if len(strade) > 1:
        ultima = " ".join(re.sub(r"[^\w-]+", " ", liscio(strade[-1]).replace("'", " ")).split())
        if giuste := [r for r in _PAGINE if r[0].search(ultima)]:
            return giuste[0]
    return max(trovate, key=lambda t: t[1])[2]


def windows(cosa) -> str:
    """«Impostazioni mouse» → «ms-settings:mousetouchpad». "" = non e' una pagina delle Impostazioni."""
    r = quale(cosa)
    return f"ms-settings:{r[1]}" if r else ""


def mac(cosa, versione: int = 13) -> str:
    r = quale(cosa)
    return f"x-apple.systempreferences:{r[2] if versione >= 13 else r[3]}" if r else ""


def linux(cosa, scrivania: str = "") -> list[str]:
    """Il comando che apre quella pagina. [] = qui non si sa."""
    r = quale(cosa)
    if not r:
        return []
    if scrivania == "kde":
        return ["systemsettings", r[5]]
    return ["gnome-control-center", r[4]] if scrivania in ("gnome", "") else ["cinnamon-settings", r[4]] if scrivania == "cinnamon" else []


def del_mac_e_linux(cosa: str) -> str:
    """Sul PC: apre quella pagina e dice quale. "" = non e' una pagina, o qui non si apre cosi'."""
    import shutil
    import subprocess
    import sys
    if not quale(cosa):
        return ""
    if sys.platform == "darwin":
        import platform
        numero = (platform.mac_ver()[0] or "13").split(".")[0]
        indirizzo = mac(cosa, int(numero) if numero.isdigit() else 13)
        return cosa if subprocess.run(["open", indirizzo], capture_output=True, timeout=10).returncode == 0 else ""
    from . import impostazioni_pc
    comando = linux(cosa, impostazioni_pc._scrivania())
    if os.name == "nt" or not comando:
        return ""
    if not shutil.which(comando[0]) and comando[0] == "systemsettings" and shutil.which("systemsettings5"):
        comando[0] = "systemsettings5"
    if not shutil.which(comando[0]):
        return ""
    from . import linux_programmi
    linux_programmi._parti(comando)
    return cosa
