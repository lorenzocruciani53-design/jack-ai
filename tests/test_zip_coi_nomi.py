"""«Preparami lo zip per il concorso, come dicono loro» (1/1/2027, AI vera): il regolamento voleva «COGNOME_NOME_1.jpg» e 1920 pixel al massimo, e nello zip sono finite «faro di notte.jpg» da 2400.
Lo zip adesso prende i nomi di li' dentro e il lato, e le foto dell'utente restano come sono."""
import hashlib
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, DOC, fine, ver  # noqa: E402
from PIL import Image  # noqa: E402

from app import file_pc as F  # noqa: E402

LI = DOC / "porto"
LI.mkdir()
for nome, misura, colore in (("faro di notte.png", (2400, 1600), (10, 15, 50)), ("pescherecci.jpg", (1600, 2400), (200, 90, 60)), ("gabbiano.jpg", (1200, 800), (235, 240, 245))):
    Image.new("RGB", misura, colore).save(LI / nome)
(LI / "titoli.txt").write_text("1 - Guardia\n2 - Rientro\n3 - Solo lui\n", encoding="utf-8")
com_erano = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in LI.iterdir()}
TRE, QUATTRO = ["faro di notte.png", "pescherecci.jpg", "gabbiano.jpg"], ["faro di notte.png", "pescherecci.jpg", "gabbiano.jpg", "titoli.txt"]


def fai(**a):
    try:
        r = F.comprimi({"azione": "comprimi", "cartella": "Documenti/porto", **a})
    except F.Errore as exc:
        return str(exc), {}
    z = next(BASE.rglob(r["file"][0]))
    with zipfile.ZipFile(z) as f:
        dentro = {n: f.read(n) for n in f.namelist()}
    z.unlink()
    return r["testo"], dentro


com_e = lambda b: (lambda im: (im.format, im.size))(Image.open(io.BytesIO(b)))  # noqa: E731
NOMI = ["BASSI_RITA_1.jpg", "BASSI_RITA_2.jpg", "BASSI_RITA_3.jpg", "titoli.txt"]
testo, z = fai(file=QUATTRO, nomi=NOMI, lato=1920, **{"in": "Desktop/BASSI_RITA.zip"})
ver(list(z) == NOMI, "i nomi del regolamento", (testo, list(z)))
ver([com_e(z[n]) for n in NOMI[:3]] == [("JPEG", (1920, 1280)), ("JPEG", (1280, 1920)), ("JPEG", (1200, 800))], "jpg, e mai piu' di 1920", [com_e(z[n]) for n in NOMI[:3] if n in z])
ver(z.get(NOMI[2]) == (LI / "gabbiano.jpg").read_bytes() and z.get("titoli.txt") == (LI / "titoli.txt").read_bytes(), "quella gia' piccola e il testo sono proprio i suoi")
ver("1920x1280" in testo and "«BASSI_RITA_3.jpg»" in testo, "e Jack sa che cosa c'e' dentro", testo)
ver({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in LI.iterdir()} == com_erano, "le foto dell'utente non si toccano, e accanto non resta niente", sorted(p.name for p in LI.iterdir()))

testo, z = fai(file=TRE)
ver(sorted(z) == sorted(TRE) and com_e(z[TRE[0]]) == ("PNG", (2400, 1600)) and "Li' dentro" not in testo, "senza dire niente, come prima", (testo, list(z)))
testo, z = fai(file=TRE, nomi=["Porto {n}"], formato="zip")
ver(list(z) == ["Porto 1.png", "Porto 2.jpg", "Porto 3.jpg"], "un nome solo, numerato, e ognuna nel suo formato", list(z))
testo, z = fai(file=TRE, nomi=["Porto.jpg"])
ver(list(z) == ["Porto 1.jpg", "Porto 2.jpg", "Porto 3.jpg"] and com_e(z["Porto 1.jpg"])[0] == "JPEG", "«Porto.jpg»: il numero prima del formato", list(z))
testo, z = fai(file=TRE, formato="jpg", lato="800 px")
ver(sorted(z) == ["faro di notte.jpg", "gabbiano.jpg", "pescherecci.jpg"] and com_e(z["gabbiano.jpg"])[1] == (800, 533), "tutte in jpg da 800", list(z))
Image.new("RGB", (900, 600), "red").save(LI / "gabbiano.png")
testo, z = fai(file=["gabbiano.jpg", "gabbiano.png"], formato="jpg")
ver(sorted(z) == ["gabbiano (2).jpg", "gabbiano.jpg"], "due che diventerebbero lo stesso nome", list(z))
ver("devono essere uno per ognuno" in fai(file=TRE, nomi=["a.jpg", "b.jpg"])[0] and "lo stesso nome" in fai(file=TRE, nomi=["a.jpg", "a.jpg", "b.jpg"])[0], "i nomi che non tornano si dicono")
(LI / "rotta.jpg").write_bytes(b"non sono una foto")
ver("rotta.jpg" in fai(file=["rotta.jpg"], lato=1920)[0] and not list(BASE.rglob("*.zip")) and len(fai(file=["rotta.jpg"])[1]) == 1, "una foto rovinata: si dice, e senza misure si comprime com'e'")
testo, z = fai(file=["Documenti/porto"], cartella="", lato=1000)
ver(any(n.endswith("porto/gabbiano.jpg") or n == "porto/gabbiano.jpg" for n in z) is False or com_e(z["porto/gabbiano.jpg"])[1] == (1000, 667), "anche una cartella intera", (testo[:200], list(z)[:3]))
prova = F.comprimi({"cartella": "Documenti/porto", "file": TRE, "nomi": NOMI[:3], "prova": True})
ver("li’ dentro «BASSI_RITA_1.jpg»" in str(prova), "prima di farlo si vede come si chiameranno", str(prova)[:300])
testo, z = fai(file=["Documenti/porto/titoli.txt"], cartella="", nomi=["I titoli.zip"])
ver("I titoli.zip" in testo and list(z) == ["titoli.txt"], "un nome solo che finisce in .zip e' quello dello zip", (testo, list(z)))
testo, z = fai(file=TRE, nomi=["Porto.zip"], **{"in": "Desktop"})
ver("Desktop/Porto.zip" in testo and sorted(z) == sorted(TRE), "anche con la cartella in «in»", (testo, list(z)))
for strano in (None, 3, {"a": 1}, [None, ""], [3, None], ""):
    testo, z = fai(file=TRE[1:], nomi=strano, lato={"x": 1}, formato=["zip"])
    ver(sorted(z) == sorted(TRE[1:]) or "devono essere uno per ognuno" in testo or len(z) == 2, f"nomi={strano!r}: non cade", (testo[:200], list(z)))
testo, z = fai(file=["faro di notte.png", "gabbiano.jpg", "titoli.txt"], nomi=["A_1.jpg", None, None])
ver(list(z) == ["A_1.jpg", "gabbiano.jpg", "titoli.txt"], "una casella vuota: quel file tiene il suo nome", (testo, list(z)))
testo, z = fai(file=QUATTRO, nomi=["BASSI_{n}.jpg"])
ver(list(z) == ["BASSI_1.jpg", "BASSI_2.jpg", "BASSI_3.jpg", "titoli.txt"], "un testo fra le foto non diventa «BASSI_4.jpg»", (testo, list(z)))
(LI / "uguali").mkdir()
for est in ("png", "webp", "jpg"):
    Image.new("RGB", (300, 200), (90, 90, 90)).save(LI / "uguali" / f"mare.{est}")
testo, z = fai(file=["uguali/mare.png", "uguali/mare.webp", "uguali/mare.jpg"], formato="jpg")
ver(len(z) == 3 and all(n.endswith(".jpg") for n in z), "mare.png, mare.webp e mare.jpg diventano tre foto", (testo, list(z)))
fine()
