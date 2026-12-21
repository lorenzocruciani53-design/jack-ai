"""L'immagine che compare quando si manda il link del sito (WhatsApp, Telegram, social): 1200x630."""
import math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = sys.argv[1] if len(sys.argv) > 1 else "."
W, H, S = 1200, 630, 2  # disegnata al doppio e rimpicciolita: bordi lisci
img = Image.new("RGB", (W * S, H * S), "#161616")
# Bagliore blu-viola dietro il logo
alone = Image.new("RGB", img.size, "#161616"); d = ImageDraw.Draw(alone)
cx, cy = W * S // 2, int(205 * S)
for r, c in ((330, "#1d2a4d"), (230, "#22305c"), (150, "#2a2f6b")):
    d.ellipse((cx - r * S, cy - r * S * 0.62, cx + r * S, cy + r * S * 0.62), fill=c)
img = Image.blend(img, alone.filter(ImageFilter.GaussianBlur(90 * S)), 0.85)
d = ImageDraw.Draw(img)
# Le orbite del logo
strato = Image.new("RGBA", img.size, (0, 0, 0, 0)); o = ImageDraw.Draw(strato)
for ang in (-28, 28, 90):
    e = Image.new("RGBA", img.size, (0, 0, 0, 0)); de = ImageDraw.Draw(e)
    de.ellipse((cx - 150 * S, cy - 52 * S, cx + 150 * S, cy + 52 * S), outline=(160, 170, 200, 70), width=2 * S)
    strato = Image.alpha_composite(strato, e.rotate(ang, center=(cx, cy), resample=Image.BICUBIC))
o = ImageDraw.Draw(strato)
for t, ang in ((0.3, -28), (3.7, 28), (5.3, 90)):
    x, y = 150 * S * math.cos(t), 52 * S * math.sin(t); a = math.radians(-ang)
    px, py = cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)
    for rr, al in ((14, 40), (9, 90), (5, 255)):
        o.ellipse((px - rr * S, py - rr * S, px + rr * S, py + rr * S), fill=(79, 134, 247, al))
img = Image.alpha_composite(img.convert("RGBA"), strato)
logo = Image.open(f"{R}/static/icons/jack-512.png").convert("RGBA").resize((150 * S, 150 * S), Image.LANCZOS)
maschera = Image.new("L", logo.size, 0); ImageDraw.Draw(maschera).rounded_rectangle((0, 0, *logo.size), 36 * S, fill=255)
img.paste(logo, (cx - 75 * S, cy - 75 * S), Image.composite(logo.split()[3], Image.new("L", logo.size, 0), maschera))
d = ImageDraw.Draw(img)
def font(peso, px):
    f = ImageFont.truetype(f"{R}/static/font/inter-latin.woff2", px * S); f.set_variation_by_axes([peso]); return f
titolo = font(800, 92)
a, b = "Tu vivi. ", "Jack lavora."
la, lb = d.textlength(a, font=titolo), d.textlength(b, font=titolo)
x0, y0 = (W * S - la - lb) / 2, 360 * S
d.text((x0, y0), a, font=titolo, fill="#f2f2f2"); d.text((x0 + la, y0), b, font=titolo, fill="#8d8d8a")
sotto = font(450, 31)
riga = "Gli chiedi una cosa dal telefono. Jack la fa sul tuo computer."
d.text(((W * S - d.textlength(riga, font=sotto)) / 2, 492 * S), riga, font=sotto, fill="#a3a3a0")
img.convert("RGB").resize((W, H), Image.LANCZOS).save(f"{R}/static/sito-img/anteprima.png", optimize=True)
print("ok")
