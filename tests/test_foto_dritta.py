"""Una foto girata di lato si raddrizza in una copia, dal verso giusto (foto_dritta.py sul server, converti.py sul PC). L'occhio qui e' finto ma guarda davvero i quattro versi. Nomi inventati."""
import base64
import io
import re

from PIL import Image
from casa_finta import CHIESTE, DOC, SC, R, fine, jack, pulita, ver

from app import converti, foto_dritta


def foto(dove, gradi=0, orientamento=0, misura=(300, 200)):
    """Cielo azzurro sopra, prato verde sotto; poi girata in senso orario di «gradi»."""
    im = Image.new("RGB", misura, (40, 160, 40))
    im.paste((90, 170, 250), (0, 0, misura[0], misura[1] // 2))
    im = im.rotate(-gradi, expand=True)
    e = Image.Exif()
    e[0x010F] = "Verdolini"
    if orientamento:
        e[0x0112] = orientamento
    im.save(dove, quality=95, exif=e) if dove.suffix.lower() in (".jpg", ".jpeg") else im.save(dove)


def dritta(p):
    im = Image.open(p).convert("RGB")
    a, b = im.getpixel((im.width // 2, 8)), im.getpixel((im.width // 2, im.height - 8))
    return im.width > im.height and a[2] > 200 and b[1] > 130 and b[2] < 90


def _occhio(immagine):
    """Il riquadro col cielo sopra e il prato sotto: il suo numero."""
    im = Image.open(io.BytesIO(base64.b64decode(immagine.split(",", 1)[1]))).convert("RGB")
    lato = (im.width - 90) // 2
    for i in range(4):
        x, y = 30 + (i % 2) * (lato + 40), 30 + (i // 2) * (lato + 30)
        q = im.crop((x, y, x + lato, y + lato))
        su, giu = q.getpixel((lato // 2, lato // 2 - 20)), q.getpixel((lato // 2, lato // 2 + 20))
        if su[2] > 200 and giu[2] < 120:
            return str(i + 1)
    return "0"

GUARDATE = []


async def vede(domanda, urls):
    GUARDATE.append(domanda)
    return _occhio(urls[0])


async def cieco(_d, _u):
    return ""


async def a_caso(_d, _u):
    return "1"

# quello che ha detto lui
for t, n in (("girala verso destra", 90), ("ruotala a sinistra di 90 gradi", 270), ("gira la foto in senso orario", 90), ("girala in senso antiorario", 270), ("è a testa in giù", 180), ("la foto è capovolta", 180), ("rotate it to the left", 270),
             ("è girata a destra, raddrizzala", None), ("la foto si vede girata di lato", None), ("raddrizzami la foto", None), ("", None), (None, None), (5, None)):
    ver(foto_dritta.detto(t) == n, f"verso detto: {t!r}", foto_dritta.detto(t))
for a, si in (({"file": ["a.jpg", "B.PNG"]}, True), ({"file": "squadra.jpeg"}, True), ({"file": ["a.pdf"]}, False), ({"file": ["a.jpg", "b.pdf"]}, False), ({"file": []}, False), ({}, False), ({"file": [None]}, False), ({"file": ["*.jpg"]}, True)):
    ver(foto_dritta.sono_foto(a) is si, f"sono foto: {a}")

GIRA = lambda azione, **k: [("pc_file_cambia", {"azione": azione, "cartella": "Desktop", **k})]  # noqa: E731
R._guarda_foto = vede
# girata in ogni verso, e l'AI dice sempre 90
for gradi in (90, 180, 270):
    for azione in ("dividi", "converti", "gira"):
        pulita()
        foto(SC / "squadra.jpg", gradi)
        prima = (SC / "squadra.jpg").read_bytes()
        r, v = jack("La foto della squadra che ho sul desktop si vede girata di lato, me la raddrizzi?", GIRA(azione, file=["squadra.jpg"], gira="90", **({"formato": "jpg", "in": "Desktop"} if azione == "converti" else {})), "Fatto.")
        nuove = [p for p in SC.iterdir() if p.name != "squadra.jpg"]
        ver(len(nuove) == 1 and nuove[0].name == "squadra dritta.jpg" and dritta(nuove[0]), f"era girata di {gradi}, con «{azione}»: adesso è dritta", ([p.name for p in nuove], [m["content"][:400] for m in v[-1] if m.get("role") == "tool"]))
        ver((SC / "squadra.jpg").read_bytes() == prima, "l'originale non si tocca")
ver(Image.open(SC / "squadra dritta.jpg").getexif().get(0x010F) == "Verdolini", "i dati dello scatto restano")

# l'ha detto lui: non si guarda
pulita()
foto(SC / "nonna.png", 0)
quante = len(GUARDATE)
r, v = jack("Gira la foto della nonna verso sinistra", GIRA("converti", file=["nonna.png"], gira="90"), "Fatto.")
im = Image.open(SC / "nonna dritta.png")
ver(len(GUARDATE) == quante and im.size == (200, 300) and im.convert("RGB").getpixel((8, 150))[2] > 200, "girata a sinistra, come ha detto", im.size)

# c'è scritto dentro come tenerla, e il suo programma non lo legge
pulita()
foto(SC / "gita.jpg", 270, orientamento=6)
r, v = jack("La foto gita.jpg sul desktop la vedo di lato, raddrizzala", GIRA("converti", file=["gita.jpg"], gira="90"), "Fatto.")
ver((SC / "gita dritta.jpg").exists() and dritta(SC / "gita dritta.jpg") and Image.open(SC / "gita dritta.jpg").getexif().get(0x0112) in (None, 1), "dritta nei punti, non solo scritto", [p.name for p in SC.iterdir()])

# è già dritta
pulita()
foto(SC / "mare.jpg", 0)
r, v = jack("La foto mare.jpg sul desktop mi sembra storta, raddrizzala", GIRA("converti", file=["mare.jpg"], gira="90"), "Fatto.")
ver([p.name for p in SC.iterdir()] == ["mare.jpg"] and any("gia' dritta" in str(m.get("content")) for m in v[-1]), "già dritta: non si tocca e lo dice", [m["content"][:300] for m in v[-1] if m.get("role") == "tool"])

# più foto, ognuna dal suo verso
pulita()
for n, g in (("a.jpg", 90), ("b.jpg", 270), ("c.jpg", 0)):
    foto(SC / n, g)
r, v = jack("Le foto a, b e c sul desktop sono storte, raddrizzale", GIRA("converti", file=["a.jpg", "b.jpg", "c.jpg"], gira="90"), "Fatto.")
ver(dritta(SC / "a dritta.jpg") and dritta(SC / "b dritta.jpg") and not (SC / "c dritta.jpg").exists(), "ognuna dal suo verso", sorted(p.name for p in SC.iterdir()))

# nessuno la vede, o risponde a caso: si gira come pensava, e lo dice
for occhio in (cieco, a_caso):
    R._guarda_foto = occhio
    pulita()
    foto(SC / "squadra.jpg", 270)
    r, v = jack("La foto della squadra sul desktop si vede di lato, me la raddrizzi?", GIRA("converti", file=["squadra.jpg"], gira="90"), "Fatto.")
    ver(dritta(SC / "squadra dritta.jpg") and any("non e' sicuro" in str(m.get("content")) for m in v[-1]), f"{occhio.__name__}: lo dice che non è sicuro")
R._guarda_foto = vede

# un PDF si gira ancora come prima, e convertire resta convertire
ver(R._azione_dei_file("gira", {"file": ["contratto.pdf"], "gira": "90"}) == "dividi", "le pagine di un PDF")
ver(R._azione_dei_file("converti", {"file": ["contratto.pdf"], "gira": "90"}) == "dividi", "un PDF da girare, anche con «converti»")
pulita()
foto(SC / "sole.jpg")
jack("Convertimi sole.jpg in png", GIRA("converti", file=["sole.jpg"], formato="png"), "Fatto.")
ver((SC / "sole.png").exists() and dritta(SC / "sole.png"), "convertire non gira")

# sul PC, da solo: un verso per ognuna
pulita()
foto(SC / "x.jpg", 90)
for male in ({"gira": ["90", "180"]}, {"gira": "boh;90"}):
    try:
        converti.converti({"file": [str(SC / "x.jpg")], **male})
        ver(False, f"versi sbagliati: {male}")
    except converti.Errore as e:
        ver("versi" in str(e), f"versi sbagliati: {male}", e)
assert DOC.exists() and re and CHIESTE is not None
fine()
