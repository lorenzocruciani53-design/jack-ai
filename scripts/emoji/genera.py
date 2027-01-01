"""Le emoji di Jack su Android: static/font/emoji-*.woff2 e static/emoji.css, dalle Fluent Emoji 3D di Microsoft (licenza MIT).

Quelle del telefono cambiano da una marca all'altra e sono piatte. Il carattere e' a pezzi (unicode-range): la pagina prende solo
quelli con le emoji che ci sono davvero scritte, quasi sempre il primo. Le emoji composte (famiglie, mestieri, toni della pelle,
bandiere, numeri nel quadrato) restano quelle del telefono.

Si lancia di rado, e non sul PC (centinaia di MB di disegni): `python scripts/emoji/genera.py CARTELLA_FLUENT`,
con fonttools, brotli e Pillow, e pngquant nel sistema. CARTELLA_FLUENT e' una copia di github.com/microsoft/fluentui-emoji.
"""
import io
import json
import subprocess
import sys
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.sbixGlyph import Glyph
from fontTools.ttLib.tables.sbixStrike import Strike
from PIL import Image

LATO, PPEM, EM = 72, 62, 1000  # il disegno, e quanti punti e' alta una lettera: l'emoji e' larga 1,16 volte il testo
PER_PEZZO = 105
# Le piu' usate, tutte nel primo pezzo.
PRIME = """😀 😃 😄 😁 😆 😅 😂 🤣 🥲 😊 😇 🙂 😉 😌 😍 🥰 😘 😋 😜 🤪 😎 🤩 🥳 😏 😒 😔 😕 🙁 😢 😭 😤 😡 🤯 😱 😰 😴 🤔 🤗 🤭 🤫 🙄 😬 😮 🥺 🥹 🫠 🤤 😷 🤒 💀 🤖
👋 👌 🤌 🤞 👍 👎 👏 🙌 🫶 🤝 🙏 💪 👀 🧠 👇 👉 👆 👈 ❤ 🧡 💛 💚 💙 💜 🖤 💔 💕 💖 💯 🔥 ✨ ⭐ 🌟 🎉 🎊 🎂 🎁 🎯 🏆 ✅ ❌ ❓ ❗ ⚠ 💡 📌 📍 📅 ⏰ 📝 📚 💼 💰 💶 📈
📉 📊 💻 📱 📧 📞 🔗 🔒 🔑 🔍 🚀 🏠 🚗 ✈ 🌍 ☀ 🌙 🌧 🌈 🌱 🌸 🍕 🍝 ☕ 🎵 🎬 📸 🛒 🎓 ⚡ 👉 🔔 ⏳ 💬""".split()
# Segni che stanno anche dentro il testo normale: restano del carattere di Jack o del telefono.
MAI = {0xA9, 0xAE, 0x203C, 0x2049, 0x2122, 0x2139, 0x2714, 0x2716, 0x2611, 0x25B6, 0x25C0, 0x24C2, 0x3030, 0x303D, 0x3297, 0x3299} | set(range(0x2190, 0x2200)) \
    | {0x2934, 0x2935, 0x2B05, 0x2B06, 0x2B07, 0x25AA, 0x25AB, 0x25FB, 0x25FC, 0x2660, 0x2663, 0x2665, 0x2666} | set(range(0x30, 0x3A)) | {0x23, 0x2A}


def disegni(fluent: Path) -> dict[int, tuple[str, Path]]:
    """Ogni emoji semplice: il suo gruppo (faccine, cibo, viaggi...) e il disegno."""
    fuori = {}
    for meta in (fluent / "assets").glob("*/metadata.json"):
        dati = json.loads(meta.read_text(encoding="utf-8"))
        punti = [int(x, 16) for x in dati["unicode"].split() if x.lower() != "fe0f"]
        if len(punti) != 1 or punti[0] in MAI:
            continue
        png = sorted(meta.parent.glob("3D/*.png")) or sorted(meta.parent.glob("Default/3D/*.png"))
        if png:
            fuori[punti[0]] = (dati.get("group", ""), png[0])
    return fuori


def piccolo(png: Path) -> bytes:
    img = Image.open(png).convert("RGBA").resize((LATO, LATO), Image.LANCZOS)
    b = io.BytesIO()
    img.save(b, "PNG")
    return subprocess.run(["pngquant", "--speed", "1", "--strip", "--quality", "0-88", "96", "-"], input=b.getvalue(), capture_output=True, check=True).stdout


UNIONE = 0x200D
VERSIONE = "emoji1"  # si cambia rifacendo i disegni: i file restano nel telefono per un anno


def carattere(punti: list[int], png: dict[int, Path], dove: Path) -> None:
    nomi = {p: f"u{p:X}" for p in punti}
    ordine = [".notdef", "space", "unione", *nomi.values()]
    largo = round(1.24 * EM)
    fb = FontBuilder(EM, isTTF=True)
    fb.setupGlyphOrder(ordine)
    fb.setupCharacterMap({0x20: "space", UNIONE: "unione", **nomi})
    vuoto = TTGlyphPen(None).glyph()
    riquadro = TTGlyphPen(None)  # un contorno vero ci vuole: un file di soli disegni Chrome lo rifiuta
    riquadro.moveTo((0, 0)); riquadro.lineTo((0, 10)); riquadro.lineTo((10, 10)); riquadro.closePath()
    fb.setupGlyf({n: riquadro.glyph() if n == ".notdef" else vuoto for n in ordine})
    fb.setupHorizontalMetrics({n: (largo if n.startswith("u") else 300, 0) for n in ordine})
    fb.setupHorizontalHeader(ascent=950, descent=-250)
    fb.setupNameTable({"familyName": "Jack Emoji", "styleName": "Regular", "copyright": "Fluent Emoji (c) Microsoft Corporation, MIT License"})
    fb.setupOS2(sTypoAscender=950, sTypoDescender=-250, usWinAscent=950, usWinDescent=250)
    fb.setupPost()
    # Le emoji composte (famiglia, cuore in fiamme) qui non ci sono: il segno che le unisce diventa «non ce l'ho», e il
    # browser le prende intere dal telefono. Senza, mostrava i pezzi uno accanto all'altro.
    addOpenTypeFeaturesFromString(fb.font, "feature ccmp { sub unione by .notdef; } ccmp;")
    strato = Strike(ppem=PPEM, resolution=72)
    for p, n in nomi.items():
        strato.glyphs[n] = Glyph(glyphName=n, graphicType="png ", originOffsetX=round((largo * PPEM / EM - LATO) / 2), originOffsetY=-13, imageData=piccolo(png[p]))
    for n in (".notdef", "space", "unione"):
        strato.glyphs[n] = Glyph(glyphName=n)
    sbix = newTable("sbix")
    sbix.version, sbix.flags, sbix.strikes = 1, 1, {PPEM: strato}
    fb.font["sbix"] = sbix
    fb.font.flavor = "woff2"
    fb.font.save(dove)


def che_si_uniscono(fluent: Path, prime: list[int], png: dict[int, Path]) -> list[int]:
    """La prima parte di ogni emoji composta («donna» in «donna al computer») sta nel primo pezzo, l'unico col segno che le
    unisce: se stesse in tutti, per una sola composta il telefono scaricherebbe tutti i pezzi."""
    fuori = [ord(x) for x in "👨👩🧑👦👧👁🏳🏴"]
    for meta in (fluent / "assets").glob("*/metadata.json"):
        for codice in [(dati := json.loads(meta.read_text(encoding="utf-8")))["unicode"], *dati.get("unicodeSkintones", [])]:
            parti = [int(x, 16) for x in codice.split() if x.lower() != "fe0f"]
            if UNIONE in parti and parti[0] not in fuori:
                fuori.append(parti[0])
    return [p for p in fuori if p in png]


def intervalli(punti: list[int]) -> str:
    gruppi = []
    for p in sorted(punti):
        if gruppi and gruppi[-1][1] == p - 1:
            gruppi[-1][1] = p
        else:
            gruppi.append([p, p])
    return ", ".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in gruppi)


def main(fluent: Path) -> None:
    tutti = disegni(fluent)
    png = {p: d[1] for p, d in tutti.items()}
    prime = [ord(x[0]) for x in dict.fromkeys(PRIME)]
    print("senza disegno tra le prime:", [chr(p) for p in prime if p not in png])
    prime = [p for p in prime if p in png]
    prime += [p for p in che_si_uniscono(fluent, prime, png) if p not in prime]
    resto = sorted((p for p in png if p not in prime), key=lambda p: (tutti[p][0], p))  # i vicini per argomento stanno insieme
    pezzi = [prime] + [resto[i:i + PER_PEZZO] for i in range(0, len(resto), PER_PEZZO)]
    font = Path("static/font")
    for vecchio in font.glob("emoji-*.woff2"):
        vecchio.unlink()
    css = ["/* Generato da scripts/emoji/genera.py: le emoji di Jack su Android (Fluent Emoji di Microsoft, licenza MIT: static/font/emoji-licenza.txt). */"]
    for i, punti in enumerate(pezzi):
        carattere(punti, png, font / f"emoji-{i}.woff2")
        css.append(f'@font-face {{ font-family: "Jack Emoji"; src: url("/static/font/emoji-{i}.woff2?v={VERSIONE}") format("woff2"); font-display: swap; unicode-range: {intervalli([UNIONE, *punti] if i == 0 else punti)}; }}')
        print(i, len(punti), (font / f"emoji-{i}.woff2").stat().st_size // 1024, "KB")
    css.append('html.emoji-jack { --font-corpo: "Inter", "Jack Emoji", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, Roboto, sans-serif; }')
    Path("static/emoji.css").write_text("\n".join(css) + "\n", encoding="utf-8", newline="\n")
    (font / "emoji-licenza.txt").write_text((fluent / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
