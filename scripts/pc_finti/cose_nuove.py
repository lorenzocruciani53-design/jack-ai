"""Le cose nuove del 25/12/2026, sul computer vero: mouse e file com'e' comodo all'utente (app/mouse_tastiera.py), le pagine delle Impostazioni per nome (app/pagine_impostazioni.py), righe e
caselle cambiate dentro un Excel e un Word senza aprirli (app/nel_foglio.py, app/righe_intere.py), un campo gia' pieno, una tendina lunga con le virgole, una finestra rimasta fuori dallo schermo,
un file che nessun programma apre. La chiama cose_dirette.py, sulle macchine usa e getta di GitHub.
A giudicare non e' mai Jack: le impostazioni e i file si rileggono qui, per un'altra strada."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

SU_WINDOWS, SU_MAC = sys.platform == "win32", sys.platform == "darwin"
SU_WAYLAND = os.environ.get("XDG_SESSION_TYPE") == "wayland"


def _riga(*c):
    try:
        r = subprocess.run(c, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return repr(e)


def _registro(ramo, nome):
    t = _riga("reg", "query", ramo, "/v", nome)
    m = re.search(r"REG_\w+\s+(\S+)\s*$", t)
    return (str(int(m[1], 16)) if m[1].startswith("0x") else m[1]) if m else ""


_ESPLORA = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
# impostazione: (due valori da provare, dove la si rilegge)
_WINDOWS = {
    "doppio_clic": (("800", "300"), lambda: _registro(r"HKCU\Control Panel\Mouse", "DoubleClickSpeed")),
    "velocita_mouse": (("molto piu' lento", "molto piu' veloce"), lambda: _registro(r"HKCU\Control Panel\Mouse", "MouseSensitivity")),
    "mano_mouse": (("mancino", "destro"), lambda: _registro(r"HKCU\Control Panel\Mouse", "SwapMouseButtons")),
    "grandezza_freccia": (("200", "normale"), lambda: _registro(r"HKCU\Control Panel\Cursors", "CursorBaseSize") or "32"),
    "estensioni_file": (("si", "no"), lambda: _registro(_ESPLORA, "HideFileExt")),
    "file_nascosti": (("si", "no"), lambda: _registro(_ESPLORA, "Hidden")),
    "cronologia_appunti": (("si", "no"), lambda: _registro(r"HKCU\Software\Microsoft\Clipboard", "EnableClipboardHistory")),
}
_MAC = {
    "doppio_clic": (("800", "300"), lambda: _riga("defaults", "read", "-g", "com.apple.mouse.doubleClickThreshold")),
    "velocita_mouse": (("molto piu' lento", "molto piu' veloce"), lambda: _riga("defaults", "read", "-g", "com.apple.mouse.scaling")),
    "estensioni_file": (("si", "no"), lambda: _riga("defaults", "read", "-g", "AppleShowAllExtensions")),
    "file_nascosti": (("si", "no"), lambda: _riga("defaults", "read", "com.apple.finder", "AppleShowAllFiles")),
}
_LINUX = {
    "doppio_clic": (("800", "300"), lambda: _riga("gsettings", "get", "org.gnome.desktop.peripherals.mouse", "double-click")),
    "velocita_mouse": (("molto piu' lento", "molto piu' veloce"), lambda: _riga("gsettings", "get", "org.gnome.desktop.peripherals.mouse", "speed")),
    "mano_mouse": (("mancino", "destro"), lambda: _riga("gsettings", "get", "org.gnome.desktop.peripherals.mouse", "left-handed")),
    "grandezza_freccia": (("200", "normale"), lambda: _riga("gsettings", "get", "org.gnome.desktop.interface", "cursor-size")),
}


def mouse_e_file(P):
    """Ognuna si cambia due volte: ogni volta, riletta per un'altra strada, deve essere diversa da prima. E una che non si puo' non passa per fatta."""
    from app import pc_strumenti
    tutte = _WINDOWS if SU_WINDOWS else _MAC if SU_MAC else _LINUX if SU_WAYLAND else {}
    if not tutte:
        return print("     (Xfce senza le sue impostazioni: qui non si prova)")
    for cosa, (valori, rileggi) in tutte.items():
        com_era = rileggi()
        for v in valori:
            prima = rileggi()
            r = pc_strumenti.esegui("sistema", {"cosa": cosa, "valore": v})
            dopo, t = rileggi(), str(r.get("testo") or r.get("errore"))
            gia = "gia' cosi'" in t or "era gia'" in t
            P.ver(bool(r["ok"]) and (dopo != prima or gia) or not r["ok"] and dopo == prima and not t.startswith("Fatto"), f"{cosa} «{v}»: detto {'fatto' if r['ok'] else 'non fatto'}, e sul computer e' vero",
                  (t[:200], prima, dopo))
            print(f"     {cosa} {v}: {prima!r} -> {dopo!r} | {t[:170]}", flush=True)
            if not r["ok"]:
                break
        else:
            P.ver(com_era != "" or rileggi() != "", f"{cosa}: si rilegge davvero", com_era)


def pagine(P):
    """«Apri le impostazioni del mouse»: la pagina giusta, per nome."""
    from app import pagine_impostazioni as I
    J, ver, breve = P.J, P.ver, P.breve
    if not (SU_WINDOWS or SU_MAC or shutil.which("gnome-control-center")):
        return print("     (qui non ci sono le Impostazioni di GNOME)")
    J("nuova")
    for detta in ("Impostazioni mouse", "Impostazioni stampanti", "Impostazioni audio"):
        r = J("apri", cosa=I.windows(detta) or detta if SU_WINDOWS else detta)
        fine, trovata = time.time() + 12, ""
        while not trovata and time.time() < fine:
            time.sleep(0.6)
            trovata = next((x for x in str(J("finestre").get("testo")).splitlines() if re.search(r"(?i)settings|impostazioni|preferenc|system set", x)), "")
        ver(r["ok"] and trovata, f"apre «{detta}»", (breve(r), breve(J("finestre"))))
        print("     finestra:", trovata[:120], "|", str(breve(r))[:160], flush=True)
        J("chiudi", cosa="Impostazioni" if "mpostazion" in trovata else "Settings" if SU_WINDOWS else "System Settings" if SU_MAC else "Settings", senza_salvare=True)
        time.sleep(0.6)
    J("fine")


# ------------------------------------------------------------------ dentro ai file

def _zip(p: Path, pezzi: dict) -> None:
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, testo in pezzi.items():
            z.writestr(nome, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + testo)


_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_PAC = 'http://schemas.openxmlformats.org/package/2006'


def _excel(p: Path, righe: list[list]) -> None:
    dentro = ""
    for i, riga in enumerate(righe, 1):
        caselle = "".join(f'<c r="{"ABCDEF"[k]}{i}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{"ABCDEF"[k]}{i}" t="inlineStr"><is><t>{v}</t></is></c>' for k, v in enumerate(riga) if v != "")
        dentro += f'<row r="{i}">{caselle}</row>'
    m = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    _zip(p, {"[Content_Types].xml": f'<Types xmlns="{_PAC}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
             '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
             "_rels/.rels": f'<Relationships xmlns="{_PAC}/relationships"><Relationship Id="rId1" Type="{_REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
             "xl/workbook.xml": f'<workbook xmlns="{m}" xmlns:r="{_REL}"><sheets><sheet name="Soci" sheetId="1" r:id="rId1"/></sheets></workbook>',
             "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{_PAC}/relationships"><Relationship Id="rId1" Type="{_REL}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
             "xl/worksheets/sheet1.xml": f'<worksheet xmlns="{m}"><sheetData>{dentro}</sheetData></worksheet>'})


def _word(p: Path, righe: list[str]) -> None:
    w = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    _zip(p, {"[Content_Types].xml": f'<Types xmlns="{_PAC}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
             "_rels/.rels": f'<Relationships xmlns="{_PAC}/relationships"><Relationship Id="rId1" Type="{_REL}/officeDocument" Target="word/document.xml"/></Relationships>',
             "word/document.xml": f'<w:document xmlns:w="{w}"><w:body>' + "".join(f"<w:p><w:r><w:t>{r}</w:t></w:r></w:p>" for r in righe) + "</w:body></w:document>"})


def _scritte(p: Path, dove: str) -> list[str]:
    """Il testo di ogni riga, letto dal file com'e' sul disco."""
    t = zipfile.ZipFile(p).read(dove).decode("utf-8")
    if "sheet" not in dove:
        return ["".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", b)) for b in re.findall(r"<w:p[ >].*?</w:p>", t, re.S)]
    comuni = re.findall(r"<si>.*?</si>", zipfile.ZipFile(p).read("xl/sharedStrings.xml").decode("utf-8"), re.S) if "xl/sharedStrings.xml" in zipfile.ZipFile(p).namelist() else []
    fuori = []
    for riga in re.findall(r"<row[ >].*?</row>", t, re.S):
        voci = []
        for c in re.findall(r"<c [^>]*?(?:/>|>.*?</c>)", riga, re.S):
            v = re.search(r"<v>([^<]*)</v>", c)
            testo = "".join(re.findall(r"<t(?: [^>]*)?>([^<]*)</t>", comuni[int(v[1])])) if v and 't="s"' in c else v[1] if v else "".join(re.findall(r"<t(?: [^>]*)?>([^<]*)</t>", c))
            voci.append(testo)
        fuori.append(" | ".join(voci))
    return fuori


def _file(P, azione, **a):
    from app import pc_strumenti
    inizio = time.time()
    r = pc_strumenti.esegui("file_pc", {"azione": azione, "chat": "uno", "titolo": "Chat uno", **a})
    P.TEMPI.setdefault(f"file {azione}", []).append(time.time() - inizio)
    return r


def dentro_ai_file(P):
    from app import file_pc
    ver, breve = P.ver, P.breve
    if not file_pc.cartelle().get("documenti"):   # un Linux appena installato
        (Path.home() / "Documents").mkdir(parents=True, exist_ok=True)
    d = Path(file_pc.cartelle()["documenti"])
    soci, menu, testo = d / "Prova soci.xlsx", d / "Prova menu.docx", d / "Prova spesa.txt"
    _excel(soci, [["Nome", "Telefono", "Quota"], ["Alba Serra", "333 5550118", 30], ["Bruno Costa", "", 45], ["Carla Longo", "333 5550133", 30]])
    _word(menu, ["Pranzo", "- pasta al forno", "- insalata", "Cena", "- minestrone", "- frittata"])
    testo.write_text("Pane\nLatte\nUova\nFarina\n", encoding="utf-8")
    prima = soci.read_bytes()
    r = _file(P, "foglio", che="aggiungi", file=["Prova soci.xlsx"], cartella="Documenti", righe=[{"Nome": "Dario Verdolini", "Telefono": "333 5550144", "Quota": "30"}])
    ver(r["ok"] and _scritte(soci, "xl/worksheets/sheet1.xml")[-1] == "Dario Verdolini | 333 5550144 | 30", "una riga in piu' dentro a un Excel, senza aprirlo", (breve(r), _scritte(soci, "xl/worksheets/sheet1.xml")))
    r = _file(P, "foglio", che="scrivi", file=["Prova soci.xlsx"], cartella="Documenti", quale="Bruno Costa", colonna="Telefono", valore="333 5550122")
    ver(r["ok"] and "Bruno Costa | 333 5550122 | 45" in _scritte(soci, "xl/worksheets/sheet1.xml"), "una casella vuota riempita", (breve(r), _scritte(soci, "xl/worksheets/sheet1.xml")))
    r = _file(P, "annulla"), _file(P, "annulla")
    ver(soci.read_bytes() == prima, "e si torna indietro: il file e' quello di prima, byte per byte", [breve(x) for x in r])
    r = _file(P, "sposta_righe", file=["Prova menu.docx"], cartella="Documenti", righe=[{"riga": "insalata", "sotto": "Cena"}])
    ver(r["ok"] and _scritte(menu, "word/document.xml") == ["Pranzo", "- pasta al forno", "Cena", "- insalata", "- minestrone", "- frittata"]
        or r["ok"] and _scritte(menu, "word/document.xml") == ["Pranzo", "- pasta al forno", "Cena", "- minestrone", "- frittata", "- insalata"], "una riga passa sotto a un altro titolo in un Word", (breve(r), _scritte(menu, "word/document.xml")))
    r = _file(P, "sposta_righe", file=["Prova spesa.txt"], cartella="Documenti", ordina="nome")
    ver(r["ok"] and testo.read_text(encoding="utf-8").split() == ["Farina", "Latte", "Pane", "Uova"], "un elenco in ordine alfabetico", (breve(r), testo.read_text(encoding="utf-8")))
    r = _file(P, "converti", file=["Prova menu.docx"], cartella="Documenti", formato="pdf")
    fatto = d / "Prova menu.pdf"
    ver(r["ok"] and fatto.is_file() and fatto.read_bytes()[:5] == b"%PDF-" or not r["ok"] and not fatto.exists() and "Office" in str(r), "un Word in PDF: o il PDF c'e' davvero, o dice che cosa manca", breve(r))
    print("     in PDF:", str(breve(r))[:200], flush=True)


def pagine_dei_pdf(P):
    """Un PDF vero di quattro pagine: si divide, si gira, diventa foto (le pagine le disegna il sistema, ed e' diverso su Windows, Mac e Linux), si riunisce, si alleggerisce."""
    from PIL import Image
    from pypdf import PdfReader

    from app import file_pc
    ver, breve = P.ver, P.breve
    d = Path(file_pc.cartelle()["documenti"])
    colori = [(200, 30, 30), (30, 160, 40), (30, 60, 200), (240, 200, 20)]
    fogli = [Image.new("RGB", (420, 600), c) for c in colori]
    quattro = d / "Prova quattro.pdf"
    fogli[0].save(quattro, save_all=True, append_images=fogli[1:])

    def che_colore(p) -> int:
        with Image.open(p) as im:
            r, g, b = im.convert("RGB").getpixel((im.width // 2, im.height // 2))
        return min(range(4), key=lambda i: sum(abs(x - y) for x, y in zip((r, g, b), colori[i])))
    r = _file(P, "dividi", file=["Prova quattro.pdf"], cartella="Documenti", pagine="2-3", **{"in": "Documenti/Prova meta.pdf"})
    meta = d / "Prova meta.pdf"
    ver(r["ok"] and meta.is_file() and len(PdfReader(meta).pages) == 2, "le pagine 2 e 3 in un PDF loro", breve(r))
    r = _file(P, "converti", file=["Prova meta.pdf"], cartella="Documenti", formato="jpg")
    foto = sorted(d.glob("Prova meta*.jpg"))
    ver(r["ok"] and [che_colore(p) for p in foto] == [1, 2] or not r["ok"] and not foto and "poppler" in str(r), "una foto per pagina, quelle giuste e in ordine", (breve(r), [p.name for p in foto], [che_colore(p) for p in foto]))
    r = _file(P, "dividi", file=["Prova quattro.pdf"], cartella="Documenti", gira="90", pagine="1", **{"in": "Documenti/Prova girata.pdf"})
    girata = d / "Prova girata.pdf"
    ver(r["ok"] and girata.is_file() and [int(p.rotation) % 360 for p in PdfReader(girata).pages] == [90, 0, 0, 0], "gira solo la prima", (breve(r), girata.is_file() and [int(p.rotation) for p in PdfReader(girata).pages]))
    r = _file(P, "unisci", file=["Prova meta.pdf", "Prova quattro.pdf"], cartella="Documenti", **{"in": "Documenti/Prova insieme.pdf"})
    ver(r["ok"] and len(PdfReader(d / "Prova insieme.pdf").pages) == 6, "e le rimette insieme", breve(r))
    grande = Image.effect_noise((2400, 3200), 60).convert("RGB")
    pesante = d / "Prova pesante.pdf"
    grande.save(pesante, quality=95)
    era = pesante.stat().st_size
    r = _file(P, "converti", file=["Prova pesante.pdf"], cartella="Documenti", formato="pdf", peso="1")
    leggero = d / "Prova pesante (leggero).pdf"
    ver(r["ok"] and leggero.is_file() and leggero.stat().st_size < era * 0.6 and pesante.stat().st_size == era, "pesa meno, e l'originale resta com'era", (breve(r), era, leggero.is_file() and leggero.stat().st_size))


def parole_nelle_foto(P):
    """Uno scontrino fotografato, lo stesso girato di lato e una scansione di due pagine: le parole le legge il computer, e il lettore e' diverso su ogni sistema. I numeri devono essere quelli."""
    import base64

    from PIL import Image, ImageDraw, ImageFont
    from app import file_pc
    ver, breve = P.ver, P.breve
    d = Path(file_pc.cartelle()["documenti"])

    def foglio(righe):
        im = Image.new("RGB", (900, 200 + 75 * len(righe)), "white")
        for i, r in enumerate(righe):
            ImageDraw.Draw(im).text((70, 90 + 75 * i), r, fill="black", font=ImageFont.load_default(size=42))
        return im

    def lette(r):
        return base64.b64decode(str(r.get("dati") or "")).decode("utf-8", "replace")
    scontrino = foglio(["TRATTORIA VERDOLINI", "Via del Pozzo 3", "Data 12/09/2026", "Coperto 4,00", "Tagliatelle 11,50", "Acqua 2,30", "TOTALE EURO 17,80"])
    scontrino.save(d / "Prova scontrino.jpg", quality=92)
    scontrino.rotate(90, expand=True).save(d / "Prova scontrino di lato.png")
    foglio(["Verbale assemblea", "Presenti 14 soci", "Quota annuale 45 euro"]).save(d / "Prova scansione.pdf", save_all=True, append_images=[foglio(["Pagina due", "Prossima riunione", "marzo 2027"])])
    qui_no = "tesseract" if not SU_WINDOWS and not SU_MAC else "OCR" if SU_WINDOWS else "\0"   # manca il lettore del sistema: deve dirlo, col nome del pezzo
    for nome, voluti in (("Prova scontrino.jpg", ("17,80", "11,50", "12/09/2026")), ("Prova scontrino di lato.png", ("17,80", "11,50")), ("Prova scansione.pdf", ("14 soci", "45 euro", "marzo 2027"))):
        r = _file(P, "leggi", file=[nome], cartella="Documenti")
        t = " ".join(lette(r).split())
        ver(r["ok"] and r.get("scritte") and all(v in t for v in voluti) or not r["ok"] and qui_no.lower() in str(r).lower(), f"le parole dentro a «{nome}»", (breve(r), t[:300]))
        print(f"     {nome}: {t[:160]}", flush=True)
    (d / "Prova paesaggio.png").unlink(missing_ok=True)
    Image.new("RGB", (900, 600), (120, 160, 220)).save(d / "Prova paesaggio.png")
    r = _file(P, "leggi", file=["Prova paesaggio.png"], cartella="Documenti")
    ver(not r["ok"] and ("non ce ne trovo" in str(r) or qui_no.lower() in str(r).lower()), "una foto senza parole: lo dice, non inventa", breve(r))


# ------------------------------------------------------------------ nei programmi

def campo_pieno(P):
    """Un campo che ha gia' qualcosa dentro: si sostituisce, non ci si scrive in coda."""
    J, ver, breve = P.J, P.ver, P.breve
    f = P.Finestra("Prova Pieno", 80, 80, P.VERDE, "modulo")
    try:
        J("nuova"), J("finestre", porta_davanti="Prova Pieno")
        J("scrivi_testo", nome="Nome", testo="Anna Rossetti")
        r = J("scrivi_testo", nome="Nome", testo="Mario Verdolini", sostituisci=True)   # lo decide il server, che sa che cosa c'e' nel campo e che cosa ha chiesto l'utente
        fine = time.time() + 4
        while time.time() < fine and f.testo != "Mario Verdolini":
            time.sleep(0.2)
        ver(r["ok"] and f.testo == "Mario Verdolini", "il campo aveva gia' un nome: adesso ha solo quello nuovo", (f.testo, breve(r)))
        r = J("scrivi_testo", nome="Nome", testo="Mario Verdolini, detto Marietto")
        ver(r["ok"] and f.testo == "Mario Verdolini, detto Marietto", "se il testo nuovo contiene gia' quello di prima non si scrive due volte", (f.testo, breve(r)))
    finally:
        J("fine"), f.chiudi()
    if not SU_WINDOWS:
        return
    f = P.Finestra("Prova Menu", 80, 80, P.VERDE, "gestionale")
    try:
        J("nuova")
        r = J("finestre", porta_davanti="Prova Menu")
        t = str(r.get("testo"))
        ver("Nei menu di questo programma" in t and "Archivio" in t.split("Nei menu di questo programma")[-1], "la prima volta dice che cosa c'e' nei menu chiusi", t[-500:])
    finally:
        J("fine"), f.chiudi()


_TENDINE = r'''
param([string]$Titolo, [string]$Registro)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Segna($t) { [IO.File]::AppendAllText($Registro, $t + "`n", (New-Object Text.UTF8Encoding $false)) }
$f = New-Object Windows.Forms.Form; $f.Text = $Titolo; $f.StartPosition = 'Manual'; $f.SetBounds(120, 90, 700, 420)
$script:y = 30
function Tendina($nome, $voci) {
    $e = New-Object Windows.Forms.Label; $e.Text = $nome; $e.SetBounds(20, $script:y, 150, 24); $f.Controls.Add($e)
    $c = New-Object Windows.Forms.ComboBox; $c.DropDownStyle = 'DropDownList'; $c.SetBounds(180, $script:y, 420, 26); $c.AccessibleName = $nome; $c.Tag = $nome
    $voci | ForEach-Object { [void]$c.Items.Add($_) }
    $c.Add_SelectedIndexChanged({ Segna "$($this.Tag)=$($this.SelectedItem)" }); $f.Controls.Add($c); $script:y += 50
}
Tendina 'Fermata' @('Latina, stazione', 'Latina, centro', 'Fondi, piazza', 'Fondi, stazione', 'Sabaudia, lungomare', 'Terracina, porto', 'Terracina, centro', 'Priverno, stazione', 'Sezze, scalo', 'Cori, monte', 'Cori, valle', 'Norma, belvedere', 'Aprilia, nord', 'Aprilia, sud')
Tendina 'Taglia' @('S', 'M', 'L', 'XL', 'XXL', 'S lunga', 'M lunga', 'L lunga', 'XL lunga', 'XXL lunga', 'Su misura', 'Bambino 4', 'Bambino 6', 'Bambino 8')
Tendina 'Giorno' (1..31 | ForEach-Object { "$_" })
$f.Add_Shown({ $f.Activate(); Segna 'pronta' })
[Windows.Forms.Application]::Run($f)
'''


def _finestra_mia(P, titolo, codice):
    """Un programma piccolo, scritto qui, che segna in un file quello che gli arriva davvero."""
    dove = Path(tempfile.mkdtemp())
    (dove / "p.ps1").write_text(codice, encoding="utf-8-sig")
    reg = dove / "registro.txt"
    p = subprocess.Popen(["powershell", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-File", str(dove / "p.ps1"), titolo, str(reg)], creationflags=0x08000000)
    fine = time.time() + 90
    while time.time() < fine and not (reg.is_file() and "pronta" in reg.read_text("utf-8")):
        time.sleep(0.2)
    time.sleep(0.6)
    return p, lambda: [r for r in reg.read_text("utf-8").splitlines() if r != "pronta"] if reg.is_file() else []


def tendine(P):
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    p, righe = _finestra_mia(P, "Prova Tendine", _TENDINE)
    try:
        J("nuova"), J("finestre", porta_davanti="Prova Tendine")
        print("     elenco:", str(J("elementi").get("elementi") or "")[-700:], flush=True)
        for campo, detto, giusta in (("Fermata", "Terracina, centro", "Terracina, centro"), ("Taglia", "L", "L"), ("Taglia", "S lunga", "S lunga"), ("Giorno", "3", "3"), ("Fermata", "Fondi, stazione", "Fondi, stazione")):
            r = J("scrivi_testo", nome=campo, testo=detto)
            time.sleep(0.4)
            ver(r["ok"] and righe()[-1:] == [f"{campo}={giusta}"], f"«{campo}»: sceglie proprio «{giusta}»", (righe()[-3:], breve(r)))
        quante = len(righe())
        r = J("scrivi_testo", nome="Fermata", testo="Gaeta")
        time.sleep(0.3)
        ver(not r["ok"] and len(righe()) == quante, "una voce che non c'e' non diventa un'altra", (righe()[-1:], breve(r)))
    finally:
        J("fine"), p.kill()


def fuori_vista(P):
    """Una finestra rimasta dove c'era un altro schermo: Jack la riporta dentro e ci lavora."""
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    import ctypes
    u = ctypes.windll.user32
    f = P.Finestra("Prova Fuori", 80, 80, P.VERDE, "modulo")
    try:
        J("nuova"), J("finestre", porta_davanti="Prova Fuori")
        h = u.GetForegroundWindow()
        u.SetWindowPos(h, 0, -4200, 200, 0, 0, 0x0001 | 0x0004)
        time.sleep(0.5)
        r = J("scrivi_testo", nome="Nome", testo="Livia Costa")
        riq = (ctypes.c_long * 4)()
        u.GetWindowRect(h, riq)
        ver(r["ok"] and f.testo == "Livia Costa", "una finestra fuori dallo schermo: ci scrive lo stesso", (f.testo, list(riq), breve(r)))
        ver(riq[0] > -100, "e adesso si vede", (list(riq), breve(r)))
    finally:
        J("fine"), f.chiudi()


def _chi_lo_chiede(p):
    """Che finestra e' quella della domanda: il programma, la classe, e se si vede nell'elenco delle finestre. Solo da leggere quando la prova non va."""
    import ctypes
    import threading
    from app import dove_app, posto
    threading.Thread(target=lambda: os.startfile(str(p)), daemon=True).start()
    time.sleep(5)
    davanti, nome = posto._davanti(), ctypes.create_unicode_buffer(200)
    ctypes.windll.user32.GetClassNameW(ctypes.c_void_p(davanti), nome, 200)
    print(f"     la domanda: programma «{dove_app._exe(davanti)}», classe «{nome.value}», trovata {davanti in dove_app.con_quale()}, in tutto {len(dove_app.con_quale())}", flush=True)
    print("     chiusa:", dove_app.chiudi_con_quale(set()), "restano", len(dove_app.con_quale()), flush=True)


def senza_programma(P):
    """Un file che su questo computer nessun programma sa aprire: lo dice, invece di lasciare li' la domanda del sistema e dirlo aperto."""
    J, ver, breve = P.J, P.ver, P.breve
    if not SU_WINDOWS:
        return
    from app import file_pc
    d = Path(file_pc.cartelle()["desktop"])
    d.mkdir(parents=True, exist_ok=True)
    _excel(d / "Prova listino.xlsx", [["Voce", "Prezzo"], ["Taglio", 25]])
    _chi_lo_chiede(d / "Prova listino.xlsx")
    J("nuova")
    r = J("apri", cosa="Desktop/Prova listino.xlsx")
    t = str(r.get("errore") or r.get("testo") or "")
    print("     dice:", t[:400], flush=True)
    ver("NON APERTO" in t or r["ok"] and "Prova listino" in str(J("finestre")), "un Excel senza Excel: o si apre davvero, o dice che manca il programma", breve(r))
    J("premi_tasti", tasti="esc"), J("fine")
    # Come succede davvero: un'altra finestra davanti, e la richiesta che arriva in un filo suo. Il 26/12/2026 un «gennaio.docx» ha tenuto mouse e tastiera undici minuti.
    import threading
    from app import dove_app
    (d / "Prova guide.docx").write_bytes((d / "Prova listino.xlsx").read_bytes())
    c_erano, avuto = dove_app.con_quale(), {}
    J("nuova")
    J("apri", cosa="Impostazioni")
    t0 = time.time()
    filo = threading.Thread(target=lambda: avuto.update(r=J("apri", cosa="Desktop/Prova guide.docx")), daemon=True)
    filo.start()
    filo.join(45)
    quanto = time.time() - t0
    t = str((avuto.get("r") or {}).get("errore") or (avuto.get("r") or {}).get("testo") or "")
    print(f"     dopo {quanto:.1f} s dice:", t[:300], flush=True)
    ver(not filo.is_alive() and quanto < 25 and ("NON APERTO" in t or "Prova guide" in str(J("finestre"))), "un Word senza Word, con un'altra finestra davanti: torna subito", (round(quanto, 1), t[:300]))
    ver(not dove_app.con_quale() - c_erano, "e la domanda di Windows non resta aperta", dove_app.con_quale())
    t0 = time.time()
    r = J("finestre")
    ver(r["ok"] and time.time() - t0 < 10, "e il gesto dopo non aspetta nessuno", (round(time.time() - t0, 1), breve(r)))
    J("fine")


def notizie(P):
    """Come si chiama, che versione ha, che indirizzo e che numero di serie: quello che dice Jack e' quello che dice il sistema. E un comando che guarda e basta torna con la sua risposta."""
    import platform
    import socket
    from app import comandi_che_guardano, pc_strumenti
    r = pc_strumenti.esegui("sistema", {"cosa": "computer", "valore": "nome, sistema"})
    d = r.get("dati_pc") or {}
    nomi = {x.split(".")[0].lower() for x in (platform.node(), socket.gethostname(), os.environ.get("COMPUTERNAME") or "", _riga("scutil", "--get", "ComputerName") if SU_MAC else "", _riga("scutil", "--get", "LocalHostName") if SU_MAC else "") if x}
    P.ver(r["ok"] and str(d.get("nome") or "").split(".")[0].lower() in nomi, "il nome del computer e' quello vero", (r.get("testo"), nomi))
    if SU_WINDOWS:
        costruito = _riga("powershell", "-NoProfile", "-Command", "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion').CurrentBuild")
        P.ver(costruito and costruito in str(d.get("sistema")), "la versione di Windows ha il numero di build giusto", (d, costruito))
    else:
        vera = _riga("sw_vers", "-productVersion") if SU_MAC else re.search(r'(?m)^VERSION_ID="?([^"\n]+)', Path("/etc/os-release").read_text())[1]
        P.ver(vera in str(d.get("sistema")), "la versione del sistema e' quella vera", (d, vera))
    P.ver(not {"ip", "seriale"} & set(d) and "Indirizzo" not in r["testo"] and "serie" not in r["testo"], "l'indirizzo e il numero di serie non li dice da se'", r["testo"])
    r = pc_strumenti.esegui("sistema", {"cosa": "computer", "valore": "ip"})
    indirizzi = _riga("ipconfig") if SU_WINDOWS else _riga("ifconfig") if SU_MAC else _riga("ip", "addr")
    ip = str((r.get("dati_pc") or {}).get("ip") or "")
    P.ver(bool(re.fullmatch(r"\d+(?:\.\d+){3}", ip)) and ip in indirizzi, "l'indirizzo e' uno di quelli della scheda di rete", (r.get("testo"), indirizzi[:300]))
    r = pc_strumenti.esegui("sistema", {"cosa": "computer", "valore": "seriale"})
    print(f"     numero di serie: {'letto' if r['ok'] and (r.get('dati_pc') or {}).get('seriale') else 'qui non si legge'}", flush=True)
    comando = "Get-Process | Select-Object -First 3 Name" if SU_WINDOWS else "ls -la ~"
    r = pc_strumenti.esegui("comando_pc", {"comando": comando})
    testo = comandi_che_guardano.senza_chiavi(str(r.get("testo") or ""))
    P.ver(comandi_che_guardano.guarda(comando, True) and r["ok"] and len(testo) > 20, "un comando che guarda e basta: riconosciuto, e la risposta arriva intera", (r, testo[:200]))


TUTTE = (mouse_e_file, notizie, dentro_ai_file, pagine_dei_pdf, parole_nelle_foto, campo_pieno, tendine, fuori_vista, senza_programma, pagine)
