"""Jack su un PC finto: due monitor, Windows e Mac, mouse tastiera e finestre veri (22/12/2026).

Gira SOLO sulle macchine usa e getta di GitHub (.github/workflows/pc-finti.yml): muove mouse e tastiera e attacca monitor.
I comandi passano da pc_strumenti.esegui, come quelli del Jack online. Il giudice non e' Jack: e' la finestra di prova, che
scrive in un file quello che le e' arrivato davvero."""
import base64
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import time

if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("Questa prova muove mouse e tastiera: gira solo sulle macchine di prova di GitHub.")
QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parents[1]))
sys.path.insert(0, str(QUI))
TMP = pathlib.Path(tempfile.mkdtemp())
os.environ.update(JACK_PC_DATI=str(TMP / "dati"), SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")
(TMP / "dati").mkdir()
SU_MAC = sys.platform == "darwin"
if SU_MAC:
    schermi_win = None
else:
    import schermi_win
from PIL import Image  # noqa: E402

from app import pc_strumenti  # noqa: E402

USCITA = pathlib.Path(os.environ.get("USCITA", "uscita")); USCITA.mkdir(exist_ok=True)
VIOLA, VERDE = "#C000C0", "#00A040"
esiti, foto_n = [], [0]
QUALE = os.environ.get("PARTE", "")  # una parte sola: uno, destra, sinistra, sopra, ingrandito (vuoto = tutto)


def ver(c, nome, extra=""):
    esiti.append((bool(c), nome))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"), flush=True)
    return bool(c)


def parte(nome):
    print(f"\n--- {nome}", flush=True)


TEMPI = {}


def J(azione, chat="uno", **a):
    inizio = time.time()
    r = pc_strumenti.esegui("schermo_" + azione, {"chat": chat, "titolo": f"Chat {chat}", **a})
    TEMPI.setdefault(azione, []).append(time.time() - inizio)
    if r.get("immagine"):
        foto_n[0] += 1
        dati = base64.b64decode(r["immagine"].split(",")[1])
        (USCITA / f"foto_{foto_n[0]:02}_{chat}.jpg").write_bytes(dati)
        r["img"] = Image.open(io.BytesIO(dati)).convert("RGB")
        r.pop("immagine")
    return r


def breve(r):
    return {k: (v if len(str(v)) < 400 else str(v)[:400]) for k, v in r.items() if k != "img"}


def programma():
    """PowerShell con un altro nome: la finestra di prova non deve sembrare un terminale (Jack li' dentro non scrive, apposta)."""
    import shutil
    p = TMP / "finestradiprova.exe"
    if not p.exists():
        shutil.copy(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe", p)
    return p


class Finestra:
    def __init__(self, titolo, x, y, colore):
        self.titolo, self.colore = titolo, tuple(int(colore[i:i + 2], 16) for i in (1, 3, 5))
        self.registro = TMP / f"{titolo.replace(' ', '_')}_{time.time_ns()}.txt"
        comando = ([sys.executable, str(QUI / "finestra_mac.py"), titolo, str(x), str(y), colore, str(self.registro)] if SU_MAC else
                   [str(programma()), "-STA", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(QUI / "finestra.ps1"), titolo,
                    colore, str(self.registro)])
        self.p = subprocess.Popen(comando, env={**os.environ, "FINESTRA_X": str(x), "FINESTRA_Y": str(y)}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        fine = time.time() + 40
        while not self.eventi("pronta") and time.time() < fine:
            time.sleep(0.2)
        if not self.eventi("pronta"):
            raise SystemExit(f"la finestra di prova «{titolo}» non si apre")
        print("finestra", titolo, self.eventi("pronta")[0], flush=True)
        time.sleep(1)

    def eventi(self, cosa):
        try:
            righe = self.registro.read_text("utf-8").splitlines()
        except OSError:
            return []
        return [d for d in map(json.loads, righe) if d["cosa"] == cosa]

    def aspetta(self, cosa, quanti, secondi=4):
        fine = time.time() + secondi
        while len(self.eventi(cosa)) < quanti and time.time() < fine:
            time.sleep(0.1)
        return self.eventi(cosa)

    @property
    def testo(self):
        time.sleep(0.4)
        e = self.eventi("testo")
        return e[-1]["v"].replace("\r\n", "\n") if e else ""

    def dove(self, img):
        """Il centro del riquadro colorato dentro la foto di Jack, e quanto e' largo."""
        punti = [(x, y) for y in range(0, img.height, 2) for x in range(0, img.width, 2)
                 if all(abs(a - b) < 40 for a, b in zip(img.getpixel((x, y)), self.colore))]
        if len(punti) < 50:
            return None
        xs, ys = sorted(p[0] for p in punti), sorted(p[1] for p in punti)
        return (xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2, xs[-1] - xs[0]

    def chiudi(self):
        self.p.kill(); self.p.wait()


def schermi():
    import mss
    with getattr(mss, "MSS", mss.mss)() as s:
        return [(m["left"], m["top"], m["width"], m["height"]) for m in s.monitors[1:]]


def centro_giusto(e, largo=380, alto=160, margine=6):
    return abs(e["x"] - largo / 2) <= margine and abs(e["y"] - alto / 2) <= margine


def giro(f, dove, numero=None, chat="uno"):
    """Tutto quello che Jack sa fare in una finestra: guardarla, cliccare un punto, un pulsante, scrivere, trascinare, scorrere."""
    J("nuova", chat)
    r = J("finestre", chat, porta_davanti=f.titolo)
    ver(r["ok"] and "Ora e' davanti" in r["testo"], f"{dove}: porta davanti la finestra", breve(r))
    r = J("guarda", chat)
    if not ver(r["ok"], f"{dove}: fa la foto", breve(r)):
        return
    if numero:
        ver(f"schermo {numero}" in r.get("nota", ""), f"{dove}: fotografa lo schermo {numero}, dove sta la finestra", r.get("nota"))
    p = f.dove(r["img"])
    if ver(p, f"{dove}: nella foto c'e' la finestra", "riquadro colorato non trovato"):
        n = len(f.eventi("giu"))
        c = J("clicca", chat, x=round(p[0]), y=round(p[1]))
        e = f.aspetta("giu", n + 1)[n:]
        ver(c["ok"] and len(e) == 1 and centro_giusto(e[0]), f"{dove}: il clic cade nel punto giusto", (breve(c), e))
        n = len(f.eventi("giu"))
        c = J("clicca", chat, x=round(p[0]), y=round(p[1]), doppio=True)
        e = f.aspetta("giu", n + 2)[n:]
        ver(c["ok"] and [q["n"] for q in e] == [1, 2], f"{dove}: doppio clic", (breve(c), e))
        n = len(f.eventi("giu"))
        c = J("clicca", chat, x=round(p[0]), y=round(p[1]), tasto="destro")
        e = f.aspetta("giu", n + 1)[n:]
        ver(c["ok"] and [q["t"] for q in e] == ["Right"], f"{dove}: clic destro", (breve(c), e))
        n, s = len(f.eventi("su")), p[2] / 380
        c = J("trascina", chat, punti=[[round(p[0] - 100 * s), round(p[1])], [round(p[0]), round(p[1] + 30 * s)], [round(p[0] + 100 * s), round(p[1])]])
        g, e = f.eventi("giu")[-1], f.aspetta("su", n + 1)[n:]
        ver(c["ok"] and e and abs(g["x"] - 90) < 9 and abs(e[-1]["x"] - 290) < 9, f"{dove}: trascina da un punto all'altro", (breve(c), g, e))
    r = J("elementi", chat)
    ver(r["ok"] and "Conta" in r["testo"] and "Nome" in r["testo"], f"{dove}: legge pulsanti e campi", breve(r))
    n = len(f.eventi("conta"))
    r = J("clicca_elemento", chat, nome="Conta")
    ver(r["ok"] and len(f.aspetta("conta", n + 1)) == n + 1, f"{dove}: preme il pulsante «Conta»", breve(r))
    r = J("clicca_elemento", chat, nome="Nome")
    ver(r["ok"], f"{dove}: clicca nel campo", breve(r))
    r = J("scrivi_testo", chat, testo="Prova 123", sostituisci=True)
    ver(r["ok"] and f.testo == "Prova 123", f"{dove}: scrive nel campo", (breve(r), f.testo))
    accenti = "Perché «così»?\nÈ già € 5"
    r = J("scrivi_testo", chat, testo=accenti, sostituisci=True)
    ver(r["ok"] and f.testo == accenti, f"{dove}: accenti e piu' righe", (breve(r), f.testo))
    J("premi_tasti", chat, tasti="ctrl+a"); J("premi_tasti", chat, tasti="ctrl+c"); J("premi_tasti", chat, tasti="canc")
    vuoto = f.testo
    r = J("premi_tasti", chat, tasti="ctrl+v")
    ver(vuoto == "" and f.testo == accenti, f"{dove}: seleziona, copia, cancella, incolla coi tasti", (breve(r), vuoto, f.testo))
    r = J("guarda", chat)
    p = f.dove(r["img"]) if r["ok"] else None
    if p:
        s, n = p[2] / 380, len(f.eventi("scorso"))
        c = J("scorri", chat, x=round(p[0] + 310 * s), y=round(p[1]), direzione="giu", quantita=5)
        e = f.aspetta("scorso", n + 1)[n:]
        ver(c["ok"] and e and e[-1]["v"] > 0, f"{dove}: scorre l'elenco", (breve(c), e))
    r = J("testo", chat, cerca="Conta")
    m = re.search(r"\[(\d+),(\d+)\] Conta", r.get("testo", ""))
    if not m:
        import mss
        with getattr(mss, "MSS", mss.mss)() as sc:
            for i, q in enumerate(sc.monitors[1:]):
                g = sc.grab(q); Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX").save(USCITA / f"non_letto_{i}_{foto_n[0]}.png")
        print("     tutte le scritte:", J("testo", chat).get("testo"), flush=True)
    if ver(m, f"{dove}: legge le scritte", breve(r)):
        n = len(f.eventi("conta"))
        c = J("clicca", chat, x=int(m.group(1)), y=int(m.group(2)))
        ver(c["ok"] and len(f.aspetta("conta", n + 1)) == n + 1, f"{dove}: clicca su una scritta letta", (r["testo"], breve(c)))
    J("fine", chat)


def riscontro(f):
    """Il controllo dopo ogni gesto, prima nella finestra di prova e poi in programmi per cui Jack non ha niente di apposta."""
    J("nuova"); J("finestre", porta_davanti=f.titolo)
    p = f.dove(J("guarda")["img"])
    J("clicca", x=round(p[0]), y=round(p[1]))
    r = J("clicca", x=round(p[0]), y=round(p[1]))  # il riquadro colorato non fa niente quando lo si clicca
    ver(r["ok"] and (r.get("riscontro") or {}).get("a_vuoto"), "clic dove non succede niente: lo dice", breve(r))
    r = J("clicca_elemento", nome="Nome"); r = J("scrivi_testo", testo="Verdolini", sostituisci=True, mi_aspetto="verdolini")
    ver(r["ok"] and r["riscontro"]["effetto"] == "cambiato" and r["riscontro"]["atteso"] is True, "scrive, e vede quello che si aspettava", breve(r))
    r = J("scrivi_testo", testo="Bianchi", sostituisci=True, mi_aspetto="Fattura salvata")
    ver(r["ok"] and r["riscontro"]["atteso"] is False, "quello che si aspettava non c'e': lo dice", breve(r))
    J("fine")
    if SU_MAC:
        return
    for cosa in ("charmap", "write", "msinfo32", "regedit", "perfmon", "dfrgui"):  # programmi veri, mai visti
        J("nuova")
        r = J("apri", cosa=cosa)
        if not r["ok"] or "Adesso" not in r["testo"]:
            print("     salto", cosa, breve(r), flush=True); continue
        m = re.search(r"finestra «(.+?)»", r["testo"])
        g = J("premi_tasti", tasti="alt")
        voci = re.findall(r"(\d+)\. (?:voce di menu|casella|scheda|menu a tendina): ([^\n(\[]+)", g.get("testo", "") if g["ok"] else r["testo"])
        print("    ", cosa, "->", m and m.group(1), "| da toccare:", voci[:6], flush=True)
        J("premi_tasti", tasti="esc")
        if voci:
            J("elementi")
            c = J("clicca_elemento", numero=int(voci[0][0]), nome=voci[0][1].strip())
            print("     clic:", breve(c), flush=True)
            ver(not c["ok"] or c["riscontro"]["effetto"] == "cambiato", f"{cosa}: il clic su «{voci[0][1].strip()}» si vede", breve(c))
            J("premi_tasti", tasti="esc")
        for _ in range(2):
            v = J("premi_tasti", tasti="f24")  # un tasto che nessun programma usa
        ver(not v["ok"] or v["riscontro"].get("effetto") != "cambiato" or cosa == "perfmon", f"{cosa}: un tasto che non fa niente non passa per riuscito", breve(v))
        J("chiudi", cosa=(m.group(1) if m else cosa), senza_salvare=True); J("fine")


def due_chat(a, b, dove):
    """Due chat insieme: ognuna scrive nella sua finestra, sei volte, e nessuna sbaglia."""
    guai = []

    def lavora(f, chat):
        for i in range(6):  # ogni scritta e' una richiesta sua, come in due chat vere: alla fine lascia il posto all'altra
            J("nuova", chat)
            r = J("finestre", chat, porta_davanti=f.titolo)
            if not r["ok"]:
                guai.append((chat, breve(r)))
            for prova in range(3):
                r = J("clicca_elemento", chat, nome="Nome")
                r = J("scrivi_testo", chat, testo=f"{chat} {i}", sostituisci=True) if r["ok"] else r
                if r["ok"]:
                    break
                print("     riprovo:", chat, i, breve(r), flush=True)
                J("finestre", chat, porta_davanti=f.titolo)
            J("fine", chat)
            if not r["ok"]:
                guai.append((chat, i, breve(r)))
            time.sleep(0.3)
    n = len(a.eventi("testo")), len(b.eventi("testo"))
    fili = [threading.Thread(target=lavora, args=(a, "alfa")), threading.Thread(target=lavora, args=(b, "beta"))]
    inizio = time.time()
    for t in fili: t.start()
    for t in fili: t.join(240)
    ta, tb = [e["v"] for e in a.eventi("testo")[n[0]:]], [e["v"] for e in b.eventi("testo")[n[1]:]]
    ver(a.testo == "alfa 5" and b.testo == "beta 5" and not guai, f"{dove}: due chat insieme finiscono tutte e due", (a.testo, b.testo, guai))
    ver(not any("beta" in t for t in ta) and not any("alfa" in t for t in tb), f"{dove}: nessuna scrive nella finestra dell'altra", (ta[-9:], tb[-9:]))
    ver(all(any(f"{c} {i}" == t for t in tt) for c, tt in (("alfa", ta), ("beta", tb)) for i in range(6)), f"{dove}: nessuna scritta persa")
    print(f"     {time.time() - inizio:.1f} s per 12 scritture", flush=True)


class Secondo:
    """Il secondo monitor finto."""
    p = None

    def metti(self, x, y, w, h, grande=100):
        if SU_MAC:
            self.stacca()
            self.p = subprocess.Popen([str(QUI / "schermo_mac"), str(w), str(h), str(x), str(y), "1" if grande == 200 else "0"],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            print("monitor finto:", self.p.stdout.readline().strip(), flush=True)
            time.sleep(2)
        else:
            print("monitor finto:", schermi_win.metti(x, y, w, h), schermi_win.ingrandisci(grande), schermi_win.finto(), flush=True)
        s = schermi()
        print("schermi:", s, flush=True)
        return next((q for q in s if q[:2] != (0, 0)), None)

    def stacca(self):
        if SU_MAC:
            if self.p:
                self.p.stdin.close(); self.p.wait(10); self.p = None
                time.sleep(3)
        else:
            schermi_win.metti(0, 0, 0, 0)


def main():
    parte("Il PC finto")
    print(sys.platform, "schermi:", schermi())
    r = J("stato")
    ver(r["ok"] and r["disponibile"], "Jack puo' usare questo PC", breve(r))
    if SU_MAC:
        import ApplicationServices as AS
        import Quartz as Q
        ver(AS.AXIsProcessTrusted(), "permesso Accessibilita'")
        ver(Q.CGPreflightScreenCaptureAccess(), "permesso Registrazione schermo")
    a = Finestra("Prova Alfa", 60, 60, VIOLA)
    solo_uno = len(schermi()) == 1

    if QUALE in ("", "uno") and (SU_MAC or solo_uno):
        parte("Un solo schermo")
        giro(a, "schermo unico")
        parte("Ha funzionato? Il controllo dopo ogni gesto")
        riscontro(a)

    s2 = Secondo()
    primo = next(s for s in schermi() if s[:2] == (0, 0))
    posti = [("a destra", primo[2], 0, 1920, 1080, 100), ("a sinistra", -1920, 0, 1920, 1080, 100),
             ("sopra", 0, -1080, 1920, 1080, 100),
             ("grande, a sinistra, ingrandito", -1920 if SU_MAC else -2560, 100, *((1920, 1080, 200) if SU_MAC else (2560, 1440, 150)))]
    for nome, x, y, w, h, grande in posti:
        if QUALE and QUALE != nome.split()[-1].split(",")[0]:
            continue
        parte(f"Secondo monitor {nome} ({x}, {y}, {w}x{h}, {grande}%)")
        z = s2.metti(x, y, w, h, grande)
        if not ver(z and len(schermi()) == 2, f"{nome}: il PC finto ha due schermi", schermi()):
            continue
        b = Finestra("Prova Beta", z[0] + 300, z[1] + 200, VERDE)
        giro(b, nome, 2)
        giro(a, f"{nome}, finestra sul principale", 1)
        due_chat(a, b, nome)
        if nome == "a sinistra":
            parte("Foto di uno schermo scelto, finestra a cavallo, monitor staccato")
            J("nuova"); J("finestre", porta_davanti="Prova Beta")
            r = J("guarda", schermo=1)
            p = a.dove(r["img"]) if r["ok"] else None
            n = len(a.eventi("giu"))
            c = J("clicca", x=round(p[0]), y=round(p[1])) if p else r
            e = a.aspetta("giu", n + 1)[n:]
            ver(p and c["ok"] and len(e) == 1 and centro_giusto(e[0]), "foto dello schermo 1 con davanti una finestra del 2: il clic va sull'1", (breve(c), e))
            r = J("guarda", schermo=3)
            ver(not r["ok"] and "2 schermi" in r["errore"], "schermo 3: dice che ce ne sono due", breve(r))
            c2 = Finestra("Prova Cavallo", -590, 420, "#E07000")
            giro(c2, "a cavallo dei due schermi")
            c2.chiudi()
            if not SU_MAC:
                import ctypes
                from ctypes import wintypes
                J("nuova", "gamma"); J("finestre", "gamma", porta_davanti="Prova Alfa")
                pos = wintypes.POINT(); ctypes.windll.user32.GetCursorPos(ctypes.byref(pos))
                l = J("finestra_leggi", "gamma", finestra="Prova Beta")
                m = re.search(r"(\d+)[^\n]*Conta", l.get("testo", "").split("\n", 1)[-1])
                n = len(b.eventi("conta"))
                u = J("finestra_usa", "gamma", finestra="Prova Beta", numero=int(m.group(1)) if m else 0, nome="Conta")
                dopo = wintypes.POINT(); ctypes.windll.user32.GetCursorPos(ctypes.byref(dopo))
                ver(u["ok"] and len(b.aspetta("conta", n + 1)) == n + 1 and (pos.x, pos.y) == (dopo.x, dopo.y),
                    "preme un pulsante sull'altro schermo senza muovere il mouse", (breve(l), breve(u)))
                J("fine", "gamma")
            J("nuova"); J("finestre", porta_davanti="Prova Beta")
            r = J("guarda")
            p = b.dove(r["img"]) if r["ok"] else None
            s2.stacca()
            print("staccato:", schermi(), flush=True)
            n = len(a.eventi("giu")) + len(b.eventi("giu"))
            c = J("clicca", x=round(p[0]), y=round(p[1])) if p else r
            time.sleep(1)
            ver(p and not c["ok"] and len(a.eventi("giu")) + len(b.eventi("giu")) == n,
                "monitor staccato dopo la foto: non clicca a caso", breve(c))
            J("nuova"); r = J("finestre", porta_davanti="Prova Beta")
            r = J("guarda")
            ver(r["ok"] and b.dove(r["img"]), "e poi ritrova la finestra sullo schermo rimasto", breve(r))
        b.chiudi()
    a.chiudi()

    if SU_MAC and QUALE in ("", "uno"):
        parte("Programmi veri del Mac")
        s2.stacca()
        J("nuova")
        r = J("apri", cosa="Calcolatrice")
        ver(r["ok"] and "Calculator" in r["testo"], "apre la Calcolatrice col nome italiano", breve(r))
        print(breve(J("elementi")))
        J("scrivi_testo", testo="12*7"); r = J("premi_tasti", tasti="invio")
        r2 = J("elementi")
        J("guarda")
        ver("84" in str(r) + str(r2), "la usa: 12*7 fa 84", (breve(r), breve(r2)))
        r = J("chiudi", cosa="Calcolatrice")
        ver(r["ok"] and r.get("esito") == "chiuso", "la chiude davvero", breve(r))
        r = J("apri", cosa="TextEdit"); J("premi_tasti", tasti="cmd+n"); time.sleep(1)
        J("scrivi_testo", testo="Ciao dal Mac finto")
        r = J("elementi")
        ver("Ciao dal Mac finto" in str(r), "scrive in TextEdit", breve(r))
        J("guarda")
        r = J("chiudi", cosa="TextEdit")
        ver(r["ok"] and r.get("esito") == "aperto" and r["restano"][0]["scelte"], "chiudere TextEdit con un testo non salvato: dice cosa chiede",
            breve(r))
        r = J("chiudi", cosa="TextEdit", senza_salvare=True)
        ver(r["ok"] and r.get("esito") == "chiuso", "«senza salvare»: lo chiude", (breve(r), breve(J("elementi"))))
        for sito in ("https://example.com", "https://example.org"):
            r = J("apri", cosa=sito, browser="chrome")
            time.sleep(4)
        r2 = J("elementi")
        J("guarda")
        ver(r["ok"] and "Example Domain" in str(r2), "apre un sito in Chrome e lo legge", (breve(r), breve(r2)))
        r = J("chiudi", cosa="Google Chrome")
        ver(r["ok"] and r.get("esito") == "chiuso", "chiude Chrome con due schede", breve(r))


try:
    main()
finally:
    male = [n for ok, n in esiti if not ok]
    print("\nTempi (media, massimo, quante):", {k: (round(sum(v) / len(v), 1), round(max(v), 1), len(v)) for k, v in TEMPI.items()})
    print(f"\n{len(esiti) - len(male)} riuscite su {len(esiti)}" + ("" if not male else "\nDA SISTEMARE:\n- " + "\n- ".join(male)))
sys.exit(1 if male else 0)
