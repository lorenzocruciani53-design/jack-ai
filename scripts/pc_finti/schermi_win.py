"""Monitor finti su Windows: installa il monitor, lo mette dove si vuole, ne cambia l'ingrandimento, lo stacca.
Solo per le macchine di prova di GitHub: mai su un PC vero."""
import ctypes as C
import os
import pathlib
import subprocess
import sys
import time
from ctypes import wintypes as W

if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("Solo sulle macchine di prova di GitHub.")
u = C.WinDLL("user32", use_last_error=True)
u.SetProcessDpiAwarenessContext.argtypes = [C.c_void_p]
u.SetProcessDpiAwarenessContext(C.c_void_p(-4))


class DEVMODE(C.Structure):
    _fields_ = [("nome", W.WCHAR * 32), ("spec", W.WORD), ("driver", W.WORD), ("size", W.WORD), ("extra", W.WORD),
                ("campi", W.DWORD), ("x", W.LONG), ("y", W.LONG), ("orient", W.DWORD), ("fisso", W.DWORD),
                ("a", C.c_short * 5), ("form", W.WCHAR * 32), ("log", W.WORD), ("bpp", W.DWORD), ("w", W.DWORD), ("h", W.DWORD),
                ("flags", W.DWORD), ("hz", W.DWORD), ("resto", W.DWORD * 8)]


class DISPLAY(C.Structure):
    _fields_ = [("cb", W.DWORD), ("nome", W.WCHAR * 32), ("testo", W.WCHAR * 128), ("stato", W.DWORD), ("id", W.WCHAR * 128),
                ("chiave", W.WCHAR * 128)]


def elenco():
    out = []
    for i in range(20):
        d = DISPLAY(); d.cb = C.sizeof(d)
        if not u.EnumDisplayDevicesW(None, i, C.byref(d), 0):
            break
        m = DEVMODE(); m.size = C.sizeof(m)
        attivo = bool(d.stato & 1) and u.EnumDisplaySettingsW(d.nome, -1, C.byref(m))
        out.append({"nome": d.nome, "testo": d.testo, "attivo": bool(attivo), "principale": bool(d.stato & 4),
                    "zona": (m.x, m.y, m.w, m.h) if attivo else None})
    return out


def finto():
    return next((d for d in elenco() if "virtual" in d["testo"].lower() or "mtt" in d["testo"].lower()), None)


def metti(x, y, w, h):
    m = DEVMODE(); m.size = C.sizeof(m)
    m.campi, m.x, m.y, m.w, m.h, m.bpp = 0x20 | 0x80000 | 0x100000 | 0x40000, x, y, w, h, 32
    e = u.ChangeDisplaySettingsExW(finto()["nome"], C.byref(m), None, 1 | 0x10000000, None)
    e2 = u.ChangeDisplaySettingsExW(None, None, None, 0, None)
    time.sleep(3)
    return e, e2


class PERCORSO(C.Structure):
    _fields_ = [("s_lo", W.DWORD), ("s_hi", W.LONG), ("s_id", C.c_uint32), ("s_modo", C.c_uint32), ("s_stato", C.c_uint32),
                ("resto", C.c_uint32 * 13)]


class SCALA(C.Structure):
    _fields_ = [("tipo", C.c_int32), ("size", C.c_uint32), ("lo", W.DWORD), ("hi", W.LONG), ("id", C.c_uint32), ("v", C.c_int32 * 3)]


class NOME(C.Structure):
    _fields_ = [("tipo", C.c_int32), ("size", C.c_uint32), ("lo", W.DWORD), ("hi", W.LONG), ("id", C.c_uint32), ("n", W.WCHAR * 32)]


def ingrandisci(percento, nome=None):
    """L'ingrandimento (Impostazioni > Schermo > Ridimensionamento) di un monitor solo: quello finto, o «nome»."""
    nome = nome or finto()["nome"]
    np, nm = C.c_uint32(), C.c_uint32()
    u.GetDisplayConfigBufferSizes(2, C.byref(np), C.byref(nm))
    p, modi = (PERCORSO * np.value)(), C.create_string_buffer(64 * nm.value)
    e = u.QueryDisplayConfig(2, C.byref(np), p, C.byref(nm), modi, None)
    assert e == 0 and C.sizeof(PERCORSO) == 72, (e, C.sizeof(PERCORSO))
    for q in p[:np.value]:
        n = NOME(1, C.sizeof(NOME), q.s_lo, q.s_hi, q.s_id)
        u.DisplayConfigGetDeviceInfo(C.byref(n))
        if n.n != nome:
            continue
        s = SCALA(-3, 32, q.s_lo, q.s_hi, q.s_id)
        e1 = u.DisplayConfigGetDeviceInfo(C.byref(s))
        passi = [100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500]
        s2 = SCALA(-4, 24, q.s_lo, q.s_hi, q.s_id)
        s2.v[0] = passi.index(percento) + s.v[0]  # v[0] = quanti passi sotto il consigliato sta il 100%
        e2 = u.DisplayConfigSetDeviceInfo(C.byref(s2))
        time.sleep(3)
        return e1, e2, list(s.v)
    return "non trovato"


def installa(cartella):
    """Il pacchetto del monitor finto (firmato dai suoi autori) su questa macchina usa e getta."""
    inf = next(pathlib.Path(cartella).rglob("*.inf"))
    cat = next(pathlib.Path(cartella).rglob("*.cat"))
    conf = pathlib.Path("C:/VirtualDisplayDriver"); conf.mkdir(exist_ok=True)
    (conf / "vdd_settings.xml").write_text("""<?xml version='1.0' encoding='utf-8'?>
<vdd_settings><monitors><count>1</count></monitors><gpu><friendlyname>default</friendlyname></gpu>
<global><g_refresh_rate>60</g_refresh_rate></global><resolutions>""" + "".join(
        f"<resolution><width>{w}</width><height>{h}</height><refresh_rate>60</refresh_rate></resolution>"
        for w, h in ((1280, 800), (1920, 1080), (2560, 1440), (3840, 2160))) + "</resolutions></vdd_settings>", "utf-8")
    print(subprocess.run(["pwsh", "-NoProfile", "-Command",
                          f"$c=(Get-AuthenticodeSignature '{cat}'); $c.Status; $c.SignerCertificate.Subject; "
                          "$s=New-Object Security.Cryptography.X509Certificates.X509Store('TrustedPublisher','LocalMachine'); "
                          "$s.Open('ReadWrite'); $s.Add($c.SignerCertificate); $s.Close()"], capture_output=True, text=True))
    testo = inf.read_bytes()
    testo = testo.decode("utf-16" if testo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
    hw = next(p.split(";")[0].strip() for r in testo.splitlines() if "root\\" in r.lower() and "=" in r for p in r.split(",") if "root\\" in p.lower())
    print("dispositivo", hw)
    s, n = C.WinDLL("setupapi", use_last_error=True), C.WinDLL("newdev", use_last_error=True)

    class GUID(C.Structure):
        _fields_ = [("a", W.DWORD), ("b", W.WORD), ("c", W.WORD), ("d", C.c_ubyte * 8)]

    class DEV(C.Structure):
        _fields_ = [("cb", W.DWORD), ("g", GUID), ("i", W.DWORD), ("r", C.c_void_p)]
    g, classe = GUID(), C.create_unicode_buffer(64)
    assert s.SetupDiGetINFClassW(str(inf), C.byref(g), classe, 64, None), C.get_last_error()
    s.SetupDiCreateDeviceInfoList.restype = C.c_void_p
    h = C.c_void_p(s.SetupDiCreateDeviceInfoList(C.byref(g), None))
    d = DEV(); d.cb = C.sizeof(d)
    assert s.SetupDiCreateDeviceInfoW(h, classe, C.byref(g), None, None, 1, C.byref(d)), C.get_last_error()
    ident = (hw + "\0\0").encode("utf-16-le")
    assert s.SetupDiSetDeviceRegistryPropertyW(h, C.byref(d), 1, ident, len(ident)), C.get_last_error()
    assert s.SetupDiCallClassInstaller(0x19, h, C.byref(d)), C.get_last_error()
    riavvio = W.BOOL()
    ok = n.UpdateDriverForPlugAndPlayDevicesW(None, hw, str(inf), 1, C.byref(riavvio))
    print("installato", ok, C.get_last_error(), "riavvio", riavvio.value)
    for _ in range(20):
        time.sleep(1)
        if finto():
            break
    if finto() and not finto()["attivo"]:
        subprocess.run(["DisplaySwitch.exe", "/extend"]); time.sleep(4)
    if finto() and not finto()["attivo"]:
        print("attivo", metti(1024, 0, 1920, 1080))


if __name__ == "__main__":
    if sys.argv[1] == "installa":
        installa(sys.argv[2])
    for d in elenco():
        print(d)
    sys.exit(0 if (finto() or {}).get("attivo") else 1)
