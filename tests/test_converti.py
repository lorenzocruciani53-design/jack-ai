"""«Converti in PNG la foto del gatto», «rimpicciolisci queste per la mail» (24/12/2026): foto fatte qui al momento, in una casa finta."""
import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from PIL import Image  # noqa: E402

from app import converti as C, file_pc as F, lavoro_pc, non_chiesto as N  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


BASE = pathlib.Path(tempfile.mkdtemp(prefix="foto_finte_")).resolve()
MARIO = BASE / "Mario"
CASA = {"desktop": MARIO / "Desktop", "download": MARIO / "Downloads", "documenti": MARIO / "Documents", "immagini": MARIO / "Pictures"}
for d in CASA.values():
    d.mkdir(parents=True)
F.cartelle = lambda: CASA
buttati = []
F._nel_cestino = lambda p: (buttati.append(p.name), p.rename(BASE / f"buttato_{len(buttati)}"))[0]
from app import pc_strumenti  # noqa: E402
F.Path.home = pc_strumenti.Path.home = staticmethod(lambda: MARIO)
from app import cestino  # noqa: E402
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []   # il Cestino vero di questo computer non si legge
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: BASE not in p.parents and p != BASE and vere(p)
S, D, IMM = CASA["desktop"], CASA["download"], CASA["immagini"]


def fai(**a):
    return F.esegui({"azione": "converti", **a})


def foto(p, misura=(320, 200), modo="RGB", **come):
    """In alto a sinistra rossa, il resto verde: si vede se e' stata girata."""
    im = Image.new(modo, misura, (0, 160, 60) if modo == "RGB" else 0)
    if modo == "RGB":
        im.paste((220, 20, 20), (0, 0, misura[0] // 4, misura[1] // 4))
    im.save(p, **come)
    return p


def aperta(p):
    with Image.open(p) as im:
        im.load()
        return im.copy(), im.format, im.info, im.getexif()


# ---- una foto, come nella richiesta che l'ha fatto nascere
gatto = foto(D / "gatto.jpg")
prima = gatto.read_bytes()
r = fai(file=["gatto.jpg"], cartella="Download", formato="png", **{"in": "Desktop"})
assert r["ok"], r
im, tipo, _i, _e = aperta(S / "gatto.png")
ver(r["ok"] and r["quanti"] == 1 and tipo == "PNG" and im.size == (320, 200) and gatto.read_bytes() == prima, "in PNG sul desktop, e l'originale e' identico al suo posto", r)
ver("Desktop" in r["testo"] and "320x200" in r["testo"] and "Gli originali sono ancora" in r["testo"], "e lo dice", r["testo"])
r = F.esegui({"azione": "annulla"})
ver(r["ok"] and not (S / "gatto.png").exists() and gatto.exists() and buttati == ["gatto.png"], "annulla toglie solo quella nuova", (r, buttati))
for come in ({"formato": "PNG", "in": "Desktop"}, {"formato": ".png", "in": "Desktop/gatto.png"}, {"in": "Desktop/gatto.png"}, {"nomi": ["gatto.png"], "in": "Desktop"}, {"formato": "png", "in": "Desktop", "nomi": ["gatto"]}):
    r = fai(file=["Download/gatto.jpg"], **come)
    ver(r["ok"] and (S / "gatto.png").exists(), f"detto cosi': {json.dumps(come)}", r)
    (S / "gatto.png").unlink(missing_ok=True)
r = fai(file=["Download/gatto.jpg"], formato="png", **{"in": "Desktop/micio.png"})
ver(r["ok"] and (S / "micio.png").exists(), "col nome che ha detto", r)
r = fai(file=["Download/gatto.jpg"], formato="png")
ver(r["ok"] and (D / "gatto.png").exists(), "senza dire dove: accanto a quella di prima", r)
r = fai(file=["Download/gatto.jpg"], formato="png")
ver(r["ok"] and (D / "gatto (2).png").exists() and "gatto (2).png" in r["testo"], "il nome c'era gia': non si sovrascrive", r)
r = fai(file=["Download/gatto.jpg"], formato="jpeg")
ver(r["ok"] and r["quanti"] == 0 and "gia' in JPG" in r["testo"], "e' gia' in JPG: non si fa niente", r)
r = fai(file=["Download/gatto.jpg"], formato="webp", prova=True)
ver(r["ok"] and r["prova"] and "gatto.jpg" in r["testo"] and not (D / "gatto.webp").exists(), "la prova non scrive", r)

# ---- dritta, coi suoi colori, la sua data; e il trasparente
carta = Image.Exif()
carta[0x0112], carta[0x0110] = 6, "Telefono 12"
carta.get_ifd(0x8769)[0x9003] = "2025:08:14 18:30:00"
carta.get_ifd(0x8825)[1] = "N"
foto(IMM / "mare.jpg", (400, 300), exif=carta, quality=95, icc_profile=b"profilo finto" * 20)
r = fai(file=["Immagini/mare.jpg"], formato="png")
im, _t, info, e = aperta(IMM / "mare.png")
ver(im.size == (300, 400) and im.getpixel((290, 10))[0] > 180 and im.getpixel((10, 10))[1] > 120, "una foto del telefono: dritta, come si vede", (im.size, im.getpixel((290, 10)), im.getpixel((10, 10))))
ver(e.get(0x0112, 1) == 1 and e.get(0x0110) == "Telefono 12" and e.get_ifd(0x8769).get(0x9003) == "2025:08:14 18:30:00" and e.get_ifd(0x8825).get(1) == "N", "con la data dello scatto, e senza girarla due volte", (dict(e), dict(e.get_ifd(0x8769))))
ver(info.get("icc_profile", b"").startswith(b"profilo finto"), "coi suoi colori")
r = fai(file=["Immagini/mare.jpg"], formato="webp")
ver(aperta(IMM / "mare.webp")[3].get_ifd(0x8769).get(0x9003) == "2025:08:14 18:30:00", "la data anche in WebP")
logo = Image.new("RGBA", (120, 80), (0, 0, 0, 0))
logo.paste((10, 20, 200, 255), (40, 20, 80, 60))
logo.save(IMM / "logo.png")
r = fai(file=["Immagini/logo.png"], formato="jpg")
im, tipo, _i, _e = aperta(IMM / "logo.jpg")
ver(tipo == "JPEG" and min(im.getpixel((2, 2))) > 245 and im.getpixel((60, 40))[2] > 150, "il trasparente in JPG diventa bianco, non nero", (im.getpixel((2, 2)), im.getpixel((60, 40))))
for formato in ("webp", "gif", "tiff", "avif"):
    r = fai(file=["Immagini/logo.png"], formato=formato)
    im = aperta(IMM / ("logo" + C.FORMATI[formato][1]))[0].convert("RGBA") if r["ok"] else None
    ver(r["ok"] and im.getpixel((2, 2))[3] < 20 and im.getpixel((60, 40))[3] > 230, f"in {formato} resta trasparente", (r, im and im.getpixel((2, 2))))
r = fai(file=["Immagini/logo.png"], formato="ico")
im, tipo, _i, _e = aperta(IMM / "logo.ico")
ver(r["ok"] and tipo == "ICO" and im.width == im.height, "un'icona, quadrata senza schiacciarla", (r, im.size))
r = fai(file=["Immagini/logo.png"], formato="bmp")
ver(r["ok"] and aperta(IMM / "logo.bmp")[1] == "BMP", "e in BMP", r)

# ---- i modi strani in cui una foto puo' essere salvata
Image.new("CMYK", (60, 40), (0, 255, 255, 0)).save(IMM / "stampa.jpg")
Image.new("P", (60, 40), 3).save(IMM / "tavolozza.gif")
Image.new("1", (60, 40), 1).save(IMM / "fax.tif")
grigia = Image.new("I;16", (60, 40))
grigia.putdata([40000] * 2400)
grigia.save(IMM / "scanner.tif")
for nome in ("stampa.jpg", "tavolozza.gif", "fax.tif", "scanner.tif"):
    for formato in ("png", "jpg", "webp"):
        if nome.endswith(formato):
            continue
        r = fai(file=[f"Immagini/{nome}"], formato=formato, **{"in": "Desktop/strane"})
        ver(r["ok"], f"{nome} in {formato}", r)
r = fai(file=["Immagini/scanner.tif"], formato="png", lato=30, **{"in": "Desktop/piccole"})
ver(r["ok"] and aperta(S / "piccole" / "scanner.png")[0].size == (30, 20), "16 bit di grigio, rimpicciolita", r)
im = aperta(S / "strane" / "scanner.jpg")[0].convert("L")
ver(120 < im.getpixel((5, 5)) < 190, "16 bit di grigio: non diventa tutta bianca", im.getpixel((5, 5)))

# ---- quelle che si muovono, e le scansioni con piu' pagine
passi = [Image.new("RGB", (400, 200), c) for c in ("red", "green", "blue")]
passi[0].save(IMM / "balla.gif", save_all=True, append_images=passi[1:], duration=[100, 200, 300], loop=0)
passi[0].save(IMM / "scansione.tif", save_all=True, append_images=passi[1:])
r = fai(file=["Immagini/balla.gif"], formato="webp")
with Image.open(IMM / "balla.webp") as im:
    ver(r["ok"] and im.n_frames == 3 and "solo la prima" not in r["testo"], "una GIF che si muove in WebP si muove ancora", (r, getattr(im, "n_frames", 1)))
r = fai(file=["Immagini/balla.gif"], lato=200)
with Image.open(IMM / "balla 200px.gif") as im:
    im.load()
    ver(r["ok"] and im.size == (200, 100) and im.n_frames == 3 and im.info.get("duration") == 100, "e rimpicciolita anche", (r, im.size, getattr(im, "n_frames", 1), im.info))
r = fai(file=["Immagini/balla.gif"], formato="png")
ver(r["ok"] and "solo la prima delle sue 3 immagini" in r["testo"], "in PNG sta ferma: lo dice", r)
r = fai(file=["Immagini/balla.gif", "Immagini/scansione.tif", "Immagini/mare.jpg"], formato="png", **{"in": "Desktop/ferme"})
ver(r["ok"] and "Di «balla.png», «scansione.png» c'e' solo la prima" in r["testo"], "anche in mezzo ad altre: dice quali", r)

# ---- piu' piccola
foto(IMM / "grande.jpg", (4000, 3000), quality=95)
r = fai(file=["Immagini/grande.jpg"], lato=1600)
ver(r["ok"] and aperta(IMM / "grande 1600px.jpg")[0].size == (1600, 1200) and "Rimpicciolit" in r["testo"], "rimpicciolita accanto a quella grande: dal nome si capisce qual e'", r)
r = fai(file=["Immagini/grande.jpg"], lato="1600", **{"in": "Desktop/Da mandare"})
ver(r["ok"] and aperta(S / "Da mandare" / "grande.jpg")[0].size == (1600, 1200), "in un'altra cartella tiene il suo nome", r)
r = fai(file=["Immagini/logo.png"], lato=1600, **{"in": "Desktop"})
ver(r["ok"] and aperta(S / "logo.png")[0].size == (120, 80), "una gia' piccola non si ingrandisce", r)

# ---- tante insieme
VIAGGIO = IMM / "Viaggio"
VIAGGIO.mkdir()
for n in range(12):
    foto(VIAGGIO / f"IMG_{n}.jpg", (1600, 1200))
(VIAGGIO / "appunti.txt").write_text("ciao", encoding="utf-8")
(VIAGGIO / "rotta.jpg").write_bytes(b"non sono una foto")
t = time.perf_counter()
r = fai(cartella="Immagini/Viaggio", formato="png", **{"in": "Desktop/Viaggio PNG"})
ver(r["ok"] and r["quanti"] == 12 and r["no"] == 1 and "rotta.jpg" in r["testo"] and len(list((S / "Viaggio PNG").iterdir())) == 12, "una cartella intera: le foto si', gli appunti no, quella rotta la dice", r)
print(f"     dodici foto in {time.perf_counter() - t:.1f} s:", r["testo"][:330])
r = fai(file=["Immagini/Viaggio"], formato="webp", nomi=["Sardegna {n}"], **{"in": "Desktop/Web"})
ver(r["ok"] and (S / "Web" / "Sardegna 12.webp").exists() or r.get("quanti") == 12, "la cartella detta come file, coi nomi numerati", r)
r = F.esegui({"azione": "annulla"})
ver(r["ok"] and not (S / "Web").exists(), "annulla toglie anche la cartella nuova", r)
r = fai(file=["*.jpg"], cartella="Immagini/Viaggio", formato="pdf", **{"in": "Desktop"})
ver(not r["ok"] and "rotta.jpg" in r["errore"], "in PDF una foto rotta si dice prima", r)
(VIAGGIO / "rotta.jpg").unlink()
r = fai(file=["*.jpg"], cartella="Immagini/Viaggio", formato="pdf", nomi=["viaggio"], **{"in": "Desktop"})
ver(r["ok"] and (S / "viaggio.pdf").read_bytes()[:5] == b"%PDF-", "tutte in un PDF", r)

# ---- quello che non si puo'
(CASA["documenti"] / "contratto.docx").write_bytes(b"PK")
for che, a, detto in (("un documento", {"file": ["Documenti/contratto.docx"], "formato": "png"}, "non e' una foto"), ("un formato inventato", {"file": ["Download/gatto.jpg"], "formato": "mp3"}, "non si converte"),
                      ("senza formato", {"file": ["Download/gatto.jpg"]}, "formato"), ("una che non c'e'", {"file": ["Download/cane.jpg"], "formato": "png"}, "non c'e'"),
                      ("una cartella senza foto", {"cartella": "Documenti", "formato": "png"}, "non ci sono foto")):
    r = fai(**a)
    ver(not r["ok"] and detto in r["errore"], f"{che}: lo dice, e non fa niente", r)
if not F.SU_MAC:
    (D / "iphone.heic").write_bytes(b"\0\0\0\x18ftypheic finta")
    r = fai(file=["Download/iphone.heic"], formato="jpg")
    ver(not r["ok"] and "iphone.heic" in r["errore"] and not (D / "iphone.jpg").exists(), "una HEIC rovinata: lo dice", r)
# una HEIC vera la apre il sistema (provato su Mac e su Windows con foto fatte da un Mac): qui si finge solo quel pezzo
carta = Image.Exif()
carta[0x0112], carta[0x0110] = 6, "iPhone di prova"
carta.get_ifd(0x8769)[0x9003] = "2025:08:03 18:30:00"
carta.get_ifd(0x8825)[1], carta.get_ifd(0x8825)[2] = "N", (41.0, 54.0, 10.0)
(D / "spiaggia.heic").write_bytes(b"\0\0\0\x18ftypheic" + b"x" * 300 + carta.tobytes() + b"y" * 300)
foto(BASE / "decodificata.png", (300, 400))
vero = C._dal_sistema
C._dal_sistema = lambda p, cassetto: (BASE / "decodificata.png", "giro 1")
r = fai(file=["Download/spiaggia.heic"], formato="jpg")
C._dal_sistema = vero
im, _t, _i, e = aperta(D / "spiaggia.jpg")
ver(im.size == (300, 400) and e.get(0x0112, 1) == 1, "una HEIC: il sistema l'ha gia' girata, non si gira un'altra volta", (im.size, dict(e)))
ver(e.get_ifd(0x8769).get(0x9003) == "2025:08:03 18:30:00" and e.get_ifd(0x8825).get(1) == "N" and e.get(0x0110) == "iPhone di prova", "con giorno e mese giusti, il posto e il telefono", (dict(e), dict(e.get_ifd(0x8769)), dict(e.get_ifd(0x8825))))
ver(not [p for p in BASE.rglob("*.jack")], "niente file lasciati a meta'")

# ---- dalla parte del server: chi vuole un PNG non vuole uno zip, ne' l'originale spostato
CHIESTO = "Converti in PNG la foto del gatto che sta nei Download e metti il risultato sul desktop."
for detto, atteso in ((CHIESTO, "png"), ("Trasforma le foto HEIC della vacanza in jpeg", "jpg"), ("Convert these photos from heic to jpg", "jpg"), ("Wandle das Bild in PNG um", "png"), ("Salva come webp le immagini del sito", "webp"),
                      ("Metti le foto jpg in una cartella", ""), ("Converti 30 euro in dollari", ""), ("Converti il contratto in PDF", ""), ("Trova il png del logo", "")):
    ver(N.in_che_formato(detto) == atteso, f"«{detto}»: {atteso or 'niente'}", N.in_che_formato(detto))
no = N.da_convertire({}, "sposta", {"file": ["gatto.jpg"], "cartella": "Download", "in": "Desktop"}, CHIESTO)
ver('"azione": "converti"' in no and '"formato": "png"' in no and '"in": "Desktop"' in no, "spostare l'originale no: la chiamata giusta e' gia' pronta", no)
ver(not N.da_convertire({"convertite": True}, "sposta", {"file": ["gatto.jpg"]}, CHIESTO) and not N.da_convertire({}, "sposta", {"file": ["gatto.jpg"]}, "Sposta le foto jpg sul desktop"), "dopo aver convertito, o se non l'ha chiesto, si sposta")
ver(lavoro_pc.niente_zip(CHIESTO) and '"converti"' in N.invece({"file": ["gatto.jpg"], "cartella": "Download"}, CHIESTO), "al posto dello zip", N.invece({"file": ["gatto.jpg"]}, CHIESTO))

# ---- piu' PDF in uno solo
from pypdf import PdfReader, PdfWriter  # noqa: E402


def pdf(p, misure, parola=""):
    w = PdfWriter()
    for m in misure:
        w.add_blank_page(*m)
    if parola:
        w.encrypt(parola)
    w.write(p)
    return p


unisci = lambda **a: F.esegui({"azione": "unisci", **a})  # noqa: E731
misure = lambda p: [tuple(round(float(x)) for x in g.mediabox[2:]) for g in PdfReader(p).pages]  # noqa: E731
pdf(D / "referto sangue.pdf", [(300, 400), (301, 400)]), pdf(D / "referto lastra.pdf", [(200, 200)])
r = unisci(file=["referto sangue.pdf", "referto lastra.pdf"], cartella="Download", **{"in": "Desktop/referti.pdf"})
ver(r["ok"] and r["pdf"] and r["file"] == ["referti.pdf"] and misure(S / "referti.pdf") == [(300, 400), (301, 400), (200, 200)] and "3 pagine" in r["testo"] and "referto sangue.pdf (2 pagine), referto lastra.pdf (1 pagina)" in r["testo"],
    "due PDF in uno, nell'ordine detto", r)
ver((D / "referto sangue.pdf").is_file() and (D / "referto lastra.pdf").is_file(), "e gli originali restano")
r = unisci(file=["referto lastra.pdf", "referto sangue.pdf"], cartella="Download", nomi=["referti"], **{"in": "Desktop"})
ver(r["ok"] and r["file"] == ["referti (2).pdf"] and misure(S / "referti (2).pdf")[0] == (200, 200), "il nome in «nomi»; quello che c'era gia' non si tocca", r)
foto(D / "scontrino.jpg", (1200, 600))
r = unisci(file=["scontrino.jpg", "referto lastra.pdf"], cartella="Download", **{"in": "Documenti"})
nuovo = CASA["documenti"] / "scontrino e referto lastra.pdf"
ver(r["ok"] and nuovo.is_file() and misure(nuovo)[1] == (200, 200) and misure(nuovo)[0][0] > misure(nuovo)[0][1] and misure(nuovo)[0][0] <= 842, "una foto diventa una pagina, per il suo verso", (r, nuovo.is_file() and misure(nuovo)))
ver(F.esegui({"azione": "annulla"})["ok"] and not nuovo.exists(), "e «annulla» toglie quello nuovo")
pdf(D / "chiuso.pdf", [(100, 100)], "segreta"), (D / "rotto.pdf").write_bytes(b"%PDF-1.4 niente"), (D / "note.docx").write_bytes(b"x")
for altro, detto in (("chiuso.pdf", "password"), ("rotto.pdf", "rovinato"), ("note.docx", "non e' un PDF")):
    r = unisci(file=["referto lastra.pdf", altro], cartella="Download", **{"in": "Desktop/x.pdf"})
    ver(not r["ok"] and detto in r["errore"] and altro in r["errore"] and not (S / "x.pdf").exists() and not list(S.glob("*.jack")), f"«{altro}»: dice perche', e non lascia pezzi in giro", r)
ver(not unisci(file=["referto lastra.pdf"], cartella="Download")["ok"], "con uno solo non c'e' niente da unire")
r = unisci(file=["referto sangue.pdf", "referto lastra.pdf"], cartella="Download", prova=True, **{"in": "Desktop/y.pdf"})
ver(r["ok"] and r["prova"] and "«y.pdf»" in r["testo"] and not (S / "y.pdf").exists(), "la domanda all'utente: dice che cosa farebbe, senza farlo", r)
r = F.esegui({"azione": "comprimi", "file": ["referto sangue.pdf", "referto lastra.pdf"], "cartella": "Download", "in": "Desktop/tutti.pdf"})
ver(not r["ok"] and "unisci" in r["errore"] and not (S / "tutti.pdf").exists(), "lo zip non si chiama «tutti.pdf»: faceva una cartella con quel nome", r)
UNISCI = "Nei Download ci sono referto sangue.pdf e referto lastra.pdf: uniscili in un solo PDF sul desktop, chiamalo referti."
no = N.da_unire({}, "comprimi", {"file": ["referto sangue.pdf", "referto lastra.pdf"], "cartella": "Download"}, UNISCI)
ver('"azione": "unisci"' in no and '"in": "Desktop/referti.pdf"' in no and "sangue" in no, "al posto dello zip la chiamata giusta, gia' scritta", no)
for detto, azione, quali in (("Merge these two PDFs into one", "comprimi", ["a.pdf", "b.pdf"]), ("Metti insieme i pdf delle bollette in un unico pdf", "copia", ["*.pdf"]), ("Füge die PDFs zusammen: zusammenfügen", "comprimi", ["a.pdf"])):
    ver(N.da_unire({}, azione, {"file": quali}, detto), f"«{detto}»")
for detto, azione, quali in (("Metti i due pdf in uno zip", "comprimi", ["a.pdf"]), ("Sposta i pdf in Documenti", "sposta", ["*.pdf"]), ("Comprimi le fatture in pdf e mandale per mail", "comprimi", ["*.pdf"]), ("Unisci le due liste nel file spesa.txt", "scrivi", ["spesa.txt"])):
    ver(not N.da_unire({}, azione, {"file": quali}, detto), f"«{detto}»: questo si fa com'e' detto", N.da_unire({}, azione, {"file": quali}, detto))
ver(not N.da_unire({"convertite": True}, "sposta", {"file": ["referti.pdf"]}, UNISCI), "dopo averli uniti il resto e' libero")
shutil.rmtree(BASE, ignore_errors=True)
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
