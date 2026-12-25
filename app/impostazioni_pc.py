"""Le impostazioni del computer che si chiedono piu' spesso, cambiate direttamente e poi rilette (24/12/2026).

«Metti il tema scuro», «metti questa foto come sfondo», «fai che lo schermo non si spenga mai»: Jack apriva le Impostazioni e si perdeva fra le pagine, o peggio
spegneva lo schermo subito e diceva «fatto». Qui le cambia come fa il sistema, in un attimo, e risponde solo con quello che ha riletto dopo.

- Tutti: tema chiaro o scuro, sfondo, dopo quanto si spegne lo schermo, dopo quanto si sospende il computer.
- Tutti: doppio clic, velocita' e grandezza della freccia, mouse per mancini, estensioni dei file, file nascosti (mouse_tastiera.py).
- Mac e Linux: anche volume, muto, luminosita', batteria, blocco e schermo spento (su Windows li fa da prima pc_strumenti).

Gira sul PC (pc_strumenti.sistema). Quello che su un computer non si puo' cambiare da qui lo dice, e dice dove si cambia: mai «fatto» senza averlo visto."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
SECONDI = 10


def _errore(testo: str):
    from .pc_strumenti import ErrorePC
    return ErrorePC(testo)


def _comando(*c: str, secondi: float = SECONDI) -> tuple[int, str]:
    """Un programma del sistema: (codice, quello che ha scritto). Se non c'e' il codice e' 127."""
    ambiente = {**os.environ, "LC_ALL": "C", "LANG": "C"}
    if not WINDOWS and not SU_MAC:
        try:
            from . import linux_programmi
            ambiente = {**linux_programmi.ambiente(), "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}
        except Exception:  # noqa: BLE001
            pass
    try:
        r = subprocess.run(c, capture_output=True, timeout=secondi, stdin=subprocess.DEVNULL, env=ambiente, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except FileNotFoundError:
        return 127, ""
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, str(exc)
    return r.returncode, (r.stdout or r.stderr).decode("utf-8", "replace").strip()


def _c_e(programma: str) -> bool:
    return bool(shutil.which(programma))


def _scrivania() -> str:
    """Che ambiente grafico ha questo Linux: gnome, kde, cinnamon, mate, xfce, o ""."""
    nome = (os.environ.get("XDG_CURRENT_DESKTOP", "") + ":" + os.environ.get("DESKTOP_SESSION", "")).lower()
    return next((v for k, v in (("cinnamon", "cinnamon"), ("mate", "mate"), ("xfce", "xfce"), ("kde", "kde"), ("plasma", "kde"), ("gnome", "gnome"), ("unity", "gnome"), ("ubuntu", "gnome"),
                                ("budgie", "gnome"), ("pantheon", "gnome")) if k in nome), "")


def _gs(schema: str, chiave: str, valore: str | None = None) -> str:
    """Le impostazioni di GNOME e parenti (gsettings): legge, o scrive e poi legge. "" = questa impostazione qui non c'e'."""
    if valore is not None:
        _comando("gsettings", "set", schema, chiave, valore)
    codice, testo = _comando("gsettings", "get", schema, chiave)
    return testo.strip().strip("'") if codice == 0 else ""


def _finche(prova, secondi: float = 2.0) -> bool:
    fine = time.monotonic() + secondi
    while not prova():
        if time.monotonic() > fine:
            return False
        time.sleep(0.15)
    return True


NON_QUI = "Su questo computer da qui non la so cambiare: apri le Impostazioni con pc_apri «Impostazioni» e fallo da li'."

# ------------------------------------------------------------------ tema chiaro o scuro

_SCURO = re.compile(r"(?i)scur|dark|nott|night|ner[oa]\b|oscur|sombre|escur|dunkel|donker|mørk|mörk|ciemn|т[её]мн|koyu|暗|深色|ダーク")
_CHIARO = re.compile(r"(?i)chiar|light|giorn|bianc|\bclar|clair|hell|licht|\blys|ljus|jasn|светл|açık|浅色|ライト")
_AL_CONTRARIO = re.compile(r"(?i)cambi|altro|contrari|invert|toggle|switch")
_PERSONALIZZA = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def _tema_adesso() -> bool | None:
    """True = scuro, False = chiaro, None = non si sa."""
    if WINDOWS:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _PERSONALIZZA) as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        except OSError:
            return False  # mai toccato: chiaro
    if SU_MAC:
        return "dark" in _comando("defaults", "read", "-g", "AppleInterfaceStyle")[1].lower()
    che = _scrivania()
    if che == "gnome":
        return _gs("org.gnome.desktop.interface", "color-scheme") == "prefer-dark" or _gs("org.gnome.desktop.interface", "gtk-theme").lower().endswith("-dark")
    if che == "kde":
        codice, testo = _comando("kreadconfig6" if _c_e("kreadconfig6") else "kreadconfig5", "--group", "General", "--key", "ColorScheme")
        return "dark" in testo.lower() if codice == 0 else None
    if che in ("cinnamon", "mate"):
        nome = _gs(f"org.{che}.desktop.interface", "gtk-theme") if che == "cinnamon" else _gs("org.mate.interface", "gtk-theme")
        return "dark" in nome.lower() if nome else None
    if che == "xfce":
        codice, testo = _comando("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName")
        return "dark" in testo.lower() if codice == 0 else None
    return None


def _tema_gemello(nome: str, scuro: bool) -> str:
    """Lo stesso tema nell'altra versione: «Yaru» e «Yaru-dark», «Mint-Y-Aqua» e «Mint-Y-Dark-Aqua». "" = non c'e'."""
    base = re.sub(r"(?i)-dark", "", nome)
    prove = [base + "-dark", base + "-Dark", re.sub(r"^((?:[^-]+-){1,2})", lambda m: m[1] + "Dark-", base, count=1), "Adwaita-dark"] if scuro else [base, "Adwaita"]
    cartelle = [Path("/usr/share/themes"), Path.home() / ".themes", Path.home() / ".local/share/themes"]
    return next((p for p in prove if any((d / p).is_dir() for d in cartelle)), "")


def _metti_tema(scuro: bool) -> None:
    if WINDOWS:
        import ctypes
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _PERSONALIZZA, 0, winreg.KEY_SET_VALUE) as k:
            for nome in ("AppsUseLightTheme", "SystemUsesLightTheme"):
                winreg.SetValueEx(k, nome, 0, winreg.REG_DWORD, 0 if scuro else 1)
        esito = ctypes.c_ulong()
        for messaggio, che in ((0x001A, "ImmersiveColorSet"), (0x031A, None)):  # le finestre aperte cambiano subito colore
            ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, messaggio, 0, che, 0x0002, 1500, ctypes.byref(esito))
        return
    if SU_MAC:
        from . import mac
        mac._osascript(f'tell application "System Events" to tell appearance preferences to set dark mode to {"true" if scuro else "false"}')
        return
    che = _scrivania()
    if che == "gnome":
        _gs("org.gnome.desktop.interface", "color-scheme", "prefer-dark" if scuro else "default")
        if (nome := _gs("org.gnome.desktop.interface", "gtk-theme")) and (altro := _tema_gemello(nome, scuro)) and altro != nome:
            _gs("org.gnome.desktop.interface", "gtk-theme", altro)
    elif che == "kde":
        _comando("plasma-apply-colorscheme", "BreezeDark" if scuro else "BreezeLight", secondi=20)
    elif che in ("cinnamon", "mate"):
        schema = "org.cinnamon.desktop.interface" if che == "cinnamon" else "org.mate.interface"
        if altro := _tema_gemello(_gs(schema, "gtk-theme"), scuro):
            _gs(schema, "gtk-theme", altro)
        _gs("org.x.apps.portal", "color-scheme", "prefer-dark" if scuro else "prefer-light")
    elif che == "xfce":
        if altro := _tema_gemello(_comando("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName")[1], scuro):
            _comando("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", altro)
    else:
        raise _errore(NON_QUI)


def tema(valore=None) -> dict:
    detto, prima = str(valore or "").strip(), _tema_adesso()
    come = lambda s: "scuro" if s else "chiaro"  # noqa: E731
    if not detto:
        return {"testo": "Il tema di questo computer non si legge." if prima is None else f"Il tema adesso e' {come(prima)}."}
    vuole = True if _SCURO.search(detto) else False if _CHIARO.search(detto) else (not prima if prima is not None and _AL_CONTRARIO.search(detto) else None)
    if vuole is None:
        raise _errore("Per il tema scrivi «scuro» o «chiaro».")
    if prima == vuole:
        return {"testo": f"Il tema era gia' {come(vuole)}: non ho cambiato niente."}
    _metti_tema(vuole)
    if not _finche(lambda: _tema_adesso() == vuole):
        raise _errore(f"Il computer non ha preso il tema {come(vuole)}. {NON_QUI}")
    return {"testo": f"Tema {come(vuole)} messo, riletto (prima era {come(prima) if prima is not None else 'un altro'}). Le finestre aperte cambiano da sole; qualche programma vecchio quando si riapre."}


# ------------------------------------------------------------------ sfondo

_FOTO = (".jpg", ".jpeg", ".png", ".bmp")
_DA_CONVERTIRE = (".webp", ".heic", ".heif", ".avif", ".tif", ".tiff", ".gif")


def _sfondo_adesso() -> str:
    if WINDOWS:
        import ctypes
        nome = ctypes.create_unicode_buffer(1024)
        ctypes.windll.user32.SystemParametersInfoW(0x0073, 1024, nome, 0)
        return nome.value
    if SU_MAC:
        return _comando("osascript", "-e", 'tell application "System Events" to get picture of current desktop')[1].strip()
    che = _scrivania()
    from urllib.parse import unquote
    if che in ("gnome", "cinnamon"):
        schema = "org.gnome.desktop.background" if che == "gnome" else "org.cinnamon.desktop.background"
        chiave = "picture-uri-dark" if che == "gnome" and _tema_adesso() and _gs(schema, "picture-uri-dark") else "picture-uri"
        return unquote(_gs(schema, chiave).removeprefix("file://"))
    if che == "mate":
        return _gs("org.mate.background", "picture-filename")
    if che == "xfce":
        prime = [r for r in _comando("xfconf-query", "-c", "xfce4-desktop", "-l")[1].splitlines() if r.endswith("last-image")]
        return _comando("xfconf-query", "-c", "xfce4-desktop", "-p", prime[0])[1] if prime else ""
    return ""


def _foto_detta(detto: str) -> Path:
    """La foto che dice l'utente: un percorso, o il nome («gatto.jpg», «la foto del mare») cercato nelle sue cartelle."""
    from . import file_pc
    intero = Path(os.path.expandvars(os.path.expanduser(detto.strip("\"'«»"))))
    if intero.is_absolute() and intero.is_file() and intero.suffix.lower() in (*_FOTO, *_DA_CONVERTIRE):
        return intero  # anche uno sfondo di Windows: si guarda soltanto
    try:
        p = file_pc._uno({"file": detto})
    except file_pc.Errore as exc:
        simili = file_pc.cerca({"cerca": re.sub(r"(?i)\.[a-z]{3,4}$", "", detto) + " foto", "tempo": 4})["testo"]
        raise _errore(f"{exc}" + ("" if simili.startswith("Nessun file") else f"\n{simili.splitlines()[0]}\n" + "\n".join(simili.splitlines()[1:9]))) from exc
    if p.suffix.lower() not in (*_FOTO, *_DA_CONVERTIRE):
        raise _errore(f"«{p.name}» non e' una foto.")
    return p


def _pronta(p: Path) -> Path:
    """Windows e gli altri vogliono jpg o png: le altre foto si copiano convertite nella cartella di Jack. Li' va anche una foto col percorso troppo lungo."""
    from .pc_strumenti import cartella_dati
    if p.suffix.lower() in _FOTO and len(str(p)) < 240:
        return p
    d = cartella_dati() / "sfondi"
    d.mkdir(parents=True, exist_ok=True)
    for vecchia in sorted(d.glob("sfondo-*"))[:-1]:
        vecchia.unlink(missing_ok=True)
    nuova = d / f"sfondo-{int(time.time())}{p.suffix.lower() if p.suffix.lower() in _FOTO else '.jpg'}"
    if p.suffix.lower() in _FOTO:
        shutil.copy2(p, nuova)
        return nuova
    try:
        from PIL import Image, ImageOps
        with Image.open(p) as i:
            ImageOps.exif_transpose(i).convert("RGB").save(nuova, "JPEG", quality=95)
    except Exception as exc:  # noqa: BLE001 - un formato che qui non si apre
        raise _errore(f"«{p.name}» e' una foto {p.suffix} che da qui non si riesce a usare come sfondo: serve una jpg o una png.") from exc
    return nuova


def sfondo(valore=None) -> dict:
    detto, prima = str(valore or "").strip(), _sfondo_adesso()
    if not detto:
        return {"testo": f"Lo sfondo adesso e' {prima}." if prima else "Lo sfondo adesso non e' una foto, o non si legge."}
    p = _pronta(_foto_detta(detto))
    if prima and _stessa(prima, p):
        return {"testo": f"Lo sfondo era gia' «{p.name}»."}
    che = _scrivania()
    if WINDOWS:
        import ctypes
        _niente_foto_del_giorno()
        ctypes.windll.user32.SystemParametersInfoW(20, 0, str(p), 3)
    elif SU_MAC:
        from . import mac
        mac._osascript(f'tell application "System Events" to tell every desktop to set picture to {mac._stringa_as(str(p))}')
    elif che == "gnome":
        for chiave in ("picture-uri", "picture-uri-dark"):
            _gs("org.gnome.desktop.background", chiave, p.as_uri())
    elif che == "cinnamon":
        _gs("org.cinnamon.desktop.background", "picture-uri", p.as_uri())
    elif che == "mate":
        _gs("org.mate.background", "picture-filename", str(p))
    elif che == "xfce":
        for r in _comando("xfconf-query", "-c", "xfce4-desktop", "-l")[1].splitlines():
            if r.endswith("last-image"):
                _comando("xfconf-query", "-c", "xfce4-desktop", "-p", r, "-s", str(p))
    elif che == "kde":
        codice, testo = _comando("plasma-apply-wallpaperimage", str(p), secondi=20)
        if codice:
            raise _errore(f"Il computer non ha messo lo sfondo ({testo[:100] or codice}). {NON_QUI}")
        return {"testo": f"Sfondo messo: «{p.name}» (il computer dice di si', ma questo sistema non lo fa rileggere)."}
    else:
        raise _errore(NON_QUI)
    if not _finche(lambda: _stessa(_sfondo_adesso(), p), 3):
        raise _errore(f"Il computer non ha preso «{p.name}» come sfondo. {NON_QUI}")
    return {"testo": f"Sfondo messo: «{p.name}», riletto." + (f" Quello di prima era {prima}: per rimetterlo usa quel percorso." if prima else "")}


def _stessa(a: str, b: Path) -> bool:
    try:
        return bool(a) and (Path(a) == b or os.path.samefile(a, b))
    except OSError:
        return False


def _niente_foto_del_giorno() -> None:
    """Con «Contenuti in evidenza» o la presentazione Windows rimetterebbe le sue foto: chi sceglie uno sfondo vuole quello."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Wallpapers", 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
            if winreg.QueryValueEx(k, "BackgroundType")[0] in (2, 3):
                winreg.SetValueEx(k, "BackgroundType", 0, winreg.REG_DWORD, 0)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\DesktopSpotlight\Settings", 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "EnabledState", 0, winreg.REG_DWORD, 0)
    except OSError:
        pass


# ------------------------------------------------------------------ dopo quanto si spegne lo schermo, o si sospende il computer

_MAI = re.compile(r"(?i)\bmai\b|never|nunca|jamais|\bnie\b|nooit|sempre acces|always|никогда|^0+(?:\s*min\w*)?$|disattiv|togli|\boff\b|\bno\b")
_IN_CARICA = re.compile(r"(?i)corrente|\bcarica\b|collegat|attaccat|spina|alimentator|\brete\b|plugged|\bac\b|charging")
_A_BATTERIA = re.compile(r"(?i)batteri|battery|\bdc\b|unplugged")
_CHE = {"schermo": ("monitor-timeout", "SUB_VIDEO", "VIDEOIDLE", "Lo schermo", "si spegne"), "pc": ("standby-timeout", "SUB_SLEEP", "STANDBYIDLE", "Il computer", "si sospende")}


_IN_CIFRE = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "otto": 8, "dieci": 10, "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "quarantacinque": 45, "sessanta": 60}


def minuti(valore) -> int:
    """«mai» -> 0, «10 minuti» -> 10, «mezz'ora» -> 30, «2 ore» -> 120, «un'ora e mezza» e «1h30» -> 90, «30 secondi» -> 1."""
    t = re.sub(r"\b(due|tre|quattro|cinque|sei|otto|dieci|quindici|venti|trenta|quaranta|quarantacinque|sessanta)\b", lambda m: str(_IN_CIFRE[m[1]]), str(valore or "").lower().replace(",", "."))
    if re.search(r"mezz['’ ]?\s?ora|half an hour|media hora|demi[- ]heure|halbe stunde", t):
        return 30
    if re.search(r"3 quarti d", t):
        return 45
    if m := re.search(r"(\d+)\s*(?:h|or[ae]|hours?|:)\s*(?:e\s*|and\s*)?(\d{1,2})\b", t):
        return max(1, min(5 * 60, int(m[1]) * 60 + int(m[2])))
    if m := re.search(r"(\d+|un['’]?|una|an)\s*(?:h\b|or[ae]|hours?)\s*(?:e\s*mezz|and a half|e un quarto)", t):
        return min(5 * 60, (int(m[1]) if m[1].isdigit() else 1) * 60 + (15 if "quarto" in t else 30))
    if m := re.search(r"(\d+)\s*(?:s|sec|second[iois]?|secondi|segundos?|sekunden?)\b", t):
        return max(1, round(int(m[1]) / 60))
    if re.search(r"un quarto d", t):
        return 15
    m = re.search(r"(\d+(?:\.\d+)?)\s*(h\b|or[ae]\b|hours?\b|hr)?", t)
    if m and float(m[1]) > 0:
        return max(1, min(5 * 60, round(float(m[1]) * (60 if m[2] else 1))))
    if re.search(r"\bun['’ ]?\s?ora\b|an hour", t):
        return 60
    if _MAI.search(t):
        return 0
    raise _errore("Di' dopo quanti minuti, oppure «mai» (es. «10», «mezz'ora», «mai in carica», «5 a batteria»).")


def _quanto(m: int) -> str:
    return "mai" if m <= 0 else "dopo 1 minuto" if m == 1 else f"dopo {m} minuti" if m < 60 or m % 60 else "dopo un'ora" if m == 60 else f"dopo {m // 60} ore"


def _tempi(che: str) -> tuple[int, int] | None:
    """(minuti in carica, minuti a batteria) di adesso, 0 = mai. None = non si legge."""
    _nome, gruppo, voce, *_ = _CHE[che]
    if WINDOWS:
        numeri = re.findall(r"0x([0-9a-fA-F]{8})\b", _comando("powercfg", "/query", "SCHEME_CURRENT", gruppo, voce)[1])
        return (round(int(numeri[-2], 16) / 60), round(int(numeri[-1], 16) / 60)) if len(numeri) >= 2 else None
    if SU_MAC:
        numeri = re.findall(rf"(?m)^\s*{'displaysleep' if che == 'schermo' else 'sleep'}\s+(\d+)", _comando("pmset", "-g", "custom")[1])
        return (int(numeri[-1]), int(numeri[0])) if numeri else None
    if _scrivania() not in ("gnome", "cinnamon"):
        return None
    casa = "gnome" if _scrivania() == "gnome" else "cinnamon"
    if che == "schermo":
        n = re.search(r"(\d+)\s*$", _gs(f"org.{casa}.desktop.session", "idle-delay"))
        return (round(int(n[1]) / 60),) * 2 if n else None
    energia, fuori = f"org.{casa}.settings-daemon.plugins.power", []
    for quando in ("ac", "battery"):
        n, tipo = re.search(r"(\d+)\s*$", _gs(energia, f"sleep-inactive-{quando}-timeout")), _gs(energia, f"sleep-inactive-{quando}-type")
        if not n:
            return None
        fuori.append(0 if tipo == "nothing" else round(int(n[1]) / 60))
    return tuple(fuori)


def _metti_tempi(che: str, carica: int | None, batteria: int | None) -> None:
    if WINDOWS:
        for quando, m in (("ac", carica), ("dc", batteria)):
            if m is not None:
                _comando("powercfg", "/change", f"{_CHE[che][0]}-{quando}", str(m))
        return
    casa = "gnome" if _scrivania() == "gnome" else "cinnamon"
    if che == "schermo":
        _gs(f"org.{casa}.desktop.session", "idle-delay", f"uint32 {(carica if carica is not None else batteria or 0) * 60}")
        return
    energia = f"org.{casa}.settings-daemon.plugins.power"
    for quando, m in (("ac", carica), ("battery", batteria)):
        if m is not None:
            _gs(energia, f"sleep-inactive-{quando}-type", "suspend" if m else "nothing")
            if m:
                _gs(energia, f"sleep-inactive-{quando}-timeout", str(m * 60))


_SVEGLIO: dict[str, subprocess.Popen] = {}   # sul Mac: tiene acceso lo schermo finche' Jack e' aperto


def _sul_mac(che: str, m: int) -> dict:
    """Sul Mac il tempo lo cambia solo un amministratore, con la password: «mai» si puo' lo stesso, finche' Jack e' aperto."""
    dove = "Impostazioni di Sistema › Schermata di blocco" if che == "schermo" else "Impostazioni di Sistema › Energia"
    if vecchio := _SVEGLIO.pop(che, None):
        vecchio.terminate()
    if m:
        raise _errore(f"Sul Mac questo tempo si cambia solo in {dove}: apri quella pagina (pc_apri «x-apple.systempreferences:com.apple.Lock-Screen-Settings.extension») e sceglilo li'.")
    _SVEGLIO[che] = subprocess.Popen(["caffeinate", "-d" if che == "schermo" else "-i", "-w", str(os.getpid())], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.3)
    if _SVEGLIO[che].poll() is not None:
        raise _errore(f"Il Mac non me lo lascia fare: si cambia in {dove}.")
    return {"testo": f"{_CHE[che][3]} del Mac adesso non {_CHE[che][4]} da solo, finche' Jack resta aperto. Per sempre si cambia in {dove}: li' il Mac vuole la password dell'utente."}


def dopo_quanto(che: str, valore=None) -> dict:
    """Dopo quanto si spegne lo schermo («schermo») o si sospende il computer («pc»): legge, o cambia e rilegge."""
    detto, prima = str(valore or "").strip(), _tempi(che)
    soggetto, verbo = _CHE[che][3:]

    def frase(t: tuple[int, int]) -> str:
        if t[0] == t[1]:
            return f"{verbo} da solo {_quanto(t[0])}" if t[0] else f"non {verbo} mai da solo"
        if all(t):
            return f"{verbo} da solo {_quanto(t[0])} in carica e {_quanto(t[1])} a batteria"
        return f"non {verbo} mai {'in carica' if not t[0] else 'a batteria'}, e {verbo} {_quanto(t[0] or t[1])} {'in carica' if t[0] else 'a batteria'}"
    if not detto:
        return {"testo": f"{soggetto} {frase(prima)}." if prima else "Questo tempo su questo computer non si legge."}
    m = minuti(detto)
    if SU_MAC:
        return _sul_mac(che, m)
    if prima is None:
        raise _errore(NON_QUI)
    solo_carica, solo_batteria = bool(_IN_CARICA.search(detto)), bool(_A_BATTERIA.search(detto))
    if solo_carica == solo_batteria or not WINDOWS and che == "schermo":  # GNOME per lo schermo ha un tempo solo
        solo_carica = solo_batteria = True
    vuole = (m if solo_carica else prima[0], m if solo_batteria else prima[1])
    if vuole == prima:
        return {"testo": f"Era gia' cosi': {soggetto.lower()} {frase(prima)}."}
    _metti_tempi(che, m if solo_carica else None, m if solo_batteria else None)
    if not _finche(lambda: _tempi(che) == vuole, 3):
        raise _errore(f"Il computer non l'ha cambiato ({soggetto.lower()} {frase(_tempi(che) or prima)}): forse lo decide chi amministra il computer. {NON_QUI}")
    return {"testo": f"{soggetto} adesso {frase(vuole)}, riletto (prima {frase(prima)})."}


# ------------------------------------------------------------------ Mac e Linux: volume, luminosita', batteria, blocco

def _volume_adesso() -> tuple[int, bool] | None:
    if SU_MAC:
        m = re.search(r"output volume:(\d+|missing value).*output muted:(\w+)", _comando("osascript", "-e", "get volume settings")[1])
        return (int(m[1]) if m[1].isdigit() else 0, m[2] == "true") if m else None
    if _c_e("pactl"):
        v, muto = re.search(r"(\d+)%", _comando("pactl", "get-sink-volume", "@DEFAULT_SINK@")[1]), _comando("pactl", "get-sink-mute", "@DEFAULT_SINK@")[1]
        if v:
            return int(v[1]), "yes" in muto.lower()
    if _c_e("wpctl") and (m := re.search(r"([\d.]+)(.*)", _comando("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")[1])):
        return round(float(m[1]) * 100), "MUTED" in m[2]
    if _c_e("amixer") and (m := re.search(r"\[(\d+)%\].*?\[(on|off)\]", _comando("amixer", "get", "Master")[1])):
        return int(m[1]), m[2] == "off"
    return None


def volume(valore=None, muto: bool | None = None) -> dict:
    from .pc_strumenti import _numero
    prima = _volume_adesso()
    if prima is None:
        raise _errore("L'audio di questo computer da qui non si lascia regolare: usa i suoi tasti del volume.")
    if muto is None and not str(valore if valore is not None else "").strip():
        return {"testo": f"Volume al {prima[0]}%" + (", ma l'audio e' muto." if prima[1] else "."), "valore": prima[0]}
    nuovo = _numero(valore, prima[0]) if muto is None else prima[0]
    zitto = bool(muto) if muto is not None else prima[1] and nuovo == 0
    if SU_MAC:
        _comando("osascript", "-e", f"set volume output muted {'true' if zitto else 'false'}" if muto is not None else f"set volume output volume {nuovo}{'' if zitto else ' without output muted'}")
    elif _c_e("pactl"):
        if muto is None:
            _comando("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{nuovo}%")
        _comando("pactl", "set-sink-mute", "@DEFAULT_SINK@", "1" if zitto else "0")
    elif _c_e("wpctl"):
        if muto is None:
            _comando("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{nuovo}%")
        _comando("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if zitto else "0")
    else:
        _comando("amixer", "set", "Master", *([f"{nuovo}%"] if muto is None else []), "mute" if zitto else "unmute")
    dopo = _volume_adesso() or prima
    if abs(dopo[0] - nuovo) > 4 or dopo[1] != zitto:
        raise _errore(f"Il computer non ha cambiato l'audio: e' al {dopo[0]}%" + (", muto." if dopo[1] else "."))
    if muto is not None:
        return {"testo": "Audio silenziato, riletto." if zitto else f"Audio riacceso, volume al {dopo[0]}%.", "valore": dopo[0]}
    return {"testo": f"Volume al {dopo[0]}%" + (f" (era al {prima[0]}%)" if prima[0] != dopo[0] else ", com'era gia'") + ".", "valore": dopo[0]}


_LUCE = ("org.gnome.SettingsDaemon.Power", "/org/gnome/SettingsDaemon/Power", "org.gnome.SettingsDaemon.Power.Screen")


def _luce_adesso() -> int | None:
    if _c_e("brightnessctl") and (m := re.search(r",(\d+)%,", _comando("brightnessctl", "-m", "-c", "backlight")[1])):
        return int(m[1])
    m = re.search(r"<(?:int32 )?(-?\d+)>", _comando("gdbus", "call", "--session", "--dest", _LUCE[0], "--object-path", _LUCE[1], "--method", "org.freedesktop.DBus.Properties.Get", _LUCE[2], "Brightness")[1])
    return int(m[1]) if m and int(m[1]) >= 0 else None


def luminosita(valore=None) -> dict:
    from .pc_strumenti import _numero
    vuota = valore is None or not str(valore).strip()
    if SU_MAC:
        if vuota:
            raise _errore("Il Mac non fa leggere la luminosita': posso solo alzarla o abbassarla.")
        from . import mac
        detto = str(valore).strip()
        passi = round((_numero(detto, 50) - 50) / 6.25) if detto.startswith(("+", "-")) or not re.search(r"\d", detto) else None
        tasti = [145] * 16 + [144] * round(_numero(detto) / 6.25) if passi is None else [144 if passi > 0 else 145] * abs(passi)
        mac._osascript('tell application "System Events"\n' + "\n".join(f"key code {t}" for t in tasti) + "\nend tell")
        return {"testo": "Luminosita' del Mac " + (f"portata a circa {_numero(detto)}%" if passi is None else "alzata" if passi > 0 else "abbassata") + " coi suoi tasti (il Mac non la fa rileggere)."}
    prima = _luce_adesso()
    if prima is None:
        raise _errore("Questo schermo non si lascia regolare da qui (succede coi monitor esterni): si cambia dai tasti del monitor.")
    if vuota:
        return {"testo": f"Luminosita' dello schermo: {prima}%.", "valore": prima}
    nuovo = max(1, _numero(valore, prima))
    if not (_c_e("brightnessctl") and _comando("brightnessctl", "-c", "backlight", "set", f"{nuovo}%")[0] == 0):
        _comando("gdbus", "call", "--session", "--dest", _LUCE[0], "--object-path", _LUCE[1], "--method", "org.freedesktop.DBus.Properties.Set", _LUCE[2], "Brightness", f"<int32 {nuovo}>")
    if not _finche(lambda: abs((_luce_adesso() or -9) - nuovo) <= 4):
        raise _errore(f"Il computer non ha cambiato la luminosita': e' al {_luce_adesso() or prima}%.")
    return {"testo": f"Luminosita' portata da {prima}% a {nuovo}%.", "valore": nuovo}


def batteria() -> dict:
    if SU_MAC:
        testo = _comando("pmset", "-g", "batt")[1]
        m = re.search(r"(\d+)%;\s*([\w ]+)", testo)
        if m:
            return {"testo": f"Batteria al {m[1]}%, " + ("in carica." if m[2].strip().startswith(("charg", "finishing", "charged", "AC")) else "a batteria."), "valore": int(m[1])}
    else:
        for d in sorted(Path("/sys/class/power_supply").glob("BAT*")):
            try:
                n, come = int((d / "capacity").read_text()), (d / "status").read_text().strip().lower()
            except (OSError, ValueError):
                continue
            return {"testo": f"Batteria al {n}%, " + ("a batteria." if come == "discharging" else "in carica."), "valore": n}
    return {"testo": "Questo computer non ha una batteria (e' collegato alla corrente)."}


def blocca() -> dict:
    if SU_MAC:
        from . import mac
        mac._osascript('tell application "System Events" to keystroke "q" using {command down, control down}')
        return {"testo": "Mac bloccato: per riaprirlo serve la password."}
    prove = (("gdbus", "call", "--session", "--dest", "org.gnome.ScreenSaver", "--object-path", "/org/gnome/ScreenSaver", "--method", "org.gnome.ScreenSaver.Lock"),
             ("cinnamon-screensaver-command", "--lock"), ("mate-screensaver-command", "--lock"), ("xflock4",), ("loginctl", "lock-session"), ("xdg-screensaver", "lock"))
    if any(_comando(*p)[0] == 0 for p in prove):
        return {"testo": "Computer bloccato: per riaprirlo serve la password."}
    raise _errore("Questo computer non si lascia bloccare da qui.")


def spegni_schermo() -> dict:
    prove = ((("pmset", "displaysleepnow"),) if SU_MAC else
             (("xset", "dpms", "force", "off"),) if os.environ.get("XDG_SESSION_TYPE") != "wayland" else
             (("busctl", "--user", "set-property", "org.gnome.Mutter.DisplayConfig", "/org/gnome/Mutter/DisplayConfig", "org.gnome.Mutter.DisplayConfig", "PowerSaveMode", "i", "1"),))
    if any(_comando(*p)[0] == 0 for p in prove):
        return {"testo": "Schermo spento adesso: si riaccende muovendo il mouse o premendo un tasto."}
    raise _errore("Lo schermo di questo computer non si lascia spegnere da qui.")


# ------------------------------------------------------------------ che computer e' (si legge e basta)
# «Quanto spazio libero ho sul disco C?»: Jack non lo sapeva leggere, e rispondeva «apri Esplora file e guarda» (24/12/2026, con un'AI vera).

def _byte(n: float) -> str:
    """Come lo scrive il sistema: per Windows un GB sono 1024 x 1024 x 1024 byte, per Mac e Linux un miliardo."""
    base, misure = 1024 if WINDOWS else 1000, ["byte", "KB", "MB", "GB", "TB", "PB"]
    while n >= base and len(misure) > 1:
        n, misure = n / base, misure[1:]
    decimali = 2 if misure[0] in ("TB", "PB") else 0 if n >= 100 or misure[0] == "byte" else 1
    return f"{n:.{decimali}f}".replace(".", ",").removesuffix(",0") + f" {misure[0]}"


def _dischi() -> list[tuple[str, str]]:
    """(come si chiama, dove): quelli del computer e quelli attaccati, non quelli di rete (se non rispondono si resta appesi)."""
    if WINDOWS:
        import ctypes
        k, lettere = ctypes.windll.kernel32, []
        presenti = k.GetLogicalDrives()
        for i in range(26):
            radice = f"{chr(65 + i)}:\\"
            if presenti >> i & 1 and k.GetDriveTypeW(radice) in (2, 3):
                nome = ctypes.create_unicode_buffer(64)
                k.GetVolumeInformationW(radice, nome, 64, None, None, None, None, 0)
                lettere.append((f"Disco {chr(65 + i)}" + (f" ({nome.value})" if nome.value else ""), radice))
        return lettere
    fuori, visti = [("Disco del computer", "/")], {os.stat("/").st_dev}
    for p in [Path.home(), *(x for g in ("/Volumes/*", f"/media/{os.environ.get('USER') or '*'}/*", f"/run/media/{os.environ.get('USER') or '*'}/*", "/mnt/*") for x in sorted(Path("/").glob(g[1:])))]:
        try:
            dove = os.stat(p).st_dev
        except OSError:
            continue
        if dove not in visti and p.is_dir():
            visti.add(dove)
            fuori.append((f"Disco «{p.name}»", str(p)))
    return fuori


def _liberi(dove: str) -> tuple[int, int]:
    """(liberi, in tutto). Sul Mac i liberi sono quelli che dice il Finder: conta anche lo spazio che il sistema svuota da solo quando serve."""
    u = shutil.disk_usage(dove)
    if SU_MAC:
        try:
            from Foundation import NSURL
            chiave = "NSURLVolumeAvailableCapacityForImportantUsageKey"
            valori, _ = NSURL.fileURLWithPath_(dove).resourceValuesForKeys_error_([chiave], None)
            if int(valori[chiave]) > 0:
                return int(valori[chiave]), u.total
        except Exception:  # noqa: BLE001 - vale il conto di prima
            pass
    return u.free, u.total


def disco(quale=None) -> dict:
    """Quanto spazio c'e' ancora, disco per disco. quale: «C», «D:»; vuoto = tutti."""
    lettera, righe, dischi = re.fullmatch(r"(?i)(?:disco )?([a-z]):?[\\/]?", str(quale or "").strip()), [], []
    for nome, dove in _dischi():
        if lettera and WINDOWS and dove[0].upper() != lettera[1].upper():
            continue
        try:
            liberi, tutti = _liberi(dove)
        except OSError:   # un lettore di schede vuoto
            continue
        if tutti:
            dischi.append({"nome": nome, "liberi": liberi, "tutti": tutti, "gb": round(liberi / (1024 if WINDOWS else 1000) ** 3, 2)})
            righe.append(f"{nome}: {_byte(liberi)} liberi su {_byte(tutti)}" + (", quasi pieno" if liberi < 0.1 * tutti else "") + ".")
    if not righe:
        raise _errore(f"Il disco {lettera[1].upper()} su questo computer non c'e'." if lettera else "Non riesco a leggere quanto spazio c'e'.")
    return {"testo": " ".join(righe), "dischi": dischi}


def _dal_registro(chiave: str, *nomi: str) -> str:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, chiave) as k:
            valori = []
            for n in nomi:
                try:
                    valori.append(" ".join(str(winreg.QueryValueEx(k, n)[0]).split()))
                except OSError:
                    pass
            return " ".join(dict.fromkeys(v for v in valori if v and not re.search(r"(?i)to be filled|system (?:manufacturer|product)|default string", v)))
    except OSError:
        return ""


def _memoria() -> tuple[int, int]:
    """(in tutto, libera adesso; 0 = non si sa)"""
    if WINDOWS:
        import ctypes

        class Stato(ctypes.Structure):
            _fields_ = [("lunga", ctypes.c_ulong), ("carico", ctypes.c_ulong), *((n, ctypes.c_ulonglong) for n in ("tutta", "libera", "a", "b", "c", "d", "e"))]
        s, montata = Stato(), ctypes.c_ulonglong()
        s.lunga = ctypes.sizeof(s)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        ha = ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(montata))   # 8 GB, e non i 7,7 che restano a Windows
        return (montata.value * 1024 if ha and montata.value else s.tutta), s.libera
    if SU_MAC:
        return int(_comando("sysctl", "-n", "hw.memsize")[1].strip() or 0), 0
    righe = dict(re.findall(r"(?m)^(MemTotal|MemAvailable):\s+(\d+)", Path("/proc/meminfo").read_text()))
    return int(righe.get("MemTotal", 0)) * 1024, int(righe.get("MemAvailable", 0)) * 1024


def _di_memoria(n: float) -> str:
    """La RAM si dice sempre com'e' venduta: 16 GB, anche su un Mac (17,2 miliardi di byte) e su Linux, che ne tiene da parte un po' (15,5)."""
    gb = n / 1024 ** 3
    tonda = next((t for t in (1, 2, 3, 4, 6, 8, 12, 16, 18, 20, 24, 32, 36, 40, 48, 64, 96, 128, 192, 256, 384, 512) if gb <= t <= gb * 1.09), 0)
    return f"{tonda or round(gb, 1):g} GB".replace(".", ",")


def _acceso_da() -> str:
    if WINDOWS:
        import ctypes
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
        secondi = ctypes.windll.kernel32.GetTickCount64() / 1000
    elif SU_MAC:
        m = re.search(r"sec = (\d+)", _comando("sysctl", "-n", "kern.boottime")[1])
        secondi = time.time() - int(m[1]) if m else 0
    else:
        secondi = float(Path("/proc/uptime").read_text().split()[0])
    giorni, ore, minuti = int(secondi // 86400), int(secondi % 86400 // 3600), int(secondi % 3600 // 60)
    parti = [f"{n} {uno if n == 1 else tanti}" for n, uno, tanti in ((giorni, "giorno", "giorni"), (ore, "ora", "ore"), (0 if giorni else minuti, "minuto", "minuti")) if n]
    return " e ".join(parti[:2]) or "meno di un minuto"


def _processore() -> str:
    if WINDOWS:
        nome = _dal_registro(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
    elif SU_MAC:
        nome = _comando("sysctl", "-n", "machdep.cpu.brand_string")[1].strip()
    else:
        m = re.search(r"(?m)^(?:model name|Model)\s*:\s*(.+)$", Path("/proc/cpuinfo").read_text(errors="replace"))
        nome = m[1].strip() if m else ""
    return re.sub(r"\s*(?:\((?:R|TM)\)|CPU\b|@.*)", "", nome) or "?"


def _video() -> str:
    if WINDOWS:
        base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        nomi = [_dal_registro(rf"{base}\{i:04d}", "DriverDesc") for i in range(4)]
    elif SU_MAC:
        nomi = re.findall(r"Chipset Model: (.+)", _comando("system_profiler", "SPDisplaysDataType")[1])
    else:
        nomi = re.findall(r"(?m)(?:VGA compatible controller|3D controller|Display controller): (.+)$", _comando("lspci")[1])
    return ", ".join(dict.fromkeys(re.sub(r"\((?:R|TM)\)", "", n).strip() for n in nomi if n and "Basic" not in n))


def _marca() -> str:
    if WINDOWS:
        return _dal_registro(r"HARDWARE\DESCRIPTION\System\BIOS", "SystemManufacturer", "SystemProductName")
    if SU_MAC:
        return "Apple " + _comando("sysctl", "-n", "hw.model")[1].strip()
    try:
        return " ".join((Path("/sys/class/dmi/id") / n).read_text().strip() for n in ("sys_vendor", "product_name"))
    except OSError:
        return ""


def _nome() -> str:
    """Come si chiama questo computer: quello che si legge nelle Impostazioni, e che chiede un tecnico."""
    import socket
    return (_comando("scutil", "--get", "ComputerName")[1].strip() if SU_MAC else "") or socket.gethostname()


def _versione() -> str:
    """«versione 23H2 (build 22631.4317)»: il nome da solo («Windows 11 Home») a un tecnico non basta."""
    if WINDOWS:
        import winreg
        chiave = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
        detta, build = _dal_registro(chiave, "DisplayVersion") or _dal_registro(chiave, "ReleaseId"), _dal_registro(chiave, "CurrentBuild")
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, chiave) as k:
                build += f".{int(winreg.QueryValueEx(k, 'UBR')[0])}" if build else ""
        except (OSError, ValueError):
            pass
        return ", ".join(x for x in (f"versione {detta}" if detta else "", f"build {build}" if build else "") if x)
    if SU_MAC:
        return f"build {b}" if (b := _comando("sw_vers", "-buildVersion")[1].strip()) else ""
    import platform
    return f"kernel {platform.release()}"


def _indirizzo_ip() -> str:
    """L'indirizzo nella rete di casa. Non manda niente: chiede solo da che parte si uscirebbe."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]


def _seriale() -> str:
    if WINDOWS:
        testo = _comando("powershell", "-NoProfile", "-NonInteractive", "-Command", "(Get-CimInstance Win32_BIOS).SerialNumber", secondi=20)[1]
    elif SU_MAC:
        testo = (re.search(r"Serial Number[^:\n]*:\s*(\S+)", _comando("system_profiler", "SPHardwareDataType", secondi=20)[1]) or ("", ""))[1]
    else:
        testo = Path("/sys/class/dmi/id/product_serial").read_text()   # di solito lo legge solo l'amministratore
    return "" if re.search(r"(?i)o\.?e\.?m|default|^\W*$|^0+$|none|to be filled", testo.strip()) else testo.strip().splitlines()[0]


def computer(che=None) -> dict:
    """Che computer e': nome, sistema, processore, memoria, scheda video, dischi, da quanto e' acceso. che: solo quelle cose («nome, sistema»); indirizzo IP e numero di serie solo se chiesti."""
    misure, dati = {}, {}

    def memoria() -> str:
        tutta, libera = _memoria()
        misure["ram"] = float(_di_memoria(tutta).split()[0].replace(",", "."))
        libera = round(libera / 1024 ** 3, 1)
        return f"Memoria (RAM): {_di_memoria(tutta)} in tutto" + (f", {libera:g} GB liberi in questo momento".replace(".", ",") if libera else "")

    def dischi() -> str:
        letti = disco()
        misure["dischi"] = letti["dischi"]
        return letti["testo"].rstrip(".")

    def sistema_() -> str:
        from . import sistema
        nome, _, lingua = sistema.descrivi().partition(", in ")
        dati["sistema"] = nome + (f", {v}" if (v := _versione()) else "")
        return "Sistema: " + dati["sistema"] + (f", in {lingua}" if lingua else "")

    def detto(quale: str, etichetta: str, leggi) -> str:
        dati[quale] = leggi()
        return f"{etichetta}: {dati[quale]}" if dati[quale] else ""
    chiesti = {x.strip() for x in str(che or "").lower().split(",")}
    pezzi = {"nome": lambda: detto("nome", "Nome del computer", _nome), "ip": lambda: detto("ip", "Indirizzo IP in questa rete", _indirizzo_ip), "seriale": lambda: detto("seriale", "Numero di serie", _seriale), "modello": lambda: _marca() and f"Computer: {_marca()}", "sistema": sistema_, "processore": lambda: f"Processore: {_processore()}", "ram": memoria,
             "video": lambda: (v := _video()) and f"Scheda video: {v}", "disco": dischi, "acceso": lambda: f"Acceso da {_acceso_da()}"}
    righe = []
    for nome, leggi in pezzi.items():
        if nome in chiesti or not chiesti & set(pezzi) and nome not in ("ip", "seriale"):
            try:
                righe.append(leggi())
            except Exception:  # noqa: BLE001 - quello che non si legge si salta
                pass
    if not any(righe):
        raise _errore("Questo da qui non riesco a leggerlo.")
    return {"testo": ". ".join(r for r in righe if r) + ".", **misure, **({"dati_pc": dati} if dati else {})}


# ------------------------------------------------------------------ smistamento

def nuova(cosa: str, valore=None) -> dict | None:
    """Le impostazioni che valgono su ogni computer. None = non e' una di queste."""
    if cosa == "disco":
        return disco(valore)
    if cosa == "computer":
        return computer(valore)
    if cosa == "tema":
        return tema(valore)
    if cosa == "sfondo":
        return sfondo(valore)
    if cosa in ("schermo_si_spegne", "pc_si_sospende"):
        return dopo_quanto("schermo" if cosa == "schermo_si_spegne" else "pc", valore)
    if cosa == "avvio":
        from . import da_soli
        return da_soli.avvio(valore)
    from . import mouse_tastiera
    if (sua := mouse_tastiera.quale(cosa, valore)) in mouse_tastiera.COSE:
        return mouse_tastiera.cambia(sua, valore)
    return None


def altrove(cosa: str, valore=None, muto: bool | None = None) -> dict | None:
    """Su Mac e Linux, quelle che su Windows fa pc_strumenti. None = non e' una di queste."""
    return {"volume": lambda: volume(valore, muto), "luminosita": lambda: luminosita(valore), "batteria": batteria, "blocca": blocca, "spegni_schermo": spegni_schermo}.get(cosa, lambda: None)()
