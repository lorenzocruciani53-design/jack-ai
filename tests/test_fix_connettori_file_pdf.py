"""Correzioni ai file e ai link: un PDF scansionato non fa piu' fallire il messaggio (Jack ne guarda le prime pagine
come foto), un PDF in un alfabeto che non sa scrivere diventa un avviso chiaro invece di una fila di «?», le app
online non lasciano in giro le versioni vecchie, i link si leggono senza fermare gli altri e senza poter arrivare
alla rete interna, niente «nologo» nelle immagini anonime. Tutto in memoria e sul PC: nessun servizio vero."""
import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", R2_ACCOUNT_ID="", R2_ENDPOINT="",
                  POLLINATIONS_API_KEY="", STRIPE_SECRET_KEY="", RESEND_API_KEY="", BRAVE_API_KEY="", PIANI_ASSEGNATI="",
                  OPENROUTER_API_KEY="x", DATI_LOCALI_DIR=tempfile.mkdtemp())
import asyncio, base64, http.server, io, socket, threading, time, zlib
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from app import allegati, attachments, config, documenti, generatore, immagini, media, pubblicate, users, webpage
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702

assert not config.SUPABASE_URL and not config.SERVER_PUBBLICO, "il test non deve mai usare i servizi veri"

ok = True


def ver(cond, m, *extra):
    global ok
    print(("OK   " if cond else "FAIL ") + m, *([] if cond else extra), flush=True)
    ok &= bool(cond)


run = asyncio.run


def foglio(numero: int, lato=(620, 877)) -> Image.Image:
    img = Image.new("RGB", lato, "white")
    penna = ImageDraw.Draw(img)
    for riga in range(30):
        penna.text((40, 40 + riga * 26), f"Pagina {numero}, riga {riga}: testo scritto a macchina", fill="black")
    return img


def in_pdf(fogli: list) -> bytes:
    uscita = io.BytesIO()
    fogli[0].save(uscita, "PDF", save_all=True, append_images=fogli[1:])
    return uscita.getvalue()


def scansione(pagine: int) -> bytes:
    """Un PDF fatto di sole immagini, come esce da uno scanner."""
    return in_pdf([foglio(i + 1) for i in range(pagine)])


def una_pagina(pezzi: list) -> bytes:
    """Piu' figure sulla stessa pagina di un PDF."""
    scrittore = PdfWriter()
    scrittore.add_page(PdfReader(io.BytesIO(in_pdf([pezzi[0]]))).pages[0])
    for pezzo in pezzi[1:]:
        scrittore.pages[0].merge_page(PdfReader(io.BytesIO(in_pdf([pezzo]))).pages[0])
    uscita = io.BytesIO()
    scrittore.write(uscita)
    return uscita.getvalue()


def a_mano(figura: Image.Image, maschera: Image.Image | None = None, illeggibile: tuple | None = None, tratti: int = 0) -> bytes:
    """Un PDF scritto a mano, di una pagina: una figura a colori senza la compressione delle foto e, se c'e', la
    sua maschera (dove la maschera e' bianca la figura si vede, dove e' nera resta il foglio). «illeggibile» mette
    sulla pagina una seconda figura di quella misura, in un formato che il lettore non sa aprire; «tratti» ci
    disegna sopra tanti segni di penna."""
    lato, alto = figura.size

    def flusso(scheda: str, dati: bytes) -> bytes:
        return f"<< {scheda} /Length {len(dati)} >>\nstream\n".encode() + dati + b"\nendstream"

    oggetti = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {lato} {alto}] /Resources << /XObject << /Im0 4 0 R"
                + ("" if illeggibile is None else " /Im1 6 0 R") + " >> >> /Contents 5 0 R >>").encode(),
               flusso(f"/Type /XObject /Subtype /Image /Width {lato} /Height {alto} /ColorSpace /DeviceRGB /BitsPerComponent 8 "
                      "/Filter /FlateDecode" + ("" if maschera is None else " /SMask 6 0 R"), zlib.compress(figura.convert("RGB").tobytes())),
               flusso("", (f"q {lato} 0 0 {alto} 0 0 cm /Im0 Do Q\n" + "10 10 m 90 40 l S\n" * tratti).encode())]
    if maschera is not None:
        oggetti.append(flusso(f"/Type /XObject /Subtype /Image /Width {maschera.size[0]} /Height {maschera.size[1]} "
                              "/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode",
                              zlib.compress(maschera.convert("L").tobytes())))
    elif illeggibile is not None:
        oggetti.append(flusso(f"/Type /XObject /Subtype /Image /Width {illeggibile[0]} /Height {illeggibile[1]} "
                              "/ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /JBIG2Decode", b"dati che nessuno sa aprire"))
    uscita, posizioni = bytearray(b"%PDF-1.4\n"), []
    for numero, corpo in enumerate(oggetti, 1):
        posizioni.append(len(uscita))
        uscita += b"%d 0 obj\n" % numero + corpo + b"\nendobj\n"
    indice = len(uscita)
    uscita += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1)
    for posizione in posizioni:
        uscita += b"%010d 00000 n \n" % posizione
    uscita += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, indice)
    return bytes(uscita)


def apri(dati: bytes) -> Image.Image:
    return Image.open(io.BytesIO(dati)).convert("RGB")


def scuro(img: Image.Image, x: int, y: int) -> bool:
    return sum(img.getpixel((x, y))) < 200


# ================================================================ 1. Le pagine di un PDF scansionato, come immagini
SCAN3 = scansione(3)
try:
    attachments.testo_pdf(SCAN3)
    ver(False, "una scansione non ha testo")
except attachments.PdfSenzaTesto as exc:
    ver(isinstance(exc, attachments.AttachmentError), "una scansione si riconosce (PdfSenzaTesto)")
try:
    attachments.testo_pdf(b"%PDF-1.4 rotto")
    ver(False, "un PDF rotto e' un errore")
except attachments.PdfSenzaTesto:
    ver(False, "un PDF rotto non e' una scansione")
except attachments.AttachmentError:
    ver(True, "un PDF rotto resta un errore normale, non una scansione")

pagine = attachments.immagini_pdf(SCAN3)
ver(len(pagine) == 3 and all(t == "image/jpeg" and d[:2] == b"\xff\xd8" for d, t in pagine) and apri(pagine[0][0]).size == (620, 877),
    "le pagine escono come foto JPEG, una per pagina", len(pagine))
ver(len(attachments.immagini_pdf(scansione(7))) == attachments.PAGINE_SCANSIONE == 4, "di un PDF lungo solo le prime quattro")
ver(len(attachments.immagini_pdf(SCAN3, 2)) == 2 and len(attachments.immagini_pdf(SCAN3, 0)) == 1, "si puo' chiederne meno")
ver(attachments.immagini_pdf(b"%PDF-1.4 rotto") == [] and attachments.immagini_pdf(b"") == [], "PDF rotto o vuoto: nessuna pagina, nessun errore")
ver(attachments.immagini_pdf(in_pdf([Image.new("RGB", (20, 20), "white")])) == [], "un bollino non e' una pagina scansionata")

# Foglio messo di traverso nello scanner: la pagina arriva dritta come la mostra il lettore di PDF.
fascia = Image.new("RGB", (600, 800), "white")
ImageDraw.Draw(fascia).rectangle([0, 0, 600, 200], fill="black")  # una fascia nera in alto
ImageDraw.Draw(fascia).text((40, 400), "testo per pesare abbastanza " * 3, fill="black")
for riga in range(25):
    ImageDraw.Draw(fascia).text((40, 300 + riga * 18), f"riga {riga} della pagina girata, con abbastanza segni", fill="black")
dritto = in_pdf([fascia])
img = apri(attachments.immagini_pdf(dritto)[0][0])
ver(img.size == (600, 800) and scuro(img, 300, 50) and not scuro(img, 300, 750), "pagina dritta: resta com'e'")
scrittore = PdfWriter()
pagina = PdfReader(io.BytesIO(dritto)).pages[0]
pagina.rotate(90)
scrittore.add_page(pagina)
girato = io.BytesIO()
scrittore.write(girato)
img = apri(attachments.immagini_pdf(girato.getvalue())[0][0])
ver(img.size == (800, 600) and scuro(img, 750, 300) and not scuro(img, 50, 300), "pagina girata di 90 gradi: l'alto finisce a destra, come nel lettore",
    img.size)

# In bianco e nero (fax, scanner d'ufficio) e da un file su disco (quelli grandi presi dall'archivio).
bn = in_pdf([foglio(1).convert("1"), foglio(2).convert("1")])
pagine = attachments.immagini_pdf(bn)
ver(len(pagine) == 2 and apri(pagine[0][0]).size == (620, 877), "scansione in bianco e nero: convertita in JPEG")
# Un foglio in bianco e nero con sopra un logo a colori: il logo pesa di piu', ma la pagina e' il foglio.
logo = Image.effect_noise((200, 200), 90).convert("RGB")
col_logo = una_pagina([foglio(1, (1240, 1754)).convert("1"), logo])
figure = list(PdfReader(io.BytesIO(col_logo)).pages[0].images)
pagine = attachments.immagini_pdf(col_logo)
ver(len(figure) == 2 and len(pagine) == 1 and apri(pagine[0][0]).size == (1240, 1754)
    and max(figure, key=lambda f: len(f.data)).image.size == (200, 200), "foglio con un logo sopra: Jack guarda il foglio, non il logo",
    [(f.image.size, len(f.data)) for f in figure])
# Una pagina fatta di piu' pezzi grandi (un documento «stampato su PDF» esce a strisce): un pezzo solo non e' la
# pagina, e Jack non lo spaccia per tale (dira' che le pagine non le vede).
intero = foglio(1, (1240, 1754))
strisce = una_pagina([intero.crop((0, y, 1240, min(1754, y + 220))) for y in range(0, 1754, 220)])
ver(len(PdfReader(io.BytesIO(strisce)).pages[0].images) == 8 and attachments.immagini_pdf(strisce) == [],
    "pagina fatta a strisce: una striscia non passa per la pagina intera")
ver(attachments.immagini_pdf(una_pagina([foglio(1), foglio(2)])) == [], "due fogli sulla stessa pagina: nemmeno uno dei due")
# Pagina «a strati» (il PDF compatto degli scanner d'ufficio): il colore in una figura, la forma delle lettere nella
# sua maschera. Le lettere vanno sul foglio bianco; se gli strati hanno misure diverse la pagina vera non si sa.
nero = Image.new("RGB", (620, 877), (15, 15, 15))
lettere = Image.new("L", (620, 877), 0)
ImageDraw.Draw(lettere).rectangle([100, 100, 500, 160], fill=255)
pagine = attachments.immagini_pdf(a_mano(nero, lettere))
img = apri(pagine[0][0]) if pagine else Image.new("RGB", (1, 1))
ver(img.size == (620, 877) and scuro(img, 300, 130) and not scuro(img, 300, 500),
    "pagina a strati: le lettere scure sul foglio bianco (non un foglio tutto nero)", img.size)
pagine = attachments.immagini_pdf(a_mano(nero, lettere.resize((1240, 1754))))
img = apri(pagine[0][0]) if pagine else None  # un lettore piu' nuovo potrebbe saper unire anche questi: va bene uguale
ver(img is None or (scuro(img, 300, 130) and not scuro(img, 300, 500)),
    "strati di misure diverse: o la pagina vera o niente, mai lo strato scuro da solo")
# Una figura in un formato che il lettore non apre: se e' un timbro non ferma la pagina; se e' grande come la pagina
# (lo strato con le lettere) la pagina vera non si sa, e non si mostra lo sfondo da solo.
col_timbro = a_mano(foglio(1), illeggibile=(300, 300))
try:
    list(PdfReader(io.BytesIO(col_timbro)).pages[0].images)
    non_si_apre = False  # su questo computer il lettore sa aprire anche quella: le due prove sotto valgono meno
except Exception:  # noqa: BLE001
    non_si_apre = True
ver(len(attachments.immagini_pdf(col_timbro)) == 1, "un timbro che non si apre non fa perdere la pagina", non_si_apre)
ver(not non_si_apre or attachments.immagini_pdf(a_mano(foglio(1), illeggibile=(1240, 1754))) == [],
    "uno strato grande che non si apre: non si mostra il resto come se fosse la pagina")
# Appunti scritti a mano sul tablet con una foto incollata, o un volantino col testo trasformato in curve: la pagina
# e' fatta di tratti, la figura da sola non la mostra. Una firma o due segni sopra una scansione invece non contano.
ver(attachments.immagini_pdf(a_mano(foglio(1), tratti=3000)) == [] and len(attachments.immagini_pdf(a_mano(foglio(1), tratti=40))) == 1,
    "pagina disegnata a tratti: la figura che contiene non passa per la pagina (una scansione firmata si')")
# Colori da stampa (CMYK) o senza la compressione delle foto: ai modelli arriva sempre un JPEG normale.
for nome, pdf in (("colori da stampa", in_pdf([foglio(1).convert("CMYK")])), ("colori senza perdita", a_mano(foglio(1)))):
    pagine = attachments.immagini_pdf(pdf)
    vista = Image.open(io.BytesIO(pagine[0][0])) if pagine else Image.new("1", (1, 1))
    ver(vista.format == "JPEG" and vista.mode == "RGB" and vista.size == (620, 877), f"pagina con {nome}: diventa un JPEG normale",
        (vista.format, vista.mode, vista.size))
ver(not scuro(vista.convert("RGB"), 10, 10) and scuro(apri(attachments.immagini_pdf(a_mano(nero))[0][0]), 10, 10),
    "e i colori restano quelli della pagina")
# Scansione molto fitta (A4 a 600 punti): si lavora rimpicciolita, in fretta.
fitto = Image.new("1", (4960, 7016), 1)
ImageDraw.Draw(fitto).rectangle([400, 400, 4500, 900], fill=0)
inizio = time.perf_counter()
pagine = attachments.immagini_pdf(in_pdf([fitto]))
ver(len(pagine) == 1 and max(apri(pagine[0][0]).size) == attachments.LATO_PAGINA and time.perf_counter() - inizio < 10,
    "scansione molto fitta: esce a una misura ragionevole, in poco tempo", time.perf_counter() - inizio)
su_disco = pathlib.Path(tempfile.mkdtemp()) / "scansione.pdf"
su_disco.write_bytes(SCAN3)
ver(len(attachments.immagini_pdf(str(su_disco))) == 3, "si legge anche da un file su disco")
vero_limite = attachments.PIXEL_SCANSIONE
attachments.PIXEL_SCANSIONE = 1000
ver(attachments.immagini_pdf(SCAN3) == [], "una figura enorme non si apre nemmeno (la memoria del server e' salva)")
attachments.PIXEL_SCANSIONE = 1_000_000  # il foglio di prova ha 543.740 punti
ver(len(attachments.immagini_pdf(scansione(1))) == 1 and attachments.immagini_pdf(a_mano(foglio(1))) == [],
    "a colori senza la compressione delle foto pesa il triplo in memoria: il limite e' un terzo")
ver(attachments.immagini_pdf(una_pagina([foglio(1, (900, 1000)), Image.effect_noise((400, 400), 90).convert("RGB")])) == [],
    "conta anche la somma delle figure della pagina, non solo la piu' grande")
attachments.PIXEL_SCANSIONE = vero_limite
vere_figure, attachments.FIGURE_PAGINA = attachments.FIGURE_PAGINA, 1
ver(attachments.immagini_pdf(col_logo) == [], "una pagina con troppe figure non e' una scansione: non se ne apre nessuna")
attachments.FIGURE_PAGINA = vere_figure
ver(len(attachments.immagini_pdf(col_logo)) == 1 and len(attachments.immagini_pdf(a_mano(foglio(1)))) == 1,
    "coi limiti veri le stesse pagine si vedono")


# Una figura enorme nascosta dove le misure non si guardavano: in pochi KB riempiva la memoria del server.
def pdf_grezzo(risorse: str, istruzioni: bytes, altri: list) -> bytes:
    """Un PDF di una pagina scritto a mano: gli oggetti in piu' partono dal numero 5."""
    def flusso(scheda: str, dati: bytes) -> bytes:
        return f"<< {scheda} /Length {len(dati)} >>\nstream\n".encode() + dati + b"\nendstream"

    oggetti = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << {risorse} >> /Contents 4 0 R >>".encode(),
               flusso("", istruzioni)] + [flusso(scheda, dati) for scheda, dati in altri]
    uscita, posizioni = bytearray(b"%PDF-1.4\n"), []
    for numero, corpo in enumerate(oggetti, 1):
        posizioni.append(len(uscita))
        uscita += b"%d 0 obj\n" % numero + corpo + b"\nendobj\n"
    indice = len(uscita)
    uscita += b"xref\n0 %d\n0000000000 65535 f \n" % (len(oggetti) + 1)
    uscita += b"".join(b"%010d 00000 n \n" % p for p in posizioni)
    uscita += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(oggetti) + 1, indice)
    return bytes(uscita)


LATO_ENORME = 7000  # 49 milioni di punti: oltre il limite, ma compressa sta in pochi KB
ENORME = ("/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /FlateDecode"
          % (LATO_ENORME, LATO_ENORME), zlib.compress(b"\xff" * (LATO_ENORME // 8 * LATO_ENORME), 9))
METTI = b"q 595 0 0 842 0 0 cm /Im0 Do Q"
MODULO = "/Type /XObject /Subtype /Form /BBox [0 0 1 1] /Resources << /XObject << /Im0 5 0 R >> >>"
PICCOLA = zlib.compress(foglio(1).convert("L").tobytes())
nascoste = {
    "dentro un modulo": pdf_grezzo("/XObject << /Fm0 6 0 R >>", b"q 595 0 0 842 0 0 cm /Fm0 Do Q", [ENORME, (MODULO, b"/Im0 Do")]),
    "accanto a una voce che non e' una figura": pdf_grezzo("/XObject << /Aa 7 /Im0 5 0 R >>", METTI, [ENORME]),
    "come maschera di una figura piccola": pdf_grezzo(
        "/XObject << /Im0 6 0 R >>", METTI,
        [ENORME, ("/Type /XObject /Subtype /Image /Width 620 /Height 877 /ColorSpace /DeviceGray /BitsPerComponent 8 "
                  "/Filter /FlateDecode /SMask 5 0 R", PICCOLA)]),
    "scritta dentro le istruzioni della pagina": pdf_grezzo(
        "", b"q 595 0 0 842 0 0 cm\nBI /W %d /H %d /CS /G /BPC 1 /F /Fl ID " % (LATO_ENORME, LATO_ENORME) + ENORME[1] + b"\nEI Q", []),
}
aperte, vero_punti = [], attachments._punti
attachments._punti = lambda figura: (aperte.append(1), vero_punti(figura))[1]
for dove, pdf in nascoste.items():
    aperte.clear()
    ver(len(pdf) < 60_000 and attachments.immagini_pdf(pdf) == [] and not aperte, f"figura enorme {dove}: non si apre", len(aperte))
attachments._punti = vero_punti
nel_modulo = pdf_grezzo("/XObject << /Fm0 6 0 R >>", b"q 595 0 0 842 0 0 cm /Fm0 Do Q", [
    ("/Type /XObject /Subtype /Image /Width 620 /Height 877 /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode", PICCOLA),
    (MODULO, b"/Im0 Do")])
pagine = attachments.immagini_pdf(nel_modulo)
ver(len(pagine) == 1 and apri(pagine[0][0]).size == (620, 877), "una scansione normale dentro un modulo si vede ancora")

# ================================================================ 2. In chat: il messaggio non fallisce piu'
users.registra("pina", "pina@esempio.it", "password-123", confermata=True)


class Caricato:
    def __init__(self, nome: str, dati: bytes, tipo: str):
        self.filename, self._dati, self.content_type = nome, dati, tipo

    async def read(self) -> bytes:
        return self._dati


def jpeg(colore: str) -> bytes:
    uscita = io.BytesIO()
    Image.new("RGB", (400, 300), colore).save(uscita, "JPEG")
    return uscita.getvalue()


detto: list[str] = []
letti = run(allegati.leggi("pina", [Caricato("bolletta.pdf", SCAN3, "application/pdf")], [], detto.append, "quanto devo pagare?"))
ver(len(letti.foto) == 3 and all(t == "image/jpeg" for _, t in letti.foto), "PDF scansionato: le tre pagine vanno a Jack come foto", len(letti.foto))
ver(len(letti.pezzi) == 1 and "scansione" in letti.pezzi[0] and "le sue prime 3 pagine" in letti.pezzi[0] and "bolletta.pdf" in letti.pezzi[0],
    "e Jack sa che cosa sta guardando", letti.pezzi)
ver(letti.contati == 1 and len(letti.marcatori) == 1 and any("Guardo le pagine di «bolletta.pdf»" in d for d in detto),
    "il file resta nel messaggio, e l'utente vede che Jack guarda le pagine", detto)

letti = run(allegati.leggi("pina", [Caricato("lungo.pdf", scansione(7), "application/pdf")], [], lambda t: None, ""))
ver(len(letti.foto) == 4 and "le sue prime 4 pagine" in letti.pezzi[0] and "solo l'inizio" in letti.pezzi[0],
    "scansione lunga: quattro pagine, e Jack dice che ha visto solo l'inizio", letti.pezzi)
letti = run(allegati.leggi("pina", [Caricato("una.pdf", scansione(1), "application/pdf")], [], lambda t: None, ""))
ver(len(letti.foto) == 1 and "la sua prima pagina" in letti.pezzi[0], "una pagina sola: frase al singolare", letti.pezzi)

# Insieme alle foto dell'utente non si passa il numero che il modello vede una per una (5): oltre diventerebbero
# fogli piccoli, e una pagina scritta non si leggerebbe piu'.
tre_foto = [Caricato(f"foto{i}.jpg", jpeg(c), "image/jpeg") for i, c in enumerate(("red", "green", "blue"))]
letti = run(allegati.leggi("pina", tre_foto + [Caricato("scan.pdf", scansione(4), "application/pdf")], [], lambda t: None, ""))
ver(len(letti.foto) == immagini.MAX_IMMAGINI == 5 and "le sue prime 2 pagine" in letti.pezzi[0]
    and len(immagini.fogli(letti.foto)) == 5, "3 foto + scansione: due pagine, e tutto resta leggibile", len(letti.foto), letti.pezzi)
cinque_foto = tre_foto + [Caricato("foto3.jpg", jpeg("white"), "image/jpeg"), Caricato("foto4.jpg", jpeg("black"), "image/jpeg")]
letti = run(allegati.leggi("pina", cinque_foto + [Caricato("scan.pdf", SCAN3, "application/pdf")], [], lambda t: None, ""))
ver(len(letti.foto) == 5 and "le sue pagine qui non le vedi" in letti.pezzi[0] and "come foto" in letti.pezzi[0],
    "5 foto + scansione: le foto non si peggiorano, e Jack chiede le pagine come foto", len(letti.foto), letti.pezzi)
due = [Caricato("a.pdf", SCAN3, "application/pdf"), Caricato("b.pdf", SCAN3, "application/pdf")]
letti = run(allegati.leggi("pina", due, [], lambda t: None, ""))
ver(len(letti.foto) == 5 and "prime 3 pagine" in letti.pezzi[0] and "prime 2 pagine" in letti.pezzi[1], "due scansioni: si dividono il posto",
    len(letti.foto), letti.pezzi)

# Una scansione che non si riesce ad aprire: avviso, non errore. E gli altri allegati si leggono lo stesso.
vere_pagine = attachments.immagini_pdf
attachments.immagini_pdf = lambda sorgente, massimo=4: []
CONTRATTO = documenti.crea("pdf", "Contratto", [{"titolo": "Affitto", "testo": "Il canone mensile è di 750 euro."}])[1]
misti = [Caricato("scan.pdf", SCAN3, "application/pdf"), Caricato("contratto.pdf", CONTRATTO, "application/pdf"),
         Caricato("vecchio.doc", b"\xd0\xcf\x11\xe0" + b"\0" * 600, "application/msword"), Caricato("conti.xls", b"\xd0\xcf\x11\xe0" + b"\0" * 600, ""),
         Caricato("dati.bin", b"\0\1\2" * 200, "application/octet-stream")]
letti = run(allegati.leggi("pina", misti, [], lambda t: None, ""))
attachments.immagini_pdf = vere_pagine
ver(not letti.foto and "le sue pagine qui non le vedi" in letti.pezzi[0], "pagine che non si aprono: Jack lo dice, il messaggio parte", letti.pezzi[0])
ver("750 euro" in letti.pezzi[1], "il PDF col testo accanto alla scansione si legge", letti.pezzi[1][:200])
ver("formato che non sai aprire" in letti.pezzi[2] and "Word (.docx)" in letti.pezzi[2] and "PDF" in letti.pezzi[2],
    "un .doc vecchio: Jack sa dire come farselo rimandare", letti.pezzi[2])
ver("Excel (.xlsx)" in letti.pezzi[3] and "tipo non riconosciuto" in letti.pezzi[4], "un .xls vecchio pure; un file qualunque resta com'era", letti.pezzi[3:])
ver("PowerPoint (.pptx)" in allegati._nota_non_letto("Lezione.PPT") and "non riconosciuto" in allegati._nota_non_letto("chiave.key"),
    "il consiglio guarda l'estensione, senza fare caso alle maiuscole")
try:
    run(allegati.leggi("pina", [Caricato("rotto.pdf", b"%PDF-1.4 rotto", "application/pdf")], [], lambda t: None, ""))
    ver(False, "un PDF rovinato resta un errore")
except allegati.ErroreAllegati as exc:
    ver("PDF" in str(exc), "un PDF rovinato resta un errore chiaro, come prima", str(exc))

# ================================================================ 3. PDF creati da Jack: niente piu' file di «?»
def testo_di(dati: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(dati)).pages)


def crea_pdf(titolo, sezioni=None, tabella=None) -> str:
    try:
        return testo_di(documenti.crea("pdf", titolo, sezioni, None, tabella)[1])
    except ValueError as exc:
        return "NO: " + str(exc)


t = crea_pdf("Perché l'estate è più calda", [{"titolo": "Già", "testo": "Così è: 12 € al kg — «virgolette» “alte”… • punto\nCittà, caffè, più, giù."}],
             [["Voce", "Prezzo"], ["Caffè", "1,20 €"]])
ver("Perché l'estate è più calda" in t and "12 € al kg" in t and "«virgolette»" in t and "Caffè 1,20 €" in t and "?" not in t,
    "italiano con accenti, euro e virgolette: come prima", t)
t = crea_pdf("Año nuevo", [{"titolo": "", "testo": "El niño comió. Straße, Übung, schön. Français: œuvre, garçon, où, Noël, crème brûlée. Š ž Ÿ"}])
ver("niño" in t and "Straße" in t and "œuvre" in t and "brûlée" in t and "?" not in t, "spagnolo, tedesco e francese si scrivono per intero", t)
t = crea_pdf("Piano → viaggio ✈️", [{"titolo": "✅ Fatto", "testo": "Dvořák a Łódź ≥ 3 volte 👍 bene.\nCarə tuttə, H₂O, 10 μm, fine 😀"}])
ver("Piano -> viaggio" in t and "v Fatto" in t and "Dvorák a Lódz >= 3 volte bene." in t and "H2O, 10 µm, fine" in t and "?" not in t,
    "frecce, spunte, faccine e qualche nome straniero: niente «?» nel file", t)
for lingua, titolo, testo in (
        ("russo", "Привет", "Все люди рождаются свободными и равными в своем достоинстве и правах."),
        ("cinese", "你好", "人人生而自由，在尊严和权利上一律平等。"),
        ("arabo", "مرحبا", "يولد جميع الناس أحراراً متساوين في الكرامة والحقوق."),
        ("greco", "Γειά σου", "Όλοι οι άνθρωποι γεννιούνται ελεύθεροι και ίσοι στην αξιοπρέπεια και τα δικαιώματα."),
        ("polacco", "Dzień dobry", "Zażółć gęślą jaźń. Wszyscy ludzie rodzą się wolni i równi pod względem swej godności."),
        ("turco", "Merhaba", "Bugün hava çok güzel, İstanbul'da güneş var. Şimdi çay içiyoruz ve ağaçların altında oturuyoruz."),
        ("vietnamita", "Xin chào", "Tất cả mọi người sinh ra đều được tự do và bình đẳng về nhân phẩm và quyền lợi.")):
    t = crea_pdf(titolo, [{"titolo": "", "testo": testo}])
    ver(t.startswith("NO: ") and "formato word" in t and "Non riprovare in PDF" in t, f"PDF in {lingua}: rifiutato con il consiglio di farlo in Word", t[:160])
t = crea_pdf("Elenco", None, [["Nome", "Città"], ["Иван", "Москва"], ["Anna", "Roma"]])
ver(t.startswith("NO: ") and "word" in t, "anche una tabella in cirillico", t[:120])
t = crea_pdf("Fisica", [{"titolo": "Angoli", "testo": "L'angolo α misura 30 gradi e il coefficiente di attrito vale 0,3. Il corpo scende lungo il piano."}])
ver(t.startswith("NO: ") and "«α»" in t and "lettere latine" in t and "Non riprovare" not in t,
    "una lettera greca in un testo italiano: Jack sa come riscriverla e riprovare", t[:200])
lungo = "La musica di Dvořák e di Janáček si ascolta spesso a Łódź e a Kraków. " + "Il concerto è piaciuto a tutti i presenti in sala. " * 12
t = crea_pdf("Musica", [{"titolo": "", "testo": lungo}])
ver("Dvorák" in t and "Janácek" in t and "Lódz" in t and "?" not in t, "pochi nomi stranieri in un testo lungo: si scrivono senza quei segni", t[:160])
for formato, nome in (("word", "Word"), ("excel", "Excel")):
    try:
        dati = documenti.crea(formato, "Привет", [{"titolo": "Раздел", "testo": "Все люди рождаются свободными."}],
                              [{"nome": "Лист", "righe": [["Имя", "Город"], ["Иван", "Москва"]]}])[1]
        ver(dati[:2] == b"PK" and len(dati) > 2000, f"{nome} in russo: si crea come sempre")
    except ValueError as exc:
        ver(False, f"{nome} in russo doveva riuscire", str(exc))
inizio = time.perf_counter()
documenti.crea("pdf", "Lungo", [{"titolo": "Capitolo", "testo": "Parola più lunga del solito, perché sì. " * 5000}])
ver(time.perf_counter() - inizio < 5, "un PDF di 200.000 caratteri si crea in fretta come prima", time.perf_counter() - inizio)

# ================================================================ 4. Immagini anonime: niente «nologo»
url = generatore._url_classico("un gatto, olio su tela", 768, 512, 7)
ver("nologo" not in url and "width=768" in url and "height=512" in url and "seed=7" in url and "model=flux" in url,
    "immagini senza chiave: il logo del servizio non si chiede piu' di toglierlo", url)

# ================================================================ 5. App online: le versioni vecchie non restano
users.registra("lia", "lia@esempio.it", "password-456", confermata=True)
PAGINA = "<!DOCTYPE html><html><body><h1>Tris</h1></body></html>"
a = pubblicate.pubblica("lia", "Tris", PAGINA)
file1 = pubblicate._indice()[a["id"]]["f"]
pubblicate.pubblica("lia", "Tris", PAGINA.replace("Tris", "Tris 2"), a["id"])
file2 = pubblicate._indice()[a["id"]]["f"]
ver(file1 != file2 and media.ottieni_media(file1) is None and b"Tris 2" in pubblicate.leggi(a["id"])[1],
    "app aggiornata: la pagina di prima viene cancellata, quella nuova si apre")
pubblicate.pubblica("lia", "Tris", PAGINA.replace("Tris", "Tris 2"), a["id"])
ver(b"Tris 2" in (pubblicate.leggi(a["id"]) or ("", b""))[1], "ripubblicata uguale: si apre ancora")
file3 = pubblicate._indice()[a["id"]]["f"]
ver(pubblicate.ritira("lia", a["id"]) and media.ottieni_media(file3) is None and pubblicate.leggi(a["id"]) is None,
    "app ritirata: via il link e anche la pagina")

# L'indice non si scrive (database giu'): la pagina appena salvata non resta li' per niente.
salvate: list[str] = []
vero_salva, vero_scrivi = media.salva_media, pubblicate._scrivi


def salva_e_ricorda(*argomenti):
    salvate.append(vero_salva(*argomenti))
    return salvate[-1]


def scrivi_rotto(funzione):
    raise RuntimeError("database giu'")


media.salva_media, pubblicate._scrivi = salva_e_ricorda, scrivi_rotto
try:
    pubblicate.pubblica("lia", "Persa", PAGINA)
    ver(False, "doveva dare errore")
except RuntimeError:
    ver(media.ottieni_media(salvate[-1].rsplit("/", 1)[-1]) is None, "indice non scritto: l'errore esce e la pagina orfana viene tolta")
media.salva_media, pubblicate._scrivi = vero_salva, vero_scrivi

# Cancellare la versione vecchia non riesce: l'app si aggiorna lo stesso.
b = pubblicate.pubblica("lia", "Memo", PAGINA)
vero_elimina = media.elimina_media


def elimina_rotto(*argomenti):
    raise RuntimeError("archivio giu'")


media.elimina_media = elimina_rotto
try:
    pubblicate.pubblica("lia", "Memo", PAGINA.replace("Tris", "Memo"), b["id"])
    ver(b"Memo" in pubblicate.leggi(b["id"])[1] and pubblicate.ritira("lia", b["id"]), "pulizia che fallisce: aggiornare e ritirare funzionano lo stesso")
except Exception as exc:  # noqa: BLE001
    ver(False, "la pulizia non deve far fallire la pubblicazione", repr(exc))
media.elimina_media = vero_elimina

# Chi apre il link proprio mentre l'app viene aggiornata prende la versione nuova, non una pagina di errore.
d = pubblicate.pubblica("lia", "Corsa", PAGINA.replace("Tris", "Corsa"))
vero_indice = pubblicate._indice
giri = [{d["id"]: {"u": "lia", "f": "0" * 32 + ".txt", "t": "Corsa", "c": "", "m": ""}}]
pubblicate._indice = lambda: giri.pop(0) if giri else vero_indice()
letta = pubblicate.leggi(d["id"])
pubblicate._indice = vero_indice
ver(letta is not None and b"Corsa" in letta[1], "link aperto durante l'aggiornamento: si vede la versione nuova", letta)
ver(pubblicate.leggi("non-esiste") is None, "un link inventato resta «non trovato»")

# ================================================================ 6. Link: solo fuori, senza fermare gli altri
ver(not any(webpage._ip_consentito(ip) for ip in ("127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1", "0.0.0.0",
                                                    "::ffff:127.0.0.1", "::ffff:10.0.0.5", "fe80::1%eth0"))
    and all(webpage._ip_consentito(ip) for ip in ("8.8.8.8", "2606:4700:4700::1111", "::ffff:8.8.8.8")),
    "indirizzi interni rifiutati anche scritti in modo furbo (IPv4 dentro IPv6, con la zona)")

PDF_TESTO = documenti.crea("pdf", "Orari", [{"titolo": "Estate", "testo": "La piscina apre alle 9 e chiude alle 19."}])[1]
VISTE: list[tuple[str, str]] = []
PAGINE = {
    "/articolo": (b"<html><head><title>Notizia</title><script>var x = 1;</script></head><body><h1>La notizia del giorno</h1>"
                  b"<p>Il ponte riapre sabato.</p></body></html>", "text/html; charset=utf-8"),
    "/scansione.pdf": (SCAN3, "application/pdf"),
    "/orari.pdf": (PDF_TESTO, "application/pdf"),
    "/rotto.pdf": (b"%PDF-1.4 rotto", "application/pdf"),
    "/solo-js": (b"<html><body><div id='root'></div><script src='/app.js'></script></body></html>", "text/html"),
    "/vuota": (b"<html><body></body></html>", "text/html"),
    "/video": (b"<html><head><link type='application/json+oembed' href='http://interno.finto/oembed'></head>"
               b"<body><p>Il testo sotto il video.</p></body></html>", "text/html"),
}


class Sito(http.server.BaseHTTPRequestHandler):
    def log_message(self, *argomenti):
        pass

    def do_GET(self):
        VISTE.append((self.headers.get("Host", ""), self.path))
        percorso = self.path.split("?")[0]
        if percorso in ("/vai", "/esce"):
            self.send_response(302)
            self.send_header("Location", "/articolo" if percorso == "/vai" else f"http://interno.finto:{PORTA}/articolo")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        corpo, tipo = PAGINE.get(percorso, (b"non c'e'", "text/plain"))
        self.send_response(200 if percorso in PAGINE else 404)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
PORTA = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()

# Un DNS finto: i nomi «.finto» danno gli indirizzi scritti qui, uno per richiesta (l'ultimo resta).
RISPOSTE: dict[str, list[str]] = {}
risolti: list[str] = []
vero_dns = socket.getaddrinfo


def dns_finto(host, port, *argomenti, **altro):
    nome = host.decode("ascii", "ignore") if isinstance(host, bytes) else host  # chi si collega lo passa in byte
    if isinstance(nome, str) and nome.endswith(".finto"):
        risolti.append(nome)
        giro = RISPOSTE[nome]
        ip = giro.pop(0) if len(giro) > 1 else giro[0]
        if ip == "lento":
            time.sleep(0.35)
            ip = "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, int(port or 0)))]
    return vero_dns(host, port, *argomenti, **altro)


def leggi(percorso: str, nome: str = "sito.finto") -> str:
    try:
        return run(webpage.leggi_pagina(f"http://{nome}:{PORTA}{percorso}"))
    except webpage.LetturaLinkError as exc:
        return "NO: " + str(exc)


socket.getaddrinfo = dns_finto
vero_ip = webpage._ip_consentito
try:
    # Il sito di prova e' sul PC: qui fa la parte dell'indirizzo «di fuori». 127.0.0.9 fa la rete interna.
    webpage._ip_consentito = lambda ip: ip == "127.0.0.1"
    RISPOSTE.update({"sito.finto": ["127.0.0.1"], "interno.finto": ["127.0.0.9"]})
    for sul_server in (True, False):
        config.SERVER_PUBBLICO = sul_server
        dove = "sul server" if sul_server else "sul PC di casa"
        VISTE.clear()
        t = leggi("/articolo")
        ver("La notizia del giorno" in t and "ponte riapre sabato" in t and "var x" not in t and VISTE == [(f"sito.finto:{PORTA}", "/articolo")],
            f"{dove}: la pagina si legge, e al sito arriva il suo nome", t, VISTE)
        VISTE.clear()
        t = leggi("/vai")
        ver("ponte riapre sabato" in t and [h for h, _ in VISTE] == [f"sito.finto:{PORTA}"] * 2 and [p for _, p in VISTE] == ["/vai", "/articolo"],
            f"{dove}: un rimando dentro lo stesso sito si segue", t, VISTE)
        VISTE.clear()
        t = leggi("/esce")
        ver(t.startswith("NO: ") and "privato/interno" in t and VISTE == [(f"sito.finto:{PORTA}", "/esce")],
            f"{dove}: un rimando verso la rete interna si ferma prima di partire", t, VISTE)
        ver(leggi("/articolo", "interno.finto").startswith("NO: ") and "privato/interno" in leggi("/articolo", "interno.finto"),
            f"{dove}: un nome che porta nella rete interna non si legge")
        t = leggi("/scansione.pdf")
        ver(t.startswith("NO: ") and "scansione" in t and "allega" in t, f"{dove}: PDF scansionato da un link: Jack sa cosa dire", t)
        ver("piscina apre alle 9" in leggi("/orari.pdf"), f"{dove}: un PDF col testo si legge")
        t = leggi("/rotto.pdf")
        ver(t.startswith("NO: ") and "PDF" in t, f"{dove}: PDF rovinato: errore chiaro", t)
        t = leggi("/solo-js")
        ver(t.startswith("NO: ") and "JavaScript" in t, f"{dove}: pagina che si costruisce da sola: Jack spiega perche' non la legge", t)
        ver(leggi("/vuota") == "NO: la pagina non contiene testo leggibile.", f"{dove}: pagina vuota: come prima")
        ver("Il testo sotto il video." in leggi("/video"), f"{dove}: se la scheda del video non arriva, resta il testo della pagina", leggi("/video"))
        ver(leggi("/non-esiste").startswith("NO: ") and "404" in leggi("/non-esiste"), f"{dove}: pagina che non c'e': errore chiaro")

    # Sul server la connessione va all'indirizzo appena controllato: il nome non si richiede una seconda volta.
    config.SERVER_PUBBLICO = True
    RISPOSTE["gira.finto"] = ["127.0.0.1", "127.0.0.1", "127.0.0.9"]  # dopo i due controlli, il nome porterebbe «dentro»
    risolti.clear()
    VISTE.clear()
    t = leggi("/articolo", "gira.finto")
    ver("ponte riapre sabato" in t and risolti.count("gira.finto") == 2 and VISTE == [(f"gira.finto:{PORTA}", "/articolo")],
        "sul server: ci si collega all'indirizzo controllato, senza chiedere di nuovo il nome", t, risolti, VISTE)
    RISPOSTE["cambia.finto"] = ["127.0.0.1", "127.0.0.9"]  # fuori al primo controllo, dentro un attimo dopo
    VISTE.clear()
    t = leggi("/articolo", "cambia.finto")
    ver(t.startswith("NO: ") and "privato/interno" in t and not VISTE, "sul server: un nome che cambia indirizzo dopo il controllo non passa", t, VISTE)

    # Un nome lento da risolvere non ferma le risposte degli altri.
    RISPOSTE["lento.finto"] = ["lento"]

    async def con_battito() -> tuple[int, str]:
        battiti = 0
        lettura = asyncio.create_task(webpage.leggi_pagina(f"http://lento.finto:{PORTA}/articolo"))
        while not lettura.done():
            await asyncio.sleep(0.02)
            battiti += 1
        return battiti, await lettura
    for sul_server in (True, False):
        config.SERVER_PUBBLICO = sul_server
        battiti, t = run(con_battito())
        ver(battiti >= 8 and "ponte riapre sabato" in t, f"nome lento da risolvere ({'server' if sul_server else 'PC'}): il resto di Jack va avanti", battiti)
finally:
    socket.getaddrinfo = vero_dns
    webpage._ip_consentito = vero_ip
    config.SERVER_PUBBLICO = False
    server.shutdown()

for male in ("ftp://esempio.it/file", "file:///etc/passwd", "http://", "javascript:alert(1)", ""):
    try:
        run(webpage.leggi_pagina(male))
        ver(False, f"link «{male}» doveva essere rifiutato")
    except webpage.LetturaLinkError:
        ver(True, f"link «{male}»: rifiutato con un errore chiaro")

# ================================================================ 7. Dalla chat vera: il messaggio con la scansione arriva a Jack
from fastapi.testclient import TestClient
from app import ai_router, main

visto: dict = {}


async def modello_finto(messages, model, tools):
    ultimo = messages[-1]["content"]
    if isinstance(ultimo, list) and "immagini" not in visto:
        visto["immagini"] = [p["image_url"]["url"] for p in ultimo if p.get("type") == "image_url"]
        visto["testo"] = " ".join(p.get("text", "") for p in ultimo if p.get("type") == "text")
    return {"choices": [{"message": {"role": "assistant", "content": "Devi pagare 84 euro."}}]}


ai_router._chiama_openrouter = modello_finto
web = TestClient(main.app)
web.__enter__()
ver(web.post("/login", data={"username": "pina", "password": "password-123"}).status_code == 200, "accesso di prova")
r = web.post("/api/chat", data={"message": "quanto devo pagare?"}, files=[("file", ("bolletta.pdf", SCAN3, "application/pdf"))])
ver(r.status_code == 200 and r.json().get("reply") == "Devi pagare 84 euro.", "messaggio con un PDF scansionato: Jack risponde (prima dava errore)",
    r.status_code, r.text[:300])
ver(len(visto.get("immagini", [])) == 3 and "scansione" in visto.get("testo", "") and "quanto devo pagare?" in visto.get("testo", ""),
    "e al modello arrivano le tre pagine come foto, con la domanda", len(visto.get("immagini", [])), visto.get("testo", "")[:300])
prima_pagina = Image.open(io.BytesIO(base64.b64decode(visto["immagini"][0].split(",", 1)[1]))) if visto.get("immagini") else None
ver(prima_pagina is not None and prima_pagina.size == (620, 877), "le pagine arrivano intere, non rimpicciolite in un foglio")
web.__exit__(None, None, None)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
