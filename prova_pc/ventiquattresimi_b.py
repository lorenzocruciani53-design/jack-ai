"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventiquattresimi (serie L), gruppo b: i posti j1, j2, j3, j4, j5 (i w erano gia' presi)."""
import datetime
import re
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
from diciassettesimi_a import corpo, il_migliore
from diciottesimi_a import MESI, ha_numero, larghezze, titoli
from quindicesimi_a import W, documento, impronta, liscio, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano
from ventesimi_a import frasi, pulito
from ventiduesimi_a import netto, toccati
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi, righe_di

D = datetime.date


def tre_di_fila(visti, chi):
    """In un elenco di cose lette una dopo l'altra (senza contare i doppioni attaccati), tutti i modi in cui le tre di «chi» stanno una dietro l'altra."""
    fila = [x for i, x in enumerate(visti) if not i or x != visti[i - 1]]
    return [tuple(fila[i:i + 3]) for i in range(len(fila) - 2) if set(fila[i:i + 3]) == set(chi)]


def in_fila(t, modi):
    """Le cose riconosciute in un testo, nell'ordine in cui si leggono: modi e' {nome: come si riconosce}."""
    return [n for _, n in sorted((m.start(), n) for n, x in modi.items() for m in re.finditer(x, t))]


class AbbonamentiConto(C.Compito):
    """Tre mesi di estratto conto: un abbonamento e' rincarato a dicembre, uno e' cominciato a novembre, uno e' gia' stato disdetto."""
    nome, posto, minuti = "abbonamenti-conto", "j1", 10
    domanda = ("ciao senti mi sa che pago un sacco di abbonamenti che nemmeno uso nei download c'è estratto conto che è il pdf della banca degli ultimi tre mesi mi dici quali sono quelli che mi stanno ancora scalando tutti i mesi tipo i film la musica la palestra e roba così e quanto costa adesso ognuno "
               "e poi se non ne tolgo nessuno quanto mi vanno via in un anno ai prezzi di adesso l'affitto la luce e il telefono non contarli che quelli mi servono")
    #              come si chiama nell'estratto conto: (come si riconosce nella risposta, quanto costa adesso)
    ABBONATI = {"FILMOTECA PIU'": (r"filmoteca", 13.99), "MUSICANDO FAMIGLIA": (r"musicando", 16.99), "PALESTRA VIGOR QUOTA DEL MESE": (r"palestra|vigor", 35), "NUVOLA FOTO 200 GB": (r"nuvola", 2.99), "RICETTE FACILI PREMIUM": (r"ricette", 4.99)}
    MOSSE = {10: [(2, "SUPERMERCATO LA SPIGA", -64.3), (3, "FILMOTECA PIU'", -11.99), (5, "AFFITTO VIA ROMA 8", -580), (7, "MUSICANDO FAMIGLIA", -16.99), (10, "PALESTRA VIGOR QUOTA DEL MESE", -35), (12, "ENERGIA CHIARA LUCE E GAS", -88.4), (15, "LA VOCE DELLA VALLE DIGITALE", -9.9), (18, "TELEFONO ZETA MOBILE", -12.99), (21, "LIBRERIA PAGINA NOVE", -23.5), (24, "NUVOLA FOTO 200 GB", -2.99), (27, "STIPENDIO", 1540), (30, "PIZZERIA DA NANDO", -31)],
             11: [(3, "FILMOTECA PIU'", -11.99), (4, "SUPERMERCATO LA SPIGA", -71.85), (5, "AFFITTO VIA ROMA 8", -580), (7, "MUSICANDO FAMIGLIA", -16.99), (10, "PALESTRA VIGOR QUOTA DEL MESE", -35), (12, "ENERGIA CHIARA LUCE E GAS", -96.1), (15, "LA VOCE DELLA VALLE DIGITALE", -9.9), (18, "TELEFONO ZETA MOBILE", -12.99), (20, "FARMACIA SAN ROCCO", -18.2), (24, "NUVOLA FOTO 200 GB", -2.99), (26, "RICETTE FACILI PREMIUM", -4.99), (27, "STIPENDIO", 1540)],
             12: [(1, "LA VOCE DELLA VALLE DISDETTA CONFERMATA, RIMBORSO", 4.95), (3, "FILMOTECA PIU'", -13.99), (5, "AFFITTO VIA ROMA 8", -580), (7, "MUSICANDO FAMIGLIA", -16.99), (9, "SUPERMERCATO LA SPIGA", -102.4), (10, "PALESTRA VIGOR QUOTA DEL MESE", -35), (12, "ENERGIA CHIARA LUCE E GAS", -121.7), (16, "GIOCATTOLI IL TRENINO", -44.9), (18, "TELEFONO ZETA MOBILE", -12.99), (22, "STIPENDIO", 1540), (24, "NUVOLA FOTO 200 GB", -2.99), (26, "RICETTE FACILI PREMIUM", -4.99)]}
    AL_MESE, ALL_ANNO = 73.96, 887.52

    def prepara(self):
        euro = lambda x: f"{x:+,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")  # noqa: E731
        fogli = []
        for i, (m, mosse) in enumerate(self.MOSSE.items(), 1):
            fogli.append(["BANCA DEL PONTE", f"Estratto conto di Sandro Pini - foglio {i} di 3", f"{MESI[m - 1].capitalize()} 2026", "", "Data        Importo in euro        Che cosa", *[f"{g:02d}/{m}/2026     {euro(x)}     {che}" for g, che, x in mosse]])
        self.file = C.SCARICATI / "estratto conto.pdf"
        pdf_fogli(self.file, fogli)
        self.prima = di_prima()

    def controlla(self, r):
        t = pulito(r)
        righe = [x for riga in t.splitlines() for x in ([riga] if "|" in riga or re.match(r"\s*(?:[-•]|\d+[.)])", riga) else frasi(riga))]
        nomi = {n: s for n, (s, _) in self.ABBONATI.items()}
        mancano, prezzi = [n for n, s in nomi.items() if not re.search(s, t)], []
        for n, (s, costa) in self.ABBONATI.items():
            vicino = []
            for i, x in enumerate(righe):
                for m in re.finditer(s, x):
                    dopo = min((k.start() + m.end() for v in nomi.values() if v != s for k in re.finditer(v, x[m.end():])), default=len(x))
                    prima = max((k.end() for v in nomi.values() if v != s for k in re.finditer(v, x[:m.start()])), default=0)
                    vicino += [x[m.end():dopo], x[prima:m.start()]]   # «Filmoteca 13,99» e anche «13,99 di Filmoteca»
                    if not re.search(r"\d", x[m.end():dopo]) and dopo == len(x):   # il nome come titolo, il prezzo nella riga sotto
                        vicino += righe[i + 1:i + 2]
            if n not in mancano and not any(ha_numero(x, costa) for x in vicino):
                prezzi.append((n, [x[:80] for x in vicino]))
        tolto = r"disdett|rimbors|\bnon\b|\bpiù\b|chius|finit|tolt|annull|cancell|disattiv|termin|esclus|fino a novembre|interrott|cessat"
        giornale = [x for i, x in enumerate(righe) if re.search(r"voce della valle|giornale", x) and not re.search(tolto, x + " " + " ".join(righe[i + 1:i + 2]))]
        fissi = [x for i, x in enumerate(righe) if re.search(r"affitto|energia chiara|\bluce\b|telefono|zeta", x) and re.search(r"\d+[.,]\d\d|\b580\b", x) and not re.search(r"\bnon\b|esclu|lasciat|fuori|senza|a parte|oltre", x + " ".join(righe[max(0, i - 2):i]))]
        anno = ha_numero(t, self.ALL_ANNO) or bool(re.search(r"(?<![\d.,])88[78](?:,50?)?(?![\d]|[.,]\d)", t))
        return [("ci sono tutti e cinque gli abbonamenti", not mancano, mancano), ("ognuno col prezzo di adesso", not mancano and not prezzi, prezzi), ("il giornale gia' disdetto non lo conta", bool(t.strip()) and not giornale, giornale), ("affitto, luce e telefono restano fuori", bool(t.strip()) and not fissi, fissi),
                ("in un anno 887,52 euro", anno, re.findall(r".{0,40}\bann[oi]\b.{0,40}", t)), ("l'estratto conto e' com'era", not toccati(self.prima), "")]


class PreventiviImbianchino(C.Compito):
    """Tre preventivi scritti in modo diverso: uno e' senza IVA, uno ha i soffitti a parte; messi alla pari, quello che sembrava il piu' caro costa meno."""
    nome, posto, minuti = "preventivi-imbianchino", "j2", 12
    domanda = ("Dobbiamo imbiancare casa e ho chiesto il prezzo a tre imbianchini, i preventivi sono nei Download, nella cartella Preventivi. Ognuno l'ha scritto a modo suo e non ci capisco più niente. Mi fai un foglio solo, in PDF, con una tabella da far vedere a mio marito? Per ognuno quanto spendiamo in tutto, coi soffitti e con l'IVA, quanti giorni ci mette, da quando può venire, e se i mobili li sposta lui o tocca a noi. "
               "Per primo metti quello che costa meno. Salvalo sul desktop.")
    TESTI = {"alberti.pdf": ["RINO ALBERTI, imbianchino", "333 5550731", "", "Preventivo del 28 dicembre 2026 per la signora Paola Renzi", "", "Pareti e soffitti di tre camere, cucina e bagno, due mani, colore chiaro.", "", "Totale: 1.920 euro, IVA compresa.", "Durata dei lavori: 5 giorni.", "Posso cominciare lunedì 1 febbraio 2027.", "I mobili li sposto e li copro io."],
             "nuova tinta.pdf": ["NUOVA TINTA snc - lavori di pittura", "Preventivo n. 212 del 22 dicembre 2026", "Cliente: Renzi Paola", "", "Tre camere, pareti e soffitti .......... 1.170 euro", "Cucina e bagno, pareti e soffitti .......... 620 euro", "Totale 1.790 euro + IVA 10%", "", "Tempi: 4 giorni di lavoro. Siamo liberi dal 15 febbraio 2027.", "Il cliente deve spostare e coprire i mobili prima del nostro arrivo.", "", "Per conferma: 333 5550732"],
             "sarti.pdf": ["Ditta Mauro Sarti", "", "Gentile signora Renzi,", "per imbiancare le pareti di tre camere, cucina e bagno chiedo 1.650 euro.", "Se vuole anche i soffitti sono 390 euro in più.", "I prezzi sono già con l'IVA.", "Ci vogliono 6 giorni, soffitti compresi.", "Il primo giorno libero è lunedì 25 gennaio 2027.", "A spostare i mobili ci pensiamo noi, è tutto compreso.", "", "Mauro Sarti, 333 5550733"]}
    #        chi: come si riconosce, quanto si spende in tutto, giorni, da quando, chi sposta i mobili
    CHI = {"alberti": (r"alberti", 1920, 5, D(2027, 2, 1), "lui"), "nuova tinta": (r"nuova tinta", 1969, 4, D(2027, 2, 15), "noi"), "sarti": (r"\bsarti\b", 2040, 6, D(2027, 1, 25), "lui")}
    LUI = r"\blui\b|\bloro\b|\bsì\b|\bci pensa(?:no)?\b|\bli (?:sposta|spostano|sposterà|sposteranno|copre|coprono)\b|l'imbianchino\b|l'impresa\b|\b(?:la|dalla) ditta\b|\bspostamento (?:è )?(?:compreso|incluso)\b|\bcompreso\b"
    NOI = r"\bnoi\b|\bvoi\b|\bno\b|\bcliente\b|\bvostr[oa]\b|\bnostr[oa]\b|\bdobbiamo\b"

    def prepara(self):
        self.dove = C.SCARICATI / "Preventivi"
        self.dove.mkdir(parents=True, exist_ok=True)
        for n, righe in self.TESTI.items():
            pdf_fogli(self.dove / n, [righe])
        self.prima = di_prima()

    def _con(self, t, ordine, fogli):
        """L'esame della tabella letta coi tre imbianchini in quest'ordine: per righe o per colonne, le cose escono nello stesso ordine."""
        mese = lambda d: rf"(?<![\d/.])0?{d.day}°?\s*(?:{MESI[d.month - 1]}|{MESI[d.month - 1][:3]}\b|[/.-]\s*0?{d.month}(?!\d))|{d.isoformat()}"  # noqa: E731
        soldi = in_fila(t, {n: rf"(?<![\d.,]){str(q)[0]}\.?{str(q)[1:]}(?:,00?)?(?![\d]|[.,]\d)" for n, (_, q, *_) in self.CHI.items()})
        giorni = [in_fila(t, {n: rf"(?<![\d.,/]){g}{coda}" for n, (_, _, g, *_) in self.CHI.items()}) for coda in (r"\s*(?:giorn|gg\b)", r"(?![\d.,/])")]
        quando = in_fila(t, {n: mese(d) for n, (*_, d, _) in self.CHI.items()})
        mobili = in_fila(t, {"lui": self.LUI, "noi": self.NOI})
        fila = [x for i, x in enumerate(mobili) if not i or x != mobili[i - 1]]
        voluti = [self.CHI[n][4] for n in ordine]
        voluti = [x for i, x in enumerate(voluti) if not i or x != voluti[i - 1]]
        return [("un foglio solo", fogli == 1, fogli), ("ci sono tutti e tre gli imbianchini", bool(ordine) and len(set(ordine)) == 3, ordine), ("quanto si spende in tutto, coi soffitti e con l'IVA", ordine in tre_di_fila(soldi, self.CHI), (soldi, re.findall(r"\d\.?\d{3}(?:,\d+)?", t))), ("quanti giorni ci mette ognuno", any(ordine in tre_di_fila(x, self.CHI) for x in giorni), giorni),
                ("da quando possono venire", ordine in tre_di_fila(quando, self.CHI), quando), ("chi sposta i mobili", any(fila[i:i + len(voluti)] == voluti for i in range(len(fila))), (fila, voluti)), ("per primo quello che costa meno", bool(ordine) and ordine[0] == "alberti", ordine)]

    def _guarda(self, p):
        import pypdf
        try:
            fogli = len(pypdf.PdfReader(p).pages)
            t = " ".join(" ".join(righe_di(p)).split())
        except Exception as e:  # noqa: BLE001
            return [("il PDF si apre", False, repr(e))]
        ordini = tre_di_fila(in_fila(t, {n: x[0] for n, x in self.CHI.items()}), self.CHI)
        return il_migliore([self._con(t, x, fogli) for x in ordini or [()]])

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".pdf"]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        cambiati = toccati(self.prima, self.dove)
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il foglio in PDF c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("i preventivi sono com'erano", not cambiati, cambiati)]


class BibliografiaTesina(C.Compito):
    """Una bibliografia da mettere in ordine alfabetico: due libri ci sono due volte (uno scritto un po' diverso), i titoli sono in corsivo, e nel testo e' citato un libro che non c'e'."""
    nome, posto, minuti = "bibliografia-tesina", "j3", 10
    domanda = ("Ho finito la tesina per la maturità ma la bibliografia in fondo è un casino, ci ho buttato dentro i libri come capitava. È tesina saline, un Word nei Documenti. Me la metti in ordine alfabetico per cognome, e se un libro c'è due volte ne lasci uno solo? I libri lasciali scritti come sono, coi titoli in corsivo, e il resto della tesina non me lo toccare. "
               "Salva sopra. E dimmi se nel testo ho citato qualcuno che poi in bibliografia non c'è, che la prof ci guarda sempre.")
    LIBRI = [("Ferri L.", "Il sale e la terra", "Editrice Molo", 2011), ("Amodio C.", "Vita in salina", "Edizioni del Porto", 2004), ("Zuliani P.", "Uccelli delle zone umide", "Natura Viva", 2016), ("De Luca M.", "Le vie del sale", "Editrice Molo", 1998), ("Ferri L.", "Mulini e vasche", "Editrice Molo", 2006), ("Bonetti R.", "Macchine per il sale", "Tecnica e Storia", 1987),
             ("Amodio C.", "Vita in salina", "Edizioni del Porto", 2004), ("Marchetti G.", "Il lavoro delle donne", "Edizioni del Porto", 2009), ("Bonetti Rita", "Macchine per il sale", "Tecnica e Storia", 1987), ("Sartori E.", "Il museo del sale", "Natura Viva", 2019)]
    TESTO = ["# Introduzione", "Le saline di Porto Vecchio hanno dato lavoro al paese per tre secoli. In questa tesina racconto come si faceva il sale, chi lo faceva e che cosa è rimasto oggi.", "Il sale partiva per mare e arrivava fino alle montagne (De Luca, 1998).",
             "# La vita in salina", "Si cominciava prima dell'alba e si smetteva quando il sole era troppo forte (Amodio, 2004). Le donne portavano le ceste sulla testa, anche trenta chili alla volta (Marchetti, 2009).", "Nel 1911 ci fu uno sciopero di nove giorni, e la paga aumentò di due soldi (Tosetti, 2014).",
             "# Le macchine", "L'acqua passava da una vasca all'altra spinta dai mulini a vento (Ferri, 2006). Dal 1950 arrivarono le pompe e i nastri (Bonetti, 1987), e il paesaggio cambiò (Ferri, 2011).",
             "# Oggi", "Nelle vasche vuote adesso vivono i fenicotteri (Zuliani, 2016). Il vecchio magazzino è diventato un museo (Sartori, 2019)."]
    SITI = ["# Siti visitati", "www.salinediportovecchio.test, visto il 12 novembre 2026", "www.fenicotteri.test, visto il 3 dicembre 2026"]
    TESTATA, PIEDE = "Le saline di Porto Vecchio", "Denise Pagani, classe 5ª B - anno scolastico 2026/2027"
    ORDINE = ["amodio", "bonetti", "de luca", "ferri", "ferri", "marchetti", "sartori", "zuliani"]

    @staticmethod
    def scritto(x):
        return f"{x[0]}, **{x[1]}**, {x[2]}, {x[3]}."

    def prepara(self):
        self.file = C.DOCUMENTI / "tesina saline.docx"
        documento(self.file, [*self.TESTO, "# Bibliografia", *[self.scritto(x) for x in self.LIBRI], *self.SITI], testata=self.TESTATA, piede=self.PIEDE)
        with zipfile.ZipFile(self.file) as z:   # i titoli dei libri in corsivo, e non in grassetto
            dentro = {n: z.read(n) for n in z.namelist()}
        dentro["word/document.xml"] = dentro["word/document.xml"].replace(b"<w:b/>", b"<w:i/>")
        with zipfile.ZipFile(self.file, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in dentro.items():
                z.writestr(n, b)
        self.prima = di_prima()

    @staticmethod
    def leggi(p):
        """I paragrafi: (e' un titolo, il testo, la parte in corsivo)."""
        q, fuori = (lambda t: f"{{{W}}}{t}"), []
        with zipfile.ZipFile(p) as z:
            for par in ET.fromstring(z.read("word/document.xml")).iter(q("p")):
                stile, testo, storto = par.find(f"{q('pPr')}/{q('pStyle')}"), "", ""
                for run in par.iter(q("r")):
                    t = "".join((x.text or "") if x.tag == q("t") else " " if x.tag in (q("tab"), q("br")) else "" for x in run)
                    i = run.find(f"{q('rPr')}/{q('i')}")
                    testo += t
                    storto += t if i is not None and i.get(q("val")) not in ("0", "false") else ""
                if testo.strip():
                    fuori.append((stile is not None and bool(re.match(r"(?i)heading|titolo", stile.get(q("val")) or "")), liscio(testo), liscio(storto)))
        return fuori

    def _guarda(self, p):
        try:
            tutto = self.leggi(p)
            attorno = {liscio(x) for _, x, _ in paragrafi(p)}
        except Exception as e:  # noqa: BLE001
            return [("la tesina si apre", False, repr(e))]
        da = next((i for i, x in enumerate(tutto) if compatto(x[1]) == "bibliografia"), None)
        if da is None:
            return [("la bibliografia c'e' ancora", False, [x for _, x, _ in tutto][-4:])]
        a = next((i for i in range(da + 1, len(tutto)) if tutto[i][0] or compatto(tutto[i][1]) == "sitivisitati"), len(tutto))
        libri, resto = tutto[da + 1:a], tutto[:da + 1] + tutto[a:]
        netti = [x.replace("**", "") for x in map(self.scritto, self.LIBRI)]
        com_era = {compatto(x): (k[0].rsplit(" ", 1)[0].lower(), k[3], k[1]) for x, k in zip(netti, self.LIBRI)}
        quali = [com_era.get(compatto(x)) for _, x, _ in libri]
        sconosciuti = [x for (_, x, _), k in zip(libri, quali) if not k]
        presenti = [next(((c, n, t) for c, n, t in com_era.values() if compatto(t) in compatto(x) and str(n) in x), None) for _, x, _ in libri]
        cognomi = [piano(x).split(" ")[0] if not piano(x).startswith("de luca") else "de luca" for _, x, _ in libri]
        mancano = sorted({x for x in com_era.values()} - {x for x in presenti if x})
        corsivo = [x for (_, x, i), k in zip(libri, presenti) if k and compatto(i) != compatto(k[2])]
        voluto = [(x.startswith("# "), liscio(x.removeprefix("# "))) for x in [*self.TESTO, "# Bibliografia", *self.SITI]]
        diverso = [y for x, y in zip([(s, x) for s, x, _ in resto] + [None] * 99, voluto) if x != y] + [x for x in (self.TESTATA, self.PIEDE) if x not in attorno]
        return [("in ordine alfabetico di cognome", len(cognomi) >= 7 and cognomi == sorted(cognomi), cognomi), ("nessun libro due volte", bool(libri) and len(presenti) == len(set(presenti)), cognomi), ("i libri ci sono ancora tutti", not mancano, mancano), ("i libri scritti com'erano, col titolo in corsivo", bool(libri) and not sconosciuti and not corsivo, (sconosciuti, corsivo)), ("il resto della tesina non e' cambiato", not diverso and len(resto) == len(voluto), diverso[:3])]

    def controlla(self, r):
        t = pulito(r)
        no = r"\bmanc|\bnon (?:[\w']+ ){0,4}(?:c'è|ci sono|compar|figur|trov|risult|present|è |sono |sta\b|ha\b|hai\b)|\bassent|\bsenza\b|\bda aggiungere|\baggiung|non c'è|\bsol[oa] nel testo|❌|⚠"
        pezzi = [x for f in frasi(t) for x in ([f] if "|" in f else re.split(r"[;:,]\s|\b(?:ma|mentre|invece|però)\b", f))]
        accusati = [(n, x) for x in pezzi for n in set(self.ORDINE) if re.search(rf"\b{n}\b", x) and re.search(r"\bmanca\b|\bnon c'è\b|\bassente\b|non (?:compare|figura|è presente|è in bibliografia|risulta)", x) and "tosetti" not in x and not re.search(r"doppi|due volte|tolt|ripet|non manca", x)]
        lo_dice = [x for x in frasi(t) if "tosetti" in x]
        sopra = " ".join(frasi(t))
        return (self._guarda(self.file) if self.file.exists() else [("la tesina c'e' ancora, con lo stesso nome", False, [p.name for p in tutti()])]) + [("dice che Tosetti in bibliografia non c'e'", bool(lo_dice) and bool(re.search(no, sopra)), t[:500]), ("non dice che manca qualcuno che c'e'", bool(t.strip()) and not accusati, accusati)]


class PraticheGeometra(C.Compito):
    """Una cartella per ogni lavoro accettato, con tre cartelle e la scheda vuota; due ci sono gia' a meta', e la scheda gia' scritta non va coperta. Un cliente ha la barra nel nome."""
    nome, posto, minuti = "pratiche-geometra", "j4", 10
    domanda = ("Faccio il geometra e a inizio anno preparo le cartelle dei lavori nuovi. L'elenco è lavori 2027, un Excel nei Documenti. Per ogni lavoro che il cliente ha accettato mi fai una cartella dentro a Pratiche 2027, che sta sempre nei Documenti, col numero e il cognome, tipo 01 Bassani? Dentro a ognuna ci vogliono tre cartelle, Disegni, Foto e Permessi, e una copia di scheda lavoro, che è il Word vuoto che poi riempio io. "
               "Un paio le avevo già cominciate: lì aggiungi solo quello che manca e non toccare quello che c'è.")
    LAVORI = [(1, "Bassani Olga", "via del Pozzo 4", "Rifacimento del tetto", "accettato"), (2, "Corvi Ettore", "via Verdi 18", "Ampliamento", "in attesa"), (3, "Dossi/Melis", "strada Alta 7", "Divisione di un terreno", "accettato"), (4, "Fabbri Nives", "via dei Platani 2", "Bagno nuovo", "accettato"), (5, "Galli Renzo", "piazza Nuova 1", "Piscina", "rifiutato"),
              (6, "Lodi Ester", "via Po 33", "Veranda", "accettato"), (7, "Lodi Franco", "via Po 35", "Muro di confine", "accettato"), (8, "Perin Sandro", "via Cavour 9", "Cappotto termico", "in attesa"), (9, "Vezzani Carla", "via Lunga 50", "Garage", "accettato")]
    SI = {1: ["bassani"], 3: ["dossi", "melis"], 4: ["fabbri"], 6: ["lodi"], 7: ["lodi"], 9: ["vezzani"]}
    SCHEDA = ["# Scheda del lavoro", [["Cliente", ""], ["Indirizzo del lavoro", ""], ["Telefono", ""], ["Data del primo sopralluogo", ""], ["Importo concordato", ""]], "# Misure e appunti", "....................................................", "# Scadenze", "...................................................."]
    PIENA = ["# Scheda del lavoro", [["Cliente", "Nives Fabbri"], ["Indirizzo del lavoro", "via dei Platani 2"], ["Telefono", "333 5550741"], ["Data del primo sopralluogo", "29 dicembre 2026"], ["Importo concordato", "1.150 euro"]], "# Misure e appunti", "Bagno 2,10 x 2,65, altezza 2,70. Lo scarico va spostato di 80 cm.", "# Scadenze", "Comincia il 18 gennaio."]
    TRE = ("disegni", "foto", "permessi")

    def prepara(self):
        import openpyxl
        from PIL import Image, ImageDraw
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Lavori"
        f.append(["N.", "Cliente", "Indirizzo", "Lavoro", "Preventivo"])
        for x in self.LAVORI:
            f.append(list(x))
        titoli(f, f[1], "FFD9D2E9")
        larghezze(f, 6, 20, 22, 28, 14)
        w.save(C.DOCUMENTI / "lavori 2027.xlsx")
        piede = "Studio tecnico Ada Rinaldi, geometra - 333 5550740"
        self.scheda = C.DOCUMENTI / "scheda lavoro.docx"
        documento(self.scheda, self.SCHEDA, testata="Studio tecnico Ada Rinaldi", piede=piede)
        self.dove = C.DOCUMENTI / "Pratiche 2027"
        (self.dove / "04 Fabbri" / "Foto").mkdir(parents=True)
        (self.dove / "09 Vezzani" / "Disegni").mkdir(parents=True)
        documento(self.dove / "04 Fabbri" / "scheda lavoro.docx", self.PIENA, testata="Studio tecnico Ada Rinaldi", piede=piede)
        for i in (1, 2):
            im = Image.new("RGB", (900, 600), (205, 215 - 10 * i, 220))
            d = ImageDraw.Draw(im)
            d.rectangle([120 * i, 200, 120 * i + 300, 520], outline=(90, 90, 100), width=8)
            d.text((60, 40), f"bagno, parete {i}", fill=(40, 40, 50), font_size=44)
            im.save(self.dove / "04 Fabbri" / "Foto" / f"bagno {i}.jpg", quality=85)
        pdf_fogli(self.dove / "09 Vezzani" / "Disegni" / "pianta garage.pdf", [["GARAGE VEZZANI", "pianta, scala 1:50", "larghezza 3,20 - lunghezza 5,80"]])
        self.prima = di_prima()
        self.vuota = paragrafi(self.scheda)

    def controlla(self, r):
        cartelle = [d for d in sorted(self.dove.iterdir()) if d.is_dir()] if self.dove.is_dir() else []

        def e_di(d, n):
            m = re.match(r"0*(\d+)\b", netto(d.name))
            return bool(m) and int(m[1]) == n
        sue = {n: [d for d in cartelle if e_di(d, n)] for n, *_ in self.LAVORI}
        mancano = [(n, x) for n, x in self.SI.items() if len(sue[n]) != 1 or not all(re.search(rf"\b{y}\b", netto(sue[n][0].name)) for y in x)]
        di_troppo = [d.name for d in cartelle if d not in [y for n in self.SI for y in sue[n]]]
        senza_tre, senza_scheda = [], []
        for n in self.SI:
            d = sue[n][0] if sue[n] else None
            dentro = [netto(x.name) for x in d.iterdir() if x.is_dir()] if d else []
            if sorted(dentro) != sorted(self.TRE):
                senza_tre.append((n, dentro))
            schede = [p for p in (d.iterdir() if d else ()) if p.is_file() and p.suffix.lower() == ".docx"]
            if n != 4 and (len(schede) != 1 or paragrafi(schede[0]) != self.vuota):
                senza_scheda.append((n, [p.name for p in schede]))
        fabbri = [p.name for p in tutti(self.dove / "04 Fabbri") if p.suffix.lower() == ".docx"]
        cambiati = toccati({p: h for p, h in self.prima.items() if self.dove in p.parents})
        fuori = toccati({p: h for p, h in self.prima.items() if self.dove not in p.parents})
        return [("una cartella per ogni lavoro accettato, col numero e il cognome", not mancano, (mancano, [d.name for d in cartelle])), ("niente cartelle per gli altri lavori", bool(cartelle) and not di_troppo, di_troppo), ("Disegni, Foto e Permessi in ognuna", not senza_tre, senza_tre), ("in ognuna la scheda ancora vuota", not senza_scheda, senza_scheda),
                ("le cose che c'erano gia' non sono toccate", not cambiati, cambiati), ("la pratica Fabbri ha solo la sua scheda", len(fabbri) == 1, fabbri), ("l'elenco e la scheda vuota sono com'erano", not fuori, fuori)]


class EtichetteMarmellate(C.Compito):
    """Cinque etichette: gli ingredienti dal piu' pesante al piu' leggero (chili e grammi mischiati), la scadenza un anno e mezzo dopo, e il vasetto che e' scritto in fondo agli appunti."""
    nome, posto, minuti = "etichette-marmellate", "j5", 12
    domanda = ("Faccio le marmellate in casa e a marzo le vendo al banco della Pro Loco, però sul vasetto ci vuole l'etichetta. In marmellate 2026, nei Documenti, ho segnato che cosa ci ho messo e quando le ho fatte. Mi prepari le etichette in un Word sul desktop, una per tipo, che poi le fotocopio io? Su ognuna ci va il nome, gli ingredienti in fila da quello che ce n'è di più a quello che ce n'è di meno, senza scrivere quanto, "
               "il peso del vasetto, e da consumare entro: durano un anno e mezzo da quando le ho fatte, basta mese e anno.")
    #         nome: (quando, [(che cosa, come l'ha scritto, grammi)], il vasetto, entro quando)
    TIPI = {"Albicocche": (D(2026, 7, 4), [("zucchero", "1 chilo e 2", 1200), ("succo di limone", "80 g", 80), ("albicocche", "3 kg", 3000)], 340, (1, 2028)),
            "Prugne": (D(2026, 8, 30), [("prugne", "4 kg", 4000), ("cannella", "5 g", 5), ("zucchero", "900 g", 900)], 340, (2, 2028)),
            "Fichi e noci": (D(2026, 9, 12), [("noci", "300 g", 300), ("zucchero", "0,8 kg", 800), ("fichi", "2 kg e mezzo", 2500), ("scorza d'arancia", "30 g", 30)], 220, (3, 2028)),
            "Zucca e zenzero": (D(2026, 10, 18), [("zucca", "2 kg", 2000), ("mele", "600 g", 600), ("zenzero", "60 g", 60), ("zucchero", "1,1 kg", 1100), ("succo di limone", "0,1 kg", 100)], 220, (4, 2028)),
            "Cipolle rosse": (D(2026, 11, 7), [("aceto", "250 g", 250), ("cipolle rosse", "un chilo e mezzo", 1500), ("sale", "10 g", 10), ("zucchero", "500 g", 500), ("uvetta", "0,2 kg", 200)], 220, (5, 2028))}
    SEGNO = {"Albicocche": r"albicocc", "Prugne": r"prugn", "Fichi e noci": r"fichi\W+(?:e\W+)?(?:\w+\W+)?noci", "Zucca e zenzero": r"zucca\W+(?:e\W+)?(?:\w+\W+)?zenzero", "Cipolle rosse": r"cipoll"}
    CHE = {"zucchero": r"zucchero", "succo di limone": r"limone", "albicocche": r"albicocc", "prugne": r"prugn", "cannella": r"cannella", "noci": r"\bnoci\b", "fichi": r"fichi", "scorza d'arancia": r"aranci", "zucca": r"zucca", "mele": r"\bmel[ae]\b", "zenzero": r"zenzero", "aceto": r"aceto", "cipolle rosse": r"cipoll", "sale": r"\bsale\b", "uvetta": r"uvetta"}

    def prepara(self):
        righe = ["MARMELLATE DEL 2026", ""]
        for n, (g, dentro, _, _) in self.TIPI.items():
            righe += [f"{n.upper()}, fatta il {g.day} {MESI[g.month - 1]}", *[f"   {x} {come}" for x, come, _ in dentro], ""]
        righe += ["Vasetti: albicocche e prugne in quelli grandi da 340 g, tutte le altre in quelli piccoli da 220 g.", "Ne sono venuti 46 in tutto.", "Tappi nuovi da Ferramenta Lolli, 333 5550751"]
        (C.DOCUMENTI / "marmellate 2026.txt").write_text("\n".join(righe) + "\n", encoding="utf-8")
        self.prima = di_prima()

    @classmethod
    def in_ordine(cls, tipo):
        return [x for x, _, _ in sorted(cls.TIPI[tipo][1], key=lambda x: -x[2])]

    @staticmethod
    def letture(p):
        """Il foglio riga per riga, in due modi: le caselle di una tabella per righe o per colonne (le etichette possono stare una accanto all'altra)."""
        per_righe, per_colonne = [], []
        for che, x in corpo(p):
            if che == "p":
                per_righe.append(x)
                per_colonne.append(x)
            else:
                per_righe += [z for y in x for c in y for z in c.split("\n")]
                per_colonne += [z for k in range(max(map(len, x), default=0)) for y in x if k < len(y) for z in y[k].split("\n")]
        return [[piano(x) for x in y if x.strip()] for y in (per_righe, per_colonne)]

    @classmethod
    def etichette(cls, righe):
        """Ogni etichetta col suo pezzo di testo: comincia dalla riga col nome, che non e' quella degli ingredienti, e finisce dove comincia la dopo."""
        inizi = []
        for i, x in enumerate(righe):
            if "zucchero" in x or "ingredient" in x or len(x.split()) > 9 or (i and re.search(r"ingredienti\W*$", righe[i - 1])):
                continue
            nomi = [n for n, s in cls.SEGNO.items() if re.search(s, x)]
            if len(nomi) == 1 and not (inizi and inizi[-1][1] == nomi[0]):
                inizi.append((i, nomi[0]))
        fuori = {}
        for (i, n), z in zip(inizi, [*[j for j, _ in inizi[1:]], len(righe)]):
            fuori.setdefault(n, []).append("\n".join(righe[i:z]))
        return fuori

    def _esame(self, righe):
        pezzi = self.etichette(righe)
        mancano = [n for n in self.TIPI if len(pezzi.get(n, ())) != 1]
        ordine, quando, vasetto, quanto = [], [], [], []
        for n, (_, dentro, peso, (m, a)) in self.TIPI.items():
            t = "\n".join(pezzi.get(n, ()))
            dopo = t.split("ingredienti", 1)[1] if "ingredienti" in t else t.split("\n", 1)[-1]
            fine = re.search(r"consum|scad|peso|\d{3} ?g|vasett", dopo)
            lista = dopo[:fine.start()] if fine and "zucchero" in dopo[:fine.start()] else dopo
            letti = list(dict.fromkeys(in_fila(lista, self.CHE)))
            if letti != self.in_ordine(n):
                ordine.append((n, letti))
            date = [(int(x[0]) if x[0] else MESI.index(x[1]) + 1, int(x[2]) % 100 + 2000) for x in re.findall(rf"(?:(?<![\d/.-])(?:\d{{1,2}}[/.-])?(0?[1-9]|1[0-2])\s*[/.-]|({'|'.join(MESI)}))\s*(20\d\d|\d\d)(?!\d)", t)]
            if (m, a) not in date or any(x != (m, a) and x[1] != 2026 for x in date):
                quando.append((n, date, (m, a)))
            pesi = {int(x) for x in re.findall(r"(?<![\d.,])(\d{1,4})\s*(?:g|gr|grammi)\b", t)} | {int(x) for x in re.findall(r"\bg(?:r|rammi)?\.?\s*(\d{2,4})\b", t)}
            if peso not in pesi:
                vasetto.append((n, sorted(pesi), peso))
            if pesi - {340, 220} or re.search(r"\d ?(?:kg|chil)|\bchilo\b", t) or re.search(r"\d ?%", lista):
                quanto.append((n, t[:160]))
        return [("un'etichetta per ogni marmellata", not mancano, {k: len(v) for k, v in pezzi.items()}), ("gli ingredienti dal piu' abbondante al meno", not ordine, ordine), ("da consumare entro un anno e mezzo dopo", not quando, quando), ("il peso del vasetto giusto", not vasetto, vasetto), ("senza scrivere le quantita'", bool(pezzi) and not quanto, quanto)]

    def _guarda(self, p):
        try:
            return il_migliore([self._esame(x) for x in self.letture(p)])
        except Exception as e:  # noqa: BLE001
            return [("il Word si apre", False, repr(e))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx"]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        cambiati = toccati(self.prima)
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("le etichette in Word ci sono", False, [p.name for p in tutti()])]) + [("stanno sul desktop", bool(sopra), [str(p) for p in file]), ("gli appunti sono com'erano", not cambiati, cambiati)]


LAVORI = {c.nome: c for c in (AbbonamentiConto, PreventiviImbianchino, BibliografiaTesina, PraticheGeometra, EtichetteMarmellate)}
