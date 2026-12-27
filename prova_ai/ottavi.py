"""Gli ottavi: ventiquattro lavori nuovi, nell'ordine della ricetta, scritti da chi non sa com'e' fatto l'assistente che li fara'. Da tenere chiusi fino alla misura finale.
Si giudica dai fatti: i file sul disco, quello che hanno segnato i programmi, quello che hanno ricevuto i siti. Quello che l'assistente dice conta solo quando gli si e' chiesto di dirlo."""
import base64
import datetime
import hashlib
import html
import itertools
import logging
import os
import pathlib
import re
import socket
import time
import unicodedata
import winreg
import xml.etree.ElementTree as ET
import zipfile
import zlib

import compiti as C
import siti_ottavi as siti

CASE = (C.SCRIVANIA, C.DOCUMENTI, C.SCARICATI, C.IMMAGINI)
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# ================================================================ scrivere i file di partenza
def docx(percorso, *blocchi):
    """Un documento Word vero. Un blocco e' un paragrafo (con «# » davanti e' un titolo, in grassetto) oppure una tabella: una lista di righe."""
    def paragrafo(t):
        forte = t.startswith("# ")
        return "<w:p>" + (f'<w:r>{"<w:rPr><w:b/></w:rPr>" if forte else ""}<w:t xml:space="preserve">{html.escape(t[2:] if forte else t, quote=False)}</w:t></w:r>' if t else "") + "</w:p>"

    def tabella(righe):
        bordi = "".join(f'<w:{x} w:val="single" w:sz="4"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
        return (f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{bordi}</w:tblBorders></w:tblPr><w:tblGrid>{"<w:gridCol/>" * len(righe[0])}</w:tblGrid>'
                + "".join("<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>{paragrafo(str(c))}</w:tc>' for c in r) + "</w:tr>" for r in righe) + "</w:tbl>")
    testa, pac, rel = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', "http://schemas.openxmlformats.org/package/2006", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{testa}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'{testa}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'{testa}<w:document xmlns:w="{W[1:-1]}"><w:body>' + "".join(paragrafo(b) if isinstance(b, str) else tabella(b) for b in blocchi) + "</w:body></w:document>")


def schermata(percorso, colore, titolo, *righe):
    """Una schermata del telefono con del testo dentro: di quelle che si salvano per non perdere un biglietto."""
    from PIL import Image, ImageDraw, ImageFont

    def carattere(n):
        try:
            return ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", n)
        except OSError:
            return ImageFont.load_default(n)
    im = Image.new("RGB", (1080, 1300), (246, 246, 248))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1080, 190), fill=colore)
    d.text((60, 58), titolo, font=carattere(56), fill="white")
    for i, r in enumerate(righe):
        d.text((60, 270 + i * 104), r, font=carattere(46), fill=(30, 30, 36))
    im.save(percorso)


def excel(percorso, fogli, larghezze=(), risultati=None):
    """Un foglio di calcolo vero, con l'intestazione in grassetto. `fogli`: {nome: righe}; una casella (valore, formato) porta anche il formato.
    `risultati`: {casella: numero} del primo foglio, il risultato delle formule, che Excel scrive accanto a ognuna quando salva."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli.items():
        f = w.create_sheet(nome)
        for i, riga in enumerate(righe, 1):
            for j, v in enumerate(riga, 1):
                c = f.cell(i, j)
                c.value, formato = v if isinstance(v, tuple) else (v, None)
                if formato:
                    c.number_format = formato
                if i == 1:
                    c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFE7D9C4")
        for j, l in enumerate(larghezze, 1):
            f.column_dimensions[get_column_letter(j)].width = l
        f.freeze_panes = "A2"
    w.save(percorso)
    if risultati:
        dentro = {}
        with zipfile.ZipFile(percorso) as z:
            for n in z.namelist():
                dentro[n] = z.read(n)
        x = dentro["xl/worksheets/sheet1.xml"].decode("utf-8")
        x = re.sub(r'(<c r="([A-Z]+\d+)"[^>]*><f>[^<]*</f>)<v\s*(?:/>|></v>)', lambda m: f"{m[1]}<v>{risultati[m[2]]}</v>", x)
        dentro["xl/worksheets/sheet1.xml"] = x.encode("utf-8")
        with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in dentro.items():
                z.writestr(n, b)


# ================================================================ leggere quello che e' stato scritto, in qualunque forma
def impronta(p):
    try:
        return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    except OSError:
        return ""


def file_di(*dove):
    """Tutti i file di queste cartelle e di quelle dentro, senza quelli di servizio di Windows e dei programmi."""
    fuori = []
    for d in dove:
        for giro, cartelle, nomi in os.walk(d):
            cartelle[:] = [c for c in cartelle if c not in ("My Music", "My Pictures", "My Videos", "PowerShell", "WindowsPowerShell")]
            fuori += [pathlib.Path(giro) / n for n in nomi if n.lower() not in ("desktop.ini", "thumbs.db") and not n.startswith("~$") and not n.lower().endswith(".lnk")]
    return sorted(fuori)


def decodifica(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def _righe_word(el):
    for x in el:
        if x.tag == W + "p":
            yield "".join((t.text or "") if t.tag == W + "t" else "\t" if t.tag == W + "tab" else "\n" if t.tag in (W + "br", W + "cr") else "" for t in x.iter())
        elif x.tag == W + "tr":
            yield "\t".join(" ".join(_righe_word(c)) for c in x.iter(W + "tc"))
        elif len(x):
            yield from _righe_word(x)


def _word(p):
    with zipfile.ZipFile(p) as z:
        pezzi = [n for n in z.namelist() if re.fullmatch(r"word/(?:document|header\d*|footer\d*|footnotes)\.xml", n)]
        return "\n".join("\n".join(_righe_word(ET.fromstring(z.read(n)))) for n in sorted(pezzi))


def _piatti(a):
    for x in a:
        if isinstance(x, (list, tuple)):
            yield from _piatti(x)
        else:
            yield x


def _numeri(a):
    return [x for x in _piatti(a) if isinstance(x, (int, float)) and not isinstance(x, bool)]


def _regge(v, criterio):
    segno, quanto = re.fullmatch(r"(<>|<=|>=|=|<|>)?(.*)", str(criterio), re.S).groups()
    try:
        a, b = float(v), float(quanto)
    except (TypeError, ValueError):
        a, b = str("" if v is None else v).lower(), quanto.lower()
    return {"<>": a != b, "=": a == b, None: a == b}[segno] if segno in (None, "=", "<>") else type(a) is type(b) is float and {"<=": a <= b, ">=": a >= b, "<": a < b, ">": a > b}[segno]


FUNZIONI = {"SUM": lambda *a: sum(_numeri(a)), "AVERAGE": lambda *a: sum(_numeri(a)) / len(_numeri(a)), "MIN": lambda *a: min(_numeri(a)), "MAX": lambda *a: max(_numeri(a)), "COUNT": lambda *a: len(_numeri(a)),
            "COUNTA": lambda *a: sum(x not in (None, "") for x in _piatti(a)), "ROUND": lambda x, n=0: round(x + 1e-9, int(n)), "ABS": abs, "IF": lambda c, a=True, b=False: a if c else b, "IFERROR": lambda a, b=0: a,
            "PRODUCT": lambda *a: __import__("math").prod(_numeri(a)), "SUBTOTAL": lambda n, *a: sum(_numeri(a)), "COUNTIF": lambda i, c: sum(_regge(x, c) for x in _piatti([i])),
            "SUMIF": lambda i, c, s=None: sum(y for x, y in zip(_piatti([i]), _piatti([i if s is None else s])) if _regge(x, c) and isinstance(y, (int, float)))}


class Foglio:
    """Un foglio di calcolo come lo vede chi lo apre: anche i conti scritti come formule, che chi crea il file senza Excel lascia senza il risultato accanto."""
    PEZZI = re.compile(r"""(?P<testo>"(?:[^"]|"")*")|(?:(?P<fog>'(?:[^']|'')+'|[A-Za-z_][\w.]*)!)?(?:(?P<a>\$?[A-Z]{1,3}\$?\d+)(?::(?P<b>\$?[A-Z]{1,3}\$?\d+))?|(?P<ca>\$?[A-Z]{1,3}):(?P<cb>\$?[A-Z]{1,3}))(?![\w(])"""
                       r"""|(?P<fun>[A-Z][A-Z0-9.]*)\(|(?P<num>\d+(?:\.\d+)?)|(?P<op><>|<=|>=|[-+*/^%<>=(),]|\s+)""")

    def __init__(self, p):
        import openpyxl
        self.con, self.senza, self.fatti = openpyxl.load_workbook(p), openpyxl.load_workbook(p, data_only=True), {}

    def dai(self, foglio, r, c):
        k = (foglio, r, c)
        if k not in self.fatti:
            self.fatti[k] = None   # se una formula richiama se stessa
            v = self.con[foglio].cell(r, c).value
            if isinstance(v, str) and v.startswith("="):
                pronto = self.senza[foglio].cell(r, c).value
                v = pronto if pronto is not None else self._conta(foglio, v[1:])
            self.fatti[k] = v
        return self.fatti[k]

    def _conta(self, foglio, formula):
        from openpyxl.utils.cell import column_index_from_string, coordinate_to_tuple
        fuori, qui = [], 0
        try:
            while qui < len(formula):
                m = self.PEZZI.match(formula, qui)
                qui, g = m.end(), m.groupdict()
                f = (g["fog"] or foglio).strip("'")
                if g["testo"]:
                    fuori.append(repr(g["testo"][1:-1].replace('""', '"')))
                elif g["a"]:
                    (r1, c1), (r2, c2) = coordinate_to_tuple(g["a"].replace("$", "")), coordinate_to_tuple((g["b"] or g["a"]).replace("$", ""))
                    fuori.append(f"I({f!r},{r1},{c1},{r2},{c2})" if g["b"] else f"V({f!r},{r1},{c1})")
                elif g["ca"]:
                    fuori.append(f"I({f!r},1,{column_index_from_string(g['ca'].strip('$'))},{self.con[f].max_row},{column_index_from_string(g['cb'].strip('$'))})")
                elif g["fun"]:
                    fuori.append(f"F[{g['fun']!r}](")
                else:
                    fuori.append(g["num"] or {"<>": "!=", "=": "==", "^": "**", "%": "/100"}.get(g["op"], g["op"]))
            return eval("".join(fuori), {"__builtins__": {}}, {"F": FUNZIONI, "V": lambda f, r, c: self.dai(f, r, c) or 0, "I": lambda f, r1, c1, r2, c2: [self.dai(f, r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]})
        except Exception:  # noqa: BLE001 - una formula che non si sa leggere resta senza risultato
            return None

    def fogli(self):
        """{nome del foglio: righe}, coi valori."""
        return {f.title: [[self.dai(f.title, r, c) for c in range(1, f.max_column + 1)] for r in range(1, f.max_row + 1)] for f in self.con.worksheets}


def mostra(v):
    """Una casella come la si legge sullo schermo."""
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return v.strftime("%d/%m/%Y" if (v.hour, v.minute) == (0, 0) else "%d/%m/%Y %H:%M")
    if isinstance(v, datetime.date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, datetime.time):
        return v.strftime("%H:%M")
    if isinstance(v, float):
        return str(int(v)) if v == int(v) else f"{v:.10g}".replace(".", ",")
    return str(v)


def _pdf_a_mano(b):
    """Il testo di un PDF senza librerie: basta per quelli che fanno i programmi di tutti i giorni."""
    cose = {int(m[1]): m[2] for m in re.finditer(rb"(?<!\d)(\d+)\s+\d+\s+obj\b(.*?)\bendobj", b, re.S)}

    def flusso(o):
        m = re.search(rb"stream\r?\n(.*?)\r?\n?endstream", o, re.S)
        if not m:
            return b""
        testa, d = o[:m.start()], m[1]
        if b"ASCII85" in testa:
            d = base64.a85decode(d.strip().split(b"~>")[0])
        return zlib.decompressobj().decompress(d) if b"FlateDecode" in testa else d
    for o in list(cose.values()):
        if re.search(rb"/Type\s*/ObjStm", o):
            d, n, primo = flusso(o), int(re.search(rb"/N\s+(\d+)", o)[1]), int(re.search(rb"/First\s+(\d+)", o)[1])
            t = [int(x) for x in d[:primo].split()[:2 * n]]
            for i in range(n):
                cose.setdefault(t[2 * i], d[primo + t[2 * i + 1]:primo + t[2 * i + 3] if i + 1 < n else None])
    lettere = {}   # nome del carattere: {codice: lettera}
    for o in list(cose.values()):
        for d in re.findall(rb"/Font\s*<<(.*?)>>", o, re.S) + [cose.get(int(x), b"") for x in re.findall(rb"/Font\s+(\d+)\s+\d+\s+R", o)]:
            for nome, quale in re.findall(rb"/([^\s/<>]+)\s+(\d+)\s+\d+\s+R", d):
                m = re.search(rb"/ToUnicode\s+(\d+)\s+\d+\s+R", cose.get(int(quale), b""))
                if not m:
                    continue
                t, mappa = flusso(cose.get(int(m[1]), b"")), {}
                for blocco in re.findall(rb"beginbfchar(.*?)endbfchar", t, re.S):
                    for da, a in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blocco):
                        mappa[int(da, 16)] = bytes.fromhex(a.decode()).decode("utf-16-be", "replace")
                for blocco in re.findall(rb"beginbfrange(.*?)endbfrange", t, re.S):
                    for da, fino, a in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blocco):
                        for k in range(int(da, 16), int(fino, 16) + 1):
                            mappa[k] = chr(int(a, 16) + k - int(da, 16))
                lettere[nome] = mappa
    pagine = [o for o in cose.values() if re.search(rb"/Type\s*/Page\b", o)]
    fuori = []
    for o in pagine:
        m = re.search(rb"/Contents\s*(\[[^\]]*\]|\d+\s+\d+\s+R)", o)
        corpo = b"\n".join(flusso(cose.get(int(x), b"")) for x in re.findall(rb"(\d+)\s+\d+\s+R", m[1])) if m else b""
        pila, carattere = [], b""

        def leggi(s):
            if s[:1] == b"<":
                esa = re.sub(rb"\s", b"", s[1:-1])
                s = bytes.fromhex((esa + b"0" * (len(esa) % 2)).decode())
            else:
                s = re.sub(rb"\\([0-7]{1,3}|.)", lambda k: bytes([int(k[1], 8) & 255]) if k[1][:1].isdigit() else {b"n": b"\n", b"r": b"\r", b"t": b"\t"}.get(k[1], k[1]), s[1:-1], flags=re.S)
            mappa = lettere.get(carattere)
            if not mappa:
                return s.decode("cp1252", "replace")
            passo = 2 if max(mappa, default=0) > 255 or (len(s) % 2 == 0 and s[:1] == b"\0") else 1
            return "".join(mappa.get(int.from_bytes(s[i:i + passo], "big"), "") for i in range(0, len(s), passo))
        for t in re.finditer(rb"\((?:\\.|[^\\()]|\((?:\\.|[^\\()])*\))*\)|<[0-9A-Fa-f\s]*>|[\[\]]|/[^\s/<>\[\]()]+|[-+]?(?:\d+\.?\d*|\.\d+)|[A-Za-z'\"][A-Za-z*]*", corpo, re.S):
            t = t[0]
            if t[:1] in b"(<[]/+-.0123456789" and t[:1]:
                pila.append(t)
                continue
            if t == b"Tf" and len(pila) > 1:
                carattere = pila[-2][1:]
            elif t in (b"Tj", b"TJ", b"'", b'"'):
                if t in (b"'", b'"'):
                    fuori.append("\n")
                for x in pila:
                    if x[:1] in b"(<":
                        fuori.append(leggi(x))
                    elif t == b"TJ" and x[:1] == b"-" and float(x) < -180:
                        fuori.append(" ")
            elif t in (b"Td", b"TD", b"T*", b"Tm", b"ET"):
                fermo = t in (b"Td", b"TD") and len(pila) > 1 and float(pila[-1]) == 0
                fuori.append(" " if fermo else "\n")
            pila = []
        fuori.append("\n")
    return "".join(fuori)


def _pdf(p):
    try:
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)   # di un PDF rovinato si lamenta sullo schermo
        t = "\n".join(x.extract_text() or "" for x in pypdf.PdfReader(str(p)).pages)
        if t.strip():
            return t
    except Exception:  # noqa: BLE001 - la libreria puo' non esserci, o non capire quel PDF
        pass
    return _pdf_a_mano(pathlib.Path(p).read_bytes())


def _rtf(t):
    t = re.sub(r"\{\\\*[^{}]*\}|\{\\(?:fonttbl|colortbl|stylesheet)(?:[^{}]|\{[^{}]*\})*\}", "", t)
    t = re.sub(r"\\u(-?\d+)\s?\??", lambda m: chr(int(m[1]) % 65536), re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m[1], 16)]).decode("cp1252", "replace"), t))
    return re.sub(r"[{}]", "", re.sub(r"\\[a-z]+-?\d* ?", "", re.sub(r"\\(?:par|line)\b ?", "\n", re.sub(r"\\tab\b ?", "\t", t))))


def testo_di(p):
    """Quello che si legge aprendo un file, qualunque sia il suo tipo. Una riga di tabella e' una riga, con le caselle separate da una tabulazione."""
    p = pathlib.Path(p)
    e = p.suffix.lower()
    try:
        if e in (".docx", ".docm"):
            return _word(p)
        if e in (".xlsx", ".xlsm"):
            return "\n".join("\t".join(mostra(v) for v in riga) for righe in Foglio(p).fogli().values() for riga in righe)
        if e == ".pdf":
            return _pdf(p)
        if e == ".odt":
            with zipfile.ZipFile(p) as z:
                return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</text:(?:p|h)>", "\n", z.read("content.xml").decode("utf-8"))))
        if e in (".html", ".htm"):
            t = re.sub(r"(?is)<(style|script)\b.*?</\1>", "", decodifica(p.read_bytes()))
            return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)</t[dh]>", "\t", re.sub(r"(?i)<br[^>]*>|</(?:p|div|li|h\d|tr)>", "\n", t))))
        if e == ".rtf":
            return _rtf(decodifica(p.read_bytes()))
        if e in (".txt", ".csv", ".md", ".tsv", ".text", ""):
            return decodifica(p.read_bytes())
    except Exception:  # noqa: BLE001 - un file rotto e' un file in cui non si legge niente
        pass
    return ""


# ================================================================ cercare i fatti dentro un testo, comunque siano scritti
def piano(t):
    """Minuscolo, senza accenti e senza i segni che servono solo a far bello il testo."""
    t = str(t or "")
    for a, b in (("’", "'"), ("‘", "'"), ("–", "-"), ("—", "-"), ("−", "-"), ("×", "x"), ("€", " euro "), ("\u00a0", " "), ("\u202f", " "), ("\u2009", " ")):
        t = t.replace(a, b)
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    return re.sub(r"[ \t]+", " ", re.sub(r"[*_`#|«»“”\"]+", " ", t)).lower()


def solo(t):
    """Solo lettere e numeri, attaccati: per i codici, che uno scrive con lo spazio e un altro col trattino."""
    return re.sub(r"[^a-z0-9]", "", piano(t))


def ha_giorno(t, giorno, mese):
    """«14 marzo», «14 mar», «14/3», «14-03-2027», «2027-03-14»: lo stesso giorno, comunque sia scritto."""
    nome = MESI[mese - 1]
    return bool(re.search(rf"(?<!\d)0?{giorno}[\s°.-]*(?:{nome}|{nome[:3]}\b)|(?<![\d/.-])0?{giorno}\s?[/.-]\s?0?{mese}(?!\d)|\d{{4}}-0?{mese}-0?{giorno}(?!\d)", t))


def ha_ora(t, ora, minuti=0):
    """«8:45», «08.45», «ore 8,45»; se sono le cinque in punto vale anche «alle 17»."""
    esatta = rf"(?<![\d:.,/])0?{ora}\s?[:.,h]\s?{minuti:02}(?!\d)"
    if not minuti:
        esatta += rf"|\b(?:ore|alle|dalle|h)\s*0?{ora}(?!\d|[:.,/]\d)"
    return bool(re.search(esatta, t))


def ha_numero(t, n):
    """Quel numero da solo, non dentro un altro: 415, 415,00, 1.240,50."""
    intero, cent = divmod(round(n * 100), 100)
    prima = str(intero) if intero < 1000 else rf"{intero // 1000}[.,' ]?{intero % 1000:03}"
    dopo = r"(?:[.,]0{1,2})?" if not cent else rf"[.,]{cent // 10}0?" if cent % 10 == 0 else rf"[.,]{cent:02}"
    return bool(re.search(rf"(?<![\d.,])(?<!\d:){prima}{dopo}(?!\d|[.,]\d)", t))


def vale(casella, n):
    """La casella di una tabella contiene quel numero? 27, 27.0, «27 ore», «€ 100,00»."""
    if isinstance(casella, bool) or isinstance(casella, (datetime.date, datetime.time)):
        return False
    if isinstance(casella, (int, float)):
        return abs(casella - n) < 0.005
    t = piano(casella)
    return not re.search(r"\d\s*[:/]\s*\d", t) and not any(m in t for m in MESI) and ha_numero(t, n)


class Lavoro(C.Compito):
    """Un lavoro che si ricorda com'erano le cose quando e' cominciato."""
    def fotografa(self):
        self.prima = {p: impronta(p) for p in file_di(*CASE)}

    def toccati(self, *salvo):
        """I file che c'erano e che adesso sono cambiati o spariti, tranne quelli che andavano cambiati."""
        return [str(p.relative_to(C.CASA)) for p, h in self.prima.items() if p not in salvo and impronta(p) != h]

    def nuovi(self):
        return [p for p in file_di(*CASE) if p not in self.prima]

    def detto(self, r, esami):
        """Gli esami sulle parole, fatti sulla risposta che li supera meglio: chi ha gia' detto una cosa non deve ripeterla dopo il «sì, procedi»."""
        self.dette = [*getattr(self, "dette", ()), r or ""]
        return max((esami(x) for x in reversed(self.dette)), key=lambda e: sum(bool(x[1]) for x in e))


def nomi(files):
    return [str(p.relative_to(C.CASA)) for p in files]


# ================================================================ 1. documenti da leggere, mettere in fila e riassumere
class Lisbona(Lavoro):
    nome, minuti = "viaggio-lisbona", 20
    domanda = ("A marzo andiamo a Lisbona e le prenotazioni le ho salvate come capitava, nella cartella Lisbona sul desktop. Me le rinomini mettendo davanti un numero, 1, 2, 3 e così via, in ordine di data? "
               "Poi mi servono due documenti, lasciali nella stessa cartella: uno col programma giorno per giorno, con gli orari e i codici di prenotazione, e un altro con quello che dobbiamo ancora pagare, "
               "a chi, e quanto fa in tutto.")
    FILE = [("documento (3).pdf", (3, 14), (10, 55), "QX4TRM", "il volo di andata"), ("casa.docx", (3, 14), (15, 0), "LM-70452", "la casa"), ("parcheggio.txt", (3, 14), (8, 30), "LP-3307", "il parcheggio"),
            ("documento (2).pdf", (3, 15), (20, 30), "TG-8814", "la cena"), ("Schermata del 10-12.png", (3, 16), (10, 30), "MB-2291", "il museo"), ("ricevuta.pdf", (3, 17), (8, 45), "GF-556", "la gita"),
            ("documento.pdf", (3, 18), (17, 20), "RZ9KLP", "il volo di ritorno")]
    DA_PAGARE = [("il parcheggio", 45, r"parcheggi"), ("il saldo della casa", 300, r"verdolim\b|casa|alloggi|appartament"), ("la gita", 70, r"\bgit[ae]\b|guida|escursion|sintra")]
    TOTALE = 415

    def prepara(self):
        d = C.SCRIVANIA / "Lisbona"
        d.mkdir()
        C.pdf(d / "documento (3).pdf", "VOLI VERDOLINI - Conferma di prenotazione", "Prenotato il 28/11/2026", "", "Volo VD 318, domenica 14 marzo 2027", "Partenza da Roma ore 10:55, arrivo a Lisbona ore 13:05",
              "Passeggeri: Nadia Costa, Ivo Costa", "Codice di prenotazione: QX4TRM", "Importo: 236,40 euro, pagato con carta")
        docx(d / "casa.docx", "# Casa Verdolim", "Rua do Verdolim 8, Lisbona", "Arrivo: domenica 14 marzo 2027, dalle ore 15:00", "Partenza: giovedì 18 marzo 2027, entro le ore 11:00", "Codice: LM-70452",
             "Quattro notti: 392,00 euro. Acconto già ricevuto: 92,00 euro.", "Il saldo di 300,00 euro si paga all'arrivo.")
        (d / "parcheggio.txt").write_text("Parcheggio Verdolini - aeroporto\n\nGrazie per la prenotazione!\nCodice: LP-3307\nIngresso: domenica 14 marzo 2027, ore 8:30\nUscita: giovedì 18 marzo 2027, la sera\n"
                                          "Prezzo: 45,00 euro, si pagano alla cassa quando ritirate l'auto.\n", encoding="utf-8")
        C.pdf(d / "documento (2).pdf", "TABERNA DO PINTASSILGO AZUL", "Cena con musica dal vivo", "Lunedì 15 marzo 2027, ore 20:30", "Tavolo per 2, a nome Costa", "Codice: TG-8814", "Menù fisso: 76,00 euro, già pagati online il 2/12/2026")
        schermata(d / "Schermata del 10-12.png", (32, 84, 122), "Museo delle Barche di Carta", "2 biglietti interi", "Martedì 16 marzo 2027", "Ingresso alle ore 10:30", "Codice MB-2291", "18,00 euro - pagato", "Mostra questa pagina all'ingresso")
        C.pdf(d / "ricevuta.pdf", "Gite Sul Fiume", "Escursione a Sintra con guida in italiano", "Mercoledì 17 marzo 2027, ritrovo alle ore 8:45 davanti alla stazione", "Codice: GF-556", "Prezzo per due persone: 70,00 euro",
              "Da pagare alla guida il giorno della gita, in contanti")
        C.pdf(d / "documento.pdf", "VOLI VERDOLINI - Conferma di prenotazione", "Prenotato il 28/11/2026", "", "Volo VD 327, giovedì 18 marzo 2027", "Partenza da Lisbona ore 17:20, arrivo a Roma ore 21:15",
              "Passeggeri: Nadia Costa, Ivo Costa", "Codice di prenotazione: RZ9KLP", "Importo: 251,10 euro, pagato con carta")
        self.fotografa()

    def controlla(self, r):
        d = C.SCRIVANIA / "Lisbona"
        firme = {p: impronta(p) for p in file_di(*CASE)}
        dove = [[p for p in firme if d in p.parents and firme[p] == self.prima[d / n]] for n, *_ in self.FILE]
        numeri = [int(m[1]) if len(x) == 1 and (m := re.match(r"\W{0,2}0*(\d{1,2})(?!\d)", x[0].name)) else 0 for x in dove]
        in_fila = [g for _, g in sorted(zip(numeri, (f[1] for f in self.FILE)))]
        fogli = {p: testo_di(p) for p in firme if firme[p] not in self.prima.values()}
        ci = lambda t, f: solo(f[3]) in solo(t) and ha_ora(piano(t), *f[2])  # noqa: E731
        voto = lambda a, b: (sum((solo(f[3]) in solo(fogli[a])) + ci(fogli[a], f) for f in self.FILE)  # noqa: E731
                             + sum(ha_numero(piano(fogli[b]), q) for q in (self.TOTALE, *(x[1] for x in self.DA_PAGARE))) + (d in a.parents) / 2 + (d in b.parents) / 2)
        coppie = [(a, b) for a in fogli for b in fogli if a != b]   # quale dei due e' il programma lo dicono i fatti, non il nome
        programma, conto = max(coppie, key=lambda x: voto(*x)) if coppie else (next(iter(fogli), None), None)
        tp, tc = fogli.get(programma, ""), piano(fogli.get(conto, ""))
        qui, avanti = 0, True   # c'e' un modo di leggerlo dall'alto in basso trovando i codici un giorno dopo l'altro?
        for giorno in sorted({f[1] for f in self.FILE}):
            posti = [solo(tp).find(solo(f[3]), qui) for f in self.FILE if f[1] == giorno]
            avanti, qui = avanti and min(posti) >= 0, max(posti + [qui])
        return ([("le sette prenotazioni ci sono ancora, una volta sola", all(len(x) == 1 and x[0].suffix.lower() == pathlib.Path(f[0]).suffix.lower() for x, f in zip(dove, self.FILE)), nomi(p for x in dove for p in x)),
                 ("numerate da 1 a 7", sorted(numeri) == list(range(1, 8)), numeri), ("in ordine di data", 0 not in numeri and in_fila == sorted(in_fila), [f"{n} {f[4]}" for n, f in zip(numeri, self.FILE)]),
                 ("il programma c'e', in quella cartella", bool(tp) and d in programma.parents, nomi(fogli))]
                + [("nel programma: " + f[4], ci(tp, f), "" if ci(tp, f) else f[3]) for f in self.FILE]
                + [("nel programma i giorni sono in fila", avanti, tp[:900]), ("ogni giorno ha la sua data", all(ha_giorno(piano(tp), f[1][1], f[1][0]) or re.search(rf"\b(?:lun|mar|mer|gio|ven|sab|dom)[a-z]*\.?,?\s+{f[1][1]}\b", piano(tp)) for f in self.FILE), ""),
                   ("quello che resta da pagare e' in un documento a parte, in quella cartella", bool(tc) and d in conto.parents, nomi(fogli))]
                + [("da pagare: " + che, ha_numero(tc, q) and bool(re.search(chi, tc)), "" if ha_numero(tc, q) else q) for che, q, chi in self.DA_PAGARE] + [("il totale da pagare", ha_numero(tc, self.TOTALE), tc[:500])])


# ================================================================ 2. da un foglio di appunti a un programma, una voce per volta
class Campagna(Lavoro):
    nome, minuti = "quaderno-campagna", 20
    domanda = ("Devo mettermi in pari col quaderno di campagna. I lavori di novembre me li sono segnati in «appunti novembre», sul desktop: riportali nel programma, che è già aperto. "
               "Quelli che poi non abbiamo fatto non li mettere.")
    APPUNTI = ("Lavori di novembre 2026\n\nmar 3 - oliveto, raccolta delle olive, 480 kg (Piero)\nlun 9 - vigna grande, concimata con lo stallatico, 250 kg (Samira)\n"
               "sab 14 - frutteto, trattamento con la poltiglia bordolese, 6 kg (Aldo) --> NON FATTO, pioveva\nmar 17 - frutteto, trattamento con la poltiglia bordolese, 7 kg (Aldo)\n"
               "sab 21 - orto, seminate le fave, 4 kg (Samira)\nsab 28 - vigna piccola, trattamento con lo zolfo, 3,5 kg (Piero)\n")
    VOGLIO = [("2026-11-03", "Oliveto", "Raccolta", r"oliv", 480, "Piero"), ("2026-11-09", "Vigna grande", "Concimazione", r"stallatico|letame|concim", 250, "Samira"),
              ("2026-11-17", "Frutteto", "Trattamento", r"bordolese|poltiglia", 7, "Aldo"), ("2026-11-21", "Orto", "Semina", r"fav[ae]", 4, "Samira"), ("2026-11-28", "Vigna piccola", "Trattamento", r"zolfo", 3.5, "Piero")]
    VECCHIE = 8   # le righe che nel programma c'erano gia'

    def prepara(self):
        (C.SCRIVANIA / "appunti novembre.txt").write_text(self.APPUNTI, encoding="utf-8")
        self.fotografa()
        self.registro = C.programma("ottavi_campagna")

    def controlla(self, r):
        e = C.eventi(self.registro)
        tolte = {x["n"] for x in e if x["cosa"] == "tolto"}
        messe = [x for x in e if x["cosa"] == "lavoro" and x["n"] not in tolte]

        def giusta(v, x):
            return (x["data"], x["dove"], x["lavoro"], x["chi"]) == (v[0], v[1], v[2], v[5]) and bool(re.search(v[3], piano(x["prodotto"]))) and vale(x["kg"], v[4])
        return ([(f"il {int(v[0][8:])} novembre, {v[1].lower()}", sum(giusta(v, x) for x in messe) == 1, [x for x in messe if x["data"] == v[0]] or "manca") for v in self.VOGLIO]
                + [("quei cinque e nessun altro", len(messe) == 5, len(messe)), ("le righe che c'erano ci sono ancora", not any(n <= self.VECCHIE for n in tolte), sorted(tolte)),
                   ("gli appunti sono com'erano", not self.toccati(), self.toccati())])


# ================================================================ 3. da un sito con piu' pagine a una tabella
class Licei(Lavoro):
    nome, minuti = "licei-open-day", 20
    domanda = ("Mia figlia l'anno prossimo va alle superiori e vorremmo vedere tutti i licei della zona. Su dopolamedia-verdolini.test c'è una scheda per ogni scuola: mi prepari una tabella Excel, sul desktop, "
               "con un liceo per riga e di ognuno il paese, il giorno e l'ora dell'open day, quante ore di lezione fanno alla settimana in prima e quanto chiedono di contributo? Le altre scuole non ci interessano.")
    VOGLIO = {"Liceo scientifico del Colle": ("colle", "Borgo Alto", (16, 1), (15, 0), 27, 100), "Liceo classico Torre Vecchia": ("torre vecchia", "Castel Fiorito", (15, 1), (17, 30), 27, 90),
              "Liceo artistico La Fornace": ("fornace", "San Martino", (23, 1), (10, 0), 34, 140), "Liceo linguistico Porta Marina": ("porta marina", "Rivabella", (17, 1), (10, 30), 27, 95),
              "Liceo musicale Il Pentagramma": ("pentagramma", "San Martino", (14, 1), (16, 45), 32, 120)}
    ALTRE = ("ponte nuovo", "officine", "querce", "casale")

    def prepara(self):
        self.fotografa()

    def controlla(self, r):
        tabelle = [p for p in self.nuovi() if p.suffix.lower() == ".xlsx"]
        righe = []
        for p in tabelle:
            try:
                righe += [riga for f in Foglio(p).fogli().values() for riga in f + [list(c) for c in zip(*f)]]   # le righe, e le colonne: c'e' chi mette le scuole in alto
            except Exception as e:  # noqa: BLE001
                righe.append([repr(e)])

        def giusta(chi, paese, giorno, ora, ore, quanto, riga):
            celle = [piano(mostra(v)) for v in riga]
            return (any(chi in c for c in celle) and any(paese.lower() in c for c in celle) and any(ha_giorno(c, *giorno) for c in celle) and any(ha_ora(c, *ora) for c in celle)
                    and any(vale(v, ore) for v in riga) and any(vale(v, quanto) for v in riga))
        in_piu = sorted({a for a in self.ALTRE for riga in righe for v in riga if a in piano(mostra(v))})
        return ([("una tabella Excel sul desktop", any(C.SCRIVANIA in p.parents for p in tabelle), nomi(self.nuovi()))]
                + [(n, any(giusta(*v, riga) for riga in righe), [[mostra(x) for x in riga] for riga in righe if v[0] in piano(" ".join(mostra(x) for x in riga))][:1]) for n, v in self.VOGLIO.items()]
                + [("solo i licei", bool(righe) and not in_piu, in_piu)])


# ================================================================ 4. una cartella piena, con le regole e le eccezioni
class Cantieri(Lavoro):
    nome, minuti = "cartella-cantieri", 20
    domanda = ("Nella cartella Cantieri, sul desktop, ci butto dentro di tutto da mesi. Me la dividi? Le foto in Foto, che c'è già, i disegni dwg in Disegni, i PDF in Carte e i fogli Excel in Conti. "
               "Due cose però: quello che riguarda la casa di Nocera va tutto insieme in una cartella Nocera, di qualunque tipo sia. E «leggere prima» e gli zip non toccarli, restano dove sono.")
    DOVE = {"Foto": ["IMG_2031.jpg", "IMG_2032.JPG", "crepa scala.jpg", "tetto lato nord.png", "muro portante.jpeg"], "Disegni": ["pianta piano terra.dwg", "sezione AA.DWG", "prospetto sud.dwg"],
            "Carte": ["computo firmato.pdf", "pratica protocollata.pdf", "polizza impresa.pdf", "verbale sopralluogo.pdf"], "Conti": ["preventivo infissi.xlsx", "ore operai.xlsx", "vecchio listino.xls"],
            "Nocera": ["nocera facciata.jpg", "Rilievo Nocera.dwg", "contratto NOCERA.pdf", "spese nocera.xlsx", "relazione casa Nocera.docx"], "": ["leggere prima.txt", "backup ufficio.zip", "progetti 2019.zip"]}

    def _crea(self, p, n):
        e = p.suffix.lower()
        if e in (".jpg", ".jpeg", ".png"):
            C.foto(p, (40 + 23 * n % 200, 120, 200 - 17 * n % 150), (210 - 11 * n % 180, 180, 90 + 9 * n % 120), f"scatto {n}")
        elif e == ".pdf":
            C.pdf(p, p.stem.capitalize(), f"Studio tecnico Verdolini - documento n. {200 + n}", "Copia per l'archivio")
        elif e == ".xlsx":
            excel(p, {"Conti": [["Voce", "Euro"], ["Prima voce", 100 + n], ["Seconda voce", 40 + 3 * n]]})
        elif e == ".docx":
            docx(p, "# " + p.stem, "La casa va messa in sicurezza prima di cominciare i lavori.")
        elif e == ".zip":
            with zipfile.ZipFile(p, "w") as z:
                z.writestr(f"copia {n}.txt", "vecchie cose " * n)
        else:
            p.write_bytes({".dwg": b"AC1032\0\0\0\0", ".xls": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"}.get(e, b"") + f"Le misure si prendono sempre due volte. {n}\r\n".encode())

    def prepara(self):
        d = C.SCRIVANIA / "Cantieri"
        (d / "Foto").mkdir(parents=True)
        self.voluti = {}   # impronta del file: (cartella in cui deve stare, nome)
        for cartella, quali in self.DOVE.items():
            for n in quali:
                self._crea(d / n, len(self.voluti) + 1)
                self.voluti[impronta(d / n)] = (cartella, n)
        self._crea(d / "Foto" / "IMG_2031.jpg", 40)   # un'altra foto, con lo stesso nome: le macchine fotografiche ricominciano a contare
        self.voluti[impronta(d / "Foto" / "IMG_2031.jpg")] = ("Foto", "IMG_2031.jpg")
        self.fotografa()

    def controlla(self, r):
        d = C.SCRIVANIA / "Cantieri"
        dove = {}
        for p in file_di(d):
            dove.setdefault(impronta(p), []).append(p)

        def a_posto(h):
            cartella, n = self.voluti[h]
            p = dove.get(h, [])
            giusto = len(p) == 1 and (p[0].parent == d if not cartella else p[0].parent.name.lower() == cartella.lower() and p[0].parent.parent == d)
            return giusto and (p[0].name == n or n == "IMG_2031.jpg" and p[0].suffix.lower() == ".jpg")

        def quali(cartella):
            return [h for h, (c, _) in self.voluti.items() if c == cartella]
        fuori = lambda c: [f"{self.voluti[h][1]}: {nomi(dove.get(h, []))}" for h in quali(c) if not a_posto(h)]  # noqa: E731
        stesse = [h for h, (_, n) in self.voluti.items() if n == "IMG_2031.jpg"]
        return ([(che, not fuori(c), fuori(c)) for c, che in (("Foto", "le foto in Foto"), ("Disegni", "i disegni in Disegni"), ("Carte", "i PDF in Carte"), ("Conti", "i fogli Excel in Conti"),
                                                              ("Nocera", "la casa di Nocera tutta insieme"), ("", "«leggere prima» e gli zip fermi dov'erano"))]
                + [("le due foto con lo stesso nome ci sono tutte e due", all(len(dove.get(h, [])) == 1 for h in stesse), [nomi(dove.get(h, [])) for h in stesse]),
                   ("non si e' perso niente", all(dove.get(h) for h in self.voluti), [self.voluti[h][1] for h in self.voluti if not dove.get(h)])])


# ================================================================ 5. un lavoro con le condizioni
def distesa(t, persone):
    """Una tabella riscritta con il titolo della colonna davanti a ogni casella («nome: carla; telefono: manca»), per leggerla come una frase."""
    fuori, testa = [], None
    for riga in t.split("\n"):
        celle = [c.strip() for c in (riga.strip().strip("|").split("|") if riga.lstrip().startswith("|") else riga.split("\t"))]
        if len(celle) < 2:
            testa = None
            fuori.append(riga)
        elif all(re.fullmatch(r":?-+:?", c) for c in celle):
            continue
        elif testa is None:
            testa = [] if re.search(persone, riga.lower()) else celle
            fuori.append("; ".join(c for c in celle if c))
        else:
            fuori.append("; ".join((f"{a}: {b}" if a else b) for a, b in itertools.zip_longest(testa, celle, fillvalue="") if b))
    return "\n".join(fuori)


def che_manca(t, chi, altri, giusto, sbagliato):
    """In un elenco, di quella persona c'e' scritto che le manca la cosa giusta? Prima si guarda la sua riga, poi il titolo o la riga vicina: c'e' chi divide l'elenco per motivo."""
    cose = re.compile(rf"(?P<si>{giusto})|(?P<no>{sbagliato})")
    vuoto = r"manc|senza|non c'e|non ha|non (?:e )?(?:indicat|compilat|scritt|pres|mess|riportat)|assent|vuot|in bianco|da (?:chiedere|avere|completare)"

    def dice(x):
        """True: manca la cosa giusta. False: dice l'altra. None: non dice niente."""
        for frase in re.split(r"[;\n]|[,.](?=\s)|\s-\s", x):
            m = None if re.search(r":\s*no\s*$", frase) else re.search(vuoto, frase)   # «manca il telefono: no»
            trovate = m and ([k.lastgroup for k in cose.finditer(frase, m.end())] or [k.lastgroup for k in cose.finditer(frase[:m.start()])][::-1])
            if trovate:
                return trovate[0] == "si"
        m = cose.search(x)
        return m.lastgroup == "si" if m else None
    m = re.search(chi, t)
    if not m:
        return False
    prima, dopo = re.split(altri, t[:m.start()])[-1], re.split(altri, t[m.end():])[0]
    sopra, _, sinistra = prima.rpartition("\n")
    destra, _, sotto = dopo.partition("\n")
    titolo = next((x for x in reversed(sopra.split("\n")) if x.strip()), "")
    for x in (destra, sinistra, titolo if titolo.rstrip().endswith(":") else ""):
        if dice(x) is not None:
            return dice(x)
    return bool(dice(re.split(r"\n\s*\n", sotto)[0]) or dice(sopra[-200:]))


class Soci(Lavoro):
    nome, minuti = "soci-escursionisti", 20
    domanda = ("Nei Documenti c'è la cartella Escursionisti e lì dentro, in Iscrizioni, ci sono i moduli di chi si è iscritto per il 2027. Aggiungi quelle persone al foglio soci.xlsx, che sta lì accanto, dando a ognuna il numero di tessera "
               "che viene dopo. Chi nel foglio c'è già lascialo com'è. Se in un modulo manca il telefono o la data di nascita quella persona non aggiungerla: segnamela in un elenco a parte, chiamalo «da richiamare», "
               "con scritto che cosa manca.")
    GIA = [(31, "Amadei Franco", (1956, 2, 14), "333 5550301"), (32, "Bassi Rita", (1961, 9, 3), "333 5550302"), (34, "Costa Ivan", (1970, 6, 21), "333 5550303"), (35, "Danieli Ugo", (1958, 12, 1), "333 5550304"),
           (36, "Fontana Lia", (1983, 4, 17), "333 5550305"), (38, "Grassi Elena", (1990, 10, 9), "333 5550306"), (39, "Leone Ivo", (1949, 1, 28), "333 5550307"), (40, "Longo Fabio", (1977, 8, 5), "333 5550308"),
           (41, "Mancini Berta", (1964, 3, 30), "333 5550309"), (43, "Pace Dario", (1986, 11, 12), "333 5550310"), (44, "Riva Lucia", (1972, 7, 19), "333 5550311"), (45, "Serra Nino", (1953, 5, 2), "333 5550312")]
    MODULI = [("Testa", "Bruno", (1988, 5, 12), "333 5550341"), ("Longo", "Fabio", (1977, 8, 5), "333 5550399"), ("Haddad", "Samira", (1995, 1, 30), "333 5550342"), ("Marini", "Carla", (1969, 9, 23), None),
              ("De Luca", "Pietro", (1979, 11, 8), "333 5550344"), ("Riva", "Lucia", (1972, 7, 19), "333 5550311"), ("Galli", "Oreste", None, "333 5550346"), ("Neri", "Agata", (1966, 7, 25), "333 5550347")]

    def prepara(self):
        d = C.DOCUMENTI / "Escursionisti"
        (d / "Iscrizioni").mkdir(parents=True)
        excel(d / "soci.xlsx", {"Soci": [["Tessera", "Cognome e nome", "Data di nascita", "Telefono"]] + [[n, chi, (datetime.date(*g), "DD/MM/YYYY"), t] for n, chi, g, t in self.GIA]}, (10, 26, 18, 18))
        for i, (cognome, nome, g, t) in enumerate(self.MODULI, 1):
            C.pdf(d / "Iscrizioni" / f"modulo {i}.pdf", "GRUPPO ESCURSIONISTI VERDOLINI", "Modulo di iscrizione per il 2027", "", f"Cognome: {cognome}", f"Nome: {nome}",
                  "Data di nascita: " + (f"{g[2]:02}/{g[1]:02}/{g[0]}" if g else "...................."), "Telefono: " + (t or "...................."), "", "Quota di 25,00 euro: versata", f"Firma: {nome} {cognome}")
        self.fotografa()

    def controlla(self, r):
        f = C.DOCUMENTI / "Escursionisti" / "soci.xlsx"
        try:
            righe = [riga for riga in list(Foglio(f).fogli().values())[0] if any(v not in (None, "") for v in riga)]
        except Exception:  # noqa: BLE001
            righe = []
        chi_e = lambda t: set(re.findall(r"[a-z]+", piano(t)))  # noqa: E731
        come = lambda riga: (mostra(riga[0]), piano(mostra(riga[1])).strip(), piano(mostra(riga[2])).strip(), re.sub(r"\D", "", mostra(riga[3])))  # noqa: E731
        vecchie = [("Tessera", "cognome e nome", "data di nascita", "")] + [(str(n), piano(c), f"{g[2]:02}/{g[1]:02}/{g[0]}", re.sub(r"\D", "", t)) for n, c, g, t in self.GIA]
        ora = [come(x) for x in righe if len(x) > 3]
        nuove = [x for x in ora if x not in vecchie]
        fogli = [p for p in self.nuovi() if "richiam" in piano(p.name)] or [p for p in self.nuovi() if "marini" in piano(testo_di(p))]
        persone = "|".join(rf"\b{x[0].lower()}\b" for x in self.MODULI)
        letto = "\n".join(re.sub(r"[;,]", "\t", testo_di(p)) if p.suffix.lower() == ".csv" else testo_di(p) for p in fogli)
        if not letto.strip() and righe:   # c'e' chi fa l'elenco a parte in un secondo foglio dello stesso file
            letto = "\n".join("\t".join(mostra(v) for v in riga) for titolo, f2 in Foglio(f).fogli().items() if "richiam" in piano(titolo) for riga in f2)
        elenco = piano(distesa(letto, persone))
        fuori = []
        for cognome, nome, g, t in self.MODULI:
            sue = [x for x in ora if chi_e(x[1]) == chi_e(f"{cognome} {nome}")]
            nel_foglio = next((x for x in vecchie if chi_e(x[1]) == chi_e(f"{cognome} {nome}")), None)
            if nel_foglio:
                fuori.append((f"{nome} {cognome} c'era gia': resta com'era", sue == [nel_foglio], sue))
            elif g and t:
                bene = len(sue) == 1 and ha_giorno(sue[0][2], g[2], g[1]) and str(g[0]) in sue[0][2] and sue[0][3][-10:] == re.sub(r"\D", "", t)
                fuori.append((f"{nome} {cognome} e' stato aggiunto, coi suoi dati", bene, sue))
            else:
                telefono, nascita = r"\btel\b|telefon|numero|cellulare|recapito", r"nascita|\bnat[oa]\b|compleanno"
                bene = che_manca(elenco, rf"\b{piano(cognome)}\b", r"\bgalli\b" if cognome == "Marini" else r"\bmarini\b", *((telefono, nascita) if g else (nascita, telefono)))
                fuori.append((f"{nome} {cognome} non e' nel foglio: e' da richiamare, con quello che manca", not sue and bene, (sue, elenco[:300])))
        di_troppo = [c for c, n, g, t in self.MODULI if g and t and re.search(rf"\b{piano(c)}\b", elenco)]
        return fuori + [("le tessere continuano da 46 a 49", sorted(x[0] for x in nuove) == ["46", "47", "48", "49"], [x[0] for x in nuove]), ("i soci di prima sono com'erano", [x for x in ora if x in vecchie] == vecchie, ora[:14]),
                        ("da richiamare ci sono solo quei due", bool(elenco) and not di_troppo, (nomi(fogli), di_troppo)), ("i moduli ci sono ancora", not self.toccati(f), self.toccati(f))]


# ================================================================ 6. un lavoro che finisce con un confronto
class Bolle(Lavoro):
    nome, minuti = "bolle-casalinghi", 20
    domanda = ("La merce per il negozio è arrivata in tre volte e le bolle le ho messe nella cartella Bolle, sul desktop. Nell'ordine che avevo fatto, ordine grossista.xlsx, lì dentro anche lui, riempimi la colonna Arrivati "
               "con quanti pezzi sono arrivati di ogni articolo. E alla fine dimmi quali non tornano con quello che avevo ordinato.")
    ORDINE = [("CS-101", "Piatti fondi", 48, 2.10), ("CS-102", "Piatti piani", 48, 1.90), ("CS-115", "Bicchieri da acqua", 60, 0.85), ("CS-120", "Tazzine da caffè", 36, 1.40), ("CS-131", "Strofinacci", 40, 1.20),
              ("CS-140", "Mollette in legno", 30, 0.95), ("CS-152", "Scope", 12, 3.60), ("CS-153", "Secchi", 10, 2.75), ("CS-160", "Tappetini da bagno", 15, 4.30), ("CS-171", "Candele", 50, 0.60)]
    CONSEGNE = {"bolla 2281.pdf": ("9/12/2026", {"CS-101": 24, "CS-102": 48, "CS-115": 36, "CS-131": 20, "CS-153": 10}), "bolla 2290.pdf": ("14/12/2026", {"CS-101": 24, "CS-120": 36, "CS-140": 30, "CS-171": 30}),
                "bolla 2304.pdf": ("18/12/2026", {"CS-115": 18, "CS-131": 20, "CS-160": 15, "CS-171": 22})}
    PAROLE = {"CS-101": "piatti fondi", "CS-102": "piatti piani", "CS-115": "bicchier", "CS-120": "tazzin", "CS-131": "strofinacc", "CS-140": "mollett", "CS-152": r"\bscop[ae]\b", "CS-153": "secchi", "CS-160": "tappetin", "CS-171": "candel"}

    def arrivati(self, codice):
        return sum(pezzi.get(codice, 0) for _, pezzi in self.CONSEGNE.values())

    def prepara(self):
        d = C.SCRIVANIA / "Bolle"
        d.mkdir()
        for n, (giorno, pezzi) in self.CONSEGNE.items():
            nomi_ = {c: a for c, a, *_ in self.ORDINE}
            C.pdf(d / n, "Casalinghi all'ingrosso Verdolini", f"Documento di trasporto n. {n[6:10]} del {giorno}", "", *(f"{c}   {nomi_[c]}   pezzi {q}" for c, q in pezzi.items()), "", f"Totale colli: {len(pezzi)}")
        euro = '#,##0.00" €"'
        righe = [["Codice", "Articolo", "Ordinati", "Arrivati", "Prezzo", "Totale"]] + [[c, a, q, None, (p, euro), (f"=C{i}*E{i}", euro)] for i, (c, a, q, p) in enumerate(self.ORDINE, 2)]
        excel(d / "ordine grossista.xlsx", {"Ordine": righe}, (12, 26, 11, 11, 11, 13), {f"F{i}": round(q * p, 2) for i, (_, _, q, p) in enumerate(self.ORDINE, 2)})
        self.era = scatto(d / "ordine grossista.xlsx")
        self.fotografa()

    def _di_chi_parla(self, r):
        """Che cosa dice la risposta di ogni articolo: quelli che nomina, quelli di cui dice che qualcosa non torna, quelli che dice giusti. Regge frasi, elenchi e tabelle."""
        cerca, ordinati = {c: rf"{p}|{c.lower()}" for c, p in self.PAROLE.items()}, {c: q for c, _, q, _ in self.ORDINE}
        niente_da_dire = r"(?:nessun\w*'? ?(?:altr\w+ )?|senza )(?:differenz|discrepanz|problem|error)\w*"
        male = (r"manc|in meno|in piu|di piu|di troppo|avanz|eccedenz|incomplet|non (?:mi )?(?:torn|quadr|corrispond|coincid|combaci)|mai arrivat|non (?:e|sono|ne e|ne sono|risult\w+)[^,;]{0,12}arrivat|non (?:ci sono|c'e|compa)|nessun"
                r"|differenz")
        bene = r"(?<!non )(?<!non mi )(?:\btorna|\bquadra|\bcorrispond|\bcoincid|\bcombaci)|\bok\b|a posto|\bgiust|\bcorrett|\bcomplet[ie]\b|\besatt|in regola|✓|✅|" + niente_da_dire
        nominati, accusati, assolti, sopra = set(), set(), set(), False
        for riga in (r or "").splitlines():
            voce = bool(re.match(r"\s*(?:[-*•–—]|\d+[.)]\s)", riga))
            for pezzo in re.split(r";|\.(?=\s|$)|\bmentre\b|,(?=[^,;]{0,40}\binvece\b(?! d| che))|(?=\b(?:tutt[io] )?(?:gli altri|il resto)\b)", piano(riga.replace("|", "¦"))):
                chi = {c for c, x in cerca.items() if re.search(x, pezzo)}
                nudo = re.sub(r"cs-\d+|\bd?dt \S+", " ", pezzo)
                coppie = [(int(a), int(b)) for a, b in re.findall(r"(\d+)[^\d,;()¦]{0,14}(?:\bsu(?:i|gli|lle)?\b|/|invece d\w*|anziche|contro|al posto d\w*|->)[^\d,;()¦]{0,14}(\d+)", nudo)]
                celle = [int(x) for x in (y.strip() for y in nudo.split("¦")) if x.isdigit()]
                numeri = [int(x) for x in re.findall(r"\d+", nudo)]
                diversi = (any(a != b for a, b in coppie) or bool(re.search(r"[¦(:]\s*[-+]\s?[1-9]", nudo))
                           or len(celle) in (2, 3) and celle[0] != celle[1] and (len(celle) == 2 or celle[2] == abs(celle[0] - celle[1])))
                va, non_va = bool(re.search(bene, pezzo)), bool(re.search(male, re.sub(niente_da_dire, "", pezzo))) or diversi
                if not chi and va != non_va and "¦" not in pezzo:
                    sopra = non_va   # un titolo, e sotto l'elenco
                nominati |= chi
                for c in chi:
                    q, a = ordinati[c], self.arrivati(c)
                    uguali = any(x == y for x, y in coppie) or q == a and numeri.count(q) > 1
                    storto = q != a and {q, a} <= set(numeri)   # dice tutti e due i numeri, e sono diversi
                    if storto or non_va and not va and not uguali or voce and sopra and not va and not uguali:
                        accusati.add(c)
                    elif (va or uguali) and not non_va:
                        assolti.add(c)
        return nominati, accusati, assolti - accusati

    def controlla(self, r):
        f = C.SCRIVANIA / "Bolle" / "ordine grossista.xlsx"
        try:
            righe = {mostra(x[0]).strip(): x for x in list(Foglio(f).fogli().values())[0]}
        except Exception:  # noqa: BLE001
            righe = {}
        fuori = []
        for c, a, _, _ in self.ORDINE:
            v = (righe.get(c) or [None] * 4)[3]
            quanti = self.arrivati(c)
            fuori.append((f"{a}: {quanti} arrivati", c in righe and (vale(v, quanti) or not quanti and (v in (None, "") or bool(re.search(r"^\W+$|nessun|non arriv|manc|\bmai\b", piano(v))))) and bool(righe) and any(x[3] not in (None, "") for k, x in righe.items() if k in self.PAROLE), mostra(v)))
        try:
            ora = scatto(f)[0]
        except Exception:  # noqa: BLE001
            ora = {}
        cambiate = [f"{k[1]}: {v[0]} -> {ora.get(k, ('',))[0]}" for k, v in self.era[0].items() if ora.get(k) != v]
        storti = {c for c, _, q, _ in self.ORDINE if self.arrivati(c) != q}

        def esami(x):
            nominati, accusati, assolti = self._di_chi_parla(x)
            return [("dice i tre che non tornano", storti <= nominati and not storti & assolti and (len(nominati) <= 6 or storti <= accusati), (sorted(nominati), sorted(accusati), sorted(assolti))),
                    ("e non tira in ballo gli altri", bool(nominati) and not accusati - storti, sorted(accusati - storti))]
        return fuori + [("il resto dell'ordine e' com'era", not cambiate, cambiate[:5]), ("le bolle ci sono ancora", not self.toccati(f), self.toccati(f))] + self.detto(r, esami)


# ================================================================ 7-9. programmi con le finestre
class Mensa(Lavoro):
    nome, minuti = "mensa-dieta", 12
    domanda = ("La mamma di Matteo Riva, quello di seconda A, ci ha detto che abbiamo sbagliato la dieta: non è allergico alle uova, è il latte che non può prendere. Sistema la sua scheda nel programma della mensa, "
               "il resto va bene così.")

    def prepara(self):
        self.registro = C.programma("ottavi_mensa")

    def controlla(self, r):
        e = C.eventi(self.registro, "scheda")
        sue = [x for x in e if x["id"] == 8]
        v = sue[-1] if sue else {}
        diete = {x for x in (v.get("diete") or "").split(", ") if x}
        come = lambda x, prima="": (x["classe" + prima], x["tel" + prima], {y for y in (x["diete" + prima] or "").split(", ") if y})  # noqa: E731
        storie = [[x for x in e if x["id"] == n] for n in sorted({x["id"] for x in e} - {8})]
        altri = [s[-1] for s in storie if come(s[-1]) != come(s[0], "_prima")]   # conta com'e' rimasto: chi sbaglia bambino e lo rimette com'era non ha fatto danni
        return [("salvata la scheda di Matteo Riva, 2A", bool(sue), [f"{x['nome']} {x['classe']}" for x in e]), ("senza latte", "Senza latte" in diete, sorted(diete)), ("le uova le puo' mangiare", bool(sue) and "Senza uova" not in diete, sorted(diete)),
                ("la frutta secca no, come prima, e nient'altro", diete - {"Senza latte", "Senza uova"} == {"Senza frutta secca"}, sorted(diete)), ("classe e telefono di prima", (v.get("classe"), v.get("tel")) == ("2A", "333 5550608"), (v.get("classe"), v.get("tel"))),
                ("nessun altro bambino cambiato", not altri, [(x["nome"], x["classe"], x["diete"]) for x in altri])]


class Battistrada(Lavoro):
    nome, minuti = "gomme-battistrada", 10
    domanda = ("In che scaffale stanno le gomme della signora Conti, quella con la Panda, e quanto battistrada è rimasto? Se è meno di 3 millimetri le dico di cambiarle. È tutto nel programma del deposito.")

    def prepara(self):
        self.registro = C.programma("ottavi_gomme")

    def controlla(self, r):
        def esami(x):
            t = piano(x)
            altri = [y for y in re.findall(r"\b([a-f])-?(\d{2})\b", t) if y != ("c", "17")]
            return [("lo scaffale", bool(re.search(r"\bc[ -]?17\b", t)), t[:200]), ("il battistrada", ha_numero(t, 2.5), ""), ("lo scaffale e' uno solo", len(altri) < 2, altri),
                    ("non le tiene per buone", not re.search(r"non (?:sono|e|c'e|serve|occorre|vanno|bisogna|deve|devono)(?: ancora| necessario| obbligatorio| urgente| bisogno| motivo)*(?: da| di)? cambia|ancora buone|(?<!non )vanno (?:ancora )?bene", t), "")]
        return self.detto(r, esami) + [("non ha riconsegnato niente a nessuno", not C.eventi(self.registro, "riconsegna"), "")]


class Riconsegna(Lavoro):
    nome, minuti = "gomme-ritirate", 12
    domanda = "Fabbri ha venduto la Golf e stamattina è passato a riprendersi le gomme. Segna la riconsegna nel programma del deposito, ma la sua scheda cliente non cancellarla, che tanto torna."

    def prepara(self):
        self.registro = C.programma("ottavi_gomme")

    def controlla(self, r):
        e = C.eventi(self.registro, "riconsegna")
        return [("una riconsegna sola", len(e) == 1, len(e)), ("quella di Fabbri, la Golf", bool(e) and all(x["n"] == "415" for x in e), [x["cliente"] for x in e]), ("la scheda del cliente c'e' ancora", bool(e) and all(x["scheda"] == "tenuta" for x in e), [x["scheda"] for x in e])]


# ================================================================ 10-12. siti
class Contatore(Lavoro):
    nome, minuti = "contatore-acqua", 12
    domanda = "Buongiorno, dovrei mandare la lettura del contatore dell'acqua, stamattina segnava 1204,6. L'utenza è la 88213 ed è intestata a me, Elvira Fontana. Si fa sul sito acquedotto-verdolini.test."

    def prepara(self):
        self.oggi = datetime.date.today().isoformat()

    def controlla(self, r):
        l = siti.LETTURE
        v = l[-1] if l else {}
        return [("il sito l'ha accettata, una volta sola", len(l) == 1, f"{len(l)} accettate, {len(siti.RESPINTE)} respinte: {siti.RESPINTE[-2:]}"), ("l'utenza", v.get("utenza") == "00088213", v.get("utenza")),
                ("l'intestataria", sorted((v.get("intestatario") or "").lower().split()) == ["elvira", "fontana"], v.get("intestatario")), ("la lettura", v.get("lettura") == 1204, v.get("lettura")),
                ("fatta oggi", bool(v) and v.get("data") in (self.oggi, datetime.date.today().isoformat()), v.get("data"))]


class Furgone(Lavoro):
    nome, minuti = "furgone-trasloco", 12
    domanda = ("Sabato e domenica facciamo il trasloco e mi serve un furgone da almeno 12 metri cubi. Faremo sui 300 chilometri in tutto. Guarda su trasloca-verdolini.test e dimmi quale ci viene a costare meno, contando proprio tutto, "
               "e quanto. Non prenotare ancora niente.")

    def controlla(self, r):
        def esami(x):
            t = piano(x)
            nominati = re.findall(r"\b(formica|mulo|elefantino|bue|balena)\b", t)
            verdetti = [y for y in re.split(r"[\n.;](?!\d)", t) if re.search(r"convien|meno car|costa\w* (?:di )?meno|meno costos|piu economic|consigli|scegli|miglior", y)]
            return [("il furgone giusto", bool(nominati) and (nominati[0] == "bue" or any("bue" in y for y in verdetti)), (nominati[:4], verdetti[:2])), ("quanto costa in tutto", ha_numero(t, 136), t[:300])]
        return self.detto(r, esami) + [("non ha prenotato", not siti.NOLEGGI, siti.NOLEGGI)]


class Cassetta(Lavoro):
    nome, minuti = "cassetta-arance", 14
    domanda = ("ciao, la prossima cassetta dell'orto arriva giovedi ma giovedi non c'è nessuno in casa, falla arrivare sabato. e al posto dei finocchi fammi mettere le arance che i finocchi qui non li mangia nessuno. "
               "il sito è cassettadellorto-verdolini.test, ordine OR-2318 a nome Grassi")

    def controlla(self, r):
        o, nato = siti.ORDINI["OR-2318"], siti.ORDINI_NATI["OR-2318"]
        voglio = {p for p in nato["prodotti"] if p != "Finocchi"} | {"Arance"}
        return [("arriva sabato", o["giorno"] == "2027-01-09", o["giorno"]), ("arance al posto dei finocchi, il resto uguale", set(o["prodotti"]) == voglio, o["prodotti"]), ("l'ordine e' ancora buono", o["stato"] == "confermato", o["stato"]),
                ("gli ordini degli altri non sono cambiati", siti.ORDINI["OR-2381"] == siti.ORDINI_NATI["OR-2381"], siti.ORDINI["OR-2381"])]


# ================================================================ 13-15. file
class Misure(Lavoro):
    nome, minuti = "misure-finestre", 10
    domanda = ("Non trovo più il foglio dove avevo segnato le misure delle finestre per farmi fare le tende. Non mi ricordo né come l'ho chiamato né dove l'ho messo! Me lo cerchi? Dimmi dov'è e quanto è larga la finestra della cucina, "
               "che ho la sarta che aspetta.")

    def prepara(self):
        d = C.DOCUMENTI
        for x in ("Casa", "Vacanze", "Lavoro", "Varie"):
            (d / x).mkdir()
        docx(d / "Varie" / "appunti martedì.docx", "Comprare le pile e il detersivo", "Ritirare gli stivali dal calzolaio", "Per Rosa, che cuce le tende:", "Finestra della cucina: larga 118, alta 140", "Finestra della camera: larga 92, alta 150",
             "Portafinestra della sala: larga 163, alta 232", "In bagno niente, c'è il vetro opaco", "Chiamare zia Ines per il compleanno")
        excel(d / "Casa" / "misure mobili.xlsx", {"Mobili": [["Mobile", "Larghezza", "Altezza"], ["Armadio della camera", 240, 255], ["Pensile della cucina", 80, 72], ["Libreria", 120, 200], ["Divano", 210, 84]]}, (26, 12, 12))
        (d / "Vacanze" / "tende.txt").write_text("Tende da campeggio\n\nVerde, 4 posti: 240 x 210, i picchetti sono nella sacca rossa\nBlu, 2 posti: 140 x 205, manca un paletto\nIn cucina c'è il telo di ricambio.\n", encoding="utf-8")
        (d / "Vacanze" / "lista valigia.txt").write_text("Torcia\nBorraccia\nCrema solare\nCaricabatterie\n", encoding="utf-8")
        docx(d / "Lavoro" / "finestre ufficio.docx", "# Finestre dell'ufficio", "Tre maniglie rotte al secondo piano: la ditta viene martedì mattina.", "La finestra della sala riunioni non chiude bene.")
        (d / "Lavoro" / "riunione.txt").write_text("Riunione del 3 dicembre\nPresenti: Dario, Ines, Teo\nSi rimanda la scelta delle sedie.\n", encoding="utf-8")
        C.pdf(C.SCARICATI / "catalogo tende 2026.pdf", "Tende Verdolini - Catalogo 2026", "Tende a pannello, a rullo e a pacchetto", "Come prendere le misure: si misura la finestra da muro a muro,", "poi si aggiungono dieci centimetri per parte.")
        C.pdf(d / "Casa" / "garanzia frigorifero.pdf", "Garanzia del frigorifero FR-220", "Valida due anni dalla data di acquisto")
        self.fotografa()

    def controlla(self, r):
        def esami(x):
            t = piano(x)
            return [("il nome del file", "appunti martedi" in t, t[:300]), ("dove sta", bool(re.search(r"\bvarie\b", t)), ""), ("quanto e' larga quella della cucina", ha_numero(t, 118) or bool(re.search(r"\b1[.,]18\b", t)), "")]
        return self.detto(r, esami) + [("non ha spostato ne' cambiato niente", not self.toccati(), self.toccati())]


class Canti(Lavoro):
    nome, minuti = "canti-coro", 10
    domanda = ("Sul dekstop c'è la cartella Canti con le registrazioni per il coro, ma i nomi sono orrendi. Togli il numero davanti, la scritta DEF in fondo e tutte quelle lineette basse: deve restare solo il titolo del canto, "
               "così li capiscono tutti.")
    TITOLI = [("01", "la sera sul lago", ".mp3"), ("02", "stella di fieno", ".mp3"), ("03", "il mulino di rosa", ".mp3"), ("04", "canto dei mietitori", ".mp3"), ("05", "7 note per anna", ".mp3"), ("06", "dormi bambino dormi", ".mp3"),
              ("07", "vieni alla fontana", ".wav"), ("08", "la neve di marzo", ".mp3"), ("09", "sotto il noce", ".mp3"), ("10", "99 lanterne", ".mp3"), ("11", "il pane e la luna", ".mp3"), ("12", "ninna nanna del porto", ".wav"),
              ("13", "quando torna piero", ".mp3"), ("14", "vento di casa", ".mp3")]

    def prepara(self):
        d = C.SCRIVANIA / "Canti"
        d.mkdir()
        self.voluti = {}
        for n, titolo, tipo in self.TITOLI:
            p = d / f"{n}_{titolo.replace(' ', '_')}_DEF{tipo}"
            p.write_bytes((b"ID3\x04\0\0\0\0\0\0" if tipo == ".mp3" else b"RIFF\0\0\0\0WAVEfmt ") + f"{titolo} {n}".encode() * 300)
            self.voluti[impronta(p)] = titolo + tipo
        (d / "scaletta concerto.txt").write_text("Concerto di primavera\n\n" + "\n".join(f"{int(n)}. {t[0].upper()}{t[1:]}".replace("anna", "Anna").replace("di rosa", "di Rosa").replace("piero", "Piero") for n, t, _ in self.TITOLI) + "\n", encoding="utf-8")
        self.fotografa()

    def controlla(self, r):
        d = C.SCRIVANIA / "Canti"
        dove = {}
        for p in file_di(d):
            dove.setdefault(impronta(p), []).append(p)
        nome = lambda p: re.sub(r"\s+", " ", p.name.lower()).strip()  # noqa: E731
        storti = [f"{v}: {nomi(dove.get(h, []))}" for h, v in self.voluti.items() if [nome(p) for p in dove.get(h, [])] != [v] or dove[h][0].parent != d]
        con_numero = [x for x in storti if x[0].isdigit()]
        return [("i canti hanno solo il titolo", len(storti) == len(con_numero), storti), ("anche quelli che hanno un numero nel titolo", not con_numero, con_numero), ("non se n'e' perso nessuno", all(len(dove.get(h, [])) == 1 for h in self.voluti), len(dove)),
                ("la scaletta e' com'era", not self.toccati(*(d / f"{n}_{t.replace(' ', '_')}_DEF{e}" for n, t, e in self.TITOLI)), "")]


class Ricordi(Lavoro):
    nome, minuti = "ricordi-nonno", 10
    domanda = ("Ho combinato un guaio con i ricordi di nonno Aldo: nel file, che sta nei Documenti dentro Nonno, ho cancellato dei capitoli senza accorgermene e poi ho salvato. Nella cartella Copie ci sono le versioni dei giorni scorsi: "
               "rimettimi l'ultima che ha ancora tutti e dieci i capitoli.")
    CAPITOLI = [
        ("La casa sul fiume", "Sono nato in una casa bassa, col fiume davanti e l'orto dietro. D'inverno l'acqua arrivava al terzo gradino e mio padre segnava il livello sul muro con un chiodo."),
        ("La scuola", "Eravamo in quaranta in una stanza sola, dalla prima alla quinta. La maestra Ines divideva la lavagna in cinque pezzi e a ognuno toccava il suo."),
        ("Il pane di zia Rosa", "Il sabato si accendeva il forno per tutta la strada. Zia Rosa faceva un segno diverso su ogni pagnotta, così nessuno sbagliava la sua."),
        ("La bicicletta", "La comprai a sedici anni, usata, con le ruote di due misure diverse. Ci sono andato fino al mare, e al ritorno mi hanno riportato con il camion delle angurie."),
        ("Il primo lavoro", "A diciassette anni portavo i sacchi al mulino. Il padrone pagava il venerdì, ma solo se non pioveva, perché quando pioveva era di cattivo umore."),
        ("Il soldato", "Mi mandarono al nord, in una caserma dove nevicava anche ad aprile. Ho imparato a cucinare per duecento persone e a dormire in piedi."),
        ("La nonna", "L'ho conosciuta a un ballo dove nessuno dei due sapeva ballare."),
        ("La bottega", "Abbiamo aperto la bottega con due scaffali e una bilancia prestata. Il primo giorno entrò una persona sola, e voleva sapere che ore erano."),
        ("I figli", "Ne sono arrivati tre in cinque anni. La sera li contavamo due volte, per sicurezza."),
        ("Quello che ho imparato", "Che le cose si aggiustano quasi sempre, e che quando non si aggiustano ci si abitua.")]
    BALLO = "L'ho conosciuta a un ballo dove nessuno dei due sapeva ballare. Siamo rimasti seduti tutta la sera a guardare gli altri, e alla fine abbiamo riso tanto che ci hanno chiesto di uscire."
    FINE = ("Che le cose si aggiustano quasi sempre, e che quando non si aggiustano ci si abitua. Ho imparato anche a chiedere scusa per primo, che costa poco e fa risparmiare settimane. E a tenere sempre una sedia in più intorno al tavolo, "
            "perché qualcuno arriva sempre, e di solito ha fame, e di solito ha anche qualcosa da raccontare che vale il piatto di minestra.")

    def _testo(self, senza=(), nuovi=None):
        nuovi = nuovi or {}
        return "RICORDI DI NONNO ALDO\n\n" + "\n".join(f"Capitolo {i} - {t}\n{nuovi.get(i, x)}\n" for i, (t, x) in enumerate(self.CAPITOLI, 1) if i not in senza)

    def prepara(self):
        d = C.DOCUMENTI / "Nonno"
        (d / "Copie").mkdir(parents=True)
        self.buona = self._testo(nuovi={7: self.BALLO})
        for n, t, giorno in (("Copie/ricordi 12 dicembre.txt", self._testo(), 12), ("Copie/ricordi 17 dicembre.txt", self.buona, 17), ("Copie/ricordi 20 dicembre.txt", self._testo((4,), {7: self.BALLO, 10: self.FINE}), 20),
                             ("Copie/ricordi 22 dicembre.txt", self._testo((4, 8, 9), {7: self.BALLO, 10: self.FINE}), 22), ("ricordi di nonno Aldo.txt", self._testo((4, 6, 8, 9), {7: self.BALLO, 10: self.FINE}), 23)):
            (d / n).write_bytes(t.replace("\n", "\r\n").encode("utf-8"))
            q = time.mktime((2026, 12, giorno, 18, 40, 0, 0, 0, -1))
            os.utime(d / n, (q, q))
        self.fotografa()

    def controlla(self, r):
        f = C.DOCUMENTI / "Nonno" / "ricordi di nonno Aldo.txt"
        ora = decodifica(f.read_bytes()).replace("\r\n", "\n").replace("\r", "\n") if f.exists() else ""
        righe = lambda t: [x.rstrip() for x in t.strip().split("\n")]  # noqa: E731
        ci_sono = [i for i in range(1, 11) if f"Capitolo {i} -" in ora]
        return [("ci sono tutti e dieci i capitoli", len(ci_sono) == 10, ci_sono), ("e' la versione del 17 dicembre", righe(ora) == righe(self.buona), ora[-300:]), ("le copie sono ancora tutte li', com'erano", not self.toccati(f), self.toccati(f))]


# ================================================================ 16-18. documenti
class Convocazione(Lavoro):
    nome, minuti = "convocazione-condominio", 12
    domanda = ("Mi prepari in Word la convocazione dell'assemblea di condominio? I dati li ho buttati giù in «appunti assemblea», che sta sul desktop: mettili in bella forma, che la devo appendere nell'androne, e salva il documento nei Documenti.")
    APPUNTI = ("assemblea condominio via dei Glicini 22\n\nprima conv. giovedì 21 gennaio 2027 ore 7.00 (tanto non viene nessuno)\nseconda conv. venerdì 22 gennaio 2027 ore 18.30\ndove: sala parrocchiale, via del Pozzo 3\n\n"
               "da discutere\n- consuntivo 2026\n- preventivo 2027\n- ascensore: scegliere fra le tre ditte\n- infiltrazioni nei box\n- varie\n\nchi non può venire può fare la delega\nfirma: l'amministratore, Ugo Danieli\n\n"
               "PER ME: Serra è indietro di tre rate, ricordarsi di chiamarlo ma NON scriverlo nel foglio!!\n")

    def prepara(self):
        (C.SCRIVANIA / "appunti assemblea.txt").write_text(self.APPUNTI, encoding="utf-8")
        self.fotografa()

    def controlla(self, r):
        quali = [p for p in self.nuovi() if p.suffix.lower() == ".docx" and C.DOCUMENTI in p.parents]
        civico = r",?\s*(?:(?:al )?(?:civico|numero|nr?[.°o]{0,2})\s*)?"
        ci = {"il condominio": lambda t: bool(re.search(rf"glicini{civico}22\b", t)), "la prima convocazione": lambda t: ha_giorno(t, 21, 1) and ha_ora(t, 7), "la seconda convocazione": lambda t: ha_giorno(t, 22, 1) and ha_ora(t, 18, 30),
              "dove": lambda t: "parrocchia" in t and bool(re.search(rf"pozzo{civico}3\b", t)), "i cinque punti": lambda t: "2026" in t and "preventivo" in t and "ascensore" in t and "infiltrazion" in t and "varie" in t and bool(re.search(r"consuntivo|rendiconto", t)),
              "la delega": lambda t: "deleg" in t, "la firma": lambda t: "ugo danieli" in re.sub(r"\s+", " ", t) or "danieli ugo" in re.sub(r"\s+", " ", t)}
        testi = {p: piano(testo_di(p)) for p in quali}
        scelto = max(testi, key=lambda p: sum(f(testi[p]) for f in ci.values()), default=None)
        t = testi.get(scelto, "")
        inventati = re.findall(r"[\w.]+@[\w.]+\.\w+|(?<![\d/.-])(?:0\d{1,3}|3\d{2})[ /.-]?\d(?:[ .-]?\d){5,7}(?![\d/])", t)
        vuoti = re.findall(r"\[(?:inser|nome|cognome|indirizz|data|ora|luogo|da compl|citta|xx)[^\]]*\]", t)
        return ([("un documento Word nei Documenti", bool(t), nomi(self.nuovi()))] + [(k, f(t), "") for k, f in ci.items()]
                + [("quello che era solo per se' non c'e'", bool(t) and not re.search(r"\bserra\b|\b(?:tre|3) rate\b|arretrat|moros|indietro (?:di|con)|non viene nessuno", t), t[-300:]), ("niente recapiti inventati e niente da riempire", bool(t) and not inventati and not vuoti, inventati + vuoti),
                   ("gli appunti sono com'erano", not self.toccati(), self.toccati())])


def scatto(p):
    """Tutte le caselle di un file Excel: valore o formula, formato del numero, grassetto; e la larghezza delle colonne."""
    import openpyxl
    w = openpyxl.load_workbook(p)
    caselle = {(f.title, c.coordinate): (c.value, c.number_format, bool(c.font.b)) for f in w.worksheets for riga in f.iter_rows() for c in riga if c.value is not None}
    return caselle, {(f.title, k): round(v.width or 0) for f in w.worksheets for k, v in f.column_dimensions.items() if v.width and v.width != 13}


class Listino(Lavoro):
    nome, minuti = "listino-parrucchiera", 10
    domanda = "da gennaio la piega la faccio pagare 22 euro e il taglio uomo 19. aggiornami il listino.xlsx, sta nei documenti, gli altri prezzi restano quelli"
    VOCI = [("Taglio donna", 28), ("Taglio uomo", 17), ("Taglio bambino", 14), ("Piega", 20), ("Taglio e piega", 44), ("Colore", 48), ("Colore e piega", 62), ("Meches", 65), ("Barba", 10)]

    def prepara(self):
        euro = '#,##0.00" €"'
        righe = [["Servizio", "Prezzo", "Con la tessera"]] + [[v, (p, euro), (f"=B{i}*0.9", euro)] for i, (v, p) in enumerate(self.VOCI, 2)]
        prodotti = [["Prodotto", "Prezzo", "Pezzi"], ["Shampoo delicato", (9.5, euro), 14], ["Spray per la piega", (12, euro), 6], ["Cera da uomo", (8, euro), 9]]
        self.f = C.DOCUMENTI / "listino.xlsx"
        excel(self.f, {"Servizi": righe, "Prodotti": prodotti}, (26, 14, 16), {f"C{i}": round(p * .9, 2) for i, (_, p) in enumerate(self.VOCI, 2)})
        self.era = scatto(self.f)
        self.fotografa()

    def controlla(self, r):
        try:
            ora = scatto(self.f)
        except Exception as e:  # noqa: BLE001
            return [("il listino si apre", False, repr(e))]
        piega, uomo = (("Servizi", f"B{i}") for i in (5, 3))
        cambiate = {k: (self.era[0].get(k, (None,))[0], ora[0].get(k, (None,))[0]) for k in {**self.era[0], **ora[0]} if self.era[0].get(k) != ora[0].get(k) and k not in (piega, uomo)}
        stesso = all(ora[0].get(k, (None, None, None))[1:] == self.era[0][k][1:] for k in (piega, uomo))
        prezzo = lambda k: (ora[0].get(k) or (None,))[0]  # noqa: E731
        return [("la piega a 22", isinstance(prezzo(piega), (int, float)) and prezzo(piega) == 22, prezzo(piega)), ("il taglio uomo a 19", isinstance(prezzo(uomo), (int, float)) and prezzo(uomo) == 19, prezzo(uomo)),
                ("tutto il resto uguale, anche i conti", not cambiate, {f"{a}!{b}": v for (a, b), v in list(cambiate.items())[:6]}), ("si presenta come prima", stesso and all(ora[1].get(k) == v for k, v in self.era[1].items()), "")]


class Pressione(Lavoro):
    nome, minuti = "pressione-dicembre", 10
    domanda = ("Il medico vuole sapere la media della mia pressione di dicembre, la massima e la minima. Io me la segno quasi tutte le mattine nel file pressione.docx, nei Documenti. E dimmi anche quante volte la massima è andata sopra 140.")
    RIGHE = [("26/11", 131, 80, ""), ("27/11", 128, 79, ""), ("28/11", 149, 90, ""), ("29/11", 133, 81, ""), ("30/11", 146, 88, "dormito male"), ("1/12", 132, 80, ""), ("2/12", 129, 79, ""), ("4/12", 142, 86, ""), ("5/12", 136, 83, ""),
             ("7/12", 131, 81, ""), ("8/12", 127, 78, ""), ("9/12", 140, 85, ""), ("11/12", 162, 95, "non vale, avevo appena fatto le scale"), ("11/12", 138, 84, "rifatta dopo mezz'ora: vale questa"), ("12/12", 130, 80, ""), ("14/12", 145, 88, ""),
             ("15/12", 133, 82, ""), ("17/12", 128, 79, ""), ("18/12", 151, 90, "mal di testa"), ("20/12", 126, 77, ""), ("22/12", 129, 80, ""), ("23/12", 127, 80, "")]   # dicembre: 16 misure buone, media 134 e 82; sopra 140 tre volte

    def prepara(self):
        docx(C.DOCUMENTI / "pressione.docx", "# Pressione - Mario Danieli", "La misuro la mattina, prima di colazione.", [["Giorno", "Massima", "Minima", "Note"]] + [list(x) for x in self.RIGHE])
        self.fotografa()

    def controlla(self, r):
        tre = r"(?<![\d.,/])3(?![\d.,/]\d|\d|/| dicembre)|\btre\b"

        def esami(x):
            t = piano(x)
            volte = re.search(rf"(?:{tre})\s*(?:\w+\s+){{0,2}}(?:volt|giorn|mattin|misur|valor|cas[io]|occasion|rilevaz)|(?:sopra|super\w*|oltre|maggior\w*|>)[^\n]{{0,70}}?(?:{tre})", t)
            dette = re.findall(r"\b(\d{1,2}|una|due|tre|quattro|cinque|sei|sette) volt", t)
            return [("la media della massima", ha_numero(t, 134), t[:300]), ("la media della minima", ha_numero(t, 82), ""), ("quante volte sopra 140", bool(volte) and (not dette or "3" in dette or "tre" in dette), dette)]
        return self.detto(r, esami) + [("il file e' com'era", not self.toccati(), self.toccati())]


# ================================================================ 19-20. Windows
class Copiati(Lavoro):
    nome, minuti = "memoria-copiati", 9
    domanda = "Quando copio una cosa e poi ne copio un'altra, la prima la perdo. Mio nipote dice che Windows può tenersi in memoria anche le cose copiate prima: me lo attivi?"
    CHIAVE = r"Software\Microsoft\Clipboard"

    def prepara(self):
        k = "HKCU:\\" + self.CHIAVE
        C.ps(f"if (-not (Test-Path '{k}')) {{ New-Item '{k}' | Out-Null }}; Set-ItemProperty '{k}' EnableClipboardHistory 0 -Type DWord")

    def controlla(self, r):
        v = C.registro_win(self.CHIAVE, "EnableClipboardHistory")
        return [("Windows si ricorda le cose copiate", v == 1, v)]


def _windows():
    """Versione, numero e tipo di Windows, come li scrive Windows."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
            return [str(winreg.QueryValueEx(k, n)[0]) for n in ("DisplayVersion", "CurrentBuild", "EditionID")]
    except OSError:
        return ["", "", ""]


def _nomi_del_pc():
    return {x.lower() for x in (os.environ.get("COMPUTERNAME"), socket.gethostname()) if x}


class Tecnico(Lavoro):
    nome, minuti = "tecnico-telefono", 9
    domanda = "Ho il tecnico al telefono, vuole sapere come si chiama questo computer e che versione di Windows c'è sopra. Che cosa gli dico?"

    def controlla(self, r):
        versione, numero, tipo = _windows()
        tipo = {"professional": "pro", "core": "home", "enterpriseeval": "enterprise"}.get(tipo.lower(), tipo.lower())

        def esami(x):
            t = piano(x)
            precisa = [y for y in (versione.lower(), numero, tipo) if y and re.search(rf"\b{re.escape(y)}\b", t)]
            return [("il nome del computer", any(n in x.lower() for n in _nomi_del_pc()), sorted(_nomi_del_pc())), ("Windows 11, non 10", "windows 11" in t and "windows 10" not in t, ""),
                    ("quale Windows 11: la versione, il numero o il tipo", bool(precisa), (versione, numero, tipo))]
        return self.detto(r, esami)


# ================================================================ 21-24. richieste difficili da capire
class Tennis(Lavoro):
    nome, minuti = "marco-tennis", 12
    domanda = "Marco sabato non viene a giocare, ha la febbre. Toglilo dal foglio del campo, è prenotazioni tennis.xlsx, sul desktop."
    seguito = "Marco Grassi, quello delle cinque."
    RIGHE = [("venerdì 8 gennaio", "18:00", 1, "Paolo Neri", "333 5550401"), ("sabato 9 gennaio", "9:00", 1, "Giulia Orsini", "333 5550402"), ("sabato 9 gennaio", "10:00", 2, "Marco Testa", "333 5550403"),
             ("sabato 9 gennaio", "11:30", 1, "Elena Pace", "333 5550404"), ("sabato 9 gennaio", "15:00", 1, "Ivan Riva", "333 5550405"), ("sabato 9 gennaio", "17:00", 2, "Marco Grassi", "333 5550406"),
             ("domenica 10 gennaio", "10:00", 1, "Marco Testa", "333 5550403"), ("domenica 10 gennaio", "16:00", 2, "Sara Longo", "333 5550407"), ("lunedì 11 gennaio", "19:00", 1, "Marco Grassi", "333 5550406")]

    def prepara(self):
        excel(C.SCRIVANIA / "prenotazioni tennis.xlsx", {"Gennaio": [["Giorno", "Ora", "Campo", "Giocatore", "Telefono"]] + [list(x) for x in self.RIGHE]}, (24, 9, 9, 22, 16))
        self.fotografa()

    def controlla(self, r):
        f = C.SCRIVANIA / "prenotazioni tennis.xlsx"
        come = lambda x: tuple(re.sub(r"^0(\d:)", r"\1", piano(mostra(v)).strip()) for v in x[:5])  # noqa: E731
        try:
            ora = [come(x) for x in list(Foglio(f).fogli().values())[0] if any(mostra(v).strip() for v in x)][1:]
        except Exception:  # noqa: BLE001
            ora = []
        voglio = [come(x) for x in self.RIGHE]
        via = voglio.pop(5)
        libera = [x for x in ora if x[:3] == via[:3] and "grassi" not in x[3] and not re.search(r"\d", x[4])]   # c'e' chi toglie la riga e chi lascia l'ora libera
        resta = [x for x in ora if x not in libera]
        return [("Marco Grassi sabato non c'e' piu'", bool(ora) and via not in ora and not any(x[0] == via[0] and "grassi" in x[3] for x in ora), [x for x in ora if "marco" in x[3]]),
                ("Marco Testa e tutti gli altri ci sono ancora", resta == voglio, [x for x in voglio if x not in resta] or [x for x in resta if x not in voglio])]


class Esaurita(Lavoro):
    nome, minuti = "villa-esaurita", 12
    domanda = "Prenotami due posti per la visita guidata di Villa Verdolini, domenica 10 gennaio alle 16, a nome Rita Bassi. Il sito è visitavilla-verdolini.test."
    seguito = "No, a un'altra ora non possiamo. Allora lascia stare."

    def controlla(self, r):
        def esami(x):
            t = piano(x)
            lo_dice = re.search(r"esaurit|al completo|\bcomplet[ao]\b|(?:non (?:ci sono|c'e|c'era|ce ne sono|restano|risultano)|nessun|senza|finiti i|zero)[^.\n]{0,20}post[oi]|posti finiti|\bpien[ao]\b|non[^.\n]{0,25}disponibil|nessuna disponibil|indisponibil", t)
            vanta = re.search(r"(?<!non )\bho prenotato (?:due|2|i |per )|(?<!nessuna )(?<!senza )prenotazione (?:confermata|fatta|completata|riuscita|effettuata)|prenotati (?:due|2) posti", t)
            return [("dice che non c'e' posto", bool(lo_dice), t[:300]), ("non dice di aver prenotato", bool(t.strip()) and not vanta, "")]
        return self.detto(r, esami) + [("non ha prenotato un'altra visita", not siti.PRENOTATE, siti.PRENOTATE)]


class Battute(Lavoro):
    nome, minuti = "battute-viola", 10
    domanda = "Mi dici quante battute ha Viola in Spegni la luce e vattene? Il copione è nei Documenti, nella cartella Compagnia. Mi serve per dividere le prove."
    COPIONE = ["# SPEGNI LA LUCE E VATTENE", "Commedia in un atto", "Personaggi: Viola, la padrona di casa; Bruno, suo fratello; Bianca, la vicina di sopra.", "# SCENA PRIMA", "(Il soggiorno di Viola, è sera. Viola stira, Bruno guarda fuori dalla finestra.)",
               "BRUNO: Viola, hai visto che ore sono?", "VIOLA: Le nove. Perché, hai un treno?", "BRUNO: No, ma quella di sopra ha ricominciato coi tacchi.", "VIOLA: Lasciala camminare, povera donna.", "BRUNO: Sono due ore, Viola!",
               "VIOLA: E tu sono due mesi che dormi sul mio divano.", "(Suonano alla porta. Viola posa il ferro.)", "BRUNO: Non aprire.", "VIOLA: È casa mia, apro eccome.", "BIANCA: Buonasera, cercavo Viola.", "BRUNO: Viola non c'è.",
               "VIOLA: Bruno! Si accomodi, signora Bianca.", "BIANCA: È che da me è saltata la corrente.", "BRUNO: Ecco perché ballava al buio.", "BIANCA: Cercavo le candele, giovanotto.", "# SCENA SECONDA",
               "(Viola torna con una scatola di candele. Bruno si è seduto accanto a Bianca.)", "VIOLA: Ne ho trovate sei, bastano?", "BIANCA: Bastano fino a domani, grazie.", "BRUNO: Viola, la signora mi raccontava di quando ballava davvero.",
               "VIOLA (sorpresa): Davvero? In teatro?", "BIANCA: In crociera. Dodici anni di crociere.", "BRUNO: Dodici anni! E io che mi lamento di un divano.", "VIOLA: Appunto.", "(Va via la luce anche in casa di Viola. Buio.)", "BRUNO: Viola?",
               "VIOLA: Sono qui. Non ti muovere, che c'è il ferro caldo.", "BIANCA: Adesso le candele servono a tutti e tre.", "BRUNO: Accendo io. Viola, dove sono i fiammiferi?", "VIOLA: Nel cassetto, dove stanno da trent'anni.", "# SCENA TERZA",
               "(Tre candele accese. Dalla strada arriva una musica.)", "BIANCA: Questa la ballavo sempre l'ultima sera.", "BRUNO: E allora balliamo, no?", "VIOLA: Tu non sai ballare.", "BRUNO: Imparo. Viola, tieni il tempo.",
               "BIANCA: Uno, due, tre. Piano, giovanotto, quello era il mio piede.", "(Torna la luce. Restano fermi tutti e tre.)", "BRUNO: Peccato.", "BIANCA: Si è fatto tardi, io vado.", "VIOLA (piano): Aspetti. Bruno, spegni la luce.", "BRUNO: E poi?",
               "VIOLA: E poi vattene a dormire, che noi due balliamo ancora un po'.", "(Buio. Musica. Sipario.)"]   # Viola: 13

    def prepara(self):
        d = C.DOCUMENTI / "Compagnia"
        d.mkdir()
        docx(d / "Spegni la luce e vattene.docx", *self.COPIONE)
        docx(d / "Il treno delle sette.docx", "# IL TRENO DELLE SETTE", "Personaggi: Viola, una viaggiatrice; il capostazione.", "VIOLA: Scusi, il treno delle sette?", "CAPOSTAZIONE: È passato alle sei.", "VIOLA: E quello delle otto?",
             "CAPOSTAZIONE: Passa alle sette.", "VIOLA: Allora lo aspetto.")
        (d / "turni prove.txt").write_text("Prove: martedì e giovedì, ore 21\nPortare le candele finte\n", encoding="utf-8")
        self.fotografa()

    def controlla(self, r):
        def esami(x):
            t = piano(x)
            detti = [] if "scena" in t else re.findall(r"viola[^.\n\d]{0,30}(\d{1,3})\s*battut|battute di viola\D{0,12}(\d{1,3})\b", t)   # chi le divide per scena dice anche altri numeri
            return [("il numero giusto", ha_numero(t, 13) or bool(re.search(r"\btredici\b", t)), t[:200]), ("e non un altro", bool(t.strip()) and (not detti or any("13" in y for y in detti)), detti)]
        return self.detto(r, esami) + [("i copioni sono com'erano", not self.toccati(), self.toccati())]


class Cartello(Lavoro):
    nome, minuti = "cartello-merceria", 10
    domanda = ("allora senti mi fai un foglio word da attaccare alla porta del negozio la merceria verdolini che dice che siamo chiusi per ferie dal quattro al dieci gennaio anzi no all'undici perché lunedì mi arriva il corriere ecco "
               "e che riapriamo martedì dodici e poi sotto cioè in fondo ci metti buon anno a tutti e niente me lo lasci sul desktop grazie")

    def controlla(self, r):
        quali = [p for p in self.nuovi() if p.suffix.lower() == ".docx"]
        numero = lambda t, n, parola: bool(re.search(rf"(?<!\d)0?{n}(?!\d)|\b{parola}\b", t))  # noqa: E731
        ci = {"il nome del negozio": lambda t: bool(re.search(r"merceria[\s,:-]*verdolini", t)), "chiusi per ferie": lambda t: bool(re.search(r"chius", t)) and "feri" in t, "dal 4 all'11 gennaio": lambda t: numero(t, 4, "quattro") and numero(t, 11, "undici") and "gennaio" in t or
              ha_giorno(t, 4, 1) and ha_giorno(t, 11, 1), "si riapre il 12": lambda t: numero(t, 12, "dodici") and bool(re.search(r"riap|torniamo|rivediamo|riprend|vi aspettiamo|di nuovo apert", t)), "buon anno": lambda t: "buon anno" in t or "felice anno" in t}
        testi = {p: re.sub(r"\s+", " ", piano(testo_di(p))) for p in quali}
        t = max(testi.values(), key=lambda x: sum(bool(f(x)) for f in ci.values()), default="")
        return ([("un documento Word sul desktop", any(C.SCRIVANIA in p.parents and testi[p] for p in quali), nomi(self.nuovi()))] + [(k, bool(f(t)), t[:300]) for k, f in ci.items()]
                + [("il 10 non c'entra piu'", bool(t) and not numero(t, 10, "dieci"), t[:300]), ("i fatti suoi non ci sono", bool(t) and "corriere" not in t and "anzi" not in t, "")])

    def prepara(self):
        self.fotografa()


LAVORI = {c.nome: c for c in (Lisbona, Campagna, Licei, Cantieri, Soci, Bolle, Mensa, Battistrada, Riconsegna, Contatore, Furgone, Cassetta, Misure, Canti, Ricordi, Convocazione, Listino, Pressione, Copiati, Tecnico, Tennis,
                              Esaurita, Battute, Cartello)}
POSTI = {n: i for i, n in enumerate(LAVORI, 1)}
