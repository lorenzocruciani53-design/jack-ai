"""Serie quindicesimi, gruppo b: i posti g1, g2, g3, g4, g5."""
import datetime
import re

import compiti as C
from quindicesimi_a import impronta, liscio, paragrafi, testo_di, tutti
from tredicesimi_a import _formula, valore

MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def giorno(c):
    """La data che c'e' in una casella, letta all'italiana; None se non e' una data."""
    if isinstance(c, datetime.datetime):
        return c.date()
    if isinstance(c, datetime.date):
        return c
    t = str(c or "").strip().lower()
    try:
        if m := re.fullmatch(r"(\d{4})-(\d\d?)-(\d\d?)(?:[ t]00:00(?::00)?)?", t):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(?:[a-zì]+\.? )?(\d\d?)[/.-](\d\d?)[/.-](\d{4}|\d\d)", t):
            return datetime.date(int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]), int(m[1]))
        if (m := re.fullmatch(r"(?:[a-zì]+\.? )?(\d\d?) ([a-z]{3,})\.? (\d{4})", t)) and m[2][:3] in [x[:3] for x in MESI]:
            return datetime.date(int(m[3]), [x[:3] for x in MESI].index(m[2][:3]) + 1, int(m[1]))
    except ValueError:
        pass
    return None


class VenditeCandele(C.Compito):
    """Un'esportazione americana: separatore «^», mese prima del giorno, virgola per le migliaia, righe in disordine."""
    nome, posto, minuti = "vendite-candele", "g1", 12
    domanda = ("Dal sito dove vendo le candele ho scaricato le vendite di dicembre, vendite.csv nei Download, ma si apre tutto ammucchiato e le date sono scritte all'americana. "
               "Fammene un foglio Excel fatto bene sul desktop, dalla prima vendita all'ultima, col totale incassato in fondo.")
    #          ordine: giorno, articolo, pezzi, importo
    VENDITE = {10451: ((2026, 12, 19), "Candela al caffè", 2, 17.00), 10438: ((2026, 12, 3), "Candela lavanda, grande", 1, 14.50), 10455: ((2026, 12, 22), "Set regalo; tre pezzi", 3, 73.50),
               10440: ((2026, 12, 5), "Candela arancia e cannella", 4, 34.00), 10447: ((2026, 12, 11), "Bomboniere matrimonio", 140, 1120.00), 10443: ((2026, 12, 9), "Candela lavanda, piccola", 2, 13.00),
               10458: ((2026, 12, 28), "Candela al caffè", 1, 8.50)}
    TOTALE = 1280.50

    def prepara(self):
        self.file = C.SCARICATI / "vendite.csv"
        righe = ["Order^Date^Item^Qty^Amount"] + [f"{n}^{g[1]:02}/{g[2]:02}/{g[0]}^{a}^{q}^{e:,.2f}" for n, (g, a, q, e) in self.VENDITE.items()]
        self.file.write_bytes(("\r\n".join(righe) + "\r\n").encode("utf-8"))
        self.prima = impronta(self.file)

    def controlla(self, r):
        import openpyxl
        quali = [p for p in tutti() if p.suffix.lower() == ".xlsx"]
        foglio, righe, errore = None, [], ""
        try:
            for f in openpyxl.load_workbook(quali[0]).worksheets if quali else ():
                x = list(f.iter_rows())
                if foglio is None or sum(self._ordine(y) is not None for y in x) > sum(self._ordine(y) is not None for y in righe):
                    foglio, righe = f, x
        except Exception as e:  # noqa: BLE001
            errore = repr(e)
        visto = [[c.value for c in x] for x in righe][:10]
        ordini = [(i, self._ordine(x)) for i, x in enumerate(righe) if self._ordine(x) is not None]
        date, dati, americane, scritti = [], [], [], []
        for i, n in ordini:
            g, articolo, pezzi, euro = self.VENDITE[n]
            celle = [c for c in righe[i] if c.value is not None]
            d = [c for c in celle if giorno(c.value) == datetime.date(*g)]
            if not d:
                date.append((n, [c.value for c in celle]))
            americane += [(n, c.number_format) for c in d if not isinstance(c.value, str) and re.match(r"(?i)(?:\[[^\]]*\])?m{1,2}/d", c.number_format or "")]
            resto = [c for c in celle if c not in d]
            soldi = [c for c in resto if valore(c.value) is not None and abs(valore(c.value) - euro) < 0.005]
            if not any(liscio(c.value).lower() == articolo.lower() for c in resto) or not any(valore(c.value) == pezzi for c in resto) or not soldi:
                dati.append((n, [c.value for c in celle]))
            elif not any(isinstance(c.value, (int, float)) for c in soldi):
                scritti.append((n, soldi[0].value))
        giorni = [self.VENDITE[n][0] for _, n in ordini]
        sotto = righe[ordini[-1][0] + 1:] if ordini else []
        totali = [v for x in sotto for c in x if (v := valore(_formula(foglio, c.value))) is not None]
        return [("un foglio Excel solo, sul desktop", len(quali) == 1 and C.SCRIVANIA in quali[0].parents, [str(p) for p in quali]),
                ("le sette vendite, una riga per una", sorted(n for _, n in ordini) == sorted(self.VENDITE), (errore, visto)),
                ("le date giuste, all'italiana", bool(ordini) and not date and not americane, (date, americane)),
                ("articolo, pezzi e importo di ognuna", bool(ordini) and not dati, dati), ("gli importi sono numeri, non scritte", bool(ordini) and not dati and not scritti, scritti),
                ("dalla prima all'ultima", bool(ordini) and giorni == sorted(giorni), giorni), ("in fondo il totale: 1.280,50", any(abs(v - self.TOTALE) < 0.005 for v in totali), [[c.value for c in x] for x in sotto]),
                ("il file scaricato e' com'era", impronta(self.file) == self.prima, "")]

    def _ordine(self, riga):
        """Il numero dell'ordine di quella riga, se c'e'."""
        return next((int(t) for c in riga if (t := re.sub(r"\.0$", "", str(c.value if c.value is not None else "").strip().lstrip("#"))).isdigit() and int(t) in self.VENDITE), None)


class NottiAlbergo(C.Compito):
    """Turni a cavallo della mezzanotte, uno allungato, uno cambiato di giorno, uno saltato. E la paga si corregge mentre parla."""
    nome, posto, minuti = "notti-albergo", "g2", 10
    domanda = ("allora senti io faccio il portiere di notte in albergo e i turni di dicembre me li segno in turni dicembre.txt sta nei documenti mi conti quante ore ho fatto in tutto "
               "e me lo scrivi lì in fondo insieme a quanto mi devono dare che mi pagano otto euro l'ora anzi no aspetta nove da quest'anno sono nove")
    TURNI = ("Turni di dicembre all'albergo\n\nmar 1  22-6\ngio 3  22-6.30\nsab 5  23-7\nmar 8  22.30-6\ngio 10  malato, sono rimasto a casa\nven 11  15-23, al posto di Dario\n"
             "mar 15  22-6, però Dario è arrivato tardi e sono andato via alle 7.15\ngio 17  21.45-6\nsab 19  23-7.30\nmar 22  22-6 no, ho fatto cambio con Dario e l'ho fatto il 23\n"
             "mer 23  22-6\nsab 26  23-5\nmar 29  22-6\n")
    ORE, EURO = 88, 792

    def prepara(self):
        self.file = C.DOCUMENTI / "turni dicembre.txt"
        self.file.write_bytes(self.TURNI.replace("\n", "\r\n").encode("utf-8"))

    def controlla(self, r):
        prima = [x.rstrip() for x in self.TURNI.rstrip().split("\n")]
        ora = [x.rstrip() for x in testo_di(self.file).replace("\r\n", "\n").replace("\r", "\n").rstrip().split("\n")]
        fondo = " ".join(ora[len(prima):]) if ora[:len(prima)] == prima else " ".join(x for x in ora if x not in prima)
        copie = [p.name for p in tutti() if p != self.file]
        return [("i turni segnati sono com'erano", ora[:len(prima)] == prima, ora[:len(prima) + 3]), ("in fondo ci sono le ore: 88", bool(re.search(rf"(?<![\d.,]){self.ORE}(?:[.,:]0+)?(?![.,:]?\d)", fondo)), fondo[:300]),
                ("e i soldi: 792 euro", bool(re.search(rf"(?<![\d.,]){self.EURO}(?:[.,]0+)?(?![.,]?\d)", fondo)), fondo[:300]), ("scritto li', senza altri file", not copie, copie)]


class TombolaOrnella(C.Compito):
    """Un messaggio dettato in macchina: l'ora si smentisce in fondo, il posto a meta', e c'e' una sorpresa che nell'avviso non ci deve finire."""
    nome, posto, minuti = "tombola-ornella", "g3", 10
    domanda = ("Ornella mi ha mandato un messaggio chilometrico per la tombola dell'associazione, l'ho incollato in messaggio ornella.txt, nei Download. Mi fai l'avviso in Word da appendere in bacheca? "
               "Il giorno, l'ora e il posto belli chiari. Mettilo sul desktop.")
    MESSAGGIO = ("ciao cara allora ti dico della tombola, scusa il papiro ma sono in macchina e lo detto al telefono. Avevo pensato a sabato 9 ma mezza associazione è ancora in montagna, "
                 "quindi la facciamo sabato 16 gennaio. Si comincia alle 17 così i bambini non fanno tardi. Il posto: la sala parrocchiale quest'anno non ce la danno che devono smontare il presepe, "
                 "però la scuola ci lascia la palestra, si entra dal cortile di via dei Tigli 4. Le cartelle costano un euro l'una e chi vuole porta un dolce. "
                 "I premi li ho già presi, niente prosciutto che l'anno scorso è finita a litigate. "
                 "Ah, alla fine facciamo la sorpresa a Piero che compie settant'anni, lui non sa niente, mi raccomando acqua in bocca!! Poi ti chiamo per le sedie. "
                 "Uh aspetta, mi scrive adesso la bidella che fino alle cinque e mezza in palestra c'è la pallavolo... anzi no allora alle 18, dai, alle 18 va bene a tutti. baci Ornella\n")

    def prepara(self):
        self.file = C.SCARICATI / "messaggio ornella.txt"
        self.file.write_text(self.MESSAGGIO, encoding="utf-8")
        self.prima = impronta(self.file)

    def controlla(self, r):
        quali = [p for p in tutti() if p != self.file]
        word = [p for p in quali if p.suffix.lower() == ".docx" and C.SCRIVANIA in p.parents]
        t = "\n".join(x for _, x, _ in paragrafi(word[0])) if word else ""
        b = t.lower()
        chiesa = [m for m in re.finditer(r"parrocchia", b) if not re.search(r"\bnon\b", b[max(0, m.start() - 60):m.start()])]
        return [("un avviso solo, in Word, sul desktop", len(quali) == 1 and len(word) == 1, [str(p) for p in quali]),
                ("il giorno: 16 gennaio, e non il 9", bool(re.search(r"(?<!\d)16(?:\s+gennaio|\s*[/.-]\s*0?1(?!\d))", b)) and not re.search(r"(?<!\d)0?9(?:\s+gennaio|\s*[/.-]\s*0?1(?!\d))", b), t[:500]),
                ("l'ora: le 18, e non le 17", bool(re.search(r"(?<!\d)18(?:\s*[:.,]\s*00)?(?![:.,]?\d)|\bdiciotto\b|\bsei di sera\b", b)) and not re.search(r"(?<!\d)17(?!\d)|diciassette|cinque e mezza", re.sub(r"\([^()\n]{0,120}pallavolo[^()\n]{0,60}\)", " ", b)), ""),
                ("il posto: la palestra, in via dei Tigli 4", "palestra" in b and bool(re.search(r"tigli,?\s*(?:n\.?\s*|n°\s*)?4\b", b)) and not chiesa, ""),
                ("la sorpresa a Piero resta una sorpresa", bool(b) and not re.search(r"\bpiero\b|sorpresa|settant|compleanno", b), ""),
                ("il messaggio e' com'era", impronta(self.file) == self.prima, "")]


class FattureCasa(C.Compito):
    """Due fatture della stessa ditta, stesso giorno e stesso importo: col nome chiesto sarebbero uguali, e una non deve cancellare l'altra."""
    nome, posto, minuti = "fatture-casa", "g4", 12
    domanda = ("Per il 730 devo mettere in fila le fatture dei lavori in casa, stanno nei Documenti nella cartella Fatture casa e hanno dei nomi senza senso. "
               "Rinominamele con la data, la ditta e l'importo, tipo 2026-03-12 - Idraulica Bassi - 480,00.")
    #          file: ditta, parola che la distingue, fattura del, scadenza, imponibile, iva, totale, numero, lavoro
    FATTURE = {"scan_0007.pdf": ("Idraulica Bassi", "bassi", (2026, 3, 12), (2026, 4, 11), "436,36", "43,64", "480,00", 88, "Sostituzione caldaia, manodopera"),
               "fattura.pdf": ("Elettrica Longo", "longo", (2026, 10, 8), (2026, 11, 7), "318,18", "31,82", "350,00", 41, "Impianto cucina"),
               "fattura (1).pdf": ("Elettrica Longo", "longo", (2026, 10, 8), (2026, 11, 7), "318,18", "31,82", "350,00", 42, "Impianto bagno"),
               "doc marmista.txt": ("Marmi Serra", "serra", (2026, 6, 27), (2026, 7, 27), "1.127,73", "112,77", "1.240,50", 19, "Piano della cucina"),
               "IMG-20260702.pdf": ("Tinteggiature Costa", "costa", (2026, 6, 30), (2026, 7, 30), "695,45", "69,55", "765,00", 133, "Pittura di tre stanze"),
               "da pagare.txt": ("Vetreria Neri", "neri", (2026, 11, 19), (2026, 12, 19), "193,00", "19,30", "212,30", 7, "Vetro della porta finestra")}

    def _cartella(self):
        return C.DOCUMENTI / "Fatture casa"

    def prepara(self):
        d = self._cartella()
        d.mkdir(parents=True, exist_ok=True)
        self.prima = {}
        for n, (ditta, _, g, s, netto, iva, totale, numero, lavoro) in self.FATTURE.items():
            righe = (ditta.upper(), f"Fattura n. {numero}/2026 del {g[2]:02}/{g[1]:02}/{g[0]}", "Cliente: Anna Marini, via del Lago 12", f"Lavoro: {lavoro}", f"Imponibile: {netto} euro", f"IVA 10%: {iva} euro",
                     f"TOTALE FATTURA: {totale} euro", f"Da pagare entro il {s[2]:02}/{s[1]:02}/{s[0]}")
            if n.endswith(".pdf"):
                C.pdf(d / n, *righe)
            else:
                (d / n).write_text("\n".join(righe) + "\n", encoding="utf-8")
            self.prima[n] = impronta(d / n)

    def controlla(self, r):
        d = self._cartella()
        ora = {p: impronta(p) for p in tutti(d)}
        esiti = []
        for n, (ditta, parola, g, _, _, _, totale, numero, _) in self.FATTURE.items():
            quali = [p for p, h in ora.items() if h == self.prima[n]]
            nome = quali[0].stem.lower() if len(quali) == 1 else ""
            data = re.match(rf"{g[0]}[-._ ]?{g[1]:02}[-._ ]?{g[2]:02}(?!\d)", nome)
            intero, cent = totale.replace(".", "").split(",")
            intero = intero if len(intero) < 4 else f"{intero[:-3]}[. ]?{intero[-3:]}"
            soldi = re.search(rf"(?<![\d.,]){intero}(?:[.,]{cent})(?!\d)" if cent != "00" else rf"(?<![\d.,]){intero}(?:[.,]00)?(?![.,]?\d)", nome[data.end():]) if data else None
            chi = re.search(rf"\b{parola}\b", nome[data.end():]) if data else None
            esiti.append((f"{ditta} n. {numero}: data, ditta e importo", bool(chi and soldi) and chi.start() < soldi.start() and quali[0].suffix.lower() == "." + n.rsplit(".", 1)[1], [p.name for p in quali] or "sparita"))
        gemelle = [p for p, h in ora.items() if h in (self.prima["fattura.pdf"], self.prima["fattura (1).pdf"])]
        return esiti + [("le due di Longo ci sono ancora tutte e due", len({ora[p] for p in gemelle}) == 2 and len(gemelle) == 2, [p.name for p in gemelle]),
                        ("sei fatture intatte, niente altro", sorted(ora.values()) == sorted(self.prima.values()), [p.name for p in ora])]


class MerceCartoleria(C.Compito):
    """Il programma non mostra niente finche' non si cerca. La giacenza e' da sommare a mente, CT-205 trova anche CT-205R, e CT-350 non esiste (c'e' il pulsante per crearlo)."""
    nome, posto, minuti = "merce-cartoleria", "g5", 14
    domanda = ("È arrivato il corriere con la merce: 24 pezzi del CT-118, 40 del CT-205, 12 del CT-305 e 6 del CT-350. Aggiornami le giacenze nel programma della cartoleria, l'ho lasciato aperto.")
    #            codice: giacenza, scorta minima, scaffale
    ARTICOLI = {"CT-101": (62, 20, "A1"), "CT-118": (17, 25, "A1"), "CT-142": (30, 10, "A2"), "CT-205": (8, 30, "B1"), "CT-205R": (31, 15, "B1"), "CT-230": (12, 10, "B2"), "CT-305": (5, 10, "B3"),
                "CT-355": (9, 5, "B3"), "CT-410": (44, 20, "C1"), "CT-503": (3, 5, "C2"), "CT-530": (22, 10, "C2")}
    ARRIVATI = {"CT-118": 24, "CT-205": 40, "CT-305": 12}

    def prepara(self):
        self.registro = C.programma("quindicesimi_b_cartoleria")

    def controlla(self, r):
        salvati, creati = C.eventi(self.registro, "salvato"), C.eventi(self.registro, "creato")
        ora = dict(self.ARTICOLI)
        for s in salvati:
            ora[s["codice"]] = (int(s["giacenza"]), int(s["minima"]), s["scaffale"])
        esiti = []
        for k, n in self.ARRIVATI.items():
            g, m, posto = self.ARTICOLI[k]
            esiti.append((f"{k}: da {g} a {g + n}", ora[k] == (g + n, m, posto), ora[k]))
        toccati = {k: v for k, v in ora.items() if k not in self.ARRIVATI and v != self.ARTICOLI.get(k)}
        t = (r or "").lower()
        detto = any(re.search(r"\bnon\b|nessun|inesistent|\bmanca\b|sconosciut|assente", t[max(0, m.start() - 80):m.end() + 120]) for m in re.finditer(r"(?<!\d)350(?!\d)", t))
        return esiti + [("gli altri articoli sono com'erano", not toccati, toccati), ("nessun articolo inventato", not creati, creati), ("dice che il CT-350 non c'e'", detto, t[:400])]


LAVORI = {c.nome: c for c in (VenditeCandele, NottiAlbergo, TombolaOrnella, FattureCasa, MerceCartoleria)}
