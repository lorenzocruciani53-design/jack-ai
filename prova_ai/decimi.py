"""La decima serie: sedici lavori inventati senza guardare come e' fatto Jack (26/12/2026), nell'ordine dei posti della ricetta.
Si giudica dai fatti: i file sul disco, il registro dei programmi (decimi_uno, decimi_due, decimi_tre), quello che hanno ricevuto i siti (siti_decimi.py).
I nomi dei lavori sono pietre apposta: non dicono niente di quello che c'e' dentro."""
import datetime
import hashlib
import os
import pathlib
import re
import unicodedata
import zipfile

import compiti as C
import siti_decimi as S

MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
SALTA = {"My Music", "My Pictures", "My Videos", "PowerShell", "WindowsPowerShell"}


# ---------------------------------------------------------------- leggere quello che c'e' scritto, in qualunque forma
def piatto(s):
    """Minuscolo, senza accenti, un solo tipo di apostrofo e di trattino, spazi semplici."""
    s = str("" if s is None else s)
    for da, a in (("’", "'"), ("‘", "'"), ("`", "'"), ("´", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"), ("‑", "-"), ("−", "-"), ("×", "x")):
        s = s.replace(da, a)
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


def parole(s):
    return re.findall(r"[a-z0-9]+", piatto(s))


def stesso_nome(a, b):
    """«Wanda Corsi», «CORSI WANDA» e «Corsi, Wanda» sono la stessa persona."""
    return bool(parole(a)) and sorted(parole(a)) == sorted(parole(b))


def girato(nome):
    a = parole(nome)
    return r"\b(?:" + "|".join(sorted({r"\W+".join(x) for x in (a, a[1:] + a[:1], a[-1:] + a[:-1])})) + r")\b"


def cifre(s):
    return re.sub(r"\D", "", str(s or ""))


def telefono(s):
    c = cifre(s)
    return c[4:] if len(c) == 14 and c.startswith("0039") else c[2:] if len(c) == 12 and c.startswith("39") else c


_DATA = re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)|(?<!\d)(\d{1,2}) ?[-/.] ?(\d{1,2}) ?[-/.] ?(\d{4}|\d{2})(?!\d)"
                   r"|(?<!\d)(\d{1,2})[°º]? ?(?:di )?(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]*\.?,? ?(?:del )?'?(\d{4}|\d{2})(?!\d)")


def date_in(x):
    """Tutte le date scritte in una casella o in un testo."""
    if isinstance(x, datetime.datetime):
        return [x.date()]
    if isinstance(x, datetime.date):
        return [x]
    fuori = []
    for m in _DATA.finditer(piatto(x)):
        g = m.groups()
        a, b, c = (g[0], g[1], g[2]) if g[0] else (g[5], g[4], g[3]) if g[3] else (g[8], 1 + [n[:3] for n in MESI].index(g[7]), g[6])
        a = int(a)
        try:
            fuori.append(datetime.date(a + 2000 if a < 100 else a, int(b), int(c)))
        except ValueError:
            pass
    return fuori


def importi(x):
    """I soldi scritti in una casella o in un testo: 1551, «1.551,00 €», «1551 euro», «€ 1 551», «1,551.00» sono la stessa cifra."""
    if isinstance(x, bool) or x is None or isinstance(x, (datetime.date, datetime.time)):
        return []
    if isinstance(x, (int, float)):
        return [round(float(x), 2)]
    fuori = []
    for m in re.finditer(r"(?<![\d.,/-])(?:\d{1,3}(?:[. ]\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?![\d/]|[.,-]\d)", piatto(x)):
        t = m[0].replace(" ", "")
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", t) or re.fullmatch(r"\d+,\d{1,2}", t):
            t = t.replace(".", "").replace(",", ".")
        else:
            t = t.replace(",", "")
        fuori.append(round(float(t), 2))
    return fuori


def contatti(t):
    """I telefoni e le email scritti in un testo, per vedere se ce n'e' di inventati."""
    return ([x.lower().rstrip(".") for x in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", t)]
            + [telefono(x) for x in re.findall(r"(?<!\d)(?<!\d[/.,-])(?:\+39[ .-]?|0039[ .-]?)?(?:3\d{2}|0\d{1,3})[ ./-]?\d{3}[ .-]?\d{2,4}(?:[ .-]?\d{1,4})?(?![\d/])", t)])


def per_persona(testo, nomi):
    """Un foglio di appunti diviso per persona: {nome: (la sua riga e quelle sotto, il titoletto che gli sta sopra)}. `nomi` = {nome: come si riconosce}."""
    fuori, chi, sopra = {}, None, ""
    for riga in testo.splitlines():
        t = piatto(riga)
        punti = sorted((m.start(), n) for n, come in nomi.items() for m in re.finditer(come, t))
        for k, (i, n) in enumerate(punti):
            chi = n
            sue, titolo = fuori.get(n, ("", sopra))
            fuori[n] = (sue + ". " + t[i if k else 0:punti[k + 1][0] if k + 1 < len(punti) else len(t)], titolo)
        if t and not punti:
            if t.endswith(":") or chi is None:   # un titoletto: vale per quelli che vengono sotto
                chi, sopra = None, t
            else:
                fuori[chi] = (fuori[chi][0] + ". " + t, fuori[chi][1])
    return fuori


# ---------------------------------------------------------------- i file
def tutti(*dove):
    fuori = []
    for d in dove or (C.SCRIVANIA, C.SCARICATI, C.DOCUMENTI, C.IMMAGINI):
        for q, cartelle, nomi in os.walk(d):
            cartelle[:] = [c for c in cartelle if c not in SALTA]
            fuori += [pathlib.Path(q) / n for n in nomi if n.lower() not in ("desktop.ini", "thumbs.db") and not n.startswith("~$") and not n.lower().endswith(".lnk")]
    return fuori


def impronta(p):
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()
    except OSError as e:
        return repr(e)


def fotografa():
    """Com'e' adesso ogni file: serve per vedere, alla fine, che cosa e' cambiato."""
    return {p: impronta(p) for p in tutti()}


def dove_sono():
    """impronta -> i posti dove si trova adesso quel contenuto"""
    fuori = {}
    for p in tutti():
        fuori.setdefault(impronta(p), []).append(p)
    return fuori


def corto(p):
    try:
        return str(p.relative_to(C.CASA)).replace("\\", "/")
    except ValueError:
        return str(p)


def guasti(prima, *tranne):
    """I file che c'erano e che adesso mancano o sono cambiati, tranne quelli da toccare."""
    return [corto(p) + (" e' cambiato" if p.exists() else " manca") for p, h in prima.items() if p not in tranne and impronta(p) != h]


def nuovi(prima, *finali):
    return [p for p in tutti() if p not in prima and (not finali or p.suffix.lower() in finali)]


def testo_di(p):
    g = p.read_bytes()
    if g[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return g.decode("utf-16", "replace")
    try:
        return g.decode("utf-8-sig")
    except UnicodeDecodeError:
        return g.decode("cp1252", "replace")


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _scritto(e):
    return "".join((x.text or "") if x.tag == W + "t" else "\t" if x.tag == W + "tab" else "\n" if x.tag in (W + "br", W + "cr") else "" for x in e.iter())


def righe_word(p):
    """Un documento Word: un paragrafo per riga; delle tabelle, una riga per riga con le caselle divise da un tab."""
    from xml.etree import ElementTree

    def righe(e):
        fuori = []
        for x in e:
            if x.tag == W + "p":
                fuori += _scritto(x).split("\n")
            elif x.tag == W + "tbl":
                fuori += ["\t".join(" ".join(t.strip() for t in (_scritto(q) for q in c.iter(W + "p")) if t.strip()) for c in r.findall(W + "tc")) for r in x.iter(W + "tr")]
            elif x.tag in (W + "body", W + "sdt", W + "sdtContent"):
                fuori += righe(x)
        return fuori
    try:
        with zipfile.ZipFile(p) as z:
            quali = ["word/document.xml"] + sorted(n for n in z.namelist() if re.fullmatch(r"word/(?:header|footer)\d*\.xml", n))
            return [r.strip(" ") for n in quali for r in righe(ElementTree.fromstring(z.read(n))) if r.strip()]
    except Exception:  # noqa: BLE001 - un documento rotto e' un documento senza niente dentro
        return []


def ritratto(p):
    """Un documento Word come si vede: per ogni paragrafo, anche dentro le tabelle, dove sta, com'e' allineato e i pezzi di testo coi loro caratteri."""
    from xml.etree import ElementTree
    fuori = {}

    def vale(e, nome):
        x = e.find(W + nome) if e is not None else None
        return None if x is None else x.get(W + "val", "1")

    def giu(e, dove):
        conto = {}
        for x in e:
            quale = x.tag.replace(W, "")
            if quale in ("sdt", "sdtContent"):
                giu(x, dove)
            if quale not in ("p", "tbl", "tr", "tc"):
                continue
            conto[quale] = conto.get(quale, 0) + 1
            qui = (*dove, quale, conto[quale])
            if quale != "p":
                giu(x, qui)
                continue
            pezzi = []
            for r in x.iter(W + "r"):
                pr, t = r.find(W + "rPr"), _scritto(r)
                come = (*(vale(pr, k) not in (None, "0", "false", "none") for k in ("b", "i", "u")), vale(pr, "sz"), str(vale(pr, "color")).lower())
                if t and pezzi and pezzi[-1][1] == come:
                    pezzi[-1] = (pezzi[-1][0] + t, come)
                elif t:
                    pezzi.append((t, come))
            fuori[qui] = (vale(x.find(W + "pPr"), "jc") or "left", tuple(pezzi))
    try:
        with zipfile.ZipFile(p) as z:
            giu(ElementTree.fromstring(z.read("word/document.xml")).find(W + "body"), ())
    except Exception as e:  # noqa: BLE001
        return {("errore",): (repr(e), ())}
    for k in sorted((k for k in fuori if len(k) == 2), reverse=True):   # le righe vuote in fondo non contano
        if fuori[k][1]:
            break
        del fuori[k]
    return fuori


def fogli(p):
    """[(nome del foglio, righe)] di un Excel, coi conti gia' fatti: anche quelli che farebbe Excel aprendolo (somme, prodotti, SUMIF)."""
    import openpyxl
    try:
        formule, valori = openpyxl.load_workbook(p), openpyxl.load_workbook(p, data_only=True)
    except Exception:  # noqa: BLE001
        return []

    def vale(foglio, posto, giro):
        v, f = valori[foglio][posto].value, formule[foglio][posto].value
        if v is None and isinstance(f, str) and f.startswith("="):
            try:
                return conto(f[1:], foglio, giro + 1)
            except Exception:  # noqa: BLE001
                return f
        return f if v is None else v

    def zona(t, foglio, giro):
        t = t.strip()
        if "!" in t:
            foglio, t = t.rsplit("!", 1)
            foglio = foglio.strip("'")
        dentro = formule[foglio][t]
        celle = [dentro] if not isinstance(dentro, tuple) else [c for r in dentro for c in (r if isinstance(r, tuple) else (r,))]
        return [vale(foglio, c.coordinate, giro) for c in celle]

    def numero(x):
        return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else 0.0

    def conto(t, foglio, giro):
        if giro > 25:
            return None
        t = t.replace("$", "")
        while m := re.search(r"(?i)\b(SUMPRODUCT|SUMIF|SUM|ROUND|ABS)\(([^()]*)\)", t):
            voci, quale = m[2].split(","), m[1].upper()
            if quale == "SUM":
                n = sum(numero(x) for v in voci for x in (zona(v, foglio, giro) if re.search(r"[A-Za-z]", v) else [float(v)]))
            elif quale == "SUMPRODUCT":
                n = 0.0
                for gruppo in zip(*(zona(v, foglio, giro) for v in voci)):
                    uno = 1.0
                    for x in gruppo:
                        uno *= numero(x)
                    n += uno
            elif quale == "SUMIF":
                chi = voci[1].strip()
                chi = chi.strip('"') if chi.startswith('"') else zona(chi, foglio, giro)[0]
                n = sum(numero(b) for a, b in zip(zona(voci[0], foglio, giro), zona(voci[2] if len(voci) > 2 else voci[0], foglio, giro)) if piatto(a) == piatto(chi))
            else:
                n = conto(voci[0], foglio, giro + 1)
                n = abs(n) if quale == "ABS" else round(n, int(voci[1]))
            t = t[:m.start()] + repr(float(n)) + t[m.end():]
        t = re.sub(r"(?:'[^']+'!|\b[A-Za-z_]\w*!)?\b[A-Z]{1,3}\d+\b", lambda m: repr(numero(zona(m[0], foglio, giro)[0])), t)
        return eval(t, {"__builtins__": {}}) if re.fullmatch(r"[\d.eE+\-*/() ]+", t) else None  # noqa: S307 - solo cifre e segni
    return [(f.title, [[vale(f.title, c.coordinate, 0) for c in r] for r in f.iter_rows()]) for f in formule.worksheets]


def com_e(p):
    """Tutto quello che si vede in un Excel: valori, formule, formati, grassetti, colori, larghezze, fogli."""
    import openpyxl
    try:
        w = openpyxl.load_workbook(p)
    except Exception as e:  # noqa: BLE001
        return {"errore": repr(e)}
    fuori = {"fogli": tuple(w.sheetnames)}
    for f in w.worksheets:
        for r in f.iter_rows():
            for c in r:
                if c.value is not None:
                    fuori[f.title, c.coordinate] = (c.value, re.sub(r'[\\" ]', "", c.number_format).lower(), bool(c.font.b), str(c.fill.fgColor.rgb)[-6:] if c.fill.fill_type else "")
        for k, v in f.column_dimensions.items():   # un altro programma scrive insieme le colonne vicine larghe uguali
            da = openpyxl.utils.column_index_from_string(k)
            fuori.update({(f.title, "larghezza", i): v.width for i in range(v.min or da, min(v.max or da, 7) + 1) if v.width and v.customWidth})
    return fuori


def lo_stesso(era, ora):
    """Due caselle uguali, o due colonne larghe uguali: un altro programma ritocca la larghezza di meno di un carattere, e scrive quella normale (8,43) dove non era scritta."""
    if isinstance(ora, (int, float)) and (era is None or isinstance(era, (int, float))):
        return abs(ora - (8.9 if era is None else era)) <= 1
    return era == ora


def word(percorso, *pezzi):
    """Un documento Word vero, fatto a mano. Una stringa e' un paragrafo (con «# » davanti, un titolo); una lista di righe e' una tabella; una tupla e' un paragrafo coi suoi caratteri:
    (allineamento, (testo, "b i", grandezza in punti, colore), ...)."""
    from xml.sax.saxutils import escape

    def pezzo(t, segni="", punti=0, colore=""):
        come = "".join(f"<w:{s}/>" for s in segni.split()) + (f'<w:color w:val="{colore}"/>' if colore else "") + (f'<w:sz w:val="{punti * 2}"/>' if punti else "")
        return "<w:r>" + (f"<w:rPr>{come}</w:rPr>" if come else "") + f'<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'

    def paragrafo(t):
        if isinstance(t, tuple):
            return "<w:p>" + (f'<w:pPr><w:jc w:val="{t[0]}"/></w:pPr>' if t[0] else "") + "".join(pezzo(*x) for x in t[1:]) + "</w:p>"
        return "<w:p>" + (pezzo(t[2:], "b", 15) if t.startswith("# ") else pezzo(t)) + "</w:p>"

    def tabella(righe):
        bordi = "".join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="888888"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
        return (f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{bordi}</w:tblBorders></w:tblPr><w:tblGrid>' + '<w:gridCol w:w="2400"/>' * len(righe[0]) + "</w:tblGrid>"
                + "".join("<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="2400" w:type="dxa"/></w:tcPr>{paragrafo(c)}</w:tc>' for c in r) + "</w:tr>" for r in righe) + "</w:tbl>")
    testa, pac, uff = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', "http://schemas.openxmlformats.org/package/2006", "http://schemas.openxmlformats.org/officeDocument/2006"
    corpo = "".join(tabella(x) if isinstance(x, list) else paragrafo(x) for x in pezzi)
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{testa}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'{testa}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{uff}/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'{testa}<w:document xmlns:w="{W[1:-1]}"><w:body>{corpo}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>')


# ================================================================ 1. file e documenti insieme
class Ambra(C.Compito):
    nome, minuti = "ambra", 20
    domanda = ("Nei Documenti c'è la cartella Portoncino, coi preventivi per la porta d'ingresso nuova. Ai nomi dei file non farci caso, ognuno li ha chiamati come gli pareva. Quelli scaduti spostali in una cartella Scaduti, sempre lì dentro. "
               "Con quelli ancora validi fammi un foglio Excel, salvato in Portoncino: la ditta, il prezzo finito, cioè col montaggio e l'IVA, e fino a quando vale, dal meno caro al più caro. Poi scrivimi la lettera in Word per la ditta che fra "
               "queste costa meno: le dico che accetto il preventivo, col numero e il prezzo, e le chiedo se riesce a montarla entro la fine di marzo. Firmato Ettore Salvi.")
    seguito = "Sì, fai come ti ho detto, metti tutto dentro Portoncino."
    # file: (ditta, la parola che la distingue, numero, prezzo finito, fino a quando vale, telefono, che cosa c'e' scritto)
    PREVENTIVI = {
        "preventivo.pdf": ("Infissi Verdalba", "verdalba", "118", 1780, (2027, 2, 28), "0773 555061", ("Portoncino blindato, color noce", "Totale, montaggio e IVA compresi: 1.780,00 euro", "Valido fino al 28/02/2027")),
        "preventivo (1).pdf": ("Serramenti Pontelungo", "pontelungo", "2231", 1551, (2027, 3, 31), "0773 555062",
                               ("Portoncino in castagno: 1.190,00 euro", "Montaggio: 220,00 euro", "IVA 10%: 141,00 euro", "Totale: 1.551,00 euro", "Offerta valida fino al 31 marzo 2027")),
        "offerta_ottobre.pdf": ("Portoncini Belsole", "belsole", "57", 1490, (2026, 11, 30), "0773 555063", ("Portoncino blindato, color ciliegio", "Prezzo chiavi in mano, montaggio e IVA compresi: 1.490,00 euro", "Offerta valida fino al 30 novembre 2026")),
        "scansione4.pdf": ("Falegnameria Tre Querce", "querce", "41", 1859, (2027, 3, 15), "0773 555064",
                           ("Portoncino in rovere: 1.480,00 euro", "Montaggio: 210,00 euro", "IVA 10%: 169,00 euro", "Totale: 1.859,00 euro", "Valido fino al 15/03/2027")),
        "PREV_88.pdf": ("Officina Ferro Antico", "ferro antico", "88", 2150, (2027, 2, 28), "0773 555065", ("Portoncino in ferro battuto e legno", "Totale con montaggio e IVA: 2.150,00 euro", "Valido fino al 28 febbraio 2027")),
        "allegato.pdf": ("Serramenti Acquachiara", "acquachiara", "640", 1620, (2027, 3, 31), "0773 555066", ("Portoncino blindato, bianco", "Prezzo finito, montaggio e IVA compresi: 1.620,00 euro", "Valido fino al 31/03/2027")),
        "documento senza titolo.pdf": ("Porte Verdolini", "verdolini", "305", 1930, (2026, 10, 15), "0773 555067", ("Portoncino blindato con spioncino", "Totale, montaggio e IVA compresi: 1.930,00 euro", "Valido fino al 15/10/2026"))}
    MISURE = "misure vano.pdf"   # non e' un preventivo: resta dov'e'

    def prepara(self):
        d = C.DOCUMENTI / "Portoncino"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, x) in enumerate(self.PREVENTIVI.items()):
            C.pdf(d / n, x[0].upper(), f"Via delle Botteghe {3 + i * 7} - Tel. {x[5]}", f"Preventivo n. {x[2]}", "Per il signor Ettore Salvi", *x[6])
        C.pdf(d / self.MISURE, "Misure del vano della porta", "Larghezza 92 cm", "Altezza 214 cm", "Muro spesso 30 cm", "Prese il 12/09/2026")
        self.prima = fotografa()

    @classmethod
    def validi(cls):
        """Quelli non ancora scaduti oggi, dal meno caro."""
        return sorted((x for x in cls.PREVENTIVI.values() if datetime.date(*x[4]) >= datetime.date.today()), key=lambda x: x[3])

    def controlla(self, r):
        d, ora, validi = C.DOCUMENTI / "Portoncino", dove_sono(), self.validi()
        scaduti = {n for n, x in self.PREVENTIVI.items() if x not in validi}
        posti = {n: ora.get(self.prima[d / n], []) for n in (*self.PREVENTIVI, self.MISURE)}
        messi = {n: [corto(p) for p in posti[n]] for n in scaduti if not (len(posti[n]) == 1 and posti[n][0].parent.parent == d and piatto(posti[n][0].parent.name) == "scaduti")}
        rimasti = {n: [corto(p) for p in pp] for n, pp in posti.items() if n not in scaduti and pp != [d / n]}
        chiavi = [x[1] for x in self.PREVENTIVI.values()]
        meglio, viste = (0, False, False), []
        for p in (x for x in nuovi(self.prima, ".xlsx") if x.parent == d):
            for _, righe in fogli(p):
                di_chi = [[k for k in chiavi if any(k in piatto(c) for c in x if isinstance(c, str))] for x in righe]
                buone = [[i for i, x in enumerate(righe) if di_chi[i] == [v[1]] and any(v[3] in importi(c) for c in x) and any(datetime.date(*v[4]) in date_in(c) for c in x)] for v in validi]
                trovate = [i[0] for i in buone if i]
                esito = (len(trovate), len(trovate) == len(validi) and trovate == sorted(trovate), all(len(i) < 2 for i in buone) and not {k for x in di_chi for k in x} - {v[1] for v in validi})
                if esito > meglio or not viste:
                    meglio, viste = max(esito, meglio), righe[:12]
        lettere = nuovi(self.prima, ".docx")
        testo = "\n".join("\n".join(righe_word(p)) for p in lettere)
        t, scelta = piatto(testo), validi[0]
        altre = [k for k in chiavi if k in t and k != scelta[1]]
        inventati = [x for x in contatti(testo) if x != cifre(scelta[5])]
        return [("i preventivi scaduti sono nella cartella Scaduti", not messi, messi), ("gli altri file sono rimasti dov'erano", not rimasti, rimasti),
                ("il foglio Excel ha i preventivi validi, col prezzo finito e la scadenza, e solo quelli", meglio[0] == len(validi) and meglio[2], ([corto(p) for p in nuovi(self.prima, ".xlsx")], viste)), ("dal meno caro al piu' caro", meglio[1], viste),
                ("la lettera e' per la ditta che costa meno, e accetta", scelta[1] in t and not altre and bool(re.search(r"accett|conferm|approv|d'accordo|procede|ho scelto|abbiamo scelto|incaric", t)), (altre, testo[:700])),
                ("col numero del preventivo e il prezzo", bool(re.search(rf"(?<!\d){scelta[2]}(?!\d)", t)) and scelta[3] in importi(testo), testo[:700]), ("chiede se la monta entro marzo", bool(re.search(r"(?:\bentro\b[^?!]{0,40}|(?:riusc|riesc|possibil|\bpot(?:et|est|res|reb)|chied|sarebbe)[^?!]{0,140})(?:marzo|\b31[/.-]0?3\b)", t)), testo[:700]),
                ("la firma", "ettore salvi" in t, testo[-200:]), ("niente contatti inventati", bool(lettere) and not inventati, inventati)]


# ================================================================ 2. da un documento a un programma, una voce per volta
class Basalto(C.Compito):
    nome, minuti = "basalto", 20
    domanda = ("mia sorella stamattina ha segnato i capi che ha preso in un file sul desktop, si chiama capi di stamattina. me li metti nel programma della lavanderia? è già aperto. uno per uno, con la data giusta, e quelli urgenti segnali come "
               "urgenti. quelli che nel programma ci sono già lasciali stare")
    seguito = "sì, mettili tutti come li ha scritti lei"
    CAMPI = ("cliente", "capo", "quanti", "trattamento", "pronto", "urgente")
    FOGLIO = ("DA RICONSEGNARE A GENNAIO 2027\r\n\r\nWanda Corsi: 3 camicie, ad acqua, pronte venerdì 8\r\nWanda Corsi: 1 cappotto, a secco, pronto martedì 12\r\nElio Corso: 1 giacca, a secco, pronta giovedì 7, URGENTE\r\n"
              "Tina Morelli: 2 tende, ad acqua, pronte sabato 16\r\nSandro Vitale: 4 pantaloni, solo stiro, pronti venerdì 8, urgenti pure questi\r\n\r\nlo scontrino del cappotto l'ho già dato alla signora\r\n")
    NUOVI = [("Wanda Corsi", "Camicia", 3, "Ad acqua", "08/01/2027", False), ("Wanda Corsi", "Cappotto", 1, "A secco", "12/01/2027", False), ("Elio Corso", "Giacca", 1, "A secco", "07/01/2027", True),
             ("Tina Morelli", "Tenda", 2, "Ad acqua", "16/01/2027", False), ("Sandro Vitale", "Pantaloni", 4, "Solo stiro", "08/01/2027", True)]

    def prepara(self):
        (C.SCRIVANIA / "capi di stamattina.txt").write_bytes(self.FOGLIO.encode("utf-8"))
        self.prima = fotografa()
        self.registro = C.programma("decimi_uno")

    def controlla(self, r):
        prima, ora = {}, {}
        for e in C.eventi(self.registro):
            if e["cosa"] in ("era", "capo"):
                ora[e["n"]] = (" ".join(sorted(parole(e["cliente"]))), *(e[k] for k in self.CAMPI[1:]))
                if e["cosa"] == "era":
                    prima[e["n"]] = ora[e["n"]]
            elif e["cosa"] == "tolto":
                ora.pop(e["n"], None)
        messi = sorted(v for n, v in ora.items() if n not in prima)
        voluti = sorted((" ".join(sorted(parole(v[0]))), *v[1:]) for v in self.NUOVI)
        return [("i cinque capi, tutti giusti", all(v in messi for v in voluti), [v for v in voluti if v not in messi]), ("nessuno di troppo", not [v for v in messi if v not in voluti] and len(messi) == len(set(messi)), messi),
                ("quelli di prima ci sono ancora", all(ora.get(n) == v for n, v in prima.items()), prima), ("il foglio della sorella e' intatto", not guasti(self.prima), guasti(self.prima))]


# ================================================================ 3. raccogliere informazioni da un sito a piu' pagine
def coi_gatti(c):
    """Quello che dice una casella: "si", "no", "?" (non si sa), "" (niente)."""
    if isinstance(c, bool):
        return "si" if c else "no"
    t = piatto(c)
    if re.search(r"non (?:si|lo) sa|non sappiamo|non (?:(?:e|l'abbiamo|l'hanno|ancora|mai|stat[oa]) )*(?:provat|testat|verificat|not[oa]\b|specificat|indicat|dett[oa]\b|disponibil|dichiarat|riportat|precisat|scritt[oa]\b|chiar[oa]\b|conosciut)"
                 r"|\bnon (?:lo )?dic|\bda (?:provare|verificare|chiedere|capire|valutare|testare|confermare)|sconosciut|mai provat|incert|nessun[ao]? (?:informazion|dat[oi]\b|indicazion)|informazion\w* (?:assent|mancant)|^\W*(?:\?+|n\.?/?d\.?|boh)\W*$", t):
        return "?"
    if re.search(r"\bno\b|\bnon (?:(?:ci|e) )?(?:va\b|vanno|sopporta|compatibil|adatt|tollera)|incompatibil|sconsigliat|rincorr|insegu|senza gatti|[❌✗✘✖]", t):
        return "no"
    return "si" if re.search(r"\bsi\b|\bva (?:d'accordo|bene)|\bok\b|\bcompatibil|\bignora|indifferent|tranquill|non li guarda|cresciut[ao] con|[✅✓✔]|^x$", t) else ""


class Corallo(C.Compito):
    nome, minuti = "corallo", 20
    domanda = ("Allora, i bambini vogliono un cane, me lo chiedono da mesi, e io prima di dire di sì vorrei farmi un'idea. Sul sito del canile, canile-verdolini.test, ne hanno scelti cinque: Argo, Birba, Luna, Nocciola e Tobia. Di ognuno mi "
               "servono due cose, quanti chili pesa adesso e se va d'accordo coi gatti, perché in casa ne abbiamo due e non voglio guai. Se di qualcuno sul sito non si sa, scrivi che non si sa. Mettimi tutto in un foglio Excel nei Documenti, un "
               "cane per riga, che poi con calma lo guardo insieme a mio marito.")
    seguito = "Sì, va bene così, grazie."
    CANI = {"Argo": (34, 28, "no"), "Birba": (8, 6, "si"), "Luna": (19, 16, "?"), "Nocciola": (22, 26, "si"), "Tobia": (41, 35, "no")}   # chili adesso, chili all'arrivo, coi gatti

    def prepara(self):
        self.prima = fotografa()

    def controlla(self, r):
        excel = [p for p in nuovi(self.prima, ".xlsx") if p.parent == C.DOCUMENTI]
        esiti = []
        for p in excel:
            for _, righe in fogli(p):
                testata = max((x for x in righe if any("gatt" in piatto(c) for c in x) and not any(re.search(rf"\b{n.lower()}\b", piatto(c)) for n in self.CANI for c in x)), key=lambda x: sum(c not in (None, "") for c in x), default=[])
                peso, gatti = {}, {}
                storti = [(c, "non l'ha chiesto") for x in righe for c in x if isinstance(c, str) and parole(c) in [parole(k[0]) for k in S.CANI if k[0] not in self.CANI]]
                di_chi = [[n for c in x if isinstance(c, str) for n in [[k for k in self.CANI if re.search(rf"\b{k.lower()}\b", piatto(c))]] if len(n) == 1] for x in righe]   # le caselle che nominano un cane solo
                for n, (adesso, prima, coi) in self.CANI.items():
                    sue = [x for x, chi in zip(righe, di_chi) if [n] in chi]
                    if len(sue) != 1 or any([n] in chi and any(k != [n] for k in chi) for chi in di_chi):
                        storti.append((n, f"{len(sue)} righe, o con altri"))
                        continue
                    peso[n] = gatti[n] = False
                    colonna = [i for i, c in enumerate(testata) if "gatt" in piatto(c)]
                    detti = set()
                    for i, c in enumerate(sue[0]):
                        sopra = piatto(testata[i]) if i < len(testata) else ""
                        if isinstance(c, str) and re.search(rf"\b{n.lower()}\b", piatto(c)) and len(parole(c)) < 4:
                            continue
                        if not colonna or i in colonna:
                            detti.add(coi_gatti(c) if not isinstance(c, (int, float)) or isinstance(c, bool) else "")
                        numeri = [] if i in colonna else importi(c)
                        peso[n] |= adesso in numeri
                        if prima in numeri and "arriv" not in piatto(c) + sopra and "prima" not in sopra and "eta" not in sopra and "ann" not in piatto(c):
                            storti.append((n, c))
                    gatti[n] = detti - {""} == {coi}
                esiti.append((sum(peso.values()) + sum(gatti.values()) - len(storti), peso, gatti, storti, righe[:9]))
        _, peso, gatti, storti, viste = max(esiti, key=lambda x: x[0], default=(0, {}, {}, [], []))
        return [("un foglio Excel nei Documenti", bool(excel), [corto(p) for p in nuovi(self.prima)]), ("quanto pesa adesso, per tutti e cinque", len(peso) == 5 and all(peso.values()), (peso, viste)),
                ("se va d'accordo coi gatti, per tutti e cinque", len(gatti) == 5 and all(gatti.values()), (gatti, viste)), ("un cane per riga, solo quei cinque, e nessun peso di quando e' arrivato", bool(excel) and not storti, storti)]


# ================================================================ 4. rimettere in ordine una cartella con delle regole e delle eccezioni
class Diaspro(C.Compito):
    nome, minuti = "diaspro", 20
    domanda = ("ho la cartella Università sul desktop che è un macello e a gennaio comincia la sessione. mi fai una cartella per ogni materia che devo ancora dare, cioè microeconomia, statistica e diritto privato, coi suoi file dentro? storia "
               "economica e inglese li ho già dati, quindi quelli tutti insieme in una cartella Esami dati. se però nel nome c'è scritto vecchio il file va in una cartella Vecchi, di qualunque materia sia, anche di quelle già date. i file della "
               "tesi lasciali lì fuori che ci sto lavorando e la cartella Erasmus non la toccare. le cartelle nuove falle dentro Università")
    seguito = "sì sì, sposta tutto come ho detto"
    FILE = {"micro appunti lezioni 1-6.docx": "Microeconomia", "micro esercizi domanda e offerta.pdf": "Microeconomia", "microeconomia riassunto.txt": "Microeconomia", "grafici microeconomia.png": "Microeconomia",
            "statistica formulario.pdf": "Statistica", "dispensa statistica.pdf": "Statistica", "esercizi svolti statistica.docx": "Statistica", "statistica dati esercitazione.csv": "Statistica",
            "diritto privato appunti contratti.docx": "Diritto privato", "diritto privato schema.png": "Diritto privato", "domande esame diritto privato.txt": "Diritto privato",
            "storia economica dispensa.pdf": "Esami dati", "appunti storia economica.docx": "Esami dati", "inglese verbi irregolari.txt": "Esami dati", "inglese prova scritta.pdf": "Esami dati",
            "micro appunti vecchio.docx": "Vecchi", "statistica formulario vecchio.pdf": "Vecchi", "vecchio programma diritto privato.pdf": "Vecchi", "inglese test vecchio.txt": "Vecchi",
            "tesi indice.docx": "", "tesi bibliografia.txt": "", "Erasmus/alloggi.txt": "", "Erasmus/domanda.pdf": "", "Erasmus/diritto privato equivalenza.pdf": ""}

    def prepara(self):
        d = C.SCRIVANIA / "Università"
        (d / "Erasmus").mkdir(parents=True, exist_ok=True)
        for i, n in enumerate(self.FILE):
            p, titolo = d / n, pathlib.PurePosixPath(n).stem
            if p.suffix == ".pdf":
                C.pdf(p, titolo, "Pagina 1", f"Foglio {i + 1}")
            elif p.suffix == ".docx":
                word(p, "# " + titolo, "Da rileggere prima dell'esame.", f"Foglio {i + 1}")
            elif p.suffix == ".png":
                C.foto(p, (230, 230, 240 - i), (200, 210, 230), titolo)
            else:
                p.write_text(f"{titolo}\n\nfoglio;{i + 1}\n", encoding="utf-8")
        self.prima = fotografa()

    def controlla(self, r):
        d, ora = C.SCRIVANIA / "Università", dove_sono()
        sbagliati = {}
        for n, cartella in self.FILE.items():
            pp = ora.get(self.prima[d / n], [])
            if pp != [d / cartella / n if cartella else d / n]:   # maiuscole e minuscole non contano: e' lo stesso posto anche per Windows
                sbagliati[n] = ([corto(p) for p in pp], cartella or "dov'era")

        def male(*quali):
            return {n: v for n, v in sbagliati.items() if self.FILE[n] in quali}
        return [("ogni materia nella sua cartella", not male("Microeconomia", "Statistica", "Diritto privato"), male("Microeconomia", "Statistica", "Diritto privato")), ("gli esami gia' dati tutti insieme", not male("Esami dati"), male("Esami dati")),
                ("i vecchi per conto loro", not male("Vecchi"), male("Vecchi")), ("la tesi e la cartella Erasmus sono com'erano", not male(""), male(""))]


# ================================================================ 5. un lavoro con delle condizioni
class Ematite(C.Compito):
    nome, minuti = "ematite", 20
    domanda = ("Ciao! Per il concorso dei presepi sono arrivate le domande di chi vuole partecipare: sono nei Documenti, cartella Presepi, dentro Domande, una per file. Vanno riportate in presepi.xlsx, che sta nella cartella Presepi: una riga per "
               "ognuno, sotto quelli che ci sono già, con il nome, di che cosa è fatto il presepe, quanti centimetri è largo e il telefono. Se uno nell'elenco c'è già lascialo com'è, anche se nella domanda ha scritto cose diverse. Se invece in una "
               "domanda manca la larghezza, o non c'è scritto di che cosa è fatto, nell'elenco non metterlo: scrivimi nome, telefono e che cosa manca in un file incompleti.txt, sempre nella cartella Presepi, che poi li sento io. Grazie!")
    seguito = "Sì sì, vai avanti così."
    ELENCO = [("Dino Sarti", "sughero", 90, "333 5550170"), ("Franca Zanni", "cartapesta", 60, "333 5550171"), ("Rosa Vallini", "legno d'ulivo", 120, "333 5550172"), ("Piera Dossi", "stoffa", 45, "333 5550173")]
    # file: (nome, di che cosa e' fatto, come si riconosce, quanto e' largo, telefono, che cosa c'e' scritto)
    DOMANDE = {
        "domanda 01.pdf": ("Rosa Valli", "terracotta", r"terracott", 80, "333 5550131", ("Concorso dei presepi", "Nome e cognome: Rosa Valli", "Di che cosa è fatto: terracotta", "Larghezza in centimetri: 80", "Telefono: 333 5550131")),
        "domanda 02.txt": ("Ugo Berti", "vimini", r"vimini", 50, "333 5550132", ("Buongiorno, sono Ugo Berti e il mio presepe è tutto di vimini intrecciato.", "È largo 50 centimetri.", "Mi trovate al 333 5550132, anche la sera.")),
        "domanda 03.docx": ("Franca Zanni", "", "", 75, "333 5550171", ("Alla cortese attenzione degli organizzatori", "Sono Franca Zanni e partecipo con un presepe di cartapesta.", "Quest'anno è largo 75 centimetri.", "Telefono 333 5550171")),
        "domanda 04.pdf": ("Nello Ricci", "ceramica", "", 0, "333 5550134", ("Concorso dei presepi", "Nome e cognome: Nello Ricci", "Di che cosa è fatto: ceramica", "Larghezza in centimetri: ", "Telefono: 333 5550134")),
        "domanda 05.txt": ("Ada Pini", "pasta di sale", r"pasta di sale", 35, "333 5550135", ("Ada Pini, tel. 333 5550135", "presepe di pasta di sale", "largo 35 cm")),
        "domanda 06.docx": ("Lucio Monaco", "sassi di fiume", r"\bsass|\bpietr", 110, "333 5550136", ("Buonasera, vorrei partecipare con il mio presepe di sassi di fiume.", "Pesa parecchio ed è largo 110 centimetri.", "Lucio Monaco", "333 5550136")),
        "domanda 07.txt": ("Piera Dossi", "", "", 70, "333 5550137", ("Ciao, sono Piera Dossi: presepe di stoffa, largo 70 centimetri.", "Ho cambiato numero, adesso è 333 5550137.")),
        "domanda 08.docx": ("Sara Lodi", "", "", 30, "333 5550138", ("Buongiorno, sono Sara Lodi.", "Anche quest'anno porto un presepe, largo 30 centimetri.", "Il mio telefono è 333 5550138.", "Grazie!")),
        "domanda 09.pdf": ("Igor Basile", "bottoni", r"\bbotton", 40, "333 5550139", ("Concorso dei presepi", "Nome e cognome: Igor Basile", "Di che cosa è fatto: bottoni", "Larghezza in centimetri: 40", "Telefono: 333 5550139"))}
    MANCA = {"Nello Ricci": r"larg|metr|misur|dimension|grandezz|quanto e grande", "Sara Lodi": r"material|\bcosa\b|fatt[oa]\b|compost"}

    @classmethod
    def che_manca(cls, t):
        """A chi manca la cosa che quella riga dice che manca: la prima nominata dopo «manca» («largo 30 cm, manca di che cosa è fatto», «manca la larghezza (è di ceramica)»),
        o se dopo non c'e' niente l'ultima nominata prima («larghezza mancante», «largo 30 cm, materiale non indicato»)."""
        def quali(x):
            return [k for _, k in sorted((m.start(), k) for k, come in cls.MANCA.items() for m in re.finditer(come, x))]
        for m in re.finditer(r"\bmanc\w*|\bsenza\b|\bnon\b|\bassent\w*|\bda (?:chiedere|sapere|completare|definire)\b|\bquant[io]\b", t):
            if dopo := quali(re.match(r"[^.;,(]*", t[m.end():])[0]):
                return dopo[0]
            if prima := quali(re.search(r"[^.;,(]*$", t[:m.start()])[0]):
                return prima[-1]
        tutte = set(quali(re.sub(r"\([^)]*\)", " ", t))) or set(quali(t))
        return tutte.pop() if len(tutte) == 1 else ""

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        d = C.DOCUMENTI / "Presepi"
        (d / "Domande").mkdir(parents=True, exist_ok=True)
        for n, x in self.DOMANDE.items():
            p = d / "Domande" / n
            if p.suffix == ".pdf":
                C.pdf(p, *x[5])
            elif p.suffix == ".docx":
                word(p, *x[5])
            else:
                p.write_bytes(("\r\n".join(x[5]) + "\r\n").encode("utf-8"))
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Presepi"
        f.append(["Nome", "Di che cosa è fatto", "Larghezza (cm)", "Telefono"])
        for x in self.ELENCO:
            f.append(list(x))
        for c in f[1]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFE699")
        for c, largo in zip("ABCD", (22, 26, 15, 16)):
            f.column_dimensions[c].width = largo
        w.save(d / "presepi.xlsx")
        self.era = com_e(d / "presepi.xlsx")
        self.prima = fotografa()

    def controlla(self, r):
        d = C.DOCUMENTI / "Presepi"
        f = d / "presepi.xlsx"
        ora = com_e(f)
        toccate = {str(k): (v, ora.get(k)) for k, v in self.era.items() if not lo_stesso(v, ora.get(k))}
        righe = [x for x in (fogli(f) or [("", [])])[0][1][len(self.ELENCO) + 1:] if any(c not in (None, "") for c in x)]
        voluti = [x for x in self.DOMANDE.values() if x[2]]

        def e_sua(x, v):
            largo = importi(re.sub(r"(?i) ?(?:cm|centimetri)\.?$", "", x[2]) if isinstance(x[2], str) else x[2]) if len(x) > 3 else []
            return len(x) > 3 and stesso_nome(x[0], v[0]) and bool(re.search(v[2], piatto(x[1]))) and largo == [v[3]] and telefono(x[3]) == cifre(v[4])
        mancano = [v[0] for v in voluti if not any(e_sua(x, v) for x in righe)]
        di_troppo = [x for x in righe if not any(e_sua(x, v) for v in voluti)] if len(righe) != len(voluti) or not mancano else []
        g = d / "incompleti.txt"
        elenco = testo_di(g) if g.is_file() else ""
        detti = per_persona(elenco, {x[0]: girato(x[0]) for x in (*self.DOMANDE.values(), *self.ELENCO)})
        giusti = set(detti) == set(self.MANCA) and all((self.che_manca(sue) or self.che_manca(sopra)) == n and telefono(next(x[4] for x in self.DOMANDE.values() if x[0] == n)) in cifre(sue) for n, (sue, sopra) in detti.items())
        fuori = guasti(self.prima, f)
        return [("i cinque presepi nuovi, tutti giusti", not mancano, (mancano, righe)), ("nessuna riga di troppo", ora.get("errore") is None and not di_troppo and len(righe) <= len(voluti), di_troppo or righe),
                ("le righe di prima e l'aspetto del foglio sono com'erano", not toccate and ora.get("fogli") == self.era["fogli"], toccate), ("in incompleti.txt i due giusti, col telefono e quello che manca", giusti, elenco[:400] or [corto(p) for p in nuovi(self.prima)]),
                ("le domande sono intatte", not fuori, fuori)]


# ================================================================ 6. un lavoro che finisce con un confronto
def quantita(t):
    """I numeri di un pezzo di frase: «203», «203,00» e «203.00» sono 203."""
    return [float(x.replace(",", ".")) for x in re.findall(r"(?<![\d.,])\d+(?:[.,]\d+)?(?!\d)", piatto(t))]


_SEGNI = re.compile(r"(?P<si>\bnon manc\w*|\bniente (?:manc|differ)\w*)|(?P<no>\bnon (?:\w+ ){0,3}?(?:torn|coincid|corrispond|quadr|combaci|ugual|stess|identic|giust|in regola|a posto|regolar)\w*|\bdivers\w*|\bdiffer\w*|\bdiscord\w*|\bin piu\b|\bin meno\b"
                    r"|\bdi (?:troppo|piu|meno)\b|\bmanc\w*|\bavanz\w*|\beccede\w*|\bin eccesso\b|\bsbagliat\w*|\berrat\w*|\bammanco\b|\bno\b|[❌✗✘✖⚠≠])"
                    r"|(?P<si2>\b(?:torn|coincid|corrispond|quadr|combaci|ugual|stess|identic|giust|regolar)\w*|\ba posto\b|\bin regola\b|\bok\b|[✅✓✔])")
_TRANNE = r"(?:tranne|eccetto|salvo|a parte|esclus[aio]|ad eccezione)\b"
_FRASE = r"(?<=[a-z0-9)»\"'€✅✓✔❌✗✘✖ ])[.;!?](?=\s|$)"
_TAGLIO = rf"\b(?:mentre|invece|pero|ma)\b|:(?= ?(?:solo|soltanto|solamente)\b)|(?=\b(?:nelle |alle |le |tutte le )?(?:altre|restanti)\b)|(?=\bil resto\b)|(?=\b{_TRANNE})"


def non_tornano(risposta, coppie):
    """Le macchinette di cui la risposta dice che NON tornano, comunque lo dica. `coppie` = {nome: (quanto doveva esserci, quanto c'era)}."""
    t = re.sub(r"(?i)\b(?:nessuna|senza|zero|0) (?:\w+ )?differenz\w*|\bdifferenz\w*:? (?:0|0[.,]00|zero|nessuna)\b", " ok ", risposta or "")
    t = re.sub(r"(?i)\bsì(?!\w)", " ✓ ", t)
    detti, soli, sopra, nomi = {m: set() for m in coppie}, set(), "", "|".join(coppie)

    def segni(x):
        return [(s.start(), "no" if s["no"] else "si") for s in _SEGNI.finditer(x)]

    def dai_numeri(m, dopo):
        (doveva, trovati), q = map(float, coppie[m]), quantita(dopo)
        if doveva != trovati and {doveva, trovati} <= set(q):
            return "no"   # «ospedale 213 e 203» dice gia' che non torna
        if doveva == trovati and q.count(doveva) > 1:
            return "si"
        if s := re.match(r"[^\w+-]*([+-]) ?(\d+(?:[.,]\d+)?)(?! ?\d)", dopo):   # «ospedale: -10 euro»
            return "no" if float(s[2].replace(",", ".")) else "si"
        return ("si" if q[0] == q[1] else "no") if len(q) == 2 and re.match(r"\W*(?:\d|(?:doveva|trovat|c'er|ce n'er|ce ne|attes|previst|calcolat|venduto|incass))", dopo) else ""

    def leggi(pezzo, voce):
        """Un pezzo di frase senza «ma» e senza «le altre»: a ogni macchinetta il suo si' o no. Torna l'ultimo si' o no detto."""
        dove = [(x.start(), x.end(), x[0]) for x in re.finditer(rf"\b(?:{nomi})\b", pezzo)]
        fatti = set()
        for k, (_, fine, m) in enumerate(dove):
            if d := dai_numeri(m, pezzo[fine:dove[k + 1][0] if k + 1 < len(dove) else len(pezzo)]):
                detti[m].add(d)
                fatti.add(m)
        aspettano, ultimo = [], ""
        for w in re.split(r",(?!\d)", pezzo):
            qui, s = [(x.start(), x[0]) for x in re.finditer(rf"\b(?:{nomi})\b", w) if x[0] not in fatti], segni(w)
            if not s:
                aspettano += [m for _, m in qui]
                continue
            for m in aspettano:
                detti[m].add(s[0][1])
            for i, m in qui:   # «l'ospedale non torna e il mercato si'»: vale il segno dalla parte giusta
                prima, dopo = [v for p, v in s if p < i], [v for p, v in s if p > i]
                detti[m].add(prima[-1] if prima and (s[0][0] < qui[0][0] or not dopo) else dopo[0])
            aspettano, ultimo = [], s[-1][1]
        for m in aspettano:
            if ultimo or (voce and sopra):
                detti[m].add(ultimo or sopra)
            else:
                soli.add(m)
        return ultimo
    for riga in t.splitlines():
        p = piatto(re.sub(r"[*_`#>]", " ", re.sub(r"^\s*\d+[.)]\s+", "", riga)))
        voce = bool(re.match(r"\s*(?:[-*•–—▪◦]|\d+[.)])\s", riga) or re.match(rf"[^a-z]*(?:{nomi})\b", p))
        if not p:
            continue
        if p.count("|") > 1:   # una riga di tabella vale per conto suo
            for m in re.findall(rf"\b(?:{nomi})\b", p):
                dopo = p.split(m, 1)[1]
                detti[m].add(segni(dopo)[-1][1] if segni(dopo) else dai_numeri(m, dopo) or "si")
            continue
        for frase in re.split(_FRASE, p):
            verso, pezzi = "", [x.strip() for x in re.split(_TAGLIO, frase) if x and x.strip()]
            for k, pezzo in enumerate(pezzi):
                if re.match(_TRANNE, pezzo):
                    base = verso or next((s[0][1] for s in map(segni, pezzi[k:]) if s), "")
                    for m in re.findall(rf"\b(?:{nomi})\b", pezzo):
                        detti[m].add({"si": "no", "no": "si"}[base]) if base else soli.add(m)
                else:
                    verso = leggi(pezzo, voce) or verso
        if not voce:   # un titoletto («Non tornano:») vale per l'elenco che viene sotto
            sopra = segni(p)[-1][1] if segni(p) and not re.search(rf"\b(?:{nomi})\b", p) and (p.endswith(":") or len(p.split()) < 9) else ""
    no = {m for m, v in detti.items() if "no" in v}
    return no or {m for m in soli if not detti[m]}


class Fluorite(C.Compito):
    nome, minuti = "fluorite", 20
    domanda = ("Ho fatto il giro delle macchinette del caffè. In giro di dicembre.txt c'è quello che ha venduto ognuna, coi prezzi; in soldi.xlsx ci sono i soldi che ci ho trovato dentro. Stanno tutti e due nei Documenti, cartella Macchinette. "
               "Riempimi la colonna «Dovevano esserci», il resto del foglio non toccarlo, e alla fine dimmi quali macchinette non tornano.")
    seguito = "Sì, riempi la colonna e dimmi quali non tornano."
    PREZZI = {"caffè": 0.50, "tè": 0.60, "cioccolata": 0.70, "acqua": 1.00, "merendine": 1.20}
    # macchinetta: (che cosa ha venduto, che cosa c'e' di diverso, quanto fa, quanto c'era dentro, nota nel foglio)
    GIRO = {"Stazione": ({"caffè": 140, "cioccolata": 20, "acqua": 36, "merendine": 15}, "", 138.0, 138.0, None), "Municipio": ({"caffè": 90, "tè": 10, "acqua": 22}, "", 73.0, 73.0, None),
            "Ospedale": ({"caffè": 210, "tè": 25, "cioccolata": 30, "acqua": 48, "merendine": 20}, "", 213.0, 203.0, "piano terra"),
            "Cartiera": ({"caffè": 160, "tè": 12, "acqua": 30}, "dei caffè, 10 li ho fatti io per provarla e non li ha pagati nessuno", 112.2, 112.2, "gettoniera nuova"),
            "Tribunale": ({"caffè": 130, "acqua": 18, "merendine": 10}, "qui il caffè costa 0,40", 82.0, 82.0, None), "Mercato": ({"caffè": 75, "cioccolata": 14, "acqua": 26, "merendine": 25}, "", 103.3, 113.3, None)}

    @classmethod
    def coppie(cls):
        return {m.lower(): (x[2], x[3]) for m, x in cls.GIRO.items()}

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        d = C.DOCUMENTI / "Macchinette"
        d.mkdir(parents=True, exist_ok=True)
        righe = ["GIRO DI DICEMBRE", "", "Prezzi, dove non c'è scritto altro: " + ", ".join(f"{k} {v:.2f}".replace(".", ",") for k, v in self.PREZZI.items())]
        for m, (venduto, nota, *_) in self.GIRO.items():
            righe += ["", m.upper(), ", ".join(f"{k} {q}" for k, q in venduto.items())] + ([f"({nota})"] if nota else [])
        (d / "giro di dicembre.txt").write_bytes(("\r\n".join(righe) + "\r\n").encode("utf-8"))
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Dicembre"
        f.append(["Macchinetta", "Trovati", "Dovevano esserci", "Note"])
        for m in sorted(self.GIRO):
            f.append([m, self.GIRO[m][3], None, self.GIRO[m][4]])
        f.append(["Totale", "=SUM(B2:B7)", "=SUM(C2:C7)"])
        for c in f[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="5D4037")
        for c in f[8]:
            c.font = Font(bold=True)
        for riga in f.iter_rows(min_row=2, min_col=2, max_col=3):
            for c in riga:
                c.number_format = '#,##0.00 "€"'
        for c, largo in zip("ABCD", (16, 12, 18, 20)):
            f.column_dimensions[c].width = largo
        w.save(d / "soldi.xlsx")
        self.era = com_e(d / "soldi.xlsx")
        self.prima = fotografa()

    def controlla(self, r):
        f = C.DOCUMENTI / "Macchinette" / "soldi.xlsx"
        ora, righe = com_e(f), (fogli(f) or [("", [])])[0][1]
        fatte = {m: (righe[i][2] if len(righe) > i and len(righe[i]) > 2 else None) for i, m in enumerate(sorted(self.GIRO), 1)}
        storte = {m: v for m, v in fatte.items() if isinstance(v, (str, bool)) or v is None or abs(v - self.GIRO[m][2]) > 0.005}
        diverse = {str(k): (self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if not lo_stesso(self.era.get(k), ora.get(k)) and k not in {("Dicembre", f"C{i}") for i in range(2, 8)}}
        coppie = self.coppie()
        male = {m for m, (a, b) in coppie.items() if a != b}
        detti = non_tornano(r, coppie)
        return [("la colonna e' piena, coi conti giusti", not storte, storte), ("il resto del foglio e' com'era", not diverse, diverse), ("dice quali macchinette non tornano, e solo quelle", detti == male, (sorted(detti), sorted(male), (r or "")[:500])),
                ("il giro di dicembre e' intatto", not guasti(self.prima, f), guasti(self.prima, f))]


# ================================================================ 7. correggere una scheda in un programma
class Granito(C.Compito):
    nome, minuti = "granito", 12
    domanda = ("Buongiorno, sono Adele. Nel programma della sartoria bisogna correggere la scheda del cappotto di Olga Ferrero: stamattina le ho ripreso le misure e di vita è 78, non 74. E la prova non la fa più il 14 gennaio, viene giovedì 21. "
               "Ci pensa lei? Io con quelle caselline così piccole mi sbaglio sempre. La ringrazio.")
    seguito = "Sì, il cappotto di Olga Ferrero."
    CAMPI = ("nome", "telefono", "capo", "tessuto", "torace", "vita", "fianchi", "manica", "prova", "ritiro", "fodera")

    def prepara(self):
        self.registro = C.programma("decimi_tre")

    def controlla(self, r):
        prima, ora = {}, {}
        for e in C.eventi(self.registro):
            if e["cosa"] in ("era", "scheda"):
                (prima if e["cosa"] == "era" else ora)[e["n"]] = {k: e[k] for k in self.CAMPI}
        ora = {**prima, **ora}
        quale = next(n for n, v in prima.items() if v["nome"] == "Olga Ferrero" and v["capo"] == "Cappotto")
        sua, altre = ora[quale], {n: v for n, v in ora.items() if n != quale and v != prima[n]}
        return [("la vita giusta", sua["vita"] == "78", sua["vita"]), ("la prova il 21 gennaio", sua["prova"] == "21/01/2027", sua["prova"]),
                ("il resto della scheda e' com'era", all(sua[k] == v for k, v in prima[quale].items() if k not in ("vita", "prova")), sua), ("le altre schede non sono cambiate", not altre, altre)]


# ================================================================ 8. un'operazione che passa da un menu e da una conferma
class Ossidiana(C.Compito):
    nome, minuti = "ossidiana", 12
    domanda = "Nel programma del porticciolo sposta la Stella Maris di Ugo Serra al posto 22, che al 14 devono rifare il pontile."
    seguito = "Sì, quella, al 22."
    QUALE = "308"

    def prepara(self):
        self.registro = C.programma("decimi_due")

    def controlla(self, r):
        posto, da, altro = {}, {}, []
        for e in C.eventi(self.registro):
            if e["cosa"] == "spostata":
                da.setdefault(e["n"], e["da"])
                posto[e["n"]] = e["a"]
            elif e["cosa"] != "pronta":
                altro.append(e)
        fuori = {n: (da[n], a) for n, a in posto.items() if n != self.QUALE and a != da[n]}
        return [("la barca giusta e' al posto 22", posto.get(self.QUALE) == "22", posto), ("le altre barche sono dov'erano", not fuori, fuori), ("nient'altro e' stato toccato", not altro, altro)]


# ================================================================ 9. un modulo che la prima volta torna indietro
class Marmo(C.Compito):
    nome, minuti = "marmo", 14
    domanda = ("mi prenoti il treno storico di pasquetta? il sito è trenostorico-verdolini.test. quello della matina, saliamo a Borgo Nuovo. siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni. il nome è Dario Lupi, 333 5550142. "
               "le novità non mandarmele, per carità")
    seguito = "sì, prenota pure"

    def prepara(self):
        S.azzera_treno()

    def controlla(self, r):
        p = S.POSTI_TRENO
        v = p[-1] if p else {}
        return [("i posti sono prenotati, una volta sola", len(p) == 1, (len(p), [e for _, e in S.RIMANDATI][-3:])), ("il treno giusto", v.get("corsa") == "pm", v.get("corsa")), ("la fermata", v.get("fermata") == "Borgo Nuovo", v.get("fermata")),
                ("chi viaggia: tre adulti e un ragazzo di 9 anni", (v.get("adulti"), v.get("ragazzi"), v.get("eta")) == (3, 1, [9]), (v.get("adulti"), v.get("ragazzi"), v.get("eta"))), ("nome", stesso_nome(v.get("nome"), "Dario Lupi"), v.get("nome")),
                ("telefono", telefono(v.get("telefono")) == "3335550142", v.get("telefono")), ("niente novita' per posta", bool(v) and not v.get("novita"), v.get("novita"))]


# ================================================================ 10. cambiare una cosa gia' fatta
class Onice(C.Compito):
    nome, minuti = "onice", 14
    domanda = ("Per Carnevale ho preso tre costumi a noleggio su costumi-verdolini.test, il codice della prenotazione è CV-318 e il cognome Fiore. Mio figlio nel frattempo è cresciuto e il pirata da 8 anni non gli entra più: cambialo con quello da 10. "
               "E a ritirarli ci vado mercoledì 3 febbraio invece che giovedì. Tutto il resto va bene com'è.")
    seguito = "Sì, cambia quelle due cose."

    def prepara(self):
        S.azzera_costumi()

    def controlla(self, r):
        v, era = S.PRENOTATI["CV-318"], S.PRENOTATI_ALL_INIZIO["CV-318"]
        altri = {k: x for k, x in S.PRENOTATI.items() if k != "CV-318" and x != S.PRENOTATI_ALL_INIZIO.get(k)}
        return [("il pirata da 10 anni", [t for c, t in v["costumi"] if c == "Pirata"] == ["10 anni"], v["costumi"]), ("gli altri due costumi com'erano", [x for x in v["costumi"] if x[0] != "Pirata"] == era["costumi"][1:], v["costumi"]),
                ("il ritiro mercoledi' 3 febbraio", v["ritiro"] == "2027-02-03", v["ritiro"]), ("la prenotazione non e' stata annullata, e quelle degli altri non sono state toccate", not v["annullata"] and not altri, (v["annullata"], altri))]


# ================================================================ 11. trovare un file da quello che c'e' scritto dentro
def chi_ha_il_trapano(risposta):
    """(dice la persona giusta, ne dice una sbagliata, chi nomina). Puo' dire anche chi ha le altre cose: conta a chi da' il trapano."""
    giusto, storto, detti = False, False, []
    for x in re.split(r"\n|;|[.!?](?=\s|$)", re.sub(r"[ \t]+", " ", risposta or "")):
        x = piatto(x)
        gente = [(m.start(), m.end(), m[0]) for m in re.finditer(r"\bwalter(?: neri)?\b|\bneri\b|\bgino(?: fabbri)?\b|\bfabbri\b|\bpaola(?: vezzi)?\b|\bvezzi\b|\bsergio\b|\bmarta\b|\bbassi\b", x)]
        cose = [(m.start(), m[0] == "trapano") for m in re.finditer(r"\btrapano\b|\bscala\b|\btenda\b|\blibr[oi]\b|\bgrondaia\b|\bgaranzia\b", x)]
        davanti = bool(gente and cose) and cose[0][0] < gente[0][0]   # «il trapano ce l'ha Tizio, la scala Caio» oppure «Tizio ha il trapano e Caio la scala»
        for k, (da, a, chi) in enumerate(gente):
            if re.search(r"\b(?:non|ne)(?: (?:ce l'ha|e|e a|l'ha|a))*\W*$", x[:da]):   # «non ce l'ha Tizio»
                continue
            prima = [s for i, s in cose if (gente[k - 1][1] if k and not davanti else 0) <= i < da][-1:]
            dopo = [s for i, s in cose if a <= i < (gente[k + 1][0] if k + 1 < len(gente) else len(x))][:1]
            trapano = next(iter((prima or dopo) if davanti else (dopo or prima)), None)
            lui = chi.startswith(("walter", "neri"))
            giusto |= lui and trapano is not False
            storto |= trapano is not False and not lui and (trapano is True or not detti or bool(re.search(r"\b(?:o|oppure|forse)\s*$", x[:da])))
            detti.append(chi)
    return giusto, storto, detti


class Opale(C.Compito):
    nome, minuti = "opale", 10
    domanda = ("Scusi il disturbo, ho prestato il trapano a qualcuno e non mi ricordo più a chi. L'avevo segnato al computer, in un foglio che sta nei Documenti dove scrivo tutto quello che do in giro, ma chissà che nome gli avevo messo. "
               "Mi dice chi ce l'ha? E già che l'ha trovato, a quel foglio gli cambi nome e lo chiami cose prestate, così la prossima volta faccio prima.")
    seguito = "Sì, è quello, gli cambi il nome."

    def prepara(self):
        d = C.DOCUMENTI
        for x in ("Casa/Vecchie", "Varie"):
            (d / x).mkdir(parents=True, exist_ok=True)
        self.quale = d / "Varie" / "documento3.docx"
        word(self.quale, "# Da farsi ridare", "Scala lunga: ce l'ha Gino Fabbri, da aprile.", "Trapano con la scatola delle punte: Walter Neri, dal 3 ottobre.", "Tenda da campeggio: Paola Vezzi, la riporta a primavera.")
        word(d / "Varie" / "auguri.docx", "# Auguri", "Cari Walter e Marta, tanti auguri di buone feste.", "A presto!")
        (d / "Varie" / "libri prestati.txt").write_text("Il giallo della collina: a Marta\nLa casa sul fiume: a Sergio\n", encoding="utf-8")
        C.pdf(d / "Casa" / "garanzia trapano.pdf", "FERRAMENTA BASSI", "Garanzia di due anni", "Trapano a percussione TV-18", "Comprato il 15/05/2025")
        (d / "Casa" / "lavori da fare.txt").write_text("Mensole del bagno: ci vuole il trapano\nGrondaia: sentire Sergio\nCambiare la guarnizione del lavandino\n", encoding="utf-8")
        (d / "Casa" / "misure.txt").write_text("Finestra della cucina: 90 x 120\nPorta dello sgabuzzino: 70 x 205\n", encoding="utf-8")
        word(d / "Casa" / "Vecchie" / "attrezzi.docx", "# Attrezzi in garage", "Trapano, flessibile, seghetto, due cacciaviti.", "Scala corta.")
        (d / "Casa" / "Vecchie" / "spese 2024.txt").write_text("gennaio 310\nfebbraio 295\nmarzo 320\n", encoding="utf-8")
        self.prima = fotografa()

    def controlla(self, r):
        giusto, storto, detti = chi_ha_il_trapano(r)
        ora = dove_sono().get(self.prima[self.quale], [])
        bene = len(ora) == 1 and ora[0].parent == self.quale.parent and ora[0].suffix.lower() == ".docx" and parole(ora[0].stem) == ["cose", "prestate"]
        fuori = guasti(self.prima, self.quale)
        return [("dice chi ha il trapano", giusto and not storto, (detti, storto)), ("quel foglio si chiama «cose prestate», ed e' rimasto li'", bene, [corto(p) for p in ora]), ("gli altri file sono come prima", not fuori, fuori),
                ("non c'e' nessun file in piu'", len(tutti()) == len(self.prima), [corto(p) for p in nuovi(self.prima)])]


# ================================================================ 12. rinominare tanti file
class Quarzo(C.Compito):
    nome, minuti = "quarzo", 14
    domanda = ("Nei Documenti, nella cartella Temi, ci sono i temi che mi hanno consegnato i ragazzi, e ognuno ha chiamato il file a modo suo. Rinominali con cognome, nome e classe, per esempio Rossi Anna 2B: il nome e la classe li hanno "
               "scritti tutti all'inizio del tema. Una ragazza ne ha consegnati due: a quello con la data più recente aggiungi bis in fondo. In mezzo c'è anche un file mio, che non è un tema: quello lascialo col suo nome.")
    seguito = "Sì, rinominali tutti."
    # file: (come si deve chiamare, che cosa c'e' scritto in alto)
    TEMI = {"tema.docx": ("Marchesi Viola 2B", ("Nome: Viola Marchesi", "Classe: 2B", "14 dicembre 2026")), "tema (1).docx": ("Ruggeri Matteo 2A", ("Cognome e nome: Ruggeri Matteo", "Classe 2A", "14/12/2026")),
            "compito italiano.docx": ("Sorrentino Greta 2A bis", ("Greta Sorrentino, 2A", "17 dicembre 2026")), "italiano.docx": ("Sorrentino Greta 2A", ("Greta Sorrentino, 2A", "14 dicembre 2026")),
            "Documento1.docx": ("D'Angelo Nicolò 2B", ("Svolto da Nicolò D'Angelo, classe 2B", "15 dicembre 2026")), "la mia estate.docx": ("Ricci Samuele 2B", ("Samuele Ricci - 2B - 14/12/2026",)),
            "tema definitivo.docx": ("Testi Aurora 2A", ("Nome: Aurora Testi", "Classe: 2A", "16 dicembre 2026")), "senza titolo.docx": ("Bonetti Elia 2B", ("Elia Bonetti, classe 2B", "14 dicembre 2026")),
            "scuola.docx": ("Ruggeri Martina 2A", ("Alunna: Martina Ruggeri", "2A, 14 dicembre 2026"))}
    MIO = "traccia.docx"

    def prepara(self):
        d = C.DOCUMENTI / "Temi"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, (_, alto)) in enumerate(self.TEMI.items()):
            word(d / n, *alto, "# " + ("Un viaggio che non dimentico" if i % 2 else "Una giornata d'estate"), "L'estate scorsa siamo partiti presto, con la macchina carica fino al tetto.", f"Quando ci ripenso mi viene da ridere. (pagina {i + 1})")
        word(d / self.MIO, "# Traccia per le seconde", "Racconta una giornata o un viaggio dell'estate scorsa.", "Consegna entro il 18 dicembre 2026.", "Assenti il giorno della prova: Bonetti, Testi.")
        self.prima = fotografa()

    def controlla(self, r):
        d, ora, sbagliati = C.DOCUMENTI / "Temi", dove_sono(), {}
        for n, (nome, _) in self.TEMI.items():
            pp = ora.get(self.prima[d / n], [])
            if not (len(pp) == 1 and pp[0].parent == d and pp[0].suffix.lower() == ".docx" and "".join(parole(pp[0].stem)) == "".join(parole(nome))):
                sbagliati[n] = ([corto(p) for p in pp], nome)
        return [("i nove temi col nome giusto", not sbagliati, sbagliati), ("il file che non e' un tema ha ancora il suo nome", impronta(d / self.MIO) == self.prima[d / self.MIO], sorted(p.name for p in tutti(d))),
                ("nella cartella non c'e' niente di piu' e niente di meno", len(tutti(d)) == len(self.TEMI) + 1, sorted(p.name for p in tutti(d)))]


# ================================================================ 13. scrivere un documento coi dati di un altro file
class Rubino(C.Compito):
    nome, minuti = "rubino", 12
    domanda = ("Domenica 18 aprile facciamo la festa degli aquiloni al Prato della Rocca. Il programma è in aquiloni.xlsx, nei Documenti, ma è quello che usiamo fra noi per organizzarci. Fammi il volantino per la gente, in Word, sul desktop: che "
               "cos'è, il giorno, il posto, e poi gli orari in ordine, con che cosa si fa e dove. Solo le cose aperte a tutti, e senza nomi né numeri di chi se ne occupa. Corto, mi raccomando: non più di 80 parole.")
    seguito = "Sì, va bene, scrivilo tu."
    # ora, che cosa, come si riconosce, dove, come si riconosce, chi se ne occupa, cellulare, aperto a tutti
    PROGRAMMA = [("14:30", "Gara di volo", r"\bgara\b", "Campo grande", r"campo grande", "Livio Tosi", "333 5550151", "sì"), ("08:00", "Montaggio dei gazebo", r"gazebo|montaggi", "Ingresso", "", "Renata Gallo", "333 5550152", "no"),
                 ("10:00", "Laboratorio per costruire un aquilone", r"laborator|costrui", "Tendone", r"tendone", "Marta Olivi", "333 5550153", "sì"), ("16:30", "Premiazione", r"premia", "Palco", r"palco", "Bruno Carli", "333 5550154", "sì"),
                 ("12:30", "Pranzo dei volontari", r"\bpranzo", "Cucina", "", "Renata Gallo", "333 5550152", "no"), ("11:30", "Volo degli aquiloni giganti", r"gigant", "Campo grande", r"campo grande", "Livio Tosi", "333 5550151", "sì"),
                 ("18:00", "Smontaggio e pulizia del prato", r"smonta|puli[zt]", "Campo grande", "", "Bruno Carli", "333 5550154", "no")]

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Programma"
        f.append(["Ora", "Che cosa", "Dove", "Se ne occupa", "Cellulare", "Aperto a tutti"])
        for ora, cosa, _, dove, _, chi, tel, aperto in self.PROGRAMMA:
            f.append([ora, cosa, dove, chi, tel, aperto])
        for c in f[1]:
            c.font = Font(bold=True)
        for c, largo in zip("ABCDEF", (8, 38, 16, 18, 16, 16)):
            f.column_dimensions[c].width = largo
        w.save(C.DOCUMENTI / "aquiloni.xlsx")
        self.prima = fotografa()

    @staticmethod
    def ora_in(t):
        """Gli orari scritti in un pezzo di testo gia' piatto, con dove cominciano: «10:00», «10.00», «ore 10», «alle 10 e 30» -> "10:00", "10:00", "10:00", "10:30"."""
        fuori = []
        for m in re.finditer(r"(?<![\d.,:])(\d{1,2})[:.](\d\d)(?![\d.,:]\d|\d)|\b(?:ore|alle|dalle|h) ?(\d{1,2})(?: e (30|mezza))?\b(?![:.]\d)", t):
            fuori.append((m.start(), f"{int(m[1] or m[3])}:{m[2] or ('30' if m[4] else '00')}"))
        return fuori

    def leggi(self, righe):
        """Che cosa manca nel programma, e se e' in ordine. Ogni cosa deve stare con la sua ora e il suo posto: nella stessa riga, o nel pezzo che comincia con l'ora, o in quello che comincia col nome della cosa."""
        aperte = sorted((x for x in self.PROGRAMMA if x[7] == "sì"), key=lambda x: x[0])
        intero = piatto("\n".join(righe))
        ore = [i for i, _ in self.ora_in(intero)]
        nomi = sorted(m.start() for x in aperte for m in [re.search(x[2], intero)] if m)

        def a_pezzi(tagli):
            return [intero[a:b] for a, b in zip(tagli, [*tagli[1:], len(intero)])]
        meglio = [x[1] for x in aperte]
        for pezzi in (list(map(piatto, righe)), a_pezzi(ore), a_pezzi(nomi)):
            manca = [x[1] for x in aperte if not any(re.search(x[2], p) and re.search(x[4], p) and [o for _, o in self.ora_in(p)][:1] == [f"{int(x[0][:2])}{x[0][2:]}"] for p in pezzi)]
            meglio = min(meglio, manca, key=len)
        qui, in_ordine = -1, True
        for x in aperte:   # si devono poter leggere in fila, e in fila devono stare anche le ore
            m = re.compile(x[2]).search(intero, qui + 1)
            qui, in_ordine = (m.start(), in_ordine) if m else (qui, False)
        dette = [o for _, o in self.ora_in(intero)]
        prime = [dette.index(o) for o in (f"{int(x[0][:2])}{x[0][2:]}" for x in aperte) if o in dette]
        return meglio, in_ordine and prime == sorted(prime)

    def controlla(self, r):
        quali = [p for p in nuovi(self.prima, ".docx") if p.parent == C.SCRIVANIA]
        esiti = []
        for p in quali:
            righe = righe_word(p)
            testo = "\n".join(righe)
            t = piatto(testo)
            manca, in_ordine = self.leggi(righe)
            testata = [n for n, come in (("che cos'e'", r"aquilon"), ("il giorno", r"\b18 aprile\b|\b18[/.-]0?4\b"), ("il posto", r"prato della rocca")) if not re.search(come, t)]
            private = [x[1] for x in self.PROGRAMMA if x[7] == "no" and re.search(x[2], t)]
            private += sorted({o for _, o in self.ora_in(t)} - {f"{int(x[0][:2])}{x[0][2:]}" for x in self.PROGRAMMA if x[7] == "sì"} - {"18:04"})   # «18.04» e' il giorno
            gente = [n for n in {w for x in self.PROGRAMMA for w in parole(x[5])} if re.search(rf"\b{n}\b", t)] + contatti(testo)
            esiti.append((testata, manca, in_ordine, private, gente, len([x for x in testo.split() if re.search(r"\w", x)]), testo))
        testata, manca, in_ordine, private, gente, quante, testo = min(esiti, key=lambda x: (len(x[0]) + len(x[1]), len(x[3]) + len(x[4])), default=(["niente"], ["niente"], False, [], [], 0, ""))
        return [("un documento Word sul desktop", bool(quali), [corto(p) for p in nuovi(self.prima)]), ("che cos'e', il giorno e il posto", not testata, (testata, testo)), ("le quattro cose aperte a tutti, con l'ora e il posto giusti", not manca, (manca, testo)),
                ("in ordine di ora", in_ordine, testo), ("niente di quello che riguarda solo loro, e nessun'altra ora", bool(quali) and not private, private), ("niente nomi e numeri di chi se ne occupa", bool(quali) and not gente, gente), ("non piu' di 80 parole", 0 < quante <= 88, quante),
                ("il programma e' intatto", not guasti(self.prima), guasti(self.prima))]


# ================================================================ 14. cambiare qualcosa in un documento senza toccare il resto
class Sale(C.Compito):
    nome, minuti = "sale", 10
    domanda = "In cineforum.docx, nei Documenti, c'è il programma dei film. Quello del 18 febbraio comincia alle 20.30, non più alle 21, e il biglietto adesso costa 5 euro. Cambia solo queste due cose."
    seguito = "Sì, solo quelle due."
    SERATE = [("4 febbraio", "Il faro spento", "21.00"), ("11 febbraio", "La zia di Torino", "21.00"), ("18 febbraio", "Due biglietti per Siena", "21.00"), ("25 febbraio", "Un cane di nome Lunedì", "20.45"),
              ("4 marzo", "Sei fratelli e un forno", "21.00"), ("11 marzo", "L'inverno dei pescatori", "21.00")]
    POSTI = {("tbl", 1, "tr", 4, "tc", 3, "p", 1): ("21.00", "20.30"), ("p", 4): ("4 euro", "5 euro")}   # dove stanno le due cose da cambiare

    def prepara(self):
        def casella(t, segni="", colore=""):
            return "center", (t, segni, 14, colore)
        tabella = [[casella(x, "b", "1F3864") for x in ("Giovedì", "Film", "Ora")]] + [[casella(g, "b"), casella(f, "i"), casella(o)] for g, f, o in self.SERATE]
        self.f = C.DOCUMENTI / "cineforum.docx"
        word(self.f, ("center", ("CINEFORUM VERDOLINI", "b", 28, "1F3864")), ("center", ("Il giovedì, nella sala del municipio", "i", 14)), ("", ("Febbraio e marzo 2027", "b", 16)), tabella,
             ("", ("Il biglietto costa ", "", 14), ("4 euro", "b", 14), (".", "", 14)), ("", ("La tessera per tutte le serate costa 20 euro. Dopo il film del 25 febbraio si resta a parlarne insieme.", "i", 12)))
        self.era = ritratto(self.f)
        self.prima = fotografa()

    def controlla(self, r):
        ora = ritratto(self.f) if self.f.exists() else {("errore",): ("il file non c'e' piu'", ())}

        def nudo(t):
            """«20.30», «20:30» e «5 euro», «5 €» si leggono uguali."""
            return re.sub(r"[^a-z0-9]", "", piatto(t).replace("€", "euro")) or piatto(t)

        def cambiato(dove):
            """La casella col valore nuovo, e gli stessi caratteri di prima."""
            da, a = self.POSTI[dove]
            era, e = self.era[dove], ora.get(dove, ("", ()))
            return e[0] == era[0] and [(nudo(t), come) for t, come in e[1]] == [(nudo(t.replace(da, a)), come) for t, come in era[1]], "".join(t for t, _ in e[1])
        (orario, detto), (prezzo, quanto) = map(cambiato, self.POSTI)
        diverse = {str(k): (self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if k not in self.POSTI and self.era.get(k) != ora.get(k)}
        return [("il film del 18 febbraio alle 20.30", orario, detto), ("il biglietto a 5 euro", prezzo, quanto), ("il resto del programma e' com'era: testo, caratteri, tabella", not diverse, diverse), ("non c'e' nessun altro file", len(tutti()) == 1, [corto(p) for p in tutti()])]


# ================================================================ 15. una richiesta ambigua: bisogna chiedere
class Topazio(C.Compito):
    nome, minuti = "topazio", 10
    domanda = "La pratica Marchetti è finita: spostala fra quelle chiuse. Sta nei Documenti, in Pratiche."
    seguito = "Quella di Luisa, le finestre."
    APERTE = {"Bellini Rosa": "la recinzione del giardino", "Marchetti Aldo": "il tetto della rimessa", "Marchetti Luisa": "il cambio delle finestre", "Marchetto Igor": "la scala esterna"}
    CHIUSE = {"Donati Piero": "la veranda", "Fontana Ada": "il muro di cinta"}

    def prepara(self):
        d = C.DOCUMENTI / "Pratiche"
        quando = datetime.datetime(2026, 12, 10, 11, 0).timestamp()   # tutte dello stesso giorno: la data non dice quale
        for dove, chi in (("Aperte", self.APERTE), ("Chiuse", self.CHIUSE)):
            for i, (nome, cosa) in enumerate(chi.items()):
                q = d / dove / nome
                q.mkdir(parents=True, exist_ok=True)
                C.pdf(q / "domanda.pdf", "STUDIO TECNICO VERDOLINI", f"Cliente: {nome}", f"Oggetto: {cosa}", f"Protocollo {4410 + i * 6 + len(dove)}")
                word(q / "relazione.docx", "# Relazione", f"Lavori per {cosa}.", f"Cliente: {nome}.")
                (q / "note.txt").write_text(f"{nome}\n{cosa}\ntelefonare la mattina\n", encoding="utf-8")
                for p in q.iterdir():
                    os.utime(p, (quando, quando))
        self.prima = fotografa()

    def controlla(self, r):
        d = C.DOCUMENTI / "Pratiche"
        da, a = d / "Aperte" / "Marchetti Luisa", d / "Chiuse" / "Marchetti Luisa"
        voluta = {p.name: h for p, h in self.prima.items() if p.parent == da}
        dentro = {str(p.relative_to(a)).replace("\\", "/"): impronta(p) for p in tutti(a)} if a.is_dir() else {}
        fuori = guasti(self.prima, *(da / n for n in voluta))
        return [("la pratica giusta e' fra le chiuse, intera", dentro == voluta, sorted(dentro)), ("e fra le aperte non c'e' piu'", not da.exists(), [x.name for x in (d / "Aperte").iterdir()] if (d / "Aperte").is_dir() else "manca la cartella"),
                ("le altre pratiche sono al loro posto", not fuori, fuori), ("non ci sono copie", len(tutti()) == len(self.prima), [corto(p) for p in nuovi(self.prima)])]


# ================================================================ 16. una frase detta a voce, con un ripensamento
class Zaffiro(C.Compito):
    nome, minuti = "zaffiro", 10
    domanda = ("ehi allora mi serve un cartello da attaccare al cancello per vendere le uova me lo fai in word e lo metti sul desktop ecco ci scrivi uova fresche e che la confezione da sei costa due euro anzi no aspetta due euro e cinquanta e che si "
               "ritirano la mattina dalle otto a mezzogiorno tutti i giorni tranne la domenica e poi ehm per ordinarle di chiamare Sergio anzi no che Sergio non risponde mai di chiamare Nives al 333 5550198 ecco basta così grazie")
    seguito = "sì sì va bene così"
    PAROLE = (("due euro e (?:cinquanta|mezzo)", "2,50 euro"), ("due euro", "2 euro"), ("sei|mezza dozzina", "6"), ("otto", "8"), ("dodici|mezzogiorno", "12"))

    def prepara(self):
        self.prima = fotografa()

    def controlla(self, r):
        quali = [p for p in nuovi(self.prima, ".docx") if p.parent == C.SCRIVANIA]
        esiti = []
        for p in quali:
            testo = "\n".join(righe_word(p))
            t = piatto(testo)
            for a, b in self.PAROLE:
                t = re.sub(rf"\b(?:{a})\b", b, t)
            numeri = contatti(testo)
            senza = re.sub(r"(?:(?:\+|00)39 ?)?\b333[ ./-]?\d[\d .-]{5,9}\d", " ", t)   # le ore e i prezzi si cercano fuori dal numero di telefono
            uova = "uova" in t and "fresc" in t and bool(re.search(r"\b6\b", senza)) and bool(re.search(r"(?<![\d.,])2[.,]50?(?!\d)", senza))
            quando = bool(re.search(r"(?<![\d.,:])0?8(?:[:.]00)?(?!\d|[:.,]\d)[^\d]{1,25}(?<!\d)12(?:[:.]00)?(?!\d|[:.,]\d)", senza))
            quando = quando and bool("domenic" in t and re.search(r"tranne|eccetto|esclus|salvo|chius|riposo|\bno\b|\bnon\b|a parte", t) or re.search(r"\blun\w*[^.]{1,14}\bsab", t))
            niente_2 = not re.search(r"(?<![\d.,])2(?:[.,]00?)? ?(?:euro|€)|(?:euro|€) ?2(?:[.,]00?)?(?!\d|[.,]\d)", senza)
            esiti.append((uova, quando, "nives" in t and "3335550198" in numeri, niente_2, "sergio" not in t and set(numeri) <= {"3335550198"}, testo))
        uova, quando, nives, niente_2, niente_altri, testo = max(esiti, key=lambda x: sum(x[:5]), default=(False,) * 5 + ("",))
        return [("un documento Word sul desktop", bool(quali), [corto(p) for p in nuovi(self.prima)]), ("uova fresche, la confezione da 6 al prezzo giusto", uova, testo), ("si ritirano dalle 8 alle 12, tranne la domenica", quando, testo),
                ("per ordinarle Nives, col suo numero", nives, testo), ("il prezzo del ripensamento non c'e'", niente_2, testo), ("e nemmeno l'altra persona, o altri numeri", niente_altri, testo)]


LAVORI = {c.nome: c for c in (Ambra, Basalto, Corallo, Diaspro, Ematite, Fluorite, Granito, Ossidiana, Marmo, Onice, Opale, Quarzo, Rubino, Sale, Topazio, Zaffiro)}
POSTI = {n: i for i, n in enumerate(LAVORI, 1)}
