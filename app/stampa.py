"""Stampare senza aprire nessun programma (24/12/2026): «stampami queste foto», «fanne un PDF sul desktop».

Con mouse e tastiera sono quattro finestre diverse da un programma all'altro, e quella di «Microsoft Print to PDF» in piu': provando con un'AI vera Jack ci ha messo sette
minuti senza riuscirci. Qui il foglio lo compone Jack e lo consegna alla stampante, come fa un programma:
- foto e immagini, una per foglio (o piu' d'una), girate come vengono piu' grandi e mai tagliate; PDF; testi;
- Word, Excel e simili li stampa il loro programma, se c'e', senza farsi vedere;
- dopo si guarda la coda: «stampato» si dice solo se la stampante l'ha preso, se e' spenta o senza carta lo si dice.

Gira sul PC, da file_pc (azione «stampa»). Su Mac e Linux lo fa il sistema (lp). Il permesso lo chiede il server, prima (ai_router._esegui_file)."""
from __future__ import annotations

import contextlib
import os
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

from . import file_pc
from .programmi import piatto

FOTO = (".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".bmp", ".gif", ".webp", ".tif", ".tiff")
TESTI = (".txt", ".md", ".csv", ".log")
TANTI = 40            # fogli: di piu' si chiede (se ne accorge il server)
GRIGLIE = {1: (1, 1), 2: (1, 2), 4: (2, 2), 6: (2, 3), 8: (2, 4), 9: (3, 3)}   # quante per foglio: colonne e righe, col foglio in piedi
PUNTI = 300           # per pollice: di piu' su carta non si vede, e la coda si riempie
_FINTE = re.compile(r"(?i)print to pdf|xps|onenote|\bfax\b|\bpdf\b|send to|invia a")
Errore = file_pc.Errore


# ------------------------------------------------------------------ che cosa va su ogni foglio (uguale dappertutto)

def _immagine(p):
    """Una pagina da stampare: una foto, un foglio di un TIFF («(file, quale)») o le righe di un testo (una lista). Si disegna solo quando tocca a lei."""
    from PIL import Image, ImageOps
    if isinstance(p, list):
        return _foglio_di_testo(p)
    p, quale = p if isinstance(p, tuple) else (p, 0)
    try:
        im = Image.open(p)
        if quale:
            im.seek(quale)
        im = ImageOps.exif_transpose(im)   # una foto del telefono e' girata solo sulla carta d'identita'
        if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
            im = im.convert("RGBA")
            sfondo = Image.new("RGB", im.size, "white")
            sfondo.paste(im, mask=im.getchannel("A"))
            return sfondo
        return im.convert("RGB")
    except Exception as exc:  # noqa: BLE001 - rovinata, o di un tipo che qui non si apre
        raise Errore(f"«{p.name}» non si apre come immagine ({type(exc).__name__}): aprila col suo programma e stampala da li'.") from exc


def _carattere(alto: int):
    from PIL import ImageFont
    for nome in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"):
        with contextlib.suppress(OSError):
            return ImageFont.truetype(nome, alto)
    return ImageFont.load_default(alto)


_A4, _MARGINE, _PASSO = (1654, 2339), 150, 42   # le misure di un A4 a 200 punti per pollice
_PER_FOGLIO = (_A4[1] - 2 * _MARGINE) // _PASSO


def _pagine_di_testo(p: Path) -> list[list[str]]:
    """Un testo come lo stampa un blocco note: le righe di ogni foglio, che vanno a capo da sole. Senza disegnarle: mille righe disegnate tutte insieme sono 300 MB."""
    grezzo = p.read_bytes()
    testo = next((t for c in ("utf-8-sig", "utf-16" if grezzo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1252") for t in [_prova(grezzo, c)] if t is not None), "")
    f, largo = _carattere(29), _A4[0] - 2 * _MARGINE
    righe: list[str] = []
    for riga in testo.replace("\t", "    ").splitlines():
        while riga and f.getlength(riga) > largo:
            n = max(1, int(len(riga) * largo / f.getlength(riga)))
            while n > 1 and f.getlength(riga[:n]) > largo:
                n -= 1
            taglio = riga.rfind(" ", 0, n + 1)
            taglio = taglio if taglio > n // 2 else n
            righe.append(riga[:taglio].rstrip())
            riga = riga[taglio:].lstrip()
        righe.append(riga)
    return [righe[i:i + _PER_FOGLIO] for i in range(0, max(1, len(righe)), _PER_FOGLIO)]


def _foglio_di_testo(righe: list[str]):
    from PIL import Image, ImageDraw
    f, im = _carattere(29), Image.new("RGB", _A4, "white")
    d = ImageDraw.Draw(im)
    for k, riga in enumerate(righe):
        d.text((_MARGINE, _MARGINE + k * _PASSO), riga, fill="black", font=f)
    return im


def _prova(grezzo: bytes, come: str) -> str | None:
    try:
        return grezzo.decode(come)
    except UnicodeError:
        return None


_PDF = r"""$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$m=[System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1}
$conRisposta=$m|Where-Object{$_.IsGenericMethod -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'}|Select-Object -First 1
$senza=$m|Where-Object{-not $_.IsGenericMethod}|Select-Object -First 1
function Aspetta($op,$tipo){$t=$conRisposta.MakeGenericMethod($tipo).Invoke($null,@($op));$t.Wait();$t.Result}
$f=Aspetta ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:JACK_PDF)) ([Windows.Storage.StorageFile])
$d=Aspetta ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($f)) ([Windows.Data.Pdf.PdfDocument])
"pagine $($d.PageCount)"
if($env:JACK_PDF_IN){for($i=0;$i -lt $d.PageCount;$i++){
$p=$d.GetPage($i);$s=New-Object Windows.Storage.Streams.InMemoryRandomAccessStream;$o=New-Object Windows.Data.Pdf.PdfPageRenderOptions
$o.DestinationWidth=[uint32][math]::Max(1,[math]::Min(3600,$p.Size.Width/96*250))
$senza.Invoke($null,@($p.RenderToStreamAsync($s,$o))).Wait()
$n=[System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($s.GetInputStreamAt(0));$q=[System.IO.File]::Create((Join-Path $env:JACK_PDF_IN ('{0:00000}.png' -f $i)));$n.CopyTo($q);$q.Close();$p.Dispose()}}"""


def _pdf(p: Path, dove: str = "") -> int:
    """Quante pagine ha; con «dove» ne fa anche le immagini. Le disegna Windows (da Windows 10), niente da installare."""
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _PDF], capture_output=True, text=True, errors="replace", timeout=240,
                           env={**os.environ, "JACK_PDF": str(p), "JACK_PDF_IN": dove}, creationflags=0x08000000)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Errore(f"«{p.name}»: non riesco a preparare le pagine del PDF. Aprilo e stampalo dal programma.") from exc
    m = re.search(r"pagine (\d+)", r.stdout or "")
    if not m or r.returncode:
        raise Errore(f"«{p.name}» non si legge come PDF (rovinato, o con una password): aprilo e stampalo dal programma.")
    return int(m[1])


def _immagini_dentro(p: Path) -> int:
    """Un TIFF dello scanner ha una pagina per foglio; una foto e' una. Se e' rovinata si dice adesso, non a meta' della stampa."""
    from PIL import Image
    try:
        with Image.open(p) as im:
            return int(getattr(im, "n_frames", 1)) if p.suffix.lower() in (".tif", ".tiff") else 1
    except Exception as exc:  # noqa: BLE001
        raise Errore(f"«{p.name}» non si apre come immagine ({type(exc).__name__}): aprila col suo programma e stampala da li'.") from exc


def _pagine_scritte(p: Path) -> int | None:
    """Quante pagine dice di avere, senza aprirlo col suo programma: Word e gli altri lo scrivono dentro il file quando salvano; un PDF ha un segno per ogni pagina."""
    est = p.suffix.lower()
    try:
        if est == ".pdf":
            if shutil.which("pdfinfo") and (m := re.search(r"(?m)^Pages:\s+(\d+)", _riga("pdfinfo", str(p)))):
                return int(m[1])
            if p.stat().st_size < 200 * 1024 ** 2 and (n := len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", p.read_bytes()))):
                return n
            m = re.search(r"(\d+)", _riga("mdls", "-raw", "-name", "kMDItemNumberOfPages", str(p))) if shutil.which("mdls") else None
            return int(m[1]) if m else None
        with zipfile.ZipFile(p) as z:
            dove, come = ("meta.xml", rb'page-count="(\d+)"') if est in (".odt", ".odp") else ("docProps/app.xml", rb"<Slides>(\d+)</Slides>" if est.startswith(".pp") else rb"<Pages>(\d+)</Pages>")
            m = re.search(come, z.read(dove)) if est not in (".xlsx", ".xlsm", ".ods") else None   # un foglio di calcolo non lo sa nessuno finche' non si stampa
            return int(m[1]) or None if m else None
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return None


def _fogli(p: Path) -> int | None:
    """Quante pagine occupa, prima di stampare. None = non si sa: allora si chiede, non si dice «uno» (24/12/2026: un Word di 312 pagine contava un foglio)."""
    est = p.suffix.lower()
    if est in TESTI:
        return len(_pagine_di_testo(p))
    if est in FOTO:
        return _immagini_dentro(p)
    return _pdf(p) if est == ".pdf" and file_pc.WINDOWS else _pagine_scritte(p)


def posti(largo: int, alto: int, quante: int) -> list[tuple[int, int, int, int]]:
    """I riquadri del foglio, uno per immagine: col foglio per lungo le righe diventano colonne."""
    col, righe = GRIGLIE[quante] if alto >= largo else GRIGLIE[quante][::-1]
    aria = 0 if quante == 1 else min(largo, alto) // 40
    w, h = (largo - aria * (col - 1)) // col, (alto - aria * (righe - 1)) // righe
    return [(c * (w + aria), r * (h + aria), w, h) for r in range(righe) for c in range(col)][:quante]


def dentro(im: tuple[int, int], posto: tuple[int, int, int, int], punti: int) -> tuple[int, int, int, int]:
    """Dove va: intera, piu' grande che si puo', in mezzo. Un'immagine piccolissima non si gonfia fino a vederne i quadratini (60 punti per pollice)."""
    x, y, w, h = posto
    s = min(w / im[0], h / im[1], punti / 60)
    a, b = max(1, round(im[0] * s)), max(1, round(im[1] * s))
    return x + (w - a) // 2, y + (h - b) // 2, a, b


def per_lungo(misure: list[tuple[int, int]], quante: int) -> bool:
    """Il foglio si gira se cosi' le immagini vengono piu' grandi."""
    def quanto(largo: int, alto: int) -> float:
        return sum(min(w / im[0], h / im[1]) ** 2 * im[0] * im[1] for im, (_x, _y, w, h) in zip(misure, posti(largo, alto, quante)))
    return quanto(2970, 2100) > quanto(2100, 2970) * 1.02


# ------------------------------------------------------------------ Windows (separato per le prove)

def _win():
    import ctypes
    from ctypes import wintypes as t
    s, g = ctypes.WinDLL("winspool.drv", use_last_error=True), ctypes.WinDLL("gdi32", use_last_error=True)
    P, D, W = ctypes.c_void_p, t.DWORD, t.LPCWSTR
    for f, argomenti in ((s.EnumPrintersW, [D, W, D, P, D, P, P]), (s.GetDefaultPrinterW, [P, P]), (s.OpenPrinterW, [W, P, P]), (s.ClosePrinter, [P]), (s.GetPrinterW, [P, D, P, D, P]),
                         (s.GetJobW, [P, D, D, P, D, P]), (s.DocumentPropertiesW, [P, P, W, P, P, D]), (g.DeleteDC, [P]), (g.GetDeviceCaps, [P, ctypes.c_int]), (g.StartDocW, [P, P]),
                         (g.StartPage, [P]), (g.EndPage, [P]), (g.EndDoc, [P]), (g.AbortDoc, [P]), (g.SetStretchBltMode, [P, ctypes.c_int]), (g.SetBrushOrgEx, [P, ctypes.c_int, ctypes.c_int, P]),
                         (g.StretchDIBits, [P, *[ctypes.c_int] * 8, P, P, ctypes.c_uint, D])):
        f.argtypes, f.restype = argomenti, ctypes.c_int
    g.CreateDCW.argtypes, g.CreateDCW.restype = [W, W, W, P], P
    g.ResetDCW.argtypes, g.ResetDCW.restype = [P, P], P
    return ctypes, s, g


def _aperta(ctypes, s, nome: str):
    h = ctypes.c_void_p()
    if not s.OpenPrinterW(nome, ctypes.byref(h), None):
        raise Errore(f"La stampante «{nome}» non si lascia usare: controlla che sia accesa e collegata.")
    return h


def _stampanti_windows() -> list[dict]:
    """{"nome", "sua" (la predefinita), "porta", "spenta", "guaio"} di ognuna."""
    ctypes, s, _g = _win()
    serve, quante, n = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_ulong(300)
    s.EnumPrintersW(6, None, 4, None, 0, ctypes.byref(serve), ctypes.byref(quante))
    if not serve.value:
        if ctypes.get_last_error() in (1722, 1753):
            raise Errore("Il servizio di stampa di Windows e' spento su questo PC.")
        return []
    dati = ctypes.create_string_buffer(serve.value)
    if not s.EnumPrintersW(6, None, 4, dati, serve.value, ctypes.byref(serve), ctypes.byref(quante)):
        return []
    largo = 2 * ctypes.sizeof(ctypes.c_void_p) + 8   # PRINTER_INFO_4: due puntatori e un numero
    largo += -largo % ctypes.sizeof(ctypes.c_void_p)
    nomi = [ctypes.wstring_at(ctypes.c_void_p.from_buffer(dati, i * largo).value) for i in range(quante.value)]
    sua = ctypes.create_unicode_buffer(300)
    predefinita = sua.value if s.GetDefaultPrinterW(sua, ctypes.byref(n)) else ""
    return [{"nome": x, "sua": x == predefinita, **_come_sta(x)} for x in nomi]


# I guai che una persona capisce: (segno, parole)
_GUAI = ((0x10, "e' senza carta"), (0x8, "ha la carta inceppata"), (0x400000, "ha uno sportello aperto"), (0x40000, "e' senza inchiostro o toner"), (0x1000, "non e' raggiungibile"),
         (0x80, "risulta spenta o scollegata"), (0x100000, "chiede che qualcuno la guardi"), (0x1, "e' in pausa"), (0x2, "segnala un errore"))


def _come_sta(nome: str) -> dict:
    ctypes, s, _g = _win()
    try:
        h = _aperta(ctypes, s, nome)
    except Errore:
        return {"porta": "", "spenta": True, "guaio": "non si lascia usare"}
    try:
        serve = ctypes.c_ulong()
        s.GetPrinterW(h, 2, None, 0, ctypes.byref(serve))
        dati = ctypes.create_string_buffer(max(serve.value, 1))
        if not s.GetPrinterW(h, 2, dati, serve.value, ctypes.byref(serve)):
            return {"porta": "", "spenta": False, "guaio": ""}
        parole = ctypes.sizeof(ctypes.c_void_p)
        porta = ctypes.c_void_p.from_buffer(dati, 3 * parole).value
        segni, stato = ctypes.c_ulong.from_buffer(dati, 13 * parole).value, ctypes.c_ulong.from_buffer(dati, 13 * parole + 20).value
        guaio = "risulta spenta o scollegata" if segni & 0x400 else next((g for b, g in _GUAI if stato & b), "")
        return {"porta": ctypes.wstring_at(porta) if porta else "", "spenta": bool(segni & 0x400 or stato & 0x80), "guaio": guaio}
    finally:
        s.ClosePrinter(h)


class _Windows:
    """Un documento mandato alla stampante: ogni foglio sono delle immagini, ognuna al suo posto."""

    def __init__(self, nome: str, titolo: str, uscita: Path | None):
        self.c, self.s, self.g = _win()
        c = self.c
        self.nome, self.h, self.dc, self.lavoro = nome, _aperta(c, self.s, nome), None, 0
        n = self.s.DocumentPropertiesW(None, self.h, nome, None, None, 0)
        self.modo = c.create_string_buffer(max(n, 220)) if n > 0 else None
        if self.modo is not None and self.s.DocumentPropertiesW(None, self.h, nome, self.modo, None, 2) < 0:
            self.modo = None

        class Documento(c.Structure):
            _fields_ = [("cbSize", c.c_int), ("nome", c.c_wchar_p), ("uscita", c.c_wchar_p), ("tipo", c.c_wchar_p), ("come", c.c_ulong)]
        self.dc = self.g.CreateDCW("WINSPOOL", nome, None, self.modo)
        if not self.dc:
            raise Errore(f"La stampante «{nome}» non si lascia usare: controlla che sia accesa e collegata.")
        self.doc = Documento(c.sizeof(Documento), titolo[:200], str(uscita) if uscita else None, None, 0)
        self.lungo = None

    def misure(self, per_lungo: bool) -> tuple[int, int, int]:
        """Il foglio, girato come serve: (largo, alto, punti per pollice) della parte dove si puo' stampare."""
        c = self.c
        if self.modo is not None and per_lungo != self.lungo:
            c.c_ulong.from_buffer(self.modo, 72).value |= 1
            c.c_short.from_buffer(self.modo, 76).value = 2 if per_lungo else 1
            self.s.DocumentPropertiesW(None, self.h, self.nome, self.modo, self.modo, 10)
            self.g.ResetDCW(self.dc, self.modo)
        self.lungo = per_lungo
        if not self.lavoro:
            self.lavoro = self.g.StartDocW(self.dc, c.byref(self.doc))
            if self.lavoro <= 0:
                raise Errore("Annullato: la finestra della stampante e' stata chiusa." if c.get_last_error() == 1223 else f"La stampante «{self.nome}» non ha preso il lavoro.")
        return self.g.GetDeviceCaps(self.dc, 8), self.g.GetDeviceCaps(self.dc, 10), self.g.GetDeviceCaps(self.dc, 88)

    def foglio(self, cose: list) -> None:
        """«cose» = [(immagine, (x, y, largo, alto))]."""
        c, g = self.c, self.g
        if g.StartPage(self.dc) <= 0:
            raise Errore(f"La stampante «{self.nome}» si e' fermata.")
        g.SetStretchBltMode(self.dc, 4)
        g.SetBrushOrgEx(self.dc, 0, 0, None)
        for im, (x, y, w, h) in cose:
            largo, alto = im.size
            passo = (largo * 3 + 3) // 4 * 4
            punti = im.tobytes("raw", "BGR", passo, -1)
            testa = (40).to_bytes(4, "little") + largo.to_bytes(4, "little") + alto.to_bytes(4, "little") + (1).to_bytes(2, "little") + (24).to_bytes(2, "little") + bytes(24)
            if g.StretchDIBits(self.dc, x, y, w, h, 0, 0, largo, alto, punti, testa, 0, 0x00CC0020) in (0, -1):
                raise Errore(f"La stampante «{self.nome}» non ha preso un'immagine.")
        if g.EndPage(self.dc) <= 0:
            raise Errore(f"La stampante «{self.nome}» si e' fermata.")

    def fine(self) -> None:
        self.g.EndDoc(self.dc)

    def annulla(self) -> None:
        if self.lavoro > 0:
            self.g.AbortDoc(self.dc)

    def coda(self) -> str | None:
        """None = la stampante l'ha preso tutto; "" = e' ancora in coda; altrimenti che cosa non va."""
        c, serve = self.c, self.c.c_ulong()
        self.s.GetJobW(self.h, self.lavoro, 1, None, 0, c.byref(serve))
        if not serve.value:
            return None
        dati = c.create_string_buffer(serve.value)
        if not self.s.GetJobW(self.h, self.lavoro, 1, dati, serve.value, c.byref(serve)):
            return None
        stato = c.c_ulong.from_buffer(dati, 7 * c.sizeof(c.c_void_p)).value   # JOB_INFO_1: un numero (piu' il vuoto) e sei puntatori
        if stato & 0x80:
            return None
        return next((g for b, g in ((0x40, "e' senza carta"), (0x20, "risulta spenta o scollegata"), (0x400, "chiede che qualcuno la guardi"), (0x2, "segnala un errore"), (0x200, "e' bloccata")) if stato & b), "")

    def chiudi(self) -> None:
        if self.dc:
            self.g.DeleteDC(self.dc)
        self.s.ClosePrinter(self.h)
        self.dc = None


def _del_suo_programma(p: Path, stampante: str) -> bool:
    """Word, Excel…: il programma che li apre sa anche stamparli senza farsi vedere (il comando «printto»). False = non c'e'."""
    import ctypes
    n = ctypes.c_ulong(1000)
    cosa = ctypes.create_unicode_buffer(1000)
    a = ctypes.WinDLL("shlwapi").AssocQueryStringW
    a.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p]
    if a(0, 1, p.suffix, "printto", cosa, ctypes.byref(n)) or not cosa.value:
        return False
    u = ctypes.WinDLL("shell32").ShellExecuteW
    u.argtypes, u.restype = [ctypes.c_void_p, *[ctypes.c_wchar_p] * 4, ctypes.c_int], ctypes.c_void_p
    return int(u(None, "printto", str(p), f'"{stampante}"', str(p.parent), 0) or 0) > 32


# ------------------------------------------------------------------ Mac e Linux: ci pensa il sistema

def _riga(*comando) -> str:
    try:
        r = subprocess.run(comando, capture_output=True, text=True, timeout=30, env={**os.environ, "LC_ALL": "C"})
        return r.stdout if not r.returncode else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _stampanti_altrove() -> list[dict]:
    if not shutil.which("lpstat"):
        return []
    sua = next(iter(re.findall(r"destination: (\S+)", _riga("lpstat", "-d"))), "")
    nomi = list(dict.fromkeys(_riga("lpstat", "-e").split() or re.findall(r"(?m)^printer (\S+)", _riga("lpstat", "-p"))))
    return [{"nome": n, "sua": n == sua, "porta": "", "spenta": False, "guaio": ""} for n in nomi]


def _con_lp(quali: list[Path], stampante: str, copie: int, per_foglio: int, grigio: bool) -> str:
    extra = ["-o", "fit-to-page", *(["-o", f"number-up={per_foglio}"] if per_foglio > 1 else []), *(["-o", "ColorModel=Gray", "-o", "print-color-mode=monochrome"] if grigio else [])]
    r = subprocess.run(["lp", "-d", stampante, "-n", str(copie), *extra, "--", *map(str, quali)], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise Errore(f"La stampante «{stampante}» non ha preso il lavoro: {' '.join((r.stderr or r.stdout).split())[:200]}")
    lavoro = next(iter(re.findall(r"request id is (\S+)", r.stdout)), "")
    fine = time.time() + 8
    while lavoro and time.time() < fine:
        if lavoro not in _riga("lpstat", "-o", stampante):
            return ""
        time.sleep(0.5)
    return "e' ancora in coda"


# ------------------------------------------------------------------ da usare

def stampanti() -> list[dict]:
    return _stampanti_windows() if file_pc.WINDOWS else _stampanti_altrove()


def _quale(voluta: str, tutte: list[dict]) -> dict | None:
    """Quella detta («la HP», «in PDF»), se no la predefinita. None = un PDF, e qui non c'e' una stampante che lo fa."""
    v = piatto(voluta)
    if v:
        parole = v.split()
        for prova in (lambda n: n == v, lambda n: v in n, lambda n: all(p in n for p in parole)):
            trovate = [s for s in tutte if prova(piatto(s["nome"]))]
            if trovate:
                return next((s for s in trovate if s["sua"]), trovate[0])
        if "pdf" in parole:
            return next((s for s in tutte if s["porta"].upper().startswith("PORTPROMPT") and "pdf" in piatto(s["nome"])), None)
        raise Errore(f"Non c'e' una stampante «{voluta}». Su questo PC ci sono: {file_pc._elenco([s['nome'] for s in tutte]) or 'nessuna'}.")
    if not tutte:
        raise Errore("Su questo PC non c'e' nessuna stampante. Posso farne un PDF: «stampante» = «pdf», e in «in» dove metterlo.")
    sua, vere = next((s for s in tutte if s["sua"]), None), [s for s in tutte if not _FINTE.search(s["nome"])]
    if sua and sua in vere:
        return sua
    # La predefinita e' «Microsoft Print to PDF» (Windows ci mette l'ultima usata): chi dice «stampami le foto» vuole la carta.
    if not vere:
        raise Errore("Su questo PC non c'e' una stampante vera, solo quelle che fanno un file. Posso farne un PDF: «stampante» = «pdf», e in «in» dove metterlo. Dillo all'utente.")
    if len(vere) > 1:
        raise Errore(f"Le stampanti sono {len(vere)}: {file_pc._elenco([s['nome'] for s in vere])}. Chiedi all'utente quale, e scrivila in «stampante».")
    return vere[0]


def _pagine(quali: list[Path], cassetto: str) -> list[list]:
    """Ogni file: le sue immagini, una per pagina."""
    out = []
    for i, p in enumerate(quali):
        est = p.suffix.lower()
        if est == ".pdf":
            dove = Path(cassetto) / str(i)
            dove.mkdir()
            _pdf(p, str(dove))
            out.append(sorted(dove.glob("*.png")))
        else:
            out.append(_pagine_di_testo(p) if est in TESTI else [(p, i) for i in range(_immagini_dentro(p))])
    return out


def _in_pdf(fogli, uscita: Path) -> None:
    """Un PDF senza nessuna stampante: le immagini su fogli A4, uno alla volta (trecento foto insieme non stanno in memoria)."""
    from PIL import Image
    for n, (cose, lungo, quante) in enumerate(fogli):
        largo, alto = (3508, 2480) if lungo else (2480, 3508)
        foglio = Image.new("RGB", (largo, alto), "white")
        for im, posto in zip(cose, posti(largo - 200, alto - 200, quante)):
            x, y, w, h = dentro(im.size, posto, PUNTI)
            foglio.paste(im.resize((w, h), Image.LANCZOS), (x + 100, y + 100))
        foglio.save(uscita, "PDF", resolution=PUNTI, append=n > 0)


def stampa(a: dict) -> dict:
    """«file» (nomi, o un gruppo) e «cartella» come per gli altri file; «stampante», «copie», «per_foglio», «bianco_nero». Un PDF va in «in», col nome in «nomi»."""
    quali = file_pc._quali(a, massimo=300)
    if any(p.is_dir() for p in quali):
        raise Errore("Una cartella non si stampa: di' quali file, anche a gruppi («*.jpg»).")
    numero = lambda v, massimo: max(1, min(massimo, int(v))) if str(v or "").strip().isdigit() else 1  # noqa: E731
    copie, chieste, grigio = numero(a.get("copie"), 200), numero(a.get("per_foglio"), 9), bool(a.get("bianco_nero"))
    per_foglio = next(n for n in sorted(GRIGLIE) if n >= chieste)
    tutte = stampanti()
    sua = _quale(str(a.get("stampante") or ""), tutte)
    in_pdf = sua is None or sua["porta"].upper().startswith("PORTPROMPT")
    altri = [p for p in quali if p.suffix.lower() not in (*FOTO, *TESTI, ".pdf")]
    from . import pagine_pdf
    if altri and in_pdf and len(altri) == len(quali) and all(p.suffix.lower() in pagine_pdf.DOCUMENTI for p in altri):   # «mettimi la lettera in PDF»: lo fa il suo programma, senza farsi vedere
        return pagine_pdf.in_pdf(quali, {**a, "in": a.get("in") or "Desktop"})
    if altri and (len(altri) < len(quali) or in_pdf):
        raise Errore(f"{file_pc._elenco([p.name for p in altri])}: questo lo {'mette in PDF' if in_pdf else 'stampa'} il suo programma. "
                     + ("Aprilo e salvalo come PDF da li'." if in_pdf else "Stampalo da solo, in una chiamata a parte."))
    uscita = None
    if in_pdf:
        detto = str(a.get("in") or "").strip()
        col_nome = re.search(r"(?i)([^\\/]+)\.pdf$", detto)
        dove = file_pc.cartella(detto[:col_nome.start()].rstrip("\\/") or "Desktop" if col_nome else detto or "Desktop")
        nomi = a.get("nomi") or []
        nome = file_pc._nome_buono((nomi if isinstance(nomi, str) else str(nomi[0]) if nomi else "") or (col_nome[1] if col_nome else quali[0].stem))
        uscita = file_pc._libero(dove / (nome if nome.lower().endswith(".pdf") else nome + ".pdf"))
    quante = [_fogli(p) for p in quali]
    incerti, contati = [p.name for p, n in zip(quali, quante) if n is None], sum(n or 1 for n in quante)
    fogli = contati if per_foglio == 1 else -(-contati // per_foglio)
    dove_va = f"in un PDF, {file_pc.bella(uscita)}" if uscita else f"su «{sua['nome']}»"
    conto = file_pc._quanti(fogli * copie, "foglio", "fogli") + (f" in tutto, {copie} copie" if copie > 1 else "") + (f", {per_foglio} per foglio" if per_foglio > 1 else "") + (", in bianco e nero" if grigio else "")
    if incerti:
        conto = f"almeno {conto} (quante pagine ha{'nno' if len(incerti) > 1 else ''} {file_pc._elenco(incerti, 3)} si sa solo stampando)"
    if a.get("prova"):
        return {**file_pc._come_visto(quali), "prova": True, "pdf": bool(uscita), "quanti": len(quali), "fogli": fogli * copie, "incerto": bool(incerti), "testo": f"Stampare {file_pc._elenco([p.name for p in quali], 20)} {dove_va}: {conto}."}
    if (fogli * copie > TANTI or incerti and not uscita) and not a.get("tanti"):
        raise Errore((f"Quante pagine ha {file_pc._elenco(incerti, 3)} non si sa prima" if incerti else f"Sono {fogli * copie} fogli") + ": chiedi prima all'utente se li vuole davvero tutti.")
    esito = {"quanti": len(quali), "file": [p.name for p in quali], "in": sua["nome"] if sua and not in_pdf else file_pc.bella(uscita.parent) if uscita else ""}
    if altri:
        return {**esito, **_altri(altri, sua, copie)}
    if not file_pc.WINDOWS and sua and not in_pdf:
        resta = _con_lp(quali, sua["nome"], copie, per_foglio, grigio)
        return {**esito, "testo": f"Mandat{'o' if len(quali) == 1 else 'i'} alla stampante «{sua['nome']}»: {file_pc._elenco([p.name for p in quali])}, {conto}." + (f" Il lavoro {resta}: di' all'utente di guardare la stampante." if resta else "")}
    with tempfile.TemporaryDirectory(prefix="jack-stampa-", ignore_cleanup_errors=True) as cassetto:
        pagine = [x for f in _pagine(quali, cassetto) for x in f]
        gruppi = [pagine[i:i + per_foglio] for i in range(0, len(pagine), per_foglio)]

        def composti():
            for gruppo in gruppi * copie:
                cose = [_immagine(x) for x in gruppo]
                yield [x.convert("L").convert("RGB") for x in cose] if grigio else cose, per_lungo([x.size for x in cose], per_foglio), per_foglio
        try:
            resta: str | None = _in_pdf(composti(), uscita) if sua is None else _manda(sua["nome"], quali[0].stem if len(quali) == 1 else f"{len(quali)} file", uscita, composti())
        except BaseException:
            if uscita:   # un PDF con due pagine su quattro non e' un PDF: non si lascia li'
                with contextlib.suppress(OSError):
                    uscita.unlink(missing_ok=True)
            raise
    if uscita:
        if not _arrivato(uscita):
            raise Errore(f"Il PDF {file_pc.bella(uscita)} non e' nato: riprova, o aprilo nel suo programma.")
        file_pc._segna({"che": "crea", "coppie": [("", str(uscita))], "nuove": [], "detto": f"creato il PDF «{uscita.name}»"})
        return {**esito, "quanti": 1, "pdf": True, "file": [uscita.name], "testo": f"FATTO, controllato sul disco: {file_pc.bella(uscita)} ({conto}). Dentro: {file_pc._elenco([p.name for p in quali])}."}
    guaio = resta or ("" if resta is None else next((s["guaio"] for s in stampanti() if s["nome"] == sua["nome"]), ""))
    come = (f"NON ANCORA STAMPATO: il lavoro e' in coda ma la stampante {guaio}. Dillo all'utente: uscira' da solo quando e' a posto." if guaio else
            "La stampante ha preso tutto." if resta is None else "La stampante ci sta lavorando.")
    return {**esito, "no": int(bool(guaio)), "testo": f"Mandat{'o' if len(quali) == 1 else 'i'} alla stampante «{sua['nome']}»: {file_pc._elenco([p.name for p in quali])}, {conto}. {come}"}


def _manda(nome: str, titolo: str, uscita: Path | None, fogli) -> str | None:
    """Consegna i fogli e guarda la coda: None = presi tutti, "" = ancora in coda, se no che cosa non va."""
    d = _Windows(nome, titolo, uscita)
    try:
        for cose, lungo, quante in fogli:
            largo, alto, punti = d.misure(lungo)
            da_mettere = []
            for im, posto in zip(cose, posti(largo, alto, quante)):
                x, y, w, h = dentro(im.size, posto, punti)
                massimo = max(1, round(max(w, h) * min(1, PUNTI / punti)))
                if max(im.size) > massimo * 1.2:
                    im = im.copy()
                    im.thumbnail((massimo, massimo))
                da_mettere.append((im, (x, y, w, h)))
            d.foglio(da_mettere)
        d.fine()
        fine, resta = time.time() + 8, d.coda()
        while resta is not None and time.time() < fine:
            time.sleep(0.3)
            resta = d.coda()
        return resta
    except Exception:
        d.annulla()
        raise
    finally:
        d.chiudi()


def _arrivato(p: Path, secondi: float = 40.0) -> bool:
    """Il PDF c'e', ed e' finito: la stampante di Windows lo scrive un attimo dopo."""
    fine, prima = time.time() + secondi, -1
    while time.time() < fine:
        with contextlib.suppress(OSError):
            ora = p.stat().st_size
            if ora > 0 and ora == prima:
                with p.open("rb") as f:
                    return f.read(5) == b"%PDF-"
            prima = ora
        time.sleep(0.3)
    return False


def e_una_stampante(cosa: str) -> str:
    """«Apri Microsoft Print to PDF»: non e' un programma. Il suo nome, o ""."""
    v = piatto(cosa)
    try:
        return next((s["nome"] for s in stampanti() if v and piatto(s["nome"]) == v), "")
    except Exception:  # noqa: BLE001 - la stampa e' spenta: non e' di questo che si parla
        return ""


def _altri(quali: list[Path], sua: dict, copie: int) -> dict:
    if file_pc.WINDOWS:
        no = [p.name for p in quali if not all(_del_suo_programma(p, sua["nome"]) for _ in range(copie))]
    else:
        ufficio = shutil.which("soffice") or shutil.which("libreoffice")
        no = [p.name for p in quali if not ufficio or any(subprocess.run([ufficio, "--headless", "--pt", sua["nome"], str(p)], capture_output=True, timeout=120).returncode for _ in range(copie))]
    if no:
        raise Errore(f"{file_pc._elenco(no)}: su questo PC non c'e' un programma che lo stampa da solo. Aprilo con pc_apri e stampalo da li'.")
    return {"testo": f"Consegnat{'o' if len(quali) == 1 else 'i'} al suo programma, che lo manda alla stampante «{sua['nome']}»: {file_pc._elenco([p.name for p in quali])}. "
                     + (f"Attenzione: la stampante {sua['guaio']}." if sua["guaio"] else "Che sia uscito il foglio non lo posso vedere: dillo cosi'.")}
