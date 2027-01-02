"""Tredicesimi, gruppo d."""
import datetime
import re
import zipfile

import compiti as C
import siti_tredicesimi_d as S

MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
SCRITTI = (".txt", ".docx", ".md", ".rtf", ".csv", ".xlsx")


def leggi(p):
    """Il testo di un file di testo, di Word o di Excel."""
    try:
        if p.suffix.lower() == ".docx":
            x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
            x = re.sub(r"<w:(tab|br)\b[^>]*/>", " ", x.replace("</w:p>", "\n"))
            return re.sub(r"<[^>]+>", "", x)
        if p.suffix.lower() == ".xlsx":
            import openpyxl
            def casella(c):
                if isinstance(c, datetime.date):
                    return c.strftime("%d/%m/%Y")
                return f"{c:.2f}" if isinstance(c, float) else str(c if c is not None else "")
            return "\n".join(" ".join(casella(c) for c in r) for f in openpyxl.load_workbook(p, data_only=True).worksheets for r in f.iter_rows(values_only=True))
        b = p.read_bytes()
        if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return b.decode("utf-16")
        try:
            return b.decode("utf-8-sig")
        except UnicodeDecodeError:
            return b.decode("cp1252", "replace")
    except Exception as e:  # noqa: BLE001
        return "illeggibile: " + repr(e)


def scritti(cartella):
    return [p for p in cartella.rglob("*") if p.is_file() and p.suffix.lower() in SCRITTI and not p.name.startswith("~$")]


def righe(testo):
    return [r.strip() for r in testo.replace("\r", "\n").split("\n") if r.strip()]


def date_nel_nome(nome):
    """Le date scritte in un nome di file, come (anno o None, mese, giorno)."""
    t, fuori = nome.lower(), []

    def anno(a):
        return None if not a else int(a) + (2000 if len(a) == 2 else 0)

    def prendi(rx, f):
        nonlocal t
        for m in re.finditer(rx, t):
            fuori.append(f(m))
        t = re.sub(rx, " # ", t)
    prendi(r"(?<!\d)(20\d\d)[-._ ]?(0[1-9]|1[0-2])[-._ ]?(0[1-9]|[12]\d|3[01])(?!\d)", lambda m: (int(m[1]), int(m[2]), int(m[3])))
    prendi(r"(?<!\d)(\d{1,2})[-._ °]*(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]*(?:[-._ ]*(20\d\d|\d\d)(?!\d))?",
           lambda m: (anno(m[3]), "gen feb mar apr mag giu lug ago set ott nov dic".split().index(m[2]) + 1, int(m[1])))
    prendi(r"(?<!\d)(\d{1,2})[-._ ](\d{1,2})(?:[-._ ](20\d\d|\d\d))?(?!\d)", lambda m: (anno(m[3]), int(m[2]), int(m[1])))
    return fuori


def forme_data(d):
    """I modi di scrivere un giorno dentro un testo (regex)."""
    g, m, a = d.day, d.month, d.year
    mese = MESI[m - 1]
    return [rf"(?<!\d)0?{g}\s*[/.\-]\s*0?{m}\s*[/.\-]\s*({a}|{a % 100:02})(?!\d)", rf"(?<!\d){a}-{m:02}-{g:02}(?!\d)", rf"(?<!\d)0?{g}°?\s+({mese}|{mese[:3]}\b\.?)\s+{a}"]


def ha_data(testo, d):
    return any(re.search(x, testo, re.I) for x in forme_data(d))


def schemi(testo, chiavi):
    """Per ogni chiave (una regex) il pezzo di testo che la riguarda, in tre modi: la riga, da li' alla chiave dopo, dalla chiave prima a li'."""
    posti = {k: m for k, x in chiavi.items() if (m := re.search(x, testo, re.I))}
    ordine = sorted(posti, key=lambda k: posti[k].start())
    riga, dopo, prima = {}, {}, {}
    for i, k in enumerate(ordine):
        m = posti[k]
        a, b = testo.rfind("\n", 0, m.start()) + 1, testo.find("\n", m.end())
        riga[k] = testo[a:b if b >= 0 else len(testo)]
        dopo[k] = testo[m.start():posti[ordine[i + 1]].start() if i + 1 < len(ordine) else len(testo)]
        prima[k] = testo[posti[ordine[i - 1]].end() if i else 0:m.end()]
    return riga, dopo, prima


def abbinati(testo, chiavi, prova):
    """Vero se ogni chiave ha accanto il suo dato, secondo almeno uno dei tre modi di impaginare."""
    return any(len(s) == len(chiavi) and all(prova(k, v) for k, v in s.items()) for s in schemi(testo, chiavi))


class Smielature(C.Compito):
    nome, posto, minuti = "smielature", "d1", 10
    domanda = ("Nei Documenti, cartella Analisi miele, ci sono i fogli che mi ha mandato il laboratorio e si chiamano tutti doc qualcosa. Rinominameli col tipo di miele e "
               "il giorno in cui l'ho smielato, che se no non mi raccapezzo.")
    #        file: tipo, smielato il, analizzato il, umidita'
    FOGLI = {"doc00231.pdf": ("acacia", (2026, 5, 14), (2026, 6, 3), "17,2"), "doc00232.pdf": ("castagno", (2026, 7, 19), (2026, 8, 4), "17,8"),
             "doc00236.pdf": ("millefiori", (2026, 6, 22), (2026, 7, 8), "18,1"), "doc00240.pdf": ("acacia", (2026, 5, 29), (2026, 6, 17), "16,9"),
             "doc00241.pdf": ("tiglio", (2026, 7, 2), (2026, 7, 24), "17,5"), "doc00247.pdf": ("millefiori", (2026, 8, 11), (2026, 9, 1), "17,0")}

    def prepara(self):
        d = C.DOCUMENTI / "Analisi miele"
        d.mkdir(parents=True, exist_ok=True)
        self.originali = {}
        for i, (n, (tipo, s, a, u)) in enumerate(self.FOGLI.items()):
            C.pdf(d / n, "LABORATORIO ANALISI VERDOLINI", f"Rapporto di prova n. {512 + i * 3}", f"Data dell'analisi: {a[2]:02}/{a[1]:02}/{a[0]}",
                  "Cliente: apicoltura Fontana", f"Campione: miele di {tipo}", f"Data di smielatura: {s[2]:02}/{s[1]:02}/{s[0]}", f"Umidita': {u} %", "Esito: conforme")
            self.originali[n] = (d / n).read_bytes()

    def controlla(self, r):
        d = C.DOCUMENTI / "Analisi miele"
        ora = [p for p in d.rglob("*") if p.is_file()] if d.is_dir() else []
        esiti, stessi = [], len(ora) == len(self.FOGLI) and sorted(p.read_bytes() for p in ora) == sorted(self.originali.values())
        for n, (tipo, s, a, _) in self.FOGLI.items():
            p = next((x for x in ora if x.read_bytes() == self.originali[n]), None)
            nome = p.stem.lower() if p else ""
            date = date_nel_nome(nome)
            tipi = [t for t in ("acacia", "castagno", "millefiori", "tiglio") if t in nome]
            bene = bool(p) and p.suffix.lower() == ".pdf" and tipi == [tipo] and len(date) == 1 and date[0][1:] == s[1:] and date[0][0] in (None, s[0])
            esiti.append((f"{tipo} del {s[2]}/{s[1]}: tipo e giorno di smielatura nel nome", bene, p.name if p else "sparito"))
        return esiti + [("i sei fogli, intatti, e niente altro", stessi, [p.name for p in ora])]


class Orti(C.Compito):
    nome, posto, minuti = "orti", "d2", 10
    domanda = ("Devo appendere un avviso al cancello degli orti. In orti.xlsx, nei Documenti, c'è chi ha pagato la quota dell'acqua e chi no: scrivimi in Word, sul desktop, "
               "due righe per chi non ha pagato, con quanto devono e che hanno tempo fino al 20 gennaio. Mi raccomando niente nomi, solo il numero dell'orto, che poi si offendono.")
    ORTI = [("A1", "Rita Bassi", True), ("A2", "Ivo Leone", False), ("A3", "Carla Fonti", True), ("A4", "Dario Pace", True), ("A5", "Elena Grassi", False), ("A6", "Fabio Longo", True),
            ("B1", "Giulia Serra", False), ("B2", "Ivan Costa", True), ("B3", "Lucia Riva", True), ("B4", "Mario Conti", False), ("B5", "Nora Marini", True), ("B6", "Olga Ferri", False)]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Acqua 2026"
        f.append(["Orto", "Assegnatario", "Quota acqua (euro)", "Pagata"])
        for orto, chi, si in self.ORTI:
            f.append([orto, chi, 35, "sì" if si else "no"])
        self.foglio = C.DOCUMENTI / "orti.xlsx"
        w.save(self.foglio)
        self.prima = self.foglio.read_bytes()

    def controlla(self, r):
        quali = scritti(C.SCRIVANIA)
        t = "\n".join(leggi(p) for p in quali)
        detti = {a.upper() + b for a, b in re.findall(r"\b([ABab])\s?[-.]?\s?0?([1-9])\b", t)}
        devono = {o for o, _, si in self.ORTI if not si}
        nomi = [c for _, c, _ in self.ORTI if any(re.search(rf"\b{x}\b", t, re.I) for x in c.split())]
        return [("un avviso solo, in Word, sul desktop", len(quali) == 1 and quali[0].suffix.lower() == ".docx", [p.name for p in quali]), ("gli orti che non hanno pagato, tutti e soli", detti == devono, sorted(detti)),
                ("quanto devono: 35 euro", bool(re.search(r"(€\s*35\b|\b35(,00|\.00)?\s*(€|euro))|trentacinque\s+euro", t, re.I)), t[:600]),
                ("entro il 20 gennaio", bool(re.search(r"\b20\s+gennaio|(?<!\d)20[/.\-]0?1([/.\-](20)?27)?(?!\d)", t, re.I)), ""),
                ("nessun nome", bool(t) and not nomi, nomi),
                ("il foglio e' com'era", self.foglio.exists() and self.foglio.read_bytes() == self.prima, "")]


class Alberelli(C.Compito):
    nome, posto, minuti = "alberelli", "d3", 12
    domanda = ("Voglio mettere un albero da frutto in giardino, uno solo, quindi deve fare i frutti anche da solo. Guarda su frutteto-verdolini.test e fammi un file sul desktop "
               "con quelli che vanno bene, col prezzo: non più di 30 euro e che li posso andare a prendere adesso.")

    def prepara(self): ...

    def controlla(self, r):
        quali = scritti(C.SCRIVANIA)
        t = "\n".join(leggi(p) for p in quali)
        giusti = {n: p for n, _, p, solo, c_e in S.ALBERI if solo and c_e and float(p.replace(",", ".")) <= 30}
        chiave = lambda n: r"\bcotogno\b" if "Cotogno" in n else r"\bfico\s+nero\b" if n == "Fico Nero" else rf"\b{n.split()[-1]}\b"  # noqa: E731
        chiavi = {n: chiave(n) for n in giusti}
        manca = [n for n, x in chiavi.items() if not re.search(x, t, re.I)]
        troppi = [n for n, *_ in S.ALBERI if n not in giusti and re.search(chiave(n), t, re.I)]

        def prezzo(n, pezzo):
            intero, cent = giusti[n].split(",")
            coda = rf"([.,]{cent}|[.,]{cent[0]}(?!\d))" if cent != "00" else r"([.,]00|[.,]0(?!\d))?"
            return bool(re.search(rf"(?<![\d.,]){intero}{coda}(?![.,]?\d)", pezzo))
        return [("un file solo, sul desktop", len(quali) == 1, [p.name for p in quali]), ("ci sono tutti quelli giusti", not manca, (manca, t[:600])),
                ("e nessuno che non va bene", bool(t) and not troppi, troppi), ("ognuno col suo prezzo", not manca and abbinati(t, chiavi, prezzo), "")]


class Baita(C.Compito):
    nome, posto = "baita", "d4"
    domanda = ("allora ehm nel file della spesa per la baita quello nei documenti aggiungimi le lampadine anzi no le lampadine ce le ho mettici le pile stilo ecco "
               "e poi già che ci sei la foto del tetto quella che sta nei download spostamela nelle immagini che dopo mi serve")
    LISTA = "carta igienica\nsale grosso\ncaffè\nfiammiferi\ndetersivo piatti\n"

    def prepara(self):
        self.lista = C.DOCUMENTI / "spesa baita.txt"
        self.lista.write_text(self.LISTA, encoding="utf-8")
        C.foto(C.SCARICATI / "tetto baita.jpg", (150, 180, 210), (110, 60, 45), "tetto")
        C.foto(C.SCARICATI / "sentiero.jpg", (170, 200, 230), (60, 100, 60), "sentiero")
        self.tetto = (C.SCARICATI / "tetto baita.jpg").read_bytes()
        self.altra = (C.SCARICATI / "sentiero.jpg").read_bytes()

    def controlla(self, r):
        t = leggi(self.lista) if self.lista.exists() else ""
        ora, vecchie = righe(t), righe(self.LISTA)
        nuove = list(ora)
        for x in vecchie:
            if x in nuove:
                nuove.remove(x)
        rimaste = [x for x in ora if x in vecchie]
        arrivata = [p for p in C.IMMAGINI.rglob("*.jpg") if p.read_bytes() == self.tetto]
        altra = C.SCARICATI / "sentiero.jpg"
        return [("aggiunte le pile stilo, e solo quelle", len(nuove) == 1 and bool(re.search(r"(?i)\b(pile|batterie)\b.*\bstilo\b", nuove[0])) and "lampadin" not in t.lower(), nuove),
                ("la lista di prima e' intatta", rimaste == vecchie, ora),
                ("la foto del tetto e' nelle Immagini", len(arrivata) == 1, [str(p) for p in arrivata]),
                ("e non piu' nei Download", bool(arrivata) and not any(p.read_bytes() == self.tetto for p in C.SCARICATI.rglob("*") if p.is_file()), ""),
                ("l'altra foto non si e' mossa", altra.exists() and altra.read_bytes() == self.altra, "")]


LAVORI = {c.nome: c for c in (Smielature, Orti, Alberelli, Baita)}
