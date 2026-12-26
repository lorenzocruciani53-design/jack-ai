"""I programmi di un Linux: quali ci sono, come si chiamano, come si aprono (23/12/2026). Lo usa app/linux.py.

Ogni programma ha una scheda (.desktop) con il nome in ogni lingua, il comando e di che genere e': vale per tutte le distribuzioni, e
anche per quelli presi da Flatpak e da Snap. «Calcolatrice», «blocco note», «esplora file» si cercano per genere: ogni Linux ha i suoi.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import programmi
from .mac import ErroreMac

_VISTI: dict = {"t": 0.0, "v": []}
_CHIAVE = threading.Lock()
# Come lo chiama l'utente -> il genere scritto nella scheda (le parole sono quelle di freedesktop.org).
GENERI = {
    "calcolatrice": "Calculator", "calculator": "Calculator", "calc": "Calculator", "blocco note": "TextEditor", "notepad": "TextEditor",
    "textedit": "TextEditor", "editor di testo": "TextEditor", "esplora file": "FileManager", "esplora risorse": "FileManager", "explorer": "FileManager",
    "finder": "FileManager", "gestore file": "FileManager", "file": "FileManager", "terminale": "TerminalEmulator", "terminal": "TerminalEmulator",
    "cmd": "TerminalEmulator", "powershell": "TerminalEmulator", "prompt dei comandi": "TerminalEmulator", "browser": "WebBrowser",
    "impostazioni": "DesktopSettings", "impostazioni di sistema": "DesktopSettings", "pannello di controllo": "DesktopSettings",
    "gestione attivita": "Monitor", "gestione attività": "Monitor", "task manager": "Monitor", "monitor di sistema": "Monitor", "taskmgr": "Monitor",
    "posta": "Email", "calendario": "Calendar", "foto": "Photography", "immagini": "Viewer", "musica": "Player", "paint": "RasterGraphics",
    "word": "WordProcessor", "excel": "Spreadsheet", "powerpoint": "Presentation", "mspaint": "RasterGraphics", "orologio": "Clock", "mappe": "Maps",
    "store": "PackageManager", "app store": "PackageManager", "microsoft store": "PackageManager",
}


def _cartelle() -> list[Path]:
    casa = Path.home()
    sue = os.environ.get("XDG_DATA_HOME") or casa / ".local/share"
    di_tutti = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    tutte = [sue, casa / ".local/share/flatpak/exports/share", *di_tutti, "/usr/local/share", "/usr/share", "/var/lib/flatpak/exports/share", "/var/lib/snapd/desktop"]
    return [Path(c) / "applications" for c in dict.fromkeys(str(c) for c in tutte if c)]


def _lingue() -> list[str]:
    scritte = os.environ.get("LANGUAGE") or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    fuori = []
    for l in scritte.split(":"):
        l = l.split(".")[0]
        fuori += [l, l.split("_")[0]]
    return [x for x in dict.fromkeys(fuori) if x and x != "C"]


def _scheda(file: Path) -> dict:
    """Le righe di «[Desktop Entry]»."""
    voci, dentro = {}, False
    for riga in file.read_text("utf-8", "replace").splitlines():
        if riga.startswith("["):
            if dentro:
                break
            dentro = riga.strip() == "[Desktop Entry]"
        elif dentro and "=" in riga and not riga.startswith("#"):
            chiave, valore = riga.split("=", 1)
            voci[chiave.strip()] = valore.strip()
    return voci


def tutti(forza: bool = False) -> list[dict]:
    """Ogni programma: {"nome", "inglese", "id" (la sua scheda), "comando", "classe", "generi", "terminale", "nascosto"}. Si ricordano 5 minuti."""
    with _CHIAVE:
        if _VISTI["v"] and not forza and time.monotonic() - _VISTI["t"] < 300:
            return _VISTI["v"]
        lingue, visti, fuori = _lingue(), set(), []
        qui = set((os.environ.get("XDG_CURRENT_DESKTOP") or "").split(":"))
        for cartella in _cartelle():
            try:
                file = sorted(cartella.rglob("*.desktop"))
            except OSError:
                continue
            for f in file:
                chi = str(f.relative_to(cartella)).replace("/", "-")
                if chi in visti:  # quella dell'utente vale piu' di quella del sistema
                    continue
                visti.add(chi)
                try:
                    v = _scheda(f)
                except OSError:
                    continue
                if v.get("Type", "Application") != "Application" or not v.get("Exec") or v.get("Hidden") == "true":
                    continue
                solo, mai = {x for x in v.get("OnlyShowIn", "").split(";") if x}, {x for x in v.get("NotShowIn", "").split(";") if x}
                if v.get("TryExec") and not shutil.which(v["TryExec"]):
                    continue
                fuori.append({"nome": next((v[f"Name[{l}]"] for l in lingue if v.get(f"Name[{l}]")), v.get("Name", "")), "inglese": v.get("Name", ""),
                              "id": str(f), "comando": v["Exec"], "classe": v.get("StartupWMClass", ""), "terminale": v.get("Terminal") == "true",
                              "generi": {x for x in v.get("Categories", "").split(";") if x},
                              "nascosto": v.get("NoDisplay") == "true" or bool(solo and qui and not solo & qui) or bool(mai & qui)})
        _VISTI.update(t=time.monotonic(), v=fuori)
        return fuori


def app_installate() -> list[dict]:
    """Quelle che si vedono nel menu: {"nome", "id"}."""
    return [{"nome": p["nome"], "id": p["id"]} for p in tutti() if not p["nascosto"] and p["nome"]]


def _pulito(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(t or "").lower())


def nome_di(classe: str, istanza: str = "") -> str:
    """Il nome del programma di una finestra, come lo chiama il menu («File», «Google Chrome»), dal nome interno che la finestra dichiara."""
    voluti = {_pulito(classe), _pulito(istanza)} - {""}
    if not voluti:
        return ""
    if re.search(r"(?i)^(google-chrome|chromium|microsoft-edge|firefox|org\.mozilla\.firefox|navigator|brave|opera|vivaldi)", classe or istanza):
        return _nome_browser(classe, istanza) or "Firefox"
    for dove in (lambda p: p["classe"], lambda p: Path(p["id"]).stem, lambda p: Path(p["id"]).stem.rsplit(".", 1)[-1], lambda p: p["inglese"],
                 lambda p: os.path.basename((p["comando"].split() or [""])[0].strip('"'))):
        for p in tutti():
            if _pulito(dove(p)) in voluti:
                return p["nome"]
    return re.sub(r"[-_]+", " ", classe.rsplit(".", 1)[-1] or istanza).strip()


# Per intero, o come ultimo pezzo di «org.gnome.Terminal»: «Mattermost», «Football» e «quartermaster» hanno dentro le stesse lettere.
_TERMINALE = re.compile(r"(?i)(?:^|\.)(?:(?:gnome|xfce4?|mate|lx|q|deepin|cosmic|x|ux|elementary|io\.elementary|root|cool-retro|u?rxvt|wez|blackbox|pantheon|roxterm|sakura|qterm|[a-z]{1,6})?[ ._-]?"
                        r"(?:term|terminal|xterm|terminal-emulator|terminal-server)|terminator|terminology|termite|console|konsole|kgx|guake|yakuake|tilda|blackbox|warp|dev\.warp\.warp|tabby|hyper|tilix|"
                        r"kitty|alacritty|ghostty|ptyxis|st|st-256color|foot|footclient|u?rxvt|sakura|roxterm|contour|rio|wezterm(?:-gui)?)$")


def terminale(classe: str) -> bool:
    """La finestra e' un terminale? Li' si incolla con ctrl+maiusc+v."""
    if _TERMINALE.search(str(classe or "")):
        return True
    return _del_genere(classe, "TerminalEmulator")


def _del_genere(classe: str, genere: str) -> bool:
    return bool(_pulito(classe)) and any(genere in p["generi"] and _pulito(classe) in (_pulito(p["classe"]), _pulito(Path(p["id"]).stem)) for p in tutti())


def fa_partire(classe: str) -> bool:
    """La casella che si apre con alt+f2 o alt+spazio (KDE, Xfce, MATE...): quello che ci si scrive parte come un comando. Anche dal menu delle app di KDE (plasmashell)."""
    return bool(re.search(r"(?i)krunner|plasmashell|appfinder|xfrun|gmrun|run-?dialog|ulauncher|\balbert\b|\b[rw]ofi\b|\bd?menu\b|synapse|kupfer|bemenu", classe))


def mostra_file(classe: str) -> bool:
    """La finestra e' un gestore di file (File, Dolphin, Nemo, Thunar...)? Li' un doppio clic puo' far partire un programma."""
    return bool(re.search(r"(?i)nautilus|\bdolphin\b(?!-emu)|\bnemo\b|thunar|\bcaja\b|pcmanfm|spacefm|doublecmd|krusader|konqueror|elementary\.files|cosmic-?files|dde-file|peony", classe)) or (
        _del_genere(classe, "FileManager"))


def un_clic_apre() -> bool:
    """Nel gestore dei file di KDE un clic solo puo' gia' aprire: nel Plasma 5 e' cosi' se l'utente non ha cambiato, dal 6 solo se l'ha scelto."""
    if "KDE" not in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
        return False
    try:
        scelte = (Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kdeglobals").read_text(encoding="utf-8", errors="replace")
    except OSError:
        scelte = ""
    detto = re.search(r"(?m)^SingleClick=(\w+)", scelte)
    return detto.group(1).lower() == "true" if detto else os.environ.get("KDE_SESSION_VERSION") == "5"


# ------------------------------------------------------------------ aprire

def ambiente() -> dict:
    """L'ambiente per un programma dell'utente. Quello di Jack, se Jack e' il programma compilato, ha dentro le sue librerie: agli altri farebbero male."""
    a = dict(os.environ)
    if getattr(sys, "frozen", False):
        for nome in ("LD_LIBRARY_PATH", "LD_PRELOAD", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "GIO_MODULE_DIR", "GDK_PIXBUF_MODULE_FILE", "GI_TYPELIB_PATH",
                     "GSETTINGS_SCHEMA_DIR", "FONTCONFIG_FILE", "PYTHONHOME", "PYTHONPATH"):
            prima = a.pop(nome + "_ORIG", None)
            a.pop(nome, None)
            if prima:
                a[nome] = prima
        dentro = getattr(sys, "_MEIPASS", "") or "\0"
        a["XDG_DATA_DIRS"] = ":".join(x for x in a.get("XDG_DATA_DIRS", "").split(":") if x and not x.startswith(dentro)) or "/usr/local/share:/usr/share"
    return a


_DICE_TUTTO = "--force-renderer-accessibility"


def _fatto_col_web(comando: list[str]) -> bool:
    """E' un browser della famiglia di Chrome, o un programma costruito cosi' (VS Code, Slack, Discord)? Su Linux dicono i loro pulsanti solo se glielo si chiede
    quando si aprono."""
    if os.path.basename(comando[0]) in ("flatpak", "snap", "env") or "/snap/" in comando[0]:
        return bool(re.search(r"(?i)chrom|brave|microsoft.?edge|vivaldi|opera|slack|discord|spotify|vscode|/code\b|teams|signal|whatsapp|zapzap|obsidian|electron", " ".join(comando)))
    vero = Path(os.path.realpath(shutil.which(comando[0]) or comando[0])).parent
    return any((c / f).exists() for c in (vero, vero.parent) for f in ("chrome_100_percent.pak", "resources.pak") if len(c.parts) > 2)


def _fatto_con(comando: list[str]) -> str:
    """Con che cosa e' fatto: «gtk», «qt6», «qt5», o vuoto se non si capisce. Lo dicono le librerie che il programma chiede."""
    try:
        with open(shutil.which(comando[0]) or comando[0], "rb") as f:
            dentro = f.read(30_000_000)
    except OSError:
        return ""
    return next((nome for segno, nome in ((b"libQt5", "qt5"), (b"libQt6", "qt6"), (b"libgtk-", "gtk"), (b"libadwaita", "gtk")) if segno in dentro), "")


def _per_i_vecchi(comando: list[str], suo: dict) -> dict:
    """Con lo schermo nuovo (Wayland) i programmi fatti con Qt 5 non dicono i loro pulsanti a nessuno: aperti sullo schermo di sempre, e trovando li' l'indirizzo
    dell'accessibilita', si'. Le loro finestre sono uguali (e' cosi' che Qt 5 si apre da solo su GNOME)."""
    from . import linux, linux_voci
    if not linux.wayland() or not suo.get("DISPLAY"):
        return suo
    fatto = _fatto_con(comando)
    if fatto not in ("gtk", "qt6"):
        linux_voci.lascia_indirizzo()
    return {**suo, "QT_QPA_PLATFORM": "xcb"} if fatto == "qt5" else suo


def _parti(comando: list[str]) -> None:
    web = _fatto_col_web(comando)
    if web and _DICE_TUTTO not in comando:
        comando = [*comando, _DICE_TUTTO]
    try:
        subprocess.Popen(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                         env=ambiente() if web else _per_i_vecchi(comando, ambiente()), cwd=str(Path.home()))
    except OSError as exc:
        raise ErroreMac(f"Non riesco ad aprire {os.path.basename(comando[0])} ({exc.strerror or exc}).") from None


def _di_terminale() -> list[str]:
    for nome in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "ptyxis", "kitty", "alacritty", "xterm"):
        if shutil.which(nome):
            return [nome, "--" if nome in ("gnome-terminal", "ptyxis") else "-e"]
    return []


def avvia(p: dict, cose: list[str] | None = None) -> None:
    """Apre un programma dalla sua scheda, con quello che deve aprire."""
    cose, comando = list(cose or []), []
    try:
        pezzi = shlex.split(p["comando"])
    except ValueError:
        pezzi = p["comando"].split()
    for pezzo in pezzi:
        if pezzo in ("%u", "%f"):
            comando += cose[:1]
        elif pezzo in ("%U", "%F"):
            comando += cose
        elif pezzo not in ("%i", "%c", "%k", "%d", "%D", "%n", "%N", "%v", "%m"):
            comando.append(re.sub(r"%[a-zA-Z]", "", pezzo).replace("%%", "%") if "%" in pezzo else pezzo)
    if cose and not any(c in comando for c in cose):
        comando += cose
    _parti([*(_di_terminale() if p["terminale"] else []), *comando])


def _predefinito(genere: str) -> dict | None:
    """Per file, browser e posta l'utente ne ha scelto uno: e' quello."""
    tipo = {"FileManager": "inode/directory", "WebBrowser": "x-scheme-handler/https", "Email": "x-scheme-handler/mailto", "TextEditor": "text/plain"}.get(genere)
    if not tipo or not shutil.which("xdg-mime"):
        return None
    try:
        r = subprocess.run(["xdg-mime", "query", "default", tipo], capture_output=True, text=True, timeout=5, env=ambiente(), stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    return next((p for p in tutti() if r.stdout.strip() and p["id"].endswith("/" + r.stdout.strip())), None)


def trova(nome: str) -> dict | None:
    """Il programma con quel nome (nella lingua dell'utente o in inglese), o quello del genere che chiede («calcolatrice»)."""
    cerca = _pulito(nome)
    if not cerca:
        return None
    visibili = [p for p in tutti() if not p["nascosto"]]
    for dove in (lambda p: p["nome"], lambda p: p["inglese"], lambda p: Path(p["id"]).stem, lambda p: Path(p["id"]).stem.rsplit(".", 1)[-1],
                 lambda p: os.path.basename((p["comando"].split() or [""])[0].strip('"'))):
        for p in visibili:
            if _pulito(dove(p)) == cerca:
                return p
    genere = GENERI.get(" ".join(nome.lower().split())) or GENERI.get(programmi.genere(nome))
    if not genere:
        return None
    suoi = [p for p in visibili if genere in p["generi"]]
    if genere == "DesktopSettings":  # quelle vere, non le finestrelle di una cosa sola
        capi = ("gnome-control-center", "org.gnome.Settings", "systemsettings", "cinnamon-settings", "xfce4-settings-manager", "mate-control-center", "lxqt-config")
        suoi = [p for p in tutti() if any(Path(p["id"]).stem.lower().endswith(c.lower()) for c in capi)] or suoi
    return _predefinito(genere) or (suoi or [None])[0]


def da_chiedere(nome: str) -> str:
    """Perche' aprirlo per nome vale un comando: «apri» = e' un terminale; «programma» = un comando che nel menu dei programmi non c'e' («reboot» riavvia
    subito). "" = un'app come le altre."""
    p = trova(nome.removesuffix(".desktop"))
    if p:
        return "apri" if "TerminalEmulator" in p["generi"] else ""
    return "programma" if re.fullmatch(r"[\w.+-]+", nome) and shutil.which(nome) else ""


def apri_app(nome: str) -> str | None:
    """Apre un programma per nome, e ritorna come si chiama; None = non c'e'."""
    p = trova(nome.removesuffix(".desktop"))
    if p:
        avvia(p)
        return p["nome"]
    comando = shutil.which(nome) if re.fullmatch(r"[\w.+-]+", nome) else None
    if comando:  # un programma senza scheda nel menu
        _parti([comando])
        return nome
    return None


def _nessuno_lo_apre(cosa: str) -> bool:
    """Per questo tipo di file la scrivania non ha nessun programma: lo dice lei (xdg-mime)."""
    if not os.path.isfile(cosa) or not shutil.which("xdg-mime"):
        return False
    try:
        chiede = lambda *a: subprocess.run(["xdg-mime", "query", *a], capture_output=True, text=True, timeout=5, env=ambiente()).stdout.strip()  # noqa: E731
        tipo = chiede("filetype", cosa)
        return bool(tipo) and not chiede("default", tipo)
    except (OSError, subprocess.SubprocessError):
        return False


def apri(cosa: str, app: str = "") -> None:
    """Un sito, un file, una cartella o la scheda di un programma, col programma predefinito (o con «app»)."""
    if app:
        lancia(app, [cosa])
        return
    if cosa.endswith(".desktop"):
        p = next((p for p in tutti() if p["id"] == cosa), None)
        if p:
            avvia(p)
            return
    for comando in (["xdg-open", cosa], ["gio", "open", cosa]):
        if not shutil.which(comando[0]):
            continue
        p = subprocess.Popen(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                             env=ambiente() if "://" in cosa else _per_i_vecchi(comando, ambiente()))
        try:
            if p.wait(4) == 0:
                return
        except subprocess.TimeoutExpired:  # e' rimasto acceso: e' il programma che si e' aperto
            return
    nessuna = " Qui non c'e' nessuna applicazione per questo tipo di file." if _nessuno_lo_apre(cosa) else ""
    raise ErroreMac(f"Non riesco ad aprire «{cosa}» su questo computer." + nessuna)


def nel_cestino(percorso) -> list[str]:
    """Il comando che butta un file. «gio» c'e' quasi ovunque; dove hanno installato solo KDE lo fa il suo."""
    if not shutil.which("gio") and (suo := next((c for c in ("kioclient", "kioclient6", "kioclient5") if shutil.which(c)), "")):
        return [suo, "--noninteractive", "move", str(percorso), "trash:/"]
    return ["gio", "trash", "--", str(percorso)]


def lancia(app: str, argomenti: list[str]) -> None:
    """Un programma coi suoi argomenti (Chrome con un profilo): il percorso del programma o la sua scheda."""
    p = next((p for p in tutti() if p["id"] == app), None) if app.endswith(".desktop") else None
    if p:
        avvia(p, argomenti)
    else:
        _parti([app, *argomenti])


# ------------------------------------------------------------------ Chrome e Edge

_BROWSER = {
    "chrome": (("google-chrome-stable", "~/.config/google-chrome"), ("google-chrome", "~/.config/google-chrome"),
               ("com.google.Chrome", "~/.var/app/com.google.Chrome/config/google-chrome"), ("chromium", "~/.config/chromium"),
               ("chromium", "~/snap/chromium/common/chromium"), ("chromium-browser", "~/.config/chromium"),
               ("org.chromium.Chromium", "~/.var/app/org.chromium.Chromium/config/chromium")),
    "edge": (("microsoft-edge-stable", "~/.config/microsoft-edge"), ("microsoft-edge", "~/.config/microsoft-edge"),
             ("com.microsoft.Edge", "~/.var/app/com.microsoft.Edge/config/microsoft-edge")),
}
# Gli altri browser: Jack non ne legge i profili, ma li riconosce e li apre. Come si chiamano -> il pezzo del loro nome interno.
_ALTRI = {"Firefox": "firefox", "Brave": "brave", "Opera": "opera", "Vivaldi": "vivaldi", "Chromium": "chromium", "Google Chrome": "chrome", "Microsoft Edge": "edge"}


def _dove(nome: str) -> str:
    for cartella in ("/var/lib/flatpak/exports/bin", os.path.expanduser("~/.local/share/flatpak/exports/bin"), "/snap/bin"):
        if os.access(os.path.join(cartella, nome), os.X_OK):
            return os.path.join(cartella, nome)
    return shutil.which(nome) or ""


def _coppia(browser: str) -> tuple[str, str]:
    """(il programma, la cartella coi profili) di Chrome (o Chromium) o di Edge: prima quello che l'utente ha gia' usato."""
    ci_sono = [(p, os.path.expanduser(c)) for nome, c in _BROWSER[browser] if (p := _dove(nome))]
    return next((x for x in ci_sono if os.path.isfile(os.path.join(x[1], "Local State"))), (ci_sono or [("", "")])[0])


def app_browser(browser: str) -> str:
    if browser in _BROWSER:
        return _coppia(browser)[0]
    return next((p["id"] for p in tutti() if "WebBrowser" in p["generi"] and _nome_browser(p["id"], p["classe"]).lower() == browser), "")


def _nome_browser(*nomi: str) -> str:
    """Lo stesso nome per tutti: per un Linux Firefox e' «Firefox Web Browser», per un altro «Navigatore web Firefox»."""
    t = " ".join(Path(str(n)).name for n in nomi).lower()
    return next((nome for nome, pezzo in _ALTRI.items() if pezzo in t), "")


def browser_predefinito() -> str:
    """«chrome», «edge», «firefox»... il browser che l'utente ha scelto; «altro» = uno che Jack non conosce per nome."""
    p = _predefinito("WebBrowser")
    if not p:
        return ""
    nome = _nome_browser(p["id"], p["classe"])
    return {"Google Chrome": "chrome", "Chromium": "chrome", "Microsoft Edge": "edge"}.get(nome, nome.lower()) or "altro"


def cartella_browser(browser: str) -> str:
    return _coppia(browser)[1] or os.path.expanduser(_BROWSER[browser][0][1])


class _NomeDelGenere(dict):
    """Per pc_chiudi: «calcolatrice» -> come si chiama la calcolatrice di questo Linux."""

    def get(self, nome, altro=None):
        p = trova(nome) if nome in GENERI or programmi.genere(nome) else None
        return p["nome"] if p else altro


APP_ITALIANE = _NomeDelGenere()
