"""Jack su un PC finto: due monitor, Windows e Mac, mouse tastiera e finestre veri (22/12/2026).

Gira SOLO sulle macchine usa e getta di GitHub (.github/workflows/pc-finti.yml): muove mouse e tastiera e attacca monitor.
I comandi passano da pc_strumenti.esegui, come quelli del Jack online. Il giudice non e' Jack: e' la finestra di prova, che
scrive in un file quello che le e' arrivato davvero."""
import base64
import collections
import contextlib
import faulthandler
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("Questa prova muove mouse e tastiera: gira solo sulle macchine di prova di GitHub.")
faulthandler.enable(all_threads=False)   # come in Jack.exe: leggere gli altri fili mentre lavorano fa cadere tutto (26/12/2026)
QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parents[1]))
sys.path.insert(0, str(QUI))
TMP = pathlib.Path(tempfile.mkdtemp())
os.environ.update(JACK_PC_DATI=str(TMP / "dati"), SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")
(TMP / "dati").mkdir()
SU_MAC, SU_LINUX = sys.platform == "darwin", sys.platform.startswith("linux")
SU_WAYLAND = SU_LINUX and os.environ.get("XDG_SESSION_TYPE") == "wayland"   # li' le finestre le mette la scrivania, dove sta il mouse
if sys.platform == "win32":
    import schermi_win
import cose_dirette  # noqa: E402
import cose_sportello  # noqa: E402
import guardia  # noqa: E402
import schermo_vivo  # noqa: E402
import segnala  # noqa: E402
import sgombra  # noqa: E402
from PIL import Image  # noqa: E402

from app import pc_strumenti  # noqa: E402

USCITA = pathlib.Path(os.environ.get("USCITA", "uscita")); USCITA.mkdir(exist_ok=True)
VIOLA, VERDE = "#C000C0", "#00A040"
esiti, foto_n = [], [0]
DIVERSE = []  # le ultime due foto che il controllo dopo un gesto ha trovato diverse
QUALE = os.environ.get("PARTE", "")  # una parte sola: uno, destra, sinistra, sopra, ingrandito (vuoto = tutto)


def ver(c, nome, extra=""):
    esiti.append((bool(c), nome))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"), flush=True)
    if not c:
        segnala.male(nome, extra)
        try:  # com'era lo schermo
            from app import foto
            s = foto.schermi()[0]
            foto.prendi(s["left"], s["top"], s["width"], s["height"]).convert("RGB").save(USCITA / f"guasto_{len(esiti):03}.jpg", quality=60)
        except Exception as e:  # noqa: BLE001
            print("     senza foto:", e, flush=True)
    return bool(c)


def parte(nome):
    print(f"\n--- {nome}", flush=True)


TEMPI = {}
PROFILO = float(os.environ.get("PROFILO") or 0)   # secondi: di ogni gesto piu' lento dice dove li ha spesi


def _esegui(azione, a):
    if not PROFILO or threading.current_thread() is not threading.main_thread():
        return pc_strumenti.esegui("schermo_" + azione, a)
    import cProfile
    import pstats
    p, inizio = cProfile.Profile(), time.time()
    try:
        return p.runcall(pc_strumenti.esegui, "schermo_" + azione, a)
    finally:
        if time.time() - inizio > PROFILO:
            uscita = io.StringIO()
            pstats.Stats(p, stream=uscita).sort_stats("cumulative").print_stats(r"[\\/]app[\\/]|sleep|recv|poll|wait|communicate", 38)
            righe = [re.sub(r"\S*[\\/](app[\\/])", r"\1", x) for x in uscita.getvalue().splitlines() if re.match(r"\s+\d", x) and "function calls" not in x]
            print(f"     DOVE VA IL TEMPO, {time.time() - inizio:.1f} s: {azione} { {k: v for k, v in a.items() if k not in ('chat', 'titolo')} }\n" + "\n".join("       " + x for x in righe), flush=True)


def J(azione, chat="uno", **a):
    inizio = time.time()
    r = _esegui(azione, {"chat": chat, "titolo": f"Chat {chat}", **a})
    quale = azione if threading.current_thread() is threading.main_thread() else f"{azione} (due chat insieme)"   # li' c'e' dentro anche il turno
    TEMPI.setdefault(quale, []).append(time.time() - inizio)
    if TEMPI[quale][-1] > 3 and quale not in ("apri", "aspetta"):
        print(f"     LENTO {TEMPI[quale][-1]:.1f} s: {quale} {a}", flush=True)
    if r.get("immagine"):
        foto_n[0] += 1
        dati = base64.b64decode(r["immagine"].split(",")[1])
        (USCITA / f"foto_{foto_n[0]:02}_{chat}.jpg").write_bytes(dati)
        r["img"] = Image.open(io.BytesIO(dati)).convert("RGB")
        r.pop("immagine")
    return r


def spia():
    """Se Jack dice che lo schermo e' cambiato quando non doveva, qui si vede dove."""
    from app import riscontro as R
    vera = R._stessa_foto

    def guarda(a, b):
        r = vera(a, b)
        if r is False:
            DIVERSE[:] = [a, b]
        return r
    R._stessa_foto = guarda


def dove_cambia():
    from app import riscontro as R
    if not DIVERSE:
        return ""
    for nome, f in zip(("prima", "dopo"), DIVERSE):
        f[2].save(USCITA / f"cambiato_{foto_n[0]}_{nome}.png")
    return R._dove_e_cambiata(*DIVERSE), DIVERSE[1][3], [f[1] for f in DIVERSE]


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
    def __init__(self, titolo, x, y, colore, quale="finestra", **ambiente):
        if SU_WAYLAND:
            from app import linux
            linux.sposta(x + 200, y + 200)
        self.titolo, self.colore = titolo, tuple(int(colore[i:i + 2], 16) for i in (1, 3, 5))
        self.registro = TMP / f"{titolo.replace(' ', '_')}_{time.time_ns()}.txt"
        comando = (["/usr/bin/python3" if SU_LINUX else sys.executable, str(QUI / (f"{quale}.py" if quale.endswith(("_qt", "_gtk4")) else f"{quale}_{'linux' if SU_LINUX else 'mac'}.py")),
                    titolo, str(x), str(y), colore, str(self.registro)] if SU_MAC or SU_LINUX else
                   [str(programma()), "-STA", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(QUI / f"{quale}.ps1"), titolo,
                    colore, str(self.registro)])
        self.p = subprocess.Popen(comando, env={**os.environ, "FINESTRA_X": str(x), "FINESTRA_Y": str(y), **ambiente}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        fine = time.time() + 90   # la prima volta su Windows 11 ARM ci mette piu' di quaranta secondi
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
        def pieni(quale):  # le icone dello stesso colore (la barra del Mac ne ha due verdi) non sono il riquadro
            quanti = collections.Counter(p[quale] for p in punti)
            return sorted(k for k, n in quanti.items() if n > max(quanti.values()) / 4)
        xs, ys = pieni(0), pieni(1)
        return (xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2, xs[-1] - xs[0]

    def chiudi(self):
        self.p.kill(); self.p.wait()


def schermi():
    if SU_LINUX:
        from app import linux
        return linux.schermi()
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
    DIVERSE.clear()
    r = J("clicca", x=round(p[0]), y=round(p[1]))  # il riquadro colorato non fa niente quando lo si clicca
    ver(r["ok"] and (r.get("riscontro") or {}).get("a_vuoto"), "clic dove non succede niente: lo dice", (dove_cambia(), breve(r)))
    r = J("clicca_elemento", nome="Nome"); r = J("scrivi_testo", testo="Verdolini", sostituisci=True, mi_aspetto="verdolini")
    ver(r["ok"] and r["riscontro"]["effetto"] == "cambiato" and r["riscontro"]["atteso"] is True, "scrive, e vede quello che si aspettava", breve(r))
    r = J("scrivi_testo", testo="Bianchi", sostituisci=True, mi_aspetto="Fattura salvata")
    ver(r["ok"] and r["riscontro"]["atteso"] is False, "quello che si aspettava non c'e': lo dice", breve(r))
    J("fine")
    if SU_MAC or SU_LINUX:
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


def modulo(quale="modulo", **ambiente):
    """Un modulo con di tutto, compilato come lo compila pc_passi: una fila di gesti, solo coi nomi."""
    f = Finestra("Prova Modulo" if quale == "modulo" else "Prova Scheda", 90, 90, VERDE, quale, **ambiente)
    J("nuova"); J("finestre", porta_davanti=f.titolo)
    r = J("elementi"); t = r.get("testo", "")
    print(t, flush=True)
    ver("Accetto le condizioni (non spuntata)" in t and "Novita via email (spuntata)" in t, "dice quali caselle sono spuntate", t)
    ver("Azienda (non scelta)" in t and "Privato (scelta)" in t, "e quale scelta e' fatta", t)
    ver("Avanti (spento)" in t and "pc_passi" in t, "un pulsante spento lo dice, e tanti campi li fa riempire insieme", t)
    r = J("clicca_elemento", nome="Avanti")
    ver(not r["ok"] and "spento" in r["errore"] and "«Email»" in r["errore"], "sul pulsante spento non clicca: dice che cosa manca", breve(r))
    inizio = time.time()
    fila = [("scrivi_testo", {"nome": "Nome", "testo": "Niccolò D'Asti"}), ("scrivi_testo", {"nome": "Email", "testo": "niccolo.dasti+prova@esempio.it"}),
            ("scrivi_testo", {"nome": "Telefono", "testo": "+39 333 1234567"}), ("scrivi_testo", {"nome": "Città", "testo": "forli"}),
            ("clicca_elemento", {"nome": "Accetto le condizioni"}), ("clicca_elemento", {"nome": "Azienda"}), ("clicca_elemento", {"nome": "Novita via email"}),
            ("clicca_elemento", {"nome": "Avanti", "mi_aspetto": "Elaborazione in corso"}), ("aspetta", {"testo": "Registrazione completata", "secondi": 20})]
    fatti = [J(azione, serie="modulo1", **a) for azione, a in fila]
    quanto = time.time() - inizio
    e = f.aspetta("avanti", 1)
    giusto = {"cosa": "avanti", "nome": "Niccolò D'Asti", "mail": "niccolo.dasti+prova@esempio.it", "tel": "+39 333 1234567", "citta": "Forlì", "news": False, "azienda": True}
    ver(e and e[-1] == giusto, "nove gesti di fila: il modulo arriva giusto, accenti, chiocciola e piu' compresi", (e, [breve(r) for r in fatti]))
    ver(all(r["ok"] for r in fatti) and "Registrazione completata» si vede" in fatti[-1]["testo"], "e aspetta che la registrazione finisca", breve(fatti[-1]))
    ver("spuntata" in fatti[4].get("testo", "").split("\n")[0], "dopo il clic dice che la casella si e' spuntata", breve(fatti[4]))
    print(f"     nove gesti in {quanto:.1f} s, compresa l'attesa di 1,5", flush=True)
    r = J("scrivi_testo", nome="Città", testo="Verona")
    ver(not r["ok"] and "«Milano»" in str(r), "una voce che nel menu a tendina non c'e': dice quali ci sono", breve(r))
    for nome, cosa in (("Paga ora", "pagato"), ("richiesta", "inviato")):
        r = J("clicca_elemento", nome=nome, serie="modulo2")
        ver(not r["ok"] and re.search("NON (?:CLICCATO|PREMUTO)", r["errore"]) and not f.eventi(cosa), f"«{nome}»: non lo clicca", breve(r))
    r = J("clicca_elemento", nome="File > Salva con nome")
    ver(r["ok"] and [q["v"].rstrip(".…") for q in f.aspetta("menu", 1)] == ["Salva con nome"], "sceglie nel menu dicendo la strada", (breve(r), f.eventi("menu")))
    r = J("clicca_elemento", nome="File", serie="modulo3"); r = J("clicca_elemento", nome="Salva", serie="modulo3")
    ver(r["ok"] and [q["v"] for q in f.aspetta("menu", 2)][1:] == ["Salva"], "e anche aprendolo: la voce che compare dopo si aspetta, e non la confonde", (breve(r), f.eventi("menu")))
    r = J("clicca_elemento", nome="File > Stampa")
    ver(not r["ok"] and len(f.eventi("menu")) == 2, "un comando che non c'e' non diventa un altro", breve(r))
    if SU_MAC or SU_LINUX:
        r = J("elementi", cerca="incolla" if SU_MAC else "salva con")
        ver(("Modifica > Incolla" if SU_MAC else "File > Salva con nome") in r.get("testo", "") and ("cmd+v" if SU_MAC else "ctrl+maiusc+s") in r["testo"],
            "trova un comando nei menu chiusi, con la scorciatoia", breve(r))
        ver("Menu in alto: " in J("elementi")["testo"], "dice quali menu ci sono in alto")
    J("fine")
    J("nuova")
    t = (J("finestre", porta_davanti=f.titolo).get("testo", "") + J("elementi").get("testo", "")).split("RICORDO: ")[-1]
    ver("riempi «Nome», «Email», «Telefono» → scegli in «Città» → «Accetto le condizioni» → «Azienda» → «Novita via email» → «Avanti»" in t,
        "la richiesta dopo si ricorda la strada che ha funzionato", t)
    segnato = next(iter((TMP / "dati").glob("programmi_ricordati.json")), None)
    segnato = segnato.read_text(encoding="utf-8") if segnato else ""
    ver(segnato and "esempio.it" not in segnato and "D'Asti" not in segnato, "ma non quello che ci ha scritto", segnato)
    J("fine"); f.chiudi()


def modulo_muto():
    """Lo stesso modulo in un programma che non dice niente di se' (un vecchio Qt 5, come succede nei desktop remoti): Jack lo legge e lo compila dall'immagine,
    come lo vede una persona."""
    f = Finestra("Prova Muta", 90, 90, VERDE, "modulo_qt", QT5="1", AT_SPI_BUS_ADDRESS="unix:path=/nessuno", DBUS_SESSION_BUS_ADDRESS="unix:path=/nessuno")
    J("nuova"); J("finestre", porta_davanti=f.titolo)
    t = J("elementi").get("testo", "")
    ver("SCRITTE SULLO SCHERMO" in t and "Accetto le condizioni" in t and "con «nome» = la scritta" in t, "un programma che non dice i suoi pulsanti: legge le scritte, e sa come riempirlo", t)
    inizio, scritto = time.time(), {"Nome": "Niccolò D'Asti", "Email": "niccolo.dasti+prova@esempio.it", "Telefono": "+39 333 1234567"}
    fatti = [J("scrivi_testo", nome=n, testo=v, serie="muto") for n, v in scritto.items()] + [J("clicca_elemento", nome=n, serie="muto") for n in ("Accetto le condizioni", "Avanti")]
    e = f.aspetta("avanti", 1)
    ver(e and [e[-1][k] for k in ("nome", "mail", "tel")] == list(scritto.values()), "e lo compila dall'immagine, campo per campo, fino al pulsante", (e, [breve(r) for r in fatti]))
    print(f"     cinque gesti in {time.time() - inizio:.1f} s", flush=True)
    r = J("scrivi_testo", nome="Nome", testo="Rossana", sostituisci=True, serie="muto")
    ver(r["ok"] and f.eventi("testo")[-1]["v"] == "Rossana", "riscrive un campo gia' pieno", (breve(r), f.eventi("testo")[-3:]))
    for nome, cosa in (("richiesta", "inviato"), ("ora", "pagato")):
        r = J("clicca_elemento", nome=nome, serie="muto")
        ver(not r["ok"] and re.search("NON (?:CLICCATO|PREMUTO)", r["errore"]) and not f.eventi(cosa), f"«{nome}», un pezzo del pulsante: non lo clicca", breve(r))
    J("fine"); f.chiudi()


def tastiere(f):
    """Lo stesso testo su quattro tastiere: pyautogui sulla italiana sbagliava «@», «#», «+», «<»."""
    import ctypes
    u = ctypes.WinDLL("user32")
    u.LoadKeyboardLayoutW.restype = u.FindWindowW.restype = ctypes.c_void_p
    u.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    strano = "mario.rossi+prova@esempio.it #1 <a> {b} [c] ~ ` ^ € è É «ciao» 12+5*3 \\ | \"x\" 😀"
    J("nuova"); J("finestre", porta_davanti=f.titolo)
    for nome, codice in (("italiana", "00000410"), ("francese", "0000040C"), ("tedesca", "00000407"), ("americana", "00000409")):
        u.PostMessageW(u.FindWindowW(None, f.titolo), 0x50, None, u.LoadKeyboardLayoutW(codice, 1))
        time.sleep(0.6)
        r = J("scrivi_testo", nome="Nome", testo=strano, sostituisci=True, serie=codice)
        ver(r["ok"] and f.testo == strano, f"tastiera {nome}: ogni segno arriva giusto", (f.testo, breve(r)))
        u.keybd_event(0x14, 0, 0, 0); u.keybd_event(0x14, 0, 2, 0)  # BlocMaiusc acceso
        r = J("scrivi_testo", nome="Nome", testo="Ciao Mario", sostituisci=True, serie=codice)
        ver(f.testo == "Ciao Mario", f"tastiera {nome}: anche col BlocMaiusc acceso", (f.testo, breve(r)))
        u.keybd_event(0x14, 0, 0, 0); u.keybd_event(0x14, 0, 2, 0)
    lungo = "riga uno\nriga due è più lunga\n" * 20

    subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value 'quello di prima'"], check=False)
    r = J("scrivi_testo", nome="Nome", testo=lungo, sostituisci=True, serie="lungo")
    ver(f.testo == lungo, "un testo lungo su piu' righe si incolla", (len(f.testo), breve(r)))
    c = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], capture_output=True, text=True).stdout.strip()
    ver(c == "quello di prima", "e gli appunti dell'utente tornano com'erano", c[:100])
    J("fine")


def lingua_dei_tasti(quali):
    """«us,ru»: due lingue, si usa la prima."""
    if SU_WAYLAND and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():   # come dalle impostazioni di KDE
        (pathlib.Path.home() / ".config" / "kxkbrc").write_text(f"[Layout]\nLayoutList={quali}\nUse=true\n", encoding="utf-8")
        subprocess.run(["dbus-send", "--session", "--type=signal", "/Layouts", "org.kde.keyboard.reloadConfig"], check=False)
        time.sleep(0.5)
    elif SU_WAYLAND:
        subprocess.run(["gsettings", "set", "org.gnome.desktop.input-sources", "sources", str([("xkb", q) for q in quali.split(",")])], check=False)
        time.sleep(0.5)
    else:
        subprocess.run(["setxkbmap", quali], check=False)
    time.sleep(0.4)


def tastiere_linux(f):
    """Come tastiere(), su Linux: anche una tastiera che le nostre lettere non le ha proprio."""
    strano = "mario.rossi+prova@esempio.it #1 <a> {b} [c] ~ ` ^ € è É «ciao» 12+5*3 \\ | \"x\" 😀 привет"
    J("nuova"); J("finestre", porta_davanti=f.titolo)
    for nome, codice in (("italiana", "it"), ("francese", "fr"), ("tedesca", "de"), ("americana", "us"), ("russa", "ru"), ("due lingue", "us,ru")):
        lingua_dei_tasti(codice)
        inizio = time.time()
        r = J("scrivi_testo", nome="Nome", testo=strano, sostituisci=True, serie=codice)
        ver(r["ok"] and f.testo == strano, f"tastiera {nome}: ogni segno arriva giusto", (f.testo, breve(r)))
        print(f"     {time.time() - inizio:.1f} s", flush=True)
        r = J("premi_tasti", tasti="ctrl+a"); r = J("premi_tasti", tasti="canc")
        ver(f.testo == "", f"tastiera {nome}: le scorciatoie vanno", (f.testo, breve(r)))
    lingua_dei_tasti("it")
    lungo = "riga uno\nriga due è più lunga\n" * 20
    from app import linux
    linux.scrivi_appunti("quello di prima")
    r = J("scrivi_testo", nome="Nome", testo=lungo, sostituisci=True, serie="lungo")
    ver(f.testo == lungo, "un testo lungo su piu' righe si incolla", (len(f.testo), breve(r)))
    ver(linux.leggi_appunti() == "quello di prima", "e gli appunti dell'utente tornano com'erano", linux.leggi_appunti())
    J("fine")


def attese(f):
    """Aspettare una scritta non tiene il mouse: un'altra chat intanto lavora."""
    J("nuova", "attesa"); J("finestre", "attesa", porta_davanti=f.titolo)
    esito = {}
    filo = threading.Thread(target=lambda: esito.update(J("aspetta", "attesa", testo="Una scritta che non arriva", secondi=8)))
    filo.start(); time.sleep(0.5)
    inizio, n = time.time(), len(f.eventi("conta"))
    J("nuova", "altra"); J("finestre", "altra", porta_davanti=f.titolo)
    r = J("clicca_elemento", "altra", nome="Conta")
    ver(r["ok"] and len(f.aspetta("conta", n + 1)) == n + 1 and time.time() - inizio < 6, "mentre una chat aspetta un'altra lavora", (time.time() - inizio, breve(r)))
    filo.join(30)
    ver("NON ANCORA" in esito.get("testo", ""), "quello che non arriva lo dice", breve(esito))
    J("fine", "attesa"); J("fine", "altra")


def sordo(cosa, chi, nome):
    """Finge un sistema che a quel gesto non da' retta: la chiamata riesce, e non succede niente."""
    vero = getattr(chi, nome)
    setattr(chi, nome, lambda *a, **k: cosa.append(1))
    return lambda: setattr(chi, nome, vero)


def strade():
    """Quando la strada solita non va: menu e tendine lasciati aperti, il mouse o i tasti che non arrivano, pulsanti solo disegnati."""
    from app import elementi, mano, pc_schermo, sistema, tastiera
    print("     computer:", sistema.descrivi(), "|", sistema.breve(), "|", sistema.prova(), flush=True)
    f = Finestra("Prova Strade", 90, 90, VERDE, "modulo")
    ver(all(sistema.prova().values()) and len(sistema.prova()) == 3, "Jack prova da solo che cosa funziona qui: foto, pulsanti, scritte", sistema.prova())
    J("nuova"); r = J("finestre", porta_davanti=f.titolo)
    ver("QUESTO COMPUTER: " in r.get("testo", ""), "e al primo gesto dice che computer e'", breve(r))
    ver("QUESTO COMPUTER: " not in J("elementi").get("testo", ""), "una volta sola")
    for quale in ("Nome", "Telefono"):
        r = J("clicca_elemento", nome="Città", serie=f"s{quale}")
        r2 = J("scrivi_testo", nome=quale, testo="Rossana", sostituisci=True, serie=f"s{quale}")
        t = J("elementi").get("testo", "")
        ver(r2["ok"] and re.search(quale + r" \(contiene «Rossana»\)", t) and not re.search(r"Città \(contiene «R", t),
            f"tendina lasciata aperta: quello che scrive finisce in «{quale}», non nella tendina", (breve(r), breve(r2), t))
    r = J("clicca_elemento", nome="Città", serie="sb"); r = J("clicca_elemento", nome="Accetto le condizioni", serie="sb")
    ver("Accetto le condizioni (spuntata)" in J("elementi").get("testo", ""), "e con la tendina aperta spunta lo stesso la casella", breve(r))
    r = J("clicca_elemento", nome="Nome", tasto="destro")
    ver(re.search(r"voce di menu: (Paste|Incolla)", r.get("testo", "")), "col tasto destro legge il menu che si apre", breve(r))
    J("premi_tasti", tasti="esc")
    r = J("clicca_elemento", nome="File", serie="sc"); r2 = J("clicca_elemento", nome="Salva con nome", serie="sc")
    ver(r2["ok"] and [q["v"].rstrip(".…") for q in f.aspetta("menu", 1)] == ["Salva con nome"], "il menu aperto si legge tutto, anche le voci in fondo", (breve(r), breve(r2)))

    print("     mano:", {"sente": mano._sente(), "toccato": mano.toccato(), "ultimo": mano._ultimo_input(), "adesso": mano._adesso()}, flush=True)
    for x, y in ((300, 300), (420, 380), (350, 330)):
        J("clicca_elemento", nome="Novita via email")
        ver(not mano.toccato(), "i gesti di Jack non passano per quelli dell'utente", (mano._ultimo_input(), mano._visto))
    pg, colpi = pc_schermo._pg(), []
    rimetti = sordo(colpi, type(pg) if SU_MAC or SU_LINUX else pg, "click")
    r = J("clicca_elemento", nome="Accetto le condizioni"); rimetti()
    ver(colpi and "senza" in r.get("testo", "") and "Accetto le condizioni (non spuntata)" in J("elementi").get("testo", ""),
        "il mouse non arriva: la casella la spunta lo stesso, e lo dice", (len(colpi), breve(r)))
    J("clicca_elemento", nome="Email")
    colpi.clear(); rimetti = sordo(colpi, tastiera, "scrivi")
    r = J("scrivi_testo", nome="Email", testo="uno@esempio.it")
    ver(colpi and r["ok"] and "«Email»" not in r.get("errore", "") and "Email (contiene «uno@esempio.it»)" in J("elementi").get("testo", ""),
        "i tasti non arrivano: scrive passando per gli appunti", (len(colpi), breve(r)))
    rimetti2 = sordo(colpi, pc_schermo, "_incolla")
    r = J("scrivi_testo", nome="Telefono", testo="333 1234567", sostituisci=True); rimetti2(); rimetti()
    ver(r["ok"] and "contiene «333 1234567»" in J("elementi").get("testo", ""), "nemmeno gli appunti: scrive dritto nel campo", breve(r))
    J("fine"); f.chiudi()

    g = Finestra("Prova Disegnata", 120, 120, VERDE, "disegnata")
    J("nuova"); J("finestre", porta_davanti=g.titolo)
    print("    ", breve(J("elementi")), flush=True)
    for voce in ("Carica partita", "Opzioni", "Nuova partita"):
        n = len(g.eventi("premuto"))
        r = J("clicca_elemento", nome=voce)
        ver(r["ok"] and [q["v"] for q in g.aspetta("premuto", n + 1)[n:]] == [voce], f"un programma che si disegna da solo: preme «{voce}» leggendolo", (breve(r), g.eventi("premuto")))
    r = J("clicca_elemento", nome="Classifica")
    ver(not r["ok"], "e una scritta che non c'e' non la inventa", breve(r))
    for campo, testo in (("Giocatore", "Rossana Verdi"), ("Codice", "AB-1234")):
        r = J("scrivi_testo", nome=campo, testo=testo, serie="disegnata")
        scritto = [q["v"] for q in g.aspetta("scritto", 1) if q["campo"] == campo][-1:]
        ver(r["ok"] and scritto == [testo], f"e un campo disegnato lo riempie dicendo la scritta accanto: «{campo}»", (breve(r), scritto))
    for voce in ("richiesta", "ora", "Paga ora"):
        r = J("clicca_elemento", nome=voce)
        ver(not r["ok"] and re.search("NON (?:CLICCATO|PREMUTO)", r["errore"]) and not {"Invia richiesta", "Paga ora"} & {q["v"] for q in g.eventi("premuto")},
            f"«{voce}», letto nell'immagine: non lo clicca", breve(r))
    J("fine"); g.chiudi()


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
        if SU_WAYLAND:  # GNOME parte gia' con due schermi veri (--virtual-monitor due volte)
            print("schermi:", schermi(), flush=True)
            self.principale = schermi()[0]
            return next(iter(schermi()[1:]), None)
        if SU_LINUX:  # uno schermo solo, grande il doppio (pc-finti.yml), che X11 racconta come due monitor; li' i posti non sono mai negativi
            self.stacca()
            subprocess.run(["xrandr", "--delmonitor", "UNO"], check=False, capture_output=True)
            primo = (1920 if x < 0 else 0, 1080 if y < 0 else 0)
            for nome, (a, b), uscita in (("*UNO", primo, "screen"), ("DUE", (primo[0] + x, primo[1] + y), "none")):
                r = subprocess.run(["xrandr", "--setmonitor", nome, f"1920/500x1080/300+{a}+{b}", uscita], check=False, capture_output=True, text=True)
                print("     xrandr", nome, r.stderr.strip()[:200])
            print("schermi:", schermi(), flush=True)
            self.principale = (*primo, 1920, 1080)
            return next((q for q in schermi() if q != self.principale), None)
        elif SU_MAC:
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
        if SU_WAYLAND:
            return
        if SU_LINUX:
            subprocess.run(["xrandr", "--delmonitor", "DUE"], check=False, capture_output=True)
        elif SU_MAC:
            if self.p:
                self.p.stdin.close(); self.p.wait(10); self.p = None
                time.sleep(3)
        else:
            schermi_win.metti(0, 0, 0, 0)


def altre_lingue():
    """Lo stesso PC in altre lingue: la domanda «vuoi salvare?» si riconosce e si risponde quella giusta."""
    era = {k: os.environ.get(k) for k in ("LANGUAGE", "LC_ALL")}
    os.environ["LC_ALL"] = "en_US.UTF-8"  # una lingua che c'e' di sicuro: con «C» le traduzioni non si guardano
    for lingua, non_salvare in (("de", "peicher"), ("fr", "nregistrer"), ("es", "uardar"), ("pl", "apisuj"), ("ru", "сохранять"), ("ja", "保存しない"), ("zh_CN", "不保存"), ("ko", "저장"), ("tr", "aydetme"),
                                ("pt_BR", "alvar")):
        os.environ["LANGUAGE"] = lingua
        J("nuova"); J("apri", cosa="blocco note"); J("scrivi_testo", testo="ciao")
        r = J("chiudi", cosa="blocco note")
        scelte = (r.get("restano") or [{}])[0].get("scelte") or []
        r2 = J("chiudi", cosa="blocco note", senza_salvare=True)
        ver(r.get("esito") == "aperto" and any(non_salvare in s for s in scelte) and r2.get("esito") == "chiuso", f"un PC in un'altra lingua ({lingua}): dice cosa chiede, e chiude senza salvare",
            (breve(r), breve(r2), [e.get("n") for e in (J("elementi").get("elementi") or [])][:12] or breve(J("elementi"))))
        J("fine")
        subprocess.run(["pkill", "mousepad"], capture_output=True)  # se e' rimasto aperto, la prossima lingua non deve trovarlo
    for k, v in era.items():
        os.environ.pop(k, None) if v is None else os.environ.update({k: v})


def programmi_linux():
    """Programmi veri: la calcolatrice di GNOME (GTK 4), un blocco note, Firefox e Chrome."""
    J("nuova")
    r = J("apri", cosa="Calcolatrice")
    ver(r["ok"] and re.search("Calcolat|Calculator", r["testo"]), "apre la Calcolatrice col nome italiano", breve(r))
    J("scrivi_testo", testo="12*7"); r = J("premi_tasti", tasti="invio")
    r2 = J("elementi")
    J("guarda")
    ver("84" in str(r) + str(r2) or "84" in str(J("testo")), "la usa: 12*7 fa 84", (breve(r), breve(r2)))
    r = J("clicca_elemento", nome="Main Menu")
    J("guarda")
    ver(re.search(r"voce di menu: (Preferences|Preferenze|Keyboard|Help|About)", r.get("testo", "")), "legge il suo menu, che non dice le voci", breve(r))
    J("premi_tasti", tasti="esc")
    r = J("chiudi", cosa="Calcolatrice")
    ver(r["ok"] and r.get("esito") == "chiuso", "la chiude davvero", breve(r))
    J("fine"); J("nuova")
    r = J("apri", cosa="blocco note")
    ver(r["ok"], "apre l'editor di testo chiamandolo «blocco note»", breve(r))
    J("scrivi_testo", testo="Ciao dal Linux finto: perché «sì» @ 5€")
    r = J("elementi")
    ver("perché «sì» @ 5€" in str(r), "ci scrive", breve(r))
    r = J("clicca_elemento", nome="File > Save As") if "File" in str(r) else r
    print("     salva con nome:", breve(r), flush=True)
    J("guarda"); J("premi_tasti", tasti="esc")
    r = J("chiudi", cosa="blocco note")
    ver(r["ok"] and r.get("esito") == "aperto" and r["restano"][0]["scelte"], "chiuderlo con un testo non salvato: dice cosa chiede", breve(r))
    r = J("chiudi", cosa="blocco note", senza_salvare=True)
    ver(r["ok"] and r.get("esito") == "chiuso", "«senza salvare»: lo chiude", (breve(r), breve(J("elementi"))))
    J("fine")
    import http.server
    pagina = ("<title>Pagina di prova</title><h1>Ordine</h1><label>Nome <input id=n></label><label>Città <select><option>Bari<option selected>Milano</select></label>"
              "<label><input type=checkbox> Accetto</label><button onclick=\"document.title='FATTO '+n.value\">Avanti</button>").encode()

    class Risponde(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(pagina)

        def log_message(self, *_a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Risponde)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    for cartella in ("google-chrome", "microsoft-edge"):  # non la primissima volta: i termini li accetta l'utente
        c = pathlib.Path.home() / ".config" / cartella
        c.mkdir(parents=True, exist_ok=True); (c / "First Run").touch(); (c / "EULA Accepted").touch()
    if shutil.which("microsoft-edge-stable"):  # sul PC di una persona Edge e' gia' stato aperto: la prima volta in assoluto ci mette mezzo minuto
        with contextlib.suppress(subprocess.TimeoutExpired):
            subprocess.run(["microsoft-edge-stable", "--headless=new", "--no-first-run", "--dump-dom", "about:blank"], capture_output=True, timeout=60)
    for chi, nome in (("chrome", "Google Chrome"), ("firefox", "Firefox"), ("edge", "Microsoft Edge")):
        J("nuova")
        inizio = time.time()
        r = J("apri", cosa=f"http://127.0.0.1:{s.server_port}/{chi}", browser=chi)
        J("aspetta", testo="Ordine", secondi=15)
        r2 = J("elementi"); t = r2.get("testo", "")
        print(f"     {nome}: {time.time() - inizio:.1f} s", breve(r), flush=True)
        J("guarda")
        if not ver("Avanti" in t and re.search(r"Città \(contiene «Milano»", t), f"{nome}: legge la pagina, tendina compresa", (breve(r), t[:1500])):
            J("chiudi", cosa=nome); J("fine"); continue
        J("scrivi_testo", nome="Nome", testo="Niccolò @ Forlì", serie=chi); J("clicca_elemento", nome="Accetto", serie=chi)
        r = J("clicca_elemento", nome="Avanti", serie=chi, mi_aspetto="FATTO Niccolò @ Forlì")
        ver((r.get("riscontro") or {}).get("atteso") is True and "Accetto (spuntata)" in J("elementi").get("testo", ""), f"{nome}: la compila e preme il pulsante", breve(r))
        r = J("chiudi", cosa=nome)
        ver(r["ok"] and r.get("esito") == "chiuso", f"chiude {nome}", breve(r))
        J("fine")


def main():
    parte("Il PC finto")
    sgombra.tutto()
    spia()
    print(sys.platform, "schermi:", schermi())
    r = J("stato")
    ver(r["ok"] and r["disponibile"], "Jack puo' usare questo PC", breve(r))
    if SU_MAC:
        import ApplicationServices as AS
        import Quartz as Q
        ver(AS.AXIsProcessTrusted(), "permesso Accessibilita'")
        ver(Q.CGPreflightScreenCaptureAccess(), "permesso Registrazione schermo")
    if QUALE in ("", "uno", "strade") and len(schermi()) == 1:
        parte("Quando la strada solita non va")
        strade()
    if QUALE == "strade":
        return
    if QUALE == "guardia":  # solo quella: si sa in tre minuti
        parte("La guardia: pagamenti, password, terminali e programmi")
        return guardia.prova(sys.modules[__name__])
    if QUALE == "dirette":
        parte("Senza mouse: finestre, file, impostazioni")
        return cose_dirette.prova(sys.modules[__name__])
    if QUALE == "sportello":
        parte("Allo sportello: date, finestre dei file, messaggi e lavoro senza mouse")
        return cose_sportello.prova(sys.modules[__name__])
    if QUALE == "vivo":  # solo lo schermo dal vivo sul telefono
        parte("Lo schermo dal vivo sul telefono")
        if sys.platform == "win32":   # su un Windows appena nato la schermata di benvenuto copre tutto, e poi arriva «installa WSL»
            import prova_paint
            prova_paint.senza_benvenuto()
            threading.Thread(target=prova_paint.senza_linux, daemon=True).start()
        a = Finestra("Prova Alfa", 60, 60, VIOLA)
        schermo_vivo.prova(sys.modules[__name__], a, "schermo unico")
        return a.chiudi()
    s2 = Secondo()
    if SU_LINUX and QUALE not in ("", "uno"):  # li' lo schermo e' gia' grande: i due monitor ci sono dall'inizio
        s2.metti(*{"destra": (1920, 0), "sinistra": (-1920, 0), "sopra": (0, -1080)}[QUALE], 1920, 1080)
        a = Finestra("Prova Alfa", s2.principale[0] + 60, s2.principale[1] + 60, VIOLA)
    else:
        a = Finestra("Prova Alfa", 60, 60, VIOLA)
    solo_uno = len(schermi()) == 1

    if QUALE in ("", "uno") and (SU_MAC or SU_LINUX or solo_uno):
        parte("Un solo schermo")
        giro(a, "schermo unico")
        parte("Ha funzionato? Il controllo dopo ogni gesto")
        riscontro(a)
        parte("Lo schermo dal vivo sul telefono")
        schermo_vivo.prova(sys.modules[__name__], a, "schermo unico")
        parte("Un modulo compilato in una fila sola")
        modulo()
        if SU_LINUX:
            parte("Lo stesso modulo in Qt, come i programmi di KDE")
            modulo("modulo_qt")
            parte("Un programma che non dice niente di se'")
            modulo_muto()
        if not SU_MAC:
            parte("Tastiere di quattro paesi")
            tastiere_linux(a) if SU_LINUX else tastiere(a)
        parte("Aspettare senza fermare gli altri")
        attese(a)
        parte("La guardia: pagamenti, password, terminali e programmi")
        guardia.prova(sys.modules[__name__])
        parte("Senza mouse: finestre, file, impostazioni")
        cose_dirette.prova(sys.modules[__name__])

    primo = next(s for s in schermi() if s[:2] == (0, 0))
    posti = [("a destra", primo[2], 0, 1920, 1080, 100), ("a sinistra", -1920, 0, 1920, 1080, 100),
             ("sopra", 0, -1080, 1920, 1080, 100),
             ("grande, a sinistra, ingrandito", -1920 if SU_MAC else -2560, 100, *((1920, 1080, 200) if SU_MAC else (2560, 1440, 150)))]
    for nome, x, y, w, h, grande in posti:
        if QUALE and QUALE != nome.split()[-1].split(",")[0]:
            continue
        if SU_LINUX and (grande != 100 or not QUALE):
            continue
        parte(f"Secondo monitor {nome} ({x}, {y}, {w}x{h}, {grande}%)")
        z = s2.metti(x, y, w, h, grande)
        if not ver(z and len(schermi()) == 2, f"{nome}: il PC finto ha due schermi", schermi()):
            continue
        b = Finestra("Prova Beta", z[0] + 300, z[1] + 200, VERDE)
        giro(b, nome, 2)
        giro(a, f"{nome}, finestra sul principale", 1)
        due_chat(a, b, nome)
        schermo_vivo.prova(sys.modules[__name__], a, f"{nome}, dal telefono", b)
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
            c2 = Finestra("Prova Cavallo", (s2.principale[0] if SU_LINUX else 0) - 590, 420, "#E07000")
            giro(c2, "a cavallo dei due schermi")
            c2.chiudi()
            if not SU_MAC and not SU_LINUX:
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
            if not SU_LINUX:  # li' il monitor e' finto a meta': nessuno sposta la finestra su quello rimasto
                J("nuova"); r = J("finestre", porta_davanti="Prova Beta")
                r = J("guarda")
                ver(r["ok"] and b.dove(r["img"]), "e poi ritrova la finestra sullo schermo rimasto", breve(r))
        b.chiudi()
    a.chiudi()

    if SU_LINUX and QUALE in ("", "uno"):
        parte("Programmi veri di Linux")
        programmi_linux()
        if not SU_WAYLAND:  # li' l'editor di testo ha le lingue in pacchetti a parte
            parte("Lo stesso PC in altre lingue")
            altre_lingue()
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


if __name__ == "__main__":
    try:
        main()
    finally:
        male = [n for ok, n in esiti if not ok]
        tempi = {k: (round(sum(v) / len(v), 1), round(max(v), 1), len(v)) for k, v in TEMPI.items()}
        print("\nTempi (media, massimo, quante):", tempi)
        segnala.nota("Tempi", tempi)
        print(f"\n{len(esiti) - len(male)} riuscite su {len(esiti)}" + ("" if not male else "\nDA SISTEMARE:\n- " + "\n- ".join(male)))
    sys.exit(1 if male else 0)
