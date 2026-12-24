"""I campi data e ora dei programmi di Windows (app/campi_data.py, 24/12/2026): capire com'e' fatto il campo, e metterci il giorno o l'orario senza spostare il resto.
Su Windows i campi sono quelli veri (SysDateTimePick32), creati e mai mostrati: a giudicare e' il valore che il campo ha dentro, non la scritta. Altrove solo il ragionamento.

    python tests/test_campi_data.py
"""
import datetime
import os
import pathlib
import subprocess
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=tempfile.mkdtemp())
from app import campi_data as D  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:500]}"))


OGGI = datetime.date(2026, 12, 24)
# ---- com'e' fatto il campo, da quello che fa vedere
for t, parti in (("24/12/2026", "gma"), ("12/24/2026", "mga"), ("2026-12-31", "amg"), ("31/01/2026 09:15", "gmahn"), ("09:15", "hn"), ("09:15:30", "hns"), ("giovedì 24 dicembre 2026", "gma"), ("dicembre 24, 2026", "mga"),
                 ("24 dic 26", "gma"), ("09:15 24/12/2026", "hngma"), ("9:15 PM", "hnp"), ("05/06/2026", "??a")):
    ver("".join(q for _i, q in D._parti(t)) == parti, f"«{t}»: {parti}", D._parti(t))
for t, s in (("24/12/2026", "una data"), ("09:15", "un orario"), ("24/12/2026 09:15", "data e ora"), ("24.12.2026", "una data"), ("09.15", "un orario"), ("giovedì 24 dicembre 2026", "una data")):
    ver(D._specie(t, 0) == s, f"«{t}» e' {s}", D._specie(t, 0))
# ---- che giorno vuol dire
for detto, specie, nome, giorno, ora in (("7 gennaio", "una data", "Scadenza", (2027, 1, 7), None), ("7 gennaio 2027", "una data", "Nascita", (2027, 1, 7), None),
                                         ("14:30", "data e ora", "Appuntamento", None, "14:30"), ("25/12/2026 14:30", "data e ora", "Appuntamento", (2026, 12, 25), "14:30"), ("alle sette e mezza", "un orario", "Ora", None, "07:30"),
                                         ("30/11", "una data", "Data ordine", (2026, 11, 30), None), ("30/11", "una data", "Consegna entro", (2027, 11, 30), None), ("boh", "una data", "Data", None, None)):
    g, o, _n = D._quando(detto, specie, nome, OGGI)
    ver((g, o) == (datetime.date(*giorno) if giorno else None, ora), f"«{detto}» in «{nome}»: {giorno or ''} {ora or ''}", (g, o))
# ---- i campi di testo fatti per le date
for c_era, detto, vuole in (("__/__/____", "3 novembre 2026", ("03/11/2026", "11/03/2026")), ("24/12/2026", "3 novembre 2026", ("03/11/2026",)), ("12/24/2026", "3 novembre 2026", ("11/03/2026",)), ("2026-12-24", "3 novembre 2026", ("2026-11-03",)),
                            ("24.12.26", "3 novembre 2026", ("03.11.26",)), ("Mario", "3 novembre 2026", ("3 novembre 2026",)), ("24/12/2026", "consegna urgente", ("consegna urgente",)), ("24/12/2026", "03/11/2026", ("03/11/2026",)),
                            ("", "3 novembre 2026", ("3 novembre 2026",))):
    ver(D.come_nel_campo(c_era, detto, OGGI) in vuole, f"dove c'e' «{c_era}», «{detto}»", D.come_nel_campo(c_era, detto, OGGI))

FIGLIO = r'''
import ctypes, sys, time
from ctypes import wintypes as W
u, k, cc = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("comctl32")
class ICC(ctypes.Structure): _fields_ = [("a", W.DWORD), ("b", W.DWORD)]
cc.InitCommonControlsEx(ctypes.byref(ICC(8, 0x100)))
k.GetModuleHandleW.restype = W.HMODULE; k.GetModuleHandleW.argtypes = [W.LPCWSTR]
u.CreateWindowExW.restype = W.HWND
u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
u.SendMessageW.argtypes = [W.HWND, W.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
inst = k.GetModuleHandleW(None)
padre = u.CreateWindowExW(0x08000000, "Static", "prova", 0x00CF0000, 50, 50, 400, 200, None, None, inst, None)
class ST(ctypes.Structure): _fields_ = [(n, W.WORD) for n in "y m w d H M S ms".split()]
for riga in sys.stdin:
    formato, *q = riga.rstrip("\n").split("|")
    h = u.CreateWindowExW(0, "SysDateTimePick32", "", 0x50000000, 5, 5, 260, 26, padre, None, inst, None)
    fmt = ctypes.create_unicode_buffer(formato)
    u.SendMessageW(h, 0x1032, 0, ctypes.addressof(fmt))
    y, m, d, H, M = map(int, q); st = ST(y, m, 0, d, H, M, 0, 0)
    u.SendMessageW(h, 0x1002, 0, ctypes.addressof(st))
    print(int(h), flush=True)
    msg = W.MSG(); fine = time.time() + 20
    while time.time() < fine:
        ok = False
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            if msg.message == 0x8001: ok = True
            u.TranslateMessage(ctypes.byref(msg)); u.DispatchMessageW(ctypes.byref(msg))
        if ok: break
        time.sleep(0.002)
    leggi = ST(); u.SendMessageW(h, 0x1001, 0, ctypes.addressof(leggi))
    print(leggi.y, leggi.m, leggi.d, leggi.H, leggi.M, flush=True)
    u.DestroyWindow(h)
'''
S = (9, 15)
PROVE = [  # formato, com'era, che cosa si scrive, che cosa ci deve essere (anno, mese, giorno, ore, minuti)
    ("dd/MM/yyyy", (2026, 1, 31, *S), "28/02/2026", (2026, 2, 28, *S)), ("dd/MM/yyyy", (2028, 2, 29, *S), "15/03/2027", (2027, 3, 15, *S)), ("dd/MM/yyyy", (2026, 11, 30, *S), "31/12/2026", (2026, 12, 31, *S)),
    ("MM/dd/yyyy", (2026, 1, 31, *S), "5 giugno 2027", (2027, 6, 5, *S)), ("yyyy-MM-dd", (2026, 12, 31, *S), "2/3/2027", (2027, 3, 2, *S)), ("dddd d MMMM yyyy", (2026, 12, 24, *S), "7 gennaio 2027", (2027, 1, 7, *S)),
    ("MM/dd/yyyy", (2026, 5, 6, *S), "3 marzo 2027", (2027, 3, 3, *S)), ("dd/MM/yy", (2026, 5, 5, *S), "6/7/2027", (2027, 7, 6, *S)), ("yy/MM/dd", (2026, 5, 5, *S), "6/7/2027", (2027, 7, 6, *S)),
    ("d MMM yy", (2026, 12, 24, *S), "6/7/2027", (2027, 7, 6, *S)), ("yyyy年MM月dd日", (2026, 5, 6, *S), "7/8/2027", (2027, 8, 7, *S)),
    ("HH:mm", (2026, 12, 24, *S), "8:05", (2026, 12, 24, 8, 5)), ("hh:mm tt", (2026, 12, 24, *S), "14:30", (2026, 12, 24, 14, 30)), ("hh:mm tt", (2026, 12, 24, 21, 5), "9:00", (2026, 12, 24, 9, 0)),
    ("h:mm", (2026, 12, 24, 21, 5), "12:00", (2026, 12, 24, 12, 0)), ("hh:mm", (2026, 12, 24, 2, 0), "14:00", (2026, 12, 24, 14, 0)), ("HH:mm:ss", (2026, 12, 24, 1, 5), "alle sette e mezza", (2026, 12, 24, 7, 30)),
    ("dd/MM/yyyy HH:mm", (2026, 12, 24, *S), "14:30", (2026, 12, 24, 14, 30)), ("dd/MM/yyyy HH:mm", (2026, 12, 24, *S), "25/12/2026 14:30", (2026, 12, 25, 14, 30)), ("MM/dd/yyyy HH:mm", (2026, 5, 6, *S), "14:30", (2026, 5, 6, 14, 30)),
    ("HH:mm dd/MM/yyyy", (2026, 12, 24, *S), "25/12/2026", (2026, 12, 25, *S)), ("dd/MM/yyyy hh:mm tt", (2026, 12, 24, 21, 5), "25/12/2026", (2026, 12, 25, 21, 5)), ("d MMM yyyy, HH:mm", (2026, 12, 24, *S), "ore 16", (2026, 12, 24, 16, 0)),
    ("dd/MM/yyyy", (2026, 12, 24, *S), "24/12/2026", (2026, 12, 24, *S))]
if os.name == "nt":
    import ctypes
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", FIGLIO], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", creationflags=0x08000000)
    u = ctypes.WinDLL("user32")
    u.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    inizio = time.time()
    try:
        for formato, era, chiesto, giusto in PROVE:
            p.stdin.write("|".join([formato, *map(str, era)]) + "\n")
            p.stdin.flush()
            campo = D.Campo(int(p.stdout.readline()))
            time.sleep(0.02)
            prima = campo.testo()
            try:
                detto = D.riempi(campo, chiesto, "Appuntamento", OGGI)
            except Exception as exc:  # noqa: BLE001
                detto = f"{type(exc).__name__}: {exc}"
            u.PostMessageW(campo.hwnd, 0x8001, 0, 0)
            vero = tuple(map(int, p.stdout.readline().split()))
            ver(vero == giusto, f"[{formato}] c'era «{prima}», ci scrive «{chiesto}»", (vero, giusto, detto))
        ver(time.time() - inizio < 1.2 * len(PROVE), f"e in fretta: {(time.time() - inizio) / len(PROVE):.2f} s l'uno")
        p.stdin.write("|".join(["dd/MM/yyyy", "2026", "12", "24", "9", "15"]) + "\n")
        p.stdin.flush()
        campo = D.Campo(int(p.stdout.readline()))
        try:
            D.riempi(campo, "presto", "Consegna", OGGI)
            ver(False, "una data che non si capisce non si scrive")
        except ValueError as exc:
            ver("non si capisce" in str(exc) and "24/12/2026" in campo.testo(), "una data che non si capisce non si scrive, e resta quella che c'era", exc)
    finally:
        p.kill()
        p.wait()
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
