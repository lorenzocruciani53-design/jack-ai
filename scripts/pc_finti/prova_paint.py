"""Jack ricopia una foto nel Paint vero di un Windows usa e getta (GitHub), e un esame dice se e' venuta: niente
persona al mouse, niente da rompere. La foto e' inventata qui, col bordo in basso quasi nero (il caso che si fermava al 98%).

    python scripts/pc_finti/prova_paint.py basso|medio|alto|massimo[-125|-768][-finestra|-chiuso][-sfere][-cambia][-avviso][-cornice]   ->  uscita/esito.txt, foto.png, salvato.png, schermo.jpg

«-finestra»: come se in questo Paint il contagocce non ci fosse (colori da «Modifica colori»); «-chiuso»: come se il foglio pronto non si aprisse;
«-sfere»: una foto tutta sfumature e riflessi; «-cambia»: a disegno cominciato l'utente sceglie «precisa»;
«-avviso»: mentre Jack disegna compaiono due avvisi di Windows che restano finche' qualcuno non risponde;
«-cornice»: per la strada vera, con la scheda e le frecce accese; la scheda, col suo pulsante che ferma Jack, deve restarci fino alla fine.
"""
import base64
import ctypes
import io
import math
import os
import pathlib
import platform
import random
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback

if "cornice" not in sys.argv[-1]:
    os.environ["JACK_SENZA_CORNICE"] = "1"
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jackprova")
RADICE = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat  # noqa: E402

USCITA = pathlib.Path("uscita")
USCITA.mkdir(exist_ok=True)
LIVELLO, *RESTO = (sys.argv[1] if len(sys.argv) > 1 else "basso").split("-")   # «basso-125»: schermo ingrandito al 125%
INGRANDITO = next((r.rstrip("b") for r in RESTO if r.rstrip("b").isdigit()), "")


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


def foto_lucida(w=1500, h=940):
    """Sfere lucide su un fondo sfumato, senza grana: solo passaggi morbidi, dove i gradini fra un colore e l'altro si vedono di piu'."""
    def mescola(a, b, quanto):   # «quanto»: 0 il primo colore, 255 il secondo
        return Image.merge("RGB", [quanto.point([round(p + (q - p) * v / 255) for v in range(256)]) for p, q in zip(a, b)])
    obliqua = Image.linear_gradient("L").resize((w * 2, h * 2), Image.BICUBIC).rotate(24, Image.BICUBIC).crop((w // 2, h // 2, w // 2 + w, h // 2 + h))
    im = mescola((24, 28, 66), (236, 150, 112), obliqua)
    alone = Image.radial_gradient("L").resize((w, w), Image.BICUBIC).crop((0, (w - h) // 2, w, (w - h) // 2 + h)).point(lambda v: max(0, 150 - v))
    im.paste((120, 190, 220), (0, 0), alone)
    for x, y, r, chiaro, scuro in ((.26, .46, 250, (255, 122, 50), (92, 10, 26)), (.62, .36, 200, (120, 210, 255), (10, 30, 110)),
                                   (.80, .70, 165, (190, 255, 150), (8, 70, 52)), (.50, .80, 120, (255, 236, 150), (150, 72, 10)),
                                   (.12, .84, 95, (240, 170, 255), (70, 20, 110))):
        x, y, d = int(w * x), int(h * y), 2 * r
        ombra = Image.new("L", (w, h), 0)
        ImageDraw.Draw(ombra).ellipse((x - r * .8, y + r * .72, x + r * 1.1, y + r * 1.25), fill=150)
        im.paste((14, 12, 30), (0, 0), ombra.filter(ImageFilter.GaussianBlur(r / 6)))
        luce = Image.radial_gradient("L").resize((int(d * 1.7),) * 2, Image.BICUBIC).crop((int(d * .50), int(d * .54), int(d * .50) + d, int(d * .54) + d))
        palla = mescola(chiaro, scuro, luce.point(lambda v: min(255, int(v * 1.35))))
        sotto = Image.radial_gradient("L").resize((d, d), Image.BICUBIC).point(lambda v: max(0, v - 150) // 2)
        palla.paste(chiaro, (0, 0), sotto)
        riflesso = Image.new("L", (d, d), 0)
        ImageDraw.Draw(riflesso).ellipse((d * .22, d * .12, d * .58, d * .34), fill=235)
        palla.paste((255, 255, 255), (0, 0), riflesso.filter(ImageFilter.GaussianBlur(r / 14)))
        tonda = Image.new("L", (d * 3, d * 3), 0)
        ImageDraw.Draw(tonda).ellipse((3, 3, d * 3 - 4, d * 3 - 4), fill=255)
        im.paste(palla, (x - r, y - r), tonda.resize((d, d), Image.LANCZOS))
    return im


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


AVVISO = """
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$di = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe'
if (%s) { @([Windows.UI.Notifications.ToastNotificationManager]::History.GetHistory($di)).Count; exit }
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml('<toast scenario="reminder"><visual><binding template="ToastGeneric"><text>Avviso di prova</text><text>Resta finche qualcuno non risponde</text></binding></visual><actions><action content="Va bene" arguments="ok"/></actions></toast>')
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($di).Show((New-Object Windows.UI.Notifications.ToastNotification $x))
"""


def avviso(quanti: bool = False) -> str:
    """Un avviso di Windows che resta; con «quanti», quanti ce ne sono nel centro notifiche."""
    r = subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", base64.b64encode((AVVISO % ("$true" if quanti else "$false")).encode("utf-16-le")).decode()],
                       capture_output=True, text=True, timeout=60)
    return (r.stdout or r.stderr or "").strip()[-200:]


def scheda_accesa() -> bool:
    """La scheda in alto a destra gira? (Si tiene una porta tutta per se'.)"""
    from app import cornice
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prova:
        try:
            prova.bind(("127.0.0.1", cornice.PORTA_UNICA))
        except OSError:
            return True
    return False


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
    foto = foto_lucida() if "sfere" in RESTO else foto_inventata()
    foto.save(USCITA / "foto.png")
    print("Paint installato:", disegno.paint_installato())
    inizio = time.time()

    quando = [12, 90] if "avviso" in RESTO else []   # a che punto del disegno compaiono gli avvisi
    spenta = []   # quando la scheda non c'era

    def avanza(frase):
        if quando and "l'abbozzo" not in frase and "%" in frase and int(frase.split("%")[0].split()[-1]) >= quando[0]:
            quando.pop(0)
            print("        avviso di Windows", avviso(), flush=True)
        if "cambia" in RESTO and "l'abbozzo" not in frase and "%" in frase and int(frase.split("%")[0].split()[-1]) >= 12:
            RESTO.remove("cambia")   # l'utente risponde alla domanda in chat a disegno cominciato
            cornice.qualita("medio")
        if "cornice" in RESTO and time.time() - inizio > 5 and not scheda_accesa():
            spenta.append(round(time.time() - inizio))
        print("%6.1f  %s" % (time.time() - inizio, frase), flush=True)

    persi, vero, vero_prendi, vera_sicuro = [], disegno._Quadro.ripassa, disegno._Quadro.prendi, disegno._Tavolozza.di_sicuro

    diario = {"punti": 0, "linee": 0, "attese": 0, "foglio": 0, "da": time.time(), "ripassa_s": 0.0, "colori_s": 0.0, "colori": 0, "ripresi": 0, "strati": 0}
    vera_linea, vera_attesa, vero_rimetti = disegno._Matita.linea, disegno._Matita._aspetta, disegno._Quadro._rimetti_foglio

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

    def prendi(self, colore, di_sicuro=False):
        t = time.time()
        vero_prendi(self, colore, di_sicuro)
        diario["colori_s"] += time.time() - t
        diario["colori"] += 1

    def sicuro(self, colore):
        diario["ripresi"] += 1
        return vera_sicuro(self, colore)

    disegno._Matita.linea, disegno._Matita._aspetta, disegno._Quadro._rimetti_foglio = linea, attesa, rimetti
    disegno._Quadro.prendi, disegno._Tavolozza.di_sicuro = prendi, sicuro

    def ripassa(self, piano, primo, ultimo):
        prima, t = self.ripassati, time.time()
        vero(self, piano, primo, ultimo)
        diario["ripassa_s"] += time.time() - t
        if self.ripassati > prima:
            persi.append((primo, ultimo, self.ripassati - prima, round(self.matita.pausa, 4)))
        if ultimo - diario["strati"] >= 80 or ultimo == len(piano["strati"]) or ultimo < diario["strati"]:
            t = time.time() - diario["da"]
            tratti = diario["punti"] * pittore.PUNTO + diario["linee"] * pittore.ALZA
            print("        fino al colore %d/%d: %.1f s; tratti %.1f s (previsti %.1f: punti %d, linee %d), colori %.1f s (%d, %.0f ms l'uno, ripresi %d), controlli %.1f s; ripassati %d, "
                  "pausa %.4f, attese %d, foglio rimesso %d" % (
                      ultimo, len(piano["strati"]), t, t - diario["ripassa_s"] - diario["colori_s"], tratti, diario["punti"], diario["linee"], diario["colori_s"], diario["colori"],
                      1000 * diario["colori_s"] / max(1, diario["colori"]), diario["ripresi"], diario["ripassa_s"], self.ripassati, self.matita.pausa,
                      diario["attese"], diario["foglio"]), flush=True)
            diario.update(punti=0, linee=0, da=time.time(), ripassa_s=0.0, colori_s=0.0, colori=0, strati=ultimo if ultimo < len(piano["strati"]) else 0)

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
        storti.extend(k for k in ("matita", "contagocce", "colori", "colore1") if (posti[k]["x"], posti[k]["y"]) != (coi_nomi[k]["x"], coi_nomi[k]["y"]))
        if "finestra" in RESTO:
            posti["contagocce"] = None
        print("senza guardare i nomi:", {k: v and (v["n"], v["x"], v["y"]) for k, v in posti.items()}, "DIVERSI " + str(storti) if storti else "gli stessi", flush=True)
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
    vero_piano, vero_togli, vero_apri = pittore.piano, disegno._Quadro.togli_tavolozza, disegno._apri_immagine

    def piano(*a, **k):
        t = time.time()
        if diario["punti"]:
            print("        finora %.1f s: punti %d, linee %d, colori %.1f s" % (t - diario["da"], diario["punti"], diario["linee"], diario["colori_s"]), flush=True)
        p = vero_piano(*a, **k)
        diario.update(punti=0, linee=0, da=time.time(), colori_s=0.0, colori=0)
        print("        piano in %.1f s: %d colori, %d tratti, %d alzate, %.1f minuti previsti (velocita' %.2f, un colore %.3f s)" % (
            time.time() - t, len(p["strati"]), p["tratti"], p["alzate"], pittore.durata(p, 0, a[3]) / 60, a[3], p["cambio"]), flush=True)
        return p

    def togli(self, larga, alta):
        t = time.time()
        foto_schermo("con_tavolozza.jpg")
        fatto = vero_togli(self, larga, alta)
        print("tavolozza tolta:", fatto, "in %.1f s, il foglio ora e'" % (time.time() - t), disegno._misura_scritta(), "voluto", (larga, alta), flush=True)
        return fatto

    def apri(u, immagine):
        t = time.time()
        fatto = vero_apri(u, immagine) and "chiuso" not in RESTO
        print("foglio pronto", immagine.size, "aperto:", fatto, "in %.1f s" % (time.time() - t), flush=True)
        return fatto

    pittore.piano, disegno._Quadro.togli_tavolozza, disegno._apri_immagine = piano, togli, apri
    b = io.BytesIO()
    foto.save(b, "JPEG", quality=92)
    try:
        chiesto = {"immagine": base64.b64encode(b.getvalue()).decode(), "dettaglio": LIVELLO}
        if "cornice" in RESTO:
            scrivi = cornice.pensiero
            cornice.pensiero = lambda frase: (avanza(frase), scrivi(frase))[1]
            esito = pc_schermo.esegui("schermo_disegna", chiesto)
            print("ok" if esito.get("ok") else "NON FATTO", {k: v for k, v in esito.items() if k != "foto"}, "| fermato:", cornice.fermato(), flush=True)
            if not esito.get("ok") or cornice.fermato():
                foto_schermo("schermo.jpg")
                return 1
        else:
            print(disegno.disegna(chiesto, avanza))
    except Exception:  # noqa: BLE001
        traceback.print_exc(file=sys.stdout)
        foto_schermo("schermo.jpg")
        return 1
    foto_schermo("schermo.jpg")
    q = quadri[-1]
    fatto = Image.open(disegno._cartella_disegni() / (disegno.ULTIMA["id"] + ".png")).convert("RGB")
    fatto.save(USCITA / "disegno.png")
    grande = foto.resize(fatto.size, Image.LANCZOS)
    diff = ImageStat.Stat(ImageChops.difference(fatto, grande))
    print("a due passi (sfocate un po'), differenza dalla foto su 255:",
          [round(x, 2) for x in ImageStat.Stat(ImageChops.difference(*(x.filter(ImageFilter.GaussianBlur(1.2)) for x in (fatto, grande)))).mean])
    print("colori", q.colori, "tratti", q.tratti, "pixel ripassati", q.ripassati, "velocita' %.2f" % q.velocita)
    for nome, fila in zip(("colonne", "righe"), q.matita.mira or ()):
        cambi = [(i, m - i) for i, m in enumerate(fila) if not i or m - i != fila[i - 1] - i + 1]
        print("mira,", nome, "(da qui in poi, il mouse di quanto piu' in la'):", cambi[:12])
    print("strisce non controllate:", q.orlo)
    if tempi:
        print("dalla finestra dei colori: %d, il primo %.1f s, poi in media %.2f s" % (len(tempi), tempi[0], sum(tempi[1:]) / max(1, len(tempi) - 1)))
    print("dalla tavolozza:", bool(q.tavolozza), "pausa del contagocce", q.tavolozza and round(q.tavolozza.attesa, 3), "un colore %.3f s" % q.cambio())
    print("ripassati (dal colore, al colore, quanti, pausa):", persi[:25], len(persi))
    print("differenza media dalla foto, su 255:", [round(x, 2) for x in diff.mean])
    dove = tempfile.mkdtemp(prefix="jacksalva")
    r = disegno.salva({"disegni": [{"id": disegno.ULTIMA["id"], "nome": "Macchina arancione"}], "cartella": dove})
    print("salvato", r)
    f = Image.open(r["file"][0]).convert("RGB")
    f.save(USCITA / "salvato.png")
    copia = Image.open(disegno._cartella_disegni() / (disegno.ULTIMA["id"] + ".png")).convert("RGB")
    print("file", f.size, "copia", copia.size, "diversi in", ImageChops.difference(f, copia).getbbox() if f.size == copia.size else "misura diversa")
    print("rimasti nelle Immagini:", [x.name for x in disegno._cartella_immagini().glob("Jack*")])
    spostati, nel_centro = disegno._PAINT.get("avvisi"), avviso(quanti=True) if "avviso" in RESTO else ""
    if "avviso" in RESTO:
        print("avvisi spostati:", spostati, "| ancora nel centro notifiche:", nel_centro)
    if "cornice" in RESTO:
        print("scheda spenta a (secondi):", spenta or "mai")
    ok = ("avviso" not in RESTO or nel_centro == "2") and not spenta and max(diff.mean) < 12 and not storti and f.size == copia.size and (bool(q.tavolozza) or "finestra" in RESTO or "chiuso" in RESTO)
    print("TUTTO BENE" if ok else f"SENZA I NOMI NON TROVA {storti}" if storti else "NON SOMIGLIA")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
