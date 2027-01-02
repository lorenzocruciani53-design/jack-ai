"""Presentazioni con le foto e un foglio largo, da guardare con gli occhi."""
import io, os, pathlib, sys
sys.path.insert(0, ".")
for n in list(os.environ):
    if n.endswith(("KEY", "TOKEN", "SECRET", "URL")): os.environ[n] = ""
from PIL import Image, ImageDraw
from app import documenti, presentazioni
def foto(w, h, c, testo):
    im = Image.new("RGB", (w, h), c); d = ImageDraw.Draw(im)
    for i in range(0, h, 8): d.line([(0, i), (w, i)], fill=tuple(min(255, x + i * 90 // h) for x in c), width=8)
    d.ellipse([w * .3, h * .3, w * .7, h * .7], outline="white", width=12); d.rectangle([6, 6, w - 7, h - 7], outline="white", width=6)
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); return (b.getvalue(), w, h)
documenti.FOTO.set({"1": foto(1600, 1000, (40, 110, 90), "a"), "2": foto(900, 1400, (150, 80, 40), "b"), "3": foto(1200, 1200, (50, 70, 150), "c"), "4": foto(1800, 800, (120, 40, 90), "d"), "5": foto(1000, 800, (90, 110, 30), "e"), "6": foto(800, 1000, (30, 120, 140), "f")})
fuori = pathlib.Path("raccolta"); fuori.mkdir(exist_ok=True)
D = [{"titolo": "La ruota", "punti": ["Del 1786, in legno di quercia", "Gira ancora, due volte l'anno", "[foto:1]"]}, {"titolo": "Il mugnaio", "punti": ["Si chiamava Fulvio", "[foto:2]"]}, {"titolo": "Le due macine", "punti": ["Una per il grano e una per il mais", "[foto:3] [foto:4]"]},
     {"titolo": "Solo foto", "punti": ["[foto:1] [foto:2] [foto:3] [foto:4]"]}, {"titolo": "Sei foto", "punti": [f"[foto:{i}]" for i in range(1, 7)]},
     {"titolo": "Un titolo molto lungo che racconta tutta la storia del vecchio mulino di Fontanella e della sua ruota", "punti": [f"Punto numero {i}, con una frase abbastanza lunga da andare a capo almeno una volta nella colonna" for i in range(1, 9)] + ["[foto:1]"]},
     {"titolo": "Senza foto", "punti": ["Come prima", "Con tre punti", "E basta"]}]
(fuori / "diapo.pptx").write_bytes(presentazioni.crea("Il mulino di Fontanella", D, "Ines Verdolini, terza B"))
import inspect
print([n for n in dir(documenti) if "xcel" in n.lower() or "foglio" in n.lower() or "crea" in n.lower()])
print(inspect.signature(documenti.crea_excel) if hasattr(documenti, "crea_excel") else "")
