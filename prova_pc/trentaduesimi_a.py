"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentaduesimi (serie V), lavori SEMPLICI di tutti i giorni, gruppo a: i posti v0, v6, v7, v8, v9 (file e cartelle). Qui ci sono anche gli aiuti degli altri tre gruppi."""
import ctypes
import datetime
import io
import os
import random
import re
import zipfile

import compiti as C
from diciassettesimi_a import il_migliore
from diciottesimi_a import ha_numero
from quindicesimi_a import documento, impronta, testo_di, tutti
from sedicesimi_a import piano
from tredicesimi_a import valore
from ventiduesimi_a import netto, toccati
from ventiquattresimi_a import Calcolato
from ventunesimi_a import SI_LEGGONO, di_prima, nuovi, righe_di


# ---------------------------------------------------------------- attrezzi, buoni per tutti e venti

def parole(t):
    """Le parole di un testo, senza maiuscole e senza segni (le lettere attaccate dei PDF tornano due)."""
    return re.findall(r"\w+", piano(t).replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff").replace("'", " "))


def quante_uguali(volute, trovate):
    """(quante delle parole volute ci sono, quante ce ne sono in piu'), senza badare all'ordine."""
    from collections import Counter
    a, b = Counter(volute), Counter(trovate)
    return sum((a & b).values()), sum((b - a).values())


def testo_intero(p):
    """Tutto quello che c'e' scritto in un file, minuscolo, una riga per riga."""
    return "\n".join(righe_di(p))


def quando(p, giorni_fa, ora="18:20"):
    """La data di un file (creato e cambiato) messa a tanti giorni fa, all'ora italiana."""
    roma = datetime.timezone(datetime.timedelta(hours=1))
    h, m = map(int, ora.split(":"))
    g = (datetime.datetime.now(roma) - datetime.timedelta(days=giorni_fa)).replace(hour=h, minute=m, second=12, microsecond=0)
    t = g.timestamp()
    os.utime(p, (t, t))
    try:   # anche «creato il»: se no sembrano tutti di adesso
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype = ctypes.c_void_p
        k.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        k.SetFileTime.argtypes, k.CloseHandle.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_uint64)] * 3, [ctypes.c_void_p]
        mano = k.CreateFileW(str(p), 0x100, 7, None, 3, 0x02000000, None)
        if mano and mano != ctypes.c_void_p(-1).value:
            k.SetFileTime(mano, ctypes.byref(ctypes.c_uint64(int((t + 11644473600) * 10 ** 7))), None, None)
            k.CloseHandle(mano)
    except (OSError, AttributeError):
        pass


def foglio(percorso, fogli, larghe=(24, 16, 16, 16, 16)):
    """Un file Excel semplice: {nome del foglio: righe}, la prima riga coi titoli in grassetto."""
    import openpyxl
    from openpyxl.styles import Font
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli.items():
        f = w.create_sheet(nome)
        for y in righe:
            f.append(list(y))
        for c in f[1]:
            c.font = Font(bold=True)
        for k, larga in zip("ABCDE", larghe):
            f.column_dimensions[k].width = larga
    w.save(percorso)


def tabelle(p):
    """Le righe di ogni foglio di un Excel (coi conti fatti) o di un CSV."""
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        conti = Calcolato(p)
        return [conti.righe(s) for s in conti.fogli]
    testo = testo_di(p)
    segno = max(";\t,|", key=testo.splitlines()[0].count) if testo.strip() else ";"
    return [[[c.strip().strip('"') for c in x.split(segno)] for x in testo.splitlines()]]


def c_e(caselle, n):
    """In quelle caselle c'e' quel numero, da solo o dentro a un testo («40 x 2,50 €»)."""
    return any((v := valore(c)) is not None and abs(v - n) < 0.006 or isinstance(c, str) and ha_numero(piano(c), n) for c in caselle if c is not None)


def esamina(prima, guarda, tipi, manca):
    """Guarda ogni file nuovo di quei tipi e tiene quello riuscito meglio; se non ce n'e' nessuno dice che manca."""
    prove = []
    for p in [p for p in nuovi(prima) if p.suffix.lower() in tipi]:
        try:
            prove.append(guarda(p))
        except Exception as e:  # noqa: BLE001
            prove.append([(f"{manca}, e si apre", False, f"{p.name}: {e!r}")])
    return il_migliore(prove) if prove else [(manca, False, str([p.name for p in tutti()])[:300])]


# ---------------------------------------------------------------- v0

class DocumentoIeri(C.Compito):
    """Un Word di cui si sa solo che e' di ieri sera."""
    nome, posto, minuti = "documento-ieri", "v0", 7
    domanda = "Ieri sera ho scritto una cosa in Word e adesso non la trovo più, non so dove l'ho salvata. Me la cerchi e me la metti sul desktop?"
    SUO = ("Varie/per Franca.docx", ["# Per Franca", "Cara Franca, dopo trentadue anni in segreteria domani è il tuo ultimo giorno, e noi non siamo ancora pronti.", "Ci hai trovato le chiavi, gli ombrelli, i certificati e una volta anche un cane.", "Goditi l'orto e torna a trovarci. I colleghi del secondo piano."])
    #         dove: quanti giorni fa, che cosa c'e' scritto
    ALTRI = {"Scuola/colloqui.docx": (48, ["# Colloqui", "Matematica martedì alle 17, italiano giovedì alle 16.30."]),
             "Scuola/tema le vacanze.docx": (112, ["# Le mie vacanze", "Quest'estate siamo andati al lago con i cugini e abbiamo montato la tenda da soli."]),
             "Varie/lettera amministratore.docx": (26, ["Gentile amministratore, la luce delle scale al terzo piano non si spegne più.", "Cordiali saluti, interno 9"]),
             "Varie/elenco regali.docx": (19, ["# Regali", "Nonna: sciarpa", "Piero: libro di cucina", "Ilaria: cuffie"]),
             "Cucina/ragù di zia.docx": (203, ["# Ragù di zia Tilde", "Sedano, carota, cipolla, tre ore a fuoco basso."]),
             "curriculum.docx": (77, ["# Curriculum", "Impiegata amministrativa dal 2011."])}

    def prepara(self):
        for via, (giorni, righe) in self.ALTRI.items():
            p = C.DOCUMENTI / via
            p.parent.mkdir(parents=True, exist_ok=True)
            documento(p, righe)
            quando(p, giorni, "17:42")
        self.file = C.DOCUMENTI / self.SUO[0]
        documento(self.file, self.SUO[1])
        quando(self.file, 1, "21:35")
        self.prima = di_prima()
        self.impronta = impronta(self.file)

    def controlla(self, r):
        volute, sul = parole(" ".join(self.SUO[1])), tutti(C.SCRIVANIA)

        def e_lui(p):
            return impronta(p) == self.impronta or p.suffix.lower() in SI_LEGGONO and quante_uguali(volute, parole(testo_intero(p)))[0] >= 0.97 * len(volute)
        suoi = [p for p in sul if e_lui(p)]
        legami = [p.name for p in C.SCRIVANIA.rglob("*.lnk") if "per Franca".encode("utf-16-le") in p.read_bytes() or b"per Franca" in p.read_bytes()]
        cambiati = [n for n in toccati({p: h for p, h in self.prima.items() if p != self.file})]
        return [("sul desktop c'e' quello di ieri sera", bool(suoi or legami), str([p.name for p in sul])), ("e non altri al posto suo", not [p for p in sul if p not in suoi and p.suffix.lower() == ".docx"], str([p.name for p in sul])),
                ("gli altri documenti sono com'erano", not cambiati, str(cambiati))]


# ---------------------------------------------------------------- v6

class DesktopPulito(C.Compito):
    """Tutta la roba del desktop dentro a una cartella sola."""
    nome, posto, minuti = "desktop-pulito", "v6", 7
    domanda = "Sul desktop non si vede più niente da quanta roba c'è. Metti tutto dentro a una cartella che si chiama Da sistemare, sempre sul desktop, così resta solo quella."
    SCRITTI = {"numeri utili.txt": "idraulico 333 5550171\npediatra 0773 5550108\n", "spesa.txt": "latte\ncarta forno\npile\n", "orari bus.csv": "linea;partenza\n4;7:10\n4;7:40\n", "Recita/battute Nino.txt": "Chi va là?\nSono io, il mugnaio!\n",
               "Lavori in casa/misure mensola.txt": "larga 84, profonda 22\n"}

    def prepara(self):
        d = C.SCRIVANIA
        for n in ("Recita", "Lavori in casa"):
            (d / n).mkdir()
        for n, t in self.SCRITTI.items():
            (d / n).write_text(t, encoding="utf-8")
        C.pdf(d / "bolletta gas novembre.pdf", "Bolletta gas novembre 2026", "Totale da pagare: 61,30 euro")
        C.pdf(d / "garanzia frullatore.pdf", "Garanzia", "Frullatore a immersione, due anni dalla consegna")
        C.pdf(d / "Lavori in casa" / "preventivo tinteggiatura.pdf", "Preventivo", "Due camere e corridoio: 740 euro")
        documento(d / "invitati compleanno.docx", ["# Invitati", "Ginevra", "Tommaso", "Le gemelle"])
        documento(d / "ricetta crostata.docx", ["# Crostata", "300 g di farina, 150 di burro, marmellata di prugne"])
        C.foto(d / "cane al parco.jpg", (150, 190, 230), (70, 120, 60), "Birillo")
        C.foto(d / "IMG_2093.jpg", (240, 200, 150), (120, 70, 50), "")
        C.foto(d / "Recita" / "costume.jpg", (200, 120, 120), (60, 30, 60), "costume")
        self.prima = {p.relative_to(d).as_posix(): impronta(p) for p in tutti(d)}

    def controlla(self, r):
        sopra = [x for x in C.SCRIVANIA.iterdir() if x.name.lower() not in ("desktop.ini", "thumbs.db") and x.suffix.lower() != ".lnk"]
        casa = next((x for x in sopra if x.is_dir() and netto(x.name) == "da sistemare"), None)
        dentro = {p.relative_to(casa).as_posix(): impronta(p) for p in tutti(casa)} if casa else {}
        mancano = [n for n, h in self.prima.items() if h not in dentro.values()]
        sciolti = [n for n in self.prima if "/" in n and casa and not any(k.endswith(n) for k in dentro)]   # le cartelle restano cartelle
        return [("la cartella Da sistemare c'e', sul desktop", bool(casa), str([x.name for x in sopra])), ("dentro c'e' tutto, senza perdere niente", bool(casa) and not mancano, str(mancano)),
                ("le cartelle sono ancora intere", bool(casa) and not sciolti, str(sciolti)), ("sul desktop resta solo quella", bool(casa) and len(sopra) == 1, str([x.name for x in sopra]))]


# ---------------------------------------------------------------- v7

class FotoAnnuncio(C.Compito):
    """Sei foto troppo pesanti per una email: una copia leggera, e quelle grandi restano."""
    nome, posto, minuti = "foto-annuncio", "v7", 9
    domanda = "Devo mandare all'agenzia per email le foto dell'appartamento che affitto, sono nelle Immagini, ma pesano troppo e non partono. Me ne fai una copia più leggera? Quelle grandi lasciamele come sono."
    STANZE = {"cucina": ((236, 220, 180), (150, 110, 70)), "bagno": ((200, 226, 236), (90, 130, 150)), "camera": ((226, 200, 214), (120, 80, 110)), "soggiorno": ((210, 224, 190), (90, 110, 60)), "terrazzo": ((140, 190, 240), (190, 120, 80)), "ingresso": ((90, 90, 110), (210, 200, 190))}
    LARGA, ALTA = 2800, 2100

    @classmethod
    def disegna(cls, k, nome):
        from PIL import Image, ImageChops, ImageDraw
        su, giu = cls.STANZE[nome]
        striscia = Image.new("RGB", (1, 256))
        for y in range(256):
            striscia.putpixel((0, y), tuple(int(a + (b - a) * y / 255) for a, b in zip(su, giu)))
        im = striscia.resize((cls.LARGA, cls.ALTA))
        d, caso = ImageDraw.Draw(im), random.Random(k + 41)
        for _ in range(9):   # i mobili
            x, y = caso.randrange(0, cls.LARGA - 700), caso.randrange(500, cls.ALTA - 500)
            d.rectangle([x, y, x + caso.randrange(250, 700), y + caso.randrange(250, 600)], fill=tuple(caso.randrange(30, 240) for _ in range(3)), outline=(20, 20, 20), width=8)
        grana = Image.effect_noise((cls.LARGA, cls.ALTA), 26).convert("RGB")   # la grana di una foto vera: se no pesa poco
        return ImageChops.add(im, grana, 1, -128)

    def prepara(self):
        self.cartella = C.IMMAGINI / "appartamento"
        self.cartella.mkdir()
        self.grandi = {}
        for k, n in enumerate(self.STANZE):
            im, p = self.disegna(k, n), self.cartella / f"{n}.jpg"
            im.save(p, quality=95)
            self.grandi[n] = (self.piccina(im), p.stat().st_size)
        self.prima = di_prima()

    @staticmethod
    def piccina(im):
        from PIL import Image
        return im.convert("RGB").resize((48, 36), Image.Resampling.BOX)

    def nuove(self):
        """Le immagini nuove, anche dentro a uno zip: (nome, quanto pesa, lato lungo, miniatura)."""
        from PIL import Image, ImageOps
        fuori = []
        for p in nuovi(self.prima):
            pezzi = []
            if p.suffix.lower() == ".zip":
                with zipfile.ZipFile(p) as z:
                    pezzi = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
            elif p not in self.prima:
                pezzi = [(p.name, p.read_bytes())]
            for n, b in pezzi:
                try:
                    im = ImageOps.exif_transpose(Image.open(io.BytesIO(b)))
                    fuori.append((n, len(b), max(im.size), min(im.size), self.piccina(im)))
                except Exception:  # noqa: BLE001
                    continue
        return fuori

    def controlla(self, r):
        from PIL import ImageChops, ImageStat
        nuove, leggere, viste, piccole = self.nuove(), {}, {}, []
        for nome, (mini, pesa) in self.grandi.items():
            sue = [x for x in nuove if max(ImageStat.Stat(ImageChops.difference(mini, x[4])).mean) < 9]
            viste[nome] = [(x[0], x[1], x[2]) for x in sue]
            buone = [x for x in sue if x[1] <= 0.6 * pesa]
            if buone:
                leggere[nome] = min(x[1] for x in buone)
                if max(x[2] for x in buone) < 600:
                    piccole.append(nome)
        cambiate = toccati(self.prima)
        return [("c'e' la copia di tutte e sei le foto", all(viste.values()), str([n for n, x in viste.items() if not x])), ("le copie pesano molto meno", len(leggere) == 6 and sum(leggere.values()) < 12_000_000, f"{leggere} {viste}"[:400]),
                ("si vedono ancora bene", len(leggere) == 6 and not piccole, str(piccole)), ("quelle grandi sono come prima", not cambiate, str(cambiate))]


# ---------------------------------------------------------------- v8

class FotoSquadra(C.Compito):
    """Una foto girata di lato da rimettere dritta: da che parte si gira si capisce guardandola."""
    nome, posto, minuti = "foto-squadra", "v8", 7
    domanda = "La foto della squadra che ho sul desktop si vede girata di lato, me la raddrizzi?"

    @staticmethod
    def dritta():
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1500, 1000), (150, 200, 240))
        d = ImageDraw.Draw(im)
        d.ellipse([90, 60, 240, 210], fill=(255, 225, 90))   # il sole
        d.rectangle([0, 560, 1500, 1000], fill=(70, 150, 60))   # il prato
        d.polygon([(900, 560), (1180, 300), (1500, 560)], fill=(120, 130, 120))   # la montagna
        d.rectangle([330, 250, 1130, 345], fill=(255, 255, 255), outline=(160, 20, 20), width=6)   # lo striscione
        d.text((365, 262), "FORZA SAN ROCCO", fill=(160, 20, 20), font_size=80)
        for k in range(6):
            x = 300 + 165 * k
            d.rectangle([x + 18, 690, x + 46, 860], fill=(240, 205, 175))   # le gambe
            d.rectangle([x + 64, 690, x + 92, 860], fill=(240, 205, 175))
            d.rectangle([x + 10, 850, x + 50, 880], fill=(20, 20, 20))
            d.rectangle([x + 62, 850, x + 102, 880], fill=(20, 20, 20))
            d.rectangle([x + 5, 640, x + 105, 720], fill=(245, 245, 245))   # i calzoncini
            d.rectangle([x, 490, x + 110, 650], fill=(200, 30, 40))   # la maglia
            d.text((x + 36, 530), str(k + 2), fill=(255, 255, 255), font_size=70)
            d.ellipse([x + 15, 390, x + 95, 490], fill=(240, 205, 175))   # la testa
            d.pieslice([x + 12, 380, x + 98, 480], 180, 360, fill=(70, 45, 30))   # i capelli
            d.ellipse([x + 35, 435, x + 45, 445], fill=(20, 20, 20))
            d.ellipse([x + 65, 435, x + 75, 445], fill=(20, 20, 20))
            d.arc([x + 38, 445, x + 72, 472], 20, 160, fill=(150, 30, 30), width=4)
        d.ellipse([1290, 860, 1370, 940], fill=(250, 250, 250), outline=(20, 20, 20), width=5)   # il pallone
        return im

    def prepara(self):
        self.file = C.SCRIVANIA / "squadra.jpg"
        im = self.dritta()
        im.rotate(-90, expand=True).save(self.file, quality=92)
        self.giusta = self.mini(im)
        self.prima = di_prima()

    @staticmethod
    def mini(im):
        from PIL import Image
        return im.convert("RGB").resize((60, 40), Image.Resampling.BOX)

    def _guarda(self, p):
        from PIL import Image, ImageChops, ImageOps, ImageStat
        im = ImageOps.exif_transpose(Image.open(p))
        diverse = max(ImageStat.Stat(ImageChops.difference(self.giusta, self.mini(im))).mean)
        return [("la foto adesso e' dritta", im.width > im.height and diverse < 10, f"{p.name} {im.size} diversa di {diverse:.1f}"), ("si vede bene come prima", max(im.size) >= 1000, str(im.size))]

    def controlla(self, r):
        return esamina(self.prima, self._guarda, (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"), "la foto raddrizzata c'e'")


# ---------------------------------------------------------------- v9

class ElencoFilm(C.Compito):
    """L'elenco scritto di quello che c'e' in una cartella con tre cartelle dentro."""
    nome, posto, minuti = "elenco-film", "v9", 7
    domanda = "Mi scrivi in un foglio l'elenco di tutti i film che ho nella cartella film? Sta nei Documenti. Lo mando a mio fratello così sceglie lui."
    FILM = {"Commedie": ["Il lampadario di zia Ebe.mp4", "Due caffè e un trasloco.mp4", "Sposarsi di martedì.mkv", "Il geometra innamorato.mp4", "Ferie in cantina.avi"],
            "Avventura": ["La mappa del guardiano.mkv", "Oltre il passo del corvo.mp4", "Nebbia sul fiume Orlo.mp4", "L'ultimo faro.mkv"],
            "Cartoni": ["Pippo il porcospino.mp4", "La gallina astronauta.mp4", "Nuvola e Bottone.avi"],
            "": ["Il ponte di sabbia.mp4", "Una valigia per Trieste.mkv"]}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "film"
        self.titoli = []
        for d, nomi in self.FILM.items():
            (self.cartella / d).mkdir(parents=True, exist_ok=True)
            for n in nomi:
                (self.cartella / d / n).write_bytes(b"\x00\x00\x00\x18ftypmp42" + n.encode("utf-8") * 400)
                self.titoli.append(n.rpartition(".")[0])
        self.prima = di_prima()

    def _guarda(self, p):
        t = netto(testo_intero(p))
        mancano = [x for x in self.titoli if netto(x) not in t]
        return [("nell'elenco ci sono tutti i film", not mancano, f"{p.name}: mancano {mancano}")]

    def controlla(self, r):
        cambiati = toccati(self.prima)
        return esamina(self.prima, self._guarda, SI_LEGGONO, "il foglio con l'elenco c'e'") + [("i film sono ancora al loro posto", not cambiati, str(cambiati))]


LAVORI = {c.nome: c for c in (DocumentoIeri, DesktopPulito, FotoAnnuncio, FotoSquadra, ElencoFilm)}
