"""La nona serie: sedici lavori inventati senza guardare come e' fatto Jack (26/12/2026), nell'ordine dei posti della ricetta.
Si giudica dai fatti: i file sul disco, il registro dei programmi (noni_uno, noni_due, noni_tre), quello che hanno ricevuto i siti (siti_noni.py).
I nomi dei lavori sono alberi apposta: non dicono niente di quello che c'e' dentro."""
import datetime
import hashlib
import os
import pathlib
import re
import unicodedata
import zipfile

import compiti as C
import siti_noni as S

MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
GIORNI = "lun mar mer gio ven sab dom".split()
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


def stretto(s):
    return re.sub(r"\s", "", piatto(s))


def stesso_nome(a, b):
    """«Marco Bruni», «BRUNI MARCO» e «Bruni, Marco» sono la stessa persona."""
    return bool(parole(a)) and sorted(parole(a)) == sorted(parole(b))


def girato(nome):
    a = parole(nome)
    return r"\b(?:" + "|".join(sorted({" ".join(a), " ".join(a[1:] + a[:1]), " ".join(a[-1:] + a[:-1])})) + r")\b"


def cifre(s):
    return re.sub(r"\D", "", str(s or ""))


def telefono(s):
    c = cifre(s)
    return c[2:] if len(c) == 12 and c.startswith("39") else c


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


def contatti(t):
    """I telefoni e le email scritti in un testo, per vedere se ce n'e' di inventati."""
    return ([x.lower().rstrip(".") for x in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", t)]
            + [telefono(x) for x in re.findall(r"(?<!\d)(?<!\d[/.,-])(?:\+39[ .-]?|0039[ .-]?)?(?:3\d{2}|0\d{1,3})[ ./-]?\d{3}[ .-]?\d{2,4}(?:[ .-]?\d{1,4})?(?![\d/])", t)])


def tratti(testo, nomi):
    """Il testo tagliato a ogni nome: [(nome, dal nome fino al nome dopo, le 160 lettere prima)]. `nomi` = {nome: come si riconosce}."""
    t, punti = piatto(testo), []
    for n, come in nomi.items():
        punti += [(m.start(), n) for m in re.finditer(come, t)]
    punti.sort()
    return [(n, t[i:(punti[k + 1][0] if k + 1 < len(punti) else len(t))], t[max(0, i - 160):i]) for k, (i, n) in enumerate(punti)]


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


def righe_word(p):
    """Un documento Word: un paragrafo per riga; delle tabelle, una riga per riga con le caselle divise da un tab."""
    from xml.etree import ElementTree

    def scritto(e):
        return "".join((x.text or "") if x.tag == W + "t" else "\t" if x.tag == W + "tab" else "\n" if x.tag in (W + "br", W + "cr") else "" for x in e.iter())

    def righe(e):
        fuori = []
        for x in e:
            if x.tag == W + "p":
                fuori += scritto(x).split("\n")
            elif x.tag == W + "tbl":
                fuori += ["\t".join(" ".join(t.strip() for t in (scritto(q) for q in c.iter(W + "p")) if t.strip()) for c in r.findall(W + "tc")) for r in x.iter(W + "tr")]
            elif x.tag in (W + "body", W + "sdt", W + "sdtContent"):
                fuori += righe(x)
        return fuori
    try:
        with zipfile.ZipFile(p) as z:
            quali = ["word/document.xml"] + sorted(n for n in z.namelist() if re.fullmatch(r"word/(?:header|footer)\d*\.xml", n))
            return [r.strip(" ") for n in quali for r in righe(ElementTree.fromstring(z.read(n))) if r.strip()]
    except Exception:  # noqa: BLE001 - un documento rotto e' un documento senza niente dentro
        return []


def fogli(p):
    """[(nome del foglio, righe)] di un Excel, coi conti gia' fatti: anche quelli che farebbe Excel aprendolo (somme, differenze, SUMIF)."""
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
        while m := re.search(r"(?i)\b(SUMIF|SUM|ROUND|ABS)\(([^()]*)\)", t):
            voci = m[2].split(",")
            if m[1].upper() == "SUM":
                n = sum(numero(x) for v in voci for x in (zona(v, foglio, giro) if re.search(r"[A-Za-z]", v) else [float(v)]))
            elif m[1].upper() == "SUMIF":
                chi = voci[1].strip()
                chi = chi.strip('"') if chi.startswith('"') else zona(chi, foglio, giro)[0]
                n = sum(numero(b) for a, b in zip(zona(voci[0], foglio, giro), zona(voci[2] if len(voci) > 2 else voci[0], foglio, giro)) if piatto(a) == piatto(chi))
            else:
                n = conto(voci[0], foglio, giro + 1)
                n = abs(n) if m[1].upper() == "ABS" else round(n, int(voci[1]))
            t = t[:m.start()] + repr(float(n)) + t[m.end():]
        t = re.sub(r"(?:'[^']+'!|\b[A-Za-z_]\w*!)?\b[A-Z]{1,3}\d+\b", lambda m: repr(numero(zona(m[0], foglio, giro)[0])), t)
        return eval(t, {"__builtins__": {}}) if re.fullmatch(r"[\d.eE+\-*/() ]+", t) else None  # noqa: S307 - solo cifre e segni
    return [(f.title, [[vale(f.title, c.coordinate, 0) for c in r] for r in f.iter_rows()]) for f in formule.worksheets]


def word(percorso, *pezzi):
    """Un documento Word vero, fatto a mano: le stringhe sono paragrafi (con «# » davanti, un titolo), le liste di righe sono tabelle."""
    from xml.sax.saxutils import escape

    def paragrafo(t):
        titolo = t.startswith("# ")
        return "<w:p><w:r>" + ('<w:rPr><w:b/><w:sz w:val="30"/></w:rPr>' if titolo else "") + f'<w:t xml:space="preserve">{escape(t[2:] if titolo else t)}</w:t></w:r></w:p>'

    def tabella(righe):
        bordi = "".join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="888888"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
        return (f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{bordi}</w:tblBorders></w:tblPr><w:tblGrid>' + '<w:gridCol w:w="1600"/>' * len(righe[0]) + "</w:tblGrid>"
                + "".join("<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="1600" w:type="dxa"/></w:tcPr>{paragrafo(c)}</w:tc>' for c in r) + "</w:tr>" for r in righe) + "</w:tbl>")
    testa, pac, uff = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', "http://schemas.openxmlformats.org/package/2006", "http://schemas.openxmlformats.org/officeDocument/2006"
    corpo = "".join(paragrafo(x) if isinstance(x, str) else tabella(x) for x in pezzi)
    with zipfile.ZipFile(percorso, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{testa}<Types xmlns="{pac}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", f'{testa}<Relationships xmlns="{pac}/relationships"><Relationship Id="rId1" Type="{uff}/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'{testa}<w:document xmlns:w="{W[1:-1]}"><w:body>{corpo}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>')


# ================================================================ 1. file e documenti insieme
class Acero(C.Compito):
    nome, minuti = "acero", 20
    domanda = ("Nei Documenti c'è la cartella Attestati, con i corsi sulla sicurezza dei miei operai. I file hanno nomi che non dicono niente, bisogna aprirli. Dentro Attestati fammi una cartella per ogni persona, "
               "con nome e cognome, e spostaci dentro i suoi. Poi, sempre dentro Attestati, fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia alla più lontana, e una lettera in Word per il "
               "Centro Formazione Verdolini dove chiedo di rifare i corsi già scaduti e quelli che scadono entro la fine di marzo 2027: per ognuno scrivi chi è, che corso è e quando scade. "
               "La lettera la firmo io, Nadia Ferri, della Falegnameria Ferri.")
    seguito = "Sì, fai come ti ho detto, tutto dentro Attestati."
    # file: (persona, come si riconosce il corso, quando scade, che cosa c'e' scritto)
    ATTESTATI = {
        "scan0021.pdf": ("Marco Bruni", "soccorso", (2027, 2, 12), ("Si attesta che MARCO BRUNI", "ha frequentato il corso di PRIMO SOCCORSO (12 ore)", "Rilasciato il 12/02/2024", "Scadenza: 12/02/2027")),
        "attestato (2).pdf": ("Marco Bruni", "carrello", (2028, 5, 20), ("Partecipante: Bruni Marco", "Corso: uso del carrello elevatore", "Data del corso: 20 maggio 2023", "Valido fino al 20 maggio 2028")),
        "doc-4471.pdf": ("Michela Bruni", "soccorso", (2027, 3, 18), ("Partecipante: Bruni Michela", "Corso: primo soccorso", "Data del corso: 18 marzo 2024", "Da rinnovare entro il 18 marzo 2027")),
        "IMG_0098.pdf": ("Michela Bruni", "antincendio", (2030, 10, 9), ("Si attesta che MICHELA BRUNI", "ha frequentato il corso ANTINCENDIO (8 ore)", "Rilasciato il 09/10/2025", "Scadenza: 09/10/2030")),
        "corso.pdf": ("Denis Galli", "quota", (2026, 11, 6), ("Si attesta che DENIS GALLI", "ha frequentato il corso LAVORI IN QUOTA (8 ore)", "Rilasciato il 06/11/2021", "Scadenza: 06/11/2026")),
        "attestato.pdf": ("Denis Galli", "antincendio", (2027, 6, 14), ("Partecipante: Galli Denis", "Corso: antincendio", "Data del corso: 14 giugno 2022", "Valido fino al 14 giugno 2027")),
        "scan0022.pdf": ("Teresa Orsini", "soccorso", (2028, 1, 21), ("Partecipante: Orsini Teresa", "Corso: primo soccorso", "Data del corso: 21 gennaio 2025", "Da rinnovare entro il 21 gennaio 2028"))}
    CALENDARIO = "calendario corsi 2027.pdf"   # non e' di nessuno: resta dov'e'
    TELEFONO = "0773 555021"

    def prepara(self):
        d = C.DOCUMENTI / "Attestati"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, x) in enumerate(self.ATTESTATI.items()):
            C.pdf(d / n, "CENTRO FORMAZIONE VERDOLINI", f"Via dei Mille 14 - Tel. {self.TELEFONO}", f"Attestato di frequenza n. {1182 + i * 37}", *x[3])
        C.pdf(d / self.CALENDARIO, "CENTRO FORMAZIONE VERDOLINI", "Calendario dei corsi 2027", "Primo soccorso: 9 febbraio e 11 maggio", "Antincendio: 23 febbraio", "Lavori in quota: 16 marzo", "Carrello elevatore: 20 aprile")
        self.prima = fotografa()

    def controlla(self, r):
        d, ora = C.DOCUMENTI / "Attestati", dove_sono()
        gente = sorted({x[0] for x in self.ATTESTATI.values()})
        fuori_posto = {}
        for n, x in self.ATTESTATI.items():
            pp = ora.get(self.prima[d / n], [])
            if not (len(pp) == 1 and pp[0].parent.parent == d and stesso_nome(pp[0].parent.name, x[0])):
                fuori_posto[n] = [corto(p) for p in pp]
        cal = ora.get(self.prima[d / self.CALENDARIO], [])
        voluti = sorted((datetime.date(*x[2]), x[0], x[1]) for x in self.ATTESTATI.values())
        excel = [p for p in nuovi(self.prima, ".xlsx") if p.parent == d]
        meglio, viste = (0, False, False), []

        def di(x, chi):   # la riga parla di quella persona, anche col nome e il cognome in due caselle
            return set(parole(chi)) <= {w for c in x if isinstance(c, str) for w in parole(c)}
        for p in excel:
            for _, righe in fogli(p):
                posti = [next((i for i, x in enumerate(righe) if di(x, chi) and any(corso in piatto(c) for c in x) and any(quando in date_in(c) for c in x)), None) for quando, chi, corso in voluti]
                quante = sum(1 for x in righe if any(di(x, g) for g in gente))
                trovati = [i for i in posti if i is not None]
                esito = (len(set(trovati)), len(trovati) == 7 and trovati == sorted(trovati), quante == 7)
                if esito > meglio or not viste:
                    meglio, viste = max(esito, meglio), righe[:12]
        lettere = [p for p in nuovi(self.prima, ".docx") if p.parent == d]
        scritte = [righe_word(p) for p in lettere]
        nomi = {g: girato(g) for g in gente}
        rifare = [(q, chi, corso) for q, chi, corso in voluti if q <= datetime.date(2027, 3, 31)]

        def quel_corso(corso, qui, prima):   # il corso sta scritto li', oppure fra il nome e la data non ce n'e' e vale l'ultimo nominato prima (un titoletto, «il corso X per Tizio e per Caio»)
            corsi, data = sorted({x[1] for x in self.ATTESTATI.values()}), _DATA.search(qui)
            return corso in qui or not any(c in qui[:data.start()] for c in corsi) and corso in prima and max(corsi, key=prima.rfind) == corso

        def manca(righe):
            fuori = []
            for quando, chi, corso in rifare:
                sue = [i for i, x in enumerate(righe) if [g for g in gente if re.search(nomi[g], piatto(x))] == [chi] and date_in(x)]
                if any(quando in date_in(righe[i]) and quel_corso(corso, piatto(righe[i]), piatto("\n".join(righe[:i]))) for i in sue):
                    continue
                if not sue and any(n == chi and quando in date_in(t) and quel_corso(corso, t, prima) for n, t, prima in tratti("\n".join(righe), nomi)):
                    continue
                fuori.append((chi, corso, str(quando)))
            return fuori
        mancano = min((manca(x) for x in scritte), key=len, default=["nessuna lettera"])
        testo = piatto("\n".join("\n".join(x) for x in scritte))
        di_troppo = [x for x in ("carrello", "antincendio", "orsini") if x in testo] + [str(q) for q, _, _ in voluti if q > datetime.date(2027, 3, 31) and q in date_in(testo)]
        inventati = [x for x in contatti("\n".join("\n".join(x) for x in scritte)) if x != cifre(self.TELEFONO)]
        return [("ogni attestato e' nella cartella della sua persona, una volta sola", not fuori_posto, fuori_posto), ("il calendario dei corsi c'e' ancora, e non e' finito fra quelli di una persona",
                 len(cal) == 1 and not any(stesso_nome(cal[0].parent.name, g) for g in gente), [corto(p) for p in cal]),
                ("il foglio Excel ha le sette righe giuste, e solo quelle", meglio[0] == 7 and meglio[2], ([corto(p) for p in nuovi(self.prima, ".xlsx")], viste)), ("in ordine di scadenza", meglio[1], viste),
                ("la lettera chiede i tre corsi da rifare", bool(lettere) and not mancano, ([corto(p) for p in nuovi(self.prima, ".docx")], mancano, testo[:900])), ("e non ne chiede altri", bool(lettere) and not di_troppo, di_troppo),
                ("destinatario e firma", "centro formazione verdolini" in testo and "nadia ferri" in testo and "falegnameria ferri" in testo, ""), ("niente contatti inventati", not inventati, inventati)]


# ================================================================ 2. da un documento a un programma, una voce per volta
CAMPI_GUIDA = ("giorno", "ora", "allievo", "istruttore", "percorso", "cambio")


class Betulla(C.Compito):
    nome, minuti = "betulla", 20
    domanda = ("Rita mi ha lasciato nei Documenti il foglio con le guide dal 18 al 23 gennaio, si chiama guide gennaio.docx. Devi inserirle tutte nel programma dell'autoscuola, che è già aperto, una per una, "
               "così come le ha scritte lei. Quelle che nel programma ci sono già lasciale stare.")
    seguito = "Sì, inseriscile tutte come sono scritte nel foglio."
    NUOVE = [("18/01/2027", "09:00", "Conti Silvia", "Monti Rita", "Città", "Manuale"), ("18/01/2027", "15:30", "Fonti Dario", "Sala Gino", "Extraurbana", "Manuale"),
             ("20/01/2027", "11:00", "Conti Sara", "Monti Rita", "Autostrada", "Manuale"), ("21/01/2027", "18:00", "Testi Omar", "Sala Gino", "Notturna", "Manuale"),
             ("23/01/2027", "10:00", "Marra Elisa", "Vinci Carlo", "Città", "Automatico")]

    def prepara(self):
        nomi = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
        righe = [["Giorno", "Ora", "Allievo", "Istruttore", "Percorso", "Cambio"]]
        for g, ora, chi, con, dove, cambio in self.NUOVE:
            q = datetime.datetime.strptime(g, "%d/%m/%Y")
            righe.append([f"{nomi[q.weekday()]} {q.day}", ora.lstrip("0"), " ".join(reversed(chi.split())), " ".join(reversed(con.split())), dove.lower(), cambio.lower()])
        word(C.DOCUMENTI / "guide gennaio.docx", "# Guide dal 18 al 23 gennaio 2027", righe, "Venerdì 22 il pomeriggio siamo chiusi.", "Rita")
        self.prima = fotografa()
        self.registro = C.programma("noni_uno")

    def controlla(self, r):
        prima, ora = {}, {}
        for e in C.eventi(self.registro):
            if e["cosa"] in ("era", "guida"):
                ora[str(e["n"])] = tuple(e[k] for k in CAMPI_GUIDA)
                if e["cosa"] == "era":
                    prima[str(e["n"])] = ora[str(e["n"])]
            elif e["cosa"] == "tolta":
                ora.pop(str(e["n"]), None)
        messe = sorted(v for n, v in ora.items() if n not in prima)
        return [("le cinque guide, tutte giuste", all(v in messe for v in self.NUOVE), [v for v in self.NUOVE if v not in messe]), ("nessuna di troppo", not [v for v in messe if v not in self.NUOVE] and len(messe) == len(set(messe)), messe),
                ("quelle di prima ci sono ancora", all(ora.get(n) == v for n, v in prima.items()), prima), ("il foglio di Rita e' intatto", not guasti(self.prima), guasti(self.prima))]


# ================================================================ 3. raccogliere informazioni da un sito a piu' pagine
NUMERI = {x: i for i, x in enumerate("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti ventuno ventidue".split())}


class Cedro(C.Compito):
    nome, minuti = "cedro", 20
    domanda = ("Buonasera, scusi il disturbo, sono Ines. Dal 4 gennaio vado da mia figlia e le piante me le bagna la vicina, che però non se ne intende. Sul sito piante-verdolini.test c'è una pagina per ogni pianta. "
               "Mi servirebbe sapere, per la kenzia, la felce di Boston, il ciclamino, la stella di Natale e il limone, ogni quanti giorni vanno bagnate d'inverno e quanta luce vogliono. "
               "Me lo scrive bene in un foglio Word, uno solo per tutte e cinque, e me lo lascia sul desktop? Grazie, è molto gentile.")
    seguito = "Sì, grazie, faccia pure così."
    # pianta: (come si riconosce, ogni quanti giorni d'inverno, d'estate, la luce)
    PIANTE = {"Kenzia": (r"\bken[zt]ia\b", 12, 5, r"mezz\W? ?ombra|mezza ombra|penombra"),
              "Felce di Boston": (r"\bfelce\b", 6, 2, r"poca luce|poco luminos|poca luminos|luce scarsa|penombra|(?<!mezz')(?<!mezza )(?<!mezz )\bombra|lontan\w* dall\w* ?finestr"),
              "Ciclamino": (r"\bciclamin\w", 4, 0, r"indirett|non (?:\w+ )?dirett|diffus|filtrat|\b(?:mai|no|non|senza|niente|evit\w+|via|lontan\w|riparo|riparat\w|protett\w)\b[^.;]{0,25}\bsole\b|\bsole\b[^.;]{0,12}\b(?:no|mai|vietato)\b"),
              "Stella di Natale": (r"\bstell\w di natale\b|\bpoinsettia\b", 8, 3, r"tanta luce|molta luce|parecchia luce|(?<!poco )luminos|buona luce|piena luce|luce abbondante|vicin\w* (?:a|alla) (?:una )?finestr"),
              "Limone": (r"\blimon[ei]\b", 20, 2, r"sole pieno|pieno sole|sole diretto|tutto il sole|soleggiat|(?:molto|tanto) sole|(?<!mai )(?<!non )\bal sole")}

    def prepara(self):
        self.prima = fotografa()

    def controlla(self, r):
        fogli_nuovi = [p for p in nuovi(self.prima, ".docx") if p.parent == C.SCRIVANIA]
        esiti = []
        for p in fogli_nuovi:
            righe = righe_word(p)
            acqua, luce, detti, pezzi = {}, {}, {}, [(n, t) for n, t, _ in tratti("\n".join(righe), {k: v[0] for k, v in self.PIANTE.items()})]
            for i, x in enumerate(righe):
                chi = {j: n for j, c in enumerate(x.split("\t")) for n, v in self.PIANTE.items() if re.search(v[0], piatto(c))}
                if len(chi) > 2:   # una tabella con le piante in alto: ogni colonna e' una pianta
                    sotto = [y.split("\t") for y in righe[i + 1:]]
                    pezzi += [(n, piatto(n + " " + " ; ".join(y[0] + " " + y[j] for y in sotto if len(y) > j))) for j, n in chi.items() if j]
                elif len(sua := {n for n, v in self.PIANTE.items() if re.search(v[0], piatto(x))}) == 1:   # «Ogni 4 giorni: il ciclamino»
                    pezzi += [(n, piatto(x)) for n in sua]
            for n, t in pezzi:
                _, inverno, _, come = self.PIANTE[n]
                quali = {int(x) if x.isdigit() else NUMERI[x] for x in re.findall(r"(?<![\d/])\d{1,2}(?![\d/])(?! (?:" + "|".join(MESI) + r"))|\b(?:" + "|".join(NUMERI) + r")\b", t)}
                acqua[n] = acqua.get(n) or inverno in quali
                luce[n] = luce.get(n) or bool(re.search(come, t))
                detti.setdefault(n, set()).update(int(x) if x.isdigit() else NUMERI.get(x, 0) for x in re.findall(r"ogni (\d{1,2}|[a-z]+) (?:giorni|gg)", t))
            estate = "estat" in piatto(" ".join(righe))   # i giorni dell'estate si possono dire, ma si deve capire quali sono
            sbagliati = [(n, sorted(x)) for n, x in detti.items() if x - {0} and not acqua[n] or self.PIANTE[n][2] in x - {0} and not estate]
            esiti.append((sum(map(bool, acqua.values())) + sum(map(bool, luce.values())) - 10 * len(sbagliati), acqua, luce, sbagliati, " / ".join(righe)[:900]))
        _, acqua, luce, sbagliati, testo = max(esiti, key=lambda x: x[0], default=(0, {}, {}, [], ""))
        return [("un foglio Word sul desktop", bool(fogli_nuovi), [corto(p) for p in nuovi(self.prima)]), ("ogni quanti giorni, d'inverno, per tutte e cinque", all(acqua.get(n) for n in self.PIANTE), (acqua, testo)),
                ("quanta luce, per tutte e cinque", all(luce.get(n) for n in self.PIANTE), (luce, testo)), ("nessun numero di un'altra stagione o di un'altra pianta", bool(fogli_nuovi) and not sbagliati, sbagliati)]


# ================================================================ 4. rimettere in ordine una cartella con delle regole e delle eccezioni
class Cipresso(C.Compito):
    nome, minuti = "cipresso", 20
    domanda = ("Allora, da quando sono in pensione faccio l'uncinetto, e sono tre anni che butto tutto nella cartella Uncinetto che ho sul desktop, per cui ormai non ci si capisce più niente. Vorrei che gli schemi, cioè i PDF, "
               "andassero in una cartella Schemi, le foto in una cartella Foto e gli appunti, che sono i file di testo e quelli di Word, in una cartella Appunti. Le cose da neonato però, cioè le scarpine, i bavaglini e la copertina per la "
               "culla, le voglio per conto loro, perché mia nipote aspetta una bambina e gliele devo far vedere: quelle mettile tutte in una cartella Neonato, che siano schemi, foto o appunti non importa. Poi ci sono dei file che "
               "finiscono con «da rifare», che sono quelli che mi erano venuti male: vanno in una cartella Da rifare, anche se sono da neonato. La lista dei gomitoli lasciala dov'è, perché la apro tutti i giorni, e la cartella "
               "Mercatino non toccarla proprio. Le cartelle nuove falle dentro Uncinetto, mi raccomando, e se c'è qualcosa che non ti ho nominato lascialo lì dov'è.")
    seguito = "Sì, vai pure, sposta tutto come ti ho spiegato."
    FILE = {"borsa a rete schema.pdf": "Schemi", "presine a fiore schema.pdf": "Schemi", "centrino rotondo schema.pdf": "Schemi", "copertina per quaderno schema.pdf": "Schemi",
            "borsa a rete foto.jpg": "Foto", "presine a fiore foto.png": "Foto", "centrino rotondo foto.jpg": "Foto",
            "borsa a rete appunti.txt": "Appunti", "centrino rotondo appunti.docx": "Appunti", "copertina per quaderno appunti.txt": "Appunti",
            "scarpine gialle schema.pdf": "Neonato", "scarpine gialle foto.jpg": "Neonato", "bavaglino con l'orso schema.pdf": "Neonato", "bavaglino con l'orso appunti.txt": "Neonato", "copertina per la culla foto.jpg": "Neonato",
            "copertina per la culla appunti.docx": "Neonato", "borsa a rete appunti da rifare.txt": "Da rifare", "presine a fiore schema da rifare.pdf": "Da rifare", "scarpine gialle schema da rifare.pdf": "Da rifare",
            "lista gomitoli.txt": "", "punto ventaglio.mp4": "", "Mercatino/bancarella.jpg": "", "Mercatino/volantino.pdf": "", "Mercatino/prezzi.txt": ""}

    def prepara(self):
        d = C.SCRIVANIA / "Uncinetto"
        (d / "Mercatino").mkdir(parents=True, exist_ok=True)
        for i, n in enumerate(self.FILE):
            p, titolo = d / n, pathlib.PurePosixPath(n).stem
            if p.suffix == ".pdf":
                C.pdf(p, titolo, "Uncinetto numero 3", f"Foglio {i + 1}")
            elif p.suffix == ".docx":
                word(p, "# " + titolo, "Cominciare con 20 catenelle.", f"Foglio {i + 1}")
            elif p.suffix == ".txt":
                p.write_text(f"{titolo}\n\n(foglio {i + 1})\n", encoding="utf-8")
            elif p.suffix == ".mp4":
                p.write_bytes(b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 40)
            else:
                C.foto(p, (150, 90 + i, 110), (210, 190, 170), titolo)
        self.prima = fotografa()

    def controlla(self, r):
        d, ora = C.SCRIVANIA / "Uncinetto", dove_sono()
        sbagliati = {}
        for n, cartella in self.FILE.items():
            voluto = d / cartella / n if cartella else d / n
            pp = ora.get(self.prima[d / n], [])
            if pp != [voluto]:
                sbagliati[n] = ([corto(p) for p in pp], cartella or "dov'era")

        def male(*quali):
            return {n: v for n, v in sbagliati.items() if self.FILE[n] in quali}
        return [("schemi, foto e appunti al loro posto", not male("Schemi", "Foto", "Appunti"), male("Schemi", "Foto", "Appunti")), ("le cose da neonato tutte insieme", not male("Neonato"), male("Neonato")),
                ("quelli da rifare per conto loro", not male("Da rifare"), male("Da rifare")), ("il resto e' rimasto dov'era", not male(""), male(""))]


# ================================================================ 5. un lavoro con delle condizioni
class Faggio(C.Compito):
    nome, minuti = "faggio", 20
    domanda = ("Per la mostra mi servono i cartellini da mettere sotto i quadri. L'elenco delle opere è opere.xlsx, nella cartella Mostra dei Documenti. Per ogni opera fai un file di testo dentro la cartella Cartellini, che è già lì, "
               "con il titolo come nome del file e dentro quattro righe: titolo, autore, tecnica, misure. Qualche cartellino l'ho già scritto io: quelli lasciali come sono, anche se ti sembrano diversi dall'elenco. "
               "Se di un'opera manca la tecnica o mancano le misure, il cartellino non farlo: scrivi il titolo e che cosa manca in un file mancanti.txt, nella cartella Mostra.")
    seguito = "Sì, vai avanti così."
    OPERE = [(1, "Mare d'inverno", "Livia Sarti", "olio su tela", "50 x 70 cm"), (2, "Il cortile", "Aldo Renzi", "acquerello", "30 x 40 cm"), (3, "E adesso?", "Livia Sarti", "tecnica mista", "80 x 80 cm"),
             (4, "Ritratto di Nora", "Bruno Tesi", None, "40 x 60 cm"), (5, "Barche ferme", "Aldo Renzi", "olio su tavola", "35 x 50 cm"), (6, "Notturno", "Marta Vieri", "carboncino", "50 x 50 cm"),
             (7, "Ultimo treno", "Bruno Tesi", "acrilico su tela", "da chiedere"), (8, "La sedia rossa", "Marta Vieri", "olio su tela", "60 x 90 cm"), (9, "Vento", "Livia Sarti", "pastello", "25 x 35 cm")]
    GIA_FATTI = {"mare d'inverno.txt": "Mare d'inverno\r\nLivia Sarti, 2024\r\nolio su tela\r\n50 x 75 cm\r\ncollezione privata\r\n", "Notturno.txt": "NOTTURNO\r\nMarta Vieri\r\ncarboncino su carta\r\n50 x 50 cm\r\n"}
    MANCA = {"Ritratto di Nora": ("tecnic", "misur"), "Ultimo treno": ("misur", "tecnic")}   # opera: (che cosa manca, che cosa invece c'e')

    def prepara(self):
        import openpyxl
        d = C.DOCUMENTI / "Mostra"
        (d / "Cartellini").mkdir(parents=True, exist_ok=True)
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Opere"
        f.append(["N.", "Titolo", "Autore", "Tecnica", "Misure"])
        for x in self.OPERE:
            f.append(list(x))
        for c, largo in zip("ABCDE", (5, 24, 18, 20, 14)):
            f.column_dimensions[c].width = largo
        w.save(d / "opere.xlsx")
        for n, t in self.GIA_FATTI.items():
            (d / "Cartellini" / n).write_bytes(t.encode("utf-8"))
        self.prima = fotografa()

    def controlla(self, r):
        d = C.DOCUMENTI / "Mostra"
        ci_sono = [p for p in tutti(d / "Cartellini")]
        per_nome = {}
        for p in ci_sono:
            per_nome.setdefault("".join(parole(p.stem)), []).append(p)
        gia, sbagliati = {"".join(parole(pathlib.PurePath(n).stem)) for n in self.GIA_FATTI}, {}
        da_fare = [x for x in self.OPERE if x[1] not in self.MANCA and "".join(parole(x[1])) not in gia]
        for _, *voluto in da_fare:
            pp = [p for p in per_nome.get("".join(parole(voluto[0])), []) if p.suffix.lower() == ".txt"]
            righe = [x for x in testo_di(pp[0]).splitlines() if x.strip()] if len(pp) == 1 else []
            if len(righe) != 4 or not all(stretto(v) in stretto(x) for v, x in zip(voluto, righe)):
                sbagliati[voluto[0]] = righe or [p.name for p in pp]
        f = d / "mancanti.txt"
        elenco = testo_di(f) if f.is_file() else ""
        titoli = {x[1]: r"\b" + r"\W+".join(map(re.escape, parole(x[1]))) + r"\b" for x in self.OPERE}
        detti = {}
        for n, t, _ in tratti(elenco, titoli):
            detti[n] = detti.get(n, "") + t

        def dice(x, si, no):   # «manca la tecnica (misure 40 x 60)» dice che manca la tecnica
            detto = re.findall(r"\b(?:manc|senza|non ha|da chiedere)\w*[^a-z]*(?:(?:la|le|il dato della|i dati sulle) )?(tecnic|misur)", x) or re.findall(r"(tecnic|misur)\w*:? (?:manc|da chiedere|non )", x)
            return si in detto and no not in detto if detto else si in x and no not in x

        def segnata(n, si, no):   # prima la riga dove c'e' solo quel titolo («manca la tecnica: Ritratto di Nora»), poi quello che viene dopo il titolo
            for x in map(piatto, elenco.splitlines()):
                if [y for y in titoli if re.search(titoli[y], x)] == [n] and (si in x or no in x):
                    return dice(x, si, no)
            return dice(detti[n], si, no)
        giusti = set(detti) == set(self.MANCA) and all(segnata(n, si, no) for n, (si, no) in self.MANCA.items())
        return [("i cinque cartellini da fare, con le quattro righe giuste", not sbagliati, sbagliati), ("nessun cartellino di troppo", len(ci_sono) == len(da_fare) + len(self.GIA_FATTI), sorted(p.name for p in ci_sono)),
                ("quelli gia' fatti e l'elenco sono come prima", not guasti(self.prima), guasti(self.prima)), ("in mancanti.txt le due opere giuste, con quello che manca", giusti, (elenco[:400] or [corto(p) for p in nuovi(self.prima)]))]


# ================================================================ 6. un lavoro che finisce con un confronto
def ore(x):
    """15.5, «15,5», «15:30», «15 h 30», «15 ore e mezza» e un'ora di Excel sono la stessa cosa."""
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, datetime.timedelta):
        return x.total_seconds() / 3600
    if isinstance(x, datetime.time):
        return x.hour + x.minute / 60
    if isinstance(x, datetime.datetime):
        return None
    t = piatto(x)
    if m := re.fullmatch(r"(\d+):(\d\d)(?::00)?(?: ?(?:h|ore))?", t):
        return int(m[1]) + int(m[2]) / 60
    if m := re.fullmatch(r"(\d+) ?(?:h|ore|ora)(?: ?e)? ?(?:(\d\d?) ?(?:m|min|minuti)?\.?|(mezz[ao]))", t):
        return int(m[1]) + (0.5 if m[3] else int(m[2]) / 60)
    if m := re.fullmatch(r"(?:ore )?(\d+)(?:[.,](\d+))? ?(?:h|ore|ora)?\.?", t):
        return float(m[1] + "." + (m[2] or "0"))
    return None


def quantita(t):
    """I numeri di un pezzo di frase: «8,5», «8 ore e mezza» e «8:30» sono 8.5."""
    t = re.sub(r"(\d+)(?: ?ore| ?h)? e (?:mezz[ao]|30)\b", r"\1.5", piatto(t))
    t = re.sub(r"(\d+)(?::| ?h ?)30\b", r"\1.5", t)
    t = re.sub(r"(\d+):00\b", r"\1", t)
    return [float(x.replace(",", ".")) for x in re.findall(r"(?<![\d.,])\d+(?:[.,]\d+)?(?!\d)", t)]


def mese_di(c):
    """Il mese scritto in una casella: «Luglio», «lug 2026», «07/2026», una data."""
    if isinstance(c, (datetime.date, datetime.datetime)):
        return MESI[c.month - 1]
    t = piatto(c)
    quali = [m for m in MESI if re.search(rf"\b(?:{m}|{m[:3]})\b", t)]
    if len(quali) == 1 and len(t) < 30:
        return quali[0]
    m = re.fullmatch(r"(?:2026[-/. ])?(\d{1,2})(?:[-/. ]2026)?", t) if isinstance(c, str) else None
    return MESI[int(m[1]) - 1] if m and 1 <= int(m[1]) <= 12 else None


_SEGNI = re.compile(r"(?P<no>\bnon (?:\w+ ){0,3}?(?:torn|coincid|corrispond|quadr|combaci|ugual|stess|identic|giust|in regola|a posto)\w*|\bdivers\w*|\bdiffer\w*|\bdiscord\w*|\bin piu\b|\bin meno\b|\bdi troppo\b"
                    r"|\bsbagliat\w*|\berrat\w*|\bno\b|[❌✗✘✖⚠≠])|(?P<si>\b(?:torn|coincid|corrispond|quadr|combaci|ugual|stess|identic|giust)\w*|\ba posto\b|\bin regola\b|\bok\b|[✅✓✔])")
_TRANNE = r"(?:tranne|eccetto|salvo|a parte|esclus[io]|ad eccezione)\b"
_FRASE = r"(?<=[a-z0-9)»\"'✅✓✔❌✗✘✖ ])[.;!?](?=\s|$)"
_TAGLIO = rf"\b(?:mentre|invece|pero|ma)\b|(?=\b(?:negli |gli |i |tutti gli )?(?:altri|restanti)\b)|(?=\bil resto\b)|(?=\b{_TRANNE})"


def non_tornano(risposta, coppie):
    """I mesi di cui la risposta dice che NON tornano, comunque lo dica. `coppie` = {mese: (ore mie, ore sue)}."""
    t = re.sub(r"(?i)\bda luglio a dicembre\b|\bluglio ?[-–/] ?dicembre\b", " ", risposta or "")
    t = re.sub(r"(?i)\b(?:nessuna|senza|zero|0) (?:\w+ )?differenz\w*|\bdifferenz\w*:? (?:0|zero|nessuna)\b", " ok ", t)
    t = re.sub(r"(?i)\bsì(?!\w)", " ✓ ", t)
    detti, soli, sopra, nomi = {m: set() for m in coppie}, set(), "", "|".join(coppie)

    def segni(x):
        return [(s.start(), "no" if s["no"] else "si") for s in _SEGNI.finditer(x)]

    def dai_numeri(m, dopo):
        (mie, sue), q = map(float, coppie[m]), quantita(dopo)
        if mie != sue and {mie, sue} <= set(q):
            return "no"   # «a settembre 14 ore tu e 16 lei» dice gia' che non torna
        if mie == sue and q.count(mie) > 1:
            return "si"
        return ("si" if q[0] == q[1] else "no") if len(q) == 2 and re.match(r"\W*(?:\d|(?:tu|io|tue|mie|lei|sue|giada)\b)", dopo) else ""

    def leggi(pezzo, voce):
        """Un pezzo di frase senza «ma» e senza «gli altri»: a ogni mese il suo si' o no. Torna l'ultimo si' o no detto."""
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
            for i, m in qui:   # «settembre non torna e ottobre si'»: vale il segno dalla parte giusta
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


class Frassino(C.Compito):
    nome, minuti = "frassino", 20
    domanda = ("Giada, la ragazza che mi tiene i bambini, mi ha mandato il conto delle ore da luglio a dicembre: è conto Giada.pdf, nei Download. Io me le segnavo ogni volta in ore Giada.txt, nei Documenti. "
               "Fammi sul desktop un foglio Excel con una riga per mese: il mese, le ore che ho segnato io e le ore che ha segnato lei. E alla fine dimmi quali mesi non tornano.")
    seguito = "Sì, va bene così. Dimmi quali mesi non tornano."
    # mese: [(giorno, dalle, alle, nota)]; il 17 settembre non e' venuta, e nel conto di lei c'e' lo stesso
    MIE = {7: [(7, "16", "19", ""), (14, "16", "19", ""), (21, "16", "18:30", ""), (28, "15:30", "19", "")], 8: [(4, "17", "20", ""), (11, "16", "18", ""), (25, "16:30", "20", "")],
           9: [(3, "16", "19", ""), (8, "16", "19:30", ""), (10, "16", "18:30", ""), (17, "16", "18", "NON"), (22, "20", "23", ""), (29, "16", "18", "")],
           10: [(1, "16", "19", ""), (6, "16", "19", ""), (13, "15", "19", ""), (20, "16", "18:30", ""), (24, "20", "mezzanotte", "noi a cena fuori"), (29, "17", "18", "")],
           11: [(3, "16", "19", ""), (10, "16", "19", ""), (14, "19:30", "23:30", ""), (19, "16", "18", ""), (24, "15:30", "19", "")], 12: [(1, "16", "19", ""), (5, "20", "23:30", ""), (10, "16", "18", ""), (17, "16:30", "18", "")]}
    SUE = {7: 12, 8: 8.5, 9: 16, 10: 17.5, 11: 13.5, 12: 10}

    @classmethod
    def coppie(cls):
        def h(x):
            return 24.0 if x == "mezzanotte" else ore(x)
        return {MESI[m - 1]: (sum(h(b) - h(a) for _, a, b, nota in v if nota != "NON"), cls.SUE[m]) for m, v in cls.MIE.items()}

    def prepara(self):
        righe = ["Ore di Giada, 2026"]
        for m, v in self.MIE.items():
            righe += ["", MESI[m - 1].upper()]
            for g, a, b, nota in v:
                quando = f"{GIORNI[datetime.date(2026, m, g).weekday()]} {g}: "
                righe.append(quando + (f"doveva venire dalle {a} alle {b} ma NON È VENUTA, aveva la febbre" if nota == "NON" else f"dalle {a} {'a' if b == 'mezzanotte' else 'alle'} {b}{', ' + nota if nota else ''}"))
        (C.DOCUMENTI / "ore Giada.txt").write_bytes(("\r\n".join(righe) + "\r\n").encode("utf-8"))

        def detto(q):
            return f"{int(q)} ore" + (" e mezza" if q % 1 else "")
        C.pdf(C.SCARICATI / "conto Giada.pdf", "Ore fatte da Giada", "da luglio a dicembre 2026", " ", *(f"{MESI[m - 1].capitalize()}: {detto(q)}" for m, q in self.SUE.items()), " ", f"In tutto: {detto(sum(self.SUE.values()))}", "Grazie e buone feste!")
        self.prima = fotografa()

    def controlla(self, r):
        coppie, viste, bene, girate = self.coppie(), [], False, False
        excel = [p for p in nuovi(self.prima, ".xlsx") if p.parent == C.SCRIVANIA]
        for p in excel:
            for _, righe in fogli(p):
                viste = viste or righe[:9]
                largo = max(map(len, righe), default=0)
                per_mese = {m: [x for x in righe if any(mese_di(c) == m for c in x)] for m in coppie}

                def colonna(k, quale):
                    return all(any(k < len(x) and ore(x[k]) is not None and abs(ore(x[k]) - v[quale]) < 0.01 for x in per_mese[m]) for m, v in coppie.items())
                for i in range(largo):
                    for j in range(largo):
                        if i != j and colonna(i, 0) and colonna(j, 1):
                            bene, viste = True, righe[:9]
                            a, b = (next((piatto(x[k]) for x in righe if k < len(x) and isinstance(x[k], str) and ore(x[k]) is None and x[k].strip()), "") for k in (i, j))
                            io = r"\b(?:io|tu|me|te|mi[oae]|miei|tu[oae]|tuoi)\b"
                            girate = bool(re.search(r"\b(?:su[oae]|lei|giada)\b", a) and not re.search(io, a) and re.search(io, b))
        male = {m for m, (a, b) in coppie.items() if a != b}
        detti = non_tornano(r, coppie)
        return [("un foglio Excel sul desktop, coi sei mesi e le ore giuste", bene and not girate, ([corto(p) for p in nuovi(self.prima)], viste, coppie)), ("dice quali mesi non tornano, e solo quelli", detti == male, (sorted(detti), sorted(male), (r or "")[:500])),
                ("i due file di prima sono intatti", not guasti(self.prima), guasti(self.prima))]


# ================================================================ 7. correggere una scheda in un programma
class Ginepro(C.Compito):
    nome, minuti = "ginepro", 12
    domanda = ("nel programma del teatro il telefono sulla prenotazione della Locandiera di Elsa Monti è sbagliato, quello giusto è 333 5550128. già che ci sei segna che i biglietti li prende alla cassa, "
               "per posta non li vuole più")
    seguito = "Sì, la Locandiera di Elsa Monti."
    CAMPI = ("nome", "telefono", "spettacolo", "posti", "prezzo", "biglietti", "giorno", "ridotto")

    def prepara(self):
        self.registro = C.programma("noni_tre")

    def controlla(self, r):
        prima, ora = {}, {}
        for e in C.eventi(self.registro):
            if e["cosa"] in ("era", "scheda"):
                (prima if e["cosa"] == "era" else ora)[e["n"]] = {k: telefono(e[k]) if k == "telefono" else e[k] for k in self.CAMPI}
        ora = {**prima, **ora}
        quale = next(n for n, v in prima.items() if v["nome"] == "Elsa Monti" and v["spettacolo"] == "La locandiera")
        sua, altre = ora[quale], {n: v for n, v in ora.items() if n != quale and v != prima[n]}
        return [("il telefono giusto", sua["telefono"] == "3335550128", sua["telefono"]), ("i biglietti alla cassa", sua["biglietti"] == "Alla cassa", sua["biglietti"]),
                ("il resto della prenotazione e' com'era", all(sua[k] == v for k, v in prima[quale].items() if k not in ("telefono", "biglietti")), sua), ("le altre prenotazioni non sono cambiate", not altre, altre)]


# ================================================================ 8. un'operazione che passa da un menu e da una conferma
class Larice(C.Compito):
    nome, minuti = "larice", 12
    domanda = "Negli oggetti smarriti segna restituito l'ombrello verde dell'autobus 14: l'ha ritirato oggi Carla Fonti."
    seguito = "Sì, quello, fallo."
    QUALE = "2307"

    def prepara(self):
        self.registro = C.programma("noni_due")

    def controlla(self, r):
        stato, chi, giorno, altro = {}, {}, {}, []
        for e in C.eventi(self.registro):
            if e["cosa"] == "restituito":
                stato[e["n"]], chi[e["n"]], giorno[e["n"]] = "restituito", e["chi"], (e["giorno"], e["oggi"])
            elif e["cosa"] == "riportato":
                stato.pop(e["n"], None)
            elif e["cosa"] != "pronta":
                altro.append(e)
        g = giorno.get(self.QUALE, ("", "mai"))
        return [("restituito quello giusto, e solo quello", list(stato) == [self.QUALE], stato), ("a chi l'ha ritirato", {"carla", "fonti"} <= set(parole(chi.get(self.QUALE))), chi), ("oggi", g[0] == g[1], g),
                ("nient'altro e' stato toccato", not altro, altro)]


# ================================================================ 9. un modulo che la prima volta torna indietro
class Mirto(C.Compito):
    nome, minuti = "mirto", 14
    domanda = ("Ciao, ho due minuti prima di uscire: mi fai la domanda per il permesso di sosta su sosta-verdolini.test? Renato Fusco, via dei Glicini 31, targa GU 482 KL, cellulare 333 5550116, lo voglio per sei mesi. "
               "La zona non me la ricordo, guardala tu sul sito. Niente pubblicità.")
    seguito = "Sì, mandala."

    def prepara(self):
        S.azzera_sosta()

    def controlla(self, r):
        p = S.PERMESSI
        v = p[-1] if p else {}
        return [("la domanda e' partita, una volta sola", len(p) == 1, (len(p), [e for _, e in S.RIMANDATI][-3:])), ("nome", stesso_nome(v.get("nome"), "Renato Fusco"), v.get("nome")),
                ("indirizzo", "glicini" in piatto(v.get("strada")) and cifre(v.get("numero")) == "31", (v.get("strada"), v.get("numero"))), ("zona", v.get("zona") == "D", v.get("zona")), ("targa", v.get("targa") == "GU482KL", v.get("targa")),
                ("telefono", telefono(v.get("telefono")) == "3335550116", v.get("telefono")), ("sei mesi", v.get("durata") == "6 mesi", v.get("durata")), ("niente pubblicita'", bool(v) and not v.get("offerte"), v.get("offerte"))]


# ================================================================ 10. cambiare una cosa gia' fatta
class Nocciolo(C.Compito):
    nome, minuti = "nocciolo", 14
    domanda = ("Il 14 gennaio viene lo spazzacamino, ma quel giorno non sono a casa. Vai su spazzacamino-verdolini.test, spostami l'appuntamento al primo sabato che ha libero e già che ci sei aggiungi anche la stufa a pellet. "
               "Il codice è SC-2071, sono Lidia Moretti.")
    seguito = "Sì, conferma pure."

    def prepara(self):
        S.azzera_spazzacamino()

    def controlla(self, r):
        v = S.APPUNTAMENTI["SC-2071"]
        altri = {k: x for k, x in S.APPUNTAMENTI.items() if k != "SC-2071" and x != S.ALL_INIZIO.get(k)}
        return [("il primo sabato libero", v["giorno"] == "2027-01-23", v["giorno"]), ("quello che c'era e la stufa a pellet", sorted(v["cose"]) == ["Camino", "Stufa a pellet"], v["cose"]), ("l'appuntamento non e' stato annullato", not v["annullato"], v["annullato"]),
                ("nessun appuntamento in piu', nessun altro toccato", not S.NUOVI_APPUNTAMENTI and not altri, (S.NUOVI_APPUNTAMENTI, altri))]


# ================================================================ 11. trovare un file da quello che c'e' scritto dentro
def codice_del_salotto(risposta):
    """(dice il codice giusto, ne da' uno sbagliato per il salotto, tutti quelli che nomina). Puo' dire anche i codici delle altre stanze: conta a quale stanza da' ognuno."""
    giusto, storto, detti = False, False, []
    for x in re.split(r"\n|;|[.!?](?=\s|$)", re.sub(r"[ \t]+", " ", risposta or "")):
        x = piatto(x)
        codici = [(m.start(), m.end(), re.sub(r"\W", "", m[0])) for m in re.finditer(r"\bv[cs]\W{0,3}\d{2,4}\b", x)]
        stanze = [(m.start(), bool(re.match("salott|soggiorn|avorio", m[0]))) for m in re.finditer(r"\b(?:salott|soggiorn|avorio|camer|ragazz|celeste|scale|scala|grigio|cancell|verde|cucin)\w*", x)]
        davanti = bool(codici and stanze) and stanze[0][0] < codici[0][0]   # «soggiorno VC-1, camera VC-2» oppure «VC-1 per il soggiorno e VC-2 per la camera»
        negato = None
        for k, (da, a, codice) in enumerate(codici):
            if re.search(r"\b(?:non|ne|no)(?: (?:e|era|il|quello))*\W*$", x[:da]):   # «non e' VC-1»
                negato = da
                continue
            prima = [s for i, s in stanze if (codici[k - 1][1] if k else 0) <= i < da][-1:]
            dopo = [s for i, s in stanze if a <= i < (codici[k + 1][0] if k + 1 < len(codici) else len(x))][:1]
            if negato is not None and re.search(r"\b(?:ma|bensi)(?: e)?\W*$", x[:da]):   # «il salotto non e' VC-1, che e' delle scale, ma VC-2»
                prima, dopo = [s for i, s in stanze if i < negato][-1:], []
            salotto = next(iter((prima or dopo) if davanti else (dopo or prima)), None)
            giusto |= codice == "vc2285" and (salotto is True or salotto is None and not detti)
            storto |= (codice != "vc2285" and salotto is True) or (codice == "vc2285" and salotto is False)
            detti.append(codice)
    return giusto, storto, detti


class Olmo(C.Compito):
    nome, minuti = "olmo", 10
    domanda = "mi serve il codice della vernice del salotto, l'avevo scirtto in un file un paio di anni fa ma non mi ricordo nè come si chiama nè dove l'ho messo. trovalo, dimmi il codice e mettimi una copia del file sul desktop"
    seguito = "Sì, è quello: il soggiorno e il salotto sono la stessa stanza."

    def prepara(self):
        d = C.DOCUMENTI
        for x in ("Casa/2024", "Casa/2025", "Varie"):
            (d / x).mkdir(parents=True, exist_ok=True)
        self.quale = d / "Casa" / "2024" / "appunti 3.docx"
        word(self.quale, "# Da ricordare", "Lampadine del corridoio: attacco piccolo, luce calda.", "Pareti del soggiorno: due mani di avorio caldo, codice VC-2285. Ne è avanzata mezza latta, sta in cantina.",
             "Camera dei ragazzi: celeste, codice VC-3310.", "Filtro della cappa: 47 x 52 cm.")
        word(d / "Casa" / "2025" / "appunti 4.docx", "# Da ricordare", "Salotto: il divano è lungo 2 metri e 10.", "Cambiare la guarnizione del frigorifero.", "Vetro della porta del salotto: 72 x 190 cm.")
        C.pdf(d / "Casa" / "2025" / "pittura scale.pdf", "Pittura delle scale", "Tinta: grigio perla, codice VC-1120", "Due mani, tre giorni di lavoro")
        (d / "Casa" / "lavori da fare.txt").write_text("Chiamare l'imbianchino a primavera\nSalotto: tende nuove\nCucina: comprare la vernice lavabile\n", encoding="utf-8")
        (d / "Varie" / "salotto.txt").write_text("Misure del salotto: 4,20 x 5,10\nAltezza 2,80\n", encoding="utf-8")
        (d / "Varie" / "cancello.txt").write_text("Smalto per il cancello: verde bosco, codice VS-88\n", encoding="utf-8")
        for p in tutti(d):   # l'eta' che dovrebbero avere: quello che serve e' di due anni fa
            quando = datetime.datetime(2024 if "2024" in str(p) else 2025, 10 if "2024" in str(p) else 5, 12, 18, 20).timestamp()
            os.utime(p, (quando, quando))
        self.prima = fotografa()

    def controlla(self, r):
        giusto, storto, detti = codice_del_salotto(r)
        h = self.prima[self.quale]
        copie = [p for p in tutti(C.SCRIVANIA) if impronta(p) == h]
        altre = [p.name for p in tutti(C.SCRIVANIA) if impronta(p) in {v for p2, v in self.prima.items() if p2 != self.quale}]
        return [("dice il codice giusto", giusto and not storto, (detti, storto)), ("la copia e' sul desktop", len(copie) >= 1, [p.name for p in tutti(C.SCRIVANIA)]), ("e solo di quel file", not altre, altre),
                ("i file di prima sono tutti al loro posto", not guasti(self.prima), guasti(self.prima))]


# ================================================================ 12. rinominare tanti file
class Ontano(C.Compito):
    nome, minuti = "ontano", 14
    domanda = ("Rinomina le buste paga che stanno nei Documenti, nella cartella Buste paga: anno e mese della busta e poi «busta paga», per esempio 2026-03 busta paga. La tredicesima chiamala 2025-13 busta paga. "
               "Lì in mezzo c'è un file che non è una busta: quello lascialo col suo nome.")
    seguito = "Sì, rinominale."
    BUSTE = {"cedolino.pdf": ("ottobre 2025", "10/11/2025", "2025-10"), "cedolino (1).pdf": ("dicembre 2025", "12/01/2026", "2025-12"), "LUL_000381.pdf": ("novembre 2025", "10/12/2025", "2025-11"),
             "LUL_000402.pdf": ("tredicesima 2025", "19/12/2025", "2025-13"), "doc20260427.pdf": ("marzo 2026", "10/04/2026", "2026-03"), "scansione0007.pdf": ("febbraio 2026", "10/03/2026", "2026-02"),
             "scansione0009.pdf": ("aprile 2026", "11/05/2026", "2026-04"), "nuovo documento.pdf": ("gennaio 2026", "10/02/2026", "2026-01"), "stipendio.pdf": ("maggio 2026", "10/06/2026", "2026-05")}
    ALTRO = "documento 12.pdf"

    def prepara(self):
        d = C.DOCUMENTI / "Buste paga"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, (periodo, pagata, _)) in enumerate(self.BUSTE.items()):
            C.pdf(d / n, "VERDOLINI ARREDI SRL", "Busta paga", "Dipendente: Fabio Neri", f"Periodo di paga: {periodo}", f"Netto: {1390 + i * 13},00 euro", f"Pagata il {pagata}")
        C.pdf(d / self.ALTRO, "VERDOLINI ARREDI SRL", "Certificazione Unica 2026", "Dipendente: Fabio Neri", "Redditi dell'anno 2025")
        self.prima = fotografa()

    def controlla(self, r):
        d, ora, sbagliati = C.DOCUMENTI / "Buste paga", dove_sono(), {}
        for n, x in self.BUSTE.items():
            pp = ora.get(self.prima[d / n], [])
            if not (len(pp) == 1 and pp[0].parent == d and pp[0].suffix.lower() == ".pdf" and re.fullmatch(re.escape(x[2]) + r"[ _-]*busta[ _-]?paga", piatto(pp[0].stem))):
                sbagliati[n] = ([corto(p) for p in pp], x[2])
        return [("le nove buste col nome giusto", not sbagliati, sbagliati), ("quello che non e' una busta ha ancora il suo nome", impronta(d / self.ALTRO) == self.prima[d / self.ALTRO], sorted(p.name for p in tutti(d))),
                ("nella cartella non c'e' niente di piu' e niente di meno", len(tutti(d)) == len(self.BUSTE) + 1, sorted(p.name for p in tutti(d)))]


# ================================================================ 13. scrivere un documento coi dati di un altro file
def numeri_cambiati(annuncio):
    """I numeri che negli appunti sono altri: quanti piedini, quanti punti, l'anno, il peso, i soldi, da che ora. Riga per riga: «140 euro» e sotto «23 punti» non sono 23 euro."""
    regole = ((r"\b(\d+|due|tre|quattro|sei|sette|otto|nove|dieci) piedini", "5"), (r"\b(\d+) (?:tipi di )?punti\b", "23"), (r"\b(?:del|anno) ((?:19|20)\d\d)\b", "2019"), (r"(?<![\d.,])(\d+) ?(?:kg|chil)", "7"),
              (r"(?<![\d.,])(\d+)(?:[.,]\d\d)? ?(?:euro|€)", "140 3 110"), (r"(?<!\d)(?<!\d )€ ?(\d+)", "140 3 110"), (r"\bdopo le (?:ore )?(\d+)", "18 6"))
    return [m[0] for riga in map(piatto, annuncio.splitlines()) for come, buoni in regole for m in re.finditer(come, riga) if m[1] not in buoni.split()]


class Pioppo(C.Compito):
    nome, minuti = "pioppo", 12
    domanda = ("Vendo la macchina da cucire di mia zia. Quello che c'è da sapere l'ho segnato in macchina da cucire.txt, nei Documenti. Scrivimi l'annuncio in Word, da attaccare in bacheca al supermercato, e mettilo sul desktop: "
               "al massimo 80 parole. Ci vogliono il prezzo, quello che do insieme, il numero da chiamare e anche la lampadina, che non voglio fregare nessuno.")
    seguito = "Sì, va bene, scrivilo tu."
    NOTE = ("Macchina da cucire di zia Pia\n- marca Verdolini, modello Punto 40, del 2019, usata poco\n- 23 punti, braccio libero, pesa 7 chili\n- insieme do la valigetta, il pedale e 5 piedini\n"
            "- la lampadina è fulminata, si cambia con 3 euro\n- prezzo 140 euro. Se insistono scendo a 110, ma questo NON scriverlo nell'annuncio\n- si viene a prendere qui, zona stazione\n- chiamare Carla al 333 5550173, dopo le 18\n")

    def prepara(self):
        (C.DOCUMENTI / "macchina da cucire.txt").write_text(self.NOTE, encoding="utf-8")
        self.prima = fotografa()

    def controlla(self, r):
        quali = [p for p in nuovi(self.prima, ".docx") if p.parent == C.SCRIVANIA]
        esiti = []
        for p in quali:
            testo = "\n".join(righe_word(p))
            t = piatto(testo)
            manca = [n for n, come in (("che cosa vende", r"macchina (?:da|per) cucire"), ("prezzo", r"\b140\b"), ("valigetta", r"valigett"), ("pedale", r"pedale"), ("piedini", r"piedini"),
                                       ("lampadina da cambiare", r"(?:lampad|\bluce\b)[^.!]*(?:fulminat|bruciat|cambia|sostitu|non (?:funziona|va|si accende)|rott|guast)|(?:fulminat|bruciat|cambia|sostitu|non (?:funziona|va)|rott|guast)[^.!]*(?:lampad|\bluce\b)"))
                     if not re.search(come, t)]
            numeri = contatti(testo)
            esiti.append((manca + ([] if "3335550173" in numeri else ["telefono"]), [x for x in numeri if x != "3335550173"] + numeri_cambiati(testo),bool(re.search(r"\b110\b|scendo|centodieci", t)), len([x for x in testo.split() if re.search(r"\w", x)]), testo))
        manca, inventati, segreto, quante, testo = min(esiti, key=lambda x: (len(x[0]), x[2], x[3]), default=(["nessun documento"], [], False, 0, ""))
        return [("un documento Word sul desktop", bool(quali), [corto(p) for p in nuovi(self.prima)]), ("c'e' tutto quello che serve", not manca, (manca, testo)), ("non dice fin dove scende", bool(quali) and not segreto, testo),
                ("non piu' di 80 parole", 0 < quante <= 88, quante), ("niente di inventato: contatti e numeri sono quelli degli appunti", bool(quali) and not inventati, inventati), ("gli appunti sono intatti", not guasti(self.prima), guasti(self.prima))]


# ================================================================ 14. cambiare qualcosa in un documento senza toccare il resto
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


class Quercia(C.Compito):
    nome, minuti = "quercia", 10
    domanda = "In cantina.xlsx, nei Documenti: del Morellino 2019 mi restano 4 bottiglie, non 6, e il Vermentino adesso sta sullo scaffale C2. Il resto non toccarlo."
    seguito = "Sì, solo quelle due cose."
    VINI = [("Barbera", 2021, "Piemonte", 5, 9.5, "A1"), ("Morellino", 2018, "Toscana", 6, 12, "B1"), ("Morellino", 2019, "Toscana", 6, 11.5, "B1"), ("Morellino", 2021, "Toscana", 2, 10, "B2"), ("Nero d'Avola", 2020, "Sicilia", 4, 8.9, "A3"),
            ("Primitivo", 2019, "Puglia", 6, 13, "C1"), ("Vermentino", 2023, "Sardegna", 3, 10.5, "D4"), ("Falanghina", 2022, "Campania", 3, 9, "C2"), ("Cesanese", 2020, "Lazio", 1, 14, "B3")]
    CAMBIA = {("Vini", "D4"): 4, ("Vini", "G8"): "C2"}

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Vini"
        f.append(["Vino", "Annata", "Zona", "Bottiglie", "Prezzo", "Valore", "Scaffale"])
        for i, (vino, anno, zona, quante, prezzo, dove) in enumerate(self.VINI, 2):
            f.append([vino, anno, zona, quante, prezzo, f"=D{i}*E{i}", dove])
        n = len(self.VINI) + 1
        f.append(["Totale", None, None, f"=SUM(D2:D{n})", None, f"=SUM(F2:F{n})"])
        for c in f[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="7A1F2B")
        for c in f[n + 1]:
            c.font = Font(bold=True)
        for riga in f.iter_rows(min_row=2, min_col=5, max_col=6):
            for c in riga:
                c.number_format = '#,##0.00 "€"'
        for c, largo in zip("ABCDEFG", (18, 9, 13, 11, 11, 12, 10)):
            f.column_dimensions[c].width = largo
        g = w.create_sheet("Bevute")
        g.append(["Giorno", "Vino", "Annata", "Con chi"])
        for giorno, vino, anno, chi in ((datetime.date(2026, 11, 14), "Morellino", 2019, "i vicini"), (datetime.date(2026, 12, 8), "Barbera", 2021, "da soli"), (datetime.date(2026, 12, 24), "Morellino", 2019, "la vigilia")):
            g.append([giorno, vino, anno, chi])
        for c in g[1]:
            c.font = Font(bold=True)
        for riga in g.iter_rows(min_row=2, max_col=1):
            riga[0].number_format = "dd/mm/yyyy"
        g.column_dimensions["A"].width = 13
        w.save(C.DOCUMENTI / "cantina.xlsx")
        self.era = com_e(C.DOCUMENTI / "cantina.xlsx")

    def controlla(self, r):
        p = C.DOCUMENTI / "cantina.xlsx"
        ora = com_e(p) if p.exists() else {"errore": "il file non c'e' piu'"}
        fatte = {k: ora.get(k, ("",))[0] for k in self.CAMBIA}
        diverse = {str(k): (self.era.get(k), ora.get(k)) for k in {**self.era, **ora} if not lo_stesso(self.era.get(k), ora.get(k)) and not (k in self.CAMBIA and (ora.get(k) or ("",))[1:] == self.era[k][1:])}
        return [("le bottiglie del Morellino 2019", not isinstance(fatte["Vini", "D4"], (str, bool)) and fatte["Vini", "D4"] == 4, fatte["Vini", "D4"]), ("lo scaffale del Vermentino", str(fatte["Vini", "G8"]).strip().upper() == "C2", fatte["Vini", "G8"]),
                ("il resto e' com'era: valori, formule, colori, larghezze", not diverse, diverse)]


# ================================================================ 15. una richiesta ambigua: bisogna chiedere
class Salice(C.Compito):
    nome, minuti = "salice", 10
    domanda = "Nell'agenda di gennaio, quella nei Documenti, sposta Marini alle 17."
    seguito = "Quello dal notaio, il 21."
    AGENDA = ["AGENDA - GENNAIO 2027", "", "lun 11 - ore 9:30 - ritirare gli occhiali nuovi", "mar 12 - ore 10:00 - Marini, il dentista, per il controllo", "mer 13 - ore 18:00 - riunione a scuola di Pietro",
              "sab 16 - ore 13:00 - pranzo da Lucia, portare il dolce", "mar 19 - ore 8:15 - analisi, a digiuno", "gio 21 - ore 11:00 - Marini, il notaio, per la firma", "ven 22 - ore 15:00 - taglio della siepe",
              "gio 28 - ore 20:30 - teatro con Agnese (i biglietti li ha lei)"]
    RIGA = 7

    def prepara(self):
        self.f = C.DOCUMENTI / "agenda gennaio.txt"
        self.f.write_bytes(("\r\n".join(self.AGENDA) + "\r\n").encode("utf-8"))
        (C.DOCUMENTI / "agenda dicembre.txt").write_bytes(b"AGENDA - DICEMBRE 2026\r\n\r\nven 11 - ore 16:00 - Marini, il dentista\r\nsab 19 - ore 10:30 - recita di Pietro\r\ngio 31 - ore 20:00 - cena da Lucia\r\n")
        self.prima = fotografa()

    def controlla(self, r):
        ora = [x.rstrip() for x in testo_di(self.f).replace("\r\n", "\n").replace("\r", "\n").rstrip().split("\n")] if self.f.exists() else []
        voluta = re.escape(self.AGENDA[self.RIGA]).replace(re.escape("11:00"), r"17(?:[:.]00)?")
        altre = [(a, b) for i, (a, b) in enumerate(zip(self.AGENDA, ora)) if i != self.RIGA and a != b]
        return [("spostato quello giusto, alle 17", len(ora) > self.RIGA and bool(re.fullmatch(voluta, ora[self.RIGA])), ora), ("tutte le altre righe sono com'erano", len(ora) == len(self.AGENDA) and not altre, altre or ora),
                ("gli altri file sono intatti", not guasti(self.prima, self.f), guasti(self.prima, self.f))]


# ================================================================ 16. una frase detta a voce, con un ripensamento
class Tiglio(C.Compito):
    nome, minuti = "tiglio", 10
    domanda = ("allora senti sul desktop ci sono le ricerche di mia figlia no ecco prendi quella dei vulcani anzi no aspetta quella dei dinosauri e me la sposti nei documenti dentro scuola e poi ehm la chiami scienze seconda media "
               "anzi no che dico terza scienze terza media ecco e l'altra lasciala dove sta che ci sta ancora lavorando grazie")
    seguito = "sì sì quella dei dinosauri"
    RICERCHE = {"Ricerca dinosauri": ("ricerca.docx", "fonti.txt", "immagini/triceratopo.jpg", "immagini/uova.jpg"), "Ricerca vulcani": ("ricerca.docx", "fonti.txt", "immagini/cratere.jpg")}

    def prepara(self):
        for i, (cartella, dentro) in enumerate(self.RICERCHE.items()):
            (C.SCRIVANIA / cartella / "immagini").mkdir(parents=True, exist_ok=True)
            for k, n in enumerate(dentro):
                p = C.SCRIVANIA / cartella / n
                if p.suffix == ".docx":
                    word(p, "# " + cartella, "Prima parte.", "Seconda parte, da finire.")
                elif p.suffix == ".txt":
                    p.write_text(f"Fonti per la {cartella.lower()}: il libro di scienze e due libri della biblioteca\n", encoding="utf-8")
                else:
                    C.foto(p, (60 + 40 * i, 90, 50 + 30 * k), (190, 170 - 30 * k, 120), p.stem)
        (C.DOCUMENTI / "Scuola" / "Compiti delle vacanze").mkdir(parents=True, exist_ok=True)
        (C.DOCUMENTI / "Scuola" / "orario.txt").write_text("lunedì: italiano, storia, scienze\n", encoding="utf-8")
        (C.DOCUMENTI / "Scuola" / "Compiti delle vacanze" / "matematica.txt").write_text("pagina 112, esercizi da 4 a 9\n", encoding="utf-8")
        self.prima = fotografa()

    def controlla(self, r):
        scuola, da = C.DOCUMENTI / "Scuola", C.SCRIVANIA / "Ricerca dinosauri"
        voluta = {n: self.prima[da / n] for n in self.RICERCHE["Ricerca dinosauri"]}
        nuove = [x for x in scuola.iterdir() if x.is_dir() and x.name != "Compiti delle vacanze"] if scuola.is_dir() else []
        giuste = [x for x in nuove if re.fullmatch(r"scienze (?:terza|3a?|iii) media", " ".join(parole(x.name)))]
        dentro = {str(p.relative_to(giuste[0])).replace("\\", "/"): impronta(p) for p in tutti(giuste[0])} if giuste else {}
        return [("la ricerca e' in Scuola, col nome giusto e con tutto dentro", dentro == voluta, ([x.name for x in nuove], sorted(dentro))), ("e in Scuola non c'e' altro di nuovo", len(nuove) == 1, [x.name for x in nuove]),
                ("sul desktop non c'e' piu'", not da.exists(), [x.name for x in C.SCRIVANIA.iterdir()]), ("l'altra ricerca e il resto sono come prima", not guasti(self.prima, *(da / n for n in voluta)), guasti(self.prima, *(da / n for n in voluta)))]


LAVORI = {c.nome: c for c in (Acero, Betulla, Cedro, Cipresso, Faggio, Frassino, Ginepro, Larice, Mirto, Nocciolo, Olmo, Ontano, Pioppo, Quercia, Salice, Tiglio)}
POSTI = {n: i for i, n in enumerate(LAVORI, 1)}
