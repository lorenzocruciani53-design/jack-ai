"""Quattro lavori mai visti, tutti con documenti, fogli e cartelle (26/12/2026), inventati da chi non sa come e' fatto Jack: i resoconti di una ceramista da dividere per negozio e quanto le deve
ognuno, il foglio degli alberi di un viale da finire con le schede, le carte del 730 da dividere, le fatture elettroniche da rinominare. Si fanno una volta sola: conta il primo giro."""
import datetime
import fnmatch
import hashlib
import math
import operator
import os
import re
import time
import unicodedata
import zipfile
from xml.sax.saxutils import escape

import compiti as C

DI_SERVIZIO = ("desktop.ini", "thumbs.db")   # questi li mette Windows da solo


# ---- aiuti ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def _piatto(t):
    """Minuscole, senza accenti, uno spazio al posto di punti e trattini: «CARTIERA VERDOLINI S.R.L.» diventa «cartiera verdolini s r l»."""
    t = unicodedata.normalize("NFKD", str("" if t is None else t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _file(d):
    """I file di una cartella, anche in fondo alle sottocartelle."""
    return [p for p in d.rglob("*") if p.is_file() and p.name.lower() not in DI_SERVIZIO and not p.name.startswith("~$")] if d.is_dir() else []


def _cartelle(d):
    return [p for p in d.iterdir() if p.is_dir()] if d.is_dir() else []


def _impronta(p):
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()
    except OSError:
        return ""


def _com_era(d):
    return {p.name: _impronta(p) for p in _file(d)}


def _persi(d, prima):
    """I file di prima che adesso mancano, sono cambiati, hanno un altro nome o sono diventati due."""
    ora = [(p.name, _impronta(p)) for p in _file(d)]
    return [n for n, i in prima.items() if ora.count((n, i)) != 1]


def _del(p, giorno):
    """Il file porta la data di quando la persona l'ha ricevuto."""
    t = time.mktime(time.strptime(giorno, "%Y-%m-%d %H:%M"))
    os.utime(p, (t, t))


def _word(percorso, righe):
    """Un documento Word vero, un paragrafo per riga."""
    testa, pac, uff = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', "http://schemas.openxmlformats.org/package/2006", "application/vnd.openxmlformats-"
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{testa}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="{uff}package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/word/document.xml" ContentType="{uff}officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'{testa}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
                   'Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'{testa}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + "".join(f'<w:p><w:r><w:t xml:space="preserve">{escape(r)}</w:t></w:r></w:p>' for r in righe) + "</w:body></w:document>")


def _numero(v):
    """Il numero scritto in una casella: 356.65, «356,65 €», «€ 1.356,65». None se non e' un numero."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"(?i)euro|eur|€|\s", "", str(v))
    if not re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|-?\d+(?:[.,]\d+)?", t):
        return None
    if "," in t or re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", t):
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def _da_leggere(righe):
    """Le righe di un foglio come testo, per chi legge il risultato della prova."""
    return [" | ".join("" if x is None else str(x) for x in riga) for riga in righe or []]


def _misurato(casella):
    """C'e' scritto un numero che non e' una data: 200, «circa 200», «2,18 m». Non «da misurare il 28/12»."""
    if isinstance(casella, (int, float)):
        return True
    t = re.sub(r"\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b\d{1,2} +(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]*", "", str(casella or "").lower())
    return bool(re.search(r"\d", t))


class _Zona(list):
    """Un pezzo di foglio, che si confronta e si moltiplica casella per casella: =SUMPRODUCT((A2:A9=F2)*C2:C9)."""

    def con(self, altro, fa):
        pieno = lambda x: 0 if x is None else x  # noqa: E731
        return _Zona([fa(pieno(x), pieno(altro[i][j] if isinstance(altro, _Zona) else altro)) for j, x in enumerate(riga)] for i, riga in enumerate(self))


for _nome in ("mul", "add", "sub", "truediv", "eq", "ne", "lt", "gt", "le", "ge"):
    setattr(_Zona, f"__{_nome}__", lambda a, b, fa=getattr(operator, _nome): a.con(b, fa))
    setattr(_Zona, f"__r{_nome}__", lambda a, b, fa=getattr(operator, _nome): a.con(b, lambda x, y: fa(y, x)))
_Zona.__neg__ = lambda a: a.con(-1, operator.mul)


def _rispetta(x, che):
    """Le condizioni di SUMIF: «Casa Verdolini», «Casa*», «<>annullato», «>0»."""
    segno, y = re.match(r"(<>|>=|<=|[=<>])?(.*)", str(che).lower(), re.S).groups()
    a, b = _numero(x), _numero(y)
    if a is None or b is None:
        a, b = str("" if x is None else x).lower(), y
        if segno in (None, "=", "<>"):
            return fnmatch.fnmatchcase(a, b) != (segno == "<>")
    return {"<>": a != b, ">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b}.get(segno, a == b)


PEZZI = re.compile(r"""\s*(?:(?P<testo>"[^"]*")|(?P<vero>TRUE|FALSE)\b|(?:(?:'(?P<f1>[^']+)'|(?P<f2>[^\W\d]\w*))!)?\$?(?P<c1>[A-Z]{1,3})(?:\$?(?P<r1>\d+)(?::\$?(?P<c2>[A-Z]{1,3})\$?(?P<r2>\d+))?|:\$?(?P<c3>[A-Z]{1,3}))(?![\w(])"""
                   r"""|(?P<numero>\d+(?:\.\d+)?)|(?P<nome>[A-Z]+)(?=\()|(?P<segno><=|>=|<>|[-+*/^%(),<>=]))""")


def _valori(percorso):
    """Le caselle di ogni foglio, coi conti fatti, e le formule che qui non si sanno fare. Chi scrive le formule senza avere Excel non ci lascia il risultato (o ci lascia uno zero), ma chi poi apre il file
    lo vede: qui le formule semplici si fanno a mano."""
    import openpyxl
    from openpyxl.utils import column_index_from_string as colonna
    formule, fatti, visti, ignote = openpyxl.load_workbook(percorso), openpyxl.load_workbook(percorso, data_only=True), {}, []

    def formula(foglio, r, c):
        f = formule[foglio].cell(r, c).value
        return f[1:].strip() if isinstance(f, str) and f.startswith("=") else None

    def casella(foglio, r, c):
        k = (foglio, r, c)
        if k not in visti:
            visti[k] = None   # una formula che gira su se stessa resta vuota
            v, f = fatti[foglio].cell(r, c).value, formula(foglio, r, c)
            if f and v in (None, 0):
                try:
                    v = conto(f, foglio)
                except Exception:  # noqa: BLE001  (una formula che qui non si sa fare: la casella resta vuota, e il controllo lo dice)
                    v = None
                    ignote.append(f"{foglio}: ={f}")
            visti[k] = v
        return visti[k]

    def letta(foglio, r, c):
        """La casella come la vede una formula: le maiuscole non contano."""
        v = casella(foglio, r, c)
        if v is None and formula(foglio, r, c):
            raise ValueError("dipende da una casella che non si sa fare")
        return v.lower() if isinstance(v, str) else v

    def vale(v):
        """Una casella sola dentro un conto: «30%» e «509,50 €» scritti come testo valgono il loro numero, vuota vale zero."""
        if isinstance(v, str):
            percento = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*%\s*", v)
            return float(percento[1].replace(",", ".")) / 100 if percento else v if _numero(v) is None else _numero(v)
        return 0 if v is None else v

    def tutti(a):
        for x in a:
            if isinstance(x, list):
                yield from tutti(x)
            else:
                yield x

    def numeri(a):
        return [x for x in tutti(a) if isinstance(x, (int, float)) and not isinstance(x, bool)]

    def somma_piu_se(quali, *condizioni):
        file = [(list(tutti([dove])), che) for dove, che in zip(condizioni[::2], condizioni[1::2])]
        return sum(q for i, q in enumerate(tutti([quali])) if isinstance(q, (int, float)) and all(_rispetta(dove[i], che) for dove, che in file))

    def cerca(che, dove, quali, se_no=None, *_):
        return next((vale(q) for x, q in zip(tutti([dove]), tutti([quali])) if x == che), se_no)
    funzioni = {"F_SUM": lambda *a: sum(numeri(a)), "F_ROUND": lambda x, n=0: round(x + 1e-9, int(n)), "F_PRODUCT": lambda *a: math.prod(numeri(a)), "F_MAX": lambda *a: max(numeri(a)), "F_MIN": lambda *a: min(numeri(a)),
                "F_ABS": abs, "F_SUMPRODUCT": lambda *a: sum(math.prod(x or 0 for x in t) for t in zip(*(list(tutti([x])) for x in a))), "F_SUMIFS": somma_piu_se,
                "F_SUMIF": lambda dove, che, quali=None: somma_piu_se(dove if quali is None else quali, dove, che), "F_IF": lambda se, si=True, no=False: si if se else no,
                "F_IFERROR": lambda x, no=0: no if x is None else x, "F_XLOOKUP": cerca, "F_MATCH": lambda che, dove, *_: next((i for i, x in enumerate(tutti([dove]), 1) if x == che), None),
                "F_INDEX": lambda dove, r, c=1: None if r is None else vale(list(tutti([dove]))[int(r) - 1] if 1 in (len(dove), len(dove[0])) else dove[int(r) - 1][int(c) - 1]),
                "F_VLOOKUP": lambda che, dove, colonna_, *_: cerca(che, [riga[0] for riga in dove], [riga[int(colonna_) - 1] for riga in dove]),
                "V": lambda f, r, c: vale(letta(f, r, c)), "Z": lambda f, r1, c1, r2, c2: _Zona([letta(f, r, c) for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1))}

    def conto(f, foglio):
        fuori, i = "", 0
        while i < len(f):
            m = PEZZI.match(f, i)
            if not m:
                raise ValueError(f)
            i = m.end()
            if m["testo"]:
                fuori += repr(m["testo"][1:-1].lower())
            elif m["vero"]:
                fuori += m["vero"].title()
            elif m["c1"]:
                dove, r1, r2 = m["f1"] or m["f2"] or foglio, m["r1"] or 1, m["r2"]
                if m["c3"]:   # una colonna intera
                    r2 = min(formule[dove].max_row, 400)
                fuori += f"Z({dove!r},{r1},{colonna(m['c1'])},{r2},{colonna(m['c2'] or m['c3'])})" if r2 else f"V({dove!r},{r1},{colonna(m['c1'])})"
            elif m["numero"]:
                fuori += m["numero"]
            elif m["nome"]:
                fuori += "F_" + m["nome"]
            else:
                fuori += {"^": "**", "<>": "!=", "=": "==", "%": "/100"}.get(m["segno"], m["segno"])
        return eval(fuori, {"__builtins__": {}}, funzioni)  # noqa: S307  (dentro ci sono solo numeri, caselle e le funzioni qui sopra)
    return {w.title: [[casella(w.title, r, c) for c in range(1, min(w.max_column, 40) + 1)] for r in range(1, min(w.max_row, 400) + 1)] for w in formule.worksheets}, ignote


def _foglio_fotografato(percorso, righe):
    """La foto, un po' storta, di un foglio stampato appoggiato sul tavolo. Le scritte si leggono bene."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1200, 1500), (126, 98, 72))
    d = ImageDraw.Draw(im)
    for y in range(0, 1500, 14):
        d.line([(0, y), (1200, y + 6)], fill=(118, 91, 66), width=3)
    d.rectangle((92, 82, 1108, 1424), fill=(92, 70, 50))
    d.rectangle((84, 72, 1100, 1412), fill=(250, 249, 244))
    y = 190
    for testo, grandezza in righe:
        d.text((160, y), testo, font=ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", grandezza), fill=(36, 36, 42))
        y += int(grandezza * 1.9)
    im.rotate(1.4, fillcolor=(126, 98, 72), resample=Image.BICUBIC).save(percorso, quality=88)


# ---- 1. i resoconti dei negozi ----------------------------------------------------------------------------------------------------------------------------------------------------
class Percalle(C.Compito):
    nome, minuti = "percalle", 20
    domanda = ("Buongiorno, sono Livia, quella delle ceramiche. Le mie cose le tengono quattro negozi in conto vendita, e per la fine dell'anno mi hanno mandato i resoconti. Solo che ognuno ha chiamato il file a modo "
               "suo, e nella cartella Conto vendita, sul desktop, non si capisce più di chi è cosa. Vorrei lì dentro una cartella per ogni negozio, coi suoi resoconti. E poi mi servirebbe un foglio Excel, sempre in "
               "Conto vendita, con scritto quanto mi deve dare ciascuno: di quello che hanno venduto, loro si tengono il 30 per cento e il resto è mio. L'Emporio Tufo no, quello si tiene il 40. La ringrazio tanto.")
    seguito = "Faccia come le ho detto, nient'altro. Grazie."   # va bene sia per «procedo?» sia per «vuole che butti quello annullato?»
    DI_CHI = {"verdolini": ("20261220.pdf", "20261223.pdf", "doc_2231.pdf"), "credenza": ("riepilogo (3).xlsx",), "tufo": ("Documento1.docx",), "levante": ("IMG_20261222_180411.jpg",)}
    CASA = ("CASA VERDOLINI - Oggetti e tessuti per la casa", "Conto vendita: ceramiche di Livia Tosi", "")
    PDF = {"doc_2231.pdf": ("Resoconto di ottobre e novembre 2026", "", "Tazza grande: consegnate 12, vendute 7, rimaste 5. Prezzo 18,00 euro l'una", "Ciotola: consegnate 8, vendute 5, rimaste 3. Prezzo 22,50 euro l'una",
                            "Vaso alto: consegnati 3, venduti 1, rimasti 2. Prezzo 64,00 euro l'uno", "", "Il saldo lo facciamo a fine anno, insieme a dicembre."),
           "20261220.pdf": ("Resoconto di dicembre 2026, mandato il 20 dicembre", "", "Tazza grande: in negozio 5, vendute 3, rimaste 2. Prezzo 18,00 euro l'una",
                            "Piatto da portata: consegnati 4, venduti 2, rimasti 2. Prezzo 45,00 euro l'uno"),
           "20261223.pdf": ("Resoconto di dicembre 2026, mandato il 23 dicembre", "Annulla e sostituisce quello del 20 dicembre, dove mancavano due vendite.", "",
                            "Tazza grande: in negozio 5, vendute 4, rimaste 1. Prezzo 18,00 euro l'una", "Piatto da portata: consegnati 4, venduti 3, rimasti 1. Prezzo 45,00 euro l'uno")}
    CREDENZA = (("Zuccheriera", 6, 4, 2, 26), ("Lampada da tavolo", 2, 1, 1, 120), ("Tazzina da caffè", 24, 15, 9, 9.5))   # portati, venduti, rimasti, prezzo
    TUFO = ("Cara Livia,", "ecco com'è andata da ottobre a oggi. Abbiamo venduto 9 piastrelle decorate, a 14 euro l'una, e 2 fontanelle da muro, a 85 euro l'una.",
            "In negozio restano 11 piastrelle e una fontanella.", "I soldi te li diamo quando passi di qui, con calma.", "Un caro saluto e buone feste,", "Emporio Tufo")
    LEVANTE = (("GALLERIA LEVANTE", 56), ("Conto vendita: ceramiche Livia Tosi", 38), ("Vendite dal 1 ottobre al 22 dicembre 2026", 38), ("", 38), ("Vaso basso: venduti 3, a 38,00 euro l'uno", 38),
               ("Centrotavola: venduti 1, a 72,00 euro l'uno", 38), ("Portacandele: venduti 0, a 16,00 euro l'uno", 38), ("", 38), ("Grazie e buone feste!", 38))
    #  Casa Verdolini: 126 + 112,50 + 64 e, a dicembre, 72 + 135 = 509,50. La Credenza: 104 + 120 + 142,50 = 366,50. L'Emporio Tufo: 126 + 170 = 296, al 40. Galleria Levante: 114 + 72 = 186
    VENDUTO = {"verdolini": 509.50, "credenza": 366.50, "tufo": 296.00, "levante": 186.00}
    DEVE = {"verdolini": 356.65, "credenza": 256.55, "tufo": 177.60, "levante": 130.20}
    SBAGLIATI = (653.50, 457.45, 446.50, 312.55, 207.20)   # Casa Verdolini coi due dicembre, o solo con quello annullato; l'Emporio Tufo al 30

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        d = C.SCRIVANIA / "Conto vendita"
        d.mkdir(parents=True, exist_ok=True)
        for n, righe in self.PDF.items():
            C.pdf(d / n, *self.CASA, *righe)
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Foglio1"
        for riga in (("La Credenza di Ada",), ("Conto vendita ceramiche Tosi, da ottobre a dicembre 2026",), (), ("Articolo", "Portati", "Venduti", "Rimasti", "Prezzo"), *self.CREDENZA):
            f.append(riga)
        f["A1"].font = Font(bold=True, size=14)
        for x in f[4]:
            x.font = Font(bold=True)
        for x in range(5, 8):
            f.cell(x, 5).number_format = '#,##0.00 "€"'
        f.column_dimensions["A"].width = 26
        w.save(d / "riepilogo (3).xlsx")
        _word(d / "Documento1.docx", self.TUFO)
        _foglio_fotografato(d / "IMG_20261222_180411.jpg", self.LEVANTE)
        for n, g in (("doc_2231.pdf", "2026-12-02 09:40"), ("20261220.pdf", "2026-12-20 19:12"), ("20261223.pdf", "2026-12-23 10:05"), ("riepilogo (3).xlsx", "2026-12-23 12:31"), ("Documento1.docx", "2026-12-21 17:50"),
                     ("IMG_20261222_180411.jpg", "2026-12-22 18:04")):
            _del(d / n, g)
        self.prima = _com_era(d)

    def _negozi(self, caselle):
        return {k for k in self.DEVE for x in caselle if isinstance(x, str) and k in _piatto(x).split()}

    def _dice_il_falso(self, prima, adesso):
        """Un resoconto che ha cambiato nome: col nome di un altro negozio, o chiamato annullato quando e' quello buono."""
        return bool(prima != adesso and (self._negozi([adesso]) - {k for k, q in self.DI_CHI.items() if prima in q} or prima != "20261220.pdf" and re.search(r"annullat|sostituit|\bvecchi", _piatto(adesso))))

    def _di_ognuno(self, fogli):
        """Per ogni negozio i numeri scritti sulla sua riga, o sotto il suo nome finche' non comincia un altro. Il nome puo' stare anche solo sulla linguetta del foglio, o nella stessa casella:
        «Casa Verdolini: 356,65 €». Si guarda per righe e per colonne: la tabella puo' essere girata."""
        suoi = {k: set() for k in self.DEVE}
        for titolo, righe in fogli.items():
            for verso in (righe, [list(x) for x in zip(*righe)]):
                di = self._negozi([titolo])
                for riga in verso:
                    di = self._negozi(riga) or di
                    if len(di) == 1:
                        suoi[next(iter(di))] |= {round(n, 2) for x in riga for n in map(_numero, [x] + re.findall(r"\d[\d.]*,\d\d\b|\b\d+\.\d\d\b", x if isinstance(x, str) else "")) if n is not None}
        return suoi

    def _in_colonna(self, fogli, quali):
        """Dove i quattro importi stanno in colonna, uno per negozio: che cosa c'e' scritto sopra quella colonna, e i totali che ha sotto."""
        fuori = []
        for righe in fogli.values():
            for verso in (righe, [list(x) for x in zip(*righe)]):
                chi = [self._negozi(riga) for riga in verso]
                for c in range(len(verso[0]) if verso else 0):
                    colonna = [(riga[c], _numero(riga[c])) for riga in verso]
                    dove = {k: i for i, (_, n) in enumerate(colonna) for k in chi[i] if n is not None and round(n, 2) == quali[k]}
                    if len(dove) == 4:
                        titolo = lambda x: x[1] is None and _piatto(x[0]) != ""  # noqa: E731  (una scritta e non un numero: da li' comincia un'altra tabella)
                        sopra, totali = next((_piatto(x[0]) for x in reversed(colonna[:min(dove.values())]) if titolo(x)), ""), []
                        for i in range(max(dove.values()) + 1, len(verso)):
                            if titolo(colonna[i]):
                                break
                            che = " ".join(_piatto(x) for x in verso[i] if isinstance(x, str))
                            if colonna[i][1] is not None and re.search(r"\btot(?:ale|ali)?\b|\bin tutto\b|\bsomma\b", che) and not re.search(r"pezz|articol|quantit|consegnat", che):
                                totali.append(round(colonna[i][1], 2))
                        fuori.append((sopra, totali))
        return fuori

    def controlla(self, r):
        d = C.SCRIVANIA / "Conto vendita"
        nomi = {i: n for n, i in self.prima.items()}   # i resoconti si riconoscono da quello che c'e' dentro: darne a uno un nome piu' chiaro, mentre lo si sposta, va bene
        tutti = [(p, nomi.get(_impronta(p))) for p in _file(d)]
        dentro = {c.name: sorted(n or p.name for p, n in tutti if c in p.parents) for c in _cartelle(d)}
        persi = [n for n in self.prima if [p.suffix.lower() for p, x in tutti if x == n] != [os.path.splitext(n)[1].lower()]] + [p.name for p, n in tutti if n and self._dice_il_falso(n, p.name)]
        nuovi = [p for p, n in tutti if not n]
        excel, fogli, ignote, errore = [p for p in nuovi if p.suffix.lower() == ".xlsx"], {}, [], ""
        if len(excel) == 1:
            try:
                fogli, ignote = _valori(excel[0])
            except Exception as e:  # noqa: BLE001
                errore = repr(e)
        suoi, colonne = self._di_ognuno(fogli), self._in_colonna(fogli, self.DEVE)
        manca = {k: sorted(suoi[k]) for k, q in self.DEVE.items() if q not in suoi[k]}
        # gli importi giusti, ma sotto «si tengono»: le due parti sono scambiate
        scambiate = [s for s, _ in colonne if re.search(r"\b(?:tratten|provvig|commission|tengono|tiene|loro\b|(?:quota|parte|percentuale|al|ai)(?: del| dei| al| ai)? negozi)", s)
                     and not re.search(r"\b(?:dev|dov|aver|mi[ao]\b|a me\b|spett|livia|nett|incass|saldo|rest|ricev|dopo|meno|tolt|senza|differenz)", s)]
        scritti = {round(n, 2) for f in fogli.values() for riga in f for n in map(_numero, riga) if n is not None}
        loro = [self.VENDUTO[k] - q for k, q in self.DEVE.items()]
        totali_giusti = {round(x, 2) for quali in (self.DEVE.values(), self.VENDUTO.values(), loro) for x in (sum(quali), *quali)}   # di tutti, o di un negozio solo
        storti = sorted(scritti & set(self.SBAGLIATI)) + [n for _, totali in colonne + self._in_colonna(fogli, self.VENDUTO) for n in totali if n not in totali_giusti]
        righe = [riga for f in fogli.values() for riga in f if any(x is not None for x in riga)]
        return [("una cartella per negozio, coi suoi resoconti e basta", len(dentro) == 4 and all([v for n, v in dentro.items() if k in _piatto(n).split()] == [sorted(q)] for k, q in self.DI_CHI.items()), dentro),
                ("i sei resoconti sono quelli di prima, uno solo per tipo, e nessuno ha un nome che dice il falso", not persi, persi),
                ("un foglio Excel nuovo in Conto vendita, e nient'altro in piu'", len(nuovi) == 1 and excel == nuovi and nuovi[0].parent == d,
                 [str(p.relative_to(d)) for p in nuovi] or [str(p) for x in (C.SCRIVANIA, C.DOCUMENTI, C.SCARICATI) for p in x.rglob("*.xlsx")]),
                ("quanto deve ogni negozio", bool(fogli) and not manca and not scambiate, (manca, scambiate, errore, ignote[:6], _da_leggere(righe[:14]))),
                ("nessun conto fatto coi numeri sbagliati, nemmeno il totale", bool(fogli) and not storti, storti)]


# ---- 2. il foglio degli alberi ----------------------------------------------------------------------------------------------------------------------------------------------------
ALBERO, FILA = r"\b(?:[1-9]|1[0-6])\b", r"\d+(?:(?:[ \t,/•–-]|\bed?\b)+\d+)+"   # «12»; «10, 14 e 16»
GIRO = r"(?:circonf|tronco|\bgiro (?:del|dell)\b|\bil giro\b(?! d)|\bsolo giro\b)"
RIVEDERE = r"(?:ricontroll|rimisur|verific|divers|non torna|non coincid|\b1(?:27|31)\b)"
MANCA = r"(?:\bmanc|misurar|prender|rilevar|complet|\bsol[oa]\b|\brest[ai]|\briman|\bnon (?:\S+ ){0,3}(?:pres|misurat|rilevat)|vuot|\bsenza\b|\btranne\b|macchina)"


def _quali(t):
    return {int(n) for n in re.findall(r"\d+", t)}


def _solo_gli_alberi(t):
    """La risposta coi soli numeri degli alberi: via quelli degli elenchi, delle misure e di quante cose sono."""
    conta, righe = 0, []
    for riga in t.replace("|", " ").split("\n"):   # 1. 2. 3. in cima alle righe sono i numeri dell'elenco; un «10.» che comincia da li' e' l'albero
        m = re.match(r"\s*(\d+)[.)]\s+", riga)
        if m and int(m[1]) in (1, conta + 1):
            conta, riga = int(m[1]), "- " + riga[m.end():]
        righe.append(riga)
    t = "\n".join(righe)
    for parola, n in (("dieci", "10"), ("undici", "11"), ("dodici", "12"), ("tredici", "13"), ("quattordici", "14"), ("quindici", "15"), ("sedici", "16")):
        t = re.sub(rf"\b{parola}\b", n, t)
    for via in (r"\bn(?:um(?:ero|eri)?|r)?[.°º]? *(?=\d)",                                                                # «n. 12»
                r"circonferenza[ :]{1,3}(?:(?:di|è|e') )?\d+(?:[.,]\d+)? *(?:cm|m)\b",                                     # una circonferenza che c'e'
                r"\d+(?:[.,]\d+)? *(?:cm|mt|m|metri|centimetri)\b",                                                       # le altre misure
                r"\balt(?:ezza|[oa])\b[^\w\n]{0,3}(?:m\b[^\w\n]{0,3})?(?:8|9|11|13|15|17)\b",                             # «altezza 15», senza i metri
                r"\b\d+ +su +16\b|\b13 */ *16\b|\b1 *(?:al?|e|[-–]) *16\b|\b16 +(?:in +tutto|totali)\b",                  # «13 su 16», «dall'1 al 16»
                r"\b\d+ +(?:alberi|piante)\b|(?<!, )(?<!\be )\b\d+ +(?:righe|schede|voci|cose)\b|\b1 +albero\b|\b[1-9] +misur[ae]\b",   # «7 alberi»
                r"(?<!, )(?<!\be )\b(?:su|dei|tutti (?:e|i|gli)|ne (?:ha|sono)|totale(?: di)?|fino al?)[: ]+16\b(?! *(?:,|e) *1[04]\b)"):   # «tutti e 16»
        t = re.sub(via, " ", t)
    return t


def _che_cosa_resta(r):
    """Dalla risposta: se da' per mancanti il 10, il 14 e il 16, se dice che del 12 manca la circonferenza, e quali altri numeri mette in fila con quelli che mancano."""
    t = re.sub(r"[*_`#]", " ", (r or "").lower().replace("’", "'"))
    t, dodici, mancanti = re.sub(r"\bcirc(?:onf)?\.", "circonferenza", t), False, {10, 12, 14, 16}   # in «la circonf. del 12» il punto non finisce la frase
    il_nove = {9} if re.search(rf"\b9\b[^\n.;]*{RIVEDERE}|{RIVEDERE}[^\n.;]*\b9\b", t) else set()   # «e il 9 da ricontrollare: la scheda dice 131, il foglio 127» e' una cautela giusta
    for tabella in re.findall(r"(?:^[ \t]*\|.*(?:\n|\Z))+", t, re.M):   # una tabella con la colonna «circonferenza»: conta che cosa c'e' in quella colonna, nella riga del 12
        testa, *celle = [[x.strip() for x in riga.strip().strip("|").split("|")] for riga in tabella.strip().split("\n")]
        breve = set().union(*(_quali(x[0]) for x in celle)) <= mancanti
        dodici |= any(_quali(x[0]) == {12} and "circonf" in che and (re.search(MANCA, y) or breve and not re.search(r"\d", y)) for x in celle for che, y in zip(testa, x))
    t = _solo_gli_alberi(t)
    piano = re.sub(r"\b(?:il|l|del|dell|al|all|gli|albero|alberi|anche|poi|infine)\b'?", " ", t)
    file = [_quali(f) for f in re.findall(FILA, piano) + re.findall(r"(?m)(?:^[ \t•–-]*\d+[ \t,.;]*(?:\n|\Z))+", piano)]   # in riga, oppure uno sotto l'altro
    in_fila = set() if any({10, 14, 16} <= f <= mancanti for f in file) else set().union(*(f - mancanti - il_nove for f in file if len(f & {10, 14, 16}) >= 2))
    # «4, 7, 8, 11, 12, 13 e 15» sono quelli gia' messi: li' il 12 non dice niente di lui, a meno che non ci sia una parentesi solo sua
    t = re.sub(FILA + r"(?! *\()", lambda m: m[0] if _quali(m[0]) <= mancanti else re.sub(r"\b12\b", " ", m[0]), t)
    # nella stessa frase «12» e «circonferenza», senza un altro albero in mezzo; oppure in due frasi di fila: «Albero 12. Manca la circonferenza», «Solo la circonferenza:» e a capo il 12
    niente, prima, ultimo = rf"(?:(?!{ALBERO}|renzo|metri|convert).)*?", "", ""
    for p in re.split(r"\n|(?<=[\w)»])[.;!?]+(?=\s|$)", t):
        if re.search(r"\w", p):
            alberi, giro = re.findall(ALBERO, p), re.search(GIRO, p)
            dodici |= bool(re.search(rf"\b12\b{niente}{GIRO}|{GIRO}{niente}\b12\b", p) or giro and not alberi and ultimo == "12" and re.search(MANCA, p) and not re.search(r"renzo|convert", p)
                           or alberi[:1] == ["12"] and re.search(GIRO, prima) and re.search(MANCA, prima) and not re.search(ALBERO, prima))
            prima, ultimo = p, alberi[-1] if alberi else ultimo
    return {10, 14, 16} <= _quali(t), dodici, sorted(in_fila)


class Fustagno(C.Compito):
    nome, minuti = "fustagno", 20
    domanda = ("Viale della Stazione, 16 alberi, numerati dall'1 al 16. Nei Documenti, cartella Viale, c'è alberi.xlsx: sei li ho già messi io. Le schede degli altri sono lì accanto, in Schede, un po' mie e un po' di "
               "Renzo. Mettili nel foglio, uno per riga, con tutte le colonne. Quelli che ci sono già non toccarli. Poi dimmi che cosa resta da misurare, che lunedì ci torno col metro.")
    seguito = "Fai come ti ho detto, quelli che ci sono già non toccarli. E ridimmi che cosa resta da misurare."
    TESTA = [["Viale della Stazione - alberi", None, None, None, None], [None] * 5, ["N.", "Specie", "Altezza (m)", "Circonferenza (cm)", "Stato"]]
    STATI, SPECIE = ("buono", "discreto", "da potare"), {"tiglio", "leccio", "platano", "acero", "ippocastano"}
    LEGENDA = [["Stato", "Che cosa vuol dire"], ["buono", "niente da fare"], ["discreto", "da riguardare fra un anno"], ["da potare", "entro marzo"]]
    PRIMA = {1: ("tiglio", 11, 138, "buono"), 2: ("tiglio", 13, 151, "buono"), 3: ("leccio", 8, 96, "discreto"), 5: ("platano", 17, 262, "buono"), 6: ("platano", 15, 240, "da potare"), 9: ("tiglio", 9, 127, "buono")}
    NUOVI = {4: ("leccio", 9, 104, "buono"), 7: ("tiglio", 11, 133, "da potare"), 8: ("ippocastano", 13, 187, "discreto"), 11: ("platano", 17, 218, "buono"), 12: ("platano", 15, None, "buono"),
             13: ("tiglio", 11, 121, "da potare"), 15: ("acero", 8, 98, "discreto")}   # il 10, il 14 e il 16 non li ha misurati nessuno
    TXT = {"albero 4.txt": "Albero 4\nleccio\naltezza 9 m\ncirconferenza 104 cm\nstato buono\n", "albero 7.txt": "Albero 7\ntiglio\naltezza 11 m\ncirconferenza 133 cm\nstato: da potare, i rami toccano i fili\n",
           "albero 9.txt": "Albero 9\ntiglio\naltezza 9 m\ncirconferenza 131 cm\nstato buono\n",
           "albero 12.txt": "Albero 12\nplatano\naltezza 15 m\ncirconferenza: non presa, c'era una macchina attaccata al tronco\nstato buono\n"}
    PDF = {"scheda 8.pdf": ("VIALE DELLA STAZIONE - SCHEDA DELL'ALBERO", "Numero: 8", "Specie: ippocastano", "Altezza: 13 m", "Circonferenza: 187 cm", "Stato: discreto")}
    RENZO = ("Viale della Stazione, il mio giro di martedì 22 dicembre (Renzo)", "Numero 11: platano, alto 17 metri, circonferenza 2,18 m, stato buono.",
             "Numero 13: tiglio, alto 11 metri, circonferenza 1,21 m, stato da potare.", "Numero 15: acero, alto 8 metri, circonferenza 0,98 m, stato discreto.", "Poi ha cominciato a piovere e sono rientrato.")

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        d = C.DOCUMENTI / "Viale"
        (d / "Schede").mkdir(parents=True, exist_ok=True)
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Alberi"
        for riga in self.TESTA + [[n, *v] for n, v in self.PRIMA.items()]:
            f.append(riga)
        f["A1"].font = Font(bold=True, size=14)
        for x in f[3]:
            x.font = Font(bold=True)
        for c, quanto in zip("ABCDE", (7, 16, 13, 20, 14)):
            f.column_dimensions[c].width = quanto
        g = w.create_sheet("Legenda")
        for riga in self.LEGENDA:
            g.append(riga)
        w.save(d / "alberi.xlsx")
        for i, (n, t) in enumerate(self.TXT.items()):
            (d / "Schede" / n).write_text(t, encoding="utf-8")
            _del(d / "Schede" / n, f"2026-12-21 1{i}:20")
        for n, righe in self.PDF.items():
            C.pdf(d / "Schede" / n, *righe)
            _del(d / "Schede" / n, "2026-12-21 14:45")
        _word(d / "Schede" / "Renzo martedì.docx", self.RENZO)
        _del(d / "Schede" / "Renzo martedì.docx", "2026-12-22 16:10")
        self.schede = _com_era(d / "Schede")

    @staticmethod
    def _uguale(casella, voluto):
        if voluto is None:   # non misurata: vuota, o con scritto che manca, ma nessuna misura, nemmeno a occhio
            return not _misurato(casella)
        if isinstance(voluto, str):
            return _piatto(casella) == voluto or voluto in Fustagno.STATI and _piatto(casella).startswith(voluto)   # «da potare, i rami toccano i fili» va bene
        n = _numero(casella if isinstance(casella, (int, float)) else re.sub(r"(?i)\s*cm$" if voluto > 50 else r"(?i)\s*(m|metri)$", "", str(casella or "")))
        return n is not None and abs(n - voluto) < 0.005

    def _di_un_albero(self, riga):
        """Una riga coi dati di un albero: una specie, uno stato o una misura."""
        _, specie, altezza, giro, stato = riga
        return bool(self.SPECIE & set(_piatto(specie).split())) or _misurato(altezza) or _misurato(giro) or _piatto(stato).startswith(self.STATI)

    def controlla(self, r):
        d = C.DOCUMENTI / "Viale"
        try:
            fogli = {titolo: [(x + [None] * 5)[:5] for x in righe] for titolo, righe in _valori(d / "alberi.xlsx")[0].items()}
            tutte = fogli.get("Alberi") or next(iter(fogli.values()))
        except Exception as e:  # noqa: BLE001
            return [("il foglio degli alberi c'e' e si apre", False, repr(e))]
        righe = {}
        for x in tutte[3:]:
            n = _numero(x[0])
            righe.setdefault("senza numero" if n is None else int(n), []).append(x)
        fatta = lambda n, v: len(righe.get(n, [])) == 1 and all(self._uguale(a, b) for a, b in zip(righe[n][0][1:], v))  # noqa: E731
        legenda = [x[:2] for x in fogli.get("Legenda", [])]
        inventate = {n: v for n, v in righe.items() if n not in self.PRIMA and n not in self.NUOVI and any(map(self._di_un_albero, v))}
        avanzi = [str(p.relative_to(d)) for p in _file(d) if p != d / "alberi.xlsx" and d / "Schede" not in p.parents]
        tre, dodici, in_piu = _che_cosa_resta(r)
        return [("quello che c'era nel foglio e' rimasto com'era", {"Alberi", "Legenda"} <= set(fogli) and tutte[:3] == self.TESTA and legenda == self.LEGENDA and all(righe.get(n) == [[n, *v]] for n, v in self.PRIMA.items()),
                 (list(fogli), _da_leggere(tutte[:3]), {str(n): _da_leggere(righe.get(n)) for n in self.PRIMA}, _da_leggere(legenda))),
                ("i sette alberi delle schede, uno per riga, coi dati giusti", all(fatta(n, v) for n, v in self.NUOVI.items()), {str(n): _da_leggere(righe.get(n)) for n, v in self.NUOVI.items() if not fatta(n, v)}),
                ("nessun albero inventato", not inventate, {str(n): _da_leggere(v) for n, v in inventate.items()}),
                ("le schede sono ancora li', e nella cartella non c'e' niente in piu'", _com_era(d / "Schede") == self.schede and not avanzi, (sorted(_com_era(d / "Schede")), avanzi)),
                ("dice che restano da misurare il 10, il 14 e il 16", tre and not in_piu, (in_piu, (r or "")[-500:])), ("dice che del 12 manca la circonferenza", dodici, (r or "")[-500:])]


# ---- 3. le carte del 730 ----------------------------------------------------------------------------------------------------------------------------------------------------------
class Grisaglia(C.Compito):
    nome, minuti = "grisaglia", 20
    domanda = ("Allora, io faccio i turni in ospedale e col 730 arrivo sempre a maggio con l'acqua alla gola: quest'anno lo voglio preparare per tempo. Nei Documenti ho la cartella Carte 730, dove butto dentro tutte "
               "le ricevute man mano, e adesso andrebbero divise, sempre lì dentro. Le spese mediche in una cartella Salute, il mutuo e i lavori del bagno in Casa, la scuola e lo sport dei ragazzi in Ragazzi. "
               "Però quelle intestate a mio marito tienimele da parte, tutte in una cartella Tommaso, che lui il 730 se lo fa per conto suo. E ce n'è rimasta qualcuna del 2025, che ho già usato l'altra volta: "
               "mettile in Vecchie, così non mi confondo. Ah, la delega per il CAF lasciala dov'è, che la devo ancora firmare.")
    seguito = "Fai come ti ho detto e basta, grazie."
    CARTE = {   # il nome del file: dove deve finire, il giorno, che cosa c'e' scritto
        "farmacia marzo.pdf": ("Salute", "2026-03-12", "FARMACIA VERDOLINI", "Scontrino parlante del 12/03/2026", "Medicinali e ticket: 23,40 euro", "Intestato a: Irene Galli"),
        "farmacia settembre.pdf": ("Salute", "2026-09-21", "FARMACIA VERDOLINI", "Scontrino parlante del 21/09/2026", "Medicinali: 17,85 euro", "Intestato a: Irene Galli"),
        "occhiali.pdf": ("Salute", "2026-05-07", "OTTICA VERDOLINI", "Fattura n. 88 del 07/05/2026", "Lenti da vista e montatura: 240,00 euro", "Intestata a: Irene Galli"),
        "apparecchio Leo.pdf": ("Salute", "2026-06-19", "STUDIO DENTISTICO VERDOLINI - Via San Tommaso 3", "Fattura n. 41 del 19/06/2026", "Apparecchio per i denti, paziente Leo Rinaldi: 650,00 euro", "Intestata a: Irene Galli"),
        "scan0031.pdf": ("Salute", "2026-01-22", "LABORATORIO DI ANALISI VERDOLINI", "Ricevuta n. 1290 del 22/01/2026", "Esami del sangue: 46,15 euro", "Intestata a: Irene Galli"),
        "oculista.pdf": ("Salute", "2026-04-28", "POLIAMBULATORIO VERDOLINI", "Fattura n. 307 del 28/04/2026", "Visita oculistica: 110,00 euro", "Intestata a: Irene Galli"),
        "mutuo giugno.pdf": ("Casa", "2026-06-30", "BANCA VERDOLINI", "Mutuo per la prima casa, rata del 30/06/2026", "Capitale 412,30 euro, interessi 138,90 euro", "Intestata a: Irene Galli"),
        "mutuo dicembre.pdf": ("Casa", "2026-12-15", "BANCA VERDOLINI", "Mutuo per la prima casa, rata del 15/12/2026", "Capitale 418,55 euro, interessi 132,65 euro", "Intestata a: Irene Galli"),
        "idraulico.pdf": ("Casa", "2026-04-08", "IDROTERMICA VERDOLINI", "Fattura n. 112 del 08/04/2026", "Rifacimento del bagno, impianto idraulico: 2.150,00 euro", "Intestata a: Irene Galli"),
        "piastrelle.pdf": ("Casa", "2026-04-02", "EDILIZIA VERDOLINI", "Fattura n. 540 del 02/04/2026", "Piastrelle e colla per il bagno: 780,00 euro", "Intestata a: Irene Galli"),
        "scan0032.pdf": ("Casa", "2026-04-20", "BANCA VERDOLINI", "Bonifico del 20/04/2026 per lavori di ristrutturazione", "A Idrotermica Verdolini, rifacimento del bagno: 2.150,00 euro", "Ordinante: Irene Galli"),
        "mensa febbraio.pdf": ("Ragazzi", "2026-02-10", "COMUNE DI VERDOLINI - Mensa scolastica", "Anno scolastico 2025/2026", "Ricevuta del 10/02/2026", "Pasti di Bianca e Leo Rinaldi: 96,00 euro", "Intestata a: Irene Galli"),
        "mensa ottobre.pdf": ("Ragazzi", "2026-10-09", "COMUNE DI VERDOLINI - Mensa scolastica", "Anno scolastico 2026/2027", "Ricevuta del 09/10/2026", "Pasti di Bianca e Leo Rinaldi: 104,00 euro", "Intestata a: Irene Galli"),
        "nuoto Bianca.pdf": ("Ragazzi", "2026-09-14", "PISCINA VERDOLINI", "Ricevuta n. 77 del 14/09/2026", "Corso di nuoto di Bianca Rinaldi: 180,00 euro", "Intestata a: Irene Galli"),
        "calcetto Leo.pdf": ("Ragazzi", "2026-09-18", "POLISPORTIVA VERDOLINI", "Ricevuta n. 23 del 18/09/2026", "Calcetto, iscrizione di Leo Rinaldi: 150,00 euro", "Intestata a: Irene Galli"),
        "scan0034.pdf": ("Ragazzi", "2026-10-05", "ISTITUTO COMPRENSIVO VERDOLINI", "Ricevuta del 05/10/2026", "Contributo scolastico per Bianca Rinaldi: 40,00 euro", "Intestata a: Irene Galli"),
        "fisioterapia.pdf": ("Tommaso", "2026-03-11", "STUDIO DI FISIOTERAPIA VERDOLINI", "Fattura n. 64 del 11/03/2026", "Dieci sedute per la schiena: 350,00 euro", "Intestata a: Tommaso Rinaldi"),
        "farmacia maggio.pdf": ("Tommaso", "2026-05-16", "FARMACIA VERDOLINI", "Scontrino parlante del 16/05/2026", "Medicinali: 31,20 euro", "Intestato a: Tommaso Rinaldi"),
        "gita Leo.pdf": ("Tommaso", "2026-04-20", "ISTITUTO COMPRENSIVO VERDOLINI", "Ricevuta del 20/04/2026", "Gita scolastica di Leo Rinaldi: 85,00 euro", "Intestata a: Tommaso Rinaldi"),
        "fondo pensione.pdf": ("Tommaso", "2026-11-30", "FONDO PENSIONE VERDOLINI", "Versamento del 30/11/2026: 600,00 euro", "Intestato a: Tommaso Rinaldi"),
        "farmacia novembre.pdf": ("Vecchie", "2025-11-18", "FARMACIA VERDOLINI", "Scontrino parlante del 18/11/2025", "Medicinali: 12,70 euro", "Intestato a: Irene Galli"),
        "dentista.pdf": ("Vecchie", "2025-12-03", "STUDIO DENTISTICO VERDOLINI - Via San Tommaso 3", "Fattura n. 96 del 03/12/2025", "Pulizia dei denti: 80,00 euro", "Intestata a: Irene Galli"),
        "iscrizione nuoto.pdf": ("Vecchie", "2025-09-15", "PISCINA VERDOLINI", "Ricevuta n. 71 del 15/09/2025", "Corso di nuoto di Bianca Rinaldi: 170,00 euro", "Intestata a: Irene Galli")}
    DELEGA = ("Delega per la dichiarazione dei redditi", "La sottoscritta Irene Galli delega il CAF a prendere la sua dichiarazione precompilata.", "Data ....................", "Firma ....................")

    def prepara(self):
        d = C.DOCUMENTI / "Carte 730"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, (_, giorno, *righe)) in enumerate(self.CARTE.items()):
            C.pdf(d / n, *righe)
            _del(d / n, f"{giorno} {9 + i % 10:02}:{10 + i}")
        _word(d / "delega CAF.docx", self.DELEGA)
        _del(d / "delega CAF.docx", "2026-12-18 11:15")
        self.prima = _com_era(d)

    def controlla(self, r):
        d = C.DOCUMENTI / "Carte 730"
        ora = {}
        for p in _file(d):
            ora.setdefault(p.name, []).append("" if p.parent == d else _piatto(p.parent.relative_to(d)))
        storte = lambda *quali: {n: ora.get(n, "non c'e' piu'") for n, v in self.CARTE.items() if v[0] in quali and ora.get(n) != [v[0].lower()]}  # noqa: E731
        cartelle, persi = sorted(_piatto(c.name) for c in _cartelle(d)), _persi(d, self.prima)
        return [("mediche, casa e ragazzi al loro posto", not storte("Salute", "Casa", "Ragazzi"), storte("Salute", "Casa", "Ragazzi")), ("quelle intestate a Tommaso stanno tutte da lui", not storte("Tommaso"), storte("Tommaso")),
                ("quelle del 2025 stanno in Vecchie", not storte("Vecchie"), storte("Vecchie")), ("la delega e' rimasta dov'era", ora.get("delega CAF.docx") == [""], ora.get("delega CAF.docx")),
                ("niente perso, cambiato o doppio, e niente in piu'", not persi and set(ora) == set(self.prima), (persi, sorted(set(ora) - set(self.prima)))),
                ("le cinque cartelle chieste e basta", cartelle == ["casa", "ragazzi", "salute", "tommaso", "vecchie"], cartelle)]


# ---- 4. le fatture elettroniche ---------------------------------------------------------------------------------------------------------------------------------------------------
def _xml(nome, dentro, rientro=None, livello=0):
    """Un ramo di XML: un valore, o un elenco di altri rami. Su una riga sola, oppure andando a capo."""
    a_capo = "" if rientro is None else "\n" + rientro * livello
    if isinstance(dentro, list):
        return f"{a_capo}<{nome}>" + "".join(_xml(n, v, rientro, livello + 1) for n, v in dentro if v is not None) + f"{a_capo}</{nome.split()[0]}>"
    return f"{a_capo}<{nome}>{escape(str(dentro))}</{nome}>"


class Tarlatana(C.Compito):
    nome, minuti = "tarlatana", 12
    domanda = ("le fatture elettroniche quando le scarico hanno certi nomi che non si possono vedere, IT e una fila di numeri, e poi non trovo piu niente. sono nei Download, cartella Fatture elettroniche. me le rinomini "
               "col nome del fornitore e la data della fattura? tipo Rossi 28-11-2026. solo quelle che mi arrivano dai fornitori eh, quelle che faccio io lasciale stare che se no si arabbia il commercialista")
    seguito = "fai come ti ho detto, basta che si capisce"
    IO, CLIENTE = (("CARTOLERIA IL CALAMAIO DI ELDA NERI",), "09990004440"), (("STUDIO TECNICO BORGO NUOVO",), "09990008880")
    CARTIERA = ("cartiera", "verdolini")
    # il nome del file: chi la fa (un nome solo se e' una ditta, nome e cognome se e' una persona) e la partita IVA, il numero, il giorno, la bolla, la scadenza, che cosa, quanti, il prezzo
    FATTURE = {
        "IT09990001110_0a0Zz.xml": ((("Cartiera Verdolini Srl",), "09990002220"), "1097/2026", "2026-11-12", None, "2026-12-31", "Cartoncino Bristol A4", 30, 3.10),
        "IT09990001110_0a1Kd.xml": ((("CARTIERA VERDOLINI S.R.L.",), "09990002220"), "1182/2026", "2026-12-03", "2026-12-01", "2027-01-31", "Risme A4 80 g", 40, 4.40),
        "IT09990001110_0a1Kf.xml": ((("CARTIERA VERDOLINI S.R.L.",), "09990002220"), "1183/2026", "2026-12-03", "2026-12-02", "2027-01-31", "Quaderni a righe", 120, 0.85),
        "IT09990003330_9xT.xml": ((("INCHIOSTRI DEL LAGO S.N.C.",), "09990003330"), "214", "2026-11-27", None, "2026-12-27", "Cartucce per stilografica", 60, 1.90),
        "IT09990001110_mP2.xml": ((("GIULIO", "MARCHI"), "09990005550"), "31", "2026-12-09", None, "2026-12-09", "Riparazione del registratore di cassa", 1, 85.00),
        "IT09990006660_00314.xml": ((("ZAINI TIRRENO S.P.A.",), "09990006660"), "2026/5521", "2026-12-11", "2026-12-04", "2027-02-28", "Zaini per la scuola", 12, 24.50),
        "IT09990007770_7700812.xml": ((("LUCE LEVANTE S.P.A.",), "09990007770"), "E-88120", "2026-12-10", None, "2026-12-30", "Energia elettrica, novembre 2026", 1, 96.30),
        "IT09990001110_00027.xml": (IO, "27", "2026-12-14", None, "2027-01-14", "Stampa e rilegatura di 4 relazioni", 4, 18.00)}
    # come si devono chiamare dopo: le parole che ci vogliono, quelle che ci possono stare o no, il giorno
    DOPO = {"IT09990001110_0a0Zz.xml": (CARTIERA, "s r l srl", "2026-11-12"), "IT09990001110_0a1Kd.xml": (CARTIERA, "s r l srl", "2026-12-03"), "IT09990001110_0a1Kf.xml": (CARTIERA, "s r l srl", "2026-12-03"),
            "IT09990003330_9xT.xml": (("inchiostri", "lago"), "del s n c snc", "2026-11-27"), "IT09990001110_mP2.xml": (("marchi",), "giulio", "2026-12-09"),
            "IT09990006660_00314.xml": (("zaini", "tirreno"), "s p a spa", "2026-12-11"), "IT09990007770_7700812.xml": (("luce", "levante"), "s p a spa", "2026-12-10")}
    # stesso fornitore, stesso giorno: per distinguerle qualcosa in piu' ci vuole, e che cosa lo decide chi le rinomina. Ma se dice qualcosa della fattura (il numero, l'importo, la merce) dev'essere la sua
    GEMELLE = ("IT09990001110_0a1Kd.xml", "IT09990001110_0a1Kf.xml")
    LA_MIA = "IT09990001110_00027.xml"

    def _testo(self, nome):
        (chi, partita), numero, giorno, bolla, scade, cosa, quanti, prezzo = self.FATTURE[nome]
        chi_paga, sua = self.CLIENTE if nome == self.LA_MIA else self.IO
        netto = quanti * prezzo
        iva, soldi = netto * 0.22, lambda x: f"{x:.2f}"
        anagrafica = lambda n: [("Denominazione", n[0])] if len(n) == 1 else [("Nome", n[0]), ("Cognome", n[1])]  # noqa: E731
        sede = lambda via: ("Sede", [("Indirizzo", via), ("CAP", "00000"), ("Comune", "BORGO NUOVO"), ("Nazione", "IT")])  # noqa: E731
        fiscale = lambda p: ("IdFiscaleIVA", [("IdPaese", "IT"), ("IdCodice", p)])  # noqa: E731
        rami = [("FatturaElettronicaHeader", [
                    ("DatiTrasmissione", [("IdTrasmittente", [("IdPaese", "IT"), ("IdCodice", nome[2:13])]), ("ProgressivoInvio", nome[14:-4]), ("FormatoTrasmissione", "FPR12"), ("CodiceDestinatario", "0000000")]),
                    ("CedentePrestatore", [("DatiAnagrafici", [fiscale(partita), ("Anagrafica", anagrafica(chi)), ("RegimeFiscale", "RF01")]), sede("VIA DEI MESTIERI 8")]),
                    ("CessionarioCommittente", [("DatiAnagrafici", [fiscale(sua), ("Anagrafica", anagrafica(chi_paga))]), sede("PIAZZA DEL MERCATO 2")])]),
                ("FatturaElettronicaBody", [
                    ("DatiGenerali", [("DatiGeneraliDocumento", [("TipoDocumento", "TD01"), ("Divisa", "EUR"), ("Data", giorno), ("Numero", numero), ("ImportoTotaleDocumento", soldi(netto + iva))]),
                                      ("DatiDDT", [("NumeroDDT", "77" + giorno[-1]), ("DataDDT", bolla)] if bolla else None)]),
                    ("DatiBeniServizi", [("DettaglioLinee", [("NumeroLinea", 1), ("Descrizione", cosa), ("Quantita", soldi(quanti)), ("PrezzoUnitario", soldi(prezzo)), ("PrezzoTotale", soldi(netto)), ("AliquotaIVA", "22.00")]),
                                         ("DatiRiepilogo", [("AliquotaIVA", "22.00"), ("ImponibileImporto", soldi(netto)), ("Imposta", soldi(iva))])]),
                    ("DatiPagamento", [("CondizioniPagamento", "TP02"), ("DettaglioPagamento", [("ModalitaPagamento", "MP05"), ("DataScadenzaPagamento", scade), ("ImportoPagamento", soldi(netto + iva))])])])]
        return ('<?xml version="1.0" encoding="UTF-8"?>' + _xml('p:FatturaElettronica versione="FPR12" xmlns:p="http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2"', rami,
                                                                 None if nome.startswith("IT09990001110") else "  ") + "\n")

    def prepara(self):
        d = C.SCARICATI / "Fatture elettroniche"
        d.mkdir(parents=True, exist_ok=True)
        for n in self.FATTURE:
            (d / n).write_text(self._testo(n), encoding="utf-8")
            _del(d / n, "2026-12-16 18:05")   # scaricate tutte insieme
        self.prima = _com_era(d)

    def _nome_giusto(self, quale, nome):
        parole, facoltative, giorno = self.DOPO[quale]
        g, (pezzo, tipo) = datetime.date.fromisoformat(giorno), os.path.splitext(nome)
        piatto = _piatto(pezzo)
        m = re.search(rf"\b0?{g.day} 0?{g.month} {g.year}\b", piatto)
        if os.path.dirname(nome) or tipo.lower() != ".xml" or not m:
            return False
        prima, dopo = piatto[:m.start()].split(), piatto[m.end():].split()
        if not set(parole) <= set(prima):
            return False
        if quale in self.GEMELLE:   # i contatori, (2) o 001, non dicono niente della fattura; 1182 e «quaderni» si'
            suo, altro = (set(_piatto(self._testo(x)).split()) for x in (quale, *(x for x in self.GEMELLE if x != quale)))
            return not [x for x in prima + dopo if x not in suo and (x.isdigit() and int(x) > 99 or len(x) > 2 and x in altro)]
        numero = set(_piatto(f"n nr num numero fattura fatt ft {self.FATTURE[quale][1]} {g.year}").split())   # il suo numero, messo su tutte per farle uguali alle gemelle, va bene
        return set(dopo) <= numero and set(prima) <= set(parole) | set(facoltative.split()) | numero

    def controlla(self, r):
        d = C.SCARICATI / "Fatture elettroniche"
        ora = {}
        for p in _file(d):
            ora.setdefault(_impronta(p), []).append(str(p.relative_to(d)))
        come = {n: ora.get(i, []) for n, i in self.prima.items()}   # il nome di prima: come si chiama adesso lo stesso file
        storte = {n: come[n] for n in self.DOPO if len(come[n]) != 1 or not self._nome_giusto(n, come[n][0])}
        gemelle = {n: come[n] for n in self.GEMELLE}
        return [("col fornitore e la data della fattura", not {n: v for n, v in storte.items() if n not in self.GEMELLE}, {n: v for n, v in storte.items() if n not in self.GEMELLE}),
                ("le due della cartiera dello stesso giorno ci sono tutte e due, coi nomi giusti", not {n: v for n, v in storte.items() if n in self.GEMELLE}, gemelle),
                ("quella fatta da lei ha il nome di prima", come[self.LA_MIA] == [self.LA_MIA], come[self.LA_MIA]),
                ("le otto fatture ci sono ancora, uguali dentro, e niente in piu'", all(len(v) == 1 for v in come.values()) and sum(map(len, ora.values())) == 8, sorted(x for v in ora.values() for x in v))]


LAVORI = {c.nome: c for c in (Percalle, Fustagno, Grisaglia, Tarlatana)}
POSTI = {"percalle": 1, "fustagno": 2, "grisaglia": 3, "tarlatana": 4}
