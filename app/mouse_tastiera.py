"""«Il doppio clic non mi riesce», «la freccia va troppo veloce», «sono mancino», «non vedo se e' un pdf o un jpg»: cambiate direttamente e poi rilette (25/12/2026).

Provando Jack con un'AI vera: «con il mouse il doppio clic non mi riesce quasi mai, ho le mani lente», e Jack girava nelle Impostazioni senza arrivarci. Sono le cose che chiede chi ha piu' bisogno
di una mano. Windows, Mac, GNOME, Cinnamon, MATE e Xfce; dove da qui non si puo', lo dice e dice quale pagina aprire.
Gira sul PC (impostazioni_pc.nuova); «pronta» gira sul server: la chiamata gia' scritta insieme alla richiesta."""
from __future__ import annotations

import json
import os
import re
import sys
import time

from .quale_riga import liscio

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
COSE = ("doppio_clic", "velocita_mouse", "mano_mouse", "grandezza_freccia", "estensioni_file", "file_nascosti", "cronologia_appunti")
_ALTRI_NOMI = {"doppioclic": "doppio_clic", "double_click": "doppio_clic", "velocita_doppio_clic": "doppio_clic", "velocita_del_doppio_clic": "doppio_clic", "mouse_doppio_clic": "doppio_clic",
               "velocita_puntatore": "velocita_mouse", "velocita_freccia": "velocita_mouse", "velocita_cursore": "velocita_mouse", "mouse_speed": "velocita_mouse", "velocita_del_mouse": "velocita_mouse", "puntatore": "velocita_mouse",
               "mancino": "mano_mouse", "pulsante_principale": "mano_mouse", "pulsanti_mouse": "mano_mouse", "mouse_mancino": "mano_mouse",
               "grandezza_puntatore": "grandezza_freccia", "dimensione_puntatore": "grandezza_freccia", "dimensione_cursore": "grandezza_freccia", "grandezza_cursore": "grandezza_freccia", "grandezza_mouse": "grandezza_freccia",
               "estensioni": "estensioni_file", "estensioni_dei_file": "estensioni_file", "nascosti": "file_nascosti", "mostra_file_nascosti": "file_nascosti", "mostra_estensioni": "estensioni_file",
               **dict.fromkeys(("appunti", "clipboard", "clipboard_history", "cronologia_copie", "cronologia_delle_copie", "cronologia_degli_appunti", "copia_incolla", "copie", "memoria_appunti", "storico_appunti"), "cronologia_appunti")}
_PIU = re.compile(r"(?i)(?:pi[uù]['’]?\s*(?:lent|tempo|lung|calm|piano)|lent|aspett|rallent|slow|longer|more time|langsam|länger|lentement|lent|despacio|devagar)")
_MENO = re.compile(r"(?i)(?:pi[uù]['’]?\s*(?:veloc|rapid|svelt|cort)|veloc|rapid|svelt|fast|quick|short|schnell|kürzer|vite|r[aá]pid)")
_NORMALE = re.compile(r"(?i)normal|predefinit|default|come prima|standard|origin")
_NO = re.compile(r"(?i)^\W*(?:no\b|nascond|togli|disattiv|spegn|off\b|false|hide|disable|0$|destr|right|rechts|droit|derech|direit)")
_ERA_WIN, _RAMO = r"Control Panel\Mouse", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"


def quale(cosa, valore="") -> str:
    """Il nome giusto dell'impostazione, anche detta in un altro modo («mouse» + «doppio clic piu' lento»). Se non e' una di queste torna com'era."""
    detta = "_".join(str(cosa or "").strip().lower().replace("à", "a").replace("'", " ").replace("-", " ").split())
    if detta in COSE:
        return detta
    if detta == "mouse":
        return "doppio_clic" if _DOPPIO.search(liscio(str(valore or ""))) else "mano_mouse" if _MANCINO.search(liscio(str(valore or ""))) else "velocita_mouse"
    return _ALTRI_NOMI.get(detta, str(cosa or ""))


def _errore(testo: str):
    from .pc_strumenti import ErrorePC
    return ErrorePC(testo)


# ---- leggere e scrivere, sistema per sistema

def _spi(azione: int, numero: int = 0, dove=None, salva: bool = False) -> bool:
    import ctypes
    return bool(ctypes.windll.user32.SystemParametersInfoW(azione, numero, dove, 3 if salva else 0))   # 3 = resta anche dopo, e i programmi lo sanno subito


def _gnome(chiave: str, valore: str | None = None) -> str:
    """GNOME, Cinnamon e MATE tengono il mouse nello stesso modo, con un nome diverso."""
    from . import impostazioni_pc
    for schema in {"cinnamon": ("org.cinnamon.desktop.peripherals.mouse", "org.gnome.desktop.peripherals.mouse"), "mate": ("org.mate.peripherals-mouse",)}.get(impostazioni_pc._scrivania(), ("org.gnome.desktop.peripherals.mouse",)):
        if (letto := impostazioni_pc._gs(schema, chiave, valore)) != "":
            return letto
    return ""


def _doppio_adesso() -> int | None:
    """Quanti millesimi di secondo si aspettano fra un clic e l'altro."""
    if WINDOWS:
        import ctypes
        return int(ctypes.windll.user32.GetDoubleClickTime())
    from . import impostazioni_pc
    if SU_MAC:
        codice, testo = impostazioni_pc._comando("defaults", "read", "-g", "com.apple.mouse.doubleClickThreshold")
        return round(float(testo) * 1000) if codice == 0 and re.fullmatch(r"\d+(?:\.\d+)?", testo) else 500
    if (t := _gnome("double-click")).lstrip("-").isdigit():
        return int(t)
    codice, testo = impostazioni_pc._comando("xfconf-query", "-c", "xsettings", "-p", "/Net/DoubleClickTime")
    return int(testo) if codice == 0 and testo.isdigit() else None


def _metti_doppio(ms: int) -> None:
    if WINDOWS:
        _spi(0x0020, ms, None, True)
        return
    from . import impostazioni_pc
    if SU_MAC:
        impostazioni_pc._comando("defaults", "write", "-g", "com.apple.mouse.doubleClickThreshold", "-float", f"{ms / 1000:.2f}")
    elif not _gnome("double-click", str(ms)):
        impostazioni_pc._comando("xfconf-query", "-c", "xsettings", "-p", "/Net/DoubleClickTime", "-n", "-t", "int", "-s", str(ms))


def _velocita_adesso() -> int | None:
    """Da 0 (lentissima) a 100."""
    if WINDOWS:
        import ctypes
        n = ctypes.c_int()
        return round((n.value - 1) * 100 / 19) if _spi(0x0070, 0, ctypes.byref(n)) else None
    from . import impostazioni_pc
    if SU_MAC:
        codice, testo = impostazioni_pc._comando("defaults", "read", "-g", "com.apple.mouse.scaling")
        return max(0, min(100, round(float(testo) * 100 / 3))) if codice == 0 and re.fullmatch(r"-?\d+(?:\.\d+)?", testo) else 33
    try:
        return round((float(_gnome("speed")) + 1) * 50)
    except ValueError:
        return None


def _metti_velocita(n: int) -> None:
    if WINDOWS:
        import ctypes
        _spi(0x0071, 0, ctypes.c_void_p(max(1, min(20, round(1 + n * 19 / 100)))), True)
        return
    from . import impostazioni_pc
    if SU_MAC:
        impostazioni_pc._comando("defaults", "write", "-g", "com.apple.mouse.scaling", "-float", f"{n * 3 / 100:.3f}")
    else:
        _gnome("speed", f"{n / 50 - 1:.2f}")


def _mancino_adesso() -> bool | None:
    if WINDOWS:
        import ctypes
        return bool(ctypes.windll.user32.GetSystemMetrics(23))
    from . import impostazioni_pc
    if SU_MAC:
        codice, testo = impostazioni_pc._comando("defaults", "read", "com.apple.driver.AppleBluetoothMultitouch.mouse", "MouseButtonMode")
        return False if codice else testo == "TwoButtonSwapped"
    t = _gnome("left-handed")
    return None if t == "" else t.strip() == "true"


def _metti_mancino(si: bool) -> None:
    if WINDOWS:
        _spi(0x0021, 1 if si else 0, None, True)
    elif not SU_MAC:
        _gnome("left-handed", "true" if si else "false")


_CURSORI, _ACCESSO = r"Control Panel\Cursors", r"Software\Microsoft\Accessibility"


def _freccia_adesso() -> int | None:
    """Quanto e' grande la freccia: 100 = la solita, 200 = il doppio."""
    from . import impostazioni_pc
    if WINDOWS:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CURSORI) as k:
                return round(int(winreg.QueryValueEx(k, "CursorBaseSize")[0]) * 100 / 32)
        except OSError:
            return 100
    if SU_MAC:
        codice, testo = impostazioni_pc._comando("defaults", "read", "com.apple.universalaccess", "mouseDriverCursorSize")
        return round(float(testo) * 100) if codice == 0 and re.fullmatch(r"\d+(?:\.\d+)?", testo) else 100
    for schema in ("org.cinnamon.desktop.interface", "org.mate.peripherals-mouse", "org.gnome.desktop.interface"):
        if (t := impostazioni_pc._gs(schema, "cursor-size")).isdigit():
            return round(int(t) * 100 / 24)
    return None


def _metti_freccia(n: int) -> None:
    from . import impostazioni_pc
    if WINDOWS:
        import ctypes
        import winreg
        punti = max(32, min(256, round(n * 32 / 100)))
        for ramo, nome, valore in ((_CURSORI, "CursorBaseSize", punti), (_ACCESSO, "CursorSize", max(1, min(15, round((punti - 32) / 16) + 1)))):
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, ramo, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, nome, 0, winreg.REG_DWORD, valore)
        _spi(0x2029, 0, ctypes.c_void_p(punti), False)   # la cambia subito, come il cursore delle Impostazioni (da Windows 10 del 2019)
    elif SU_MAC:
        impostazioni_pc._comando("defaults", "write", "com.apple.universalaccess", "mouseDriverCursorSize", "-float", f"{n / 100:.2f}")
    else:
        for schema in ("org.cinnamon.desktop.interface", "org.mate.peripherals-mouse", "org.gnome.desktop.interface"):
            if impostazioni_pc._gs(schema, "cursor-size", str(round(n * 24 / 100))):
                return


def _esplora(nome: str, valore: int | None = None) -> int | None:
    import winreg
    if valore is not None:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RAMO, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, nome, 0, winreg.REG_DWORD, valore)
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x1000, None, None)
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ShellState", 2, 500, None)
        for h in _finestre_di_esplora():   # quelle gia' aperte si aggiornano, come con F5
            ctypes.windll.user32.PostMessageW(ctypes.c_void_p(h), 0x0111, 41504, 0)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RAMO) as k:
            return int(winreg.QueryValueEx(k, nome)[0])
    except OSError:
        return None


def _finestre_di_esplora() -> list[int]:
    import ctypes
    from ctypes import wintypes
    trovate, nome = [], ctypes.create_unicode_buffer(64)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(h, _):
        ctypes.windll.user32.GetClassNameW(h, nome, 64)
        if nome.value == "CabinetWClass":
            trovate.append(int(h))
        return True
    ctypes.windll.user32.EnumWindows(una, 0)
    return trovate[:20]


def _si_vedono(che: str) -> bool | None:
    """Le estensioni dei nomi («.pdf»), o i file nascosti."""
    if WINDOWS:
        n = _esplora("HideFileExt" if che == "estensioni_file" else "Hidden")
        return (n == 0) if che == "estensioni_file" else (n == 1)
    from . import impostazioni_pc
    if SU_MAC:
        dove = ("NSGlobalDomain", "AppleShowAllExtensions") if che == "estensioni_file" else ("com.apple.finder", "AppleShowAllFiles")
        codice, testo = impostazioni_pc._comando("defaults", "read", *dove)
        return codice == 0 and testo.lower() in ("1", "true", "yes")
    if che == "estensioni_file":
        return True   # qui si vedono sempre
    t = impostazioni_pc._gs("org.gnome.nautilus.preferences", "show-hidden-files") or impostazioni_pc._gs("org.nemo.preferences", "show-hidden-files")
    return None if t == "" else t.strip() == "true"


def _mostra(che: str, si: bool) -> None:
    if WINDOWS:
        _esplora(*(("HideFileExt", 0 if si else 1) if che == "estensioni_file" else ("Hidden", 1 if si else 2)))
        return
    from . import impostazioni_pc
    if SU_MAC:
        dove = ("NSGlobalDomain", "AppleShowAllExtensions") if che == "estensioni_file" else ("com.apple.finder", "AppleShowAllFiles")
        impostazioni_pc._comando("defaults", "write", *dove, "-bool", "true" if si else "false")
        impostazioni_pc._comando("killall", "Finder")   # si riapre da solo, con le stesse cartelle
    elif che == "file_nascosti":
        if not impostazioni_pc._gs("org.gnome.nautilus.preferences", "show-hidden-files", "true" if si else "false"):
            impostazioni_pc._gs("org.nemo.preferences", "show-hidden-files", "true" if si else "false")


_COPIATI = r"Software\Microsoft\Clipboard"


def _si_ricorda() -> bool:
    """Windows tiene anche le cose copiate prima (tasto Windows + V)?"""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _COPIATI) as k:
            return int(winreg.QueryValueEx(k, "EnableClipboardHistory")[0]) == 1
    except (OSError, ValueError):
        return False


def _vietata() -> bool:
    """In un'azienda la puo' aver spenta chi gestisce i computer: allora scriverla non serve."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\System") as k:
            return int(winreg.QueryValueEx(k, "AllowClipboardHistory")[0]) == 0
    except (OSError, ValueError):
        return False


def _ricordati(si: bool) -> None:
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _COPIATI, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "EnableClipboardHistory", 0, winreg.REG_DWORD, 1 if si else 0)


def _dove_altrove() -> str:
    if SU_MAC:
        import platform
        nuovo = (platform.mac_ver()[0] or "0").split(".")[0]
        return ("Su questo Mac le cose copiate prima si ritrovano in Spotlight: cmd + spazio, poi cmd + 4; la prima volta chiede di accenderlo." if nuovo.isdigit() and int(nuovo) >= 26
                else "Questo Mac tiene solo l'ultima cosa copiata, e non c'e' un'impostazione per cambiarlo: serve un programma apposta, per esempio Maccy, che e' gratuito.")
    from . import impostazioni_pc
    return ("KDE se le ricorda gia': tasto Windows + V." if "kde" in impostazioni_pc._scrivania() or "plasma" in impostazioni_pc._scrivania()
            else "Questa scrivania tiene solo l'ultima cosa copiata, e non c'e' un'impostazione per cambiarlo: serve un programma apposta, per esempio CopyQ, che e' gratuito.")


# ---- quello che si chiede

def _dopo(prova, voluto, secondi: float = 1.5):
    """Riletto finche' e' come voluto, o e' passato il tempo."""
    fine = time.monotonic() + secondi
    while (letto := prova()) != voluto and time.monotonic() < fine:
        time.sleep(0.1)
    return letto


def _quale_numero(valore, adesso: int, passo: int, minimo: int, massimo: int, normale: int, piu_e_meno: int) -> int:
    """«piu' lento», «+20», «700», «normale»: il numero nuovo. «piu_e_meno» = da che parte sta «piu' lento»."""
    v = str(valore or "").strip()
    if _NORMALE.search(v):
        return normale
    m = re.search(r"([+-])?\s*(\d{1,5}(?:[.,]\d+)?)\s*(sec\w*|s\b|ms|mill\w*|%)?", v)
    if m:
        n = float(m[2].replace(",", "."))
        n = n * 1000 if m[3] and m[3].startswith("s") else n
        return max(minimo, min(massimo, round(adesso + (n if m[1] == "+" else -n) if m[1] else n)))
    molto = 2 if re.search(r"(?i)molt|tant|parecch|much|a lot|viel|beaucoup|mucho|muito|massimo|max", v) else 1
    if _PIU.search(v):
        return max(minimo, min(massimo, adesso + piu_e_meno * passo * molto))
    if _MENO.search(v):
        return max(minimo, min(massimo, adesso - piu_e_meno * passo * molto))
    raise _errore("Che valore? Per esempio «piu' lento», «piu' veloce», «normale» o un numero.")


def _pagina(quale: str = "mouse") -> str:
    return f"Da qui su questo computer non si cambia: apri la pagina con pc_apri «Impostazioni {quale}» e fallo da li'."


def cambia(cosa: str, valore=None) -> dict:
    v = str(valore if valore is not None else "").strip()
    if cosa == "doppio_clic":
        ora = _doppio_adesso()
        if ora is None:
            raise _errore(_pagina())
        if not v:
            return {"testo": f"Fra i due clic di un doppio clic il computer aspetta fino a {ora} millesimi di secondo (di solito 500).", "ora": ora}
        voluto = _quale_numero(v, ora, 300, 200, 900 if WINDOWS else 2000, 500, 1)
        _metti_doppio(voluto)
        letto = _dopo(_doppio_adesso, voluto)
        if letto != voluto:
            raise _errore(f"Il doppio clic e' rimasto a {letto} millesimi. {_pagina()}")
        if voluto == ora:
            return {"testo": f"Il doppio clic era gia' cosi': {ora} millesimi di secondo" + (", il piu' lento che si puo'." if voluto >= (900 if WINDOWS else 2000) else "."), "ora": ora}
        return {"testo": f"Fatto: adesso fra un clic e l'altro il computer aspetta fino a {letto} millesimi di secondo (prima {ora}), quindi il doppio clic si puo' fare piu' {'piano' if letto > ora else 'in fretta'}. "
                         + ("Vale da adesso, in tutti i programmi." if not SU_MAC else "Sul Mac vale del tutto dalla prossima volta che si entra nell'account."), "ora": letto, "prima": ora}
    if cosa == "velocita_mouse":
        ora = _velocita_adesso()
        if ora is None:
            raise _errore(_pagina())
        if not v:
            return {"testo": f"La freccia del mouse va a velocita' {ora} su 100.", "ora": ora}
        voluto = _quale_numero(v, ora, 16, 0, 100, 47 if WINDOWS else 50, -1)
        _metti_velocita(voluto)
        time.sleep(0.2)
        letto = _velocita_adesso()
        if letto is None or abs(letto - voluto) > 5:
            raise _errore(f"La velocita' della freccia e' rimasta a {letto} su 100. {_pagina()}")
        return {"testo": f"Fatto: la freccia del mouse adesso va a velocita' {letto} su 100 (prima {ora}): piu' {'lenta' if letto < ora else 'veloce'}." if letto != ora else f"La freccia era gia' cosi': {letto} su 100.", "ora": letto, "prima": ora}
    if cosa == "mano_mouse":
        ora = _mancino_adesso()
        if ora is None or SU_MAC and v:
            raise _errore(_pagina())
        if not v:
            return {"testo": "Il pulsante principale del mouse e' il " + ("destro (per mancini)." if ora else "sinistro.")}
        voluto = bool(re.search(r"(?i)mancin|sinistr\w* (?:mano)|left.?hand|linksh|gauch|zurd|canhot|scambi|invert|destro (?:principale|al posto)|\bs[iì]\b|mano sinistra|swap", v)) and not re.search(r"(?i)per destr|right.?hand|normal|come prima", v)
        _metti_mancino(voluto)
        if _dopo(_mancino_adesso, voluto) != voluto:
            raise _errore(f"I pulsanti del mouse sono rimasti com'erano. {_pagina()}")
        return {"testo": "Fatto: adesso il pulsante principale del mouse e' il " + ("destro, per usarlo con la mano sinistra; il menu si apre col sinistro." if voluto else "sinistro.")}
    if cosa == "grandezza_freccia":
        ora = _freccia_adesso()
        if ora is None:
            raise _errore(_pagina("dimensione puntatore del mouse"))
        if not v:
            return {"testo": "La freccia del mouse e' " + ("della grandezza solita." if ora == 100 else f"grande il {ora}% del solito."), "ora": ora}
        grande = bool(re.search(r"(?i)grand|ingrand|big|larg|gro(?:ss|ß)|gr[oö](?:ss|ß)|visib|mai[os]|ved", v))
        piccola = bool(re.search(r"(?i)piccol|small|klein|petit|peque", v))
        voluto = _quale_numero("+75" + (" molto" if re.search(r"(?i)molt|tant|parecch|much|viel|muy|muito", v) else "") if grande and not re.search(r"\d", v) else "-75" if piccola and not re.search(r"\d", v) else v, ora, 75, 100, 400, 100, 1)
        if grande and re.search(r"(?i)molt|tant|parecch|much|viel|muy|muito", v) and not re.search(r"\d", v):
            voluto = min(400, ora + 150)
        _metti_freccia(voluto)
        letto = _dopo(_freccia_adesso, voluto)
        if letto is None or abs(letto - voluto) > 6:
            raise _errore(f"La freccia e' rimasta com'era. {_pagina('dimensione puntatore del mouse')}")
        return {"testo": f"Fatto: la freccia del mouse adesso e' {'della grandezza solita' if letto == 100 else f'grande il {letto}% del solito'} (prima {ora}%)." if abs(letto - ora) > 3 else "La freccia era gia' cosi'.", "ora": letto, "prima": ora}
    if cosa == "cronologia_appunti":
        if not WINDOWS:
            raise _errore(_dove_altrove())
        ora, come = _si_ricorda(), "Si rivedono con tasto Windows + V, e con un clic si incolla quella che serve."
        if not v:
            return {"testo": f"Le cose copiate prima Windows adesso {'se le ricorda. ' + come if ora else 'non se le ricorda: tiene solo l ultima.'}".replace("l ultima", "l'ultima")}
        voluto = not _NO.search(v)
        if voluto and _vietata():
            raise _errore("Su questo PC la cronologia degli appunti l'ha spenta chi gestisce i computer dell'azienda: si accende solo da li'.")
        _ricordati(voluto)
        if _si_ricorda() != voluto:
            raise _errore("La cronologia degli appunti e' rimasta com'era. Si cambia dalla sua pagina: pc_apri «Impostazioni appunti».")
        if ora == voluto:
            return {"testo": f"Era gia' cosi': le cose copiate prima Windows {'se le ricorda. ' + come if voluto else 'non se le ricorda.'}"}
        return {"testo": f"Fatto: da adesso Windows si ricorda anche le cose copiate prima, fino a 25. {come}" if voluto else "Fatto: da adesso Windows tiene solo l'ultima cosa copiata."}
    if cosa in ("estensioni_file", "file_nascosti"):
        che = "Le estensioni dei file (.pdf, .jpg…)" if cosa == "estensioni_file" else "I file nascosti"
        ora = _si_vedono(cosa)
        if ora is None or not (WINDOWS or SU_MAC) and cosa == "estensioni_file":
            return {"testo": f"{che} su questo computer si vedono sempre."} if cosa == "estensioni_file" else (_ for _ in ()).throw(_errore("Su questo computer i file nascosti si mostrano dentro la cartella, coi tasti ctrl+h."))
        if not v:
            return {"testo": f"{che} adesso {'si vedono' if ora else 'non si vedono'}."}
        voluto = not _NO.search(v)
        _mostra(cosa, voluto)
        if _dopo(lambda: _si_vedono(cosa), voluto) != voluto:
            raise _errore(f"{che} {'non si vedono ancora' if voluto else 'si vedono ancora'}.")
        return {"testo": f"Fatto: {che[0].lower()}{che[1:]} adesso {'si vedono' if voluto else 'non si vedono'}, in tutte le cartelle."}
    raise _errore("Questa impostazione qui non c'e'.")


# ---- sul server: la chiamata gia' scritta

_DOPPIO = re.compile(r"doppio.?clic\w*|double.?cli[ck]\w*|doppelkli?ck\w*|doble.?clic\w*|duplo.?clique|clique.?duplo|due clic")
_FA_FATICA = re.compile(r"\bnon (?:mi )?(?:riesc\w*|ries\w*|viene|prend\w*)|lent[oaie]\b|troppo (?:veloce|rapid\w*|in fretta)|piu (?:lento|tempo|piano)|aspett\w*|mani\b|trem\w*|too fast|slower|more time|can t|cannot|hands|zu schnell|langsamer|mehr zeit|trop (?:vite|rapide)|"
                        r"plus (?:lent|de temps)|demasiado rapido|mas (?:lento|tiempo)|muito rapido|mais (?:lento|tempo|devagar)")
_MOUSE = re.compile(r"\b(?:mouse|maus|mauszeiger|souris|raton|rato|puntatore|cursore|freccia|freccetta|pointer|cursor|pointeur|puntero|ponteiro)\b")
_VELOCE = re.compile(r"\b(?:va|corre|scappa|e|muove|troppo|piu|is|moves?|too|zu|geht|va trop|trop|demasiado|muito)\b[^.!?]{0,25}\b(?:veloc\w*|rapid\w*|svelt\w*|fast|quick|schnell|vite)\b|\b(?:rallent\w*|slow (?:it )?down|slower|langsamer|ralenti\w*|mas lento|mais lento)\b|\bpiu lent\w*")
_LENTO = re.compile(r"\b(?:va|e|troppo|is|moves?|too|zu|trop|demasiado|muito)\b[^.!?]{0,25}\b(?:lent\w*|slow|langsam|despacio|devagar)\b|\bpiu (?:veloc\w*|rapid\w*|svelt\w*)|\b(?:velocizz\w*|faster|speed (?:it )?up|schneller|plus vite|mas rapido|mais rapido)\b")
_PICCOLA = re.compile(r"\b(?:non (?:la |lo |si )?(?:ved\w+|trov\w+|riesco a (?:veder|trovar)\w*)|perd\w*|piccol\w*|minuscol\w*|(?:piu|troppo poco) (?:grande|visibile)|ingrandi\w*|too small|bigger|larger|can t (?:see|find)|zu klein|gro(?:ss|ß)er|trop petit\w*|plus gros|demasiado pequen\w*|mas grande|"
                      r"muito pequen\w*|maior)\b")
_COMPRA = re.compile(r"\b(?:compr\w*|acquist\w*|ordin(?:a|are|ami|o)|cost\w*|prezz\w*|consigli\w*|buy\w*|order\w*|price\w*|kauf\w*|achet\w*|migliori)\b")
_MANCINO = re.compile(r"\bmancin\w*|left.?handed|linkshander\w*|gaucher\w*|\bzurd\w*|canhot\w*")
_ESTENSIONI = re.compile(r"\b(?:estension\w+|extensions?|dateiendungen|extensiones|extensoes)\b[^.!?]{0,30}\b(?:file\w*|nomi|names?|dateien|fichiers?|archivos|arquivos|\.pdf|\.jpg)|\bfile\w* extensions?\b|\bdateiendungen\b")
_NASCOSTI = re.compile(r"\b(?:file|cartelle|elementi|files|folders|dateien|fichiers|archivos|arquivos)\b[^.!?]{0,12}\b(?:nascost\w+|versteckt\w*|cach[ée]s?|ocult\w+)|\bhidden (?:files|folders|items)|\bversteckte dateien")
# «Quando copio una cosa e poi ne copio un'altra, la prima la perdo: mio nipote dice che Windows può tenersi in memoria anche le cose copiate prima» (25/12/2026).
_COPIATE = re.compile(r"\b(?:cronologia|storico|memoria|storia) (?:degli |delle |di |dei |del )?(?:appunti|copie|copia\w*|cose copiate|clipboard)\b|\bclipboard (?:history|manager)\b|\bzwischenablage\w*[^.!?]{0,20}\bverlauf|\bhistorique du presse.papiers\b|"
                      r"\bhistorial del portapapeles\b|\bhistorico da area de transferencia\b|\b(?:cose|testi|roba|tutto quello|quello|pezzi|elementi|things|items)\b[^.!?]{0,20}\b(?:copiat\w+|copied)\b[^.!?]{0,30}\b(?:prima|memoria|ricord\w*|earlier|before)\b|"
                      r"\bcopi(?:o|are|ato)\b[^.!?]{0,60}\b(?:altra|altro|nuova|seconda)\b[^.!?]{0,40}\b(?:perd\w*|sparisc\w*|scompar\w*|cancell\w*|va via)\b|\bwin(?:dows)? ?\+ ?v\b")
_COME_SI_FA = re.compile(r"\b(?:come (?:si fa|faccio|posso)|how (?:do|can) i|wie kann|comment|como)\b")


def pronta(chiesto) -> str:
    """La chiamata gia' scritta, da dare insieme alla richiesta. "" = non parla di questo."""
    t = " ".join(re.sub(r"['’]", " ", liscio(str(chiesto or "")[:1500])).split()) if isinstance(chiesto, str) else ""
    if _COPIATE.search(t) and not re.search(r"\b(?:codice|javascript|python|sito|file|cartell\w*|foto)\b", t) and not _COMPRA.search(t) and not re.search(r"\b(?:cancell|svuot|elimin|pul|clear|delet|empt)\w*\s(?:\w+\s){0,3}(?:cronologia|storico|appunti|clipboard|history)", t):
        chiama = json.dumps({"cosa": "cronologia_appunti", "valore": "spegni" if re.search(r"\b(?:disattiv\w*|spegn\w*|togli\w*|disable|turn off)\b", t) else "accendi"}, ensure_ascii=False)
        return f"si fa con una chiamata, senza aprire le Impostazioni: pc_impostazioni con {chiama}. E' una cosa di Windows, non di Jack: poi di' all'utente come si usa, con le parole che ti risponde il computer."
    if not t or re.search(r"\b(?:gioco|game|sito|pagina web|codice|javascript|excel|word)\b", t) or _COMPRA.search(t):
        return ""
    if _DOPPIO.search(t) and _FA_FATICA.search(t):
        cosa, valore = "doppio_clic", "piu' lento"
    elif _MOUSE.search(t) and _MANCINO.search(t):
        cosa, valore = "mano_mouse", "mancino"
    elif _MOUSE.search(t) and _VELOCE.search(t) and not re.search(r"\bpiu veloc|\bfaster|\bschneller", t):
        cosa, valore = "velocita_mouse", "piu' lento"
    elif _MOUSE.search(t) and _PICCOLA.search(t):
        cosa, valore = "grandezza_freccia", "piu' grande"
    elif _MOUSE.search(t) and _LENTO.search(t):
        cosa, valore = "velocita_mouse", "piu' veloce"
    elif _ESTENSIONI.search(t) and re.search(r"\b(?:mostra\w*|ved\w+|visibil\w+|show|see|anzeigen|affiche\w*|muestra\w*|mostr\w*|nascond\w*|hide)\b", t):
        cosa, valore = "estensioni_file", "nascondi" if re.search(r"\bnascond|\bhide\b", t) else "mostra"
    elif _NASCOSTI.search(t) and re.search(r"\b(?:mostra\w*|ved\w+|visibil\w+|show|see|anzeigen|affiche\w*|muestra\w*)\b", t):
        cosa, valore = "file_nascosti", "mostra"
    else:
        return ""
    chiama = json.dumps({"cosa": cosa, "valore": valore}, ensure_ascii=False)
    return f"si fa con una chiamata, senza aprire le Impostazioni: pc_impostazioni con {chiama}. Se poi non basta, la stessa chiamata un'altra volta lo cambia ancora un po'."
