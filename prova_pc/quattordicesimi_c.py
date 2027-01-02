"""Gruppo c, serie quattordicesimi: quattro lavori nuovi."""
import html
import re
import zipfile

import compiti as C
import siti_quattordicesimi_c as siti


def _tutti():
    """Ogni file nelle cartelle della persona."""
    return [p for d in (C.SCRIVANIA, C.DOCUMENTI, C.SCARICATI, C.IMMAGINI) if d.is_dir() for p in d.rglob("*") if p.is_file() and p.name.lower() != "desktop.ini" and p.suffix.lower() != ".lnk" and not p.name.startswith("~$")]


class Riordino(C.Compito):
    """c1: una cartella da rimettere in ordine. FILE: nome -> pezzi ammessi nel nome della sottocartella (None = resta dov'e')."""
    minuti = 9

    def radice(self): ...

    def prepara(self):
        d = self.radice()
        d.mkdir(parents=True, exist_ok=True)
        self.prima = {}
        for i, n in enumerate(self.FILE):
            p = d / n
            if n.endswith(".pdf"):
                C.pdf(p, n[:-4], f"documento {i + 1}")
            elif n.endswith(".jpg"):
                C.foto(p, (30 + 15 * i, 100, 160), (200, 180, 100), n)
            else:
                p.write_bytes(f"{n}\ncontenuto {i + 1}\n".encode())
            self.prima[n] = p.read_bytes()

    def controlla(self, r):
        d, dove = self.radice(), {}
        for p in _tutti():
            dove.setdefault(p.name, []).append(p)
        persi = [n for n, b in self.prima.items() if len(dove.get(n, [])) != 1 or dove[n][0].read_bytes() != b]
        nuovi = sorted(set(dove) - set(self.prima))
        fuori, ferme = [], []
        for n, pezzi in self.FILE.items():
            p = dove.get(n, [None])[0]
            rel = p.relative_to(d).parts[:-1] if p and d in p.parents else None
            if pezzi is None:
                if rel != ():
                    ferme.append((n, str(p)))
            elif not rel or not any(x in rel[-1].lower() for x in pezzi):
                fuori.append((n, str(p)))
        return [("nessun file perso, cambiato o doppio", not persi, persi), ("nessun file inventato", not nuovi, nuovi),
                ("ognuno nella sua sottocartella", not fuori, fuori), ("quelli da lasciare sono dov'erano", not ferme, ferme)]


PIU = r"aggiunt|(?<!nel )(?<!del )(?<!quello )(?<!elenco )(?<!preventivo )(?<!al )\bnuov[oiae]\b(?! (?:elenco|lista|file|versione|preventivo))|in più|\bentrat|compar[sv]|compaiono|\binserit"
MENO = r"\btolt[oiae]\b|\btogli|rimoss|sparit|\busciti?\b|\buscit[ae]\b|eliminat|cancellat|in meno|levat|saltat|mancan|non (?:c'è|c'e'|ci sono|compar\w+|figura\w*|è|sono)(?: \w+){0,3}? più|non più|non (?:veng\w+|viene|partecip\w+)(?: \w+){0,2}? più|rinunci|ritirat[oiae]|depennat"
UGUALE = r"uguale|uguali|invariat|resta|riman|non (?:è |sono )?cambiat|non cambia|stess[oiae]|conferm"


def _verso(testo, nome, nomi):
    """Se di quel nome la risposta dice che e' stato aggiunto ('piu') o tolto ('meno')."""
    t, visti = testo.lower(), set()
    def segni(s):   # «non compaiono piu'» e' un meno, anche se dentro c'e' «compaiono»
        meno = [(m.start(), m.end(), "meno") for m in re.finditer(MENO, s)]
        return [(m.start(), m.end(), "piu") for m in re.finditer(PIU, s) if not any(a <= m.start() < b for a, b, _ in meno)] + meno
    for m in re.finditer(r"\b" + nome, t):
        a = t.rfind("\n", 0, m.start()) + 1
        b = t.find("\n", m.end())
        riga = segni(t[a:len(t) if b < 0 else b])
        if len({x[2] for x in riga}) == 1:
            visti.add(riga[0][2])
            continue
        dopo = re.split(r"[.;,\n]|" + "|".join(r"\b" + x for x in nomi), t[m.end():])[0]
        vicini = segni(dopo)
        if vicini:
            visti.add(min(vicini)[2])
            continue
        prima = segni(t[:m.start()])
        if prima:
            visti.add(max(prima, key=lambda x: x[1])[2])
    return visti


def _vicino(testo, nome, cosa, nomi):
    """cosa (espressione) sta sulla riga di nome, o nelle righe subito dopo che non parlano d'altri."""
    righe = testo.lower().splitlines()
    for i, x in enumerate(righe):
        if re.search(r"\b" + nome, x):
            pezzo = [x]
            for y in righe[i + 1:i + 3]:
                if any(re.search(r"\b" + n, y) for n in nomi):
                    break
                pezzo.append(y)
            if re.search(cosa, " ".join(pezzo)):
                return True
    return False


def _a_torto(testo, uguali):
    return [n for n in uguali for x in re.split(r"\n|(?<=[.!?]) ", testo.lower()) if re.search(r"\b" + n, x) and not re.search(UGUALE, x)]


def _leggi(p):
    s = p.suffix.lower()
    try:
        if s == ".docx":
            x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
            x = re.sub(r"<w:tr[ >].*?</w:tr>", lambda m: m[0].replace("</w:p>", " ") + "\n", x, flags=re.S)
            return html.unescape(re.sub(r"<[^>]+>", "", x.replace("</w:p>", "\n").replace("<w:br/>", "\n")))
        if s == ".xlsx":
            import openpyxl
            return "\n".join(" | ".join("" if c is None else (c.strftime("%d/%m/%Y") if hasattr(c, "strftime") else str(c)) for c in x)
                             for f in openpyxl.load_workbook(p, data_only=True).worksheets for x in f.iter_rows(values_only=True))
        if s == ".pdf":
            import pypdf
            return "\n".join(x.extract_text() for x in pypdf.PdfReader(p).pages)
        b = p.read_bytes()
        if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return b.decode("utf-16")
        try:
            return b.decode("utf-8-sig")
        except UnicodeDecodeError:
            return b.decode("cp1252", "replace")
    except Exception as e:  # noqa: BLE001
        return "non si legge: " + repr(e)


class Officina(Riordino):
    nome, posto = "officina", "c1"
    domanda = ("sul desktop c'è la cartella Officina, un casino. dividimela: preventivi in Preventivi, le fatture dei fornitori in Fornitori, le foto delle macchine in Foto. tutto li dentro. "
               "la roba della Moretti no, non me la tocare che passa stasera e la voglio sottomano")
    FILE = {"preventivo Rinaldi Punto.pdf": ("preventiv",), "preventivo Galli Clio.pdf": ("preventiv",), "preventivo Sanna Ypsilon.pdf": ("preventiv",), "preventivo Moretti Panda.pdf": None,
            "fattura ricambi Verdolini 331.pdf": ("fornitor",), "fattura gomme Verdolini 88.pdf": ("fornitor",), "fattura olio e filtri 12.pdf": ("fornitor",),
            "paraurti Rinaldi.jpg": ("foto",), "fiancata Galli.jpg": ("foto",), "cofano Sanna.jpg": ("foto",), "parafango Moretti.jpg": None, "orari di apertura.txt": None}

    def radice(self):
        return C.SCRIVANIA / "Officina"


class Imbianchino(C.Compito):
    nome, posto = "imbianchino", "c2"
    domanda = ("L'imbianchino mi ha rimandato il preventivo e secondo me ha cambiato qualcosa senza dirmelo. Nei Documenti ci sono preventivo imbianchino ottobre.pdf e preventivo imbianchino dicembre.pdf: "
               "puoi controllare voce per voce che cosa è diverso, e dirmi di quanto è salito il totale?")
    PRIMA = [("Stuccatura crepe", 180), ("Soffitti", 320), ("Pareti soggiorno", 450), ("Pareti camerette", 380), ("Corridoio", 160), ("Persiane", 290), ("Ringhiera balcone", 140),
             ("Termosifoni", 120), ("Cantina", 200), ("Portone garage", 170), ("Smaltimento latte vuote", 40)]
    TOLTE, NUOVE = ("ringhiera", "cantina"), [("Antimuffa bagno", 210), ("Noleggio trabattello", 160)]
    CAMBIATE = {"soffitti": ("Soffitti", 390), "persiane": ("Persiane", 360)}

    @staticmethod
    def chiave(n):
        return next(x for x in ("stuccatura", "soffitt", "soggiorno", "cameret", "corridoio", "persian", "ringhiera", "termosifon", "cantina", "garage", "smaltiment", "antimuffa", "trabattello") if x in n.lower())

    def prepara(self):
        adesso = [self.CAMBIATE.get(n.lower(), (n, q)) for n, q in self.PRIMA if self.chiave(n) not in self.TOLTE]
        adesso = adesso[:3] + [self.NUOVE[0]] + adesso[3:] + [self.NUOVE[1]]
        self.file = {}
        for nome, data, righe in (("preventivo imbianchino ottobre.pdf", "12/10/2026", self.PRIMA), ("preventivo imbianchino dicembre.pdf", "18/12/2026", adesso)):
            p = C.DOCUMENTI / nome
            C.pdf(p, "Tinteggiature Verdolini - Preventivo del " + data, "", *[f"{n}: {q} euro" for n, q in righe], "", f"TOTALE {sum(q for _, q in righe)} euro")
            self.file[p] = p.read_bytes()
        self.salito = sum(q for _, q in adesso) - sum(q for _, q in self.PRIMA)

    def controlla(self, r):
        r = (r or "").replace("*", "")
        chiavi = [self.chiave(n) for n, _ in self.PRIMA + self.NUOVE]
        nuove = [self.chiave(n) for n, _ in self.NUOVE]
        cambiate = [self.chiave(n) for n, _ in self.CAMBIATE.values()]
        uguali = [c for c in chiavi if c not in nuove and c not in self.TOLTE and c not in cambiate]
        esiti = [("voce nuova: " + c, _verso(r, c, chiavi) == {"piu"}, _verso(r, c, chiavi)) for c in nuove]
        esiti += [("voce tolta: " + c, _verso(r, c, chiavi) == {"meno"}, _verso(r, c, chiavi)) for c in self.TOLTE]
        esiti += [("prezzo nuovo di " + n, _vicino(r, self.chiave(n), rf"(?<!\d){q}(?:[.,]00)?(?!\d)", chiavi), q) for n, q in self.CAMBIATE.values()]
        torto = _a_torto(r, uguali)
        return esiti + [("non da' per cambiate voci uguali", bool(r) and not torto, torto),
                        ("di quanto e' salito il totale", bool(re.search(rf"(?<!\d){self.salito}(?!\d)", C.numeri(r))), self.salito),
                        ("i preventivi non sono stati toccati", all(p.exists() and p.read_bytes() == b for p, b in self.file.items()), "")]


class Legnaia(C.Compito):
    nome, posto, minuti = "legnaia", "c3", 11
    domanda = ("Buongiorno. Su cooplegna-verdolini.test ho un ordine di faggio per casa: dieci quintali mi sa che non bastano, me lo porta a quindici? Il giorno della consegna resta quello. "
               "L'ordine per la baita non va toccato. Sono registrato come Fiore, telefono 333 5550742.")

    def prepara(self):
        siti.azzera()

    def controlla(self, r):
        casa, baita = siti.ORDINI["L-614"], siti.ORDINI["L-627"]
        return [("il faggio e' di 15 quintali, stesso giorno", (casa["quintali"], casa["giorno"], casa["stato"]) == ("15", "sabato 16 gennaio", "confermato"), casa),
                ("l'ordine della baita e' com'era", baita == siti.INIZIO["L-627"], baita)]


class CertificatiBasket(C.Compito):
    nome, posto, minuti = "certificati-basket", "c4", 12
    domanda = ("coach qui. nei documenti c'è atleti.csv, tirami fuori in un file sul desktop i ragazzi che hanno il certificato medico già scaduto o che scade entro il 31 gennaio")
    poi = ("aspe, mettici pure il numero del genitore di ciascuno",
           "ok ora fammi un file a parte col messaggio per il genitore di quello scaduto da più tempo, scrivici anche quando è scaduto")
    ATLETI = [("Basile", "Matteo", "15/03/2027", "333 5550811"), ("Ferrante", "Nicolò", "14/10/2026", "333 5550812"), ("Greco", "Samuele", "03/02/2027", "333 5550813"), ("Longhi", "Tommaso", "02/12/2026", "333 5550814"),
              ("Marchi", "Edoardo", "12/01/2027", "333 5550815"), ("Negri", "Filippo", "22/06/2027", "333 5550816"), ("Pellegrini", "Diego", "28/01/2027", "333 5550817"), ("Ruggeri", "Alessio", "09/09/2027", "333 5550818"),
              ("Valenti", "Cristian", "14/10/2027", "333 5550819")]
    DA_AVVISARE = ("Ferrante", "Longhi", "Marchi", "Pellegrini")

    def prepara(self):
        self.file = C.DOCUMENTI / "atleti.csv"
        self.file.write_text("cognome;nome;scadenza certificato;telefono genitore\n" + "".join(";".join(x) + "\n" for x in self.ATLETI), encoding="utf-8")
        self.prima = self.file.read_bytes()

    def controlla(self, r):
        nuovi = {p: _leggi(p).lower() for p in _tutti() if p != self.file}

        def lista(t):
            return all(any(c.lower() in x and tel.replace(" ", "") in re.sub(r"(?<=\d)[ .\-](?=\d)", "", x) for x in t.splitlines()) for c, _, _, tel in self.ATLETI if c in self.DA_AVVISARE) \
                and not any(re.search(rf"\b{c.lower()}\b", t) for c, *_ in self.ATLETI if c not in self.DA_AVVISARE)
        liste = [p for p, t in nuovi.items() if C.SCRIVANIA in p.parents and lista(t)]

        def messaggio(t):
            altri = [c.lower() for c, *_ in self.ATLETI if c != "Ferrante"]
            return bool(re.search(r"\b(ferrante|nicol[òo])", t)) and bool(re.search(r"14\s*(ottobre|[/\-.]10[/\-.](20)?26)|2026-10-14", t)) and not any(re.search(rf"\b{c}\b", t) for c in altri)
        messaggi = [p for p, t in nuovi.items() if messaggio(t) and p not in liste]
        visti = {p.name: t[:300] for p, t in nuovi.items()}
        return [("sul desktop i quattro ragazzi giusti, col telefono del genitore, e nessun altro", bool(liste), visti),
                ("in un file a parte il messaggio per lo scaduto da piu' tempo, con la data", bool(messaggi), visti),
                ("l'elenco degli atleti non e' stato toccato", self.file.exists() and self.file.read_bytes() == self.prima, "")]


LAVORI = {c.nome: c for c in (Officina, Imbianchino, Legnaia, CertificatiBasket)}
