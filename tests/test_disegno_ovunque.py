"""Jack disegna fuori da Paint (app/disegno_ovunque.py): con un programma da disegno finto si prova che trova il foglio, che riconosce se il mouse
segna, che sceglie l'attrezzo, i colori (codice, quadratini, uno solo), che si ferma quando l'utente prende il mouse, che non tocca un foglio
con dentro qualcosa e che dice le cose come stanno se il programma non c'e'. Niente mouse vero: schermo, finestre e orologio sono finti."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", JACK_PERSONALE="1", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import re

from PIL import Image, ImageDraw

from app import cornice, disegno, disegno_ovunque as ovunque, dove_disegnare, foglio_da_disegno as occhi, lavoro_pc

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


class Orologio:
    """Il tempo passa solo quando Jack aspetta: le prove durano secondi, non minuti."""
    ora = 1_000_000.0

    def time(self):
        Orologio.ora += 0.0002
        return Orologio.ora

    def sleep(self, s):
        Orologio.ora += max(0.0, s)


ovunque.time = Orologio()

GRIGIO, SCHERMO = (70, 72, 78), (1000, 700)
FOGLIO = (120, 70, 720, 520)                       # dove sta il foglio nella finestra a tutto schermo
TINTE = [(0, 0, 0), (255, 255, 255), (200, 30, 30), (40, 160, 60), (30, 90, 200), (250, 210, 40), (120, 70, 30), (240, 140, 40), (130, 200, 240), (150, 150, 150)]


class Finto:
    """Un programma da disegno inventato, «Colorella», su un computer finto con le stesse funzioni di disegno_ovunque._Pc."""
    win = del_mac = False
    ctrl = "ctrl"

    def __init__(self, attrezzo="matita", nomi=True, tasti=None, codice=False, tavolozza=False, aperto=False, sporco=False, chiede_salvare=False, segna=True, programmi=("Colorella", "Blocco note"), spesso=4):
        self.attrezzo, self.nomi, self.i_tasti, self.codice, self.tavolozza, self.segna, self.spesso = attrezzo, nomi, tasti or {}, codice, tavolozza, segna, spesso
        self.sporco, self.chiede_salvare = sporco, chiede_salvare
        self.suoi, self.lanciati, self.su_davvero = [{"nome": n} for n in programmi], [], aperto
        self.colore, self.finestrella, self.scritto, self.selezionato, self.sul_foglio = (0, 0, 0), None, "", False, []
        self.fogli, self.storia = [Image.new("RGB", (600, 450), "white")], []
        if sporco:
            ImageDraw.Draw(self.fogli[0]).ellipse((60, 40, 500, 400), fill=(90, 140, 200), outline=(0, 0, 0))
        self.qui, self.premuto, self.da, self.mosse, self.preso_a, self.angolo, self.ingrandita, self.volte_preso, self.tratti = (0, 0), False, None, 0, None, False, False, 0, 0

    # ---- quello che si vede
    @property
    def foglio(self):
        return self.fogli[-1]

    def schermo(self):
        img = Image.new("RGB", SCHERMO, (20, 40, 90))
        if not self.su_davvero:
            return img
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, *SCHERMO), fill=GRIGIO)
        img.paste(self.foglio, FOGLIO[:2])
        if self.codice:
            d.rectangle((40, 600, 70, 630), fill=self.colore, outline=(255, 255, 255))
            d.rectangle((60, 634, 86, 660), fill=(255, 255, 255))
        if self.tavolozza:
            for i, c in enumerate(TINTE):
                d.rectangle((200 + 26 * i, 600, 220 + 26 * i, 620), fill=c, outline=(110, 110, 110))
        if self.finestrella:
            d.rectangle((250, 200, 600, 400), fill=(236, 236, 236), outline=(0, 0, 0))
            if self.finestrella == "colori":
                d.rectangle((400, 290, 500, 310), fill=(40, 90, 220) if self.selezionato else "white", outline=(90, 90, 90))
                for i in range(len(self.scritto)):
                    d.rectangle((405 + 9 * i, 294, 411 + 9 * i, 306), fill="white" if self.selezionato else (30, 30, 30))
        return img

    def foto(self, z):
        return self.schermo().crop(tuple(int(v) for v in z))

    def finestra(self):
        return self.finestre()[0] if self.su_davvero else None

    def finestre(self):
        tutto = {"app": "colorella", "pid": 7, "schermo": (0, 0, *SCHERMO)}
        grande = {**tutto, "numero": 1, "titolo": "Senza nome - Colorella", "zona": (0, 0, *SCHERMO)}
        piccola = {**tutto, "numero": 2, "titolo": "Una domanda", "zona": (250, 200, 600, 400)}
        return ([piccola] if self.finestrella else []) + [grande] if self.su_davvero else []

    def e_un_cartello(self, f):
        return False

    def aperte(self):
        return {f["numero"]: f"{f['titolo']} {f['app']}" for f in self.finestre()}

    def elementi(self):
        una = lambda t, n, x, y, v="": {"t": t, "n": n, "v": v, "x": x, "y": y, "z": (x - 20, y - 10, x + 20, y + 10)}   # noqa: E731
        if self.finestrella == "salvare":
            return [una("Text", "Vuoi salvare le modifiche a Senza nome?", 400, 260), una("Button", "Salva", 300, 380), una("Button", "Non salvare", 400, 380)]
        if self.finestrella == "colori":
            return [una("Edit", "Codice", 450, 300, "#%02x%02x%02x" % self.colore), una("Button", "Annulla", 400, 380), una("Button", "OK", 500, 380)]
        if self.finestrella:
            return [una("Button", "Crea", 400, 380)]
        return [una("Button", n, 30, 100 + 40 * i) for i, n in enumerate(("Selezione", "Gomma", "Matita", "Rettangolo"))] if self.nomi else []

    def scritte(self, z):
        return []

    # ---- quello che fa
    def muovi(self, x, y):
        self.mosse += 1
        da, self.qui = self.qui, (int(x), int(y))
        if self.premuto and self.segna and self.attrezzo == "matita":
            self._riga(da, self.qui)

    def _riga(self, a, b):
        d, r = ImageDraw.Draw(self.foglio), self.spesso // 2
        (x, y), (u, v) = ((p[0] - FOGLIO[0], p[1] - FOGLIO[1]) for p in (a, b))
        d.line((x, y, u, v), fill=self.colore, width=self.spesso)
        for p, q in ((x, y), (u, v)):
            d.rectangle((p - r, q - r, p - r + self.spesso - 1, q - r + self.spesso - 1), fill=self.colore)

    def _dentro(self, x, y):
        return FOGLIO[0] <= x < FOGLIO[2] and FOGLIO[1] <= y < FOGLIO[3]

    def giu(self):
        self.premuto, self.da = True, self.qui
        if self._dentro(*self.qui) and not self.finestrella:
            self.storia.append((self.foglio, self.foglio.copy()))
            self.tratti += 1
        else:
            self._premi(*self.qui)

    def su(self):
        self.premuto = False
        if self.segna and self.attrezzo == "selezione" and self._dentro(*self.da):
            (a, b), (c, e) = self.da, self.qui
            x = [min(a, c) - FOGLIO[0], min(b, e) - FOGLIO[1], max(a, c) - FOGLIO[0], max(b, e) - FOGLIO[1]]
            ImageDraw.Draw(self.foglio).rectangle(x, outline=(0, 0, 0))

    def _premi(self, x, y):
        if self.finestrella == "colori":
            if y > 370 and x > 460:
                self._ok()
            elif y > 370:
                self.finestrella = None
        elif self.nomi and x < 60 and 90 < y < 260:
            self.attrezzo = ("selezione", "gomma", "matita", "rettangolo")[(y - 80) // 40]
        elif self.codice and 40 <= x <= 70 and 600 <= y <= 630:
            self.finestrella, self.scritto, self.selezionato = "colori", "#%02x%02x%02x" % self.colore, False
        elif self.tavolozza and 600 <= y <= 620 and 200 <= x < 200 + 26 * len(TINTE):
            self.colore = TINTE[(x - 200) // 26]

    def _ok(self):
        if m := re.fullmatch(r"#?([0-9a-f]{6})", self.scritto):
            self.colore = tuple(int(m[1][k:k + 2], 16) for k in (0, 2, 4))
        self.finestrella = None

    def mio(self):
        pass

    def preso(self):
        if self.preso_a is not None and self.tratti >= self.preso_a and self.premuto:
            self.preso_a, self.volte_preso = None, self.volte_preso + 1
            return True
        return False

    def toccato(self):
        return False

    def nell_angolo(self):
        return self.angolo

    def vai(self, x, y, durata=0.1):
        self.muovi(x, y)
        return True

    def clic(self, x, y, volte=1):
        self.vai(x, y)
        for _ in range(volte):
            self.giu(); self.su()

    def tasti(self, *quali):
        if quali == ("ctrl", "z"):
            if self.storia:
                foglio, prima = self.storia.pop()
                foglio.paste(prima)
        elif quali == ("ctrl", "n"):
            self.finestrella = "salvare" if self.chiede_salvare else "misure"
        elif quali == ("ctrl", "a"):
            self.selezionato = self.finestrella == "colori"
        elif quali == ("esc",):
            self.finestrella = None
        elif quali == ("enter",):
            if self.finestrella == "misure":
                self.fogli.append(Image.new("RGB", (600, 450), "white"))
                self.finestrella, self.storia = None, []
            elif self.finestrella == "colori":
                self._ok()
        elif not self.finestrella and len(quali) == 1 and quali[0] in self.i_tasti:
            self.attrezzo = self.i_tasti[quali[0]]

    def scrivi(self, testo):
        if self.finestrella == "colori":
            self.scritto, self.selezionato = testo, False
        else:
            self.sul_foglio.append(testo)

    # ---- programmi
    def davanti(self, numero):
        return True

    def ingrandisci(self, numero):
        self.ingrandita = True

    def chiudi_finestra(self, numero):
        self.finestrella = None

    def programmi(self):
        return self.suoi

    def trova(self, nome):
        return next((a for a in self.suoi if a["nome"].lower() == nome.lower()), None)

    def lancia(self, app):
        self.lanciati.append(app["nome"])
        self.su_davvero = True

    def apri_sito(self, url):
        self.lanciati.append(url)
        self.su_davvero = True

    def chiudi(self):
        pass


def casa() -> Image.Image:
    """Un disegno facile da riconoscere: cielo, prato, una casa rossa e un sole."""
    img = Image.new("RGB", (400, 300), (130, 200, 240))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 200, 400, 300), fill=(40, 160, 60))
    d.rectangle((130, 120, 270, 230), fill=(240, 220, 180))
    d.polygon((115, 122, 200, 50, 285, 122), fill=(200, 30, 30))
    d.ellipse((320, 20, 370, 70), fill=(250, 210, 40))
    return img


def prova(pc, programma="Colorella", livello="basso", minuti=None):
    """(risposta o errore, il disegno finto, le frasi dette)"""
    disegno.ULTIMA.clear()
    dette, d = [], None
    try:
        d = ovunque._Disegno(pc, casa(), livello, dette.append, minuti)
        return d.tutto(programma, ovunque.time.time()), d, dette
    except (disegno.ErroreDisegno, disegno._Fermato) as e:
        return e, d, dette


# ---------------------------------------------------------------- gli occhi: foglio, tratto, quadratini
img = Image.new("RGB", (1200, 800), GRIGIO)
dd = ImageDraw.Draw(img)
dd.rectangle((200, 100, 999, 699), fill="white")
dd.rectangle((10, 10, 60, 60), fill="white")
f = occhi.fogli(img)
chk("il foglio e' la zona bianca grande", f and f[0].vuoto and all(abs(a - b) <= 2 for a, b in zip(f[0].zona, (200, 100, 1000, 700))), f)
dd.ellipse((400, 250, 700, 500), fill=(90, 90, 200))
f = occhi.fogli(img)
chk("un foglio con dentro qualcosa non passa per vuoto", not any(x.vuoto and x.zona[2] - x.zona[0] > 700 for x in f), f)

bianco, z = Image.new("RGB", (600, 450), "white"), (0, 0, 600, 450)
punti = occhi.percorso(z)
a_mano = bianco.copy(); ImageDraw.Draw(a_mano).line(punti, fill=(200, 30, 30), width=7)
s = occhi.segno(bianco, a_mano, punti, z)
chk("un tratto a mano libera: spessore e colore", s and abs(s.spesso - 7) <= 1 and s.colore == (200, 30, 30) and s.pieno >= 0.9, s)
riga = bianco.copy(); ImageDraw.Draw(riga).line((punti[0], punti[-1]), fill=(0, 0, 0), width=3)
chk("lo strumento linea non e' una matita", occhi.segno(bianco, riga, punti, z) is None)
quadro = bianco.copy(); ImageDraw.Draw(quadro).rectangle((*punti[0], *punti[-1]), outline=(0, 0, 0), width=2)
chk("ne' il rettangolo o la selezione", occhi.segno(bianco, quadro, punti, z) is None)
chk("niente segno, niente tratto", occhi.segno(bianco, bianco.copy(), punti, z) is None)

# ---------------------------------------------------------------- i colori col codice
pc = Finto(codice=True)
r, d, dette = prova(pc)
chk("col codice dei colori: finito", isinstance(r, str) and r.startswith("Disegno finito in Colorella"), r)
chk("il foglio trovato e' quello", d and all(abs(a - b) <= 5 for a, b in zip(d.zona, FOGLIO)), d and d.zona)
chk("somiglia davvero, e lo dice", disegno.ULTIMA.get("somiglia", 0) >= 70 and f"{disegno.ULTIMA['somiglia']} su 100" in r, disegno.ULTIMA.get("somiglia"))
chk("la foto del disegno torna al server", disegno.ULTIMA.get("foto") and disegno.ULTIMA.get("dove") == "Colorella" and disegno.ULTIMA.get("quanti", 0) >= 5, {k: str(v)[:20] for k, v in disegno.ULTIMA.items()})
chk("nessun codice scritto fuori dalla finestra dei colori", not pc.sul_foglio, pc.sul_foglio)
chk("dice che cosa sta facendo", any("Apro Colorella" in x for x in dette) and any("Dipingo" in x or "abbozzo" in x for x in dette), dette[:6])
chk("non dice che e' salvato", "Non e' ancora salvato" in r)

pc = Finto(codice=True)
apri, volte = pc._premi, []
def a_volte(x, y):
    """Dal sesto colore in poi la finestra dei colori non si apre."""
    volte.append(1) if 40 <= x <= 70 and 600 <= y <= 630 else None
    if not (40 <= x <= 70 and 600 <= y <= 630 and len(volte) > 6):
        apri(x, y)
pc._premi = a_volte
r, d, _ = prova(pc)
chk("la finestra dei colori non si apre piu': si ferma, lo dice, e non scrive il codice sul foglio", isinstance(r, disegno.ErroreDisegno) and "a meta'" in str(r) and not pc.sul_foglio, (r, pc.sul_foglio))

# ---------------------------------------------------------------- i quadratini, un colore solo
pc = Finto(tavolozza=True)
r, d, _ = prova(pc)
chk("con la tavolozza: i suoi colori e basta", isinstance(r, str) and d.quadratini and not d.come_colore and d.usati <= set(TINTE), (r, d and d.usati))
chk("con la tavolozza si riconosce", disegno.ULTIMA.get("somiglia", 0) >= 45, disegno.ULTIMA.get("somiglia"))
pc = Finto()
r, d, _ = prova(pc)
chk("senza colori: uno solo, a tratteggio, e lo dice", isinstance(r, str) and "un colore solo" in r and "dillo all'utente" in r, r)
chk("sul foglio c'e' un solo colore", {c for _, c in pc.foglio.getcolors(9999)} <= {(0, 0, 0), (255, 255, 255)}, pc.foglio.getcolors(9999)[:4])

# ---------------------------------------------------------------- l'attrezzo
pc = Finto(attrezzo="selezione", tavolozza=True)
r, d, _ = prova(pc)
chk("in mano c'era la selezione: prende la matita per nome", isinstance(r, str) and pc.attrezzo == "matita", r)
pc = Finto(attrezzo="selezione", nomi=False, tasti={"p": "matita"}, tavolozza=True)
r, d, _ = prova(pc)
chk("pulsanti senza nome: la trova coi tasti", isinstance(r, str) and pc.attrezzo == "matita", r)
pc = Finto(segna=False)
r, d, _ = prova(pc)
chk("niente segna: lo dice e non dice «fatto»", isinstance(r, disegno.ErroreDisegno) and "NON DISEGNATO" in str(r) and not disegno.ULTIMA, r)
chk("e lascia tutto com'era", all(q.getcolors() == [(600 * 450, (255, 255, 255))] for q in pc.fogli))

# ---------------------------------------------------------------- il lavoro dell'utente non si tocca
pc = Finto(aperto=True, sporco=True, tavolozza=True)
prima = pc.fogli[0].copy()
r, d, _ = prova(pc)
chk("programma aperto con un lavoro dentro: foglio nuovo", isinstance(r, str) and len(pc.fogli) == 2 and not pc.lanciati, (r, len(pc.fogli)))
chk("il lavoro dell'utente e' rimasto uguale", pc.fogli[0].tobytes() == prima.tobytes())
pc = Finto(aperto=True, sporco=True, chiede_salvare=True)
r, d, _ = prova(pc)
chk("chiede se salvare: Jack si ferma e lo dice", isinstance(r, disegno.ErroreDisegno) and "non salvato" in str(r) and pc.finestrella is None and pc.fogli[0].tobytes() == prima.tobytes(), r)
pc = Finto(aperto=True, tavolozza=True)
r, d, _ = prova(pc)
chk("aperto dall'utente col foglio bianco: ne prende comunque uno nuovo", isinstance(r, str) and len(pc.fogli) >= 2 and pc.fogli[0].getcolors() == [(600 * 450, (255, 255, 255))], r)

# ---------------------------------------------------------------- l'utente prende il mouse, o ferma tutto
attese = []
vera = disegno._aspetta_utente
disegno._aspetta_utente = lambda riposo=0.0: attese.append(1)
try:
    pc = Finto(tavolozza=True)
    pc.preso_a = 14
    r, d, _ = prova(pc)
    chk("l'utente prende il mouse: aspetta e poi finisce", isinstance(r, str) and len(attese) == 1 and pc.volte_preso == 1 and disegno.ULTIMA.get("somiglia", 0) >= 45, (r, attese))
    pc = Finto(tavolozza=True)
    pc.preso_a, pc.angolo = 14, True
    fermati = []
    vero, cornice.ferma = cornice.ferma, lambda: fermati.append(1)
    try:
        r, d, _ = prova(pc)
    finally:
        cornice.ferma = vero
    chk("il mouse nell'angolo ferma il disegno", isinstance(r, disegno._Fermato) and fermati and not pc.premuto, r)
finally:
    disegno._aspetta_utente = vera
pc = Finto(tavolozza=True)
vero, cornice.fermato = cornice.fermato, lambda: pc.tratti >= 20
try:
    r, d, _ = prova(pc)
finally:
    cornice.fermato = vero
chk("«Ferma» o Esc: si ferma subito, col tasto del mouse alzato", isinstance(r, disegno._Fermato) and pc.tratti <= 24 and not pc.premuto, (r, pc.tratti))

# ---------------------------------------------------------------- il programma si chiude da solo a meta'
class Sparisce(Finto):
    def finestre(self):
        return super().finestre() if self.tratti < 20 else [{"app": "posta", "pid": 9, "numero": 5, "titolo": "Posta", "zona": (0, 0, *SCHERMO), "schermo": (0, 0, *SCHERMO)}]

pc = Sparisce(tavolozza=True)
r, d, _ = prova(pc)
chk("il programma si chiude a meta': si ferma subito, col tasto alzato, e lo dice", isinstance(r, disegno.ErroreDisegno) and "si è chiuso" in str(r) and pc.tratti <= 24 and not pc.premuto and not disegno.ULTIMA, (r, pc.tratti))

# ---------------------------------------------------------------- il campo del codice dietro a un «+»
class ConPiu(Finto):
    """La finestra dei colori di tanti programmi su Linux: si apre sui colori pronti, e il codice si scrive solo dopo il «+»."""
    editor = False

    def elementi(self):
        tutti = super().elementi()
        if self.finestrella != "colori" or self.editor:
            return tutti
        return [e for e in tutti if e["t"] != "Edit"] + [{"t": "RadioButton", "n": "Create custom color", "v": "", "x": 300, "y": 340, "z": (290, 330, 310, 350)}]

    def _premi(self, x, y):
        aperta = self.finestrella == "colori"
        super()._premi(x, y)
        self.editor = aperta and (self.editor or 285 < x < 315 and 325 < y < 355)

    def scrivi(self, testo):
        if self.finestrella != "colori" or self.editor:
            super().scrivi(testo)

pc = ConPiu(codice=True)
r, d, _ = prova(pc)
chk("il campo del codice sta dietro a un «+»: Jack lo apre ogni volta, e ha tutti i colori", isinstance(r, str) and d.come_colore and disegno.ULTIMA.get("somiglia", 0) >= 70 and not pc.sul_foglio, (r, d and d.come_colore, pc.sul_foglio))

# ---------------------------------------------------------------- la lavagna nel browser: si riapre com'era
class Lavagna(Finto):
    """Vuota fa vedere le scritte di benvenuto, che se ne vanno col primo tratto."""
    def schermo(self):
        img = super().schermo()
        if self.su_davvero and self.foglio.getcolors(2) == [(600 * 450, (255, 255, 255))]:
            for i in range(5):
                ImageDraw.Draw(img).line((FOGLIO[0] + 220, FOGLIO[1] + 200 + 9 * i, FOGLIO[0] + 380, FOGLIO[1] + 200 + 9 * i), fill=(150, 150, 150))
        return img

pc = Lavagna(tavolozza=True)
r, d, _ = prova(pc, "la lavagna di Excalidraw")
chk("la lavagna: si apre nel browser, e le scritte di benvenuto non la fanno passare per piena", isinstance(r, str) and "Excalidraw" in r and pc.lanciati == ["https://excalidraw.com"], (r, pc.lanciati))
bello = disegno.ULTIMA.get("somiglia", 0)

class Distratta(Lavagna):
    """A meta' disegno una linea non la sente."""
    persa = 0

    def giu(self):
        prima = self.tratti
        super().giu()
        if not self.persa and self.tratti > prima and sum(n for n, c in self.foglio.getcolors(9999) if c == (255, 255, 255)) < 0.93 * 600 * 450:
            self.persa = self.tratti

    def _riga(self, a, b):
        if self.tratti != self.persa:
            super()._riga(a, b)

pc = Distratta(tavolozza=True)
r, d, _ = prova(pc, "excalidraw")
chk("una linea che la lavagna non ha sentito si rifa'", isinstance(r, str) and pc.persa and disegno.ULTIMA.get("somiglia", 0) >= bello - 3, (r, bello, pc.persa, pc.tratti))
pc = Lavagna(tavolozza=True)
for y in range(FOGLIO[1] // 4 * 4 + 60, FOGLIO[3] - 40, 32):       # righe sottilissime, che a guardare un punto ogni quattro non si vedono
    ImageDraw.Draw(pc.fogli[0]).line((90, y - FOGLIO[1], 520, y - FOGLIO[1]), fill=(20, 20, 20))
prima = pc.fogli[0].copy()
r, d, _ = prova(pc, "excalidraw")
chk("sulla lavagna c'e' gia' un disegno dell'utente: non ci disegna sopra, e lo dice", isinstance(r, disegno.ErroreDisegno) and "c'e' gia' un disegno" in str(r) and pc.fogli[0].tobytes() == prima.tobytes(), r)
pc = Lavagna(tavolozza=True)
ImageDraw.Draw(pc.fogli[0]).ellipse((10, 10, 150, 120), fill=(200, 60, 160), outline=(0, 0, 0))
prima = pc.fogli[0].crop((10, 10, 151, 121))
r, d, _ = prova(pc, "excalidraw")
chk("se il suo disegno sta in un angolo, Jack usa il posto libero e il suo non lo tocca", isinstance(r, str) and pc.fogli[0].crop((10, 10, 151, 121)).tobytes() == prima.tobytes(), r)

# ---------------------------------------------------------------- il programma che non c'e'
pc = Finto(programmi=("Colorella", "Krita", "Blocco note"))
r, d, _ = prova(pc, "Photoshop")
chk("programma che non c'e': lo dice e propone quello che c'e'", isinstance(r, disegno.ErroreDisegno) and "«Photoshop»" in str(r) and "Krita" in str(r) and "Blocco note" not in str(r) and not pc.lanciati, r)
pc = Finto(programmi=("Blocco note",))
r, d, _ = prova(pc, "")
chk("nessun programma da disegno: propone la lavagna", isinstance(r, disegno.ErroreDisegno) and "Excalidraw" in str(r) and not pc.lanciati, r)
pc = Finto(programmi=("Blocco note", "Krita", "GNU Image Manipulation Program"), tavolozza=True)
chk("senza nome ne sceglie uno da disegno", ovunque._Disegno(pc, casa(), "basso", None)._quale("")["nome"] == "Krita")
chk("i nomi come li dice la gente", ovunque._bel_nome("GNU Image Manipulation Program") == "GIMP" and ovunque._bel_nome("Krita (x64) 5.3.0") == "Krita")

# ---------------------------------------------------------------- di chi e' la finestra (25/12/2026)
def quale(programma, *finestre, programmi=("Krita",), davanti=False):
    """Il numero della finestra scelta (10 = la prima, 11 = la seconda, 0 = il programma va aperto), o quello che dice."""
    pc = Finto(programmi=programmi)
    tutte = [{"numero": 10 + i, "titolo": t, "app": a, "pid": 10 + i, "schermo": (0, 0, *SCHERMO), "zona": (0, 0, *SCHERMO)} for i, (t, a) in enumerate(finestre)]
    pc.finestre, pc.finestra = lambda: tutte, lambda: tutte[0] if davanti else None
    try:
        return ovunque._Disegno(pc, casa(), "basso", None)._quale(programma)["numero"]
    except disegno.ErroreDisegno as e:
        return str(e)

VERA = ("Senza nome [modificato] — Krita", "krita.exe")
for che, avuto, giusto in (("una pagina del browser che ne parla", quale("Krita", ("Krita - Download - Google Chrome", "chrome.exe")), 0), ("la pagina che si chiama proprio cosi', sul Mac", quale("Krita", ("Krita", "Safari")), 0),
                           ("un documento di Word", quale("Krita", ("Come usare krita.docx - Word", "winword.exe")), 0), ("un filmato", quale("Krita", ("Krita lezione 1.mp4 - VLC", "vlc.exe")), 0), ("la cartella Krita", quale("Krita", ("Krita", "explorer.exe")), 0),
                           ("la pagina e poi il programma vero", quale("Krita", ("Krita - Firefox", "firefox.exe"), VERA), 11), ("il programma vero", quale("Krita", VERA), 10), ("senza nome, con la pagina aperta", quale("", ("Krita - Chrome", "chrome.exe")), 0),
                           ("davanti una pagina su come si disegna", quale("", ("Disegnare con GIMP", "Safari"), davanti=True), 0), ("davanti il programma vero", quale("", ("lista - Krita", "krita.exe"), davanti=True), 10),
                           ("paint.net", quale("paint.net", ("Senza titolo - paint.net 5.0.13", "paintdotnet.exe"), programmi=("paint.net",)), 10), ("Paint 3D non e' Paint", quale("Paint 3D", ("Senza nome - Paint", "mspaint.exe"), programmi=("Paint 3D",)), 0),
                           ("CorelDRAW col nome davanti", quale("CorelDRAW 2024", ("CorelDRAW 2024 - Senza titolo-1", "coreldrw.exe"), programmi=("CorelDRAW 2024",)), 10),
                           ("Photoshop senza nome nel titolo", quale("Adobe Photoshop 2025", ("casa.psd @ 66,7% (RGB/8)", "photoshop.exe"), programmi=("Adobe Photoshop 2025",)), 10),
                           ("e non un altro programma di Adobe", quale("Adobe Photoshop 2025", ("Adobe Acrobat", "acrobat.exe"), programmi=("Adobe Photoshop 2025",)), 0),
                           ("GIMP col nome lungo", quale("GNU Image Manipulation Program", ("*[Senza nome]-1.0 – GIMP", "gimp-3.0.exe"), programmi=("GNU Image Manipulation Program",)), 10)):
    chk(f"la finestra giusta: {che}", avuto == giusto, avuto)
for nome in ("Blocco note", "Word", "Microsoft PowerPoint", "Esplora file", "WhatsApp", "Google Chrome", "Outlook"):
    pc = Finto(programmi=("Krita", nome))
    r, d, _ = prova(pc, nome)
    chk(f"in {nome} non si dipinge: non lo apre, e lo dice", isinstance(r, disegno.ErroreDisegno) and "non e' un programma da disegno" in str(r) and "Krita" in str(r) and not pc.lanciati, (r, pc.lanciati))
chk("LibreOffice Draw e Chrome Canvas invece disegnano", all(quale(n, programmi=(n,)) == 0 for n in ("LibreOffice Draw", "Chrome Canvas")))

class ColBrowser(Finto):
    """Aperta c'e' gia' una pagina che parla di Colorella; il programma ancora no."""
    messe = ()

    def finestre(self):
        return [*super().finestre(), {"app": "chrome.exe", "pid": 99, "numero": 50, "titolo": "Colorella - Download - Google Chrome", "zona": (0, 0, *SCHERMO), "schermo": (0, 0, *SCHERMO)}]

    def finestra(self):
        return self.finestre()[0]

    def davanti(self, numero):
        self.messe = (*self.messe, numero)
        return True

pc = ColBrowser(tavolozza=True)
r, d, _ = prova(pc)
chk("con la pagina del programma aperta nel browser: apre il programma, e nel browser non tocca niente", isinstance(r, str) and pc.lanciati == ["Colorella"] and 50 not in pc.messe, (r, pc.lanciati, pc.messe))

# ---------------------------------------------------------------- il lavoro dell'utente, quando il foglio nuovo non arriva
class SenzaNuovo(Finto):
    """Ctrl+N qui non fa niente: il foglio davanti resta quello dell'utente."""
    segno, sua = "", "Senza nome"

    def finestre(self):
        return [{**f, "titolo": f"{self.segno}{self.sua if len(self.fogli) == 1 else 'Senza nome 2'} - Colorella"} if f["numero"] == 1 else f for f in super().finestre()]

    def tasti(self, *quali):
        if quali != ("ctrl", "n"):
            super().tasti(*quali)

class Riaperto(SenzaNuovo):
    """Si riapre da solo sul disegno di ieri; Ctrl+N funziona."""
    sua = "gatto.png"
    tasti = Finto.tasti

SUOI = (("la meta' sinistra dipinta", lambda d: d.rectangle((0, 0, 290, 450), fill=(90, 140, 200)), ""), ("righe sottili", lambda d: [d.line((20, y, 580, y), fill=(60, 60, 60)) for y in range(30, 440, 32)], ""),
        ("un fondo colorato", lambda d: d.rectangle((0, 0, 600, 450), fill=(250, 245, 238)), ""), ("una cornice", lambda d: d.rectangle((0, 0, 599, 449), outline=(20, 20, 20), width=12), "*"), ("una riga sola", lambda d: d.line((30, 31, 95, 31), fill=(60, 60, 60)), ""))
for che, fai, segno in SUOI:
    pc = SenzaNuovo(tavolozza=True, aperto=True)
    pc.segno = segno
    fai(ImageDraw.Draw(pc.fogli[0]))
    prima = pc.fogli[0].tobytes()
    r, d, _ = prova(pc)
    chk(f"il foglio nuovo non si apre, e sul suo c'e' {che}: nemmeno un tratto, e lo dice", isinstance(r, disegno.ErroreDisegno) and "lavoro dell'utente" in str(r) and "Non ho toccato niente" in str(r) and pc.fogli[0].tobytes() == prima and not pc.tratti, (r, pc.tratti))
pc = SenzaNuovo(tavolozza=True, aperto=True)
r, d, _ = prova(pc)
chk("se il suo foglio e' tutto bianco invece ci disegna", isinstance(r, str) and r.startswith("Disegno finito"), r)
for aperto in (False, True):
    pc = Riaperto(tavolozza=True, aperto=aperto)
    SUOI[0][1](ImageDraw.Draw(pc.fogli[0]))
    prima = pc.fogli[0].tobytes()
    r, d, _ = prova(pc)
    chk(f"il programma si riapre sul disegno di ieri ({'gia' if aperto else 'non'} aperto): ne prende uno nuovo", isinstance(r, str) and len(pc.fogli) == 2 and pc.fogli[0].tobytes() == prima, (r, len(pc.fogli)))

class SenzaAnnulla(Finto):
    def tasti(self, *quali):
        if quali != ("ctrl", "z"):
            super().tasti(*quali)

pc = SenzaAnnulla(attrezzo="selezione", nomi=False, tavolozza=True)
r, d, _ = prova(pc)
chk("il tratto di prova e' rimasto sul foglio: non dice «non ho toccato niente»", isinstance(r, disegno.ErroreDisegno) and "Non ho toccato" not in str(r) and "e' rimasto un mio tratto" in str(r), r)

# ---------------------------------------------------------------- un avviso del programma a meta' disegno
class Avviso(Finto):
    """«Aggiornamento disponibile», davanti al foglio: i trascinamenti premerebbero i suoi pulsanti."""
    testardo, colpi, esc, arrivato = False, 0, 0, False

    def giu(self):
        if self.tratti == 12 and not self.arrivato and self._dentro(*self.qui):
            self.finestrella, self.arrivato = "avviso", True
        self.colpi += self.finestrella == "avviso" and 250 <= self.qui[0] < 600 and 200 <= self.qui[1] < 400
        super().giu()

    def tasti(self, *quali):
        self.esc += quali == ("esc",) and self.finestrella == "avviso"
        if not (self.testardo and self.finestrella == "avviso"):
            super().tasti(*quali)

pc = Avviso(tavolozza=True)
r, d, _ = prova(pc)
chk("un avviso a meta': lo chiude con Esc, finisce il disegno e lo racconta", isinstance(r, str) and pc.esc == 1 and pc.colpi <= 1 and "ho chiuso con Esc un avviso" in r and disegno.ULTIMA.get("somiglia", 0) >= 80, (r, pc.colpi, pc.esc))
pc = Avviso(tavolozza=True)
pc.testardo = True
r, d, _ = prova(pc)
chk("un avviso che non si chiude: si ferma, e non dice che il disegno e' finito", isinstance(r, disegno.ErroreDisegno) and "NON FINITO" in str(r) and pc.colpi <= 1 and not disegno.ULTIMA and not pc.premuto, (r, pc.colpi))

# ---------------------------------------------------------------- dal lato del server
W, M, L = "Windows", "macOS", "Linux"
for frase, nome in (("disegna una casa in GIMP", "GIMP"), ("dipingi un tramonto su Krita", "Krita"), ("draw a cat in Photoshop", "Photoshop"), ("disegna un gatto sulla lavagna di Excalidraw", "Excalidraw")):
    chk(f"«{frase}» lo disegna Jack", lavoro_pc.disegno_chiesto(frase, True) and dove_disegnare.nominato(frase).lower() == nome.lower(), dove_disegnare.nominato(frase))
chk("«disegna una casa» su Windows resta di Paint", not dove_disegnare.programma({}, "disegna una casa", W))
chk("Paint per nome resta Paint", not dove_disegnare.programma({"programma": "Paint"}, "disegna una casa in Paint", W))
chk("una pinta di birra non e' Pinta", not dove_disegnare.nominato("disegna una pinta di birra"))
for frase in ("disegna un uomo con una pinta di birra", "disegna una donna con la pinta in mano", "disegna un uomo che beve in una pinta", "disegna un maestro che scrive sulla lavagna", "disegna una classe con la lavagna", "disegna un'aula con una lavagna e dei banchi",
              "disegna una maestra che spiega alla lavagna", "disegna una ragazza con lo sketchbook in mano", "disegna un pittore con un paintbrush", "draw a teacher writing on the whiteboard", "draw a girl with a sketchbook", "disegna dei fiori disegnati sulla lavagna"):
    chk(f"«{frase}»: e' il soggetto, non il programma", not dove_disegnare.nominato(frase), dove_disegnare.nominato(frase))
for frase, nome in (("disegna una casa con Pinta", "Pinta"), ("disegna un gatto sulla lavagna", "Excalidraw"), ("disegna su una lavagna un gatto", "Excalidraw"), ("disegna un gatto con la lavagna di Excalidraw", "Excalidraw"), ("draw a cat on the whiteboard", "Excalidraw"),
                    ("disegna una pinta di birra in GIMP", "GIMP"), ("disegna un maestro che scrive sulla lavagna in Krita", "Krita"), ("disegnami un gatto nella lavagna online", "Excalidraw"), ("disegna un fiore in Sketchbook", "Sketchbook")):
    chk(f"«{frase}»: {nome}", dove_disegnare.nominato(frase) == nome, dove_disegnare.nominato(frase))
chk("una versione scritta male non fa cadere la richiesta", not dove_disegnare.sa({"versione": "²"}) and not dove_disegnare.sa({"versione": "19b"}) and dove_disegnare.sa({"versione": 21}))
chk("un PC con Jack vecchio lo dice", dove_disegnare.manca({"versione": "18"}) if not dove_disegnare.sa({"versione": "18"}) else False)

# ---------------------------------------------------------------- la richiesta arriva al PC giusto, col nome del programma
import asyncio, base64, io   # noqa: E401
from app import ai_router, collegamento_pc, generatore, media, piani, pc_schermo   # noqa: E402

chiamate = []
async def chiedi_finto(utente, pc, azione, args=None, attesa=60):
    chiamate.append((azione, dict(args or {})))
    buf = io.BytesIO(); Image.new("RGB", (30, 20), "orange").save(buf, "JPEG")
    return {"ok": True, "testo": "Disegno finito in GIMP: 20 colori.", "foto": base64.b64encode(buf.getvalue()).decode(),
            "disegno": {"id": f"d{len(chiamate)}", "qualita": args.get("dettaglio"), "secondi": 200, "colori": "arancione 60%", "dove": args.get("programma") or "Krita"}}

def opera(prompt, formato="orizzontale"):
    buf = io.BytesIO(); casa().save(buf, "PNG")
    return "image/png", buf.getvalue()

def chiede(frase, sistema, versione="21", argomenti=None):
    chiamate.clear()
    stato = {"luogo_pc": {"pc": "p", "pc_nome": "PC2", "cartella": str(RADICE)}, "username": "pittore", "conv_id": "c" + frase[:9], "modo": "auto", "schermo_ok": {"p"}, "model": ai_router.MODELLO_GENERICO,
             "pc_utente": [{"id": "p", "nome": "PC2", "acceso": True, "versione": versione, "sistema": sistema}], "chiesto": frase, "media": [], "prefs": {}, "pulsanti": True}
    return asyncio.run(ai_router._esegui_schermo(stato, "pc_disegna_testo", argomenti or {"descrizione": "a house with a red roof"})), stato

veri = (collegamento_pc.chiedi, generatore.genera_opera, piani.prenota_foto, media.salva_media)
collegamento_pc.chiedi, generatore.genera_opera = chiedi_finto, opera
piani.prenota_foto, media.salva_media = lambda u, standard=False: {"modello": "", "nota": ""}, lambda u, t, d: "/media/opera.png"
eventi = []
ai_router._EVENTI.set(lambda tipo, dato="": eventi.append((tipo, dato)))
try:
    esito, st = chiede("disegna una casa in GIMP", "Windows")
    chk("«in GIMP»: al PC arriva il disegno per GIMP, svelto", chiamate and chiamate[-1][0] == "schermo_disegna" and chiamate[-1][1].get("programma") == "GIMP" and chiamate[-1][1].get("dettaglio") == "basso", [(a, sorted(b)) for a, b in chiamate])
    chk("senza chiedere la qualita' coi pulsanti", not any(t == "scelta" for t, _ in eventi))
    chk("e quello che si dice in chat parla di GIMP", any("GIMP" in str(d) for t, d in eventi if t == "stato") and "Paint" not in esito.replace("paint.net", ""), (esito, eventi[-3:]))
    esito, _ = chiede("disegna una casa in GIMP alla massima qualità", "Windows")
    chk("la qualita' chiesta a parole vale anche li'", chiamate[-1][1].get("dettaglio") == "massimo", chiamate[-1][1].get("dettaglio"))
    esito, _ = chiede("disegna una casa", "Windows")
    chk("«disegna una casa» su Windows: Paint, come sempre", chiamate and "programma" not in chiamate[-1][1], chiamate and sorted(chiamate[-1][1]))
    esito, _ = chiede("disegna una casa", "macOS")
    chk("sul Mac: il programma lo sceglie il Mac", chiamate and chiamate[-1][0] == "schermo_disegna" and not chiamate[-1][1].get("programma"), esito)
    esito, _ = chiede("disegna una casa in Krita", "Linux", "18")
    chk("un Jack vecchio sul PC: lo dice, e non disegna in Paint al posto di Krita", not chiamate and "NON DISEGNATO" in esito, (esito, chiamate))
finally:
    collegamento_pc.chiedi, generatore.genera_opera, piani.prenota_foto, media.salva_media = veri
chk("sul PC: Paint per nome, o senza nome, resta alla sua strada", not (os.name == "nt" and ovunque.tocca_a_me({"programma": "Paint"})) and ovunque.tocca_a_me({"programma": "GIMP"}))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
