"""Il pittore di Jack (app/pittore.py, app/colori.py) e la sua mano (app/disegno.py), con un Paint finto: niente mouse vero.
- il disegno somiglia alla foto, e «basso» non e' piu' sgranato ne' coi colori sbagliati (23/12/2026: una macchina arancione);
- le linee continue coprono esattamente il piano, senza passare dove non devono;
- la mano: abbozzo, particolari, tratti persi ripassati, qualita' cambiata a meta', mouse preso dall'utente;
- il bordo del foglio: l'ultima riga di pixel sta sotto l'ombra di Paint, e si dipinge anche quella;
- l'utente risponde in chat dallo stesso PC: Paint finisce dietro, Jack aspetta e poi riprende;
- i colori detti in italiano, misurati sui pixel;
- i disegni salvati: nomi puliti, mai sopra un file che c'e' gia'."""
import math, os, pathlib, random, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", SECRET_KEY="t",
                  JACK_PERSONALE="", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
from types import SimpleNamespace

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from app import colori, cornice, disegno, mano, pittore

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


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

# --- il piano
piani = {li: pittore.piano(im, bianca, li) for li in ("basso", "medio", "alto")}
resi = {li: pittore.rendi(p) for li, p in piani.items()}
for li, p in piani.items():
    ver(pittore.diversi(resi[li], p["voluto"])[1] == 0, f"{li}: le linee fanno esattamente il piano",
        pittore.diversi(resi[li], p["voluto"])[1])
scarti = {li: scarto(im, r) for li, r in resi.items()}
ver(scarti["alto"] <= scarti["medio"] + 0.05 <= scarti["basso"], "piu' qualita', piu' vicino alla foto", scarti)
ver(scarti["alto"] < 0.5, "«alto»: quasi la foto", scarti["alto"])
asfalto = {li: r.getpixel((5, 140)) for li, r in resi.items()}
ver(asfalto["medio"] == asfalto["alto"] == im.getpixel((5, 140)), "una tinta piatta resta esatta, non quella accanto (prima con 250 colori si')", asfalto)
ver(scarto(im, resi["basso"], 1) < 3, "«basso»: nitido, non sgranato", scarto(im, resi["basso"], 1))
quadretti = im.resize((im.width // 5, im.height // 5), Image.BOX).resize(im.size, Image.NEAREST)  # com'era «basso» prima
ver(scarto(im, resi["basso"]) < scarto(im, quadretti) / 1.5, "«basso» molto meglio dei quadretti di prima",
    (scarto(im, resi["basso"]), scarto(im, quadretti)))
ver([len(p["strati"]) for p in piani.values()] == sorted(len(p["strati"]) for p in piani.values()), "piu' qualita', piu' colori")
ver(all(0 <= x < im.width and 0 <= y < im.height for p in piani.values() for s in p["strati"] for li in s["linee"]
        for x, y in li), "le linee stanno dentro la tela")
ver(pittore.durata(piani["basso"]) < pittore.durata(piani["alto"]), "e piu' tempo", [pittore.durata(p) for p in piani.values()])
fretta = pittore.piano(im, bianca, "alto", velocita=60)
ver(pittore.durata(fretta) < pittore.durata(piani["alto"]) and pittore.diversi(pittore.rendi(fretta), fretta["voluto"])[1] == 0,
    "su un PC lentissimo: meno tratti, per finire comunque", (pittore.durata(fretta), pittore.durata(piani["alto"])))
# Foto con la grana: se i minuti non bastano si toglie solo quel che serve (prima si dimezzava, e «identica» finiva in 7 minuti).
caso, larga = random.Random(7), im.resize((480, 300), Image.LANCZOS)
grana = ImageChops.add(larga, Image.merge("RGB", [Image.frombytes("L", larga.size, bytes(caso.randrange(118, 139) for _ in range(480 * 300)))] * 3), 1, -128)
sotto, cambio, pittore.CAMBIO = pittore.rendi(pittore.abbozzo(grana, 8), Image.new("RGB", (480, 300), "white"), spessore=8), pittore.CAMBIO, 0.02
tinte = pittore.tavolozza(grana, 250)   # (CAMBIO quasi zero: come su un foglio grande, dove contano i tratti)
intero = pittore.durata(pittore._da_scelta(pittore.scegli(grana, sotto, tinte, pittore.LIVELLI["alto"][1]), tinte, sotto)) / 60
minuti = {k: pittore.durata(pittore.piano(grana, sotto, "alto", 13 * k / intero), 0, 13 * k / intero) / 60 for k in (1.2, 1.5)}
pittore.CAMBIO = cambio
ver(all(9.8 <= m <= 13.7 for m in minuti.values()), "foto con la grana: usa i minuti promessi, senza sforare", minuti)
lento = pittore.piano(im, bianca, "alto", velocita=4.0)
ver(len(lento["strati"]) * pittore.CAMBIO * 4 < 13 * 60 * 0.45, "su un PC lento cambiare colore non si mangia tutto il tempo", len(lento["strati"]))
bianco = Image.new("RGB", (80, 60), "white")
ver(pittore.piano(bianco, bianco, "alto")["strati"] == [], "un foglio bianco: niente da dipingere")
grigio = Image.new("RGB", (80, 60), (120, 120, 120))
ver(len(pittore.piano(grigio, Image.new("RGB", (80, 60), "white"), "alto")["strati"]) == 1, "una tinta sola: un colore solo")
ver(max(map(len, [li for s in piani["alto"]["strati"] for li in s["linee"]])) <= 610, "linee mai infinite (Ferma risponde subito)")

# --- l'arancione resta arancione, con qualunque qualita' (prima con pochi colori diventava rosso)
punto = (im.width // 2 - 50, im.height // 2 - 5)
for li, r in resi.items():
    ver(colori.nome(r.getpixel(punto)) == "arancione", f"{li}: la carrozzeria e' arancione", r.getpixel(punto))
schizzo = pittore.rendi(pittore.abbozzo(im, 8), bianca, spessore=8)
ver(colori.nome(schizzo.getpixel(punto)) == "arancione", "anche nell'abbozzo", schizzo.getpixel(punto))
ver(scarto(im, schizzo, 3) < 12, "l'abbozzo ha gia' tutto il quadro", scarto(im, schizzo, 3))

# --- da un foglio a meta': si riparte da li'
da_meta = pittore.piano(im, schizzo, "medio")
ver(pittore.diversi(pittore.rendi(da_meta, schizzo), da_meta["voluto"])[1] == 0, "sopra l'abbozzo: viene come nel piano")
rovinato = resi["alto"].copy()
ImageDraw.Draw(rovinato).line((10, 10, 200, 120), fill="black", width=3)
rit = pittore.ritocchi(piani["alto"], rovinato)
ver(rit["sbagliati"] > 300 and rit["punti"] < piani["alto"]["punti"] / 5, "uno sbaffo: si ritocca solo quello", rit["sbagliati"])
ver(pittore.diversi(pittore.rendi(rit, rovinato), piani["alto"]["voluto"])[1] < 30, "e sparisce",
    pittore.diversi(pittore.rendi(rit, rovinato), piani["alto"]["voluto"])[1])

# --- pezzi(): copre i pixel sbagliati e nessun altro
m = Image.new("L", (60, 40), 0)
ImageDraw.Draw(m).ellipse((10, 5, 45, 33), fill=255)
fatto = Image.new("L", m.size, 0)
for linea in pittore.pezzi(m):
    ImageDraw.Draw(fatto).line(linea, fill=255)
ver(ImageChops.difference(m, fatto).getbbox() is None, "ripasso: solo i pixel che mancano")

# --- i nomi dei colori
for rgb, giusto in (((228, 84, 28), "arancione"), ((235, 84, 31), "arancione"), ((205, 20, 20), "rosso"), ((178, 24, 30), "rosso"),
                    ((245, 245, 242), "bianco"), ((20, 20, 22), "nero"), ((95, 95, 98), "grigio"), ((130, 185, 235), "azzurro"),
                    ((25, 50, 160), "blu"), ((250, 210, 30), "giallo"), ((60, 140, 50), "verde"), ((110, 66, 35), "marrone")):
    ver(colori.nome(rgb) == giusto, f"{rgb} e' {giusto}", colori.nome(rgb))
visti = colori.principali(foto_finta())
ver(visti[0]["quota"] > 0.1 and colori.del_soggetto(visti) == "arancione", "il soggetto della foto e' arancione",
    (visti, colori.del_soggetto(visti)))
ver("arancione" in colori.a_parole(visti) and "rosso " not in colori.a_parole(visti).replace("rosso scuro", ""),
    "a parole: arancione, non rosso", colori.a_parole(visti))


# ---------------------------------------------------------------- la mano, su un Paint finto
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
        return self.zona(x, y, 1, 1).getpixel((0, 0))

    def chiudi(self):
        pass


def imposta_finto(u, colore, posti, occhio):
    u.colore, u.colori = colore, u.colori + 1


veri = (disegno._imposta_colore, disegno._guardia, disegno._Occhio, mano.toccato, mano.aspetta, disegno.PAUSA, disegno.ALZATA,
        time.sleep, disegno._tasto, disegno._misura_scritta)
disegno._imposta_colore, disegno._guardia, disegno._Occhio = imposta_finto, lambda *a, **k: None, OcchioFinto
mano.toccato = lambda: False
disegno.PAUSA = disegno.ALZATA = 0
aspettato = []
mano.aspetta = lambda preso=False, riposo=0.0: aspettato.append(1)
time.sleep = lambda s: None


def dipingi(livello, durante=None, orlo=(), im=im, intero=None, **k):
    p = PaintFinto(*im.size, **k)
    disegno._tasto, disegno._misura_scritta = p.annulla, lambda: (1, 733) if p.prima else im.size
    OcchioFinto.paint, OcchioFinto.bordo = p, orlo
    frasi = []

    def avanza(f):
        frasi.append(f)
        if durante:
            durante(p, f)
    q = disegno._Quadro(p, {"colori": {}}, im, p.ox, p.oy, livello, avanza, time.time(), orlo, intero)
    q.matita.alzata = 0
    q.prendi_la_mira()
    p.spessore = 8
    q.abbozzo(8)
    p.spessore = 1
    piano = q.particolari()
    return p, q, piano, q.ritocca(piano), frasi


try:
    p, q, piano, sbagliati, frasi = dipingi("alto")
    ver(sbagliati == 0 and pittore.diversi(p.tela, piano["voluto"])[1] == 0, "la mano fa esattamente il piano", sbagliati)
    ver(scarto(im, p.tela) < 1.5, "e il foglio e' quasi la foto", scarto(im, p.tela))
    ver(frasi[0] == "Faccio l'abbozzo" and any("manca" in f for f in frasi), "dice a che punto e'", frasi[:4])
    ver(not p.giu, "alla fine la matita e' alzata")

    # Sull'orlo il colore non si legge: con una foto scura il disegno arrivava al 98% e poi si fermava con un errore (prova vera).
    L, A = im.size
    ORLO = [(L - 1, 0, L, A), (0, A - 1, L, A)]
    for quale, foto in (("chiara", im), ("quasi nera", im.point(lambda v: v // 7 + 8))):
        p, q, piano, sbagliati, _ = dipingi("medio", orlo=ORLO, im=foto)
        sul_bordo = [p.tela.getpixel((x, A - 1)) for x in range(L)] + [p.tela.getpixel((L - 1, y)) for y in range(A)]
        della_foto = [foto.getpixel((x, A - 1)) for x in range(L)] + [foto.getpixel((L - 1, y)) for y in range(A)]
        lontani = sum(max(abs(a - b) for a, b in zip(m, n)) > 40 for m, n in zip(sul_bordo, della_foto))
        ver(sbagliati == 0 and q.ripassati < 40 and lontani < len(sul_bordo) * 0.05,
            f"foto {quale}, bordo di Paint sfumato sul foglio: si dipinge anche l'orlo, una volta sola", (sbagliati, q.ripassati, lontani))
        ver(disegno.NON_SI_VEDE not in sul_bordo and q.foglio(foto).getpixel((L - 1, 5)) == foto.getpixel((L - 1, 5)),
            "e nella copia da mandare in chat l'orlo ha il colore della foto")
    ver(disegno._Quadro(p, {}, im, 0, 0, "alto", None, 0, [(-5, 0, -4, A), (L - 1, -3, L, A + 3)]).orlo == [(L - 1, 0, L, A)],
        "un orlo che cade nel margine bianco non conta")

    # Con lo schermo ingrandito (150%, 175%) Paint dipinge un pixel piu' in la' del cursore, dappertutto o in una parte del foglio.
    p, q, piano, sbagliati, _ = dipingi("basso")
    ver(q.matita.mira is None and sbagliati == 0, "schermo normale: la mira e' gia' giusta e non si tocca", sbagliati)
    p = PaintFinto(*im.size)
    p.anteprima, OcchioFinto.paint = True, p
    q = disegno._Quadro(p, {}, im, p.ox, p.oy, "alto", None, 0)
    q.prendi_la_mira()
    ver(q.matita.mira is None and not q.orlo and ImageChops.difference(q.im, im).getbbox() is None,
        "l'anteprima della punta sotto il cursore non inganna la mira", (q.matita.mira, q.orlo))
    dritto = {li: scarto(dipingi(li)[0].tela, im) for li in ("basso", "alto")}
    for nome, storto in (("dappertutto", ((0.4, 0), (0.2, 0))), ("a zone, e una colonna del foglio non si vede", ((0.3, 0.004), (0.45, 0.001))),
                         ("a zone, e una colonna si vede due volte", ((-0.1, -0.003), (0.1, -0.004)))):
        for livello in ("basso", "alto"):
            p, q, piano, sbagliati, _ = dipingi(livello, storto=storto, intero=(L, A, (0, 0, L, A), (L, A)))
            come = scarto(OcchioFinto().zona(p.ox, p.oy, L, A), im)
            ver(q.matita.mira and sbagliati < 25 and come < dritto[livello] + 0.35,
                f"{livello}: il pixel cade di fianco {nome}: Jack corregge la mira", (bool(q.matita.mira), sbagliati, come, dritto[livello], q.orlo))
    for storto, giusta in ((None, 0), (((0.4, 0), (0.2, 0)), 1)):
        p, q, piano, sbagliati, _ = dipingi("basso", storto=storto, ruba=40, intero=(L, A, (0, 0, L, A), (L, A)))
        ver(sbagliati < 25 and bool(q.matita.mira) == bool(giusta) and (not giusta or q.matita.mira[0][100] == 101),
            f"l'utente muove il mouse proprio mentre Jack prende la mira (scarto {giusta}): la mira e' giusta lo stesso", sbagliati)
    mira, disegno._Quadro.prendi_la_mira = disegno._Quadro.prendi_la_mira, lambda q: None
    try:
        dipingi("alto", storto=((0.4, 0), (0.2, 0)))
        ver(False, "senza la mira il guaio c'e' davvero")
    except disegno.ErroreDisegno:
        ver(True, "senza la mira il guaio c'e' davvero")
    finally:
        disegno._Quadro.prendi_la_mira = mira

    # Sul bordo Paint afferra il foglio e lo ridimensiona (prova vera: partendo dall'angolo e' diventato 1x733).
    INTERO = (L, A, (0, 0, L, A), (L, A))
    for livello in ("basso", "alto"):
        p, q, piano, sbagliati, _ = dipingi(livello, intero=INTERO, afferra=disegno.BORDO)
        ver(p.prese == 0 and sbagliati == 0, f"{livello}: la matita non parte mai sul bordo", (p.prese, sbagliati))
        if livello == "alto":
            ver(scarto(im, p.tela) < 1.5 and (255, 255, 255) not in p.tela.crop((0, 0, L, 3)).getdata(),
                "e il bordo si dipinge lo stesso", scarto(im, p.tela))
    try:
        dipingi("basso", afferra=1)
        ver(False, "(senza il rimedio il foglio si rovinava)")
    except disegno.ErroreDisegno:
        ver(True, "(senza il rimedio il foglio si rovinava)")
    p, q, piano, sbagliati, _ = dipingi("basso", intero=INTERO, afferra=disegno.BORDO + 3)
    ver(p.prese > 0 and not p.prima and sbagliati < 25, "se il foglio si afferra lo stesso: annulla, lo rimette com'era e finisce",
        (p.prese, sbagliati))
    ver(disegno._dentro(L, A, (40, 0, L - 80, A), 3) == (0, 3, L - 80, A - 3), "foto piu' stretta del foglio: ai lati si parte dove si vuole",
        disegno._dentro(L, A, (40, 0, L - 80, A), 3))
    larga_ = pittore.allarga_bordo(im, (3, 3, L - 3, A - 3))
    ver(larga_.getpixel((0, 0)) == im.getpixel((3, 3)) and larga_.getpixel((L - 1, 70)) == im.getpixel((L - 4, 70)) and
        larga_.crop((3, 3, L - 3, A - 3)).tobytes() == im.crop((3, 3, L - 3, A - 3)).tobytes(), "il bordo prende il colore dei pixel accanto")

    # A disegno finito un ritocco che non riesce non butta via tutto; se il foglio non si vede piu' si'.
    p, q, piano, sbagliati, _ = dipingi("basso")
    ImageDraw.Draw(p.tela).rectangle((40, 40, 60, 60), fill="#00FF00")

    def non_prende(*a):
        raise disegno.ErroreDisegno("Paint non prende il colore")
    disegno._imposta_colore = non_prende
    try:
        ver(300 < q.ritocca(piano) < 500, "un ritocco non riesce: il disegno resta finito, coi puntini contati", q.ritocca(piano))
        p.tela.paste((90, 90, 90), (0, 0, L, A))
        try:
            q.ritocca(piano)
            ver(False, "il foglio non si vede piu': lo dice")
        except disegno.ErroreDisegno:
            ver(True, "il foglio non si vede piu': lo dice")
    finally:
        disegno._imposta_colore = imposta_finto

    p, q, piano, sbagliati, _ = dipingi("medio", perde=60)
    ver(q.ripassati > 0 and sbagliati < 25, "Paint perde sei tratti su cento: Jack se ne accorge e li ripassa",
        (q.ripassati, sbagliati))

    p, q, piano, sbagliati, _ = dipingi("basso", ruba=900)
    ver(aspettato and sbagliati < 25, "l'utente muove il mouse a meta' tratto: Jack aspetta, riprende e toglie lo sbaffo",
        (len(aspettato), sbagliati))
    normale, ora, avanti = len(dipingi("alto")[2]["strati"]), time.time, [0.0]
    def primo_lento(u, *resto):
        avanti[0] += 0 if u.colori else 14
        imposta_finto(u, *resto)
    time.time, mano.aspetta = lambda: ora() + avanti[0], lambda preso=False, riposo=0.0: avanti.append(avanti.pop() + 120)
    disegno._imposta_colore = primo_lento
    try:
        p, q, piano, sbagliati, _ = dipingi("alto", ruba=60)
    finally:
        time.time, mano.aspetta = ora, lambda preso=False, riposo=0.0: aspettato.append(1)
        disegno._imposta_colore = imposta_finto
    ver(avanti[0] == 134 and len(piano["strati"]) == normale and q.velocita < 1 and sbagliati < 25,
        "il primo colore lento e due minuti d'attesa durante l'abbozzo non tolgono colori al disegno",
        (avanti, len(piano["strati"]), normale, q.velocita, sbagliati))

    scelte = []

    def cambia(p_, f):
        if f.startswith("Dipingo") and not scelte:
            scelte.append(p_.colori)
            cornice.qualita("basso")
    p, q, piano, sbagliati, frasi = dipingi("alto", durante=cambia)
    ver(q.livello == "basso" and scelte and any(f.startswith("Cambio qualit") for f in frasi) and sbagliati < 25,
        "qualita' scelta mentre disegna: il piano si rifa' da li'", (q.livello, sbagliati, frasi[-4:]))
    ver(scarto(im, p.tela, 1) < 3, "e il risultato resta nitido", scarto(im, p.tela, 1))
    time_ora = time.time()
    cornice.veloce()
    ver(cornice.qualita_chiesta(time_ora - 1) == "basso" and cornice.qualita_chiesta(time_ora + 5) == "",
        "«fai veloce» vale come qualita' veloce, solo per il lavoro di adesso")

    # Ferma: a meta' linea la matita si alza e non tocca piu' niente
    vero_fermato, cornice.fermato = cornice.fermato, lambda: True
    p = PaintFinto(*im.size)
    try:
        disegno._Matita(p, 0, 0).linea([(x, x % 50) for x in range(200)])
        ver(False, "Ferma: si ferma")
    except disegno._Fermato:
        ver(p.mosse < 80 and not p.giu, "Ferma: si ferma subito e alza la matita", p.mosse)
    finally:
        cornice.fermato = vero_fermato
finally:
    (disegno._imposta_colore, disegno._guardia, disegno._Occhio, mano.toccato, mano.aspetta, disegno.PAUSA, disegno.ALZATA,
     time.sleep, disegno._tasto, disegno._misura_scritta) = veri

# --- il bordo del foglio, com'e' sullo schermo (misurato sul Paint vero il 23/12)
def foglio_finto(ombre, misura=None, grigio=227, fondo=(40, 44, 52), linea=(63, 66, 77)):
    s = Image.new("RGB", (500, 400), fondo)
    l, t, r, b = 50, 40, 349, 289
    s.paste((255, 255, 255), (l, t, r + 1, b + 1))
    d = ImageDraw.Draw(s)
    for c_e, riga in zip(ombre, ((l - 1, t, l - 1, b), (l, t - 1, r, t - 1), (r + 1, t, r + 1, b), (l, b + 1, r, b + 1))):
        d.line(riga, fill=(grigio,) * 3 if c_e else linea)
    d.rectangle(((l + r) // 2 - 4, b + 1, (l + r) // 2 + 4, b + 9), fill="white")   # la maniglia
    return disegno._orlo(s, l, t, r, b, misura)


for ombre in ((0, 0, 1, 1), (0, 1, 0, 0), (0, 0, 0, 0), (1, 1, 1, 1)):
    ver(foglio_finto(ombre) == ombre, f"i lati del foglio sotto l'ombra: {ombre}", foglio_finto(ombre))
    vera = (300 + ombre[0] + ombre[2], 250 + ombre[1] + ombre[3])
    for grigio, fondo, linea in ((241, (40, 44, 52), (63, 66, 77)), (185, (40, 44, 52), (63, 66, 77)), (236, (243, 246, 251), (208, 211, 216))):
        ver(foglio_finto(ombre, vera, grigio, fondo, linea) == ombre, f"con la misura vera del foglio vale con ogni tema e ingrandimento: {ombre}, {grigio}",
            foglio_finto(ombre, vera, grigio, fondo, linea))
ver(foglio_finto((0, 0, 1, 0), (640, 480)) == (0, 0, 1, 0), "una misura che non torna (zoom diverso): si guarda il grigio")
veri_el = disegno._elementi_paint
for nomi, giusta in (([None, "Matita", "567 × 356pixel"], (567, 356)), (["1046 x 655px"], (1046, 655)), (["Zoom 100%", "394, 355pixel"], None)):
    disegno._elementi_paint = lambda: [{"n": n} for n in nomi]
    ver(disegno._misura_scritta() == giusta, f"la misura nella barra di Paint: {giusta}", disegno._misura_scritta())
disegno._elementi_paint = veri_el
grigino = Image.new("RGB", (300, 200), (227, 227, 227))   # tutto grigio chiaro attorno: non e' l'ombra del foglio
grigino.paste((255, 255, 255), (50, 40, 200, 150))
ver(disegno._orlo(grigino, 50, 40, 199, 149) == (0, 0, 0, 0), "uno sfondo chiaro non e' l'ombra del bordo")


# --- l'utente risponde in chat dal PC che sta disegnando: Paint finisce dietro
class PcFinto:
    davanti = 99   # il browser

    def GetForegroundWindow(self):
        return self.davanti


pc = PcFinto()
from app import pc_schermo
veri = (disegno._processo, disegno._radice, pc_schermo._metti_davanti, mano.toccato, mano.aspetta, time.sleep, cornice.fermato)
disegno._processo = lambda u, h: {11: 22, 99: 1}.get(h, 0)
disegno._radice = lambda u, x, y: u.davanti
pc_schermo._metti_davanti = lambda h: setattr(pc, "davanti", h)
occupato, riposi = [True], []
mano.toccato = lambda: occupato[0]


def lascia(preso=False, riposo=0.0):
    riposi.append(riposo)
    occupato[0] = False


mano.aspetta, time.sleep = lascia, lambda s: None
cornice.fermato = lambda: False
try:
    disegno._PAINT.update(hwnd=11, processo=22, disegna=False)
    try:
        disegno._guardia(pc, 5, 5)
        ver(False, "prima di cominciare: ci si ferma")
    except disegno.ErroreDisegno:
        ver(pc.davanti == 99 and not riposi, "prima di cominciare: ci si ferma, e Paint non salta davanti")
    disegno._PAINT["disegna"] = True
    disegno._guardia(pc, 5, 5)
    ver(pc.davanti == 11 and riposi == [disegno.RIPOSO_FUORI], "a disegno cominciato: aspetta che finisca, poi rimette davanti Paint",
        (pc.davanti, riposi))
    pc.davanti, occupato[0] = 99, True
    disegno._Matita._aspetta(type("M", (), {"u": pc})())
    ver(riposi[-1] == disegno.RIPOSO_FUORI, "col mouse in un'altra finestra aspetta un po' di piu'", riposi)
    pc.davanti, occupato[0] = 11, True
    disegno._Matita._aspetta(type("M", (), {"u": pc})())
    ver(riposi[-1] == 0.0, "se tocca solo il mouse, riparte dopo il solito riposo", riposi)
    cornice.fermato, occupato[0], pc.davanti = lambda: True, True, 99
    try:
        disegno._guardia(pc, 5, 5)
        ver(False, "Ferma vale anche mentre aspetta")
    except disegno._Fermato:
        ver(True, "Ferma vale anche mentre aspetta")
finally:
    (disegno._processo, disegno._radice, pc_schermo._metti_davanti, mano.toccato, mano.aspetta, time.sleep, cornice.fermato) = veri
    disegno._PAINT.update(hwnd=0, processo=0, disegna=False)

# --- la foto sulla tela
pronta, dove = disegno.adatta(Image.new("RGB", (1600, 1000)), 1046, 655)
ver(pronta.size == (1046, 655) and dove == [0, 0, 1046, 655], "stesse proporzioni: riempie il foglio", dove)
pronta, dove = disegno.adatta(Image.new("RGB", (600, 1000)), 1046, 655)
ver(pronta.size == (393, 655) and dove[0] == (1046 - 393) // 2, "foglio con altre proporzioni: al centro, non deformata", dove)

# --- a turno, per le frecce
linee = [[(0, y), (10, y)] for y in range(0, 400, 2)]
giro = disegno.a_turno(linee, 4, 400)
ver(sorted(map(id, (li for _, li in giro))) == sorted(map(id, linee)) and [z for z, _ in giro[:4]] == [0, 1, 2, 3],
    "ogni freccia la sua fascia, nessuna linea persa", [z for z, _ in giro[:8]])

# --- «Modifica colori»: dentro la finestra in Windows 11, una finestra a parte nel Paint classico (prova vera del 23/12)
class FinestraColori:
    """La finestra dei colori come la leggono e la scrivono gli strumenti di Windows; e' anche l'orologio, cosi' non si aspetta."""

    def __init__(self, classico):
        self.classico, self.adesso, self.guardate = classico, 0.0, 0
        self.colore, self.aperta, self.scritto, self.mouse = "#000000", None, {}, (0, 0)
        x, y = 940, 470   # il centro della finestra coi colori
        self.caselle = ({"706": (x + 150, y + 60), "707": (x + 150, y + 84), "708": (x + 150, y + 108), "1": (x - 180, y + 150)} if classico
                        else {"HexTextBox": (960 + 118, 540 - 234), "PrimaryButton": (960 - 157, 540 + 290)})

    def time(self):
        self.adesso += 0.0005
        return self.adesso

    def sleep(self, quanto):
        self.adesso += quanto

    # Windows
    def _c_e(self):
        return self.aperta is not None and self.adesso >= self.aperta

    def GetForegroundWindow(self):
        return 2 if self.classico and self._c_e() else 1

    def GetWindowRect(self, quale, r):
        r._obj.left, r._obj.top, r._obj.right, r._obj.bottom = (700, 300, 1180, 640) if quale == 2 else (0, 0, 1920, 1080)

    def SetCursorPos(self, x, y):
        self.mouse = (x, y)

    def mouse_event(self, cosa, *_):
        if cosa == 0x0004 and self.mouse == (993, 84):
            self.aperta, self.scritto = self.adesso + 0.12, {}

    # l'accessibilita'
    def ElementFromPoint(self, p):
        self.guardate += 1
        self.adesso += 0.0005
        for nome, (x, y) in self.caselle.items():
            if self._c_e() and abs(p.x - x) <= 20 and abs(p.y - y) <= 9:
                return Casella(self, nome, x, y)
        return Casella(self, "", p.x, p.y)

    def punto(self, x, y):
        """Il campione «Colore 1»: nel Paint classico occupa la meta' alta del pulsante, sotto c'e' la scritta."""
        if self.classico and y >= 84:
            return (201, 224, 247)
        return tuple(int(self.colore[i:i + 2], 16) for i in (1, 3, 5))


class Casella:
    def __init__(self, paint, chi, x, y):
        self.paint, self.CurrentAutomationId, self.CurrentName = paint, chi, "Czerwony:" if chi == "706" else ""
        self.CurrentControlType = 50000 if chi in ("1", "PrimaryButton") else 50004 if chi else 50033
        self.CurrentBoundingRectangle = SimpleNamespace(left=x - 20, right=x + 20, top=y - 9, bottom=y + 9)

    def GetCurrentPattern(self, _):
        return self

    def QueryInterface(self, _):
        return self

    def SetValue(self, valore):
        self.paint.scritto[self.CurrentAutomationId] = valore

    def Invoke(self):
        s, p = self.paint.scritto, self.paint
        p.colore = ("#%02X%02X%02X" % tuple(int(s[k]) for k in ("706", "707", "708"))) if p.classico else s["HexTextBox"]
        p.aperta = None


orologio, disegno._PAINT["hwnd"] = disegno.time, 0
U_finta = SimpleNamespace(UIA_ValuePatternId=1, IUIAutomationValuePattern=1, UIA_InvokePatternId=2, IUIAutomationInvokePattern=2)
for classico, quale in ((False, "Paint di Windows 11"), (True, "Paint classico")):
    p = FinestraColori(classico)
    disegno._DIALOGO.clear()
    posti = {"colori": {"x": 993, "y": 84}, "colore1": {"x": 690, "y": 84}, "uia": (U_finta, p, p), "scala": 1.0}
    disegno.time = p
    try:
        disegno._imposta_colore(p, "#E69E68", posti, p)
        primo, quando, viste = p.colore, p.adesso, p.guardate
        disegno._imposta_colore(p, "#231C24", posti, p)
    finally:
        disegno.time = orologio
    ver(primo == "#E69E68" and p.colore == "#231C24", f"{quale}: il colore giusto", (primo, p.colore))
    ver(p.adesso - quando < 0.6 and p.guardate - viste < 300, f"{quale}: dal secondo colore in poi e' svelto", (p.adesso - quando, p.guardate - viste))
disegno._DIALOGO.clear()

# --- salvare
ver(disegno._nome_pulito('Vespa: 50/Special?.png', "x") == "Vespa 50 Special", "nome pulito", disegno._nome_pulito('Vespa: 50/Special?.png', "x"))
ver(disegno._nome_pulito("  ..  ", "Disegno") == "Disegno" and disegno._nome_pulito("con", "x") != "con", "nomi impossibili")
cart = pathlib.Path(tempfile.mkdtemp()) / "I miei disegni"
finestre, disegno._finestre_paint = disegno._finestre_paint, lambda u: set()   # Paint chiuso: si usa la copia
vero_windows, disegno.WINDOWS = disegno.WINDOWS, False
try:
    try:
        disegno.salva({})
        ver(False, "senza disegni: errore chiaro")
    except disegno.ErroreDisegno as exc:
        ver("nessun disegno" in str(exc), "senza disegni: errore chiaro", exc)
    disegno._PAINT.update(hwnd=11, processo=22)
    uno = disegno._ricorda_disegno(Image.new("RGB", (30, 20), "white"))
    time.sleep(0.12)
    due = disegno._ricorda_disegno(Image.new("RGB", (40, 20), "orange"))
    r = disegno.salva({"disegni": [{"id": uno, "nome": "Vespa bianca"}, {"id": due, "nome": "Macchina arancione.png"}],
                       "cartella": str(cart)})
    ver([pathlib.Path(f).name for f in r["file"]] == ["Vespa bianca.png", "Macchina arancione.png"], "due disegni, due nomi", r)
    ver(Image.open(r["file"][0]).size == (30, 20) and Image.open(r["file"][1]).size == (40, 20), "ognuno col suo")
    ver(disegno.salva({"disegni": [{"id": uno}]})["file"] == [r["file"][0]] and len(list(cart.glob("*.png"))) == 2,
        "gia' salvato: non se ne fa un altro")
    nuovo = disegno.salva({"disegni": [{"id": uno, "nome": "Vespa di prova"}]})["file"]
    ver([pathlib.Path(f).name for f in nuovo] == ["Vespa di prova.png"] and sorted(p.name for p in cart.glob("*.png")) ==
        ["Macchina arancione.png", "Vespa di prova.png"], "un altro nome: cambia nome al file, non ne fa un secondo", nuovo)
    tieni = disegno.salva({"disegni": [{"id": uno, "nome": "Macchina arancione"}]})["file"]
    ver(pathlib.Path(tieni[0]).name == "Macchina arancione (2).png" and Image.open(cart / "Macchina arancione.png").size == (40, 20),
        "il nome di un altro disegno: mai sopra quello che c'e'", tieni)
    disegno.salva({"disegni": [{"id": uno, "nome": "Vespa bianca"}]})
    tre = disegno._ricorda_disegno(Image.new("RGB", (50, 20), "blue"))
    r = disegno.salva({"disegni": [{"nome": "Vespa bianca"}], "cartella": str(cart)})
    ver(pathlib.Path(r["file"][0]).name == "Vespa bianca (2).png" and Image.open(r["file"][0]).size == (50, 20),
        "senza nome interno: l'ultimo non salvato, e mai sopra un file che c'e'", r)
    for i in range(14):
        disegno._ricorda_disegno(Image.new("RGB", (5, 5)))
        time.sleep(0.11)
    ver(len(disegno._elenco_disegni()) == 12 and len(list(disegno._cartella_disegni().glob("*.png"))) == 12,
        "di copie ne restano dodici", len(list(disegno._cartella_disegni().glob("*.png"))))
finally:
    disegno._finestre_paint, disegno.WINDOWS = finestre, vero_windows
    disegno._PAINT.update(hwnd=0, processo=0)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
