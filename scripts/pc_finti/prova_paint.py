"""Jack ricopia una foto nel Paint vero di un Windows usa e getta (GitHub), e un esame dice se e' venuta: niente
persona al mouse, niente da rompere. La foto e' inventata qui, col bordo in basso quasi nero (il caso che si fermava al 98%).

    python scripts/pc_finti/prova_paint.py basso|medio|alto|massimo[-125|-768]   ->  uscita/esito.txt, foto.png, disegno.png, schermo.jpg
"""
import base64
import ctypes
import io
import math
import os
import pathlib
import platform
import random
import subprocess
import sys
import tempfile
import threading
import time
import traceback

os.environ["JACK_SENZA_CORNICE"] = "1"
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jackprova")
RADICE = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat  # noqa: E402

USCITA = pathlib.Path("uscita")
USCITA.mkdir(exist_ok=True)
LIVELLO, _, INGRANDITO = (sys.argv[1] if len(sys.argv) > 1 else "basso").partition("-")   # «basso-125»: schermo ingrandito al 125%


def foto_inventata(w=1500, h=940):
    """Un tramonto con una macchina arancione: sfumature, spigoli, scritte piccole, grana da foto; in basso quasi nero."""
    random.seed(7)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        k = y / h
        su = (38 + 200 * k ** 1.4, 44 + 96 * k, 92 + 20 * math.sin(3 * k))
        d.line([(0, y), (w, y)], fill=tuple(int(min(255, c)) for c in su))
    d.ellipse([w * .68, h * .30, w * .78, h * .30 + w * .10], fill=(255, 226, 150))
    for strato, colore in ((.58, (92, 60, 84)), (.66, (58, 40, 62))):
        punti = [(x, h * (strato + .05 * math.sin(x / 90 + strato * 40) + .02 * math.sin(x / 23))) for x in range(0, w + 10, 10)]
        d.polygon(punti + [(w, h), (0, h)], fill=colore)
    for y in range(int(h * .76), h):
        k = (y - h * .76) / (h * .24)
        d.line([(0, y), (w, y)], fill=(int(58 - 40 * k), int(50 - 38 * k), int(56 - 34 * k)))
    x, y = w * .20, h * .60
    d.polygon([(x, y + 90), (x + 40, y + 40), (x + 230, y + 30), (x + 320, y - 40), (x + 520, y - 44), (x + 640, y + 30), (x + 800, y + 48),
               (x + 830, y + 120), (x + 10, y + 128)], fill=(226, 104, 22))
    d.polygon([(x + 250, y + 28), (x + 330, y - 28), (x + 500, y - 32), (x + 590, y + 28)], fill=(34, 40, 54))
    d.line([(x + 20, y + 62), (x + 810, y + 62)], fill=(250, 158, 70), width=5)
    for cx in (x + 170, x + 660):
        d.ellipse([cx - 62, y + 66, cx + 62, y + 190], fill=(16, 15, 18))
        d.ellipse([cx - 34, y + 94, cx + 34, y + 162], fill=(168, 170, 178))
        for a in range(0, 360, 45):
            d.line([(cx, y + 128), (cx + 32 * math.cos(math.radians(a)), y + 128 + 32 * math.sin(math.radians(a)))], fill=(60, 60, 66), width=4)
    d.text((x + 380, y + 50), "01  JACK", fill=(250, 246, 236), font_size=52)
    im = im.filter(ImageFilter.GaussianBlur(1.1))
    grana = Image.effect_noise((w, h), 9).convert("L")
    return ImageChops.add(im, Image.merge("RGB", (grana,) * 3), 1, -128)


def schermo_grande():
    """La risoluzione piu' grande fino a 1920x1080: le macchine di GitHub partono da 1024x768. «basso-768»: uno schermo da
    portatile piccolo, alto 768; «basso-125»: ingrandito al 125%."""
    from ctypes import wintypes

    class Modo(ctypes.Structure):
        _fields_ = [("nome", ctypes.c_wchar * 32), ("v", wintypes.WORD), ("dv", wintypes.WORD), ("quanto", wintypes.WORD), ("extra", wintypes.WORD),
                    ("campi", wintypes.DWORD), ("px", ctypes.c_long), ("py", ctypes.c_long), ("giro", wintypes.DWORD), ("fisso", wintypes.DWORD),
                    ("colore", ctypes.c_short), ("doppio", ctypes.c_short), ("yr", ctypes.c_short), ("tt", ctypes.c_short), ("insieme", ctypes.c_short),
                    ("modulo", ctypes.c_wchar * 32), ("log", wintypes.WORD), ("bit", wintypes.DWORD), ("larga", wintypes.DWORD),
                    ("alta", wintypes.DWORD), ("segni", wintypes.DWORD), ("frequenza", wintypes.DWORD), ("resto", wintypes.DWORD * 8)]

    u = ctypes.windll.user32
    piccolo = INGRANDITO == "768"
    modi, m, i = [], Modo(), 0
    m.quanto = ctypes.sizeof(Modo)
    while u.EnumDisplaySettingsW(None, i, ctypes.byref(m)):
        if m.larga <= (1366 if piccolo else 1920) and m.alta <= (768 if piccolo else 1080) and m.bit == 32:
            modi.append((m.larga * m.alta, m.larga, m.alta))
        i += 1
    if modi:
        _, m.larga, m.alta = max(modi)
        m.campi = 0x80000 | 0x100000
        print("risoluzione", m.larga, "x", m.alta, "esito", u.ChangeDisplaySettingsW(ctypes.byref(m), 0))
        time.sleep(3)
    if INGRANDITO and not piccolo:
        import schermi_win
        principale = next(d["nome"] for d in schermi_win.elenco() if d["principale"])
        print("ingrandimento", INGRANDITO, "esito", schermi_win.ingrandisci(int(INGRANDITO), principale))
    print("schermo", u.GetSystemMetrics(0), "x", u.GetSystemMetrics(1))


def senza_linux():
    """Su queste macchine si apre da sola, quando capita, una finestra che chiede di aggiornare Linux e copre Paint: si chiude."""
    while True:
        subprocess.run(["taskkill", "/f", "/im", "wsl.exe"], capture_output=True, creationflags=0x08000000)
        time.sleep(1)


def senza_benvenuto():
    """Su un Windows appena nato la schermata «Scegli le impostazioni di privacy» copre tutto: qui si toglie (macchina usa e getta)."""
    comando = ("New-Item 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\OOBE' -Force | Out-Null; "
               "Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\OOBE' DisablePrivacyExperience 1 -Type DWord; "
               "1..3 | ForEach-Object { Get-Process WWAHost,UserOOBEBroker,oobenetworkconnectionflow -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2 }; "
               "if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer }; Start-Sleep 6; "
               "Get-Process | Where-Object MainWindowTitle | ForEach-Object { $_.ProcessName + ': ' + $_.MainWindowTitle }")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", comando], capture_output=True, text=True)
    for _ in range(4):  # chiude il menu Start, che al primo accesso si apre da solo
        titolo = ctypes.create_unicode_buffer(200)
        ctypes.windll.user32.GetWindowTextW(ctypes.windll.user32.GetForegroundWindow(), titolo, 200)
        print("davanti:", repr(titolo.value))
        if titolo.value not in ("Search", "Start", "Ricerca"):
            break
        ctypes.windll.user32.keybd_event(0x1B, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(1.5)
    print("finestre aperte prima:", r.stdout.strip().replace("\n", " | ") or "nessuna", r.stderr.strip()[:300])


def foto_schermo(nome):
    try:
        import mss
        with mss.mss() as s:
            g = s.grab(s.monitors[1])
            Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX").save(USCITA / nome, quality=80)
    except Exception as e:  # noqa: BLE001
        print("foto dello schermo non riuscita:", e)


def main() -> int:
    print(platform.platform(), platform.machine(), sys.version.split()[0])
    print(subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-AppxPackage *Paint* | ForEach-Object { $_.Name + ' ' + $_.Version }; (Get-Command mspaint.exe -ErrorAction SilentlyContinue).Source"],
                         capture_output=True, text=True).stdout.strip())
    schermo_grande()
    threading.Thread(target=senza_linux, daemon=True).start()
    senza_benvenuto()
    foto_schermo("prima.jpg")
    from app import cornice, disegno, pc_schermo, pittore  # noqa: F401
    foto = foto_inventata()
    foto.save(USCITA / "foto.png")
    print("Paint installato:", disegno.paint_installato())
    inizio = time.time()

    def avanza(frase):
        print("%6.1f  %s" % (time.time() - inizio, frase), flush=True)

    persi, vero = [], disegno._Quadro.ripassa

    diario = {"mancati": 0, "punti": 0, "linee": 0, "attese": 0, "foglio": 0, "da": time.time(), "manca_s": 0.0}
    vera_linea, vera_attesa, vero_rimetti, vero_manca = disegno._Matita.linea, disegno._Matita._aspetta, disegno._Quadro._rimetti_foglio, disegno._Quadro._manca

    def linea(self, punti):
        diario["linee"] += 1
        diario["punti"] += len(punti)
        vera_linea(self, punti)

    def attesa(self):
        diario["attese"] += 1
        vera_attesa(self)

    def rimetti(self):
        diario["foglio"] += 1
        vero_rimetti(self)

    def manca_(self, piano, dove):
        t = time.time()
        r = vero_manca(self, piano, dove)
        diario["manca_s"] += time.time() - t
        return r

    disegno._Matita.linea, disegno._Matita._aspetta, disegno._Quadro._rimetti_foglio, disegno._Quadro._manca = linea, attesa, rimetti, manca_

    def ripassa(self, piano, i):
        prima = self.ripassati
        vero(self, piano, i)
        if i % 12 == 0 or i == len(piano["strati"]):
            t = time.time() - diario["da"]
            previsto = (diario["punti"] * pittore.PUNTO + diario["linee"] * pittore.ALZA + 12 * pittore.CAMBIO)
            print("        strato %d/%d: %.1f s (previsti %.1f), %d linee, %d punti, ripassati %d, pausa %.4f, attese %d, foglio rimesso %d, controlli %.1f s" % (
                i, len(piano["strati"]), t, previsto, diario["linee"], diario["punti"], self.ripassati, self.matita.pausa, diario["attese"], diario["foglio"], diario["manca_s"]), flush=True)
            diario.update(punti=0, linee=0, da=time.time(), manca_s=0.0)
        if self.ripassati > prima:
            persi.append((i, self.ripassati - prima, round(self.matita.pausa, 4)))

    disegno._Quadro.ripassa = ripassa
    quadri, nasce = [], disegno._Quadro.__init__

    def nuovo(self, *a, **k):
        nasce(self, *a, **k)
        quadri.append(self)
        print("foglio", self.im.size, "strisce sotto il bordo:", self.orlo, flush=True)

    disegno._Quadro.__init__ = nuovo
    prepara, imposta, tempi = disegno._prepara_paint, disegno._imposta_colore, []

    storti = []

    def preparato(u):
        """Prima come su un PC in un'altra lingua, coi nomi nascosti: i punti trovati devono essere gli stessi. Poi il disegno va avanti con quelli."""
        coi_nomi, trova = prepara(u), disegno._trova
        disegno._trova = lambda *_a: None
        try:
            posti = prepara(u)
        finally:
            disegno._trova = trova
        print("pulsanti:", {k: (v or {}).get("n") and (v["n"], v["t"], v["x"], v["y"]) for k, v in coi_nomi.items()}, flush=True)
        storti.extend(k for k in ("colori", "colore1") if (posti[k]["x"], posti[k]["y"]) != (coi_nomi[k]["x"], coi_nomi[k]["y"]))
        print("senza guardare i nomi:", {k: (v["n"], v["x"], v["y"]) for k, v in posti.items()}, "DIVERSI " + str(storti) if storti else "gli stessi", flush=True)
        return posti

    scelto = disegno._cursore_spessore

    def cursore(cursori):
        class Muto:
            """Lo stesso cursore, senza dire come si chiama."""
            def __init__(self, c):
                self.c, self.CurrentName = c, ""

            def __getattr__(self, nome):
                return getattr(self.c, nome)
        giusto, muto = scelto(cursori), scelto([Muto(c) for c in cursori])
        if (muto.c.CurrentName if muto else None) != (giusto.CurrentName if giusto else None):
            storti.append("spessore")
            print("cursore dello spessore DIVERSO:", muto and muto.c.CurrentName, giusto and giusto.CurrentName, flush=True)
        return giusto

    disegno._cursore_spessore = cursore

    def impostato(*a):
        t = time.time()
        imposta(*a)
        tempi.append(time.time() - t)

    disegno._prepara_paint, disegno._imposta_colore = preparato, impostato
    b = io.BytesIO()
    foto.save(b, "JPEG", quality=92)
    try:
        print(disegno.disegna({"immagine": base64.b64encode(b.getvalue()).decode(), "dettaglio": LIVELLO}, avanza))
    except Exception:  # noqa: BLE001
        traceback.print_exc(file=sys.stdout)
        foto_schermo("schermo.jpg")
        return 1
    foto_schermo("schermo.jpg")
    q = quadri[-1]
    fatto = Image.open(io.BytesIO(base64.b64decode(disegno.ULTIMA["foto"]))).convert("RGB")
    fatto.save(USCITA / "disegno.png")
    diff = ImageStat.Stat(ImageChops.difference(fatto, q.im))
    print("colori", q.colori, "tratti", q.tratti, "pixel ripassati", q.ripassati, "velocita' %.2f" % q.velocita)
    for nome, fila in zip(("colonne", "righe"), q.matita.mira or ()):
        cambi = [(i, m - i) for i, m in enumerate(fila) if not i or m - i != fila[i - 1] - i + 1]
        print("mira,", nome, "(da qui in poi, il mouse di quanto piu' in la'):", cambi[:12])
    print("strisce non controllate:", q.orlo)
    print("un colore: il primo %.1f s, poi in media %.2f s" % (tempi[0], sum(tempi[1:]) / max(1, len(tempi) - 1)))
    print("ripassati (colore, quanti, pausa):", persi[:25], len(persi))
    print("differenza media dalla foto, su 255:", [round(x, 2) for x in diff.mean])
    dove = tempfile.mkdtemp(prefix="jacksalva")
    r = disegno.salva({"disegni": [{"id": disegno.ULTIMA["id"], "nome": "Macchina arancione"}], "cartella": dove})
    print("salvato", r)
    f = Image.open(r["file"][0]).convert("RGB")
    copia = Image.open(disegno._cartella_disegni() / (disegno.ULTIMA["id"] + ".png")).convert("RGB")
    print("file", f.size, "copia", copia.size, "diversi in", ImageChops.difference(f, copia).getbbox() if f.size == copia.size else "misura diversa")
    ok = max(diff.mean) < 12 and not storti
    print("TUTTO BENE" if ok else f"SENZA I NOMI NON TROVA {storti}" if storti else "NON SOMIGLIA")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
