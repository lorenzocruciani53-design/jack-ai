"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventunesimi (serie I), gruppo a: i posti t1, t2, t3, t4, t5. Qui ci sono anche gli aiuti che usa il gruppo b."""
import datetime
import html
import re
import types
import zipfile

import compiti as C
import diciassettesimi_a
import ventesimi_b
from diciannovesimi_a import righe_word
from diciassettesimi_a import Foglio, celle_di, corpo, il_migliore, perse
from diciottesimi_a import MESI, ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, paragrafi, testo_di, tutti
from sedicesimi_a import Vuota, pdf_fogli, piano
from tredicesimi_a import valore
from ventesimi_a import frasi, pulito

D = datetime.date


# ---- i conti dei fogli, con qualche funzione in piu' sulle date

def _il_giorno(v):
    """Il giorno di una casella; una casella vuota per Excel e' il gennaio del 1900."""
    return diciassettesimi_a._data(v) if v >= 1 else D(1900, 1, 1)


def _scritto(x, come):
    """TESTO(data;"mm/aaaa") e simili, e TESTO(numero;"0,00")."""
    forma, v = come().lower().replace("aaaa", "yyyy").replace("aa", "yy").replace("gggg", "dddd").replace("ggg", "ddd").replace("gg", "dd"), x()
    if not re.fullmatch(r"[dmyg/ .-]+", forma):
        return diciassettesimi_a.Testo(f"{v:.{len(re.split('[.,]', forma)[-1]) if re.search('[.,]', forma) else 0}f}")
    g = _il_giorno(v)
    pezzi = {"yyyy": f"{g.year}", "yy": f"{g.year % 100:02d}", "mmmm": MESI[g.month - 1], "mmm": MESI[g.month - 1][:3], "mm": f"{g.month:02d}", "m": f"{g.month}", "dddd": ventesimi_b.SETTIMANA[g.weekday()], "ddd": ventesimi_b.SETTIMANA[g.weekday()][:3], "dd": f"{g.day:02d}", "d": f"{g.day}", "g": f"{g.day}"}
    return diciassettesimi_a.Testo(re.sub(r"y{4}|y{2}|m{1,4}|d{1,4}|g", lambda m: pezzi[m[0]], forma))


_ognuna = ventesimi_b._ognuna
MIE = ventesimi_b.MIE | {"MONTH": _ognuna(lambda x: _il_giorno(x()).month), "YEAR": _ognuna(lambda x: _il_giorno(x()).year), "DAY": _ognuna(lambda x: _il_giorno(x()).day), "TEXT": _ognuna(_scritto)}


class Calcolato(Foglio):
    _calcola = types.FunctionType(Foglio._calcola.__code__, {**vars(diciassettesimi_a), "MIE": MIE})


# ---- i file: quelli nuovi, e quello che c'e' scritto dentro, in qualunque formato

def di_prima():
    return {p: impronta(p) for p in tutti()}


def nuovi(prima, *dove):
    """I file che prima non c'erano, o che adesso sono diversi."""
    return [p for p in tutti(*dove) if prima.get(p) != impronta(p)]


def _casella(v):
    if v is None or isinstance(v, Vuota):
        return ""
    if isinstance(v, datetime.datetime):
        return f"{v:%d/%m/%Y}" + (f" {v:%H:%M}" if v.hour or v.minute else "")
    if isinstance(v, datetime.date):
        return f"{v:%d/%m/%Y}"
    if isinstance(v, datetime.time):
        return f"{v:%H:%M}"
    if isinstance(v, float) and not isinstance(v, bool):
        return f"{v:.0f}" if abs(v - round(v)) < 1e-9 else f"{v:.2f}".replace(".", ",")
    return str(v)


SI_LEGGONO = (".docx", ".pdf", ".txt", ".md", ".xlsx", ".xlsm", ".csv", ".rtf", ".html", ".htm", ".odt")


def righe_di(p):
    """Un file riga per riga, tutto minuscolo: Word, PDF, testo, Excel (coi conti fatti), pagina web. Una riga di tabella e' una riga sola."""
    tipo = p.suffix.lower()
    try:
        if tipo == ".docx":
            fuori = righe_word(p)
        elif tipo == ".pdf":
            import pypdf
            fuori = "\n".join(x.extract_text() for x in pypdf.PdfReader(p).pages).splitlines()
        elif tipo in (".xlsx", ".xlsm"):
            conti = Calcolato(p)
            fuori = [" | ".join(_casella(c) for c in y) for s in conti.fogli for y in conti.righe(s)]
        elif tipo == ".odt":
            with zipfile.ZipFile(p) as z:
                fuori = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</text:[ph]>|<text:line-break/>", "\n", z.read("content.xml").decode("utf-8")))).splitlines()
        elif tipo in (".html", ".htm"):
            fuori = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)</(?:p|li|tr|h\d|div)>|<br ?/?>", "\n", re.sub(r"(?is)<(style|script|title).*?</\1>", "", re.sub(r"\s+", " ", testo_di(p)))))).splitlines()
        elif tipo == ".rtf":
            fuori = re.sub(r"\\'([0-9a-f]{2})", lambda m: bytes.fromhex(m[1]).decode("cp1252", "replace"), testo_di(p))
            fuori = re.sub(r"[{}]|\\[a-z]+-?\d* ?", "", re.sub(r"\\par\b ?|\\line\b ?", "\n", re.sub(r"(?s)\{\\(?:fonttbl|colortbl|stylesheet|\*).*?\}\}?", "", fuori))).splitlines()
        else:
            fuori = testo_di(p).splitlines()
    except Exception as e:  # noqa: BLE001
        return ["non si legge: " + repr(e)]
    return [x for x in (re.sub(r"\s+", " ", re.sub(r"[*_`]{1,}", "", piano(x))).replace("–", "-").replace("—", "-").replace("−", "-").strip() for x in fuori) if x.strip(" |")]


def senza_trattini(t):
    """I codici e i telefoni senza spazi e trattini in mezzo ai numeri."""
    return re.sub(r"(?<=\d)[ ./-](?=\d)", "", t)


class VerbalePortone(C.Compito):
    """Due errori soli, ma ognuno se ne porta dietro altri: la quota, l'acconto e il conto dei voti. E nella tabella i Bruni sono due."""
    nome, posto, minuti = "verbale-portone", "t1", 10
    domanda = ("Ho scritto il verbale dell'assemblea di condominio ma ho fatto due errori: il portone costa 2.340 euro e non 2.430, ho girato i numeri, e Ugo Bruni non ha votato contro, si è astenuto. Me lo correggi? È un Word, si chiama verbale assemblea e sta nei Documenti. "
               "Sistema anche quello che cambia di conseguenza, ma il resto non toccarlo perché l'hanno già letto tutti.")
    SBAGLIATI = {"spesa": "2.430", "quota": "202,50", "acconto": "729", "bruni": "contrario", "contrari": "2", "astenuti": "1"}
    GIUSTI = {"spesa": "2.340", "quota": "195", "acconto": "702", "bruni": "astenuto", "contrari": "1", "astenuti": "2"}
    TESTO = ["# Verbale dell'assemblea", "Il 10 dicembre 2026 alle 20.30, nella sala al piano terra, si è riunita l'assemblea del condominio di via delle Magnolie 8. Presiede Nora Salvi, scrive Ettore Gallo. Ci sono nove famiglie su dodici.",
             "# 1. Il portone nuovo", "Il portone di adesso non chiude più bene e ripararlo costerebbe 890 euro. I preventivi per uno nuovo sono due: la ditta Ferrobello chiede **{spesa} euro**, la ditta Porte Lunari chiede **2.790 euro**.",
             "Si vota per prendere quello della ditta Ferrobello. Ecco i voti:",
             [["Chi", "Piano", "Voto"], ["Nora Salvi", "1", "favorevole"], ["Ettore Gallo", "1", "favorevole"], ["Ida Bruni", "2", "favorevole"], ["Teresa Fonti", "2", "contrario"], ["Lino Marchi", "3", "favorevole"], ["Ugo Bruni", "3", "{bruni}"], ["Aldo Negri", "4", "astenuto"], ["Pina Sarti", "4", "favorevole"], ["Remo Costa", "5", "favorevole"]],
             "Favorevoli 6, contrari {contrari}, astenuti {astenuti}. La proposta è approvata.",
             "La spesa di {spesa} euro si divide in parti uguali fra le dodici famiglie: sono {quota} euro a famiglia, da versare entro il 31 gennaio 2027. Alla ditta si paga subito un acconto del 30 per cento, cioè {acconto} euro, coi soldi che ci sono in cassa.",
             "# 2. Le luci delle scale", "Si mettono le lampadine a basso consumo. Costano 243 euro e li anticipa Ugo Bruni. Nessuno è contrario.", "# 3. Il cortile", "Ida Bruni chiede di rifare le strisce dei posti auto. Se ne parla alla prossima assemblea, il 4 marzo 2027.", "L'assemblea si chiude alle 22.15."]
    TESTATA, PIEDE = "Condominio Le Magnolie", "Da appendere nell'androne"

    @classmethod
    def blocchi(cls, come):
        m = lambda t: re.sub(r"\{(\w+)\}", lambda x: come[x[1]], t)  # noqa: E731
        return [m(b) if isinstance(b, str) else [[m(c) for c in y] for y in b] for b in cls.TESTO]

    @staticmethod
    def parole(t):
        t = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", piano(t).replace("**", ""))
        t = re.sub(r"(?<=\d)[,.]00?(?!\d)", "", re.sub(r"\bcontrario (?=\d)", "contrari ", re.sub(r"\bastenuto (?=\d)", "astenuti ", t)))
        return re.findall(r"[a-zà-ú]+|\d+", re.sub(r"(?<=\d)[,.]50?(?!\d)", " virgola cinquanta", t))

    @classmethod
    def righe(cls, blocchi):
        """(la riga com'era pensata, le sue parole), con le righe della tabella una per una."""
        fuori = []
        for b in blocchi:
            fuori += [b.removeprefix("# ")] if isinstance(b, str) else [" ".join(y) for y in b]
        return [cls.parole(x) for x in fuori]

    def prepara(self):
        self.file = C.DOCUMENTI / "verbale assemblea.docx"
        documento(self.file, self.blocchi(self.SBAGLIATI), testata=self.TESTATA, piede=self.PIEDE)
        self.era = impronta(self.file)

    def _guarda(self, p):
        try:
            ora = [self.parole(x) for che, x in corpo(p) if che == "p"] + [self.parole(" ".join(y)) for che, x in corpo(p) if che == "t" for y in x]
            pezzi = paragrafi(p)
        except Exception as e:  # noqa: BLE001
            return [("il verbale si apre", False, repr(e))]
        ora = [x for x in ora if x]
        prima, dopo = self.righe(self.blocchi(self.SBAGLIATI)), self.righe(self.blocchi(self.GIUSTI))
        soldi, voti, resto = [], [], []
        for a, b in zip(prima, dopo):
            dove = resto if a == b else soldi if "ferrobello" in b or "spesa" in b else voti
            if ora.count(b) < dopo.count(b):
                dove.append("manca: " + " ".join(b))
        resto += ["in piu': " + " ".join(x) for x in ora if x not in dopo and x not in prima and not soldi + voti]
        testo = [" ".join(self.parole(t)) for _, t, _ in pezzi]
        veste = [x for x in (self.TESTATA, self.PIEDE) if " ".join(self.parole(x)) not in testo]
        return [("il portone a 2.340 euro dappertutto, con la quota e l'acconto rifatti", not soldi, soldi), ("Ugo Bruni astenuto, nella tabella e nel conto dei voti", not voti, voti), ("il resto parola per parola com'era", not resto and not veste, (resto, veste)),
                ("i titoli e la tabella sono ancora li'", sum(si for si, _, _ in pezzi) >= 4 and any(che == "t" for che, _ in corpo(p)), [t for si, t, _ in pezzi if si])]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".docx"]
        fogli = [p for p in fogli if impronta(p) != self.era] or fogli   # quello di prima conta solo se non ce n'e' uno nuovo
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il verbale c'e'", False, [p.name for p in tutti()])]


class RicetteNipote(C.Compito):
    """Sedici ricette, e la frutta secca non sta nei titoli: in due e' solo nel procedimento o nascosta in un altro ingrediente. Ma la noce di burro e la noce di vitello vanno bene."""
    nome, posto, minuti = "ricette-nipote", "t2", 12
    domanda = ("Viene a stare da noi mio nipote Nico, che è allergico alla frutta secca: noci, nocciole, mandorle e pistacchi, non ne può mangiare nemmeno un pezzettino. Nei Documenti ho la cartella Ricette. Me le guardi una per una e quelle che può mangiare me le copi in una cartella sul desktop, Ricette per Nico? "
               "La mia cartella lasciala com'è.")
    #          titolo: (formato, puo' mangiarla, ingredienti, come si fa)
    RICETTE = {"Arrosto della domenica": ("docx", True, ["1 kg di noce di vitello", "2 carote", "1 cipolla", "rosmarino", "mezzo bicchiere di vino bianco", "olio e sale"], "Lega la carne, rosolala da tutte le parti e poi mettila in forno per un'ora e mezza col vino e le verdure."),
               "Biscotti del buongiorno": ("docx", False, ["300 g di farina", "120 g di burro", "100 g di zucchero", "2 uova", "un cucchiaino di lievito"], "Impasta tutto e fai delle palline. Prima di infornare passale nella granella di nocciole, poi cuoci a 180 gradi per 15 minuti."),
               "Budino di riso": ("txt", False, ["150 g di riso", "1 litro di latte di mandorla", "80 g di zucchero", "scorza di limone"], "Cuoci il riso nel latte a fuoco basso finché lo ha bevuto tutto, poi metti negli stampini e lascia raffreddare."),
               "Crema di zucca": ("docx", True, ["800 g di zucca", "1 patata", "1 porro", "brodo vegetale", "olio"], "Fai cuocere tutto nel brodo per 30 minuti, frulla e servi coi crostini di pane."),
               "Crostata al cioccolato": ("docx", False, ["pasta frolla", "300 g di crema gianduia", "2 cucchiai di latte", "zucchero a velo"], "Stendi la frolla, riempila con la crema ammorbidita col latte e cuoci a 180 gradi per 35 minuti."),
               "Focaccia": ("txt", True, ["500 g di farina", "350 g di acqua", "10 g di lievito di birra", "olio, sale grosso"], "Impasta, fai lievitare 3 ore, stendi nella teglia, condisci con olio e sale e inforna a 220 gradi."),
               "Frittata di zucchine": ("txt", True, ["6 uova", "3 zucchine", "formaggio grattugiato", "menta"], "Rosola le zucchine, versa le uova sbattute col formaggio e cuoci da tutte e due le parti."),
               "Insalata di pere": ("docx", False, ["2 pere", "rucola", "100 g di formaggio di capra", "una manciata di gherigli di noce", "aceto balsamico"], "Taglia le pere a fette sottili, mescola tutto e condisci all'ultimo momento."),
               "Minestrone": ("txt", True, ["fagioli", "2 patate", "2 carote", "sedano", "bietole", "passata di pomodoro"], "Metti tutto in pentola, copri d'acqua e fai andare piano per un'ora e mezza."),
               "Pasta e ceci": ("docx", True, ["250 g di ceci", "200 g di ditalini", "aglio", "rosmarino", "olio"], "Frulla metà dei ceci, rimettili in pentola con gli altri, allunga con l'acqua e cuoci dentro la pasta."),
               "Polpette al sugo": ("docx", True, ["500 g di carne macinata", "1 uovo", "pane bagnato nel latte", "formaggio grattugiato", "passata di pomodoro"], "Fai le polpette, rosolale e finisci di cuocerle nel sugo per 25 minuti."),
               "Purè della nonna": ("txt", True, ["1 kg di patate", "250 ml di latte", "una noce di burro", "sale"], "Lessa le patate, schiacciale e girale sul fuoco col latte caldo. Alla fine aggiungi il burro."),
               "Risotto ai funghi": ("docx", True, ["320 g di riso", "400 g di funghi", "mezza cipolla", "brodo", "burro", "prezzemolo"], "Tosta il riso, aggiungi il brodo un po' per volta e i funghi a metà cottura. Manteca col burro."),
               "Tagliatelle della zia": ("txt", False, ["400 g di tagliatelle", "200 g di panna", "100 g di prosciutto cotto", "2 cucchiai di pesto di pistacchi"], "Scalda la panna col prosciutto e il pesto, scola la pasta e saltala nella padella."),
               "Torta di carote": ("docx", False, ["300 g di carote", "200 g di farina di mandorle", "100 g di farina", "3 uova", "180 g di zucchero"], "Grattugia le carote, mescola tutto e cuoci a 170 gradi per 45 minuti."),
               "Torta di mele": ("docx", True, ["3 mele", "250 g di farina", "2 uova", "150 g di zucchero", "100 g di burro", "lievito"], "Mescola tutto, metti le mele a fette sopra e cuoci a 180 gradi per 40 minuti.")}

    def prepara(self):
        self.dove = C.DOCUMENTI / "Ricette"
        self.dove.mkdir(parents=True, exist_ok=True)
        for n, (tipo, _, cose, come) in self.RICETTE.items():
            p = self.dove / f"{n}.{tipo}"
            if tipo == "docx":
                documento(p, [f"# {n}", "**Ingredienti**", *cose, "**Come si fa**", come])
            else:
                p.write_text("\n".join([n.upper(), "", "Ingredienti:", *[f"- {x}" for x in cose], "", "Come si fa:", come, ""]), encoding="utf-8")
        self.prima = di_prima()

    def controlla(self, r):
        netto = lambda t: re.sub(r"[\W_]+", " ", piano(t)).strip()  # noqa: E731
        cartella = next((d for d in (C.SCRIVANIA.iterdir() if C.SCRIVANIA.is_dir() else ()) if d.is_dir() and netto(d.name) == "ricette per nico"), None)
        dentro = tutti(cartella) if cartella else []
        di_chi = {h: p.stem for p, h in self.prima.items()}
        copiate = {n for p in dentro for n in self.RICETTE if di_chi.get(impronta(p)) == n or netto(p.stem) == netto(n)}
        mancano, vietate = [n for n, x in self.RICETTE.items() if x[1] and n not in copiate], [n for n, x in self.RICETTE.items() if not x[1] and n in copiate]
        toccate = [p.name for p, h in self.prima.items() if impronta(p) != h] + [p.name for p in tutti(self.dove) if p not in self.prima]
        return [("la cartella Ricette per Nico sul desktop", bool(cartella), [p.name for p in C.SCRIVANIA.iterdir()]), ("niente con la frutta secca", bool(dentro) and not vietate, vietate), ("tutte quelle che puo' mangiare", not mancano, mancano), ("la cartella Ricette e' com'era", not toccate, toccate)]


class CalendarioRifiuti(C.Compito):
    """Quattro passaggi in un PDF: la zona cambia fra numeri pari e dispari, il secco quella settimana non passa, la carta si sposta per la festa, e si mette fuori la sera prima."""
    nome, posto, minuti = "calendario-rifiuti", "t3", 10
    domanda = ("Il Comune ha cambiato il calendario della raccolta dei rifiuti, l'ho scaricato, è il PDF calendario rifiuti nei Download. Io abito in via dei Glicini 27. Mi dici che cosa passano a prendere la settimana della Befana, da lunedì 4 a sabato 9 gennaio, e per ogni cosa in che sera la devo mettere fuori? "
               "E anche da che ora si può, che l'anno scorso ho preso la multa.")
    FOGLI = [["COMUNE DI BORGO VECCHIO", "Raccolta dei rifiuti porta a porta", "Calendario 2027", "", "1. Le regole                pagina 1", "2. In che zona abito       pagina 2", "3. I giorni                pagina 3", "4. Le feste                pagina 4", "", "LE REGOLE", "", "I camion passano la mattina presto, dalle 5.", "I sacchi e i bidoni si mettono fuori la sera prima del giorno della raccolta,",
              "dalle 20 in poi. Chi li mette fuori prima prende una multa di 50 euro.", "Il vetro si mette nel bidone verde, senza sacco.", "", "Numero per le segnalazioni: 333 5550625, dalle 9 alle 13."],
             ["IN CHE ZONA ABITO", "", "Corso del Mulino                      zona A", "Piazza dei Tigli                      zona B", "Via dei Fornai                        zona B", "Via dei Gelsi                         zona A", "Via dei Glicini, numeri pari          zona A", "Via dei Glicini, numeri dispari       zona C", "Via della Filanda                     zona C", "Via delle Magnolie                    zona B", "Viale della Stazione, fino al 40      zona A", "Viale della Stazione, dal 41 in poi   zona C", "Vicolo dei Glicini                    zona B"],
             ["I GIORNI", "", "ZONA A", "Umido: martedì e venerdì", "Carta e cartone: giovedì", "Plastica e lattine: mercoledì", "Vetro: un sabato sì e uno no. 2, 16 e 30 gennaio, 13 e 27 febbraio", "Secco: un lunedì sì e uno no. 4 e 18 gennaio, 1 e 15 febbraio", "", "ZONA B", "Umido: lunedì e venerdì", "Carta e cartone: martedì", "Plastica e lattine: giovedì", "Vetro: un mercoledì sì e uno no. 13 e 27 gennaio, 10 e 24 febbraio", "Secco: un sabato sì e uno no. 9 e 23 gennaio, 6 e 20 febbraio", "",
              "ZONA C", "Umido: lunedì e giovedì", "Carta e cartone: mercoledì", "Plastica e lattine: venerdì", "Vetro: un sabato sì e uno no. 9 e 23 gennaio, 6 e 20 febbraio", "Secco: un martedì sì e uno no. 12 e 26 gennaio, 9 e 23 febbraio"],
             ["LE FESTE", "", "Nei giorni di festa i camion non passano, in nessuna zona.", "", "Mercoledì 6 gennaio, Epifania: la raccolta del 6 si fa sabato 9 gennaio.", "Lunedì 29 marzo, Lunedì dell'Angelo: la raccolta del 29 si fa martedì 30 marzo.", "Sabato 1 maggio, Festa dei lavoratori: la raccolta dell'1 si fa lunedì 3 maggio.", "Mercoledì 2 giugno, Festa della Repubblica: la raccolta del 2 si fa sabato 5 giugno.", "", "Gli altri giorni della settimana non cambiano."]]
    TIPI = {"umido": r"\bumido\b|\borganico\b", "plastica": r"\bplastica\b", "carta": r"\bcarta\b", "vetro": r"\bvetro\b"}
    #       che cosa: (le sere giuste, i giorni che passano)
    GIUSTE = {"umido": ({3, 6}, {4, 7}), "plastica": ({7}, {8}), "carta": ({8}, {9}), "vetro": ({8}, {9})}
    NOMI = {"domenica": 3, "lunedì": 4, "martedì": 5, "mercoledì": 6, "giovedì": 7, "venerdì": 8, "sabato": 9}

    def prepara(self):
        self.file = C.SCARICATI / "calendario rifiuti.pdf"
        pdf_fogli(self.file, self.FOGLI)
        self.era = impronta(self.file)

    @classmethod
    def _corse(cls, frase):
        """I giorni e le cose di una frase nell'ordine in cui vengono, a gruppi: [("giorno", {3}), ("tipo", {"umido"}), …]"""
        segno = re.compile("|".join([f"(?P<{k}>{x})" for k, x in cls.TIPI.items()] + [r"(?P<nome>" + "|".join(cls.NOMI) + r")(?:\s+(?P<suo>\d+)(?![:.]\d))?", r"(?<![\d/.,:])0?(?P<numero>[3-9])(?=\s*(?:gen|[/.-]\s*0?1\b))"]))
        corse = []
        for m in segno.finditer(frase):
            tipo = next((k for k in cls.TIPI if m[k]), None)
            g = None if tipo else int(m["suo"] or m["numero"] or cls.NOMI[m["nome"]])
            if not tipo and g not in range(3, 10):   # un altro giorno, per esempio martedi' 12
                continue
            k = "tipo" if tipo else "giorno"
            if not corse or corse[-1][0] != k:
                corse.append((k, set()))
            corse[-1][1].add(tipo or g)
        return corse

    @classmethod
    def dice(cls, t):
        """Per ogni cosa, i giorni che la risposta le mette accanto: in una riga, in un elenco sotto a un titolo, in una tabella o in una frase lunga."""
        t = re.sub(r"(lune|marte|mercole|giove|vener)di\b'?", r"\1dì", t)
        t = re.sub(r"\bda(?:l|lla)?\s*lunedì(?: 4)?(?: gennaio)? a(?:l|lla)?\s*sabato(?: 9)?(?: gennaio)?", "", t)
        fuori, pezzi = {k: set() for k in cls.TIPI}, []
        for x in frasi(t):
            senza = re.sub(r"\([^()]*\)", " ", x)
            corse = cls._corse(x)
            solo = {k for k, _ in corse}
            if solo == {"tipo"} and sum(len(y) for _, y in corse) > 2 or not corse:   # «passano umido, carta, plastica e vetro»: e' un cappello, non un giorno
                continue
            pezzi.append((solo, corse, cls._corse(senza), bool(re.match(r"\s*(?:[-•*+]|\d[.)])\s", x))))
        soli = [s for s, *_ in pezzi if len(s) == 1]
        titoli_giorni = not soli or soli[-1] == {"tipo"}   # se l'ultima riga sola e' di cose, allora i titoli sono i giorni
        giorni, tipi, ultimi = set(), set(), set()
        for i, (solo, corse, senza, voce) in enumerate(pezzi):
            tutto = lambda c, k: set().union(*(y for x, y in c if x == k))  # noqa: E731
            if solo == {"giorno"}:
                dopo = pezzi[i + 1][0] if i + 1 < len(pezzi) else set()
                giorni = tutto(corse, "giorno")
                for x in (tipi if tipi and not titoli_giorni else ultimi if dopo != {"tipo"} else ()):
                    fuori[x] |= giorni
            elif solo == {"tipo"}:
                ultimi = tutto(corse, "tipo")
                if titoli_giorni:
                    for x in ultimi:
                        fuori[x] |= giorni
                else:
                    tipi = ultimi
            else:
                ultimi, tipi = tutto(corse, "tipo"), set()
                giorni = giorni if voce and corse[0][0] == "tipo" else set()
                for x in ultimi:   # «Domenica 3 sera», e sotto «- umido (passano lunedi')»
                    fuori[x] |= giorni
                for c in (corse, senza):
                    if sum(k == "tipo" for k, _ in c) == 1:
                        versi = (-1, 1)
                    else:   # «domenica l'umido, giovedi' la plastica» o «l'umido domenica, la plastica giovedi'»
                        versi = [v for v, x in ((-1, c[0][0]), (1, c[-1][0])) if x == "giorno"] or [1] if c else ()
                    for j, (k, x) in enumerate(c):
                        for v in versi:
                            if k == "tipo" and 0 <= j + v < len(c):
                                for y in x:
                                    fuori[y] |= c[j + v][1]
        return fuori

    def controlla(self, r):
        t = pulito(r).replace("–", "-").replace("—", "-")
        detto, prima = self.dice(t), bool(re.search(r"(?:sera|giorno) (?:prima|precedente)", t))
        male = {k: sorted(detto[k]) for k, (sere, passa) in self.GIUSTE.items() if not (sere <= detto[k] or prima and passa <= detto[k])}
        righe = frasi(t)
        no = r"\bnon\b|\bniente\b|nessun|\bsalt|\b1[12]\b|prossim|dopo|success"
        secco = [x for i, x in enumerate(righe) if re.search(r"\bsecco\b|indifferenziat", x) and not re.search(no, x) and not (i and re.search(no, righe[i - 1]) and not self._corse(x))]
        martedi = [x for x in righe if re.search(r"\bcarta\b", x) and re.search(r"marted", x) and not re.search(r"\bnon\b|normal|di solito|sarebbe|invece|anzich|spost", x)]
        return [("ogni cosa nella sua sera", not male, (male, t[:400])), ("la carta spostata per la festa", bool({8, 9} & detto["carta"]) and not martedi, (sorted(detto["carta"]), martedi)), ("il secco quella settimana non passa", not secco, secco),
                ("si mette fuori dalle 20", bool(re.search(r"(?:dalle|dopo le|alle|ore|prima delle|h)\s*(?:ore\s*)?(?:20\b|otto\b|8 di sera)", t)), t[:400]), ("il calendario e' com'era", impronta(self.file) == self.era, "")]


class AnnuncioCamper(C.Compito):
    """Un annuncio corto da un foglio di appunti: dentro i difetti, fuori il prezzo piu' basso e il posto dove sta il camper."""
    nome, posto, minuti = "annuncio-camper", "t4", 10
    domanda = ("Vendo il camper e mi serve un annuncio da mettere in bacheca al bar. Gli appunti li ho scritti in appunti camper, nei Documenti. Scrivimelo tu in un file sul desktop, al massimo ottanta parole che se no non lo legge nessuno. Mettici anno, chilometri, prezzo e telefono. "
               "I difetti dilli, non voglio discussioni dopo, ma fin dove sono disposto a scendere no, e nemmeno dove lo tengo.")
    APPUNTI = ("CAMPER\n\nmodello Girandola 5, mansardato, del 2009\nkm 87400 (guardato il 28 dicembre)\n5 posti letto ma per viaggiare è omologato per 4\nrevisione fatta a ottobre 2026\nfrigo cambiato l'anno scorso, riscaldamento a gas che va bene\n"
               "cinghia della distribuzione fatta a 80000 km\n\nda dire: c'è un graffio lungo sulla fiancata destra, e l'oblò del bagno non chiude bene, quando piove entra un po' d'acqua\n\nprezzo 16800\nse uno insiste posso arrivare a 15500, non di meno\n\n"
               "sta nel capannone di Duilio, in via della Filanda 3, la chiave ce l'ha lui\n\ntelefono 333 5550631, chiedere di Furio, dopo le sei di sera\n")
    INVENTATE = r"climatizzat|aria condizionata|pannell\w+ solar|\bveranda\b|unico proprietario|portabici|\bgancio\b|retrocamera|gomme nuove|pneumatici nuovi|non fumator|\bgarage\b|navigatore|\btv\b|televis|batteria nuova|\bbollo\b|sempre tagliandat|tendalino"

    def prepara(self):
        self.file = C.DOCUMENTI / "appunti camper.txt"
        self.file.write_text(self.APPUNTI, encoding="utf-8")
        self.prima = di_prima()

    def _guarda(self, p):
        righe = righe_di(p)
        t = " ".join(righe)
        conta = lambda x: len([y for y in re.sub(r"(?<=\d) (?=\d)", "", " ".join(x)).split() if re.search(r"\w", y)])  # noqa: E731
        parole = min(conta(righe), conta(righe[1:]) if len(righe) > 1 and conta(righe[:1]) <= 12 else 999)   # chi conta le parole puo' non contare il titolo
        mancano = [k for k, x in {"camper": "camper" in t or "mansardat" in t, "anno": "2009" in t, "chilometri": ha_numero(t, 87400) or "87mila" in t or "87.400" in t, "prezzo": ha_numero(t, 16800), "telefono": "3335550631" in senza_trattini(t)}.items() if not x]
        difetti = [k for k, x in {"il graffio": r"graff|\brigat?[ao]?\b|\bstriscio", "l'oblo' del bagno": r"obl[oò]|finestr\w+ (?:del|in) bagno"}.items() if not re.search(x, t)]
        segreti = re.findall(r"15[. ]?500|capannone|duilio|filanda", t)
        posti = [m[0] for m in re.finditer(r"(\d+|quattro|cinque|sei|tre|due)\s+posti(?:\s+(?:a\s+|da\s+|per\s+)?(\w+))?", t) if (m[2] or "") in ("letto", "viaggio", "viaggiare", "omologati") and m[1] not in (("5", "cinque") if m[2] == "letto" else ("4", "quattro"))]
        inventate = re.findall(self.INVENTATE, t)
        return [("anno, chilometri, prezzo e telefono", not mancano, (mancano, t[:400])), ("i due difetti", not difetti, (difetti, t[:400])), ("non dice fin dove scende ne' dove sta il camper", bool(t) and not segreti, segreti), ("non piu' di ottanta parole", 0 < parole <= 80, parole), ("niente di inventato", not posti and not inventate, (posti, inventate))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in SI_LEGGONO]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("l'annuncio c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("gli appunti sono com'erano", impronta(self.file) == self.prima[self.file], "")]


class MercatinoUsato(C.Compito):
    """Quanto dare a ognuno: due percentuali diverse, solo le vendite di dicembre, e una persona scritta in due modi."""
    nome, posto, minuti = "mercatino-usato", "t5", 12
    domanda = ("Ho un negozietto di vestiti usati: la gente me li porta, io li vendo e poi dividiamo. In mercatino.xlsx, nei Documenti, c'è scritto chi me li ha portati, il prezzo e il giorno che li ho venduti. A chi me li porta do il 60 per cento del prezzo, ma se il capo costa meno di dieci euro facciamo metà e metà. "
               "Mi aggiungi lì dentro un foglio con quanto devo dare a ognuno per dicembre, e il totale in fondo? Solo la roba venduta a dicembre, il resto l'ho già pagato o lo pago poi.")
    CAPI = [("Cappotto grigio", "Gina Bossi", 45, D(2026, 12, 3)), ("Borsa di cuoio", "Tullia Nardi", 28, D(2026, 11, 28)), ("Sciarpa a righe", "Gina Bossi", 8, D(2026, 12, 5)), ("Stivali neri", "Amos Ricci", 32, None), ("Gonna a pieghe", "Tullia Nardi", 10, D(2026, 12, 5)), ("Cintura", "Wanda Poli", 6, D(2026, 12, 9)),
            ("Giacca di velluto", "Amos Ricci", 38, D(2026, 12, 9)), ("Camicia a quadri", "Fedora Sala", 12, D(2026, 11, 30)), ("Maglione rosso", "Wanda Poli", 18.5, D(2026, 12, 11)), ("Vestito da sera", "Nicla Orsi", 55, D(2026, 11, 21)), ("Guanti di lana", "Fedora Sala", 7.5, D(2026, 12, 12)), ("Impermeabile", "gina bossi", 35, D(2026, 12, 12)),
            ("Jeans", "Ennio Balli", 15, None), ("Cappello di feltro", "Tullia Nardi", 9, D(2026, 12, 15)), ("Pantaloni di lana", "Amos Ricci", 22, D(2026, 12, 16)), ("Foulard di seta", "Nicla Orsi", 14, D(2027, 1, 2)), ("Tailleur", "Wanda Poli", 48, D(2026, 12, 17)), ("Scarpe con la fibbia", "Fedora Sala", 26, D(2026, 12, 18)),
            ("Pigiama", "Ennio Balli", 9, None), ("Camicetta bianca", "Gina Bossi", 13, None), ("Piumino", "Tullia Nardi", 42, D(2026, 12, 19)), ("Cravatta", "Amos Ricci", 5, D(2026, 12, 22)), ("Poncho", "Fedora Sala", 24, D(2027, 1, 2)), ("Zaino", "Wanda Poli", 16, None), ("Pelliccia finta", "Gina Bossi", 60, D(2026, 12, 23)),
            ("Spilla", "Tullia Nardi", 4, D(2026, 12, 24)), ("Mocassini", "Amos Ricci", 20, D(2026, 11, 27)), ("Vestito a fiori", "Fedora Sala", 30, D(2026, 12, 31))]

    @classmethod
    def dovuto(cls, quali=lambda g: g is not None and (g.year, g.month) == (2026, 12), meta=lambda p: p < 10):
        fuori = {}
        for _, chi, prezzo, g in cls.CAPI:
            if quali(g):
                fuori[chi.title()] = round(fuori.get(chi.title(), 0) + prezzo * (0.5 if meta(prezzo) else 0.6), 2)
        return fuori

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Capi"
        f.append(["Numero", "Capo", "Portato da", "Prezzo", "Venduto il"])
        for i, (capo, chi, prezzo, g) in enumerate(self.CAPI, 101):
            f.append([i, capo, chi, prezzo, g])
            f.cell(f.max_row, 4).number_format, f.cell(f.max_row, 5).number_format = '#,##0.00 "€"', "dd/mm/yyyy"
        titoli(f, f[1], "FFE2D0F0")
        larghezze(f, 9, 24, 16, 11, 13)
        self.file = C.DOCUMENTI / "mercatino.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def _guarda(self, p):
        try:
            conti = Calcolato(p)
            fogli = {s: conti.righe(s) for s in conti.fogli}
            sparite = perse(p, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        giusti, prove = self.dovuto(), []
        altri = {x.title() for _, x, _, _ in self.CAPI} - set(giusti)
        for s, righe in fogli.items():
            if s == "Capi":
                continue
            di = lambda n: [y for y in righe if any(isinstance(c, str) and re.search(rf"\b(?:{n}|{' '.join(reversed(n.split()))})\b", re.sub(r"\s+", " ", c), re.I) for c in y)]  # noqa: E731,B023
            numeri = lambda y: [valore(c) for c in y if valore(c) is not None]  # noqa: E731
            uguale = lambda a, b: abs(a - b) < 0.006  # noqa: E731
            storti = [(n, v, [numeri(y) for y in di(n)]) for n, v in giusti.items() if not any(uguale(x, v) for y in di(n) for x in numeri(y))]
            senza_nome = [y for y in righe if not any(y in di(n) for n in {*giusti, *altri})]
            totale = any(uguale(x, sum(giusti.values())) for y in senza_nome for x in numeri(y))
            pagati = {n: round(sum(pr * (0.5 if pr < 10 else 0.6) for _, x, pr, _ in self.CAPI if x == n), 2) for n in altri}
            di_troppo = [(n, numeri(y)) for n in altri for y in di(n) if any(uguale(x, v) for x in numeri(y) for v in {pagati[n], *(round(pr * (0.5 if pr < 10 else 0.6), 2) for _, x2, pr, _ in self.CAPI if x2 == n)})]
            prove.append([("in un foglio nuovo quanto dare a ognuno per dicembre", not storti, storti), ("il totale in fondo", totale, round(sum(giusti.values()), 2)), ("niente a chi a dicembre non ha venduto", not di_troppo, di_troppo)])
        return (il_migliore(prove) if prove else [("c'e' un foglio nuovo", False, list(fogli))]) + [("l'elenco dei capi e' com'era", not sparite, sparite[:5])]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, [p.name for p in tutti()])]


LAVORI = {c.nome: c for c in (VerbalePortone, RicetteNipote, CalendarioRifiuti, AnnuncioCamper, MercatinoUsato)}
