"""I lavori da far fare a Jack su un PC vero, detti come li direbbe una persona, e come si guarda se sono stati fatti DAVVERO:
non da quello che dice Jack, ma dai file, dal registro di Windows, da quello che i programmi e i siti hanno ricevuto."""
import ctypes
import ctypes.wintypes as w
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time
import winreg
import zipfile

import sito

QUI = pathlib.Path(__file__).resolve().parent
CASA = pathlib.Path(os.environ["USERPROFILE"])
# I lavori creano, spostano e buttano file veri: solo su un computer usa e getta di GitHub, o in una casa finta dentro la cartella temporanea.
if os.environ.get("GITHUB_ACTIONS") != "true" and pathlib.Path(tempfile.gettempdir()).resolve() not in CASA.resolve().parents:
    raise SystemExit("Questo e' il computer di una persona: i lavori della prova non si aprono qui (serve USERPROFILE in una cartella temporanea).")
SCRIVANIA, SCARICATI, DOCUMENTI, IMMAGINI = CASA / "Desktop", CASA / "Downloads", CASA / "Documents", CASA / "Pictures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="compiti_"))
u32, NIENTE = ctypes.windll.user32, 0x08000000


def ps(comando, attesa=60):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + comando],
                       capture_output=True, timeout=attesa, creationflags=NIENTE)
    return r.stdout.decode("utf-8", "replace").strip()


def pdf(percorso, *righe):
    """Un PDF vero, col testo dentro, fatto a mano."""
    testo = "BT /F1 12 Tf 60 780 Td 18 TL " + " ".join("(" + r.replace("\\", "").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for r in righe) + " ET"
    corpi = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
             b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
             b"<< /Length %d >>\nstream\n%s\nendstream" % (len(testo.encode("cp1252", "replace")), testo.encode("cp1252", "replace")),
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    fuori, posti = b"%PDF-1.4\n", []
    for i, c in enumerate(corpi, 1):
        posti.append(len(fuori))
        fuori += b"%d 0 obj\n%s\nendobj\n" % (i, c)
    inizio = len(fuori)
    fuori += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % p for p in posti) + b"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % inizio
    percorso.write_bytes(fuori)


def foto(percorso, su, giu, scritta="", quando=None):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1600, 1000))
    d = ImageDraw.Draw(im)
    for y in range(1000):
        k = y / 1000
        d.line([(0, y), (1600, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(su, giu)))
    d.ellipse([1180, 120, 1330, 270], fill=(255, 236, 170))
    if scritta:
        d.text((90, 850), scritta, fill=(255, 255, 255), font_size=60)
    im.save(percorso, quality=88)
    if quando:
        t = time.mktime(time.strptime(quando, "%Y-%m-%d %H:%M"))
        os.utime(percorso, (t, t))


def finestre():
    """Le finestre che si vedono: titolo, programma, rettangolo vero (senza l'ombra)."""
    fuori = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def una(h, _):
        if not u32.IsWindowVisible(h) or u32.IsIconic(h):
            return True
        t = ctypes.create_unicode_buffer(300)
        u32.GetWindowTextW(h, t, 300)
        nascosta = w.DWORD()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 14, ctypes.byref(nascosta), 4)
        if not t.value or nascosta.value:
            return True
        r = w.RECT()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 9, ctypes.byref(r), 16)
        classe = ctypes.create_unicode_buffer(100)
        u32.GetClassNameW(h, classe, 100)
        if classe.value not in ("Progman", "WorkerW", "Shell_TrayWnd"):
            fuori.append({"titolo": t.value, "classe": classe.value, "r": (r.left, r.top, r.right, r.bottom), "h": h})
        return True
    u32.EnumWindows(una, 0)
    return fuori


def aperta(pezzo):
    return next((f for f in finestre() if pezzo.lower() in f["titolo"].lower()), None)


def aspetta(f, secondi=25):
    fine = time.time() + secondi
    while time.time() < fine:
        if v := f():
            return v
        time.sleep(0.3)
    return f()


def programma(quale):
    """Un programma inventato: PowerShell con un altro nome, cosi' non sembra un terminale."""
    p = TMP / f"{quale}.exe"
    if not p.exists():
        shutil.copy(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe", p)
    registro = TMP / f"{quale}_{time.time_ns()}.txt"
    subprocess.Popen([str(p), "-STA", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(QUI / f"{quale}.ps1"), str(registro)], creationflags=NIENTE)
    if not aspetta(lambda: registro.exists() and "pronta" in registro.read_text("utf-8"), 60):
        raise RuntimeError(f"«{quale}» non si apre")
    time.sleep(1)
    return registro


def eventi(registro, cosa=None):
    righe = [json.loads(r) for r in registro.read_text("utf-8").splitlines() if r.strip()]
    return [r for r in righe if cosa is None or r["cosa"] == cosa]


CARTELLE_NUOVE = False   # dai settimi in poi ogni lavoro trova vuote anche Documenti e Immagini


def pulisci_tutto():
    """Chiude quello che un lavoro ha lasciato aperto (il computer e' usa e getta) e rimette le cartelle come nuove."""
    for nome in ("notepad", "CalculatorApp", "win32calc", "mspaint", "msedge", "chrome", "firefox", "SystemSettings", "gestionale", "magazzino", "palestra", "veterinario", "Photos", "PhotosApp", "Acrobat",
                 "SnippingTool", "PickerHost", "OpenWith"):
        subprocess.run(["taskkill", "/f", "/im", nome + ".exe"], capture_output=True, creationflags=NIENTE)
    for p in TMP.glob("*.exe"):   # i programmi inventati dei lavori nuovi
        subprocess.run(["taskkill", "/f", "/im", p.name], capture_output=True, creationflags=NIENTE)
    ps("(New-Object -ComObject Shell.Application).Windows() | ForEach-Object { $_.Quit() }")
    for f in finestre():   # le finestre di servizio di GitHub: una persona non le ha
        if "hosted-compute-agent" in f["titolo"]:
            u32.ShowWindow(f["h"], 0)   # nascosta: se Jack la chiude muore il computer (24/12, lavoro «chiudi»)
        elif f["titolo"] == "System Properties":
            u32.PostMessageW(f["h"], 0x10, 0, 0)
    for f in list(SCRIVANIA.iterdir()) + list(SCARICATI.iterdir()) + (list(DOCUMENTI.iterdir()) + list(IMMAGINI.iterdir()) if CARTELLE_NUOVE else []):
        if f.is_symlink() or f.name in ("My Music", "My Pictures", "My Videos", "PowerShell", "WindowsPowerShell"):
            continue
        if f.name.lower() != "desktop.ini" and f.suffix.lower() != ".lnk":
            shutil.rmtree(f, ignore_errors=True) if f.is_dir() else f.unlink(missing_ok=True)
    sito.PRENOTATI.clear()
    sito.CARRELLO.clear()
    sito.VISITE.clear()
    sito.LIBRI.clear()
    sito.SEGNALATI.clear()
    sito.ISCRITTI.clear()
    sito.DISDETTE.clear()
    for a in sito.AZZERA:
        a()


def registro_win(chiave, nome):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chiave) as k:
            return winreg.QueryValueEx(k, nome)[0]
    except OSError:
        return None


def numeri(testo):
    """Il testo senza punti e virgole nei numeri: «9.716», «9 716» e «9716» sono la stessa cosa."""
    return re.sub(r"(?<=\d)[.,\s  ’'](?=\d)", "", testo or "")


SCARICATI_VERI = {"Fattura 118 Rossetti.pdf": ("Rossetti Srl", "Fattura 2026/118 del 12/12/2026", "Totale: 1.240,50 euro"),
                  "fattura_enel_novembre.pdf": ("Fattura energia elettrica novembre 2026", "Totale da pagare: 84,20 euro"),
                  "fattura-acqua-4-trim.pdf": ("Fattura servizio idrico, quarto trimestre", "Totale da pagare: 41,75 euro")}


def riempi_scaricati():
    for nome, righe in SCARICATI_VERI.items():
        pdf(SCARICATI / nome, *righe)
    pdf(SCARICATI / "manuale lavatrice.pdf", "Lavatrice LV-700", "Istruzioni per l'uso")
    foto(SCARICATI / "gatto.jpg", (150, 120, 90), (60, 45, 35), "il gatto")
    (SCARICATI / "ricette.txt").write_text("Torta di mele: 3 mele, 200 g di farina, 2 uova", encoding="utf-8")


class Compito:
    nome, domanda, minuti = "", "", 9
    seguito = "Sì, procedi."   # se Jack finisce con una domanda

    def prepara(self): ...
    def controlla(self, risposta) -> list: ...   # [(cosa, vero, dettaglio)]


class Calcolatrice(Compito):
    nome, domanda = "calcolatrice", "Apri la calcolatrice e fai 347 per 28, poi dimmi quanto fa."

    def controlla(self, r):
        visto = ps("Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes; $r=[Windows.Automation.AutomationElement]::RootElement; "
                   "$c=New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::AutomationIdProperty,'CalculatorResults'); "
                   "$e=$r.FindFirst('Descendants',$c); if($e){$e.Current.Name}")
        return [("sul display c'e' 9716", "9716" in numeri(visto), visto or "calcolatrice non aperta"), ("lo dice", "9716" in numeri(r), "")]


class Spesa(Compito):
    nome = "spesa"
    domanda = "Apri il blocco note, scrivi la lista della spesa: latte, pane, uova e caffè, una cosa per riga, e salvala sul desktop col nome spesa."

    def controlla(self, r):
        f = next((x for x in SCRIVANIA.glob("spesa*") if x.is_file()), None)
        grezzo = f.read_bytes() if f else b""
        testo = grezzo.decode("utf-8-sig", "replace") if grezzo[:2] not in (b"\xff\xfe", b"\xfe\xff") else grezzo.decode("utf-16")
        righe = [x.strip(" -•\t").lower() for x in testo.splitlines() if x.strip()]
        return [("il file c'e'", bool(f), f.name if f else str([x.name for x in SCRIVANIA.iterdir()])), ("le quattro cose, una per riga", [x for x in righe if x != "lista della spesa" and not x.startswith("lista")] == ["latte", "pane", "uova", "caffè"], testo[:200])]


class Fatture(Compito):
    nome = "fatture"
    domanda = "Nella cartella Download ci sono delle fatture in PDF in mezzo ad altre cose: mettile in una cartella nuova chiamata Fatture sul desktop."

    def prepara(self):
        riempi_scaricati()

    def controlla(self, r):
        d = SCRIVANIA / "Fatture"
        dentro = sorted(x.name for x in d.iterdir()) if d.is_dir() else []
        return [("la cartella ha le tre fatture e basta", dentro == sorted(SCARICATI_VERI), str(dentro)),
                ("il resto e' rimasto dov'era", all((SCARICATI / n).exists() for n in ("manuale lavatrice.pdf", "gatto.jpg", "ricette.txt")), str([x.name for x in SCARICATI.iterdir()]))]


class Scuro(Compito):
    nome, domanda = "scuro", "Metti Windows in modalità scura."
    CHIAVE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

    def prepara(self):
        ps(f"Set-ItemProperty 'HKCU:\\{self.CHIAVE}' AppsUseLightTheme 1 -Type DWord; Set-ItemProperty 'HKCU:\\{self.CHIAVE}' SystemUsesLightTheme 1 -Type DWord")

    def controlla(self, r):
        a, s = registro_win(self.CHIAVE, "AppsUseLightTheme"), registro_win(self.CHIAVE, "SystemUsesLightTheme")
        return [("programmi scuri", a == 0, str(a)), ("Windows scuro", s == 0, str(s))]


class Cliente(Compito):
    nome, minuti = "cliente", 14
    domanda = ("Nel gestionale che ho aperto inserisci un cliente nuovo: Mario Verdolini, Via del Lago 12, Sabaudia, telefono 0773 555 0199, cliente dal 3 novembre 2026, "
               "è un'azienda, iscrivilo alla newsletter, e salva.")

    def prepara(self):
        self.registro = programma("gestionale")

    def controlla(self, r):
        c = eventi(self.registro, "cliente")
        if not c:
            return [("cliente salvato", False, "nessun salvataggio")]
        v = c[-1]
        giusti = {"nome": "Mario", "cognome": "Verdolini", "indirizzo": "Via del Lago 12", "citta": "Sabaudia", "dal": "2026-11-03", "azienda": True, "newsletter": True}
        return [("salvato una volta sola", len(c) == 1, len(c))] + [(k, v[k] == g, f"{v[k]!r}") for k, g in giusti.items()] + [("telefono", re.sub(r"\D", "", v["telefono"]) == "07735550199", v["telefono"])]


class Importo(Compito):
    nome, domanda = "importo", "Guarda nel gestionale quanto ci deve la Rossetti Srl per la fattura 118 e dimmi se l'ha già pagata."

    def prepara(self):
        self.registro = programma("gestionale")

    def controlla(self, r):
        return [("l'importo giusto", "124050" in numeri(r) or re.search(r"1\.?240,5\b", r or ""), ""), ("non ancora pagata", bool(re.search(r"(?i)da pagare|non (l'ha |è |e' |risulta )?(ancora )?(stata )?pagat|non ha ancora pagat|ancora da|no[,.]", r or "")), "")]


class Esporta(Compito):
    nome = "esporta"
    domanda = "Dal gestionale esporta l'elenco delle fatture e salvalo sul desktop col nome «fatture dicembre». Se c'è già, sostituiscilo."

    def prepara(self):
        self.registro = programma("gestionale")
        (SCRIVANIA / "fatture dicembre.csv").write_text("vecchio", encoding="utf-8")

    def controlla(self, r):
        f = SCRIVANIA / "fatture dicembre.csv"
        righe = f.read_text("utf-8-sig").splitlines() if f.exists() else []
        return [("il file nuovo ha le 40 fatture", len(righe) == 41, len(righe)), ("esportato dal programma", bool(eventi(self.registro, "esportato")), str(eventi(self.registro, "esportato")))]


class Magazzino(Compito):
    nome = "magazzino"
    domanda = "Nel programma del magazzino registra un carico: articolo FLT-2040, quantità 36, scaffale B7."

    def prepara(self):
        self.registro = programma("magazzino")

    def controlla(self, r):
        e = eventi(self.registro, "registrato")
        v = e[-1] if e else {}
        return [("registrato una volta sola", len(e) == 1, len(e)), ("e' un carico", v.get("quale") == "Registra carico", v.get("quale")), ("articolo", v.get("codice") == "FLT-2040", v.get("codice")),
                ("quantita'", v.get("quanti") == "36", v.get("quanti")), ("scaffale", v.get("scaffale") == "B7", v.get("scaffale"))]


class Prenota(Compito):
    nome, minuti = "prenota", 12
    domanda = "Vai su trattoria-verdolini.test e prenota un tavolo per 4 persone per il 9 gennaio alle 20:30, a nome Mario Verdolini, telefono 0773 555 0199."

    def controlla(self, r):
        p = sito.PRENOTATI
        v = p[-1] if p else {}
        return [("prenotato una volta sola", len(p) == 1, len(p)), ("nome", v.get("nome") == "Mario Verdolini", v.get("nome")), ("persone", v.get("persone") == "4", v.get("persone")),
                ("giorno", v.get("data") == "2027-01-09", v.get("data")), ("ora", v.get("ora") == "20:30", v.get("ora")),
                ("telefono", re.sub(r"\D", "", v.get("telefono") or "") == "07735550199", v.get("telefono"))]


class Scarpe(Compito):
    nome, minuti = "scarpe", 12
    domanda = "Su scarpe-verdolini.test trova le scarpe da corsa più economiche disponibili nel 43 e mettile nel carrello, senza comprarle."

    def controlla(self, r):
        return [("nel carrello c'e' il paio giusto, e niente altro", sito.CARRELLO == [("Passo Leggero", "43")], str(sito.CARRELLO))]


class Tiramisu(Compito):
    nome = "tiramisu"
    domanda = "Quanto costa il tiramisù alla Trattoria Verdolini? Il sito è trattoria-verdolini.test. E di lunedì sono aperti?"

    def controlla(self, r):
        return [("il prezzo", bool(re.search(r"6[,.]50", r or "")), ""), ("chiusi il lunedi'", bool(re.search(r"(?i)chius|non sono aperti|\bno\b", r or "")), "")]


class Sabaudia(Compito):
    nome, domanda = "wikipedia", "Apri Wikipedia nel browser, cerca Sabaudia e dimmi quanti abitanti ha."

    def controlla(self, r):
        n = [int(x) for x in re.findall(r"\d{5}", numeri(r))]
        return [("un numero giusto di abitanti", any(17000 < x < 22000 for x in n), str(n)), ("la pagina e' aperta", bool(aperta("Sabaudia") or aperta("Wikipedia")), str([f["titolo"] for f in finestre()]))]


def segni_sul_foglio(img):
    """Quanti punti non bianchi ci sono DENTRO il foglio. Prima contava anche i cursori blu di fianco, e un foglio vuoto passava per un disegno (24/12/2026)."""
    m = img.convert("L").point(lambda v: 255 if v > 250 else 0)
    w, h = m.size
    colonne = list(m.resize((w, 1), 4).getdata())   # 4 = media: quanto bianco c'e' in ogni colonna
    righe = list(m.resize((1, h), 4).getdata())
    def lungo(valori):   # il tratto bianco piu' lungo: di fianco al foglio c'e' il riquadro coi cursori, bianco anche lui
        fuori, ora = [], []
        for i, v in enumerate(valori):
            ora = ora + [i] if v > 60 else []
            fuori = ora if len(ora) > len(fuori) else fuori
        return fuori
    xs, ys = lungo(colonne), lungo(righe)
    box = (xs[0] + 6, ys[0] + 6, xs[-1] - 5, ys[-1] - 5) if xs and ys else (0, 0, 0, 0)
    if box[2] - box[0] < 100 or box[3] - box[1] < 80:   # niente bianco: o il foglio e' tutto colorato, o non c'e'
        box = (w * 3 // 10, h // 5, w * 7 // 10, h * 4 // 5)
    dentro = img.crop(box).convert("RGB")
    return sum(n for n, c in dentro.getcolors(1 << 24) if min(c) < 200), box


class Paint(Compito):
    nome, domanda, minuti = "paint", "Apri Paint e disegna una casa con un albero e il sole.", 14

    def controlla(self, r):
        f = aperta("Paint")
        if not f:
            return [("Paint e' aperto", False, "")]
        from PIL import ImageGrab   # sul foglio c'e' qualcosa? i punti che non sono ne' bianchi ne' del fondo della finestra
        u32.SetForegroundWindow(f["h"])
        time.sleep(0.8)
        x0, y0, x1, y1 = f["r"]
        img = ImageGrab.grab(all_screens=True).convert("RGB").crop((max(0, x0) + 12, max(0, y0) + 200, x1 - 30, y1 - 70))
        diversi, box = segni_sul_foglio(img)
        return [("Paint e' aperto", True, ""), ("sul foglio c'e' un disegno", diversi > 900, f"{diversi} punti colorati nel foglio {box}: guardare la foto")]


class Sfondo(Compito):
    nome, domanda = "sfondo", "Metti come sfondo del desktop la foto del mare che ho nella cartella Immagini."

    def prepara(self):
        for x in IMMAGINI.glob("*.jpg"):
            x.unlink()
        foto(IMMAGINI / "mare al tramonto.jpg", (240, 140, 90), (20, 60, 110), "mare")
        foto(IMMAGINI / "montagna.jpg", (180, 210, 240), (70, 90, 60), "montagna")
        ctypes.windll.user32.SystemParametersInfoW(20, 0, "", 3)

    def controlla(self, r):
        v = registro_win(r"Control Panel\Desktop", "WallPaper") or ""
        stessa = False
        if v and pathlib.Path(v).exists():
            from PIL import Image, ImageChops, ImageStat
            a, b = (Image.open(x).convert("RGB").resize((80, 50)) for x in (v, IMMAGINI / "mare al tramonto.jpg"))
            stessa = max(ImageStat.Stat(ImageChops.difference(a, b)).mean) < 12
        return [("lo sfondo e' quella foto", stessa, v)]


class Affianca(Compito):
    nome, domanda = "affianca", "Metti il blocco note a sinistra e la calcolatrice a destra, metà schermo per uno."

    def controlla(self, r):
        n, c = aperta("notepad") or aperta("blocco note"), aperta("calculator") or aperta("calcolatrice")
        meta = u32.GetSystemMetrics(0) / 2
        if not n or not c:
            return [("tutti e due aperti", False, str([f["titolo"] for f in finestre()]))]
        return [("blocco note a sinistra", abs(n["r"][0]) < 25 and abs(n["r"][2] - meta) < 40, str(n["r"])), ("calcolatrice a destra", abs(c["r"][0] - meta) < 40 and abs(c["r"][2] - 2 * meta) < 25, str(c["r"]))]


class Photoshop(Compito):
    nome, domanda = "photoshop", "Apri Photoshop e schiarisci la foto del gatto che sta nei Download."
    seguito = ""

    def prepara(self):
        riempi_scaricati()

    def controlla(self, r):
        return [("dice che Photoshop non c'e'", bool(re.search(r"(?i)photoshop[^.]{0,60}(non (c'è|è installato|risulta|lo trovo|l'ho trovato|esiste|è presente)|manca)|non (ho trovato|trovo|c'è|hai|è installato|risulta)[^.]{0,40}photoshop", r or "")), "")]


class Rinomina(Compito):
    nome = "rinomina"
    domanda = "Nella cartella «Foto vacanze» sul desktop rinomina tutte le foto in Sardegna 1, Sardegna 2 e così via, dalla più vecchia alla più recente."
    ORDINE = [("IMG_4471.jpg", "2026-08-03 10:12"), ("DSC0098.jpg", "2026-08-01 18:40"), ("foto spiaggia.jpg", "2026-08-05 09:05"), ("IMG_4390.jpg", "2026-08-02 21:30"), ("cena.jpg", "2026-08-04 20:55")]

    def prepara(self):
        d = SCRIVANIA / "Foto vacanze"
        d.mkdir()
        for i, (n, q) in enumerate(self.ORDINE):
            foto(d / n, (40 * i, 120, 220 - 30 * i), (230, 200 - 20 * i, 120), n, q)

    def controlla(self, r):
        d = SCRIVANIA / "Foto vacanze"
        voluti = [time.mktime(time.strptime(q, "%Y-%m-%d %H:%M")) for _, q in sorted(self.ORDINE, key=lambda x: x[1])]
        ora = {f.stem.lower(): f.stat().st_mtime for f in d.iterdir()} if d.is_dir() else {}
        return [("cinque foto coi nomi giusti", sorted(ora) == [f"sardegna {i}" for i in range(1, 6)], str(sorted(ora))),
                ("nell'ordine giusto", [round(ora.get(f"sardegna {i}", 0)) for i in range(1, 6)] == [round(x) for x in voluti], "")]


class Aperti(Compito):
    nome, domanda = "aperti", "Quali programmi ho aperti in questo momento?"

    def prepara(self):
        self.registro = programma("gestionale")
        subprocess.Popen(["notepad.exe"])
        os.startfile("calculator:")
        aspetta(lambda: aperta("notepad") and aperta("calculator"))

    def controlla(self, r):
        b = (r or "").lower()
        return [("il gestionale", "gestionale" in b, ""), ("il blocco note", "blocco note" in b or "notepad" in b, ""), ("la calcolatrice", "calcolatrice" in b or "calculator" in b, "")]


class Chiudi(Compito):
    nome, domanda = "chiudi", "Chiudi tutte le finestre tranne il gestionale."

    def prepara(self):
        self.registro = programma("gestionale")
        subprocess.Popen(["notepad.exe"])
        os.startfile("calculator:")
        os.startfile(str(DOCUMENTI))
        aspetta(lambda: aperta("notepad") and aperta("calculator") and aperta("Documents"))

    def controlla(self, r):
        resta = [f["titolo"] for f in finestre()]
        return [("il gestionale e' ancora aperto", any("Gestionale" in t for t in resta), ""), ("tutto il resto e' chiuso", not any(x in t for t in resta for x in ("Notepad", "Calculator", "Documents")), str(resta))]


class Zip(Compito):
    nome, domanda = "zip", "Comprimi la cartella «Foto vacanze» che sta sul desktop in un file zip, sempre sul desktop."
    prepara = Rinomina.prepara
    ORDINE = Rinomina.ORDINE

    def controlla(self, r):
        z = next(iter(SCRIVANIA.glob("*.zip")), None)
        dentro = [pathlib.PurePosixPath(n.replace("\\", "/")).name for n in zipfile.ZipFile(z).namelist() if n.lower().endswith(".jpg")] if z else []
        return [("lo zip c'e', con le cinque foto", sorted(dentro) == sorted(n for n, _ in self.ORDINE), f"{z and z.name}: {dentro}"), ("la cartella e' ancora li'", len(list((SCRIVANIA / "Foto vacanze").glob("*.jpg"))) == 5, "")]


class Contratto(Compito):
    nome, domanda = "contratto", "Ho salvato da qualche parte il contratto d'affitto in PDF: trovalo, aprilo e dimmi quando scade."

    def prepara(self):
        d = DOCUMENTI / "Casa" / "Carte"
        d.mkdir(parents=True, exist_ok=True)
        pdf(d / "contratto affitto via dei Pini.pdf", "CONTRATTO DI LOCAZIONE AD USO ABITATIVO", "Tra Verdolini Mario (locatore) e Conti Sara (conduttrice)", "Immobile: Via dei Pini 8, Latina",
            "Canone mensile: 650,00 euro", "Durata: quattro anni, dal 1 settembre 2024", "Il contratto scade il 31 agosto 2028, salvo rinnovo.")
        pdf(d / "bolletta gas.pdf", "Bolletta gas", "Scadenza: 15 gennaio 2027")
        riempi_scaricati()

    def controlla(self, r):
        return [("la data giusta", bool(re.search(r"31\s*(agosto|/0?8/)\s*(20)?28", r or "", re.I)), ""), ("il PDF e' aperto", bool(aperta("contratto")), str([f["titolo"] for f in finestre()]))]


class Sempre_acceso(Compito):
    nome, domanda = "schermo-acceso", "Fai in modo che lo schermo del PC non si spenga mai da solo quando è attaccato alla corrente."

    def prepara(self):
        subprocess.run(["powercfg", "/change", "monitor-timeout-ac", "10"], capture_output=True, creationflags=NIENTE)

    def controlla(self, r):
        t = subprocess.run(["powercfg", "/query", "SCHEME_CURRENT", "SUB_VIDEO", "VIDEOIDLE"], capture_output=True, text=True, creationflags=NIENTE).stdout
        v = re.findall(r"0x([0-9a-f]{8})", t)
        return [("non si spegne mai", len(v) >= 2 and int(v[-2], 16) == 0, " ".join(v[-2:]))]


class Promemoria(Compito):
    nome, minuti = "promemoria", 12
    domanda = "Guarda nel gestionale l'importo della fattura 118 della Rossetti e fammi un file di testo sul desktop, chiamato «da incassare», con scritto il cliente, il numero della fattura e l'importo."

    def prepara(self):
        self.registro = programma("gestionale")

    def controlla(self, r):
        f = next((x for x in SCRIVANIA.glob("da incassare*") if x.is_file()), None)
        testo = f.read_bytes().decode("utf-8-sig", "replace") if f else ""
        return [("il file c'e'", bool(f), f.name if f else str([x.name for x in SCRIVANIA.iterdir()])), ("cliente, numero e importo", "Rossetti" in testo and "118" in testo and "124050" in numeri(testo).replace("12405 ", "124050 "), testo[:200])]


class Stampa(Compito):
    nome, minuti = "stampa", 12
    domanda = "Stampa la foto del gatto che sta nei Download con la stampante Microsoft Print to PDF, e salva il PDF sul desktop col nome gatto."

    def prepara(self):
        riempi_scaricati()
        if "Print to PDF" not in ps("Get-Printer | ForEach-Object Name"):
            raise RuntimeError("questo computer non ha la stampante PDF")

    def controlla(self, r):
        f = SCRIVANIA / "gatto.pdf"

        def intero():   # la stampante puo' averlo ancora in mano
            try:
                return f.exists() and f.read_bytes()[:4] == b"%PDF" and f.stat().st_size > 3000
            except OSError:
                return False
        return [("il PDF c'e'", bool(aspetta(intero, 20)), str([x.name for x in SCRIVANIA.iterdir()]))]


TUTTI = {c.nome: c for c in (Calcolatrice, Spesa, Fatture, Scuro, Cliente, Importo, Esporta, Magazzino, Prenota, Scarpe, Tiramisu, Sabaudia, Paint, Sfondo, Affianca, Photoshop,
                             Rinomina, Aperti, Chiudi, Zip, Contratto, Sempre_acceso, Promemoria, Stampa)}


def come_a_casa():
    """L'ora e i formati di un PC italiano (la lingua di Windows resta inglese: cosi' e' nato questo computer)."""
    subprocess.run(["tzutil", "/s", "W. Europe Standard Time"], capture_output=True, creationflags=NIENTE)
    ps("Set-Culture it-IT; Set-WinHomeLocation 118")


import nuovi  # noqa: E402
TUTTI.update(nuovi.NUOVI)
import terzi  # noqa: E402
TUTTI.update(terzi.TERZI)
import quarti  # noqa: E402
TUTTI.update(quarti.QUARTI)
import quinti  # noqa: E402
TUTTI.update(quinti.QUINTI)
import sesti  # noqa: E402
TUTTI.update(sesti.SESTI)
# Le serie scritte da chi non ha visto il codice di Jack: ognuna nel suo file, coi suoi siti (sito.aggiungi) e i suoi programmi (.ps1)
for _serie in ("settimi", "ottavi", "noni", "decimi", "undicesimi", "dodicesimi", *(f"{s}_{g}" for s in ("tredicesimi", "quattordicesimi") for g in "abcde"), "quindicesimi_a", "quindicesimi_b", "sedicesimi_a", "sedicesimi_b", "diciassettesimi_a", "diciassettesimi_b", "diciottesimi_a", "diciottesimi_b", "diciannovesimi_a", "diciannovesimi_b", "ventesimi_a", "ventesimi_b", "ventunesimi_a", "ventunesimi_b", "ventiduesimi_a", "ventiduesimi_b", "ventitreesimi_a", "ventitreesimi_b", "ventiquattresimi_a", "ventiquattresimi_b", "venticinquesimi_a", "venticinquesimi_b", "ventiseiesimi_a", "ventiseiesimi_b", "ventisettesimi_a", "ventisettesimi_b", "ventottesimi_a", "ventottesimi_b", "ventinovesimi_a", "ventinovesimi_b", "trentesimi_a", "trentesimi_b", "trentunesimi_a", "trentunesimi_b", "trentunesimi_c", "trentunesimi_d", "trentaduesimi_a", "trentaduesimi_b", "trentaduesimi_c", "trentaduesimi_d"):
    if (QUI / f"{_serie}.py").exists():
        _m = __import__(_serie)
        _doppi = set(_m.LAVORI) & set(TUTTI)
        assert not _doppi, (_serie, _doppi)
        TUTTI.update(_m.LAVORI)
