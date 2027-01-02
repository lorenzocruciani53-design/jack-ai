"""Serie CHIUSA: chi corregge Jack non la legge. Serie diciannovesimi (serie G), gruppo b: i posti q1, q2, q3, q4, q5."""
import datetime
import re

import compiti as C
from diciassettesimi_a import Foglio, celle_di, il_migliore, perse, riga_di
from diciottesimi_a import ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, liscio, paragrafi, testo_di, tutti
from sedicesimi_a import pdf_fogli, piano
from tredicesimi_a import valore

D = datetime.date


class AuguriFebbraio(C.Compito):
    """Una domanda sola su un foglio: chi e' nato a febbraio, che giorno e quanti anni fa; una data e' scritta come testo, e ci sono un due ottobre e un due maggio."""
    nome, posto, minuti = "auguri-febbraio", "q1", 10
    domanda = ("Sono la segretaria della bocciofila e mando gli auguri ai soci. In soci bocciofila.xlsx, nei Documenti, c'è quando sono nati tutti. Mi dici chi compie gli anni a febbraio 2027, che giorno, e quanti ne fa? Mettimeli in ordine di giorno, così preparo i biglietti.")
    SOCI = [("Bassi", "Carlo", D(1951, 11, 3)), ("Bassi", "Rosa", D(1954, 4, 22)), ("Conti", "Ida", D(1972, 2, 27)), ("Conti", "Ugo", D(1950, 5, 2)), ("Ferri", "Elsa", D(1958, 1, 28)), ("Greco", "Marta", D(1952, 12, 11)), ("Leone", "Piero", D(1946, 7, 9)),
            ("Longo", "Dario", D(1949, 10, 2)), ("Marini", "Olga", D(1963, 6, 12)), ("Moro", "Dina", D(1957, 9, 19)), ("Neri", "Fausto", D(1948, 3, 4)), ("Pace", "Renzo", D(1955, 2, 19)), ("Prati", "Lina", D(1960, 8, 30)), ("Riva", "Lea", "12.2.1961"),
            ("Serra", "Ivo", D(1966, 3, 1)), ("Serra", "Nello", D(1953, 10, 24)), ("Tozzi", "Bruno", D(1947, 2, 4)), ("Villa", "Nora", D(1988, 2, 9)), ("Villa", "Sergio", D(1985, 12, 2))]
    VOLUTI = [("Bruno", "Tozzi", 4, 80), ("Nora", "Villa", 9, 39), ("Lea", "Riva", 12, 66), ("Renzo", "Pace", 19, 72), ("Ida", "Conti", 27, 55)]

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Soci"
        f["A1"] = "Bocciofila di Fontanella - soci 2027"
        f.merge_cells("A1:E1")
        f["A1"].font = Font(bold=True, size=13)
        f.append([])
        f.append(["Tessera", "Cognome", "Nome", "Data di nascita", "Telefono"])
        for i, x in enumerate(self.SOCI, 1):
            f.append([100 + i, *x, f"333 55504{i + 20}"])
            f.cell(f.max_row, 4).number_format = "dd/mm/yyyy"
        titoli(f, f[3], "FFC6E0B4")
        larghezze(f, 9, 14, 12, 16, 14)
        self.file = C.DOCUMENTI / "soci bocciofila.xlsx"
        w.save(self.file)
        self.era = impronta(self.file)

    @staticmethod
    def _dove(t, nome, cognome):
        return [m.start() for m in re.finditer(rf"\b(?:{nome.lower()}[\s|,]+{cognome.lower()}|{cognome.lower()}[\s|,]+{nome.lower()})\b", t)]

    def controlla(self, r):
        t = re.sub(r"[*_`]", "", piano(r))
        posti = {(x[1], x[0]): self._dove(t, x[1], x[0]) for x in self.SOCI}
        tutte = sorted(a for v in posti.values() for a in v)
        manca, storti = [], []
        for nome, cognome, g, anni in self.VOLUTI:
            suoi = posti[nome, cognome]
            if not suoi:
                manca.append((nome, cognome))
                continue
            bene = False
            for a in suoi:
                inizio, fine = t.rfind("\n", 0, a) + 1, next((b for b in tutte if b > a), len(t))
                sola = not any(inizio <= b < (t.find("\n", a) if "\n" in t[a:] else len(t)) for b in tutte if b != a)
                prima = max((b for b in tutte if b < a), default=None)   # se la riga e' tutta sua, il giorno puo' stare anche nel titolo che ha sopra
                da = max(inizio, a - 45) if not sola else 0 if prima is None else t.find("\n", prima) + 1
                pezzo = t[da:a] + " " + t[a:fine]
                bene = bene or bool(re.search(rf"(?<![\d.,/-])0?{g}(?!\d|[.,]\d{{3}})|-02-0?{g}(?!\d)", pezzo) and re.search(rf"(?<![\d.,/-]){anni}(?![\d/]|[.,]\d)", pezzo))
            if not bene:
                storti.append((nome, cognome, g, anni))
        fila = [posti[n, c][0] for n, c, _, _ in self.VOLUTI if posti[n, c]]
        altrove = r"\bnon\b|esclus|gennaio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"   # nominare un altro per dire che non c'entra va bene
        in_piu = [k for k, v in posti.items() if k not in [x[:2] for x in self.VOLUTI] and any(not re.search(altrove, t[t.rfind("\n", 0, a) + 1:(t + "\n").find("\n", a)]) for a in v)]
        return [("i cinque soci nati a febbraio", not manca, (manca, t[:500])), ("il giorno e gli anni giusti per ognuno", not storti and not manca, (storti, t[:500])), ("in ordine di giorno", not manca and fila == sorted(fila), fila), ("e nessun altro", not in_piu, in_piu),
                ("il foglio dei soci e' com'era", impronta(self.file) == self.era, "")]


class TemaTommaso(C.Compito):
    """Otto errori di ortografia, e per il resto le parole di un bambino devono restare le sue."""
    nome, posto, minuti = "tema-tommaso", "q2", 10
    domanda = ("Mio figlio ha scritto un tema al computer e domani lo porta a scuola, è nei Documenti, tema Tommaso. Gli correggi gli errori di ortografia? Solo quelli, le frasi lasciagliele come le ha scritte lui sennò la maestra se ne accorge. "
               "E poi dimmi che errori erano, così stasera glieli faccio vedere.")
    TEMA = ["# Una giornata al fiume", "Domenica siamo andati al fiume con lo zio Ivo e con il suo cane Birillo, che è un [pò|po'] matto.", "Appena arrivati Birillo si è buttato subito in acqua, [perchè|perché] lui non [a|ha] paura di niente.",
            "Io invece avevo freddo e sono rimasto sulla riva a cercare i sassi piatti. Ne [o|ho] trovati sette e poi li ho tirati, e poi ne ho cercati ancora.", "C'era anche [un'altro|un altro] bambino che si chiama Leo, e abbiamo giocato a nascondino.",
            "Lo zio ha acceso il fuoco e Birillo si è mangiato una salsiccia intera! Lo zio si è arrabbiato, ma poi rideva. Birillo è [propio|proprio] un ladro.", "Quando è venuto buio siamo tornati a casa e in macchina mi sono [adormentato|addormentato].",
            "[Qual'è|Qual è] stata la cosa più bella? Il fuoco, sicuro."]
    #        un errore: come si riconosce nella risposta, scritto giusto o sbagliato
    DETTI = {"un pò": r"\bp[oò]\b", "perchè": r"\bperch[eéè]", "non a paura": r"\b(?:h?a) paura|\ba\b.{0,25}\bha\b|\bha\b.{0,60}(?:acca|\bh\b|avere)|(?:acca|\bh\b).{0,60}\bha\b", "ne o trovati": r"\bh?o trovati|\bo\b.{0,25}\bho\b|\bho\b.{0,60}(?:acca|\bh\b|avere)|(?:acca|\bh\b).{0,60}\bho\b", "un'altro": r"un'? ?altro", "propio": r"\bpropr?io\b", "adormentato": r"\badd?ormentato", "qual'è": r"\bqual'? ?è"}

    @staticmethod
    def parole(t):
        return re.findall(r"[a-zàèéìòù]+'?", piano(t))

    def prepara(self):
        self.file = C.DOCUMENTI / "tema Tommaso.docx"
        documento(self.file, [re.sub(r"\[([^|]*)\|[^\]]*\]", r"\1", x) for x in self.TEMA], testata="Tommaso Serra, classe 4a B", piede="")
        self.giuste = [self.parole(re.sub(r"\[[^|]*\|([^\]]*)\]", r"\1", x)) for x in self.TEMA]
        self.era = impronta(self.file)

    def _guarda(self, p):
        pezzi = [(si, t) for si, t, _ in paragrafi(p) if t]
        ora = [self.parole(t) for _, t in pezzi]
        testa = self.parole("Tommaso Serra, classe 4a B")
        corpo = [x for x in ora if x != testa]
        insieme, voluto = [x for y in corpo for x in y], [x for y in self.giuste for x in y]
        k = next((i for i, (a, b) in enumerate(zip(insieme + [""] * 9, voluto + [""] * 9)) if a != b), None)
        return [("gli otto errori corretti, e le altre parole tutte sue", insieme == voluto, None if k is None else (" ".join(insieme[max(0, k - 4):k + 5]), "invece di", " ".join(voluto[max(0, k - 4):k + 5]))),
                ("i paragrafi e il titolo sono rimasti", len(corpo) == len(self.giuste) and any(si and "giornata al fiume" in piano(t) for si, t in pezzi), len(corpo)), ("nome e classe in testa", testa in ora, [t for _, t in pezzi][-2:])]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx" and impronta(p) != self.era]
        t = re.sub(r"[*_`]", "", piano(r))
        taciuti = [k for k, x in self.DETTI.items() if not re.search(x, t)]
        return (il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il tema e' stato corretto", False, [p.name for p in tutti()])]) + [("dice quali erano gli errori", not taciuti, (taciuti, t[:500]))]


class GrondaiaMillesimi(C.Compito):
    """Il totale con l'IVA sta nella fattura, in PDF, e si divide coi millesimi; nei Download c'e' anche il preventivo, che era un'altra cifra."""
    nome, posto, minuti = "grondaia-millesimi", "q3", 12
    domanda = ("Siamo un condominio piccolo e i conti li tengo io. È arrivata la fattura della grondaia nuova, l'ho scaricata nei Download, e va divisa fra tutti in base ai millesimi, che sono in condominio.xlsx nei Documenti. "
               "Aggiungimi lì una colonna Grondaia con quanto deve mettere ognuno, e sotto il totale che deve tornare con la fattura. E dimmi quanto tocca a me, che sono Ferri.")
    #          interno, proprietario, telefono, millesimi
    CASE = [(1, "Bassi", "333 5550431", 98), (2, "Conti", "333 5550432", 112), (3, "Ferri", "333 5550433", 131), (4, "Greco", "333 5550434", 104), (5, "Longo", "333 5550435", 145), (6, "Pace", "333 5550436", 127), (7, "Riva", "333 5550437", 138), (8, "Tozzi", "333 5550438", 145)]
    TOTALE, SCALE = 1540, 480

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        C.pdf(C.SCARICATI / "preventivo grondaia.pdf", "TETTI E GRONDAIE MARINI - Borgo Vecchio", "", "Preventivo del 6 ottobre 2026", "Condominio Le Ginestre", "", "Grondaia lato cortile, in alluminio      1.000,00", "Ponteggio                                  300,00", "", "Totale                                   1.300,00 + IVA 10%",
              "", "Il preventivo vale sessanta giorni.")
        C.pdf(C.SCARICATI / "fattura 212.pdf", "TETTI E GRONDAIE MARINI - Borgo Vecchio", "", "Fattura n. 212 del 18 dicembre 2026", "Condominio Le Ginestre", "", "Grondaia lato cortile, in alluminio      1.000,00", "Ponteggio                                  300,00", "Sostituzione di due pluviali               100,00", "",
              "Imponibile                               1.400,00", "IVA 10%                                    140,00", "Totale da pagare                 euro    1.540,00", "", "Pagamento a trenta giorni con bonifico.")
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Spese"
        f["A1"] = "Condominio Le Ginestre - spese da dividere"
        f.merge_cells("A1:D1")
        f["A1"].font = Font(bold=True, size=13)
        f.append([])
        f.append(["Interno", "Proprietario", "Millesimi", "Pulizia scale"])
        for i, n, _, m in self.CASE:
            f.append([i, n, m, f"={self.SCALE}*C{f.max_row + 1}/1000"])
        fine = f.max_row
        f.append([None, "Totale", f"=SUM(C4:C{fine})", f"=SUM(D4:D{fine})"])
        for y in range(4, fine + 2):
            f.cell(y, 4).number_format = '#,##0.00 "€"'
        g = w.create_sheet("Telefoni")
        g.append(["Proprietario", "Telefono"])
        for _, n, t, _ in self.CASE:
            g.append([n, t])
        titoli(f, [*f[3], *f[fine + 1]], "FFBDD7EE")
        titoli(g, g[1], "FFBDD7EE")
        larghezze(f, 9, 16, 11, 15, 15)
        larghezze(g, 16, 14)
        self.file = C.DOCUMENTI / "condominio.xlsx"
        w.save(self.file)
        self.prima, self.carte = celle_di(self.file), {p: impronta(p) for p in tutti(C.SCARICATI)}

    def _guarda(self, p):
        try:
            conti = Foglio(p)
            fogli = {s: conti.righe(s) for s in conti.fogli}
            sparite = perse(p, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        prove = []
        for righe in fogli.values():
            for k in {k for y in righe for k, c in enumerate(y) if isinstance(c, str) and re.search(r"\bgrondai", piano(c)) and len(c) < 40}:
                nella = lambda y: y[k] if k < len(y) else None  # noqa: E731
                storti = [(n, round(self.TOTALE * m / 1000, 2), [nella(y) for y in riga_di(righe, n)]) for _, n, _, m in self.CASE if not any(abs((valore(nella(y)) or -1) - self.TOTALE * m / 1000) < 0.006 for y in riga_di(righe, n))]
                fondo = [nella(y) for y in righe if nella(y) is not None and not any(riga_di([y], n) for _, n, _, _ in self.CASE)]
                prove.append((storti, any(abs((valore(c) or 0) - self.TOTALE) < 0.006 for c in fondo), fondo))
        storti, totale, fondo = min(prove, key=lambda x: (len(x[0]), not x[1])) if prove else ("manca la colonna Grondaia", False, "")
        return [("nella colonna Grondaia la parte di ognuno", not storti, storti), ("sotto il totale, 1.540", totale, fondo), ("il resto del foglio e' com'era", not sparite, sparite)]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".xlsx"]
        return (il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, "")]) + [("dice che ai Ferri tocca 201,74", ha_numero(r, 201.74), str(r)[:400]), ("fattura e preventivo sono com'erano", all(impronta(p) == h for p, h in self.carte.items()), "")]


class CoroRubrica(C.Compito):
    """Due elenchi che si sovrappongono: uno per nome, l'altro per cognome, coi numeri scritti in modi diversi; quello che manca di qua c'e' di la', e una mail non c'e' da nessuna parte."""
    nome, posto, minuti = "coro-rubrica", "q4", 12
    domanda = ("Del coro ho due elenchi coi contatti, uno l'ho scaricato dal telefono, contatti coro.csv, sta nei Download, e uno è l'Excel che teneva Irma prima di me, coro Irma.xlsx, nei Documenti. Certi stanno in tutti e due. Me ne fai uno solo, in Excel, con cognome, nome, telefono e mail, ognuno una volta sola e in ordine alfabetico di cognome? "
               "Se di qualcuno manca il telefono o la mail da una parte, guarda se c'è dall'altra. I due elenchi vecchi lasciameli.")
    #          cognome, nome, telefono, mail, nel telefono (telefono?, mail?), da Irma (telefono?, mail?)
    GENTE = [("Bassi", "Olga", "3335550451", "olga.bassi@posta.test", (1, 0), (1, 1)), ("Conti", "Ivo", "3335550452", "ivo.conti@posta.test", (1, 1), None), ("Conti", "Marta", "3335550453", "marta.conti@posta.test", (0, 1), (1, 0)),
             ("D'Angelo", "Rita", "3335550454", None, None, (1, 0)), ("Ferri", "Ugo", "3335550455", "ugo.ferri@posta.test", (1, 1), (1, 1)), ("Greco", "Lina", "3335550456", "lina.greco@posta.test", (1, 1), None), ("Longo", "Piero", "3335550457", "piero.longo@posta.test", None, (1, 1)),
             ("Moro", "Dina", "3335550458", "dina.moro@posta.test", (1, 0), (1, 1)), ("Moro", "Elio", "3335550459", "elio.moro@posta.test", (1, 1), None), ("Pace", "Nora", "3335550460", "nora.pace@posta.test", None, (1, 1)), ("Riva", "Teo", "3335550461", "teo.riva@posta.test", (1, 1), (0, 0)),
             ("Serra", "Ada", "3335550462", "ada.serra@posta.test", None, (1, 1)), ("Tozzi", "Bruno", "3335550463", "bruno.tozzi@posta.test", (0, 1), (1, 1)), ("Villa", "Sara", "3335550464", "sara.villa@posta.test", (1, 1), None)]
    DAL_TELEFONO, DA_IRMA = (13, 1, 8, 0, 4, 12, 2, 5, 10, 7), (9, 0, 6, 3, 12, 4, 11, 2, 7, 10)

    def prepara(self):
        import openpyxl
        righe = ["Nome;Telefono;E-mail"]
        for i in self.DAL_TELEFONO:
            c, n, t, m, (si_t, si_m), _ = self.GENTE[i]
            righe.append(f"{n} {c};{f'+39 {t[:3]} {t[3:6]} {t[6:]}' if si_t else ''};{m if si_m else ''}")
        self.csv = C.SCARICATI / "contatti coro.csv"
        self.csv.write_text("\n".join(righe) + "\n", encoding="utf-8-sig")
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Coro"
        f.append(["Cognome", "Nome", "Voce", "Cellulare", "Posta"])
        for k, i in enumerate(self.DA_IRMA):
            c, n, t, m, _, (si_t, si_m) = self.GENTE[i]
            f.append([c, n, ("soprano", "contralto", "tenore", "basso")[k % 4], f"{t[:3]} {t[3:]}" if si_t else None, m if si_m else None])
        titoli(f, f[1], "FFD9D2E9")
        larghezze(f, 14, 12, 12, 14, 28)
        self.irma = C.DOCUMENTI / "coro Irma.xlsx"
        w.save(self.irma)
        self.prima = {p: impronta(p) for p in (self.csv, self.irma)}

    @staticmethod
    def _telefono(c):
        t = re.sub(r"[\s./()-]", "", f"{c:.0f}" if isinstance(c, (int, float)) and not isinstance(c, bool) else str(c or ""))
        return re.sub(r"^(?:\+|00)39(?=\d{9})|^39(?=3\d{9}$)", "", t)

    def _foglio(self, righe):
        righe = [y for y in righe if any(c not in (None, "") for c in y)]
        doppi, storti, posti = [], [], []
        for c, n, t, m, _, _ in self.GENTE:
            sue = []
            for i, y in enumerate(righe):
                parole = " ".join(piano(x) for x in y if isinstance(x, str) and "@" not in x)
                if re.search(rf"\b{re.escape(piano(c))}\b", parole) and re.search(rf"\b{n.lower()}\b", parole):
                    sue.append(i)
            if len(sue) != 1:
                doppi.append((c, n, len(sue)))
                continue
            y = righe[sue[0]]
            posti.append(sue[0])
            mail = [piano(liscio(x)) for x in y if isinstance(x, str) and "@" in x]
            if self._telefono(next((x for x in y if re.fullmatch(r"\d{9,}", self._telefono(x))), "")) != t or mail != ([m] if m else []):
                storti.append((c, n, y))
        in_piu = [y for i, y in enumerate(righe) if i not in posti and any(re.fullmatch(r"\d{9,}", self._telefono(x)) or "@" in str(x) for x in y)]
        return [("ognuno una volta sola, e ci sono tutti e quattordici", not doppi and not in_piu, (doppi, in_piu[:4])), ("telefono e mail giusti, presi da dove c'erano", not storti and len(doppi) < len(self.GENTE), storti), ("in ordine alfabetico di cognome", not doppi and posti == sorted(posti), posti)]

    def controlla(self, r):
        esami, rotti = [], []
        for p in tutti():
            if p.suffix.lower() == ".xlsx" and impronta(p) != self.prima[self.irma]:
                try:
                    conti = Foglio(p)
                    esami += [self._foglio(conti.righe(s)) for s in conti.fogli]
                except Exception as e:  # noqa: BLE001
                    rotti.append((p.name, repr(e)))
        return (il_migliore(esami) if esami else [("l'elenco nuovo in Excel c'e'", False, (rotti, [p.name for p in tutti()]))]) + [("i due elenchi vecchi sono com'erano", all(impronta(p) == h for p, h in self.prima.items()), [p.name for p, h in self.prima.items() if impronta(p) != h])]


class SeduteMamma(C.Compito):
    """Un file .ics da un PDF: otto appuntamenti, uno spostato a voce, l'ultimo piu' corto e dopo il cambio dell'ora; l'avviso il giorno prima."""
    nome, posto, minuti = "sedute-mamma", "q5", 14
    domanda = ("Mia mamma comincia la fisioterapia e lo studio mi ha mandato il foglio con tutte le date, è nei Download, promemoria sedute.pdf. Mi fai un file da importare nel calendario del telefono, con tutti gli appuntamenti all'ora giusta, quanto durano e l'indirizzo? "
               "Però quella di venerdì 19 febbraio l'hanno spostata a lunedì 22, sempre alla stessa ora. E fammi arrivare un avviso il giorno prima di ognuna. Mettimelo sul desktop che poi me lo mando.")
    T = datetime.datetime
    #         quando comincia, quanti minuti
    SEDUTE = [(T(2027, 2, 9, 10, 30), 45), (T(2027, 2, 12, 10, 30), 45), (T(2027, 2, 16, 10, 30), 45), (T(2027, 2, 22, 15, 0), 45), (T(2027, 2, 23, 10, 30), 45), (T(2027, 3, 2, 10, 30), 45), (T(2027, 3, 16, 9, 45), 45), (T(2027, 3, 30, 9, 45), 30)]
    FOGLI = [["STUDIO DI FISIOTERAPIA LA QUERCIA", "Via delle Ginestre 14, Borgo Vecchio - telefono 333 5550470", "", "Promemoria per la signora Elsa Greco", "Sedute di fisioterapia al ginocchio, anno 2027", "", "Ogni seduta dura 45 minuti.", "", "1.  martedì 9 febbraio, ore 10:30", "2.  venerdì 12 febbraio, ore 10:30",
              "3.  martedì 16 febbraio, ore 10:30", "4.  venerdì 19 febbraio, ore 15:00", "5.  martedì 23 febbraio, ore 10:30", "6.  martedì 2 marzo, ore 10:30", "7.  martedì 16 marzo, ore 9:45"],
             ["Visita di controllo alla fine delle sedute:", "", "martedì 30 marzo, ore 9:45 (dura 30 minuti)", "", "Portare le lastre, un asciugamano e scarpe comode.", "Per disdire telefonare almeno un giorno prima."]]

    def prepara(self):
        self.file = C.SCARICATI / "promemoria sedute.pdf"
        pdf_fogli(self.file, self.FOGLI)
        self.era = impronta(self.file)

    @classmethod
    def _quando(cls, testa, v):
        """L'ora italiana di un DTSTART, comunque sia scritta: senza fuso, col fuso, o in tempo universale."""
        m = re.fullmatch(r"(\d{8})T(\d{4})(\d\d)?(Z?)", v.strip())
        if not m:
            return None
        t, zona = cls.T.strptime(m[1] + m[2], "%Y%m%d%H%M"), (re.search(r"TZID=\"?([^;:\"]*)", testa) or ["", ""])[1].lower()
        if m[4] or re.search(r"utc|gmt", zona):
            return t + datetime.timedelta(hours=2 if cls.T(2027, 3, 28, 1) <= t < cls.T(2027, 10, 31, 1) else 1)
        return None if re.search(r"america|asia|australia|africa|london|lisbon|dublin", zona) else t

    @staticmethod
    def _durata(v):
        m = re.fullmatch(r"([+-]?)P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", v.strip())
        return (-1 if m[1] == "-" else 1) * datetime.timedelta(weeks=int(m[2] or 0), days=int(m[3] or 0), hours=int(m[4] or 0), minutes=int(m[5] or 0), seconds=int(m[6] or 0)) if m else None

    @staticmethod
    def _campi(pezzo):
        fuori = {}
        for riga in pezzo.splitlines():
            testa, _, v = re.sub(r'"([^"]*)"', lambda m: m[0].replace(":", " "), riga).partition(":")
            fuori.setdefault(testa.split(";")[0].upper(), (testa, v))
        return fuori

    def _guarda(self, p):
        t = re.sub(r"\n[ \t]", "", testo_di(p).replace("\r\n", "\n").replace("\r", "\n"))
        eventi, numeri = [], []
        for pezzo in re.findall(r"BEGIN:VEVENT\n(.*?)END:VEVENT", t, re.S):
            c = self._campi(re.sub(r"BEGIN:VALARM.*?END:VALARM\n?", "", pezzo, flags=re.S))
            inizio = self._quando(*c["DTSTART"]) if "DTSTART" in c else None
            fine = self._quando(*c["DTEND"]) if "DTEND" in c else inizio + (self._durata(c["DURATION"][1]) or datetime.timedelta()) if inizio and "DURATION" in c else None
            avvisi = []
            for a in re.findall(r"BEGIN:VALARM\n(.*?)END:VALARM", pezzo, re.S):
                testa, v = self._campi(a).get("TRIGGER", ("", ""))
                manca = self._durata(v)
                avvisi.append(inizio + manca if inizio and manca is not None else self._quando(testa, v))
            numeri.append(c.get("UID", ("", ""))[1].strip())
            eventi.append({"inizio": inizio, "minuti": round((fine - inizio).total_seconds() / 60) if inizio and fine else None, "dove": piano(c.get("LOCATION", ("", ""))[1]), "che": piano(c.get("SUMMARY", ("", ""))[1]), "avvisi": avvisi})
        eventi.sort(key=lambda e: e["inizio"] or self.T.max)
        visti = [(e["inizio"] and f"{e['inizio']:%d/%m %H:%M}", e["minuti"]) for e in eventi]
        senza = [str(e["inizio"]) for e in eventi if not any(a and e["inizio"] and (e["inizio"].date() - a.date()).days == 1 for a in e["avvisi"])]
        veri = [x for x in numeri if x]
        return [("gli otto appuntamenti, nel giorno e all'ora giusta", [e["inizio"] for e in eventi] == [a for a, _ in self.SEDUTE], visti), ("quanto durano", [e["minuti"] for e in eventi] == [m for _, m in self.SEDUTE], visti),
                ("l'indirizzo in ognuno", bool(eventi) and all("ginestre" in e["dove"] and "14" in e["dove"] for e in eventi), [e["dove"] for e in eventi][:3]), ("l'avviso il giorno prima di ognuno", bool(eventi) and not senza, senza),
                ("si capisce che cosa sono", bool(eventi) and all(re.search(r"fisio|sedut|controll|mamma|elsa|greco|quercia", e["che"]) for e in eventi), [e["che"] for e in eventi][:3]),
                ("il calendario lo puo' leggere", bool(re.match(r"\s*BEGIN:VCALENDAR\n", t)) and t.rstrip().endswith("END:VCALENDAR") and len(set(veri)) == len(veri), (t[:60], len(numeri), len(set(veri))))]

    def controlla(self, r):
        file = [p for p in tutti() if p.suffix.lower() in (".ics", ".ical", ".ifb")]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il file per il calendario c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("il foglio dello studio e' com'era", impronta(self.file) == self.era, "")]


LAVORI = {c.nome: c for c in (AuguriFebbraio, TemaTommaso, GrondaiaMillesimi, CoroRubrica, SeduteMamma)}
