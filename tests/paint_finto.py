"""Un Paint finto per le prove del disegno (test_pittore.py e test_disegno_mano.py): riceve i movimenti del mouse e disegna, senza mouse vero.
Non e' una prova: serve alle altre due, che cosi' girano insieme."""
import contextlib, math, os, pathlib, random, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", SECRET_KEY="t",
                  JACK_PERSONALE="", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from app import colori, cornice, disegno, mano, pittore

_esiti = []


def ver(c, n, extra=""):
    print("OK  " if c else "FAIL", n, "" if c else extra)
    _esiti.append(bool(c))


def fine():
    print("TUTTO OK" if all(_esiti) else "QUALCOSA NON VA")
    sys.exit(0 if all(_esiti) else 1)


def foto_finta(w=240, h=150):
    """Una macchina arancione su strada, col cielo sfumato, una scritta nera e un faro piccolo e chiaro."""
    im = Image.new("RGB", (w * 2, h * 2))
    d = ImageDraw.Draw(im)
    for y in range(h):
        d.line((0, y, 2 * w, y), fill=(120 + y // 3, 170 + y // 4, 235))
    d.rectangle((0, h, 2 * w, 2 * h), fill=(92, 92, 96))
    d.rounded_rectangle((60, h - 40, 2 * w - 60, h + 60), 30, fill=(228, 84, 28))
    d.rounded_rectangle((60, h + 20, 2 * w - 60, h + 60), 20, fill=(150, 50, 18))
    d.rectangle((150, h - 70, 2 * w - 170, h - 38), fill=(30, 32, 38))
    for x in (110, 2 * w - 110):
        d.ellipse((x - 30, h + 30, x + 30, h + 90), fill=(18, 18, 20))
        d.ellipse((x - 12, h + 48, x + 12, h + 72), fill=(190, 192, 198))
    d.text((2 * w // 2 - 20, h - 5), "01 JACK", fill=(10, 10, 10))
    d.ellipse((68, h - 20, 80, h - 8), fill=(255, 250, 200))
    return im.resize((w, h), Image.LANCZOS)


def scarto(a, b, sfoca=0):
    """Quanto si vede la differenza (media per canale, 0-255); «sfoca»: come da qualche passo di distanza."""
    if sfoca:
        a, b = a.filter(ImageFilter.GaussianBlur(sfoca)), b.filter(ImageFilter.GaussianBlur(sfoca))
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


im = foto_finta()
bianca = Image.new("RGB", im.size, "white")
cielo = Image.new("RGB", (240, 150))
for y in range(150):
    for x in range(240):
        cielo.putpixel((x, y), (90 + x // 3 + y // 5, 120 + y // 2 + x // 9, 235 - x // 6 - y // 4))


class PaintFinto:
    """Riceve i movimenti del mouse e disegna; «perde»: quanti tratti su mille non arrivano; «ruba»: dopo quanti
    movimenti l'utente sposta il mouse; «afferra»: su quante file di pixel del bordo si trascina il foglio invece di disegnare;
    «storto»: (dove comincia il foglio, di quanto e' tirato), per colonne e righe, in frazioni di pixel: con lo schermo ingrandito il
    foglio comincia a meta' di un pixel, e quello che si dipinge si vede un pixel piu' in la' del cursore."""

    def __init__(self, w, h, ox=100, oy=60, perde=0, ruba=0, afferra=0, storto=None):
        self.afferra, self.prese, self.prima, self.dopo, self.storto = afferra, 0, None, 0, storto
        self.tela = Image.new("RGB", (w + 4, h + 4) if storto else (w, h), "white")   # (se una colonna non si vede, il foglio ne ha una in piu')
        self.d = ImageDraw.Draw(self.tela)
        self.ox, self.oy, self.perde, self.ruba = ox, oy, perde, ruba
        self.pos, self.giu, self.colore, self.spessore = (0, 0), False, "#000000", 1
        self.mosse = self.colori = self.alzate = 0
        self.anteprima = False    # sotto il cursore Paint fa vedere la punta: un pixel di fianco che sul foglio non c'e'
        self.dado = random.Random(7)

    # quello che la mano chiede a Windows
    def GetForegroundWindow(self):
        return 0

    def GetSystemMetrics(self, n):
        return {76: 0, 77: 0, 78: 1920, 79: 1080}[n]

    def SendInput(self, _n, dove, _s):
        m = dove._obj.mouse
        x, y = (m.dx * 1920) >> 16, (m.dy * 1080) >> 16
        self.mosse += 1
        if m.cosa & 2:
            self.giu, self.salta = True, self.dado.randrange(1000) < self.perde
            if self.prima:
                self.dopo += 1
            elif self._sul_bordo(x - self.ox, y - self.oy):   # il foglio si rimpicciolisce e il disegno non c'e' piu'
                self.prese, self.prima, self.dopo = self.prese + 1, self.tela.copy(), 1
                self.tela.paste((243, 243, 243), (0, 0, *self.tela.size))
            self._riga((x, y), (x, y))
        elif self.giu:
            self._riga(self.pos, (x, y))
        self.pos = (x, y)
        if self.ruba and self.giu and self.mosse >= self.ruba:
            self.ruba = 0
            self._riga(self.pos, (self.pos[0] + 60, self.pos[1] + 45))  # l'utente muove il mouse col tasto ancora giu'
            self.pos = (self.pos[0] + 60, self.pos[1] + 45)
        return 1

    def _sul_bordo(self, x, y):
        return min(x, y, self.tela.width - 1 - x, self.tela.height - 1 - y) < self.afferra

    def annulla(self, _tasto=None):
        self.dopo -= 1
        if not self.dopo:
            self.tela.paste(self.prima)
            self.prima = None

    def _riga(self, a, b):
        if self.salta or self.prima:
            return
        a, b = (a[0] - self.ox, a[1] - self.oy), (b[0] - self.ox, b[1] - self.oy)
        if self.storto:
            a, b = (tuple(math.floor(v * (1 + tira) - inizio) for v, (inizio, tira) in zip(p, self.storto)) for p in (a, b))
        if self.spessore == 1:
            self.d.point(a, fill=self.colore) if a == b else self.d.line((a, b), fill=self.colore)
        else:
            r = self.spessore // 2
            self.d.line((a, b), fill=self.colore, width=self.spessore)
            self.d.ellipse((b[0] - r, b[1] - r, b[0] + r - 1, b[1] + r - 1), fill=self.colore)

    def GetCursorPos(self, dove):
        dove._obj.x, dove._obj.y = self.pos

    def mouse_event(self, cosa, *_):
        self.giu, self.alzate = False, self.alzate + 1

    def SetCursorPos(self, x, y):
        self.pos = (x, y)


class PaintConTavolozza(PaintFinto):
    """Col foglio pronto: accanto al disegno la tavolozza, e fra i pulsanti la matita, il contagocce e «Colore 1». «sordo»: quante volte su mille il
    contagocce non e' ancora in mano quando si clicca il colore, e la matita lascia un puntino; «rotto»: dopo quanti colori non va piu'."""

    PULSANTI = {"colori": {}, "matita": {"x": 20, "y": 10}, "contagocce": {"x": 40, "y": 10}, "colore1": {"x": 60, "y": 10}}

    def __init__(self, im, tavole, sordo=0, rotto=10 ** 9, **k):
        foglio, self.dove = pittore.foglio_pronto(*im.size, [c for t in tavole for c in t])
        super().__init__(*foglio.size, **k)
        self.tela.paste(foglio)
        self.sordo, self.rotto, self.in_mano, self.pescati, self.vuoti = sordo, rotto, "matita", 0, 0

    def SendInput(self, n, dove, s):
        m = dove._obj.mouse
        x, y = (m.dx * 1920) >> 16, (m.dy * 1080) >> 16
        if m.cosa & 2 and y < 30:
            self.pos, preso = (x, y), self.pescati < self.rotto and self.dado.randrange(1000) >= self.sordo
            self.in_mano = "contagocce" if abs(x - 40) < 9 and preso else "matita"
            self.vuoti += abs(x - 40) < 9 and not preso
            return 1
        if m.cosa & 2 and self.in_mano == "contagocce":
            self.pos, self.in_mano, self.pescati = (x, y), "matita", self.pescati + 1
            self.colore = "#%02X%02X%02X" % self.tela.getpixel((x - self.ox, y - self.oy))
            return 1
        return super().SendInput(n, dove, s)


class OcchioFinto:
    paint = None

    bordo = ()      # dove Paint sfuma il suo bordo sopra il foglio

    def zona(self, x, y, w, h):
        p = self.paint
        vista = p.tela.copy() if self.bordo else p.tela
        if p.storto:   # sullo schermo ogni pixel fa vedere quello del foglio che sta al suo centro
            (x0, tx), (y0, ty) = p.storto
            vista = vista.transform(vista.size, Image.AFFINE, (1 + tx, 0, -x0, 0, 1 + ty, -y0), Image.NEAREST, fillcolor="white")
        if p.anteprima:
            vista = vista.copy()
            vista.putpixel((min(max(p.pos[0] - p.ox, 0), vista.width - 1), min(max(p.pos[1] - p.oy - 1, 0), vista.height - 1)), (0, 0, 0))
        for pezzo in self.bordo:   # misurato sul Paint vero: un quinto di grigio (116) sopra il colore del disegno
            vista.paste(vista.crop(pezzo).point(lambda v: round(v * 0.8 + 23)), pezzo)
        return vista.crop((x - p.ox, y - p.oy, x - p.ox + w, y - p.oy + h))

    def punto(self, x, y):
        if y < 30:   # fra i pulsanti: il campione del colore in mano
            return tuple(int(self.paint.colore[i:i + 2], 16) for i in (1, 3, 5)) if abs(x - 60) < 9 and y > 0 else (240, 240, 240)
        return self.zona(x, y, 1, 1).getpixel((0, 0))

    def chiudi(self):
        pass


def imposta_finto(u, colore, posti, occhio):
    u.colore, u.colori = colore, u.colori + 1


aspettato = []


@contextlib.contextmanager
def mano_finta():
    """Dentro qui la mano di Jack lavora sul Paint finto, senza aspettare niente."""
    veri = (disegno._imposta_colore, disegno._guardia, disegno._Occhio, mano.toccato, mano.aspetta, disegno.PAUSA, disegno.ALZATA,
            time.sleep, disegno._tasto, disegno._misura_scritta)
    disegno._imposta_colore, disegno._guardia, disegno._Occhio = imposta_finto, lambda *a, **k: None, OcchioFinto
    mano.toccato = lambda: False
    disegno.PAUSA = disegno.ALZATA = 0
    mano.aspetta = lambda preso=False, riposo=0.0: aspettato.append(1)
    time.sleep = lambda s: None
    try:
        yield
    finally:
        (disegno._imposta_colore, disegno._guardia, disegno._Occhio, mano.toccato, mano.aspetta, disegno.PAUSA, disegno.ALZATA,
         time.sleep, disegno._tasto, disegno._misura_scritta) = veri


def dipingi(livello, durante=None, orlo=(), im=im, intero=None, tavole=None, **k):
    p = PaintConTavolozza(im, tavole, **k) if tavole else PaintFinto(*im.size, **k)
    if tavole:
        intero = (*p.tela.size, (0, 0, *im.size), p.tela.size)
    disegno._tasto, disegno._misura_scritta = p.annulla, lambda: (1, 733) if p.prima else p.tela.size if tavole else im.size
    OcchioFinto.paint, OcchioFinto.bordo = p, orlo
    frasi = []

    def avanza(f):
        frasi.append(f)
        if durante:
            durante(p, f)
    q = disegno._Quadro(p, p.PULSANTI if tavole else {"colori": {}}, im, p.ox, p.oy, livello, avanza, time.time(), orlo, intero)
    if tavole:
        q.tavole, q.tavolozza = tavole, disegno._Tavolozza(p, p.PULSANTI, q.occhio, q.matita, p.ox, p.oy, p.dove)
    q.matita.alzata = 0
    q.prendi_la_mira()
    p.spessore = 8
    q.abbozzo(8)
    p.spessore = 1
    piano = q.particolari()
    return p, q, piano, q.ritocca(piano), frasi
