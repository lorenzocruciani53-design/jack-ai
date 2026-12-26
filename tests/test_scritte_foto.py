"""Le parole dentro alle foto e alle scansioni (app/scritte_foto.py, file_pc.py, ai_router._parole_di). Il lettore e' finto: salta le lettere troppo grandi e quelle troppo piccole, come quello vero.

    python tests/test_scritte_foto.py
"""
from casa_finta import CHIESTE, DOC, F, R, SC, fine, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import base64
import io
import json
import pathlib
import time

from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject

from app import dentro_i_documenti as D, in_ordine as I, numeri_in_ordine as N, pagine_pdf, pc_testo, scritte_foto as S

SCENE, LETTURE, MISURA = {}, [], [10, 60]   # il colore della foto -> che cosa c'e' scritto; quante volte si e' letto; quali altezze vede


def _gruppi(im, ingrandisci):
    """Il lettore finto: la foto e' un foglio di un colore, con un quadretto bianco in alto a sinistra. Se il quadretto e' altrove il foglio e' girato, e non si legge niente."""
    rgb = im.convert("RGB")
    LETTURE.append(rgb.size)
    if min(rgb.getpixel((3, 3))) < 245:
        return [], ingrandisci
    colore = rgb.getpixel((rgb.width // 2, rgb.height // 2))
    largo, righe = SCENE[min(SCENE, key=lambda c: sum(abs(a - b) for a, b in zip(c, colore)))]
    f = rgb.width / largo * ingrandisci
    return [[(p, x * f, y * f, len(p) * alta * .5 * f, alta * f) for p, x in riga] for y, alta, riga in righe if MISURA[0] <= alta * f <= MISURA[1]], ingrandisci


pc_testo._gruppi = _gruppi


def riga(y, alta, *pezzi):
    """Una riga del foglio, a pezzi: («Pane casereccio», 60), («2,50», 800). Ogni pezzo lontano, per il lettore, e' un gruppo a parte."""
    fuori = []
    for testo, x in pezzi:
        voci = []
        for p in testo.split():
            voci.append((p, x))
            x += (len(p) * .5 + .4) * alta
        fuori.append((y, alta, voci))
    return fuori


def foto(colore, righe, misura=(1000, 1500), gira=0):
    SCENE[colore] = (misura[0], [r for gruppo in righe for r in gruppo])
    im = Image.new("RGB", misura, colore)
    ImageDraw.Draw(im).rectangle([0, 0, misura[0] // 12, misura[0] // 12], fill="white")
    return im.rotate(gira, expand=True) if gira else im


def salva(im, dove, **k):
    dove.parent.mkdir(parents=True, exist_ok=True)
    im.save(dove, **k)


def scontrino(colore, negozio, data, totale, voci=(("Pane", "2,50"),), **k):
    return foto(colore, [riga(60, 40, (negozio, 200)), *(riga(200 + 70 * i, 40, (n, 60), (e, 800)) for i, (n, e) in enumerate(voci)), riga(700, 50, ("TOTALE EURO", 60), (totale, 800)), riga(800, 36, (data, 60))], **k)


# ---- una foto sola
pulita()
salva(scontrino((90, 60, 40), "PANIFICIO VERDOLINI", "12/12/2026", "10,84", (("Pane casereccio", "2,50"), ("Focaccia alle olive", "3,20"))), SC / "scontrino.jpg", quality=95)
s = stato("Che cosa c'è scritto nello scontrino sul desktop?")
e = leggi(s, azione="leggi", file="Desktop/scontrino.jpg")
ver("PANIFICIO VERDOLINI" in e and "Pane casereccio   2,50" in e and "TOTALE EURO   10,84" in e, "lo scontrino fotografato: il nome e il prezzo sulla stessa riga, e il totale", e)
ver("letto dall'immagine" in e and "sbagliata" in e, "e si dice che e' letto da un'immagine", e)
mandato = R.collegamento_pc.pc_strumenti.esegui("file_pc", {"azione": "leggi", "file": "Desktop/scontrino.jpg"})
ver(mandato.get("scritte") is True and base64.b64decode(mandato["dati"]).decode().startswith("PANIFICIO"), "al server partono le parole, la foto no", str(mandato)[:300])

# ---- lettere enormi e minuscole nella stessa foto: da vicino, il lettore saltava proprio il totale
salva(foto((40, 90, 60), [riga(300, 200, ("OFFERTA", 200)), riga(900, 80, ("Pane", 200), ("2,50", 2400)), riga(1100, 80, ("Latte", 200), ("1,79", 2400)), riga(3600, 26, ("valida fino al 31/12/2026", 200))], (3000, 4000)), SC / "cartello.png")
e = leggi(stato("Che cosa dice il cartello?"), azione="leggi", file="Desktop/cartello.png")
ver(all(x in e for x in ("Pane   2,50", "Latte   1,79", "31/12/2026")), "la foto da vicino si legge a due misure: anche la riga piccola", e)
MISURA[:] = [10, 40]
salva(foto((40, 90, 160), [riga(100 + 100 * i, 80, (f"Voce numero {i}", 200), (f"{i},50", 2400)) for i in range(1, 6)] + [riga(900, 100, ("TOTALE", 200), ("17,50", 2400))], (3000, 4000)), SC / "vicino.png")
e = leggi(stato("Che cosa dice?"), azione="leggi", file="Desktop/vicino.png")
ver("TOTALE   17,50" in e and "Voce numero 5   5,50" in e, "e le lettere troppo grandi per il lettore si rimpiccioliscono", e)
MISURA[:] = [10, 60]

# ---- il foglio messo di lato
for giro in (90, 180, 270):
    salva(scontrino((150, 40, 90), "FERRAMENTA ROSSINI", "3/12/2026", "18,00", gira=giro), SC / "girato.png")
    e = leggi(stato("Leggi girato"), azione="leggi", file="Desktop/girato.png")
    ver("FERRAMENTA ROSSINI" in e and "TOTALE EURO   18,00" in e, f"girato di {giro}: si raddrizza da solo", e)

# ---- storta di due gradi: la riga resta una
storta = [[("Pane", 60, 200 + 60 * .035, 80, 40), ("casereccio", 150, 200 + 150 * .035, 190, 40)], [("2,50", 800, 200 + 800 * .035, 80, 40)], [("Latte", 60, 260 + 60 * .035, 100, 40), ("intero", 170, 260 + 170 * .035, 110, 40)], [("1,79", 800, 260 + 800 * .035, 80, 40)],
          [("Mele", 60, 320 + 60 * .035, 80, 40), ("Annurca", 150, 320 + 150 * .035, 140, 40)], [("3,35", 800, 320 + 800 * .035, 80, 40)]]
ver(S.in_righe(storta) == ["Pane casereccio   2,50", "Latte intero   1,79", "Mele Annurca   3,35"], "una foto un po' storta: ogni prezzo resta con la sua voce", S.in_righe(storta))
ver(S.in_righe([]) == [] and S.in_righe([[]]) == [], "niente parole, niente righe")

# ---- niente da leggere, e lettore che manca
salva(foto((10, 10, 200), []), SC / "mare.jpg")
LETTURE.clear()
e = leggi(stato("Che cosa c'è in mare.jpg?"), azione="leggi", file="Desktop/mare.jpg")
ver("di parole scritte non ce ne trovo" in e and "pc_apri" in e, "la foto del mare: si dice che parole non ce n'e'", e)
ver(len(LETTURE) <= 5, "senza provarle tutte all'infinito", len(LETTURE))
vera = pc_testo._gruppi


def _manca(*_a):
    raise pc_testo.NonLetto("su questo computer manca il lettore di scritte")


pc_testo._gruppi = _manca
e = leggi(stato("Leggi lo scontrino"), azione="leggi", file="Desktop/scontrino.jpg")
ver("manca il lettore" in e and "pc_leggi_schermo" in e, "senza lettore si dice perche', e come fare", e)
pc_testo._gruppi = vera
(SC / "rovinata.jpg").write_bytes(b"non sono una foto")
e = leggi(stato("Leggi rovinata"), azione="leggi", file="Desktop/rovinata.jpg")
ver("non si apre come immagine" in e and "Traceback" not in e, "una foto rovinata: il motivo, in parole", e)


# ---- le scansioni in PDF
def _disegna(p, dove):
    """Le pagine come le disegnerebbe il sistema: qui la foto che c'e' dentro."""
    fuori = []
    for i, pagina in enumerate(PdfReader(p).pages, 1):
        pagina.images[0].image.convert("RGB").save(q := pathlib.Path(dove) / f"{i:05d}.png")
        fuori.append(q)
    return fuori


pagine_pdf._disegna = _disegna
fogli = [foto((200, 60, 30 + 60 * i), [riga(100, 36, (t, 80))]) for i, t in enumerate(("Contratto di affitto", "Canone 540 euro al mese", "Firmato il 3 dicembre 2026"))]
salva(fogli[0], DOC / "contratto.pdf", save_all=True, append_images=fogli[1:])
e = leggi(stato("Quanto è il canone?"), azione="leggi", file="Documenti/contratto.pdf")
ver("[Pagina 2]\nCanone 540 euro al mese" in e and "[Pagina 3]\nFirmato il 3 dicembre 2026" in e, "la scansione in PDF, pagina per pagina", e)
ver(S.senza_parole(DOC / "contratto.pdf") and S.senza_parole((DOC / "contratto.pdf").read_bytes()), "e' fatta di sole immagini (dal percorso, o dai byte)")
molte = [fogli[0]] * 15
salva(molte[0], DOC / "lunga.pdf", save_all=True, append_images=molte[1:])
e = leggi(stato("Leggi lunga"), azione="leggi", file="Documenti/lunga.pdf")
ver("[Pagina 12]" in e and "[Pagina 13]" not in e and "Lette le prime 12 pagine su 15" in e, "di una scansione lunga le prime dodici, e si dice", e[-400:])


def pdf_scritto(testo, solo_dichiarato=False):
    """Un PDF vero, con le parole dentro; o uno scanner che i caratteri li dichiara e non li usa."""
    w = PdfWriter()
    pagina = w.add_blank_page(595, 842)
    pagina[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})})})
    if not solo_dichiarato:
        from pypdf.generic import DecodedStreamObject
        s = DecodedStreamObject()
        s.set_data(f"BT /F1 12 Tf 60 700 Td ({testo}) Tj ET".encode("latin-1"))
        pagina[NameObject("/Contents")] = w._add_object(s)
    fuori = io.BytesIO()
    w.write(fuori)
    return fuori.getvalue()


(DOC / "vero.pdf").write_bytes(pdf_scritto("Bolletta della luce 84,20 euro"))
LETTURE.clear()
e = leggi(stato("Leggi vero"), azione="leggi", file="Documenti/vero.pdf")
ver("Bolletta della luce 84,20 euro" in e and "letto dall'immagine" not in e and not LETTURE, "un PDF con le parole dentro si legge come sempre, senza guardarlo come una foto", e)
ver(S.senza_parole(pdf_scritto("", True)) and not S.senza_parole(b"non un pdf"), "lo scanner che dichiara i caratteri e non li usa e' una scansione lo stesso")
chiuso = PdfWriter(clone_from=PdfReader(DOC / "contratto.pdf"))
chiuso.encrypt("segreta", algorithm="RC4-128")
with open(DOC / "chiuso.pdf", "wb") as f:
    chiuso.write(f)
e = leggi(stato("Leggi chiuso"), azione="leggi", file="Documenti/chiuso.pdf")
ver("Canone" not in e and ("password" in e.lower() or "protett" in e.lower() or "non sono riuscito" in e), "quello con la password resta chiuso", e)

# ---- un PDF scritto, con in mezzo due pagine passate nello scanner: prima mancavano, e non lo diceva nessuno (26/12/2026)
def misto(dove, *pagine):
    w = PdfWriter()
    for x in pagine:
        if isinstance(x, str):
            w.add_page(PdfReader(io.BytesIO(pdf_scritto(x))).pages[0])
        else:
            b = io.BytesIO()
            x.convert("RGB").save(b, "PDF")
            w.add_page(PdfReader(b).pages[0])
    with open(dove, "wb") as f:
        w.write(f)


FIRMA, CARTA = foto((180, 40, 120), [riga(100, 36, ("Firmato Ugo Verdolini", 80))]), foto((40, 180, 120), [riga(100, 36, ("Documento AX 5550163", 80))])
misto(DOC / "misto.pdf", "Contratto di affitto", FIRMA, "Canone 540 euro", CARTA)
e = leggi(stato("Leggi misto"), azione="leggi", file="Documenti/misto.pdf")
ver("Contratto di affitto" in e and "[Pagina 2, letta dall'immagine]\nFirmato Ugo Verdolini" in e and "Canone 540 euro" in e and "[Pagina 4, letta dall'immagine]\nDocumento AX 5550163" in e, "le pagine dello scanner tornano al loro posto", e)
ver("NON e' in questo testo" not in e and "Le pagine 2, 4 erano scansioni" in e and "sbagliata" in e, "e si dice che sono lette dall'immagine", e)
pc_testo._gruppi = _manca
e = leggi(stato("Leggi misto"), azione="leggi", file="Documenti/misto.pdf")
ver("Contratto di affitto" in e and "Le pagine 2, 4 sono immagini" in e and "NON e' in questo testo" in e and "Firmato" not in e, "senza lettore: quello che c'e' si legge, e si dice che cosa manca", e)
pc_testo._gruppi = vera
misto(DOC / "logo.pdf", "Preventivo 200 euro", Image.new("RGB", (120, 90), "red"))
e = leggi(stato("Leggi logo"), azione="leggi", file="Documenti/logo.pdf")
ver("immagin" not in e and "Preventivo 200 euro" in e, "una pagina con solo un disegnino non e' una scansione", e)
misto(DOC / "tante.pdf", "Indice", *[FIRMA] * 8)
e = leggi(stato("Leggi tante"), azione="leggi", file="Documenti/tante.pdf")
ver(e.count("Firmato Ugo Verdolini") == 6 and "Le pagine 8, 9 sono immagini" in e and "Le pagine 2, 3, 4, 5, 6, 7 erano scansioni" in e, "sono tante: ne legge sei, e dice quali restano", e)
ver(S.con_le_pagine("[Pagina 1]\nciao", "Lette le prime 3 pagine su 9.", {"7": "x", "abc": "y", "1": " "}) == ("[Pagina 1]\nciao", "Lette le prime 3 pagine su 9."), "pagine che non ci sono, o vuote: tutto com'era")
for strana in ("nota.pdf", "non esiste.pdf"):
    (DOC / "nota.pdf").write_bytes(b"%PDF-1.4 rotto")
    ver(S.pagine_mute(DOC / strana) == {}, f"rovinato o sparito: niente, e niente errori ({strana})")

# un conto fatto su mezzo documento non e' un conto: la seconda pagina non si e' letta, e il totale stava li'
misto(DOC / "Ricevute" / "lunga.pdf", "Fattura Verdolini Totale 100,00 euro", FIRMA) if (DOC / "Ricevute").mkdir() is None else None
(DOC / "Ricevute" / "a.txt").write_text("Idraulico\n04/11/2026\nTotale 30,00 euro\n", encoding="utf-8")
(DOC / "Ricevute" / "b.txt").write_text("Ferramenta\n12/11/2026\nTotale 12,00 euro\n", encoding="utf-8")
for lettore, ci, no, che in ((_manca, ("42,00", "lunga.pdf"), "142,00", "meta' documento: il suo totale non si da' per buono, e si dice"), (vera, ("142,00",), "42,00 €\nIN", "letto tutto: si conta")):
    pc_testo._gruppi = lettore
    e = leggi(stato("Quanto ho speso in tutto con le ricevute della cartella Ricevute?"), azione="leggi", cartella="Documenti/Ricevute", file=["a.txt", "b.txt", "lunga.pdf"])
    ver("I TOTALI" in e and all(x in e for x in ci) and no not in e, che, e[-900:])
pc_testo._gruppi = vera

# ---- chi disegna le pagine non c'e' (un Linux senza «poppler»): la scansione sta gia' dentro al PDF
from app import pagine_pdf  # noqa: E402
disegna = pagine_pdf._disegna


def _senza_poppler(p, dove):
    raise pagine_pdf.Errore("Su questo computer manca «poppler»")


pagine_pdf._disegna = _senza_poppler
e = leggi(stato("Leggi misto"), azione="leggi", file="Documenti/misto.pdf")
ver("[Pagina 2, letta dall'immagine]\nFirmato Ugo Verdolini" in e and "Documento AX 5550163" in e, "senza poppler si legge lo stesso", e)
misto(DOC / "solo foto.pdf", FIRMA, CARTA)
e = leggi(stato("Leggi solo foto"), azione="leggi", file="Documenti/solo foto.pdf")
ver("Firmato Ugo Verdolini" in e and "Documento AX 5550163" in e, "anche una scansione intera", e)
w = PdfWriter()
w.add_page(PdfReader(DOC / "solo foto.pdf").pages[0])
w.add_page(PdfReader(DOC / "logo.pdf").pages[1])
w.write(DOC / "a pezzi.pdf")
e = leggi(stato("Leggi a pezzi"), azione="leggi", file="Documenti/a pezzi.pdf")
ver("poppler" in e and "Firmato" not in e, "una pagina che da sola non dice tutto: si dice che cosa manca", e)
pagine_pdf._disegna = disegna

# ---- una cartella intera, un gruppo
pulita()
C = SC / "Scontrini"
TOTALI = (("PANIFICIO VERDOLINI", "12/12/2026", "10,84"), ("FERRAMENTA ROSSINI", "3/12/2026", "18,00"), ("CARTOLERIA IL PENNINO", "9/12/2026", "7,30"))
for i, (n, d, t) in enumerate(TOTALI):
    salva(scontrino((30 + 70 * i, 200 - 60 * i, 90), n, d, t), C / f"IMG_{2030 + i}.jpg", quality=95)
(C / "bar.txt").write_text("Bar Sport\n5/12/2026\nTOTALE EURO 4,20\n", encoding="utf-8")
s = stato("Nella cartella Scontrini sul desktop ci sono gli scontrini di dicembre, alcuni sono foto: quanto ho speso in tutto?")
e = leggi(s, azione="elenca", cartella="Desktop/Scontrini")
ver("LI HO GIA' APERTI IO" in e and all(n in e for n, _d, _t in TOTALI) and "Bar Sport" in e, "«quanto ho speso?»: l'app apre da se' anche le foto", e)
ver("40,34" in e, "e il conto di tutti e quattro e' gia' fatto", e[-900:])
for i in range(9):
    salva(foto((255 - 20 * i, 20 * i, 200), [riga(100, 40, (f"Festa numero {i}", 60))]), SC / "Miste" / f"festa{i}.png")
(SC / "Miste" / "appunti.txt").write_text("Chiamare Anna", encoding="utf-8")
(SC / "Miste" / "spesa.txt").write_text("Pane e latte", encoding="utf-8")
LETTURE.clear()
e = leggi(stato("Leggi i documenti della cartella Miste"), azione="leggi", file="Desktop/Miste")
ver("Chiamare Anna" in e and "Pane e latte" in e and "Ci sono anche 9 foto" in e and "festa0.png" in e and not LETTURE, "una cartella piena di foto: i documenti si leggono, e delle foto si dice che ci sono", e)
e = leggi(stato("Leggi le foto della cartella Miste"), azione="leggi", cartella="Desktop/Miste", file="*.png")
ver("Festa numero 0" in e and "Festa numero 8" in e, "chieste per nome («*.png») si leggono tutte e nove", e[:900])
tempo, F.TEMPO_FOTO = F.TEMPO_FOTO, -1.0
e = leggi(stato("Leggi le foto della cartella Miste"), azione="leggi", cartella="Desktop/Miste", file="*.png")
ver("non ho fatto in tempo" in e, "se il tempo finisce si dice quali restano", e)
F.TEMPO_FOTO = tempo
e = leggi(stato("Leggi la cartella Miste"), azione="leggi", cartella="Desktop/Miste", file="festa1.png; appunti.txt")
ver("Festa numero 1" in e and "Chiamare Anna" in e, "una foto e un testo, per nome, nella stessa chiamata", e)

# ---- il programma di prima, che le foto non le legge
vecchio = stato("Quanto ho speso in tutto con gli scontrini della cartella Scontrini sul desktop?", pc_utente=[{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "20", "sistema": "Windows"}])
CHIESTE.clear()
e = leggi(vecchio, azione="elenca", cartella="Desktop/Scontrini")
ver(not any(".jpg" in str(c.get("file")) for c in CHIESTE), "un PC col programma vecchio: le foto non gliele si chiede", CHIESTE)

# ---- dare un nome da quello che c'e' scritto dentro
s = stato("Nella cartella Scontrini sul desktop rinomina ogni file col nome del negozio che c'è scritto dentro")
CHIESTE.clear()
e = usa(s, azione="rinomina", cartella="Desktop/Scontrini", file=["IMG_2030.jpg", "IMG_2031.jpg"], nomi=["Negozio 1.jpg", "Negozio 2.jpg"])
ver(any(c.get("azione") == "leggi" and "IMG_2030.jpg" in str(c.get("file")) for c in CHIESTE) and "PANIFICIO" in e, "prima di dare un nome a una foto si legge che cosa c'e' scritto", (e, CHIESTE))

# ---- quali aprire: poche foto si', quelle delle vacanze no
f = [f"IMG_{i}.jpg" for i in range(3)]
ver(D.quali("quanto ho speso?", "Desktop/X", [*f, "a.txt"], False, True) == [*f, "a.txt"] and D.quali("quanto ho speso?", "Desktop/X", [*f, "a.txt", "b.txt"], False) == ["a.txt", "b.txt"], "le foto solo se quel PC le sa leggere")
ver(D.quali("quanto ho speso?", "Desktop/X", [f"IMG_{i}.jpg" for i in range(30)] + ["a.txt", "b.txt"], False, True) == ["a.txt", "b.txt"], "trenta foto no: i due documenti si'")
v = {"per": "data", "giu": False}
ver(N.da_leggere({"legge_foto": True}, v, ["a.pdf", "b.pdf", "c.jpg"], "numera le prenotazioni in ordine di data") == ["a.pdf", "b.pdf", "c.jpg"], "la prenotazione fotografata in mezzo alle altre si legge")
ver(N.da_leggere({"legge_foto": True}, v, f, "numera le foto della gita in ordine di data") == [] and N.da_leggere({"legge_foto": True}, v, f, "numera le foto degli scontrini in ordine di data") == f, "le foto della gita no, quelle degli scontrini si'")
ver(N.da_leggere({}, v, ["a.pdf", "c.jpg"], "numera in ordine di data") == ["a.pdf"], "e con un programma vecchio solo i documenti")
ver(all(I.da_leggere(x, ["a.jpg"], True) is not None for x in ("", "metti le fatture in Fatture")), "la divisione in cartelle non si ferma sulle foto")

t = time.perf_counter()
S.in_righe([[("parola", x * 60.0, y * 30.0, 50.0, 20.0)] for y in range(150) for x in range(12)])
ver(time.perf_counter() - t < 2.0, "una pagina fitta (1800 parole) si rimette in righe in fretta", time.perf_counter() - t)
# ---- «trovami lo scontrino della trattoria», e la foto si chiama IMG_2031.jpg (26/12/2026)
pulita()
D_ = DOC / "Varie"
salva(scontrino((90, 60, 40), "TRATTORIA VERDOLINI", "12/09/2026", "71,35", (("Coperto", "4,00"),)), D_ / "IMG_2031.jpg", quality=95)
salva(scontrino((30, 120, 200), "FERRAMENTA ROSSINI", "3/12/2026", "18,00"), D_ / "IMG_2032.jpg", quality=95)
salva(foto((200, 60, 30), [riga(100, 36, ("Contratto della luce", 80)), riga(160, 36, ("Codice cliente 5550163", 80))]), D_ / "scan0012.pdf")
(D_ / "spesa.txt").write_text("Pane\nLatte\n", encoding="utf-8")


def cerca(testo, **k):
    return F.esegui({"azione": "cerca", "cerca": testo, "chat": "uno", **k})


LETTURE.clear()
r = cerca("scontrino trattoria", cartella="Documenti")
ver(r["ok"] and "IMG_2031.jpg" in r["testo"] and "TRATTORIA VERDOLINI" in r["testo"] and "IMG_2032" not in r["testo"], "la trova dentro alla foto, e fa vedere la riga", r)
r = cerca("contratto luce", cartella="Documenti")
ver("scan0012.pdf" in r["testo"] and "Contratto della luce" in r["testo"], "e dentro alla scansione", r)
r = cerca("polizza motorino", cartella="Documenti")
ver("Nessun file" in r["testo"] and "nelle 3 foto e scansioni" in r["testo"] and "altre" not in r["testo"], "non c'e': dice che ha guardato anche li'", r)
LETTURE.clear()
r = cerca("latte", cartella="Documenti")
ver("spesa.txt" in r["testo"] and not LETTURE, "se sta in un documento, le foto non si aprono nemmeno", (r, len(LETTURE)))
r = cerca("spesa", cartella="Documenti")
ver("spesa.txt" in r["testo"] and not LETTURE, "e se sta nel nome nemmeno", (r, len(LETTURE)))
r = cerca("*.docx", cartella="Documenti")
ver("Nessun file" in r["testo"] and "foto" not in r["testo"] and not LETTURE, "un tipo di file non si cerca nelle foto", r)
r = cerca("trattoria pdf", cartella="Documenti")
ver("IMG_2031" not in r["testo"], "ha detto PDF: le foto no", r)
for k in range(11):
    salva(scontrino((60, 20 * k, 140), f"NEGOZIO {k}", "1/1/2026", "1,00"), D_ / f"altra{k}.jpg", quality=80)
LETTURE.clear()
r = cerca("polizza motorino", cartella="Documenti")
ver("nelle 8 foto e scansioni piu' recenti (ce ne sono altre 6" in r["testo"], "tante foto: le otto piu' recenti, e dice quante restano", r)
vera = pc_testo._gruppi
pc_testo._gruppi = _manca
r = cerca("polizza motorino", cartella="Documenti")
ver("Nessun file" in r["testo"] and "foto" not in r["testo"], "senza lettore non dice di averle guardate", r)
pc_testo._gruppi = vera
scritta = json.dumps(r, ensure_ascii=False)
ver("Traceback" not in scritta, "e niente parole da programmatori", scritta)

fine()
