"""Le emoji di Jack su Android (static/emoji.css, fatte da scripts/emoji/genera.py): ogni pezzo c'e', pesa poco, resta nel
telefono, e nessuna emoji sta in due pezzi. python tests/esegui_tutti.py test_emoji"""
import pathlib
import re
import sys

STATIC = pathlib.Path(__file__).resolve().parent.parent / "static"
ok = True


def ver(vero, cosa, extra=""):
    global ok
    ok = ok and bool(vero)
    print("OK  " if vero else "FAIL", cosa, "" if vero else extra)


css = (STATIC / "emoji.css").read_text(encoding="utf-8")
facce = re.findall(r'url\("/static/(font/emoji-\d+\.woff2)\?v=\w+"\).*?unicode-range: ([^;]+);', css)
ver(len(facce) == css.count("@font-face") >= 10, "ogni pezzo ha un indirizzo che resta nel telefono", len(facce))
viste: set[int] = set()
doppie = []
for file, gamma in facce:
    dati = (STATIC / file).read_bytes() if (STATIC / file).is_file() else b""
    ver(dati[:4] == b"wOF2" and len(dati) < 420_000, f"{file}: c'e' e pesa meno di 420 KB", len(dati))
    for pezzo in gamma.split(","):
        a, _, b = pezzo.strip()[2:].partition("-")
        for p in range(int(a, 16), int(b or a, 16) + 1):
            if p == 0x200D:
                continue  # il segno che unisce le emoji composte sta nel primo pezzo, per lasciarle al telefono
            doppie += [hex(p)] if p in viste else []
            viste.add(p)
ver(["U+200D" in gamma for _, gamma in facce] == [True] + [False] * (len(facce) - 1), "le emoji composte non si spezzano, e non fanno scaricare tutti i pezzi")
ver(not doppie, "nessuna emoji in due pezzi", doppie[:5])
ver(all(ord(e) in viste for e in "😀😂😍🙏🔥🎉👍🚀❤☀⚠✅"), "le piu' usate ci sono")
ver(not any(p < 0x2000 for p in viste) and 0x2122 not in viste, "cifre, ® e ™ restano testo")
ver("Microsoft" in (STATIC / "font" / "emoji-licenza.txt").read_text(encoding="utf-8"), "la licenza dei disegni c'e'")
aspetto = (STATIC / "aspetto.js").read_text(encoding="utf-8")
ver("/Android/i.test(navigator.userAgent)" in aspetto and "/static/emoji.css" in aspetto, "solo su Android: altrove non si scarica niente")
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(not ok)
