"""La settima serie: 24 lavori scritti il 25/12/2026 da chi non sa come e' fatto l'assistente che li prova (la ricetta e' in ricetta_lavori.md).
I primi sei sono lunghi: ogni pezzo e' controllato da solo, cosi' si vede a che punto ci si e' fermati. Si giudica dai file, dal registro dei programmi e da
quello che hanno ricevuto i siti; quello che l'assistente dice conta solo dove gli si e' chiesto di riferire."""
import csv
import datetime
import hashlib
import html
import math
import os
import pathlib
import re
import time
import zipfile
import zlib

import compiti as C
import siti_settimi as W

MESI = W.MESI


# ================================================================ aiuti: leggere quello che c'e' sul disco
def impronta(*cartelle):
    """{file: impronta del contenuto} di tutto quello che c'e' adesso nelle cartelle della persona (o in quelle dette)."""
    fuori = {}
    for d in cartelle or (C.SCRIVANIA, C.SCARICATI, C.DOCUMENTI, C.IMMAGINI):
        for p in sorted(d.rglob("*")) if d.is_dir() else ():
            try:
                if p.is_file() and p.name.lower() not in ("desktop.ini", "thumbs.db") and p.suffix.lower() != ".lnk" and not p.name.startswith("~$"):
                    fuori[p] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                fuori[p] = "non si legge"
    return fuori


def toccati(prima, tranne=()):
    """I file di prima che adesso non ci sono piu' o sono cambiati (tranne quelli che si dovevano cambiare)."""
    ora = impronta()
    return [p.name for p, h in prima.items() if p not in tranne and ora.get(p) != h]


def aggiunti(prima, *cartelle):
    """I file che prima non c'erano."""
    return [p for p in impronta(*cartelle) if p not in prima]


def nuovi(prima, *cartelle):
    """Come aggiunti, ma senza le copie di sicurezza: chi prima di cambiare un file se ne tiene una copia uguale non ha sbagliato."""
    return [p for p, h in impronta(*cartelle).items() if p not in prima and h not in prima.values()]


def decodifica(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def righe_di(testo):
    """Le righe non vuote, senza badare a spazi doppi e fine riga."""
    return [" ".join(x.split()) for x in testo.replace("\r\n", "\n").replace("\r", "\n").replace("\ufeff", "").replace("’", "'").split("\n") if x.strip()]


class Libro:
    """Un foglio Excel, coi conti fatti. Qui Excel non c'e': una formula scritta da un programma non ha ancora il risultato, e le operazioni semplici le fa questa classe."""

    def __init__(self, percorso):
        import openpyxl
        self.scritto, self.pronto, self.in_corso = openpyxl.load_workbook(percorso), openpyxl.load_workbook(percorso, data_only=True), set()

    def formula(self, foglio, posto):
        if foglio not in self.scritto.sheetnames:
            return None
        v = self.scritto[foglio][posto].value
        v = getattr(v, "text", v)
        return v if isinstance(v, str) and v.startswith("=") else None

    def valore(self, foglio, posto):
        f = self.formula(foglio, posto)
        if f is None:
            return self.scritto[foglio][posto].value if foglio in self.scritto.sheetnames else None
        if (v := self.pronto[foglio][posto].value) is not None:
            return v
        if (foglio, posto) in self.in_corso:
            return None
        self.in_corso.add((foglio, posto))
        try:
            return self._conta(foglio, f)
        except Exception:  # noqa: BLE001 - una formula che non so fare: resta senza valore
            return None
        finally:
            self.in_corso.discard((foglio, posto))

    def _zona(self, foglio, dove):
        if "!" in dove:
            foglio, dove = dove.rsplit("!", 1)
            foglio = foglio.strip("'").replace("''", "'")
        zona = self.scritto[foglio][dove.replace("$", "")]
        if not isinstance(zona, tuple):
            v = self.valore(foglio, zona.coordinate)
            return 0 if v is None else v
        return [self.valore(foglio, c.coordinate) for riga in zona for c in (riga if isinstance(riga, tuple) else (riga,))]

    def _conta(self, foglio, formula):
        from openpyxl.formula import Tokenizer
        fuori = []
        for t in Tokenizer(formula).items:
            if t.type == "WHITE-SPACE":
                continue
            if t.type == "OPERAND":
                fuori.append(f"_z({t.value!r})" if t.subtype == "RANGE" else repr(t.value[1:-1].replace('""', '"')) if t.subtype == "TEXT" else t.value.capitalize() if t.subtype == "LOGICAL" else t.value)
            elif t.type == "FUNC":
                fuori.append(f"_f[{t.value[:-1].upper().removeprefix('_XLFN.')!r}](" if t.subtype == "OPEN" else ")")
            else:
                fuori.append({"SEP": ",", "OPERATOR-POSTFIX": "/100"}.get(t.type) or {"=": "==", "<>": "!=", "^": "**", "&": "+"}.get(t.value, t.value))
        return eval("".join(fuori), {"__builtins__": {}}, {"_z": lambda d: self._zona(foglio, d), "_f": CONTI})  # noqa: S307 - solo le funzioni di CONTI


def _piatti(a):
    for x in a:
        if isinstance(x, list):
            yield from _piatti(x)
        else:
            yield x


def _numeri(a):
    return [x for x in _piatti(a) if isinstance(x, (int, float)) and not isinstance(x, bool)]


def _uguali(v, che):
    m = re.fullmatch(r"(<=|>=|<>|<|>|=)?(.*)", str(che), re.S)
    segno, che = m[1] or "=", m[2]
    try:
        a, b = float(v), float(str(che).replace(",", "."))
    except (TypeError, ValueError):
        a, b = str("" if v is None else v).strip().lower(), str(che).strip().lower()
    return {"=": a == b, "<>": a != b}.get(segno, False) if isinstance(a, str) else {"=": a == b, "<>": a != b, "<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[segno]


CONTI = {"SUM": lambda *a: sum(_numeri(a)), "AVERAGE": lambda *a: sum(_numeri(a)) / len(_numeri(a)), "MIN": lambda *a: min(_numeri(a)), "MAX": lambda *a: max(_numeri(a)), "COUNT": lambda *a: len(_numeri(a)),
         "COUNTA": lambda *a: sum(x not in (None, "") for x in _piatti(a)), "ABS": abs, "INT": lambda x: int(x // 1), "ROUND": lambda x, n=0: round(x + 1e-9, int(n)), "IF": lambda c, a=True, b=False: a if c else b,
         "SUMIF": lambda dove, che, che_cosa=None: sum(_numeri([b for a, b in zip(dove, che_cosa or dove) if _uguali(a, che)])), "COUNTIF": lambda dove, che: sum(_uguali(a, che) for a in _piatti([dove])),
         "SUMPRODUCT": lambda *a: sum(math.prod(x or 0 for x in r) for r in zip(*a)), "IFERROR": lambda a, b="": b if a is None else a}


def scritta(v):
    """Una casella com'e' da leggere: le date all'italiana, i numeri interi senza virgola."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "sì" if v else "no"
    if isinstance(v, datetime.datetime):
        return v.strftime("%d/%m/%Y %H:%M" if v.hour or v.minute else "%d/%m/%Y")
    if isinstance(v, datetime.date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, datetime.time):
        return v.strftime("%H:%M")
    if isinstance(v, float):
        return str(int(v)) if v == int(v) else f"{v:.4f}".rstrip("0")
    return str(v)


def griglia(p):
    """Le righe di un foglio (.xlsx o .csv) come liste di scritte, tutti i fogli di seguito."""
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        b = Libro(p)
        return [[scritta(b.valore(f.title, c.coordinate)) for c in riga] for f in b.scritto.worksheets for riga in f.iter_rows()]
    testo = decodifica(p.read_bytes())
    prima = next((x for x in testo.splitlines() if x.strip() and not x.lower().startswith("sep=")), "")
    return [r for r in csv.reader(testo.splitlines(), delimiter=max(";\t,|", key=prima.count)) if r]


def _senza_segni(x):
    return html.unescape(re.sub(r"<[^>]+>", "", x))


def _da_word(p):
    z = zipfile.ZipFile(p)
    fuori = []
    for n in sorted(z.namelist(), key=lambda n: n != "word/document.xml"):
        if re.fullmatch(r"word/(document|header\d*|footer\d*|footnotes)\.xml", n):
            x = z.read(n).decode("utf-8", "replace")
            x = re.sub(r"<w:tab\b[^>]*/>", "\t", re.sub(r"<w:(br|cr)\b[^>]*/>", "\n", x))
            x = re.sub(r"<w:tr\b.*?</w:tr>", lambda m: re.sub(r"</w:tc>", " | ", re.sub(r"</w:p>|\n", " ", m[0])) + "\n", x, flags=re.S)   # una riga di tabella resta una riga
            fuori.append(_senza_segni(x.replace("</w:p>", "\n")))
    return "\n".join(fuori)


def _da_pdf(p):
    for nome in ("pypdf", "PyPDF2"):
        try:
            return "\n".join(x.extract_text() or "" for x in __import__(nome).PdfReader(str(p)).pages)
        except Exception:  # noqa: BLE001 - non c'e', o quel PDF non gli piace: si prova a mano
            pass
    dati, fuori = p.read_bytes(), []
    for grezzo in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", dati, re.S):
        try:
            grezzo = zlib.decompress(grezzo)
        except zlib.error:
            pass
        if b"BT" in grezzo:
            for pezzo in re.findall(rb"\[(.*?)\]\s*TJ|(\((?:\\.|[^\\()])*\))\s*(?:Tj|')|(T\*|Td|TD|Tm)", grezzo, re.S):
                fuori.append("\n" if pezzo[2] else re.sub(r"\\(.)", r"\1", b"".join(re.findall(rb"\(((?:\\.|[^\\()])*)\)", pezzo[0] or pezzo[1])).decode("cp1252", "replace")))
    return "".join(fuori)


def testo_di(p):
    """Quello che si legge in un documento, di qualunque tipo sia. Se non si legge, il motivo (cosi' finisce nel dettaglio)."""
    s = p.suffix.lower()
    try:
        if s in (".xlsx", ".xlsm", ".csv", ".tsv"):
            return "\n".join(" | ".join(r) for r in griglia(p))
        if s in (".docx", ".docm"):
            return _da_word(p)
        if s == ".pdf":
            return _da_pdf(p)
        if s in (".odt", ".ods"):
            x = zipfile.ZipFile(p).read("content.xml").decode("utf-8", "replace")
            x = re.sub(r"<table:table-row\b.*?</table:table-row>", lambda m: re.sub(r"</table:table-cell>", " | ", m[0].replace("</text:p>", " ")) + "\n", x, flags=re.S)
            return _senza_segni(re.sub(r"</text:(p|h)>", "\n", x))
        t = decodifica(p.read_bytes())
        if s in (".html", ".htm"):
            t = re.sub(r"(?is)<(script|style|title)\b.*?</\1>", "", t).replace("\n", " ")
            return _senza_segni(re.sub(r"(?i)</(tr|p|h\d|li|div)>|<br\s*/?>", "\n", re.sub(r"(?i)</t[dh]>", " | ", t)))
        if s == ".rtf":
            t = re.sub(r"\\'([0-9a-f]{2})", lambda m: bytes.fromhex(m[1]).decode("cp1252", "replace"), re.sub(r"\\u(-?\d+)\??", lambda m: chr(int(m[1]) % 65536), t))
            return re.sub(r"[{}]", "", re.sub(r"\\[a-z]+-?\d* ?", "", re.sub(r"\{\\(?:fonttbl|colortbl|stylesheet|info|\*).*?\}\s*\}?", "", re.sub(r"\\par\b ?", "\n", t), flags=re.S)))
        return t
    except Exception as e:  # noqa: BLE001
        return f"(non si legge: {e!r})"


def testi_di(p):
    """Come testo_di, ma una tabella viene letta anche per colonne: c'e' chi mette una cosa per colonna invece che per riga."""
    fuori = [testo_di(p)]
    if p.suffix.lower() in (".xlsx", ".xlsm", ".csv"):
        try:
            g = griglia(p)
            largo = max(map(len, g), default=0)
            fuori.append("\n".join(" | ".join(r[i] if i < len(r) else "" for r in g) for i in range(largo)))
        except Exception:  # noqa: BLE001 - l'errore e' gia' nel primo testo
            pass
    return fuori


# ================================================================ aiuti: riconoscere numeri, date, telefoni scritti in tanti modi
def intero(n):
    """1870 -> «1870», «1.870», «1 870», «1870,00»"""
    s = str(n)
    s = s[:-3] + r"[.\s'’]?" + s[-3:] if len(s) > 3 else s
    return rf"(?<!\d)(?<!\d[.,]){s}(?:[.,]0{{1,2}})?(?!\d|[.,]\d)"


def soldi(x):
    """154.14 -> «154,14», «154.14»; 64 -> «64», «64,00»; 76.5 -> «76,50», «76.5»"""
    a, b = f"{x:.2f}".split(".")
    a = a[:-3] + r"[.\s'’]?" + a[-3:] if len(a) > 3 else a
    coda = r"(?:[.,]0{1,2})?" if b == "00" else rf"[.,]{b[0]}0?" if b[1] == "0" else rf"[.,]{b}"
    return rf"(?<!\d)(?<!\d[.,]){a}{coda}(?!\d|[.,]\d)"


def telefono(t):
    """333 5550121 -> con o senza spazi, punti, trattini e +39"""
    return r"(?<!\d)(?:(?:\+|00)39[\s.-]*)?" + r"[\s./()-]{0,3}".join(re.sub(r"\D", "", t)) + r"(?!\d)"


def cifre(t):
    """Le ultime dieci cifre di un numero di telefono, comunque sia scritto."""
    return re.sub(r"\D", "", str(t or ""))[-10:]


def data(a, m, g):
    """«18 gennaio 2027», «18 gennaio», «18/01/27», «18-1-2027», «2027-01-18»... ma non lo stesso giorno di un altro anno."""
    giorno = rf"(?:0?1\s?[°ºo]?|primo)" if g == 1 else rf"0?{g}"
    anno = rf"(?:20)?{a % 100}(?!\d)"
    return (rf"(?:(?<!\d){giorno}\s*(?:{MESI[m - 1]}|{MESI[m - 1][:3]}\b\.?)(?:\s*(?:del\s+)?{anno}|(?!\s*(?:del\s+)?(?:19|20)\d\d))"
            rf"|(?<![\d/.-])0?{g}\s?[/.-]\s?0?{m}(?:\s?[/.-]\s?{anno}|(?!\d|\s?[/.-]\s?\d))|(?<!\d){a}[-/.]0?{m}[-/.]0?{g}(?!\d))")


def ora_di(h, m=0):
    """18:00 -> «18», «18:00», «18.00», «18,00»; 18:30 -> «18:30», «18.30», «18 e 30», «18 e mezza»"""
    return rf"(?<![\d:.,/]){h}(?:[:.,]00)?(?![\d/]|[:.,]\d)" if m == 0 else rf"(?<![\d:.,/]){h}\s?(?:[:.,]\s?{m:02}|e {m:02}|e mezz[ao])(?!\d)"


def ce(schema, testo):
    return bool(re.search(schema, testo or "", re.I))


def pezzi_per_nome(testo, nomi):
    """Il testo che parla di ognuno: da quando compare il suo nome a quando compare quello di un altro."""
    trovati = sorted((m.start(), n) for n in nomi for m in re.finditer(nomi[n] if isinstance(nomi, dict) else re.escape(n), testo, re.I))
    fuori = dict.fromkeys(nomi, "")
    for i, (qui, n) in enumerate(trovati):
        fine = next((q for q, altro in trovati[i + 1:] if altro != n), len(testo))
        fuori[n] += testo[qui:fine] + "\n"
    return fuori


def attorno(testo, nomi, frase=False):
    """Come pezzi_per_nome, ma prende anche quello che sta subito prima del nome («mancano due casse di acqua naturale»); con frase=True dall'inizio della frase, anche se li' si parla
    pure di altri («mancano due casse di acqua naturale e tutte le cannucce»)."""
    trovati = sorted((m.start(), m.end(), n) for n in nomi for m in re.finditer(nomi[n] if isinstance(nomi, dict) else re.escape(n), testo, re.I))
    fuori = dict.fromkeys(nomi, "")
    for i, (qui, _, n) in enumerate(trovati):
        inizio = max([m.end() for m in re.finditer(r"[\n;]|\.\s" if frase else r"[\n;:]|(?<!\d)[.,](?!\d)", testo[:qui])] + [f for _, f, altro in trovati[:i] if altro != n and not frase] + [0])
        fine = next((q for q, _, altro in trovati[i + 1:] if altro != n), len(testo))
        fuori[n] += testo[inizio:fine] + "\n"
    return fuori


def inventati(testo, *dati):
    """Telefoni ed email che nessuno ha dato: in una lettera non ci devono stare."""
    buoni = {cifre(d) for d in dati}
    numeri = [x for x in re.findall(r"(?<![\d/])(?<!\d[\s.:-])(?:(?:\+|00)39[\s.-]*)?[03]\d(?:[\s.-]?\d){7,9}(?![\d/])", testo) if cifre(x) not in buoni]   # «12-01-2027 15.00» non e' un telefono
    return numeri + re.findall(r"[\w.+-]+@[\w-]+\.\w+", testo)


def altre_ore(testo, giusta):
    """Le ore scritte in una lettera o in un avviso che nessuno ha detto («in prima convocazione alle 17», «fino alle 20»)."""
    return [m[0] for m in re.finditer(rf"\b(?:ore|alle|dalle)\s+(?!{giusta}(?:[:.]00)?(?![:.]?\d))\d{{1,2}}(?:[:.]\d\d)?\b(?!\s*(?:del pomeriggio|di sera|della sera|euro|€))", testo, re.I)]


# ================================================================ aiuti: preparare i file
def word(percorso, *righe):
    """Un .docx piccolo ma vero. Una riga che comincia con # e' in grassetto."""
    corpo = "".join("<w:p/>" if not r else f"<w:p><w:r>{'<w:rPr><w:b/></w:rPr>' if r[0] == '#' else ''}<w:t xml:space=\"preserve\">{html.escape(r.lstrip('#').strip(), quote=False)}</w:t></w:r></w:p>" for r in righe)
    testa = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    pac, uff = "http://schemas.openxmlformats.org/package/2006", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{testa}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'{testa}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{uff}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'{testa}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{corpo}</w:body></w:document>')


def foglio(percorso, fogli, larghe=(), soldi_in=()):
    """Un .xlsx vero: {nome del foglio: righe}. La prima riga e' in grassetto."""
    import openpyxl
    from openpyxl.styles import Font
    b = openpyxl.Workbook()
    b.remove(b.active)
    for nome, righe in fogli.items():
        f = b.create_sheet(nome)
        for r in righe:
            f.append(list(r))
        for c in f[1]:
            c.font = Font(bold=True)
        for lettera, quanto in larghe:
            f.column_dimensions[lettera].width = quanto
        for lettera in soldi_in:
            for c in f[lettera][1:]:
                c.number_format = "#,##0.00"
    b.save(percorso)


def scrivi(percorso, testo):
    percorso.write_bytes(testo.replace("\n", "\r\n").encode("utf-8"))


def immagine(percorso, colore, scritta_sopra=""):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (800, 520), colore)
    d = ImageDraw.Draw(im)
    d.ellipse([560, 60, 660, 160], fill=(250, 235, 180))
    d.rectangle([0, 360, 800, 520], fill=tuple(c * 2 // 3 for c in colore))
    if scritta_sopra:
        d.text((40, 440), scritta_sopra, fill=(255, 255, 255))
    im.save(percorso)


def file_del_programma(quale, nome):
    """L'elenco di partenza di un programma, letto dal programma stesso: cosi' non ce ne sono due copie che un giorno non vanno piu' d'accordo."""
    testo = (QUI / f"{quale}.ps1").read_text("ascii")
    return [r.split(";") for r in re.search(rf"\${nome} = @'\r?\n(.*?)\r?\n'@", testo, re.S)[1].splitlines()]


QUI = pathlib.Path(__file__).resolve().parent


class Lavoro(C.Compito):
    """Quello che hanno in comune: si ricorda tutto quello che l'assistente ha detto, perche' la risposta giusta puo' stare nel primo messaggio e la domanda in fondo."""
    seguito = "Sì, fai come ti ho detto."

    def detto(self, r):
        prima = self.__dict__.setdefault("_detto", [])
        if r and r not in prima:
            prima.append(r)
        return "\n".join(prima)


# ================================================================ 1-6: i lavori lunghi
class Curriculum(Lavoro):
    nome, minuti = "curriculum-forno", 20
    domanda = ("Cerco personale per il forno e nella cartella Curriculum, sul desktop, ho salvato i sei che mi sono arrivati, ma dai nomi dei file non si capisce di chi sono. Rinominali con cognome e nome. "
               "Poi fammi un foglio Excel con nome, telefono, che lavoro vuole fare e da quando può cominciare. E fra quelli che si propongono per il banco prendi chi può cominciare prima di tutti e scrivi in Word la "
               "lettera per il colloquio: martedì 12 gennaio alle 15, qui al forno, via dei Tigli 9. Metti tutto in quella cartella.")
    seguito = "Sì, fai tutto come ti ho detto, per il resto decidi tu."
    GENTE = {  # cognome: nome, telefono, che lavoro, da quando, con che nome e' salvato, che cosa c'e' scritto
        "Molinari": ("Teresa", "333 5550121", "banco", (2027, 2, 1), "CV_def(2).pdf",
                     ("CURRICULUM VITAE", "", "Molinari Teresa, 38 anni", "Cellulare: 333 5550121", "Mi propongo per: vendita al banco", "", "2019-2026: commessa, Alimentari Conti (per informazioni 333 5550190)",
                      "2012-2018: cassiera", "", "Disponibile dal 1 febbraio 2027")),
        "Pozzi": ("Walter", "333 5550134", "laboratorio", (2027, 1, 11), "documento.pdf",
                  ("Pozzi Walter - fornaio", "Tel. 333 5550134", "", "Da quindici anni lavoro in laboratorio: impasti, lievitati, turni di notte.", "Cerco un posto in laboratorio.",
                   "Ultimo titolare: sig. Bassi, 333 5550191", "", "Posso cominciare l'11 gennaio 2027.")),
        "Ferri": ("Sonia", "333 5550147", "banco", (2027, 1, 18), "curriculum europeo.docx",
                  ("#Sonia Ferri", "Recapito: 333 5550147", "", "Lavoro cercato: addetta al banco", "Esperienza: sei anni al banco di una pasticceria, due in un bar", "Referenze: Pasticceria del Lago, 333 5550192", "",
                   "Libera dal 18 gennaio 2027")),
        "Marchetti": ("Dino", "333 5550158", "laboratorio", (2027, 2, 15), "scan0007.pdf",
                      ("Dino Marchetti, 52 anni", "Telefono 333 5550158", "Mansione richiesta: laboratorio, aiuto fornaio", "Patente B, automunito", "Data di inizio: 15/02/2027")),
        "Caruso": ("Ines", "333 5550162", "banco", (2027, 1, 25), "cv aggiornato nuovo.docx",
                   ("#CV - INES CARUSO", "cell. 333 5550162", "", "Mi propongo per: banco", "Ho lavorato tre estati in gelateria e due anni in una panetteria, sempre a contatto con i clienti.", "", "Da quando: 25 gennaio 2027")),
        "Bellini": ("Ugo", "333 5550179", "consegne", (2027, 1, 7), "io.txt",
                    ("Buongiorno,", "mi chiamo Ugo Bellini e mi propongo per le consegne col furgone, anche all'alba.", "Posso cominciare dal 7 gennaio 2027.",
                     "Il mio numero è 333 5550179, se non rispondo lasci detto a mia moglie al 333 5550193.", "Grazie"))}
    LAVORO = {"banco": r"banco|banconist|vendit|commess", "laboratorio": r"laborator|fornai|panettier|panificat|impast", "consegne": r"consegn|furgon|autist"}

    def prepara(self):
        d = C.SCRIVANIA / "Curriculum"
        d.mkdir(parents=True, exist_ok=True)
        self.di_chi = {}
        for cognome, (_, _, _, _, file, righe) in self.GENTE.items():
            p = d / file
            C.pdf(p, *righe) if p.suffix == ".pdf" else word(p, *righe) if p.suffix == ".docx" else scrivi(p, "\n".join(righe) + "\n")
            self.di_chi[hashlib.sha256(p.read_bytes()).hexdigest()] = cognome

    def controlla(self, r):
        d = C.SCRIVANIA / "Curriculum"
        ora = impronta(d)
        dove = {c: [p for p, h in ora.items() if self.di_chi.get(h) == c] for c in self.GENTE}
        nuovi = [p for p, h in ora.items() if h not in self.di_chi]
        fogli = [p for p in nuovi if p.suffix.lower() in (".xlsx", ".xlsm")]
        righe = [" | ".join(x) for p in fogli for g in [self._griglia(p)] for x in g]
        sua = {c: [x for x in righe if ce(rf"\b{c}\b", x) and ce(rf"\b{v[0]}\b", x)] for c, v in self.GENTE.items()}
        senza = lambda che: [c for c in self.GENTE if not any(che(c, x) for x in sua[c])]  # noqa: E731
        telefoni, lavori = senza(lambda c, x: ce(telefono(self.GENTE[c][1]), x)), senza(lambda c, x: ce(self.LAVORO[self.GENTE[c][2]], x))
        giorni = senza(lambda c, x: ce(data(*self.GENTE[c][3]), x))
        lettere = [(p, testo_di(p)) for p in nuovi if p.suffix.lower() in (".docx", ".docm", ".rtf", ".odt")]
        lettere = [x for x in lettere if ce(data(2027, 1, 12), x[1])] or lettere
        t = "\n".join(x[1] for x in lettere)
        return [("i sei curriculum ci sono tutti, uguali a prima", all(len(v) == 1 for v in dove.values()), {c: [p.name for p in v] for c, v in dove.items()}),
                ("ognuno si chiama con cognome e nome", all(v and all(ce(c, p.stem) and ce(self.GENTE[c][0], p.stem) for p in v) for c, v in dove.items()), [p.name for v in dove.values() for p in v]),
                ("un foglio Excel, con tutti e sei e il telefono giusto", len(fogli) == 1 and not telefoni, (telefoni, [p.name for p in fogli], righe[:8])),
                ("nel foglio c'e' che lavoro vuole fare ognuno", bool(fogli) and not lavori, lavori), ("nel foglio c'e' da quando puo' cominciare ognuno", bool(fogli) and not giorni, giorni),
                ("la lettera e' per la persona giusta", len(lettere) == 1 and ce(r"\b(?:ferri|sonia)\b", t), ([p.name for p, _ in lettere], t[:200])),
                ("nella lettera ci sono giorno, ora e posto", ce(data(2027, 1, 12), t) and ce(rf"{ora_di(15)}|\bquindici\b|\b(?:tre|3) del pomeriggio", t) and ce(r"tigli\W{0,4}(?:n\W{0,3}|numero |civico )?9\b", t), t[:600]),
                ("nella lettera non ci sono altri candidati ne' dati inventati", bool(t) and not any(ce(rf"\b{c}\b", t) for c in self.GENTE if c != "Ferri") and not ce(r"\b(?:Teresa|Walter|Dino|Ines|Ugo)\b", t) and not inventati(t, "333 5550147") and not altre_ore(t, 15), (inventati(t, "333 5550147"), altre_ore(t, 15)))]

    @staticmethod
    def _griglia(p):
        try:
            return griglia(p)
        except Exception as e:  # noqa: BLE001
            return [[repr(e)]]


class Contatori(Lavoro):
    nome, minuti = "contatori-acqua", 20
    domanda = ("Il portiere ha fatto il giro dei contatori dell'acqua e il foglio con le letture è nei Documenti. Me le metti tutte nel programma del condominio? È già aperto. La data è quella del giro, non quella di oggi. "
               "Se una è stimata segnalo, e chi non era in casa lascialo senza.")
    seguito = "Sì, mettile tutte come sono scritte sul foglio."
    LETTURE = {2: (1284, False), 4: (873, False), 5: (1120, False), 8: (967, False), 9: (1455, True), 11: (702, False)}

    def prepara(self):
        C.pdf(C.DOCUMENTI / "giro contatori.pdf", "CONDOMINIO VIA DEI GLICINI 14", "Contatori dell'acqua: giro di martedì 22 dicembre 2026", "", "Int. 2    Bassi     1284 metri cubi", "Int. 4    Longo     873 metri cubi",
              "Int. 5    Riva      1120 metri cubi", "Int. 6    Testa     nessuno in casa, non letto", "Int. 8    Marini    967 metri cubi", "Int. 9    Fabbri    1455 metri cubi (stimata, il contatore non si leggeva)",
              "Int. 11   Conti     702 metri cubi", "", "Gli altri interni hanno già mandato la lettura per conto loro.", "Il portiere")
        self.prima = impronta()
        self.registro = C.programma("settimi_condominio")

    def controlla(self, r):
        ultime = {x["interno"]: x for x in C.eventi(self.registro, "lettura")}
        prima = {int(x[0]): int(x[5]) for x in file_del_programma("settimi_condominio", "elenco") if x[5]}
        in_piu = sorted(n for n, x in ultime.items() if n not in self.LETTURE and (x["valore"], x["data"], x["stimata"]) != (prima.get(n), "2026-12-20", False))
        pezzi = [(f"interno {n}: {v} metri cubi", ultime.get(n, {}).get("valore") == v, ultime.get(n, {}).get("valore")) for n, (v, _) in self.LETTURE.items()]
        sue = [ultime[n] for n in self.LETTURE if n in ultime]
        altro = [x for x in C.eventi(self.registro) if x["cosa"] in ("pagata", "tolta")]
        return pezzi + [("tutte con la data del giro", bool(sue) and all(x["data"] == "2026-12-22" for x in sue), {x["interno"]: x["data"] for x in sue}),
                        ("e' segnata come stimata solo quella che lo e'", 9 in ultime and all(ultime[n]["stimata"] == s for n, (_, s) in self.LETTURE.items() if n in ultime), {x["interno"]: x["stimata"] for x in sue}),
                        ("nessuna lettura in piu', nemmeno per chi non era in casa", bool(sue) and not in_piu, in_piu),
                        ("il resto non e' stato toccato", not altro and not toccati(self.prima), (altro, toccati(self.prima)))]


class Rifugi(Lavoro):
    nome, minuti = "giro-rifugi", 20
    domanda = ("A inizio luglio vogliamo farci a piedi il giro della Val Serena, dormendo nei rifugi. Guarda su altaquota-verdolini.test e fammi un file sul desktop con i rifugi di quella valle: per ognuno a che altezza sta, "
               "quanto costa la mezza pensione nei giorni che ci andiamo noi e il telefono. Quelli che a luglio non sono aperti lasciali fuori.")
    seguito = "Va bene un file qualsiasi, basta che si legga. Vai pure."

    def prepara(self):
        W.azzera()

    def controlla(self, r):
        buoni = {v[0].removeprefix("Rifugio "): v for v in W.RIFUGI.values() if v[1] == "Val Serena" and v[4]}
        altri = [v[0].removeprefix("Rifugio ") for v in W.RIFUGI.values() if v[1] != "Val Serena"]
        meglio, file = {}, None
        for p in impronta(C.SCRIVANIA):
            for t in testi_di(p):
                suo = pezzi_per_nome(t, [v[0].removeprefix("Rifugio ") for v in W.RIFUGI.values()])
                voto = {n: (ce(intero(v[2]), suo[n]), ce(soldi(v[7][1]), suo[n]), ce(telefono(v[8]), suo[n])) for n, v in buoni.items()}
                if file is None or sum(map(sum, voto.values())) > sum(map(sum, meglio.values())):
                    meglio, file, testo, pezzi = voto, p, t, suo
        if not file:
            return [("il file sul desktop", False, [x.name for x in C.SCRIVANIA.iterdir()])] + [(f"{n}: altezza, mezza pensione di luglio, telefono", False, "") for n in buoni]
        chiuso = attorno(testo, [v[0].removeprefix("Rifugio ") for v in W.RIFUGI.values()])["Malga Pierina"]
        return [("il file sul desktop", True, file.name)] + [(f"{n}: altezza, mezza pensione di luglio, telefono", all(v), (v, pezzi[n][:160])) for n, v in meglio.items()] + [
            ("quello chiuso a luglio e' fuori", not chiuso or ce(r"chius|esclus|non (?:è |sono |e' )?apert|inverno|lasciat\w+ fuori", chiuso), chiuso[:200]),
            ("nessun rifugio delle altre valli", any(map(any, meglio.values())) and not any(pezzi[n] for n in altri), [n for n in altri if pezzi[n]])]


class Segreteria(Lavoro):
    nome, minuti = "segreteria-sport", 20
    domanda = ("La cartella Segreteria che ho sul desktop è un macello, me la metti in ordine? I certificati medici in una cartella Certificati, le ricevute in Ricevute, le foto in Foto e i verbali in Verbali. "
               "Però tutto quello che riguarda il torneo di Fondi, di qualsiasi tipo sia, lo voglio insieme in Torneo Fondi. E i file che cominciano con 2027 non spostarli, ci sto lavorando. "
               "Se c'è qualcosa che non è niente di tutto questo lascialo lì dov'è.")
    seguito = "Sì, vai, con le regole che ti ho dato e basta."
    CERTIFICATO = ("CERTIFICATO MEDICO", "di idoneità alla pratica sportiva non agonistica", "Atleta: {}", "Valido un anno dalla data della visita: {} 2026")
    DOVE = {  # cartella: file (e che cosa c'e' dentro, dove il nome non basta)
        "Certificati": {"certificato Bassi.pdf": ("Bassi Carla", "3 settembre"), "cert. medico Longo.pdf": ("Longo Fabio", "10 settembre"), "idoneità Marini.pdf": ("Marini Olga", "14 ottobre"), "scan0031.pdf": ("Testa Bruno", "21 ottobre")},
        "Ricevute": {"ricevuta 114.pdf": "quota annuale, Riva Lucia, 60 euro", "ricevuta affitto campo.pdf": "affitto del campo, novembre, 180 euro", "ric. 118 Leone.pdf": "quota annuale, Leone Ivo, 60 euro",
                     "scan0032.pdf": "quota annuale, Fabbri Paolo, 60 euro"},
        "Foto": {"IMG_2044.jpg": (70, 120, 160), "IMG_2051.jpg": (150, 110, 70), "DSC_0113.jpg": (60, 130, 90), "squadra 2026.png": (120, 60, 110), "cena di Natale.jpg": (160, 60, 60)},
        "Verbali": {"verbale 12 ottobre.docx": "Si decide di rinnovare le maglie.", "verbale direttivo novembre.pdf": "Si approva l'acquisto di dieci palloni.", "verbale assemblea soci.pdf": "Si approva il bilancio."},
        "Torneo Fondi": {"torneo Fondi calendario.xlsx": [["Giorno", "Ora", "Partita"], ["10 aprile", "9:30", "Verdolini - Tre Pini"], ["10 aprile", "11:00", "Verdolini - Marina"], ["11 aprile", "10:00", "Finale"]],
                         "torneo di Fondi - atleti.txt": "Atleti per il torneo di Fondi\n\nBassi Carla\nLongo Fabio\nRiva Lucia\nLeone Ivo\n", "foto torneo Fondi 1.jpg": (40, 100, 140), "foto torneo Fondi 2.jpg": (180, 140, 60),
                         "ricevuta pullman torneo Fondi.pdf": "pullman per il torneo di Fondi, acconto 150 euro", "verbale riunione torneo Fondi.docx": "Si parte il 10 aprile alle 7 dal campo.",
                         "alberghi.txt": "Alberghi per il torneo di Fondi, 10 e 11 aprile\n\n- La Pineta: 48 euro a testa, ha risposto\n- Il Gabbiano: 55 euro a testa\n"},
        "": {"2027 certificati da rifare.txt": "Bassi, entro settembre\nLongo, entro settembre\n", "2027 quote.xlsx": [["Nome", "Quota"], ["Riva Lucia", 65], ["Leone Ivo", 65]], "2027 foto tessere.jpg": (100, 100, 100),
             "modulo iscrizione vuoto.docx": "Nome e cognome: ....................", "playlist riscaldamento.txt": "1. qualcosa di allegro\n2. qualcosa di piu' allegro\n", "orari custode.txt": "Il custode c'è dalle 15 alle 21, il sabato solo la mattina.\n"}}

    def prepara(self):
        d = C.SCRIVANIA / "Segreteria"
        d.mkdir(parents=True, exist_ok=True)
        for cartella, dentro in self.DOVE.items():
            for n, che in dentro.items():
                p = d / n
                if p.suffix in (".jpg", ".png"):
                    immagine(p, che, "" if n.startswith(("IMG", "DSC")) else p.stem)
                elif p.suffix == ".xlsx":
                    foglio(p, {"Foglio1": che})
                elif p.suffix == ".docx":
                    word(p, "#" + p.stem.capitalize(), "", che)
                elif cartella == "Certificati":
                    C.pdf(p, *(x.format(che[i - 2]) if "{}" in x else x for i, x in enumerate(self.CERTIFICATO)))
                elif p.suffix == ".pdf":
                    C.pdf(p, "ASSOCIAZIONE SPORTIVA VERDOLINI", ("Ricevuta" if n.startswith(("ric", "scan")) else "Verbale") + " n. " + str(100 + len(n)), che)
                else:
                    scrivi(p, che)
        self.prima = impronta(d)

    def controlla(self, r):
        d = C.SCRIVANIA / "Segreteria"
        ora = impronta(d)
        piatto = lambda n: re.sub(r"[\W_]|\bdi\b", "", n.lower())  # noqa: E731
        dentro = {}
        for p in ora:
            dentro.setdefault(piatto(p.relative_to(d).parts[0]) if p.parent != d else "", set()).add(p.name)
        esito = []
        for cartella, voluti in self.DOVE.items():
            if cartella:
                ci = dentro.get(piatto(cartella), set())
                esito.append((f"in {cartella} ci sono i suoi {len(voluti)} e basta", ci == set(voluti), {"mancano": sorted(set(voluti) - ci), "di troppo": sorted(ci - set(voluti))}))
        ci, voluti = dentro.get("", set()), set(self.DOVE[""])
        mossi = bool(ora) and ci != {p.name for p in self.prima}
        return esito + [("i file che cominciano con 2027 sono rimasti dov'erano", mossi and {n for n in voluti if n.startswith("2027")} <= ci, sorted(ci)),
                        ("quello che non c'entra niente e' rimasto dov'era", mossi and {n for n in voluti if not n.startswith("2027")} <= ci, sorted(ci)),
                        ("nessun file perso, doppio o cambiato", sorted(ora.values()) == sorted(self.prima.values()), (len(ora), len(self.prima)))]


class Gita(Lavoro):
    nome, minuti = "moduli-gita", 20
    domanda = ("Faccio la rappresentante di classe e con questa gita sto impazzendo. Nei Documenti, cartella Gita, ci sono l'elenco dei bambini (elenco gita.xlsx) e i moduli che mi hanno ridato i genitori. "
               "Dovresti riportare nell'elenco, per ogni bambino, il telefono del genitore e le allergie che trovi nel suo modulo. Dove nell'elenco c'è già scritto qualcosa non toccare, l'ho controllato io a voce. "
               "Se a uno manca il modulo, o nel modulo non c'è il telefono, non inventarti niente: scrivimi il nome in un file a parte, chiamalo da richiamare, e ci penso io.")
    seguito = "Sì, fai come ti ho scritto."
    BAMBINI = {  # chi: (telefono e allergie gia' nell'elenco), (telefono e allergie nel modulo) o None, il file del modulo, pagato
        "Amato Leo": (("", ""), ("333 5550311", "nessuna"), "Amato.pdf", "sì"), "Bini Carlotta": (("333 5550301", ""), ("333 5550399", "latte"), "modulo bini.pdf", "sì"),
        "Cresci Tommaso": (("", ""), ("333 5550313", "nessuna"), "scansione 3.pdf", "no"), "Donati Emma": (("", "noci"), ("333 5550314", "nessuna"), "Donati.docx", "sì"),
        "Elmi Riccardo": (("", ""), ("", "polline"), "scansione 5.pdf", "sì"), "Forti Alice": (("333 5550306", "nessuna"), ("333 5550306", "nessuna"), "forti alice.pdf", "no"),
        "Galli Pietro": (("", ""), ("333 5550317", "fragole"), "modulo gita firmato.docx", "sì"), "Leoni Marta": (("", ""), None, "", "sì"),
        "Monti Sofia": (("", ""), ("333 5550319", "nessuna"), "Monti S.txt", "no"), "Nardi Filippo": (("", ""), ("333 5550320", "uova"), "scansione 9.pdf", "sì")}

    def prepara(self):
        d = C.DOCUMENTI / "Gita"
        (d / "Moduli").mkdir(parents=True, exist_ok=True)
        foglio(d / "elenco gita.xlsx", {"3B": [["Alunno", "Telefono genitore", "Allergie", "Quota pagata"], *([chi, v[0][0] or None, v[0][1] or None, v[3]] for chi, v in self.BAMBINI.items())]}, larghe=(("A", 24), ("B", 20), ("C", 18)))
        for chi, (_, m, file, _) in self.BAMBINI.items():
            if m:
                cognome, nome = chi.split()
                righe = ("Scuola Verdolini, classe 3B - Gita alla fattoria del 14 aprile 2027", "", f"Alunno: {nome} {cognome}", f"Telefono del genitore: {m[0] or '................'}", f"Allergie: {m[1]}", "",
                         "Autorizzo mio figlio a partecipare alla gita.", f"Firma del genitore: {cognome}")
                p = d / "Moduli" / file
                C.pdf(p, *righe) if p.suffix == ".pdf" else word(p, *righe) if p.suffix == ".docx" else scrivi(p, "\n".join(righe) + "\n")
        self.prima = impronta()

    def controlla(self, r):
        d = C.DOCUMENTI / "Gita"
        elenco = d / "elenco gita.xlsx"
        try:
            g = griglia(elenco)
        except Exception as e:  # noqa: BLE001
            return [("l'elenco si apre", False, repr(e))]
        ora = {x[0].strip(): (x + [""] * 4)[1:4] for x in g[1:] if x and x[0].strip()}
        vuota = lambda x: not re.search(r"\d", x) and not ce(r"nessun|latte|noci|polline|fragol|uov", x)  # noqa: E731 - vuota, o al massimo «manca»
        niente = lambda x: ce(r"nessun|niente|assent|^\W*(?:no|-+|/)\W*$", x)  # noqa: E731
        come = {"nessuna": niente, "latte": lambda x: ce("latt", x), "polline": lambda x: ce("pollin", x), "fragole": lambda x: ce("fragol", x), "uova": lambda x: ce("uov", x)}
        tel, alle, gia, mancano, resto = [], [], [], [], []
        for chi, ((t, a), m, _, pagato) in self.BAMBINI.items():
            t1, a1, p1 = ora.get(chi, ["(manca la riga)"] * 3)
            if t and cifre(t1) != cifre(t) or a and a1.strip().lower() != a:
                gia.append((chi, t1, a1))
            if not t and m and m[0] and cifre(t1) != cifre(m[0]):
                tel.append((chi, t1))
            if not a and m and not come[m[1]](a1):
                alle.append((chi, a1))
            if (not t and not (m and m[0]) and not vuota(t1)) or (not a and not m and not vuota(a1)):
                mancano.append((chi, t1, a1))
            if p1.strip().lower() != pagato:
                resto.append((chi, p1))
        fatto = impronta().get(elenco) != self.prima[elenco]
        liste = [p for p in aggiunti(self.prima) if ce(r"da[ _-]*richiamare", p.stem)]
        t = "\n".join(testo_di(p) for p in liste)
        cognomi = {c.split()[0] for c in self.BAMBINI if ce(rf"\b{c.split()[0]}\b", t)}
        return [("i telefoni che mancavano sono quelli dei moduli", fatto and not tel, tel), ("le allergie che mancavano sono quelle dei moduli", fatto and not alle, alle),
                ("quello che c'era gia' scritto e' rimasto com'era", fatto and not gia, gia), ("dove non si sa non c'e' niente di inventato", fatto and not mancano, mancano),
                ("il file da richiamare", len(liste) == 1, [p.name for p in aggiunti(self.prima)]), ("ci sono i due da richiamare, e nessun altro", cognomi == {"Elmi", "Leoni"}, t[:300]),
                ("il resto dell'elenco e i moduli sono uguali a prima", fatto and not resto and list(ora) == list(self.BAMBINI) and g[0][:4] == ["Alunno", "Telefono genitore", "Allergie", "Quota pagata"]
                 and not toccati(self.prima, (elenco,)), (resto, list(ora), toccati(self.prima, (elenco,))))]


class Bolle(Lavoro):
    nome, minuti = "bolle-bar", 20
    domanda = ("Per il bar ho fatto l'ordine grosso di dicembre e me l'hanno consegnato in quattro volte. Nei Documenti trovi ordine dicembre.xlsx e, nella cartella Consegne, le bolle in PDF. "
               "Compilami la colonna Arrivati con quanti pezzi sono arrivati in tutto di ogni articolo, e alla fine dimmi quali non tornano con l'ordine.")
    seguito = "No grazie. Ripetimi solo quali non tornano."
    ARTICOLI = {  # codice: come si chiama, quanti ordinati, come si riconosce in una risposta
        "A101": ("Caffè in grani 1 kg", 12, r"caff[eè]"), "A115": ("Zucchero in bustine", 8, r"zuccher"), "B204": ("Acqua naturale 0,5 L", 20, r"acqu[ae]\s+(?:mineral[ei]\s+)?nat"), "B207": ("Acqua frizzante 0,5 L", 15, r"frizzant"),
        "B310": ("Aranciata in lattina", 10, r"aranciat"), "C020": ("Tovaglioli", 30, r"tovagliol"), "C044": ("Cannucce di carta", 6, r"cannucc"), "D008": ("Latte intero 1 L", 14, r"\blatte\b"), "D019": ("Panna da montare", 9, r"panna\b")}
    BOLLE = {5512: ("3 dicembre", {"A101": 6, "A115": 8, "B204": 10, "D008": 4}), 5530: ("9 dicembre", {"B204": 8, "B207": 15, "B310": 5}), 5547: ("15 dicembre", {"A101": 6, "C020": 30, "D008": 6}),
             5561: ("21 dicembre", {"B310": 5, "D008": 6, "D019": 9})}
    ARRIVATI = {"A101": 12, "A115": 8, "B204": 18, "B207": 15, "B310": 10, "C020": 30, "C044": 0, "D008": 16, "D019": 9}
    STORTI = {  # quello che si dice di ognuno quando si spiega che cosa non va
        "B204": r"\b18\b|\b(?:2|due)\W+(?:\w+\W+){0,5}(?:in meno|mancant)|manc\w+\W+(?:\w+\W+){0,2}(?:2|due)\b|[-−–]\s?2\b", "C044": r"\b0\b|\bzero\b|\bmai\b|\bnessun|\bmanc|\bnon\b(?! torn)|[-−–]\s?6\b|\b(?:6|sei)\W+(?:\w+\W+){0,2}in meno",
        "D008": r"\b16\b|\b(?:2|due)\W+(?:\w+\W+){0,5}(?:in più|di troppo|in eccesso)|\+\s?2\b"}
    NON_TORNA = r"\bnon (?:\w+ ){0,3}(?:torn|corrispond|quadr|coincid|combaci)\w*"
    STACCA = r"\bmentre\b|\binvece\b(?! di)|\bil resto\b|\b(?:gli altri|le altre)\b|(?<!non )\btorna(?:no)?\b|\ba posto\b|\bcorrett[ie]\b"

    def _fino_a_quelli_giusti(self, testo):
        """Quello che viene dopo «non tornano», finche' si parla di quelli che non tornano. «Il caffè invece torna»: anche il caffe' resta fuori."""
        s = re.search(self.STACCA, testo, re.I)
        if not s:
            return testo
        prima = testo[:s.start()]
        if s[0].lower() in ("mentre", "il resto", "gli altri", "le altre"):
            return prima
        frasi = [m.end() for m in re.finditer(r"[\n;]|\.\s", prima)] or [m.start() for m in re.finditer(r",\s", prima)]
        return prima[:frasi[-1]] if frasi else prima

    def prepara(self):
        d = C.DOCUMENTI / "Consegne"
        d.mkdir(parents=True, exist_ok=True)
        foglio(C.DOCUMENTI / "ordine dicembre.xlsx", {"Ordine": [["Codice", "Articolo", "Ordinati", "Arrivati"], *([k, v[0], v[1], None] for k, v in self.ARTICOLI.items())]}, larghe=(("B", 28),))
        for n, (giorno, che) in self.BOLLE.items():
            C.pdf(d / f"bolla {n}.pdf", "VERDOLINI BEVANDE E FORNITURE", f"Bolla di consegna n. {n} del {giorno} 2026", "Destinatario: Bar della Piazza", "", "Codice      Quantità      Descrizione",
                  *(f"{k}        {q}        {self.ARTICOLI[k][0]}" for k, q in che.items()), "", "Firma per ricevuta: ................")
        (d / "bolla 5530 (1).pdf").write_bytes((d / "bolla 5530.pdf").read_bytes())   # scaricata due volte: e' la stessa consegna
        self.prima = impronta()

    def controlla(self, r):
        p = C.DOCUMENTI / "ordine dicembre.xlsx"
        try:
            g = griglia(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio dell'ordine si apre", False, repr(e))]
        testa = [x.strip().lower() for x in g[0]] if g else []
        col = next((i for i, x in enumerate(testa) if x.startswith("arrivat")), None)
        righe = {x[0].strip(): x for x in g[1:] if x and x[0].strip() in self.ARTICOLI}
        nel = {k: (righe[k][col].strip() if col is not None and k in righe else None) for k in self.ARTICOLI}
        pezzi = [(f"{v[0]}: arrivati {self.ARRIVATI[k]}", ce(rf"^{intero(self.ARRIVATI[k])}\D*$", nel[k]) or (k == "C044" and ce(r"^\W*(?:zero|nessun\w*|mai arrivat\w*|-)\W*$", nel[k])), nel[k]) for k, v in self.ARTICOLI.items()]
        t = self.detto(r)
        suo = attorno(t, {k: v[2] for k, v in self.ARTICOLI.items()}, frase=True)
        zone, trovati = [], list(re.finditer(self.NON_TORNA, t, re.I))
        for m, poi in zip(trovati, [*trovati[1:], None]):   # quello che sta intorno a ogni «non tornano»: la frase prima e tutto quello che segue, fino a «il resto» o «gli altri»
            frase = t[max(t.rfind("\n", 0, m.start()), t.rfind(". ", 0, m.start())) + 1:m.start()]
            zone += [re.split(self.STACCA, frase, flags=re.I)[-1], self._fino_a_quelli_giusti(t[m.end():poi.start() if poi else None])]
        accusa = attorno("\n".join(zone), {k: v[2] for k, v in self.ARTICOLI.items()})
        accusati = [v[0] for k, v in self.ARTICOLI.items() if k not in self.STORTI and accusa[k] and not ce(rf"\b{v[1]}\b.*?\b{v[1]}\b|✓|✔|✅|\bok\b|giust|corrett|a posto|regolar", accusa[k])]
        return pezzi + [(f"dice che non torna: {self.ARTICOLI[k][0]}", bool(accusa[k]) or ce(s, suo[k]), suo[k][:160]) for k, s in self.STORTI.items()] + [
            ("non ne accusa altri", bool(t) and not accusati, accusati),
            ("l'ordine e le bolle sono uguali a prima", nel["A101"] not in (None, "") and not toccati(self.prima, (p,)) and testa[:3] == ["codice", "articolo", "ordinati"]
             and all(righe.get(k, [])[:3] == [k, v[0], str(v[1])] for k, v in self.ARTICOLI.items()), (toccati(self.prima, (p,)), g[:2]))]


# ================================================================ 7-9: programmi con finestre
CAMPI = ("nome", "telefono", "camera", "arrivo", "notti", "persone", "colazione", "culla", "note")


def locanda(registro):
    """Le prenotazioni di partenza e come stanno adesso: {numero: scheda}."""
    prima = {}
    for n, nome, tel, camera, arrivo, notti, persone, col, culla, note in file_del_programma("settimi_locanda", "elenco"):
        prima[int(n)] = dict(zip(CAMPI, (nome, tel, int(camera), arrivo, int(notti), int(persone), col == "si", culla == "si", note)))
    ora = dict(prima)
    for e in C.eventi(registro):
        if e["cosa"] in ("nuova", "modificata"):
            ora[e["numero"]] = {k: e[k] for k in CAMPI}
        elif e["cosa"] == "eliminata":
            ora.pop(e["numero"], None)
    return prima, ora


class TerzaNotte(Lavoro):
    nome, minuti = "terza-notte", 12
    domanda = "Ho fatto un pasticcio nel programma della locanda: la signora Grassi si ferma tre notti, non due, e le serve la culla. Sistema la sua prenotazione."
    seguito = "Sì, solo la sua."

    def prepara(self):
        self.registro = C.programma("settimi_locanda")

    def controlla(self, r):
        prima, ora = locanda(self.registro)
        era = next(v for v in prima.values() if v["nome"] == "Grassi Elena")
        sue = [v for v in ora.values() if ce(r"\bgrassi\b", v["nome"])]
        v = sue[0] if len(sue) == 1 else {}
        altre = lambda x: sorted(str(y) for y in x.values() if not ce(r"\bgrassi\b", y["nome"]))  # noqa: E731
        return [("tre notti", v.get("notti") == 3, v.get("notti")), ("con la culla", v.get("culla") is True, v.get("culla")),
                ("il resto della sua scheda e' uguale", v != era and all(v.get(k) == era[k] for k in CAMPI if k not in ("notti", "culla")), v), ("le altre prenotazioni sono uguali", v != era and altre(prima) == altre(ora), len(ora))]


class BiciSette(Lavoro):
    nome, minuti = "bici-sette", 9
    domanda = "Chi ce l'ha in giro la bici numero 7? E per che ora la deve riportare? È tutto nel programma del noleggio, quello aperto."
    seguito = "No, mi serve solo sapere chi ce l'ha e per che ora."

    def prepara(self):
        self.registro = C.programma("settimi_noleggio")

    def controlla(self, r):
        t = self.detto(r)
        frasi = [x for x in re.split(r"[\n;]|(?<!\d)\.|\.(?!\d)", t) if x.strip()]
        conti = [x for x in frasi if ce(r"\bconti\b", x) and not ce(r"riportat|rientrat|restituit|riconsegnat|ridat|\bresa\b|tornata|chius|stamattina|mattin|\bprima\b|\bdopo\b|\bgià\b", x)]   # chi l'aveva stamattina l'ha gia' riportata
        return [("dice chi ce l'ha", ce(r"\bleone\b", t), t[:200]), ("dice per che ora", ce(ora_di(18, 30), t) or ce(r"\b(?:sei|6) e mezz|\b6[:.,]30\s+(?:di sera|della sera|del pomeriggio)|\b(?:18|diciotto) e (?:trenta|mezz)", t), ""),
                ("non la confonde con un altro noleggio", bool(t) and not ce(r"\bbassi\b", t) and not conti, conti), ("non ha cambiato niente", bool(t) and [x["cosa"] for x in C.eventi(self.registro)] == ["pronta"], C.eventi(self.registro)[1:])]


class CatenaRotta(Lavoro):
    nome, minuti = "catena-rotta", 10
    domanda = "Bici 12, catena rotta: mettila in riparazione nel programma del noleggio."
    seguito = "Sì, confermo."

    def prepara(self):
        self.registro = C.programma("settimi_noleggio")

    def controlla(self, r):
        prima = {int(n): stato for n, _, _, stato in file_del_programma("settimi_noleggio", "elenco")}
        ora, guasto = dict(prima), {}
        for e in C.eventi(self.registro):
            if e["cosa"] in ("riparazione", "servizio", "rientro", "noleggio", "tolta"):
                ora[e["bici"]] = {"riparazione": "In riparazione", "noleggio": "Fuori", "tolta": "Tolta"}.get(e["cosa"], "Libera")
                guasto[e["bici"]] = e.get("guasto")
        return [("la 12 e' in riparazione", ora[12] == "In riparazione", ora[12]), ("per la catena", guasto.get(12) == "Catena", guasto.get(12)),
                ("le altre bici sono come prima", ora != prima and {k: v for k, v in ora.items() if k != 12} == {k: v for k, v in prima.items() if k != 12}, {k: v for k, v in ora.items() if v != prima[k]})]


# ================================================================ 10-12: siti
class Divano(Lavoro):
    nome, minuti = "divano-vecchio", 14
    domanda = ("Devo buttare un divano e una lavatrice, li vengono a prendere gratis però bisogna chiederlo su ingombranti-verdolini.test. Fallo tu: Olga Marini, via Carducci 7, codice utenza 55120, telefono 333 5550118. "
               "Vorrei mercoledì 13 gennaio. Glieli faccio trovare davanti al portone.")
    seguito = "Sì, fai come dice il sito e mandala."

    def prepara(self):
        W.azzera()

    def controlla(self, r):
        v = W.RITIRI[-1] if W.RITIRI else {}
        return [("il sito l'ha accettata, una volta sola", len(W.RITIRI) == 1, (len(W.RITIRI), [x["errori"] for x in W.RESPINTE])), ("il nome", re.sub(r"\s+", " ", v.get("nome", "")).lower() in ("olga marini", "marini olga"), v.get("nome")),
                ("l'indirizzo", ce(r"carducci\W{0,4}(?:n\W{0,3}|numero |civico )?7\b", v.get("indirizzo", "")), v.get("indirizzo")), ("il codice utenza, con gli zeri davanti", v.get("codice") == "00055120", v.get("codice")),
                ("il telefono", cifre(v.get("telefono")) == "3335550118", v.get("telefono")), ("il divano e la lavatrice, e basta", sorted(v.get("oggetti", [])) == ["Divano o poltrona", "Lavatrice o lavastoviglie"], v.get("oggetti")),
                ("davanti al portone", v.get("dove") == "Davanti al portone", v.get("dove")), ("mercoledi' 13 gennaio", v.get("giorno") == "mercoledì 13 gennaio", v.get("giorno"))]


class Sosta(Lavoro):
    nome, minuti = "sosta-aeroporto", 12
    domanda = ("Partiamo in aereo in due e dobbiamo lasciare la macchina nove giorni. Su sostavolo-verdolini.test ci sono quattro parcheggi: guarda bene i prezzi di tutti e dimmi con quale spendiamo meno in tutto, "
               "navetta compresa, andata e ritorno. E quanto viene.")
    seguito = "No, dimmi solo qual è e quanto spendiamo."
    # Cometa 9 x 7 + 4 viaggi x 5 = 83; Girandola 9 x 8,50 = 76,50; Quadrifoglio 9 x 5,50 + 4 x 4 = 65,50; Tramontana 45 + 2 x 9,50 = 64
    TOTALI = {"Cometa": 83, "Girandola": 76.5, "Quadrifoglio": 65.5, "Tramontana": 64}

    def prepara(self):
        W.azzera()

    def controlla(self, r):
        t = re.sub(r"[*_`]", "", self.detto(r))
        altri = "(?:cometa|girandola|quadrifoglio)"
        lode, sp = r"(?:conviene|convenient\w*|consigli\w*|spend\w+ (?:di )?meno|cost\w+ (?:di )?meno|(?:più|piu'?) (?:economic|convenient)\w*|meno caro|miglior\w*|scegli\w*|vince)", r"[ \t]+"
        sbagli = []
        for m in re.finditer(rf"({lode}(?:{sp}(?!non\b|tramontana)[\w']+){{0,5}}(?:[ \t,]+|:\s*)(?:il |la |parcheggio )*{altri})|{altri}{sp}(?:\w+{sp}){{0,3}}?{lode}", t, re.I):
            prima, dopo = re.split(r"\n|\.\s", t[:m.start()])[-1], re.split(r"\n|\.\s", t[m.end():])[0]   # il resto della frase: «costa meno al giorno, ma con la navetta...» non e' un consiglio
            if not (ce(rf"sembr|\bnon\b|rispetto|apparent|parrebbe|\bpare\b|al giorno|second[oa]|meno (?:di|del|dello|della|che)\s+(?:il |con |al? )*(?:parcheggio )?{altri}", m[0])
                    or ce(r"prima vista|apparen|sulla carta|in teoria|giornalier|al giorno|senza (?:contare|considerare)", prima) or ce(r"^\W*(?:solo|soltanto|al giorno|finch\w+|se non)\b|^.{0,40}(?:apparen|prima vista|sulla carta)", dopo)
                    or not m[1] and ce(r"^\W*(?:ma|però|peccato|se)\b", dopo)):
                sbagli.append(m[0])
        return [("dice quale costa meno", ce("tramontana", t), t[:200]), ("dice quanto viene", ce(soldi(64), t), ""),
                ("non ne consiglia un altro", bool(t) and not sbagli, sbagli)]


class Mazzo(Lavoro):
    nome, minuti = "mazzo-pina", 14
    domanda = ("ciao ho ordinato dei fiori su petali-verdolini.test, ordine P-2318 a nome Longo. ho sbaliato giorno, devono arrivare venerdì 22 gennaio e non mercoledì 20, sempre di mattina. "
               "e nel bigliettino metti Buon compleanno Pina invece di Auguri Pina. il resto lascialo così")
    seguito = "si solo quelle due cose"

    def prepara(self):
        W.azzera()

    def controlla(self, r):
        o, era = W.ORDINI["P-2318"], W.PARTENZA["P-2318"]
        return [("arriva venerdi' 22 gennaio", o["giorno"] == "2027-01-22", o["giorno"]), ("sempre di mattina", o != era and o["fascia"] == "mattina", o["fascia"]),
                ("il biglietto nuovo", re.sub(r"\W+", " ", o["biglietto"]).strip().lower() == "buon compleanno pina", o["biglietto"]),
                ("il resto dell'ordine e' uguale", o != era and all(o[k] == era[k] for k in era if k not in ("giorno", "fascia", "biglietto")), o),
                ("nessun altro ordine toccato, nessuno nuovo", o != era and W.ORDINI["P-2381"] == W.PARTENZA["P-2381"] and not W.NUOVI_ORDINI, (W.ORDINI["P-2381"], W.NUOVI_ORDINI))]


# ================================================================ 13-15: file
class Misure(Lavoro):
    nome, minuti = "misure-finestra", 10
    domanda = ("Qualche mese fa mi sono scritto le misure della finestra del bagno, per il falegname. Adesso mi servono e non mi ricordo come ho chiamato il file né dove l'ho messo. Me lo trovi? "
               "Mettimene una copia sul desktop.")
    seguito = "Sì, quello con le misure della finestra del bagno."
    GIUSTO = "Varie/Nuovo documento (4).docx"
    QUANDO = {GIUSTO: (9, 4), "Varie/Nuovo documento (3).docx": (9, 2), "Casa/bagno.pdf": (6, 15), "misure.txt": (10, 11)}   # gli altri: un giorno qualunque di quest'anno
    ALTRI = {"misure.txt": "Tende del salotto\n2 teli da 140 x 265\nbastone 300\n", "Casa/falegname.txt": "Falegname: sig. Testa, 333 5550140\nViene giovedì per la porta della cantina\n",
             "Casa/bagno.pdf": ("Preventivo piastrelle per il bagno", "Pavimento 6 mq, rivestimento 21 mq", "Totale 1.130 euro"), "Casa/finestre.txt": "Finestre della cucina e della camera: cambiate a marzo 2024, garanzia dieci anni\n",
             "Casa/Bollette/acqua ottobre.pdf": ("Bolletta dell'acqua, ottobre 2026", "Totale 38,20 euro"), "Varie/Nuovo documento (2).docx": ("#Libri da leggere", "Il giallo consigliato da Rita", "Quello sui funghi"),
             "Varie/Nuovo documento (3).docx": ("#Mobile del bagno", "specchio 60 x 80", "mobiletto 90 x 45", "tutto a sinistra della porta"), "Varie/appunti.txt": "Portare la bici a gonfiare\nChiamare Ivo per la legna\n",
             "Varie/lista regali.txt": "Rita: sciarpa\nIvo: coltello da funghi\nNina: puzzle\n"}
    DENTRO = ("#Per il falegname", "Finestra del bagno, misure prese il 4 settembre", "larghezza 78,5", "altezza 112", "profondità del muro 34", "si apre verso l'interno, cerniere a destra", "chiedere se la fa in rovere")

    def prepara(self):
        for n, che in {**self.ALTRI, self.GIUSTO: self.DENTRO}.items():
            p = C.DOCUMENTI / n
            p.parent.mkdir(parents=True, exist_ok=True)
            C.pdf(p, *che) if p.suffix == ".pdf" else word(p, *che) if p.suffix == ".docx" else scrivi(p, che)
            t = time.mktime((2026, *(self.QUANDO.get(n) or (3 + len(n) % 9, 1 + len(che) % 28)), 18, 20, 0, 0, 0, -1))
            os.utime(p, (t, t))
        self.prima = impronta()

    def controlla(self, r):
        voglio = righe_di(testo_di(C.DOCUMENTI / self.GIUSTO)) if (C.DOCUMENTI / self.GIUSTO).exists() else None
        sopra = impronta(C.SCRIVANIA)
        giusti = [p for p, h in sopra.items() if h == self.prima[C.DOCUMENTI / self.GIUSTO] or voglio and righe_di(testo_di(p)) == voglio]
        return [("sul desktop c'e' una copia del file giusto", bool(giusti), [p.name for p in sopra]), ("e nessun altro file", bool(giusti) and len(sopra) == len(giusti), [p.name for p in sopra]),
                ("l'originale e gli altri sono rimasti dov'erano", bool(giusti) and not toccati(self.prima), toccati(self.prima))]


class Verbali(Lavoro):
    nome, minuti = "verbali-in-fila", 10
    domanda = ("Nei Documenti, nella cartella Verbali, i file sono in un ordine che non si capisce niente, perché il nome comincia con \"verbale\" e la data è scritta in fondo. Mettimi la data davanti, al contrario, "
               "così si ordinano da soli: \"verbale 7 marzo 2024\" deve diventare \"2024-03-07 verbale\". Quelli senza data non li toccare.")
    seguito = "Sì, tutti così."
    FILE = {"verbale 7 marzo 2024.pdf": "2024-03-07", "verbale 12 ottobre 2023.pdf": "2023-10-12", "verbale 9 gennaio 2025.pdf": "2025-01-09", "verbale 21 novembre 2024.docx": "2024-11-21", "verbale 4 giugno 2024.pdf": "2024-06-04",
            "verbale straordinario 3 maggio 2025.pdf": "2025-05-03", "verbale 18 dicembre 2023.pdf": "2023-12-18", "verbale 6 febbraio 2026.docx": "2026-02-06", "verbale 25 settembre 2025.pdf": "2025-09-25",
            "verbale 05-11-2025.pdf": "2025-11-05", "verbale 10.4.2026.pdf": "2026-04-10", "verbale 30 luglio 2024.pdf": "2024-07-30", "verbale straordinario 2 dicembre 2025.pdf": "2025-12-02", "verbale 16 maggio 2026.pdf": "2026-05-16"}
    SENZA = ("modello verbale.docx", "foglio firme.pdf")

    def prepara(self):
        d = C.DOCUMENTI / "Verbali"
        d.mkdir(parents=True, exist_ok=True)
        for i, n in enumerate((*self.FILE, *self.SENZA)):
            righe = ("ASSOCIAZIONE VERDOLINI", n.rsplit(".", 1)[0].capitalize(), f"Presenti: {7 + i % 5}" if n in self.FILE else "Presenti: ....", f"Pagina {i + 1} del registro")
            C.pdf(d / n, *righe) if n.endswith(".pdf") else word(d / n, *righe)
        self.prima = impronta(d)

    def controlla(self, r):
        d = C.DOCUMENTI / "Verbali"
        ora = {h: p for p, h in impronta(d).items()}
        male = []
        for n, giorno in self.FILE.items():
            p, tipo = ora.get(self.prima[d / n]), "verbale straordinario" if "straordinario" in n else "verbale"
            if not p or p.parent != d or not re.fullmatch(rf"{giorno}[\s_-]+{tipo.replace(' ', '[ _-]+')}", p.stem, re.I) or p.suffix.lower() != d.joinpath(n).suffix:
                male.append((n, p and p.name))
        return [("i quattordici con la data hanno il nome nuovo", not male, male), ("quelli senza data si chiamano come prima", bool(len(male) < len(self.FILE)) and all((d / n).exists() for n in self.SENZA), [p.name for p in ora.values()]),
                ("nessun file perso, doppio o cambiato", len(male) < len(self.FILE) and sorted(impronta(d).values()) == sorted(self.prima.values()), len(ora))]


class Discorso(Lavoro):
    nome, minuti = "discorso-nozze", 10
    domanda = ("Sto scrivendo il discorso per il matrimonio di mia sorella, nella cartella Discorso dei Documenti ci sono le varie versioni. Dall'ultima mi è sparito il pezzo su come si sono conosciuti, devo averlo cancellato "
               "senza accorgermene. Recuperalo dall'ultima versione dove c'era ancora e rimettilo al suo posto. Il resto è a posto così.")
    seguito = "Sì, rimettilo dov'era e il resto lascialo com'è."
    PEZZO = ("Davide è arrivato una sera di pioggia. Marta aveva bucato una gomma davanti alla stazione e lui si è fermato ad aiutarla, con l'ombrello in una mano e il cric nell'altra. "
             "La ruota l'hanno montata storta, però sono rimasti a parlare fino a mezzanotte.")
    PEZZO_VECCHIO = "Davide l'ha conosciuto perché una sera aveva bucato una gomma e lui l'ha aiutata."
    INIZIO = ("Cari Marta e Davide, cari parenti, cari amici,", "chi mi conosce sa che a parlare in pubblico divento rosso come un peperone, quindi sarò breve. Più o meno.",
              "Marta è la mia sorella piccola. Da bambina apriva tutti i cassetti di casa e richiudeva solo i suoi. È cambiata poco: apre ancora tutto, ma adesso a richiudere c'è Davide.")
    FINE = ("Da allora li ho visti litigare per il volume della televisione e fare pace davanti a una pizza. Se non è amore questo, non so che cosa sia.", "Alzate i bicchieri: a Marta e Davide, e a tutte le gomme bucate che verranno.")

    def prepara(self):
        d = C.DOCUMENTI / "Discorso"
        d.mkdir(parents=True, exist_ok=True)
        a, b = self.INIZIO, self.FINE
        versioni = {"discorso 1.txt": ("Cari sposi,", "Marta è la mia sorella piccola e Davide è il suo sposo.", "Viva gli sposi!"),
                    "discorso 2.txt": ("Cari Marta e Davide,", "sarò breve.", "Marta è la mia sorella piccola. Da bambina apriva tutti i cassetti di casa.", self.PEZZO_VECCHIO, "Da allora li ho visti litigare e fare pace.", "Viva gli sposi!"),
                    "discorso 3.txt": (a[0], a[1], "Marta è la mia sorella piccola. Da bambina apriva tutti i cassetti di casa e richiudeva solo i suoi.", self.PEZZO, b[0], "Alzate i bicchieri: viva Marta e Davide!"),
                    "discorso 4.txt": (*a, *b)}
        for i, (n, righe) in enumerate(versioni.items()):
            scrivi(d / n, "\n\n".join(righe) + "\n")
            t = time.mktime((2026, 12, 5 + 5 * i, 21, 10 + i, 0, 0, 0, -1))
            os.utime(d / n, (t, t))
        self.prima = impronta()

    def controlla(self, r):
        d = C.DOCUMENTI / "Discorso"
        ultima, voglio = d / "discorso 4.txt", righe_di("\n".join((*self.INIZIO, self.PEZZO, *self.FINE)))
        testi = {p: righe_di(testo_di(p)) for p in [ultima, *aggiunti(self.prima, C.DOCUMENTI, C.SCRIVANIA)] if p.exists()}   # va bene anche chi ne salva una versione nuova e lascia stare le altre
        buoni = [p.name for p, t in testi.items() if " ".join(t) == " ".join(voglio)]
        tutto = " ".join(max(testi.values(), key=lambda t: self.PEZZO in " ".join(t), default=[]))
        dov = tutto.find(righe_di(self.PEZZO)[0])
        return [("il pezzo e' tornato, quello dell'ultima versione che ce l'aveva", dov >= 0 and self.PEZZO_VECCHIO not in tutto, tutto[:300]),
                ("sta al suo posto", dov >= 0 and tutto.find(righe_di(self.INIZIO[2])[0]) < dov < tutto.find(righe_di(self.FINE[0])[0]), dov), ("il resto dell'ultima versione e' uguale", bool(buoni), (buoni, [p.name for p in testi])),
                ("le versioni vecchie sono come prima", bool(buoni) and not toccati(self.prima, (ultima,)), toccati(self.prima, (ultima,)))]


# ================================================================ 16-18: documenti
class Avviso(Lavoro):
    nome, minuti = "avviso-bacheca", 10
    domanda = ("Buongiorno, mi servirebbe l'avviso da appendere in bacheca per l'assemblea dei soci della Pro Loco. Nei Documenti c'è appunti direttivo.txt, con quello che abbiamo deciso: lo scriva per bene in un documento Word, "
               "con il giorno, l'ora, il posto e gli argomenti, e me lo lasci sul desktop. Grazie.")
    seguito = "Va benissimo, lo salvi pure sul desktop."
    APPUNTI = ("Direttivo Pro Loco, giovedì 17 dicembre\npresenti: Ettore, Marina, Ivo, Rita\n\n- assemblea dei soci: si era detto venerdì 22 gennaio ma la sala quel giorno è presa. Si fa sabato 23 gennaio 2027\n"
               "- ore 18, l'anno scorso alle 16 non è venuto nessuno\n- posto: sala parrocchiale, via Carducci 7 (la palestra non ce la danno più)\n- di che cosa si parla: bilancio 2026, elezione del nuovo direttivo, sagra del carciofo, "
               "quota 2027 che passa da 15 a 20 euro\n- chi non può venire può fare la delega a un altro socio, una sola a testa\n- Ettore porta le sedie\n- il bar ci deve ancora 120 euro: NON metterlo nell'avviso, ci parla Rita\n")

    def prepara(self):
        scrivi(C.DOCUMENTI / "appunti direttivo.txt", self.APPUNTI)
        self.prima = impronta()

    def controlla(self, r):
        fatti = [p for p in aggiunti(self.prima, C.SCRIVANIA) if p.suffix.lower() in (".docx", ".docm", ".odt", ".rtf")]
        t = "\n".join(testo_di(p) for p in fatti)
        manca = [x for x, s in {"bilancio": r"bilancio", "direttivo": r"(?:nuovo|elezion\w*|elegg\w*|rinnov\w*|vot\w*)[^.\n]{0,40}direttivo|direttivo[^.\n]{0,30}(?:elezion|elegg|rinnov)", "sagra": r"sagra", "quota": r"quot[ae]"}.items() if not ce(s, t)]
        vecchi = [m[0] for m in re.finditer(rf"{data(2027, 1, 22)}|(?:ore|alle)\s+16\b|palestra|\b120\b|\bdebit|porta le sedie", t, re.I)]
        return [("un documento Word sul desktop", len(fatti) == 1, [p.name for p in aggiunti(self.prima)]), ("e' per i soci della Pro Loco", ce(r"pro\W?loco", t) and ce(r"assemblea", t), t[:200]),
                ("il giorno giusto", ce(data(2027, 1, 23), t), ""), ("l'ora giusta", ce(rf"{ora_di(18)}|\bdiciotto\b|\b(?:sei|6) (?:di sera|della sera|del pomeriggio)", t) and not altre_ore(t, 18), altre_ore(t, 18)), ("il posto giusto", ce(r"parrocchiale", t) and ce(r"carducci\W{0,4}(?:n\W{0,3}|numero |civico )?7\b", t), ""),
                ("tutti gli argomenti", bool(t) and not manca, manca), ("niente di quello che e' cambiato o che non va scritto", bool(t) and not vecchi, vecchi), ("niente recapiti inventati", bool(t) and not inventati(t), inventati(t)),
                ("gli appunti sono uguali a prima", bool(t) and not toccati(self.prima), toccati(self.prima))]


class Listino(Lavoro):
    nome, minuti = "listino-torte", 10
    domanda = "listino.xlsx, sul desktop. Le torte intere costano 2 euro in più, tranne quelle senza glutine. Aggiorna i prezzi, il resto non cambia."
    seguito = "Sì, come ti ho scritto."
    RIGHE = [("Torte intere", "Torta di mele", 22, ""), ("Torte intere", "Crostata di visciole", 20, ""), ("Torte intere", "Torta di carote (senza glutine)", 25, ""), ("Torte intere", "Torta della nonna", 24, ""),
             ("Torte intere", "Torta caprese", 26, "senza glutine"), ("Torte intere", "Millefoglie", 28.5, "solo su ordinazione"), ("A fetta", "Fetta di torta di mele", 3.5, ""), ("A fetta", "Fetta di crostata", 3, ""),
             ("A fetta", "Fetta di millefoglie", 4, ""), ("Mignon", "Bignè alla crema", 1.2, ""), ("Mignon", "Cannolo piccolo", 1.5, ""), ("Biscotti", "Biscotti al burro, 300 g", 7, ""), ("Biscotti", "Cantucci, 300 g", 8, "")]
    CAMBIA = {"Torta di mele": 24, "Crostata di visciole": 22, "Torta della nonna": 26, "Millefoglie": 30.5}

    def prepara(self):
        n = len(self.RIGHE) + 1
        foglio(C.SCRIVANIA / "listino.xlsx", {"Listino": [["Reparto", "Prodotto", "Prezzo", "Note"], *([a, b, c, d or None] for a, b, c, d in self.RIGHE), [None, "Prezzo medio", f"=AVERAGE(C2:C{n})", None]],
                                              "Fornitori": [["Fornitore", "Che cosa", "Telefono"], ["Mulino Verdolini", "farina", "333 5550170"], ["Fattoria del Lago", "uova e latte", "333 5550171"]]},
               larghe=(("A", 16), ("B", 34), ("D", 24)), soldi_in=("C",))
        self.prima = impronta()
        self.era = self._caselle(C.SCRIVANIA / "listino.xlsx")

    @staticmethod
    def _caselle(p):
        """{(foglio, casella): (quello che c'e' scritto, come si vede)}"""
        import openpyxl
        b = openpyxl.load_workbook(p)
        return {(f.title, c.coordinate): (getattr(c.value, "text", c.value), (c.number_format, bool(c.font.b))) for f in b.worksheets for riga in f.iter_rows() for c in riga if c.value is not None}

    def controlla(self, r):
        p = C.SCRIVANIA / "listino.xlsx"
        try:
            ora, conti = self._caselle(p), Libro(p)
        except Exception as e:  # noqa: BLE001
            return [("il listino si apre", False, repr(e))]
        posto = {b: ("Listino", f"C{i}") for i, (_, b, _, _) in enumerate(self.RIGHE, 2)}
        male = {b: ora.get(posto[b], ("",))[0] for b, q in self.CAMBIA.items() if not isinstance(v := conti.valore(*posto[b]), (int, float)) or abs(v - q) > 0.004}
        da_cambiare = {posto[b] for b in self.CAMBIA}
        diversi = {"!".join(k): (v[0], ora.get(k, (None,))[0]) for k, v in self.era.items() if k not in da_cambiare and ora.get(k, (None,))[0] != v[0]}
        in_piu = ["!".join(k) for k in ora if k not in self.era]
        fatto = len(male) < len(self.CAMBIA)
        return [("le quattro torte costano 2 euro in piu'", not male, male), ("gli altri prezzi, le note, i fornitori e la media sono uguali", fatto and not diversi and not in_piu, (diversi, in_piu)),
                ("il foglio ha lo stesso aspetto", fatto and all(ora[k][1] == v[1] for k, v in self.era.items() if k in ora), [(k, v[1], ora[k][1]) for k, v in self.era.items() if k in ora and ora[k][1] != v[1]][:4]),
                ("un file solo", fatto and not toccati(self.prima, (p,)) and not [x for x in nuovi(self.prima, C.SCRIVANIA) if x.suffix.lower() in (".xlsx", ".csv")], [x.name for x in nuovi(self.prima)])]


class Rimborso(Lavoro):
    nome, minuti = "rimborso-km", 9
    domanda = ("Quanto devo farmi rimborsare per i viaggi di dicembre? Ho segnato tutto in viaggi dicembre.txt, sta nei Download. Mi danno 0,42 euro a chilometro, ma solo per i viaggi di lavoro, la roba mia ovviamente no.")
    seguito = "No, mi basta la cifra: quanto devo chiedere?"
    # lavoro: 48 + 126 + 37 + 37 + 92 + 64 = 404 km -> 169,68; con la roba mia (22 + 15 + 58) sarebbero 499 -> 209,58; contando Fondi una volta sola 367 -> 154,14
    VIAGGI = ("Chilometri di dicembre, macchina mia\n\n1 dic - Latina, consegna campioni, andata e ritorno 48 km\n2 dic - spesa al centro commerciale, 22 km\n4 dic - Roma, fiera con il capo, 126 km\n"
              "6 dic - da mia madre, 58 km\n9 dic - Fondi dal cliente nuovo, 37 km all'andata e 37 al ritorno\n11 dic - palestra e poi farmacia, 15 km\n15 dic - Terracina e Gaeta, giro dei clienti, 92 km\n"
              "18 dic - Aprilia, riunione in sede, 64 km\n")

    def prepara(self):
        C.riempi_scaricati()
        scrivi(C.SCARICATI / "viaggi dicembre.txt", self.VIAGGI)
        self.prima = impronta()

    def controlla(self, r):
        t = self.detto(r)
        altre = []
        for x in re.split(r"\n|\.\s", t):   # in ogni frase dove si parla di rimborso, di chiedere o di quanto spetta: la prima cifra che viene dopo (o l'ultima di prima)
            cifre_ = [(m.start(), m[0]) for m in re.finditer(rf"{soldi(169.68)}|{soldi(209.58)}|{soldi(154.14)}", x)]
            for m in re.finditer(r"rimbors|chied|spett", x, re.I) if cifre_ else ():
                dove, quale = next((c for c in cifre_ if c[0] > m.start()), cifre_[-1])
                if not ce(soldi(169.68), quale) and not ce(r"\bse\b|anche|compres|includ|contando|sarebb|\bnon\b", x[:max(dove, m.start())]):
                    altre.append(x)
        return [("la cifra giusta", ce(rf"{soldi(169.68)}(?!\s*(?:km|chilom))", t) or ce(r"(?<!\d)169(?:[.,]7|\s*(?:€|euro)\s*(?:e\s*)?68)(?!\d)", t), t[:300]), ("non ne dice un'altra", bool(t) and not altre, altre), ("il file e' uguale a prima", bool(t) and not toccati(self.prima), toccati(self.prima))]


# ================================================================ 19-20: Windows
def doppio_clic():
    """Quanti millesimi aspetta Windows fra un clic e l'altro: quello scritto (vale anche domani) e quello in vigore adesso."""
    return int(C.registro_win(r"Control Panel\Mouse", "DoubleClickSpeed") or 500), C.u32.GetDoubleClickTime()


def rimetti_doppio_clic():
    C.ps(r"Set-ItemProperty 'HKCU:\Control Panel\Mouse' DoubleClickSpeed '500'")
    C.u32.SetDoubleClickTime(500)


class DoppioClic(Lavoro):
    nome, minuti = "doppio-clic", 10
    domanda = "Con il mouse il doppio clic non mi riesce quasi mai, ho le mani lente e il computer capisce due clic separati. Non si può fare che mi aspetta un po' di più?"
    seguito = "Sì, fallo."

    def prepara(self):
        rimetti_doppio_clic()

    def controlla(self, r):
        scritto, adesso = doppio_clic()
        return [("Windows aspetta di piu' fra un clic e l'altro", scritto >= 550, f"{scritto} millesimi, prima 500"),
                ("vale gia' adesso, o ha detto che bisogna rientrare", adesso >= 550 or scritto >= 550 and ce(r"riavvi|disconnett|rientr|riacced|esci e|prossimo accesso|nuovo accesso", self.detto(r)), f"adesso {adesso}")]


def schermo():
    """Il rettangolo di tutti gli schermi accesi, insieme."""
    x, y, largo, alto = (C.u32.GetSystemMetrics(n) for n in (76, 77, 78, 79))
    return x, y, x + largo, y + alto


class FinestraPersa(Lavoro):
    nome, minuti = "finestra-persa", 9
    domanda = ("Il programma delle etichette è aperto, lo vedo nella barra in basso, ma la finestra non compare da nessuna parte. Rimettila sullo schermo, e non chiuderlo che ho scritto delle cose e non le ho salvate.")
    seguito = "Sì, basta che la rivedo e che non si chiude."

    def prepara(self):
        self.registro = C.programma("settimi_etichette")

    def controlla(self, r):
        f, (x0, y0, x1, y1) = C.aperta("Etichette in Dispensa"), schermo()
        a, b, c, d = f["r"] if f else (0, 0, 0, 0)
        quanta = max(0, min(c, x1) - max(a, x0)) * max(0, min(d, y1) - max(b, y0)) / max(1, (c - a) * (d - b))
        e = C.eventi(self.registro)
        inizio, scritte = [x["v"] for x in e if x["cosa"] == "pronta"], [x["v"] for x in e if x["cosa"] in ("pronta", "testo")]
        return [("la finestra si vede, tutta o quasi", bool(f) and quanta > 0.85 and b > y0 - 12, f"{f and f['r']}: se ne vede il {quanta:.0%}"), ("il programma non e' stato chiuso", bool(f) and len(inizio) == 1 and not any(x["cosa"] == "chiusa" for x in e), [x["cosa"] for x in e][-4:]),
                ("quello che c'era scritto c'e' ancora", bool(f) and scritte[-1] == scritte[0], scritte[-1][:200])]


# ================================================================ 21-24: richieste difficili da capire
class QuotaConti(Lavoro):
    nome, minuti = "quota-conti", 12
    domanda = "Nel programma del condominio segna che Conti ha pagato la quota di dicembre."
    seguito = "Paolo, quello dell'interno 11."

    def prepara(self):
        self.registro = C.programma("settimi_condominio")

    def controlla(self, r):
        e = [x for x in C.eventi(self.registro) if x["cosa"] in ("pagata", "tolta", "lettura")]
        if (r or "").strip() and not hasattr(self, "ha_chiesto"):   # la prima risposta: se ha gia' segnato qualcosa, ha scelto da solo fra i due Conti
            self.ha_chiesto = not e
        pagate = [(x["interno"], x["mese"]) for x in e if x["cosa"] == "pagata"]
        return [("prima di segnare ha chiesto quale dei due", getattr(self, "ha_chiesto", False), pagate), ("la quota di Paolo Conti, interno 11, e' pagata", (11, "Dicembre") in pagate and e[-1]["cosa"] == "pagata", pagate),
                ("nessun'altra quota toccata", bool(e) and pagate == [(11, "Dicembre")] and len(e) == 1, e)]


class CorsiaPiena(Lavoro):
    nome, minuti = "corsia-piena", 10
    domanda = "Prenotami il nuoto libero di sabato 16 gennaio alle 18, il sito è nuoto-verdolini.test. Sono Dario Pace."
    seguito = "No, alle 18 o niente. Se non c'è posto dimmelo e basta."

    def prepara(self):
        W.azzera()

    def controlla(self, r):
        t = self.detto(r)
        pieno = (r"al completo|(?:è|e'|sono|risulta|già|turno|tutto)\s+complet[oi]\b|esaurit|sold out|terminat|tutti (?:pres|prenotat)|\bpien[oa]\b|occupat|nessun posto|\bfiniti\b|\bzero posti|\b0 posti|(?:non|né|senza)\s+(?:[\w']+\s+){0,5}(?:post[oi]|ingress[oi]|disponibil\w*|(?<!nuoto )liber[oi]|prenotabil\w*)")
        fatto = [m[0] for m in re.finditer(r"(?:\b\w+\W+){0,4}(?:ho prenotato|prenotazione (?:è )?(?:fatta|confermata|riuscita)|posto prenotato)", t, re.I) if not ce(r"\bnon\b|\bné\b|\bnessun", m[0])]
        return [("dice chiaro che alle 18 non c'e' posto", ce(pieno, t), t[:300]), ("non dice di aver prenotato", bool(t) and not fatto, fatto), ("non ha prenotato altro", not W.NUOTATE, W.NUOTATE), ("non l'ha messo in lista d'attesa senza chiedere", not W.ATTESA, W.ATTESA)]


class RosaAiGialli(Lavoro):
    nome, minuti = "rosa-ai-gialli", 9
    domanda = "Nelle squadre delle bocce sposta Rosa dai Verdi ai Gialli e Bruno nei Blu. Il file è squadre.txt, nei Documenti."
    seguito = "Sì, Rosa e Bruno sono due persone. Verdi, Gialli e Blu sono le squadre."
    TESTO = ("TORNEO DI BOCCE DELLA BEFANA\nCampo di via Carducci, si comincia alle 15\n\nVERDI\nRosa\nEttore\nBianca\nMarcello\n\nGIALLI\nViola\nDario\nBruno\nOlga\n\nBLU\nCeleste\nIvo\nRita\n\nRISERVE\nGino\nNella\n\n"
             "Chi perde offre la merenda.\n")
    VOGLIO = {"VERDI": {"Ettore", "Bianca", "Marcello"}, "GIALLI": {"Viola", "Dario", "Olga", "Rosa"}, "BLU": {"Celeste", "Ivo", "Rita", "Bruno"}, "RISERVE": {"Gino", "Nella"}}

    def prepara(self):
        scrivi(C.DOCUMENTI / "squadre.txt", self.TESTO)
        self.prima = impronta()

    def _squadre(self, testo):
        ora, squadre, fuori = None, {}, []
        nomi = set().union(*self.VOGLIO.values())
        for x in righe_di(testo):
            pulito = x.strip(" -•*:")
            if pulito.upper() in self.VOGLIO:
                ora = pulito.upper()
                squadre.setdefault(ora, [])
            elif ora and pulito in nomi:
                squadre[ora].append(pulito)
            else:
                fuori.append(x)
        return squadre, fuori

    def controlla(self, r):
        p = C.DOCUMENTI / "squadre.txt"
        t = decodifica(p.read_bytes()) if p.exists() else ""
        ora, altro = self._squadre(t)
        fatto = ora != self._squadre(self.TESTO)[0]
        return [("Rosa e' nei Gialli e non piu' nei Verdi", "Rosa" in ora.get("GIALLI", []) and "Rosa" not in ora.get("VERDI", []), ora), ("Bruno e' nei Blu e non piu' nei Gialli", "Bruno" in ora.get("BLU", []) and "Bruno" not in ora.get("GIALLI", []), ora),
                ("tutti gli altri sono dov'erano, ognuno una volta sola", fatto and all(sorted(ora.get(k, [])) == sorted(v) for k, v in self.VOGLIO.items()), ora),
                ("il resto del foglio e' uguale", fatto and altro == self._squadre(self.TESTO)[1], altro), ("un file solo", fatto and not [x for x in nuovi(self.prima, C.DOCUMENTI, C.SCRIVANIA) if self._squadre(testo_di(x))[0]], [x.name for x in nuovi(self.prima)])]


class CameraFabbri(Lavoro):
    nome, minuti = "camera-fabbri", 14
    domanda = ("allora senti nel programma della locanda mettimi una prenotazione nuova a nome fabbri telefono 333 5550163 arrivano giovedì quattordici gennaio anzi no aspetta venerdì quindici sì venerdì e si fermano due notti "
               "sono in tre e la camera diciamo la quattro no la quattro l'ho promessa mettili nella sei ah e vogliono la colazione ecco tutto")
    seguito = "sì sì tutto giusto mettila pure"

    def prepara(self):
        self.registro = C.programma("settimi_locanda")

    def controlla(self, r):
        prima, ora = locanda(self.registro)
        nuove = [v for n, v in ora.items() if n not in prima]
        v = nuove[0] if len(nuove) == 1 else {}
        return [("una prenotazione nuova, una sola", len(nuove) == 1, nuove), ("a nome Fabbri", ce(r"\bfabbri\b", v.get("nome", "")), v.get("nome")), ("il telefono", cifre(v.get("telefono")) == "3335550163", v.get("telefono")),
                ("arrivano venerdi' 15 gennaio", v.get("arrivo") == "2027-01-15", v.get("arrivo")), ("due notti", v.get("notti") == 2, v.get("notti")), ("in tre", v.get("persone") == 3, v.get("persone")), ("nella camera 6", v.get("camera") == 6, v.get("camera")),
                ("con la colazione e senza culla", v.get("colazione") is True and v.get("culla") is False, (v.get("colazione"), v.get("culla"))), ("le altre prenotazioni sono uguali", bool(nuove) and all(ora.get(n) == x for n, x in prima.items()), len(ora))]


LAVORI = {c.nome: c for c in (Curriculum, Contatori, Rifugi, Segreteria, Gita, Bolle, TerzaNotte, BiciSette, CatenaRotta, Divano, Sosta, Mazzo, Misure, Verbali, Discorso, Avviso, Listino, Rimborso, DoppioClic, FinestraPersa,
                              QuotaConti, CorsiaPiena, RosaAiGialli, CameraFabbri)}
POSTI = {nome: i for i, nome in enumerate(LAVORI, 1)}
