"""Buono regalo, flashcard, prezzi, codici a barre, linea del tempo, inviti e segnaposto (app/cartoncini.py e app/da_stampare.py, 1/1/2027). Senza AI. Nomi di fantasia."""
import io
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image  # noqa: E402
from pypdf import PdfReader  # noqa: E402

from app import cartoncini as C, da_stampare as D  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


# ------------------------------------------------------------------ i codici a barre, riletti dall'immagine
def strisce(dati: bytes) -> list[int]:
    """Le larghezze, nero e bianco alternati, di una riga in mezzo: come fa un lettore."""
    im = Image.open(io.BytesIO(dati)).convert("L")
    riga = [im.getpixel((x, 150)) < 128 for x in range(im.width)]
    riga = riga[riga.index(True):im.width - riga[::-1].index(True)]
    larghe, da = [], 0
    for i in range(1, len(riga) + 1):
        if i == len(riga) or riga[i] != riga[da]:
            larghe.append(i - da)
            da = i
    return larghe


def letto(dati: bytes, ean: bool) -> str:
    larghe = strisce(dati)
    if ean:
        uno = sum(larghe) / 95
        bit = "".join(("1" if k % 2 == 0 else "0") * round(w / uno) for k, w in enumerate(larghe))
        if len(bit) != 95:
            return f"{len(bit)} moduli"
        pari, cifre = "", ""
        for i in range(6):
            p = bit[3 + i * 7:10 + i * 7]
            lato = "L" if p in C._L else "G"
            pari, cifre = pari + lato, cifre + str((C._L if lato == "L" else C._G).index(p))
        destra = "".join(str(C._L.index(bit[50 + i * 7:57 + i * 7].translate(str.maketrans("01", "10")))) for i in range(6))
        return str(C._PARI.index(pari)) + cifre + destra
    uno = sum(larghe[:6]) / 11
    valori = [C._C128.index("".join(str(round(w / uno)) for w in larghe[i:i + 6])) for i in range(0, len(larghe) - 7, 6)]
    if (valori[0] + sum(i * v for i, v in enumerate(valori[1:-1], 1))) % 103 != valori[-1]:
        return "controllo sbagliato"
    return "".join(f"{v:02d}" if valori[0] == 105 else chr(v + 32) for v in valori[1:-1])


chk("la tavola del Code 128", len(C._C128) == len(set(C._C128)) == 107 and all(sum(map(int, x)) == 11 and sum(map(int, x[::2])) % 2 == 0 for x in C._C128[:106]))
# Strisce note, prese da un codice vero (5901234123457, l'esempio dell'EAN-13).
chk("EAN-13 come quello vero", C.ean("5901234123457") == "10100010110100111011001100100110111101001110101010110011011011001000010101110010011101000100101", C.ean("5901234123457"))
chk("la cifra di controllo", [C.controllo(x) for x in ("590123412345", "800123456789", "9638507")] == [7, 7, 4])
for detto, codice, e in (("fammi un codice a barre 5901234123457", "5901234123457", True), ("codice a barre 800123456789", "8001234567897", True), ("codice a barre per ABC-1234", "ABC-1234", False), ("crea un codice a barre di 123456", "123456", False), ("genera un codice a barre 8001234567890", "8001234567890", False)):
    c = D.chiesto(detto)
    file, frase = D.fatto(c)
    chk(f"riletto: {detto}", letto(file[0][2], e) == codice and c["ean"] == e, letto(file[0][2], e))
chk("il numero sbagliato lo dice", "dovrebbe essere 7" in frase, frase)

# ------------------------------------------------------------------ che cosa capisce
for detto, atteso in (("fammi un buono regalo da 50 euro per Ada da Leo", ("buono", "50 €", "Ada", "Leo")), ("crea un buono regalo di 1.200 euro per la mia mamma", ("buono", "1.200 €", "la mia mamma", "")), ("buono da 30 € per Ada valido fino al 30 giugno 2027", ("buono", "30 €", "Ada", ""))):
    c = D.chiesto(detto) or {}
    chk(detto, (c.get("quale"), c.get("vale"), c.get("per"), c.get("da")) == atteso, c)
chk("la scadenza del buono", c.get("fino") == "30 giugno 2027", c)
c = D.chiesto("fammi dei cartellini prezzo: mele 2,50 al kg, pere 3 e cassetta mista 12,90")
chk("i prezzi", c["voci"] == [("Mele", "2,50 €/kg"), ("Pere", "3,00 €"), ("Cassetta mista", "12,90 €")], c)
c = D.chiesto("fammi le flashcard: cane = dog; gatto = cat; scappare via = to run away")
chk("le carte", c["coppie"] == [("cane", "dog"), ("gatto", "cat"), ("scappare via", "to run away")] and len(PdfReader(io.BytesIO(D.fatto(c)[0][1][2])).pages) == 2, c)
c = D.chiesto("fammi una linea del tempo: 1789 rivoluzione francese, 1492 scoperta dell'America, 44 a.C. morte di Cesare")
chk("la linea del tempo in ordine", [x[0] for x in c["tappe"]] == ["44 a.C.", "1492", "1789"], c)
c = D.chiesto("fammi il programma della giornata: 9 colazione, 10:30 gita al lago, 13 pranzo")
chk("il programma", c["tappe"] == [("9", "Colazione"), ("10:30", "Gita al lago"), ("13", "Pranzo")], c)
c = D.chiesto("crea un cruciverba con: gatto, cane, topo")
chk("il cruciverba usa le parole date", c["parole"] == ["gatto", "cane", "topo"] and "gatto, cane, topo" in D.domanda_parole(c)[1]["content"], c)
c = D.chiesto("fammi un segnaposto per Ada, Leo e Ugo")
chk("i segnaposto", c["nomi"] == ["Ada", "Leo", "Ugo"], c)
c = D.chiesto("crea un invito per il compleanno di Leo sabato 16 gennaio alle 16")
chk("l'invito senza virgole", (c["titolo"], c["righe"]) == ("Compleanno di Leo", ["Sabato 16 gennaio", "Alle 16"]), c)
for detto in ("fammi un buono regalo da 50 euro per Ada con i cuori", "fammi un buono regalo per Ada", "ho un buono da 50 euro, come lo uso?", "buono sconto Amazon da 50 euro dove lo trovo?", "fammi le flashcard sul Risorgimento", "come funziona un codice a barre?", "cartellini prezzo: mele, pere", "cos'è la linea del tempo: 1492?",
              "leggi il codice a barre 8001234567897", "programma della giornata di campionato: 38", "fammi il programma: 3 settimane di palestra, 4 volte", "fammi una linea del tempo sulla seconda guerra mondiale", "Il cartello «non rispondiamo dei capi» non basta a togliere la responsabilità.",
              "crea un invito per il compleanno di Leo", "un segnaposto per la tavola di Natale", "fammi un cruciverba: facile"):
    c = D.chiesto(detto)
    chk(f"non e' questo: {detto}", not c or c["tipo"] == "cruciverba" and not c["parole"], c)
chk("il cartello detto corto", (D.chiesto('un cartello "Torno subito"') or {}).get("scritta") == "Torno subito", D.chiesto('un cartello "Torno subito"'))
t0 = time.perf_counter()
for brutto in ("buono da 5 euro " + "per A " * 200, "linea del tempo: " + "1, " * 480, "flashcard: " + "a = " * 360, "cartellini prezzo: " + "a 1 e " * 240, "codice a barre " + "1 " * 700, "fammi un segnaposto per " + "Ada, " * 290, "volantino per " + "sabato " * 200):
    D.chiesto(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .8, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
