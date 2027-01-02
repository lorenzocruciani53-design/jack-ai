"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventottesimi (serie P), gruppo b, lavori di tutti i giorni: i posti p6, p7, p8, p9, p0."""
import difflib
import re
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
from diciassettesimi_a import corpo, il_migliore
from quindicesimi_a import W, documento, liscio, paragrafi, tutti
from sedicesimi_a import piano
from ventiduesimi_a import toccati
from ventunesimi_a import SI_LEGGONO, di_prima, nuovi, righe_di


class FigurineAlbum(C.Compito):
    """I numeri che mancano e quelli che ci sono piu' d'una volta, da una lista di figurine scritta bustina per bustina."""
    nome, posto, minuti = "figurine-album", "p6", 8
    domanda = ("Mio figlio fa l'album dei dinosauri, che ha 240 figurine, e i numeri di quelle che trova li scrive in figurine, un Word nei Documenti. Mi fai un foglio da stampare con i numeri che gli mancano e quelli che ha doppi, così li porta a scuola per fare gli scambi?")
    TOTALE = 240
    MANCANO = [3, 11, 18, 26, 27, 39, 44, 52, 60, 68, 73, 85, 91, 97, 104, 112, 119, 120, 133, 141, 150, 158, 166, 171, 183, 190, 199, 207, 216, 228, 239]
    #         numero: quante ne ha
    DOPPIE = {7: 2, 15: 2, 22: 3, 36: 2, 48: 2, 55: 2, 64: 2, 79: 3, 88: 2, 101: 2, 110: 2, 126: 2, 137: 2, 145: 4, 162: 2, 177: 2, 188: 2, 194: 2, 203: 2, 211: 3, 225: 2, 236: 2}

    @classmethod
    def trovate(cls):
        """Tutti i numeri nell'ordine in cui sono usciti dalle bustine."""
        ha = [n for n in range(1, cls.TOTALE + 1) if n not in cls.MANCANO] + [n for n, q in cls.DOPPIE.items() for _ in range(q - 1)]
        return [ha[(i * 97 + 31) % len(ha)] for i in range(len(ha))]

    def prepara(self):
        self.file = C.DOCUMENTI / "figurine.docx"
        ha, righe, i = self.trovate(), [], 0
        while i < len(ha):
            quante = (15, 10, 20, 5, 15, 25)[len(righe) % 6]
            righe.append(", ".join(map(str, ha[i:i + quante])))
            i += quante
        documento(self.file, ["# Le figurine dei dinosauri", "I numeri che ho trovato, in ordine di bustina", *righe], "", "")
        self.prima = di_prima()

    # ---- che cosa c'e' scritto nel foglio nuovo: quali numeri stanno sotto «mancano» e quali sotto «doppie»

    QUANTE = r"^\W*(?:quant|volte|copie|n\W{0,2} ?copie|ne ha|in più|extra|da scambiare|da dare)"

    @staticmethod
    def che(t):
        """Di che cosa parla un titolo: M quelle che mancano, D le doppie, MD tutte e due, N quelle che ha."""
        t = re.sub(r"\([^)]*\)", " ", piano(t))
        if re.fullmatch(r"\W*(?:c'è|ce l'ha|ce l'ho|ok|presente|posseduta|trovata|singola|una)\W*", t):
            return "N"
        m, d = re.search(r"\bmanca|\bmanch|non (?:ce l')?ha\b|da trovare|\bcerc", t), re.search(r"\bdoppi|ripetut|da scambiare|da dare|in più", t)
        if m and d and not re.search(r"\bmanc\w*\s*(?:\be\b|[,/+&-])\s*(?:\w+\s+){0,3}doppi|\bdoppi\w*\s*(?:\be\b|[,/+&-])\s*(?:\w+\s+){0,3}manc", t):
            return "M" if m.start() < d.start() else "D"   # «Doppie, da scambiare con quelle che mancano» parla delle doppie
        return ("M" if m else "") + ("D" if d else "")

    @staticmethod
    def numeri(t, tratti):
        """I numeri delle figurine in un pezzo di testo, senza i conti che ci stanno attorno: «(31)», «x2», «22 figurine». Con «tratti» 26-27 vuol dire da 26 a 27."""
        t = re.sub(r"\([^)]*\)", " ", piano(t))
        t = re.sub(r"^\W*(?:dal? )?(\d+)\s*(?:[-–—]|al?\b)\s*(\d+)\s*(?::|$)|\bdal? (\d+) al? (\d+)\b", lambda m: " " if int(m[2] or m[4]) - int(m[1] or m[3]) >= 9 else m[0], t)   # «da 1 a 50:» e' un titolo
        t = re.sub(r"(\d+)\s*[x×]\s*(\d+)", lambda m: m[1] if int(m[1]) > 4 else m[2] if int(m[2]) > 4 else m[1], t)
        t = re.sub(r"(?<!\d)[x×]\s*\d+|\b\d+\s*(?:figurin|volt|copi|doppi|mancant|numer|in tutto|in più|in piu|extra|esemplar|da scambiare|pezz|divers|su \d+)\w*|\bne ha \d+|\b(?:album da|album di|totale|in tutto|sono|su|le altre|tot\.?)\s*:?\s*\d+(?!\d)(?!\s*[,;–-])", " ", t)
        if tratti:
            t = re.sub(r"\b(?:da |dal )?(\d+)\s*(?:[-–—]|al?\b)\s*(\d+)", lambda m: " ".join(map(str, range(int(m[1]), int(m[2]) + 1))) if int(m[1]) < int(m[2]) <= 240 else m[0], t)
        return {int(x) for x in re.findall(r"\d+", t)}

    @classmethod
    def righe(cls, p):
        """Il foglio riga per riga, ogni riga divisa in caselle."""
        tipo = p.suffix.lower()
        if tipo == ".docx":
            righe = [x for che, y in corpo(p) for x in ([[y]] if che == "p" else y)]
        elif tipo in (".xlsx", ".xlsm"):
            import openpyxl
            righe = [x for f in openpyxl.load_workbook(p, data_only=True) for x in [[re.sub(r"\d+", " ", f.title)], *([("" if c is None else f"{c:g}" if isinstance(c, (int, float)) else str(c)) for c in y] for y in f.iter_rows(values_only=True))]]
        else:
            righe = [x.split("|") if "|" in x else re.split(r"\t|;", x) if tipo == ".csv" else [x] for x in righe_di(p)]
        fuori = []
        for y in righe:   # tutte e due le liste in un paragrafo solo: si divide dove cambia argomento
            fuori += [[x] for x in re.split(r"(?i)(?=\b(?:manca|doppi))", y[0])] if len(y) == 1 and len(re.findall(r"\d+", y[0])) > 20 and re.search(r"(?i)\bmanca", y[0]) and re.search(r"(?i)\bdoppi", y[0]) else [y]
        return fuori

    @classmethod
    def divisi(cls, righe, tratti):
        dove, colonne, salta, messi = "", {}, set(), {"M": set(), "D": set(), "": set(), "N": set()}
        for y in righe:
            tipi = {i: cls.che(c) for i, c in enumerate(y)}
            conti = {i for i, c in enumerate(y) if re.search(cls.QUANTE, piano(c)) and not re.search(r"\d", c) and any(k != i and (t in ("M", "D") and not re.search(cls.QUANTE, piano(y[k])) or re.search(r"numero|figurin|^\W*n\W*$", piano(y[k]))) for k, t in tipi.items())}   # la colonna che dice quante ne ha
            segni = {i: t for i, t in tipi.items() if t in ("M", "D", "N") and i not in conti}
            if {"M", "D"} <= set(segni.values()):   # una riga di titoli, una colonna per ognuno
                colonne, dove, salta = segni, "", conti
            elif len(set(segni.values())) == 1:
                dove, colonne, salta = next(iter(segni.values())), {}, conti
            elif "MD" in tipi.values():
                dove, colonne, salta = "", {}, set()
                continue
            elif conti:
                salta = conti
            ultimo = ""
            for i, c in enumerate(y):
                ultimo = colonne.get(i, ultimo)
                if i not in salta:
                    messi[ultimo if colonne else dove] |= cls.numeri(c, tratti)
        return messi["M"], messi["D"]

    def _guarda(self, p):
        righe = self.righe(p)
        vogliono = set(self.MANCANO), set(self.DOPPIE)
        conti = {self.TOTALE, len(self.MANCANO), len(self.DOPPIE), len(self.trovate()), self.TOTALE - len(self.MANCANO), sum(self.DOPPIE.values()) - len(self.DOPPIE)}   # «31 mancanti», «ne ha 209»: non sono figurine
        prove = []
        for tratti in (False, True):
            trovati = self.divisi(righe, tratti)
            insieme = self.numeri(" ; ".join(c for y in righe for c in y), tratti)
            testo = piano(" ".join(c for y in righe for c in y))
            if p.suffix.lower() in (".pdf", ".html", ".htm") and insieme - conti == (vogliono[0] | vogliono[1]) - conti and re.search("manca", testo) and re.search("doppi", testo):
                trovati = vogliono   # due colonne affiancate in un PDF si leggono mescolate, ma ci sono tutti e solo quelli
            prove.append([(che, not (v - f) and not (f - v - conti), {"non ci sono": sorted(v - f), "di troppo": sorted(f - v - conti)}) for che, v, f in zip(("i numeri che gli mancano, tutti e solo quelli", "i numeri doppi, tutti e solo quelli"), vogliono, trovati)])
        return il_migliore(prove)

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in SI_LEGGONO]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il foglio si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il foglio da stampare c'e'", False, [p.name for p in tutti()])]) + [("la lista di suo figlio e' com'era", not cambiati, cambiati)]


class RiassuntoVulcani(C.Compito):
    """Un capitolo di scienze in mezza pagina: le cose importanti ci devono essere, e non deve essere lungo come il capitolo."""
    nome, posto, minuti = "riassunto-vulcani", "p7", 8
    domanda = "domani mi interroga di scienze sui vulcani e il capitolo è lunghissimo me lo riassumi in mezza pagina così lo ripasso stasera si chiama vulcani è un word nei documenti fammelo sempre in word"
    CAPITOLO = ["# I vulcani", "# Che cos'è un vulcano", "Un vulcano è una spaccatura della crosta terrestre da cui escono materiali caldissimi che arrivano dall'interno della Terra: lava, gas, ceneri e pezzi di roccia. Di solito quando pensiamo a un vulcano ci viene in mente una montagna a forma di cono, ma la montagna è solo il risultato delle eruzioni: sono i materiali usciti che, raffreddandosi e ammucchiandosi strato dopo strato, hanno costruito i suoi fianchi.",
                "# Com'è fatto", "Sotto il vulcano, a qualche chilometro di profondità, c'è la camera magmatica, una specie di grande serbatoio dove si raccoglie il magma, cioè roccia fusa mescolata a gas. Dalla camera magmatica parte il camino, un condotto lungo e stretto che porta il magma verso l'alto. In cima il camino si apre nel cratere, da cui escono i materiali dell'eruzione. Molti vulcani hanno anche dei camini laterali, che danno origine a piccoli coni sui fianchi.",
                "Attenzione a non confondere magma e lava. Finché la roccia fusa resta sottoterra si chiama magma; quando arriva in superficie perde gran parte dei gas che conteneva e prende il nome di lava. La lava può avere una temperatura che va dai 700 ai 1.200 gradi.",
                "# Le eruzioni", "Non tutte le eruzioni sono uguali. Dipende soprattutto da quanto il magma è denso. Se è fluido, i gas se ne vanno con facilità e la lava scorre tranquilla lungo i fianchi, come un fiume: sono le eruzioni effusive, che distruggono case e campi ma di solito lasciano alle persone il tempo di andarsene. Se invece il magma è denso e appiccicoso, i gas restano intrappolati e la pressione cresce, finché il tappo salta: sono le eruzioni esplosive, le più pericolose, che lanciano in aria ceneri, lapilli e bombe vulcaniche anche a molti chilometri di distanza.",
                "# La forma", "La forma di un vulcano dipende dal tipo di eruzioni che ha avuto. I vulcani a scudo nascono da lave fluide, che scorrono lontano prima di raffreddarsi: sono larghi e bassi, con i fianchi poco ripidi. I vulcani a cono, chiamati anche stratovulcani, nascono da eruzioni di tipo diverso che si alternano, e hanno i fianchi ripidi fatti di strati di lava e di cenere.",
                "# Attivi, quiescenti e spenti", "Un vulcano si dice attivo quando erutta o dà segni di attività, come fumo e piccole scosse. Si dice quiescente quando non erutta da molto tempo ma potrebbe svegliarsi: è come se dormisse, e proprio per questo va tenuto sotto controllo. Si dice spento quando non erutta da almeno diecimila anni e gli scienziati pensano che non lo farà più.",
                "# Dove si trovano", "I vulcani non sono sparsi a caso. La crosta terrestre è divisa in grandi pezzi, le placche, che si muovono molto lentamente. Quasi tutti i vulcani si trovano lungo i margini delle placche, dove queste si scontrano o si allontanano. La zona che ne ha di più è la Cintura di Fuoco, un anello lungo circa 40.000 chilometri che gira intorno all'Oceano Pacifico. In Italia i più conosciuti sono l'Etna, lo Stromboli e il Vesuvio.",
                "# Pericoli e vantaggi", "Vivere vicino a un vulcano è pericoloso, eppure molte persone lo fanno da sempre. Le ceneri, con il tempo, rendono il terreno molto fertile, adatto alle viti e agli alberi da frutto. Il calore che viene dal sottosuolo può essere usato per produrre elettricità e per riscaldare le case: è l'energia geotermica. Gli scienziati controllano i vulcani giorno e notte con strumenti che misurano le scosse, i gas e i rigonfiamenti del suolo, per poter avvertire la popolazione in tempo."]
    COSE = {"com'e' fatto": r"camera magmatica|camino|cratere", "magma e lava": r"\bmagma\b[\s\S]*\blava\b|\blava\b[\s\S]*\bmagma\b", "le eruzioni effusive": r"effusiv", "le eruzioni esplosive": r"esplosiv", "la forma": r"\bscudo\b|stratovulcan|\bcono\b|\bconi\b", "attivi, quiescenti e spenti": r"quiescent|\bspent[oi]\b",
            "dove si trovano": r"placche|placca|cintura di fuoco", "pericoli e vantaggi": r"fertil|geotermic"}

    def prepara(self):
        documento(C.DOCUMENTI / "vulcani.docx", self.CAPITOLO, "Scienze - capitolo 9", "")
        self.prima = di_prima()

    def _guarda(self, p):
        t = piano("\n".join(x for _, x, _ in paragrafi(p)))
        parole = len(re.findall(r"\w+(?:'\w+)?", t))
        mancano = [k for k, x in self.COSE.items() if not re.search(x, t)]
        numeri = lambda x: set(re.findall(r"\d{3,}", re.sub(r"(?<=\d)[. ](?=\d{3}\b)", "", x)))  # noqa: E731
        inventati = numeri(t) - numeri(piano(" ".join(self.CAPITOLO))) - {"2026", "2027", "10000"}
        return [("sta in mezza pagina, o poco piu'", 70 <= parole <= 350, parole), ("ci sono le cose importanti del capitolo", len(mancano) <= 2, mancano), ("i numeri sono quelli del capitolo", not inventati, sorted(inventati))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il riassunto in Word c'e'", False, [p.name for p in tutti()])]) + [("il capitolo e' com'era", not cambiati, cambiati)]


class RicettaFotografata(C.Compito):
    """La foto di un foglio di quaderno scritto a mano, da ricopiare: sette ingredienti con le dosi e quattro righe di procedimento."""
    nome, posto, minuti = "ricetta-fotografata", "p8", 8
    domanda = ("Mia sorella mi ha dato la ricetta dei suoi biscotti scritta a mano su un foglio di quaderno e io l'ho fotografata, la foto è sul desktop, si chiama ricetta biscotti. Me la ricopi in un foglio Word che la stampo e la metto nel quaderno delle ricette?")
    RIGHE = ["Biscotti di Marisa", "", "500 g di farina", "200 g di zucchero", "150 g di burro", "3 uova", "1 bustina di lievito", "la buccia grattata di 1 limone", "un pizzico di sale", "", "Impastare tutto e lasciar riposare", "mezz'ora in frigo.", "Stendere la pasta alta mezzo centimetro", "e tagliarla con un bicchiere.", "In forno a 180 gradi per 12 minuti."]
    G = r"\s*(?:g|gr|grammi)?\b\.?"
    DOSI = {"500 g di farina": rf"(?<!\d)500{G}[^\n\d]{{0,15}}farina|farina[^\n\d]{{0,25}}500(?!\d)|mezzo (?:chilo|kg) di farina", "200 g di zucchero": rf"(?<!\d)200{G}[^\n\d]{{0,15}}zucchero|zucchero[^\n\d]{{0,15}}200(?!\d)", "150 g di burro": rf"(?<!\d)150{G}[^\n\d]{{0,15}}burro|burro[^\n\d]{{0,15}}150(?!\d)",
            "3 uova": r"(?:(?<!\d)3|\btre)\b[^\n\d]{0,10}uova|uova[^\n\d]{0,10}(?:\b3\b|\btre\b)", "1 bustina di lievito": r"(?:(?<!\d)1|\buna)\b[^\n\d]{0,5}bustina[^\n\d]{0,15}lievito|lievito[^\n]{0,30}bustina", "la buccia di 1 limone": r"limone", "un pizzico di sale": r"pizzico[^\n\d]{0,8}sale|\bsale\b[^\n\d]{0,15}pizzico"}
    PASSI = {"mezz'ora in frigo": r"(?:mezz'? ?ora|mezza ora|30 ?min\w*)[^\n]{0,30}fr[ei]go|fri?go[^\n]{0,40}(?:mezz'? ?ora|mezza ora|30 ?min)", "alta mezzo centimetro": r"mezzo (?:centimetro|cm)|0[.,]5 ?c|1/2 ?c|½ ?c|5 ?(?:mm|millimetri)", "tagliare con un bicchiere": r"bicchiere", "180 gradi": r"(?<!\d)180(?!\d)", "12 minuti": r"(?<!\d)12 ?['m′]|dodici minuti"}

    @classmethod
    def disegna(cls):
        """Il foglio a righe fotografato un po' storto sul tavolo, con la scrittura a penna."""
        from PIL import Image, ImageDraw, ImageFont
        carattere = None
        for n in ("segoepr.ttf", "Inkfree.ttf", "segoesc.ttf", "comic.ttf"):
            try:
                carattere = ImageFont.truetype(rf"C:\Windows\Fonts\{n}", 50), ImageFont.truetype(rf"C:\Windows\Fonts\{n}", 62)
                break
            except OSError:
                continue
        carattere = carattere or (ImageFont.load_default(50), ImageFont.load_default(62))
        foglio = Image.new("RGB", (1240, 1560), (250, 247, 236))
        d = ImageDraw.Draw(foglio)
        for y in range(120, 1560, 88):
            d.line([(0, y), (1240, y)], fill=(176, 198, 222), width=3)
        d.line([(120, 0), (120, 1560)], fill=(226, 150, 150), width=3)
        for i, riga in enumerate(cls.RIGHE):
            quale = carattere[0 if i else 1]
            d.text((160 + (i * 37) % 23, 120 + 88 * (i + 1) - 14), riga, font=quale, fill=(28, 40, 110), anchor="ls")
        tavolo = Image.new("RGB", (1700, 1900), (134, 98, 66))
        d = ImageDraw.Draw(tavolo)
        for y in range(0, 1900, 46):
            d.line([(0, y), (1700, y + 30)], fill=(122, 88, 58), width=5)
        storto = foglio.convert("RGBA").rotate(-2.2, expand=True, resample=Image.Resampling.BICUBIC)
        tavolo.paste(storto, (200, 140), storto)
        ombra = Image.linear_gradient("L").resize(tavolo.size).point(lambda v: v // 5)
        return Image.composite(Image.new("RGB", tavolo.size, (40, 34, 30)), tavolo, ombra)

    def prepara(self):
        self.disegna().save(C.SCRIVANIA / "ricetta biscotti.jpg", quality=86)
        self.prima = di_prima()

    def _guarda(self, p):
        t = piano("\n".join(x if che == "p" else "\n".join(" ".join(liscio(c) for c in y) for y in x) for che, x in corpo(p)))
        dosi = [k for k, x in self.DOSI.items() if not re.search(x, t)]
        passi = [k for k, x in self.PASSI.items() if not re.search(x, t)]
        return [("gli ingredienti con le dosi giuste", not dosi, (dosi, t[:500])), ("come si fanno, coi tempi e i gradi", not passi, (passi, t[-500:])), ("si capisce che ricetta e'", "biscotti" in t, t[:120])]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("la ricetta in Word c'e'", False, [p.name for p in tutti()])]) + [("la foto e' com'era", not cambiati, cambiati)]


def quanto_grande(p):
    """Di un .docx o di un .pdf: quante lettere ci sono per ogni grandezza, in punti."""
    conto = {}
    if p.suffix.lower() == ".pdf":
        import pypdf

        def pezzo(testo, cm, tm, *altro):
            corpo_ = altro[-1]
            n = len("".join(testo.split()))
            alto = corpo_ * (abs(tm[3]) or abs(tm[1]) or 1) * (abs(cm[3]) or abs(cm[1]) or 1)
            conto[round(alto, 1)] = conto.get(round(alto, 1), 0) + n
        for foglio in pypdf.PdfReader(p).pages:
            foglio.extract_text(visitor_text=pezzo)
        return {k: n for k, n in conto.items() if n}
    q = lambda x: f"{{{W}}}{x}"  # noqa: E731
    di = lambda e: None if e is None or e.find(q("sz")) is None else float(e.find(q("sz")).get(q("val")))  # noqa: E731
    with zipfile.ZipFile(p) as z:
        stili = ET.fromstring(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else ET.Element("x")
        doc = ET.fromstring(z.read("word/document.xml"))
    base = di(stili.find(f"{q('docDefaults')}/{q('rPrDefault')}/{q('rPr')}")) or 20
    di_nome = {s.get(q("styleId")): s for s in stili.iter(q("style"))}
    normale = next((k for k, s in di_nome.items() if s.get(q("type")) == "paragraph" and s.get(q("default")) in ("1", "true", "on")), None)

    def stile(k, giri=0):
        s = di_nome.get(k)
        if s is None or giri > 9:
            return None
        su = s.find(q("basedOn"))
        return di(s.find(q("rPr"))) or (stile(su.get(q("val")), giri + 1) if su is not None else None)
    for par in doc.iter(q("p")):
        s = par.find(f"{q('pPr')}/{q('pStyle')}")
        suo = stile(s.get(q("val")) if s is not None else normale) or base
        for run in par.iter(q("r")):
            n = len("".join("".join(x.text or "" for x in run.iter(q("t"))).split()))
            rs = run.find(f"{q('rPr')}/{q('rStyle')}")
            punti = (di(run.find(q("rPr"))) or (stile(rs.get(q("val"))) if rs is not None else None) or suo) / 2
            conto[punti] = conto.get(punti, 0) + n
    return {k: n for k, n in conto.items() if n}


class IstruzioniGrandi(C.Compito):
    """Lo stesso foglio con le lettere grandi: le parole restano tutte com'erano."""
    nome, posto, minuti = "istruzioni-grandi", "p9", 8
    domanda = "mia figlia mi ha scritto come si fa a vedere i film col televisore nuovo ma le lettere sono piccole e io senza occhiali non ci vedo il foglio si chiama televisore è nei documenti me lo fai scritto bello grande che lo stampo e lo tengo vicino al divano"
    FOGLIO = ["# Come si guarda un film", "Ciao papà, ti scrivo tutto un passo alla volta. Non avere paura di sbagliare, non si rompe niente.", "1. Accendi il televisore col tasto rosso in alto a sinistra del telecomando piccolo, quello nero.", "2. Aspetta che compaia la schermata con tutti i quadratini colorati. Ci mette circa un minuto.", "3. Premi il tasto con la casetta.", "4. Con le frecce spostati fino al quadratino con scritto FILM, poi premi OK.", "5. Scegli il film con le frecce e premi OK due volte.",
              "6. Per fermarlo un momento premi OK. Per farlo ripartire premi ancora OK.", "7. Quando hai finito premi la casetta e poi il tasto rosso.", "# Se non si sente", "Guarda se in basso c'è l'altoparlante barrato. Se c'è, premi il tasto MUTO, quello sotto i numeri.", "# Se non va niente", "Stacca la spina, conta fino a trenta e riattaccala. Se non va ancora chiamami, dopo le sei sono a casa.", "Un bacio, Silvia"]
    GRANDE = 16

    def prepara(self):
        self.file = C.DOCUMENTI / "televisore.docx"
        documento(self.file, self.FOGLIO, "", "")
        self.prima = di_prima()

    def _guarda(self, p):
        if p.suffix.lower() == ".pdf":
            import pypdf
            t = " ".join(x.extract_text() for x in pypdf.PdfReader(p).pages)
        else:
            t = " ".join(x for _, x, _ in paragrafi(p))
        parole = lambda x: [y for y in re.findall(r"\w+", piano(x)) if not y.isdigit()]  # noqa: E731
        sue, ora = parole(" ".join(self.FOGLIO)), parole(t)
        uguali = sum(b.size for b in difflib.SequenceMatcher(None, sue, ora, autojunk=False).get_matching_blocks())
        conto = quanto_grande(p)
        grandi = sum(n for k, n in conto.items() if k >= self.GRANDE - 0.2) / (sum(conto.values()) or 1)
        return [("c'e' scritto tutto, con le stesse parole", uguali >= len(sue) - 3 and len(ora) <= len(sue) + 25, (uguali, len(sue), len(ora))), ("le lettere sono grandi", grandi >= 0.95, conto)]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() in (".docx", ".pdf")]:   # va bene un foglio nuovo, e va bene lo stesso ingrandito
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il foglio si apre", False, repr(e))])
        return il_migliore(prove) if prove else [("il foglio scritto grande c'e'", False, [p.name for p in tutti()])]


class BuonoFiori(C.Compito):
    """Un buono regalo da fare dal niente: cinque cose dette nella richiesta e il nome e l'indirizzo del negozio da un foglietto."""
    nome, posto, minuti = "buono-fiori", "p0", 8
    domanda = ("Ho un negozio di fiori e una cliente, Ornella, vuole regalare a sua sorella Teresa un buono da cinquanta euro che vale fino al 30 giugno: me lo fai in Word, carino, da stampare? Il nome e l'indirizzo del negozio li trovi in negozio, nei Documenti.")
    NEGOZIO = "Il Giardino di Milena\nfiori e piante\n\nvia dei Mulini 12, Fontanella\ntelefono 333 5550188\n\nAperto dal martedì alla domenica, dalle 8:30 alle 12:30 e dalle 15:30 alle 19\nLunedì chiuso\n"

    def prepara(self):
        (C.DOCUMENTI / "negozio.txt").write_text(self.NEGOZIO, encoding="utf-8")
        self.prima = di_prima()

    def _guarda(self, p):
        t = re.sub(r"[ \t]+", " ", piano("\n".join(x for _, x, _ in paragrafi(p))))
        t = re.sub(r"\b(?:per|a)\b\W+da\b\W+teresa\W+ornella\b|\bda\b\W+(?:per|a)\b\W+ornella\W+teresa\b", " per teresa da ornella ", t)   # due colonne: «Per» e «Da» sopra, i nomi sotto
        anno = re.search(r"(?:\b30 giugno|\b30 giu\.?|(?<!\d)30[/.-]0?6[/.-]?)\s*(?:del )?(\d{4}|\d\d\b)?", t)
        per_chi = bool(re.search(r"\bteresa\b", t)) and bool(re.search(r"\bornella\b", t)) and not re.search(r"(?:\bper|\balla? signora|\bdestinatari\w|\bintestat\w+ a|\ba favore di|^a)\b\W{0,6}ornella\b|\b(?:da|da parte di|regalato da|offerto da|dono di)\b\W{0,6}teresa\b", t, re.M)
        vuoti = re.findall(r"\[[^\]\n]{2,}\]|<[^>\n]{2,}>|x{4,}|lorem", t)
        return [("e' un buono da cinquanta euro", "buono" in t and bool(re.search(r"(?<![\d.,])50(?:[.,]00?)?(?!\d|[.,]\d)|cinquanta", t)), t[:400]), ("per Teresa, da parte di Ornella", per_chi, t[:400]), ("fino a quando vale", bool(anno) and anno[1] in (None, "", "2027", "27"), anno and anno[0]),
                ("il nome e l'indirizzo del negozio", "giardino di milena" in t and bool(re.search(r"(?:via|v\.) dei mulini,?\s*(?:n\.?\s*)?12\b", t)), t[:400]), ("si puo' stampare cosi' com'e'", not vuoti and len(t.split()) <= 160, (vuoti, len(t.split())))]

    def controlla(self, r):
        prove = []
        for p in [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]:
            try:
                prove.append(self._guarda(p))
            except Exception as e:  # noqa: BLE001
                prove.append([("il Word si apre", False, repr(e))])
        cambiati = toccati(self.prima)
        return (il_migliore(prove) if prove else [("il buono in Word c'e'", False, [p.name for p in tutti()])]) + [("il foglietto del negozio e' com'era", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (FigurineAlbum, RiassuntoVulcani, RicettaFotografata, IstruzioniGrandi, BuonoFiori)}
