"""Cambiare formato o misura a foto e immagini: «convertila in PNG», «le foto dell'iPhone in JPG», «rimpicciolisci queste per la mail» (24/12/2026).

Provando con un'AI vera, «converti in PNG la foto del gatto» e' finita dopo 17 domande senza PNG: uno zip, l'originale spostato, un altro gatto disegnato da zero. Con Paint o Anteprima
e' un giro di finestre per ogni foto; qui si fanno tutte in un colpo:
- quella di prima resta dov'e' e com'e': il nuovo e' un file in piu', e «annulla» lo toglie;
- dritta come si vede, coi suoi colori e la data dello scatto; dove il formato non ha il trasparente il fondo e' bianco;
- le HEIC dell'iPhone e le RAW le apre il sistema (Windows e il Mac le sanno leggere): qui non si porta dietro niente.

«Uniscili in un solo PDF» (unisci, qui in fondo) finiva in uno zip, con dentro i due PDF di prima: chi non sa farlo li carica su un sito sconosciuto, referti medici compresi.
Qui si fa sul computer, e i documenti non escono.

Gira sul PC, da file_pc (azioni «converti» e «unisci»). Il permesso lo chiede il server, prima (ai_router._esegui_file)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import file_pc, mani_file

Errore = file_pc.Errore
FORMATI = {"jpg": ("JPEG", ".jpg"), "png": ("PNG", ".png"), "webp": ("WEBP", ".webp"), "gif": ("GIF", ".gif"), "bmp": ("BMP", ".bmp"), "tiff": ("TIFF", ".tif"), "ico": ("ICO", ".ico"),
           "avif": ("AVIF", ".avif")}
_ANCHE = {"jpeg": "jpg", "jpe": "jpg", "jfif": "jpg", "tif": "tiff", "icona": "ico", "icon": "ico"}
_RAW = {".heic", ".heif", ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2", ".raw"}   # una RAW aperta come TIFF da' solo la sua miniatura
IMMAGINI = {f".{x}" for x in (*file_pc._TIPI["foto"], *FORMATI, *_ANCHE, "jp2", "tga", "psd", "ppm")} | _RAW
MASSIME, TEMPO = 1000, 240.0


# ------------------------------------------------------------------ aprire

_WINDOWS = r"""$ErrorActionPreference='Stop';Add-Type -AssemblyName PresentationCore
$f=[IO.File]::OpenRead($env:JACK_DA);$v=[Windows.Media.Imaging.BitmapDecoder]::Create($f,'PreservePixelFormat','OnLoad').Frames[0]
$e=New-Object Windows.Media.Imaging.TiffBitmapEncoder;$e.Compression='None'
$e.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($v,$null,$null,$v.ColorContexts))
$o=[IO.File]::Create($env:JACK_A);$e.Save($o);$o.Close();$f.Close()
$m=$v.Metadata;if($m){try{'giro '+$m.GetQuery('System.Photo.Orientation')}catch{};try{'scatto '+$m.GetQuery('/ifd/exif/{ushort=36867}')}catch{}};exit 0"""


def _dal_sistema(p: Path, cassetto: Path) -> tuple[Path, str]:
    """(la stessa foto in TIFF, quello che il sistema ne dice). Per quelle che qui non si leggono."""
    q = cassetto / f"{abs(hash(str(p)))}.tif"
    comandi = ([["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _WINDOWS]] if file_pc.WINDOWS else
               [["sips", "-s", "format", "tiff", str(p), "--out", str(q)]] if file_pc.SU_MAC else
               [["heif-dec", str(p), str(q.with_suffix(".png"))], ["heif-convert", str(p), str(q.with_suffix(".png"))], ["magick", str(p), str(q)], ["convert", str(p), str(q)]])
    for c in comandi:
        if not shutil.which(c[0]):
            continue
        try:
            r = subprocess.run(c, capture_output=True, text=True, errors="replace", timeout=60, env={**os.environ, "JACK_DA": str(p), "JACK_A": str(q)}, creationflags=0x08000000 if file_pc.WINDOWS else 0)
        except (OSError, subprocess.TimeoutExpired):
            continue
        for fatta in (q, q.with_suffix(".png")):
            if r.returncode == 0 and fatta.is_file() and fatta.stat().st_size > 100:
                return fatta, r.stdout or ""
    raise Errore(f"«{p.name}»: questo computer non sa aprire le foto {p.suffix[1:].upper()}."
                 + (" Su Windows serve «Estensioni per immagini HEIF», gratis nel Microsoft Store: dillo all'utente." if file_pc.WINDOWS and p.suffix.lower() in (".heic", ".heif") else ""))


def _apri(p: Path, cassetto: Path):
    """La foto, dritta come si vede sullo schermo."""
    from PIL import Image, ImageOps
    detto = ""
    try:
        if p.suffix.lower() in _RAW:
            q, detto = _dal_sistema(p, cassetto)
        else:
            q = p
        im = Image.open(q)
        im.load()
    except Errore:
        raise
    except Image.DecompressionBombError as exc:
        raise Errore(f"«{p.name}» e' troppo grande per convertirla da qui.") from exc
    except Exception as exc:  # noqa: BLE001 - rovinata, o non e' un'immagine
        raise Errore(f"«{p.name}» non si apre come immagine" + (f" ({file_pc._spiega(exc, p)})" if isinstance(exc, PermissionError) else ": e' rovinata, o dentro non c'e' una foto.")) from exc
    colori, carta, quante = im.info.get("icc_profile"), _carta(im, detto, p), int(getattr(im, "n_frames", 1) or 1)
    if m := re.search(r"giro (\d)", detto):
        im.getexif()[0x0112] = int(m[1])
    dritta = ImageOps.exif_transpose(im)
    dritta.info.update({k: v for k, v in (("icc_profile", colori), ("carta", carta), ("quante", quante if quante > 1 else 0)) if v})
    return dritta


def _scritta_dentro(p: Path):
    """La carta d'identita' di una HEIC com'e' scritta nel file: ogni sistema ne restituisce solo un pezzo, e Windows la data nella lingua del PC («03/08»: 3 agosto o 8 marzo?)."""
    from PIL import Image
    dati, e = p.read_bytes(), Image.Exif()
    inizi = [i for i in (dati.find(b"Exif\0\0MM\0*"), dati.find(b"Exif\0\0II*\0")) if i >= 0]
    try:
        e.load(dati[min(inizi):][:2_000_000])
        return e if len(e) or e.get_ifd(0x8769) else None
    except Exception:  # noqa: BLE001 - non c'e', o e' rovinata: la foto si converte lo stesso
        return None


def _carta(im, detto: str = "", p: Path | None = None):
    """Quando, dove e con che cosa e' stata scattata: senza, una foto convertita finisce fra quelle di oggi. Il verso no: la foto e' gia' dritta."""
    try:
        return _carta_vera(im, detto, p)
    except Exception:  # noqa: BLE001 - scritta male da chi ha fatto la foto: si converte lo stesso
        return None


def _carta_vera(im, detto: str, p: Path | None):
    from PIL import Image
    prima, nuova = im.getexif(), Image.Exif()
    if p is not None and p.suffix.lower() in (".heic", ".heif"):
        prima = _scritta_dentro(p) or prima
    for quale in (0x010E, 0x010F, 0x0110, 0x0132, 0x013B, 0x8298):
        if prima.get(quale):
            nuova[quale] = prima[quale]
    for parte in (0x8769, 0x8825):
        if d := {k: v for k, v in prima.get_ifd(parte).items() if k not in (0x927C, 0xA002, 0xA003, 0xA005)}:
            nuova.get_ifd(parte).update(d)
    if (m := re.search(r"scatto (\d{4}:\d\d:\d\d \d\d:\d\d:\d\d)", detto)) and not nuova.get_ifd(0x8769):
        nuova[0x0132] = m[1]
        nuova.get_ifd(0x8769)[0x9003] = m[1]
    return nuova if len(nuova) or nuova.get_ifd(0x8769) or nuova.get_ifd(0x8825) else None


# ------------------------------------------------------------------ salvare

def _animata(p: Path, formato: str, lato: int) -> tuple[list, dict]:
    """Una GIF (o un WebP) che si muove: tutte le sue immagini, coi loro tempi. ([], {}) = ferma, o troppo grande per tenerla tutta in memoria."""
    from PIL import Image, ImageSequence
    if formato not in ("gif", "webp") or p.suffix.lower() not in (".gif", ".webp", ".png"):
        return [], {}
    with Image.open(p) as im:
        piccola = min(1.0, lato / max(im.size)) if lato else 1.0
        misura = max(1, round(im.width * piccola)), max(1, round(im.height * piccola))
        if not 1 < getattr(im, "n_frames", 1) <= 2000 or misura[0] * misura[1] * 4 * im.n_frames > 400_000_000:
            return [], {}
        tutte, tempi, giri = [], [], im.info.get("loop", 1 if im.format == "GIF" else 0)
        for f in ImageSequence.Iterator(im):
            g = f.convert("RGBA")
            tutte.append(g if g.size == misura else g.resize(misura, Image.LANCZOS))
            tempi.append(int(f.info.get("duration") or 100))
    return tutte, {"save_all": True, "duration": tempi, "loop": giri, **({"disposal": 2} if formato == "gif" else {})}


def _pronta(im, formato: str):
    """Coi colori che quel formato sa tenere."""
    from PIL import Image
    if im.mode.startswith("I;16") and formato not in ("png", "tiff"):
        im = im.point(lambda v: v * (1 / 256)).convert("L")
    trasparente = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    if formato in ("jpg", "bmp"):
        if trasparente:
            im = im.convert("RGBA")
            sfondo = Image.new("RGB", im.size, "white")
            sfondo.paste(im, mask=im.getchannel("A"))
            return sfondo
        return im if im.mode in ("L", "RGB") else im.convert("RGB")
    if formato == "ico":
        im, lato = im.convert("RGBA"), max(im.size)
        quadra = Image.new("RGBA", (lato, lato), (0, 0, 0, 0))
        quadra.paste(im, ((lato - im.width) // 2, (lato - im.height) // 2))
        return quadra
    if formato in ("webp", "avif", "gif"):
        return im.convert("RGBA" if trasparente else "RGB")
    return im if im.mode in ("1", "L", "LA", "P", "RGB", "RGBA", "I;16") else im.convert("RGBA" if trasparente else "RGB")


def _salva(im, formato: str, q: Path, lato: int, p: Path | None = None) -> tuple[Path, str]:
    """Scrive il file nuovo, lo riapre per controllarlo: (dove e' finito davvero, com'e' venuto). Il posto prenotato puo' averlo preso un altro intanto, e quel file non e' nostro."""
    from PIL import Image
    quante = im.info.get("quante") or 1
    colori, carta = im.info.get("icc_profile") if im.mode in ("RGB", "RGBA", "P", "L", "LA") else None, im.info.get("carta")
    if lato and max(im.size) > lato:
        if im.mode in ("P", "1", "PA"):
            im = im.convert("RGBA" if "transparency" in im.info or im.mode == "PA" else "RGB")
        im.thumbnail((lato, lato), Image.LANCZOS)
    im, tipo = _pronta(im, formato), FORMATI[formato][0]
    come = {"jpg": {"quality": 88 if lato else 94, "subsampling": 0}, "png": {"compress_level": 4}, "webp": {"quality": 90}, "avif": {"quality": 80}, "tiff": {"compression": "tiff_lzw"}}.get(formato, {})
    if colori and formato in ("jpg", "png", "webp", "avif", "tiff"):
        come["icc_profile"] = colori
    if carta is not None and formato in ("jpg", "png", "webp", "avif", "tiff"):
        come["exif"] = carta
    provvisorio, solo = mani_file.provvisorio(q), f", solo la prima delle sue {quante} immagini" if quante > 1 else ""
    if quante > 1 and p is not None and (mosse := _animata(p, formato, lato))[0]:
        im, solo = mosse[0][0], ""
        come = {**({"quality": 90} if formato == "webp" else {}), **mosse[1], "append_images": mosse[0][1:]}
    try:
        try:
            im.save(provvisorio, tipo, **come)
        except (OSError, MemoryError):
            raise
        except Exception:  # noqa: BLE001 - la data o il luogo dello scatto scritti male (un numero negativo, una parola al posto di un numero): senza, la foto si salva
            if "exif" not in come:
                raise
            im.save(provvisorio, tipo, **{k: v for k, v in come.items() if k != "exif"})
            solo += ", senza la data e il luogo dello scatto (erano scritti male)"
        with Image.open(provvisorio) as v:
            if v.format != tipo or formato != "ico" and v.size != im.size:
                raise Errore(f"«{q.name}» e' venuta male: non l'ho tenuta.")
            v.load()
            larga, alta = v.size
        q = mani_file.sposta(provvisorio, q)[0]
    finally:
        provvisorio.unlink(missing_ok=True)
    return q, f"{larga}x{alta}, {file_pc._peso(q.stat().st_size)}{solo}"


# ------------------------------------------------------------------ che cosa, in che formato, dove

def _dove(a: dict) -> tuple[str, str]:
    """(la cartella, il nome nuovo se l'ha detto) da «in»: «Desktop», «Desktop/gatto.png», «gatto.png»."""
    detto = str(a.get("in") or "").strip().strip("\"'«»")
    pezzi = re.split(r"[\\/](?=[^\\/]*$)", detto)
    if "." in pezzi[-1] and "." + pezzi[-1].rsplit(".", 1)[-1].lower() in IMMAGINI and not (file_pc._percorso(detto) or Path(detto)).is_dir():
        return (pezzi[0] if len(pezzi) > 1 else ""), pezzi[-1]
    return detto, ""


def _formato(a: dict, nome: str) -> str:
    detto = str(a.get("formato") or "").lower().strip(" .*«»")
    for t in (nome, *file_pc._elenco_di(a.get("nomi"))):   # «gatto.png» come nome nuovo dice anche il formato
        detto = detto or (t.rsplit(".", 1)[-1].lower() if "." in t else "")
    detto = _ANCHE.get(detto, detto)
    if detto and detto not in FORMATI and detto != "pdf":
        raise Errore(f"In «{detto}» da qui non si converte. Ci sono: {', '.join(FORMATI)}, pdf.")
    return detto


def per_lo_zip(p: Path, nome: str, lato: int, formato: str, cassetto: Path, n: int = 0) -> tuple[Path, str, str]:
    """(la foto da mettere nello zip, il suo nome li' dentro, com'e' venuta). Piu' piccola se passa «lato», in un altro formato se lo dicono «formato» o il nome nuovo. Se cosi' com'e' va gia' bene e' proprio
    la sua, byte per byte, e com'e' venuta e' "" (1/1/2027: il regolamento di un concorso, «il lato piu' lungo non deve superare i 1920 pixel»)."""
    from PIL import Image
    gia, nuovo = _ANCHE.get(p.suffix[1:].lower(), p.suffix[1:].lower()), nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    vuole = next((f for f in (_ANCHE.get(formato, formato), _ANCHE.get(nuovo, nuovo)) if f in FORMATI), gia)
    if p.suffix.lower() not in IMMAGINI or vuole == gia and not lato:
        return p, nome, ""
    if vuole == gia:
        try:
            with Image.open(p) as im:
                if max(im.size) <= lato or gia not in FORMATI:
                    return p, nome, ""
        except Exception as exc:  # noqa: BLE001 - rovinata, o non e' un'immagine
            raise Errore(f"«{p.name}» non si apre come immagine: non so se e' della misura giusta.") from exc
    q, venuta = _salva(_apri(p, cassetto), vuole, cassetto / f"{n}{FORMATI[vuole][1]}", lato, p)
    return q, nome if _ANCHE.get(nuovo, nuovo) == vuole else Path(nome).stem + FORMATI[vuole][1] if nuovo == p.suffix[1:].lower() else nome + FORMATI[vuole][1], venuta


def converti(a: dict) -> dict:
    """«file» e «cartella» come per gli altri; «formato», «in» (se manca: accanto a quella di prima), «lato» (il piu' lungo, in pixel) per rimpicciolire."""
    quali = file_pc._quali(a, massimo=MASSIME)
    precise = {p for p in quali if any(p.name.lower() == re.split(r"[\\/]", t)[-1].lower() for t in file_pc._elenco_di(a.get("file")))}
    from . import pagine_pdf
    tipi = {p.suffix.lower() for p in quali if p.is_file()}
    if tipi and tipi <= {".pdf"} and not any(p.is_dir() for p in quali):   # un PDF: le sue pagine in foto, o lo stesso piu' leggero
        formato = _formato(a, re.split(r"[\\/]", str(a.get("in") or ""))[-1] if "." in str(a.get("in") or "") else "")
        return pagine_pdf.alleggerisci(quali, a) if formato in ("", "pdf") else pagine_pdf.in_immagini(quali, formato, a)
    if tipi and tipi <= set(pagine_pdf.DOCUMENTI) and not any(p.is_dir() for p in quali) and (a.get("file") or _formato(a, "") == "pdf"):
        if _formato(a, "") not in ("", "pdf"):
            raise Errore(f"{file_pc._elenco([p.name for p in quali], 5)}: non e' una foto ne' un'immagine. Un documento da qui si mette in PDF («formato» = «pdf»); poi dal PDF si fanno le immagini.")
        return pagine_pdf.in_pdf(quali, a)
    quali = [q for p in quali for q in (sorted(x for x in p.iterdir() if x.suffix.lower() in IMMAGINI and x.is_file()) if p.is_dir() else [p] if p.suffix.lower() in IMMAGINI or p in precise else [])]
    if altri := [p.name for p in quali if p.suffix.lower() not in IMMAGINI]:
        raise Errore(f"{file_pc._elenco(altri, 5)}: non e' una foto ne' un'immagine. Le foto, i PDF e i documenti si convertono in chiamate separate; un file di un altro tipo lo converte il suo programma («File», «Salva con nome»).")
    if not quali:
        raise Errore("Li' non ci sono foto ne' immagini.")
    dove, nome = _dove(a)
    formato, detti = _formato(a, nome), file_pc._elenco_di(a.get("nomi"))
    lato = int(a["lato"]) if str(a.get("lato") or "").strip().isdigit() else 0
    lato = max(16, min(20_000, lato)) if lato else 0
    versi = _versi(a, len(quali))
    if formato == "pdf":   # quello lo fa gia' la stampa, su fogli A4
        from . import stampa
        return stampa.stampa({**a, "stampante": "pdf", "in": str(a.get("in") or quali[0].parent)})
    if not formato and not lato and versi is None:
        raise Errore(f"Di' in che «formato»: {', '.join(FORMATI)}, pdf.")
    if len(detti) == 1 and (len(quali) > 1 or "{n}" in detti[0]):   # «Sardegna {n}»: uno per tutti, numerati
        modello = detti[0] if "{n}" in detti[0] else detti[0] + " {n}"
        detti = [modello.replace("{n}", str(i)) for i in range(1, len(quali) + 1)]
    nomi = [nome] if nome else detti
    if nomi and len(nomi) != len(quali):
        raise Errore(f"I nomi nuovi sono {len(nomi)} e le foto {len(quali)}.")
    cartella = file_pc.cartella(dove, creare=True) if dove else None
    giri, gia, presi, girate = [], [], set(), {}
    for i, p in enumerate(quali):
        suo = _ANCHE.get(p.suffix[1:].lower(), p.suffix[1:].lower())
        verso = formato or (suo if suo in FORMATI else "jpg")
        if giro := versi is not None and (versi[i] or _storta_solo_per_alcuni(p)):   # «si vede di lato»: o va girata davvero, o c'e' scritto dentro come tenerla e il suo programma non lo legge (2/1/2027)
            girate[p] = versi[i]
        if verso == suo and not lato and not giro:
            gia.append(p.name)
            continue
        base = re.sub(r"(?i)\.(?:" + "|".join(x[1:] for x in sorted(IMMAGINI)) + r")$", "", nomi[i]) if nomi else p.stem
        if verso == suo and not nomi and cartella in (None, p.parent):
            base += " dritta" if giro else f" {lato}px"   # accanto a quella grande: dal nome si capisce qual e'
        q = file_pc._libero((cartella or p.parent) / (file_pc._nome_buono(base) + FORMATI[verso][1]), presi)
        presi.add(q)
        giri.append((p, verso, q))
    gia_detto = f"{file_pc._elenco(gia, 5)}: {'e' if len(gia) == 1 else 'sono'} gia' {'dritt' + ('a' if len(gia) == 1 else 'e') if versi is not None else 'in ' + formato.upper()}." if gia else ""
    if not giri:
        return {"testo": gia_detto + (" Niente da girare." if versi is not None else " Niente da convertire."), "quanti": 0, "file": gia, "in": file_pc.bella(quali[0].parent), "no": 0}
    li = giri[0][2].parent
    if a.get("prova"):
        return file_pc._anteprima("Raddrizzare" if girate else f"Convertire in {formato.upper()}" if formato else "Rimpicciolire", [p for p, _v, _q in giri], li, not li.is_dir())
    return _tutte(giri, lato, li, formato, gia_detto, girate)


def _versi(a: dict, quante: int) -> list[int] | None:
    """Di quanto girare ogni foto, in senso orario: «gira» e' uno per tutte, o uno per ognuna nello stesso ordine. None = non l'ha chiesto."""
    from . import pagine_pdf
    if a.get("gira") in (None, "", []):
        return None
    detti = a["gira"] if isinstance(a["gira"], list) else re.split(r"[;,]\s*", str(a["gira"]))
    versi = [pagine_pdf._giro(x) for x in detti]
    if len(versi) not in (1, quante):
        raise Errore(f"I versi in «gira» sono {len(versi)} e le foto {quante}.")
    return versi * quante if len(versi) == 1 else versi


def _storta_solo_per_alcuni(p: Path) -> bool:
    """I punti sono messi di lato, e c'e' scritto dentro di girarla per farla vedere: chi non lo legge la vede storta."""
    from PIL import Image
    try:
        with Image.open(p) as im:
            return im.getexif().get(0x0112, 1) not in (0, 1)
    except Exception:  # noqa: BLE001 - non si apre: lo dira' chi la converte
        return False


def _girata(im, gradi: int):
    from PIL import Image
    come = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}.get(gradi)
    if come is None:
        return im
    nuova = im.transpose(come)
    nuova.info.update(im.info)
    return nuova


def _tutte(giri: list[tuple[Path, str, Path]], lato: int, li: Path, formato: str, gia_detto: str, girate: dict[Path, int] | None = None) -> dict:
    nuove, fine, fatte, no = file_pc._crea(li), time.monotonic() + TEMPO, [], []

    def una(giro):
        p, verso, q = giro
        if time.monotonic() > fine:
            return "tempo"
        try:
            im = _apri(p, Path(cassetto))
            if p in (girate or {}):
                return _salva(_girata(im, girate[p]), verso, q, lato)
            if lato and max(im.size) <= lato and verso == _ANCHE.get(p.suffix[1:].lower(), p.suffix[1:].lower()):   # gia' piu' piccola di cosi': rifarla la peggiora soltanto
                q = mani_file.copia(p, q)[0]
                return q, f"{im.width}x{im.height}, {file_pc._peso(q.stat().st_size)}, era gia' cosi'"
            return _salva(im, verso, q, lato, p)
        except Errore as exc:
            return exc
        except Exception as exc:  # noqa: BLE001 - una foto fatta male non ferma le altre, e quelle gia' fatte vanno segnate per «annulla»
            return Errore(file_pc._spiega(exc, q) if isinstance(exc, OSError) else f"«{p.name}»: non ci riesco ({type(exc).__name__}).")
    with tempfile.TemporaryDirectory(prefix="jack-converti-", ignore_cleanup_errors=True) as cassetto, ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as insieme:   # il PC resta svelto
        esiti = list(insieme.map(una, giri))
    for (p, _v, _q), e in zip(giri, esiti, strict=True):
        if isinstance(e, tuple) and e[0].is_file():
            fatte.append((p, *e))
        elif isinstance(e, Errore):
            no.append(str(e))
    if not fatte:
        file_pc._togli_vuote(nuove)
        raise Errore("Non convertit" + ("a. " if len(giri) == 1 else "e. ") + " ".join(no[:5]))
    file_pc._segna({"che": "copia", "coppie": [("", str(q)) for _p, q, _e in fatte], "nuove": [str(x) for x in nuove], "detto": f"{len(fatte)} foto {'raddrizzate' if girate else 'convertite'} in {file_pc.bella(li)}"})
    resta = [p.name for (p, _v, _q), e in zip(giri, esiti, strict=True) if e == "tempo"]
    grandi, piccole = sum(p.stat().st_size for p, _q, _e in fatte), sum(q.stat().st_size for _p, q, _e in fatte)
    detto = (f"«{fatte[0][1].name}» ({fatte[0][2]})" if len(fatte) == 1 else f"{file_pc._elenco([q.name for _p, q, _e in fatte])}. In tutto {file_pc._peso(piccole)}, prima {file_pc._peso(grandi)}")
    testo = (f"{'Raddrizzate' if girate else 'Convertite in ' + formato.upper() if formato else 'Rimpicciolite'}, in {file_pc.bella(li)}: {len(fatte)}, controllato che ci siano e si aprano. {detto}. Gli originali sono ancora al loro posto, "
             "com'erano. Per togliere quelle nuove: azione «annulla».")
    if len(fatte) > 1 and (uguali := [q.name for _p, q, e in fatte if "era gia' cosi'" in e]):
        testo += f" {file_pc._elenco(uguali, 8)}: {'era' if len(uguali) == 1 else 'erano'} gia' entro {lato} pixel, {'e' if len(uguali) == 1 else 'sono'} una copia uguale."
    if len(fatte) > 1 and (senza := [q.name for _p, q, e in fatte if "scritti male" in e]):
        testo += f" {file_pc._elenco(senza, 8)}: la data e il luogo dello scatto erano scritti male, e nella foto nuova non ci sono."
    if len(fatte) > 1 and (prime := [q.name for _p, q, e in fatte if "solo la prima" in e]):
        testo += f" Di {file_pc._elenco(prime, 8)} c'e' solo la prima immagine: gli originali ne avevano piu' d'una (animati, o con piu' pagine). Dillo all'utente."
    if no:
        testo += f" NON riuscite {len(no)}: " + " ".join(no[:8])
    if resta:
        testo += f" NON ANCORA FATTE {len(resta)}, il tempo e' finito: ripeti la chiamata con {file_pc._elenco(resta, 30)}."
    return {"testo": testo + (" " + gia_detto if gia_detto else ""), "quanti": len(fatte), "in": file_pc.bella(li), "file": [q.name for _p, q, _e in fatte], "no": len(no) + len(resta)}


# ------------------------------------------------------------------ piu' PDF in uno

PESO_PDF = 400 * 1024 * 1024   # tutti insieme: di piu' riempirebbe la memoria del computer


def _pagine(p: Path, cassetto: Path):
    """Il PDF da leggere: lui, o la foto messa su una pagina."""
    from pypdf import PdfReader
    if p.suffix.lower() != ".pdf":
        im = _pronta(_apri(p, cassetto), "jpg")
        im.thumbnail((3508, 3508))
        q = cassetto / f"{abs(hash(str(p)))}.pdf"
        larga, alta = (8.27, 11.69) if im.height >= im.width else (11.69, 8.27)   # al massimo un A4, per il verso della foto
        im.save(q, "PDF", resolution=max(im.width / larga, im.height / alta), quality=92)
        p = q
    letto = PdfReader(p)
    if letto.is_encrypted and not letto.decrypt(""):
        raise Errore(f"«{p.name}» e' protetto da una password: va aperto e salvato senza, dal suo programma. La password non chiederla.")
    return letto


def unisci(a: dict) -> dict:
    """Piu' PDF (e foto) in un PDF solo, nell'ordine in cui sono detti. Le pagine restano com'erano: il testo si cerca e si copia ancora."""
    quali = [q for p in file_pc._quali(a, massimo=MASSIME, ripetuti=not any(c in str(a.get("file")) for c in "*?")) for q in (sorted((x for x in p.iterdir() if x.suffix.lower() == ".pdf"), key=lambda x: x.name.lower()) if p.is_dir() else [p])]
    if altri := [p.name for p in quali if p.suffix.lower() != ".pdf" and p.suffix.lower() not in IMMAGINI]:
        raise Errore(f"{file_pc._elenco(altri, 5)}: non e' un PDF ne' una foto. Prima va salvato in PDF dal suo programma («File», «Esporta» o «Salva con nome»), poi si unisce.")
    if len(quali) < 2:
        raise Errore("Per unire ci vogliono almeno due file: dilli in «file», nell'ordine giusto.")
    if (peso := sum(p.stat().st_size for p in quali)) > PESO_PDF:
        raise Errore(f"Sono {file_pc._peso(peso)}: troppi da unire in una volta sola.")
    detto, nomi = str(a.get("in") or "").strip().strip("\"'«»"), file_pc._elenco_di(a.get("nomi"))
    pezzi = re.split(r"[\\/](?=[^\\/]*$)", detto)
    if pezzi[-1].lower().endswith(".pdf"):
        dove, nome = (pezzi[0] if len(pezzi) > 1 else ""), pezzi[-1]
    else:
        dove, nome = detto, nomi[0] if nomi else f"{quali[0].stem} e altri {len(quali) - 1}" if len(quali) > 2 else f"{quali[0].stem} e {quali[1].stem}"
    li = file_pc.cartella(dove, creare=True) if dove else quali[0].parent
    q = file_pc._libero(li / (file_pc._nome_buono(re.sub(r"(?i)\.pdf$", "", nome)) + ".pdf"))
    if a.get("prova"):
        return file_pc._anteprima(f"Unire in «{q.name}»", quali, li, not li.is_dir())
    from pypdf import PdfReader, PdfWriter
    nuove, provvisorio, dentro = file_pc._crea(li), mani_file.provvisorio(q), []
    try:
        with tempfile.TemporaryDirectory(prefix="jack-unisci-", ignore_cleanup_errors=True) as cassetto:
            insieme = PdfWriter()
            for p in quali:
                try:
                    letto = _pagine(p, Path(cassetto))
                    quante = len(letto.pages)
                    insieme.append(letto)
                except (Errore, MemoryError):
                    raise
                except Exception as exc:  # noqa: BLE001 - un PDF rovinato: si dice quale
                    raise Errore(f"«{p.name}» non si lascia leggere ({type(exc).__name__}): forse e' rovinato. Non ho unito niente.") from exc
                dentro.append((p.name, quante))
            insieme.write(provvisorio)
        venute, volute = len(PdfReader(provvisorio).pages), sum(n for _p, n in dentro)
        if venute != volute:
            raise Errore(f"E' venuto con {venute} pagine invece di {volute}: non l'ho tenuto.")
        q = mani_file.sposta(provvisorio, q)[0]
    except OSError as exc:
        raise Errore("Non unito: " + file_pc._spiega(exc, q)) from exc
    except MemoryError as exc:
        raise Errore("Sono troppo grandi per la memoria di questo computer: uniscine meno per volta.") from exc
    finally:
        provvisorio.unlink(missing_ok=True)
        if not q.is_file():
            file_pc._togli_vuote(nuove)
    file_pc._segna({"che": "copia", "coppie": [("", str(q))], "nuove": [str(x) for x in nuove], "detto": f"creato {file_pc.bella(q)}"})
    conta = lambda n: "1 pagina" if n == 1 else f"{n} pagine"  # noqa: E731
    return {"testo": f"FATTO, controllato sul disco: {file_pc.bella(q)}, {conta(volute)}, {file_pc._peso(q.stat().st_size)}. Dentro, in quest'ordine: " + ", ".join(f"{p} ({conta(n)})" for p, n in dentro[:30])
            + (f" e altri {len(dentro) - 30}" if len(dentro) > 30 else "") + ". Gli originali sono ancora al loro posto.", "quanti": 1, "pdf": True, "file": [q.name], "in": file_pc.bella(q.parent), "no": 0}
